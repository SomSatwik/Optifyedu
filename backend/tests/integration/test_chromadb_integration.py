"""
Integration tests for ChromaDB storage and retrieval.

Tests the complete flow:
1. Store chunks with embeddings
2. Retrieve chunks with tenant isolation
3. Verify similarity scores and metadata
"""

import pytest
from unittest.mock import MagicMock, patch
from services.indexing import IndexingService
from services.qa_service import QAService
from models.data_models import ChunkWithEmbedding


class TestChromaDBIntegration:
    """Integration tests for ChromaDB storage and retrieval"""
    
    @patch('services.indexing.genai')
    @patch('services.qa_service.genai')
    def test_store_and_retrieve_workflow(self, mock_qa_genai, mock_indexing_genai):
        """Test complete workflow: store chunks then retrieve them"""
        # Setup indexing service
        indexing_service = IndexingService(api_key="fake")
        indexing_service.chroma_client = MagicMock()
        indexing_collection = MagicMock()
        indexing_service.chroma_client.get_or_create_collection.return_value = indexing_collection
        
        # Setup QA service
        qa_service = QAService(api_key="fake")
        qa_service.chroma_client = MagicMock()
        qa_collection = MagicMock()
        qa_service.chroma_client.get_collection.return_value = qa_collection
        
        # Mock embedding for question
        mock_qa_genai.embed_content.return_value = {'embedding': [0.1, 0.2, 0.3]}
        
        # Create test chunks
        chunks = [
            ChunkWithEmbedding(
                text="Introduction to Computer Science",
                page_number=1,
                chunk_index=0,
                subject_name="CS101",
                course_id="cs101_fall2024",
                institution_id="mit",
                topic="Introduction",
                embedding=[0.1, 0.2, 0.3]
            ),
            ChunkWithEmbedding(
                text="Data structures and algorithms",
                page_number=2,
                chunk_index=1,
                subject_name="CS101",
                course_id="cs101_fall2024",
                institution_id="mit",
                topic="Data Structures",
                embedding=[0.4, 0.5, 0.6]
            )
        ]
        
        # Step 1: Store chunks
        indexing_service.store_chunks(chunks, "course_cs101_fall2024")
        
        # Verify storage was called correctly
        assert indexing_service.chroma_client.get_or_create_collection.called
        assert indexing_collection.add.called
        
        storage_call = indexing_collection.add.call_args[1]
        assert len(storage_call['embeddings']) == 2
        assert len(storage_call['documents']) == 2
        assert len(storage_call['metadatas']) == 2
        
        # Verify metadata includes tenant isolation fields
        for metadata in storage_call['metadatas']:
            assert metadata['course_id'] == 'cs101_fall2024'
            assert metadata['institution_id'] == 'mit'
        
        # Step 2: Mock retrieval results
        qa_collection.query.return_value = {
            'documents': [['Introduction to Computer Science', 'Data structures and algorithms']],
            'metadatas': [[
                {
                    'page_number': 1,
                    'chunk_index': 0,
                    'subject_name': 'CS101',
                    'course_id': 'cs101_fall2024',
                    'institution_id': 'mit',
                    'topic': 'Introduction'
                },
                {
                    'page_number': 2,
                    'chunk_index': 1,
                    'subject_name': 'CS101',
                    'course_id': 'cs101_fall2024',
                    'institution_id': 'mit',
                    'topic': 'Data Structures'
                }
            ]],
            'distances': [[0.2, 0.4]],
            'ids': [['chunk_1', 'chunk_2']]
        }
        
        # Step 3: Retrieve chunks
        results = qa_service.retrieve_context(
            "What is computer science?",
            "cs101_fall2024",
            institution_id="mit"
        )
        
        # Verify retrieval
        assert len(results) == 2
        assert results[0].text == "Introduction to Computer Science"
        assert results[1].text == "Data structures and algorithms"
        
        # Verify tenant isolation filter was applied
        query_call = qa_collection.query.call_args[1]
        assert query_call['where']['course_id'] == 'cs101_fall2024'
        assert query_call['where']['institution_id'] == 'mit'
        
        # Verify similarity scores are calculated correctly
        # distance 0.2 -> similarity = 1 - (0.2 / 2) = 0.9
        # distance 0.4 -> similarity = 1 - (0.4 / 2) = 0.8
        assert results[0].similarity_score == 0.9
        assert results[1].similarity_score == 0.8
    
    @patch('services.qa_service.genai')
    def test_tenant_isolation_prevents_cross_course_access(self, mock_genai):
        """Test that tenant isolation prevents accessing chunks from other courses"""
        qa_service = QAService(api_key="fake")
        qa_service.chroma_client = MagicMock()
        collection = MagicMock()
        qa_service.chroma_client.get_collection.return_value = collection
        
        # Mock embedding
        mock_genai.embed_content.return_value = {'embedding': [0.1, 0.2, 0.3]}
        
        # Mock query returns empty (no chunks from other course)
        collection.query.return_value = {
            'documents': [[]],
            'metadatas': [[]],
            'distances': [[]],
            'ids': [[]]
        }
        
        # Try to retrieve from course_a while being in course_b context
        results = qa_service.retrieve_context(
            "test question",
            "course_b",
            institution_id="institution_1"
        )
        
        # Verify filter was applied
        query_call = collection.query.call_args[1]
        assert query_call['where']['course_id'] == 'course_b'
        assert query_call['where']['institution_id'] == 'institution_1'
        
        # Verify no results returned (tenant isolation working)
        assert results == []
    
    def test_collection_scoping_by_course_id(self):
        """Test that collections are properly scoped by course_id"""
        indexing_service = IndexingService(api_key="fake")
        indexing_service.chroma_client = MagicMock()
        collection = MagicMock()
        indexing_service.chroma_client.get_or_create_collection.return_value = collection
        
        # Store chunks for different courses
        courses = ["cs101", "cs102", "math201"]
        
        for course_id in courses:
            chunks = [
                ChunkWithEmbedding(
                    text=f"Content for {course_id}",
                    page_number=1,
                    chunk_index=0,
                    subject_name=course_id,
                    course_id=course_id,
                    institution_id="test_inst",
                    embedding=[0.1, 0.2]
                )
            ]
            
            indexing_service.store_chunks(chunks, f"course_{course_id}")
        
        # Verify each course got its own collection
        assert indexing_service.chroma_client.get_or_create_collection.call_count == 3
        
        # Verify collection names
        calls = indexing_service.chroma_client.get_or_create_collection.call_args_list
        collection_names = [call[1]['name'] for call in calls]
        
        assert "course_cs101" in collection_names
        assert "course_cs102" in collection_names
        assert "course_math201" in collection_names
    
    @patch('services.qa_service.genai')
    def test_metadata_preserved_through_storage_and_retrieval(self, mock_genai):
        """Test that all metadata fields are preserved through the complete flow"""
        # Setup
        indexing_service = IndexingService(api_key="fake")
        indexing_service.chroma_client = MagicMock()
        indexing_collection = MagicMock()
        indexing_service.chroma_client.get_or_create_collection.return_value = indexing_collection
        
        qa_service = QAService(api_key="fake")
        qa_service.chroma_client = MagicMock()
        qa_collection = MagicMock()
        qa_service.chroma_client.get_collection.return_value = qa_collection
        
        # Mock embedding
        mock_genai.embed_content.return_value = {'embedding': [0.1, 0.2, 0.3]}
        
        # Create chunk with rich metadata
        original_chunk = ChunkWithEmbedding(
            text="Test content",
            page_number=42,
            chunk_index=7,
            subject_name="Advanced Topics",
            course_id="adv_cs_2024",
            institution_id="stanford",
            topic="Machine Learning",
            embedding=[0.1, 0.2, 0.3]
        )
        
        # Store
        indexing_service.store_chunks([original_chunk], "course_adv_cs_2024")
        
        # Get stored metadata
        stored_metadata = indexing_collection.add.call_args[1]['metadatas'][0]
        
        # Mock retrieval with same metadata
        qa_collection.query.return_value = {
            'documents': [['Test content']],
            'metadatas': [[stored_metadata]],
            'distances': [[0.1]],
            'ids': [['chunk_id']]
        }
        
        # Retrieve
        results = qa_service.retrieve_context("test", "adv_cs_2024")
        
        # Verify all metadata preserved
        retrieved_metadata = results[0].metadata
        assert retrieved_metadata['page_number'] == 42
        assert retrieved_metadata['chunk_index'] == 7
        assert retrieved_metadata['subject_name'] == "Advanced Topics"
        assert retrieved_metadata['course_id'] == "adv_cs_2024"
        assert retrieved_metadata['institution_id'] == "stanford"
        assert retrieved_metadata['topic'] == "Machine Learning"
