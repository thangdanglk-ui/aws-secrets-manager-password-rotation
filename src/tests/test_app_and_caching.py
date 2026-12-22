"""Unit tests for aws-secretsmanager-caching wrapper, 1045 backoff retry, and Flask CRUD."""

import json
import os
import sys
import unittest
from unittest.mock import MagicMock, patch

import pymysql

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from cloudwatch_logger import CloudWatchStructuredLogger
from db import DatabaseClient
from secret_cache import SecretCacheManager


class FakeSecretsClient:
    """In-memory mock for boto3 Secrets Manager client."""

    def __init__(self, passwords):
        self.passwords = list(passwords)
        self.calls = 0

    def describe_secret(self, SecretId: str, **_kwargs):
        idx = min(self.calls, len(self.passwords) - 1)
        version_id = f"v{idx + 1}"
        return {
            "ARN": f"arn:aws:secretsmanager:us-east-1:123456789012:secret:{SecretId}",
            "Name": SecretId,
            "VersionIdsToStages": {version_id: ["AWSCURRENT"]},
        }

    def get_secret_value(self, SecretId: str, VersionId: str = "v1", VersionStage: str = "AWSCURRENT", **_kwargs):
        idx = min(self.calls, len(self.passwords) - 1)
        self.calls += 1
        payload = {
            "username": "admin",
            "password": self.passwords[idx],
            "host": "rds.internal.local",
            "port": 3306,
            "dbname": "appdb",
        }
        return {
            "ARN": f"arn:aws:secretsmanager:us-east-1:123456789012:secret:{SecretId}",
            "Name": SecretId,
            "VersionId": VersionId,
            "VersionStages": [VersionStage],
            "SecretString": json.dumps(payload),
        }


class TestSecretCacheManager(unittest.TestCase):
    def test_uses_aws_secretsmanager_caching_and_caches_reads(self):
        fake_client = FakeSecretsClient(["pass-v1", "pass-v2"])
        cache = SecretCacheManager(secret_name="test-secret", ttl_seconds=300, secrets_client=fake_client)

        first = cache.get_secret()
        second = cache.get_secret()

        self.assertEqual(first["password"], "pass-v1")
        self.assertEqual(second["password"], "pass-v1")
        self.assertEqual(fake_client.calls, 1)
        self.assertTrue(cache.is_cache_valid())
        self.assertEqual(cache.total_reads, 2)

    def test_invalidate_forces_fresh_fetch(self):
        fake_client = FakeSecretsClient(["pass-v1", "pass-v2"])
        cache = SecretCacheManager(secret_name="test-secret", ttl_seconds=300, secrets_client=fake_client)

        self.assertEqual(cache.get_secret()["password"], "pass-v1")
        cache.invalidate()
        self.assertTrue(cache.is_cache_valid())
        self.assertEqual(cache.get_secret()["password"], "pass-v2")
        self.assertEqual(fake_client.calls, 2)


class TestDatabaseClientRetry(unittest.TestCase):
    def test_retries_with_backoff_on_mysql_1045_after_rotation(self):
        fake_client = FakeSecretsClient(["old-pass", "rotated-pass"])
        cache = SecretCacheManager(secret_name="test-secret", ttl_seconds=300, secrets_client=fake_client)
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

        sleep_calls = []
        db = DatabaseClient(
            cache_manager=cache,
            connector=fake_connector,
            max_attempts=2,
            backoff_seconds=0.5,
            sleep_fn=sleep_calls.append,
        )
        res = db.health_check()

        self.assertEqual(res["ok"], 1)
        self.assertEqual(seen_passwords, ["old-pass", "rotated-pass"])
        self.assertEqual(cache.refreshes, 1)
        self.assertEqual(sleep_calls, [0.5])
        mock_conn.commit.assert_called_once()
        mock_conn.close.assert_called_once()

    def test_does_not_loop_infinitely_if_1045_persists(self):
        fake_client = FakeSecretsClient(["bad-1", "bad-2", "bad-3"])
        cache = SecretCacheManager(secret_name="test-secret", ttl_seconds=300, secrets_client=fake_client)

        def always_fail_connector(**_kwargs):
            raise pymysql.err.OperationalError(1045, "Access denied for user 'admin'")

        sleep_calls = []
        db = DatabaseClient(
            cache_manager=cache,
            connector=always_fail_connector,
            max_attempts=3,
            backoff_seconds=0.25,
            sleep_fn=sleep_calls.append,
        )
        with self.assertLogs("db", level="WARNING") as captured_logs:
            with self.assertRaises(pymysql.err.OperationalError) as ctx:
                db.health_check()

        self.assertEqual(ctx.exception.args[0], 1045)
        self.assertIn("Access denied", str(ctx.exception))
        self.assertEqual(fake_client.calls, 3)
        self.assertEqual(cache.refreshes, 2)
        self.assertEqual(sleep_calls, [0.25, 0.5])
        self.assertTrue(
            any("persisted after 3 attempts" in line for line in captured_logs.output),
            f"Expected final exhaustion error log, got: {captured_logs.output}",
        )

    def test_non_1045_error_fails_fast_without_retry_or_backoff(self):
        fake_client = FakeSecretsClient(["pass-v1", "pass-v2"])
        cache = SecretCacheManager(secret_name="test-secret", ttl_seconds=300, secrets_client=fake_client)

        def network_fail_connector(**_kwargs):
            raise pymysql.err.OperationalError(2003, "Can't connect to MySQL server")

        sleep_calls = []
        db = DatabaseClient(
            cache_manager=cache,
            connector=network_fail_connector,
            max_attempts=3,
            backoff_seconds=0.5,
            sleep_fn=sleep_calls.append,
        )
        with self.assertRaises(pymysql.err.OperationalError) as ctx:
            db.health_check()

        self.assertEqual(ctx.exception.args[0], 2003)
        self.assertEqual(fake_client.calls, 1)
        self.assertEqual(cache.refreshes, 0)
        self.assertEqual(sleep_calls, [])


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

    def test_http_endpoints_return_500_without_hanging_when_1045_retries_exhausted(self):
        fake_client = FakeSecretsClient(["bad-1", "bad-2", "bad-3"])
        cache = SecretCacheManager(secret_name="test-secret", ttl_seconds=300, secrets_client=fake_client)
        sleep_calls = []

        def always_1045_connector(**_kwargs):
            raise pymysql.err.OperationalError(1045, "Access denied for user 'admin' (exhausted)")

        real_db = DatabaseClient(
            cache_manager=cache,
            connector=always_1045_connector,
            max_attempts=3,
            backoff_seconds=0.2,
            sleep_fn=sleep_calls.append,
        )
        app = create_app(cache_manager=cache, db_client=real_db)
        client = app.test_client()

        resp_db = client.get("/db-check")
        self.assertEqual(resp_db.status_code, 500)
        body_db = resp_db.get_json()
        self.assertEqual(body_db["status"], "error")
        self.assertIn("1045", body_db["error"])
        self.assertEqual(sleep_calls, [0.2, 0.4])

        sleep_calls.clear()
        resp_items = client.get("/items")
        self.assertEqual(resp_items.status_code, 500)
        body_items = resp_items.get_json()
        self.assertEqual(body_items["status"], "error")
        self.assertIn("1045", body_items["error"])
        self.assertEqual(sleep_calls, [0.2, 0.4])


class TestCloudWatchStructuredLogger(unittest.TestCase):
    def test_structured_event_pushes_to_cloudwatch_without_leaking_secret(self):
        mock_logs = MagicMock()
        cw = CloudWatchStructuredLogger(
            log_group="/aws/ec2/password-rotation-app",
            log_stream="test-stream",
            logs_client=mock_logs,
        )
        line = cw.emit(
            "APP_MYSQL_1045_EXHAUSTED",
            {"error_code": 1045, "max_attempts": 3, "secret_name": "rds-db-credentials-app"},
        )
        self.assertTrue(line.startswith("[APP_MYSQL_1045_EXHAUSTED] "))
        self.assertIn('"error_code": 1045', line)
        self.assertNotIn("password", line.lower())
        mock_logs.create_log_stream.assert_called_once()
        mock_logs.put_log_events.assert_called_once()


if __name__ == "__main__":
    unittest.main()
