from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Infra
    database_url: str = Field(..., alias="DATABASE_URL")
    redis_url: str = Field(..., alias="REDIS_URL")
    elasticsearch_url: str | None = Field(None, alias="ELASTICSEARCH_URL")

    # JWT
    jwt_secret: str = Field(..., alias="JWT_SECRET")
    jwt_refresh_secret: str = Field(..., alias="JWT_REFRESH_SECRET")
    access_token_expire_minutes: int = Field(15, alias="ACCESS_TOKEN_EXPIRE_MINUTES")
    refresh_token_expire_days: int = Field(30, alias="REFRESH_TOKEN_EXPIRE_DAYS")
    jwt_issuer: str = Field("bekind", alias="JWT_ISSUER")

    # OTP
    otp_ttl_seconds: int = Field(60, alias="OTP_TTL_SECONDS")
    otp_lockout_after: int = Field(3, alias="OTP_LOCKOUT_AFTER")
    otp_lockout_seconds: int = Field(600, alias="OTP_LOCKOUT_SECONDS")
    otp_delivery_mode: str = Field("console", alias="OTP_DELIVERY_MODE")

    # Optional Twilio
    twilio_enabled: bool = Field(False, alias="TWILIO_ENABLED")
    twilio_account_sid: str = Field("", alias="TWILIO_ACCOUNT_SID")
    twilio_auth_token: str = Field("", alias="TWILIO_AUTH_TOKEN")
    twilio_from_number: str = Field("", alias="TWILIO_FROM_NUMBER")

    # API / Cross-cutting
    # Treat as CSV string because pydantic-settings expects JSON for list types.
    cors_origins_csv: str = Field(default="", alias="CORS_ORIGINS")
    log_level: str = Field("INFO", alias="LOG_LEVEL")

    @property
    def cors_origins(self) -> List[str]:
        if not self.cors_origins_csv:
            return []
        return [p.strip() for p in self.cors_origins_csv.split(",") if p.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

