"""
Unit tests for contradiction detection algorithm.

Tests the implementation of task 9.1:
- Compare chunks with high semantic similarity (>0.85)
- Use Gemini to analyze if similar chunks contradict
- Store flagged contradictions in PostgreSQL
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
import uuid
from services.contradiction import ContradictionDetector, ContradictionResult, Contradiction
from models.data_models import ChunkWithEmbedding


@pytest.fixture
def mock_genai():
    """Mock the Gemini API"""
    with patch('services.contradiction.genai') as mock:
        yield mock


@pytest.fixture
def mock_psycopg2():
    """Mock psycopg2 for database operations"""
    with patch('services.contradiction.psycopg2') as mock:
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value = mock_cursor
        mock.connect.return_value = mock_conn
        yield mock


@pytest.fixture
def detector():
    """Create a contradiction detector instance"""
    return ContradictionDetector(
        api_key="test_key",
        database_url="postgresql://test:test@localhost/test"
    )


def test_calculate_similarity_identical_vectors(detector):
    """Test similarity calculation with identical vectors"""
    vec1 = [1.0, 0.0, 0.0]
    vec2 = [1.0, 0.0, 0.0]
    
    similarity = detector.calculate_similarity(vec1, vec2)
    
    assert similarity == pytest.approx(1.0, abs=0.01)


def test_calculate_similarity_orthogonal_vectors(detector):
    """Test similarity calculation with orthogonal vectors"""
    vec1 = [1.0, 0.0, 0.0]
    vec2 = [0.0, 1.0, 0.0]
    
    similarity = detector.calculate_similarity(vec1, vec2)
    
    assert similarity == pytest.approx(0.0, abs=0.01)


def test_calculate_similarity_opposite_vectors(detector):
    """Test similarity calculation with opposite vectors"""
    vec1 = [1.0, 0.0, 0.0]
    vec2 = [-1.0, 0.0, 0.0]
    
    similarity = detector.calculate_similarity(vec1, vec2)
    
    # Cosine similarity of opposite vectors is -1, but we clamp to [0, 1]
    assert similarity == pytest.approx(0.0, abs=0.01)


def test_calculate_similarity_high_similarity(detector):
    """Test similarity calculation with highly similar vectors"""
    vec1 = [0.9, 0.1, 0.0]
    vec2 = [0.95, 0.05, 0.0]
    
    similarity = detector.calculate_similarity(vec1, vec2)
    
    # Should be high similarity (> 0.85)
    assert similarity > 0.85


def test_detect_contradiction_yes(detector, mock_genai):
    """Test detecting a contradiction when Gemini says YES"""
    mock_model = MagicMock()
    mock_response = MagicMock()
    mock_response.text = "YES, these statements contradict each other because..."
    mock_model.generate_content.return_value = mock_response
    mock_genai.GenerativeModel.return_value = mock_model
    
    result = detector.detect_contradiction(
        "The exam is on Monday",
        "The exam is on Friday"
    )
    
    assert result.has_contradiction is True
    assert result.confidence == 1.0
    assert "YES" in result.explanation


def test_detect_contradiction_no(detector, mock_genai):
    """Test detecting no contradiction when Gemini says NO"""
    mock_model = MagicMock()
    mock_response = MagicMock()
    mock_response.text = "NO, these statements do not contradict each other..."
    mock_model.generate_content.return_value = mock_response
    mock_genai.GenerativeModel.return_value = mock_model
    
    result = detector.detect_contradiction(
        "The exam is on Monday",
        "The exam is at 10 AM"
    )
    
    assert result.has_contradiction is False
    assert result.confidence == 0.0


def test_detect_contradictions_in_chunks_high_similarity(detector, mock_genai):
    """Test detecting contradictions in chunks with high semantic similarity"""
    # Create mock chunks with high similarity embeddings
    chunk1 = ChunkWithEmbedding(
        text="The deadline is Monday",
        page_number=1,
        chunk_index=0,
        subject_name="Test",
        course_id="test_course",
        institution_id="test_inst",
        embedding=[0.9, 0.1, 0.0]
    )
    
    chunk2 = ChunkWithEmbedding(
        text="The deadline is Friday",
        page_number=2,
        chunk_index=1,
        subject_name="Test",
        course_id="test_course",
        institution_id="test_inst",
        embedding=[0.95, 0.05, 0.0]  # High similarity to chunk1
    )
    
    # Mock Gemini to detect contradiction
    mock_model = MagicMock()
    mock_response = MagicMock()
    mock_response.text = "YES, these contradict"
    mock_model.generate_content.return_value = mock_response
    mock_genai.GenerativeModel.return_value = mock_model
    
    contradictions = detector.detect_contradictions_in_chunks(
        [chunk1, chunk2],
        course_id="test_course",
        similarity_threshold=0.85
    )
    
    assert len(contradictions) == 1
    assert contradictions[0].page1 == 1
    assert contradictions[0].page2 == 2
    assert contradictions[0].similarity_score > 0.85


def test_detect_contradictions_in_chunks_low_similarity(detector, mock_genai):
    """Test that chunks with low similarity are not checked for contradictions"""
    # Create mock chunks with low similarity embeddings
    chunk1 = ChunkWithEmbedding(
        text="The deadline is Monday",
        page_number=1,
        chunk_index=0,
        subject_name="Test",
        course_id="test_course",
        institution_id="test_inst",
        embedding=[1.0, 0.0, 0.0]
    )
    
    chunk2 = ChunkWithEmbedding(
        text="The weather is sunny",
        page_number=2,
        chunk_index=1,
        subject_name="Test",
        course_id="test_course",
        institution_id="test_inst",
        embedding=[0.0, 1.0, 0.0]  # Orthogonal - low similarity
    )
    
    contradictions = detector.detect_contradictions_in_chunks(
        [chunk1, chunk2],
        course_id="test_course",
        similarity_threshold=0.85
    )
    
    # Should not detect any contradictions because similarity is too low
    assert len(contradictions) == 0
    # Gemini should not have been called
    mock_genai.GenerativeModel.assert_not_called()


def test_detect_contradictions_symmetry(detector, mock_genai):
    """Test that (A, B) and (B, A) are treated as the same contradiction"""
    chunk1 = ChunkWithEmbedding(
        text="Text A",
        page_number=1,
        chunk_index=0,
        subject_name="Test",
        course_id="test_course",
        institution_id="test_inst",
        embedding=[0.9, 0.1, 0.0]
    )
    
    chunk2 = ChunkWithEmbedding(
        text="Text B",
        page_number=2,
        chunk_index=1,
        subject_name="Test",
        course_id="test_course",
        institution_id="test_inst",
        embedding=[0.95, 0.05, 0.0]
    )
    
    # Mock Gemini
    mock_model = MagicMock()
    mock_response = MagicMock()
    mock_response.text = "YES, contradiction"
    mock_model.generate_content.return_value = mock_response
    mock_genai.GenerativeModel.return_value = mock_model
    
    contradictions = detector.detect_contradictions_in_chunks(
        [chunk1, chunk2],
        course_id="test_course",
        similarity_threshold=0.85
    )
    
    # Should only detect one contradiction, not two
    assert len(contradictions) == 1


def test_store_contradictions_success(detector, mock_psycopg2):
    """Test successfully storing contradictions in PostgreSQL"""
    contradictions = [
        Contradiction(
            chunk1_id="chunk1",
            chunk2_id="chunk2",
            chunk1_text="Text A",
            chunk2_text="Text B",
            page1=1,
            page2=2,
            similarity_score=0.9,
            contradiction_confidence=1.0
        )
    ]
    
    stored_count = detector.store_contradictions(contradictions, "test_course")
    
    assert stored_count == 1
    # Verify database insert was called
    mock_psycopg2.connect.assert_called_once()


def test_store_contradictions_empty_list(detector, mock_psycopg2):
    """Test storing empty list of contradictions"""
    stored_count = detector.store_contradictions([], "test_course")
    
    assert stored_count == 0
    # Database should not be called
    mock_psycopg2.connect.assert_not_called()


def test_store_contradictions_multiple(detector, mock_psycopg2):
    """Test storing multiple contradictions"""
    contradictions = [
        Contradiction(
            chunk1_id=f"chunk{i}",
            chunk2_id=f"chunk{i+1}",
            chunk1_text=f"Text {i}",
            chunk2_text=f"Text {i+1}",
            page1=i,
            page2=i+1,
            similarity_score=0.9,
            contradiction_confidence=1.0
        )
        for i in range(3)
    ]
    
    stored_count = detector.store_contradictions(contradictions, "test_course")
    
    assert stored_count == 3


def test_store_contradictions_database_error(detector, mock_psycopg2):
    """Test handling database errors when storing contradictions"""
    mock_psycopg2.connect.side_effect = Exception("Database error")
    
    contradictions = [
        Contradiction(
            chunk1_id="chunk1",
            chunk2_id="chunk2",
            chunk1_text="Text A",
            chunk2_text="Text B",
            page1=1,
            page2=2,
            similarity_score=0.9,
            contradiction_confidence=1.0
        )
    ]
    
    stored_count = detector.store_contradictions(contradictions, "test_course")
    
    # Should return 0 on error
    assert stored_count == 0
