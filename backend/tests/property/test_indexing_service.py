
import pytest
from hypothesis import given, strategies as st, settings, HealthCheck
from unittest.mock import MagicMock, patch
from services.indexing import IndexingService
from models.data_models import PageText

# ============================================================================
# Strategies
# ============================================================================

def text_with_tokens(min_tokens=10, max_tokens=2000):
    """Generate text with approximately this many tokens (words)"""
    return st.lists(
        st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=('L', 'N'))), 
        min_size=min_tokens, 
        max_size=max_tokens
    ).map(lambda words: " ".join(words))

# ============================================================================
# Property Tests
# ============================================================================

@settings(deadline=None)
@given(text=text_with_tokens(min_tokens=100, max_tokens=2000))
def test_chunking_token_counts(text):
    """Property: Chunks should be within strict size limits (unless last chunk)"""
    service = IndexingService()
    
    # Mock tokenizer to be character based for speed/simplicity in testing if tiktoken not perfect match in hypothesis
    # But service uses real tiktoken. 
    # Let's rely on real tiktoken if available.
    
    pages = [PageText(page_number=1, text=text)]
    
    chunks = service.chunk_text(
        pages=pages,
        subject_name="Test Subject",
        course_id="test-course",
        institution_id="test-inst",
        chunk_size=600, 
        overlap=50
    )
    
    if not chunks:
        return

    # Check all chunks except the last one
    for i, chunk in enumerate(chunks[:-1]):
        # Re-encode to count tokens
        tokens = service.tokenizer.encode(chunk.text)
        
        # Requirement 1.2: 500-800 tokens
        # We target 600, so it should be comfortably within range
        assert 500 <= len(tokens) <= 800

    # Last chunk can be smaller or equal to chunk_size
    last_chunk = chunks[-1]
    tokens = service.tokenizer.encode(last_chunk.text)
    assert len(tokens) <= 800  # Can be up to chunk_size (600) or smaller

@settings(deadline=None, suppress_health_check=[HealthCheck.large_base_example])
@given(text=text_with_tokens(min_tokens=1200, max_tokens=2400))
def test_chunking_overlap(text):
    """Property: Consecutive chunks should overlap by the specified amount"""
    service = IndexingService()
    chunk_size = 600
    overlap = 100
    
    pages = [PageText(page_number=1, text=text)]
    
    chunks = service.chunk_text(
        pages=pages,
        subject_name="Test",
        course_id="c1",
        institution_id="i1",
        chunk_size=chunk_size,
        overlap=overlap
    )
    
    if len(chunks) < 2:
        return
        
    for i in range(len(chunks) - 1):
        c1 = chunks[i]
        c2 = chunks[i+1]
        
        t1 = service.tokenizer.encode(c1.text)
        t2 = service.tokenizer.encode(c2.text)
        
        # Verify text content of overlap region matches
        # Note: We expect the last 'overlap' tokens of c1 to match first 'overlap' tokens of c2
        # However, due to potential tokenizer differences (e.g. lossy decoding if any),
        # we check the decoded string form.
        
        if len(t1) < overlap or len(t2) < overlap:
            continue
            
        suffix_tokens = t1[-overlap:]
        prefix_tokens = t2[:overlap]
        
        suffix_text = service.tokenizer.decode(suffix_tokens)
        prefix_text = service.tokenizer.decode(prefix_tokens)
        
        # They should be identical or very close
        assert suffix_text == prefix_text
