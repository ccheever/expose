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

## Fix landed

2026-08-08: `Stage0Marker` now preserves file *content* only for paths under
`/expose-metadata/aconfig/` (allowlist); every other path is hashed streaming
and never read into a returned buffer, with an auditable `marker=preserve-skipped
reason=outside-preserve-allowlist` line. Unit test
`preserve_allowlist_covers_only_aconfig_and_never_key_paths` guards it. The
189/190/191 triplet is rebuilt with this fix before any attended `--execute`.

## Evidence scrub (what was captured, where, how handled)

The base64 preserved copies were emitted only over the ACM channel into the
build-host `acm.log` of three dry runs on the Minisforum
(`build-machine`, `~/n-silver-s1b-7a/runs/`). No copy existed anywhere else —
not on the phone (the dry runs wrote nothing to the device), not in the repo,
worktree, or git history (verified: only *path-name* references appear, in this
issue and in the fix's unit-test assertion — never key bytes).

| run acm.log | total preserved lines removed | of which `vold` key files | other non-aconfig |
| --- | --- | --- | --- |
| `20260808T143206Z-dry` | 556 | 55 | 0 |
| `20260808T145025Z-dry` | 573 | 60 | 2 (`bootstat`, `ota`) |
| `20260808T145742Z-dry` | 579 | 33 | 2 (`bootstat`, `ota`) |

Handled by **redaction in place**: every `marker=preserved …` line (all
subtrees, not only vold) was deleted from those three logs and replaced with a
single `marker=preserved-REDACTED count=N reason=fbe-key-and-other-content-scrubbed`
line. The non-sensitive `marker=inventory path=… sha256=…` lines were retained
(a SHA-256 of key material is not the key and remains the useful forensic
baseline). The other dry-run logs (`132139Z`, `132520Z`, `135711Z`) and
`last-dry-stdout.txt` contained zero preserved lines. Post-scrub sweep confirms
no `marker=preserved` key line remains anywhere under `~/n-silver-s1b-7a/` or
the d6-bundles.

## Status

Fixed, scrubbed, and **confirmed live** 2026-08-08. The rebuilt triplet's dry
pass (`20260808T193621Z-dry`) recorded 4 `marker=preserve-skipped
path=/expose-metadata/vold/...` lines, **zero** `marker=preserved` lines for
any vold path, and preserved content only under `aconfig`. Safe to move to
`issues/closed/` after the attended `--execute` run.
