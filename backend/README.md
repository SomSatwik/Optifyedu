# SyllabusGuard Backend

AI-powered question-answering system for academic syllabi with confidence scoring, analytics, and contradiction detection.

## Features

- 📄 **PDF Processing**: Extract and chunk syllabus content with intelligent text splitting
- 🤖 **Smart Q&A**: Context-aware answers using Gemini AI with confidence scoring
- 📊 **Analytics**: Track question patterns, confidence distributions, and learning gaps
- ⚠️ **Contradiction Detection**: Identify logical inconsistencies in syllabus content
- 🔒 **Security**: API key authentication and rate limiting
- ✅ **Comprehensive Testing**: Unit, integration, and property-based tests

## Quick Start

### Prerequisites

- Python 3.10+
- Google Gemini API key
- ChromaDB for vector storage

### Installation

```bash
# Clone the repository
cd backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt
```

### Configuration

Create a `.env` file:

```env
GEMINI_API_KEY=your_gemini_api_key_here
DATABASE_URL=sqlite:///./syllabusguard.db
CHROMA_PERSIST_DIRECTORY=./chroma_data
CORS_ORIGINS=http://localhost:3000
API_HOST=0.0.0.0
API_PORT=8000
APP_API_KEY=your_secure_api_key_here
```

### Run the Server

```bash
uvicorn main:app --reload
```

Server will start at `http://localhost:8000`

## API Documentation

### Authentication

All API endpoints (except `/`) require an API key in the header:

```
X-API-Key: your_api_key_here
```

### Endpoints

#### Health Check
```http
GET /
```

#### Upload PDF
```http
POST /api/v1/upload
Content-Type: multipart/form-data

Parameters:
- file: PDF file
- subject_name: string
- course_id: string
- institution_id: string
- check_contradictions: boolean (optional, default: false)

Response:
{
  "success": true,
  "chunk_count": 42,
  "collection_id": "course_CS101",
  "contradictions": []
}
```

#### Ask Question
```http
POST /api/v1/query/ask
Content-Type: application/json

{
  "question": "What are the grading criteria?",
  "course_id": "CS101",
  "mode": "full"
}

Response:
{
  "answer": "The grading criteria include...",
  "confidence": {
    "level": "high",
    "average_similarity": 0.92,
    "risk_tag": "source_backed"
  },
  "sources": [...],
  "refused": false,
  "processing_time_ms": 1234.5
}
```

#### Get Analytics
```http
GET /api/v1/analytics/{course_id}

Response:
{
  "course_id": "CS101",
  "total_questions": 150,
  "average_confidence": 0.85,
  "risk_distribution": {
    "source_backed": 120,
    "partially_inferred": 25,
    "speculative": 5
  },
  "learning_gaps": ["topic A", "topic B"],
  "heatmap": {},
  "last_updated": "2026-02-11T16:00:00"
}
```

## Architecture

```
backend/
├── api/
│   ├── dependencies.py      # Dependency injection
│   ├── middleware.py         # Auth & rate limiting
│   └── routes/
│       ├── upload.py         # PDF upload endpoint
│       ├── query.py          # Q&A endpoint
│       └── analytics.py      # Analytics endpoint
├── services/
│   ├── indexing.py           # PDF processing & embedding
│   ├── qa_service.py         # Question answering
│   ├── confidence.py         # Confidence scoring
│   ├── analytics.py          # Analytics & logging
│   └── contradiction.py      # Contradiction detection
├── models/
│   └── data_models.py        # Data structures
├── tests/
│   ├── unit/                 # Unit tests
│   ├── integration/          # API tests
│   └── property/             # Property-based tests
└── main.py                   # FastAPI application
```

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=services --cov=api

# Run specific test suite
pytest tests/unit/
pytest tests/integration/
pytest tests/property/
```

## Key Components

### IndexingService
- Extracts text from PDFs using PyPDF2
- Chunks text with configurable token limits
- Generates embeddings via Gemini
- Stores in ChromaDB with metadata

### QAService
- Embeds questions for semantic search
- Retrieves relevant chunks from ChromaDB
- Calculates confidence scores
- Generates answers with Gemini
- Auto-logs to analytics

### ConfidenceEngine
- Three-tier confidence levels (HIGH/MEDIUM/LOW)
- Risk tagging (SOURCE_BACKED/PARTIALLY_INFERRED/SPECULATIVE)
- Configurable refusal thresholds

### AnalyticsService
- SQLite-based question logging
- Confidence distribution tracking
- Learning gap identification
- Audit log export

### ContradictionDetector
- Gemini-powered contradiction analysis
- Optional integration with indexing
- Symmetry-tested logic

## Security

- **API Key Authentication**: Required for all protected endpoints
- **Rate Limiting**: 100 requests/minute per IP (configurable)
- **CORS**: Configurable allowed origins
- **Input Validation**: Pydantic models for all requests

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GEMINI_API_KEY` | Google Gemini API key | Required |
| `DATABASE_URL` | Database connection string | `sqlite:///./test.db` |
| `CHROMA_PERSIST_DIRECTORY` | ChromaDB storage path | `./chroma_data` |
| `CORS_ORIGINS` | Allowed CORS origins | `http://localhost:3000` |
| `API_HOST` | Server host | `0.0.0.0` |
| `API_PORT` | Server port | `8000` |
| `APP_API_KEY` | API authentication key | `default_dev_key` |

## Development

### Adding New Features

1. Create service in `services/`
2. Add data models in `models/data_models.py`
3. Create API route in `api/routes/`
4. Add dependency in `api/dependencies.py`
5. Write tests in `tests/`

### Code Quality

- Type hints throughout
- Comprehensive error handling
- Graceful dependency fallbacks
- Extensive test coverage

## Deployment

### Production Checklist

- [ ] Set strong `APP_API_KEY`
- [ ] Configure PostgreSQL for analytics
- [ ] Set up persistent ChromaDB storage
- [ ] Configure CORS for production domain
- [ ] Enable HTTPS
- [ ] Set up monitoring and logging
- [ ] Configure backup strategy

### Docker Deployment

```dockerfile
# Dockerfile example
FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## License

MIT License - See LICENSE file for details

## Support

For issues and questions, please open an issue on GitHub.
