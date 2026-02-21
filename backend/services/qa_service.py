
import os
import logging
from typing import List, Optional, Dict, Any
from models.data_models import (
    AnswerResult, RetrievedChunk, ConfidenceScore, 
    ConfidenceLevel, RiskTag, AnswerMode
)
from services.confidence import ConfidenceEngine
from services.analytics import AnalyticsService
from datetime import datetime

try:
    import google.generativeai as genai
except ImportError:
    genai = None

try:
    import chromadb
except ImportError:
    chromadb = None

logger = logging.getLogger(__name__)

class QAService:
    def __init__(self, api_key: str = None, analytics_service: AnalyticsService = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if self.api_key and genai:
            genai.configure(api_key=self.api_key)
        
        self.confidence_engine = ConfidenceEngine()
        self.analytics_service = analytics_service
        
        if chromadb:
            # Initialize ChromaDB client (persistent)
            persist_dir = os.getenv("CHROMA_PERSIST_DIRECTORY", "./chroma_data")
            self.chroma_client = chromadb.PersistentClient(path=persist_dir)
        else:
            self.chroma_client = None
            logger.warning("chromadb not installed, retrieval disabled")

    def embed_question(self, question: str) -> List[float]:
        """
        Generate embedding for a question using Gemini API.
        
        Args:
            question: The question text to embed
            
        Returns:
            List of floats representing the question embedding
            
        Raises:
            ValueError: If question is empty or whitespace-only
            RuntimeError: If Gemini API is not available or embedding fails
            
        Requirements: 2.1
        """
        # Validate question is not empty
        if not question or not question.strip():
            raise ValueError("Question cannot be empty or whitespace-only")
            
        if not genai:
            raise RuntimeError("Gemini API not available - google-generativeai not installed")
            
        if not self.api_key:
            raise RuntimeError("GEMINI_API_KEY not configured")
            
        try:
            embedding_model = 'models/text-embedding-004'
            response = genai.embed_content(
                model=embedding_model,
                content=question.strip(),
                task_type="retrieval_query"
            )
            
            # Validate response structure
            if not response or 'embedding' not in response:
                raise RuntimeError("Invalid embedding response from Gemini API")
                
            embedding = response['embedding']
            
            if not embedding or not isinstance(embedding, list):
                raise RuntimeError("Invalid embedding response from Gemini API")
                
            logger.info(f"Generated embedding for question (dimension: {len(embedding)})")
            return embedding
            
        except RuntimeError:
            # Re-raise RuntimeError as-is (including our validation errors)
            raise
        except Exception as e:
            logger.error(f"Failed to generate question embedding: {str(e)}")
            raise RuntimeError(f"Failed to generate question embedding: {str(e)}")

    def answer_question(
        self,
        question: str,
        course_id: str,
        institution_id: Optional[str] = None,
        user_id: Optional[str] = None,
        mode: AnswerMode = AnswerMode.FULL,
        strict_mode: bool = False
    ) -> AnswerResult:
        """
        Process question through retrieval, confidence scoring, and generation.
        
        This is the complete end-to-end QA pipeline that:
        1. Embeds the question
        2. Retrieves relevant chunks from the vector store
        3. Calculates confidence based on similarity scores
        4. Generates an answer (or refuses if confidence is insufficient)
        5. Logs the interaction for analytics
        
        Args:
            question: The student's question text
            course_id: Course identifier for scoping the search
            institution_id: Optional institution ID for tenant isolation
            user_id: Optional user ID for analytics tracking
            mode: AnswerMode.FULL for complete answers, AnswerMode.HINTS for guided hints
            strict_mode: If True, refuse anything below HIGH confidence
            
        Returns:
            AnswerResult with answer text, confidence, risk tag, and sources
            
        Requirements: 2.5
        """
        start_time = datetime.now()
        
        # 1. Embed question and retrieve relevant chunks
        retrieved_chunks = self.retrieve_context(
            question, 
            course_id,
            institution_id=institution_id
        )
        
        # 2. Calculate confidence from similarity scores
        similarity_scores = [c.similarity_score for c in retrieved_chunks] if retrieved_chunks else []
        
        confidence = self.confidence_engine.calculate_confidence(
            similarity_scores, 
            strict_mode=strict_mode
        )
        
        # 3. Check if we should refuse to answer based on confidence
        should_refuse, refusal_reason = self.confidence_engine.should_refuse(
            confidence, 
            strict_mode=strict_mode
        )
        
        # 4. Handle refusal case
        if should_refuse:
            result = AnswerResult(
                answer="",  # Empty answer when refused (per data model validation)
                confidence=confidence,
                sources=[],  # No sources provided for refused questions
                refused=True,
                refusal_reason=refusal_reason,
                question_id=None,  # Could be set by caller if needed
                processing_time_ms=(datetime.now() - start_time).total_seconds() * 1000,
                system_fingerprint="syllabusguard-v1"
            )
            
            # Log refused questions for analytics
            if self.analytics_service:
                self.analytics_service.log_question(result, course_id, question)
                
            return result
            
        # 5. Generate answer using retrieved context
        answer_text = self.generate_answer(question, retrieved_chunks, mode)
        
        # 6. Create successful answer result
        result = AnswerResult(
            answer=answer_text,
            confidence=confidence,
            sources=retrieved_chunks,
            refused=False,
            refusal_reason=None,
            question_id=None,  # Could be set by caller if needed
            processing_time_ms=(datetime.now() - start_time).total_seconds() * 1000,
            system_fingerprint="syllabusguard-v1"
        )
        
        # 7. Log successful interaction for analytics
        if self.analytics_service:
            self.analytics_service.log_question(result, course_id, question)
            
        return result

    def retrieve_context(
        self, 
        question: str, 
        course_id: str,
        institution_id: Optional[str] = None,
        limit: int = 5
    ) -> List[RetrievedChunk]:
        """
        Retrieve relevant chunks from ChromaDB with tenant isolation.
        
        Args:
            question: The question to search for
            course_id: Course identifier for scoping the search
            institution_id: Optional institution ID for additional tenant filtering
            limit: Maximum number of chunks to retrieve (default: 5)
            
        Returns:
            List of retrieved chunks with similarity scores
        """
        if not self.chroma_client:
            logger.warning("ChromaDB not available")
            return []
            
        try:
            collection_name = f"course_{course_id}"
            try:
                collection = self.chroma_client.get_collection(name=collection_name)
            except Exception: # ValueError if not found
                logger.warning(f"Collection {collection_name} not found")
                return []
            
            # Embed question using dedicated method
            try:
                question_embedding = self.embed_question(question)
            except (ValueError, RuntimeError) as e:
                logger.error(f"Failed to embed question: {str(e)}")
                return []
            
            # Build tenant isolation filter
            where_filter = {"course_id": course_id}
            if institution_id:
                where_filter["institution_id"] = institution_id
            
            # Query with tenant isolation filter
            results = collection.query(
                query_embeddings=[question_embedding],
                n_results=limit,
                where=where_filter  # Tenant isolation
            )
            
            # Parse results
            retrieved = []
            if results['documents']:
                # results is a dict of lists of lists (batch structure)
                # Since we sent 1 query, we look at index 0
                documents = results['documents'][0]
                metadatas = results['metadatas'][0]
                distances = results['distances'][0]
                ids = results['ids'][0]
                
                for i in range(len(documents)):
                    # With cosine similarity metric, distance is already in [0, 2] range
                    # where 0 = identical, 2 = opposite
                    # Convert to similarity: similarity = 1 - (distance / 2)
                    # This gives us similarity in [0, 1] range
                    similarity = 1.0 - (distances[i] / 2.0)
                    
                    retrieved.append(RetrievedChunk(
                        text=documents[i],
                        page_number=metadatas[i].get('page_number', 0),
                        similarity_score=max(0.0, min(1.0, similarity)), # Clamp to [0, 1]
                        chunk_id=ids[i],
                        metadata=metadatas[i]
                    ))
            
            logger.info(f"Retrieved {len(retrieved)} chunks for course {course_id}")
            return retrieved
            
        except Exception as e:
            logger.error(f"Retrieval failed: {str(e)}")
            return []

    def generate_answer(
        self,
        question: str,
        context_chunks: List[RetrievedChunk],
        mode: AnswerMode
    ) -> str:
        """
        Generate answer using Gemini with strict grounding to retrieved context.
        
        Args:
            question: The student's question
            context_chunks: Retrieved chunks to use as context (ONLY source of information)
            mode: AnswerMode.FULL for complete answers, AnswerMode.HINTS for guided hints
            
        Returns:
            Generated answer text
            
        Requirements: 2.4, 12.1, 12.2, 12.3
        """
        if not genai:
            return "Generative AI service not available."
            
        if not context_chunks:
            return "No relevant information found in the syllabus to answer this question."
            
        # Construct context from ONLY retrieved chunks (strict grounding)
        context_text = "\n\n".join([
            f"[Source from Page {c.page_number}]\n{c.text}" 
            for c in context_chunks
        ])
        
        # Different prompts based on mode
        if mode == AnswerMode.HINTS:
            # HINTS mode: Provide guidance and references, not direct answers
            system_prompt = (
                "You are an academic learning assistant designed to guide students without giving direct answers. "
                "Your role is to help students learn by pointing them to relevant syllabus sections and asking guiding questions.\n\n"
                "STRICT RULES:\n"
                "1. You must ONLY reference information from the provided syllabus excerpts below\n"
                "2. Do NOT provide direct answers to the question\n"
                "3. Instead, provide:\n"
                "   - Relevant page numbers and topics from the syllabus\n"
                "   - Guiding questions to help the student think through the problem\n"
                "   - Hints about where to look in the syllabus for the answer\n"
                "4. If the syllabus excerpts don't contain relevant information, say so clearly\n"
                "5. Do NOT use any knowledge outside the provided excerpts\n\n"
                "Format your response as:\n"
                "- Key topics to review: [list topics from syllabus]\n"
                "- Relevant pages: [list page numbers]\n"
                "- Guiding questions: [questions to help student think]\n"
                "- Where to look: [specific sections to review]"
            )
            
            user_prompt = (
                f"Syllabus Excerpts:\n{context_text}\n\n"
                f"Student Question: {question}\n\n"
                f"Provide guidance and hints (not direct answers) based ONLY on the syllabus excerpts above."
            )
        else:
            # FULL mode: Provide complete answers with strict grounding
            system_prompt = (
                "You are an academic AI assistant that provides accurate, source-backed answers. "
                "You must answer questions using ONLY the information in the provided syllabus excerpts.\n\n"
                "STRICT RULES:\n"
                "1. Answer ONLY based on the provided syllabus excerpts below\n"
                "2. If the answer is not in the excerpts, explicitly state: "
                "\"I cannot answer this based on the provided syllabus materials.\"\n"
                "3. Do NOT add information from outside knowledge or make inferences beyond what's stated\n"
                "4. Do NOT hallucinate or fabricate information\n"
                "5. When answering, cite the page numbers where you found the information\n"
                "6. If the excerpts contain partial information, acknowledge what's covered and what's not\n\n"
                "Your answer should be clear, concise, and directly address the student's question."
            )
            
            user_prompt = (
                f"Syllabus Excerpts:\n{context_text}\n\n"
                f"Student Question: {question}\n\n"
                f"Answer the question using ONLY the information from the syllabus excerpts above. "
                f"Cite page numbers in your response."
            )
        
        try:
            model = genai.GenerativeModel('gemini-1.5-flash')
            response = model.generate_content(
                [system_prompt, user_prompt],
                generation_config={
                    'temperature': 0.1,  # Low temperature for more deterministic, grounded responses
                    'top_p': 0.8,
                    'top_k': 20,
                    'max_output_tokens': 1024,
                }
            )
            
            if not response or not response.text:
                logger.error("Empty response from Gemini API")
                return "Failed to generate answer: empty response from AI service."
                
            logger.info(f"Generated answer in {mode.value} mode (length: {len(response.text)} chars)")
            return response.text.strip()
             
        except Exception as e:
            logger.error(f"Generation failed: {str(e)}")
            return f"Failed to generate answer due to an error: {str(e)}"
