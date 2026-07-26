# Integration-input acceptance record: LLP 0143 (2026-07-26)

**Document:** `llp/0143-exact-native-expose-host-vertical.plan.md` (Plan)
**Checkpoint:** `Initial integration-input approval`
**Owner:** Charlie Cheever
**Status:** `APPROVED`
**Acquisition transaction:** V5, `2026-07-26T00:29:24Z` through
`2026-07-26T00:31:32Z`
**Approved at:** `2026-07-26T02:01:55.272Z`

## Approval boundary

This record identifies the exact initial integration-input bytes produced by
the one V5 acquisition transaction and records Charlie Cheever's explicit
approval of that frozen byte set. The approval binds the pre-approval record
at Git blob `d1452ae10d3f4382fe601638ce414ab425261238`, SHA-256
`a205686f9f9dce7bded8fab5d6469e5809888e2a76003fc800e39e78708f5b2d`,
in Expose commit `544fc76c5f7efd591d9cfaf86eae169eb1d01735`.

The immutable V5 receipt is
`docs/exact-native-host-runs/20260726T002924Z-initial-acquisition-v5/receipt.v1.json`:

| Identity | Value |
| --- | --- |
| Git blob | `32b74ed4bd18b3775b9cf8ab2eef4160a21e573d` |
| SHA-256 | `48a6baf57b476f7af5bf8679468eee394df8bda8b2c18661c7c43508804f7913` |
| Byte size | `40,651` |
| Terminal status | `INTEGRATION_INPUTS_AWAITING_OWNER` |
| Terminal phase | `owner-byte-approval-required` |

## Source identities

| Input | Identity |
| --- | --- |
| Expose commit | `d8706db52dc8fc73b847204e5e803737b2265517` |
| Expose tree | `2a4d010310eedeae44fa4bf9cc008e871f26200b` |
| Exact commit | `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` |
| Exact tree | `f900cd86e9e8c70bef8492fb87b2315133ec6b77` |
| Exact `Cargo.lock` Git blob | `1ae7a36a008ddd17e37aca0d360cd5ed21fd4547` |
| Exact `Cargo.lock` SHA-256 | `ec48cfd16127ace3b26941df636e4989a74d123723ddea64071ffffd45117b6f` |
| Exact `Cargo.lock` byte size | `142,165` |
| Exact Taffy tree | `27e0fb66d1710e895e9fe730d0bda9b8868a1a45` |

Both source clones were pristine at those commits and trees immediately
before V5. Exact remained pristine afterward. Expose afterward contained only
the five planned generated inputs listed below.

## Repository-bound integration bytes

| Input | Git blob | SHA-256 | Bytes |
| --- | --- | --- | ---: |
| `tools/exact-native-host/Cargo.integration.toml.in` | `cb2cd98508d188b3821397dc1ff10e7a00871cdd` | `c9b953d56b36f24bd35b6b7a947f1df361ae50079fe6fa740e05f5a707e050ae` | 1,564 |
| `tools/exact-native-host/Cargo.lock` | `fafbac855d2e2f38fcba88552d09bdf197e7c7e2` | `90c1f15ab71b4eb6a90a1a48708b14cc33b0d8171914667e5ee2f59b3f04661e` | 60,113 |
| `tools/exact-native-host/resolved-graph.v1.json` | `a7baecd0260ae17d5470e48eb5d8f6675bf6d1bd` | `e744a2553309efeb7f3db88ac862faa91fc2b4211136e179cf0647a8c055a321` | 532,286 |
| `tools/exact-native-host/input.lock` | `d444a2a4944c1f6690699a0968a99000143e693e` | `051b73c116ddc33c00569bfe31ed72c42d4d18a7e230612b45eb881475537f9b` | 8,110 |

The graph is canonical
`exact-native-resolved-graph-v1`. It binds 249 packages and 249 resolve
nodes, 667 edges, and the fixed
`exact-native-cargo-target-selection-v1` projection at SHA-256
`869f429aa914ed94348480b7bec05a457312df9cbceb162741f61065c4a3c700`.
That projection selects the one fixed root binary plus 304 dependency
library/proc-macro/build-script targets and retains 794 non-build target
declarations. The root exposes exactly one target. Taffy's library is selected
and its eight intentionally absent example declarations are retained with
`source_present=false`; none receives build credit.

## Cargo registry closure

| Identity | Value |
| --- | --- |
| Format | `exact-native-cargo-closure-v1` |
| Canonical manifest SHA-256 | `38723a6a1589c2d68ff7d7f0bbcae1cc5f58d85070103d97d5d1a5270578b9f2` |
| Canonical manifest byte size | `3,058,187` |
| Manifest entries | `17,847` |
| Storage pointer | `cas://cargo/sha256/38723a6a1589c2d68ff7d7f0bbcae1cc5f58d85070103d97d5d1a5270578b9f2` |
| External store | `/Users/ccheever/expose-build/llp0143/cargo-cas-v5` |

The closure manifest binds the Exact lock SHA-256 and the generated dedicated
lock SHA-256 above. Its vendor tree is an exact checksum-verified
materialization of the locked registry package set.

## Native toolchain inputs

| Host manifest | Git blob | SHA-256 | Bytes | Bound closure |
| --- | --- | --- | ---: | --- |
| `tools/exact-native-host/native-toolchains/m5-macbook-pro-aarch64-apple-darwin.v1.json` | `ad1bf6389b315cca79b1b514cee8f491bc815a8f` | `a35fca5d96a801952ef6a1315ad789a9d936403f8b89d9b779eac2ee4d8b8242` | 31,396 | `exact-native-toolchain-closure-v1`; SHA-256 `82b62d948d568ffb6322fe6ba03221936e260d5bf817034ca76c2ac560e7da09`; 11,542,753 bytes; `cas://native-toolchain/sha256/82b62d948d568ffb6322fe6ba03221936e260d5bf817034ca76c2ac560e7da09` |
| `tools/exact-native-host/native-toolchains/expo-build-1000-x86_64-unknown-linux-gnu.v1.json` | `3a8cb60af53dd2c5b63b2dcdcf4c5ee43cea601a` | `21425de0d19d3f360bf630976ac0e2555fa7e976194a398b05a2d8e11d78e28d` | 28,045 | `exact-native-toolchain-closure-v1`; SHA-256 `81ad0e3f7003c6530a9964f463cedfd73a768ad13d8deb069bf408a907480f73`; 2,513,608 bytes; `cas://native-toolchain/sha256/81ad0e3f7003c6530a9964f463cedfd73a768ad13d8deb069bf408a907480f73` |

The native closure manifests are retained under
`/Users/ccheever/expose-build/llp0143/native-cas-v5`.

## Dependency-manifest identities

The exact `input.lock` above binds every path-dependency manifest admitted by
the canonical graph:

| Logical package | Manifest | Git blob | SHA-256 |
| --- | --- | --- | --- |
| `contract-native@0.1.0::path:<EXACT>/contract-native` | `<EXACT>/contract-native/Cargo.toml` | `599b5b6c481b577d2c4b6e95561accd722cec55b` | `167cf5317c332dd3b3c1f001d7eb5b10c6f8bfd883105ef56af3e41cccf5d83b` |
| `exact-kernel@0.1.0::path:<EXACT>/kernel` | `<EXACT>/kernel/Cargo.toml` | `7ed0eece56c980059620d87171cefecdad46f131` | `681dd5168146895a9817fc821051314da73ed78b6e453ff4be2d18894f3b61ce` |
| `exact-native-candidate@0.1.0::path:<EXACT>/packages/exact-native-candidate` | `<EXACT>/packages/exact-native-candidate/Cargo.toml` | `5a240c60d35596379b653d1a1b2d25cb19ebb563` | `1485e6449826ff4fe67d469dd2c6356593cc7a5af050a94a3102b13ac3c30482` |
| `exact-native-migration@0.1.0::path:<EXACT>/packages/exact-native-migration` | `<EXACT>/packages/exact-native-migration/Cargo.toml` | `8a41c6b547d2784f41dfa1fcf6d000141e63458e` | `f3af0f315c359433faa4b1ef0bda792437a8cb5f2215b2419c961d0ed2c01ce2` |
| `exact-native-resources@0.1.0::path:<EXACT>/packages/exact-native-resources` | `<EXACT>/packages/exact-native-resources/Cargo.toml` | `ddacfca537e66ccfeb9e4110ea575050c0c021a0` | `a6bf893c33d7f67f63cbe12bb8f12c99db1bf6889e1d4fa7f2b9e72c7f304113` |
| `exact-native-runtime@0.1.0::path:<EXACT>/packages/exact-native-runtime` | `<EXACT>/packages/exact-native-runtime/Cargo.toml` | `34695813190d83f8b4f5f9d1b3874bdd24b3439c` | `4a72fb7d4f8c9e041464245e7bd5f93925107f55b0d66ed8c1fa0ca0074e057d` |
| `exact-native-supervisor@0.1.0::path:<EXACT>/packages/exact-native-supervisor` | `<EXACT>/packages/exact-native-supervisor/Cargo.toml` | `e988ccc619c0e19aa51c6ed56efd635d1bfe9038` | `79d7621e037a922bac82395ad33719749b952c7ea1f3ee01be68ecd2ccf0afa5` |
| `exact-native-transport@0.1.0::path:<EXACT>/packages/exact-native-transport` | `<EXACT>/packages/exact-native-transport/Cargo.toml` | `94113c6d9ddb70a7bb56f557218be8670619e67d` | `345b1e3d4d761ed8cb76b74435de5920bbc828b60893bce686c5aa972d2a1d23` |
| `exact-native-ui@0.1.0::path:<EXACT>/packages/exact-native-ui` | `<EXACT>/packages/exact-native-ui/Cargo.toml` | `5d51e0f58844480f977cf067d212f9c5e9f4041f` | `4f94398a735bd1871574392468f06b258fd7f616d1b1413d4e2d165e194c3b1f` |
| `exact-native-worker@0.1.0::path:<EXACT>/packages/exact-native-worker` | `<EXACT>/packages/exact-native-worker/Cargo.toml` | `8af47352dc9737b70ac7dbad31224ee952acdff2` | `d711497c5f538b191fa54f71436048cf2adffb3e1e063a26a435530a0b16db8f` |
| `exact-snapback-provider@0.1.0::path:<EXACT>/packages/exact-snapback-provider` | `<EXACT>/packages/exact-snapback-provider/Cargo.toml` | `6eef7b8765c0e3e993b531b042f808991e077fc6` | `53a0c7ac4344b2726c04df18c2988fec07f334394a7d5118054ff9e2520ba0b5` |
| `expose-backend-headless@0.1.0::path:<EXPOSE>/product/backend-headless` | `<EXPOSE>/product/backend-headless/Cargo.toml` | `69d119be123b53d1bab52cd21533114cd4af8506` | `42271711b720e4bedd3ef686a394aafb24cb67db064952382686d4a55ab54ab8` |
| `expose-backend-window@0.1.0::path:<EXPOSE>/product/backend-window` | `<EXPOSE>/product/backend-window/Cargo.toml` | `05ca9f8d84215b838c0acc39ba71005e4d8081da` | `444b023c277c670c34eb1cc9b545f61fb515aabcdce2991fb5581eb5d4fd237f` |
| `expose-exact-adapter@0.1.0::path:<EXPOSE>/product/exact-adapter` | `<EXPOSE>/product/exact-adapter/Cargo.toml` | `a523945da7eb9077c78b4b67a955eb5fde8bc618` | `b605dcba34b9466f02dfcc72964fab115d35070546e161e0063b81d2df2c2608` |
| `expose-exact-native-host-integration@0.1.0::path:<INTEGRATION>` | `<INTEGRATION>/Cargo.toml` | `cb2cd98508d188b3821397dc1ff10e7a00871cdd` | `c9b953d56b36f24bd35b6b7a947f1df361ae50079fe6fa740e05f5a707e050ae` |
| `expose-input@0.1.0::path:<EXPOSE>/product/input` | `<EXPOSE>/product/input/Cargo.toml` | `fd9f0b0327429ca529bc46b486043fa5ec014a35` | `8520f4e2762e5bcd39c4ed7fbc20a64d73ff4994ec0693982564bae42348d042` |
| `expose-metrics@0.1.0::path:<EXPOSE>/product/metrics` | `<EXPOSE>/product/metrics/Cargo.toml` | `5c1b1ffc803ecdee63d3f8efe78a1ee69a57e277` | `498f97c2af317171d9b8e216b83fbe42f3f98b538de13f07ad13732123647214` |
| `expose-scene@0.1.0::path:<EXPOSE>/product/scene` | `<EXPOSE>/product/scene/Cargo.toml` | `44e8065c600e3e1ebba5ca6a8cd0cf889e20d660` | `476374a77fe1f74656eab9669d705c60d8b7b1e9bdd1be45f43d8bbc39ab439b` |
| `expose-semantics@0.1.0::path:<EXPOSE>/product/semantics` | `<EXPOSE>/product/semantics/Cargo.toml` | `f3490e6a9b3baec1d46198607dee76c6b0ca575e` | `15a75db8c99b987dd3f17c18d1e75657a036d7f11fbe868f4a158e7612afd0b5` |
| `snapback-client-core@0.1.0::path:<EXACT>/packages/snapback-client-core` | `<EXACT>/packages/snapback-client-core/Cargo.toml` | `b31fbec4d51b11bcb3efe53b75d9aa0183107028` | `7ba7e60c8a49347f7ac0908bd125c2c3d07971bcfccd43f4f4f40bff3b7cf56e` |
| `taffy@0.9.2::path:<EXACT>/vendor/taffy` | `<EXACT>/vendor/taffy/Cargo.toml` | `8a9ac67d4f195a307a26897a7960484726ce58b0` | `79ecd305a51376150e020aaebe09ec154fae7b756cdb6bbbf9bc9945c685230b` |

## Verification and stopped scope

- The V5 standalone read-only preflight passed before either transaction marker
  existed.
- The direct Xcode framework Python transaction was invoked exactly once.
- The receipt contains exactly one `STARTED` event and one terminal
  `INTEGRATION_INPUTS_AWAITING_OWNER` event.
- The generated bytes copied into the ordinary repository are byte-for-byte
  identical to the V5 output bytes.
- Three independent read-only audits reported **PASS** with no blocker:
  transaction/marker/source/no-build evidence; graph/lock/target-selection and
  full closure semantics; and an exact-byte approval inventory.
- Both closure auditors independently rehashed all 17,847 Cargo vendor files
  with no missing, extra, mode, path, symlink, size, or SHA-256 discrepancy.
  The native capture verifier also reconstructed both native manifests and
  their complete closure/symlink chains against the checked capture specs.
- The generated workspace parent is empty. No integration compilation,
  linking, binary execution, or credited evidence run has occurred.

## Owner approval

At `2026-07-26T02:01:55.272Z`, Charlie Cheever replied verbatim:

> I approve the exact LLP 0143 integration-input byte set identified by
> acceptance-record blob
> d1452ae10d3f4382fe601638ce414ab425261238, and authorize the offline
> integration build and evidence run under the Accepted Plan.

This is exact-byte approval of the template, dedicated lock, canonical graph,
input lock, Cargo closure manifest and content-addressed closure, both
native-toolchain manifests and their content-addressed closures, and every
dependency-manifest identity bound above. It authorizes only the Accepted
Plan's locked, offline, fail-closed build and evidence run. It does not
authorize mutation of those inputs, network access, dependency refresh,
source repinning, a GitHub push, or any phone/device action.
