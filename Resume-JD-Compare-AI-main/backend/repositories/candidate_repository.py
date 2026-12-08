
import json
import uuid
from pathlib import Path

DATA_DIR = Path("data/candidates")


def validate_candidate_id(candidate_id: str) -> str:
    """Validate and normalize a candidate UUID."""
    try:
        return str(uuid.UUID(candidate_id))
    except (ValueError, TypeError, AttributeError):
        raise ValueError("Invalid candidate ID. A valid UUID is required.")


def save_candidate_profile(
    candidate_id: str,
    candidate_profile: dict,
) -> None:
    candidate_id = validate_candidate_id(candidate_id)

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    file_path = DATA_DIR / f"{candidate_id}.json"

    file_path.write_text(
        json.dumps(candidate_profile, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def get_candidate_profile(candidate_id: str) -> dict | None:
    candidate_id = validate_candidate_id(candidate_id)

    file_path = DATA_DIR / f"{candidate_id}.json"

    if not file_path.exists():
        return None

    return json.loads(
        file_path.read_text(encoding="utf-8")
    )
