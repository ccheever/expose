# 20260504T032721Z N-PINK Volatile Result Intake

Lane: `N-PINK`
Attention: unattended / host-only
Status: intake ready / D6 incomplete

## Purpose

Add a host-only intake step for the future
`n-pink-current-keyboard-shell-volatile-002` result. The evidence watcher can
already export, copy, and review a Windows evidence zip; this adds a separate
classifier so the next agent can tell whether retained host evidence is absent,
needs attention, or is ready for operator visual classification.

The intake does not run `adb`, `fastboot`, flash, reboot, service tooling, or
any phone probe. It only reads retained collector and review summaries.

## Script

```text
scripts/intake-n-pink-volatile-keyboard-result.sh
```

Default behavior:

- finds the latest collector `summary.txt` under
  `$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-pink-volatile-evidence`;
- verifies the `-002` label and expected probe SHA
  `6fd0b26d103a532f19b0439a6b3420c055e4866bde4f1545d1a22b8cafccb18f`;
- reads the local review summary and drill summary when present;
- requires `review_status=passed`, `gap_count=0`, `probe_fastboot_ok=True`,
  and `restore_boot_ok=True` before treating host evidence as clean;
- keeps `d6_claim_allowed=no` because the volatile run cannot prove persistent
  rootfs, reboot persistence, power-cycle persistence, or non-operator
  reproduction.

Optional operator classifications:

```text
unknown
no-expose
d3-drm
d6-shell-no-keyboard
d6-shell-keyboard-pass
restore-failure
```

Only `d6-shell-keyboard-pass` with clean host evidence moves the lane to the
metadata-rootfs gate. It still does not claim D6.

## Launcher Hook

Future launches from `scripts/launch-n-pink-volatile-evidence-watch.sh` now
generate a collector hook that runs:

```text
scripts/collect-n-pink-volatile-keyboard-evidence.sh --review
scripts/intake-n-pink-volatile-keyboard-result.sh --collector-summary <latest-summary>
```

The currently running manual watcher still has its original collector-only
hook. If it fires, run the intake script manually against the generated
collector summary.

## Verification

```text
bash -n scripts/intake-n-pink-volatile-keyboard-result.sh
scripts/intake-n-pink-volatile-keyboard-result.sh --help
scripts/intake-n-pink-volatile-keyboard-result.sh
scripts/intake-n-pink-volatile-keyboard-result.sh --operator-result bogus
bash -n scripts/launch-n-pink-volatile-evidence-watch.sh
scripts/launch-n-pink-volatile-evidence-watch.sh --dry-run
sh -n <generated-hook-script>
```

Current no-evidence output is expected:

```text
collector_result=NO_VOLATILE_DRILL_YET
collector_label=n-pink-current-keyboard-shell-volatile-002
host_review_ok=no
intake_result=NO_VOLATILE_DRILL_YET
next_action=keep_watcher_running
intake_rc=3
```

## Next

Keep watcher `28179.npink-volatile-002-watch-20260504T030446Z` running. The
next phone action remains attended: run `n-pink-current-keyboard-shell-volatile-002`
and capture whether the built-in display shows `EXPOSE D6 SHELL` with visible
`STATUS`, `MARK PINKD6`, `READMARK`, and `DONE` keyboard input.
