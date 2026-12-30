import enum
import os
from pathlib import Path
from tempfile import gettempdir
from typing import Literal, Optional
from urllib.parse import urlsplit

from pydantic import Field
from pydantic_settings import BaseSettings
from yarl import URL

TEMP_DIR = Path(gettempdir())

# Environments allowed to run on the built-in local development values.
DEVELOPMENT_ENVIRONMENTS = frozenset({"dev", "pytest"})
DEVELOPMENT_ONLY_VALUE = "development_only"
S3_ACCESS_KEY_PLACEHOLDER = "s3_access_key"


class DevelopmentConfigurationError(RuntimeError):
    """A deployed environment is configured with development values."""


class LogLevel(str, enum.Enum):  # noqa: WPS600
    """Possible log levels."""

    NOTSET = "NOTSET"
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    FATAL = "FATAL"


def _is_https_url(value: str) -> bool:
    """An https URL that names a host. ``https://`` alone, or followed only
    by a port or a path, is not one."""
    try:
        parts = urlsplit(value or "")
        # Parsed only when read: raises for a port that is not a number or is
        # out of range.
        parts.port
    except ValueError:
        return False
    return parts.scheme == "https" and bool(parts.hostname)


class Settings(BaseSettings):
    """
    Application settings.

    These parameters can be configured
    with environment variables.
    """

    host: str = "0.0.0.0"
    port: int = 8000
    # Number of Uvicorn workers
    workers_count: int = 2
    # Enable Uvicorn reload (True for development, False for production)
    reload: bool = False
    # App timeout matching OpenShift's ROUTER_DEFAULT_SERVER_TIMEOUT
    timeout_keep_alive: int = 30
    # Host names the API answers to, comma-separated. "*.example.com" matches
    # subdomains and "*" (the default) accepts any well-formed host. Requests
    # with a malformed Host header are always rejected.
    allowed_hosts: str = "*"

    # Current environment. Anything other than a local "dev" or "pytest" must
    # supply real credentials and an identity provider endpoint (see
    # _check_deployed_configuration).
    environment: str = "dev"

    # DEBUG in local development; INFO elsewhere unless LCFS_LOG_LEVEL is set.
    log_level: LogLevel = LogLevel.DEBUG

    # Variables for the database
    db_host: str = "localhost"
    db_port: int = 5432
    db_user: str = "lcfs"
    db_pass: str = "development_only"
    db_base: str = "lcfs"
    db_test: str = "lcfs_test"
    db_echo: bool = False

    # Database statement timeouts in milliseconds
    db_statement_timeout_ms: int = Field(30_000, ge=0)
    db_export_statement_timeout_ms: int = Field(300_000, ge=0)
    db_background_statement_timeout_ms: int = Field(0, ge=0)
    db_slow_query_threshold_seconds: float = Field(1.3, ge=0)
    db_pool_monitoring_enabled: bool = True
    db_connection_budget: int = Field(80, ge=1)
    db_pool_utilization_warn_ratio: float = Field(0.8, gt=0, le=1)
    db_connection_hold_warn_seconds: float = Field(30.0, ge=0)
    db_pool_stats_log_interval_seconds: float = Field(60.0, ge=0)

    # Anonymous form link keys
    link_key_ttl_days: int = Field(90, ge=1)
    pdf_render_timeout_seconds: float = Field(30.0, gt=0)
    # Concurrent WeasyPrint renders per worker process (CPU-bound).
    pdf_render_concurrency: int = Field(2, ge=1)

    compliance_reindex_enabled: bool = True
    compliance_reindex_months: str = "1,4,7,10"
    compliance_reindex_day: int = 1
    compliance_reindex_hour: int = 3
    compliance_reindex_minute: int = 15
    compliance_reindex_run_on_startup: bool = False
    fse_reporting_mv_refresh_enabled: bool = True
    fse_reporting_mv_refresh_interval_seconds: int = 30

    # Local development only (set in docker-compose.yml): lets users change
    # their own roles, System Admin included, and active status. Never enable
    # in a deployed environment.
    allow_any_self_role_change: bool = False

    credit_market_report_enabled: bool = False
    credit_market_report_day: int = 1
    credit_market_report_hour: int = 10
    credit_market_report_minute: int = 0
    credit_market_report_notification_type: str = "PUBLIC__CREDIT_MARKET_MONTHLY_REPORT"

    metabase_base_url: str = ""
    metabase_api_key: str = ""
    metabase_username: str = ""
    metabase_password: str = ""
    metabase_credit_market_dashboard_id: int = 0
    metabase_request_timeout_seconds: int = 30
    metabase_query_poll_attempts: int = 60
    metabase_query_poll_interval_seconds: int = 10

    # Variables for Redis
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: str = "lcfs"
    redis_user: Optional[str] = None
    redis_pass: Optional[str] = "development_only"
    redis_base: Optional[int] = None

    # Variables for Keycloak
    well_known_endpoint: str = (
        "https://dev.loginproxy.gov.bc.ca/auth/realms/standard/.well-known/openid-configuration"
    )
    keycloak_audience: str = "low-carbon-fuel-standard-5147"
    keycloak_issuer: Optional[str] = None
    local_keycloak_enabled: bool = False

    # Variables for S3
    s3_endpoint: str = "http://localhost:9000"
    s3_bucket: str = "lcfs"
    s3_access_key: str = "s3_access_key"
    s3_secret_key: str = "development_only"
    s3_docs_path: str = "lcfs-docs"

    # Variables for ClamAV
    clamav_enabled: bool = False
    clamav_host: str = "clamav"
    clamav_port: int = 3310
    clamav_timeout_seconds: int = 60

    ches_enabled: bool = False
    ches_auth_url: str = ""
    ches_email_url: str = ""
    ches_client_id: str = ""
    ches_client_secret: str = ""
    ches_sender_email: str = "noreply@gov.bc.ca"
    ches_sender_name: str = "LCFS Notification System"

    # Feature flags
    feature_credit_market_notifications: bool = True
    feature_fuel_code_expiry_email: bool = True
    # Accept .xlsm uploads on CI applications, held for admin approval
    feature_macro_uploads: bool = False

    # BCeID business GUID check at login (#5527): "off" (default), "report"
    # (record what enforce would reject but allow the login) or "enforce".
    bceid_business_guid_check: Literal["off", "report", "enforce"] = "off"

    # Public API rate limiting settings
    rate_limit_enabled: bool = True
    rate_limit_default_times: int = 60  # Number of requests allowed per window
    rate_limit_default_seconds: int = 60  # Window size in seconds

    # Largest request body the API accepts, enforced before the body is read.
    # Sized to fit the largest permitted upload (50 MB) plus multipart overhead.
    max_request_body_bytes: int = 55 * 1024 * 1024

    def __init__(self, **kwargs):
        # Map APP_ENVIRONMENT to environment if present
        app_env = os.getenv("APP_ENVIRONMENT")
        if app_env and "environment" not in kwargs:
            kwargs["environment"] = app_env
        super().__init__(**kwargs)
        self._check_deployed_configuration()

    @property
    def is_development(self) -> bool:
        """
        Local development or tests. PR previews also run as "dev", for its seed
        data, but on OpenShift, where Kubernetes sets KUBERNETES_SERVICE_HOST
        in every pod; they are deployments and are checked like the others.
        """
        return self.environment.lower() in DEVELOPMENT_ENVIRONMENTS and not os.getenv(
            "KUBERNETES_SERVICE_HOST"
        )

    def development_values_in_use(self) -> list[str]:
        """
        Environment variables still unset or holding a built-in development
        value. Names only: values are never reported.
        """
        problems = []
        for field in ("db_pass", "redis_pass", "s3_secret_key"):
            value = getattr(self, field)
            if not value or value == DEVELOPMENT_ONLY_VALUE:
                problems.append(f"LCFS_{field.upper()}")
        if self.s3_access_key in ("", S3_ACCESS_KEY_PLACEHOLDER):
            problems.append("LCFS_S3_ACCESS_KEY")
        # Each deployment names its own identity provider; the default points
        # at the development realm.
        if "well_known_endpoint" not in self.model_fields_set or not _is_https_url(
            self.well_known_endpoint
        ):
            problems.append("LCFS_WELL_KNOWN_ENDPOINT")
        return problems

    def _check_deployed_configuration(self) -> None:
        """
        Outside local development, refuse to start on development credentials
        or the development identity provider, and log at INFO unless a level
        is set explicitly.

        Raised outside pydantic validation, whose errors echo the input values.
        """
        if self.is_development:
            return

        problems = self.development_values_in_use()
        if problems:
            raise DevelopmentConfigurationError(
                f"Refusing to start in the '{self.environment}' environment "
                "with development configuration. Set real values for: "
                + ", ".join(problems)
            )

        if "log_level" not in self.model_fields_set:
            self.log_level = LogLevel.INFO

    @property
    def db_url(self) -> URL:
        """
        Assemble database URL from settings.

        :return: database URL.
        """
        return URL.build(
            scheme="postgresql+asyncpg",
            host=self.db_host,
            port=self.db_port,
            user=self.db_user,
            password=self.db_pass,
            path=f"/{self.db_base}",
        )

    @property
    def db_test_url(self) -> URL:
        """
        Assemble database URL from settings.

        :return: database URL.
        """
        return URL.build(
            scheme="postgresql+asyncpg",
            host=self.db_host,
            port=self.db_port,
            user=self.db_user,
            password=self.db_pass,
            path=f"/{self.db_test}",
        )

    @property
    def redis_url(self) -> URL:
        """
        Assemble REDIS URL from settings.

        :return: redis URL.
        """
        path = ""
        if self.redis_base is not None:
            path = f"/{self.redis_base}"
        return URL.build(
            scheme="redis",
            host=self.redis_host,
            port=self.redis_port,
            user=self.redis_user,
            password=self.redis_pass,
            path=path,
        )

    class Config:
        env_file = ".env"
        env_prefix = "LCFS_"
        # Validation errors must not echo configuration values (passwords).
        hide_input_in_errors = True
        env_file_encoding = "utf-8"


settings = Settings()
