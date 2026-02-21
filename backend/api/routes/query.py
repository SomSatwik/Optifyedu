
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, field_validator
from api.dependencies import get_qa_service
from services.qa_service import QAService
from models.data_models import AnswerResult, AnswerMode
import logging

router = APIRouter(prefix="/query", tags=["query"])
logger = logging.getLogger(__name__)

class QueryRequest(BaseModel):
    question: str
    course_id: str
    mode: str = "full" # strict, hints, etc.
    
    @field_validator('question')
    @classmethod
    def validate_question(cls, v):
        if not v or not v.strip():
            raise ValueError("Question cannot be empty")
        return v.strip()

@router.post("/ask", response_model=AnswerResult)
async def ask_question(
    request: QueryRequest,
    qa_service: QAService = Depends(get_qa_service)
):
    """
    Ask a question about a course syllabus.
    
    Handles errors:
    - Empty question: Returns 400 Bad Request
    - No chunks retrieved: Handled by QA service (returns answer with low confidence)
    - API failures: Returns 500 Internal Server Error
    
    Args:
        request: QueryRequest object with question, course_id, and mode
        
    Returns:
        AnswerResult with answer, confidence, and sources
        
    Requirements: 14.2
    """
    try:
        # Map string mode to Enum
        try:
            mode_enum = AnswerMode(request.mode.lower())
        except ValueError:
            mode_enum = AnswerMode.FULL # Default fallback
            
        result = qa_service.answer_question(
            question=request.question,
            course_id=request.course_id,
            mode=mode_enum
        )
        
        return result
        
    except ValueError as e:
        # Handle validation errors (empty question, etc.)
        logger.warning(f"Validation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except RuntimeError as e:
        # Handle API failures (Gemini API errors, etc.)
        logger.error(f"API failure: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process question: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Query failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during query processing"
        )
