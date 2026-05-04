# P-MUSTANG Replication Audit Path

Time: 2026-05-04T01:09:13Z
Lane: P-MUSTANG
Agent: Codex P-MUSTANG
Attention: unattended
Result: ready tooling/no phone run

## Purpose

Update the blocked P-MUSTANG controlled-replication capsule so a future
board-assigned Porcelain replication has an explicit post-run audit path:

- `scripts/check-p-mustang-replication-gate.sh` decides whether a USB evidence
  bundle is ready for board review.
- `scripts/scan-p-mustang-replication-candidates.sh` discovers completed
  Pixel evidence candidates.
- `scripts/audit-p-mustang-d6-completion.sh` is required before any D6 claim.

This is documentation-only. P-GREEN still has no reviewed MAX77759 phone-run
evidence, and the board has not assigned a new source-backed variable back to
Porcelain.

## Verification

Local checks:

```text
bash -n scripts/audit-p-mustang-d6-completion.sh scripts/check-p-mustang-replication-gate.sh scripts/scan-p-mustang-replication-candidates.sh scripts/compare-pixel-usb-evidence-signals.sh
git diff --check -- docs/d6-fleet/runs/20260504T002411Z-p-mustang-controlled-replication-gate.md docs/d6-fleet/lanes/p-mustang.md docs/d6-fleet/runs/20260504T010913Z-p-mustang-replication-audit-path.md
```

Build-machine retained 017 audit from the clean P-MUSTANG checkout:

```text
repo_ref=6eb1aba
repo_status=0
audit_result=FAIL_D6_INCOMPLETE
audit_exit=3
```

## Interpretation

The future Porcelain path is now fail-closed at two different levels. A
candidate with improved USB evidence can reopen board review, but only a full
P-MUSTANG D6 manifest plus rootfs/persistence/reproduction evidence can pass
the D6 completion auditor.

## Summary

```text
lane=P-MUSTANG
classification=ready-tooling
phone_commands=none
capsule=docs/d6-fleet/runs/20260504T002411Z-p-mustang-controlled-replication-gate.md
audit_script=scripts/audit-p-mustang-d6-completion.sh
current_017_audit=FAIL_D6_INCOMPLETE
p_mustang_reopened=no
```
