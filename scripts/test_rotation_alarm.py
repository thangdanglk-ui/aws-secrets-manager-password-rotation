"""Simulate a rotation error log and verify the CloudWatch Alarm end-to-end.

The script writes one synthetic error line to a dedicated log stream in the
rotation Lambda log group (the stream is separate from real invocations), waits
for the Metric Filter to emit the ``RotationErrors`` metric, checks that the
alarm enters ALARM, then waits until it returns to OK once the period has no
new errors.

It never touches the secret value, the RDS instance or the Lambda function.

Usage:
    python3 scripts/test_rotation_alarm.py [--region us-east-1] [--wait 240]

Project: Automated Database Password Rotation with Secrets Manager
Member 1: Tran Dang Thang (MSSV: 24110333)
"""

import argparse
import time
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError


def local_time(ts):
    return datetime.fromtimestamp(ts, tz=timezone.utc).astimezone().strftime(
        "%Y-%m-%d %H:%M:%S %Z"
    )


def wait_for_stream(logs, log_group, log_stream):
    try:
        logs.create_log_stream(logGroupName=log_group, logStreamName=log_stream)
        print(f"[stream] created {log_stream}")
    except ClientError as exc:
        if exc.response["Error"]["Code"] != "ResourceAlreadyExistsException":
            raise
        print(f"[stream] reusing {log_stream}")


def put_simulated_error(logs, log_group, log_stream, message):
    now_ms = int(time.time() * 1000)
    logs.put_log_events(
        logGroupName=log_group,
        logStreamName=log_stream,
        logEvents=[{"timestamp": now_ms, "message": message}],
    )
    print(f"[put] {local_time(now_ms / 1000)} | {message}")
    return now_ms


def wait_for_alarm_state(cw, alarm_name, expected, timeout_seconds):
    deadline = time.time() + timeout_seconds
    last = None
    while time.time() < deadline:
        alarms = cw.describe_alarms(AlarmNames=[alarm_name])["MetricAlarms"]
        if alarms:
            alarm = alarms[0]
            state = alarm["StateValue"]
            if state != last:
                updated = alarm.get("StateUpdatedTimestamp")
                stamp = (
                    updated.astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
                    if updated
                    else "n/a"
                )
                print(f"[alarm] {alarm_name} -> {state} ({stamp})")
                last = state
            if state == expected:
                return alarm
        else:
            print(f"[alarm] {alarm_name} not found yet")
        time.sleep(10)
    raise TimeoutError(f"Alarm {alarm_name} did not reach {expected} in {timeout_seconds}s")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--region", default="us-east-1")
    parser.add_argument("--log-group", default="/aws/lambda/lambda-rotation-mysql")
    parser.add_argument("--log-stream", default="manual-alarm-test")
    parser.add_argument("--alarm-name", default="pwrot-rotation-error-alarm")
    parser.add_argument("--simulate-only", action="store_true")
    parser.add_argument("--wait", type=int, default=240)
    parser.add_argument(
        "--message",
        default="[ERROR] simulated rotation failure for CloudWatch alarm test",
    )
    args = parser.parse_args()

    logs = boto3.client("logs", region_name=args.region)
    cw = boto3.client("cloudwatch", region_name=args.region)

    wait_for_stream(logs, args.log_group, args.log_stream)
    put_simulated_error(logs, args.log_group, args.log_stream, args.message)
    if args.simulate_only:
        print("[done] log event written; alarm evaluation is asynchronous")
        return

    wait_for_alarm_state(cw, args.alarm_name, "ALARM", args.wait)
    print("[ok] alarm fired from the simulated rotation error log")
    # CloudWatch evaluates the alarm on its own schedule (often 6-7 minutes
    # after the last error datapoint), so allow extra time for the OK transition.
    wait_for_alarm_state(cw, args.alarm_name, "OK", args.wait + 240)
    print("[ok] alarm returned to OK after the period without new errors")


if __name__ == "__main__":
    main()
