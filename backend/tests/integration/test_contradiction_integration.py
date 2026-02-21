"""
Integration test for contradiction detection in the indexing pipeline.

This test verifies that:
1. Contradiction detection runs automatically after PDF indexing
2. Contradictions are properly detected and flagged
3. Contradictions are stored in the database for faculty review
4. The IndexingResult includes contradiction information

Requirements: 9.1, 9.3
"""

import pytest
import os
from unittest.mock import MagicMock, patch
from services.indexing import IndexingService
from services.contradiction import ContradictionDetector, Contradiction
from models.data_models import ChunkWithEmbedding


@pytest.fixture
def mock_detector():
    """Create a mock contradiction detector"""
    detector = MagicMock(spec=ContradictionDetector)
    return detector


@pytest.fixture
def indexing_service_with_detector(mock_detector):
    """Create an IndexingService with a mock contradiction detector"""
    with patch("services.indexing.PyPDF2"), \
         patch("services.indexing.tiktoken"), \
         patch("services.indexing.genai"), \
         patch("services.indexing.chromadb"):
        
        service = IndexingService(
            api_key="test_api_key",
            contradiction_detector=mock_detector
        )
        
        # Mock the tokenizer
        service.tokenizer = MagicMock()
        service.chroma_client = MagicMock()
        
        return service


def test_contradiction_detection_runs_after_indexing(indexing_service_with_detector, mock_detector):
    """
    Test that contradiction detection runs automatically after chunks are indexed.
    
    Requirements: 9.1, 9.3
    """
    service = indexing_service_with_detector
    
    # Mock the PDF processing steps
    service.extract_text = MagicMock(return_value=[
        MagicMock(page_number=1, text="The exam is on Monday."),
        MagicMock(page_number=2, text="The exam is on Friday.")
    ])
    
    # Mock chunking to return 2 chunks
    service.tokenizer.encode.return_value = [1, 2, 3] * 100
    service.tokenizer.decode.return_value = "Chunk text"
    
    # Mock embeddings
    chunk1 = MagicMock(
        chunk_index=0,
        page_number=1,
        text="The exam is on Monday.",
        embedding=[0.9, 0.1, 0.0]
    )
    chunk2 = MagicMock(
        chunk_index=1,
        page_number=2,
        text="The exam is on Friday.",
        embedding=[0.95, 0.05, 0.0]
    )
    service.generate_embeddings = MagicMock(return_value=[chunk1, chunk2])
    
    # Mock storage
    service.store_chunks = MagicMock()
    
    # Mock contradiction detection to return one contradiction
    mock_contradiction = Contradiction(
        chunk1_id="chunk_1",
        chunk2_id="chunk_2",
        chunk1_text="The exam is on Monday.",
        chunk2_text="The exam is on Friday.",
        page1=1,
        page2=2,
        similarity_score=0.92,
        contradiction_confidence=0.95
    )
    mock_detector.detect_contradictions_in_chunks.return_value = [mock_contradiction]
    mock_detector.store_contradictions.return_value = 1
    
    # Process the PDF
    result = service.process_pdf(
        pdf_file=b"fake_pdf_content",
        subject_name="Computer Science 101",
        course_id="cs101",
        institution_id="test_university",
        check_contradictions=True
    )
    
    # Verify the result
    assert result.success is True
    assert result.chunk_count == 2
    
    # Verify contradiction detection was called
    mock_detector.detect_contradictions_in_chunks.assert_called_once()
    call_args = mock_detector.detect_contradictions_in_chunks.call_args
    assert call_args[0][0] == [chunk1, chunk2]  # chunks_with_embeddings
    assert call_args[0][1] == "cs101"  # course_id
    
    # Verify contradictions were stored
    mock_detector.store_contradictions.assert_called_once_with(
        [mock_contradiction],
        "cs101"
    )
    
    # Verify contradiction information is in the result
    assert len(result.contradictions) > 0
    assert any("1 contradictions" in msg for msg in result.contradictions)


def test_contradiction_detection_with_multiple_contradictions(indexing_service_with_detector, mock_detector):
    """
    Test that multiple contradictions are properly detected and flagged.
    
    Requirements: 9.1
    """
    service = indexing_service_with_detector
    
    # Mock the PDF processing steps
    service.extract_text = MagicMock(return_value=[
        MagicMock(page_number=1, text="Text 1"),
        MagicMock(page_number=2, text="Text 2"),
        MagicMock(page_number=3, text="Text 3")
    ])
    
    service.tokenizer.encode.return_value = [1, 2, 3] * 100
    service.tokenizer.decode.return_value = "Chunk text"
    
    # Mock 3 chunks
    chunks = [
        MagicMock(chunk_index=i, page_number=i+1, text=f"Text {i+1}", embedding=[0.9, 0.1, 0.0])
        for i in range(3)
    ]
    service.generate_embeddings = MagicMock(return_value=chunks)
    service.store_chunks = MagicMock()
    
    # Mock multiple contradictions
    contradictions = [
        Contradiction(
            chunk1_id=f"chunk_{i}",
            chunk2_id=f"chunk_{i+1}",
            chunk1_text=f"Text {i+1}",
            chunk2_text=f"Text {i+2}",
            page1=i+1,
            page2=i+2,
            similarity_score=0.9,
            contradiction_confidence=0.9
        )
        for i in range(2)
    ]
    mock_detector.detect_contradictions_in_chunks.return_value = contradictions
    mock_detector.store_contradictions.return_value = 2
    
    # Process the PDF
    result = service.process_pdf(
        pdf_file=b"fake_pdf_content",
        subject_name="Test Subject",
        course_id="test_course",
        institution_id="test_inst",
        check_contradictions=True
    )
    
    # Verify multiple contradictions were detected
    assert result.success is True
    assert len(result.contradictions) > 0
    assert any("2 contradictions" in msg for msg in result.contradictions)
    
    # Verify storage was called with all contradictions
    mock_detector.store_contradictions.assert_called_once_with(contradictions, "test_course")


def test_contradiction_detection_with_no_contradictions(indexing_service_with_detector, mock_detector):
    """
    Test that when no contradictions are found, the result reflects this.
    
    Requirements: 9.1
    """
    service = indexing_service_with_detector
    
    # Mock the PDF processing steps
    service.extract_text = MagicMock(return_value=[
        MagicMock(page_number=1, text="Consistent text 1"),
        MagicMock(page_number=2, text="Consistent text 2")
    ])
    
    service.tokenizer.encode.return_value = [1, 2, 3] * 100
    service.tokenizer.decode.return_value = "Chunk text"
    
    chunks = [
        MagicMock(chunk_index=i, page_number=i+1, text=f"Text {i+1}", embedding=[0.9, 0.1, 0.0])
        for i in range(2)
    ]
    service.generate_embeddings = MagicMock(return_value=chunks)
    service.store_chunks = MagicMock()
    
    # Mock no contradictions found
    mock_detector.detect_contradictions_in_chunks.return_value = []
    
    # Process the PDF
    result = service.process_pdf(
        pdf_file=b"fake_pdf_content",
        subject_name="Test Subject",
        course_id="test_course",
        institution_id="test_inst",
        check_contradictions=True
    )
    
    # Verify no contradictions were found
    assert result.success is True
    assert any("No contradictions detected" in msg for msg in result.contradictions)
    
    # Verify store_contradictions was not called (no contradictions to store)
    mock_detector.store_contradictions.assert_not_called()


def test_contradiction_detection_can_be_disabled(indexing_service_with_detector, mock_detector):
    """
    Test that contradiction detection can be disabled via check_contradictions parameter.
    
    Requirements: 9.3
    """
    service = indexing_service_with_detector
    
    # Mock the PDF processing steps
    service.extract_text = MagicMock(return_value=[
        MagicMock(page_number=1, text="Text 1")
    ])
    
    service.tokenizer.encode.return_value = [1, 2, 3] * 100
    service.tokenizer.decode.return_value = "Chunk text"
    
    chunks = [MagicMock(chunk_index=0, page_number=1, text="Text 1", embedding=[0.9, 0.1, 0.0])]
    service.generate_embeddings = MagicMock(return_value=chunks)
    service.store_chunks = MagicMock()
    
    # Process the PDF with contradiction detection disabled
    result = service.process_pdf(
        pdf_file=b"fake_pdf_content",
        subject_name="Test Subject",
        course_id="test_course",
        institution_id="test_inst",
        check_contradictions=False
    )
    
    # Verify contradiction detection was not called
    mock_detector.detect_contradictions_in_chunks.assert_not_called()
    mock_detector.store_contradictions.assert_not_called()
    
    # Verify result has no contradiction messages
    assert result.contradictions == []


def test_contradiction_detection_error_handling(indexing_service_with_detector, mock_detector):
    """
    Test that errors in contradiction detection don't break the indexing process.
    
    Requirements: 9.1
    """
    service = indexing_service_with_detector
    
    # Mock the PDF processing steps
    service.extract_text = MagicMock(return_value=[
        MagicMock(page_number=1, text="Text 1")
    ])
    
    service.tokenizer.encode.return_value = [1, 2, 3] * 100
    service.tokenizer.decode.return_value = "Chunk text"
    
    chunks = [MagicMock(chunk_index=0, page_number=1, text="Text 1", embedding=[0.9, 0.1, 0.0])]
    service.generate_embeddings = MagicMock(return_value=chunks)
    service.store_chunks = MagicMock()
    
    # Mock contradiction detection to raise an error
    mock_detector.detect_contradictions_in_chunks.side_effect = Exception("API error")
    
    # Process the PDF
    result = service.process_pdf(
        pdf_file=b"fake_pdf_content",
        subject_name="Test Subject",
        course_id="test_course",
        institution_id="test_inst",
        check_contradictions=True
    )
    
    # Verify indexing still succeeded despite contradiction detection error
    assert result.success is True
    assert result.chunk_count == 1
    
    # Verify error message is in contradictions list
    assert any("error" in msg.lower() for msg in result.contradictions)


def test_contradiction_detection_includes_page_numbers(indexing_service_with_detector, mock_detector):
    """
    Test that contradiction messages include page numbers for faculty review.
    
    Requirements: 9.1
    """
    service = indexing_service_with_detector
    
    # Mock the PDF processing steps
    service.extract_text = MagicMock(return_value=[
        MagicMock(page_number=5, text="Text 1"),
        MagicMock(page_number=12, text="Text 2")
    ])
    
    service.tokenizer.encode.return_value = [1, 2, 3] * 100
    service.tokenizer.decode.return_value = "Chunk text"
    
    chunks = [
        MagicMock(chunk_index=0, page_number=5, text="Text 1", embedding=[0.9, 0.1, 0.0]),
        MagicMock(chunk_index=1, page_number=12, text="Text 2", embedding=[0.95, 0.05, 0.0])
    ]
    service.generate_embeddings = MagicMock(return_value=chunks)
    service.store_chunks = MagicMock()
    
    # Mock contradiction with specific page numbers
    mock_contradiction = Contradiction(
        chunk1_id="chunk_1",
        chunk2_id="chunk_2",
        chunk1_text="Text 1",
        chunk2_text="Text 2",
        page1=5,
        page2=12,
        similarity_score=0.92,
        contradiction_confidence=0.95
    )
    mock_detector.detect_contradictions_in_chunks.return_value = [mock_contradiction]
    mock_detector.store_contradictions.return_value = 1
    
    # Process the PDF
    result = service.process_pdf(
        pdf_file=b"fake_pdf_content",
        subject_name="Test Subject",
        course_id="test_course",
        institution_id="test_inst",
        check_contradictions=True
    )
    
    # Verify page numbers are included in contradiction messages
    assert result.success is True
    contradiction_messages = " ".join(result.contradictions)
    assert "5" in contradiction_messages
    assert "12" in contradiction_messages
