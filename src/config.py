"""Application configuration for AWS Secrets Manager caching demo."""

import os


class Config:
    """Runtime settings loaded from environment variables."""

    AWS_REGION: str = os.getenv("AWS_REGION", "us-east-1")
    SECRET_NAME: str = os.getenv("SECRET_NAME", "rds-db-credentials-app")
    SECRET_CACHE_TTL_SECONDS: int = int(os.getenv("SECRET_CACHE_TTL_SECONDS", "300"))
    APP_HOST: str = os.getenv("APP_HOST", "0.0.0.0")
    APP_PORT: int = int(os.getenv("APP_PORT", "80"))
