
from typing import List, Tuple, Optional
from models.data_models import (
    ConfidenceScore, ConfidenceLevel, RiskTag
)

class ConfidenceEngine:
    def __init__(self, 
                 high_threshold: float = 0.75, 
                 medium_threshold: float = 0.5):
        self.high_threshold = high_threshold
        self.medium_threshold = medium_threshold

    def calculate_confidence(
        self,
        similarity_scores: List[float],
        strict_mode: bool = False
    ) -> ConfidenceScore:
        """
        Calculate confidence level from similarity scores.
        
        Args:
            similarity_scores: List of cosine similarity scores from retrieval
            strict_mode: If True, only HIGH confidence is acceptable (not used in calculation, but available for context)
        
        Returns:
            ConfidenceScore with level, average, and risk tag
        """
        if not similarity_scores:
            return ConfidenceScore(
                level=ConfidenceLevel.LOW,
                average_similarity=0.0,
                risk_tag=RiskTag.OUTSIDE_SYLLABUS
            )

        average_similarity = sum(similarity_scores) / len(similarity_scores)
        
        if average_similarity >= self.high_threshold:
            level = ConfidenceLevel.HIGH
        elif average_similarity >= self.medium_threshold:
            level = ConfidenceLevel.MEDIUM
        else:
            level = ConfidenceLevel.LOW
            
        risk_tag = self.assign_risk_tag(level)
        
        return ConfidenceScore(
            level=level,
            average_similarity=average_similarity,
            risk_tag=risk_tag
        )
    
    def assign_risk_tag(self, level: ConfidenceLevel) -> RiskTag:
        """Map confidence level to risk tag."""
        if level == ConfidenceLevel.HIGH:
            return RiskTag.SOURCE_BACKED
        elif level == ConfidenceLevel.MEDIUM:
            return RiskTag.PARTIALLY_INFERRED
        else:
            return RiskTag.OUTSIDE_SYLLABUS
    
    def should_refuse(
        self,
        confidence: ConfidenceScore,
        strict_mode: bool
    ) -> Tuple[bool, Optional[str]]:
        """
        Determine if question should be refused.
        
        Args:
            confidence: ConfidenceScore object with level and similarity
            strict_mode: If True, refuse anything below HIGH confidence
        
        Returns:
            (should_refuse, refusal_reason)
            - should_refuse: True if the question should be refused
            - refusal_reason: Educational message explaining why and how to improve
        """
        # Strict mode: refuse anything that's not HIGH confidence
        if strict_mode and confidence.level != ConfidenceLevel.HIGH:
            if confidence.level == ConfidenceLevel.MEDIUM:
                return (
                    True,
                    "I cannot answer this question with high confidence based on the provided syllabus. "
                    "To get a better answer, try rephrasing your question to be more specific to the course material, "
                    "or reference specific topics, sections, or concepts from the syllabus."
                )
            else:  # LOW confidence
                return (
                    True,
                    "I cannot answer this question with high confidence based on the provided syllabus. "
                    "This question appears to be outside the scope of the course material. "
                    "Please ensure your question relates to topics covered in the syllabus."
                )
        
        # Normal mode: refuse only LOW confidence
        if confidence.level == ConfidenceLevel.LOW:
            return (
                True,
                "I cannot answer this question as it appears to be outside the scope of the provided syllabus. "
                "Please try asking about topics that are covered in your course materials, "
                "or rephrase your question to be more specific to the syllabus content."
            )
        
        # HIGH confidence or MEDIUM confidence in normal mode: allow answer
        return False, None
