# 20260504T014710Z N-PINK Stale Poller Cleanup

Lane: `N-PINK`
Attention: unattended host hygiene
Status: cleaned
Classification: local process cleanup; no intentional phone run

## Purpose

Remove a stale local shell from an older session that was repeatedly polling
the Windows bench for N-PINK state. The process was older than two days and
matched the known unsafe preflight pattern for the next attended Pink run:
Windows `fastboot devices` plus Pink serial-pinned `adb get-state` polling.

## Finding

Local process scan found:

```text
pid=96835
pgid=96835
elapsed=02-18:20:28
command=/bin/zsh -c ... fastboot.exe devices ... adb.exe -s 003163628001520 get-state ...
```

The only child at first inspection was `sleep 4`. After sending `TERM` to the
parent, an orphaned `ssh` and `ugrep` in the same process group remained.

## Action

Stopped the local stale process group:

```sh
kill 96835
kill -TERM -96835
```

Follow-up local scan showed no remaining process matching:

```text
003163628001520|100\.85\.26\.90|fastboot devices|adb.*get-state|run-nothing-phone-persistent
```

## Result

The known stale local poller is gone. The attended volatile keyboard shell
capsule still requires a fresh preflight check before flashing, because another
operator shell or Windows-local process could be started later.
