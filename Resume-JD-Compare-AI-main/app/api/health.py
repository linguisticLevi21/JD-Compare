from fastapi import APIRouter

from app.core.config import get_settings
from app.db.sqlite import check_db_health
from app.rag.vector_store import check_qdrant_health
from app.schemas.api import HealthResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Return service health and non-secret runtime configuration."""
    settings = get_settings()
    return HealthResponse(
        status="healthy",
        llm_model=settings.LLM_MODEL,
        llm_base_url=settings.LLM_BASE_URL,
        qdrant_mode=settings.qdrant_mode,
        qdrant_ready=check_qdrant_health(),
        sqlite_ready=check_db_health(),
    )
