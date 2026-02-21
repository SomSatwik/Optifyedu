
import logging
import os
import uuid
from typing import Optional, List, Dict, Tuple
from dataclasses import dataclass
import numpy as np

try:
    import google.generativeai as genai
except ImportError:
    genai = None

try:
    import psycopg2
except ImportError:
    psycopg2 = None

logger = logging.getLogger(__name__)

@dataclass
class ContradictionResult:
    has_contradiction: bool
    explanation: Optional[str] = None
    confidence: float = 0.0

@dataclass
class Contradiction:
    """Represents a detected contradiction between two chunks"""
    chunk1_id: str
    chunk2_id: str
    chunk1_text: str
    chunk2_text: str
    page1: int
    page2: int
    similarity_score: float
    contradiction_confidence: float

class ContradictionDetector:
    def __init__(self, api_key: str = None, database_url: str = None):
        """
        Initialize contradiction detector with Gemini API and database connection.
        
        Args:
            api_key: Gemini API key (defaults to GEMINI_API_KEY env var)
            database_url: PostgreSQL connection string (defaults to DATABASE_URL env var)
        """
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if self.api_key and genai:
            genai.configure(api_key=self.api_key)
        
        if not database_url:
            database_url = os.getenv("DATABASE_URL")
        self.database_url = database_url
            
    def detect_contradiction(self, text_a: str, text_b: str) -> ContradictionResult:
        """
        Detect if text_a and text_b contradict each other using Gemini.
        
        Args:
            text_a: First text chunk
            text_b: Second text chunk
            
        Returns:
            ContradictionResult with has_contradiction flag, explanation, and confidence
        """
        if not genai:
            return ContradictionResult(False, "GenAI not available")
            
        prompt = (
            "Analyze the following two statements for logical contradictions.\n\n"
            f"Statement A: {text_a}\n"
            f"Statement B: {text_b}\n\n"
            "Do they contradict each other? Answer 'YES' or 'NO' followed by a brief explanation."
        )
        
        try:
            model = genai.GenerativeModel('gemini-1.5-flash')
            response = model.generate_content(prompt)
            text = response.text.strip()
            
            # Simple parsing
            has_contradiction = text.upper().startswith("YES")
            
            return ContradictionResult(
                has_contradiction=has_contradiction,
                explanation=text,
                confidence=1.0 if has_contradiction else 0.0
            )
            
        except Exception as e:
            logger.error(f"Contradiction detection failed: {str(e)}")
            return ContradictionResult(False, explanation=str(e))
    
    def calculate_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """
        Calculate cosine similarity between two embeddings.
        
        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector
            
        Returns:
            Cosine similarity score between 0 and 1
        """
        # Convert to numpy arrays
        vec1 = np.array(embedding1)
        vec2 = np.array(embedding2)
        
        # Calculate cosine similarity
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        similarity = dot_product / (norm1 * norm2)
        
        # Ensure result is in [0, 1] range
        return max(0.0, min(1.0, similarity))
    
    def detect_contradictions_in_chunks(
        self,
        chunks_with_embeddings: List,
        course_id: str,
        similarity_threshold: float = 0.85
    ) -> List[Contradiction]:
        """
        Detect contradictions among chunks with high semantic similarity.
        
        Compares chunks with similarity > threshold and uses Gemini to analyze
        if similar chunks contain contradictory information.
        
        Args:
            chunks_with_embeddings: List of ChunkWithEmbedding objects
            course_id: Course ID for storing contradictions
            similarity_threshold: Minimum similarity to consider chunks related (default 0.85)
            
        Returns:
            List of detected Contradiction objects
            
        Requirements: 9.1, 9.2
        """
        contradictions = []
        seen_pairs = set()  # Track pairs to avoid duplicates (symmetry)
        
        # Compare all pairs of chunks
        for i in range(len(chunks_with_embeddings)):
            for j in range(i + 1, len(chunks_with_embeddings)):
                chunk1 = chunks_with_embeddings[i]
                chunk2 = chunks_with_embeddings[j]
                
                # Calculate semantic similarity
                similarity = self.calculate_similarity(chunk1.embedding, chunk2.embedding)
                
                # Only analyze pairs with high semantic similarity
                if similarity >= similarity_threshold:
                    # Create a canonical pair representation to avoid duplicates
                    pair_key = tuple(sorted([i, j]))
                    
                    if pair_key in seen_pairs:
                        continue
                    
                    seen_pairs.add(pair_key)
                    
                    # Use Gemini to analyze if they contradict
                    result = self.detect_contradiction(chunk1.text, chunk2.text)
                    
                    if result.has_contradiction:
                        # Generate unique IDs for chunks if not present
                        chunk1_id = getattr(chunk1, 'id', str(uuid.uuid4()))
                        chunk2_id = getattr(chunk2, 'id', str(uuid.uuid4()))
                        
                        contradiction = Contradiction(
                            chunk1_id=chunk1_id,
                            chunk2_id=chunk2_id,
                            chunk1_text=chunk1.text,
                            chunk2_text=chunk2.text,
                            page1=chunk1.page_number,
                            page2=chunk2.page_number,
                            similarity_score=similarity,
                            contradiction_confidence=result.confidence
                        )
                        
                        contradictions.append(contradiction)
                        
                        logger.info(
                            f"Detected contradiction between chunks on pages {chunk1.page_number} "
                            f"and {chunk2.page_number} (similarity: {similarity:.3f})"
                        )
        
        return contradictions
    
    def store_contradictions(
        self,
        contradictions: List[Contradiction],
        course_id: str
    ) -> int:
        """
        Store flagged contradictions in PostgreSQL.
        
        Args:
            contradictions: List of Contradiction objects to store
            course_id: Course ID to associate contradictions with
            
        Returns:
            Number of contradictions successfully stored
            
        Requirements: 9.1
        """
        if not self.database_url or not psycopg2:
            logger.warning("Database not configured, skipping contradiction storage")
            return 0
        
        if not contradictions:
            return 0
        
        conn = None
        stored_count = 0
        
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()
            
            for contradiction in contradictions:
                contradiction_id = str(uuid.uuid4())
                
                cursor.execute('''
                    INSERT INTO contradictions (
                        id, course_id, chunk1_id, chunk2_id,
                        chunk1_text, chunk2_text, page1, page2,
                        similarity_score, contradiction_confidence,
                        resolved, flagged_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
                ''', (
                    contradiction_id,
                    course_id,
                    contradiction.chunk1_id,
                    contradiction.chunk2_id,
                    contradiction.chunk1_text,
                    contradiction.chunk2_text,
                    contradiction.page1,
                    contradiction.page2,
                    contradiction.similarity_score,
                    contradiction.contradiction_confidence,
                    False  # resolved = False by default
                ))
                
                stored_count += 1
            
            conn.commit()
            logger.info(f"Successfully stored {stored_count} contradictions for course {course_id}")
            
        except Exception as e:
            logger.error(f"Failed to store contradictions: {str(e)}")
            if conn:
                conn.rollback()
        finally:
            if conn:
                conn.close()
        
        return stored_count
