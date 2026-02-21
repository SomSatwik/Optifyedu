
import logging
import os
import psycopg2
from psycopg2.extras import RealDictCursor
import json
from datetime import datetime
from typing import List, Dict, Optional
import uuid
from models.data_models import (
    AnswerResult, QuestionLog, AnalyticsSummary, 
    ConfidenceLevel, RiskTag, CoverageHeatmap, HeatmapSection,
    AuditLogFilters, AuditLogEntry, ConfidenceScore
)

logger = logging.getLogger(__name__)

class AnalyticsService:
    def __init__(self, database_url: str = None):
        """
        Initialize analytics service with PostgreSQL connection.
        
        Args:
            database_url: PostgreSQL connection string (e.g., postgresql://user:pass@host:port/db)
        """
        if not database_url:
            database_url = os.getenv("DATABASE_URL")
            if not database_url:
                raise ValueError("DATABASE_URL environment variable is required")
        
        self.database_url = database_url
        
    def _get_connection(self):
        """Get a PostgreSQL database connection."""
        return psycopg2.connect(self.database_url)

    def log_question(
        self, 
        result: AnswerResult, 
        course_id: str, 
        user_id: str,
        question: str,
        grounding_validated: bool = False
    ) -> Optional[str]:
        """
        Log a QA interaction to PostgreSQL.
        
        Args:
            result: The answer result containing answer, confidence, sources, etc.
            course_id: UUID of the course
            user_id: UUID of the user who asked the question
            question: The question text
            grounding_validated: Whether grounding validation was performed
            
        Returns:
            The question_id (UUID) if successful, None otherwise
        """
        conn = None
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Generate question ID
            question_id = str(uuid.uuid4())
            
            # Insert into questions table
            cursor.execute('''
                INSERT INTO questions (
                    id, course_id, user_id, question_text, answer_text,
                    confidence_level, average_similarity, risk_tag,
                    refused, refusal_reason, grounding_validated, created_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ''', (
                question_id,
                course_id,
                user_id,
                question,
                result.answer,
                result.confidence.level.value,
                result.confidence.average_similarity,
                result.confidence.risk_tag.value,
                result.refused,
                result.refusal_reason,
                grounding_validated,
                datetime.now()
            ))
            
            # Insert all retrieved chunk references into question_sources table
            for source in result.sources:
                source_id = str(uuid.uuid4())
                cursor.execute('''
                    INSERT INTO question_sources (
                        id, question_id, chunk_id, chunk_text,
                        page_number, similarity_score, created_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                ''', (
                    source_id,
                    question_id,
                    source.chunk_id,
                    source.text,
                    source.page_number,
                    source.similarity_score,
                    datetime.now()
                ))
            
            conn.commit()
            cursor.close()
            conn.close()
            
            logger.info(f"Successfully logged question {question_id} with {len(result.sources)} sources")
            return question_id
            
        except Exception as e:
            logger.error(f"Failed to log question: {str(e)}")
            if conn:
                conn.rollback()
                conn.close()
            return None

    def get_analytics(self, course_id: str, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None) -> Optional[AnalyticsSummary]:
        """
        Get aggregated analytics for a course from PostgreSQL with optional date range filtering.
        
        Implements Requirements 7.1, 7.2, 7.3:
        - Query questions table for total count
        - Calculate confidence level breakdown percentages
        - Identify most frequently asked topics
        - Order topics by question count (descending)
        - Support optional date range filtering
        
        Args:
            course_id: UUID of the course
            start_date: Optional start date for filtering
            end_date: Optional end date for filtering
            
        Returns:
            AnalyticsSummary with aggregated statistics
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Build WHERE clause with optional date filtering
            where_clauses = ["course_id = %s"]
            params = [course_id]
            
            if start_date:
                where_clauses.append("created_at >= %s")
                params.append(start_date)
            
            if end_date:
                where_clauses.append("created_at <= %s")
                params.append(end_date)
            
            where_clause = " AND ".join(where_clauses)
            
            # Requirement 7.1: Query questions table for total count
            cursor.execute(f'''
                SELECT 
                    COUNT(*) as total,
                    AVG(average_similarity) as avg_conf
                FROM questions
                WHERE {where_clause}
            ''', params)
            row = cursor.fetchone()
            total_questions = row['total']
            avg_conf = row['avg_conf'] or 0.0
            
            if total_questions == 0:
                cursor.close()
                conn.close()
                return AnalyticsSummary(
                    course_id=course_id,
                    total_questions=0,
                    average_confidence=0.0,
                    confidence_breakdown={},
                    risk_distribution={},
                    most_asked_topics=[],
                    learning_gaps=[],
                    heatmap={},
                    last_updated=datetime.now()
                )

            # Requirement 7.2: Calculate confidence level breakdown percentages
            cursor.execute(f'''
                SELECT confidence_level, COUNT(*) as count
                FROM questions
                WHERE {where_clause}
                GROUP BY confidence_level
            ''', params)
            confidence_counts = {row['confidence_level']: row['count'] for row in cursor.fetchall()}
            
            # Calculate percentages
            confidence_breakdown = {}
            for level in ['high', 'medium', 'low']:
                count = confidence_counts.get(level, 0)
                percentage = (count / total_questions * 100) if total_questions > 0 else 0.0
                confidence_breakdown[level] = round(percentage, 2)
            
            # Risk distribution
            cursor.execute(f'''
                SELECT risk_tag, COUNT(*) as count
                FROM questions
                WHERE {where_clause}
                GROUP BY risk_tag
            ''', params)
            risk_dist = {row['risk_tag']: row['count'] for row in cursor.fetchall()}
            
            # Requirement 7.3: Identify most frequently asked topics
            # Extract topics from chunk metadata in question_sources
            cursor.execute(f'''
                SELECT qs.chunk_id, COUNT(DISTINCT q.id) as question_count
                FROM question_sources qs
                JOIN questions q ON qs.question_id = q.id
                WHERE {where_clause}
                GROUP BY qs.chunk_id
                ORDER BY question_count DESC
                LIMIT 10
            ''', params)
            
            topic_data = cursor.fetchall()
            most_asked_topics = [(row['chunk_id'], row['question_count']) for row in topic_data]
            
            # Learning gaps (using detect_learning_gaps method)
            learning_gaps = self.detect_learning_gaps(course_id, start_date=start_date, end_date=end_date)
            
            # Heatmap (Page coverage from question_sources)
            cursor.execute(f'''
                SELECT qs.page_number, COUNT(*) as count
                FROM question_sources qs
                JOIN questions q ON qs.question_id = q.id
                WHERE {where_clause} AND qs.page_number IS NOT NULL
                GROUP BY qs.page_number
                ORDER BY qs.page_number
            ''', params)
            heatmap = {row['page_number']: row['count'] for row in cursor.fetchall()}
            
            cursor.close()
            conn.close()
            
            return AnalyticsSummary(
                course_id=course_id,
                total_questions=total_questions,
                average_confidence=avg_conf,
                confidence_breakdown=confidence_breakdown,
                risk_distribution=risk_dist,
                most_asked_topics=most_asked_topics,
                learning_gaps=learning_gaps,
                heatmap=heatmap,
                last_updated=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Failed to get analytics: {str(e)}")
            if conn:
                conn.close()
            return None

    def detect_learning_gaps(
        self,
        course_id: str,
        min_questions: int = 3,
        confidence_threshold: float = 0.6,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List['LearningGap']:
        """
        Detect learning gaps by identifying topics with multiple low-confidence questions.
        
        Implements Requirements 8.1, 8.2, 8.4, 8.5:
        - Identify topics with 3+ questions and avg confidence <0.6
        - Collect example questions for each gap
        - Calculate gap statistics (question count, average confidence)
        - Provide page numbers where the topic appears
        - Support optional date range filtering
        
        Args:
            course_id: UUID of the course
            min_questions: Minimum number of questions to flag a gap (default: 3)
            confidence_threshold: Maximum average confidence to flag a gap (default: 0.6)
            start_date: Optional start date for filtering
            end_date: Optional end date for filtering
            
        Returns:
            List of LearningGap objects with detailed statistics
        """
        from models.data_models import LearningGap
        
        try:
            conn = self._get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Build WHERE clause with optional date filtering
            where_clauses = ["q.course_id = %s"]
            params = [course_id]
            
            if start_date:
                where_clauses.append("q.created_at >= %s")
                params.append(start_date)
            
            if end_date:
                where_clauses.append("q.created_at <= %s")
                params.append(end_date)
            
            where_clause = " AND ".join(where_clauses)
            
            # Add min_questions and confidence_threshold to params
            params.extend([min_questions, confidence_threshold])
            
            # Query to find topics with their question counts and average confidence
            cursor.execute(f'''
                WITH topic_questions AS (
                    SELECT 
                        qs.chunk_id,
                        q.id as question_id,
                        q.question_text,
                        q.average_similarity,
                        qs.page_number
                    FROM question_sources qs
                    JOIN questions q ON qs.question_id = q.id
                    WHERE {where_clause}
                ),
                topic_stats AS (
                    SELECT 
                        chunk_id as topic,
                        COUNT(DISTINCT question_id) as question_count,
                        AVG(average_similarity) as avg_confidence,
                        ARRAY_AGG(DISTINCT page_number ORDER BY page_number) as page_numbers
                    FROM topic_questions
                    WHERE page_number IS NOT NULL
                    GROUP BY chunk_id
                    HAVING COUNT(DISTINCT question_id) >= %s
                        AND AVG(average_similarity) < %s
                )
                SELECT 
                    ts.topic,
                    ts.question_count,
                    ts.avg_confidence,
                    ts.page_numbers,
                    ARRAY_AGG(DISTINCT tq.question_text ORDER BY tq.question_text) as example_questions
                FROM topic_stats ts
                JOIN topic_questions tq ON ts.topic = tq.chunk_id
                GROUP BY ts.topic, ts.question_count, ts.avg_confidence, ts.page_numbers
                ORDER BY ts.question_count DESC, ts.avg_confidence ASC
            ''', params)
            
            rows = cursor.fetchall()
            cursor.close()
            conn.close()
            
            # Convert to LearningGap objects
            learning_gaps = []
            for row in rows:
                # Limit example questions to 5 for readability
                example_questions = row['example_questions'][:5] if row['example_questions'] else []
                
                # Filter out None values from page_numbers
                page_numbers = [p for p in row['page_numbers'] if p is not None] if row['page_numbers'] else []
                
                gap = LearningGap(
                    topic=row['topic'],
                    question_count=row['question_count'],
                    average_confidence=float(row['avg_confidence']),
                    example_questions=example_questions,
                    page_numbers=page_numbers
                )
                learning_gaps.append(gap)
            
            logger.info(f"Detected {len(learning_gaps)} learning gaps for course {course_id}")
            return learning_gaps
            
        except Exception as e:
            logger.error(f"Failed to detect learning gaps: {str(e)}")
            if conn:
                conn.close()
            return []

    def get_coverage_heatmap(
        self,
        course_id: str,
        page_range_size: int = 5
    ) -> Optional[CoverageHeatmap]:
        """
        Generate coverage heatmap showing query frequency by syllabus sections.
        
        Implements Requirements 13.1, 13.2, 13.3, 13.5:
        - Group chunks by page ranges
        - Count queries per page range
        - Calculate intensity values (normalized query counts)
        - Organize sections by page number
        
        Args:
            course_id: UUID of the course
            page_range_size: Number of pages per heatmap section (default: 5)
            
        Returns:
            CoverageHeatmap with sections showing query frequency
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Get all page numbers and their query counts from question_sources
            cursor.execute('''
                SELECT qs.page_number, COUNT(DISTINCT q.id) as query_count
                FROM question_sources qs
                JOIN questions q ON qs.question_id = q.id
                WHERE q.course_id = %s AND qs.page_number IS NOT NULL
                GROUP BY qs.page_number
                ORDER BY qs.page_number
            ''', (course_id,))
            
            page_data = cursor.fetchall()
            
            if not page_data:
                cursor.close()
                conn.close()
                # Return empty heatmap if no data
                return CoverageHeatmap(sections=[])
            
            # Build a dictionary of page_number -> query_count
            page_counts = {row['page_number']: row['query_count'] for row in page_data}
            
            # Find the range of pages (min and max)
            min_page = min(page_counts.keys())
            max_page = max(page_counts.keys())
            
            # Group pages into ranges
            sections = []
            current_page = min_page
            
            while current_page <= max_page:
                # Define the page range
                range_start = current_page
                range_end = min(current_page + page_range_size - 1, max_page)
                
                # Count total queries in this range
                range_query_count = sum(
                    page_counts.get(p, 0) 
                    for p in range(range_start, range_end + 1)
                )
                
                # Create a topic label for this range
                topic = f"Pages {range_start}-{range_end}"
                
                sections.append({
                    'page_range': (range_start, range_end),
                    'topic': topic,
                    'query_count': range_query_count
                })
                
                current_page += page_range_size
            
            # Calculate intensity values (normalize to 0.0-1.0)
            # Intensity is based on the maximum query count across all sections
            max_query_count = max(s['query_count'] for s in sections) if sections else 1
            
            # Avoid division by zero
            if max_query_count == 0:
                max_query_count = 1
            
            # Create HeatmapSection objects with normalized intensity
            heatmap_sections = []
            for section in sections:
                intensity = section['query_count'] / max_query_count
                heatmap_section = HeatmapSection(
                    page_range=section['page_range'],
                    topic=section['topic'],
                    query_count=section['query_count'],
                    intensity=intensity
                )
                heatmap_sections.append(heatmap_section)
            
            cursor.close()
            conn.close()
            
            logger.info(f"Generated coverage heatmap with {len(heatmap_sections)} sections for course {course_id}")
            return CoverageHeatmap(sections=heatmap_sections)
            
        except Exception as e:
            logger.error(f"Failed to generate coverage heatmap: {str(e)}")
            if conn:
                conn.close()
            return None

    def get_audit_log(self, filters: AuditLogFilters) -> List[AuditLogEntry]:
        """
        Retrieve filtered audit log entries.
        
        Args:
            filters: AuditLogFilters with course_id and optional filters
            
        Returns:
            List of AuditLogEntry objects matching the filters
        """
        conn = None
        try:
            filters.validate()
            
            conn = self._get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Build the WHERE clause dynamically based on filters
            where_clauses = ["q.course_id = %s"]
            params = [filters.course_id]
            
            if filters.confidence_level:
                where_clauses.append("q.confidence_level = %s")
                params.append(filters.confidence_level)
            
            if filters.risk_tag:
                where_clauses.append("q.risk_tag = %s")
                params.append(filters.risk_tag)
            
            if filters.start_date:
                where_clauses.append("q.created_at >= %s")
                params.append(filters.start_date)
            
            if filters.end_date:
                where_clauses.append("q.created_at <= %s")
                params.append(filters.end_date)
            
            where_clause = " AND ".join(where_clauses)
            
            # Get all questions matching the filters
            query = f'''
                SELECT 
                    q.id,
                    q.course_id,
                    q.user_id,
                    q.question_text,
                    q.answer_text,
                    q.confidence_level,
                    q.average_similarity,
                    q.risk_tag,
                    q.refused,
                    q.refusal_reason,
                    q.created_at
                FROM questions q
                WHERE {where_clause}
                ORDER BY q.created_at DESC
            '''
            
            cursor.execute(query, params)
            questions = cursor.fetchall()
            
            # Build audit log entries
            audit_entries = []
            for q in questions:
                # Get sources for this question
                cursor.execute('''
                    SELECT chunk_id
                    FROM question_sources
                    WHERE question_id = %s
                    ORDER BY similarity_score DESC
                ''', (q['id'],))
                sources = cursor.fetchall()
                
                # Create ConfidenceScore object
                confidence = ConfidenceScore(
                    level=ConfidenceLevel(q['confidence_level']),
                    average_similarity=float(q['average_similarity']) if q['average_similarity'] else 0.0,
                    risk_tag=RiskTag(q['risk_tag'])
                )
                
                # Create AuditLogEntry
                entry = AuditLogEntry(
                    timestamp=q['created_at'],
                    question=q['question_text'],
                    answer=q['answer_text'] if q['answer_text'] else "",
                    confidence=confidence,
                    sources=[s['chunk_id'] for s in sources],
                    grounding_validated=True,  # Assume validated for now
                    user_id=q['user_id'],
                    course_id=q['course_id'],
                    question_id=q['id'],
                    refused=q['refused'],
                    refusal_reason=q['refusal_reason']
                )
                
                audit_entries.append(entry)
            
            cursor.close()
            conn.close()
            
            return audit_entries
            
        except Exception as e:
            logger.error(f"Failed to get audit log: {str(e)}")
            if conn:
                conn.close()
            return []

    def export_logs(
        self, 
        filters: Optional[AuditLogFilters] = None,
        course_id: Optional[str] = None,
        format: str = "json"
    ) -> str:
        """
        Export logs for a course as JSON or CSV string with optional filtering.
        
        Args:
            filters: Optional AuditLogFilters for filtering logs
            course_id: UUID of the course (deprecated, use filters instead)
            format: Export format ('json' or 'csv')
            
        Returns:
            Formatted string with filtered logs
        """
        conn = None
        try:
            # Support both old and new API
            if filters is None:
                if course_id is None:
                    raise ValueError("Either filters or course_id must be provided")
                filters = AuditLogFilters(course_id=course_id)
            
            filters.validate()
            
            conn = self._get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Build the WHERE clause dynamically based on filters
            where_clauses = ["q.course_id = %s"]
            params = [filters.course_id]
            
            if filters.confidence_level:
                where_clauses.append("q.confidence_level = %s")
                params.append(filters.confidence_level)
            
            if filters.risk_tag:
                where_clauses.append("q.risk_tag = %s")
                params.append(filters.risk_tag)
            
            if filters.start_date:
                where_clauses.append("q.created_at >= %s")
                params.append(filters.start_date)
            
            if filters.end_date:
                where_clauses.append("q.created_at <= %s")
                params.append(filters.end_date)
            
            where_clause = " AND ".join(where_clauses)
            
            # Get all questions matching the filters
            query = f'''
                SELECT 
                    q.id,
                    q.course_id,
                    q.user_id,
                    q.question_text,
                    q.answer_text,
                    q.confidence_level,
                    q.average_similarity,
                    q.risk_tag,
                    q.refused,
                    q.refusal_reason,
                    q.created_at
                FROM questions q
                WHERE {where_clause}
                ORDER BY q.created_at DESC
            '''
            
            cursor.execute(query, params)
            
            questions = cursor.fetchall()
            
            # For each question, get its sources
            logs = []
            for q in questions:
                cursor.execute('''
                    SELECT chunk_id, chunk_text, page_number, similarity_score
                    FROM question_sources
                    WHERE question_id = %s
                    ORDER BY similarity_score DESC
                ''', (q['id'],))
                sources = cursor.fetchall()
                
                log_entry = {
                    'id': q['id'],
                    'course_id': q['course_id'],
                    'user_id': q['user_id'],
                    'question': q['question_text'],
                    'answer': q['answer_text'],
                    'confidence_level': q['confidence_level'],
                    'average_similarity': float(q['average_similarity']) if q['average_similarity'] else 0.0,
                    'risk_tag': q['risk_tag'],
                    'refused': q['refused'],
                    'refusal_reason': q['refusal_reason'],
                    'timestamp': q['created_at'].isoformat() if q['created_at'] else None,
                    'sources': [
                        {
                            'chunk_id': s['chunk_id'],
                            'page_number': s['page_number'],
                            'similarity_score': float(s['similarity_score']) if s['similarity_score'] else 0.0
                        }
                        for s in sources
                    ]
                }
                logs.append(log_entry)
            
            cursor.close()
            conn.close()
            
            if format == "csv":
                # Simple CSV format (without nested sources)
                import csv
                import io
                output = io.StringIO()
                if logs:
                    writer = csv.DictWriter(output, fieldnames=[
                        'id', 'course_id', 'user_id', 'question', 'answer',
                        'confidence_level', 'average_similarity', 'risk_tag',
                        'refused', 'refusal_reason', 'timestamp'
                    ])
                    writer.writeheader()
                    for log in logs:
                        row = {k: v for k, v in log.items() if k != 'sources'}
                        writer.writerow(row)
                return output.getvalue()
            else:
                # JSON format (default)
                return json.dumps(logs, indent=2, default=str)
            
        except Exception as e:
            logger.error(f"Failed to export logs: {str(e)}")
            if conn:
                conn.close()
            return "[]" if format == "json" else ""
    def get_audit_log(self, filters: AuditLogFilters) -> List[AuditLogEntry]:
        """
        Retrieve filtered audit log entries.

        Args:
            filters: AuditLogFilters with course_id and optional filters

        Returns:
            List of AuditLogEntry objects matching the filters
        """
        try:
            filters.validate()

            conn = self._get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)

            # Build the WHERE clause dynamically based on filters
            where_clauses = ["q.course_id = %s"]
            params = [filters.course_id]

            if filters.confidence_level:
                where_clauses.append("q.confidence_level = %s")
                params.append(filters.confidence_level)

            if filters.risk_tag:
                where_clauses.append("q.risk_tag = %s")
                params.append(filters.risk_tag)

            if filters.start_date:
                where_clauses.append("q.created_at >= %s")
                params.append(filters.start_date)

            if filters.end_date:
                where_clauses.append("q.created_at <= %s")
                params.append(filters.end_date)

            where_clause = " AND ".join(where_clauses)

            # Get all questions matching the filters
            query = f'''
                SELECT
                    q.id,
                    q.course_id,
                    q.user_id,
                    q.question_text,
                    q.answer_text,
                    q.confidence_level,
                    q.average_similarity,
                    q.risk_tag,
                    q.refused,
                    q.refusal_reason,
                    q.created_at
                FROM questions q
                WHERE {where_clause}
                ORDER BY q.created_at DESC
            '''

            cursor.execute(query, params)
            questions = cursor.fetchall()

            # Build audit log entries
            audit_entries = []
            for q in questions:
                # Get sources for this question
                cursor.execute('''
                    SELECT chunk_id
                    FROM question_sources
                    WHERE question_id = %s
                    ORDER BY similarity_score DESC
                ''', (q['id'],))
                sources = cursor.fetchall()

                # Create ConfidenceScore object
                confidence = ConfidenceScore(
                    level=ConfidenceLevel(q['confidence_level']),
                    average_similarity=float(q['average_similarity']) if q['average_similarity'] else 0.0,
                    risk_tag=RiskTag(q['risk_tag'])
                )

                # Create AuditLogEntry
                entry = AuditLogEntry(
                    timestamp=q['created_at'],
                    question=q['question_text'],
                    answer=q['answer_text'] if q['answer_text'] else "",
                    confidence=confidence,
                    sources=[s['chunk_id'] for s in sources],
                    grounding_validated=True,  # Assume validated for now
                    user_id=q['user_id'],
                    course_id=q['course_id'],
                    question_id=q['id']
                )

                audit_entries.append(entry)

            cursor.close()
            conn.close()

            return audit_entries

        except Exception as e:
            logger.error(f"Failed to get audit log: {str(e)}")
            if conn:
                conn.close()
            return []


    def detect_learning_gaps(
        self,
        course_id: str,
        min_questions: int = 3,
        confidence_threshold: float = 0.6
    ) -> List['LearningGap']:
        """
        Detect learning gaps by identifying topics with multiple low-confidence questions.

        Implements Requirements 8.1, 8.2, 8.4, 8.5:
        - Identify topics with 3+ questions and avg confidence <0.6
        - Collect example questions for each gap
        - Calculate gap statistics (question count, average confidence)
        - Provide page numbers where the topic appears

        Args:
            course_id: UUID of the course
            min_questions: Minimum number of questions to flag a gap (default: 3)
            confidence_threshold: Maximum average confidence to flag a gap (default: 0.6)

        Returns:
            List of LearningGap objects with detailed statistics
        """
        from models.data_models import LearningGap

        try:
            conn = self._get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)

            # Query to find topics with their question counts and average confidence
            # We extract topics from the question_sources metadata
            # Group by topic, count questions, and calculate average confidence
            cursor.execute('''
                WITH topic_questions AS (
                    SELECT
                        qs.chunk_id,
                        q.id as question_id,
                        q.question_text,
                        q.average_similarity,
                        qs.page_number
                    FROM question_sources qs
                    JOIN questions q ON qs.question_id = q.id
                    WHERE q.course_id = %s
                ),
                topic_stats AS (
                    SELECT
                        chunk_id as topic,
                        COUNT(DISTINCT question_id) as question_count,
                        AVG(average_similarity) as avg_confidence,
                        ARRAY_AGG(DISTINCT page_number ORDER BY page_number) as page_numbers
                    FROM topic_questions
                    WHERE page_number IS NOT NULL
                    GROUP BY chunk_id
                    HAVING COUNT(DISTINCT question_id) >= %s
                        AND AVG(average_similarity) < %s
                )
                SELECT
                    ts.topic,
                    ts.question_count,
                    ts.avg_confidence,
                    ts.page_numbers,
                    ARRAY_AGG(DISTINCT tq.question_text ORDER BY tq.question_text) as example_questions
                FROM topic_stats ts
                JOIN topic_questions tq ON ts.topic = tq.chunk_id
                GROUP BY ts.topic, ts.question_count, ts.avg_confidence, ts.page_numbers
                ORDER BY ts.question_count DESC, ts.avg_confidence ASC
            ''', (course_id, min_questions, confidence_threshold))

            rows = cursor.fetchall()
            cursor.close()
            conn.close()

            # Convert to LearningGap objects
            learning_gaps = []
            for row in rows:
                # Limit example questions to 5 for readability
                example_questions = row['example_questions'][:5] if row['example_questions'] else []

                # Filter out None values from page_numbers
                page_numbers = [p for p in row['page_numbers'] if p is not None] if row['page_numbers'] else []

                gap = LearningGap(
                    topic=row['topic'],
                    question_count=row['question_count'],
                    average_confidence=float(row['avg_confidence']),
                    example_questions=example_questions,
                    page_numbers=page_numbers
                )
                learning_gaps.append(gap)

            logger.info(f"Detected {len(learning_gaps)} learning gaps for course {course_id}")
            return learning_gaps

        except Exception as e:
            logger.error(f"Failed to detect learning gaps: {str(e)}")
            if conn:
                conn.close()
            return []

