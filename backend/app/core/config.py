from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

_BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    SUPABASE_URL: Optional[str] = None
    SUPABASE_SERVICE_KEY: Optional[str] = None
    SUPABASE_ANON_KEY: Optional[str] = None

    JWT_SECRET: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    GPT2_MODEL_NAME: str = "gpt2"

    STORAGE_BACKEND: str = "local"
    LOCAL_DB_PATH: str = "data/local_db.json"

    # GROQ API SETTINGS
    GROQ_API_KEY: Optional[str] = None
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    GROQ_API_URL: str = "https://api.groq.com/openai/v1/chat/completions"

    # CRON / DB KEEP-ALIVE SETTINGS
    CRON_SECRET: Optional[str] = None
    ENABLE_INTERNAL_CRON: bool = True
    DB_PING_INTERVAL_SECONDS: int = 86400  # 24 hours (once daily)

    model_config = SettingsConfigDict(
        env_file=(".env", "backend/.env", str(_BASE_DIR / ".env")),
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()
