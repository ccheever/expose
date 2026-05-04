# 20260504T003309Z P-MUSTANG Replication Gate Checker

Lane: `P-MUSTANG`
Attention: unattended
Status: complete
Classification: host-side evidence gate / no phone run

## Purpose

Make the conditional P-MUSTANG controlled-replication path machine-checkable.
The new checker evaluates a future candidate Pixel USB evidence bundle against
the P-MUSTANG 017 baseline and says whether the evidence is enough for board
review. It never authorizes a phone run by itself.

## Artifact

- Script: `scripts/check-p-mustang-replication-gate.sh`
- Default baseline on `build-machine`:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z`
- Default baseline prefix: `expose-pixel-d4-017`
- Underlying comparator:
  `scripts/compare-pixel-usb-evidence-signals.sh`

The checker returns:

- `0` when a candidate is ready for board review;
- `3` when evidence is valid but does not reopen P-MUSTANG;
- `1` for missing or malformed evidence;
- `2` for usage errors.

## Verification

- `bash -n scripts/check-p-mustang-replication-gate.sh`
- `git diff --check -- scripts/check-p-mustang-replication-gate.sh`
- Synthetic blocked fixture: candidate identical to the 017 split returned
  `gate_result=BLOCKED_MATCHES_P_MUSTANG_017` and exit code `3`.
- Synthetic ready fixture: candidate added current host/source, downstream
  `1-1`, HID, input, and `usb_comm capable true`; the checker returned
  `gate_result=READY_FOR_BOARD_REVIEW` and exit code `0`.

## Result

This sharpens the P-MUSTANG reopen rule without changing the lane state.
Porcelain remains blocked and stock until a real P-GREEN phone result or other
board-approved source-backed non-role-ladder candidate passes this gate and the
board assigns a controlled replication back to P-MUSTANG.
