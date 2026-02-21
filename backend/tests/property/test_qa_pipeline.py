"""
Property-based tests for QA Pipeline.

These tests validate universal properties that should hold for all inputs
to the QA pipeline components.
"""

import pytest
from hypothesis import given, strategies as st, settings, assume
from services.qa_service import QAService
from models.data_models import AnswerMode, ConfidenceLevel, RiskTag
from unittest.mock import Mock, patch, MagicMock
import os


# Feature: syllabusguard, Property 7: Question Embedding Generation
@given(question=st.text(min_size=1).filter(lambda x: x.strip()))
@settings(max_examples=100, deadline=None)
def test_property_7_question_embedding_generation(question):
    """
    Property 7: Question Embedding Generation
    
    For any non-empty question string, the QA_Pipeline should generate 
    an embedding vector of the expected dimension.
    
    Validates: Requirements 2.1
    """
    # Mock the Gemini API to return a valid embedding
    expected_dimension = 768  # Gemini text-embedding-004 dimension
    mock_embedding = [0.1] * expected_dimension
    
    with patch('services.qa_service.genai') as mock_genai:
        mock_genai.embed_content.return_value = {'embedding': mock_embedding}
        
        qa_service = QAService(api_key="test_key")
        
        # Generate embedding
        embedding = qa_service.embed_question(question)
        
        # Verify embedding has expected dimension
        assert isinstance(embedding, list), "Embedding should be a list"
        assert len(embedding) == expected_dimension, \
            f"Embedding should have dimension {expected_dimension}"
        assert all(isinstance(x, (int, float)) for x in embedding), \
            "All embedding values should be numeric"


# Feature: syllabusguard, Property 8: Retrieval Count Constraint
@given(
    question=st.text(min_size=1).filter(lambda x: x.strip()),
    num_chunks_in_db=st.integers(min_value=0, max_value=10),
    top_k=st.integers(min_value=1, max_value=5)
)
@settings(max_examples=100, deadline=None)
def test_property_8_retrieval_count_constraint(question, num_chunks_in_db, top_k):
    """
    Property 8: Retrieval Count Constraint
    
    For any question, the QA_Pipeline should retrieve at most top_k chunks 
    (or fewer if the database contains fewer than top_k chunks for that course).
    
    Validates: Requirements 2.2
    """
    # Mock ChromaDB collection
    mock_collection = Mock()
    
    # Create mock results based on num_chunks_in_db
    actual_returned = min(num_chunks_in_db, top_k)
    
    mock_results = {
        'documents': [['chunk text'] * actual_returned],
        'metadatas': [[{'page_number': i, 'course_id': 'test_course'} 
                       for i in range(actual_returned)]],
        'distances': [[0.5] * actual_returned],
        'ids': [[f'chunk_{i}' for i in range(actual_returned)]]
    }
    
    mock_collection.query.return_value = mock_results
    
    # Mock the embed_question method
    with patch.object(QAService, 'embed_question', return_value=[0.1] * 768):
        qa_service = QAService(api_key="test_key")
        qa_service.chroma_client = Mock()
        qa_service.chroma_client.get_collection.return_value = mock_collection
        
        # Retrieve chunks
        retrieved = qa_service.retrieve_context(
            question=question,
            course_id='test_course',
            limit=top_k
        )
        
        # Verify retrieval count constraint
        assert len(retrieved) <= top_k, \
            f"Should retrieve at most {top_k} chunks"
        assert len(retrieved) == actual_returned, \
            f"Should retrieve exactly {actual_returned} chunks (min of db size and top_k)"


# Feature: syllabusguard, Property 9: Average Similarity Calculation Correctness
@given(similarity_scores=st.lists(
    st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
    min_size=1,
    max_size=10
))
@settings(max_examples=100, deadline=None)
def test_property_9_average_similarity_calculation(similarity_scores):
    """
    Property 9: Average Similarity Calculation Correctness
    
    For any set of retrieved chunks with similarity scores, the calculated 
    average similarity should equal the arithmetic mean of all similarity scores.
    
    Validates: Requirements 2.3
    """
    from services.confidence import ConfidenceEngine
    
    confidence_engine = ConfidenceEngine()
    
    # Calculate confidence (which includes average similarity)
    confidence = confidence_engine.calculate_confidence(similarity_scores)
    
    # Calculate expected average
    expected_average = sum(similarity_scores) / len(similarity_scores)
    
    # Verify average similarity is correct
    assert abs(confidence.average_similarity - expected_average) < 1e-6, \
        f"Average similarity {confidence.average_similarity} should equal " \
        f"arithmetic mean {expected_average}"


# Feature: syllabusguard, Property 10: Context Grounding Constraint
@given(
    question=st.text(min_size=1).filter(lambda x: x.strip()),
    num_chunks=st.integers(min_value=1, max_value=5)
)
@settings(max_examples=50, deadline=None)
def test_property_10_context_grounding_constraint(question, num_chunks):
    """
    Property 10: Context Grounding Constraint
    
    For any question, the context sent to the LLM should contain only and 
    exactly the text from the retrieved chunks, with no additional information.
    
    Validates: Requirements 2.4
    """
    from models.data_models import RetrievedChunk
    
    # Create mock chunks with unique identifiable text
    chunks = [
        RetrievedChunk(
            text=f"UNIQUE_CHUNK_TEXT_{i}",
            page_number=i,
            similarity_score=0.8,
            chunk_id=f"chunk_{i}",
            metadata={'course_id': 'test'}
        )
        for i in range(num_chunks)
    ]
    
    # Mock Gemini API to capture the prompt
    captured_prompt = []
    
    def mock_generate(content, **kwargs):
        captured_prompt.append(content)
        mock_response = Mock()
        mock_response.text = "Test answer"
        return mock_response
    
    with patch('services.qa_service.genai') as mock_genai:
        mock_model = Mock()
        mock_model.generate_content = mock_generate
        mock_genai.GenerativeModel.return_value = mock_model
        
        qa_service = QAService(api_key="test_key")
        
        # Generate answer
        answer = qa_service.generate_answer(question, chunks, AnswerMode.FULL)
        
        # Verify prompt was captured
        assert len(captured_prompt) > 0, "Should have captured prompt"
        
        # Extract the user prompt (second element in the list)
        full_prompt = str(captured_prompt[0])
        
        # Verify all chunk texts are in the prompt
        for chunk in chunks:
            assert chunk.text in full_prompt, \
                f"Chunk text '{chunk.text}' should be in the prompt"
        
        # Verify no additional information was added
        # (This is a heuristic check - we verify that the prompt doesn't contain
        # common phrases that would indicate external knowledge injection)
        forbidden_phrases = [
            "based on my knowledge",
            "I know that",
            "from external sources",
            "according to general knowledge"
        ]
        for phrase in forbidden_phrases:
            assert phrase.lower() not in full_prompt.lower(), \
                f"Prompt should not contain '{phrase}'"


# Feature: syllabusguard, Property 11: Response Structure Completeness
@given(
    question=st.text(min_size=1).filter(lambda x: x.strip()),
    avg_similarity=st.floats(min_value=0.0, max_value=1.0, allow_nan=False)
)
@settings(max_examples=100, deadline=None)
def test_property_11_response_structure_completeness(question, avg_similarity):
    """
    Property 11: Response Structure Completeness
    
    For any answered question, the response should include answer text, 
    confidence level, and risk tag fields.
    
    Validates: Requirements 2.5
    """
    from models.data_models import RetrievedChunk
    
    # Create mock chunks
    chunks = [
        RetrievedChunk(
            text="Test chunk",
            page_number=1,
            similarity_score=avg_similarity,
            chunk_id="chunk_1",
            metadata={'course_id': 'test'}
        )
    ]
    
    # Mock all external dependencies
    with patch.object(QAService, 'retrieve_context', return_value=chunks), \
         patch.object(QAService, 'generate_answer', return_value="Test answer"):
        
        qa_service = QAService(api_key="test_key")
        qa_service.analytics_service = None  # Disable analytics for this test
        
        # Answer question
        result = qa_service.answer_question(
            question=question,
            course_id='test_course',
            mode=AnswerMode.FULL
        )
        
        # Verify response structure completeness
        assert hasattr(result, 'answer'), "Result should have 'answer' field"
        assert hasattr(result, 'confidence'), "Result should have 'confidence' field"
        assert hasattr(result, 'sources'), "Result should have 'sources' field"
        assert hasattr(result, 'refused'), "Result should have 'refused' field"
        
        # Verify confidence has required fields
        assert hasattr(result.confidence, 'level'), \
            "Confidence should have 'level' field"
        assert hasattr(result.confidence, 'risk_tag'), \
            "Confidence should have 'risk_tag' field"
        assert hasattr(result.confidence, 'average_similarity'), \
            "Confidence should have 'average_similarity' field"
        
        # Verify types
        assert isinstance(result.answer, str), "Answer should be a string"
        assert isinstance(result.confidence.level, ConfidenceLevel), \
            "Confidence level should be ConfidenceLevel enum"
        assert isinstance(result.confidence.risk_tag, RiskTag), \
            "Risk tag should be RiskTag enum"
        assert isinstance(result.refused, bool), "Refused should be boolean"


# Feature: syllabusguard, Property 29: Academic Integrity Mode Behavior
@given(
    question=st.text(min_size=1).filter(lambda x: x.strip()),
    mode=st.sampled_from([AnswerMode.FULL, AnswerMode.HINTS])
)
@settings(max_examples=50, deadline=None)
def test_property_29_academic_integrity_mode_behavior(question, mode):
    """
    Property 29: Academic Integrity Mode Behavior
    
    For any question:
    - In "hints" mode, the response should include page numbers and topic 
      references but not direct answers
    - In "full" mode, the response should include complete answers
    
    Validates: Requirements 12.1, 12.2, 12.3
    """
    from models.data_models import RetrievedChunk
    
    # Create mock chunks
    chunks = [
        RetrievedChunk(
            text="This is test content about data structures.",
            page_number=5,
            similarity_score=0.8,
            chunk_id="chunk_1",
            metadata={'course_id': 'test', 'topic': 'Data Structures'}
        )
    ]
    
    # Mock Gemini API
    def mock_generate(content, **kwargs):
        # Simulate different responses based on mode
        prompt_text = str(content)
        
        mock_response = Mock()
        if "hints" in prompt_text.lower() or "guidance" in prompt_text.lower():
            # HINTS mode response
            mock_response.text = (
                "Key topics to review: Data Structures\n"
                "Relevant pages: 5\n"
                "Guiding questions: What are the key characteristics?\n"
                "Where to look: Review the section on page 5"
            )
        else:
            # FULL mode response
            mock_response.text = "Data structures are organizational formats for data."
        
        return mock_response
    
    with patch('services.qa_service.genai') as mock_genai:
        mock_model = Mock()
        mock_model.generate_content = mock_generate
        mock_genai.GenerativeModel.return_value = mock_model
        
        qa_service = QAService(api_key="test_key")
        
        # Generate answer
        answer = qa_service.generate_answer(question, chunks, mode)
        
        # Verify mode-specific behavior
        if mode == AnswerMode.HINTS:
            # HINTS mode should include page numbers and guidance
            assert "page" in answer.lower() or "5" in answer, \
                "HINTS mode should include page numbers"
            assert any(keyword in answer.lower() for keyword in 
                      ["review", "look", "topics", "questions"]), \
                "HINTS mode should include guidance keywords"
        else:
            # FULL mode should provide direct answers
            assert len(answer) > 0, "FULL mode should provide an answer"
            # The answer should be substantive (not just guidance)
            assert not all(keyword in answer.lower() for keyword in 
                          ["review", "look at", "guiding questions"]), \
                "FULL mode should not be purely guidance"


# Feature: syllabusguard, Property 38: Retrieval Tenant Filtering
@given(
    question=st.text(min_size=1).filter(lambda x: x.strip()),
    course_id=st.text(min_size=1, max_size=20).filter(lambda x: x.strip()),
    institution_id=st.text(min_size=1, max_size=20).filter(lambda x: x.strip())
)
@settings(max_examples=100, deadline=None)
def test_property_38_retrieval_tenant_filtering(question, course_id, institution_id):
    """
    Property 38: Retrieval Tenant Filtering
    
    For any vector similarity search, the query should include a filter for 
    course_id to ensure only chunks from the correct course are retrieved.
    
    Validates: Requirements 16.2
    """
    # Mock ChromaDB collection
    mock_collection = Mock()
    mock_collection.query.return_value = {
        'documents': [[]],
        'metadatas': [[]],
        'distances': [[]],
        'ids': [[]]
    }
    
    # Mock the embed_question method
    with patch.object(QAService, 'embed_question', return_value=[0.1] * 768):
        qa_service = QAService(api_key="test_key")
        qa_service.chroma_client = Mock()
        qa_service.chroma_client.get_collection.return_value = mock_collection
        
        # Retrieve chunks with tenant filtering
        qa_service.retrieve_context(
            question=question,
            course_id=course_id,
            institution_id=institution_id,
            limit=5
        )
        
        # Verify the query was called with tenant filter
        assert mock_collection.query.called, "Query should have been called"
        
        call_kwargs = mock_collection.query.call_args[1]
        where_filter = call_kwargs.get('where', {})
        
        # Verify course_id filter is present
        assert 'course_id' in where_filter, \
            "Query should include course_id filter for tenant isolation"
        assert where_filter['course_id'] == course_id, \
            f"course_id filter should match {course_id}"
        
        # Verify institution_id filter is present when provided
        assert 'institution_id' in where_filter, \
            "Query should include institution_id filter for tenant isolation"
        assert where_filter['institution_id'] == institution_id, \
            f"institution_id filter should match {institution_id}"
