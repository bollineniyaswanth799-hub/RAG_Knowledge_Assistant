"""Health, backend status, and index statistics routes."""

import logging

from fastapi import APIRouter, Depends, HTTPException, Request

from api.dependencies import get_api_vector_store
from api.schemas import HealthResponse, StatsResponse, StatusResponse
from config.settings import settings
from vectorstore.chroma_store import get_index_statistics

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["status"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse()


@router.get("/status", response_model=StatusResponse)
def status(
    request: Request,
    vector_store=Depends(get_api_vector_store),
) -> StatusResponse:
    try:
        vector_store.get(limit=1, include=["metadatas"])
        vector_status = "ready"
    except Exception:
        logger.exception("Could not read ChromaDB status.")
        vector_status = "unavailable"
    gemini_status = getattr(
        request.app.state,
        "gemini_status",
        "configured" if settings.gemini_api_key else "needs_setup",
    )
    return StatusResponse(
        gemini_configured=bool(settings.gemini_api_key),
        gemini_status=gemini_status,
        tavily_configured=bool(getattr(settings, "tavily_api_key", "")),
        vector_database_status=vector_status,
    )


@router.get("/stats", response_model=StatsResponse)
def stats(vector_store=Depends(get_api_vector_store)) -> StatsResponse:
    try:
        return StatsResponse(**get_index_statistics(vector_store))
    except Exception as exc:
        logger.exception("Could not retrieve ChromaDB index statistics.")
        raise HTTPException(
            status_code=503,
            detail="The vector database statistics are temporarily unavailable.",
        ) from exc
