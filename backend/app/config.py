from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = "sqlite:///./data/escuta.db"
    data_dir: Path = Path("data")
    artifacts_dir: Path = Path("artifacts")
    model_root: Path | None = None
    storage_backend: str = "local"
    s3_endpoint: str = "http://localhost:9000"
    s3_access_key: str = "escuta-local"
    s3_secret_key: str = "escuta-development-only"
    s3_bucket: str = "escuta-audio"
    s3_region: str = "us-east-1"
    cors_origins: str = "http://localhost:8081,http://localhost:19006"
    max_upload_mb: int = 20
    max_duration_seconds: int = 60
    retention_days: int = 7
    requests_per_minute: int = 60
    max_pending_jobs: int = 8
    production: bool = False
    xeno_canto_key: str = ""
    freesound_key: str = ""
    freesound_commercial_permission: bool = False
    user_agent: str = "Escuta/0.1 (bioacoustic research; local development)"

    @property
    def model_dir(self) -> Path:
        return self.model_root or self.data_dir / "models"


@lru_cache
def get_settings() -> Settings:
    return Settings()
