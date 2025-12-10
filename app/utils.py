# app/utils.py
from typing import Dict

def dummy_predict(text: str) -> Dict:
    """
    Very simple placeholder predictor:
    - If text contains keyword 'good' -> POSITIVE
    - Else -> NEGATIVE
    """
    lower = text.lower()
    label = "POSITIVE" if "good" in lower or "great" in lower or "love" in lower else "NEGATIVE"
    score = 0.95 if label == "POSITIVE" else 0.65
    return {"label": label, "score": score, "length": len(text)}
