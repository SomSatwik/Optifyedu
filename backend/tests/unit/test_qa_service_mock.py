
import os
import pytest
from unittest.mock import MagicMock, patch, ANY
from services.qa_service import QAService
from models.data_models import (
    AnswerResult, RetrievedChunk, ConfidenceLevel, RiskTag, AnswerMode
)

@pytest.fixture
def mock_qa_service():
    with patch("services.qa_service.genai"), \
         patch("services.qa_service.chromadb"):
        
        # Mock Analytics Service
        mock_analytics = MagicMock()
        service = QAService(api_key="fake", analytics_service=mock_analytics)
        
        # Mock dependencies
        service.chroma_client = MagicMock()
        return service

def test_retrieve_context_mock(mock_qa_service):
    """Test retrieval logic with mocked ChromaDB"""
    # Setup mock collection
    collection = MagicMock()
    mock_qa_service.chroma_client.get_collection.return_value = collection
    
    # Mock query results
    collection.query.return_value = {
        'ids': [['id1', 'id2']],
        'documents': [['text1', 'text2']],
        'metadatas': [[{'page_number': 1}, {'page_number': 2}]],
        'distances': [[0.2, 0.4]] # Similarity = 1 - (distance/2) = 1 - 0.1 = 0.9, 1 - 0.2 = 0.8
    }
    
    # Mock embed_question method
    with patch.object(mock_qa_service, 'embed_question') as mock_embed:
        mock_embed.return_value = [0.1, 0.1]
        
        chunks = mock_qa_service.retrieve_context("question", "course1")
        
        assert len(chunks) == 2
        assert chunks[0].text == 'text1'
        assert chunks[0].similarity_score == 0.9 # 1 - (0.2/2) = 0.9
        assert chunks[1].page_number == 2
        assert chunks[1].similarity_score == 0.8 # 1 - (0.4/2) = 0.8

def test_answer_question_strict_refusal(mock_qa_service):
    """Test refusal in strict mode when confidence is low/medium"""
    # Mock retrieval to return low similarity chunks
    with patch.object(mock_qa_service, 'retrieve_context') as mock_retrieve:
        # Low confidence chunks (sim 0.4)
        mock_retrieve.return_value = [
            RetrievedChunk("text", 1, 0.4, "id", {})
        ]
        
        # Act
        result = mock_qa_service.answer_question(
            "question", "course1", mode=AnswerMode.FULL
        )
        
        # Assert
        assert result.confidence.level == ConfidenceLevel.LOW
        assert result.refused is True
        assert "cannot answer" in result.refusal_reason
        assert result.sources == []

def test_answer_question_success(mock_qa_service):
    """Test successful answer generation"""
    # Mock retrieval with high confidence
    with patch.object(mock_qa_service, 'retrieve_context') as mock_retrieve:
        mock_retrieve.return_value = [
            RetrievedChunk("text", 1, 0.9, "id", {})
        ]
        
        # Mock generation
        with patch.object(mock_qa_service, 'generate_answer') as mock_gen:
            mock_gen.return_value = "Generated Answer"
            
            result = mock_qa_service.answer_question(
                "question", "course1", mode=AnswerMode.FULL
            )
            
            assert result.answer == "Generated Answer"
            assert result.confidence.level == ConfidenceLevel.HIGH
            assert len(result.sources) == 1
            
            # Verify logging
            mock_qa_service.analytics_service.log_question.assert_called_once()


def test_embed_question_success():
    """Test successful question embedding generation"""
    with patch("services.qa_service.genai") as mock_genai:
        # Setup mock response
        mock_genai.embed_content.return_value = {
            'embedding': [0.1, 0.2, 0.3, 0.4]
        }
        
        service = QAService(api_key="test_key")
        
        # Act
        embedding = service.embed_question("What is the deadline?")
        
        # Assert
        assert embedding == [0.1, 0.2, 0.3, 0.4]
        mock_genai.embed_content.assert_called_once_with(
            model='models/text-embedding-004',
            content="What is the deadline?",
            task_type="retrieval_query"
        )


def test_embed_question_empty_string():
    """Test that empty question raises ValueError"""
    service = QAService(api_key="test_key")
    
    with pytest.raises(ValueError, match="Question cannot be empty"):
        service.embed_question("")


def test_embed_question_whitespace_only():
    """Test that whitespace-only question raises ValueError"""
    service = QAService(api_key="test_key")
    
    with pytest.raises(ValueError, match="Question cannot be empty"):
        service.embed_question("   \n\t  ")


def test_embed_question_strips_whitespace():
    """Test that question is stripped before embedding"""
    with patch("services.qa_service.genai") as mock_genai:
        mock_genai.embed_content.return_value = {
            'embedding': [0.1, 0.2]
        }
        
        service = QAService(api_key="test_key")
        
        # Act
        embedding = service.embed_question("  What is the deadline?  \n")
        
        # Assert - should be called with stripped version
        mock_genai.embed_content.assert_called_once_with(
            model='models/text-embedding-004',
            content="What is the deadline?",
            task_type="retrieval_query"
        )


def test_embed_question_no_genai():
    """Test that missing genai raises RuntimeError"""
    with patch("services.qa_service.genai", None):
        service = QAService(api_key="test_key")
        
        with pytest.raises(RuntimeError, match="Gemini API not available"):
            service.embed_question("test question")


def test_embed_question_no_api_key():
    """Test that missing API key raises RuntimeError"""
    with patch("services.qa_service.genai") as mock_genai:
        # Create service without API key
        with patch.dict(os.environ, {}, clear=True):
            service = QAService(api_key=None)
            
            with pytest.raises(RuntimeError, match="GEMINI_API_KEY not configured"):
                service.embed_question("test question")


def test_embed_question_invalid_response():
    """Test that invalid API response raises RuntimeError"""
    with patch("services.qa_service.genai") as mock_genai:
        # Return invalid response (no embedding)
        mock_genai.embed_content.return_value = {}
        
        service = QAService(api_key="test_key")
        
        with pytest.raises(RuntimeError, match="Invalid embedding response"):
            service.embed_question("test question")


def test_embed_question_api_failure():
    """Test that API failure raises RuntimeError"""
    with patch("services.qa_service.genai") as mock_genai:
        # Simulate API failure
        mock_genai.embed_content.side_effect = Exception("API Error")
        
        service = QAService(api_key="test_key")
        
        with pytest.raises(RuntimeError, match="Failed to generate question embedding"):
            service.embed_question("test question")


def test_generate_answer_full_mode():
    """Test answer generation in FULL mode with strict grounding"""
    with patch("services.qa_service.genai") as mock_genai:
        # Setup mock model
        mock_model = MagicMock()
        mock_response = MagicMock()
        mock_response.text = "The deadline is October 15th (Page 3)."
        mock_model.generate_content.return_value = mock_response
        mock_genai.GenerativeModel.return_value = mock_model
        
        service = QAService(api_key="test_key")
        
        # Create test chunks
        chunks = [
            RetrievedChunk("Assignment deadline is October 15th", 3, 0.9, "id1", {}),
            RetrievedChunk("Late submissions not accepted", 3, 0.85, "id2", {})
        ]
        
        # Act
        answer = service.generate_answer("What is the deadline?", chunks, AnswerMode.FULL)
        
        # Assert
        assert answer == "The deadline is October 15th (Page 3)."
        
        # Verify model was called with correct parameters
        mock_genai.GenerativeModel.assert_called_once_with('gemini-1.5-flash')
        
        # Verify generate_content was called
        call_args = mock_model.generate_content.call_args
        assert call_args is not None
        
        # Check that system prompt contains strict grounding instructions
        prompts = call_args[0][0]
        assert len(prompts) == 2
        system_prompt = prompts[0]
        user_prompt = prompts[1]
        
        assert "ONLY" in system_prompt
        assert "syllabus excerpts" in system_prompt
        assert "Do NOT hallucinate" in system_prompt
        assert "cite the page numbers" in system_prompt
        
        # Check that context contains the chunks
        assert "[Source from Page 3]" in user_prompt
        assert "Assignment deadline is October 15th" in user_prompt
        assert "Late submissions not accepted" in user_prompt
        
        # Verify generation config
        gen_config = call_args[1]['generation_config']
        assert gen_config['temperature'] == 0.1
        assert gen_config['max_output_tokens'] == 1024


def test_generate_answer_hints_mode():
    """Test answer generation in HINTS mode for academic integrity"""
    with patch("services.qa_service.genai") as mock_genai:
        # Setup mock model
        mock_model = MagicMock()
        mock_response = MagicMock()
        mock_response.text = (
            "- Key topics to review: Assignment deadlines\n"
            "- Relevant pages: Page 3\n"
            "- Guiding questions: What information about deadlines is on page 3?\n"
            "- Where to look: Check the assignments section"
        )
        mock_model.generate_content.return_value = mock_response
        mock_genai.GenerativeModel.return_value = mock_model
        
        service = QAService(api_key="test_key")
        
        # Create test chunks
        chunks = [
            RetrievedChunk("Assignment deadline is October 15th", 3, 0.9, "id1", {})
        ]
        
        # Act
        answer = service.generate_answer("What is the deadline?", chunks, AnswerMode.HINTS)
        
        # Assert
        assert "Key topics to review" in answer
        assert "Relevant pages" in answer
        assert "Guiding questions" in answer
        
        # Verify prompts contain hints-specific instructions
        call_args = mock_model.generate_content.call_args
        prompts = call_args[0][0]
        system_prompt = prompts[0]
        user_prompt = prompts[1]
        
        assert "guide students without giving direct answers" in system_prompt
        assert "Do NOT provide direct answers" in system_prompt
        assert "Relevant page numbers and topics" in system_prompt
        assert "Guiding questions" in system_prompt
        assert "Provide guidance and hints" in user_prompt


def test_generate_answer_no_chunks():
    """Test answer generation with no context chunks"""
    with patch("services.qa_service.genai"):
        service = QAService(api_key="test_key")
        
        # Act
        answer = service.generate_answer("What is the deadline?", [], AnswerMode.FULL)
        
        # Assert
        assert "No relevant information found" in answer


def test_generate_answer_no_genai():
    """Test answer generation when genai is not available"""
    with patch("services.qa_service.genai", None):
        service = QAService(api_key="test_key")
        
        chunks = [RetrievedChunk("text", 1, 0.9, "id", {})]
        
        # Act
        answer = service.generate_answer("question", chunks, AnswerMode.FULL)
        
        # Assert
        assert "Generative AI service not available" in answer


def test_generate_answer_api_error():
    """Test answer generation handles API errors gracefully"""
    with patch("services.qa_service.genai") as mock_genai:
        # Setup mock to raise exception
        mock_model = MagicMock()
        mock_model.generate_content.side_effect = Exception("API rate limit exceeded")
        mock_genai.GenerativeModel.return_value = mock_model
        
        service = QAService(api_key="test_key")
        
        chunks = [RetrievedChunk("text", 1, 0.9, "id", {})]
        
        # Act
        answer = service.generate_answer("question", chunks, AnswerMode.FULL)
        
        # Assert
        assert "Failed to generate answer" in answer
        assert "API rate limit exceeded" in answer


def test_generate_answer_empty_response():
    """Test answer generation handles empty API response"""
    with patch("services.qa_service.genai") as mock_genai:
        # Setup mock with empty response
        mock_model = MagicMock()
        mock_response = MagicMock()
        mock_response.text = ""
        mock_model.generate_content.return_value = mock_response
        mock_genai.GenerativeModel.return_value = mock_model
        
        service = QAService(api_key="test_key")
        
        chunks = [RetrievedChunk("text", 1, 0.9, "id", {})]
        
        # Act
        answer = service.generate_answer("question", chunks, AnswerMode.FULL)
        
        # Assert
        assert "Failed to generate answer" in answer
        assert "empty response" in answer


def test_generate_answer_context_only_from_chunks():
    """Test that context is built ONLY from retrieved chunks (strict grounding)"""
    with patch("services.qa_service.genai") as mock_genai:
        mock_model = MagicMock()
        mock_response = MagicMock()
        mock_response.text = "Answer"
        mock_model.generate_content.return_value = mock_response
        mock_genai.GenerativeModel.return_value = mock_model
        
        service = QAService(api_key="test_key")
        
        # Create chunks with specific content
        chunks = [
            RetrievedChunk("Chunk 1 content", 5, 0.9, "id1", {}),
            RetrievedChunk("Chunk 2 content", 7, 0.85, "id2", {})
        ]
        
        # Act
        service.generate_answer("question", chunks, AnswerMode.FULL)
        
        # Assert - verify context contains ONLY chunk content
        call_args = mock_model.generate_content.call_args
        user_prompt = call_args[0][0][1]
        
        # Should contain chunk content
        assert "Chunk 1 content" in user_prompt
        assert "Chunk 2 content" in user_prompt
        
        # Should contain page numbers
        assert "Page 5" in user_prompt
        assert "Page 7" in user_prompt
        
        # Should NOT contain any external information
        assert "Syllabus Excerpts:" in user_prompt


def test_generate_answer_strips_whitespace():
    """Test that generated answer is stripped of leading/trailing whitespace"""
    with patch("services.qa_service.genai") as mock_genai:
        mock_model = MagicMock()
        mock_response = MagicMock()
        mock_response.text = "  \n  Answer with whitespace  \n\n  "
        mock_model.generate_content.return_value = mock_response
        mock_genai.GenerativeModel.return_value = mock_model
        
        service = QAService(api_key="test_key")
        
        chunks = [RetrievedChunk("text", 1, 0.9, "id", {})]
        
        # Act
        answer = service.generate_answer("question", chunks, AnswerMode.FULL)
        
        # Assert
        assert answer == "Answer with whitespace"
        assert not answer.startswith(" ")
        assert not answer.endswith(" ")

