from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "MEDHOS"
    app_env: str = "development"
    api_v1_prefix: str = "/api/v1"
    secret_key: str = Field(
        default="medhos-development-secret-change-before-production", min_length=32
    )
    database_url: str = (
        "postgresql+asyncpg://medhos:medhos_dev_password@localhost:5432/medhos"
    )
    platform_admin_emails: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def platform_admin_email_set(self) -> set[str]:
        """Return the explicitly configured platform-admin email allowlist."""
        return {
            email.strip().lower()
            for email in self.platform_admin_emails.split(",")
            if email.strip()
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
