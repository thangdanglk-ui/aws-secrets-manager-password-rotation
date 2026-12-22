"""Application configuration for AWS Secrets Manager caching & RDS CRUD."""

import os


class Config:
    """Runtime settings loaded from environment variables."""

    AWS_REGION: str = os.getenv("AWS_REGION", "us-east-1")
    SECRET_NAME: str = os.getenv("SECRET_NAME", "rds-db-credentials-app")
    SECRET_CACHE_TTL_SECONDS: int = int(os.getenv("SECRET_CACHE_TTL_SECONDS", "300"))
    DB_DEFAULT_PORT: int = int(os.getenv("DB_DEFAULT_PORT", "3306"))
    DB_DEFAULT_NAME: str = os.getenv("DB_DEFAULT_NAME", "appdb")
    DB_CONNECT_TIMEOUT: int = int(os.getenv("DB_CONNECT_TIMEOUT", "5"))
    DB_RETRY_MAX_ATTEMPTS: int = int(os.getenv("DB_RETRY_MAX_ATTEMPTS", "2"))
    DB_RETRY_BACKOFF_SECONDS: float = float(os.getenv("DB_RETRY_BACKOFF_SECONDS", "0.5"))
    CW_LOG_GROUP: str = os.getenv("CW_LOG_GROUP", "")
    CW_LOG_STREAM: str = os.getenv("CW_LOG_STREAM", "ec2-flask-app")
    APP_HOST: str = os.getenv("APP_HOST", "0.0.0.0")
    APP_PORT: int = int(os.getenv("APP_PORT", "8080"))
