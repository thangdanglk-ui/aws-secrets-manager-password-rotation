"""
Verify the rotated RDS MySQL credentials end-to-end.

Run this on the application EC2 instance (it has the Learner Lab role and
network access to RDS). The script:

1. Reads the secret through aws-secretsmanager-caching (same path as the app).
2. Connects to RDS MySQL with the cached secret.
3. Runs a full CRUD cycle on a small check table.
4. Tries a deliberately wrong password to confirm error 1045 is raised.

It never prints the password.

Usage:
    python3 verify_rotation.py [--region us-east-1] [--secret-id rds-db-credentials-app]

Project: Automated Database Password Rotation with Secrets Manager
Member 1: Tran Dang Thang (MSSV 24110333)
"""

import argparse
import json
import sys

import boto3
import pymysql
from aws_secretsmanager_caching import SecretCache, SecretCacheConfig

CHECK_TABLE = "rotation_check"


def load_secret(secret_id, region):
    client = boto3.client("secretsmanager", region_name=region)
    cache = SecretCache(config=SecretCacheConfig(), client=client)
    raw = cache.get_secret_string(secret_id)
    if not raw:
        raise RuntimeError(f"Secret {secret_id} has no SecretString")
    return json.loads(raw)


def connect(secret, password=None):
    return pymysql.connect(
        host=secret["host"],
        port=int(secret.get("port", 3306)),
        user=secret["username"],
        password=password if password is not None else secret["password"],
        database=secret.get("dbname") or "appdb",
        connect_timeout=5,
        read_timeout=10,
        write_timeout=10,
        autocommit=True,
    )


def run_crud(secret):
    conn = connect(secret)
    try:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {CHECK_TABLE} (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    note VARCHAR(100) NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        ON UPDATE CURRENT_TIMESTAMP
                ) ENGINE=InnoDB
                """
            )
            cur.execute(f"INSERT INTO {CHECK_TABLE} (note) VALUES (%s)", ("create-ok",))
            inserted_id = cur.lastrowid
            print(f"[CREATE] row id={inserted_id}")

            cur.execute(f"SELECT note FROM {CHECK_TABLE} WHERE id=%s", (inserted_id,))
            row = cur.fetchone()
            print(f"[READ]   note={row[0]}")

            cur.execute(
                f"UPDATE {CHECK_TABLE} SET note=%s WHERE id=%s", ("update-ok", inserted_id)
            )
            print(f"[UPDATE] rows affected={cur.rowcount}")

            cur.execute(f"DELETE FROM {CHECK_TABLE} WHERE id=%s", (inserted_id,))
            print(f"[DELETE] rows affected={cur.rowcount}")
    finally:
        conn.close()


def check_1045(secret):
    try:
        connect(secret, password="definitely-wrong-password").close()
    except pymysql.err.OperationalError as exc:
        code = exc.args[0] if exc.args else None
        print(f"[1045]   expected auth failure caught: code={code}")
        if code != 1045:
            print(f"[WARN]   expected 1045, got {code}")
            return 1
        return 0
    print("[WARN]   wrong password unexpectedly connected")
    return 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--region", default="us-east-1")
    parser.add_argument("--secret-id", default="rds-db-credentials-app")
    args = parser.parse_args()

    secret = load_secret(args.secret_id, args.region)
    print(
        f"[SECRET] host={secret['host']} port={secret.get('port', 3306)} "
        f"user={secret['username']} db={secret.get('dbname', 'appdb')}"
    )

    run_crud(secret)
    print("[OK]     CRUD with rotated credentials succeeded")
    return check_1045(secret)


if __name__ == "__main__":
    sys.exit(main())
