from typing import Any, Dict, List
from pydantic import BaseModel, Field


class AnalysisRequest(BaseModel):
    raw_text: str = Field(..., min_length=5)


class SimilarityMatch(BaseModel):
    complaint_id: str
    score: float
    payload: Dict[str, Any] = {}


class AnalysisResponse(BaseModel):
    metadata: Dict[str, Any]
    embedding_model: str
    embedding_dimensions: int
    matches: List[SimilarityMatch]
    used_fallback: bool
    provider: str
