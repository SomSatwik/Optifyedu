"""
Unit tests for ChromaDB retrieval with tenant isolation.

Tests cover:
- Tenant isolation filtering by course_id and institution_id
- Similarity score calculation with cosine distance
- Retrieval count constraints
- Error handling
"""

import pytest
from unittest.mock import MagicMock, patch
from services.qa_service import QAService
from models.data_models import RetrievedChunk


class TestChromaDBRetrieval:
    """Test suite for ChromaDB retrieval with tenant isolation"""
    
    @patch('services.qa_service.genai')
    def test_retrieve_context_applies_course_id_filter(self, mock_genai):
        """Test that retrieval filters by course_id for tenant isolation"""
        service = QAService(api_key="fake")
        service.chroma_client = MagicMock()
        collection = MagicMock()
        service.chroma_client.get_collection.return_value = collection
        
        # Mock embedding response
        mock_genai.embed_content.return_value = {'embedding': [0.1, 0.2, 0.3]}
        
        # Mock query results
        collection.query.return_value = {
            'documents': [['Test chunk']],
            'metadatas': [[{'page_number': 1, 'course_id': 'cs101'}]],
            'distances': [[0.2]],
            'ids': [['chunk_1']]
        }
        
        service.retrieve_context("test question", "cs101")
        
        # Verify query includes course_id filter
        call_args = collection.query.call_args[1]
        assert 'where' in call_args
        assert call_args['where']['course_id'] == 'cs101'
    
    @patch('services.qa_service.genai')
    def test_retrieve_context_applies_institution_id_filter(self, mock_genai):
        """Test that retrieval filters by institution_id when provided"""
        service = QAService(api_key="fake")
        service.chroma_client = MagicMock()
        collection = MagicMock()
        service.chroma_client.get_collection.return_value = collection
        
        # Mock embedding response
        mock_genai.embed_content.return_value = {'embedding': [0.1, 0.2, 0.3]}
        
        # Mock query results
        collection.query.return_value = {
            'documents': [['Test chunk']],
            'metadatas': [[{'page_number': 1, 'course_id': 'cs101', 'institution_id': 'mit'}]],
            'distances': [[0.2]],
            'ids': [['chunk_1']]
        }
        
        service.retrieve_context("test question", "cs101", institution_id="mit")
        
        # Verify query includes both filters
        call_args = collection.query.call_args[1]
        assert call_args['where']['course_id'] == 'cs101'
        assert call_args['where']['institution_id'] == 'mit'
    
    @patch('services.qa_service.genai')
    def test_retrieve_context_respects_limit(self, mock_genai):
        """Test that retrieval respects the limit parameter"""
        service = QAService(api_key="fake")
        service.chroma_client = MagicMock()
        collection = MagicMock()
        service.chroma_client.get_collection.return_value = collection
        
        # Mock embedding response
        mock_genai.embed_content.return_value = {'embedding': [0.1, 0.2, 0.3]}
        
        # Mock query results
        collection.query.return_value = {
            'documents': [['Chunk 1', 'Chunk 2', 'Chunk 3']],
            'metadatas': [[{'page_number': 1}, {'page_number': 2}, {'page_number': 3}]],
            'distances': [[0.1, 0.2, 0.3]],
            'ids': [['id1', 'id2', 'id3']]
        }
        
        service.retrieve_context("test question", "cs101", limit=3)
        
        # Verify n_results parameter
        call_args = collection.query.call_args[1]
        assert call_args['n_results'] == 3
    
    @patch('services.qa_service.genai')
    def test_retrieve_context_converts_cosine_distance_to_similarity(self, mock_genai):
        """Test that cosine distance is correctly converted to similarity score"""
        service = QAService(api_key="fake")
        service.chroma_client = MagicMock()
        collection = MagicMock()
        service.chroma_client.get_collection.return_value = collection
        
        # Mock embedding response
        mock_genai.embed_content.return_value = {'embedding': [0.1, 0.2, 0.3]}
        
        # Mock query results with various distances
        # Cosine distance range: [0, 2] where 0 = identical, 2 = opposite
        collection.query.return_value = {
            'documents': [['Chunk 1', 'Chunk 2', 'Chunk 3']],
            'metadatas': [[{'page_number': 1}, {'page_number': 2}, {'page_number': 3}]],
            'distances': [[0.0, 1.0, 2.0]],  # Min, mid, max distances
            'ids': [['id1', 'id2', 'id3']]
        }
        
        results = service.retrieve_context("test question", "cs101")
        
        # Verify similarity conversion: similarity = 1 - (distance / 2)
        assert len(results) == 3
        assert results[0].similarity_score == 1.0  # 1 - (0.0 / 2) = 1.0
        assert results[1].similarity_score == 0.5  # 1 - (1.0 / 2) = 0.5
        assert results[2].similarity_score == 0.0  # 1 - (2.0 / 2) = 0.0
    
    @patch('services.qa_service.genai')
    def test_retrieve_context_clamps_similarity_scores(self, mock_genai):
        """Test that similarity scores are clamped to [0, 1] range"""
        service = QAService(api_key="fake")
        service.chroma_client = MagicMock()
        collection = MagicMock()
        service.chroma_client.get_collection.return_value = collection
        
        # Mock embedding response
        mock_genai.embed_content.return_value = {'embedding': [0.1, 0.2, 0.3]}
        
        # Mock query results with edge case distances
        collection.query.return_value = {
            'documents': [['Chunk 1', 'Chunk 2']],
            'metadatas': [[{'page_number': 1}, {'page_number': 2}]],
            'distances': [[-0.5, 3.0]],  # Out of expected range
            'ids': [['id1', 'id2']]
        }
        
        results = service.retrieve_context("test question", "cs101")
        
        # Verify scores are clamped
        assert 0.0 <= results[0].similarity_score <= 1.0
        assert 0.0 <= results[1].similarity_score <= 1.0
    
    @patch('services.qa_service.genai')
    def test_retrieve_context_returns_empty_for_missing_collection(self, mock_genai):
        """Test that empty list is returned when collection doesn't exist"""
        service = QAService(api_key="fake")
        service.chroma_client = MagicMock()
        service.chroma_client.get_collection.side_effect = Exception("Collection not found")
        
        # Mock embedding response
        mock_genai.embed_content.return_value = {'embedding': [0.1, 0.2, 0.3]}
        
        results = service.retrieve_context("test question", "nonexistent_course")
        
        assert results == []
    
    def test_retrieve_context_returns_empty_without_chromadb(self):
        """Test that empty list is returned when ChromaDB is not available"""
        service = QAService(api_key="fake")
        service.chroma_client = None
        
        results = service.retrieve_context("test question", "cs101")
        
        assert results == []
    
    @patch('services.qa_service.genai')
    def test_retrieve_context_returns_empty_without_genai(self, mock_genai):
        """Test that empty list is returned when Gemini API is not available"""
        service = QAService(api_key="fake")
        service.chroma_client = MagicMock()
        collection = MagicMock()
        service.chroma_client.get_collection.return_value = collection
        
        # Simulate genai not available
        with patch('services.qa_service.genai', None):
            results = service.retrieve_context("test question", "cs101")
        
        assert results == []
    
    @patch('services.qa_service.genai')
    def test_retrieve_context_handles_empty_results(self, mock_genai):
        """Test handling of empty query results"""
        service = QAService(api_key="fake")
        service.chroma_client = MagicMock()
        collection = MagicMock()
        service.chroma_client.get_collection.return_value = collection
        
        # Mock embedding response
        mock_genai.embed_content.return_value = {'embedding': [0.1, 0.2, 0.3]}
        
        # Mock empty query results
        collection.query.return_value = {
            'documents': [[]],
            'metadatas': [[]],
            'distances': [[]],
            'ids': [[]]
        }
        
        results = service.retrieve_context("test question", "cs101")
        
        assert results == []
    
    @patch('services.qa_service.genai')
    def test_retrieve_context_parses_metadata_correctly(self, mock_genai):
        """Test that metadata is correctly parsed from query results"""
        service = QAService(api_key="fake")
        service.chroma_client = MagicMock()
        collection = MagicMock()
        service.chroma_client.get_collection.return_value = collection
        
        # Mock embedding response
        mock_genai.embed_content.return_value = {'embedding': [0.1, 0.2, 0.3]}
        
        # Mock query results with rich metadata
        collection.query.return_value = {
            'documents': [['Test chunk']],
            'metadatas': [[{
                'page_number': 5,
                'chunk_index': 2,
                'subject_name': 'Computer Science',
                'course_id': 'cs101',
                'institution_id': 'mit',
                'topic': 'Data Structures'
            }]],
            'distances': [[0.2]],
            'ids': [['chunk_abc']]
        }
        
        results = service.retrieve_context("test question", "cs101")
        
        assert len(results) == 1
        chunk = results[0]
        assert chunk.text == 'Test chunk'
        assert chunk.page_number == 5
        assert chunk.chunk_id == 'chunk_abc'
        assert chunk.metadata['chunk_index'] == 2
        assert chunk.metadata['subject_name'] == 'Computer Science'
        assert chunk.metadata['topic'] == 'Data Structures'
    
    @patch('services.qa_service.genai')
    def test_retrieve_context_handles_missing_page_number(self, mock_genai):
        """Test handling of metadata without page_number field"""
        service = QAService(api_key="fake")
        service.chroma_client = MagicMock()
        collection = MagicMock()
        service.chroma_client.get_collection.return_value = collection
        
        # Mock embedding response
        mock_genai.embed_content.return_value = {'embedding': [0.1, 0.2, 0.3]}
        
        # Mock query results without page_number
        collection.query.return_value = {
            'documents': [['Test chunk']],
            'metadatas': [[{'course_id': 'cs101'}]],  # No page_number
            'distances': [[0.2]],
            'ids': [['chunk_1']]
        }
        
        results = service.retrieve_context("test question", "cs101")
        
        assert len(results) == 1
        assert results[0].page_number == 0  # Default value
    
    @patch('services.qa_service.genai')
    def test_retrieve_context_uses_correct_embedding_model(self, mock_genai):
        """Test that the correct Gemini embedding model is used"""
        service = QAService(api_key="fake")
        service.chroma_client = MagicMock()
        collection = MagicMock()
        service.chroma_client.get_collection.return_value = collection
        
        # Mock embedding response
        mock_genai.embed_content.return_value = {'embedding': [0.1, 0.2, 0.3]}
        
        # Mock query results
        collection.query.return_value = {
            'documents': [['Test']],
            'metadatas': [[{'page_number': 1}]],
            'distances': [[0.2]],
            'ids': [['id1']]
        }
        
        service.retrieve_context("test question", "cs101")
        
        # Verify correct model and task type
        mock_genai.embed_content.assert_called_once()
        call_args = mock_genai.embed_content.call_args[1]
        assert call_args['model'] == 'models/text-embedding-004'
        assert call_args['task_type'] == 'retrieval_query'
        assert call_args['content'] == 'test question'
