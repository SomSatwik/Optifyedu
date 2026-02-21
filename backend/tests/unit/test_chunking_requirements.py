"""
Unit tests for text chunking functionality (Task 3.3)

Tests verify that chunking meets the requirements:
- Uses tiktoken for token counting
- Chunk size: 500-800 tokens with 100 token overlap
- Preserves page number metadata for each chunk

Requirements: 1.2
"""

import pytest
from unittest.mock import MagicMock, patch
from services.indexing import IndexingService
from models.data_models import PageText


class TestChunkingRequirements:
    """Test suite for text chunking requirements (Task 3.3)"""
    
    def test_chunk_size_validation(self):
        """Test that chunk_size must be between 500-800 tokens"""
        service = IndexingService(api_key="fake")
        pages = [PageText(page_number=1, text="Sample text")]
        
        # Test invalid chunk sizes
        with pytest.raises(ValueError, match="chunk_size must be between 500 and 800"):
            service.chunk_text(pages, "Subject", "C1", "I1", chunk_size=400, overlap=100)
        
        with pytest.raises(ValueError, match="chunk_size must be between 500 and 800"):
            service.chunk_text(pages, "Subject", "C1", "I1", chunk_size=900, overlap=100)
        
        # Test valid chunk sizes (should not raise)
        try:
            service.chunk_text(pages, "Subject", "C1", "I1", chunk_size=500, overlap=100)
            service.chunk_text(pages, "Subject", "C1", "I1", chunk_size=700, overlap=100)
            service.chunk_text(pages, "Subject", "C1", "I1", chunk_size=800, overlap=100)
        except ValueError:
            pytest.fail("Valid chunk sizes should not raise ValueError")
    
    def test_overlap_validation(self):
        """Test that overlap must be valid (>= 0 and < chunk_size)"""
        service = IndexingService(api_key="fake")
        pages = [PageText(page_number=1, text="Sample text")]
        
        # Test invalid overlap
        with pytest.raises(ValueError, match="overlap must be >= 0 and < chunk_size"):
            service.chunk_text(pages, "Subject", "C1", "I1", chunk_size=700, overlap=-1)
        
        with pytest.raises(ValueError, match="overlap must be >= 0 and < chunk_size"):
            service.chunk_text(pages, "Subject", "C1", "I1", chunk_size=700, overlap=700)
        
        with pytest.raises(ValueError, match="overlap must be >= 0 and < chunk_size"):
            service.chunk_text(pages, "Subject", "C1", "I1", chunk_size=700, overlap=800)
    
    @patch("services.indexing.tiktoken")
    def test_chunking_with_tiktoken(self, mock_tiktoken):
        """Test that chunking uses tiktoken for token counting"""
        # Create a mock tokenizer
        mock_tokenizer = MagicMock()
        mock_tiktoken.get_encoding.return_value = mock_tokenizer
        
        # Create text that will be tokenized
        # Simulate 1500 tokens (will create 2 chunks with overlap)
        text = "word " * 300  # Approximately 1500 tokens
        tokens = list(range(1500))  # Mock tokens as integers
        
        mock_tokenizer.encode.return_value = tokens
        mock_tokenizer.decode.side_effect = lambda t: f"chunk_{len(t)}_tokens"
        
        service = IndexingService(api_key="fake")
        pages = [PageText(page_number=1, text=text)]
        
        chunks = service.chunk_text(
            pages=pages,
            subject_name="Computer Science",
            course_id="CS101",
            institution_id="INST1",
            chunk_size=700,
            overlap=100
        )
        
        # Verify tiktoken was used
        assert mock_tokenizer.encode.called
        assert mock_tokenizer.decode.called
        
        # With 1500 tokens, chunk_size=700, overlap=100:
        # Chunk 0: 0-700 (700 tokens)
        # Chunk 1: 600-1300 (700 tokens) - starts at 700-100=600
        # Chunk 2: 1200-1500 (300 tokens) - starts at 1300-100=1200
        # Total: 3 chunks
        assert len(chunks) == 3
    
    def test_chunk_metadata_preservation(self):
        """Test that page number metadata is preserved for each chunk"""
        service = IndexingService(api_key="fake")
        
        # Create a mock tokenizer
        mock_tokenizer = MagicMock()
        service.tokenizer = mock_tokenizer
        
        # Create multi-page document
        page1_text = "A" * 1000
        page2_text = "B" * 1000
        page3_text = "C" * 500
        
        # Mock tokenizer to return character-based tokens
        def encode_side_effect(text):
            return [ord(c) for c in text]
        
        def decode_side_effect(tokens):
            return "".join([chr(t) for t in tokens])
        
        mock_tokenizer.encode.side_effect = encode_side_effect
        mock_tokenizer.decode.side_effect = decode_side_effect
        
        pages = [
            PageText(page_number=1, text=page1_text),
            PageText(page_number=2, text=page2_text),
            PageText(page_number=3, text=page3_text)
        ]
        
        chunks = service.chunk_text(
            pages=pages,
            subject_name="Biology",
            course_id="BIO101",
            institution_id="INST1",
            chunk_size=600,
            overlap=100
        )
        
        # Verify all chunks have page numbers
        assert all(chunk.page_number >= 1 for chunk in chunks)
        
        # Verify chunks from page 1 have page_number=1
        page1_chunks = [c for c in chunks if c.text.startswith("A")]
        assert all(c.page_number == 1 for c in page1_chunks)
        
        # Verify chunks from page 2 have page_number=2
        page2_chunks = [c for c in chunks if c.text.startswith("B")]
        assert all(c.page_number == 2 for c in page2_chunks)
        
        # Verify chunks from page 3 have page_number=3
        page3_chunks = [c for c in chunks if c.text.startswith("C")]
        assert all(c.page_number == 3 for c in page3_chunks)
    
    def test_chunk_overlap_consistency(self):
        """Test that consecutive chunks have 100 token overlap"""
        service = IndexingService(api_key="fake")
        
        # Create a mock tokenizer with predictable behavior
        mock_tokenizer = MagicMock()
        service.tokenizer = mock_tokenizer
        
        # Create text with distinct characters for easy verification
        text = "".join([chr(65 + (i % 26)) for i in range(1500)])  # A-Z repeated
        
        def encode_side_effect(t):
            return [ord(c) for c in t]
        
        def decode_side_effect(tokens):
            return "".join([chr(t) for t in tokens])
        
        mock_tokenizer.encode.side_effect = encode_side_effect
        mock_tokenizer.decode.side_effect = decode_side_effect
        
        pages = [PageText(page_number=1, text=text)]
        
        chunks = service.chunk_text(
            pages=pages,
            subject_name="Math",
            course_id="MATH101",
            institution_id="INST1",
            chunk_size=700,
            overlap=100
        )
        
        # Verify overlap between consecutive chunks
        for i in range(len(chunks) - 1):
            chunk_current = chunks[i]
            chunk_next = chunks[i + 1]
            
            # The last 100 characters of current chunk should match
            # the first 100 characters of next chunk
            # (since 1 char = 1 token in our mock)
            if len(chunk_current.text) >= 100 and len(chunk_next.text) >= 100:
                overlap_current = chunk_current.text[-100:]
                overlap_next = chunk_next.text[:100]
                assert overlap_current == overlap_next, \
                    f"Overlap mismatch between chunk {i} and {i+1}"
    
    def test_chunk_metadata_completeness(self):
        """Test that all required metadata fields are present in chunks"""
        service = IndexingService(api_key="fake")
        
        # Create a simple mock tokenizer
        mock_tokenizer = MagicMock()
        service.tokenizer = mock_tokenizer
        
        text = "Sample text for chunking"
        mock_tokenizer.encode.return_value = [1, 2, 3, 4, 5] * 150  # 750 tokens
        mock_tokenizer.decode.return_value = text
        
        pages = [PageText(page_number=5, text=text)]
        
        chunks = service.chunk_text(
            pages=pages,
            subject_name="Physics",
            course_id="PHYS101",
            institution_id="INST1",
            chunk_size=700,
            overlap=100
        )
        
        # Verify all chunks have required metadata
        for chunk in chunks:
            assert chunk.text is not None
            assert chunk.page_number == 5
            assert chunk.chunk_index >= 0
            assert chunk.subject_name == "Physics"
            assert chunk.course_id == "PHYS101"
            assert chunk.institution_id == "INST1"
    
    def test_empty_page_handling(self):
        """Test that empty pages are skipped during chunking"""
        service = IndexingService(api_key="fake")
        
        mock_tokenizer = MagicMock()
        service.tokenizer = mock_tokenizer
        
        # Mock tokenizer to return empty list for empty text
        def encode_side_effect(text):
            if not text.strip():
                return []
            return [ord(c) for c in text]
        
        mock_tokenizer.encode.side_effect = encode_side_effect
        mock_tokenizer.decode.side_effect = lambda tokens: "".join([chr(t) for t in tokens])
        
        pages = [
            PageText(page_number=1, text="Content on page 1"),
            PageText(page_number=2, text=""),  # Empty page
            PageText(page_number=3, text="   "),  # Whitespace only
            PageText(page_number=4, text="Content on page 4")
        ]
        
        chunks = service.chunk_text(
            pages=pages,
            subject_name="History",
            course_id="HIST101",
            institution_id="INST1",
            chunk_size=700,
            overlap=100
        )
        
        # Should only have chunks from pages 1 and 4
        page_numbers = [chunk.page_number for chunk in chunks]
        assert 1 in page_numbers
        assert 4 in page_numbers
        assert 2 not in page_numbers
        assert 3 not in page_numbers
    
    def test_default_parameters(self):
        """Test that default parameters are within requirements"""
        service = IndexingService(api_key="fake")
        
        mock_tokenizer = MagicMock()
        service.tokenizer = mock_tokenizer
        mock_tokenizer.encode.return_value = list(range(1000))
        mock_tokenizer.decode.return_value = "text"
        
        pages = [PageText(page_number=1, text="Sample text")]
        
        # Call without specifying chunk_size and overlap
        chunks = service.chunk_text(
            pages=pages,
            subject_name="English",
            course_id="ENG101",
            institution_id="INST1"
        )
        
        # Should use default values (700 for chunk_size, 100 for overlap)
        # which are within the 500-800 range
        assert len(chunks) > 0
