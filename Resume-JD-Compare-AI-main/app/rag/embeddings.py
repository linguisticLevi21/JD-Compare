MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

_model = None


def get_embedding_model():
    """Load the lightweight ONNX embedding model lazily once and reuse it."""
    global _model

    if _model is None:
        from fastembed import TextEmbedding

        _model = TextEmbedding(MODEL_NAME)

    return _model


def generate_embedding(text: str) -> list[float]:
    """Convert one text into a 384-d normalized vector."""
    if not text or not text.strip():
        raise ValueError("Cannot generate embedding for empty text.")

    model = get_embedding_model()
    vector = next(model.embed([text]))
    return vector.tolist()


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """Convert multiple text chunks into 384-d normalized vectors."""
    if not texts:
        return []

    model = get_embedding_model()
    return [vec.tolist() for vec in model.embed(texts)]
