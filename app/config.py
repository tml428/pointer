from typing import Optional
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    ENVIRONMENT: str = "development"
    DATABASE_URL: str
    DATABASE_URL_UNPOOLED: Optional[str] = None

    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str

    RESEND_API_KEY: str
    EMAIL_FROM: str = "Flight Deals <onboarding@resend.dev>"

    @field_validator("DATABASE_URL", "DATABASE_URL_UNPOOLED")
    @classmethod
    def ensure_psycopg2_scheme(cls, v: Optional[str]) -> Optional[str]:
        if v and v.startswith("postgresql://"):
            return v.replace("postgresql://", "postgresql+psycopg2://", 1)
        return v

    @property
    def MIGRATION_DATABASE_URL(self) -> str:
        return self.DATABASE_URL_UNPOOLED or self.DATABASE_URL

settings = Settings()