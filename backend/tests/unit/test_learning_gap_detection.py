"""
Unit tests for learning gap detection functionality.

Tests Requirements 8.1, 8.2, 8.4, 8.5:
- Identify topics with 3+ questions and avg confidence <0.6
- Collect example questions for each gap
- Calculate gap statistics
"""

import pytest
from unittest.mock import MagicMock, patch
from services.analytics import AnalyticsService
from models.data_models import LearningGap


@pytest.fixture
def analytics_service():
    """Create analytics service with mocked database connection"""
    return AnalyticsService(database_url="postgresql://test:test@localhost/test")


def test_learning_gap_detection_basic(analytics_service):
    """
    Test basic learning gap detection.
    
    Validates Requirements 8.1, 8.2, 8.4, 8.5:
    - Topics with 3+ questions and avg confidence <0.6 are flagged
    - Example questions are collected
    - Statistics are calculated
    """
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    
    # Mock data: one topic with 4 questions, avg confidence 0.55
    mock_cursor.fetchall.return_value = [
        {
            'topic': 'data_structures_chunk',
            'question_count': 4,
            'avg_confidence': 0.55,
            'page_numbers': [10, 11, 12],
            'example_questions': [
                'What is a linked list?',
                'How do arrays work?',
                'Explain binary trees',
                'What are hash tables?'
            ]
        }
    ]
    
    with patch.object(analytics_service, '_get_connection', return_value=mock_conn):
        gaps = analytics_service.detect_learning_gaps("test_course")
        
        # Requirement 8.2: Topic with 3+ questions and avg confidence <0.6 is flagged
        assert len(gaps) == 1
        
        gap = gaps[0]
        
        # Requirement 8.4: Gap includes question count and average confidence
        assert gap.topic == 'data_structures_chunk'
        assert gap.question_count == 4
        assert gap.average_confidence == 0.55
        
        # Requirement 8.5: Gap includes example questions
        assert len(gap.example_questions) == 4
        assert 'What is a linked list?' in gap.example_questions
        
        # Gap includes page numbers
        assert len(gap.page_numbers) == 3
        assert gap.page_numbers == [10, 11, 12]


def test_learning_gap_detection_multiple_gaps(analytics_service):
    """Test detection of multiple learning gaps"""
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    
    # Mock data: two topics with learning gaps
    mock_cursor.fetchall.return_value = [
        {
            'topic': 'topic_a',
            'question_count': 5,
            'avg_confidence': 0.50,
            'page_numbers': [1, 2],
            'example_questions': ['Q1', 'Q2', 'Q3', 'Q4', 'Q5']
        },
        {
            'topic': 'topic_b',
            'question_count': 3,
            'avg_confidence': 0.40,
            'page_numbers': [5],
            'example_questions': ['Q6', 'Q7', 'Q8']
        }
    ]
    
    with patch.object(analytics_service, '_get_connection', return_value=mock_conn):
        gaps = analytics_service.detect_learning_gaps("test_course")
        
        assert len(gaps) == 2
        assert gaps[0].topic == 'topic_a'
        assert gaps[1].topic == 'topic_b'


def test_learning_gap_detection_threshold_filtering(analytics_service):
    """Test that topics below threshold are not flagged"""
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    
    # Mock empty result (no topics meet threshold)
    mock_cursor.fetchall.return_value = []
    
    with patch.object(analytics_service, '_get_connection', return_value=mock_conn):
        # Default threshold: 3 questions, 0.6 confidence
        gaps = analytics_service.detect_learning_gaps("test_course")
        
        assert len(gaps) == 0


def test_learning_gap_detection_custom_thresholds(analytics_service):
    """Test learning gap detection with custom thresholds"""
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    
    mock_cursor.fetchall.return_value = []
    
    with patch.object(analytics_service, '_get_connection', return_value=mock_conn):
        # Custom thresholds: 5 questions, 0.5 confidence
        gaps = analytics_service.detect_learning_gaps(
            "test_course",
            min_questions=5,
            confidence_threshold=0.5
        )
        
        # Verify the query was called with correct parameters
        call_args = mock_cursor.execute.call_args[0]
        assert 5 in call_args[1]  # min_questions
        assert 0.5 in call_args[1]  # confidence_threshold


def test_learning_gap_detection_example_limit(analytics_service):
    """Test that example questions are limited to 5"""
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    
    # Mock data with 10 example questions
    mock_cursor.fetchall.return_value = [
        {
            'topic': 'topic_with_many_questions',
            'question_count': 10,
            'avg_confidence': 0.50,
            'page_numbers': [1, 2, 3],
            'example_questions': [f'Question {i}' for i in range(10)]
        }
    ]
    
    with patch.object(analytics_service, '_get_connection', return_value=mock_conn):
        gaps = analytics_service.detect_learning_gaps("test_course")
        
        # Verify only 5 example questions are returned
        assert len(gaps) == 1
        assert len(gaps[0].example_questions) == 5


def test_learning_gap_detection_filters_none_pages(analytics_service):
    """Test that None page numbers are filtered out"""
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    
    # Mock data with None in page_numbers
    mock_cursor.fetchall.return_value = [
        {
            'topic': 'topic_with_none_pages',
            'question_count': 3,
            'avg_confidence': 0.55,
            'page_numbers': [1, None, 3, None, 5],
            'example_questions': ['Q1', 'Q2', 'Q3']
        }
    ]
    
    with patch.object(analytics_service, '_get_connection', return_value=mock_conn):
        gaps = analytics_service.detect_learning_gaps("test_course")
        
        # Verify None values are filtered out
        assert len(gaps) == 1
        assert gaps[0].page_numbers == [1, 3, 5]
        assert None not in gaps[0].page_numbers


def test_learning_gap_detection_ordering(analytics_service):
    """Test that learning gaps are ordered by question count (desc) and confidence (asc)"""
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    
    # Mock data: gaps ordered by count desc, then confidence asc
    mock_cursor.fetchall.return_value = [
        {
            'topic': 'most_questions',
            'question_count': 10,
            'avg_confidence': 0.55,
            'page_numbers': [1],
            'example_questions': ['Q1']
        },
        {
            'topic': 'fewer_questions_lower_conf',
            'question_count': 5,
            'avg_confidence': 0.40,
            'page_numbers': [2],
            'example_questions': ['Q2']
        },
        {
            'topic': 'fewer_questions_higher_conf',
            'question_count': 5,
            'avg_confidence': 0.50,
            'page_numbers': [3],
            'example_questions': ['Q3']
        }
    ]
    
    with patch.object(analytics_service, '_get_connection', return_value=mock_conn):
        gaps = analytics_service.detect_learning_gaps("test_course")
        
        # Verify ordering
        assert len(gaps) == 3
        assert gaps[0].question_count == 10
        assert gaps[1].question_count == 5
        assert gaps[1].average_confidence == 0.40  # Lower confidence first
        assert gaps[2].question_count == 5
        assert gaps[2].average_confidence == 0.50


def test_learning_gap_detection_error_handling(analytics_service):
    """Test that errors are handled gracefully"""
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    
    # Simulate database error
    mock_cursor.execute.side_effect = Exception("Database error")
    
    with patch.object(analytics_service, '_get_connection', return_value=mock_conn):
        gaps = analytics_service.detect_learning_gaps("test_course")
        
        # Should return empty list on error
        assert gaps == []


def test_learning_gap_validation():
    """Test LearningGap data model validation"""
    # Valid learning gap
    gap = LearningGap(
        topic="test_topic",
        question_count=3,
        average_confidence=0.55,
        example_questions=["Q1", "Q2", "Q3"],
        page_numbers=[1, 2, 3]
    )
    gap.validate()  # Should not raise
    
    # Invalid: empty topic
    with pytest.raises(ValueError, match="topic cannot be empty"):
        gap = LearningGap(
            topic="",
            question_count=3,
            average_confidence=0.55,
            example_questions=["Q1"],
            page_numbers=[1]
        )
        gap.validate()
    
    # Invalid: negative question count
    with pytest.raises(ValueError, match="question_count must be >= 0"):
        gap = LearningGap(
            topic="test",
            question_count=-1,
            average_confidence=0.55,
            example_questions=["Q1"],
            page_numbers=[1]
        )
        gap.validate()
    
    # Invalid: confidence out of range
    with pytest.raises(ValueError, match="average_confidence must be between 0.0 and 1.0"):
        gap = LearningGap(
            topic="test",
            question_count=3,
            average_confidence=1.5,
            example_questions=["Q1"],
            page_numbers=[1]
        )
        gap.validate()
    
    # Invalid: empty example questions
    with pytest.raises(ValueError, match="example_questions cannot be empty"):
        gap = LearningGap(
            topic="test",
            question_count=3,
            average_confidence=0.55,
            example_questions=[],
            page_numbers=[1]
        )
        gap.validate()
    
    # Invalid: empty page numbers
    with pytest.raises(ValueError, match="page_numbers cannot be empty"):
        gap = LearningGap(
            topic="test",
            question_count=3,
            average_confidence=0.55,
            example_questions=["Q1"],
            page_numbers=[]
        )
        gap.validate()
