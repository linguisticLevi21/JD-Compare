from openai import APIConnectionError, APITimeoutError, OpenAI

from app.core.config import get_settings


class LLMTimeoutError(TimeoutError):
    """Raised when the upstream LLM provider times out."""


def get_llm_client() -> OpenAI:
    """Create an OpenAI-compatible LLM client (defaulting to Groq)."""
    settings = get_settings()
    if not settings.GROQ_API_KEY:
        raise ValueError(
            "GROQ_API_KEY is missing. Set it in .env or environment variables."
        )
    return OpenAI(
        api_key=settings.GROQ_API_KEY,
        base_url=settings.LLM_BASE_URL,
        timeout=settings.LLM_TIMEOUT_SECONDS,
    )


def get_llm_model() -> str:
    """Return the configured LLM model identifier."""
    return get_settings().LLM_MODEL


__all__ = ["APIConnectionError", "APITimeoutError", "LLMTimeoutError", "get_llm_client", "get_llm_model"]
