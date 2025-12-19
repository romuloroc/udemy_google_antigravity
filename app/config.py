from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    APP_ENV: str = "dev"
    APP_PORT: int = 8000
    SECRET_KEY: str = "supersecretkeyshouldbechanged"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 1 day

    # Cloudflare D1
    CF_ACCOUNT_ID: str
    CF_D1_DB_ID: str
    CF_D1_TOKEN: str

    # Redis
    REDIS_URL: str = "redis://redis:6379/0"

    # FMP
    FMP_API_KEY: str

    # Admin Defaults
    APP_ADMIN_MAIL: str = "admin@admin.com"
    APP_ADMIN_PASS: str = "admin123"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
