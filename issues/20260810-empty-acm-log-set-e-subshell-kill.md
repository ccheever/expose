# Empty acm.log — `set -e` killed the capture subshell (regression)

**Opened:** 2026-08-10
**Systems:** Operations, Stage0, Device Support
**Related:** `issues/20260809-s1b-token-write-uaccess.md`, LLP 0162 §12
**Severity:** blocked ALL evidence capture (dry + mark); fixed runner-only

## Symptom

Every recent dry/mark run produced a **0-byte `acm.log`** (no inventory
markers → A4/A5 fail) and no `acm-device.txt`. Not even the immediate
`echo "event=acm_preexisting_nodes …"` at the very top of the capture subshell
(before any wait) appeared. Independent snoops proved the console genuinely
enumerates (`/dev/ttyACM0` at ~40s, by-id link present, `crw-rw-rw-` writable),
so hardware/perms/by-id were all fine — the capture subshell's output simply
never landed.

## Root cause (reproduced off-line)

The by-id/hardening rework of `start_acm_capture` added, as the first real
statement in the subshell:

```sh
preexisting="$(echo /dev/ttyACM0 … | tr ' ' '\n' \
    | while read -r n; do [ -e "$n" ] && printf '%s ' "$n"; done)"
```

The script runs under `set -euo pipefail`. That pipeline exits **non-zero**
whenever the LAST-checked node is absent: the final `while` iteration runs
`[ -e /dev/ttyACM3 ]` (usually absent) → the loop's exit status is that `[ -e ]`
failure, and `pipefail` propagates it. A **variable assignment from a failing
command substitution** (`x="$(…)"`) is exactly the case where `set -e` fires —
so the subshell was **killed at that assignment, before its first `echo`**.
`acm.log` existed only because the `>"$evdir/acm.log"` redirect created/truncated
it; the subshell died with nothing written.

This matches every observation: even the pre-wait echo missing; bumping the
give-up counter 30→120 changing nothing (the death is before the loop); and the
regression starting exactly at the rework that introduced the line.

Reproduced deterministically off-line (no phone): the exact construct yields a
0-byte log; an explicit `if`-loop yields the echoes.

## Fix

Replace the fragile pipeline-assignment with an explicit `if`-loop, which
`set -e` exempts:

```sh
preexisting=""
for n in /dev/ttyACM0 /dev/ttyACM1 /dev/ttyACM2 /dev/ttyACM3; do
    if [ -e "$n" ]; then
        preexisting="$preexisting $n"
    fi
done
```

Verified on the bench (bash 5.3.9): `acm.log` now populates **live** — the
`event=acm_preexisting_nodes` line is present at 3s, mid-run, before the
capture window elapses. `stdbuf -o0 cat` continues to stream console output
unbuffered, so markers appear as they arrive. Applied to both the s1b and
N-CLEAR runners.

## Token-write path — confirmed clear of the same issue

- **Buffering:** the per-iteration dump writes to `token-channel-probe.log` via
  bash `>>` redirects (immediate `write(2)` for builtins; command output via
  `>>` is not stdio-full-buffered into oblivion), and the capture uses
  `stdbuf -o0`. No buffered-into-nothing failure mode.
- **set -e:** the only command-substitution assignment in the token loop,
  `acm_dev="$(cat acm-device.txt …)"`, was hardened to an `if` + `|| true` so a
  missing/racing file can't trip `set -e`. The token write itself is inside an
  `if ( printf … >"$cand" ) …; then` condition, which `set -e` exempts.
- **Ordering:** the `--dry-run` inventory grep runs AFTER `wait_session_return`
  (i.e. after the whole run and after `stop_acm_capture`), so the console has
  long appeared and the capture has recorded markers by check time.

## Status

Fixed and deployed to both runners; verified live on the bench without a phone.
The next dry/mark attempt will have a populated `acm.log`. Move to
`issues/closed/` after an attended run confirms markers are captured end-to-end.
