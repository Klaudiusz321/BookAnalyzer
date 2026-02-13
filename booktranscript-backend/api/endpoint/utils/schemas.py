from typing import List, Optional, Dict
from pydantic import BaseModel, Field

class Keyword(BaseModel):
    token: str
    weight: float

class PageBest(BaseModel):
    page: int
    best_sentence: Optional[str] = None
    score: Optional[float] = None
    token_count: Optional[int] = None
    char_count: Optional[int] = None

class AnalyzeResult(BaseModel):
    filename: str
    page_count: int
    keywords: List[Keyword]
    pages: List[PageBest]

class ChatPayload(BaseModel):
    book_id: str
    query: str
    top_k: int = Field(default=8, ge=1, le=50)
    neighbors: int = Field(default=1, ge=0, le=5)
    expand_with_keywords: bool = True