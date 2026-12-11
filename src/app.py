"""Flask application entrypoint for the Secret Caching demo (Week 1 skeleton)."""

from flask import Flask, jsonify

from config import Config
from secret_cache import SecretCacheManager

app = Flask(__name__)
secret_cache = SecretCacheManager()


@app.get("/health")
def health_check():
    """Basic liveness endpoint for EC2 verification."""
    return jsonify(
        {
            "status": "ok",
            "region": Config.AWS_REGION,
            "secret_name": Config.SECRET_NAME,
            "cache_valid": secret_cache.is_cache_valid(),
        }
    )


@app.get("/db-check")
def db_check():
    """Verify RDS connectivity using cached credentials (implemented in Week 2)."""
    return (
        jsonify(
            {
                "status": "not_implemented",
                "message": "Week 2: Wire get_db_connection(secret_cache) to query RDS.",
            }
        ),
        501,
    )


if __name__ == "__main__":
    app.run(host=Config.APP_HOST, port=Config.APP_PORT)
