
from functools import lru_cache
from typing import Generator
from services.indexing import IndexingService
from services.qa_service import QAService
from services.analytics import AnalyticsService
from services.contradiction import ContradictionDetector
import os

@lru_cache()
def get_contradiction_detector() -> ContradictionDetector:
    return ContradictionDetector()

@lru_cache()
def get_indexing_service() -> IndexingService:
    """
    Dependency provider for IndexingService.
    Uses lru_cache to maintain a singleton instance per worker, 
    preserving connection pools/configurations.
    """
    return IndexingService(contradiction_detector=get_contradiction_detector())

@lru_cache()
def get_qa_service() -> QAService:
    """
    Dependency provider for QAService.
    """
    return QAService(analytics_service=get_analytics_service())

@lru_cache()
def get_analytics_service() -> AnalyticsService:
    """
    Dependency provider for AnalyticsService.
    """
    return AnalyticsService()
