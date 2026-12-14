import unittest
from datetime import datetime, timezone

from scripts.validate_service_health_observation import service_health_observation_violations

NOW = datetime(2026, 10, 19, 12, tzinfo=timezone.utc)


class ServiceHealthObservationTests(unittest.TestCase):
    def test_recent_active_service_passes(self):
        observation = {'unit': 'nginx.service', 'active_state': True, 'restart_count': 1, 'observed_at': '2026-10-19T11:59:00Z'}
        self.assertEqual((), service_health_observation_violations([observation], now=NOW))

    def test_inactive_stale_and_duplicate_service_fails(self):
        observation = {'unit': 'nginx.service', 'active_state': False, 'restart_count': 6, 'observed_at': '2025-01-01T00:00:00Z'}
        violations = service_health_observation_violations([observation, observation], now=NOW)
        self.assertIn('observation_0:active_state_must_be_true', violations)
        self.assertIn('observation_0:restart_count_exceeds_budget', violations)
        self.assertIn('observation_0:observation_is_invalid_stale_or_future_dated', violations)
        self.assertIn('observation_1:unit_must_be_unique', violations)

    def test_invalid_policy_fails_fast(self):
        with self.assertRaises(ValueError):
            service_health_observation_violations([], now=NOW, maximum_restarts=-1)
