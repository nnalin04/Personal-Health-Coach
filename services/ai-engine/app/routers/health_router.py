import asyncio
from fastapi import APIRouter
from app.schemas.health import AnalyzeHealthRequest, AnalyzeHealthResponse
from app.services.recommendation_service import RecommendationService

router = APIRouter()
recommendation_service = RecommendationService()


@router.post("/analyze-health", response_model=AnalyzeHealthResponse)
async def analyze_health(payload: AnalyzeHealthRequest) -> AnalyzeHealthResponse:
    return await asyncio.to_thread(recommendation_service.analyze_health, payload.summary)
