# P-MUSTANG Replication Candidate Scanner

Time: 2026-05-04T00:47:27Z
Lane: P-MUSTANG
Agent: Codex P-MUSTANG
Attention: unattended
Result: ready tooling/no phone run

## Purpose

Add a read-only scanner that finds Pixel evidence bundles with
`*-marker-done.txt` and runs the existing P-MUSTANG replication gate against
each candidate. This makes the next P-GREEN MAX77759 phone evidence easier to
consume without touching Porcelain or weakening the board gate.

## Artifact

- Script: `scripts/scan-p-mustang-replication-candidates.sh`
- Default evidence root:
  `$HOME/expose-build/firmware/pixel-10-pro-xl/probe-evidence`
- Default baseline:
  `$HOME/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z`
- Default baseline prefix: `expose-pixel-d4-017`

The script is only a scanner. It never authorizes a P-MUSTANG phone run. A
`READY_FOR_BOARD_REVIEW` result still requires board review and a filled
Porcelain controlled-replication capsule.

## Verification

Local syntax/help:

```sh
bash -n scripts/scan-p-mustang-replication-candidates.sh
scripts/scan-p-mustang-replication-candidates.sh --help
```

Synthetic fixtures:

```text
rc_all=0
blocked  | BLOCKED_MATCHES_P_MUSTANG_017 | expose-pixel-d4-blocked
ready    | READY_FOR_BOARD_REVIEW        | expose-pixel-d4-ready
scan_result=READY_CANDIDATE_FOUND

rc_blocked=3
blocked  | BLOCKED_MATCHES_P_MUSTANG_017 | expose-pixel-d4-blocked
scan_result=NO_READY_CANDIDATES
```

Build-machine real retained evidence scan:

```sh
/tmp/p-mustang-scan-script/scan-p-mustang-replication-candidates.sh \
  --evidence-root /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence \
  --baseline-dir /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z \
  --baseline-prefix expose-pixel-d4-017
```

Result:

```text
blocked  | BLOCKED_NO_ACTIONABLE_USB_DELTA | expose-pixel-d4-014 | /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T202711Z/durable-014-attended-wait/aconfig
scanned=1
ready=0
malformed=0
scan_result=NO_READY_CANDIDATES
scan_exit=3
```

## Interpretation

No retained Pixel evidence currently reopens P-MUSTANG. The scanner is ready for
the future Green MAX77759 evidence bundle, but Porcelain remains parked until a
candidate reaches `READY_FOR_BOARD_REVIEW` and the board assigns controlled
replication.

## Summary

```text
lane=P-MUSTANG
classification=ready-tooling
phone_commands=none
script=scripts/scan-p-mustang-replication-candidates.sh
synthetic_ready_exit=0
synthetic_blocked_exit=3
build_machine_scan_exit=3
build_machine_scan_result=NO_READY_CANDIDATES
p_mustang_reopened=no
next_unattended=scan future P-GREEN MAX77759 evidence once it exists
```
