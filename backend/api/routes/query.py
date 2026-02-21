
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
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

@router.post("/ask", response_model=AnswerResult)
async def ask_question(
    request: QueryRequest,
    qa_service: QAService = Depends(get_qa_service)
):
    """
    Ask a question about a course syllabus.
    
    Args:
        request: QueryRequest object with question, course_id, and mode
        
    Returns:
        AnswerResult with answer, confidence, and sources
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
        
    except Exception as e:
        logger.error(f"Query failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during query processing"
        )
