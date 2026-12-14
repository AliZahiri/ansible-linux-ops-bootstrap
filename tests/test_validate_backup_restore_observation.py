import unittest

from scripts.validate_backup_restore_observation import backup_restore_observation_violations


class BackupRestoreObservationTests(unittest.TestCase):
    def test_confirmed_restore_with_checksum_passes(self):
        observation = {'backup_id': 'backup-42', 'checksum': 'sha256:' + 'a' * 64, 'restored': True, 'observed_at': '2026-10-19T12:00:00Z'}
        self.assertEqual((), backup_restore_observation_violations([observation]))

    def test_invalid_checksum_unconfirmed_duplicate_and_unzoned_restore_fail(self):
        observation = {'backup_id': 'backup-42', 'checksum': 'bad', 'restored': False, 'observed_at': '2026-10-19T12:00:00'}
        violations = backup_restore_observation_violations([observation, observation])
        self.assertIn('observation_0:checksum_must_be_sha256', violations)
        self.assertIn('observation_0:restore_must_be_confirmed', violations)
        self.assertIn('observation_0:observed_at_must_be_timezone_aware', violations)
        self.assertIn('observation_1:backup_id_must_be_unique', violations)
