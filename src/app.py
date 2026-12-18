"""Flask application entrypoint for AWS Secrets Manager caching & RDS CRUD."""

import logging
from typing import Optional

from flask import Flask, jsonify, request

from config import Config
from db import DatabaseClient
from secret_cache import SecretCacheManager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)


def create_app(
    cache_manager: Optional[SecretCacheManager] = None,
    db_client: Optional[DatabaseClient] = None,
) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    cache = cache_manager or SecretCacheManager()
    db = db_client or DatabaseClient(cache)

    @app.get("/health")
    def health_check():
        return jsonify({"status": "ok", "cache": cache.get_stats()})

    @app.get("/db-check")
    def db_check():
        try:
            result = db.health_check()
            return jsonify({"status": "connected", "db": result, "cache": cache.get_stats()})
        except Exception as exc:
            return jsonify({"status": "error", "error": str(exc)}), 500

    @app.post("/init-db")
    def init_db():
        try:
            db.init_schema()
            return jsonify({"status": "initialized"}), 200
        except Exception as exc:
            return jsonify({"status": "error", "error": str(exc)}), 500

    @app.post("/cache/invalidate")
    def invalidate_cache():
        cache.invalidate()
        return jsonify({"status": "invalidated", "cache": cache.get_stats()})

    @app.get("/items")
    def list_items():
        try:
            items = db.list_items()
            return jsonify({"items": items, "count": len(items)})
        except Exception as exc:
            return jsonify({"status": "error", "error": str(exc)}), 500

    @app.get("/items/<int:item_id>")
    def get_item(item_id: int):
        try:
            item = db.get_item(item_id)
            if item is None:
                return jsonify({"status": "not_found"}), 404
            return jsonify({"item": item})
        except Exception as exc:
            return jsonify({"status": "error", "error": str(exc)}), 500

    @app.post("/items")
    def create_item():
        payload = request.get_json(silent=True) or {}
        name = (payload.get("name") or "").strip()
        if not name:
            return jsonify({"status": "bad_request", "error": "Field 'name' is required"}), 400
        description = payload.get("description", "")
        try:
            created = db.create_item(name=name, description=description)
            return jsonify({"item": created}), 201
        except Exception as exc:
            return jsonify({"status": "error", "error": str(exc)}), 500

    @app.put("/items/<int:item_id>")
    def update_item(item_id: int):
        payload = request.get_json(silent=True) or {}
        name = (payload.get("name") or "").strip()
        if not name:
            return jsonify({"status": "bad_request", "error": "Field 'name' is required"}), 400
        description = payload.get("description", "")
        try:
            updated = db.update_item(item_id=item_id, name=name, description=description)
            if updated is None:
                return jsonify({"status": "not_found"}), 404
            return jsonify({"item": updated})
        except Exception as exc:
            return jsonify({"status": "error", "error": str(exc)}), 500

    @app.delete("/items/<int:item_id>")
    def delete_item(item_id: int):
        try:
            deleted = db.delete_item(item_id)
            if not deleted:
                return jsonify({"status": "not_found"}), 404
            return jsonify({"status": "deleted", "id": item_id})
        except Exception as exc:
            return jsonify({"status": "error", "error": str(exc)}), 500

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host=Config.APP_HOST, port=Config.APP_PORT)
