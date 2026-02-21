
from fastapi.testclient import TestClient
from main import app
import pytest
from unittest.mock import MagicMock
from services.analytics import AnalyticsService
from services.qa_service import QAService
from models.data_models import AnalyticsSummary, AnswerResult, ConfidenceScore, ConfidenceLevel, RiskTag
from datetime import datetime

client = TestClient(app)

@pytest.fixture
def mock_analytics_service():
    # We mock the service to avoid real DB writes in integration test API calls
    mock = MagicMock(spec=AnalyticsService)
    
    # Setup return value for get_analytics
    mock.get_analytics.return_value = AnalyticsSummary(
        course_id="123",
        total_questions=10,
        average_confidence=0.85,
        confidence_breakdown={"high": 70.0, "medium": 20.0, "low": 10.0},
        risk_distribution={"SOURCE_BACKED": 8, "PARTIALLY_INFERRED": 2},
        most_asked_topics=[("topic_a", 5), ("topic_b", 3)],
        learning_gaps=["topic A", "topic B"],
        heatmap={1: 5, 2: 3},
        last_updated=datetime.now()
    )
    
    # Setup log_question to return True
    mock.log_question.return_value = True
    
    return mock

@pytest.fixture
def override_analytics_dependency(mock_analytics_service):
    from api.dependencies import get_analytics_service
    app.dependency_overrides[get_analytics_service] = lambda: mock_analytics_service
    yield
    app.dependency_overrides = {}

def test_get_analytics(override_analytics_dependency):
    response = client.get(
        "/api/v1/analytics/123",
        headers={"X-API-Key": "default_dev_key"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["course_id"] == "123"
    assert data["total_questions"] == 10
    assert data["average_confidence"] == 0.85
    assert "confidence_breakdown" in data
    assert data["confidence_breakdown"]["high"] == 70.0
    assert data["confidence_breakdown"]["medium"] == 20.0
    assert data["confidence_breakdown"]["low"] == 10.0
    assert "most_asked_topics" in data
    assert len(data["most_asked_topics"]) == 2
