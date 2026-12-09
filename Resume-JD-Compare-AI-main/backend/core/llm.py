import os

from dotenv import load_dotenv
from groq import Groq

DEFAULT_GROQ_MODEL = "openai/gpt-oss-20b"


def get_groq_client() -> Groq:
    """Create a Groq client on demand using the configured API key."""
    if not os.getenv("GROQ_API_KEY"):
        load_dotenv(override=True)
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError(
            "GROQ_API_KEY is missing. Set it in .env or enter it in the sidebar."
        )
    return Groq(api_key=api_key)


def get_groq_model() -> str:
    """Return the configured Groq model name, falling back to the default."""
    load_dotenv()
    return os.getenv("GROQ_MODEL") or DEFAULT_GROQ_MODEL
