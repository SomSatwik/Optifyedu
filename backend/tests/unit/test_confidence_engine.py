"""
Unit tests for Confidence Engine (Task 5.1)

Tests the confidence calculation logic, risk tag mapping, and refusal logic
with specific examples and edge cases.
"""

import pytest
from services.confidence import ConfidenceEngine
from models.data_models import ConfidenceScore, ConfidenceLevel, RiskTag


class TestConfidenceCalculation:
    """Test confidence level calculation from similarity scores"""
    
    def test_high_confidence_at_threshold(self):
        """Test HIGH confidence at exactly 0.75 threshold"""
        engine = ConfidenceEngine()
        result = engine.calculate_confidence([0.75, 0.75, 0.75])
        
        assert result.level == ConfidenceLevel.HIGH
        assert result.average_similarity == 0.75
        assert result.risk_tag == RiskTag.SOURCE_BACKED
    
    def test_high_confidence_above_threshold(self):
        """Test HIGH confidence above 0.75 threshold"""
        engine = ConfidenceEngine()
        result = engine.calculate_confidence([0.8, 0.9, 0.85])
        
        assert result.level == ConfidenceLevel.HIGH
        assert abs(result.average_similarity - 0.85) < 0.001
        assert result.risk_tag == RiskTag.SOURCE_BACKED
    
    def test_medium_confidence_at_lower_threshold(self):
        """Test MEDIUM confidence at exactly 0.5 threshold"""
        engine = ConfidenceEngine()
        result = engine.calculate_confidence([0.5, 0.5, 0.5])
        
        assert result.level == ConfidenceLevel.MEDIUM
        assert result.average_similarity == 0.5
        assert result.risk_tag == RiskTag.PARTIALLY_INFERRED
    
    def test_medium_confidence_in_range(self):
        """Test MEDIUM confidence between 0.5 and 0.75"""
        engine = ConfidenceEngine()
        result = engine.calculate_confidence([0.6, 0.65, 0.7])
        
        assert result.level == ConfidenceLevel.MEDIUM
        assert abs(result.average_similarity - 0.65) < 0.001
        assert result.risk_tag == RiskTag.PARTIALLY_INFERRED
    
    def test_medium_confidence_just_below_high(self):
        """Test MEDIUM confidence just below HIGH threshold"""
        engine = ConfidenceEngine()
        result = engine.calculate_confidence([0.74, 0.74, 0.74])
        
        assert result.level == ConfidenceLevel.MEDIUM
        assert abs(result.average_similarity - 0.74) < 0.001
        assert result.risk_tag == RiskTag.PARTIALLY_INFERRED
    
    def test_low_confidence_below_threshold(self):
        """Test LOW confidence below 0.5 threshold"""
        engine = ConfidenceEngine()
        result = engine.calculate_confidence([0.3, 0.4, 0.2])
        
        assert result.level == ConfidenceLevel.LOW
        assert abs(result.average_similarity - 0.3) < 0.001
        assert result.risk_tag == RiskTag.OUTSIDE_SYLLABUS
    
    def test_low_confidence_at_zero(self):
        """Test LOW confidence with zero similarity"""
        engine = ConfidenceEngine()
        result = engine.calculate_confidence([0.0, 0.0, 0.0])
        
        assert result.level == ConfidenceLevel.LOW
        assert result.average_similarity == 0.0
        assert result.risk_tag == RiskTag.OUTSIDE_SYLLABUS
    
    def test_empty_similarity_scores(self):
        """Test handling of empty similarity scores list"""
        engine = ConfidenceEngine()
        result = engine.calculate_confidence([])
        
        assert result.level == ConfidenceLevel.LOW
        assert result.average_similarity == 0.0
        assert result.risk_tag == RiskTag.OUTSIDE_SYLLABUS
    
    def test_single_similarity_score(self):
        """Test with single similarity score"""
        engine = ConfidenceEngine()
        result = engine.calculate_confidence([0.8])
        
        assert result.level == ConfidenceLevel.HIGH
        assert result.average_similarity == 0.8
        assert result.risk_tag == RiskTag.SOURCE_BACKED
    
    def test_mixed_similarity_scores_averaging_high(self):
        """Test mixed scores that average to HIGH"""
        engine = ConfidenceEngine()
        result = engine.calculate_confidence([0.9, 0.7, 0.8, 0.75, 0.85])
        
        assert result.level == ConfidenceLevel.HIGH
        assert abs(result.average_similarity - 0.8) < 0.001
        assert result.risk_tag == RiskTag.SOURCE_BACKED
    
    def test_mixed_similarity_scores_averaging_medium(self):
        """Test mixed scores that average to MEDIUM"""
        engine = ConfidenceEngine()
        result = engine.calculate_confidence([0.7, 0.5, 0.6, 0.55, 0.65])
        
        assert result.level == ConfidenceLevel.MEDIUM
        assert abs(result.average_similarity - 0.6) < 0.001
        assert result.risk_tag == RiskTag.PARTIALLY_INFERRED
    
    def test_mixed_similarity_scores_averaging_low(self):
        """Test mixed scores that average to LOW"""
        engine = ConfidenceEngine()
        result = engine.calculate_confidence([0.4, 0.3, 0.2, 0.35, 0.25])
        
        assert result.level == ConfidenceLevel.LOW
        assert abs(result.average_similarity - 0.3) < 0.001
        assert result.risk_tag == RiskTag.OUTSIDE_SYLLABUS


class TestCustomThresholds:
    """Test confidence engine with custom thresholds"""
    
    def test_custom_high_threshold(self):
        """Test with custom high threshold"""
        engine = ConfidenceEngine(high_threshold=0.8, medium_threshold=0.5)
        
        # Score that would be HIGH with default (0.75) but MEDIUM with 0.8
        result = engine.calculate_confidence([0.77])
        assert result.level == ConfidenceLevel.MEDIUM
        
        # Score that is HIGH with 0.8 threshold
        result = engine.calculate_confidence([0.85])
        assert result.level == ConfidenceLevel.HIGH
    
    def test_custom_medium_threshold(self):
        """Test with custom medium threshold"""
        engine = ConfidenceEngine(high_threshold=0.75, medium_threshold=0.6)
        
        # Score that would be MEDIUM with default (0.5) but LOW with 0.6
        result = engine.calculate_confidence([0.55])
        assert result.level == ConfidenceLevel.LOW
        
        # Score that is MEDIUM with 0.6 threshold
        result = engine.calculate_confidence([0.65])
        assert result.level == ConfidenceLevel.MEDIUM


class TestRiskTagMapping:
    """Test risk tag assignment based on confidence level"""
    
    def test_high_confidence_maps_to_source_backed(self):
        """Test HIGH confidence maps to SOURCE_BACKED"""
        engine = ConfidenceEngine()
        tag = engine.assign_risk_tag(ConfidenceLevel.HIGH)
        assert tag == RiskTag.SOURCE_BACKED
    
    def test_medium_confidence_maps_to_partially_inferred(self):
        """Test MEDIUM confidence maps to PARTIALLY_INFERRED"""
        engine = ConfidenceEngine()
        tag = engine.assign_risk_tag(ConfidenceLevel.MEDIUM)
        assert tag == RiskTag.PARTIALLY_INFERRED
    
    def test_low_confidence_maps_to_outside_syllabus(self):
        """Test LOW confidence maps to OUTSIDE_SYLLABUS"""
        engine = ConfidenceEngine()
        tag = engine.assign_risk_tag(ConfidenceLevel.LOW)
        assert tag == RiskTag.OUTSIDE_SYLLABUS


class TestRefusalLogic:
    """Test refusal logic for different confidence levels and modes"""
    
    def test_low_confidence_always_refuses(self):
        """Test LOW confidence always refuses regardless of mode"""
        engine = ConfidenceEngine()
        confidence = ConfidenceScore(
            level=ConfidenceLevel.LOW,
            average_similarity=0.3,
            risk_tag=RiskTag.OUTSIDE_SYLLABUS
        )
        
        # Normal mode
        should_refuse, reason = engine.should_refuse(confidence, strict_mode=False)
        assert should_refuse is True
        assert reason is not None
        assert "outside the scope" in reason.lower()
        
        # Strict mode
        should_refuse, reason = engine.should_refuse(confidence, strict_mode=True)
        assert should_refuse is True
        assert reason is not None
    
    def test_medium_confidence_refuses_in_strict_mode(self):
        """Test MEDIUM confidence refuses in strict mode"""
        engine = ConfidenceEngine()
        confidence = ConfidenceScore(
            level=ConfidenceLevel.MEDIUM,
            average_similarity=0.6,
            risk_tag=RiskTag.PARTIALLY_INFERRED
        )
        
        should_refuse, reason = engine.should_refuse(confidence, strict_mode=True)
        assert should_refuse is True
        assert reason is not None
        assert "high confidence" in reason.lower()
    
    def test_medium_confidence_allows_in_normal_mode(self):
        """Test MEDIUM confidence allows answer in normal mode"""
        engine = ConfidenceEngine()
        confidence = ConfidenceScore(
            level=ConfidenceLevel.MEDIUM,
            average_similarity=0.6,
            risk_tag=RiskTag.PARTIALLY_INFERRED
        )
        
        should_refuse, reason = engine.should_refuse(confidence, strict_mode=False)
        assert should_refuse is False
        assert reason is None
    
    def test_high_confidence_never_refuses(self):
        """Test HIGH confidence never refuses in any mode"""
        engine = ConfidenceEngine()
        confidence = ConfidenceScore(
            level=ConfidenceLevel.HIGH,
            average_similarity=0.85,
            risk_tag=RiskTag.SOURCE_BACKED
        )
        
        # Normal mode
        should_refuse, reason = engine.should_refuse(confidence, strict_mode=False)
        assert should_refuse is False
        assert reason is None
        
        # Strict mode
        should_refuse, reason = engine.should_refuse(confidence, strict_mode=True)
        assert should_refuse is False
        assert reason is None
    
    def test_low_confidence_refusal_message_is_educational(self):
        """Test LOW confidence refusal message provides guidance (Requirement 3.4)"""
        engine = ConfidenceEngine()
        confidence = ConfidenceScore(
            level=ConfidenceLevel.LOW,
            average_similarity=0.2,
            risk_tag=RiskTag.OUTSIDE_SYLLABUS
        )
        
        should_refuse, reason = engine.should_refuse(confidence, strict_mode=False)
        assert should_refuse is True
        assert reason is not None
        # Check message is educational and provides guidance
        assert "outside the scope" in reason.lower()
        assert "rephrase" in reason.lower() or "try" in reason.lower()
    
    def test_strict_mode_medium_refusal_provides_guidance(self):
        """Test strict mode MEDIUM refusal provides rephrasing guidance (Requirement 11.2)"""
        engine = ConfidenceEngine()
        confidence = ConfidenceScore(
            level=ConfidenceLevel.MEDIUM,
            average_similarity=0.65,
            risk_tag=RiskTag.PARTIALLY_INFERRED
        )
        
        should_refuse, reason = engine.should_refuse(confidence, strict_mode=True)
        assert should_refuse is True
        assert reason is not None
        # Check message provides guidance on rephrasing
        assert "rephras" in reason.lower()
        assert "specific" in reason.lower()
    
    def test_strict_mode_low_refusal_explains_out_of_scope(self):
        """Test strict mode LOW refusal explains question is out of scope"""
        engine = ConfidenceEngine()
        confidence = ConfidenceScore(
            level=ConfidenceLevel.LOW,
            average_similarity=0.3,
            risk_tag=RiskTag.OUTSIDE_SYLLABUS
        )
        
        should_refuse, reason = engine.should_refuse(confidence, strict_mode=True)
        assert should_refuse is True
        assert reason is not None
        # Check message explains out of scope
        assert "outside the scope" in reason.lower() or "outside" in reason.lower()
        assert "syllabus" in reason.lower()
    
    def test_normal_mode_medium_confidence_provides_answer_with_no_refusal(self):
        """Test normal mode MEDIUM confidence allows answer (Requirement 11.3)"""
        engine = ConfidenceEngine()
        confidence = ConfidenceScore(
            level=ConfidenceLevel.MEDIUM,
            average_similarity=0.6,
            risk_tag=RiskTag.PARTIALLY_INFERRED
        )
        
        # In normal mode, MEDIUM confidence should NOT refuse
        should_refuse, reason = engine.should_refuse(confidence, strict_mode=False)
        assert should_refuse is False
        assert reason is None  # No refusal reason since we're allowing the answer


class TestEdgeCases:
    """Test edge cases and boundary conditions"""
    
    def test_perfect_similarity_score(self):
        """Test with perfect similarity score of 1.0"""
        engine = ConfidenceEngine()
        result = engine.calculate_confidence([1.0, 1.0, 1.0])
        
        assert result.level == ConfidenceLevel.HIGH
        assert result.average_similarity == 1.0
        assert result.risk_tag == RiskTag.SOURCE_BACKED
    
    def test_boundary_between_high_and_medium(self):
        """Test boundary case between HIGH and MEDIUM"""
        engine = ConfidenceEngine()
        
        # Just below HIGH threshold
        result = engine.calculate_confidence([0.7499999])
        assert result.level == ConfidenceLevel.MEDIUM
        
        # Exactly at HIGH threshold
        result = engine.calculate_confidence([0.75])
        assert result.level == ConfidenceLevel.HIGH
    
    def test_boundary_between_medium_and_low(self):
        """Test boundary case between MEDIUM and LOW"""
        engine = ConfidenceEngine()
        
        # Just below MEDIUM threshold
        result = engine.calculate_confidence([0.4999999])
        assert result.level == ConfidenceLevel.LOW
        
        # Exactly at MEDIUM threshold
        result = engine.calculate_confidence([0.5])
        assert result.level == ConfidenceLevel.MEDIUM
    
    def test_very_large_number_of_scores(self):
        """Test with large number of similarity scores"""
        engine = ConfidenceEngine()
        scores = [0.8] * 100  # 100 scores all at 0.8
        result = engine.calculate_confidence(scores)
        
        assert result.level == ConfidenceLevel.HIGH
        assert abs(result.average_similarity - 0.8) < 0.001
    
    def test_highly_variable_scores(self):
        """Test with highly variable scores"""
        engine = ConfidenceEngine()
        scores = [0.1, 0.9, 0.2, 0.8, 0.3, 0.7]  # Average = 0.5
        result = engine.calculate_confidence(scores)
        
        assert result.level == ConfidenceLevel.MEDIUM
        assert abs(result.average_similarity - 0.5) < 0.001
