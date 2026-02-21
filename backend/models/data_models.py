"""
SyllabusGuard Data Models

This module contains all data models used throughout the SyllabusGuard system,
including dataclasses for document processing, question answering, and analytics.
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime


# ============================================================================
# Enums
# ============================================================================

class ConfidenceLevel(Enum):
    """Confidence level classification for answers"""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class RiskTag(Enum):
    """Risk tag indicating grounding quality"""
    SOURCE_BACKED = "SOURCE_BACKED"
    PARTIALLY_INFERRED = "PARTIALLY_INFERRED"
    OUTSIDE_SYLLABUS = "OUTSIDE_SYLLABUS"


class AnswerMode(Enum):
    """Answer mode for academic integrity control"""
    FULL = "full"
    HINTS = "hints"


# ============================================================================
# Indexing Service Data Models
# ============================================================================

@dataclass
class PageText:
    """Represents text extracted from a single PDF page"""
    page_number: int
    text: str
    
    def validate(self) -> None:
        """Validate the PageText data"""
        if self.page_number < 1:
            raise ValueError("page_number must be >= 1")
        if not isinstance(self.text, str):
            raise TypeError("text must be a string")


@dataclass
class Chunk:
    """Represents a text chunk with metadata"""
    text: str
    page_number: int
    chunk_index: int
    subject_name: str
    course_id: str
    institution_id: str
    topic: Optional[str] = None
    
    def validate(self) -> None:
        """Validate the Chunk data"""
        if not self.text:
            raise ValueError("text cannot be empty")
        if self.page_number < 1:
            raise ValueError("page_number must be >= 1")
        if self.chunk_index < 0:
            raise ValueError("chunk_index must be >= 0")
        if not self.subject_name:
            raise ValueError("subject_name cannot be empty")
        if not self.course_id:
            raise ValueError("course_id cannot be empty")
        if not self.institution_id:
            raise ValueError("institution_id cannot be empty")


@dataclass
class ChunkWithEmbedding(Chunk):
    """Represents a chunk with its embedding vector"""
    embedding: List[float] = field(default_factory=list)
    
    def validate(self) -> None:
        """Validate the ChunkWithEmbedding data"""
        super().validate()
        if not self.embedding:
            raise ValueError("embedding cannot be empty")


@dataclass
class IndexingResult:
    """Result of the PDF indexing process"""
    success: bool
    chunk_count: int
    collection_id: str
    errors: List[str] = field(default_factory=list)
    contradictions: List[str] = field(default_factory=list)
    
    def validate(self) -> None:
        if not self.success and not self.errors:
             raise ValueError("errors must be provided when success is False")


# ============================================================================
# QA Pipeline Data Models
# ============================================================================

@dataclass
class RetrievedChunk:
    """A chunk retrieved from the vector store with similarity score"""
    text: str
    page_number: int
    similarity_score: float
    chunk_id: str
    metadata: Dict[str, Any]

    def validate(self) -> None:
        """Validate the RetrievedChunk data"""
        if not self.text:
            raise ValueError("text cannot be empty")
        if self.page_number < 1:
            raise ValueError("page_number must be >= 1")
        if not (0.0 <= self.similarity_score <= 1.0):
            raise ValueError("similarity_score must be between 0.0 and 1.0")
        if not self.chunk_id:
            raise ValueError("chunk_id cannot be empty")


@dataclass
class ConfidenceScore:
    """Confidence score for a generated answer"""
    level: ConfidenceLevel
    average_similarity: float
    risk_tag: RiskTag

    def validate(self) -> None:
        """Validate the ConfidenceScore data"""
        if not isinstance(self.level, ConfidenceLevel):
            raise TypeError("level must be a ConfidenceLevel enum")
        if not isinstance(self.risk_tag, RiskTag):
            raise TypeError("risk_tag must be a RiskTag enum")
        if not (0.0 <= self.average_similarity <= 1.0):
            raise ValueError("average_similarity must be between 0.0 and 1.0")


@dataclass
class AnswerResult:
    """The result of a question answering request"""
    answer: str
    confidence: ConfidenceScore
    sources: List[RetrievedChunk]
    refused: bool
    refusal_reason: Optional[str] = None
    question_id: Optional[str] = None
    processing_time_ms: float = 0.0
    system_fingerprint: str = ""

    def validate(self) -> None:
        """Validate the AnswerResult data"""
        if not self.answer and not self.refused:
            raise ValueError("answer cannot be empty unless refused is True")
        self.confidence.validate()
        for source in self.sources:
            source.validate()
        if self.refused and not self.refusal_reason:
            raise ValueError("refusal_reason must be provided when refused is True")


# ============================================================================
# Analytics Service Data Models
# ============================================================================

@dataclass
class QuestionLog:
    """Log entry for a question-answer interaction"""
    id: str
    course_id: str
    question: str
    answer: str
    confidence_level: ConfidenceLevel
    confidence_score: float
    risk_tag: RiskTag
    timestamp: datetime
    processing_time_ms: float
    refused: bool = False
    refusal_reason: Optional[str] = None
    sources: List[str] = field(default_factory=list) # List of chunk IDs

@dataclass
class LearningGap:
    """Represents a detected learning gap for a specific topic"""
    topic: str
    question_count: int
    average_confidence: float
    example_questions: List[str]
    page_numbers: List[int]

    def validate(self) -> None:
        """Validate the LearningGap data"""
        if not self.topic:
            raise ValueError("topic cannot be empty")
        if self.question_count < 0:
            raise ValueError("question_count must be >= 0")
        if not (0.0 <= self.average_confidence <= 1.0):
            raise ValueError("average_confidence must be between 0.0 and 1.0")
        if not self.example_questions:
            raise ValueError("example_questions cannot be empty")
        if not self.page_numbers:
            raise ValueError("page_numbers cannot be empty")


@dataclass
class HeatmapSection:
    """Represents a section in the coverage heatmap"""
    page_range: Tuple[int, int]  # (start_page, end_page)
    topic: str
    query_count: int
    intensity: float  # 0.0 to 1.0, normalized query count

    def validate(self) -> None:
        """Validate the HeatmapSection data"""
        if len(self.page_range) != 2:
            raise ValueError("page_range must be a tuple of (start_page, end_page)")
        if self.page_range[0] < 1 or self.page_range[1] < 1:
            raise ValueError("page numbers must be >= 1")
        if self.page_range[0] > self.page_range[1]:
            raise ValueError("start_page must be <= end_page")
        if self.query_count < 0:
            raise ValueError("query_count must be >= 0")
        if not (0.0 <= self.intensity <= 1.0):
            raise ValueError("intensity must be between 0.0 and 1.0")


@dataclass
class CoverageHeatmap:
    """Coverage heatmap showing query frequency by syllabus sections"""
    sections: List[HeatmapSection]

    def validate(self) -> None:
        """Validate the CoverageHeatmap data"""
        for section in self.sections:
            section.validate()


@dataclass
class AnalyticsSummary:
    """Aggregated analytics for a course"""
    course_id: str
    total_questions: int
    average_confidence: float
    confidence_breakdown: Dict[str, float]  # Key is confidence level ('high', 'medium', 'low'), value is percentage
    risk_distribution: Dict[str, int]  # Key is RiskTag.value
    most_asked_topics: List[Tuple[str, int]]  # List of (topic/chunk_id, question_count) ordered by count descending
    learning_gaps: List['LearningGap']  # Detected learning gaps with detailed statistics
    heatmap: Dict[int, int]  # Page number -> Interaction count
    last_updated: datetime


@dataclass
class AuditLogFilters:
    """Filters for querying audit logs"""
    course_id: str
    confidence_level: Optional[str] = None  # 'high', 'medium', 'low'
    risk_tag: Optional[str] = None  # 'SOURCE_BACKED', 'PARTIALLY_INFERRED', 'OUTSIDE_SYLLABUS'
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    
    def validate(self) -> None:
        """Validate the AuditLogFilters data"""
        if not self.course_id:
            raise ValueError("course_id cannot be empty")
        if self.confidence_level and self.confidence_level not in ['high', 'medium', 'low']:
            raise ValueError("confidence_level must be 'high', 'medium', or 'low'")
        if self.risk_tag and self.risk_tag not in ['SOURCE_BACKED', 'PARTIALLY_INFERRED', 'OUTSIDE_SYLLABUS']:
            raise ValueError("risk_tag must be a valid RiskTag value")
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValueError("start_date must be before or equal to end_date")


@dataclass
class AuditLogEntry:
    """Audit log entry for a question-answer interaction"""
    timestamp: datetime
    question: str
    answer: str
    confidence: ConfidenceScore
    sources: List[str]  # List of chunk IDs
    grounding_validated: bool
    user_id: str
    course_id: str
    question_id: str
    refused: bool = False
    refusal_reason: Optional[str] = None
    
    def validate(self) -> None:
        """Validate the AuditLogEntry data"""
        if not self.question:
            raise ValueError("question cannot be empty")
        if not self.course_id:
            raise ValueError("course_id cannot be empty")
        if not self.user_id:
            raise ValueError("user_id cannot be empty")
        self.confidence.validate()
