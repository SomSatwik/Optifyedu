
import pytest
import os
from unittest.mock import MagicMock, patch
from services.analytics import AnalyticsService
from models.data_models import (
    AnswerResult, ConfidenceScore, ConfidenceLevel, RiskTag, RetrievedChunk, AnalyticsSummary, LearningGap
)
from datetime import datetime

@pytest.fixture
def analytics_service():
    """Create analytics service with mocked database connection"""
    service = AnalyticsService(database_url="postgresql://test:test@localhost/test")
    return service

def test_log_and_retrieve_analytics(analytics_service):
    """Test logging a question and retrieving analytics with confidence breakdown and topics"""
    course_id = "course_123"
    user_id = "user_456"
    
    # Create a dummy result
    result = AnswerResult(
        answer="Test Answer",
        confidence=ConfidenceScore(
            level=ConfidenceLevel.HIGH,
            average_similarity=0.9,
            risk_tag=RiskTag.SOURCE_BACKED
        ),
        sources=[RetrievedChunk("txt", 1, 0.9, "chunk1", {"topic": "Introduction"})],
        refused=False,
        processing_time_ms=100,
        system_fingerprint="test"
    )
    
    # Mock database connection and cursor
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    
    with patch.object(analytics_service, '_get_connection', return_value=mock_conn):
        # Test log_question
        question_id = analytics_service.log_question(result, course_id, user_id, "What is X?", grounding_validated=True)
        assert question_id is not None
        
        # Verify the question was inserted
        assert mock_cursor.execute.call_count >= 2  # One for question, one for sources
        mock_conn.commit.assert_called_once()
        
        # Test get_analytics with mocked data
        # Mock the cursor to return test data
        mock_cursor.fetchone.side_effect = [
            {'total': 10, 'avg_conf': 0.75},  # Total questions query
        ]
        mock_cursor.fetchall.side_effect = [
            [{'confidence_level': 'high', 'count': 7}, {'confidence_level': 'medium', 'count': 2}, {'confidence_level': 'low', 'count': 1}],  # Confidence breakdown
            [{'risk_tag': 'SOURCE_BACKED', 'count': 7}, {'risk_tag': 'PARTIALLY_INFERRED', 'count': 2}, {'risk_tag': 'OUTSIDE_SYLLABUS', 'count': 1}],  # Risk distribution
            [{'chunk_id': 'chunk1', 'question_count': 5}, {'chunk_id': 'chunk2', 'question_count': 3}],  # Most asked topics
            [{'page_number': 1, 'count': 5}, {'page_number': 2, 'count': 3}]  # Heatmap
        ]
        
        # Mock detect_learning_gaps to return empty list for this test
        with patch.object(analytics_service, 'detect_learning_gaps', return_value=[]):
            summary = analytics_service.get_analytics(course_id)
        
        assert summary is not None
        assert summary.total_questions == 10
        assert summary.average_confidence == 0.75
        
        # Verify confidence breakdown percentages
        assert 'high' in summary.confidence_breakdown
        assert 'medium' in summary.confidence_breakdown
        assert 'low' in summary.confidence_breakdown
        assert summary.confidence_breakdown['high'] == 70.0  # 7/10 * 100
        assert summary.confidence_breakdown['medium'] == 20.0  # 2/10 * 100
        assert summary.confidence_breakdown['low'] == 10.0  # 1/10 * 100
        
        # Verify risk distribution
        assert summary.risk_distribution['SOURCE_BACKED'] == 7
        assert summary.risk_distribution['PARTIALLY_INFERRED'] == 2
        assert summary.risk_distribution['OUTSIDE_SYLLABUS'] == 1
        
        # Verify most asked topics (ordered by count descending)
        assert len(summary.most_asked_topics) == 2
        assert summary.most_asked_topics[0] == ('chunk1', 5)
        assert summary.most_asked_topics[1] == ('chunk2', 3)
        
        # Verify learning gaps (empty in this test)
        assert len(summary.learning_gaps) == 0
        
        # Verify heatmap
        assert summary.heatmap[1] == 5
        assert summary.heatmap[2] == 3

def test_export_logs(analytics_service):
    """Test exporting logs in JSON format"""
    course_id = "export_test"
    
    # Mock database connection
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    
    # Mock query results
    mock_cursor.fetchall.side_effect = [
        [{'id': 'q1', 'course_id': course_id, 'user_id': 'u1', 'question_text': 'Q', 
          'answer_text': 'A', 'confidence_level': 'high', 'average_similarity': 0.9,
          'risk_tag': 'SOURCE_BACKED', 'refused': False, 'refusal_reason': None,
          'created_at': datetime.now()}],
        [{'chunk_id': 'c1', 'chunk_text': 'text', 'page_number': 1, 'similarity_score': 0.9}]
    ]
    
    with patch.object(analytics_service, '_get_connection', return_value=mock_conn):
        json_str = analytics_service.export_logs(course_id)
        assert course_id in json_str
        assert "Q" in json_str
        assert "A" in json_str

def test_empty_analytics(analytics_service):
    """Test analytics for a course with no questions"""
    # Mock database connection
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    
    # Mock empty results
    mock_cursor.fetchone.return_value = {'total': 0, 'avg_conf': None}
    
    with patch.object(analytics_service, '_get_connection', return_value=mock_conn):
        with patch.object(analytics_service, 'detect_learning_gaps', return_value=[]):
            summary = analytics_service.get_analytics("nonexistent")
        assert summary.total_questions == 0
        assert summary.average_confidence == 0.0
        assert summary.confidence_breakdown == {}
        assert summary.most_asked_topics == []

def test_confidence_breakdown_percentages():
    """Test that confidence breakdown percentages sum to 100%"""
    service = AnalyticsService(database_url="postgresql://test:test@localhost/test")
    
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    
    # Mock data: 50 high, 30 medium, 20 low = 100 total
    mock_cursor.fetchone.return_value = {'total': 100, 'avg_conf': 0.7}
    mock_cursor.fetchall.side_effect = [
        [{'confidence_level': 'high', 'count': 50}, {'confidence_level': 'medium', 'count': 30}, {'confidence_level': 'low', 'count': 20}],
        [],  # risk distribution
        [],  # topics
        []   # heatmap
    ]
    
    with patch.object(service, '_get_connection', return_value=mock_conn):
        with patch.object(service, 'detect_learning_gaps', return_value=[]):
            summary = service.get_analytics("test_course")
        
        # Verify percentages sum to 100
        total_percentage = sum(summary.confidence_breakdown.values())
        assert abs(total_percentage - 100.0) < 0.01  # Allow for floating point rounding
        
        # Verify individual percentages
        assert summary.confidence_breakdown['high'] == 50.0
        assert summary.confidence_breakdown['medium'] == 30.0
        assert summary.confidence_breakdown['low'] == 20.0

def test_topics_ordered_by_count_descending():
    """Test that most asked topics are ordered by question count in descending order"""
    service = AnalyticsService(database_url="postgresql://test:test@localhost/test")
    
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    
    mock_cursor.fetchone.return_value = {'total': 20, 'avg_conf': 0.8}
    mock_cursor.fetchall.side_effect = [
        [{'confidence_level': 'high', 'count': 20}],  # confidence
        [],  # risk
        [  # Topics already ordered by database query
            {'chunk_id': 'topic_a', 'question_count': 10},
            {'chunk_id': 'topic_b', 'question_count': 5},
            {'chunk_id': 'topic_c', 'question_count': 3},
            {'chunk_id': 'topic_d', 'question_count': 2}
        ],
        []   # heatmap
    ]
    
    with patch.object(service, '_get_connection', return_value=mock_conn):
        with patch.object(service, 'detect_learning_gaps', return_value=[]):
            summary = service.get_analytics("test_course")
        
        # Verify topics are in descending order
        assert len(summary.most_asked_topics) == 4
        assert summary.most_asked_topics[0][1] == 10  # Highest count first
        assert summary.most_asked_topics[1][1] == 5
        assert summary.most_asked_topics[2][1] == 3
        assert summary.most_asked_topics[3][1] == 2  # Lowest count last
        
        # Verify order is maintained
        for i in range(len(summary.most_asked_topics) - 1):
            assert summary.most_asked_topics[i][1] >= summary.most_asked_topics[i + 1][1]


def test_detect_learning_gaps():
    """Test learning gap detection with 3+ questions and avg confidence <0.6"""
    service = AnalyticsService(database_url="postgresql://test:test@localhost/test")
    
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    
    # Mock data: topic with 4 questions, avg confidence 0.55
    mock_cursor.fetchall.return_value = [
        {
            'topic': 'chunk_topic_1',
            'question_count': 4,
            'avg_confidence': 0.55,
            'page_numbers': [1, 2, 3],
            'example_questions': [
                'What is X?',
                'How does Y work?',
                'Explain Z',
                'When is the deadline?'
            ]
        },
        {
            'topic': 'chunk_topic_2',
            'question_count': 3,
            'avg_confidence': 0.45,
            'page_numbers': [5, 6],
            'example_questions': [
                'What about A?',
                'How to do B?',
                'Where is C?'
            ]
        }
    ]
    
    with patch.object(service, '_get_connection', return_value=mock_conn):
        gaps = service.detect_learning_gaps("test_course")
        
        # Verify we got 2 learning gaps
        assert len(gaps) == 2
        
        # Verify first gap
        assert gaps[0].topic == 'chunk_topic_1'
        assert gaps[0].question_count == 4
        assert gaps[0].average_confidence == 0.55
        assert len(gaps[0].example_questions) == 4
        assert len(gaps[0].page_numbers) == 3
        assert gaps[0].page_numbers == [1, 2, 3]
        
        # Verify second gap
        assert gaps[1].topic == 'chunk_topic_2'
        assert gaps[1].question_count == 3
        assert gaps[1].average_confidence == 0.45
        assert len(gaps[1].example_questions) == 3
        assert len(gaps[1].page_numbers) == 2


def test_detect_learning_gaps_threshold():
    """Test that learning gaps respect the threshold parameters"""
    service = AnalyticsService(database_url="postgresql://test:test@localhost/test")
    
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    
    # Mock empty result (no gaps meet threshold)
    mock_cursor.fetchall.return_value = []
    
    with patch.object(service, '_get_connection', return_value=mock_conn):
        # Test with custom thresholds
        gaps = service.detect_learning_gaps("test_course", min_questions=5, confidence_threshold=0.5)
        
        # Verify the query was called with correct parameters
        call_args = mock_cursor.execute.call_args[0]
        assert 5 in call_args[1]  # min_questions parameter
        assert 0.5 in call_args[1]  # confidence_threshold parameter
        
        # Verify empty result
        assert len(gaps) == 0


def test_detect_learning_gaps_limits_examples():
    """Test that learning gaps limit example questions to 5"""
    service = AnalyticsService(database_url="postgresql://test:test@localhost/test")
    
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    
    # Mock data with 10 example questions
    mock_cursor.fetchall.return_value = [
        {
            'topic': 'chunk_topic_1',
            'question_count': 10,
            'avg_confidence': 0.50,
            'page_numbers': [1, 2, 3],
            'example_questions': [f'Question {i}' for i in range(10)]
        }
    ]
    
    with patch.object(service, '_get_connection', return_value=mock_conn):
        gaps = service.detect_learning_gaps("test_course")
        
        # Verify only 5 example questions are returned
        assert len(gaps) == 1
        assert len(gaps[0].example_questions) == 5
        assert gaps[0].example_questions == ['Question 0', 'Question 1', 'Question 2', 'Question 3', 'Question 4']


def test_detect_learning_gaps_filters_none_pages():
    """Test that learning gaps filter out None page numbers"""
    service = AnalyticsService(database_url="postgresql://test:test@localhost/test")
    
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    
    # Mock data with None in page_numbers
    mock_cursor.fetchall.return_value = [
        {
            'topic': 'chunk_topic_1',
            'question_count': 3,
            'avg_confidence': 0.55,
            'page_numbers': [1, None, 3, None, 5],
            'example_questions': ['Q1', 'Q2', 'Q3']
        }
    ]
    
    with patch.object(service, '_get_connection', return_value=mock_conn):
        gaps = service.detect_learning_gaps("test_course")
        
        # Verify None values are filtered out
        assert len(gaps) == 1
        assert gaps[0].page_numbers == [1, 3, 5]
        assert None not in gaps[0].page_numbers


def test_get_coverage_heatmap():
    """Test coverage heatmap generation with page ranges and intensity calculation"""
    service = AnalyticsService(database_url="postgresql://test:test@localhost/test")
    
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    
    # Mock data: pages 1-10 with varying query counts
    mock_cursor.fetchall.return_value = [
        {'page_number': 1, 'query_count': 10},
        {'page_number': 2, 'query_count': 8},
        {'page_number': 3, 'query_count': 5},
        {'page_number': 5, 'query_count': 15},  # Page 4 has no queries
        {'page_number': 6, 'query_count': 12},
        {'page_number': 8, 'query_count': 3},   # Page 7 has no queries
        {'page_number': 10, 'query_count': 7}   # Page 9 has no queries
    ]
    
    with patch.object(service, '_get_connection', return_value=mock_conn):
        heatmap = service.get_coverage_heatmap("test_course", page_range_size=5)
        
        # Verify heatmap was generated
        assert heatmap is not None
        assert len(heatmap.sections) == 2  # Pages 1-5 and 6-10
        
        # Verify first section (pages 1-5)
        section1 = heatmap.sections[0]
        assert section1.page_range == (1, 5)
        assert section1.topic == "Pages 1-5"
        assert section1.query_count == 10 + 8 + 5 + 0 + 15  # 38 total
        
        # Verify second section (pages 6-10)
        section2 = heatmap.sections[1]
        assert section2.page_range == (6, 10)
        assert section2.topic == "Pages 6-10"
        assert section2.query_count == 12 + 0 + 3 + 0 + 7  # 22 total
        
        # Verify intensity calculation (normalized to max)
        max_count = max(section1.query_count, section2.query_count)  # 38
        assert section1.intensity == section1.query_count / max_count  # 38/38 = 1.0
        assert section2.intensity == section2.query_count / max_count  # 22/38 ≈ 0.58


def test_get_coverage_heatmap_empty():
    """Test coverage heatmap with no data returns empty sections"""
    service = AnalyticsService(database_url="postgresql://test:test@localhost/test")
    
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    
    # Mock empty result
    mock_cursor.fetchall.return_value = []
    
    with patch.object(service, '_get_connection', return_value=mock_conn):
        heatmap = service.get_coverage_heatmap("test_course")
        
        # Verify empty heatmap
        assert heatmap is not None
        assert len(heatmap.sections) == 0


def test_get_coverage_heatmap_intensity_monotonicity():
    """Test that heatmap intensity is monotonic with query counts (Property 30)"""
    service = AnalyticsService(database_url="postgresql://test:test@localhost/test")
    
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    
    # Mock data with clear ordering
    mock_cursor.fetchall.return_value = [
        {'page_number': 1, 'query_count': 20},
        {'page_number': 2, 'query_count': 18},
        {'page_number': 6, 'query_count': 10},
        {'page_number': 7, 'query_count': 8},
        {'page_number': 11, 'query_count': 5},
        {'page_number': 12, 'query_count': 3}
    ]
    
    with patch.object(service, '_get_connection', return_value=mock_conn):
        heatmap = service.get_coverage_heatmap("test_course", page_range_size=5)
        
        # Verify sections are created
        assert len(heatmap.sections) == 3
        
        # Section 1: pages 1-5, count = 38
        # Section 2: pages 6-10, count = 18
        # Section 3: pages 11-15, count = 8
        
        # Verify monotonicity: if section A has more queries than B, intensity(A) >= intensity(B)
        for i in range(len(heatmap.sections) - 1):
            section_a = heatmap.sections[i]
            section_b = heatmap.sections[i + 1]
            
            if section_a.query_count > section_b.query_count:
                assert section_a.intensity >= section_b.intensity
            elif section_a.query_count == section_b.query_count:
                assert section_a.intensity == section_b.intensity


def test_get_coverage_heatmap_zero_query_sections():
    """Test that sections with zero queries have intensity 0.0 (Property 31)"""
    service = AnalyticsService(database_url="postgresql://test:test@localhost/test")
    
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    
    # Mock data with gaps (pages 6-10 have no queries)
    mock_cursor.fetchall.return_value = [
        {'page_number': 1, 'query_count': 10},
        {'page_number': 2, 'query_count': 8},
        {'page_number': 11, 'query_count': 5},
        {'page_number': 12, 'query_count': 3}
    ]
    
    with patch.object(service, '_get_connection', return_value=mock_conn):
        heatmap = service.get_coverage_heatmap("test_course", page_range_size=5)
        
        # Verify sections
        assert len(heatmap.sections) == 3
        
        # Section 1: pages 1-5, count = 18
        # Section 2: pages 6-10, count = 0 (no queries)
        # Section 3: pages 11-15, count = 8
        
        section_with_zero = heatmap.sections[1]
        assert section_with_zero.query_count == 0
        assert section_with_zero.intensity == 0.0


def test_get_coverage_heatmap_custom_page_range():
    """Test coverage heatmap with custom page range size"""
    service = AnalyticsService(database_url="postgresql://test:test@localhost/test")
    
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    
    # Mock data: pages 1-10
    mock_cursor.fetchall.return_value = [
        {'page_number': i, 'query_count': i} for i in range(1, 11)
    ]
    
    with patch.object(service, '_get_connection', return_value=mock_conn):
        # Test with page_range_size=3
        heatmap = service.get_coverage_heatmap("test_course", page_range_size=3)
        
        # Should create sections: 1-3, 4-6, 7-9, 10-10
        assert len(heatmap.sections) == 4
        
        assert heatmap.sections[0].page_range == (1, 3)
        assert heatmap.sections[1].page_range == (4, 6)
        assert heatmap.sections[2].page_range == (7, 9)
        assert heatmap.sections[3].page_range == (10, 10)


def test_get_coverage_heatmap_organizes_by_page_number():
    """Test that heatmap sections are organized by page number (Requirement 13.5)"""
    service = AnalyticsService(database_url="postgresql://test:test@localhost/test")
    
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    
    # Mock data with non-sequential pages
    mock_cursor.fetchall.return_value = [
        {'page_number': 15, 'query_count': 5},
        {'page_number': 3, 'query_count': 10},
        {'page_number': 8, 'query_count': 7},
        {'page_number': 1, 'query_count': 12}
    ]
    
    with patch.object(service, '_get_connection', return_value=mock_conn):
        heatmap = service.get_coverage_heatmap("test_course", page_range_size=5)
        
        # Verify sections are in ascending page order
        for i in range(len(heatmap.sections) - 1):
            assert heatmap.sections[i].page_range[0] < heatmap.sections[i + 1].page_range[0]
