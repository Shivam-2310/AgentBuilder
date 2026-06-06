import os
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "Agent Builder"
    APP_VERSION: str = "0.1.0"

    # Database — absolute path so it works regardless of CWD
    _DEFAULT_DB_PATH: str = str(Path(__file__).resolve().parent.parent / "agent_builder.db")
    DATABASE_URL: str = f"sqlite+aiosqlite:///{_DEFAULT_DB_PATH}"
    
    # JWT
    SECRET_KEY: str = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production-abcdef123456")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # CORS
    FRONTEND_URL: str = "http://localhost:5173"


settings = Settings()
