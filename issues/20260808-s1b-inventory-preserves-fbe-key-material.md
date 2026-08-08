# S1b reduced-snapshot base64-preserves FBE key material into evidence logs

**Opened:** 2026-08-08
**Systems:** Storage, Security, Stage0
**Related:** LLP 0162 §7.2 (reduced snapshot), `tools/exact-native-host/src/main.rs`
`Stage0Marker::emit_inventory` / preserved-copy path
**Severity:** must-fix before the stage 7a attended `--execute` (mark) run

## Finding

The stage 7a dry run's reduced-snapshot inventory (owner-selected Q3 option (a),
LLP 0162 §7.2) walks `/expose-metadata/**` and, for every file ≤ 32 KiB, emits
a base64 preserved copy over the ACM evidence channel. On N-SILVER that subtree
includes **`/expose-metadata/vold/metadata_encryption/key/`** — the device's
File-Based-Encryption metadata key material. The 2026-08-08T14:57:42Z dry run
emitted 33 `marker=preserved path=/expose-metadata/vold/...` lines containing
that key material as base64 into the on-host acm.log.

This is our own developer unit in private infrastructure, and the dry run wrote
nothing to the device. But copying disk-encryption key bytes into build-host
evidence logs is exactly the kind of secret-into-logs step the project forbids
elsewhere, and the mark image (190) uses the same preservation path during its
pre-write snapshot.

## Required fix (before attended --execute)

In `Stage0Marker` preservation, keep the **hash-only inventory** for the whole
tree (path + size + sha256 is fine and useful), but **exclude base64 preserved
copies for sensitive subtrees** — at minimum `**/vold/**` and any
`*metadata_encryption*` / `*/key/*` path. Emit a
`marker=preserve-skipped path=... reason=sensitive-subtree` line so the skip is
auditable rather than silent. Consider an allowlist (only preserve the small
`aconfig` text this lane actually cares about) rather than a denylist.

## Status

Deferred to the next stage-7a build cycle. The dry validation otherwise passed
conclusively (see LLP 0162 §12); this must land before the write run because
the mark snapshot would otherwise preserve the same key material.
