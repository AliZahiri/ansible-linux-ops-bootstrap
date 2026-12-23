import unittest
from datetime import datetime, timezone

from scripts.validate_ssh_host_key_rotation import (
    ssh_host_key_rotation_is_safe,
    ssh_host_key_rotation_violations,
)


NOW = datetime(2026, 12, 23, 8, 0, tzinfo=timezone.utc)
OLD = "SHA256:" + "A" * 43
NEW = "SHA256:" + "B" * 43


def overlap_record() -> dict[str, object]:
    return {
        "host": "api-1.example.com",
        "previous_fingerprint": OLD,
        "current_fingerprint": NEW,
        "stage": "overlap",
        "strict_host_key_checking": True,
        "rotated_at": "2026-12-20T08:00:00Z",
        "verified_at": "2026-12-21T08:00:00Z",
        "rollback_until": "2026-12-27T08:00:00Z",
        "rollback_available": True,
    }


class SSHHostKeyRotationEvidenceTests(unittest.TestCase):
    def test_open_overlap_with_verified_new_key_passes(self):
        self.assertTrue(ssh_host_key_rotation_is_safe([overlap_record()], now=NOW))

    def test_completed_rotation_requires_retirement_after_overlap(self):
        record = overlap_record()
        record.update(
            {
                "stage": "completed",
                "rollback_until": "2026-12-22T08:00:00Z",
                "rollback_available": False,
                "previous_key_retired_at": "2026-12-22T09:00:00Z",
            }
        )
        self.assertEqual((), ssh_host_key_rotation_violations([record], now=NOW))

    def test_duplicate_host_and_same_fingerprint_fail(self):
        first = overlap_record()
        second = {**overlap_record(), "host": "API-1.EXAMPLE.COM", "current_fingerprint": OLD}
        violations = ssh_host_key_rotation_violations([first, second], now=NOW)
        self.assertIn("record_1:host_must_be_unique", violations)
        self.assertIn("record_1:previous_and_current_fingerprints_must_differ", violations)

    def test_overlap_cannot_disable_rollback_or_use_stale_evidence(self):
        record = overlap_record()
        record.update(
            {
                "rollback_available": False,
                "rollback_until": "2026-12-22T08:00:00Z",
                "verified_at": "2026-01-01T08:00:00Z",
            }
        )
        violations = ssh_host_key_rotation_violations([record], now=NOW)
        self.assertIn("record_0:verification_is_not_fresh", violations)
        self.assertIn("record_0:overlap_stage_requires_rollback", violations)
        self.assertIn("record_0:overlap_rollback_window_must_be_open", violations)

    def test_malformed_evidence_and_naive_timestamp_fail(self):
        record = overlap_record()
        record.update(
            {
                "previous_fingerprint": "private-key-material",
                "verified_at": "2026-12-21T08:00:00",
                "strict_host_key_checking": False,
            }
        )
        violations = ssh_host_key_rotation_violations([record], now=NOW)
        self.assertIn("record_0:previous_fingerprint_must_be_an_openssh_sha256_value", violations)
        self.assertIn("record_0:verified_at_must_be_timezone_aware", violations)
        self.assertIn("record_0:strict_host_key_checking_must_be_enabled", violations)

    def test_empty_input_and_invalid_policy_fail(self):
        self.assertEqual(
            ("at_least_one_host_key_rotation_record_is_required",),
            ssh_host_key_rotation_violations([], now=NOW),
        )
        with self.assertRaises(ValueError):
            ssh_host_key_rotation_violations([overlap_record()], now=NOW, maximum_age_seconds=0)


if __name__ == "__main__":
    unittest.main()
