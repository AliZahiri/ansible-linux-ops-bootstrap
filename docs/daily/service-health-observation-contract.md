# Add service health observation contract

<!-- daily-pr-task: service-health-observation-contract -->

A service-health alert should identify a recent observation and the unit that was checked. This offline contract validates non-secret systemd health evidence: a unique unit name, an explicit active state, a bounded restart count, and a timezone-aware observation timestamp. It does not query a host or restart a service.

## Portfolio Value

Connects host hardening with actionable, time-bounded service evidence so an alert can be investigated without implying a live host check.

## Validation

Run python3 -m unittest discover -s tests and confirm recent active units within restart budget pass while inactive, stale, duplicate, and over-budget observations fail.
