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

---

## 2026-07-27 R3 executable-controller-root frozen review

This dated section records the fresh review actually received after the R2
transaction failed closed because Ubuntu mounts `/run` with `noexec`. It does
not alter the earlier R1 or R2 review records.

### Provenance

- **Family:** Codex (OpenAI)
- **Provider/runtime:** Fresh read-only Codex collaboration reviewer; exact
  model identifier and reasoning setting were not exposed to the orchestrator
- **Date:** 2026-07-27
- **Baseline:** Expose commit
  `ea321fc8ef0df9a261a007504600e6a31c6ce4c4`
- **Scope:** the R3 Python/Rust execution-profile migration, fixed
  root-controlled executable staging parent, `ST_NOEXEC` admission, sealed
  controller execution, predecessor-environment rejection, cleanup bounds,
  legacy evidence compatibility, claim boundaries, and positive/adversarial
  host fixtures
- **Method:** complete source and binary-diff audit; exact identity recheck;
  namespace, parent-race, cleanup, controller-seal, capability, evidence, and
  claim-boundary inspection; and the host/static gate results below
- **Independence:** The reviewer did not author or edit the candidate and was
  explicitly barred from reading existing LLP review artifacts
- **Remote/device/provider activity:** None
- **Edits:** None
- **Final verdict:** **READY**

### Review trail

The first frozen snapshot returned **NOT READY**. Python had advanced to
`EXPOSE_LLP0151_R3_TRANSIENT_UNIT` and `expose-llp0151-r3-*`, while the Rust
binary still required the R2 environment key and R2 unit prefix. Every real
self-check and Session A/B binary invocation would therefore have failed.

The corrected snapshot:

- makes Python and Rust require the same R3 environment and unit grammar;
- rejects R2, R1, and LLP 0150 predecessor environment claims;
- adds a cross-language fixture that exact-joins those constants and grammar;
- rejects the old R2 unit prefix; and
- corrects four stale R2/`/run` comments found during review.

The complete corrected three-file candidate was then frozen again and
reviewed byte-for-byte.

### Final assessment

No blocking or material finding remained. The reviewer confirmed:

- no old `/run/...r2` path remains admitted;
- `/var/lib` is the fixed root-controlled parent and `ST_NOEXEC` is rejected
  before controller staging;
- controller copies remain hash-bound, unique-inode-bound, immutable-sealed,
  capability-restricted, and re-attested;
- root cleanup remains bounded by the exact random child path and inode;
- legacy V1 evidence envelopes and all non-credit fields remain unchanged;
  and
- the change neither touches a phone nor widens LLP 0143 credit, deployment,
  or public scope.

One advisory remains: parent admission and cleanup are pathname-based rather
than dirfd-relative. The reviewer did not rate this as blocking for the
developer-only profile because `/var/lib` is fixed and root-owned `0755`,
transaction children lack `CAP_SYS_ADMIN` and `CAP_LINUX_IMMUTABLE`, and all
children are reaped before inode-guarded cleanup.

### Frozen identities and checks

| File | Git blob | SHA-256 | Bytes |
|---|---|---|---:|
| `tools/exact-native-host/developer_runner.py` | `29e7aec17f087bd9c0981589d2efeabcb82ec3cf` | `8488424e7205989c62321994010975710443eec94dc60adc4bbaf63a4f3432b0` | 714,786 |
| `tools/exact-native-host/test_developer_runner.py` | `ca670c12a3bdb1a1cb741b06d8d7780945155a49` | `6d9e3f1c0ece9b3f56082c35bb367533ab890f85e12a90ea920394408bc42e8c` | 401,698 |
| `tools/exact-native-host/src/main.rs` | `f53645fa64488d0b64996973fb684de4e0e1b23a` | `b65b3b7f8edae83902fdca918df0b1d6a78f0e1699e719e77f6b20b7be137496` | 123,088 |

The complete binary three-file diff SHA-256 was
`b8175a9aade6a4f53a5c4d2255334ee017ee4f7b238cce66bc9e61f68671ec19`.
The reviewer rechecked the three identities and diff exactly at completion.

- Python runner suite: 228 passed, 2 expected platform skips
- Complete Exact host gate: 319 passed, 2 expected platform skips
- `./dev check`: 38 passed, 5 declared platform/bench skips, 0 failed
- `python3 -m py_compile`: passed
- `cargo fmt --all -- --check`: passed
- repository-wide `git diff --check`: passed

The Ubuntu-only staged-controller execution and real private-cache APT tests
remain mandatory post-transfer gates.

### Verbatim final verdict

> Blocking findings: none.
>
> Material findings: none.
>
> Advisory only: parent admission and cleanup remain pathname-based rather
> than dirfd-relative. Because `/var/lib` is fixed, root-owned `0755`,
> unprivileged actors cannot race it, transaction children lack
> `CAP_SYS_ADMIN`/`CAP_LINUX_IMMUTABLE`, and all children are reaped before
> inode-guarded cleanup, this does not block this developer-only profile.
>
> Verdict: **READY**.

### Ubuntu gate fixture-correction supplemental review

The first Ubuntu/root test run after commit `002f3e1` executed all four staged
controllers successfully and passed the real private-cache APT fixture, but
the new `dpkg-deb --field` test expected bare values instead of dpkg's real
labeled control-field output. No runner or Rust production byte changed.

The one-file correction passes the exact stdout bytes to the same strict
`parse_deb_control()` function used by production, then compares the complete
`PackageIdentity`. A fresh read-only review found no blocking, material, or
advisory issue and confirmed that execution and identity coverage were not
weakened.

- Corrected tests: blob
  `e19868c8a9bdbe993f3621345032b69213aab9bd`, SHA-256
  `9321777160b8c4937b03703d74a41fc7ff81a26c26e86b0172fc946cc6f05beb`,
  401,961 bytes
- One-file binary diff from `002f3e1`: SHA-256
  `58a312021014095fea83e269cdbafdb6a4d43279ab16160b5e159455dcd9b079`
- Local runner suite: 228 passed, 2 expected platform skips
- Final verdict: **READY**

---

## 2026-07-27 R4 presenter-superset frozen review

This dated section records a fresh review actually received after R3 stopped
at the intentionally strict exact-V5 post-install equality gate. It preserves
R3 as historical evidence and does not weaken or reinterpret that failure.

### Provenance

- **Family:** Codex (OpenAI)
- **Provider/runtime:** Fresh read-only Codex collaboration reviewer; exact
  model identifier and reasoning setting were not exposed to the orchestrator
- **Date:** 2026-07-27
- **Scope:** LLP 0151's R4 presenter-superset contract; complete raw presenter
  tar prevalidation; canonical source-pinned authorities; exact-V5 prestate;
  admitted payload and generated-cache union; pathname, metadata, inode,
  extended-attribute, mount, recapture, and strong-scan joins; failure
  evidence; terminal validation ordering; and Python/Rust R4 namespace
  isolation
- **Method:** Complete frozen four-file audit, exact identity recheck before
  and after review, adversarial-fixture inspection, focused host tests, Rust
  formatting, diff hygiene, and corroboration against the complete local
  host/static gates
- **Remote/device/provider activity:** None
- **Edits:** None
- **Final verdict:** **READY**

### Frozen identities

| File | Git blob | SHA-256 | Bytes |
| --- | --- | --- | ---: |
| `llp/0151-standing-execution-authority-and-linux-driven-nothing-phone-pixels.decision.md` | `dd5918d8dc0cb7ef0ab64fd7a75c7cb0a97f8b66` | `e8c25f34438e746d12f8c10d3ae0122bc4b7786d23e0467de4d2ed6c3f9f68e5` | 14,586 |
| `tools/exact-native-host/developer_runner.py` | `788fcb09a7f4d3ab98c9861449e05aba8318f748` | `cf9818ec177022808cd88f8bd989aaec626250aaf24fa8e285922cfa32e52f91` | 943,637 |
| `tools/exact-native-host/src/main.rs` | `68413436be8b6866fe4014c79af61349c0e7cc85` | `9a94eb9a6c940c119f2d3db4267e948d5690481cc97a7c71316142aaea312339` | 123,272 |
| `tools/exact-native-host/test_developer_runner.py` | `97ab7c9128eb48cc27cbd04a6d6fc426d0e29d60` | `3ce7d06d3c9ef64d27207bf20fd55e8cdcb16bdbcf33001720865524b37079fa` | 467,583 |

The complete binary four-file diff SHA-256 was
`e5b2a85a1d7e5d5da310211d56c05e784ee265952fdf7709a5cc3fcf7eac6ffb`.
The implementation-only binary three-file diff SHA-256 was
`bd97bf1c00bdabf4613c4fa1c7e68ee39cf64fa58ddd5481bc285957a3685d9a`.

### Assessment and checks

No blocker, high, medium, low, or advisory finding remained. The reviewer
confirmed:

- bounded raw tar prevalidation precedes `tarfile`, and the same anonymous
  spool file descriptor is subsequently parsed and hashed with all stream,
  parse, framing, count, and descriptor identities joined;
- independent exact pins bind the complete control report, payload authority,
  declared-path authority, and generated-control authority;
- the immediately pre-APT exact-V5 capture and post-install presenter
  superset join exact object bytes or targets, modes, ownership, link counts,
  extended attributes, device/inode identities, mount topology, closure
  recapture, and two identical strong scans;
- each of the three generated caches is bound to its reviewed control,
  generator, exact inputs, output identity, and strong-scan inode;
- the terminal superset validator completes before any transaction-admitted
  post-mutation display setup or Session B launch;
- failure evidence distinguishes an incomplete post-mutation union from an
  exact-V5 re-attestation and fails closed if collection itself fails;
- Python and Rust use the same R4 namespace while rejecting inherited R3, R2,
  R1, and LLP 0150 claims; and
- the adversarial corpus covers tar ambiguity and lifecycle failures,
  canonical-authority rewrites, metadata and identity contradictions, mount
  anomalies, scan drift, and namespace isolation.

Checks:

- direct runner suite: 246 passed, 2 expected platform skips;
- complete Exact-native host discovery: 337 passed, 2 expected platform
  skips;
- `./dev check`: 38 passed, 5 declared platform/bench skips, 0 failed;
- Python compilation: passed;
- Rust formatting: passed; and
- Git diff hygiene: passed.

Exact-V5 restoration and physical re-attestation on `expo-build-1000` remain
execution preconditions. The attended Session B observation remains a later
human checkpoint.

### Verbatim final verdict

> READY — no blocker, high, medium, or low findings.
>
> These bytes are safe to commit, push, and hash-attested transfer.
