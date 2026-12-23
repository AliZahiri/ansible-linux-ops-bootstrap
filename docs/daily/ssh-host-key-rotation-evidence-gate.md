# Add SSH host-key rotation evidence gate

<!-- daily-pr-task: ssh-host-key-rotation-evidence-gate -->

Rotating an SSH host key without a staged overlap can strand automation or make
operators disable host-key verification under pressure. This offline gate
validates non-secret rotation evidence: distinct previous and current
fingerprints, strict host-key checking, fresh verification, and an explicit
rollback window. An `overlap` record must keep rollback available until its
window closes; a `completed` record must prove the previous key was retired only
after that window ended.

The gate never reads private keys, opens an SSH connection, or prints key
material.

## Validation

```bash
python3 scripts/validate_ssh_host_key_rotation.py \
  examples/ssh-host-key-rotation.example.json \
  --now 2026-12-23T08:00:00Z
```

Run `python3 -m unittest discover -s tests` to verify overlap and completed
rotations pass while duplicate hosts, unchanged fingerprints, stale evidence,
disabled strict checking, closed rollback windows, and malformed timestamps
fail.
