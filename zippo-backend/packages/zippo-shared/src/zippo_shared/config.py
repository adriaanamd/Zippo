"""Application configuration via environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed runtime configuration for the ZIPPO API and worker processes."""

    model_config = SettingsConfigDict(
        env_prefix="ZIPPO_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "ZIPPO API"
    app_env: Literal["development", "test", "staging", "production"] = "development"
    service_name: str = "zippo-api"
    service_mode: Literal["migrate", "core", "mobility", "worker"] = "core"
    debug: bool = False
    timezone: str = "Asia/Manila"

    # Database: PostgreSQL is the sole production datastore (PRD 9.3).
    database_url: str = "postgresql+psycopg://zippo:zippo@localhost:5432/zippo"
    database_echo: bool = False
    db_search_path: str | None = None
    enable_postgres_rls: bool = True

    # Inter-service communication (microservice mode)
    core_service_url: str | None = None
    mobility_service_url: str | None = None
    internal_service_key: str = Field(default="dev-internal-service-key-change-me!", repr=False)
    internal_http_timeout_seconds: float = 10.0
    worker_poll_interval_seconds: float = 2.0
    worker_sweep_every_ticks: int = 8

    # Auth & sessions (PRD 7.1)
    api_key: str = Field(default="zippo-dev-api-key")
    require_api_key: bool = True
    jwt_secret_key: str = Field(default="dev-only-change-me-in-production-32bytes!")
    jwt_algorithm: str = "HS256"
    access_token_ttl_seconds: int = 900  # 15 min
    refresh_token_ttl_seconds: int = 60 * 60 * 24 * 14  # 14 days
    cookie_secure: bool = False
    otp_ttl_seconds: int = 300

    # COD & Money defaults in centavos (PRD 7.5, 8)
    default_service_fee_centavos: int = 1500  # PHP 15.00
    default_prepay_stop_fee_centavos: int = 3500  # PHP 35.00
    default_new_buyer_cod_cap_centavos: int = 150000  # PHP 1,500.00
    default_rider_cash_cap_centavos: int = 500000  # PHP 5,000.00
    default_commission_bps: int = 1200  # 12.00%

    # Dispatch & Intelligence defaults (PRD 7.4)
    rider_offer_timeout_seconds: int = 45
    vendor_accept_timeout_seconds: int = 300
    late_risk_slack_threshold_seconds: int = 600
    m2_exploration_epsilon: float = 0.10
    osrm_base_url: str | None = None
    uploads_dir: str = "uploads"
    s3_enabled: bool = False
    s3_bucket: str | None = None
    s3_region: str = "ap-southeast-1"
    s3_access_key_id: str | None = Field(default=None, repr=False)
    s3_secret_access_key: str | None = Field(default=None, repr=False)

    # CORS
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        """Reject demo credentials and unsafe cookie/auth settings in production."""
        if self.s3_enabled:
            if not self.s3_bucket or "replace" in self.s3_bucket.lower():
                raise ValueError("ZIPPO_S3_BUCKET is required when ZIPPO_S3_ENABLED is true")
            if (
                not self.s3_access_key_id
                or not self.s3_secret_access_key
                or "replace" in self.s3_access_key_id.lower()
                or "replace" in self.s3_secret_access_key.lower()
            ):
                raise ValueError(
                    "Set fresh ZIPPO_S3_ACCESS_KEY_ID and ZIPPO_S3_SECRET_ACCESS_KEY values "
                    "when ZIPPO_S3_ENABLED is true"
                )

        if self.app_env != "production":
            return self

        for setting_name, secret in (
            ("ZIPPO_API_KEY", self.api_key),
            ("ZIPPO_JWT_SECRET_KEY", self.jwt_secret_key),
        ):
            if len(secret) < 32 or "replace" in secret.lower():
                raise ValueError(
                    f"{setting_name} must be a fresh secret with at least 32 characters"
                )

        if self.service_mode in {"core", "mobility", "worker"} and (
            len(self.internal_service_key) < 32 or "replace" in self.internal_service_key.lower()
        ):
            raise ValueError(
                "ZIPPO_INTERNAL_SERVICE_KEY must be a fresh secret with at least 32 characters "
                "in production microservice mode"
            )

        if not self.cookie_secure:
            raise ValueError("ZIPPO_COOKIE_SECURE must be true in production")
        if not self.require_api_key:
            raise ValueError("ZIPPO_REQUIRE_API_KEY must be true in production")
        if self.debug:
            raise ValueError("ZIPPO_DEBUG must be false in production")
        return self


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
