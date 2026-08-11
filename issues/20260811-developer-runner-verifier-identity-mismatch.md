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
