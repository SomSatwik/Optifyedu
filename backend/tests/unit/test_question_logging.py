"""
Unit tests for question logging to PostgreSQL.

Tests the analytics service's ability to log questions, answers, confidence scores,
risk tags, and all retrieved chunk references to PostgreSQL.
"""
import pytest
from unittest.mock import Mock, MagicMock, patch, call
from datetime import datetime
from services.analytics import AnalyticsService
from models.data_models import (
    AnswerResult, ConfidenceScore, RetrievedChunk,
    ConfidenceLevel, RiskTag
)


@pytest.fixture
def mock_db_connection():
    """Create a mock database connection."""
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    return mock_conn, mock_cursor


@pytest.fixture
def analytics_service():
    """Create analytics service instance with mocked connection."""
    with patch('services.analytics.psycopg2.connect') as mock_connect:
        service = AnalyticsService(database_url="postgresql://test:test@localhost/test")
        service._mock_connect = mock_connect
        return service


@pytest.fixture
def sample_answer_result():
    """Create a sample answer result for testing."""
    sources = [
        RetrievedChunk(
            text="This is chunk 1 from page 5",
            page_number=5,
            similarity_score=0.85,
            chunk_id="chunk_1",
            metadata={"topic": "Introduction"}
        ),
        RetrievedChunk(
            text="This is chunk 2 from page 7",
            page_number=7,
            similarity_score=0.78,
            chunk_id="chunk_2",
            metadata={"topic": "Methods"}
        ),
        RetrievedChunk(
            text="This is chunk 3 from page 5",
            page_number=5,
            similarity_score=0.72,
            chunk_id="chunk_3",
            metadata={"topic": "Introduction"}
        )
    ]
    
    confidence = ConfidenceScore(
        level=ConfidenceLevel.HIGH,
        average_similarity=0.783,
        risk_tag=RiskTag.SOURCE_BACKED
    )
    
    return AnswerResult(
        answer="This is a test answer based on the syllabus.",
        confidence=confidence,
        sources=sources,
        refused=False,
        refusal_reason=None,
        processing_time_ms=150.5
    )


@pytest.fixture
def sample_refused_result():
    """Create a sample refused answer result for testing."""
    sources = [
        RetrievedChunk(
            text="Low similarity chunk",
            page_number=10,
            similarity_score=0.35,
            chunk_id="chunk_low",
            metadata={"topic": "Unrelated"}
        )
    ]
    
    confidence = ConfidenceScore(
        level=ConfidenceLevel.LOW,
        average_similarity=0.35,
        risk_tag=RiskTag.OUTSIDE_SYLLABUS
    )
    
    return AnswerResult(
        answer="I cannot answer this based on the syllabus.",
        confidence=confidence,
        sources=sources,
        refused=True,
        refusal_reason="Question is outside syllabus scope",
        processing_time_ms=80.2
    )


@patch('services.analytics.psycopg2.connect')
def test_log_question_success(mock_connect, sample_answer_result):
    """Test successful question logging to PostgreSQL."""
    # Setup mock
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    mock_connect.return_value = mock_conn
    
    # Create service and log question
    service = AnalyticsService(database_url="postgresql://test:test@localhost/test")
    course_id = "test-course-123"
    user_id = "test-user-456"
    question = "What is the course schedule?"
    
    question_id = service.log_question(
        result=sample_answer_result,
        course_id=course_id,
        user_id=user_id,
        question=question,
        grounding_validated=True
    )
    
    # Verify question_id was returned
    assert question_id is not None
    assert isinstance(question_id, str)
    
    # Verify database calls
    assert mock_cursor.execute.call_count == 4  # 1 for question + 3 for sources
    
    # Check question insert
    first_call = mock_cursor.execute.call_args_list[0]
    assert "INSERT INTO questions" in first_call[0][0]
    assert first_call[0][1][1] == course_id
    assert first_call[0][1][2] == user_id
    assert first_call[0][1][3] == question
    assert first_call[0][1][4] == sample_answer_result.answer
    assert first_call[0][1][5] == 'high'
    assert abs(first_call[0][1][6] - 0.783) < 0.001
    assert first_call[0][1][7] == 'SOURCE_BACKED'
    assert first_call[0][1][8] is False
    
    # Check source inserts
    for i in range(1, 4):
        source_call = mock_cursor.execute.call_args_list[i]
        assert "INSERT INTO question_sources" in source_call[0][0]
    
    # Verify commit was called
    mock_conn.commit.assert_called_once()
    mock_conn.close.assert_called_once()


@patch('services.analytics.psycopg2.connect')
def test_log_refused_question(mock_connect, sample_refused_result):
    """Test logging a refused question."""
    # Setup mock
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    mock_connect.return_value = mock_conn
    
    # Create service and log question
    service = AnalyticsService(database_url="postgresql://test:test@localhost/test")
    course_id = "test-course-789"
    user_id = "test-user-012"
    question = "What is the meaning of life?"
    
    question_id = service.log_question(
        result=sample_refused_result,
        course_id=course_id,
        user_id=user_id,
        question=question,
        grounding_validated=True
    )
    
    assert question_id is not None
    
    # Verify question insert with refused=True
    first_call = mock_cursor.execute.call_args_list[0]
    assert first_call[0][1][8] is True  # refused
    assert first_call[0][1][9] == "Question is outside syllabus scope"  # refusal_reason
    assert first_call[0][1][5] == 'low'  # confidence_level
    assert first_call[0][1][7] == 'OUTSIDE_SYLLABUS'  # risk_tag
    
    # Verify source was still logged (1 question + 1 source = 2 calls)
    assert mock_cursor.execute.call_count == 2
    
    mock_conn.commit.assert_called_once()


@patch('services.analytics.psycopg2.connect')
def test_log_question_with_no_sources(mock_connect):
    """Test logging a question with no retrieved sources."""
    # Setup mock
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    mock_connect.return_value = mock_conn
    
    # Create result with no sources
    confidence = ConfidenceScore(
        level=ConfidenceLevel.LOW,
        average_similarity=0.0,
        risk_tag=RiskTag.OUTSIDE_SYLLABUS
    )
    
    result = AnswerResult(
        answer="No relevant information found.",
        confidence=confidence,
        sources=[],  # No sources
        refused=True,
        refusal_reason="No relevant syllabus content found"
    )
    
    service = AnalyticsService(database_url="postgresql://test:test@localhost/test")
    question_id = service.log_question(
        result=result,
        course_id="test-course-empty",
        user_id="test-user-empty",
        question="Completely unrelated question"
    )
    
    assert question_id is not None
    
    # Verify only question was inserted (no sources)
    assert mock_cursor.execute.call_count == 1
    assert "INSERT INTO questions" in mock_cursor.execute.call_args_list[0][0][0]
    
    mock_conn.commit.assert_called_once()


@patch('services.analytics.psycopg2.connect')
def test_log_question_stores_all_chunk_references(mock_connect):
    """Test that all retrieved chunk references are stored."""
    # Setup mock
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    mock_connect.return_value = mock_conn
    
    # Create result with 5 sources
    sources = [
        RetrievedChunk(
            text=f"Chunk {i} text",
            page_number=i + 1,
            similarity_score=0.9 - (i * 0.1),
            chunk_id=f"chunk_{i}",
            metadata={"index": i}
        )
        for i in range(5)
    ]
    
    confidence = ConfidenceScore(
        level=ConfidenceLevel.HIGH,
        average_similarity=0.7,
        risk_tag=RiskTag.SOURCE_BACKED
    )
    
    result = AnswerResult(
        answer="Answer based on 5 chunks",
        confidence=confidence,
        sources=sources,
        refused=False
    )
    
    service = AnalyticsService(database_url="postgresql://test:test@localhost/test")
    question_id = service.log_question(
        result=result,
        course_id="test-course",
        user_id="test-user",
        question="Test question"
    )
    
    # Verify all 5 sources were inserted (1 question + 5 sources = 6 calls)
    assert mock_cursor.execute.call_count == 6
    
    # Verify each source insert
    for i in range(1, 6):
        source_call = mock_cursor.execute.call_args_list[i]
        assert "INSERT INTO question_sources" in source_call[0][0]
        # Verify chunk_id matches
        assert source_call[0][1][2] == f"chunk_{i-1}"
    
    mock_conn.commit.assert_called_once()


@patch('services.analytics.psycopg2.connect')
def test_log_question_includes_confidence_and_risk_tag(mock_connect, sample_answer_result):
    """Test that confidence level and risk tag are properly stored."""
    # Setup mock
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    mock_connect.return_value = mock_conn
    
    service = AnalyticsService(database_url="postgresql://test:test@localhost/test")
    question_id = service.log_question(
        result=sample_answer_result,
        course_id="test-course",
        user_id="test-user",
        question="Test question"
    )
    
    # Verify confidence and risk tag in question insert
    first_call = mock_cursor.execute.call_args_list[0]
    assert first_call[0][1][5] == sample_answer_result.confidence.level.value
    assert first_call[0][1][7] == sample_answer_result.confidence.risk_tag.value
    assert abs(first_call[0][1][6] - sample_answer_result.confidence.average_similarity) < 0.001
    
    mock_conn.commit.assert_called_once()


@patch('services.analytics.psycopg2.connect')
def test_log_question_error_handling(mock_connect):
    """Test error handling when database operation fails."""
    # Setup mock to raise exception
    mock_connect.side_effect = Exception("Database connection failed")
    
    service = AnalyticsService(database_url="postgresql://test:test@localhost/test")
    
    confidence = ConfidenceScore(
        level=ConfidenceLevel.HIGH,
        average_similarity=0.8,
        risk_tag=RiskTag.SOURCE_BACKED
    )
    
    result = AnswerResult(
        answer="Test answer",
        confidence=confidence,
        sources=[],
        refused=False
    )
    
    # Should return None on error
    question_id = service.log_question(
        result=result,
        course_id="test-course",
        user_id="test-user",
        question="Test question"
    )
    
    assert question_id is None

