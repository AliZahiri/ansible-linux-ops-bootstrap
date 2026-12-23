from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import sys


_FINGERPRINT = re.compile(r"SHA256:[A-Za-z0-9+/]{43}=?\Z")
_STAGES = frozenset({"overlap", "completed"})


def _timestamp(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None and parsed.utcoffset() is not None else None


def ssh_host_key_rotation_violations(
    records: object,
    *,
    now: datetime,
    maximum_age_seconds: int = 2592000,
) -> tuple[str, ...]:
    """Validate staged host-key rotation evidence without reading key material."""
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("current time must be timezone-aware")
    if (
        not isinstance(maximum_age_seconds, int)
        or isinstance(maximum_age_seconds, bool)
        or maximum_age_seconds <= 0
    ):
        raise ValueError("maximum age seconds must be positive")
    if not isinstance(records, list) or not records:
        return ("at_least_one_host_key_rotation_record_is_required",)

    violations: list[str] = []
    seen_hosts: set[str] = set()
    for index, record in enumerate(records):
        prefix = f"record_{index}"
        if not isinstance(record, dict):
            violations.append(f"{prefix}:record_must_be_an_object")
            continue

        host = record.get("host")
        normalized_host = host.strip().lower() if isinstance(host, str) else ""
        if not normalized_host:
            violations.append(f"{prefix}:host_is_required")
        elif normalized_host in seen_hosts:
            violations.append(f"{prefix}:host_must_be_unique")
        seen_hosts.add(normalized_host)

        previous = record.get("previous_fingerprint")
        current = record.get("current_fingerprint")
        for field, fingerprint in (
            ("previous_fingerprint", previous),
            ("current_fingerprint", current),
        ):
            if not isinstance(fingerprint, str) or not _FINGERPRINT.fullmatch(fingerprint):
                violations.append(f"{prefix}:{field}_must_be_an_openssh_sha256_value")
        if (
            isinstance(previous, str)
            and isinstance(current, str)
            and _FINGERPRINT.fullmatch(previous)
            and _FINGERPRINT.fullmatch(current)
            and previous == current
        ):
            violations.append(f"{prefix}:previous_and_current_fingerprints_must_differ")

        stage = record.get("stage")
        if stage not in _STAGES:
            violations.append(f"{prefix}:stage_must_be_overlap_or_completed")

        if record.get("strict_host_key_checking") is not True:
            violations.append(f"{prefix}:strict_host_key_checking_must_be_enabled")

        rotated_at = _timestamp(record.get("rotated_at"))
        verified_at = _timestamp(record.get("verified_at"))
        rollback_until = _timestamp(record.get("rollback_until"))
        for field, timestamp in (
            ("rotated_at", rotated_at),
            ("verified_at", verified_at),
            ("rollback_until", rollback_until),
        ):
            if timestamp is None:
                violations.append(f"{prefix}:{field}_must_be_timezone_aware")

        if rotated_at is not None and not 0 <= (now - rotated_at).total_seconds() <= maximum_age_seconds:
            violations.append(f"{prefix}:rotation_is_not_fresh")
        if verified_at is not None:
            if not 0 <= (now - verified_at).total_seconds() <= maximum_age_seconds:
                violations.append(f"{prefix}:verification_is_not_fresh")
            if rotated_at is not None and verified_at < rotated_at:
                violations.append(f"{prefix}:verification_must_follow_rotation")
        if rollback_until is not None and rotated_at is not None and rollback_until <= rotated_at:
            violations.append(f"{prefix}:rollback_window_must_follow_rotation")

        rollback_available = record.get("rollback_available")
        if not isinstance(rollback_available, bool):
            violations.append(f"{prefix}:rollback_available_must_be_explicit")
        elif stage == "overlap":
            if rollback_available is not True:
                violations.append(f"{prefix}:overlap_stage_requires_rollback")
            if rollback_until is not None and rollback_until <= now:
                violations.append(f"{prefix}:overlap_rollback_window_must_be_open")
        elif stage == "completed":
            retired_at = _timestamp(record.get("previous_key_retired_at"))
            if retired_at is None:
                violations.append(f"{prefix}:completed_stage_requires_previous_key_retired_at")
            elif retired_at > now:
                violations.append(f"{prefix}:previous_key_retired_at_must_not_be_future_dated")
            if rollback_available is not False:
                violations.append(f"{prefix}:completed_stage_must_disable_rollback")
            if retired_at is not None and rollback_until is not None and retired_at < rollback_until:
                violations.append(f"{prefix}:previous_key_must_remain_until_rollback_window_ends")

    return tuple(violations)


def ssh_host_key_rotation_is_safe(records: object, **policy: object) -> bool:
    return not ssh_host_key_rotation_violations(records, **policy)


def _parse_now(value: str) -> datetime:
    parsed = _timestamp(value)
    if parsed is None:
        raise ValueError("--now must be a timezone-aware ISO-8601 timestamp")
    return parsed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate staged SSH host-key rotation evidence.")
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--now", required=True, help="timezone-aware ISO-8601 evaluation time")
    parser.add_argument("--maximum-age-seconds", type=int, default=2592000)
    args = parser.parse_args(argv)
    try:
        records = json.loads(args.evidence.read_text(encoding="utf-8"))
        violations = ssh_host_key_rotation_violations(
            records,
            now=_parse_now(args.now),
            maximum_age_seconds=args.maximum_age_seconds,
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
        print(json.dumps({"error": str(error), "status": "error"}, sort_keys=True))
        return 2
    report = {"status": "pass" if not violations else "fail", "violations": list(violations)}
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if not violations else 1


if __name__ == "__main__":
    raise SystemExit(main())
