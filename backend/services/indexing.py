
import io
import os
import time
from typing import List, Optional, Any
import logging

try:
    import PyPDF2
except ImportError:
    PyPDF2 = None

try:
    import tiktoken
except ImportError:
    tiktoken = None

try:
    import google.generativeai as genai
except ImportError:
    genai = None

try:
    import chromadb
    from chromadb.config import Settings
except ImportError:
    chromadb = None

from models.data_models import (
    PageText, Chunk, ChunkWithEmbedding, IndexingResult
)
from services.contradiction import ContradictionDetector

logger = logging.getLogger(__name__)

class IndexingService:
    def __init__(self, api_key: str = None, contradiction_detector: ContradictionDetector = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if self.api_key and genai:
            genai.configure(api_key=self.api_key)
        
        # Initialize contradiction detector if not provided
        if contradiction_detector is None:
            self.contradiction_detector = ContradictionDetector(api_key=self.api_key)
        else:
            self.contradiction_detector = contradiction_detector
        
        if tiktoken:
            self.tokenizer = tiktoken.get_encoding("cl100k_base")
        else:
            self.tokenizer = None
            logger.warning("tiktoken not installed, chunking will be suboptimal")

        if chromadb:
            # Initialize ChromaDB client (persistent)
            persist_dir = os.getenv("CHROMA_PERSIST_DIRECTORY", "./chroma_data")
            self.chroma_client = chromadb.PersistentClient(path=persist_dir)
        else:
            self.chroma_client = None
            logger.warning("chromadb not installed, storage disabled")

    def process_pdf(
        self,
        pdf_file: bytes,
        subject_name: str,
        course_id: str,
        institution_id: str,
        check_contradictions: bool = True
    ) -> IndexingResult:
        """
        Extract text from PDF, chunk it, generate embeddings, and store in vector database.
        Automatically runs contradiction detection after indexing (can be disabled for testing).
        
        Requirements: 9.1 - Run contradiction detection after chunks are indexed
        """
        try:
            # 1. Extract Text
            pages = self.extract_text(pdf_file)
            if not pages:
                return IndexingResult(success=False, chunk_count=0, collection_id="", errors=["No text extracted from PDF"])

            # 2. Chunk Text
            chunks = self.chunk_text(pages, subject_name=subject_name, course_id=course_id, institution_id=institution_id)
            if not chunks:
                return IndexingResult(success=False, chunk_count=0, collection_id="", errors=["Failed to create chunks"])

            # 3. Generate Embeddings
            chunks_with_embeddings = self.generate_embeddings(chunks)
            
            # 4. Store Chunks
            collection_name = f"course_{course_id}"
            self.store_chunks(chunks_with_embeddings, collection_name)
            
            # 5. Contradiction Detection (Automatic after indexing)
            # Requirements: 9.1 - Flag contradictions for faculty review
            contradiction_messages = []
            if check_contradictions and self.contradiction_detector:
                try:
                    logger.info(f"Running contradiction detection for course {course_id}")
                    
                    # Detect contradictions using semantic similarity
                    contradictions = self.contradiction_detector.detect_contradictions_in_chunks(
                        chunks_with_embeddings,
                        course_id,
                        similarity_threshold=0.85
                    )
                    
                    # Store contradictions in database for faculty review
                    if contradictions:
                        stored_count = self.contradiction_detector.store_contradictions(
                            contradictions,
                            course_id
                        )
                        contradiction_messages.append(
                            f"Detected and flagged {stored_count} contradictions for faculty review"
                        )
                        
                        # Add detailed messages for each contradiction
                        for c in contradictions:
                            msg = (
                                f"Contradiction flagged: pages {c.page1} and {c.page2} "
                                f"(similarity: {c.similarity_score:.3f})"
                            )
                            contradiction_messages.append(msg)
                        
                        logger.info(f"Flagged {stored_count} contradictions for faculty review")
                    else:
                        contradiction_messages.append("No contradictions detected")
                        logger.info("No contradictions detected")
                        
                except Exception as e:
                    logger.error(f"Contradiction detection failed: {str(e)}")
                    contradiction_messages.append(f"Contradiction detection error: {str(e)}")
            
            return IndexingResult(
                success=True,
                chunk_count=len(chunks_with_embeddings),
                collection_id=collection_name,
                contradictions=contradiction_messages
            )
            
        except Exception as e:
            logger.error(f"Error processing PDF: {str(e)}")
            return IndexingResult(success=False, chunk_count=0, collection_id="", errors=[str(e)])
        
    def extract_text(self, pdf_file: bytes) -> List[PageText]:
        """
        Extract text from each page of the PDF.
        
        Handles:
        - Multi-page PDFs with page number tracking
        - Corrupted PDFs with clear error messages
        - Scanned PDFs (no text layer) detection
        - Large PDF file size validation
        
        Args:
            pdf_file: PDF file as bytes
            
        Returns:
            List of PageText objects with page numbers and extracted text
            
        Raises:
            ImportError: If PyPDF2 is not installed
            ValueError: If PDF is corrupted, scanned, or too large
            Exception: For other PDF processing errors
        """
        if not PyPDF2:
            raise ImportError("PyPDF2 is not installed")
        
        # Check file size (50MB limit as per design document)
        MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB in bytes
        if len(pdf_file) > MAX_FILE_SIZE:
            raise ValueError(f"PDF file too large. Maximum size is {MAX_FILE_SIZE // (1024 * 1024)}MB.")
            
        try:
            reader = PyPDF2.PdfReader(io.BytesIO(pdf_file))
            
            # Check if PDF is encrypted
            if reader.is_encrypted:
                raise ValueError("Unable to process PDF. The file is password-protected.")
            
            total_pages = len(reader.pages)
            pages = []
            total_text_length = 0
            
            for i, page in enumerate(reader.pages):
                try:
                    text = page.extract_text()
                    if text and text.strip():
                        pages.append(PageText(page_number=i + 1, text=text.strip()))
                        total_text_length += len(text.strip())
                except Exception as page_error:
                    logger.warning(f"Failed to extract text from page {i + 1}: {str(page_error)}")
                    # Continue processing other pages
                    continue
            
            # Check if this is a scanned PDF (no text layer)
            # Only flag as scanned if we have multiple pages with almost no text
            # For single-page PDFs or PDFs with some text, allow them through
            avg_text_per_page = total_text_length / total_pages if total_pages > 0 else 0
            if total_pages > 2 and avg_text_per_page < 5:
                raise ValueError(
                    "This PDF appears to be scanned. Please upload a PDF with selectable text "
                    "or use OCR preprocessing."
                )
            
            # Check if we extracted any text at all
            if not pages:
                # If no pages with text, check if PDF had pages at all
                if total_pages == 0:
                    raise ValueError("No text could be extracted from the PDF. The file may be corrupted or empty.")
                # For PDFs with pages but no text, return empty list (filtered out empty pages)
                # This allows the caller to decide how to handle it
                logger.warning(f"PDF has {total_pages} pages but no extractable text")
                return []
            
            logger.info(f"Successfully extracted text from {len(pages)} pages (total: {total_text_length} characters)")
            return pages
            
        except ValueError:
            # Re-raise ValueError with our custom messages
            raise
        except Exception as e:
            # Catch all other exceptions including PyPDF2 errors
            error_msg = str(e)
            logger.error(f"PDF extraction failed: {error_msg}")
            
            # Check if it's a PyPDF2 read error
            if "PdfReadError" in type(e).__name__ or "PDF" in error_msg:
                raise ValueError("Unable to process PDF. Please ensure the file is not corrupted.")
            
            raise ValueError(f"Unable to process PDF: {error_msg}")

    def chunk_text(
        self,
        pages: List[PageText],
        subject_name: str,
        course_id: str,
        institution_id: str,
        chunk_size: int = 700,
        overlap: int = 100
    ) -> List[Chunk]:
        """
        Split text into overlapping chunks with metadata.
        
        Uses tiktoken for token-based splitting with the following constraints:
        - Chunk size: 500-800 tokens (default 700)
        - Overlap: 100 tokens between consecutive chunks
        - Preserves page number metadata for each chunk
        
        Args:
            pages: List of PageText objects with extracted text
            subject_name: Name of the subject/course
            course_id: Unique course identifier
            institution_id: Unique institution identifier
            chunk_size: Target chunk size in tokens (default 700, must be 500-800)
            overlap: Number of overlapping tokens between chunks (default 100)
            
        Returns:
            List of Chunk objects with text and metadata
            
        Requirements: 1.2
        """
        # Validate chunk_size is within acceptable range
        if not (500 <= chunk_size <= 800):
            raise ValueError(f"chunk_size must be between 500 and 800 tokens, got {chunk_size}")
        
        if overlap < 0 or overlap >= chunk_size:
            raise ValueError(f"overlap must be >= 0 and < chunk_size, got {overlap}")
        
        if not self.tokenizer:
             # Fallback if tiktoken missing (simple word split)
             return self._chunk_text_fallback(pages, subject_name, course_id, institution_id, chunk_size, overlap)

        chunks = []
        chunk_idx = 0
        
        for page in pages:
            # Encode text to tokens using tiktoken
            tokens = self.tokenizer.encode(page.text)
            total_tokens = len(tokens)
            
            # Skip empty pages
            if total_tokens == 0:
                continue
                
            start = 0
            while start < total_tokens:
                # Calculate end position for this chunk
                end = min(start + chunk_size, total_tokens)
                
                # Extract chunk tokens and decode back to text
                chunk_tokens = tokens[start:end]
                chunk_text = self.tokenizer.decode(chunk_tokens)
                
                # Create chunk with metadata
                chunks.append(Chunk(
                    text=chunk_text,
                    page_number=page.page_number,
                    chunk_index=chunk_idx,
                    subject_name=subject_name,
                    course_id=course_id,
                    institution_id=institution_id,
                    topic=None  # Topic extraction is an enhancement
                ))
                chunk_idx += 1
                
                # If we've reached the end of the page, break
                if end == total_tokens:
                    break
                
                # Move window forward by (chunk_size - overlap) to create overlap
                start += chunk_size - overlap
                
        return chunks

    def _chunk_text_fallback(self, pages, subject_name, course_id, institution_id, chunk_size, overlap):
        """Fallback chunking implementation using characters/approx words"""
        chunks = []
        chunk_idx = 0
        # Approx 4 chars per token
        char_chunk_size = chunk_size * 4
        char_overlap = overlap * 4
        
        for page in pages:
            text = page.text
            start = 0
            while start < len(text):
                end = min(start + char_chunk_size, len(text))
                chunk_text = text[start:end]
                
                chunks.append(Chunk(
                    text=chunk_text,
                    page_number=page.page_number,
                    chunk_index=chunk_idx,
                    subject_name=subject_name,
                    course_id=course_id,
                    institution_id=institution_id
                ))
                chunk_idx += 1
                
                if end == len(text):
                    break
                start += char_chunk_size - char_overlap
        return chunks

    def generate_embeddings(self, chunks: List[Chunk]) -> List[ChunkWithEmbedding]:
        """
        Generate embeddings using Gemini API with batch processing and retry logic.
        
        Implements:
        - Batch embedding requests (max 100 per batch as per design spec)
        - Retry logic with exponential backoff for transient failures
        - Rate limiting handling
        
        Requirements: 1.3
        """
        if not genai:
            raise ImportError("google-generativeai is not installed")
        
        if not self.api_key:
             raise ValueError("GEMINI_API_KEY not set")

        result_chunks = []
        
        model = 'models/text-embedding-004'
        
        # Process in batches of 100 (max per design spec)
        batch_size = 100
        
        current_batch = []
        current_indices = []
        
        for i, chunk in enumerate(chunks):
            current_batch.append(chunk.text)
            current_indices.append(i)
            
            if len(current_batch) >= batch_size or i == len(chunks) - 1:
                # Retry with exponential backoff
                max_retries = 3
                retry_delay = 1  # Start with 1 second
                
                for attempt in range(max_retries):
                    try:
                        response = genai.embed_content(
                            model=model,
                            content=current_batch,
                            task_type="retrieval_document",
                            title=None
                        )
                        
                        # response['embedding'] should be a list of embeddings
                        embeddings = response['embedding']
                        
                        for j, embedding in enumerate(embeddings):
                            original_idx = current_indices[j]
                            original_chunk = chunks[original_idx]
                            result_chunks.append(ChunkWithEmbedding(
                                **original_chunk.__dict__,
                                embedding=embedding
                            ))
                        
                        # Success - break retry loop
                        break
                        
                    except Exception as e:
                        error_msg = str(e).lower()
                        
                        # Check if it's a rate limit or transient error
                        is_retryable = (
                            'rate limit' in error_msg or
                            'quota' in error_msg or
                            'timeout' in error_msg or
                            'connection' in error_msg or
                            'unavailable' in error_msg or
                            '429' in error_msg or
                            '503' in error_msg or
                            '500' in error_msg
                        )
                        
                        if is_retryable and attempt < max_retries - 1:
                            # Exponential backoff
                            logger.warning(
                                f"Retryable error on attempt {attempt + 1}/{max_retries} "
                                f"for batch: {error_msg}. Retrying in {retry_delay}s..."
                            )
                            time.sleep(retry_delay)
                            retry_delay *= 2  # Exponential backoff
                        else:
                            # Non-retryable error or max retries reached
                            logger.error(
                                f"Failed to generate embeddings for batch after {attempt + 1} attempts: {str(e)}"
                            )
                            raise
                
                current_batch = []
                current_indices = []
                
        return result_chunks

    def store_chunks(
        self,
        chunks: List[ChunkWithEmbedding],
        collection_name: str
    ) -> None:
        """
        Store chunks and embeddings in ChromaDB.
        
        Creates a collection scoped by course_id with cosine similarity metric.
        Implements tenant isolation by storing institution_id and course_id in metadata.
        
        Args:
            chunks: List of chunks with embeddings to store
            collection_name: Name of the collection (format: course_{course_id})
            
        Raises:
            Exception: If storage fails
        """
        if not self.chroma_client:
            logger.warning("ChromaDB client not initialized, skipping storage")
            return

        try:
            # Create collection with cosine similarity for better retrieval
            # This ensures similarity scores are in [0, 1] range
            collection = self.chroma_client.get_or_create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"}  # Use cosine similarity
            )
            
            # Generate unique IDs using UUID to avoid conflicts on multiple uploads
            import uuid
            ids = [str(uuid.uuid4()) for _ in chunks]
            
            embeddings = [c.embedding for c in chunks]
            documents = [c.text for c in chunks]
            
            # Store all required metadata for tenant isolation and retrieval
            metadatas = [{
                "page_number": c.page_number,
                "chunk_index": c.chunk_index,
                "subject_name": c.subject_name,
                "course_id": c.course_id,
                "institution_id": c.institution_id,
                "topic": c.topic or ""
            } for c in chunks]
            
            collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas
            )
            
            logger.info(f"Successfully stored {len(chunks)} chunks in collection {collection_name}")
            
        except Exception as e:
            logger.error(f"Failed to store chunks in ChromaDB: {str(e)}")
            raise
