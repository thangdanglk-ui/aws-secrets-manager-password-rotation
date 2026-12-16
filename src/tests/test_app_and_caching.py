"""Unit tests for SecretCacheManager, rotation retry logic, and Flask CRUD API."""

import json
import os
import sys
import unittest
from unittest.mock import MagicMock, patch

import pymysql

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from db import DatabaseClient
from secret_cache import SecretCacheManager


class FakeSecretsClient:
    """In-memory mock for boto3 Secrets Manager client."""

    def __init__(self, passwords):
        self.passwords = list(passwords)
        self.calls = 0

    def get_secret_value(self, SecretId: str):
        idx = min(self.calls, len(self.passwords) - 1)
        self.calls += 1
        payload = {
            "username": "admin",
            "password": self.passwords[idx],
            "host": "rds.internal.local",
            "port": 3306,
            "dbname": "appdb",
        }
        return {"SecretString": json.dumps(payload)}


class TestSecretCacheManager(unittest.TestCase):
    def test_cache_hit_and_ttl_expiration(self):
        fake_client = FakeSecretsClient(["pass-v1", "pass-v2"])
        cache = SecretCacheManager(secret_name="test-secret", ttl_seconds=300, secrets_client=fake_client)

        with patch("secret_cache.time.monotonic", side_effect=[100.0, 200.0, 450.0, 450.0]):
            first = cache.get_secret()
            second = cache.get_secret()
            third = cache.get_secret()

        self.assertEqual(first["password"], "pass-v1")
        self.assertEqual(second["password"], "pass-v1")
        self.assertEqual(third["password"], "pass-v2")
        self.assertEqual(fake_client.calls, 2)
        self.assertEqual(cache.cache_hits, 1)
        self.assertEqual(cache.cache_misses, 2)

    def test_invalidate_forces_fresh_fetch(self):
        fake_client = FakeSecretsClient(["pass-v1", "pass-v2"])
        cache = SecretCacheManager(secret_name="test-secret", ttl_seconds=300, secrets_client=fake_client)

        self.assertEqual(cache.get_secret()["password"], "pass-v1")
        cache.invalidate()
        self.assertFalse(cache.is_cache_valid())
        self.assertEqual(cache.get_secret()["password"], "pass-v2")


class TestDatabaseClientRetry(unittest.TestCase):
    def test_retries_once_on_mysql_1045_after_rotation(self):
        fake_client = FakeSecretsClient(["old-pass", "rotated-pass"])
        cache = SecretCacheManager(secret_name="test-secret", ttl_seconds=300, secrets_client=fake_client)
        # Pre-warm cache with old password
        self.assertEqual(cache.get_secret()["password"], "old-pass")

        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = {"ok": 1, "mysql_version": "8.0.35"}
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor

        seen_passwords = []

        def fake_connector(**kwargs):
            seen_passwords.append(kwargs["password"])
            if kwargs["password"] == "old-pass":
                raise pymysql.err.OperationalError(1045, "Access denied for user 'admin'")
            return mock_conn

        db = DatabaseClient(cache_manager=cache, connector=fake_connector)
        res = db.health_check()

        self.assertEqual(res["ok"], 1)
        self.assertEqual(seen_passwords, ["old-pass", "rotated-pass"])
        self.assertEqual(cache.refreshes, 1)
        mock_conn.commit.assert_called_once()
        mock_conn.close.assert_called_once()

    def test_does_not_loop_infinitely_if_1045_persists(self):
        fake_client = FakeSecretsClient(["bad-1", "bad-2"])
        cache = SecretCacheManager(secret_name="test-secret", ttl_seconds=300, secrets_client=fake_client)

        def always_fail_connector(**_kwargs):
            raise pymysql.err.OperationalError(1045, "Access denied")

        db = DatabaseClient(cache_manager=cache, connector=always_fail_connector)
        with self.assertRaises(pymysql.err.OperationalError):
            db.health_check()
        self.assertEqual(fake_client.calls, 2)


class TestFlaskEndpoints(unittest.TestCase):
    def setUp(self):
        self.fake_client = FakeSecretsClient(["pass-v1"])
        self.cache = SecretCacheManager(secret_name="test-secret", ttl_seconds=300, secrets_client=self.fake_client)
        self.mock_db = MagicMock(spec=DatabaseClient)
        self.app = create_app(cache_manager=self.cache, db_client=self.mock_db)
        self.client = self.app.test_client()

    def test_health_endpoint(self):
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["cache"]["secret_name"], "test-secret")

    def test_crud_endpoints(self):
        self.mock_db.create_item.return_value = {"id": 1, "name": "Demo", "description": "Test"}
        self.mock_db.list_items.return_value = [{"id": 1, "name": "Demo", "description": "Test"}]
        self.mock_db.update_item.return_value = {"id": 1, "name": "Updated", "description": "New"}
        self.mock_db.delete_item.return_value = True

        r_create = self.client.post("/items", json={"name": "Demo", "description": "Test"})
        self.assertEqual(r_create.status_code, 201)
        self.assertEqual(r_create.get_json()["item"]["id"], 1)

        r_list = self.client.get("/items")
        self.assertEqual(r_list.status_code, 200)
        self.assertEqual(r_list.get_json()["count"], 1)

        r_update = self.client.put("/items/1", json={"name": "Updated", "description": "New"})
        self.assertEqual(r_update.status_code, 200)
        self.assertEqual(r_update.get_json()["item"]["name"], "Updated")

        r_delete = self.client.delete("/items/1")
        self.assertEqual(r_delete.status_code, 200)
        self.assertEqual(r_delete.get_json()["status"], "deleted")


if __name__ == "__main__":
    unittest.main()
