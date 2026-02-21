
import logging
import os
from typing import Optional, Tuple
from dataclasses import dataclass

try:
    import google.generativeai as genai
except ImportError:
    genai = None

logger = logging.getLogger(__name__)

@dataclass
class ContradictionResult:
    has_contradiction: bool
    explanation: Optional[str] = None
    confidence: float = 0.0

class ContradictionDetector:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if self.api_key and genai:
            genai.configure(api_key=self.api_key)
            
    def detect_contradiction(self, text_a: str, text_b: str) -> ContradictionResult:
        """
        Detect if text_a and text_b contradict each other using Gemini.
        """
        if not genai:
            return ContradictionResult(False, "GenAI not available")
            
        prompt = (
            "Analyze the following two statements for logical contradictions.\n\n"
            f"Statement A: {text_a}\n"
            f"Statement B: {text_b}\n\n"
            "Do they contradict each other? Answer 'YES' or 'NO' followed by a brief explanation."
        )
        
        try:
            model = genai.GenerativeModel('gemini-1.5-flash')
            response = model.generate_content(prompt)
            text = response.text.strip()
            
            # Simple parsing
            has_contradiction = text.upper().startswith("YES")
            
            return ContradictionResult(
                has_contradiction=has_contradiction,
                explanation=text,
                confidence=1.0 if has_contradiction else 0.0 # Placeholder confidence
            )
            
        except Exception as e:
            logger.error(f"Contradiction detection failed: {str(e)}")
            return ContradictionResult(False, error=str(e))
