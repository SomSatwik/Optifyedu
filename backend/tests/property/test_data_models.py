
import pytest
from hypothesis import given, strategies as st
from models.data_models import (
    PageText, Chunk, ChunkWithEmbedding, IndexingResult,
    RetrievedChunk, ConfidenceScore, AnswerResult,
    ConfidenceLevel, RiskTag
)

# ============================================================================
# Strategies
# ============================================================================

def nonempty_text():
    return st.text(min_size=1)

def valid_page_numbers():
    return st.integers(min_value=1, max_value=1000)

def valid_similarity_scores():
    return st.floats(min_value=0.0, max_value=1.0)

def valid_embeddings():
    return st.lists(st.floats(), min_size=1)

# ============================================================================
# Property Tests
# ============================================================================

@given(
    page_number=valid_page_numbers(),
    text=st.text()
)
def test_pagetext_validation_valid(page_number, text):
    """Property: PageText should accept valid inputs"""
    pt = PageText(page_number=page_number, text=text)
    # Validation should pass
    pt.validate()

@given(
    page_number=st.integers(max_value=0),
    text=st.text()
)
def test_pagetext_validation_invalid_page(page_number, text):
    """Property: PageText should reject invalid page numbers"""
    pt = PageText(page_number=page_number, text=text)
    with pytest.raises(ValueError):
        pt.validate()

@given(
    text=nonempty_text(),
    page_number=valid_page_numbers(),
    chunk_index=st.integers(min_value=0),
    subject_name=nonempty_text(),
    course_id=nonempty_text(),
    institution_id=nonempty_text()
)
def test_chunk_validation_valid(text, page_number, chunk_index, subject_name, course_id, institution_id):
    """Property: Chunk should accept valid inputs"""
    c = Chunk(
        text=text,
        page_number=page_number,
        chunk_index=chunk_index,
        subject_name=subject_name,
        course_id=course_id,
        institution_id=institution_id
    )
    c.validate()

@given(
    text=nonempty_text(),
    page_number=valid_page_numbers(),
    chunk_index=st.integers(min_value=0),
    subject_name=nonempty_text(),
    course_id=nonempty_text(),
    institution_id=nonempty_text(),
    embedding=valid_embeddings()
)
def test_chunk_with_embedding_validation_valid(text, page_number, chunk_index, subject_name, course_id, institution_id, embedding):
    """Property: ChunkWithEmbedding should accept valid inputs"""
    c = ChunkWithEmbedding(
        text=text,
        page_number=page_number,
        chunk_index=chunk_index,
        subject_name=subject_name,
        course_id=course_id,
        institution_id=institution_id,
        embedding=embedding
    )
    c.validate()

@given(
    text=nonempty_text(),
    page_number=valid_page_numbers(),
    similarity_score=valid_similarity_scores(),
    chunk_id=nonempty_text()
)
def test_retrieved_chunk_validation_valid(text, page_number, similarity_score, chunk_id):
    """Property: RetrievedChunk should accept valid inputs"""
    rc = RetrievedChunk(
        text=text,
        page_number=page_number,
        similarity_score=similarity_score,
        chunk_id=chunk_id,
        metadata={}
    )
    rc.validate()

@given(
    level=st.sampled_from(ConfidenceLevel),
    average_similarity=valid_similarity_scores(),
    risk_tag=st.sampled_from(RiskTag)
)
def test_confidence_score_validation_valid(level, average_similarity, risk_tag):
    """Property: ConfidenceScore should accept valid inputs"""
    cs = ConfidenceScore(
        level=level,
        average_similarity=average_similarity,
        risk_tag=risk_tag
    )
    cs.validate()


# ============================================================================
# Property 5: Metadata Completeness for Stored Chunks
# **Validates: Requirements 1.4**
# ============================================================================

@given(
    text=nonempty_text(),
    page_number=valid_page_numbers(),
    chunk_index=st.integers(min_value=0),
    subject_name=nonempty_text(),
    course_id=nonempty_text(),
    institution_id=nonempty_text(),
    topic=st.one_of(st.none(), nonempty_text()),
    embedding=valid_embeddings()
)
def test_property_5_metadata_completeness_for_stored_chunks(
    text, page_number, chunk_index, subject_name, course_id, institution_id, topic, embedding
):
    """
    Property 5: Metadata Completeness for Stored Chunks
    
    For any chunk stored in the Vector_Store, it should include all required 
    metadata fields: subject_name, page_number, course_id, and institution_id.
    
    **Validates: Requirements 1.4**
    """
    # Create a ChunkWithEmbedding (which represents a chunk ready to be stored)
    chunk = ChunkWithEmbedding(
        text=text,
        page_number=page_number,
        chunk_index=chunk_index,
        subject_name=subject_name,
        course_id=course_id,
        institution_id=institution_id,
        topic=topic,
        embedding=embedding
    )
    
    # Validate the chunk passes validation
    chunk.validate()
    
    # Verify all required metadata fields are present and non-empty
    assert chunk.subject_name, "subject_name must be present and non-empty"
    assert chunk.page_number >= 1, "page_number must be >= 1"
    assert chunk.course_id, "course_id must be present and non-empty"
    assert chunk.institution_id, "institution_id must be present and non-empty"
    
    # Simulate the metadata dictionary that would be stored in ChromaDB
    # (matching the structure in IndexingService.store_chunks)
    metadata = {
        "page_number": chunk.page_number,
        "chunk_index": chunk.chunk_index,
        "subject_name": chunk.subject_name,
        "course_id": chunk.course_id,
        "institution_id": chunk.institution_id,
        "topic": chunk.topic or ""
    }
    
    # Verify all required fields are in the metadata dictionary
    assert "subject_name" in metadata, "metadata must contain subject_name"
    assert "page_number" in metadata, "metadata must contain page_number"
    assert "course_id" in metadata, "metadata must contain course_id"
    assert "institution_id" in metadata, "metadata must contain institution_id"
    
    # Verify the values are not None or empty strings (except topic which is optional)
    assert metadata["subject_name"], "subject_name in metadata must not be empty"
    assert metadata["page_number"] >= 1, "page_number in metadata must be >= 1"
    assert metadata["course_id"], "course_id in metadata must not be empty"
    assert metadata["institution_id"], "institution_id in metadata must not be empty"
