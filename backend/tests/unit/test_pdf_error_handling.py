"""
Unit tests for PDF extraction error handling (Task 3.1)
Tests error handling for corrupted PDFs, large files, and encrypted PDFs.
"""

import pytest
from unittest.mock import MagicMock, patch
from services.indexing import IndexingService
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
import io


def test_large_pdf_file_rejected():
    """Test that PDFs larger than 50MB are rejected."""
    service = IndexingService()
    
    # Create a PDF file larger than 50MB (just use a large byte string)
    large_pdf = b"%PDF-1.4" + b"x" * (51 * 1024 * 1024)
    
    with pytest.raises(ValueError, match="PDF file too large"):
        service.extract_text(large_pdf)


@patch("services.indexing.PyPDF2")
def test_encrypted_pdf_rejected(mock_pypdf):
    """Test that encrypted PDFs are rejected with appropriate message."""
    service = IndexingService()
    
    # Mock encrypted PDF
    mock_reader = MagicMock()
    mock_reader.is_encrypted = True
    mock_pypdf.PdfReader.return_value = mock_reader
    
    with pytest.raises(ValueError, match="password-protected"):
        service.extract_text(b"%PDF-1.4...")


@patch("services.indexing.PyPDF2")
def test_corrupted_pdf_error_message(mock_pypdf):
    """Test that corrupted PDFs return appropriate error message."""
    service = IndexingService()
    
    # Mock PDF read error
    mock_pypdf.PdfReader.side_effect = Exception("Invalid PDF structure")
    
    with pytest.raises(ValueError, match="Unable to process PDF"):
        service.extract_text(b"%PDF-1.4...")


def test_scanned_pdf_detection():
    """Test that PDFs with very little text are detected as scanned."""
    service = IndexingService()
    
    # Create a PDF with multiple pages but minimal text
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    
    # Create 5 pages with just 1 character each (avg 1 char per page < 5 threshold)
    for i in range(5):
        c.drawString(50, 750, "x")
        c.showPage()
    
    c.save()
    buffer.seek(0)
    
    with pytest.raises(ValueError, match="scanned"):
        service.extract_text(buffer.getvalue())


def test_empty_pdf_with_no_pages():
    """Test that completely empty PDFs are handled."""
    service = IndexingService()
    
    # This would be a malformed PDF, but we should handle it gracefully
    # In practice, PyPDF2 would raise an exception for truly empty files
    with patch("services.indexing.PyPDF2") as mock_pypdf:
        mock_reader = MagicMock()
        mock_reader.is_encrypted = False
        mock_reader.pages = []
        mock_pypdf.PdfReader.return_value = mock_reader
        
        with pytest.raises(ValueError, match="corrupted or empty"):
            service.extract_text(b"%PDF-1.4...")


def test_pdf_with_some_unreadable_pages():
    """Test that PDFs with some unreadable pages still extract readable pages."""
    service = IndexingService()
    
    with patch("services.indexing.PyPDF2") as mock_pypdf:
        mock_reader = MagicMock()
        mock_reader.is_encrypted = False
        
        # Create 3 pages: 2 readable, 1 that throws error
        page1 = MagicMock()
        page1.extract_text.return_value = "Page 1 content with enough text"
        
        page2 = MagicMock()
        page2.extract_text.side_effect = Exception("Page corrupted")
        
        page3 = MagicMock()
        page3.extract_text.return_value = "Page 3 content with enough text"
        
        mock_reader.pages = [page1, page2, page3]
        mock_pypdf.PdfReader.return_value = mock_reader
        
        pages = service.extract_text(b"%PDF-1.4...")
        
        # Should extract 2 pages (page 2 failed)
        assert len(pages) == 2
        assert pages[0].page_number == 1
        assert pages[1].page_number == 3


def test_valid_pdf_extraction_success():
    """Test that valid PDFs are extracted successfully."""
    service = IndexingService()
    
    # Create a valid PDF with sufficient content
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    c.drawString(50, 750, "This is page 1 with sufficient content for testing")
    c.showPage()
    c.drawString(50, 750, "This is page 2 with more content")
    c.showPage()
    c.save()
    buffer.seek(0)
    
    pages = service.extract_text(buffer.getvalue())
    
    assert len(pages) == 2
    assert pages[0].page_number == 1
    assert pages[1].page_number == 2
    assert len(pages[0].text) > 0
    assert len(pages[1].text) > 0
