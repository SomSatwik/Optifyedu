
from fastapi import Request, HTTPException, Security, status
from fastapi.security import APIKeyHeader
from collections import defaultdict
import time
import os
import logging

logger = logging.getLogger(__name__)

# Authentication
API_KEY_NAME = "X-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)

async def get_api_key(api_key: str = Security(api_key_header)):
    """
    Validate API Key from query header.
    In production, this should check against a DB or secure store.
    """
    expected_key = os.getenv("APP_API_KEY", "default_dev_key")
    
    if not api_key:
         # For MVP/Dev, allow no auth if key is default, or just warn?
         # Strictness: Block if no key.
         raise HTTPException(
             status_code=status.HTTP_401_UNAUTHORIZED,
             detail="Could not validate credentials - Missing API Key",
         )

    if api_key != expected_key:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Could not validate credentials - Invalid API Key",
        )
    return api_key


# Rate Limiting (Simple In-Memory)
class RateLimiter:
    def __init__(self, requests_per_minute: int = 60):
        self.requests_per_minute = requests_per_minute
        self.request_counts = defaultdict(list)

    async def __call__(self, request: Request):
        client_ip = request.client.host
        now = time.time()
        
        # Clean old requests
        self.request_counts[client_ip] = [
            t for t in self.request_counts[client_ip] 
            if now - t < 60
        ]
        
        if len(self.request_counts[client_ip]) >= self.requests_per_minute:
            logger.warning(f"Rate limit exceeded for {client_ip}")
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded"
            )
            
        self.request_counts[client_ip].append(now)

# Singleton instance
global_limiter = RateLimiter(requests_per_minute=100)
