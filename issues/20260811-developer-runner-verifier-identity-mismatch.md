# `python-exact-developer-runner` fails on main — VERIFIER_IDENTITY_MISMATCH

**Opened:** 2026-08-11
**Systems:** Tooling, Exact host
**Severity:** red `dev check` on main (pre-existing; not blocking the s1b workstream)

## Symptom

`./dev check` reports `FAIL python-exact-developer-runner` /
`FAIL script-test:test-exact-native-host-gate`. The unittest
`tools/exact-native-host/test_developer_runner.py` raises
`RunnerError: VERIFIER_IDENTITY_MISMATCH` from
`developer_runner.py:bootstrap_verify_regular` — a pinned verifier `.py`
module's `(size, sha256)` no longer matches the committed file it loads.

## Scope / attribution

**Pre-existing on `main`.** Reproduced by running the test against a clean
`git archive main` tree (no local changes): same `VERIFIER_IDENTITY_MISMATCH`.
It is independent of the 2026-08-11 s1b hash-only-inventory work — that diff
touches only `main.rs`, the s1b build/runner scripts, LLP 0162, and the
hash-only issue; it never touches `developer_runner.py`, its test, or any
verifier module.

## Likely cause

The developer-runner corpus pins a verifier implementation module by
`(expected_size, expected_sha256)` before importing it (LLP 0147 fixed-inputs
admission). One of those pins drifted from the committed module — i.e. the
module was edited without regenerating the pinned identity in the test (or vice
versa). Fix is to re-derive the pin from the intended module bytes and confirm
which side is authoritative.

## Next step

Owner/tooling lane: identify the mismatched module + pin, regenerate, and
re-green `dev check`. Not on the s1b critical path.

## Resolution

Root cause: the pin at `developer_runner.py:183` was not regenerated after
commit `8ca8ef9` legitimately edited `acquire.py`'s Exact-lineage constants.
Those edits preserved the file size but changed its content hash.

Fix: updated `ACQUIRE_PROGRAM_SHA256` to
`abad1f68441c9a22fd192713254e240815947bff46263bc7d4843f51f29ca0f7` (size
`126_179` unchanged). This is the same benign class of drift as the fix in
`4936e66`: the LLP 0147 admission tripwire correctly caught a forgotten
pin-refresh after a legitimate later edit to the pinned file.

Status: the import-time `VERIFIER_IDENTITY_MISMATCH` documented above is
resolved — `developer_runner` now imports and
`test_v5_verifier_and_capture_spec_identities_are_exact` passes.

**However, fixing the import unmasked a distinct, previously-hidden failure.**
With the module now able to import, `test_developer_runner.py` runs 246 tests
and 245 pass, but `test_successor_helper_and_cargo_aliases_are_profile_specific`
errors with `INPUT_IDENTITY_MISMATCH`: the `INPUT_FILE_IDENTITIES` pins for
`Cargo.integration.toml.in`, `Cargo.lock`, and `input.lock` are stale in **both**
`developer_runner.py` and `credited_runner.py`. That is a separate,
integrity-sensitive cascade (the resolved dependency graph has not been
refrozen alongside the lockfiles), tracked in
`issues/20260811-input-file-identities-refreeze-drift.md`. `./dev check`'s
`python-exact-developer-runner` target stays red until that ticket is resolved,
so this ticket is **not** closed on its own.
