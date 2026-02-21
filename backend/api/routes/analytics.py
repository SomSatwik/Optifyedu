
from fastapi import APIRouter, Depends, HTTPException, status
from api.dependencies import get_analytics_service
from services.analytics import AnalyticsService
from models.data_models import AnalyticsSummary, CoverageHeatmap
from datetime import datetime
from typing import Optional
from fastapi import Query
import logging

router = APIRouter(prefix="/analytics", tags=["analytics"])
logger = logging.getLogger(__name__)

@router.get("/{course_id}", response_model=AnalyticsSummary)
async def get_course_analytics(
    course_id: str,
    start_date: Optional[datetime] = Query(None, description="Filter analytics from this date (ISO format)"),
    end_date: Optional[datetime] = Query(None, description="Filter analytics until this date (ISO format)"),
    analytics_service: AnalyticsService = Depends(get_analytics_service)
):
    """
    Get analytics summary for a course with optional date range filtering.
    
    Args:
        course_id: UUID of the course
        start_date: Optional start date for filtering (ISO format)
        end_date: Optional end date for filtering (ISO format)
        
    Returns:
        AnalyticsSummary with aggregated statistics
        
    Requirements: 14.3
    """
    try:
        summary = analytics_service.get_analytics(
            course_id,
            start_date=start_date,
            end_date=end_date
        )
        
        if not summary:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Analytics not found for course {course_id}"
            )
            
        return summary
        
    except Exception as e:
        logger.error(f"Failed to get analytics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve analytics: {str(e)}"
        )

@router.get("/{course_id}/heatmap", response_model=CoverageHeatmap)
async def get_coverage_heatmap(
    course_id: str,
    page_range_size: int = 5,
    analytics_service: AnalyticsService = Depends(get_analytics_service)
):
    """
    Get coverage heatmap for a course showing query frequency by page ranges.
    
    Args:
        course_id: UUID of the course
        page_range_size: Number of pages per heatmap section (default: 5)
    
    Returns:
        CoverageHeatmap with sections showing query frequency and intensity
    """
    heatmap = analytics_service.get_coverage_heatmap(course_id, page_range_size)
    
    if heatmap is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate coverage heatmap for course {course_id}"
        )
        
    return heatmap

from fastapi import Query
from typing import Optional
from datetime import datetime
from models.data_models import AuditLogFilters, AuditLogEntry
from fastapi.responses import Response

@router.get("/{course_id}/audit-log")
async def get_audit_log(
    course_id: str,
    confidence_level: Optional[str] = Query(None, description="Filter by confidence level: high, medium, low"),
    risk_tag: Optional[str] = Query(None, description="Filter by risk tag: SOURCE_BACKED, PARTIALLY_INFERRED, OUTSIDE_SYLLABUS"),
    start_date: Optional[datetime] = Query(None, description="Filter by start date (ISO format)"),
    end_date: Optional[datetime] = Query(None, description="Filter by end date (ISO format)"),
    analytics_service: AnalyticsService = Depends(get_analytics_service)
):
    """
    Get filtered audit log entries for a course.
    
    Args:
        course_id: UUID of the course
        confidence_level: Optional filter by confidence level
        risk_tag: Optional filter by risk tag
        start_date: Optional filter by start date
        end_date: Optional filter by end date
    
    Returns:
        List of AuditLogEntry objects matching the filters
    """
    try:
        filters = AuditLogFilters(
            course_id=course_id,
            confidence_level=confidence_level,
            risk_tag=risk_tag,
            start_date=start_date,
            end_date=end_date
        )
        
        audit_entries = analytics_service.get_audit_log(filters)
        
        # Convert to dict for JSON serialization
        return [
            {
                "timestamp": entry.timestamp.isoformat() if entry.timestamp else None,
                "question": entry.question,
                "answer": entry.answer,
                "confidence": {
                    "level": entry.confidence.level.value,
                    "average_similarity": entry.confidence.average_similarity,
                    "risk_tag": entry.confidence.risk_tag.value
                },
                "sources": entry.sources,
                "grounding_validated": entry.grounding_validated,
                "user_id": entry.user_id,
                "course_id": entry.course_id,
                "question_id": entry.question_id
            }
            for entry in audit_entries
        ]
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Failed to get audit log: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve audit log: {str(e)}"
        )

@router.get("/{course_id}/audit-log/export")
async def export_audit_log(
    course_id: str,
    format: str = Query("json", description="Export format: json or csv"),
    confidence_level: Optional[str] = Query(None, description="Filter by confidence level: high, medium, low"),
    risk_tag: Optional[str] = Query(None, description="Filter by risk tag: SOURCE_BACKED, PARTIALLY_INFERRED, OUTSIDE_SYLLABUS"),
    start_date: Optional[datetime] = Query(None, description="Filter by start date (ISO format)"),
    end_date: Optional[datetime] = Query(None, description="Filter by end date (ISO format)"),
    analytics_service: AnalyticsService = Depends(get_analytics_service)
):
    """
    Export filtered audit log entries as CSV or JSON.
    
    Args:
        course_id: UUID of the course
        format: Export format (json or csv)
        confidence_level: Optional filter by confidence level
        risk_tag: Optional filter by risk tag
        start_date: Optional filter by start date
        end_date: Optional filter by end date
    
    Returns:
        Audit log data in the requested format
    """
    try:
        if format not in ["json", "csv"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Format must be 'json' or 'csv'"
            )
        
        filters = AuditLogFilters(
            course_id=course_id,
            confidence_level=confidence_level,
            risk_tag=risk_tag,
            start_date=start_date,
            end_date=end_date
        )
        
        export_data = analytics_service.export_logs(filters=filters, format=format)
        
        if format == "csv":
            return Response(
                content=export_data,
                media_type="text/csv",
                headers={"Content-Disposition": f"attachment; filename=audit_log_{course_id}.csv"}
            )
        else:
            return Response(
                content=export_data,
                media_type="application/json",
                headers={"Content-Disposition": f"attachment; filename=audit_log_{course_id}.json"}
            )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Failed to export audit log: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export audit log: {str(e)}"
        )


@router.get("/{course_id}/contradictions")
async def get_contradictions(
    course_id: str,
    resolved: Optional[bool] = Query(None, description="Filter by resolved status"),
    analytics_service: AnalyticsService = Depends(get_analytics_service)
):
    """
    Get flagged contradictions for faculty review.
    
    Args:
        course_id: UUID of the course
        resolved: Optional filter by resolved status (True/False/None for all)
    
    Returns:
        List of contradiction objects with chunk pairs and metadata
        
    Requirements: 9.1 - Flag contradictions for faculty review
    """
    try:
        contradictions = analytics_service.get_contradictions(course_id, resolved)
        
        # Convert to dict for JSON serialization
        return [
            {
                "id": c.get("id"),
                "chunk1_id": c.get("chunk1_id"),
                "chunk2_id": c.get("chunk2_id"),
                "chunk1_text": c.get("chunk1_text"),
                "chunk2_text": c.get("chunk2_text"),
                "page1": c.get("page1"),
                "page2": c.get("page2"),
                "similarity_score": c.get("similarity_score"),
                "contradiction_confidence": c.get("contradiction_confidence"),
                "resolved": c.get("resolved"),
                "flagged_at": c.get("flagged_at").isoformat() if c.get("flagged_at") else None
            }
            for c in contradictions
        ]
        
    except Exception as e:
        logger.error(f"Failed to get contradictions: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve contradictions: {str(e)}"
        )
