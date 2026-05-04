# 20260504T104001Z P-GREEN Module/Bind Audit 018 Local Attended Launcher

Lane: `P-GREEN`
Attention: host-only safety tooling / dry-run
Status: ready, no phone command

## Purpose

Added a local Mac launcher for the staged P-GREEN 018 module/bind audit. The
remote build-machine runner already enforces current P-GREEN board claims and
filesystem locks before touching Green; this wrapper closes the remaining
operator-timing gap by watching the remote run summaries and speaking only the
two required cable prompts.

The wrapper does not create claims, locks, or any phone command by itself.

## Script

```text
path=scripts/run-p-green-module-bind-audit-018-attended-local.sh
sha256=84111810fca6ec57b4ca38de7a26f61543b44a3a836317289d9c5863f8a82b48
remote_repo=/home/ccheever/projects/expose-p-green-rootfs-capsule-work
remote_build_root=/home/ccheever/expose-build
hub_dwell_seconds=60
```

## Dry Run

```text
local_summary=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-attended-local/20260504T104001Z/summary.txt
execute=no
previous_wrapper_summary=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-runs/20260504T095111Z/summary.txt
dry_run=1
next_step=claim P-GREEN board rows and locks, sync board to the remote checkout, then rerun with --execute
```

## Execute Shape

After a fresh board reread and matching P-GREEN locks, run from this Mac:

```bash
./scripts/run-p-green-module-bind-audit-018-attended-local.sh --execute
```

The local wrapper starts the guarded remote command:

```bash
cd /home/ccheever/projects/expose-p-green-rootfs-capsule-work &&
EXPOSE_BUILD_ROOT=/home/ccheever/expose-build \
  ./scripts/run-p-green-module-bind-audit-018.sh --execute --attended-hub-ack
```

It then waits for the new remote wrapper summary, waits for the underlying
`fastboot_boot_probe_done=1` marker, says the Green hub-move prompt, waits 60
seconds for the t+8/t+28 retained snapshots, and says the Green return-to-
build-machine prompt for stock restore.

## Result

`ready`: local syntax and dry-run passed. P-GREEN 018 remains blocked on the
shared `operator`/`powered-hub-keyboard` queue and current P-GREEN board/lock
claims.
