from fastapi import APIRouter

from app.services.privacy import delete_all_user_data

router = APIRouter(tags=["Privacy"])


@router.delete("/data")
def delete_all_data_endpoint() -> dict:
    """Clear all stored applications, status history, analyses, candidate files, and Qdrant collections."""
    summary = delete_all_user_data()
    return {
        "success": True,
        "cleared": summary,
    }
