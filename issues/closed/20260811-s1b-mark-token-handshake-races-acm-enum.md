# S1b `--execute` MARK write blocked: Exact token handshake races (and loses to) ACM enumeration

**Opened:** 2026-08-11
**Systems:** Device Support (Nothing s1b / rung 7a), Stage0, Exact Native, USB/ACM
**Related:** LLP 0162, LLP 0157 rung 7, `issues/20260811-inventory-hash-only-reduced-snapshot.md`,
`issues/20260809-s1b-token-write-uaccess.md`, canonical triplet re-pin (main `87502a7`, gate `c4b4621d`)
**Severity:** blocks the attended 7a `metadata` persistence write (dry run unaffected)

## Symptom

`run-n-silver-s1b-7a-attended.sh --execute` on N-SILVER aborts with:
`token write opened successfully but the device never acknowledged (marker=token-received absent)`.
No `metadata` write occurs (`marker=written` count = 0); the runner recovers the
phone to stock. The **dry run passes** on the same session/images.

## Root cause — deterministic timing race

From `…/d6-bundles/20260811T112928Z-n-silver-s1b/04-write/acm.log`:

- The MARK image (`bootimg-exactphone-n-silver-s1b-mark-from-acm163-190`, canonical
  gate `c4b4621d`) boots, loads touch modules, **mounts `metadata` f2fs read-write
  successfully** (`payload_remount_path … metadata_rw … result=ok`), and arms the
  Exact touch UI (`payload_exact_touch_begin … marker_mode=s1b-mark touch_wait=300`).
- The Exact host then **fails at ~10s** (line 404):
  `Exact DRM presentation … Stage0PhoneIntegrationNonCredit failed: S1b marker
  unavailable: marker handshake must be TOKEN <value>; orderly shutdown is
  unavailable before initial projection acceptance; targeted Drop/reap follows`.
- `payload_done … failures=1` → `stage0_payload_exit … status=1 elapsed=10`.
- The control plane then runs (accepts only `status|reboot|panic`).
- Host-side, the ttyACM console does not finish enumerating until **~40s** (the
  degraded/latent link noted in the inventory ticket). The host *does* open
  `/dev/ttyACM0` and write `TOKEN …` successfully — but at ~40s, **after** the
  phone's payload already exited at ~10s. The control plane ignores it, so
  `marker=token-received` is never emitted → `acm_giving_up reason=no-fresh-console`.

So the MARK Exact host demands the token at **initial projection (~10s)**, but the
token cannot be delivered until the console enumerates (**~40s**). The MARK flow
loses this race deterministically. The dry run is immune because its read-only
inventory flow has no token handshake gate.

## Implication

The canonical MARK image (triplet re-pinned in `87502a7`) was very likely **never
validated end-to-end through a full `--execute`** — only the dry/inventory path
was exercised during the recent hash-only determinism work. This is the first
attempted `--execute` on it, and it cannot complete.

## Fix options (to investigate — not yet chosen)

1. **Phone/image side (preferred):** the Exact host should **block/poll for the
   `TOKEN <value>` on the marker channel up to `touch_wait`** instead of failing
   the handshake at initial projection when the channel is empty. Requires a MARK
   image rebuild (the s1b gate build path, which produced the canonical triplet).
2. **Runner/host side:** deliver the token through a channel available at boot
   (e.g. embedded in the image/cmdline or a pre-seeded file the payload reads),
   removing the dependency on ~40s ACM enumeration. Larger design change.
3. **Link side:** determine whether the ~40s ACM enumeration is a fixable
   regression (cable/port/hub/gadget config) that could bring enum under the
   Exact host's ~10s start — the dry run tolerates it, so it has been latent.

## State

Phone clean (`device`, `boot_completed=1`), no `metadata` write, session cleaned
up. Dry run PASS still stands. Attended 7a write is blocked pending one of the
fixes above; owner released from the bench (physical taps/power-cycle are only
reached after the handshake succeeds).

## Resolution (2026-08-12) — RESOLVED

Two fixes to `tools/exact-native-host/src/main.rs`, both validated on N-SILVER:
1. `2aea6ed` — `MARKER_TOKEN_WAIT_SECONDS` 15→120 and `read_token_handshake`
   loops past non-`TOKEN` lines under one shared deadline (fixes the ~10s
   early-abort vs ~40s ACM enum race).
2. `587cfb4` — `read_stage0_acm_line` drains oversized (>128-byte) noise lines
   and resyncs to the next newline instead of erroring, and `read_token_handshake`
   substring-matches `TOKEN ` (tolerating a garbled prefix) and skips bad
   candidates until the deadline (fixes the shared-channel
   `marker_token_line_exceeds_128_bytes` framing failure the first fix exposed).

Built into gate `c438b484` (plain-cargo musl/zig harness), triplet 198/199/200
on Builder 3, runner re-pinned (`1d7f49a`). The attended 7a `--execute` then
completed end to end: `marker=written` + post-power-cycle `marker=readmark`,
LLP 0157 rung 7 stage 7a complete. Bundle `20260812T033956Z-n-silver-s1b`.
