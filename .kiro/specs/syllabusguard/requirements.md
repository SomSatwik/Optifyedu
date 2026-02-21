# Requirements Document

## Introduction

SyllabusGuard is a hallucination-resistant academic AI system designed for colleges that provides syllabus-grounded question answering with confidence scoring, refusal-by-design, and explainability. The system prioritizes safety and grounding over answering everything, ensuring students receive accurate, source-backed information while providing faculty with analytics on learning gaps and content coverage.

## Glossary

- **System**: The SyllabusGuard application
- **Student_Interface**: The frontend dashboard where students ask questions
- **Faculty_Interface**: The analytics panel for instructors
- **Indexing_Service**: The backend service that processes and stores syllabus content
- **QA_Pipeline**: The question-answering pipeline that retrieves context and generates responses
- **Confidence_Engine**: The component that calculates confidence scores based on retrieval similarity
- **Vector_Store**: ChromaDB database storing document embeddings
- **LLM_Service**: Google Gemini API integration for embeddings and generation
- **Analytics_Service**: The component tracking questions, confidence metrics, and learning gaps
- **Chunk**: A segment of syllabus text (500-800 tokens with 100 token overlap)
- **Similarity_Score**: Cosine similarity between question embedding and chunk embedding
- **Confidence_Level**: Classification of answer reliability (High, Medium, Low)
- **Risk_Tag**: Label indicating grounding quality (SOURCE_BACKED, PARTIALLY_INFERRED, OUTSIDE_SYLLABUS)
- **Grounding**: The practice of constraining LLM responses to retrieved source material

## Requirements

### Requirement 1: Syllabus Upload and Processing

**User Story:** As a faculty member, I want to upload syllabus PDFs, so that students can ask questions grounded in course materials.

#### Acceptance Criteria

1. WHEN a faculty member uploads a PDF file, THE Indexing_Service SHALL extract text content from all pages
2. WHEN text is extracted, THE Indexing_Service SHALL split it into chunks of 500-800 tokens with 100 token overlap
3. WHEN chunks are created, THE Indexing_Service SHALL generate embeddings using the Gemini API
4. WHEN embeddings are generated, THE Indexing_Service SHALL store chunks in the Vector_Store with metadata including subject_name, topic, and page_number
5. WHEN the upload process completes, THE System SHALL return a success confirmation with the number of chunks indexed

### Requirement 2: Question Answering with Retrieval

**User Story:** As a student, I want to ask questions about my syllabus, so that I can get accurate answers grounded in course materials.

#### Acceptance Criteria

1. WHEN a student submits a question, THE QA_Pipeline SHALL generate an embedding for the question using the Gemini API
2. WHEN the question embedding is generated, THE QA_Pipeline SHALL retrieve the top 5 most similar chunks from the Vector_Store
3. WHEN chunks are retrieved, THE QA_Pipeline SHALL calculate the average similarity score across all retrieved chunks
4. WHEN the average similarity score is calculated, THE QA_Pipeline SHALL send only the retrieved chunks as context to the LLM_Service
5. WHEN the LLM_Service generates a response, THE System SHALL return the answer along with confidence level and risk tag

### Requirement 3: Confidence Scoring

**User Story:** As a student, I want to see confidence scores on answers, so that I know how reliable the information is.

#### Acceptance Criteria

1. WHEN the average similarity score is greater than or equal to 0.75, THE Confidence_Engine SHALL assign a confidence level of High
2. WHEN the average similarity score is between 0.5 and 0.75, THE Confidence_Engine SHALL assign a confidence level of Medium
3. WHEN the average similarity score is less than 0.5, THE Confidence_Engine SHALL assign a confidence level of Low
4. WHEN the confidence level is Low, THE System SHALL refuse to answer and explain that the question is outside syllabus scope
5. WHEN displaying an answer, THE Student_Interface SHALL show the confidence level with a visual badge

### Requirement 4: Risk Tagging

**User Story:** As a faculty member, I want answers tagged by risk level, so that I can monitor answer quality and grounding.

#### Acceptance Criteria

1. WHEN the confidence level is High, THE System SHALL tag the answer as SOURCE_BACKED
2. WHEN the confidence level is Medium, THE System SHALL tag the answer as PARTIALLY_INFERRED
3. WHEN the confidence level is Low, THE System SHALL tag the response as OUTSIDE_SYLLABUS
4. WHEN displaying an answer, THE Student_Interface SHALL show the risk tag alongside the confidence badge
5. WHEN tracking analytics, THE Analytics_Service SHALL record the risk tag for each question

### Requirement 5: Source Attribution and Explainability

**User Story:** As a student, I want to see which parts of the syllabus were used to answer my question, so that I can verify the information and learn more.

#### Acceptance Criteria

1. WHEN an answer is generated, THE System SHALL store references to all retrieved chunks used as context
2. WHEN a student views an answer, THE Student_Interface SHALL provide an option to view source chunks
3. WHEN the student requests source details, THE Student_Interface SHALL display the retrieved chunk text, page number, and similarity score for each chunk
4. WHEN displaying sources, THE Student_Interface SHALL highlight which chunks had the highest similarity scores
5. WHEN the explainability panel is shown, THE Student_Interface SHALL display the confidence calculation breakdown

### Requirement 6: Student Dashboard Interface

**User Story:** As a student, I want a clean interface to ask questions and view answers, so that I can easily access syllabus information.

#### Acceptance Criteria

1. WHEN a student accesses the dashboard, THE Student_Interface SHALL display a question input field prominently
2. WHEN an answer is returned, THE Student_Interface SHALL display the answer text, confidence badge, and risk tag in a card layout
3. WHEN displaying answer cards, THE Student_Interface SHALL use glass-style design with modern UI elements
4. WHEN an answer has sources, THE Student_Interface SHALL provide a button to view source chunks
5. WHEN the student views their history, THE Student_Interface SHALL show previous questions with their confidence levels

### Requirement 7: Faculty Analytics Dashboard

**User Story:** As a faculty member, I want analytics on student questions, so that I can identify learning gaps and improve course materials.

#### Acceptance Criteria

1. WHEN a faculty member accesses the analytics panel, THE Faculty_Interface SHALL display total question count
2. WHEN displaying analytics, THE Faculty_Interface SHALL show percentage breakdown of confidence levels (High, Medium, Low)
3. WHEN showing topic analytics, THE Faculty_Interface SHALL display the most frequently asked topics
4. WHEN identifying gaps, THE Faculty_Interface SHALL highlight topics with low confidence scores or high refusal rates
5. WHEN viewing analytics, THE Faculty_Interface SHALL provide filtering by date range and subject

### Requirement 8: Learning Gap Detection

**User Story:** As a faculty member, I want to identify topics students struggle with, so that I can provide additional support or clarify materials.

#### Acceptance Criteria

1. WHEN students ask questions, THE Analytics_Service SHALL track which topics are queried repeatedly
2. WHEN a topic receives multiple low-confidence questions, THE Analytics_Service SHALL flag it as a potential learning gap
3. WHEN the faculty views analytics, THE Faculty_Interface SHALL display flagged topics with gap indicators
4. WHEN a learning gap is detected, THE System SHALL provide the count of related questions and average confidence score
5. WHEN viewing gap details, THE Faculty_Interface SHALL show example questions that triggered the gap detection

### Requirement 9: Contradiction Detection

**User Story:** As a faculty member, I want to be alerted to contradictions in syllabus materials, so that I can resolve inconsistencies.

#### Acceptance Criteria

1. WHEN chunks are indexed, THE Indexing_Service SHALL compare embeddings to identify semantically similar but potentially contradictory content
2. WHEN potential contradictions are found, THE System SHALL flag the chunk pairs for review
3. WHEN the faculty views analytics, THE Faculty_Interface SHALL display flagged contradictions with the conflicting chunks
4. WHEN a contradiction is displayed, THE Faculty_Interface SHALL show both chunks side-by-side with their page numbers
5. WHEN answering questions, THE QA_Pipeline SHALL note if retrieved chunks contain flagged contradictions

### Requirement 10: Hallucination Audit Log

**User Story:** As a system administrator, I want to track grounding metrics, so that I can monitor system reliability and identify potential hallucinations.

#### Acceptance Criteria

1. WHEN an answer is generated, THE System SHALL log the question, answer, retrieved chunks, similarity scores, and confidence level
2. WHEN logging responses, THE System SHALL record whether the LLM response stayed within the provided context
3. WHEN the audit log is accessed, THE System SHALL provide filtering by confidence level, risk tag, and date range
4. WHEN reviewing logs, THE System SHALL highlight responses where the LLM may have added information beyond retrieved chunks
5. WHEN exporting logs, THE System SHALL provide CSV or JSON format with all grounding metrics

### Requirement 11: Strict Mode Toggle

**User Story:** As an institution administrator, I want to enable strict mode, so that the system refuses to answer any question below high confidence.

#### Acceptance Criteria

1. WHERE strict mode is enabled, WHEN the confidence level is not High, THE System SHALL refuse to answer
2. WHERE strict mode is enabled, WHEN refusing an answer, THE System SHALL provide guidance on how to rephrase the question
3. WHERE strict mode is disabled, WHEN the confidence level is Medium, THE System SHALL provide the answer with appropriate warnings
4. WHEN the mode is toggled, THE System SHALL apply the setting to all subsequent questions immediately
5. WHEN displaying settings, THE Faculty_Interface SHALL clearly indicate whether strict mode is active

### Requirement 12: Academic Integrity Mode

**User Story:** As a faculty member, I want to control whether students receive full answers or guided hints, so that I can support learning without enabling academic dishonesty.

#### Acceptance Criteria

1. WHERE academic integrity mode is set to "hints", WHEN answering a question, THE System SHALL provide guidance and relevant syllabus sections instead of direct answers
2. WHERE academic integrity mode is set to "full answers", WHEN answering a question, THE System SHALL provide complete responses
3. WHEN in hints mode, THE System SHALL include page numbers and topic references to guide student research
4. WHEN the mode is changed, THE Faculty_Interface SHALL require confirmation before applying the change
5. WHEN students view answers, THE Student_Interface SHALL indicate which mode is active

### Requirement 13: Coverage Heatmap

**User Story:** As a faculty member, I want to see which syllabus sections are most and least queried, so that I can understand student engagement patterns.

#### Acceptance Criteria

1. WHEN the faculty views the coverage heatmap, THE Faculty_Interface SHALL display a visual representation of syllabus sections by query frequency
2. WHEN displaying the heatmap, THE Faculty_Interface SHALL use color intensity to indicate query volume (darker = more queries)
3. WHEN a section has zero queries, THE Faculty_Interface SHALL highlight it as potentially unclear or overlooked
4. WHEN the faculty clicks a heatmap section, THE Faculty_Interface SHALL show questions asked about that section
5. WHEN generating the heatmap, THE System SHALL organize sections by page number or topic hierarchy

### Requirement 14: API Endpoints

**User Story:** As a developer, I want well-defined API endpoints, so that I can integrate the frontend with the backend services.

#### Acceptance Criteria

1. THE System SHALL provide a POST /upload endpoint that accepts PDF files and returns indexing status
2. THE System SHALL provide a POST /ask endpoint that accepts questions and returns answers with confidence and risk tags
3. THE System SHALL provide a GET /analytics endpoint that returns question statistics, confidence breakdowns, and learning gaps
4. WHEN API requests fail, THE System SHALL return appropriate HTTP status codes and error messages
5. WHEN API endpoints are called, THE System SHALL validate authentication tokens and enforce rate limiting

### Requirement 15: Configuration and Environment Management

**User Story:** As a system administrator, I want to configure the system via environment variables, so that I can deploy it securely across different environments.

#### Acceptance Criteria

1. THE System SHALL read the Gemini API key from the GEMINI_API_KEY environment variable
2. THE System SHALL support .env files for local development configuration
3. WHEN required environment variables are missing, THE System SHALL fail to start and provide clear error messages
4. THE System SHALL support configuration of chunk size, overlap, and retrieval count via environment variables
5. WHEN deploying, THE System SHALL provide a README with setup instructions and required environment variables

### Requirement 16: Multi-Tenant Architecture Readiness

**User Story:** As a product manager, I want the system designed for multi-tenancy, so that we can scale to multiple institutions.

#### Acceptance Criteria

1. WHEN storing data, THE System SHALL include tenant identifiers (institution_id, course_id) in all database records
2. WHEN retrieving chunks, THE QA_Pipeline SHALL filter by tenant identifier to ensure data isolation
3. WHEN a user authenticates, THE System SHALL associate their session with the appropriate tenant
4. WHEN querying analytics, THE Analytics_Service SHALL scope results to the authenticated user's tenant
5. WHEN designing the database schema, THE System SHALL support efficient querying across tenant boundaries for administrative purposes

### Requirement 17: Demonstration Scenarios

**User Story:** As a stakeholder, I want to see the system handle different question types, so that I can understand its safety-first behavior.

#### Acceptance Criteria

1. WHEN a syllabus-based question is asked, THE System SHALL return a high-confidence answer with SOURCE_BACKED tag
2. WHEN a vague or ambiguous question is asked, THE System SHALL return a medium-confidence answer with PARTIALLY_INFERRED tag and appropriate warnings
3. WHEN an unrelated question is asked, THE System SHALL refuse to answer and explain that the question is OUTSIDE_SYLLABUS
4. WHEN demonstrating the system, THE Student_Interface SHALL visibly display different behaviors based on confidence levels
5. WHEN running demos, THE System SHALL include an example test PDF with diverse content for testing scenarios
