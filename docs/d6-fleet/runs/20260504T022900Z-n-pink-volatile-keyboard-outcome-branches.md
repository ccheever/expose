# 20260504T022900Z N-PINK Volatile Keyboard Outcome Branches

Lane: `N-PINK`
Attention: unattended static prep
Status: ready

## Purpose

Define the immediate branch table for the attended
`n-pink-current-keyboard-shell-volatile-002` run. This keeps N-PINK moving after
the operator run without conflating a volatile keyboard success with D6.

## Inputs

- Run capsule:
  `docs/d6-fleet/runs/20260504T013951Z-n-pink-volatile-keyboard-shell-run-capsule.md`
- Status watcher:
  `scripts/watch-n-pink-lane-status.sh`
- Evidence collector:
  `scripts/collect-n-pink-volatile-keyboard-evidence.sh --review`
- D6 manifest template:
  `docs/d6-fleet/templates/n-pink-d6-claimed-run.manifest.template`

## Branch Table

| Result | Meaning | Immediate next action |
| --- | --- | --- |
| No Windows drill/zip appears | The attended drill likely has not run or did not retain evidence. | Keep watcher running; do not change D6 state. |
| Drill/zip appears, local review fails restore or hash checks | Installed `boot_a` route is not clean enough to build on. | Stop phone work; inspect review gaps and recovery state before any next run. |
| Built-in screen shows no Expose text | Current volatile shell route regressed display. | Do not run metadata candidate; compare against the photo-positive `060c` run and prepare a display-regression note. |
| Expose shell appears but physical keyboard input does not | Display route works, input route still blocked. | Do not run metadata candidate; inspect keyboard-host candidate and USB topology assumptions before another attended run. |
| `STATUS`, `MARK PINKD6`, `READMARK`, and `DONE` visibly pass | Pink has visible keyboard-shell input on the installed route. | Copy the D6 manifest template to a run-specific manifest and set only display/input/route gates that the evidence proves; keep rootfs/persistence/reproduction gates `no`. Then prepare the metadata-rootfs destructive gate for operator/sign-off review. |
| Phone needs recovery beyond stock `boot_a` restore | The route is unsafe as a stepping stone. | Record recovery path and stop N-PINK phone work until the board updates risk. |

## Non-D6 Reminder

The volatile keyboard run writes only `/tmp/expose-control`. Even a perfect
visible keyboard session still does not prove:

- rootfs write/readback;
- reboot persistence;
- physical power-cycle persistence;
- non-operator reproduction.

D6 remains incomplete until those gates pass on the same N-PINK route.
