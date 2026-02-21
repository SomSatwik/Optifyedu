# SyllabusGuard - Quick Start Guide

## Complete System Setup

### 1. Start the Backend

```bash
cd backend
venv\Scripts\activate
uvicorn main:app --reload
```

The backend will start at `http://localhost:8000`

### 2. Open the Frontend

Simply open `frontend/index.html` in your browser:
- **Windows**: Double-click `frontend/index.html`
- **Or** navigate to: `file:///c:/Users/ssoms/OneDrive/Desktop/Application/frontend/index.html`

### 3. Configure API Settings

At the bottom of the frontend page:
- **API URL**: `http://localhost:8000` (default)
- **API Key**: `default_dev_key` (default)

## Usage Workflow

### Upload a Syllabus
1. Click "Upload Syllabus" tab
2. Select a PDF file
3. Fill in:
   - Subject Name: e.g., "Computer Science"
   - Course ID: e.g., "CS101"
   - Institution ID: e.g., "UNIVERSITY"
4. Optionally check "Check for contradictions"
5. Click "Upload & Process"

### Ask Questions
1. Click "Ask Questions" tab
2. Enter the Course ID (e.g., "CS101")
3. Type your question
4. Select answer mode (Full or Strict)
5. Click "Ask Question"

### View Analytics
1. Click "Analytics" tab
2. Enter the Course ID
3. Click "Load Analytics"

## System Architecture

```
┌─────────────────────────────────────────┐
│         Frontend (HTML/JS)              │
│  - Upload Interface                     │
│  - Q&A Interface                        │
│  - Analytics Dashboard                  │
└──────────────┬──────────────────────────┘
               │ HTTP + API Key
               ▼
┌─────────────────────────────────────────┐
│      Backend (FastAPI)                  │
│  ┌─────────────────────────────────┐   │
│  │  API Layer                      │   │
│  │  - Authentication               │   │
│  │  - Rate Limiting                │   │
│  └─────────────────────────────────┘   │
│  ┌─────────────────────────────────┐   │
│  │  Services                       │   │
│  │  - IndexingService              │   │
│  │  - QAService                    │   │
│  │  - ConfidenceEngine             │   │
│  │  - AnalyticsService             │   │
│  │  - ContradictionDetector        │   │
│  └─────────────────────────────────┘   │
│  ┌─────────────────────────────────┐   │
│  │  Storage                        │   │
│  │  - ChromaDB (vectors)           │   │
│  │  - SQLite (analytics)           │   │
│  └─────────────────────────────────┘   │
└─────────────────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│      External Services                  │
│  - Google Gemini API                    │
│    (embeddings + generation)            │
└─────────────────────────────────────────┘
```

## Features

✅ **PDF Processing**: Upload and index syllabi
✅ **Smart Q&A**: Confidence-scored answers
✅ **Analytics**: Track usage and learning gaps
✅ **Contradiction Detection**: Identify inconsistencies
✅ **Security**: API key auth + rate limiting

## Troubleshooting

### Backend won't start
- Check if port 8000 is available
- Verify `.env` file exists with `GEMINI_API_KEY`
- Ensure virtual environment is activated

### Frontend can't connect
- Verify backend is running at `http://localhost:8000`
- Check API key matches backend `.env` file
- Look for CORS errors in browser console

### Upload fails
- Ensure file is a valid PDF
- Check file size (large files take longer)
- Verify Gemini API key is valid

### Questions get refused
- Try "Full" mode instead of "Strict"
- Upload more comprehensive syllabus content
- Check if course ID matches uploaded document

## Next Steps

- **Production Deployment**: See `backend/README.md`
- **API Documentation**: Visit `http://localhost:8000/docs`
- **Testing**: Run `pytest` in backend directory

## Support

For issues:
1. Check backend logs in terminal
2. Check browser console for frontend errors
3. Review `backend/README.md` for detailed docs
