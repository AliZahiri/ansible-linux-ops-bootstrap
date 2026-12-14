from __future__ import annotations

from datetime import datetime


def _time(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None and parsed.utcoffset() is not None else None


def service_health_observation_violations(observations: object, *, now: datetime, maximum_age_seconds: int = 300, maximum_restarts: int = 5) -> tuple[str, ...]:
    if now.tzinfo is None or now.utcoffset() is None or not isinstance(maximum_age_seconds, int) or isinstance(maximum_age_seconds, bool) or maximum_age_seconds < 1 or not isinstance(maximum_restarts, int) or isinstance(maximum_restarts, bool) or maximum_restarts < 0:
        raise ValueError('invalid service health policy')
    if not isinstance(observations, list) or not observations:
        return ('observations_must_be_a_non_empty_list',)
    violations: list[str] = []
    seen: set[str] = set()
    for position, observation in enumerate(observations):
        prefix = f'observation_{position}'
        if not isinstance(observation, dict):
            violations.append(f'{prefix}:observation_must_be_an_object')
            continue
        unit = observation.get('unit')
        if not isinstance(unit, str) or not unit.strip():
            violations.append(f'{prefix}:unit_is_required')
        elif unit in seen:
            violations.append(f'{prefix}:unit_must_be_unique')
        else:
            seen.add(unit)
        if observation.get('active_state') is not True:
            violations.append(f'{prefix}:active_state_must_be_true')
        restarts = observation.get('restart_count')
        if not isinstance(restarts, int) or isinstance(restarts, bool) or not 0 <= restarts <= maximum_restarts:
            violations.append(f'{prefix}:restart_count_exceeds_budget')
        observed_at = _time(observation.get('observed_at'))
        if observed_at is None or not 0 <= (now - observed_at).total_seconds() <= maximum_age_seconds:
            violations.append(f'{prefix}:observation_is_invalid_stale_or_future_dated')
    return tuple(violations)
