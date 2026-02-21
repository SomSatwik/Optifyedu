"""
Property tests for Analytics Service (Tasks 8.2, 8.4, 8.6, 8.8)
Tests audit logging, confidence breakdown, learning gaps, and heatmap properties.
"""

import pytest
from hypothesis import given, strategies as st, assume
from services.analytics import AnalyticsService
from models.data_models import AnswerResult, ConfidenceScore, ConfidenceLevel, RiskTag
import tempfile
import os

@pytest.fixture
def analytics_service():
    """Create analytics service with temporary database."""
    with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as f:
        db_path = f.name
    service = AnalyticsService(db_path=db_path)
    yield service
    os.unlink(db_path)

# Task 8.2: Property tests for audit logging
@given(
    st.text(min_size=1, max_size=100),
    st.text(min_size=1, max_size=50),
    st.floats(min_value=0.0, max_value=1.0)
)
def test_audit_log_completeness(question, course_id, confidence):
    """Property: All logged questions should be retrievable."""
    with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as f:
        db_path = f.name
    
    service = AnalyticsService(db_path=db_path)
    
    # Log a question
    result = AnswerResult(
        answer="Test answer",
        confidence=ConfidenceScore(
            level=ConfidenceLevel.HIGH if confidence > 0.7 else ConfidenceLevel.LOW,
            average_similarity=confidence,
            risk_tag=RiskTag.SOURCE_BACKED
        ),
        sources=[],
        refused=False
    )
    
    service.log_question(result, course_id, question)
    
    # Property: Logged data should be retrievable
    analytics = service.get_analytics(course_id)
    assert analytics is not None
    assert analytics.total_questions >= 1
    
    os.unlink(db_path)

# Task 8.4: Property test for confidence breakdown
@given(st.lists(st.floats(min_value=0.0, max_value=1.0), min_size=1, max_size=50))
def test_confidence_distribution_properties(confidences):
    """Property: Confidence distribution should sum to total questions."""
    with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as f:
        db_path = f.name
    
    service = AnalyticsService(db_path=db_path)
    course_id = "TEST_COURSE"
    
    # Log multiple questions with varying confidence
    for i, conf in enumerate(confidences):
        result = AnswerResult(
            answer=f"Answer {i}",
            confidence=ConfidenceScore(
                level=ConfidenceLevel.HIGH if conf > 0.7 else ConfidenceLevel.MEDIUM if conf > 0.4 else ConfidenceLevel.LOW,
                average_similarity=conf,
                risk_tag=RiskTag.SOURCE_BACKED if conf > 0.7 else RiskTag.PARTIALLY_INFERRED
            ),
            sources=[],
            refused=False
        )
        service.log_question(result, course_id, f"Question {i}")
    
    analytics = service.get_analytics(course_id)
    
    # Property: Risk distribution should sum to total questions
    total_in_distribution = sum(analytics.risk_distribution.values())
    assert total_in_distribution == analytics.total_questions
    
    # Property: Average confidence should be within bounds
    assert 0.0 <= analytics.average_confidence <= 1.0
    
    os.unlink(db_path)

# Task 8.6: Property tests for learning gap detection
@given(st.lists(st.floats(min_value=0.0, max_value=0.3), min_size=1, max_size=10))
def test_learning_gaps_identification(low_confidences):
    """Property: Learning gaps should only include low confidence queries."""
    with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as f:
        db_path = f.name
    
    service = AnalyticsService(db_path=db_path)
    course_id = "GAP_TEST"
    
    # Log low confidence questions
    for i, conf in enumerate(low_confidences):
        result = AnswerResult(
            answer=f"Answer {i}",
            confidence=ConfidenceScore(
                level=ConfidenceLevel.LOW,
                average_similarity=conf,
                risk_tag=RiskTag.SPECULATIVE
            ),
            sources=[],
            refused=False
        )
        service.log_question(result, course_id, f"Low confidence question {i}")
    
    analytics = service.get_analytics(course_id)
    
    # Property: Learning gaps should be non-empty for low confidence queries
    assert len(analytics.learning_gaps) > 0
    assert len(analytics.learning_gaps) <= min(10, len(low_confidences))
    
    os.unlink(db_path)

# Task 8.8: Property tests for heatmap
def test_heatmap_structure():
    """Property: Heatmap should be a valid dictionary structure."""
    with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as f:
        db_path = f.name
    
    service = AnalyticsService(db_path=db_path)
    course_id = "HEATMAP_TEST"
    
    # Log some questions
    result = AnswerResult(
        answer="Test",
        confidence=ConfidenceScore(
            level=ConfidenceLevel.HIGH,
            average_similarity=0.9,
            risk_tag=RiskTag.SOURCE_BACKED
        ),
        sources=[],
        refused=False
    )
    service.log_question(result, course_id, "Test question")
    
    analytics = service.get_analytics(course_id)
    
    # Property: Heatmap should be a dictionary
    assert isinstance(analytics.heatmap, dict)
    
    # Property: Heatmap keys should be integers (page numbers)
    for key in analytics.heatmap.keys():
        assert isinstance(key, int)
        assert key > 0
    
    # Property: Heatmap values should be non-negative integers (counts)
    for value in analytics.heatmap.values():
        assert isinstance(value, int)
        assert value >= 0
    
    os.unlink(db_path)

def test_export_logs_json_validity():
    """Property: Exported logs should be valid JSON."""
    import json
    
    with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as f:
        db_path = f.name
    
    service = AnalyticsService(db_path=db_path)
    course_id = "EXPORT_TEST"
    
    # Log a question
    result = AnswerResult(
        answer="Test",
        confidence=ConfidenceScore(
            level=ConfidenceLevel.HIGH,
            average_similarity=0.9,
            risk_tag=RiskTag.SOURCE_BACKED
        ),
        sources=[],
        refused=False
    )
    service.log_question(result, course_id, "Test question")
    
    # Export logs
    json_str = service.export_logs(course_id)
    
    # Property: Should be valid JSON
    logs = json.loads(json_str)
    assert isinstance(logs, list)
    
    # Property: Each log should have required fields
    for log in logs:
        assert 'course_id' in log
        assert 'question' in log
        assert 'confidence_level' in log
    
    os.unlink(db_path)
