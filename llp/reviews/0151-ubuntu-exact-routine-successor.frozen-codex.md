# LLP 0151 Ubuntu Exact routine successor — frozen implementation review

This is an independent implementation review artifact, not an LLP acceptance
or an attended-pixel result.

## Provenance

- **Family:** Codex (OpenAI)
- **Provider/runtime:** Fresh read-only Codex collaboration reviewer; exact
  model identifier and reasoning setting were not exposed to the orchestrator
- **Date:** 2026-07-26
- **Scope:** complete three-file successor delta, consumed LLP 0150 binding,
  LLP 0151 authority and namespace, physical/runtime boundaries,
  success/blocker/emergency evidence, Exact property-order behavior, and
  target-independent host/static gates
- **Method:** Complete source/diff audit, adversarial packet mutation, focused
  suite, source compilation and formatting, LLP reference validation, and the
  repository-wide development gate
- **Remote/device/provider activity:** None
- **Edits:** None
- **Final verdict:** **READY**

## Review trail

The initial frozen review returned **NOT READY** because five immutable-union
fields could be absent from both started preflight and every reattestation:
`build_toolchain`, `cargo_closure`, `native`, `presenter_entries`, and
`target_selection`. Equality through `.get()` admitted `None == None`.

The next frozen revision required all fields but returned **NOT READY** after
independently reproducing coherent drift of the Expose tree, physical
build-tool locator/size observations, and Cargo locator prefix.

The final revision requires exact closed field sets, independently
reconstructable static identities, the externally admitted Expose tree, and
exact equality across every reattestation. The candidate remained
byte-identical for the complete final review.

## Final frozen identity

Baseline Expose commit:
`09771c60cd3f6d5769a065ee1ab2433b1ea795a1`.

- Runner: blob `c5990bcd7d84689dc7d17516f5900e84faedad06`,
  SHA-256
  `b6e751de002d93bfc49d654ba1d503b703cb5525c5f4f14c3ab9f252a5ab79bf`,
  462,994 bytes
- Tests: blob `4017ac5598061745ab28bd779ba0b9e3661e43f9`,
  SHA-256
  `93081562d2a67eb3d1e6a963eae39ab5a91839e9403050e52ed3f7447c0b6aed`,
  286,195 bytes
- Rust producer: blob `352abf87bb322f0ca1bdf327c2a7629feeaad36a`,
  SHA-256
  `67df89ced3d37bf87d54e8171c550dbdfd8ab6d01adf59ed01c84f2fe5a81d99`,
  122,659 bytes
- Scoped binary diff: SHA-256
  `05166488bd6da4a181cd01ae1e18f7cc20d131000003f19bf75b085c329ac790`,
  185,505 bytes

## Final findings and checks

No blocking, material, or advisory finding remained. The review confirmed:

- standing LLP 0151 authority and the actual source commit are operative;
- LLP 0150's consumed slot is historical input only;
- all roots, unit names, helper aliases, Cargo aliases, and environment claims
  use the fresh `llp0151-r1` namespace, while legacy LLP 0150 claims are
  rejected;
- the finalizer cannot emit a validated success or blocker packet without the
  complete evidence joins;
- coherent implementation, Expose-tree, tool-observation, Cargo-locator, and
  11-key omission/drift adversaries are rejected;
- the full v1 failure/noncredit shapes and Exact Ready/property-order behavior
  remain compatible; and
- no device or credited LLP 0143 claim is made.

Checks:

- focused runner suite: 196/196 passed;
- Python compilation: passed;
- direct Rust formatting check: passed;
- Git diff hygiene: passed;
- LLP reference checker: passed; and
- `./dev check`: 38 passed, 5 declared platform/bench skips, 0 failed.

## Verbatim final review

> READY.
>
> The frozen candidate passed independent review and remained byte-identical
> throughout.
>
> - Focused runner tests: 196/196 passed.
> - Full host check: 38 passed, 5 declared platform/bench skips, 0 failed.
> - Python compilation, Rust formatting, diff hygiene, and LLP checks passed.
> - All mandatory coherent-forgery and immutable-union adversaries passed.
> - No edits were made.

---

## 2026-07-27 R2 frozen-implementation re-review

This dated section records a fresh review actually received after the R1
presenter transaction stopped at Ubuntu APT's local-package locator handling.
It does not overwrite or retroactively change the earlier R1 review.

### Provenance

- **Family:** Codex (OpenAI)
- **Provider/runtime:** Fresh read-only Codex collaboration reviewer; exact
  model identifier and reasoning setting were not exposed to the orchestrator
- **Date:** 2026-07-27
- **Scope:** exact uncommitted three-file R2 delta from Expose `HEAD`, including
  Exact producer ordering, inherited fixed inputs, V2 successor evidence,
  external input-locator authority, immutable private APT/controller inputs,
  APT result tri-state, Session B causal routes, finalization, and teardown
- **Method:** Complete 14,765-line diff audit; eight-object Exact identity and
  resolved-feature inspection; full host/static gates; six coherent-forgery
  probes; and before/after byte-identity comparison
- **Independence:** The reviewer did not author or edit the candidate and was
  explicitly barred from reading existing `llp/reviews/0151-*` artifacts
- **Remote/device/provider activity:** None
- **Edits:** None
- **Final verdict:** **READY**

### Assessment and findings

The reviewer found no blocking, material, or advisory issue and no open
question. It confirmed:

- the Rust producer emits `testId`, `accessibilityLabel`,
  `accessibilityRole`, then `BindEvent`, and reconnect verifies the
  corresponding property order;
- all 33 self-checks remain mandatory, including real-producer parity and
  wrong-permutation rejection;
- V2 process artifacts coexist with the legacy V1
  started/failure/receipt boundary without changing the non-credit claim;
- independently supplied build-input locators and exact argv, environment,
  user, process role, and transaction identities are reconstructed on success
  and failure paths;
- the private APT cache is inode-joined; controllers, packages, and policy are
  immutably sealed; capabilities are constrained and read back; and the
  installation remains `--no-download`;
- pre-result, nonzero-result, and zero-result APT states are distinct and
  fail closed;
- Session B interaction and post-result failures retain the correct causal
  process requirements; and
- finalization, evidence-write failure, mutation cleanup, emergency handling,
  and teardown remain fail closed.

The reviewer rechecked all eight pinned Exact ordering-proof objects and the
resolved `serde_json@1.0.151` feature set:
`default,float_roundtrip,indexmap,preserve_order,std`.

### Frozen identities and checks

| File | Git blob | SHA-256 | Bytes |
|---|---|---|---:|
| `tools/exact-native-host/developer_runner.py` | `68f8d4ec5a9e2e804c8065b0ff45a1b6faaa1d78` | `24f3f60000b417cb1533e8a4e73a794cdd42b8b9936dac9bc7da51fb4a8a8eb1` | 712,111 |
| `tools/exact-native-host/test_developer_runner.py` | `573229b70da81025ce4f7fd2ed91db5c1a249ddc` | `b232ccc451574ae56b23e577d8ca1c600b04b2cf9f151d06fc1964bafeb3a9ca` | 393,323 |
| `tools/exact-native-host/src/main.rs` | `3086978414ec941282376dbce0db764f7780bbec` | `9ceeb6ee8de0a4fbf3bffa624611f6636ea059d7566d922b703004edc1c7a2f6` | 122,851 |

The complete binary three-file diff SHA-256 was
`1afbe39f6a243e0a4392433cf3fb8374fe840d3806a322b58e64a3a744c5ad73`.
The before/after identities matched exactly.

- Python runner suite: 224 passed, 1 expected macOS platform skip
- Six targeted coherent-forgery probes: passed
- `python3 -m py_compile`: passed
- `rustfmt --check`: passed
- scoped and repository-wide `git diff --check`: passed
- `./dev check`: 38 passed, 5 declared platform/bench skips, 0 failed

### Verbatim final verdict

> READY
