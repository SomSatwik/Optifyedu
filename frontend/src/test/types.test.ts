/**
 * Tests for TypeScript type definitions
 * 
 * These tests verify that the TypeScript interfaces are properly defined
 * and can be used correctly.
 */
import { describe, it, expect } from 'vitest';
import {
  ConfidenceLevel,
  RiskTag,
  AnswerMode,
  type PageText,
  type Chunk,
  type ChunkWithEmbedding,
  type IndexingResult,
  type RetrievedChunk,
  type ConfidenceScore,
  type AnswerResult,
  type QuestionLog,
  type AnalyticsSummary,
  type CourseAnalytics,
  type LearningGap,
  type CoverageHeatmap,
  type HeatmapSection,
  type Contradiction,
  type AuditLogEntry,
  type CourseMetadata,
  type CourseSettings,
  type UploadPDFResponse,
  type AskQuestionRequest,
  type APIError,
} from '../types/index';

describe('TypeScript Type Definitions', () => {
  describe('Enums', () => {
    it('should define ConfidenceLevel enum correctly', () => {
      expect(ConfidenceLevel.HIGH).toBe('high');
      expect(ConfidenceLevel.MEDIUM).toBe('medium');
      expect(ConfidenceLevel.LOW).toBe('low');
    });

    it('should define RiskTag enum correctly', () => {
      expect(RiskTag.SOURCE_BACKED).toBe('SOURCE_BACKED');
      expect(RiskTag.PARTIALLY_INFERRED).toBe('PARTIALLY_INFERRED');
      expect(RiskTag.OUTSIDE_SYLLABUS).toBe('OUTSIDE_SYLLABUS');
    });

    it('should define AnswerMode enum correctly', () => {
      expect(AnswerMode.FULL).toBe('full');
      expect(AnswerMode.HINTS).toBe('hints');
    });
  });

  describe('Indexing Service Interfaces', () => {
    it('should create valid PageText object', () => {
      const pageText: PageText = {
        page_number: 1,
        text: 'Sample text from page 1',
      };
      expect(pageText.page_number).toBe(1);
      expect(pageText.text).toBe('Sample text from page 1');
    });

    it('should create valid Chunk object', () => {
      const chunk: Chunk = {
        text: 'Sample chunk text',
        page_number: 1,
        chunk_index: 0,
        subject_name: 'Computer Science 101',
        course_id: 'cs101',
        institution_id: 'inst123',
        topic: 'Introduction',
      };
      expect(chunk.text).toBe('Sample chunk text');
      expect(chunk.page_number).toBe(1);
    });

    it('should create valid ChunkWithEmbedding object', () => {
      const chunkWithEmbedding: ChunkWithEmbedding = {
        text: 'Sample chunk text',
        page_number: 1,
        chunk_index: 0,
        subject_name: 'Computer Science 101',
        course_id: 'cs101',
        institution_id: 'inst123',
        embedding: [0.1, 0.2, 0.3],
      };
      expect(chunkWithEmbedding.embedding).toHaveLength(3);
    });

    it('should create valid IndexingResult object', () => {
      const result: IndexingResult = {
        success: true,
        chunk_count: 10,
        collection_id: 'coll123',
        errors: [],
      };
      expect(result.success).toBe(true);
      expect(result.chunk_count).toBe(10);
    });
  });

  describe('QA Pipeline Interfaces', () => {
    it('should create valid RetrievedChunk object', () => {
      const chunk: RetrievedChunk = {
        text: 'Retrieved chunk text',
        page_number: 2,
        similarity_score: 0.85,
        chunk_id: 'chunk123',
        metadata: { topic: 'Data Structures' },
      };
      expect(chunk.similarity_score).toBe(0.85);
      expect(chunk.metadata.topic).toBe('Data Structures');
    });

    it('should create valid ConfidenceScore object', () => {
      const confidence: ConfidenceScore = {
        level: ConfidenceLevel.HIGH,
        average_similarity: 0.85,
        risk_tag: RiskTag.SOURCE_BACKED,
      };
      expect(confidence.level).toBe(ConfidenceLevel.HIGH);
      expect(confidence.risk_tag).toBe(RiskTag.SOURCE_BACKED);
    });

    it('should create valid AnswerResult object', () => {
      const answer: AnswerResult = {
        answer: 'This is the answer',
        confidence: {
          level: ConfidenceLevel.HIGH,
          average_similarity: 0.85,
          risk_tag: RiskTag.SOURCE_BACKED,
        },
        sources: [],
        refused: false,
        question_id: 'q123',
      };
      expect(answer.answer).toBe('This is the answer');
      expect(answer.refused).toBe(false);
    });

    it('should create valid refused AnswerResult object', () => {
      const answer: AnswerResult = {
        answer: '',
        confidence: {
          level: ConfidenceLevel.LOW,
          average_similarity: 0.3,
          risk_tag: RiskTag.OUTSIDE_SYLLABUS,
        },
        sources: [],
        refused: true,
        refusal_reason: 'Question is outside syllabus scope',
      };
      expect(answer.refused).toBe(true);
      expect(answer.refusal_reason).toBeDefined();
    });
  });

  describe('Analytics Service Interfaces', () => {
    it('should create valid QuestionLog object', () => {
      const log: QuestionLog = {
        id: 'log123',
        course_id: 'cs101',
        question: 'What is a linked list?',
        answer: 'A linked list is...',
        confidence_level: ConfidenceLevel.HIGH,
        confidence_score: 0.85,
        risk_tag: RiskTag.SOURCE_BACKED,
        timestamp: '2024-01-01T00:00:00Z',
        processing_time_ms: 150,
        refused: false,
      };
      expect(log.confidence_level).toBe(ConfidenceLevel.HIGH);
      expect(log.processing_time_ms).toBe(150);
    });

    it('should create valid CourseAnalytics object', () => {
      const analytics: CourseAnalytics = {
        total_questions: 100,
        confidence_breakdown: {
          [ConfidenceLevel.HIGH]: 60,
          [ConfidenceLevel.MEDIUM]: 30,
          [ConfidenceLevel.LOW]: 10,
        },
        most_asked_topics: [['Data Structures', 25], ['Algorithms', 20]],
        learning_gaps: [],
        average_confidence: 0.75,
        refusal_rate: 0.1,
      };
      expect(analytics.total_questions).toBe(100);
      expect(analytics.average_confidence).toBe(0.75);
    });

    it('should create valid LearningGap object', () => {
      const gap: LearningGap = {
        topic: 'Recursion',
        question_count: 5,
        average_confidence: 0.45,
        example_questions: ['What is recursion?', 'How does recursion work?'],
        page_numbers: [15, 16, 17],
      };
      expect(gap.topic).toBe('Recursion');
      expect(gap.question_count).toBe(5);
    });
  });

  describe('API Request/Response Types', () => {
    it('should create valid UploadPDFResponse object', () => {
      const response: UploadPDFResponse = {
        success: true,
        chunk_count: 25,
        collection_id: 'coll123',
        errors: [],
      };
      expect(response.success).toBe(true);
      expect(response.chunk_count).toBe(25);
    });

    it('should create valid AskQuestionRequest object', () => {
      const request: AskQuestionRequest = {
        question: 'What is a binary tree?',
        course_id: 'cs101',
        institution_id: 'inst123',
        user_id: 'user123',
        mode: AnswerMode.FULL,
      };
      expect(request.question).toBe('What is a binary tree?');
      expect(request.mode).toBe(AnswerMode.FULL);
    });

    it('should create valid APIError object', () => {
      const error: APIError = {
        error: 'ValidationError',
        message: 'Invalid request parameters',
        status_code: 400,
        details: { field: 'question', issue: 'cannot be empty' },
      };
      expect(error.status_code).toBe(400);
      expect(error.details?.field).toBe('question');
    });
  });

  describe('Additional Interfaces', () => {
    it('should create valid Contradiction object', () => {
      const contradiction: Contradiction = {
        chunk1_id: 'chunk1',
        chunk2_id: 'chunk2',
        chunk1_text: 'Text from chunk 1',
        chunk2_text: 'Text from chunk 2',
        page1: 5,
        page2: 10,
        similarity_score: 0.9,
        contradiction_confidence: 0.8,
        flagged_at: '2024-01-01T00:00:00Z',
        resolved: false,
      };
      expect(contradiction.similarity_score).toBe(0.9);
      expect(contradiction.resolved).toBe(false);
    });

    it('should create valid CourseSettings object', () => {
      const settings: CourseSettings = {
        course_id: 'cs101',
        strict_mode: true,
        academic_integrity_mode: AnswerMode.HINTS,
        updated_at: '2024-01-01T00:00:00Z',
      };
      expect(settings.strict_mode).toBe(true);
      expect(settings.academic_integrity_mode).toBe(AnswerMode.HINTS);
    });

    it('should create valid HeatmapSection object', () => {
      const section: HeatmapSection = {
        page_range: [1, 5],
        topic: 'Introduction',
        query_count: 15,
        intensity: 0.75,
      };
      expect(section.page_range).toEqual([1, 5]);
      expect(section.intensity).toBe(0.75);
    });
  });
});
