"""
Integration test for coverage heatmap API endpoint
"""
import pytest
import os
from fastapi.testclient import TestClient
from unittest.mock import MagicMock
from api.dependencies import get_analytics_service
from api.middleware import get_api_key
from models.data_models import CoverageHeatmap, HeatmapSection

# Set required environment variables before importing app
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost/test")
os.environ.setdefault("GEMINI_API_KEY", "test_key")
os.environ.setdefault("API_KEY", "test_api_key")

from main import app

client = TestClient(app)

# Mock API key dependency for tests
def mock_api_key():
    return "test_api_key"

app.dependency_overrides[get_api_key] = mock_api_key


def test_get_coverage_heatmap_endpoint():
    """Test GET /api/v1/analytics/{course_id}/heatmap endpoint"""
    
    # Mock analytics service
    mock_service = MagicMock()
    mock_heatmap = CoverageHeatmap(
        sections=[
            HeatmapSection(
                page_range=(1, 5),
                topic="Pages 1-5",
                query_count=20,
                intensity=1.0
            ),
            HeatmapSection(
                page_range=(6, 10),
                topic="Pages 6-10",
                query_count=10,
                intensity=0.5
            )
        ]
    )
    mock_service.get_coverage_heatmap.return_value = mock_heatmap
    
    # Override dependency
    app.dependency_overrides[get_analytics_service] = lambda: mock_service
    
    try:
        # Make request
        response = client.get("/api/v1/analytics/test_course_123/heatmap")
        
        # Verify response
        assert response.status_code == 200
        data = response.json()
        
        assert "sections" in data
        assert len(data["sections"]) == 2
        
        # Verify first section
        section1 = data["sections"][0]
        assert section1["page_range"] == [1, 5]
        assert section1["topic"] == "Pages 1-5"
        assert section1["query_count"] == 20
        assert section1["intensity"] == 1.0
        
        # Verify second section
        section2 = data["sections"][1]
        assert section2["page_range"] == [6, 10]
        assert section2["topic"] == "Pages 6-10"
        assert section2["query_count"] == 10
        assert section2["intensity"] == 0.5
        
    finally:
        # Clean up
        app.dependency_overrides.clear()


def test_get_coverage_heatmap_with_custom_page_range():
    """Test GET /api/v1/analytics/{course_id}/heatmap with custom page_range_size parameter"""
    
    # Mock analytics service
    mock_service = MagicMock()
    mock_heatmap = CoverageHeatmap(sections=[])
    mock_service.get_coverage_heatmap.return_value = mock_heatmap
    
    # Override dependencies
    app.dependency_overrides[get_api_key] = mock_api_key
    app.dependency_overrides[get_analytics_service] = lambda: mock_service
    
    try:
        # Make request with custom page_range_size
        response = client.get("/api/v1/analytics/test_course_123/heatmap?page_range_size=10")
        
        # Verify response
        assert response.status_code == 200
        
        # Verify the service was called with correct parameters
        mock_service.get_coverage_heatmap.assert_called_once_with("test_course_123", 10)
        
    finally:
        # Clean up
        app.dependency_overrides.clear()


def test_get_coverage_heatmap_empty():
    """Test GET /api/v1/analytics/{course_id}/heatmap with no data"""
    
    # Mock analytics service returning empty heatmap
    mock_service = MagicMock()
    mock_heatmap = CoverageHeatmap(sections=[])
    mock_service.get_coverage_heatmap.return_value = mock_heatmap
    
    # Override dependencies
    app.dependency_overrides[get_api_key] = mock_api_key
    app.dependency_overrides[get_analytics_service] = lambda: mock_service
    
    try:
        # Make request
        response = client.get("/api/v1/analytics/test_course_123/heatmap")
        
        # Verify response
        assert response.status_code == 200
        data = response.json()
        
        assert "sections" in data
        assert len(data["sections"]) == 0
        
    finally:
        # Clean up
        app.dependency_overrides.clear()


def test_get_coverage_heatmap_error():
    """Test GET /api/v1/analytics/{course_id}/heatmap when service returns None"""
    
    # Mock analytics service returning None (error case)
    mock_service = MagicMock()
    mock_service.get_coverage_heatmap.return_value = None
    
    # Override dependencies
    app.dependency_overrides[get_api_key] = mock_api_key
    app.dependency_overrides[get_analytics_service] = lambda: mock_service
    
    try:
        # Make request
        response = client.get("/api/v1/analytics/test_course_123/heatmap")
        
        # Verify error response
        assert response.status_code == 500
        data = response.json()
        assert "detail" in data
        assert "Failed to generate coverage heatmap" in data["detail"]
        
    finally:
        # Clean up
        app.dependency_overrides.clear()
