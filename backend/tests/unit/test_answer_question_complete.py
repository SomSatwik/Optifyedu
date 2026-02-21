"""
Unit tests for the complete answer_question method (Task 6.7)

This test file verifies that the answer_question method correctly:
- Wires together embedding, retrieval, confidence calculation, and generation
- Returns AnswerResult with all required fields
- Handles refusals based on confidence
- Supports strict mode and normal mode
- Supports institution_id for tenant isolation
- Logs interactions to analytics service

Requirements: 2.5
"""

import pytest
from unittest.mock import MagicMock, patch
from services.qa_service import QAService
from models.data_models import (
    AnswerResult, RetrievedChunk, ConfidenceLevel, RiskTag, AnswerMode
)


@pytest.fixture
def mock_qa_service():
    """Create a QA service with mocked dependencies"""
    with patch("services.qa_service.genai"), \
         patch("services.qa_service.chromadb"):
        
        mock_analytics = MagicMock()
        service = QAService(api_key="fake", analytics_service=mock_analytics)
        service.chroma_client = MagicMock()
        return service


class TestAnswerQuestionComplete:
    """Test suite for complete answer_question method"""
    
    def test_complete_pipeline_high_confidence(self, mock_qa_service):
        """Test complete pipeline with high confidence answer"""
        # Mock retrieval with high similarity chunks
        with patch.object(mock_qa_service, 'retrieve_context') as mock_retrieve:
            mock_retrieve.return_value = [
                RetrievedChunk("Assignment due October 15", 3, 0.92, "id1", {"course_id": "cs101"}),
                RetrievedChunk("Late submissions not accepted", 3, 0.88, "id2", {"course_id": "cs101"})
            ]
            
            # Mock answer generation
            with patch.object(mock_qa_service, 'generate_answer') as mock_gen:
                mock_gen.return_value = "The assignment is due on October 15th (Page 3)."
                
                # Act
                result = mock_qa_service.answer_question(
                    question="When is the assignment due?",
                    course_id="cs101",
                    institution_id="uni123",
                    user_id="student456",
                    mode=AnswerMode.FULL,
                    strict_mode=False
                )
                
                # Assert - verify all required fields are present
                assert isinstance(result, AnswerResult)
                assert result.answer == "The assignment is due on October 15th (Page 3)."
                assert result.confidence.level == ConfidenceLevel.HIGH
                assert result.confidence.risk_tag == RiskTag.SOURCE_BACKED
                assert result.confidence.average_similarity == pytest.approx(0.90, abs=0.01)
                assert len(result.sources) == 2
                assert result.refused is False
                assert result.refusal_reason is None
                assert result.processing_time_ms >= 0  # May be 0 in mocked tests
                assert result.system_fingerprint == "syllabusguard-v1"
                
                # Verify retrieval was called with institution_id
                mock_retrieve.assert_called_once_with(
                    "When is the assignment due?",
                    "cs101",
                    institution_id="uni123"
                )
                
                # Verify generation was called with correct mode
                mock_gen.assert_called_once()
                assert mock_gen.call_args[0][2] == AnswerMode.FULL
                
                # Verify analytics logging
                mock_qa_service.analytics_service.log_question.assert_called_once()
    
    def test_complete_pipeline_medium_confidence_normal_mode(self, mock_qa_service):
        """Test that medium confidence answers are provided in normal mode"""
        with patch.object(mock_qa_service, 'retrieve_context') as mock_retrieve:
            # Medium confidence chunks (0.5 <= avg < 0.75)
            mock_retrieve.return_value = [
                RetrievedChunk("Some related content", 5, 0.65, "id1", {}),
                RetrievedChunk("Another related section", 6, 0.60, "id2", {})
            ]
            
            with patch.object(mock_qa_service, 'generate_answer') as mock_gen:
                mock_gen.return_value = "Based on the syllabus, here's what I found..."
                
                # Act - normal mode (strict_mode=False)
                result = mock_qa_service.answer_question(
                    question="What about grading?",
                    course_id="cs101",
                    mode=AnswerMode.FULL,
                    strict_mode=False
                )
                
                # Assert - should provide answer with medium confidence
                assert result.refused is False
                assert result.answer == "Based on the syllabus, here's what I found..."
                assert result.confidence.level == ConfidenceLevel.MEDIUM
                assert result.confidence.risk_tag == RiskTag.PARTIALLY_INFERRED
                assert len(result.sources) == 2
    
    def test_complete_pipeline_medium_confidence_strict_mode(self, mock_qa_service):
        """Test that medium confidence is refused in strict mode"""
        with patch.object(mock_qa_service, 'retrieve_context') as mock_retrieve:
            # Medium confidence chunks
            mock_retrieve.return_value = [
                RetrievedChunk("Some content", 5, 0.65, "id1", {})
            ]
            
            # Act - strict mode enabled
            result = mock_qa_service.answer_question(
                question="What about grading?",
                course_id="cs101",
                mode=AnswerMode.FULL,
                strict_mode=True
            )
            
            # Assert - should refuse with medium confidence in strict mode
            assert result.refused is True
            assert result.answer == ""
            assert result.confidence.level == ConfidenceLevel.MEDIUM
            assert result.confidence.risk_tag == RiskTag.PARTIALLY_INFERRED
            assert len(result.sources) == 0
            assert "cannot answer this question with high confidence" in result.refusal_reason
            assert "try rephrasing" in result.refusal_reason
            
            # Verify analytics logs refused questions
            mock_qa_service.analytics_service.log_question.assert_called_once()
    
    def test_complete_pipeline_low_confidence_refusal(self, mock_qa_service):
        """Test that low confidence questions are refused in both modes"""
        with patch.object(mock_qa_service, 'retrieve_context') as mock_retrieve:
            # Low confidence chunks (< 0.5)
            mock_retrieve.return_value = [
                RetrievedChunk("Unrelated content", 10, 0.35, "id1", {})
            ]
            
            # Act - normal mode
            result = mock_qa_service.answer_question(
                question="What is the meaning of life?",
                course_id="cs101",
                mode=AnswerMode.FULL,
                strict_mode=False
            )
            
            # Assert - should refuse with low confidence
            assert result.refused is True
            assert result.answer == ""
            assert result.confidence.level == ConfidenceLevel.LOW
            assert result.confidence.risk_tag == RiskTag.OUTSIDE_SYLLABUS
            assert len(result.sources) == 0
            assert "outside the scope" in result.refusal_reason
            assert result.processing_time_ms >= 0  # May be 0 in mocked tests
    
    def test_complete_pipeline_no_chunks_retrieved(self, mock_qa_service):
        """Test handling when no chunks are retrieved"""
        with patch.object(mock_qa_service, 'retrieve_context') as mock_retrieve:
            # No chunks retrieved
            mock_retrieve.return_value = []
            
            # Act
            result = mock_qa_service.answer_question(
                question="Random question",
                course_id="cs101",
                mode=AnswerMode.FULL,
                strict_mode=False
            )
            
            # Assert - should refuse with low confidence
            assert result.refused is True
            assert result.confidence.level == ConfidenceLevel.LOW
            assert result.confidence.average_similarity == 0.0
            assert len(result.sources) == 0
    
    def test_complete_pipeline_hints_mode(self, mock_qa_service):
        """Test complete pipeline with HINTS mode for academic integrity"""
        with patch.object(mock_qa_service, 'retrieve_context') as mock_retrieve:
            mock_retrieve.return_value = [
                RetrievedChunk("Assignment guidelines on page 5", 5, 0.85, "id1", {})
            ]
            
            with patch.object(mock_qa_service, 'generate_answer') as mock_gen:
                mock_gen.return_value = (
                    "- Key topics to review: Assignment guidelines\n"
                    "- Relevant pages: Page 5\n"
                    "- Where to look: Check the assignments section"
                )
                
                # Act - HINTS mode
                result = mock_qa_service.answer_question(
                    question="How do I submit assignments?",
                    course_id="cs101",
                    mode=AnswerMode.HINTS,
                    strict_mode=False
                )
                
                # Assert
                assert result.refused is False
                assert "Key topics to review" in result.answer
                assert "Relevant pages" in result.answer
                assert result.confidence.level == ConfidenceLevel.HIGH
                
                # Verify generate_answer was called with HINTS mode
                mock_gen.assert_called_once()
                assert mock_gen.call_args[0][2] == AnswerMode.HINTS
    
    def test_complete_pipeline_with_institution_id(self, mock_qa_service):
        """Test that institution_id is passed through for tenant isolation"""
        with patch.object(mock_qa_service, 'retrieve_context') as mock_retrieve:
            mock_retrieve.return_value = [
                RetrievedChunk("Content", 1, 0.9, "id1", {})
            ]
            
            with patch.object(mock_qa_service, 'generate_answer') as mock_gen:
                mock_gen.return_value = "Answer"
                
                # Act - with institution_id
                result = mock_qa_service.answer_question(
                    question="Test question",
                    course_id="cs101",
                    institution_id="harvard",
                    mode=AnswerMode.FULL,
                    strict_mode=False
                )
                
                # Assert - verify institution_id was passed to retrieve_context
                mock_retrieve.assert_called_once_with(
                    "Test question",
                    "cs101",
                    institution_id="harvard"
                )
    
    def test_complete_pipeline_without_analytics_service(self):
        """Test that pipeline works without analytics service"""
        with patch("services.qa_service.genai"), \
             patch("services.qa_service.chromadb"):
            
            # Create service without analytics
            service = QAService(api_key="fake", analytics_service=None)
            service.chroma_client = MagicMock()
            
            with patch.object(service, 'retrieve_context') as mock_retrieve:
                mock_retrieve.return_value = [
                    RetrievedChunk("Content", 1, 0.9, "id1", {})
                ]
                
                with patch.object(service, 'generate_answer') as mock_gen:
                    mock_gen.return_value = "Answer"
                    
                    # Act
                    result = service.answer_question(
                        question="Test",
                        course_id="cs101"
                    )
                    
                    # Assert - should work without analytics
                    assert result.answer == "Answer"
                    assert result.refused is False
    
    def test_answer_result_has_all_required_fields(self, mock_qa_service):
        """Test that AnswerResult contains all required fields from design doc"""
        with patch.object(mock_qa_service, 'retrieve_context') as mock_retrieve:
            mock_retrieve.return_value = [
                RetrievedChunk("Content", 1, 0.9, "id1", {"key": "value"})
            ]
            
            with patch.object(mock_qa_service, 'generate_answer') as mock_gen:
                mock_gen.return_value = "Generated answer"
                
                # Act
                result = mock_qa_service.answer_question(
                    question="Test question",
                    course_id="cs101"
                )
                
                # Assert - verify all required fields exist
                assert hasattr(result, 'answer')
                assert hasattr(result, 'confidence')
                assert hasattr(result, 'sources')
                assert hasattr(result, 'refused')
                assert hasattr(result, 'refusal_reason')
                assert hasattr(result, 'question_id')
                assert hasattr(result, 'processing_time_ms')
                assert hasattr(result, 'system_fingerprint')
                
                # Verify confidence has required fields
                assert hasattr(result.confidence, 'level')
                assert hasattr(result.confidence, 'average_similarity')
                assert hasattr(result.confidence, 'risk_tag')
                
                # Verify sources have required fields
                assert len(result.sources) > 0
                source = result.sources[0]
                assert hasattr(source, 'text')
                assert hasattr(source, 'page_number')
                assert hasattr(source, 'similarity_score')
                assert hasattr(source, 'chunk_id')
                assert hasattr(source, 'metadata')
    
    def test_processing_time_is_calculated(self, mock_qa_service):
        """Test that processing time is calculated and included"""
        with patch.object(mock_qa_service, 'retrieve_context') as mock_retrieve:
            mock_retrieve.return_value = [
                RetrievedChunk("Content", 1, 0.9, "id1", {})
            ]
            
            with patch.object(mock_qa_service, 'generate_answer') as mock_gen:
                mock_gen.return_value = "Answer"
                
                # Act
                result = mock_qa_service.answer_question(
                    question="Test",
                    course_id="cs101"
                )
                
                # Assert - processing time should be non-negative (may be 0 in mocked tests)
                assert result.processing_time_ms >= 0
                assert isinstance(result.processing_time_ms, float)
    
    def test_system_fingerprint_is_set(self, mock_qa_service):
        """Test that system fingerprint is set correctly"""
        with patch.object(mock_qa_service, 'retrieve_context') as mock_retrieve:
            mock_retrieve.return_value = [
                RetrievedChunk("Content", 1, 0.9, "id1", {})
            ]
            
            with patch.object(mock_qa_service, 'generate_answer') as mock_gen:
                mock_gen.return_value = "Answer"
                
                # Act
                result = mock_qa_service.answer_question(
                    question="Test",
                    course_id="cs101"
                )
                
                # Assert
                assert result.system_fingerprint == "syllabusguard-v1"
    
    def test_refusal_logs_to_analytics(self, mock_qa_service):
        """Test that refused questions are logged to analytics"""
        with patch.object(mock_qa_service, 'retrieve_context') as mock_retrieve:
            # Low confidence - will be refused
            mock_retrieve.return_value = [
                RetrievedChunk("Unrelated", 1, 0.3, "id1", {})
            ]
            
            # Act
            result = mock_qa_service.answer_question(
                question="Unrelated question",
                course_id="cs101"
            )
            
            # Assert - refused questions should be logged
            assert result.refused is True
            mock_qa_service.analytics_service.log_question.assert_called_once()
            
            # Verify the logged result is the refused result
            logged_result = mock_qa_service.analytics_service.log_question.call_args[0][0]
            assert logged_result.refused is True
            assert logged_result.refusal_reason is not None
