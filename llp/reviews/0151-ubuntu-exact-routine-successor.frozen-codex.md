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
