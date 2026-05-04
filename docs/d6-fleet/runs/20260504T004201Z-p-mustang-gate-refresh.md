# P-MUSTANG Gate Refresh

Time: 2026-05-04T00:42:01Z
Lane: P-MUSTANG
Agent: Codex P-MUSTANG
Attention: unattended
Result: blocked/no phone run

## Purpose

Refresh the build-machine P-MUSTANG clean checkout to current `main` and verify
that the retained 017 evidence is still classified as non-actionable by the
replication gate. This keeps Porcelain parked as the controlled Pixel evidence
unit while P-GREEN remains blocked before unlock/restore/qualification.

## Inputs

- Device: no phone command; Porcelain remains stock Android.
- Source checkout: `/home/ccheever/projects/expose-p-mustang-main-20260504T004201Z`
- Stable symlink: `/home/ccheever/projects/expose-p-mustang-main`
- Source ref: `848311dc41c12cd018a5ee67212e8bd2a9b83fea`
- Retained 017 evidence: `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z`
- Prefix: `expose-pixel-d4-017`

## Commands

```sh
ssh build-machine 'git -C /home/ccheever/projects/expose-p-mustang-main-20260504T004201Z status --short --branch'
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && bash -n scripts/check-p-mustang-replication-gate.sh'
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && bash -n scripts/compare-pixel-usb-evidence-signals.sh'
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && ./scripts/check-p-mustang-replication-gate.sh --candidate-prefix expose-pixel-d4-017 /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z'
```

The gate output was retained at:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z/p-mustang-gate-refresh-20260504T004201Z.txt
```

Output SHA-256:

```text
be270cf3f71bc918ab0e0d87ca4999cbd5b9c4a203d47d90a36a2836b6883b7f
```

## Result

The gate script exited `3` with:

```text
gate_result=BLOCKED_MATCHES_P_MUSTANG_017
gate_reason=candidate does not improve or sharpen the 017 split
```

The compared signals matched the original split: marker complete, role/desired
role at host, normal Type-C orientation, xHCI/root hubs present, but no
downstream `1-1`/`2-1`, no HID/input, and no positive `usb_comm=true` signal.

## Interpretation

This refresh does not reopen Porcelain. It confirms the current scripts and
retained 017 evidence still enforce the board rule: no more P-MUSTANG phone
payloads until a source-backed, non-role-ladder Pixel candidate produces an
actionable delta, currently expected from P-GREEN after its restore and
qualification gates.

## Summary

```text
lane=P-MUSTANG
classification=blocked
phone_commands=none
source_ref=848311dc41c12cd018a5ee67212e8bd2a9b83fea
snapshot=/home/ccheever/projects/expose-p-mustang-main-20260504T004201Z
gate_exit=3
gate_result=BLOCKED_MATCHES_P_MUSTANG_017
gate_output_sha256=be270cf3f71bc918ab0e0d87ca4999cbd5b9c4a203d47d90a36a2836b6883b7f
p_mustang_reopened=no
next_unattended=monitor P-GREEN restore/qualification/MAX77759 phone evidence
```
