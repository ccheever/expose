# P-MUSTANG D6 Checklist Status Surface

**Time:** 2026-05-05T08:30:54Z
**Lane:** P-MUSTANG / Porcelain
**Result:** ready audit tooling, D6 still incomplete
**Touches phone:** no
**Mutates board or locks:** no

## Change

The P-MUSTANG D6 completion auditor now emits a prompt-to-artifact checklist
alongside the existing pass/gap stream. The checklist maps each D6 requirement
to the concrete fields and evidence surfaces that must pass before Porcelain
can claim D6:

- lane identity;
- Expose kernel active;
- Expose PID 1;
- no stock init;
- repeatable host boot;
- built-in display text;
- USB keyboard shell input;
- reviewed rootfs staging bundle;
- rootfs write/readback;
- reboot persistence;
- power-cycle persistence;
- image source, partition, and recovery documentation;
- non-operator reproduction;
- evidence-control transition.

`scripts/check-p-mustang-max77759-intake.sh` preserves those checklist statuses
in its status file, `scripts/check-p-mustang-lane-status.sh` carries them into
the ordinary P-MUSTANG no-device status surface, and
`scripts/prepare-p-mustang-018-wakeup-packet.sh` now copies them into the
authoritative wake-up packet summary and operator handoff.

## Current Porcelain Audit Result

The live no-device status remains blocked:

- `d6_completion_audit_status=FAIL`
- `gap_count=25`
- `d6_audit_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence`
- `d6_checklist_lane_identity_status=PASS`
- `d6_checklist_rootfs_bundle_review_status=PASS`
- all remaining D6 completion checklist statuses are `GAP`

This makes the current useful state explicit: Porcelain has the right lane
identity and a reviewed host-side rootfs bundle, but it still lacks all on-phone
D6 proof for Expose boot identity, built-in shell display, keyboard input,
rootfs write/readback, persistence, recovery/reproduction, and evidence-control
transition.

## Verification

All verification was no-device:

```sh
bash -n scripts/audit-p-mustang-d6-completion.sh \
  scripts/check-p-mustang-max77759-intake.sh \
  scripts/check-p-mustang-lane-status.sh \
  scripts/test-p-mustang-d6-completion-audit.sh \
  scripts/test-p-mustang-status-d6-manifest.sh
./scripts/test-p-mustang-d6-completion-audit.sh
./scripts/test-p-mustang-status-d6-manifest.sh
./scripts/test-p-mustang-018-wakeup-packet.sh
./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
./scripts/test-p-mustang-018-attended-preflight.sh
./scripts/test-p-mustang-watcher-source-ref-env.sh
./scripts/test-p-mustang-018-wakeup-packet-current.sh
./scripts/check-p-mustang-lane-status.sh
```

`check-p-mustang-lane-status.sh` still exits `3` as expected because D6 is
incomplete and 018 execution is operator/claim/lock blocked.
