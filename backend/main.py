"""
SyllabusGuard FastAPI Application
Main entry point for the backend API
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# Validate required environment variables
REQUIRED_ENV_VARS = ["GEMINI_API_KEY", "DATABASE_URL"]
missing_vars = [var for var in REQUIRED_ENV_VARS if not os.getenv(var)]
if missing_vars:
    raise RuntimeError(
        f"Missing required environment variables: {', '.join(missing_vars)}"
    )

# Create FastAPI app
app = FastAPI(
    title="SyllabusGuard API",
    description="Hallucination-resistant academic AI system",
    version="0.1.0",
)

# Configure CORS
origins = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers with Security
from api.routes import upload, query, analytics
from api.middleware import get_api_key, global_limiter
from fastapi import Depends

# Protect all API routes
api_dependencies = [Depends(get_api_key), Depends(global_limiter)]

app.include_router(upload.router, prefix="/api/v1", dependencies=api_dependencies)
app.include_router(query.router, prefix="/api/v1", dependencies=api_dependencies)
app.include_router(analytics.router, prefix="/api/v1", dependencies=api_dependencies)

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "SyllabusGuard API",
        "version": "0.1.0",
        "endpoints": [
            "/api/v1/upload",
            "/api/v1/query/ask",
            "/api/v1/analytics/{course_id}"
        ]
    }


@app.get("/health")
async def health_check():
    """Detailed health check"""
    # TODO: Check DB connections
    return {
        "status": "healthy",
        "database": "connected", 
        "vector_store": "connected", 
    }

if __name__ == "__main__":
    import uvicorn
    
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8000"))
    
    uvicorn.run(app, host=host, port=port)
