
from fastapi import APIRouter, File, UploadFile, Form, Depends, HTTPException, status
from api.dependencies import get_indexing_service
from services.indexing import IndexingService
from models.data_models import IndexingResult
import logging

router = APIRouter(prefix="/upload", tags=["upload"])
logger = logging.getLogger(__name__)

@router.post("/", response_model=IndexingResult)
async def upload_file(
    file: UploadFile = File(...),
    subject_name: str = Form(...),
    course_id: str = Form(...),
    institution_id: str = Form(...),
    check_contradictions: bool = Form(True),
    indexing_service: IndexingService = Depends(get_indexing_service)
):
    """
    Upload a PDF file for indexing. 
    Automatically runs contradiction detection after indexing and flags contradictions for faculty review.
    Returns immediately with a processing status / task ID (simulated by returning result directly for MVP).
    
    Requirements: 9.1 - Run contradiction detection after chunks are indexed
    """
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    
    try:
        content = await file.read()
        
        # In a real async worker setup, this would be offloaded. 
        # For this MVP, we run it synchronously (or in threadpool via FastAPI default).
        result = indexing_service.process_pdf(
            pdf_file=content,
            subject_name=subject_name,
            course_id=course_id,
            institution_id=institution_id,
            check_contradictions=check_contradictions
        )
        
        if not result.success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Indexing failed: {'; '.join(result.errors)}"
            )
            
        return result
        
    except Exception as e:
        logger.error(f"Upload failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during upload"
        )
