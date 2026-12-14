from __future__ import annotations

from datetime import datetime
import re

_CHECKSUM = re.compile(r'sha256:[0-9a-f]{64}\Z')


def _time(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None and parsed.utcoffset() is not None else None


def backup_restore_observation_violations(observations: object) -> tuple[str, ...]:
    if not isinstance(observations, list) or not observations:
        return ('restore_observations_must_be_a_non_empty_list',)
    violations: list[str] = []
    seen: set[str] = set()
    for position, observation in enumerate(observations):
        prefix = f'observation_{position}'
        if not isinstance(observation, dict):
            violations.append(f'{prefix}:observation_must_be_an_object')
            continue
        backup_id = observation.get('backup_id')
        if not isinstance(backup_id, str) or not backup_id.strip():
            violations.append(f'{prefix}:backup_id_is_required')
        elif backup_id in seen:
            violations.append(f'{prefix}:backup_id_must_be_unique')
        else:
            seen.add(backup_id)
        checksum = observation.get('checksum')
        if not isinstance(checksum, str) or not _CHECKSUM.fullmatch(checksum):
            violations.append(f'{prefix}:checksum_must_be_sha256')
        if observation.get('restored') is not True:
            violations.append(f'{prefix}:restore_must_be_confirmed')
        if _time(observation.get('observed_at')) is None:
            violations.append(f'{prefix}:observed_at_must_be_timezone_aware')
    return tuple(violations)
