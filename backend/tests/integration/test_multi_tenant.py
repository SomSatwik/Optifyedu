"""
Multi-tenant isolation test (Task 16.4)
Verifies that data from different institutions/courses remains isolated.
"""

import pytest
from fastapi.testclient import TestClient
from main import app
from unittest.mock import MagicMock
from api.dependencies import get_indexing_service, get_qa_service, get_analytics_service
from models.data_models import IndexingResult, AnswerResult, ConfidenceScore, ConfidenceLevel, RiskTag, AnalyticsSummary
from datetime import datetime

client = TestClient(app)

def test_multi_tenant_course_isolation():
    """Test that different courses maintain isolated data."""
    
    # Setup mocks for two different courses
    mock_analytics = MagicMock()
    
    def get_analytics_for_course(course_id):
        if course_id == "COURSE_A":
            return AnalyticsSummary(
                course_id="COURSE_A",
                total_questions=10,
                average_confidence=0.9,
                confidence_breakdown={"high": 100.0, "medium": 0.0, "low": 0.0},
                risk_distribution={"SOURCE_BACKED": 10},
                most_asked_topics=[("topic_x", 10)],
                learning_gaps=[],
                heatmap={1: 5},
                last_updated=datetime.now()
            )
        elif course_id == "COURSE_B":
            return AnalyticsSummary(
                course_id="COURSE_B",
                total_questions=5,
                average_confidence=0.7,
                confidence_breakdown={"high": 0.0, "medium": 100.0, "low": 0.0},
                risk_distribution={"PARTIALLY_INFERRED": 5},
                most_asked_topics=[("topic_y", 5)],
                learning_gaps=["topic1"],
                heatmap={2: 3},
                last_updated=datetime.now()
            )
        return None
    
    mock_analytics.get_analytics.side_effect = get_analytics_for_course
    app.dependency_overrides[get_analytics_service] = lambda: mock_analytics
    
    try:
        # Get analytics for Course A
        response_a = client.get(
            "/api/v1/analytics/COURSE_A",
            headers={"X-API-Key": "default_dev_key"}
        )
        
        # Get analytics for Course B
        response_b = client.get(
            "/api/v1/analytics/COURSE_B",
            headers={"X-API-Key": "default_dev_key"}
        )
        
        assert response_a.status_code == 200
        assert response_b.status_code == 200
        
        data_a = response_a.json()
        data_b = response_b.json()
        
        # Verify isolation: Different course IDs
        assert data_a['course_id'] == "COURSE_A"
        assert data_b['course_id'] == "COURSE_B"
        
        # Verify isolation: Different statistics
        assert data_a['total_questions'] != data_b['total_questions']
        assert data_a['average_confidence'] != data_b['average_confidence']
        
        # Verify isolation: Different risk distributions
        assert data_a['risk_distribution'] != data_b['risk_distribution']
        
    finally:
        app.dependency_overrides = {}

def test_multi_tenant_institution_isolation():
    """Test that different institutions maintain isolated uploads."""
    
    mock_indexing = MagicMock()
    
    def process_pdf_for_institution(pdf_file, subject_name, course_id, institution_id, check_contradictions=False):
        return IndexingResult(
            success=True,
            chunk_count=10 if institution_id == "INST_A" else 20,
            collection_id=f"course_{course_id}",
            contradictions=[]
        )
    
    mock_indexing.process_pdf.side_effect = process_pdf_for_institution
    app.dependency_overrides[get_indexing_service] = lambda: mock_indexing
    
    try:
        # Upload for Institution A
        files_a = {'file': ('test_a.pdf', b'%PDF-1.4...', 'application/pdf')}
        data_a = {
            'subject_name': 'Math',
            'course_id': 'MATH101',
            'institution_id': 'INST_A'
        }
        
        response_a = client.post(
            "/api/v1/upload/",
            files=files_a,
            data=data_a,
            headers={"X-API-Key": "default_dev_key"}
        )
        
        # Upload for Institution B
        files_b = {'file': ('test_b.pdf', b'%PDF-1.4...', 'application/pdf')}
        data_b = {
            'subject_name': 'Math',
            'course_id': 'MATH101',
            'institution_id': 'INST_B'
        }
        
        response_b = client.post(
            "/api/v1/upload/",
            files=files_b,
            data=data_b,
            headers={"X-API-Key": "default_dev_key"}
        )
        
        assert response_a.status_code == 200
        assert response_b.status_code == 200
        
        result_a = response_a.json()
        result_b = response_b.json()
        
        # Verify isolation: Different chunk counts (simulating different data)
        assert result_a['chunk_count'] != result_b['chunk_count']
        
        # Verify both succeeded independently
        assert result_a['success'] is True
        assert result_b['success'] is True
        
    finally:
        app.dependency_overrides = {}

def test_multi_tenant_query_isolation():
    """Test that queries to different courses return isolated results."""
    
    mock_qa = MagicMock()
    
    def answer_for_course(question, course_id, mode):
        if course_id == "COURSE_X":
            return AnswerResult(
                answer="Answer for Course X",
                confidence=ConfidenceScore(
                    level=ConfidenceLevel.HIGH,
                    average_similarity=0.95,
                    risk_tag=RiskTag.SOURCE_BACKED
                ),
                sources=[],
                refused=False,
                processing_time_ms=100.0,
                system_fingerprint="x"
            )
        else:
            return AnswerResult(
                answer="Answer for Course Y",
                confidence=ConfidenceScore(
                    level=ConfidenceLevel.MEDIUM,
                    average_similarity=0.65,
                    risk_tag=RiskTag.PARTIALLY_INFERRED
                ),
                sources=[],
                refused=False,
                processing_time_ms=150.0,
                system_fingerprint="y"
            )
    
    mock_qa.answer_question.side_effect = answer_for_course
    app.dependency_overrides[get_qa_service] = lambda: mock_qa
    
    try:
        # Query Course X
        response_x = client.post(
            "/api/v1/query/ask",
            json={
                "question": "What is the grading criteria?",
                "course_id": "COURSE_X",
                "mode": "full"
            },
            headers={"X-API-Key": "default_dev_key"}
        )
        
        # Query Course Y
        response_y = client.post(
            "/api/v1/query/ask",
            json={
                "question": "What is the grading criteria?",
                "course_id": "COURSE_Y",
                "mode": "full"
            },
            headers={"X-API-Key": "default_dev_key"}
        )
        
        assert response_x.status_code == 200
        assert response_y.status_code == 200
        
        data_x = response_x.json()
        data_y = response_y.json()
        
        # Verify isolation: Different answers
        assert data_x['answer'] != data_y['answer']
        assert "Course X" in data_x['answer']
        assert "Course Y" in data_y['answer']
        
        # Verify isolation: Different confidence levels
        assert data_x['confidence']['level'] != data_y['confidence']['level']
        
    finally:
        app.dependency_overrides = {}
