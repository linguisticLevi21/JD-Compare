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

    QDRANT_PATH: str = "./qdrant_data"
    QDRANT_URL: str | None = None
    QDRANT_API_KEY: str | None = None

    FRONTEND_ORIGIN: str = "http://localhost:5173"
    SQLITE_DB_PATH: str = "./data/resumepilot.db"

    @property
    def cors_origins(self) -> list[str]:
        """Parse comma-separated CORS origins from FRONTEND_ORIGIN."""
        origins = [
            origin.strip()
            for origin in self.FRONTEND_ORIGIN.split(",")
            if origin.strip()
        ]
        return origins or ["http://localhost:5173"]

    @property
    def qdrant_mode(self) -> str:
        """Return whether Qdrant uses cloud credentials or local disk storage."""
        if self.QDRANT_URL and self.QDRANT_API_KEY:
            return "cloud"
        return "local"


def get_settings() -> Settings:
    """Return a freshly resolved Settings instance."""
    return Settings()
