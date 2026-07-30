from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ENVS_DIR = Path(__file__).resolve().parents[3] / "envs"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENVS_DIR / "backend.env", env_file_encoding="utf-8")

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5433/toeic"

    jwt_secret_key: str = "change-me"
    jwt_algorithm: str = "HS256"
    access_token_ttl_seconds: int = 15 * 60
    refresh_token_ttl_seconds: int = 30 * 24 * 60 * 60

    refresh_token_cookie_name: str = "refresh_token"
    refresh_token_cookie_path: str = "/api/auth"
    refresh_token_cookie_secure: bool = True

    static_dir: Path = Path("../.static")
    static_url: str = "/static"

    media_dir: Path = Path("../.media")
    media_url: str = "/media"

    cors_allow_origins: list[str] = ["http://localhost:3000"]

    gemini_api_key: str = ""
    openai_api_key: str = ""

    extract_provider: str = "gemini"
    extract_model: str = "gemini-2.5-flash"


settings = Settings()
