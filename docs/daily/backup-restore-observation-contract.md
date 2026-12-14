# Add backup restore observation contract

<!-- daily-pr-task: backup-restore-observation-contract -->

A backup artifact is not recovery evidence until a restore observation identifies it and records integrity metadata. This offline contract validates a unique backup identifier, a lowercase SHA-256 checksum, an explicit restore result, and a timezone-aware observation timestamp. It does not access backup content or host credentials.

## Portfolio Value

Completes the backup story with non-secret, reviewable restore evidence instead of treating artifact existence as proof of recoverability.

## Validation

Run python3 -m unittest discover -s tests and confirm confirmed restores with lowercase SHA-256 metadata pass while invalid, duplicate, unconfirmed, or unzoned observations fail.
