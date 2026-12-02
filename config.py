import os
import ssl
from datetime import timedelta
from urllib.parse import quote_plus
from dotenv import load_dotenv

load_dotenv()


def _normalize_db_url(uri: str) -> str:
    """Ensure mysql:// URLs use the PyMySQL driver instead of MySQLdb."""
    if uri.startswith("mysql://"):
        return "mysql+pymysql://" + uri[len("mysql://") :]
    return uri


def _engine_options(uri: str) -> dict:
    """Configure connection pooling and TLS for cloud MySQL/TiDB Cloud."""
    opts: dict = {"pool_pre_ping": True, "pool_recycle": 280}
    if "tidbcloud.com" in uri or os.getenv("DB_SSL", "0") == "1":
        opts["connect_args"] = {"ssl": ssl.create_default_context()}
    return opts


def _build_mysql_uri() -> str:
    """Build a SQLAlchemy MySQL+PyMySQL connection URI from environment variables."""
    user = os.getenv("DB_USER", "carepoint_user")
    password = quote_plus(os.getenv("DB_PASSWORD", "change-me"))
    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "3306")
    name = os.getenv("DB_NAME", "carepoint")
    return f"mysql+pymysql://{user}:{password}@{host}:{port}/{name}?charset=utf8mb4"


class BaseConfig:
    """Shared configuration defaults across all environments."""

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-insecure-change-me")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_ENABLED = True

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_DURATION = timedelta(days=30)

    MAIL_SERVER = os.getenv("MAIL_SERVER", "localhost")
    MAIL_PORT = int(os.getenv("MAIL_PORT", "587"))
    MAIL_USE_TLS = os.getenv("MAIL_USE_TLS", "true").lower() == "true"
    MAIL_USERNAME = os.getenv("MAIL_USERNAME", "")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD", "")
    MAIL_DEFAULT_SENDER = os.getenv("MAIL_DEFAULT_SENDER", "noreply@carepoint.local")


class DevelopmentConfig(BaseConfig):
    """Local development configuration (uses SQLite unless MySQL credentials or DATABASE_URL are set)."""

    DEBUG = True
    _has_mysql_creds = os.getenv("DB_PASSWORD", "change-me") != "change-me"
    _use_sqlite = os.getenv("USE_SQLITE", "0" if (_has_mysql_creds or os.getenv("DATABASE_URL")) else "1") == "1"
    SQLALCHEMY_DATABASE_URI = (
        "sqlite:///carepoint_dev.db"
        if _use_sqlite
        else os.getenv("DATABASE_URL") or _build_mysql_uri()
    )


class TestingConfig(BaseConfig):
    """Isolated in-memory SQLite configuration for pytest."""

    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


class ProductionConfig(BaseConfig):
    """Hardened production configuration."""

    DEBUG = False
    SESSION_COOKIE_SECURE = True
    REMEMBER_COOKIE_SECURE = True
    SQLALCHEMY_DATABASE_URI = _normalize_db_url(
        os.getenv("CAREPOINT_TIDB_URL") or os.getenv("DATABASE_URL") or _build_mysql_uri()
    )
    SQLALCHEMY_ENGINE_OPTIONS = _engine_options(SQLALCHEMY_DATABASE_URI)


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
