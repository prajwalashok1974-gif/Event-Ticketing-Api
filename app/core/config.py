from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Event Ticketing API"
    environment: str = "development"
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/event_ticketing"
    redis_url: str | None = "redis://localhost:6379/0"
    jwt_secret_key: SecretStr = SecretStr("development-only-change-me")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=30, gt=0)
    rate_limit_requests: int = Field(default=60, gt=0)
    rate_limit_window_seconds: int = Field(default=60, gt=0)
    rate_limit_bypass: bool = False

    @model_validator(mode="after")
    def require_production_secret(self) -> "Settings":
        if (
            self.environment.lower() == "production"
            and len(self.jwt_secret_key.get_secret_value()) < 32
        ):
            raise ValueError("JWT_SECRET_KEY must contain at least 32 characters in production.")
        return self


settings = Settings()