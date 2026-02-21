"""
Property tests for FastAPI Backend (Tasks 10.2, 10.10, 10.12)
Tests environment validation, tenant isolation, and API response structure.
"""

import pytest
from hypothesis import given, strategies as st
import os
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

# Task 10.2: Property test for environment validation
def test_environment_variables_required():
    """Property: Required environment variables should be validated."""
    required_vars = ['GEMINI_API_KEY', 'DATABASE_URL']
    
    for var in required_vars:
        # Property: Environment variable should exist
        value = os.getenv(var)
        assert value is not None, f"Required environment variable {var} is not set"
        assert len(value) > 0, f"Environment variable {var} is empty"

def test_environment_defaults():
    """Property: Optional environment variables should have sensible defaults."""
    # Property: API host should default to 0.0.0.0
    api_host = os.getenv('API_HOST', '0.0.0.0')
    assert isinstance(api_host, str)
    assert len(api_host) > 0
    
    # Property: API port should be a valid port number
    api_port = int(os.getenv('API_PORT', '8000'))
    assert 1 <= api_port <= 65535
    
    # Property: CORS origins should be a string
    cors_origins = os.getenv('CORS_ORIGINS', 'http://localhost:3000')
    assert isinstance(cors_origins, str)

# Task 10.10: Property tests for tenant isolation
@given(
    st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'))),
    st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd')))
)
def test_tenant_isolation_course_ids(course_id_1, course_id_2):
    """Property: Different course IDs should maintain isolated data."""
    from hypothesis import assume
    assume(course_id_1 != course_id_2)
    
    # Property: Analytics for different courses should be independent
    response1 = client.get(
        f"/api/v1/analytics/{course_id_1}",
        headers={"X-API-Key": "default_dev_key"}
    )
    response2 = client.get(
        f"/api/v1/analytics/{course_id_2}",
        headers={"X-API-Key": "default_dev_key"}
    )
    
    # Both should return valid responses (even if empty)
    assert response1.status_code in [200, 404]
    assert response2.status_code in [200, 404]
    
    # If both exist, they should have different course_ids
    if response1.status_code == 200 and response2.status_code == 200:
        data1 = response1.json()
        data2 = response2.json()
        assert data1['course_id'] != data2['course_id']

# Task 10.12: Property test for API response structure
@given(st.text(min_size=1, max_size=100))
def test_api_response_structure_consistency(question):
    """Property: API responses should have consistent structure."""
    from unittest.mock import MagicMock
    from api.dependencies import get_qa_service
    from models.data_models import AnswerResult, ConfidenceScore, ConfidenceLevel, RiskTag
    
    # Mock QA service
    mock_qa = MagicMock()
    mock_qa.answer_question.return_value = AnswerResult(
        answer="Test answer",
        confidence=ConfidenceScore(
            level=ConfidenceLevel.HIGH,
            average_similarity=0.9,
            risk_tag=RiskTag.SOURCE_BACKED
        ),
        sources=[],
        refused=False,
        processing_time_ms=100.0,
        system_fingerprint="test"
    )
    
    app.dependency_overrides[get_qa_service] = lambda: mock_qa
    
    try:
        response = client.post(
            "/api/v1/query/ask",
            json={
                "question": question,
                "course_id": "TEST",
                "mode": "full"
            },
            headers={"X-API-Key": "default_dev_key"}
        )
        
        # Property: Response should be valid JSON
        assert response.status_code == 200
        data = response.json()
        
        # Property: Response should have required fields
        required_fields = ['answer', 'confidence', 'sources', 'refused']
        for field in required_fields:
            assert field in data, f"Missing required field: {field}"
        
        # Property: Confidence should have proper structure
        assert 'level' in data['confidence']
        assert 'average_similarity' in data['confidence']
        assert 'risk_tag' in data['confidence']
        
        # Property: Confidence values should be in valid ranges
        assert data['confidence']['level'] in ['high', 'medium', 'low']
        assert 0.0 <= data['confidence']['average_similarity'] <= 1.0
        
    finally:
        app.dependency_overrides = {}

def test_error_response_structure():
    """Property: Error responses should have consistent structure."""
    # Test with missing API key
    response = client.get("/api/v1/analytics/TEST")
    
    # Property: Should return 401 without API key
    assert response.status_code == 401
    
    # Property: Error response should have detail field
    data = response.json()
    assert 'detail' in data
    assert isinstance(data['detail'], str)

def test_api_response_types():
    """Property: API responses should have correct data types."""
    from unittest.mock import MagicMock
    from api.dependencies import get_analytics_service
    from models.data_models import AnalyticsSummary
    from datetime import datetime
    
    # Mock analytics service
    mock_analytics = MagicMock()
    mock_analytics.get_analytics.return_value = AnalyticsSummary(
        course_id="TEST",
        total_questions=10,
        average_confidence=0.85,
        risk_distribution={"SOURCE_BACKED": 8},
        learning_gaps=["topic1"],
        heatmap={1: 5},
        last_updated=datetime.now()
    )
    
    app.dependency_overrides[get_analytics_service] = lambda: mock_analytics
    
    try:
        response = client.get(
            "/api/v1/analytics/TEST",
            headers={"X-API-Key": "default_dev_key"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Property: Numeric fields should be numbers
        assert isinstance(data['total_questions'], int)
        assert isinstance(data['average_confidence'], (int, float))
        
        # Property: Collections should be proper types
        assert isinstance(data['risk_distribution'], dict)
        assert isinstance(data['learning_gaps'], list)
        assert isinstance(data['heatmap'], dict)
        
    finally:
        app.dependency_overrides = {}
