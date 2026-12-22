"""Lightweight structured event publisher for Amazon CloudWatch Logs on EC2."""

import argparse
import json
import logging
import time
from typing import Any, Dict, Optional

import boto3

from config import Config

logger = logging.getLogger(__name__)


class CloudWatchStructuredLogger:
    """Formats structured 1045 events and optionally ships them to CloudWatch Logs."""

    def __init__(
        self,
        log_group: str = Config.CW_LOG_GROUP,
        log_stream: str = Config.CW_LOG_STREAM,
        region_name: str = Config.AWS_REGION,
        logs_client: Optional[Any] = None,
    ) -> None:
        self.log_group = (log_group or "").strip()
        self.log_stream = (log_stream or "ec2-flask-app").strip()
        self.region_name = region_name
        self._client = logs_client
        self._stream_initialized = False

    @staticmethod
    def format_event(tag: str, fields: Dict[str, Any]) -> str:
        """Build a single-line structured log string safe for CloudWatch Metric Filters."""
        payload = {"event": tag, "timestamp": int(time.time()), **fields}
        return f"[{tag}] {json.dumps(payload, sort_keys=True)}"

    def _get_client(self) -> Any:
        if self._client is None:
            self._client = boto3.client("logs", region_name=self.region_name)
        return self._client

    def emit(self, tag: str, fields: Dict[str, Any]) -> str:
        """Format the event and push to CloudWatch Logs if CW_LOG_GROUP is configured."""
        line = self.format_event(tag, fields)
        if not self.log_group:
            return line

        try:
            client = self._get_client()
            if not self._stream_initialized:
                try:
                    client.create_log_stream(
                        logGroupName=self.log_group,
                        logStreamName=self.log_stream,
                    )
                except client.exceptions.ResourceAlreadyExistsException:
                    pass
                self._stream_initialized = True

            client.put_log_events(
                logGroupName=self.log_group,
                logStreamName=self.log_stream,
                logEvents=[{"timestamp": int(time.time() * 1000), "message": line}],
            )
        except Exception as exc:
            logger.debug("CloudWatch Logs push skipped/failed (%s): %s", self.log_group, exc)

        return line


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    )
    parser = argparse.ArgumentParser(
        description="Send a test structured 1045 event to CloudWatch Logs to verify Metric Filter & Alarm."
    )
    parser.add_argument(
        "--log-group",
        default=Config.CW_LOG_GROUP or "/aws/ec2/password-rotation-app",
        help="Target CloudWatch Log Group name.",
    )
    parser.add_argument(
        "--event",
        choices=["APP_MYSQL_1045_RETRY", "APP_MYSQL_1045_EXHAUSTED"],
        default="APP_MYSQL_1045_EXHAUSTED",
        help="Structured event type to emit.",
    )
    args = parser.parse_args()

    cw = CloudWatchStructuredLogger(log_group=args.log_group)
    line = cw.emit(
        args.event,
        {
            "error_code": 1045,
            "secret_name": Config.SECRET_NAME,
            "max_attempts": Config.DB_RETRY_MAX_ATTEMPTS,
            "source": "manual_alarm_verification",
        },
    )
    logger.info("Sent structured event to %s: %s", args.log_group, line)


if __name__ == "__main__":
    main()
