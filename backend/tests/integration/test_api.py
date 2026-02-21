
from fastapi.testclient import TestClient
from main import app
import pytest
from unittest.mock import MagicMock, patch
from services.indexing import IndexingService
from services.qa_service import QAService
from models.data_models import IndexingResult, AnswerResult, ConfidenceScore, ConfidenceLevel, RiskTag

client = TestClient(app)

# Mock services to avoid real DB/GenAI calls in integration tests
@pytest.fixture
def mock_indexing_service():
    with patch("api.dependencies.IndexingService") as mock:
        yield mock.return_value

@pytest.fixture
def mock_qa_service():
    with patch("api.dependencies.QAService") as mock:
        yield mock.return_value

# We need to override dependencies in the app
# But dependencies.py uses functions. 
# Better: app.dependency_overrides

@pytest.fixture
def override_dependencies():
    mock_idx = MagicMock(spec=IndexingService)
    mock_qa = MagicMock(spec=QAService)
    
    from api.dependencies import get_indexing_service, get_qa_service
    
    app.dependency_overrides[get_indexing_service] = lambda: mock_idx
    app.dependency_overrides[get_qa_service] = lambda: mock_qa
    
    yield mock_idx, mock_qa
    
    app.dependency_overrides = {}

def test_health_check():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_upload_pdf(override_dependencies):
    mock_idx, _ = override_dependencies
    
    # Setup mock return
    mock_idx.process_pdf.return_value = IndexingResult(
        success=True,
        chunk_count=5,
        collection_id="course_123",
        errors=[]
    )
    
    files = {'file': ('test.pdf', b'%PDF-1.4...', 'application/pdf')}
    data = {'subject_name': 'Math', 'course_id': '123', 'institution_id': 'ABC'}
    
    response = client.post(
        "/api/v1/upload/", 
        files=files, 
        data=data,
        headers={"X-API-Key": "default_dev_key"}
    )
    
    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["chunk_count"] == 5

def test_query_ask(override_dependencies):
    _, mock_qa = override_dependencies
    
    # Setup mock return
    mock_qa.answer_question.return_value = AnswerResult(
        answer="The answer is 42",
        confidence=ConfidenceScore(
            level=ConfidenceLevel.HIGH,
            average_similarity=0.9,
            risk_tag=RiskTag.SOURCE_BACKED
        ),
        sources=[],
        refused=False,
        refusal_reason=None,
        processing_time_ms=100,
        system_fingerprint="test"
    )
    
    payload = {
        "question": "What is the meaning of life?",
        "course_id": "123",
        "mode": "full"
    }
    
    response = client.post(
        "/api/v1/query/ask", 
        json=payload,
        headers={"X-API-Key": "default_dev_key"}
    )
    
    assert response.status_code == 200
    assert response.json()["answer"] == "The answer is 42"
    assert response.json()["confidence"]["level"] == "high"
