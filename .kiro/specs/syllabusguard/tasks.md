# Implementation Plan: SyllabusGuard

## Overview

This implementation plan breaks down the SyllabusGuard system into incremental, testable steps. The approach follows a bottom-up strategy: build core services first, then APIs, then frontend, ensuring each component is tested before integration. The backend uses Python with FastAPI, and the frontend uses Next.js with TypeScript.

## Tasks

- [x] 1. Project Setup and Infrastructure
  - Create project directory structure (backend/, frontend/, docs/)
  - Set up Python virtual environment and install dependencies (FastAPI, ChromaDB, PyPDF2, tiktoken, google-generativeai, hypothesis, pytest)
  - Set up Next.js project with TypeScript and Tailwind CSS
  - Create .env.example files with required environment variables
  - Set up PostgreSQL database (local or Docker)
  - Create database schema from design document
  - Write README with setup instructions
  - _Requirements: 15.1, 15.2, 15.5_

- [x] 2. Implement Core Data Models
  - [x] 2.1 Create Python data models for backend
    - Implement dataclasses: PageText, Chunk, ChunkWithEmbedding, IndexingResult, RetrievedChunk, ConfidenceScore, AnswerResult
    - Implement enums: ConfidenceLevel, RiskTag, AnswerMode
    - Add validation methods to data models
    - _Requirements: 1.1, 1.2, 2.1, 2.2, 3.1_
  
  - [x]* 2.2 Write property test for data model validation
    - **Property 5: Metadata Completeness for Stored Chunks**
    - **Validates: Requirements 1.4**
  
  - [x] 2.3 Create TypeScript interfaces for frontend
    - Define interfaces matching backend data models
    - Create type definitions for API responses
    - _Requirements: 2.5, 3.5, 4.4_

- [x] 3. Implement Indexing Service
  - [x] 3.1 Implement PDF text extraction
    - Use PyPDF2 or pdfplumber to extract text from PDFs
    - Handle multi-page PDFs and extract page numbers
    - Implement error handling for corrupted PDFs
    - _Requirements: 1.1_
  
  - [x]* 3.2 Write property test for PDF extraction
    - **Property 1: PDF Text Extraction Completeness**
    - **Validates: Requirements 1.1**
  
  - [x] 3.3 Implement text chunking with token-based splitting
    - Use tiktoken for token counting
    - Implement chunking with 500-800 token size and 100 token overlap
    - Preserve page number metadata for each chunk
    - _Requirements: 1.2_
  
  - [x]* 3.4 Write property tests for chunking
    - **Property 2: Chunk Size Boundaries**
    - **Property 3: Chunk Overlap Consistency**
    - **Property 37: Chunking Preserves Content**
    - **Validates: Requirements 1.2**
  
  - [x] 3.5 Implement Gemini embedding generation
    - Integrate Google Gemini API for embeddings
    - Implement batch embedding requests (max 100 per batch)
    - Add retry logic with exponential backoff
    - _Requirements: 1.3_
  
  - [x]* 3.6 Write property test for embedding generation
    - **Property 4: Embedding Generation Completeness**
    - **Validates: Requirements 1.3**
  
  - [x] 3.7 Implement ChromaDB storage
    - Create ChromaDB collections scoped by course_id
    - Store chunks with embeddings and metadata
    - Implement tenant isolation filters
    - _Requirements: 1.4, 16.1_
  
  - [x]* 3.8 Write property test for metadata storage
    - **Property 5: Metadata Completeness for Stored Chunks**
    - **Validates: Requirements 1.4**
  
  - [x] 3.9 Implement complete process_pdf method
    - Wire together extraction, chunking, embedding, and storage
    - Return IndexingResult with success status and chunk count
    - _Requirements: 1.5_
  
  - [x]* 3.10 Write property test for upload response
    - **Property 6: Upload Response Structure**
    - **Validates: Requirements 1.5**

- [x] 4. Checkpoint - Ensure indexing service tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 5. Implement Confidence Engine
  - [x] 5.1 Implement confidence calculation logic
    - Calculate average similarity from retrieved chunks
    - Implement confidence level classification (HIGH ≥0.75, MEDIUM 0.5-0.75, LOW <0.5)
    - Map confidence levels to risk tags
    - _Requirements: 3.1, 3.2, 3.3, 4.1, 4.2, 4.3_
  
  - [x]* 5.2 Write property tests for confidence engine
    - **Property 12: Confidence Level Classification Correctness**
    - **Property 14: Risk Tag Mapping Correctness**
    - **Validates: Requirements 3.1, 3.2, 3.3, 4.1, 4.2, 4.3**
  
  - [x] 5.3 Implement refusal logic
    - Implement should_refuse method for low confidence
    - Implement strict mode refusal for non-HIGH confidence
    - Implement normal mode medium confidence handling (provide answer with warnings)
    - Generate appropriate refusal messages
    - _Requirements: 3.4, 11.1, 11.2, 11.3_
  
  - [x]* 5.4 Write property tests for refusal logic
    - **Property 13: Low Confidence Refusal**
    - **Property 26: Strict Mode Refusal Behavior**
    - **Property 27: Strict Mode Guidance Inclusion**
    - **Property 28: Normal Mode Medium Confidence Handling**
    - **Validates: Requirements 3.4, 11.1, 11.2, 11.3**

- [x] 6. Implement QA Pipeline
  - [x] 6.1 Implement question embedding
    - Use Gemini API to generate question embeddings
    - Handle empty questions with validation
    - _Requirements: 2.1_
  
  - [x]* 6.2 Write property test for question embedding
    - **Property 7: Question Embedding Generation**
    - **Validates: Requirements 2.1**
  
  - [x] 6.3 Implement chunk retrieval from ChromaDB
    - Query ChromaDB with question embedding
    - Retrieve top 5 most similar chunks
    - Apply tenant filtering (course_id, institution_id)
    - Calculate average similarity score
    - _Requirements: 2.2, 2.3, 16.2_
  
  - [x]* 6.4 Write property tests for retrieval
    - **Property 8: Retrieval Count Constraint**
    - **Property 9: Average Similarity Calculation Correctness**
    - **Property 38: Retrieval Tenant Filtering**
    - **Validates: Requirements 2.2, 2.3, 16.2**
  
  - [x] 6.5 Implement answer generation with Gemini
    - Create prompt template for strict grounding
    - Send only retrieved chunks as context
    - Implement different prompts for full vs hints mode
    - _Requirements: 2.4, 12.1, 12.2, 12.3_
  
  - [x]* 6.6 Write property tests for context grounding
    - **Property 10: Context Grounding Constraint**
    - **Property 29: Academic Integrity Mode Behavior**
    - **Validates: Requirements 2.4, 12.1, 12.2, 12.3**
  
  - [x] 6.7 Implement complete answer_question method
    - Wire together embedding, retrieval, confidence calculation, and generation
    - Return AnswerResult with all required fields
    - Handle refusals based on confidence
    - _Requirements: 2.5_
  
  - [x]* 6.8 Write property test for response structure
    - **Property 11: Response Structure Completeness**
    - **Validates: Requirements 2.5**

- [x] 7. Checkpoint - Ensure QA pipeline tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 8. Implement Analytics Service
  - [x] 8.1 Implement question logging to PostgreSQL
    - Create database insert for questions table
    - Store question, answer, confidence, risk tag, and sources
    - Include grounding validation flag
    - Store all retrieved chunk references
    - _Requirements: 5.1, 10.1, 10.2_
  
  - [-]* 8.2 Write property tests for audit logging
    - **Property 15: Source Reference Storage**
    - **Property 23: Audit Log Completeness**
    - **Property 24: Grounding Validation Recording**
    - **Validates: Requirements 5.1, 10.1, 10.2**
  
  - [x] 8.3 Implement analytics aggregation
    - Query questions table for total count
    - Calculate confidence level breakdown percentages
    - Identify most frequently asked topics
    - Order topics by question count (descending)
    - _Requirements: 7.1, 7.2, 7.3_
  
  - [ ]* 8.4 Write property tests for analytics
    - **Property 18: Analytics Confidence Breakdown Totals**
    - **Property 19: Topic Frequency Ordering**
    - **Validates: Requirements 7.2, 7.3**
  
  - [x] 8.5 Implement learning gap detection
    - Identify topics with 3+ questions and avg confidence <0.6
    - Collect example questions for each gap
    - Calculate gap statistics
    - _Requirements: 8.1, 8.2, 8.4, 8.5_
  
  - [ ]* 8.6 Write property tests for learning gap detection
    - **Property 20: Learning Gap Detection Threshold**
    - **Property 21: Learning Gap Detail Completeness**
    - **Validates: Requirements 8.2, 8.4, 8.5**
  
  - [x] 8.7 Implement coverage heatmap generation
    - Group chunks by page ranges
    - Count queries per page range
    - Calculate intensity values (normalized query counts)
    - _Requirements: 13.1, 13.2, 13.3, 13.5_
  
  - [ ]* 8.8 Write property tests for heatmap
    - **Property 30: Heatmap Color Intensity Monotonicity**
    - **Property 31: Zero-Query Section Highlighting**
    - **Validates: Requirements 13.2, 13.3**
  
  - [x] 8.9 Implement audit log filtering and export
    - Add filtering by confidence, risk tag, date range
    - Implement CSV and JSON export
    - _Requirements: 10.3, 10.5_
  
  - [ ]* 8.10 Write property test for audit log export
    - **Property 25: Audit Log Export Format Validity**
    - **Validates: Requirements 10.5**

- [ ] 9. Implement Contradiction Detector
  - [ ] 9.1 Implement contradiction detection algorithm
    - Compare chunks with high semantic similarity (>0.85)
    - Use Gemini to analyze if similar chunks contradict
    - Store flagged contradictions in PostgreSQL
    - _Requirements: 9.1, 9.2_
  
  - [ ]* 9.2 Write property test for contradiction symmetry
    - **Property 22: Contradiction Pair Symmetry**
    - **Validates: Requirements 9.2**
  
  - [ ] 9.3 Integrate contradiction detection into indexing
    - Run contradiction detection after chunks are indexed
    - Flag contradictions for faculty review
    - _Requirements: 9.1_

- [ ] 10. Implement FastAPI Backend
  - [ ] 10.1 Create FastAPI application structure
    - Set up FastAPI app with CORS middleware
    - Implement environment variable loading
    - Add startup validation for required env vars
    - _Requirements: 15.1, 15.3_
  
  - [ ]* 10.2 Write property test for environment validation
    - **Property 34: Environment Variable Configuration**
    - **Validates: Requirements 15.1, 15.3**
  
  - [ ] 10.3 Implement POST /upload endpoint
    - Accept PDF file upload with course metadata
    - Call IndexingService.process_pdf
    - Return indexing result
    - Handle errors (invalid PDF, API failures)
    - _Requirements: 14.1_
  
  - [ ]* 10.4 Write unit tests for /upload endpoint
    - Test successful upload
    - Test error cases (corrupted PDF, missing metadata)
    - Test error response format (HTTP status codes and messages)
    - _Requirements: 14.1, 14.4_
  
  - [ ] 10.5 Implement POST /ask endpoint
    - Accept question and course context
    - Call QAPipeline.answer_question
    - Return answer with confidence and sources
    - Handle errors (empty question, no chunks)
    - _Requirements: 14.2_
  
  - [ ]* 10.6 Write unit tests for /ask endpoint
    - Test successful question answering
    - Test refusal scenarios
    - Test error cases and error response format
    - _Requirements: 14.2, 14.4_
  
  - [ ] 10.7 Implement GET /analytics endpoint
    - Accept course_id and optional date range
    - Call AnalyticsService.get_analytics
    - Return analytics data
    - _Requirements: 14.3_
  
  - [ ]* 10.8 Write unit tests for /analytics endpoint
    - Test analytics retrieval
    - Test filtering by date range
    - _Requirements: 14.3_
  
  - [ ] 10.9 Implement authentication middleware
    - Add JWT token validation
    - Extract user and tenant context from token
    - Enforce tenant isolation
    - _Requirements: 14.5, 16.3_
  
  - [ ]* 10.10 Write property tests for tenant isolation
    - **Property 35: Tenant Data Isolation**
    - **Property 36: Session Tenant Association**
    - **Validates: Requirements 16.1, 16.2, 16.3, 16.4**
  
  - [ ] 10.11 Implement rate limiting middleware
    - Add rate limiting per user/IP
    - Return 429 status when limit exceeded
    - _Requirements: 14.5_
  
  - [ ]* 10.12 Write property tests for API responses
    - **Property 32: API Endpoint Response Structure**
    - **Property 33: API Error Response Format**
    - **Validates: Requirements 14.1, 14.2, 14.3, 14.4**

- [ ] 11. Checkpoint - Ensure backend API tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 12. Implement Frontend Core Components
  - [ ] 12.1 Create Next.js app structure
    - Set up app router with student and faculty routes
    - Configure Tailwind CSS with glass-morphism utilities and animations
    - Set up API client with axios for backend communication
    - Create shared layout components (navigation, sidebar)
    - Add loading states and error boundaries
    - _Requirements: 6.1, 7.1_
  
  - [ ] 12.2 Implement ConfidenceBadge component
    - Display confidence level with animated color coding (green/yellow/red)
    - Show confidence score percentage with progress ring animation
    - Add tooltip with detailed confidence explanation
    - Include pulse animation for low confidence warnings
    - Ensure badge is visible in all answer displays
    - _Requirements: 3.5_
  
  - [ ]* 12.3 Write unit tests for ConfidenceBadge
    - Test rendering with different confidence levels
    - Test color coding and animations
    - Test tooltip interactions
    - **Property 39: Confidence Badge Display**
    - **Validates: Requirements 3.5**
  
  - [ ] 12.4 Implement RiskTag component
    - Display risk tag with appropriate styling and icons
    - Add hover effects with detailed risk explanations
    - Include animated badge transitions
    - Show tag icon with smooth fade-in
    - Ensure tag is displayed alongside confidence badge
    - _Requirements: 4.4_
  
  - [ ]* 12.5 Write unit tests for RiskTag
    - Test rendering with different risk tags
    - Test hover interactions
    - **Property 40: Risk Tag Display**
    - **Validates: Requirements 4.4**
  
  - [ ] 12.6 Implement AnswerCard component
    - Display answer text with markdown rendering support
    - Include animated confidence badge and risk tag
    - Add "View Sources" button with icon and hover effects
    - Use glass-morphism styling with backdrop blur
    - Add expand/collapse animation for long answers
    - Include copy-to-clipboard functionality
    - Show timestamp and question context
    - _Requirements: 6.2, 6.4_
  
  - [ ]* 12.7 Write unit test for AnswerCard
    - Test all elements are rendered
    - Test sources button appears when sources exist
    - Test expand/collapse functionality
    - Test copy functionality
    - _Requirements: 6.2, 6.4_
  
  - [ ] 12.8 Implement SourceViewer component (Modal/Drawer)
    - Display retrieved chunks in expandable cards
    - Show page numbers and similarity scores with visual bars
    - Highlight highest similarity chunks with glow effect
    - Order sources by similarity score (descending)
    - Add search/filter functionality within sources
    - Include "Jump to Page" links
    - Show explainability panel with confidence breakdown chart
    - Add smooth slide-in animation
    - _Requirements: 5.2, 5.3, 5.4, 5.5_
  
  - [ ]* 12.9 Write unit tests for SourceViewer
    - Test source display completeness (text, page number, similarity score)
    - Test similarity score ordering (descending)
    - Test search/filter functionality
    - **Property 16: Source Display Completeness**
    - **Property 17: Source Ordering by Similarity**
    - **Validates: Requirements 5.3, 5.4**
  
  - [ ] 12.10 Implement LoadingSpinner and Skeleton components
    - Create animated loading spinner with SyllabusGuard branding
    - Implement skeleton loaders for cards and lists
    - Add shimmer effects for loading states
    - _Requirements: 6.1, 6.2_

- [ ] 13. Implement Student Interface
  - [ ] 13.1 Create student dashboard page (/student/dashboard)
    - Implement QuestionInput component with auto-resize textarea
    - Add character counter and submit button with loading state
    - Display answer cards with smooth fade-in animations
    - Show typing indicator while AI is generating response
    - Add "Ask Another Question" quick action button
    - Implement real-time confidence badge updates
    - Add empty state with helpful prompts and example questions
    - Include keyboard shortcuts (Ctrl+Enter to submit)
    - _Requirements: 6.1, 6.2_
  
  - [ ]* 13.2 Write integration test for student dashboard
    - Test question submission flow
    - Test answer display with animations
    - Test keyboard shortcuts
    - _Requirements: 6.1, 6.2_
  
  - [ ] 13.3 Create question history page (/student/history)
    - Display previous questions in timeline view with confidence levels
    - Implement real-time search with debouncing
    - Add filters: confidence level, date range, risk tag
    - Include sort options (newest, oldest, highest confidence)
    - Add "Re-ask" button for each question
    - Implement infinite scroll or pagination
    - Show statistics: total questions, average confidence
    - Add export history as PDF/CSV functionality
    - Include visual confidence trend chart
    - _Requirements: 6.5_
  
  - [ ]* 13.4 Write unit test for history page
    - Test history display
    - Test filtering and search
    - Test re-ask functionality
    - _Requirements: 6.5_
  
  - [ ] 13.5 Create student profile/settings page (/student/settings)
    - Display current academic integrity mode indicator
    - Show personal question statistics
    - Add notification preferences
    - Include theme toggle (light/dark mode)
    - _Requirements: 12.5_

- [ ] 14. Implement Faculty Interface
  - [ ] 14.1 Create PDF upload page (/faculty/upload)
    - Implement drag-and-drop file upload with visual feedback
    - Show upload progress bar with percentage and estimated time
    - Display indexing results with animated success/error states
    - Add file preview before upload
    - Include batch upload support for multiple PDFs
    - Show real-time indexing status (extracting, chunking, embedding)
    - Add upload history with status indicators
    - Include file validation (size, type, page count)
    - _Requirements: 1.1, 1.5_
  
  - [ ]* 14.2 Write integration test for PDF upload
    - Test upload flow with animations
    - Test error handling and validation
    - Test batch upload
    - _Requirements: 1.1_
  
  - [ ] 14.3 Create analytics dashboard page (/faculty/analytics)
    - Display total questions with animated counter
    - Show confidence breakdown with interactive pie/donut chart
    - Display top topics with horizontal bar chart
    - Show learning gaps with alert indicators and severity levels
    - Implement date range picker with presets (today, week, month, all time)
    - Add real-time updates with WebSocket or polling
    - Include export analytics as PDF report
    - Show trend lines for question volume over time
    - Add comparison view (current vs previous period)
    - Include interactive tooltips on all charts
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5_
  
  - [ ]* 14.4 Write unit test for analytics dashboard
    - Test data display and charts
    - Test filtering and date range selection
    - Test export functionality
    - _Requirements: 7.2, 7.3_
  
  - [ ] 14.5 Create coverage heatmap page (/faculty/heatmap)
    - Render interactive heatmap with color intensity gradient
    - Implement section click to view questions in modal
    - Highlight zero-query sections with distinct styling
    - Add zoom and pan functionality for large syllabi
    - Include legend with color scale explanation
    - Show page thumbnails on hover
    - Add "Most/Least Covered" quick filters
    - Include download heatmap as image
    - _Requirements: 13.1, 13.2, 13.3, 13.4, 13.5_
  
  - [ ]* 14.6 Write unit test for heatmap
    - Test heatmap rendering
    - Test interactivity and click handlers
    - Test zoom/pan functionality
    - _Requirements: 13.1, 13.4_
  
  - [ ] 14.7 Create learning gaps page (/faculty/gaps)
    - Display learning gaps in card grid with severity indicators
    - Show gap details: topic, question count, avg confidence, examples
    - Add "Mark as Addressed" functionality
    - Include suggested actions for each gap
    - Show gap trends over time
    - Add filter by severity and topic
    - _Requirements: 8.1, 8.2, 8.4, 8.5_
  
  - [ ] 14.8 Create contradiction review page (/faculty/contradictions)
    - Display flagged contradictions in side-by-side comparison view
    - Show page numbers and chunk text with diff highlighting
    - Implement resolve functionality with confirmation
    - Add "False Positive" marking option
    - Include severity rating for each contradiction
    - Show resolution history
    - _Requirements: 9.3, 9.4_
  
  - [ ] 14.9 Create settings panel (/faculty/settings)
    - Implement strict mode toggle with animated switch and confirmation modal
    - Implement academic integrity mode selector with radio buttons
    - Show current mode status with visual indicators
    - Add impact preview (e.g., "X% of questions would be refused in strict mode")
    - Include notification settings for contradictions and learning gaps
    - Add course metadata editor
    - Show system health status
    - _Requirements: 11.4, 11.5, 12.4, 12.5_
  
  - [ ]* 14.10 Write unit test for settings panel
    - Test mode toggles and confirmations
    - Test impact preview calculations
    - _Requirements: 11.5, 12.4_
  
  - [ ] 14.11 Create faculty dashboard overview (/faculty/dashboard)
    - Show quick stats: total questions today, active students, avg confidence
    - Display recent activity feed
    - Show alerts for new contradictions and learning gaps
    - Include quick actions (upload PDF, view analytics)
    - Add course selector dropdown
    - _Requirements: 7.1, 8.3_

- [ ] 15. Checkpoint - Ensure frontend tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 16. Implement Shared UI Components and Animations
  - [ ] 16.1 Create Toast/Notification system
    - Implement toast notifications for success, error, warning, info
    - Add slide-in/slide-out animations
    - Support stacking multiple toasts
    - Include auto-dismiss with progress bar
    - _Requirements: 6.1, 7.1_
  
  - [ ] 16.2 Create Modal/Dialog system
    - Implement reusable modal component with backdrop
    - Add fade-in/scale animations
    - Support different sizes (small, medium, large, full)
    - Include close on escape and outside click
    - _Requirements: 5.2, 11.5_
  
  - [ ] 16.3 Implement Chart components
    - Create reusable chart components (pie, bar, line, donut)
    - Add interactive tooltips and legends
    - Include smooth animations on data changes
    - Support responsive sizing
    - _Requirements: 7.2, 7.3, 13.2_
  
  - [ ] 16.4 Create Navigation components
    - Implement responsive sidebar with collapse/expand
    - Add breadcrumb navigation
    - Create tab navigation with active state indicators
    - Include smooth transitions
    - _Requirements: 6.1, 7.1_
  
  - [ ] 16.5 Implement Form components
    - Create styled input, textarea, select components
    - Add validation states with error messages
    - Include floating labels
    - Add focus animations
    - _Requirements: 6.1, 11.5_
  
  - [ ] 16.6 Create Button variants
    - Implement primary, secondary, danger, ghost button styles
    - Add loading states with spinners
    - Include hover and active animations
    - Support icon buttons
    - _Requirements: 6.1, 7.1_
  
  - [ ]* 16.7 Write unit tests for shared components
    - Test all component variants
    - Test animations and interactions
    - Test accessibility features

- [ ] 17. Integration and End-to-End Testing
  - [ ] 17.1 Create example test PDF
    - Create a sample syllabus PDF with diverse content
    - Include topics for testing different confidence levels
    - _Requirements: 17.5_
  
  - [ ] 17.2 Implement demo scenarios
    - Test scenario 1: Syllabus-based question → HIGH confidence
    - Test scenario 2: Vague question → MEDIUM confidence
    - Test scenario 3: Unrelated question → Refusal
    - _Requirements: 17.1, 17.2, 17.3_
  
  - [ ]* 17.3 Write integration tests for demo scenarios
    - Test complete flow from upload to answer
    - Verify confidence levels and risk tags
    - _Requirements: 17.1, 17.2, 17.3_
  
  - [ ]* 17.4 Test multi-tenant isolation
    - Create multiple test institutions and courses
    - Verify data isolation between tenants
    - Test cross-tenant access prevention
    - _Requirements: 16.1, 16.2, 16.3, 16.4_
  
  - [ ]* 17.5 Write E2E tests with Playwright
    - Test complete student workflow (ask question, view sources, check history)
    - Test complete faculty workflow (upload PDF, view analytics, adjust settings)
    - Test responsive design on different screen sizes
    - Test accessibility with screen readers
    - _Requirements: 6.1, 7.1_

- [ ] 18. Documentation and Deployment Preparation
  - [ ] 17.1 Write comprehensive README
    - Include setup instructions for backend and frontend
    - Document all required environment variables
    - Provide example .env files
    - Include demo scenario instructions
    - _Requirements: 15.5_
  
  - [ ] 17.2 Create Docker configuration
    - Write Dockerfile for backend
    - Write Dockerfile for frontend
    - Create docker-compose.yml for full stack
    - Include PostgreSQL and ChromaDB services
    - _Requirements: 15.5_
  
  - [ ] 18.3 Write API documentation
    - Document all endpoints with request/response examples
    - Include authentication requirements
    - Document error codes and messages
    - Add Postman collection or OpenAPI spec
    - _Requirements: 14.1, 14.2, 14.3_
  
  - [ ] 18.4 Create deployment guide
    - Document production deployment steps
    - Include security best practices
    - Document scaling considerations
    - Add monitoring and logging setup
    - _Requirements: 15.5_
  
  - [ ] 18.5 Create user guides
    - Write student user guide with screenshots
    - Write faculty user guide with feature walkthroughs
    - Create video tutorials for key workflows
    - _Requirements: 6.1, 7.1_

- [ ] 19. Final Checkpoint - Complete system verification
  - Run all tests (unit, property, integration, E2E)
  - Verify all demo scenarios work end-to-end
  - Check code coverage meets goals (backend 80%, frontend 75%)
  - Ensure all documentation is complete
  - Test on different browsers and devices
  - Verify accessibility compliance
  - Ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional property-based and unit tests that can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation at major milestones
- Property tests validate universal correctness properties with 100+ iterations
- All 40 correctness properties from the design document are covered in the tasks
- Unit tests validate specific examples, edge cases, and error conditions
- The implementation follows a bottom-up approach: core services → API → frontend
- Multi-tenant architecture is built in from the start for future scalability
- All components include error handling and logging for production readiness

## Frontend Interactive Features Summary

The enhanced frontend includes:

**Animations & Transitions:**
- Smooth fade-in/slide-in animations for all components
- Progress ring animations for confidence badges
- Pulse animations for warnings and alerts
- Shimmer effects for loading states
- Hover effects with scale and glow

**Interactive Components:**
- Auto-resize textareas with character counters
- Drag-and-drop file uploads with visual feedback
- Real-time search with debouncing
- Interactive charts with tooltips and legends
- Expandable/collapsible cards
- Modal dialogs with backdrop blur
- Toast notifications with auto-dismiss

**User Experience Enhancements:**
- Keyboard shortcuts (Ctrl+Enter to submit)
- Copy-to-clipboard functionality
- Infinite scroll or pagination
- Empty states with helpful prompts
- Loading indicators and skeleton screens
- Responsive design for all screen sizes
- Dark/light theme support
- Accessibility features (ARIA labels, keyboard navigation)

**Data Visualization:**
- Animated counters for statistics
- Interactive pie/donut charts for confidence breakdown
- Horizontal bar charts for topic analysis
- Line charts for trend analysis
- Color-coded heatmaps with zoom/pan
- Visual progress bars and indicators

**Real-time Features:**
- Typing indicators during AI response generation
- Real-time confidence badge updates
- Live analytics updates (WebSocket or polling)
- Upload progress with percentage and time estimates
- Real-time indexing status updates
