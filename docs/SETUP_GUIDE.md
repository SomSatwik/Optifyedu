# SyllabusGuard Setup Guide

This guide provides detailed instructions for setting up SyllabusGuard in different environments.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Getting a Gemini API Key](#getting-a-gemini-api-key)
3. [Local Development Setup](#local-development-setup)
4. [Docker Setup](#docker-setup)
5. [Database Setup](#database-setup)
6. [Testing the Installation](#testing-the-installation)
7. [Common Issues](#common-issues)

## Prerequisites

### Required Software

- **Python 3.11 or higher**: [Download Python](https://www.python.org/downloads/)
- **Node.js 20 or higher**: [Download Node.js](https://nodejs.org/)
- **PostgreSQL 16 or higher**: [Download PostgreSQL](https://www.postgresql.org/download/)
- **Git**: [Download Git](https://git-scm.com/downloads)

### Optional (for Docker setup)

- **Docker**: [Download Docker](https://www.docker.com/get-started)
- **Docker Compose**: Usually included with Docker Desktop

## Getting a Gemini API Key

1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy the API key (you'll need this for configuration)

**Note**: Keep your API key secure and never commit it to version control.

## Local Development Setup

### Step 1: Clone the Repository

```bash
git clone <repository-url>
cd syllabusguard
```

### Step 2: Backend Setup

```bash
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env

# Edit .env and add your GEMINI_API_KEY
# Use your preferred text editor:
nano .env
# or
code .env
```

### Step 3: Database Setup

#### Option A: Local PostgreSQL

```bash
# Create database
createdb syllabusguard

# Run schema
psql -d syllabusguard -f database/schema.sql

# Verify tables were created
psql -d syllabusguard -c "\dt"
```

#### Option B: PostgreSQL in Docker

```bash
# Start PostgreSQL container
docker run -d \
  --name syllabusguard-postgres \
  -e POSTGRES_DB=syllabusguard \
  -e POSTGRES_USER=syllabusguard \
  -e POSTGRES_PASSWORD=password \
  -p 5432:5432 \
  postgres:16-alpine

# Wait a few seconds for PostgreSQL to start, then run schema
docker exec -i syllabusguard-postgres psql -U syllabusguard -d syllabusguard < database/schema.sql
```

### Step 4: Start Backend

```bash
# Make sure you're in the backend directory with venv activated
uvicorn main:app --reload

# You should see:
# INFO:     Uvicorn running on http://127.0.0.1:8000
```

Test the backend:
```bash
curl http://localhost:8000/health
```

### Step 5: Frontend Setup

Open a new terminal:

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Copy environment template
cp .env.example .env

# Edit .env if needed (default should work for local development)

# Start development server
npm run dev

# You should see:
# ▲ Next.js 14.1.0
# - Local:        http://localhost:3000
```

### Step 6: Verify Installation

1. Open browser to http://localhost:3000
2. You should see the SyllabusGuard home page
3. Backend API docs: http://localhost:8000/docs

## Docker Setup

Docker setup is the easiest way to get started.

### Step 1: Clone and Configure

```bash
git clone <repository-url>
cd syllabusguard

# Configure backend
cp backend/.env.example backend/.env
# Edit backend/.env and add your GEMINI_API_KEY

# Configure frontend (optional, defaults should work)
cp frontend/.env.example frontend/.env
```

### Step 2: Start All Services

```bash
# Start all services in detached mode
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Step 3: Verify Installation

```bash
# Check all services are running
docker-compose ps

# Test backend
curl http://localhost:8000/health

# Open frontend in browser
open http://localhost:3000
```

## Database Setup

### Manual Schema Application

If you need to manually apply or reset the database schema:

```bash
# Connect to PostgreSQL
psql -U syllabusguard -d syllabusguard

# Drop all tables (WARNING: This deletes all data!)
DROP SCHEMA public CASCADE;
CREATE SCHEMA public;

# Exit psql
\q

# Reapply schema
psql -U syllabusguard -d syllabusguard -f backend/database/schema.sql
```

### Verify Schema

```bash
psql -U syllabusguard -d syllabusguard

# List all tables
\dt

# You should see:
# institutions
# courses
# users
# questions
# question_sources
# contradictions
# course_settings

# Describe a table
\d questions

# Exit
\q
```

## Testing the Installation

### Backend Tests

```bash
cd backend
source venv/bin/activate  # If not already activated

# Run all tests
pytest

# Run specific test types
pytest -m unit
pytest -m property
pytest -m integration

# Run with coverage
pytest --cov=. --cov-report=html
open htmlcov/index.html  # View coverage report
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

### Manual Testing

1. **Upload a PDF** (you'll need to implement this endpoint first)
2. **Ask a question** (you'll need to implement this endpoint first)
3. **View analytics** (you'll need to implement this endpoint first)

## Common Issues

### Issue: "Missing required environment variables: GEMINI_API_KEY"

**Solution**: Make sure you've created a `.env` file in the backend directory and added your Gemini API key:

```bash
cd backend
cp .env.example .env
# Edit .env and add: GEMINI_API_KEY=your_actual_key_here
```

### Issue: "psycopg2.OperationalError: could not connect to server"

**Solution**: PostgreSQL is not running or connection details are wrong.

```bash
# Check if PostgreSQL is running
pg_isready

# If not running, start it:
# On macOS with Homebrew:
brew services start postgresql

# On Linux:
sudo systemctl start postgresql

# On Windows:
# Start PostgreSQL service from Services app
```

### Issue: "Port 8000 already in use"

**Solution**: Another process is using port 8000.

```bash
# Find process using port 8000
# On macOS/Linux:
lsof -i :8000

# On Windows:
netstat -ano | findstr :8000

# Kill the process or change the port in .env:
API_PORT=8001
```

### Issue: "Module not found" errors in Python

**Solution**: Virtual environment not activated or dependencies not installed.

```bash
cd backend
source venv/bin/activate  # Activate venv
pip install -r requirements.txt  # Reinstall dependencies
```

### Issue: Frontend won't start or shows errors

**Solution**: Dependencies not installed or Node version mismatch.

```bash
cd frontend
rm -rf node_modules package-lock.json  # Clean install
npm install
npm run dev
```

### Issue: ChromaDB errors

**Solution**: ChromaDB directory permissions or corruption.

```bash
cd backend
rm -rf chroma_data  # Delete ChromaDB data (will lose indexed documents)
mkdir chroma_data
chmod 755 chroma_data
```

## Next Steps

After successful installation:

1. Review the [API Documentation](http://localhost:8000/docs)
2. Read the [Architecture Overview](../README.md#architecture)
3. Start implementing features following the [Implementation Plan](.kiro/specs/syllabusguard/tasks.md)
4. Run tests regularly to ensure everything works

## Getting Help

If you encounter issues not covered here:

1. Check the [main README](../README.md#troubleshooting)
2. Review error logs carefully
3. Search existing GitHub issues
4. Create a new issue with:
   - Your operating system
   - Python and Node.js versions
   - Complete error message
   - Steps to reproduce
