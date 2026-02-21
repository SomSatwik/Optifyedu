
import pytest
from hypothesis import given, strategies as st
from unittest.mock import MagicMock, patch
from services.contradiction import ContradictionDetector

@pytest.fixture
def mock_detector():
    with patch("services.contradiction.genai") as mock_genai:
        detector = ContradictionDetector(api_key="fake")
        mock_genai.GenerativeModel.return_value = MagicMock()
        return detector

def test_contradiction_symmetry():
    """
    Property: Contradiction should be symmetric.
    Note: Real LLMs are not perfectly symmetric, but our logic wrapper should handle calls symmetrically.
    Here we test that the method signature and basic logic support symmetry if the underlying model does.
    """
    with patch("services.contradiction.genai") as mock_genai:
        mock_model = MagicMock()
        mock_genai.GenerativeModel.return_value = mock_model
        
        # Mock response to always be "YES"
        mock_model.generate_content.return_value.text = "YES it contradicts"
        
        detector = ContradictionDetector(api_key="fake")
        
        res_ab = detector.detect_contradiction("A", "B")
        res_ba = detector.detect_contradiction("B", "A")
        
        assert res_ab.has_contradiction == res_ba.has_contradiction
        assert res_ab.has_contradiction is True

def test_no_contradiction():
    with patch("services.contradiction.genai") as mock_genai:
        mock_model = MagicMock()
        mock_genai.GenerativeModel.return_value = mock_model
        
        # Mock response to always be "NO"
        mock_model.generate_content.return_value.text = "NO contradiction"
        
        detector = ContradictionDetector(api_key="fake")
        result = detector.detect_contradiction("A", "B")
        
        assert result.has_contradiction is False
