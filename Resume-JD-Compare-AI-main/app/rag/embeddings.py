import os
from pathlib import Path

MODEL_NAME = os.getenv("EMBEDDING_MODEL", "minishlab/potion-base-8M")
TARGET_DIM = 384

_model = None


def _to_target_dim(vector) -> list[float]:
    values = vector.tolist()
    if len(values) < TARGET_DIM:
        values.extend([0.0] * (TARGET_DIM - len(values)))
    elif len(values) > TARGET_DIM:
        values = values[:TARGET_DIM]
    return values


def get_embedding_model():
    """Load the lightweight embedding model lazily once and reuse it."""
    global _model

    if _model is None:
        from fastembed import TextEmbedding

        cache_dir = os.getenv("FASTEMBED_CACHE_PATH") or None
        if MODEL_NAME.startswith("minishlab/"):
            init_kwargs = {
                "cache_dir": cache_dir,
                "mmap": True,
            }
        else:
            init_kwargs = {
                "cache_dir": cache_dir,
                "threads": 1,
                "providers": ["CPUExecutionProvider"],
                "enable_cpu_mem_arena": False,
            }

        if cache_dir and Path(cache_dir).exists() and any(Path(cache_dir).iterdir()):
            try:
                _model = TextEmbedding(MODEL_NAME, local_files_only=True, **init_kwargs)
            except Exception:
                _model = TextEmbedding(MODEL_NAME, **init_kwargs)
        else:
            _model = TextEmbedding(MODEL_NAME, **init_kwargs)

    return _model


def generate_embedding(text: str) -> list[float]:
    """Convert one text into a 384-d normalized vector."""
    if not text or not text.strip():
        raise ValueError("Cannot generate embedding for empty text.")

    model = get_embedding_model()
    vector = next(model.embed([text]))
    return _to_target_dim(vector)


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """Convert multiple text chunks into 384-d normalized vectors."""
    if not texts:
        return []

    model = get_embedding_model()
    return [_to_target_dim(vec) for vec in model.embed(texts)]
