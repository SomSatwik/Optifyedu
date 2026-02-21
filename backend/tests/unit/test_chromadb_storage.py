"""
Unit tests for ChromaDB storage functionality.

Tests cover:
- Collection creation with proper scoping
- Chunk storage with embeddings and metadata
- Tenant isolation filters
- Error handling
"""

import pytest
from unittest.mock import MagicMock, patch
from services.indexing import IndexingService
from models.data_models import ChunkWithEmbedding


class TestChromaDBStorage:
    """Test suite for ChromaDB storage implementation"""
    
    def test_store_chunks_creates_collection_with_cosine_similarity(self):
        """Test that collections are created with cosine similarity metric"""
        service = IndexingService(api_key="fake")
        service.chroma_client = MagicMock()
        collection = MagicMock()
        service.chroma_client.get_or_create_collection.return_value = collection
        
        chunks = [
            ChunkWithEmbedding(
                text="Test chunk",
                page_number=1,
                chunk_index=0,
                subject_name="CS101",
                course_id="course_123",
                institution_id="inst_456",
                embedding=[0.1, 0.2, 0.3]
            )
        ]
        
        service.store_chunks(chunks, "course_course_123")
        
        # Verify collection created with cosine similarity
        service.chroma_client.get_or_create_collection.assert_called_once_with(
            name="course_course_123",
            metadata={"hnsw:space": "cosine"}
        )
    
    def test_store_chunks_includes_all_metadata_fields(self):
        """Test that all required metadata fields are stored for tenant isolation"""
        service = IndexingService(api_key="fake")
        service.chroma_client = MagicMock()
        collection = MagicMock()
        service.chroma_client.get_or_create_collection.return_value = collection
        
        chunks = [
            ChunkWithEmbedding(
                text="Test chunk",
                page_number=5,
                chunk_index=2,
                subject_name="Computer Science",
                course_id="cs101",
                institution_id="mit",
                topic="Data Structures",
                embedding=[0.1, 0.2]
            )
        ]
        
        service.store_chunks(chunks, "course_cs101")
        
        # Verify metadata includes all required fields
        call_args = collection.add.call_args[1]
        metadata = call_args['metadatas'][0]
        
        assert metadata['page_number'] == 5
        assert metadata['chunk_index'] == 2
        assert metadata['subject_name'] == "Computer Science"
        assert metadata['course_id'] == "cs101"
        assert metadata['institution_id'] == "mit"
        assert metadata['topic'] == "Data Structures"
    
    def test_store_chunks_handles_missing_topic(self):
        """Test that chunks without topic field are handled correctly"""
        service = IndexingService(api_key="fake")
        service.chroma_client = MagicMock()
        collection = MagicMock()
        service.chroma_client.get_or_create_collection.return_value = collection
        
        chunks = [
            ChunkWithEmbedding(
                text="Test chunk",
                page_number=1,
                chunk_index=0,
                subject_name="CS101",
                course_id="course_123",
                institution_id="inst_456",
                topic=None,  # No topic
                embedding=[0.1, 0.2]
            )
        ]
        
        service.store_chunks(chunks, "course_course_123")
        
        # Verify topic is stored as empty string
        call_args = collection.add.call_args[1]
        metadata = call_args['metadatas'][0]
        assert metadata['topic'] == ""
    
    def test_store_chunks_uses_unique_uuids(self):
        """Test that unique UUIDs are generated for chunk IDs"""
        service = IndexingService(api_key="fake")
        service.chroma_client = MagicMock()
        collection = MagicMock()
        service.chroma_client.get_or_create_collection.return_value = collection
        
        chunks = [
            ChunkWithEmbedding(
                text=f"Chunk {i}",
                page_number=1,
                chunk_index=i,
                subject_name="CS101",
                course_id="course_123",
                institution_id="inst_456",
                embedding=[0.1 * i, 0.2 * i]
            )
            for i in range(3)
        ]
        
        service.store_chunks(chunks, "course_course_123")
        
        # Verify unique IDs are generated
        call_args = collection.add.call_args[1]
        ids = call_args['ids']
        
        assert len(ids) == 3
        assert len(set(ids)) == 3  # All IDs are unique
        # Verify they look like UUIDs (basic check)
        for id in ids:
            assert len(id) == 36  # UUID string length
            assert id.count('-') == 4  # UUID format
    
    def test_store_chunks_stores_embeddings_and_documents(self):
        """Test that embeddings and document text are stored correctly"""
        service = IndexingService(api_key="fake")
        service.chroma_client = MagicMock()
        collection = MagicMock()
        service.chroma_client.get_or_create_collection.return_value = collection
        
        chunks = [
            ChunkWithEmbedding(
                text="First chunk text",
                page_number=1,
                chunk_index=0,
                subject_name="CS101",
                course_id="course_123",
                institution_id="inst_456",
                embedding=[0.1, 0.2, 0.3]
            ),
            ChunkWithEmbedding(
                text="Second chunk text",
                page_number=2,
                chunk_index=1,
                subject_name="CS101",
                course_id="course_123",
                institution_id="inst_456",
                embedding=[0.4, 0.5, 0.6]
            )
        ]
        
        service.store_chunks(chunks, "course_course_123")
        
        # Verify embeddings and documents
        call_args = collection.add.call_args[1]
        
        assert call_args['embeddings'] == [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]]
        assert call_args['documents'] == ["First chunk text", "Second chunk text"]
    
    def test_store_chunks_raises_on_chromadb_error(self):
        """Test that errors are raised when ChromaDB operations fail"""
        service = IndexingService(api_key="fake")
        service.chroma_client = MagicMock()
        service.chroma_client.get_or_create_collection.side_effect = Exception("ChromaDB error")
        
        chunks = [
            ChunkWithEmbedding(
                text="Test chunk",
                page_number=1,
                chunk_index=0,
                subject_name="CS101",
                course_id="course_123",
                institution_id="inst_456",
                embedding=[0.1, 0.2]
            )
        ]
        
        # Verify exception is raised
        with pytest.raises(Exception) as exc_info:
            service.store_chunks(chunks, "course_course_123")
        
        assert "ChromaDB error" in str(exc_info.value)
    
    def test_store_chunks_handles_no_chromadb_client(self):
        """Test graceful handling when ChromaDB client is not initialized"""
        service = IndexingService(api_key="fake")
        service.chroma_client = None  # No ChromaDB client
        
        chunks = [
            ChunkWithEmbedding(
                text="Test chunk",
                page_number=1,
                chunk_index=0,
                subject_name="CS101",
                course_id="course_123",
                institution_id="inst_456",
                embedding=[0.1, 0.2]
            )
        ]
        
        # Should not raise, just log warning
        service.store_chunks(chunks, "course_course_123")
        # No assertion needed - just verify it doesn't crash
    
    def test_store_chunks_with_multiple_chunks_same_page(self):
        """Test storing multiple chunks from the same page"""
        service = IndexingService(api_key="fake")
        service.chroma_client = MagicMock()
        collection = MagicMock()
        service.chroma_client.get_or_create_collection.return_value = collection
        
        chunks = [
            ChunkWithEmbedding(
                text=f"Chunk {i} from page 1",
                page_number=1,
                chunk_index=i,
                subject_name="CS101",
                course_id="course_123",
                institution_id="inst_456",
                embedding=[0.1 * i, 0.2 * i]
            )
            for i in range(5)
        ]
        
        service.store_chunks(chunks, "course_course_123")
        
        # Verify all chunks are stored
        call_args = collection.add.call_args[1]
        assert len(call_args['ids']) == 5
        assert len(call_args['embeddings']) == 5
        assert len(call_args['documents']) == 5
        assert len(call_args['metadatas']) == 5
        
        # Verify all have same page number but different chunk indices
        for i, metadata in enumerate(call_args['metadatas']):
            assert metadata['page_number'] == 1
            assert metadata['chunk_index'] == i
    
    def test_collection_name_format(self):
        """Test that collection names follow the course_{course_id} format"""
        service = IndexingService(api_key="fake")
        service.chroma_client = MagicMock()
        collection = MagicMock()
        service.chroma_client.get_or_create_collection.return_value = collection
        
        chunks = [
            ChunkWithEmbedding(
                text="Test",
                page_number=1,
                chunk_index=0,
                subject_name="CS101",
                course_id="abc123",
                institution_id="inst_456",
                embedding=[0.1]
            )
        ]
        
        # Test various collection name formats
        test_names = ["course_abc123", "course_xyz789", "course_test_course"]
        
        for name in test_names:
            service.chroma_client.get_or_create_collection.reset_mock()
            service.store_chunks(chunks, name)
            service.chroma_client.get_or_create_collection.assert_called_once()
            call_args = service.chroma_client.get_or_create_collection.call_args
            assert call_args[1]['name'] == name
