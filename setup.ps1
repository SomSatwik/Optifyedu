# SyllabusGuard Setup Script for Windows
# This script automates the initial setup process

$ErrorActionPreference = "Stop"

Write-Host "🚀 SyllabusGuard Setup Script" -ForegroundColor Cyan
Write-Host "==============================" -ForegroundColor Cyan
Write-Host ""

# Check prerequisites
Write-Host "📋 Checking prerequisites..." -ForegroundColor Yellow

# Check Python
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✅ $pythonVersion found" -ForegroundColor Green
} catch {
    Write-Host "❌ Python 3 is not installed. Please install Python 3.11 or higher." -ForegroundColor Red
    exit 1
}

# Check Node.js
try {
    $nodeVersion = node --version
    Write-Host "✅ Node.js $nodeVersion found" -ForegroundColor Green
} catch {
    Write-Host "❌ Node.js is not installed. Please install Node.js 20 or higher." -ForegroundColor Red
    exit 1
}

# Check PostgreSQL
try {
    $null = Get-Command psql -ErrorAction Stop
    Write-Host "✅ PostgreSQL found" -ForegroundColor Green
    $skipDb = $false
} catch {
    Write-Host "⚠️  PostgreSQL client not found. You'll need to set up the database manually." -ForegroundColor Yellow
    $skipDb = $true
}

Write-Host ""
Write-Host "🔧 Setting up backend..." -ForegroundColor Yellow

# Backend setup
Set-Location backend

# Create virtual environment
if (-not (Test-Path "venv")) {
    Write-Host "Creating Python virtual environment..."
    python -m venv venv
}

# Activate virtual environment
& .\venv\Scripts\Activate.ps1

# Install dependencies
Write-Host "Installing Python dependencies..."
pip install -q --upgrade pip
pip install -q -r requirements.txt

# Create .env if it doesn't exist
if (-not (Test-Path ".env")) {
    Write-Host "Creating backend .env file..."
    Copy-Item .env.example .env
    Write-Host "⚠️  Please edit backend\.env and add your GEMINI_API_KEY" -ForegroundColor Yellow
}

# Create ChromaDB directory
New-Item -ItemType Directory -Force -Path chroma_data | Out-Null

Set-Location ..

Write-Host ""
Write-Host "🎨 Setting up frontend..." -ForegroundColor Yellow

# Frontend setup
Set-Location frontend

# Install dependencies
Write-Host "Installing Node.js dependencies..."
npm install --silent

# Create .env if it doesn't exist
if (-not (Test-Path ".env")) {
    Write-Host "Creating frontend .env file..."
    Copy-Item .env.example .env
}

Set-Location ..

# Database setup
if (-not $skipDb) {
    Write-Host ""
    Write-Host "🗄️  Setting up database..." -ForegroundColor Yellow
    
    $createDb = Read-Host "Do you want to create the database now? (y/n)"
    if ($createDb -eq "y" -or $createDb -eq "Y") {
        $dbName = Read-Host "Database name [syllabusguard]"
        if ([string]::IsNullOrWhiteSpace($dbName)) { $dbName = "syllabusguard" }
        
        $dbUser = Read-Host "Database user [syllabusguard]"
        if ([string]::IsNullOrWhiteSpace($dbUser)) { $dbUser = "syllabusguard" }
        
        # Create database
        Write-Host "Creating database..."
        try {
            createdb $dbName 2>$null
        } catch {
            Write-Host "Database may already exist"
        }
        
        # Run schema
        Write-Host "Applying schema..."
        Get-Content backend\database\schema.sql | psql -d $dbName
        
        Write-Host "✅ Database setup complete" -ForegroundColor Green
    }
}

Write-Host ""
Write-Host "✅ Setup complete!" -ForegroundColor Green
Write-Host ""
Write-Host "📝 Next steps:" -ForegroundColor Cyan
Write-Host "1. Edit backend\.env and add your GEMINI_API_KEY"
Write-Host "2. Start the backend:"
Write-Host "   cd backend"
Write-Host "   .\venv\Scripts\Activate.ps1"
Write-Host "   uvicorn main:app --reload"
Write-Host ""
Write-Host "3. In a new terminal, start the frontend:"
Write-Host "   cd frontend"
Write-Host "   npm run dev"
Write-Host ""
Write-Host "4. Open http://localhost:3000 in your browser"
Write-Host ""
Write-Host "For more details, see README.md and docs\SETUP_GUIDE.md"
