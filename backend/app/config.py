from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent   # backend/


class Settings(BaseSettings):
    database_url: str
    private_key_path: Path = BASE_DIR / "keys" / "private.pem"
    public_key_path: Path = BASE_DIR / "keys" / "public.pem"
    max_file_size_mb: int = 10

    model_config = SettingsConfigDict(
        env_file=BASE_DIR.parent / ".env",   # repo-root .env
        extra="ignore",                      # ignore the POSTGRES_* variables
    )


settings = Settings()
