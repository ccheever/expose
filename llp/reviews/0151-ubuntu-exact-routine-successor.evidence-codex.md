# LLP 0151 Ubuntu Exact routine successor — evidence-integrity review

This is an implementation/evidence review artifact. It is not a lifecycle
acceptance and does not expand the standing authority or claim
`DeveloperPixelProof`.

## Provenance

- **Family:** Codex (OpenAI)
- **Provider/runtime:** Fresh read-only Codex collaboration reviewer; exact
  model identifier and reasoning setting were not exposed to the orchestrator
- **Date:** 2026-07-26
- **Scope:** successor authority joins, externally derived implementation
  identities, immutable-union evidence, blocker/success finalization, and
  coherent-forgery resistance
- **Method:** Direct source audit, executable packet rewrites with regenerated
  `SHA256SUMS`, complete focused tests, Python compilation, Rust formatting,
  and scoped diff checks
- **Remote/device/provider activity:** None
- **Edits:** None
- **Final verdict:** **READY**

## Review trail

The first review returned **NOT READY** because offline validation accepted a
coherent replacement of `implementation_sources` in `started.v1.json` and
every reattestation. A blocker packet could likewise carry arbitrary
implementation-source identities.

After that repair, a reopened review returned **NOT READY** because four
coherent subfield rewrites still passed:

1. `Expose.tree` was shape-checked rather than derived from the admitted
   commit;
2. build-tool `resolved_path` was only required to be absolute;
3. build-tool `size` was only required to be positive; and
4. the Cargo closure accepted an arbitrary locator prefix ending in the pinned
   digest.

The final revision derives the exact Expose tree from independently admitted
source, projects physical tool admission onto static identities reconstructed
from the pinned host manifest, and records the Cargo closure digest rather
than treating its environment-specific locator as identity. Full physical
tool observations remain in the separate build-environment evidence.

## Final frozen identity

Baseline Expose commit:
`09771c60cd3f6d5769a065ee1ab2433b1ea795a1`.

- `tools/exact-native-host/developer_runner.py`
  - Git blob: `c5990bcd7d84689dc7d17516f5900e84faedad06`
  - SHA-256:
    `b6e751de002d93bfc49d654ba1d503b703cb5525c5f4f14c3ab9f252a5ab79bf`
  - Size: 462,994 bytes
- `tools/exact-native-host/test_developer_runner.py`
  - Git blob: `4017ac5598061745ab28bd779ba0b9e3661e43f9`
  - SHA-256:
    `93081562d2a67eb3d1e6a963eae39ab5a91839e9403050e52ed3f7447c0b6aed`
  - Size: 286,195 bytes
- `tools/exact-native-host/src/main.rs`
  - Git blob: `352abf87bb322f0ca1bdf327c2a7629feeaad36a`
  - SHA-256:
    `67df89ced3d37bf87d54e8171c550dbdfd8ab6d01adf59ed01c84f2fe5a81d99`
  - Size: 122,659 bytes
- Scoped binary diff
  - SHA-256:
    `05166488bd6da4a181cd01ae1e18f7cc20d131000003f19bf75b085c329ac790`
  - Size: 185,505 bytes

## Final adversarial results

The reviewer reproduced every prior attack against a finalized packet,
regenerated `SHA256SUMS`, and confirmed rejection:

- coherent success and blocker `implementation_sources` replacement;
- coherent `Expose.tree` replacement;
- coherent build-tool `resolved_path` and `size` additions;
- coherent Cargo locator-prefix addition;
- coherent whole-key deletion and drift for all 11 immutable-union keys; and
- deletion of each immutable key from a finalized blocker packet.

The reviewer also confirmed that physical Cargo and build-tool bytes are
verified before identity projection; each reattestation reconstructs that
projection; the finalizer validates the completed directory after writing
`SHA256SUMS`; and independent CLI validation re-admits pristine Expose source
to derive its commit, tree, and implementation identities.

Verification: 196 focused tests passed; Python compilation, direct
`rustfmt --check`, and scoped diff checks passed.

## Verbatim final review

> READY — no findings.
>
> Verified:
>
> - All supplied file and scoped-diff identities match exactly.
> - Coherent `implementation_sources` forgeries are rejected for success and
>   blocker packets.
> - Coherent Expose-tree, tool `resolved_path`/`size`, and Cargo-locator
>   attacks are rejected.
> - Coherent omission and drift are rejected for all 11 immutable-union keys.
> - Each key’s omission from a finalized, rehashed blocker packet is also
>   rejected.
> - Physical tool and Cargo inputs are verified before projection; dynamic
>   observations remain separately recorded.
> - Preflight, reattestations, finalization readback, failure paths, and
>   independent CLI validation preserve the externally derived
>   commit/tree/source joins.
>
> Checks passed:
>
> - 196 Python tests
> - Python compilation
> - Scoped diff check
> - Direct `rustfmt --check`
>
> No edits, commits, remotes, or device actions were performed.
