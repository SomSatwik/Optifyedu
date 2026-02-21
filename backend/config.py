"""
Configuration management for SyllabusGuard backend
"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Required settings
    gemini_api_key: str
    database_url: str
    
    # ChromaDB settings
    chroma_persist_directory: str = "./chroma_data"
    
    # Chunking configuration
    chunk_size: int = 700
    chunk_overlap: int = 100
    retrieval_top_k: int = 5
    
    # Confidence thresholds
    confidence_high_threshold: float = 0.75
    confidence_medium_threshold: float = 0.5
    
    # API configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: str = "http://localhost:3000"
    
    # Security
    jwt_secret_key: Optional[str] = None
    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = 60
    
    # Rate limiting
    rate_limit_per_minute: int = 60
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()
