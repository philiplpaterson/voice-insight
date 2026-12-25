"""
Core configuration settings.
"""

import secrets
from pathlib import Path
from typing import Literal

from pydantic import PostgresDsn, computed_field
from pydantic_core import MultiHostUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""
    
    model_config = SettingsConfigDict(
        env_file="../.env", # to use top level .env file above ./backend/
        env_ignore_empty=True,
        extra="ignore",
    )
    
    # API Configuration
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = secrets.token_urlsafe(32)
    ENVIRONMENT: Literal["local", "staging", "production"] = "local"
    
    PROJECT_NAME: str = "VoiceInsight"
    
    # Database
    POSTGRES_SERVER: str
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str = ""
    
    @computed_field  # type: ignore[prop-decorator]
    @property
    def SQLALCHEMY_DATABASE_URI(self) -> PostgresDsn:
        return MultiHostUrl.build(
            scheme="postgresql+asyncpg",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD,
            host=self.POSTGRES_SERVER,
            port=self.POSTGRES_PORT,
            path=self.POSTGRES_DB,
        )
    
    # File Upload
    MAX_UPLOAD_SIZE: int = 100 * 1024 * 1024  # 100MB
    ALLOWED_AUDIO_EXTENSIONS: set[str] = {".mp3", ".wav", ".m4a", ".ogg", ".flac"}
    
    LOCAL_UPLOAD_DIR: str = "./uploads"
    DOCKER_UPLOAD_DIR: str = "/app/uploads"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def UPLOAD_PATH(self) -> Path:
        """Get upload directory as absolute Path, create if doesn't exist."""
        # Check if running in Docker (the Docker volume mount point exists)
        docker_path = Path(self.DOCKER_UPLOAD_DIR)
        if docker_path.exists() or docker_path.parent.exists():
            docker_path.mkdir(parents=True, exist_ok=True)
            return docker_path

        # Local development - resolve to absolute path
        local_path = Path(self.LOCAL_UPLOAD_DIR).resolve()
        local_path.mkdir(parents=True, exist_ok=True)
        return local_path
    
    # CORS
    BACKEND_CORS_ORIGINS: list[str] = ["http://localhost", "http://localhost:5173"]

    DEBUG: bool = False

    # Redis
    REDIS_URL: str = "redis://localhost:6379"

    # OpenAI
    OPENAI_API_KEY: str = ""

    # AssemblyAI (for transcription with speaker diarization)
    ASSEMBLYAI_API_KEY: str = ""

    # LLM Settings
    LLM_MODEL: str = "gpt-4o-mini"  # Model for analysis


settings = Settings()  # type: ignore
