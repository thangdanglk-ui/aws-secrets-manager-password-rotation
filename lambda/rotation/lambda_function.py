"""
AWS Secrets Manager - RDS MySQL rotation Lambda (4-step rotation).

Steps: createSecret -> setSecret -> testSecret -> finishSecret
The Lambda runs inside the project VPC (private subnets) and reaches
Secrets Manager through the VPC interface endpoint created in
infra/rotation-network.yaml.

Project: Automated Database Password Rotation with Secrets Manager
Member 1: Tran Dang Thang (MSSV 24110333)
"""

import json
import logging
import secrets
import string

import boto3
import pymysql

logger = logging.getLogger()
logger.setLevel(logging.INFO)

secrets_client = boto3.client("secretsmanager")

PASSWORD_LENGTH = 32
# Avoid characters that may break SQL statements or connection strings
EXCLUDED_CHARS = set("/@\"'\\ ")


def generate_password(length=PASSWORD_LENGTH):
    alphabet = "".join(
        c for c in string.ascii_letters + string.digits if c not in EXCLUDED_CHARS
    )
    return "".join(secrets.choice(alphabet) for _ in range(length))


def get_secret_dict(secret_id, stage=None):
    kwargs = {"SecretId": secret_id}
    if stage:
        kwargs["VersionStage"] = stage
    response = secrets_client.get_secret_value(**kwargs)
    if "SecretString" not in response:
        raise ValueError("Binary secrets are not supported by this rotation function")
    secret = json.loads(response["SecretString"])
    for field in ("engine", "host", "username", "password", "port"):
        if field not in secret:
            raise ValueError(f"Secret is missing required field: {field}")
    return secret


def connect(secret, password=None):
    return pymysql.connect(
        host=secret["host"],
        port=int(secret.get("port", 3306)),
        user=secret["username"],
        password=password if password is not None else secret["password"],
        connect_timeout=5,
        read_timeout=10,
        write_timeout=10,
        autocommit=True,
    )


def create_secret(secret_id, token):
    """Generate a new password and store it as the AWSPENDING version."""
    try:
        existing = secrets_client.get_secret_value(SecretId=secret_id, VersionStage="AWSPENDING")
        existing_version = existing["VersionId"]
        if existing_version == token:
            logger.info("createSecret: AWSPENDING already exists for this token, skipping")
            return
        # Stale AWSPENDING left by a previous failed rotation: drop the label so
        # rotation can continue with the current token.
        logger.warning(
            "createSecret: removing stale AWSPENDING version %s", existing_version
        )
        secrets_client.update_secret_version_stage(
            SecretId=secret_id,
            VersionStage="AWSPENDING",
            RemoveFromVersionId=existing_version,
        )
    except secrets_client.exceptions.ResourceNotFoundException:
        pass

    current = get_secret_dict(secret_id, "AWSCURRENT")
    pending = dict(current)
    pending["password"] = generate_password()

    secrets_client.put_secret_value(
        SecretId=secret_id,
        ClientRequestToken=token,
        SecretString=json.dumps(pending),
        VersionStages=["AWSPENDING"],
    )
    logger.info("createSecret: new pending password generated")


def set_secret(secret_id, token):
    """Apply the pending password to the RDS MySQL master user."""
    pending = get_secret_dict(secret_id, "AWSPENDING")

    try:
        current = get_secret_dict(secret_id, "AWSCURRENT")
    except Exception as exc:  # noqa: BLE001 - current version may be unavailable
        logger.warning("setSecret: cannot read AWSCURRENT: %s", exc)
        current = None

    conn = None
    last_error = None
    for candidate in (current, pending):
        if candidate is None:
            continue
        try:
            conn = connect(candidate, password=candidate["password"])
            logger.info(
                "setSecret: connected with %s",
                "AWSCURRENT" if candidate is current else "AWSPENDING",
            )
            break
        except pymysql.err.OperationalError as exc:
            if exc.args and exc.args[0] == 1045:
                last_error = exc
                logger.warning("setSecret: access denied (1045), trying next credential")
                continue
            raise

    if conn is None:
        raise RuntimeError(f"setSecret: unable to connect to RDS: {last_error}")

    identifier = pending["username"].replace("`", "``")
    password = pending["password"].replace("\\", "\\\\").replace("'", "''")
    try:
        with conn.cursor() as cur:
            cur.execute(f"ALTER USER `{identifier}`@'%' IDENTIFIED BY '{password}'")
            cur.execute("FLUSH PRIVILEGES")
    finally:
        conn.close()
    logger.info("setSecret: RDS MySQL password updated for user %s", pending["username"])


def test_secret(secret_id, token):
    """Verify that the pending password can authenticate and run a query."""
    pending = get_secret_dict(secret_id, "AWSPENDING")
    conn = connect(pending)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()
    finally:
        conn.close()
    logger.info("testSecret: connection with AWSPENDING succeeded")


def finish_secret(secret_id, token):
    """Promote AWSPENDING to AWSCURRENT and clear the AWSPENDING label."""
    pending_resp = secrets_client.get_secret_value(SecretId=secret_id, VersionStage="AWSPENDING")
    pending_version = pending_resp["VersionId"]
    current_resp = secrets_client.get_secret_value(SecretId=secret_id, VersionStage="AWSCURRENT")
    current_version = current_resp["VersionId"]

    if pending_version == current_version:
        logger.info("finishSecret: AWSPENDING is already AWSCURRENT")
    else:
        secrets_client.update_secret_version_stage(
            SecretId=secret_id,
            VersionStage="AWSCURRENT",
            MoveToVersionId=pending_version,
            RemoveFromVersionId=current_version,
        )
        logger.info("finishSecret: AWSCURRENT moved to the new version")

    # Rotation is only complete when the promoted version no longer carries the
    # AWSPENDING label; otherwise Secrets Manager keeps lastRotationDate empty
    # and the next rotation would skip password generation.
    try:
        secrets_client.update_secret_version_stage(
            SecretId=secret_id,
            VersionStage="AWSPENDING",
            RemoveFromVersionId=pending_version,
        )
        logger.info("finishSecret: AWSPENDING removed from version %s", pending_version)
    except Exception as exc:  # noqa: BLE001 - label may already be gone
        logger.warning("finishSecret: could not remove AWSPENDING: %s", exc)


def lambda_handler(event, context):
    secret_id = event["SecretId"]
    token = event["ClientRequestToken"]
    step = event["Step"]

    metadata = secrets_client.describe_secret(SecretId=secret_id)
    if not metadata.get("RotationEnabled"):
        raise ValueError(f"Secret {secret_id} is not enabled for rotation")

    version_stages = metadata.get("VersionIdsToStages", {})
    if token not in version_stages:
        raise ValueError(
            f"Secret version {token} has no stage for rotation of secret {secret_id}"
        )
    if "AWSCURRENT" in version_stages[token]:
        logger.info("lambda_handler: version %s is already AWSCURRENT", token)
        return
    if "AWSPENDING" not in version_stages[token]:
        raise ValueError(
            f"Secret version {token} is not associated with AWSPENDING for secret {secret_id}"
        )

    if step == "createSecret":
        create_secret(secret_id, token)
    elif step == "setSecret":
        set_secret(secret_id, token)
    elif step == "testSecret":
        test_secret(secret_id, token)
    elif step == "finishSecret":
        finish_secret(secret_id, token)
    else:
        raise ValueError(f"Invalid step parameter: {step}")
