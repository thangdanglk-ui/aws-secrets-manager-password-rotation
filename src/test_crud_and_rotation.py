"""CLI verification script to capture CRUD & rotation cache-invalidation logs on EC2."""

import argparse
import logging

from db import DatabaseClient
from secret_cache import SecretCacheManager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("ec2_verifier")


def run_crud_cycle(db: DatabaseClient) -> None:
    logger.info("=== [1] INIT SCHEMA & HEALTH CHECK ===")
    health = db.health_check()
    logger.info("DB health: %s", health)
    db.init_schema()

    logger.info("=== [2] BEFORE CREATE: list_items() ===")
    logger.info("Items before: %s", db.list_items())

    logger.info("=== [3] CREATE ===")
    created = db.create_item(name="W2-Test-Item", description="Created via cached secret")
    logger.info("Created item: %s", created)
    item_id = created["id"]

    logger.info("=== [4] READ ===")
    logger.info("Read item %d: %s", item_id, db.get_item(item_id))

    logger.info("=== [5] UPDATE ===")
    updated = db.update_item(item_id, name="W2-Test-Item-Updated", description="Updated after read")
    logger.info("Updated item %d: %s", item_id, updated)

    logger.info("=== [6] DELETE ===")
    deleted = db.delete_item(item_id)
    logger.info("Deleted item %d: %s", item_id, deleted)
    logger.info("Items after delete: %s", db.list_items())


def run_rotation_check(db: DatabaseClient, cache: SecretCacheManager) -> None:
    logger.info("=== [BEFORE ROTATION] Warm cache & verify DB connection ===")
    logger.info("Pre-rotation DB check: %s", db.health_check())
    logger.info("Cache stats before rotation: %s", cache.get_stats())

    input(
        "\n>>> Hay thuc hien Rotate Secret ngay tren AWS Secrets Manager Console (hoac Lambda), "
        "sau do nhan ENTER de tiep tuc kiem tra xu ly loi 1045 & cache invalidate...\n"
    )

    logger.info("=== [AFTER ROTATION] Executing DB query with stale cache (expect 1045 -> invalidate -> retry) ===")
    logger.info("Post-rotation DB check: %s", db.health_check())
    logger.info("Cache stats after rotation: %s", cache.get_stats())


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify RDS CRUD and 1045 cache invalidation on EC2.")
    parser.add_argument("--mode", choices=["crud", "rotation", "all"], default="crud")
    args = parser.parse_args()

    cache = SecretCacheManager()
    db = DatabaseClient(cache_manager=cache)

    if args.mode in ("crud", "all"):
        run_crud_cycle(db)
    if args.mode in ("rotation", "all"):
        run_rotation_check(db, cache)


if __name__ == "__main__":
    main()
