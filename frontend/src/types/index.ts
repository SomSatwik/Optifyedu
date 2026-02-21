
/**
 * SyllabusGuard Data Models
 * 
 * TypeScript definitions matching the Python backend data models.
 */

// ============================================================================
// Enums
// ============================================================================

export enum ConfidenceLevel {
  HIGH = "high",
  MEDIUM = "medium",
  LOW = "low"
}

export enum RiskTag {
  SOURCE_BACKED = "SOURCE_BACKED",
  PARTIALLY_INFERRED = "PARTIALLY_INFERRED",
  OUTSIDE_SYLLABUS = "OUTSIDE_SYLLABUS"
}

export enum AnswerMode {
  FULL = "full",
  HINTS = "hints"
}

// ============================================================================
// Indexing Service Interfaces
// ============================================================================

export interface PageText {
  page_number: number;
  text: string;
}

export interface Chunk {
  text: string;
  page_number: number;
  chunk_index: number;
  subject_name: string;
  course_id: string;
  institution_id: string;
  topic?: string;
}

export interface ChunkWithEmbedding extends Chunk {
  embedding: number[];
}

export interface IndexingResult {
  success: boolean;
  chunk_count: number;
  collection_id: string;
  errors?: string[];
  contradictions?: string[];
}

// ============================================================================
// QA Pipeline Interfaces
// ============================================================================

export interface RetrievedChunk {
  text: string;
  page_number: number;
  similarity_score: number;
  chunk_id: string;
  metadata: Record<string, any>;
}

export interface ConfidenceScore {
  level: ConfidenceLevel;
  average_similarity: number;
  risk_tag: RiskTag;
}

export interface AnswerResult {
  answer: string;
  confidence: ConfidenceScore;
  sources: RetrievedChunk[];
  refused: boolean;
  refusal_reason?: string;
  question_id?: string;
  processing_time_ms?: number;
  system_fingerprint?: string;
}

// ============================================================================
// Analytics Service Interfaces
// ============================================================================

export interface QuestionLog {
  id: string;
  course_id: string;
  question: string;
  answer: string;
  confidence_level: ConfidenceLevel;
  confidence_score: number;
  risk_tag: RiskTag;
  timestamp: string; // ISO 8601 date string
  processing_time_ms: number;
  refused?: boolean;
  refusal_reason?: string;
  sources?: string[]; // List of chunk IDs
}

export interface AnalyticsSummary {
  course_id: string;
  total_questions: number;
  average_confidence: number;
  risk_distribution: Record<string, number>; // Key is RiskTag value
  learning_gaps: string[]; // Topics with low confidence
  heatmap: Record<number, number>; // Page number -> Interaction count
  last_updated: string; // ISO 8601 date string
}

export interface CourseAnalytics {
  total_questions: number;
  confidence_breakdown: Record<ConfidenceLevel, number>;
  most_asked_topics: [string, number][];
  learning_gaps: LearningGap[];
  average_confidence: number;
  refusal_rate: number;
}

export interface LearningGap {
  topic: string;
  question_count: number;
  average_confidence: number;
  example_questions: string[];
  page_numbers: number[];
}

export interface CoverageHeatmap {
  sections: HeatmapSection[];
}

export interface HeatmapSection {
  page_range: [number, number];
  topic: string;
  query_count: number;
  intensity: number; // 0.0 to 1.0
}

export interface Contradiction {
  id?: string;
  chunk1_id: string;
  chunk2_id: string;
  chunk1_text: string;
  chunk2_text: string;
  page1: number;
  page2: number;
  similarity_score: number;
  contradiction_confidence: number;
  flagged_at: string; // ISO 8601 date string
  resolved?: boolean;
}

export interface AuditLogEntry {
  timestamp: string; // ISO 8601 date string
  question: string;
  answer: string;
  confidence: ConfidenceScore;
  sources: string[];
  grounding_validated: boolean;
  user_id: string;
  course_id: string;
}

export interface AuditLogFilters {
  confidence_level?: ConfidenceLevel;
  risk_tag?: RiskTag;
  date_range?: DateRange;
  course_id?: string;
}

export interface DateRange {
  start: string; // ISO 8601 date string
  end: string; // ISO 8601 date string
}

export interface CourseMetadata {
  subject_name: string;
  course_code?: string;
  institution_id: string;
  course_id?: string;
}

export interface CourseSettings {
  course_id: string;
  strict_mode: boolean;
  academic_integrity_mode: AnswerMode;
  updated_at: string; // ISO 8601 date string
}

// ============================================================================
// API Request/Response Types
// ============================================================================

export interface UploadPDFRequest {
  file: File;
  metadata: CourseMetadata;
}

export interface UploadPDFResponse {
  success: boolean;
  chunk_count: number;
  collection_id: string;
  errors?: string[];
}

export interface AskQuestionRequest {
  question: string;
  course_id: string;
  institution_id: string;
  user_id: string;
  mode?: AnswerMode;
}

export interface AskQuestionResponse extends AnswerResult {}

export interface GetAnalyticsRequest {
  course_id: string;
  date_range?: DateRange;
}

export interface GetAnalyticsResponse extends CourseAnalytics {}

export interface APIError {
  error: string;
  message: string;
  status_code: number;
  details?: Record<string, any>;
}

// ============================================================================
// UI Component Props Types
// ============================================================================

export interface ConfidenceBadgeProps {
  level: ConfidenceLevel;
  score: number;
}

export interface RiskTagProps {
  tag: RiskTag;
}

export interface AnswerCardProps {
  answer: AnswerResult;
  onViewSources: () => void;
}

export interface SourceViewerProps {
  sources: RetrievedChunk[];
  onClose: () => void;
}

export interface ExplainabilityPanelProps {
  sources: RetrievedChunk[];
  confidence: ConfidenceScore;
  confidenceBreakdown: {
    averageSimilarity: number;
    topScores: number[];
    threshold: number;
  };
}

export interface QuestionInputProps {
  onSubmit: (question: string) => Promise<void>;
  loading: boolean;
}

export interface PDFUploaderProps {
  onUpload: (file: File, metadata: CourseMetadata) => Promise<void>;
}

export interface AnalyticsDashboardProps {
  analytics: CourseAnalytics;
  dateRange: DateRange;
  onDateRangeChange: (range: DateRange) => void;
}

export interface LearningGapCardProps {
  gap: LearningGap;
  onViewDetails: () => void;
}

export interface CoverageHeatmapProps {
  heatmap: CoverageHeatmap;
  onSectionClick: (section: HeatmapSection) => void;
}

export interface ContradictionReviewerProps {
  contradictions: Contradiction[];
  onResolve: (contradictionId: string) => void;
}

export interface SettingsPanelProps {
  strictMode: boolean;
  academicIntegrityMode: AnswerMode;
  onStrictModeToggle: (enabled: boolean) => void;
  onModeChange: (mode: AnswerMode) => void;
}
