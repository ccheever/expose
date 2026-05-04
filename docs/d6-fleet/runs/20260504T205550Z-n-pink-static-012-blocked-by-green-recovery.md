# 20260504T205550Z N-PINK Static 012 Blocked By Green Recovery

Lane: `N-PINK`
Attention: coordination only
Status: blocked; phone not run

## Summary

N-PINK static display discriminator `012` is built, staged, hash-verified on the
Windows bench, and guarded by a runner that now requires matching board claims
and unexpired filesystem locks. It was not run because the fleet recovery
context was still occupied by P-GREEN.

No N-PINK phone command, ADB, fastboot, reboot, flash, `say`, or metadata write
was run.

## Blocking State

At `2026-05-04T20:55:50Z`, build-machine showed an active detached Green
recovery watcher:

```text
SCREEN -dmS pgreen_restore_195752 ...
/bin/bash .../p-green-module-bind-audit-018-runs/20260504T195752Z/recovery-watch-detached.sh
```

The shared filesystem locks had also been extended:

```text
resource=pixel-destructive-write expires=2026-05-05T01:00:00Z owner=Codex P-GREEN
resource=build-machine-fastboot expires=2026-05-05T01:00:00Z owner=Codex P-GREEN
resource=build-machine-adb-server expires=2026-05-05T01:00:00Z owner=Codex P-GREEN
resource=build-machine-usb-p-green expires=2026-05-05T01:00:00Z owner=Codex P-GREEN
```

The local board still recorded an active attended P-GREEN operator context.
Under LLP 0134, unclear board/lock state and active recovery context stop phone
work, so N-PINK did not attempt to claim `operator`, `windows-bench-usb`, or
`sacrificial-installed-boot`.

## Next N-PINK Step

After P-GREEN records a clean release or the board owner explicitly hands off
the operator/recovery context, claim these for N-PINK:

```text
operator
windows-bench-usb
sacrificial-installed-boot
```

Then run:

```bash
scripts/run-n-pink-static-d6-display-012-attended.sh --execute
```

Keep Pink on the Windows cable. Do not move it to the powered hub and do not
type. The positive target is visible `EXPOSE D6 SHELL` and `PINK DISPLAY`,
followed by expected fastboot return and stock `boot_a` restore.
