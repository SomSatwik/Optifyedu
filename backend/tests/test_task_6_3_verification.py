"""
Verification test for Task 6.3: Implement chunk retrieval from ChromaDB

This test verifies that the retrieve_context method in QAService:
1. Queries ChromaDB with question embedding
2. Retrieves top 5 most similar chunks
3. Applies tenant filtering (course_id, institution_id)
4. Calculates average similarity score (via ConfidenceEngine)

Requirements: 2.2, 2.3, 16.2
"""

import pytest
from unittest.mock import MagicMock, patch
from services.qa_service import QAService
from services.confidence import ConfidenceEngine
from models.data_models import RetrievedChunk


class TestTask63ChunkRetrieval:
    """Verification tests for Task 6.3 requirements"""
    
    @patch('services.qa_service.genai')
    def test_requirement_2_2_retrieve_top_5_chunks(self, mock_genai):
        """
        Requirement 2.2: WHEN the question embedding is generated, 
        THE QA_Pipeline SHALL retrieve the top 5 most similar chunks from the Vector_Store
        """
        service = QAService(api_key="test_key")
        service.chroma_client = MagicMock()
        collection = MagicMock()
        service.chroma_client.get_collection.return_value = collection
        
        # Mock embedding
        mock_genai.embed_content.return_value = {'embedding': [0.1] * 768}
        
        # Mock 5 chunks returned
        collection.query.return_value = {
            'documents': [['Chunk 1', 'Chunk 2', 'Chunk 3', 'Chunk 4', 'Chunk 5']],
            'metadatas': [[
                {'page_number': 1, 'course_id': 'cs101'},
                {'page_number': 2, 'course_id': 'cs101'},
                {'page_number': 3, 'course_id': 'cs101'},
                {'page_number': 4, 'course_id': 'cs101'},
                {'page_number': 5, 'course_id': 'cs101'}
            ]],
            'distances': [[0.1, 0.2, 0.3, 0.4, 0.5]],
            'ids': [['id1', 'id2', 'id3', 'id4', 'id5']]
        }
        
        # Execute retrieval
        results = service.retrieve_context("What is a linked list?", "cs101")
        
        # Verify: Retrieved exactly 5 chunks
        assert len(results) == 5
        
        # Verify: Query was called with n_results=5 (default limit)
        call_args = collection.query.call_args[1]
        assert call_args['n_results'] == 5
        
        # Verify: All chunks are RetrievedChunk objects
        for chunk in results:
            assert isinstance(chunk, RetrievedChunk)
            assert chunk.text is not None
            assert chunk.similarity_score is not None
    
    @patch('services.qa_service.genai')
    def test_requirement_2_3_calculate_average_similarity(self, mock_genai):
        """
        Requirement 2.3: WHEN chunks are retrieved, 
        THE QA_Pipeline SHALL calculate the average similarity score across all retrieved chunks
        """
        service = QAService(api_key="test_key")
        service.chroma_client = MagicMock()
        collection = MagicMock()
        service.chroma_client.get_collection.return_value = collection
        
        # Mock embedding
        mock_genai.embed_content.return_value = {'embedding': [0.1] * 768}
        
        # Mock chunks with known distances
        # Distances: [0.0, 0.5, 1.0, 1.5, 2.0]
        # Similarities: [1.0, 0.75, 0.5, 0.25, 0.0]
        # Average similarity: (1.0 + 0.75 + 0.5 + 0.25 + 0.0) / 5 = 0.5
        collection.query.return_value = {
            'documents': [['C1', 'C2', 'C3', 'C4', 'C5']],
            'metadatas': [[{'page_number': i} for i in range(1, 6)]],
            'distances': [[0.0, 0.5, 1.0, 1.5, 2.0]],
            'ids': [[f'id{i}' for i in range(1, 6)]]
        }
        
        # Execute retrieval
        results = service.retrieve_context("test question", "cs101")
        
        # Extract similarity scores
        similarity_scores = [chunk.similarity_score for chunk in results]
        
        # Verify: Similarity scores are correctly calculated
        assert similarity_scores[0] == 1.0   # 1 - (0.0 / 2)
        assert similarity_scores[1] == 0.75  # 1 - (0.5 / 2)
        assert similarity_scores[2] == 0.5   # 1 - (1.0 / 2)
        assert similarity_scores[3] == 0.25  # 1 - (1.5 / 2)
        assert similarity_scores[4] == 0.0   # 1 - (2.0 / 2)
        
        # Verify: Average similarity can be calculated
        confidence_engine = ConfidenceEngine()
        confidence = confidence_engine.calculate_confidence(similarity_scores)
        
        expected_avg = sum(similarity_scores) / len(similarity_scores)
        assert confidence.average_similarity == expected_avg
        assert confidence.average_similarity == 0.5
    
    @patch('services.qa_service.genai')
    def test_requirement_16_2_tenant_filtering_course_id(self, mock_genai):
        """
        Requirement 16.2: WHEN retrieving chunks, 
        THE QA_Pipeline SHALL filter by tenant identifier to ensure data isolation
        """
        service = QAService(api_key="test_key")
        service.chroma_client = MagicMock()
        collection = MagicMock()
        service.chroma_client.get_collection.return_value = collection
        
        # Mock embedding
        mock_genai.embed_content.return_value = {'embedding': [0.1] * 768}
        
        # Mock results
        collection.query.return_value = {
            'documents': [['Test chunk']],
            'metadatas': [[{'page_number': 1, 'course_id': 'cs101'}]],
            'distances': [[0.2]],
            'ids': [['id1']]
        }
        
        # Execute retrieval with course_id
        service.retrieve_context("test question", course_id="cs101")
        
        # Verify: Query includes course_id filter for tenant isolation
        call_args = collection.query.call_args[1]
        assert 'where' in call_args
        assert call_args['where']['course_id'] == 'cs101'
    
    @patch('services.qa_service.genai')
    def test_requirement_16_2_tenant_filtering_institution_id(self, mock_genai):
        """
        Requirement 16.2: WHEN retrieving chunks, 
        THE QA_Pipeline SHALL filter by tenant identifier (institution_id) to ensure data isolation
        """
        service = QAService(api_key="test_key")
        service.chroma_client = MagicMock()
        collection = MagicMock()
        service.chroma_client.get_collection.return_value = collection
        
        # Mock embedding
        mock_genai.embed_content.return_value = {'embedding': [0.1] * 768}
        
        # Mock results
        collection.query.return_value = {
            'documents': [['Test chunk']],
            'metadatas': [[{'page_number': 1, 'course_id': 'cs101', 'institution_id': 'mit'}]],
            'distances': [[0.2]],
            'ids': [['id1']]
        }
        
        # Execute retrieval with both course_id and institution_id
        service.retrieve_context(
            "test question", 
            course_id="cs101", 
            institution_id="mit"
        )
        
        # Verify: Query includes both filters for complete tenant isolation
        call_args = collection.query.call_args[1]
        assert 'where' in call_args
        assert call_args['where']['course_id'] == 'cs101'
        assert call_args['where']['institution_id'] == 'mit'
    
    @patch('services.qa_service.genai')
    def test_complete_retrieval_pipeline(self, mock_genai):
        """
        Integration test: Verify complete retrieval pipeline
        1. Question embedding generation
        2. ChromaDB query with tenant filtering
        3. Top 5 chunks retrieval
        4. Similarity score calculation
        """
        service = QAService(api_key="test_key")
        service.chroma_client = MagicMock()
        collection = MagicMock()
        service.chroma_client.get_collection.return_value = collection
        
        # Mock embedding
        question_embedding = [0.1] * 768
        mock_genai.embed_content.return_value = {'embedding': question_embedding}
        
        # Mock 5 chunks with varying similarity
        collection.query.return_value = {
            'documents': [[
                'Linked lists are data structures...',
                'Arrays store elements contiguously...',
                'Trees have hierarchical structure...',
                'Graphs consist of nodes and edges...',
                'Hash tables provide O(1) lookup...'
            ]],
            'metadatas': [[
                {'page_number': 10, 'course_id': 'cs101', 'topic': 'Linked Lists'},
                {'page_number': 5, 'course_id': 'cs101', 'topic': 'Arrays'},
                {'page_number': 15, 'course_id': 'cs101', 'topic': 'Trees'},
                {'page_number': 20, 'course_id': 'cs101', 'topic': 'Graphs'},
                {'page_number': 25, 'course_id': 'cs101', 'topic': 'Hash Tables'}
            ]],
            'distances': [[0.1, 0.3, 0.5, 0.7, 0.9]],
            'ids': [['chunk_1', 'chunk_2', 'chunk_3', 'chunk_4', 'chunk_5']]
        }
        
        # Execute complete retrieval
        question = "What is a linked list?"
        course_id = "cs101"
        institution_id = "mit"
        
        results = service.retrieve_context(question, course_id, institution_id)
        
        # Verify: Question was embedded
        mock_genai.embed_content.assert_called_once()
        embed_call = mock_genai.embed_content.call_args[1]
        assert embed_call['content'] == question
        assert embed_call['model'] == 'models/text-embedding-004'
        assert embed_call['task_type'] == 'retrieval_query'
        
        # Verify: ChromaDB was queried with correct parameters
        query_call = collection.query.call_args[1]
        assert query_call['query_embeddings'] == [question_embedding]
        assert query_call['n_results'] == 5
        assert query_call['where'] == {
            'course_id': course_id,
            'institution_id': institution_id
        }
        
        # Verify: 5 chunks retrieved
        assert len(results) == 5
        
        # Verify: Chunks have correct structure
        for i, chunk in enumerate(results):
            assert isinstance(chunk, RetrievedChunk)
            assert chunk.text is not None
            assert chunk.page_number > 0
            assert chunk.chunk_id is not None
            assert 0.0 <= chunk.similarity_score <= 1.0
            assert 'course_id' in chunk.metadata
            assert 'topic' in chunk.metadata
        
        # Verify: Similarity scores are in descending order (most similar first)
        for i in range(len(results) - 1):
            assert results[i].similarity_score >= results[i + 1].similarity_score
        
        # Verify: Average similarity can be calculated
        similarity_scores = [c.similarity_score for c in results]
        avg_similarity = sum(similarity_scores) / len(similarity_scores)
        
        # Expected: (0.95 + 0.85 + 0.75 + 0.65 + 0.55) / 5 = 0.75
        # Actual distances: [0.1, 0.3, 0.5, 0.7, 0.9]
        # Similarities: [0.95, 0.85, 0.75, 0.65, 0.55]
        assert abs(avg_similarity - 0.75) < 0.01
        
        print(f"\n✓ Task 6.3 Verification Complete:")
        print(f"  - Question embedded: {len(question_embedding)} dimensions")
        print(f"  - Chunks retrieved: {len(results)}")
        print(f"  - Tenant filtering: course_id={course_id}, institution_id={institution_id}")
        print(f"  - Average similarity: {avg_similarity:.2f}")
        print(f"  - Similarity range: [{min(similarity_scores):.2f}, {max(similarity_scores):.2f}]")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
