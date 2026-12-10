from urllib.parse import urlsplit

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    GROQ_API_KEY: str = ""
    LLM_BASE_URL: str = "https://api.groq.com/openai/v1"
    LLM_MODEL: str = "openai/gpt-oss-20b"
    LLM_TIMEOUT_SECONDS: float = 45.0

    QDRANT_PATH: str = "./qdrant_data"
    QDRANT_URL: str | None = None
    QDRANT_API_KEY: str | None = None

    FRONTEND_ORIGIN: str = "http://localhost:5173,http://127.0.0.1:5173"
    SQLITE_DB_PATH: str = "./data/resumepilot.db"

    MASTER_PROFILE_SIMILARITY_THRESHOLD: float = 0.25
    MASTER_PROFILE_TOP_K: int = 3

    MAX_UPLOAD_MB: int = 2
    MAX_JD_TEXT_LENGTH: int = 15_000
    RATE_LIMIT_PER_IP_PER_MINUTE: int = 10
    DAILY_GLOBAL_LLM_CAP: int = 200

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_MB * 1024 * 1024

    @property
    def cors_origins(self) -> list[str]:
        """Parse and normalize comma-separated CORS origins from FRONTEND_ORIGIN."""
        origins: list[str] = []
        for raw in self.FRONTEND_ORIGIN.split(","):
            item = raw.strip()
            if not item:
                continue
            if item == "*":
                origins.append(item)
                continue
            parsed = urlsplit(item)
            if parsed.scheme and parsed.netloc:
                origins.append(f"{parsed.scheme}://{parsed.netloc}")
            else:
                origins.append(item.rstrip("/"))
        return origins or ["http://localhost:5173"]

    @property
    def qdrant_mode(self) -> str:
        """Return whether Qdrant uses remote server URL or local disk storage."""
        if self.QDRANT_URL:
            return "cloud" if self.QDRANT_API_KEY else "server"
        return "local"


def get_settings() -> Settings:
    """Return a freshly resolved Settings instance."""
    return Settings()
