# `INPUT_FILE_IDENTITIES` pins stale — integration inputs drifted past the freeze

**Opened:** 2026-08-11
**Systems:** Tooling, Exact host, Security (LLP 0143 / LLP 0147 fixed-input admission)
**Related:** `issues/20260811-developer-runner-verifier-identity-mismatch.md`,
LLP 0143, LLP 0147, `docs/exact-native-host-gate/2026-07-26-llp-0143-integration-inputs.md`
**Severity:** red `dev check` (`python-exact-developer-runner` /
`test-exact-native-host-gate`); surfaced only after the import-time
`VERIFIER_IDENTITY_MISMATCH` fix unmasked it.

## Symptom

`python3 tools/exact-native-host/test_developer_runner.py` runs 246 tests;
245 pass and `test_successor_helper_and_cargo_aliases_are_profile_specific`
errors with `INPUT_IDENTITY_MISMATCH` from
`developer_runner.verify_identity` (via `materialize_workspace`, the
`Cargo.integration.toml.in` template load). Before the sibling ticket's fix,
the module could not import, so this failure ran zero tests and was invisible.

## Drift inventory

`INPUT_FILE_IDENTITIES` (a hardcoded `(size, sha256)` manifest, **duplicated**
in `developer_runner.py:193` and `credited_runner.py`) is stale for three
committed input files. Actual committed identities:

| file | pinned (size, sha256-prefix) | actual (size, sha256) |
| --- | --- | --- |
| `Cargo.integration.toml.in` | `1564, c9b953d5…` | `1876, 7b1b552268d13896ab0ffc7a9a33c4ec545627a74c096ed45254b729ffe32231` |
| `Cargo.lock` | `60113, 90c1f15a…` | `60854, 5a36afc1a0e65cf8cdedb8f24c0ded87f548801f0beb5ff8090347462351619f` |
| `input.lock` | `8110, 051b73c1…` | `8110, 3c5ce14585e3981b540c757c2f5fa982ee13161a0661757ddac31af75579cd36` |

`resolved-graph.v1.json`, the `native-toolchains/*.v1.json` files, and the
`known_hosts.*` pins are all still correct.

## Provenance

The pins were last set in `ee07631` (2026-07-26, "Implement LLP 0147 Ubuntu
developer pixel tranche"), against inputs frozen in `544fc76` (2026-07-25,
"Freeze LLP 0143 v5 integration inputs"). Every drifted file was then edited in
a **later** legitimate feature commit that added Rust dependencies but did not
regenerate the pins:

- `3ba8a5f` (2026-08-04, evdev multitouch) — `Cargo.lock` +8, `Cargo.integration.toml.in` +1
- `9cd0607` (2026-08-05, rung-1 prep) — `Cargo.lock` +7
- `8ca8ef9` (2026-08-08, DirectScroll rung-5 wiring) — `input.lock`

So this is the same benign *class* as the sibling `acquire.py` pin: real input
evolution, forgotten pin-refresh.

## Why a hash-bump alone is NOT the correct fix

`resolved-graph.v1.json` (532 KB, the resolved dependency graph) has **not**
changed since the `544fc76` freeze, while `Cargo.lock` / `Cargo.integration.toml.in`
/ `input.lock` all evolved past it. The committed repo is therefore internally
inconsistent: the frozen resolved graph corresponds to an older lockfile than
the one now on disk.

Simply regenerating the four pins to match disk would turn the test green while
leaving the resolved graph out of sync with the lockfile — a green admission
set that no longer means what LLP 0143/0147 intend it to mean. These pins also
gate the **credited** runner (`credited_runner.py`, the LLP 0151 credited-pixel
lane), so a wrong "green" is worse than an honest "red."

## Mechanism (why a hash-bump is not just risky but wrong)

`Cargo.lock`, `input.lock`, and `resolved-graph.v1.json` are **derived
artifacts**, produced together and made mutually consistent by construction in
`acquire.py`'s one-shot acquisition (`initial_acquisition` /
`planned_outputs = ["Cargo.lock", "input.lock", "resolved-graph.v1.json"]`,
~line 2814). That flow renders `Cargo.integration.toml.in` into a hermetic
workspace, runs `cargo generate-lockfile` (→ `Cargo.lock`) + `cargo vendor` +
`cargo metadata`, re-attests Exact at `EXACT_COMMIT`/`EXACT_TREE`/
`EXACT_LOCK_SHA256`, builds `canonical_resolved_graph(...)` from the metadata,
and writes `input.lock` referencing that graph's sha256 and the integration
lock's sha256.

The drift happened because later feature commits (`3ba8a5f`, `9cd0607`,
`8ca8ef9`) hand-edited the lockfiles to add dependencies **without re-running
acquisition**: `resolved-graph.v1.json` never regenerated, so the committed
`input.lock` almost certainly references a graph/lock pair that no longer
matches the on-disk `Cargo.lock`. Bumping `INPUT_FILE_IDENTITIES` to the
current bytes would make the identity check pass while leaving that internal
inconsistency in place on the **credited** lane — a green that lies.

## Cost / where to run it

This is a full re-acquisition, not an edit. It needs: the Exact tree checked
out at the pinned `24c65ab5b6775602ecf82e17f579dc6d31ba0be5` (local
`~/projects/exact` is at a different HEAD — use a worktree, don't disturb it);
the exact pinned `cargo`/`rustc` whose sha256 match a captured native-toolchain
manifest (`m5-macbook-pro-aarch64-apple-darwin.v1.json` on this Mac, or the
`expo-build-1000` Linux host); and registry/vendor access. Prefer a builder
(LLP 0126 fleet) over the primary machine. Because it rewrites credited-lane
admission inputs, it wants owner awareness, not an unattended autorun.

Note: this red does **not** block rung 7 (s1b), and image 193 built while the
drift was already present, so it is not confirmed to block the rung-8 image
build either — confirm that empirically before treating it as rung-8-critical.

## Recommended fix (a real refreeze, not a hash edit)

Do this through the LLP 0143 integration-input freeze flow, with the Exact
source tree available:

1. Regenerate `resolved-graph.v1.json` and `input.lock`'s dependency manifests
   from the **current** Exact-pinned `Cargo.lock` (the Exact target is now
   `24c65ab5b6…` per `acquire.py`'s `EXACT_COMMIT`/`EXACT_TREE`/`EXACT_LOCK_SHA256`).
2. Confirm the graph verification (`verify_dependency_manifests`) is consistent
   with the new lockfile.
3. Update the `INPUT_FILE_IDENTITIES` pins in **both** `developer_runner.py`
   and `credited_runner.py` to the refrozen identities.
4. Refresh the freeze record under
   `docs/exact-native-host-gate/…-integration-inputs.md`.
5. Run `test_developer_runner.py` (and the credited counterpart) to green.

Open question for the owner: was the intent that these integration lockfiles
are frozen and should **not** drift between refreezes (so the feature commits
that touched `Cargo.lock` should have refrozen at the time), or is per-feature
lockfile drift expected with the pins regenerated on a cadence? The answer
decides whether this needs a process guard (a `dev check` that fails when a
lockfile changes without a matching pin/graph refresh) to prevent recurrence.
