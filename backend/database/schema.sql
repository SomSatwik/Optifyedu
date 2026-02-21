-- SyllabusGuard Database Schema

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Institutions table (multi-tenancy)
CREATE TABLE institutions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Courses table
CREATE TABLE courses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_id UUID REFERENCES institutions(id) ON DELETE CASCADE,
    subject_name VARCHAR(255) NOT NULL,
    course_code VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    collection_name VARCHAR(255) NOT NULL UNIQUE
);

-- Users table
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_id UUID REFERENCES institutions(id) ON DELETE CASCADE,
    email VARCHAR(255) UNIQUE NOT NULL,
    role VARCHAR(50) NOT NULL CHECK (role IN ('student', 'faculty', 'admin')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Questions log
CREATE TABLE questions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    course_id UUID REFERENCES courses(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    question_text TEXT NOT NULL,
    answer_text TEXT,
    confidence_level VARCHAR(20) CHECK (confidence_level IN ('high', 'medium', 'low')),
    average_similarity FLOAT,
    risk_tag VARCHAR(50) CHECK (risk_tag IN ('SOURCE_BACKED', 'PARTIALLY_INFERRED', 'OUTSIDE_SYLLABUS')),
    refused BOOLEAN DEFAULT FALSE,
    refusal_reason TEXT,
    grounding_validated BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Retrieved sources (for audit trail)
CREATE TABLE question_sources (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    question_id UUID REFERENCES questions(id) ON DELETE CASCADE,
    chunk_id VARCHAR(255) NOT NULL,
    chunk_text TEXT NOT NULL,
    page_number INT,
    similarity_score FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Contradictions
CREATE TABLE contradictions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    course_id UUID REFERENCES courses(id) ON DELETE CASCADE,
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
    course_id UUID PRIMARY KEY REFERENCES courses(id) ON DELETE CASCADE,
    strict_mode BOOLEAN DEFAULT FALSE,
    academic_integrity_mode VARCHAR(20) DEFAULT 'full' CHECK (academic_integrity_mode IN ('full', 'hints')),
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for performance
CREATE INDEX idx_questions_course_id ON questions(course_id);
CREATE INDEX idx_questions_created_at ON questions(created_at);
CREATE INDEX idx_questions_confidence ON questions(confidence_level);
CREATE INDEX idx_question_sources_question_id ON question_sources(question_id);
CREATE INDEX idx_contradictions_course_id ON contradictions(course_id);
CREATE INDEX idx_users_institution_id ON users(institution_id);
CREATE INDEX idx_courses_institution_id ON courses(institution_id);
