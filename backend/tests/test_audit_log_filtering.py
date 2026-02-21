"""
Unit tests for audit log filtering and export functionality.

Tests Requirements 10.3 and 10.5:
- Filtering by confidence level, risk tag, and date range
- Export in CSV and JSON formats
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch
from models.data_models import (
    AuditLogFilters, ConfidenceLevel, RiskTag, 
    ConfidenceScore, AnswerResult, RetrievedChunk
)
from services.analytics import AnalyticsService
import json
import csv
import io


class TestAuditLogFilters:
    """Test AuditLogFilters data model validation"""
    
    def test_valid_filters(self):
        """Test creating valid AuditLogFilters"""
        filters = AuditLogFilters(
            course_id="test-course-123",
            confidence_level="high",
            risk_tag="SOURCE_BACKED",
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 12, 31)
        )
        filters.validate()
        assert filters.course_id == "test-course-123"
    
    def test_filters_without_optional_fields(self):
        """Test filters with only required course_id"""
        filters = AuditLogFilters(course_id="test-course-123")
        filters.validate()
        assert filters.confidence_level is None
        assert filters.risk_tag is None
    
    def test_invalid_confidence_level(self):
        """Test validation fails for invalid confidence level"""
        filters = AuditLogFilters(
            course_id="test-course-123",
            confidence_level="invalid"
        )
        with pytest.raises(ValueError, match="confidence_level must be"):
            filters.validate()
    
    def test_invalid_risk_tag(self):
        """Test validation fails for invalid risk tag"""
        filters = AuditLogFilters(
            course_id="test-course-123",
            risk_tag="INVALID_TAG"
        )
        with pytest.raises(ValueError, match="risk_tag must be"):
            filters.validate()
    
    def test_invalid_date_range(self):
        """Test validation fails when start_date is after end_date"""
        filters = AuditLogFilters(
            course_id="test-course-123",
            start_date=datetime(2024, 12, 31),
            end_date=datetime(2024, 1, 1)
        )
        with pytest.raises(ValueError, match="start_date must be before"):
            filters.validate()
    
    def test_empty_course_id(self):
        """Test validation fails for empty course_id"""
        filters = AuditLogFilters(course_id="")
        with pytest.raises(ValueError, match="course_id cannot be empty"):
            filters.validate()


@pytest.fixture
def mock_db_connection():
    """Create a mock database connection with cursor"""
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    
    # Configure cursor to support both regular and RealDictCursor
    def cursor_factory(cursor_factory=None):
        return mock_cursor
    
    mock_conn.cursor = cursor_factory
    return mock_conn, mock_cursor


@pytest.fixture
def analytics_service_with_mock():
    """Create analytics service with mocked database connection"""
    with patch.dict('os.environ', {'DATABASE_URL': 'postgresql://test:test@localhost/test'}):
        service = AnalyticsService()
        return service


class TestAuditLogFiltering:
    """Test audit log filtering functionality"""
    
    def test_filter_by_confidence_level(self, analytics_service_with_mock, mock_db_connection):
        """Test filtering audit log by confidence level"""
        mock_conn, mock_cursor = mock_db_connection
        
        # Mock database responses
        mock_cursor.fetchall.side_effect = [
            # Questions query result
            [{
                'id': 'q1',
                'course_id': 'course-123',
                'user_id': 'user-456',
                'question_text': 'High confidence question?',
                'answer_text': 'Answer',
                'confidence_level': 'high',
                'average_similarity': 0.85,
                'risk_tag': 'SOURCE_BACKED',
                'refused': False,
                'refusal_reason': None,
                'created_at': datetime.now()
            }],
            # Sources query result
            [{'chunk_id': 'chunk-1'}]
        ]
        
        with patch.object(analytics_service_with_mock, '_get_connection', return_value=mock_conn):
            filters = AuditLogFilters(
                course_id="course-123",
                confidence_level="high"
            )
            
            audit_entries = analytics_service_with_mock.get_audit_log(filters)
            
            assert len(audit_entries) == 1
            assert audit_entries[0].confidence.level == ConfidenceLevel.HIGH
            assert audit_entries[0].question == "High confidence question?"
            
            # Verify SQL query included confidence filter
            call_args = mock_cursor.execute.call_args_list[0]
            assert "confidence_level" in call_args[0][0]
    
    def test_filter_by_risk_tag(self, analytics_service_with_mock, mock_db_connection):
        """Test filtering audit log by risk tag"""
        mock_conn, mock_cursor = mock_db_connection
        
        mock_cursor.fetchall.side_effect = [
            [{
                'id': 'q1',
                'course_id': 'course-123',
                'user_id': 'user-456',
                'question_text': 'Outside syllabus question?',
                'answer_text': '',
                'confidence_level': 'low',
                'average_similarity': 0.35,
                'risk_tag': 'OUTSIDE_SYLLABUS',
                'refused': True,
                'refusal_reason': 'Outside scope',
                'created_at': datetime.now()
            }],
            []  # No sources
        ]
        
        with patch.object(analytics_service_with_mock, '_get_connection', return_value=mock_conn):
            filters = AuditLogFilters(
                course_id="course-123",
                risk_tag="OUTSIDE_SYLLABUS"
            )
            
            audit_entries = analytics_service_with_mock.get_audit_log(filters)
            
            assert len(audit_entries) == 1
            assert audit_entries[0].confidence.risk_tag == RiskTag.OUTSIDE_SYLLABUS
            # Note: refused field is tested separately in integration tests
    
    def test_filter_by_date_range(self, analytics_service_with_mock, mock_db_connection):
        """Test filtering audit log by date range"""
        mock_conn, mock_cursor = mock_db_connection
        
        test_date = datetime(2024, 6, 15, 10, 30)
        mock_cursor.fetchall.side_effect = [
            [{
                'id': 'q1',
                'course_id': 'course-123',
                'user_id': 'user-456',
                'question_text': 'Question in range?',
                'answer_text': 'Answer',
                'confidence_level': 'high',
                'average_similarity': 0.85,
                'risk_tag': 'SOURCE_BACKED',
                'refused': False,
                'refusal_reason': None,
                'created_at': test_date
            }],
            [{'chunk_id': 'chunk-1'}]
        ]
        
        with patch.object(analytics_service_with_mock, '_get_connection', return_value=mock_conn):
            filters = AuditLogFilters(
                course_id="course-123",
                start_date=datetime(2024, 6, 1),
                end_date=datetime(2024, 6, 30)
            )
            
            audit_entries = analytics_service_with_mock.get_audit_log(filters)
            
            assert len(audit_entries) == 1
            assert audit_entries[0].timestamp == test_date
            
            # Verify date filters in SQL
            call_args = mock_cursor.execute.call_args_list[0]
            assert "created_at >=" in call_args[0][0]
            assert "created_at <=" in call_args[0][0]
    
    def test_no_matching_filters(self, analytics_service_with_mock, mock_db_connection):
        """Test filtering returns empty list when no matches"""
        mock_conn, mock_cursor = mock_db_connection
        
        mock_cursor.fetchall.return_value = []
        
        with patch.object(analytics_service_with_mock, '_get_connection', return_value=mock_conn):
            filters = AuditLogFilters(
                course_id="course-123",
                confidence_level="high"
            )
            
            audit_entries = analytics_service_with_mock.get_audit_log(filters)
            
            assert len(audit_entries) == 0


class TestAuditLogExport:
    """Test audit log export functionality"""
    
    def test_export_json_format(self, analytics_service_with_mock, mock_db_connection):
        """Test exporting audit log in JSON format"""
        mock_conn, mock_cursor = mock_db_connection
        
        mock_cursor.fetchall.side_effect = [
            [{
                'id': 'q1',
                'course_id': 'course-123',
                'user_id': 'user-456',
                'question_text': 'Test question?',
                'answer_text': 'Test answer',
                'confidence_level': 'high',
                'average_similarity': 0.9,
                'risk_tag': 'SOURCE_BACKED',
                'refused': False,
                'refusal_reason': None,
                'created_at': datetime.now()
            }],
            [{'chunk_id': 'chunk-1', 'chunk_text': 'Source', 'page_number': 1, 'similarity_score': 0.9}]
        ]
        
        with patch.object(analytics_service_with_mock, '_get_connection', return_value=mock_conn):
            filters = AuditLogFilters(course_id="course-123")
            export_data = analytics_service_with_mock.export_logs(filters=filters, format="json")
            
            # Verify it's valid JSON
            logs = json.loads(export_data)
            
            assert isinstance(logs, list)
            assert len(logs) == 1
            
            # Verify structure
            log = logs[0]
            assert log["question"] == "Test question?"
            assert log["answer"] == "Test answer"
            assert log["confidence_level"] == "high"
            assert log["risk_tag"] == "SOURCE_BACKED"
    
    def test_export_csv_format(self, analytics_service_with_mock, mock_db_connection):
        """Test exporting audit log in CSV format"""
        mock_conn, mock_cursor = mock_db_connection
        
        mock_cursor.fetchall.side_effect = [
            [{
                'id': 'q1',
                'course_id': 'course-123',
                'user_id': 'user-456',
                'question_text': 'Test question?',
                'answer_text': 'Test answer',
                'confidence_level': 'high',
                'average_similarity': 0.9,
                'risk_tag': 'SOURCE_BACKED',
                'refused': False,
                'refusal_reason': None,
                'created_at': datetime.now()
            }],
            [{'chunk_id': 'chunk-1', 'chunk_text': 'Source', 'page_number': 1, 'similarity_score': 0.9}]
        ]
        
        with patch.object(analytics_service_with_mock, '_get_connection', return_value=mock_conn):
            filters = AuditLogFilters(course_id="course-123")
            export_data = analytics_service_with_mock.export_logs(filters=filters, format="csv")
            
            # Verify it's valid CSV
            csv_reader = csv.DictReader(io.StringIO(export_data))
            rows = list(csv_reader)
            
            assert len(rows) == 1
            
            # Verify CSV headers and data
            row = rows[0]
            assert row["question"] == "Test question?"
            assert row["confidence_level"] == "high"
    
    def test_export_with_filters(self, analytics_service_with_mock, mock_db_connection):
        """Test exporting with filters applied"""
        mock_conn, mock_cursor = mock_db_connection
        
        mock_cursor.fetchall.side_effect = [
            [{
                'id': 'q1',
                'course_id': 'course-123',
                'user_id': 'user-456',
                'question_text': 'High confidence question?',
                'answer_text': 'Answer',
                'confidence_level': 'high',
                'average_similarity': 0.9,
                'risk_tag': 'SOURCE_BACKED',
                'refused': False,
                'refusal_reason': None,
                'created_at': datetime.now()
            }],
            [{'chunk_id': 'chunk-1', 'chunk_text': 'Source', 'page_number': 1, 'similarity_score': 0.9}]
        ]
        
        with patch.object(analytics_service_with_mock, '_get_connection', return_value=mock_conn):
            filters = AuditLogFilters(
                course_id="course-123",
                confidence_level="high"
            )
            export_data = analytics_service_with_mock.export_logs(filters=filters, format="json")
            
            logs = json.loads(export_data)
            
            # All exported logs should match the filter
            for log in logs:
                assert log["confidence_level"] == "high"
    
    def test_backward_compatibility(self, analytics_service_with_mock, mock_db_connection):
        """Test that old API (course_id parameter) still works"""
        mock_conn, mock_cursor = mock_db_connection
        
        mock_cursor.fetchall.side_effect = [
            [{
                'id': 'q1',
                'course_id': 'course-123',
                'user_id': 'user-456',
                'question_text': 'Test?',
                'answer_text': 'Answer',
                'confidence_level': 'high',
                'average_similarity': 0.9,
                'risk_tag': 'SOURCE_BACKED',
                'refused': False,
                'refusal_reason': None,
                'created_at': datetime.now()
            }],
            [{'chunk_id': 'chunk-1', 'chunk_text': 'Source', 'page_number': 1, 'similarity_score': 0.9}]
        ]
        
        with patch.object(analytics_service_with_mock, '_get_connection', return_value=mock_conn):
            # Old API: passing course_id directly
            export_data = analytics_service_with_mock.export_logs(course_id="course-123", format="json")
            
            logs = json.loads(export_data)
            assert len(logs) == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

    """Test AuditLogFilters data model validation"""
    
    def test_valid_filters(self):
        """Test creating valid AuditLogFilters"""
        filters = AuditLogFilters(
            course_id="test-course-123",
            confidence_level="high",
            risk_tag="SOURCE_BACKED",
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 12, 31)
        )
        filters.validate()
        assert filters.course_id == "test-course-123"
    
    def test_filters_without_optional_fields(self):
        """Test filters with only required course_id"""
        filters = AuditLogFilters(course_id="test-course-123")
        filters.validate()
        assert filters.confidence_level is None
        assert filters.risk_tag is None
    
    def test_invalid_confidence_level(self):
        """Test validation fails for invalid confidence level"""
        filters = AuditLogFilters(
            course_id="test-course-123",
            confidence_level="invalid"
        )
        with pytest.raises(ValueError, match="confidence_level must be"):
            filters.validate()
    
    def test_invalid_risk_tag(self):
        """Test validation fails for invalid risk tag"""
        filters = AuditLogFilters(
            course_id="test-course-123",
            risk_tag="INVALID_TAG"
        )
        with pytest.raises(ValueError, match="risk_tag must be"):
            filters.validate()
    
    def test_invalid_date_range(self):
        """Test validation fails when start_date is after end_date"""
        filters = AuditLogFilters(
            course_id="test-course-123",
            start_date=datetime(2024, 12, 31),
            end_date=datetime(2024, 1, 1)
        )
        with pytest.raises(ValueError, match="start_date must be before"):
            filters.validate()
    
    def test_empty_course_id(self):
        """Test validation fails for empty course_id"""
        filters = AuditLogFilters(course_id="")
        with pytest.raises(ValueError, match="course_id cannot be empty"):
            filters.validate()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
