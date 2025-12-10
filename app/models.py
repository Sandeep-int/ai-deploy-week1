# app/models.py
from pydantic import BaseModel

class TextIn(BaseModel):
    text: str
