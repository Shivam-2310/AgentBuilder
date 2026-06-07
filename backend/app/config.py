import os
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "Agent Builder"
    APP_VERSION: str = "0.1.0"

    # Database
    _DEFAULT_DB_PATH: str = str(Path(__file__).resolve().parent.parent / "agent_builder.db")
    DATABASE_URL: str = f"sqlite+aiosqlite:///{_DEFAULT_DB_PATH}"

    # JWT
    SECRET_KEY: str = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production-abcdef123456")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # CORS
    FRONTEND_URL: str = "http://localhost:5173"

    # LLM Providers
    DEEPSEEK_API_KEY: str = os.environ.get("DEEPSEEK_API_KEY", "")
    OPENAI_API_KEY: str = os.environ.get("OPENAI_API_KEY", "")

    # Storage paths
    UPLOADS_DIR: str = str(Path(__file__).resolve().parent.parent / "uploads")
    CHROMA_DATA_DIR: str = str(Path(__file__).resolve().parent.parent / "chroma_data")
    AGENTS_DB_DIR: str = str(Path(__file__).resolve().parent.parent / "agents_db")

    # Build
    MAX_BUILD_RETRIES: int = 3
    BUILD_TIMEOUT_SECONDS: int = 600

    # Rate limiting
    RATE_LIMIT_PER_MINUTE: int = 60

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
