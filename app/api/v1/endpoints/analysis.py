from fastapi import APIRouter

from app.schemas.text_analysis import AnalysisRequest, AnalysisResponse, SimilarityMatch
from app.services.gemini_service import gemini_service
from app.services.vector_service import vector_service

router = APIRouter()


@router.post("/analyze", response_model=AnalysisResponse)
async def analyze_complaint(request: AnalysisRequest):
    metadata = await gemini_service.extract_metadata(request.raw_text)
    embedding = await gemini_service.generate_embedding(request.raw_text)
    matches = vector_service.search_similar_complaints(embedding["vector"])
    return AnalysisResponse(
        metadata=metadata.model_dump(),
        embedding_model=embedding["embedding_model"],
        embedding_dimensions=len(embedding["vector"]),
        matches=[SimilarityMatch(**match) for match in matches],
        used_fallback=(
            gemini_service.last_extraction_used_fallback
            or gemini_service.last_embedding_used_fallback
        ),
        provider=gemini_service.provider,
    )