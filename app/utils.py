# app/utils.py
import os
import requests
from typing import Dict, Any

HF_API_URL = os.getenv("HF_API_URL")
HF_API_TOKEN = os.getenv("HF_API_TOKEN")

def hf_predict(text: str) -> Dict[str, Any]:
    """
    Call Hugging Face Inference API and return normalized prediction dict:
    { "label": "...", "score": 0.XX, "length": <int> }
    """
    if not HF_API_URL or not HF_API_TOKEN:
        raise RuntimeError("Missing HF_API_URL or HF_API_TOKEN in environment")

    headers = {"Authorization": f"Bearer {HF_API_TOKEN}"}
    payload = {"inputs": text}

    # timeout to avoid hanging
    resp = requests.post(HF_API_URL, json=payload, headers=headers, timeout=20)
    resp.raise_for_status()
    data = resp.json()

    # standard HF sentiment returns list like [{"label":"POSITIVE","score":0.99},...]
    if isinstance(data, list) and data:
        top = data[0]
        return {
            "label": top.get("label"),
            "score": float(top.get("score", 0.0)),
            "length": len(text),
        }

    # fallback safe response
    return {"label": "UNKNOWN", "score": 0.0, "length": len(text)}
