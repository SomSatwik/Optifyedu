
import pytest
from unittest.mock import MagicMock, patch
from services.indexing import IndexingService
from services.contradiction import ContradictionDetector, ContradictionResult

@pytest.fixture
def mock_indexing_service():
    with patch("services.indexing.PyPDF2"), \
         patch("services.indexing.tiktoken"), \
         patch("services.indexing.genai"), \
         patch("services.indexing.chromadb"):
        
        mock_detector = MagicMock(spec=ContradictionDetector)
        service = IndexingService(api_key="fake", contradiction_detector=mock_detector)
        service.tokenizer = MagicMock()
        service.chroma_client = MagicMock()
        return service

def test_process_pdf_with_contradictions(mock_indexing_service):
    # Mock extract_text to return some pages
    mock_indexing_service.extract_text = MagicMock(return_value=[
        MagicMock(text="Visual Basic is a language."),
        MagicMock(text="Visual Basic is NOT a language.")
    ])
    
    # Mock tokenization (chunking) to return 2 chunks
    mock_indexing_service.tokenizer.encode.return_value = [1, 2, 3] * 100
    mock_indexing_service.tokenizer.decode.return_value = "Chunk text"

    # Mock embeddings
    mock_indexing_service.generate_embeddings = MagicMock(return_value=[
        MagicMock(chunk_index=0, page_number=1, text="Chunk A"),
        MagicMock(chunk_index=1, page_number=2, text="Chunk B")
    ])
    
    # Mock store
    mock_indexing_service.store_chunks = MagicMock()
    
    # Mock detection
    mock_indexing_service.contradiction_detector.detect_contradiction.return_value = ContradictionResult(
        has_contradiction=True,
        explanation="Contradiction found"
    )

    # Call process_pdf
    result = mock_indexing_service.process_pdf(
        pdf_file=b"fake",
        subject_name="Sub",
        course_id="123",
        institution_id="Inst",
        check_contradictions=True
    )
    
    assert result.success is True
    # Should have called detect_contradiction at least once (for 2 chunks, 1 pair)
    mock_indexing_service.contradiction_detector.detect_contradiction.assert_called()
    assert len(result.contradictions) > 0
    assert "Contradiction found" in result.contradictions[0]

def test_process_pdf_without_contradictions(mock_indexing_service):
    # Same setup but check_contradictions=False
    mock_indexing_service.extract_text = MagicMock(return_value=[
        MagicMock(text="A"), MagicMock(text="B")
    ])
    mock_indexing_service.tokenizer.encode.return_value = [1]
    mock_indexing_service.tokenizer.decode.return_value = "Text"
    mock_indexing_service.generate_embeddings = MagicMock(return_value=[MagicMock(), MagicMock()])
    mock_indexing_service.store_chunks = MagicMock()
    
    result = mock_indexing_service.process_pdf(
        pdf_file=b"fake",
        subject_name="Sub",
        course_id="123",
        institution_id="Inst",
        check_contradictions=False
    )
    
    assert result.success is True
    mock_indexing_service.contradiction_detector.detect_contradiction.assert_not_called()
    assert result.contradictions == []
