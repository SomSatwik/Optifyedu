# Design Document: SyllabusGuard

## Overview

SyllabusGuard is a hallucination-resistant academic AI system that provides syllabus-grounded question answering with confidence scoring and explainability. The system uses a retrieval-augmented generation (RAG) architecture with strict grounding enforcement, ensuring students receive only source-backed information.

The architecture follows a modular design with clear separation between:
- **Frontend Layer**: Next.js application with student and faculty interfaces
- **Backend Layer**: FastAPI services for document processing, question answering, and analytics
- **Data Layer**: ChromaDB vector store for embeddings and PostgreSQL for structured data
- **LLM Layer**: Google Gemini API for embeddings and text generation

The system prioritizes safety over completeness, refusing to answer questions when confidence is insufficient rather than risking hallucinated responses.

## Architecture

### High-Level Architecture

```mermaid
graph TB
    subgraph "Frontend Layer"
        SI[Student Interface]
        FI[Faculty Interface]
    end
    
    subgraph "Backend Layer"
        API[FastAPI Server]
        IS[Indexing Service]
        QA[QA Pipeline]
        AS[Analytics Service]
        CD[Contradiction Detector]
    end
    
    subgraph "Data Layer"
        VDB[(ChromaDB<br/>Vector Store)]
        PG[(PostgreSQL<br/>Metadata & Logs)]
    end
    
    subgraph "External Services"
        GEMINI[Google Gemini API]
    end
    
    SI -->|Questions| API
    FI -->|Upload PDFs| API
    FI -->|Get Analytics| API
    
    API --> IS
    API --> QA
    API --> AS
    
    IS -->|Generate Embeddings| GEMINI
    IS -->|Store Chunks| VDB
    IS -->|Store Metadata| PG
    IS --> CD
    
    QA -->|Embed Question| GEMINI
    QA -->|Retrieve Chunks| VDB
    QA -->|Generate Answer| GEMINI
    QA -->|Log Response| PG
    
    AS -->|Query Metrics| PG
    AS -->|Analyze Patterns| VDB
    
    CD -->|Flag Contradictions| PG
```

### Component Responsibilities

**Frontend Components:**
- **Student Interface**: Question input, answer display with confidence badges, source viewer, question history
- **Faculty Interface**: PDF upload, analytics dashboard, learning gap viewer, coverage heatmap, settings panel

**Backend Services:**
- **Indexing Service**: PDF text extraction, chunking, embedding generation, metadata extraction, contradiction detection
- **QA Pipeline**: Question embedding, similarity search, confidence calculation, context assembly, LLM prompting, response validation
- **Analytics Service**: Question tracking, confidence aggregation, topic analysis, learning gap detection, audit log management
- **Contradiction Detector**: Semantic similarity analysis, conflict identification, flagging system

**Data Stores:**
- **ChromaDB**: Stores document embeddings, chunk text, and metadata for similarity search
- **PostgreSQL**: Stores questions, answers, confidence scores, audit logs, user data, and analytics

## Components and Interfaces

### 1. Indexing Service

**Purpose**: Process uploaded PDFs and prepare them for retrieval.

**Interface:**
```python
class IndexingService:
    def process_pdf(
        self,
        pdf_file: bytes,
        subject_name: str,
        course_id: str,
        institution_id: str
    ) -> IndexingResult:
        """
        Extract text from PDF, chunk it, generate embeddings, and store in vector database.
        
        Returns:
            IndexingResult with chunk_count, success status, and any errors
        """
        pass
    
    def extract_text(self, pdf_file: bytes) -> List[PageText]:
        """Extract text from each page of the PDF."""
        pass
    
    def chunk_text(
        self,
        pages: List[PageText],
        chunk_size: int = 700,
        overlap: int = 100
    ) -> List[Chunk]:
        """Split text into overlapping chunks with metadata."""
        pass
    
    def generate_embeddings(self, chunks: List[Chunk]) -> List[ChunkWithEmbedding]:
        """Generate embeddings using Gemini API."""
        pass
    
    def store_chunks(
        self,
        chunks: List[ChunkWithEmbedding],
        collection_name: str
    ) -> None:
        """Store chunks and embeddings in ChromaDB."""
        pass
```

**Data Models:**
```python
@dataclass
class PageText:
    page_number: int
    text: str

@dataclass
class Chunk:
    text: str
    page_number: int
    chunk_index: int
    subject_name: str
    course_id: str
    institution_id: str
    topic: Optional[str] = None

@dataclass
class ChunkWithEmbedding(Chunk):
    embedding: List[float]

@dataclass
class IndexingResult:
    success: bool
    chunk_count: int
    errors: List[str]
    collection_id: str
```

**Implementation Notes:**
- Use PyPDF2 or pdfplumber for text extraction
- Implement token-based chunking using tiktoken
- Batch embedding requests to Gemini (max 100 per batch)
- Store chunks with metadata in ChromaDB collections scoped by course_id
- Handle PDF extraction errors gracefully (scanned PDFs, corrupted files)

### 2. QA Pipeline

**Purpose**: Process student questions and generate grounded answers with confidence scores.

**Interface:**
```python
class QAPipeline:
    def answer_question(
        self,
        question: str,
        course_id: str,
        institution_id: str,
        user_id: str,
        mode: AnswerMode = AnswerMode.FULL
    ) -> AnswerResult:
        """
        Process question through retrieval, confidence scoring, and generation.
        
        Returns:
            AnswerResult with answer text, confidence, risk tag, and sources
        """
        pass
    
    def embed_question(self, question: str) -> List[float]:
        """Generate embedding for the question."""
        pass
    
    def retrieve_chunks(
        self,
        question_embedding: List[float],
        course_id: str,
        top_k: int = 5
    ) -> List[RetrievedChunk]:
        """Retrieve most similar chunks from vector store."""
        pass
    
    def calculate_confidence(
        self,
        retrieved_chunks: List[RetrievedChunk]
    ) -> ConfidenceScore:
        """Calculate confidence level based on similarity scores."""
        pass
    
    def generate_answer(
        self,
        question: str,
        context_chunks: List[RetrievedChunk],
        confidence: ConfidenceScore,
        mode: AnswerMode
    ) -> str:
        """Generate answer using Gemini with strict grounding."""
        pass
    
    def validate_grounding(
        self,
        answer: str,
        context_chunks: List[RetrievedChunk]
    ) -> bool:
        """Check if answer stays within provided context."""
        pass
```

**Data Models:**
```python
@dataclass
class RetrievedChunk:
    text: str
    page_number: int
    similarity_score: float
    chunk_id: str
    metadata: Dict[str, Any]

@dataclass
class ConfidenceScore:
    level: ConfidenceLevel  # HIGH, MEDIUM, LOW
    average_similarity: float
    risk_tag: RiskTag  # SOURCE_BACKED, PARTIALLY_INFERRED, OUTSIDE_SYLLABUS

class ConfidenceLevel(Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

class RiskTag(Enum):
    SOURCE_BACKED = "SOURCE_BACKED"
    PARTIALLY_INFERRED = "PARTIALLY_INFERRED"
    OUTSIDE_SYLLABUS = "OUTSIDE_SYLLABUS"

class AnswerMode(Enum):
    FULL = "full"
    HINTS = "hints"

@dataclass
class AnswerResult:
    answer: str
    confidence: ConfidenceScore
    sources: List[RetrievedChunk]
    refused: bool
    refusal_reason: Optional[str] = None
    question_id: str = None
```

**Implementation Notes:**
- Use Gemini embedding model (text-embedding-004 or latest)
- ChromaDB cosine similarity for retrieval
- Confidence thresholds: High ≥0.75, Medium 0.5-0.75, Low <0.5
- Refuse to answer when confidence is LOW
- Prompt engineering for strict grounding:
  ```
  You are an academic AI assistant. Answer ONLY based on the provided syllabus excerpts.
  If the answer is not in the excerpts, say "I cannot answer this based on the syllabus."
  Do not add information beyond what is explicitly stated in the context.
  
  Context:
  {context_chunks}
  
  Question: {question}
  
  Answer:
  ```
- For HINTS mode, modify prompt to provide guidance instead of direct answers
- Log all interactions for audit trail

### 3. Confidence Engine

**Purpose**: Calculate confidence scores and assign risk tags based on retrieval quality.

**Interface:**
```python
class ConfidenceEngine:
    def calculate_confidence(
        self,
        similarity_scores: List[float],
        strict_mode: bool = False
    ) -> ConfidenceScore:
        """
        Calculate confidence level from similarity scores.
        
        Args:
            similarity_scores: List of cosine similarity scores from retrieval
            strict_mode: If True, only HIGH confidence is acceptable
        
        Returns:
            ConfidenceScore with level, average, and risk tag
        """
        pass
    
    def assign_risk_tag(self, level: ConfidenceLevel) -> RiskTag:
        """Map confidence level to risk tag."""
        pass
    
    def should_refuse(
        self,
        confidence: ConfidenceScore,
        strict_mode: bool
    ) -> Tuple[bool, Optional[str]]:
        """
        Determine if question should be refused.
        
        Returns:
            (should_refuse, refusal_reason)
        """
        pass
```

**Implementation Notes:**
- Average similarity score = mean of top-k retrieved chunks
- Strict mode: refuse anything below HIGH confidence
- Normal mode: refuse only LOW confidence
- Refusal messages should be educational and guide students

### 4. Analytics Service

**Purpose**: Track questions, analyze patterns, and detect learning gaps.

**Interface:**
```python
class AnalyticsService:
    def log_question(
        self,
        question: str,
        answer: AnswerResult,
        course_id: str,
        user_id: str
    ) -> None:
        """Log question and answer for analytics."""
        pass
    
    def get_analytics(
        self,
        course_id: str,
        date_range: Optional[DateRange] = None
    ) -> CourseAnalytics:
        """Get aggregated analytics for a course."""
        pass
    
    def detect_learning_gaps(
        self,
        course_id: str,
        threshold: int = 3
    ) -> List[LearningGap]:
        """
        Identify topics with repeated low-confidence questions.
        
        Args:
            threshold: Minimum number of low-confidence questions to flag a gap
        """
        pass
    
    def get_coverage_heatmap(
        self,
        course_id: str
    ) -> CoverageHeatmap:
        """Generate heatmap of syllabus section query frequency."""
        pass
    
    def get_audit_log(
        self,
        filters: AuditLogFilters
    ) -> List[AuditLogEntry]:
        """Retrieve filtered audit log entries."""
        pass
```

**Data Models:**
```python
@dataclass
class CourseAnalytics:
    total_questions: int
    confidence_breakdown: Dict[ConfidenceLevel, int]  # {HIGH: 45, MEDIUM: 30, LOW: 25}
    most_asked_topics: List[Tuple[str, int]]  # [(topic, count), ...]
    learning_gaps: List[LearningGap]
    average_confidence: float
    refusal_rate: float

@dataclass
class LearningGap:
    topic: str
    question_count: int
    average_confidence: float
    example_questions: List[str]
    page_numbers: List[int]

@dataclass
class CoverageHeatmap:
    sections: List[HeatmapSection]

@dataclass
class HeatmapSection:
    page_range: Tuple[int, int]
    topic: str
    query_count: int
    intensity: float  # 0.0 to 1.0

@dataclass
class AuditLogEntry:
    timestamp: datetime
    question: str
    answer: str
    confidence: ConfidenceScore
    sources: List[str]
    grounding_validated: bool
    user_id: str
    course_id: str
```

**Implementation Notes:**
- Store all questions in PostgreSQL with timestamps
- Use topic extraction from chunk metadata for gap detection
- Learning gap threshold: 3+ questions with avg confidence < 0.6
- Heatmap: group chunks by page ranges, count queries per range
- Audit log: include grounding validation flag for hallucination monitoring

### 5. Contradiction Detector

**Purpose**: Identify potentially contradictory information in syllabus materials.

**Interface:**
```python
class ContradictionDetector:
    def detect_contradictions(
        self,
        chunks: List[ChunkWithEmbedding],
        similarity_threshold: float = 0.85,
        semantic_difference_threshold: float = 0.3
    ) -> List[Contradiction]:
        """
        Find chunk pairs that are semantically similar but potentially contradictory.
        
        Args:
            similarity_threshold: Minimum similarity to consider chunks related
            semantic_difference_threshold: Threshold for detecting contradiction signals
        """
        pass
    
    def analyze_chunk_pair(
        self,
        chunk1: ChunkWithEmbedding,
        chunk2: ChunkWithEmbedding
    ) -> Optional[Contradiction]:
        """Analyze a pair of chunks for contradictions."""
        pass
```

**Data Models:**
```python
@dataclass
class Contradiction:
    chunk1_id: str
    chunk2_id: str
    chunk1_text: str
    chunk2_text: str
    page1: int
    page2: int
    similarity_score: float
    contradiction_confidence: float
    flagged_at: datetime
```

**Implementation Notes:**
- Compare chunks with high semantic similarity (>0.85)
- Use Gemini to analyze if similar chunks contain contradictory information
- Prompt: "Do these two excerpts contradict each other? Answer YES or NO and explain."
- Store flagged contradictions in PostgreSQL
- Display contradictions in faculty analytics panel

### 6. Frontend Components

**Student Interface (Next.js):**

**Pages:**
- `/student/dashboard` - Main question interface
- `/student/history` - Question history with filters
- `/student/sources` - Detailed source viewer for a specific answer

**Components:**
```typescript
// QuestionInput.tsx
interface QuestionInputProps {
  onSubmit: (question: string) => Promise<void>;
  loading: boolean;
}

// AnswerCard.tsx
interface AnswerCardProps {
  answer: AnswerResult;
  onViewSources: () => void;
}

// ConfidenceBadge.tsx
interface ConfidenceBadgeProps {
  level: ConfidenceLevel;
  score: number;
}

// RiskTag.tsx
interface RiskTagProps {
  tag: RiskTag;
}

// SourceViewer.tsx
interface SourceViewerProps {
  sources: RetrievedChunk[];
  onClose: () => void;
}

// ExplainabilityPanel.tsx
interface ExplainabilityPanelProps {
  sources: RetrievedChunk[];
  confidence: ConfidenceScore;
  confidenceBreakdown: {
    averageSimilarity: number;
    topScores: number[];
    threshold: number;
  };
}
```

**Faculty Interface (Next.js):**

**Pages:**
- `/faculty/upload` - PDF upload interface
- `/faculty/analytics` - Analytics dashboard
- `/faculty/gaps` - Learning gap viewer
- `/faculty/heatmap` - Coverage heatmap
- `/faculty/contradictions` - Contradiction review
- `/faculty/settings` - System settings (strict mode, academic integrity mode)

**Components:**
```typescript
// PDFUploader.tsx
interface PDFUploaderProps {
  onUpload: (file: File, metadata: CourseMetadata) => Promise<void>;
}

// AnalyticsDashboard.tsx
interface AnalyticsDashboardProps {
  analytics: CourseAnalytics;
  dateRange: DateRange;
  onDateRangeChange: (range: DateRange) => void;
}

// LearningGapCard.tsx
interface LearningGapCardProps {
  gap: LearningGap;
  onViewDetails: () => void;
}

// CoverageHeatmap.tsx
interface CoverageHeatmapProps {
  heatmap: CoverageHeatmap;
  onSectionClick: (section: HeatmapSection) => void;
}

// ContradictionReviewer.tsx
interface ContradictionReviewerProps {
  contradictions: Contradiction[];
  onResolve: (contradictionId: string) => void;
}

// SettingsPanel.tsx
interface SettingsPanelProps {
  strictMode: boolean;
  academicIntegrityMode: AnswerMode;
  onStrictModeToggle: (enabled: boolean) => void;
  onModeChange: (mode: AnswerMode) => void;
}
```

**Styling:**
- Tailwind CSS for utility-first styling
- Glass-morphism cards: `backdrop-blur-lg bg-white/30 border border-white/20`
- Confidence badges: Green (HIGH), Yellow (MEDIUM), Red (LOW)
- Risk tags: Badge with icon and color coding
- Responsive design for mobile and desktop

**Interactive Features & Animations:**

*Micro-interactions:*
- Button hover effects with scale and shadow transitions
- Input focus states with border glow
- Card hover effects with subtle lift
- Smooth page transitions using Framer Motion or CSS transitions
- Loading states with skeleton screens and shimmer effects

*Animations:*
- Fade-in animations for new content (duration: 300ms)
- Slide-in animations for modals and drawers (duration: 400ms)
- Progress ring animations for confidence badges
- Pulse animations for warnings and low confidence alerts
- Typing indicator animation while AI generates responses
- Smooth expand/collapse for long answers
- Chart animations on data load and updates

*Real-time Updates:*
- WebSocket or polling for live analytics updates
- Real-time upload progress with percentage and time estimates
- Live indexing status updates (extracting → chunking → embedding → storing)
- Typing indicators during question processing
- Toast notifications for background operations

*User Experience Enhancements:*
- Auto-resize textareas that grow with content
- Character counters with visual warnings near limits
- Keyboard shortcuts (Ctrl+Enter to submit, Esc to close modals)
- Copy-to-clipboard with success feedback
- Drag-and-drop with visual drop zones and file previews
- Search with debouncing (300ms delay)
- Infinite scroll with "Load More" fallback
- Empty states with helpful prompts and example actions
- Error states with retry buttons and clear messages

*Accessibility Features:*
- ARIA labels for all interactive elements
- Keyboard navigation support (Tab, Enter, Esc)
- Focus indicators with high contrast
- Screen reader announcements for dynamic content
- Reduced motion support for users with motion sensitivity
- High contrast mode support
- Semantic HTML structure

## Data Models

### Database Schema (PostgreSQL)

```sql
-- Institutions table (multi-tenancy)
CREATE TABLE institutions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Courses table
CREATE TABLE courses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_id UUID REFERENCES institutions(id),
    subject_name VARCHAR(255) NOT NULL,
    course_code VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    collection_name VARCHAR(255) NOT NULL  -- ChromaDB collection identifier
);

-- Users table
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_id UUID REFERENCES institutions(id),
    email VARCHAR(255) UNIQUE NOT NULL,
    role VARCHAR(50) NOT NULL,  -- 'student', 'faculty', 'admin'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Questions log
CREATE TABLE questions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    course_id UUID REFERENCES courses(id),
    user_id UUID REFERENCES users(id),
    question_text TEXT NOT NULL,
    answer_text TEXT,
    confidence_level VARCHAR(20),  -- 'high', 'medium', 'low'
    average_similarity FLOAT,
    risk_tag VARCHAR(50),
    refused BOOLEAN DEFAULT FALSE,
    refusal_reason TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Retrieved sources (for audit trail)
CREATE TABLE question_sources (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    question_id UUID REFERENCES questions(id),
    chunk_id VARCHAR(255) NOT NULL,  -- ChromaDB chunk ID
    chunk_text TEXT NOT NULL,
    page_number INT,
    similarity_score FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Contradictions
CREATE TABLE contradictions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    course_id UUID REFERENCES courses(id),
    chunk1_id VARCHAR(255) NOT NULL,
    chunk2_id VARCHAR(255) NOT NULL,
    chunk1_text TEXT NOT NULL,
    chunk2_text TEXT NOT NULL,
    page1 INT,
    page2 INT,
    similarity_score FLOAT,
    contradiction_confidence FLOAT,
    resolved BOOLEAN DEFAULT FALSE,
    flagged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Settings
CREATE TABLE course_settings (
    course_id UUID PRIMARY KEY REFERENCES courses(id),
    strict_mode BOOLEAN DEFAULT FALSE,
    academic_integrity_mode VARCHAR(20) DEFAULT 'full',  -- 'full' or 'hints'
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for performance
CREATE INDEX idx_questions_course_id ON questions(course_id);
CREATE INDEX idx_questions_created_at ON questions(created_at);
CREATE INDEX idx_questions_confidence ON questions(confidence_level);
CREATE INDEX idx_question_sources_question_id ON question_sources(question_id);
CREATE INDEX idx_contradictions_course_id ON contradictions(course_id);
```

### ChromaDB Collections

**Collection Structure:**
- One collection per course: `course_{course_id}`
- Each document contains:
  - `id`: Unique chunk identifier
  - `embedding`: Vector embedding (Gemini dimensions)
  - `metadata`:
    ```json
    {
      "course_id": "uuid",
      "institution_id": "uuid",
      "page_number": 5,
      "chunk_index": 2,
      "subject_name": "Computer Science 101",
      "topic": "Data Structures",
      "text": "chunk text content..."
    }
    ```

**Query Pattern:**
```python
results = collection.query(
    query_embeddings=[question_embedding],
    n_results=5,
    where={"course_id": course_id}  # Tenant isolation
)
```


## Correctness Properties

A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.

### Property 1: PDF Text Extraction Completeness

*For any* valid PDF file with N pages, extracting text should produce exactly N PageText objects, one for each page.

**Validates: Requirements 1.1**

### Property 2: Chunk Size Boundaries

*For any* extracted text, all generated chunks should have token counts between 500 and 800 tokens (inclusive), except possibly the final chunk which may be smaller.

**Validates: Requirements 1.2**

### Property 3: Chunk Overlap Consistency

*For any* two consecutive chunks, the last 100 tokens of chunk N should match the first 100 tokens of chunk N+1 (except for the final chunk).

**Validates: Requirements 1.2**

### Property 4: Embedding Generation Completeness

*For any* set of chunks, every chunk should receive an embedding vector of the expected dimension (Gemini embedding dimension).

**Validates: Requirements 1.3**

### Property 5: Metadata Completeness for Stored Chunks

*For any* chunk stored in the Vector_Store, it should include all required metadata fields: subject_name, page_number, course_id, and institution_id.

**Validates: Requirements 1.4**

### Property 6: Upload Response Structure

*For any* completed PDF upload, the response should include a success boolean and a chunk_count integer.

**Validates: Requirements 1.5**

### Property 7: Question Embedding Generation

*For any* non-empty question string, the QA_Pipeline should generate an embedding vector of the expected dimension.

**Validates: Requirements 2.1**

### Property 8: Retrieval Count Constraint

*For any* question, the QA_Pipeline should retrieve at most 5 chunks (or fewer if the database contains fewer than 5 chunks for that course).

**Validates: Requirements 2.2**

### Property 9: Average Similarity Calculation Correctness

*For any* set of retrieved chunks with similarity scores, the calculated average similarity should equal the arithmetic mean of all similarity scores.

**Validates: Requirements 2.3**

### Property 10: Context Grounding Constraint

*For any* question, the context sent to the LLM should contain only and exactly the text from the retrieved chunks, with no additional information.

**Validates: Requirements 2.4**

### Property 11: Response Structure Completeness

*For any* answered question, the response should include answer text, confidence level, and risk tag fields.

**Validates: Requirements 2.5**

### Property 12: Confidence Level Classification Correctness

*For any* average similarity score S:
- If S >= 0.75, confidence level should be HIGH
- If 0.5 <= S < 0.75, confidence level should be MEDIUM  
- If S < 0.5, confidence level should be LOW

**Validates: Requirements 3.1, 3.2, 3.3**

### Property 13: Low Confidence Refusal

*For any* question with LOW confidence level, the system should refuse to answer and set the refused flag to true.

**Validates: Requirements 3.4**

### Property 14: Risk Tag Mapping Correctness

*For any* confidence level:
- HIGH confidence should map to SOURCE_BACKED risk tag
- MEDIUM confidence should map to PARTIALLY_INFERRED risk tag
- LOW confidence should map to OUTSIDE_SYLLABUS risk tag

**Validates: Requirements 4.1, 4.2, 4.3**

### Property 15: Source Reference Storage

*For any* generated answer, all retrieved chunks used as context should be stored and associated with the question record.

**Validates: Requirements 5.1**

### Property 16: Source Display Completeness

*For any* retrieved chunk displayed in the source viewer, it should show chunk text, page number, and similarity score.

**Validates: Requirements 5.3**

### Property 17: Source Ordering by Similarity

*For any* set of displayed sources, they should be ordered by similarity score in descending order (highest first).

**Validates: Requirements 5.4**

### Property 18: Analytics Confidence Breakdown Totals

*For any* confidence breakdown in analytics, the sum of percentages for HIGH, MEDIUM, and LOW should equal 100% (within floating point tolerance).

**Validates: Requirements 7.2**

### Property 19: Topic Frequency Ordering

*For any* list of most frequently asked topics, topics should be ordered by question count in descending order.

**Validates: Requirements 7.3**

### Property 20: Learning Gap Detection Threshold

*For any* topic with 3 or more questions having average confidence below 0.6, the topic should be flagged as a learning gap.

**Validates: Requirements 8.2**

### Property 21: Learning Gap Detail Completeness

*For any* detected learning gap, it should include question count, average confidence score, and at least one example question.

**Validates: Requirements 8.4, 8.5**

### Property 22: Contradiction Pair Symmetry

*For any* flagged contradiction between chunk A and chunk B, if (A, B) is flagged, then the system should treat (B, A) as the same contradiction (no duplicates).

**Validates: Requirements 9.2**

### Property 23: Audit Log Completeness

*For any* generated answer, the audit log entry should include question text, answer text, retrieved chunk references, similarity scores, and confidence level.

**Validates: Requirements 10.1**

### Property 24: Grounding Validation Recording

*For any* audit log entry, it should include a boolean flag indicating whether grounding validation was performed.

**Validates: Requirements 10.2**

### Property 25: Audit Log Export Format Validity

*For any* exported audit log in CSV or JSON format, the output should be valid according to the format specification and include all grounding metrics.

**Validates: Requirements 10.5**

### Property 26: Strict Mode Refusal Behavior

*For any* question in strict mode, if confidence level is not HIGH, the system should refuse to answer.

**Validates: Requirements 11.1**

### Property 27: Strict Mode Guidance Inclusion

*For any* refusal in strict mode, the refusal message should include guidance on rephrasing the question.

**Validates: Requirements 11.2**

### Property 28: Normal Mode Medium Confidence Handling

*For any* question with MEDIUM confidence when strict mode is disabled, the system should provide an answer (not refuse).

**Validates: Requirements 11.3**

### Property 29: Academic Integrity Mode Behavior

*For any* question:
- In "hints" mode, the response should include page numbers and topic references but not direct answers
- In "full" mode, the response should include complete answers

**Validates: Requirements 12.1, 12.2, 12.3**

### Property 30: Heatmap Color Intensity Monotonicity

*For any* two heatmap sections A and B, if A has more queries than B, then A's intensity value should be greater than or equal to B's intensity value.

**Validates: Requirements 13.2**

### Property 31: Zero-Query Section Highlighting

*For any* heatmap section with zero queries, it should be flagged or highlighted as potentially overlooked.

**Validates: Requirements 13.3**

### Property 32: API Endpoint Response Structure

*For any* successful API call:
- POST /upload should return {success: boolean, chunk_count: number}
- POST /ask should return {answer: string, confidence: object, risk_tag: string, sources: array}
- GET /analytics should return {total_questions: number, confidence_breakdown: object, learning_gaps: array}

**Validates: Requirements 14.1, 14.2, 14.3**

### Property 33: API Error Response Format

*For any* failed API request, the response should include an appropriate HTTP status code (4xx or 5xx) and an error message.

**Validates: Requirements 14.4**

### Property 34: Environment Variable Configuration

*For any* system startup, if GEMINI_API_KEY is not set, the system should fail to start with a clear error message.

**Validates: Requirements 15.1, 15.3**

### Property 35: Tenant Data Isolation

*For any* database query for course data, the results should only include records matching the specified institution_id and course_id (no cross-tenant data leakage).

**Validates: Requirements 16.1, 16.2, 16.4**

### Property 36: Session Tenant Association

*For any* authenticated user session, all operations should be scoped to the user's associated tenant (institution_id).

**Validates: Requirements 16.3**

### Property 37: Chunking Preserves Content

*For any* text that is chunked, concatenating all chunks (removing overlap) should reconstruct the original text without loss of content.

**Validates: Requirements 1.2**

### Property 38: Retrieval Tenant Filtering

*For any* vector similarity search, the query should include a filter for course_id to ensure only chunks from the correct course are retrieved.

**Validates: Requirements 16.2**

### Property 39: Confidence Badge Display

*For any* displayed answer in the Student Interface, the rendered output should contain a confidence badge element with the correct confidence level.

**Validates: Requirements 3.5**

### Property 40: Risk Tag Display

*For any* displayed answer in the Student Interface, the rendered output should contain a risk tag element alongside the confidence badge.

**Validates: Requirements 4.4**

## Error Handling

### PDF Processing Errors

**Corrupted or Invalid PDFs:**
- Catch PDF parsing exceptions
- Return error response with clear message: "Unable to process PDF. Please ensure the file is not corrupted."
- Log error details for debugging

**Scanned PDFs (No Text Layer):**
- Detect when text extraction yields empty or minimal content
- Return error: "This PDF appears to be scanned. Please upload a PDF with selectable text or use OCR preprocessing."
- Suggest OCR solutions

**Large PDFs:**
- Implement file size limit (e.g., 50MB)
- Return error if exceeded: "PDF file too large. Maximum size is 50MB."
- Consider chunked upload for future enhancement

### Gemini API Errors

**Rate Limiting:**
- Implement exponential backoff for rate limit errors
- Queue requests if rate limit is hit
- Return user-friendly message: "System is experiencing high load. Please try again in a moment."

**API Key Invalid:**
- Fail fast on startup if API key is invalid
- Clear error message: "Invalid GEMINI_API_KEY. Please check your configuration."

**Network Errors:**
- Retry transient network failures (max 3 attempts)
- Return error after retries exhausted: "Unable to connect to AI service. Please try again later."

**Token Limit Exceeded:**
- Truncate context if it exceeds token limits
- Log warning when truncation occurs
- Prioritize highest similarity chunks

### Database Errors

**ChromaDB Connection Failures:**
- Retry connection with exponential backoff
- Return error if database unavailable: "Vector database unavailable. Please contact support."
- Health check endpoint should report database status

**PostgreSQL Connection Failures:**
- Use connection pooling with automatic reconnection
- Return error for failed queries: "Database error. Please try again."
- Log detailed error for debugging

**Duplicate Course IDs:**
- Enforce unique constraints in database
- Return error: "A course with this ID already exists."

### Question Answering Errors

**Empty Question:**
- Validate question is not empty or whitespace-only
- Return error: "Please enter a question."

**No Chunks Retrieved:**
- Handle case where vector search returns no results
- Return: "No relevant information found in the syllabus. Please try rephrasing your question."

**LLM Generation Failure:**
- Catch generation errors
- Return: "Unable to generate answer. Please try again."
- Log error details

### Authentication and Authorization Errors

**Invalid Token:**
- Return 401 Unauthorized
- Message: "Invalid or expired authentication token."

**Insufficient Permissions:**
- Return 403 Forbidden
- Message: "You do not have permission to access this resource."

**Rate Limit Exceeded:**
- Return 429 Too Many Requests
- Include Retry-After header
- Message: "Rate limit exceeded. Please try again in {seconds} seconds."

### Multi-Tenancy Errors

**Tenant Mismatch:**
- Validate user's tenant matches requested resource tenant
- Return 403 Forbidden if mismatch
- Message: "Access denied. Resource belongs to a different institution."

**Missing Tenant Context:**
- Require tenant context for all operations
- Return 400 Bad Request if missing
- Message: "Institution or course context required."

## Testing Strategy

### Dual Testing Approach

SyllabusGuard requires both unit testing and property-based testing for comprehensive coverage:

**Unit Tests** focus on:
- Specific examples demonstrating correct behavior
- Edge cases (empty PDFs, single-page documents, boundary confidence scores)
- Error conditions (invalid API keys, network failures, malformed requests)
- Integration points between components
- UI component rendering with specific props

**Property-Based Tests** focus on:
- Universal properties that hold for all inputs
- Comprehensive input coverage through randomization
- Invariants that must be maintained (chunk size bounds, confidence classification)
- Round-trip properties (chunking preserves content)
- Mathematical correctness (average similarity calculation)

### Property-Based Testing Configuration

**Framework Selection:**
- **Python Backend**: Use Hypothesis for property-based testing
- **TypeScript Frontend**: Use fast-check for property-based testing

**Test Configuration:**
- Minimum 100 iterations per property test (due to randomization)
- Each property test must reference its design document property
- Tag format: `# Feature: syllabusguard, Property {number}: {property_text}`

**Example Property Test Structure (Python/Hypothesis):**

```python
from hypothesis import given, strategies as st
import pytest

# Feature: syllabusguard, Property 12: Confidence Level Classification Correctness
@given(similarity_score=st.floats(min_value=0.0, max_value=1.0))
def test_confidence_classification(similarity_score):
    """
    For any average similarity score S:
    - If S >= 0.75, confidence level should be HIGH
    - If 0.5 <= S < 0.75, confidence level should be MEDIUM
    - If S < 0.5, confidence level should be LOW
    """
    confidence = ConfidenceEngine().calculate_confidence([similarity_score])
    
    if similarity_score >= 0.75:
        assert confidence.level == ConfidenceLevel.HIGH
        assert confidence.risk_tag == RiskTag.SOURCE_BACKED
    elif similarity_score >= 0.5:
        assert confidence.level == ConfidenceLevel.MEDIUM
        assert confidence.risk_tag == RiskTag.PARTIALLY_INFERRED
    else:
        assert confidence.level == ConfidenceLevel.LOW
        assert confidence.risk_tag == RiskTag.OUTSIDE_SYLLABUS
```

**Example Property Test Structure (TypeScript/fast-check):**

```typescript
import fc from 'fast-check';
import { describe, it, expect } from 'vitest';

// Feature: syllabusguard, Property 18: Analytics Confidence Breakdown Totals
describe('Analytics Confidence Breakdown', () => {
  it('should sum to 100%', () => {
    fc.assert(
      fc.property(
        fc.record({
          high: fc.integer({ min: 0, max: 100 }),
          medium: fc.integer({ min: 0, max: 100 }),
          low: fc.integer({ min: 0, max: 100 }),
        }).filter(({ high, medium, low }) => high + medium + low === 100),
        (breakdown) => {
          const total = breakdown.high + breakdown.medium + breakdown.low;
          expect(total).toBe(100);
        }
      ),
      { numRuns: 100 }
    );
  });
});
```

### Unit Testing Strategy

**Backend Unit Tests (pytest):**

1. **Indexing Service Tests:**
   - Test PDF text extraction with sample PDFs
   - Test chunking with various text lengths
   - Test embedding generation (mock Gemini API)
   - Test metadata extraction
   - Edge cases: empty PDFs, single-page PDFs, very large PDFs

2. **QA Pipeline Tests:**
   - Test question embedding generation
   - Test retrieval with mock vector store
   - Test confidence calculation with known similarity scores
   - Test answer generation with mock LLM
   - Test refusal logic for low confidence
   - Edge cases: empty questions, no retrieved chunks

3. **Analytics Service Tests:**
   - Test question logging
   - Test analytics aggregation
   - Test learning gap detection with known data
   - Test heatmap generation
   - Edge cases: no questions, single question

4. **Contradiction Detector Tests:**
   - Test contradiction detection with known contradictory chunks
   - Test with non-contradictory similar chunks
   - Edge cases: identical chunks, very dissimilar chunks

5. **API Endpoint Tests:**
   - Test each endpoint with valid requests
   - Test error responses for invalid requests
   - Test authentication and authorization
   - Test rate limiting

**Frontend Unit Tests (Vitest + React Testing Library):**

1. **Component Tests:**
   - Test QuestionInput renders and handles submission
   - Test AnswerCard displays all required elements
   - Test ConfidenceBadge shows correct colors and labels
   - Test RiskTag displays correct tag
   - Test SourceViewer displays sources correctly
   - Test ExplainabilityPanel shows confidence breakdown

2. **Integration Tests:**
   - Test student dashboard flow: input question → display answer
   - Test faculty analytics dashboard data display
   - Test PDF upload flow
   - Test settings panel mode toggles

3. **Edge Cases:**
   - Test loading states
   - Test error states
   - Test empty states (no questions, no analytics)

### Test Coverage Goals

- **Backend Code Coverage**: Minimum 80%
- **Frontend Code Coverage**: Minimum 75%
- **Property Tests**: All 40 correctness properties implemented
- **Integration Tests**: All critical user flows covered

### Continuous Integration

- Run all tests on every commit
- Run property tests with 100 iterations in CI
- Run extended property tests (1000 iterations) nightly
- Fail build if any test fails or coverage drops below threshold

### Manual Testing Checklist

Before release, manually verify:
1. Demo scenario 1: Syllabus-based question returns HIGH confidence
2. Demo scenario 2: Vague question returns MEDIUM confidence with warnings
3. Demo scenario 3: Unrelated question is refused with OUTSIDE_SYLLABUS tag
4. PDF upload and indexing completes successfully
5. Analytics dashboard displays correct metrics
6. Learning gaps are detected and displayed
7. Coverage heatmap renders correctly
8. Strict mode toggle changes behavior
9. Academic integrity mode toggle changes answer format
10. Source viewer shows all retrieved chunks with scores
