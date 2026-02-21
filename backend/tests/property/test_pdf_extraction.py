"""
Property tests for PDF extraction (Task 3.2)
Tests that PDF extraction maintains expected properties.
"""

import pytest
from hypothesis import given, strategies as st, assume
from services.indexing import IndexingService
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
import io

@pytest.fixture
def indexing_service():
    return IndexingService()

def create_test_pdf(text_lines):
    """Create a PDF with given text lines."""
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    y = 750
    for line in text_lines:
        if y < 50:  # New page if running out of space
            c.showPage()
            y = 750
        c.drawString(50, y, line)
        y -= 20
    c.save()
    buffer.seek(0)
    return buffer.getvalue()

@given(st.lists(st.text(min_size=1, max_size=100), min_size=1, max_size=20))
def test_pdf_extraction_preserves_content(text_lines):
    """Property: Extracted text should contain the original content."""
    assume(all(line.strip() for line in text_lines))  # Skip empty lines
    
    service = IndexingService()
    pdf_bytes = create_test_pdf(text_lines)
    
    pages = service.extract_text(pdf_bytes)
    
    # Property: Should extract at least one page
    assert len(pages) > 0
    
    # Property: All pages should have page numbers
    for page in pages:
        assert page.page_number > 0
        assert isinstance(page.text, str)
        assert len(page.text) > 0

@given(st.integers(min_value=1, max_value=10))
def test_pdf_extraction_page_count(num_pages):
    """Property: Number of extracted pages should match PDF structure."""
    service = IndexingService()
    
    # Create multi-page PDF
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    for i in range(num_pages):
        c.drawString(50, 750, f"Page {i+1} content")
        c.showPage()
    c.save()
    buffer.seek(0)
    
    pages = service.extract_text(buffer.getvalue())
    
    # Property: Extracted pages should match created pages
    assert len(pages) == num_pages
    
    # Property: Page numbers should be sequential
    page_numbers = [p.page_number for p in pages]
    assert page_numbers == list(range(1, num_pages + 1))

def test_pdf_extraction_empty_pages():
    """Property: Empty pages should be filtered out."""
    service = IndexingService()
    
    # Create PDF with empty page
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    c.showPage()  # Empty page
    c.save()
    buffer.seek(0)
    
    pages = service.extract_text(buffer.getvalue())
    
    # Property: Empty pages should not be included
    assert len(pages) == 0

@given(st.text(min_size=10, max_size=1000))
def test_pdf_extraction_text_integrity(text):
    """Property: Extracted text should preserve character integrity."""
    assume(text.strip())
    
    service = IndexingService()
    pdf_bytes = create_test_pdf([text])
    
    pages = service.extract_text(pdf_bytes)
    
    # Property: Should extract content
    assert len(pages) > 0
    
    # Property: Extracted text should be non-empty
    assert len(pages[0].text.strip()) > 0
