# SyllabusGuard

A hallucination-resistant academic AI system that provides syllabus-grounded question answering with confidence scoring, refusal-by-design, and explainability.

## Overview

SyllabusGuard prioritizes safety and grounding over answering everything, ensuring students receive accurate, source-backed information while providing faculty with analytics on learning gaps and content coverage.

### Key Features

- **Syllabus-Grounded Q&A**: Answers are strictly based on uploaded syllabus content
- **Confidence Scoring**: Every answer includes HIGH, MEDIUM, or LOW confidence levels
- **Refusal-by-Design**: System refuses to answer when confidence is insufficient
- **Source Attribution**: View which syllabus sections were used for each answer
- **Learning Gap Detection**: Identify topics students struggle with
- **Coverage Heatmap**: Visualize which syllabus sections are most/least queried
- **Contradiction Detection**: Flag potentially contradictory information in syllabi
- **Multi-Tenant Architecture**: Support for multiple institutions and courses

## Architecture

- **Backend**: Python FastAPI with ChromaDB (vector store) and PostgreSQL (metadata)
- **Frontend**: Next.js 14 with TypeScript and Tailwind CSS
- **AI/ML**: Google Gemini API for embeddings and text generation
- **Testing**: Pytest + Hypothesis (backend), Vitest + fast-check (frontend)

## Prerequisites

- Python 3.11+
- Node.js 20+
- PostgreSQL 16+
- Docker and Docker Compose (optional, for containerized setup)
- Google Gemini API key

## Quick Start with Docker

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd syllabusguard
   ```

2. **Set up environment variables**
   ```bash
   # Backend
   cp backend/.env.example backend/.env
   # Edit backend/.env and add your GEMINI_API_KEY
   
   # Frontend
   cp frontend/.env.example frontend/.env
   ```

3. **Start all services**
   ```bash
   docker-compose up -d
   ```

4. **Access the application**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

## Manual Setup

### Backend Setup

1. **Create Python virtual environment**
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up PostgreSQL database**
   ```bash
   # Create database
   createdb syllabusguard
   
   # Run schema
   psql -d syllabusguard -f database/schema.sql
   ```

4. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env and configure:
   # - GEMINI_API_KEY (required)
   # - DATABASE_URL (if different from default)
   # - Other settings as needed
   ```

5. **Run the backend**
   ```bash
   uvicorn main:app --reload
   ```

### Frontend Setup

1. **Install dependencies**
   ```bash
   cd frontend
   npm install
   ```

2. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env if backend URL is different
   ```

3. **Run the development server**
   ```bash
   npm run dev
   ```

## Environment Variables

### Backend (.env)

| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `GEMINI_API_KEY` | Google Gemini API key | Yes | - |
| `DATABASE_URL` | PostgreSQL connection string | Yes | `postgresql://syllabusguard:password@localhost:5432/syllabusguard` |
| `CHROMA_PERSIST_DIRECTORY` | ChromaDB data directory | No | `./chroma_data` |
| `CHUNK_SIZE` | Token count per chunk | No | `700` |
| `CHUNK_OVERLAP` | Token overlap between chunks | No | `100` |
| `RETRIEVAL_TOP_K` | Number of chunks to retrieve | No | `5` |
| `CONFIDENCE_HIGH_THRESHOLD` | High confidence threshold | No | `0.75` |
| `CONFIDENCE_MEDIUM_THRESHOLD` | Medium confidence threshold | No | `0.5` |
| `API_HOST` | API host address | No | `0.0.0.0` |
| `API_PORT` | API port | No | `8000` |
| `CORS_ORIGINS` | Allowed CORS origins | No | `http://localhost:3000` |

### Frontend (.env)

| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `NEXT_PUBLIC_API_URL` | Backend API URL | Yes | `http://localhost:8000` |

## Project Structure

```
syllabusguard/
├── backend/
│   ├── database/
│   │   └── schema.sql          # PostgreSQL schema
│   ├── services/
│   │   ├── indexing.py         # PDF processing and indexing
│   │   ├── qa_pipeline.py      # Question answering
│   │   ├── confidence.py       # Confidence scoring
│   │   ├── analytics.py        # Analytics and learning gaps
│   │   └── contradiction.py    # Contradiction detection
│   ├── models/
│   │   └── data_models.py      # Data classes and enums
│   ├── tests/
│   │   ├── unit/               # Unit tests
│   │   ├── property/           # Property-based tests
│   │   └── integration/        # Integration tests
│   ├── main.py                 # FastAPI application
│   ├── requirements.txt        # Python dependencies
│   ├── .env.example            # Environment template
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── student/        # Student interface pages
│   │   │   ├── faculty/        # Faculty interface pages
│   │   │   ├── layout.tsx      # Root layout
│   │   │   └── page.tsx        # Home page
│   │   ├── components/
│   │   │   ├── ConfidenceBadge.tsx
│   │   │   ├── RiskTag.tsx
│   │   │   ├── AnswerCard.tsx
│   │   │   └── SourceViewer.tsx
│   │   └── test/
│   │       └── setup.ts        # Test configuration
│   ├── package.json
│   ├── tsconfig.json
│   ├── tailwind.config.ts
│   ├── .env.example
│   └── Dockerfile
├── docs/                       # Additional documentation
├── docker-compose.yml          # Docker orchestration
└── README.md
```

## Testing

### Backend Tests

```bash
cd backend
source venv/bin/activate

# Run all tests
pytest

# Run unit tests only
pytest -m unit

# Run property-based tests only
pytest -m property

# Run with coverage
pytest --cov=. --cov-report=html
```

### Frontend Tests

```bash
cd frontend

# Run all tests
npm test

# Run with UI
npm run test:ui

# Run with coverage
npm run test:coverage
```

## API Endpoints

### POST /upload
Upload a PDF syllabus for indexing.

**Request:**
```json
{
  "file": "<PDF file>",
  "subject_name": "Computer Science 101",
  "course_id": "uuid",
  "institution_id": "uuid"
}
```

**Response:**
```json
{
  "success": true,
  "chunk_count": 42,
  "collection_id": "course_uuid"
}
```

### POST /ask
Ask a question about the syllabus.

**Request:**
```json
{
  "question": "What are the grading criteria?",
  "course_id": "uuid",
  "institution_id": "uuid",
  "user_id": "uuid"
}
```

**Response:**
```json
{
  "answer": "The grading criteria include...",
  "confidence": {
    "level": "high",
    "average_similarity": 0.82,
    "risk_tag": "SOURCE_BACKED"
  },
  "sources": [
    {
      "text": "Chunk text...",
      "page_number": 3,
      "similarity_score": 0.85
    }
  ],
  "refused": false
}
```

### GET /analytics
Get analytics for a course.

**Query Parameters:**
- `course_id` (required)
- `start_date` (optional)
- `end_date` (optional)

**Response:**
```json
{
  "total_questions": 150,
  "confidence_breakdown": {
    "high": 60,
    "medium": 30,
    "low": 10
  },
  "most_asked_topics": [
    ["Grading", 25],
    ["Assignments", 20]
  ],
  "learning_gaps": [
    {
      "topic": "Office Hours",
      "question_count": 8,
      "average_confidence": 0.45
    }
  ]
}
```

## Demo Scenarios

The system is designed to handle three key scenarios:

1. **Syllabus-Based Question** → HIGH confidence, SOURCE_BACKED
   - Example: "What are the office hours?"
   - System returns accurate answer with high confidence

2. **Vague/Ambiguous Question** → MEDIUM confidence, PARTIALLY_INFERRED
   - Example: "How do I do well in this class?"
   - System provides answer with warnings about confidence

3. **Unrelated Question** → Refusal, OUTSIDE_SYLLABUS
   - Example: "What's the weather today?"
   - System refuses to answer and explains why

## Configuration Options

### Strict Mode
When enabled, the system only answers HIGH confidence questions. All MEDIUM and LOW confidence questions are refused.

### Academic Integrity Mode
- **Full Answers**: Provides complete responses to questions
- **Hints**: Provides guidance and syllabus references instead of direct answers

## Deployment

### Production Considerations

1. **Security**
   - Use strong JWT secrets
   - Enable HTTPS
   - Configure CORS properly
   - Use environment-specific API keys

2. **Performance**
   - Configure connection pooling for PostgreSQL
   - Use Redis for caching (future enhancement)
   - Scale ChromaDB for large deployments

3. **Monitoring**
   - Set up logging and error tracking
   - Monitor API response times
   - Track confidence score distributions

### Docker Production Deployment

```bash
# Build production images
docker-compose -f docker-compose.prod.yml build

# Start services
docker-compose -f docker-compose.prod.yml up -d

# View logs
docker-compose logs -f
```

## Troubleshooting

### Backend won't start
- Check that `GEMINI_API_KEY` is set in `.env`
- Verify PostgreSQL is running and accessible
- Check database connection string in `DATABASE_URL`

### Frontend can't connect to backend
- Verify backend is running on the expected port
- Check `NEXT_PUBLIC_API_URL` in frontend `.env`
- Ensure CORS is configured correctly in backend

### PDF upload fails
- Ensure PDF has selectable text (not scanned)
- Check file size is under 50MB
- Verify Gemini API key is valid and has quota

### Tests failing
- Ensure all dependencies are installed
- Check that test database is set up
- Verify environment variables are configured

## Contributing

1. Fork the repository
2. Create a feature branch
3. Write tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## License

[Add your license here]

## Support

For issues and questions:
- GitHub Issues: [repository-url]/issues
- Documentation: [documentation-url]
- Email: [support-email]
