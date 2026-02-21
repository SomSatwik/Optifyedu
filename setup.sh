#!/bin/bash

# SyllabusGuard Setup Script
# This script automates the initial setup process

set -e  # Exit on error

echo "🚀 SyllabusGuard Setup Script"
echo "=============================="
echo ""

# Check prerequisites
echo "📋 Checking prerequisites..."

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.11 or higher."
    exit 1
fi
PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
echo "✅ Python $PYTHON_VERSION found"

# Check Node.js
if ! command -v node &> /dev/null; then
    echo "❌ Node.js is not installed. Please install Node.js 20 or higher."
    exit 1
fi
NODE_VERSION=$(node --version)
echo "✅ Node.js $NODE_VERSION found"

# Check PostgreSQL
if ! command -v psql &> /dev/null; then
    echo "⚠️  PostgreSQL client not found. You'll need to set up the database manually."
    SKIP_DB=true
else
    echo "✅ PostgreSQL found"
    SKIP_DB=false
fi

echo ""
echo "🔧 Setting up backend..."

# Backend setup
cd backend

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo "Installing Python dependencies..."
pip install -q --upgrade pip
pip install -q -r requirements.txt

# Create .env if it doesn't exist
if [ ! -f ".env" ]; then
    echo "Creating backend .env file..."
    cp .env.example .env
    echo "⚠️  Please edit backend/.env and add your GEMINI_API_KEY"
fi

# Create ChromaDB directory
mkdir -p chroma_data

cd ..

echo ""
echo "🎨 Setting up frontend..."

# Frontend setup
cd frontend

# Install dependencies
echo "Installing Node.js dependencies..."
npm install --silent

# Create .env if it doesn't exist
if [ ! -f ".env" ]; then
    echo "Creating frontend .env file..."
    cp .env.example .env
fi

cd ..

# Database setup
if [ "$SKIP_DB" = false ]; then
    echo ""
    echo "🗄️  Setting up database..."
    
    read -p "Do you want to create the database now? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        read -p "Database name [syllabusguard]: " DB_NAME
        DB_NAME=${DB_NAME:-syllabusguard}
        
        read -p "Database user [syllabusguard]: " DB_USER
        DB_USER=${DB_USER:-syllabusguard}
        
        # Create database
        echo "Creating database..."
        createdb $DB_NAME 2>/dev/null || echo "Database may already exist"
        
        # Run schema
        echo "Applying schema..."
        psql -d $DB_NAME -f backend/database/schema.sql
        
        echo "✅ Database setup complete"
    fi
fi

echo ""
echo "✅ Setup complete!"
echo ""
echo "📝 Next steps:"
echo "1. Edit backend/.env and add your GEMINI_API_KEY"
echo "2. Start the backend:"
echo "   cd backend"
echo "   source venv/bin/activate"
echo "   uvicorn main:app --reload"
echo ""
echo "3. In a new terminal, start the frontend:"
echo "   cd frontend"
echo "   npm run dev"
echo ""
echo "4. Open http://localhost:3000 in your browser"
echo ""
echo "For more details, see README.md and docs/SETUP_GUIDE.md"
