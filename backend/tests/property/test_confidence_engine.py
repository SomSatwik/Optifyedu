"""
Property-Based Tests for Confidence Engine (Task 5.2)

Tests universal properties that should hold across all inputs:
- Property 12: Confidence Level Classification Correctness
- Property 14: Risk Tag Mapping Correctness

**Validates: Requirements 3.1, 3.2, 3.3, 4.1, 4.2, 4.3**
"""

import pytest
from hypothesis import given, strategies as st, settings
from services.confidence import ConfidenceEngine
from models.data_models import ConfidenceLevel, RiskTag

# Strategies
def similarity_scores_list():
    return st.lists(st.floats(min_value=0.0, max_value=1.0), min_size=1)


# Feature: syllabusguard, Property 12: Confidence Level Classification Correctness
@given(similarity_score=st.floats(min_value=0.0, max_value=1.0))
@settings(max_examples=100)
def test_property_12_confidence_classification_correctness(similarity_score):
    """
    Property 12: Confidence Level Classification Correctness
    
    For any average similarity score S:
    - If S >= 0.75, confidence level should be HIGH
    - If 0.5 <= S < 0.75, confidence level should be MEDIUM
    - If S < 0.5, confidence level should be LOW
    
    **Validates: Requirements 3.1, 3.2, 3.3**
    """
    engine = ConfidenceEngine(high_threshold=0.75, medium_threshold=0.5)
    
    # Use a single score to control the average precisely
    result = engine.calculate_confidence([similarity_score])
    
    # Verify classification correctness
    if similarity_score >= 0.75:
        assert result.level == ConfidenceLevel.HIGH, \
            f"Score {similarity_score} >= 0.75 should be HIGH, got {result.level}"
        assert result.average_similarity == similarity_score
    elif similarity_score >= 0.5:
        assert result.level == ConfidenceLevel.MEDIUM, \
            f"Score {similarity_score} in [0.5, 0.75) should be MEDIUM, got {result.level}"
        assert result.average_similarity == similarity_score
    else:
        assert result.level == ConfidenceLevel.LOW, \
            f"Score {similarity_score} < 0.5 should be LOW, got {result.level}"
        assert result.average_similarity == similarity_score


# Feature: syllabusguard, Property 14: Risk Tag Mapping Correctness
@given(similarity_score=st.floats(min_value=0.0, max_value=1.0))
@settings(max_examples=100)
def test_property_14_risk_tag_mapping_correctness(similarity_score):
    """
    Property 14: Risk Tag Mapping Correctness
    
    For any confidence level:
    - HIGH confidence should map to SOURCE_BACKED risk tag
    - MEDIUM confidence should map to PARTIALLY_INFERRED risk tag
    - LOW confidence should map to OUTSIDE_SYLLABUS risk tag
    
    **Validates: Requirements 4.1, 4.2, 4.3**
    """
    engine = ConfidenceEngine(high_threshold=0.75, medium_threshold=0.5)
    
    # Calculate confidence to get the level
    result = engine.calculate_confidence([similarity_score])
    
    # Verify risk tag mapping correctness
    if result.level == ConfidenceLevel.HIGH:
        assert result.risk_tag == RiskTag.SOURCE_BACKED, \
            f"HIGH confidence should map to SOURCE_BACKED, got {result.risk_tag}"
    elif result.level == ConfidenceLevel.MEDIUM:
        assert result.risk_tag == RiskTag.PARTIALLY_INFERRED, \
            f"MEDIUM confidence should map to PARTIALLY_INFERRED, got {result.risk_tag}"
    else:  # LOW
        assert result.risk_tag == RiskTag.OUTSIDE_SYLLABUS, \
            f"LOW confidence should map to OUTSIDE_SYLLABUS, got {result.risk_tag}"


@given(scores=similarity_scores_list())
@settings(max_examples=100)
def test_confidence_level_monotonicity(scores):
    """
    Property: Higher average similarity should result in equal or higher confidence level
    (Monotonicity check across thresholds)
    """
    engine = ConfidenceEngine(high_threshold=0.8, medium_threshold=0.5)
    
    # Calculate average manually
    avg = sum(scores) / len(scores)
    
    result = engine.calculate_confidence(scores)
    
    # Check thresholds match
    if avg >= 0.8:
        assert result.level == ConfidenceLevel.HIGH
        assert result.risk_tag == RiskTag.SOURCE_BACKED
    elif avg >= 0.5:
        assert result.level == ConfidenceLevel.MEDIUM
        assert result.risk_tag == RiskTag.PARTIALLY_INFERRED
    else:
        assert result.level == ConfidenceLevel.LOW
        assert result.risk_tag == RiskTag.OUTSIDE_SYLLABUS

@given(scores=similarity_scores_list(), strict_mode=st.booleans())
@settings(max_examples=100)
def test_refusal_logic_properties(scores, strict_mode):
    """
    Property: Refusal logic should consistently block based on confidence and mode.
    - Low confidence -> Always refuse
    - Medium confidence -> Refuse if strict_mode is True
    - High confidence -> Never refuse (unless some other condition, but here never)
    """
    engine = ConfidenceEngine(high_threshold=0.8, medium_threshold=0.5)
    confidence = engine.calculate_confidence(scores)
    
    should_refuse, reason = engine.should_refuse(confidence, strict_mode)
    
    if confidence.level == ConfidenceLevel.LOW:
        assert should_refuse is True
        assert reason is not None
    elif confidence.level == ConfidenceLevel.MEDIUM:
        # In strict mode, medium is refused. In normal mode, it's allowed.
        if strict_mode:
            assert should_refuse is True
        else:
            assert should_refuse is False
    elif confidence.level == ConfidenceLevel.HIGH:
        assert should_refuse is False
        assert reason is None


# Feature: syllabusguard, Property 13: Low Confidence Refusal
@given(similarity_score=st.floats(min_value=0.0, max_value=0.49999))
@settings(max_examples=100)
def test_property_13_low_confidence_refusal(similarity_score):
    """
    Property 13: Low Confidence Refusal
    
    For any question with LOW confidence level, the system should refuse to answer
    and set the refused flag to true.
    
    **Validates: Requirements 3.4**
    """
    engine = ConfidenceEngine(high_threshold=0.75, medium_threshold=0.5)
    
    # Calculate confidence with a score that will be LOW
    confidence = engine.calculate_confidence([similarity_score])
    
    # Verify it's LOW confidence
    assert confidence.level == ConfidenceLevel.LOW, \
        f"Score {similarity_score} < 0.5 should result in LOW confidence"
    
    # Test refusal in both modes
    for strict_mode in [False, True]:
        should_refuse, reason = engine.should_refuse(confidence, strict_mode)
        
        assert should_refuse is True, \
            f"LOW confidence should always refuse (strict_mode={strict_mode})"
        assert reason is not None, \
            f"LOW confidence refusal should include a reason (strict_mode={strict_mode})"
        assert len(reason) > 0, \
            "Refusal reason should not be empty"


# Feature: syllabusguard, Property 26: Strict Mode Refusal Behavior
@given(similarity_score=st.floats(min_value=0.0, max_value=0.74999))
@settings(max_examples=100)
def test_property_26_strict_mode_refusal_behavior(similarity_score):
    """
    Property 26: Strict Mode Refusal Behavior
    
    For any question in strict mode, if confidence level is not HIGH,
    the system should refuse to answer.
    
    **Validates: Requirements 11.1**
    """
    engine = ConfidenceEngine(high_threshold=0.75, medium_threshold=0.5)
    
    # Calculate confidence with a score that will NOT be HIGH
    confidence = engine.calculate_confidence([similarity_score])
    
    # Verify it's not HIGH confidence
    assert confidence.level != ConfidenceLevel.HIGH, \
        f"Score {similarity_score} < 0.75 should not result in HIGH confidence"
    
    # Test strict mode refusal
    should_refuse, reason = engine.should_refuse(confidence, strict_mode=True)
    
    assert should_refuse is True, \
        f"Strict mode should refuse non-HIGH confidence (level={confidence.level})"
    assert reason is not None, \
        "Strict mode refusal should include a reason"


# Feature: syllabusguard, Property 27: Strict Mode Guidance Inclusion
@given(similarity_score=st.floats(min_value=0.0, max_value=0.74999))
@settings(max_examples=100)
def test_property_27_strict_mode_guidance_inclusion(similarity_score):
    """
    Property 27: Strict Mode Guidance Inclusion
    
    For any refusal in strict mode, the refusal message should include
    guidance on rephrasing the question.
    
    **Validates: Requirements 11.2**
    """
    engine = ConfidenceEngine(high_threshold=0.75, medium_threshold=0.5)
    
    # Calculate confidence with a score that will NOT be HIGH
    confidence = engine.calculate_confidence([similarity_score])
    
    # Test strict mode refusal
    should_refuse, reason = engine.should_refuse(confidence, strict_mode=True)
    
    assert should_refuse is True, "Should refuse in strict mode for non-HIGH confidence"
    assert reason is not None, "Should have a refusal reason"
    
    # Check that the reason includes guidance keywords
    # The guidance can be either:
    # - For MEDIUM: "try rephrasing", "more specific", "reference specific topics"
    # - For LOW: "ensure your question relates to topics", "covered in the syllabus"
    reason_lower = reason.lower()
    has_guidance = any(keyword in reason_lower for keyword in [
        'rephras', 'try', 'specific', 'improve', 'better', 'ensure', 'relates to topics'
    ])
    
    assert has_guidance, \
        f"Strict mode refusal should include guidance on rephrasing. Got: {reason}"


# Feature: syllabusguard, Property 28: Normal Mode Medium Confidence Handling
@given(similarity_score=st.floats(min_value=0.5, max_value=0.74999))
@settings(max_examples=100)
def test_property_28_normal_mode_medium_confidence_handling(similarity_score):
    """
    Property 28: Normal Mode Medium Confidence Handling
    
    For any question with MEDIUM confidence when strict mode is disabled,
    the system should provide an answer (not refuse).
    
    **Validates: Requirements 11.3**
    """
    engine = ConfidenceEngine(high_threshold=0.75, medium_threshold=0.5)
    
    # Calculate confidence with a score that will be MEDIUM
    confidence = engine.calculate_confidence([similarity_score])
    
    # Verify it's MEDIUM confidence
    assert confidence.level == ConfidenceLevel.MEDIUM, \
        f"Score {similarity_score} in [0.5, 0.75) should result in MEDIUM confidence"
    
    # Test normal mode (strict_mode=False)
    should_refuse, reason = engine.should_refuse(confidence, strict_mode=False)
    
    assert should_refuse is False, \
        "Normal mode should NOT refuse MEDIUM confidence questions"
    assert reason is None, \
        "Normal mode MEDIUM confidence should not have a refusal reason"

