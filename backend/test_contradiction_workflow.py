"""
Quick test to verify contradiction detection workflow.
This tests the integration between IndexingService and ContradictionDetector.
"""

from services.indexing import IndexingService
from services.contradiction import ContradictionDetector
from models.data_models import ChunkWithEmbedding
import os

def test_contradiction_workflow():
    """Test the contradiction detection workflow"""
    
    # Create detector
    detector = ContradictionDetector(
        api_key=os.getenv("GEMINI_API_KEY"),
        database_url=os.getenv("DATABASE_URL")
    )
    
    # Create mock chunks with contradictory content
    chunk1 = ChunkWithEmbedding(
        text="The final exam will be held on Monday, December 10th at 9:00 AM.",
        page_number=1,
        chunk_index=0,
        subject_name="Computer Science 101",
        course_id="test_course_123",
        institution_id="test_inst_456",
        embedding=[0.9, 0.1, 0.0, 0.0, 0.0]  # High similarity vector
    )
    
    chunk2 = ChunkWithEmbedding(
        text="The final exam is scheduled for Friday, December 14th at 2:00 PM.",
        page_number=5,
        chunk_index=1,
        subject_name="Computer Science 101",
        course_id="test_course_123",
        institution_id="test_inst_456",
        embedding=[0.95, 0.05, 0.0, 0.0, 0.0]  # High similarity vector
    )
    
    chunk3 = ChunkWithEmbedding(
        text="Students should bring a calculator to the exam.",
        page_number=10,
        chunk_index=2,
        subject_name="Computer Science 101",
        course_id="test_course_123",
        institution_id="test_inst_456",
        embedding=[0.0, 0.0, 1.0, 0.0, 0.0]  # Low similarity vector
    )
    
    print("Testing contradiction detection...")
    print(f"Chunk 1: {chunk1.text[:50]}...")
    print(f"Chunk 2: {chunk2.text[:50]}...")
    print(f"Chunk 3: {chunk3.text[:50]}...")
    
    # Calculate similarities
    sim_1_2 = detector.calculate_similarity(chunk1.embedding, chunk2.embedding)
    sim_1_3 = detector.calculate_similarity(chunk1.embedding, chunk3.embedding)
    
    print(f"\nSimilarity between chunk 1 and 2: {sim_1_2:.3f}")
    print(f"Similarity between chunk 1 and 3: {sim_1_3:.3f}")
    
    # Detect contradictions
    contradictions = detector.detect_contradictions_in_chunks(
        [chunk1, chunk2, chunk3],
        course_id="test_course_123",
        similarity_threshold=0.85
    )
    
    print(f"\nDetected {len(contradictions)} contradiction(s)")
    
    for i, c in enumerate(contradictions):
        print(f"\nContradiction {i+1}:")
        print(f"  Pages: {c.page1} and {c.page2}")
        print(f"  Similarity: {c.similarity_score:.3f}")
        print(f"  Confidence: {c.contradiction_confidence:.3f}")
        print(f"  Chunk 1: {c.chunk1_text[:80]}...")
        print(f"  Chunk 2: {c.chunk2_text[:80]}...")
    
    # Store contradictions (if database is configured)
    if contradictions and os.getenv("DATABASE_URL"):
        print("\nStoring contradictions in database...")
        stored_count = detector.store_contradictions(contradictions, "test_course_123")
        print(f"Stored {stored_count} contradiction(s)")
    
    print("\n✓ Contradiction detection workflow test completed successfully!")
    return contradictions

if __name__ == "__main__":
    test_contradiction_workflow()
