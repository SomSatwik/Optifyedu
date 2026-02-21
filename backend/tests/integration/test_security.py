
from fastapi.testclient import TestClient
from main import app
from api.middleware import global_limiter, RateLimiter
import pytest

client = TestClient(app)

def test_missing_api_key():
    response = client.get("/api/v1/analytics/123")
    assert response.status_code == 401
    assert "Missing API Key" in response.json()["detail"]

def test_invalid_api_key():
    response = client.get(
        "/api/v1/analytics/123",
        headers={"X-API-Key": "wrong_key"}
    )
    assert response.status_code == 403
    assert "Invalid API Key" in response.json()["detail"]

def test_rate_limiting():
    # Override global_limiter with a strict one (2 req/min)
    strict_limiter = RateLimiter(requests_per_minute=2)
    app.dependency_overrides[global_limiter] = strict_limiter
    
    try:
        # Req 1: OK
        res1 = client.get("/api/v1/analytics/123", headers={"X-API-Key": "default_dev_key"})
        assert res1.status_code != 429
        
        # Req 2: OK
        res2 = client.get("/api/v1/analytics/123", headers={"X-API-Key": "default_dev_key"})
        assert res2.status_code != 429
        
        # Req 3: Blocked
        res3 = client.get("/api/v1/analytics/123", headers={"X-API-Key": "default_dev_key"})
        assert res3.status_code == 429
        assert "Rate limit exceeded" in res3.json()["detail"]
        
    finally:
        app.dependency_overrides = {}
