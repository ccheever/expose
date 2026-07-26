# Acceptance record: LLP 0150 (2026-07-26)

**Document:** `llp/0150-exact-rust-property-order-ready-retry.plan.md` (Plan)
**Owner:** Charlie Cheever
**Recorded at:** 2026-07-26T22:52:30Z (the first retained UTC after the
owner's exact-byte acceptance message; no finer-grained message timestamp is
claimed)

## Exact reviewed identity

Charlie Cheever accepted one exact reviewed Draft byte set:

| Pin | Value |
| --- | --- |
| Reviewed pre-acceptance Git blob | `c3fbcb6ac25c26d9c27e2988f1fb631d337349f2` |
| Reviewed pre-acceptance SHA-256 | `eaab4194081a0694c443b53a7c474387d58f6dba00a1b8cadc76070efe1197f1` |
| Reviewed pre-acceptance size | 28,806 bytes |
| Review anchoring Expose commit | `128362c48fdc6e882cc261240ba8e1ac21ac72cf` |
| Accepted status-only Git blob | `1e593d9a8d0f5528f5de3812a3f8fe84457a1609` |
| Accepted status-only SHA-256 | `fc7a0d97b9639f01f1d7d8e517d672c9508bbd4c9699e8a2e722def525e21670` |
| Accepted status-only size | 28,809 bytes |
| Codex review Git blob | `8a77f5243357ed28c8cb58ae45d04fb16f0ef6d9` |
| Codex review SHA-256 | `99cda5ad403917ec8380c66656e8bb4ffde7d80dce24ef63497e806a88da5317` |
| Codex review size | 13,928 bytes |
| Claude/Fable review Git blob | `f2d04327999082d69f61623d69ecc9c5bacd1f96` |
| Claude/Fable review SHA-256 | `73505f75fa4d369826a45f8eb035061fa8d8f7588aa7b1812f4f3d85bbd9443e` |
| Claude/Fable review size | 9,810 bytes |

The operative Plan differs from the reviewed bytes only at the lifecycle line
`**Status:** Draft` → `**Status:** Accepted`. The projected accepted identity
was computed before owner acceptance and read back exactly after the edit.
`Accepted` authorizes only the bounded implementation, frozen review, and
execution contract below. It does not claim implementation, frozen-review
success, target validation, evidence success, `Active` status, production
fitness, or LLP 0143 credited admission.

## Independent review

- Codex (OpenAI) family: unqualified **READY** for the exact reviewed Draft
  after one initial `NOT READY` review and a fresh binding review of the
  corrected exact bytes.
- Claude/Fable (Anthropic) family: unqualified **READY** for the same exact
  Draft, with no blocking findings.
- Verbatim binding artifacts:
  `llp/reviews/0150-exact-rust-property-order-ready-retry.codex.md` and
  `llp/reviews/0150-exact-rust-property-order-ready-retry.fable.md`.

Neither reviewer accepted the Plan or claimed implementation or execution
success. The final reviews bind the same exact Draft bytes and were not
exposed to one another before their verdicts.

The owner's stated hardening conditions and the Fable review's corresponding
non-blocking concerns are mandatory frozen-implementation review conditions:

1. derive and verify that inherited `replay-order-mutation`, after the base
   correction, actually produces the wrong `testId`,
   `accessibilityRole`, `accessibilityLabel` permutation;
2. derive and verify that the reconnect negative carries the authoritative
   three properties at its own operations 13 through 15 before rejection;
3. prove the existing v1 evidence shapes can bind the eight ordering-source
   attestations, exact Cargo feature authority, ordered self-check evidence,
   process/unit teardown, re-attestation, and authority without schema drift;
4. conservatively charge implementation and review worker time within the six
   additive person-hour ceiling; and
5. retain an enclosing external watchdog wherever the synchronous
   `ExternalRootSession` Drop/reap path is exercised; the Drop loop itself is
   not represented as independently bounded.

The independent frozen reviewer must return unqualified `READY` on the frozen
candidate before implementation commit, transfer, or remote mutation. A
`NOT READY` verdict closes LLP 0150 fail-closed as Outcome 2 before transfer.

## Predecessor closure

LLP 0149 remains terminal Outcome 2 and historical input only:

| Input | Bound identity |
| --- | --- |
| LLP 0149 accepted Plan | Git blob `08a6d6d361da29c67ad4df5da155bff6fc36cc90`; SHA-256 `c6ac7991f38e2be5c91cf22bb92371cc943748fdf251fe95be801ae8390d17cf`; 20,268 bytes |
| LLP 0149 acceptance record | Git blob `d440d90ce08a0fb780bbcb0edb5c3b22dcd64375`; SHA-256 `446e8b345900b1a2eca3e2a9537e4cf276de9d536401c8ba05a1d37b3248375b`; 8,045 bytes |
| LLP 0149 frozen implementation | commit `e7a094a4b75f85415e71b395e999c21b66dfd4e5`; tree `16cd793343b40c0185c3278f89431e1a22fb95a1` |
| LLP 0149 execution | commit `4adf3a46018231e39123ce0d3afc7df7c0ff6db7`; tree `c981e6795b2e87b65130a13fa93adff64f69dfe5` |
| LLP 0149 terminal closeout | commit `d036ec9dfac95f0eb6dec0e2e8039724efa54040`; tree `2f5538a144b68bfe72069c9b03d5fe228cc8c504` |
| LLP 0149 packet | `docs/exact-developer-pixel-runs/20260726T202050Z-ubuntu-24.04/`; `SHA256SUMS` SHA-256 `49717dcbac7b9221f7e85c68b7fab9fb751e9fabba52720603a991644c566b9c`; receipt SHA-256 `c814c5c54b762a02de0d37e734d7da439b51c1c00bb7d1739d21586ebf7d96c0` |

LLP 0149's 3.34 charged hours, unused 1.66 hours, execution slot, remote
roots, checkout, workspace, Cargo home, target, controls, unit names, nonce,
receipt, marker, evidence root, and ledger cannot be reused or carried
forward.

The complete inherited execution contract remains LLP 0147 accepted Plan Git
blob `bbe40282b7ef232c333d42a88e35d55a2dd59505`, SHA-256
`09392e0a9a486a8d1190169af9d50092fe5631786523bf48aa58f99b80916d04`,
28,677 bytes, and acceptance-record Git blob
`3e4f4ff6aea1f178adfd01df69f74254484216a1`, SHA-256
`c90c3ab3e6e632af4aadfd8b5d930dc81cd5bc9962584d7a2e7db496d2a1edf7`,
6,774 bytes.

## Ordering-proof identities

The frozen implementation and target preflight must independently re-attest
all eight reviewed Exact objects:

| Exact path | Git blob | SHA-256 | Bytes |
| --- | --- | --- | ---: |
| `packages/exact-native-ui/src/counter.rs` | `c526c12a8795641e0075824eab6b5f7faa921245` | `49da7f9066be56457b89ee7264addcccd29726fceecd79c65132a745e2376095` | 10,291 |
| `packages/exact-native-ui/src/node.rs` | `abf1c07d3a77784f95bd699b4e1551b5bf423055` | `f82778fb3958f2bcf041fe54603c35aab48337a18b3ca443340cbabb65b87836` | 18,978 |
| `contract-native/src/lowering.rs` | `b6ee35f038e72d93de7f25a0e015e34e09b4ccbe` | `aa1031fba88792750294ee417aaf17faf08c1374d36651867d7fd8c38fd559d4` | 13,712 |
| `packages/exact-native-ui/src/reconcile.rs` | `8f3f2faa304299acf293f2e6ddc804c8d8105d1a` | `e5ed19949a06cf32baa625e66d93fa3d7d4fae57a308dea9ca9baa3306e65a21` | 11,635 |
| `contract-native/src/stylenorm.rs` | `f33636d5b2b560096037ef3984e92c7a757da28b` | `2280666bc400bd61ffa866d3b5e260a78cfa90312a0c009d31c5da2719acc24c` | 22,139 |
| `contract-native/Cargo.toml` | `599b5b6c481b577d2c4b6e95561accd722cec55b` | `167cf5317c332dd3b3c1f001d7eb5b10c6f8bfd883105ef56af3e41cccf5d83b` | 1,954 |
| `contract-native/src/host.rs` | `32cf4f385e610db792c5e8cfdfdc1c51a0ebe45a` | `dd7464240948b09c12f1828b3e8bbb6e91e6728bb150723afdd4b40659ff87cb` | 41,704 |
| `contract-native/src/encoder.rs` | `ab7d88b2cd442a0faac8bca8c515363b05e23b91` | `0ce97c2c91d7a8b22a1585fdb8b393f3d79fe8fc8f0514168955d35bfe33ca64` | 54,277 |

Exact remains fixed at commit/tree
`fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` /
`f900cd86e9e8c70bef8492fb87b2315133ec6b77`. The authoritative Expose
integration lock is
`tools/exact-native-host/Cargo.lock`, SHA-256
`90c1f15ab71b4eb6a90a1a48708b14cc33b0d8171914667e5ee2f59b3f04661e`,
60,113 bytes. Only locked/offline metadata after an attested offline boundary
may admit `serde_json@1.0.151` with exactly
`default,float_roundtrip,indexmap,preserve_order,std`.

## Frozen implementation baseline

Only these three files may receive implementation changes, compared against
the exact LLP 0149 baseline:

| File | Git blob | SHA-256 | Bytes |
| --- | --- | --- | ---: |
| `tools/exact-native-host/src/main.rs` | `8beb4583fc3c936c16ef17cea81fd4d313f63998` | `dcfe5ca1dada468170e3fea2f91b9ff7b1f344d859e7d3c526a193050708996f` | 107,992 |
| `tools/exact-native-host/developer_runner.py` | `4c4ae2150bb031f7e718ff3e035cbb1d2125cdd0` | `e0cc35b684d2f285e04fc50bc2158aa073fe78166358eea499019de9c20ca709` | 397,801 |
| `tools/exact-native-host/test_developer_runner.py` | `21801b14db47783762e9a45ed0532164b0ec71c1` | `732a31bd989683298a321558d85b631125fd2b9f1dcca59ef4813b5e8b5270c5` | 205,336 |

No Exact file, fourth implementation file, shared subsystem, evidence schema,
runner mode, target pause, or behavior outside LLP 0150's enumerated delta is
authorized.

## Fixed execution inputs and host

| Input | Bound identity |
| --- | --- |
| LLP 0143 V5 acceptance-record blob | `d1452ae10d3f4382fe601638ce414ab425261238` |
| Resolved graph SHA-256 / size | `e744a2553309efeb7f3db88ac862faa91fc2b4211136e179cf0647a8c055a321` / 532,286 |
| Input lock SHA-256 / size | `051b73c116ddc33c00569bfe31ed72c42d4d18a7e230612b45eb881475537f9b` / 8,110 |
| Cargo closure SHA-256 / files | `38723a6a1589c2d68ff7d7f0bbcae1cc5f58d85070103d97d5d1a5270578b9f2` / 17,847 |
| Ubuntu host manifest SHA-256 | `21425de0d19d3f360bf630976ac0e2555fa7e976194a398b05a2d8e11d78e28d` |
| Ubuntu native closure SHA-256 | `81ad0e3f7003c6530a9964f463cedfd73a768ad13d8deb069bf408a907480f73` |
| Presenter manifest blob / SHA-256 | `0480785844a1db5e9f1068b8c4de81530b473b43` / `5597d52f921e912e89caa43b53591606bacce1a6a790113ad6e7ffc5c1eb6360` |
| Presenter closure | 159 `.deb` files / 89,450,494 bytes |
| Host / target / Rust | `expo-build-1000` / `x86_64-unknown-linux-gnu` / 1.93.1 |
| Strict known-hosts SHA-256 | `68f79bb13c75b7321224d02c757c453f472b7305731fdfc870da5ea30eccdcdd` |

Every mutable root and transaction identity is fresh and exclusive to LLP
0150. Reused immutable bytes require complete pre-use re-attestation. No
Internet acquisition or substitution is authorized.

## Owner acceptance and execution authority

Charlie Cheever directed:

> I accept LLP 0150 Draft blob
> c3fbcb6ac25c26d9c27e2988f1fb631d337349f2, SHA-256
> eaab4194081a0694c443b53a7c474387d58f6dba00a1b8cadc76070efe1197f1,
> 28,806 bytes, after Codex review blob
> 8a77f5243357ed28c8cb58ae45d04fb16f0ef6d9 and Claude/Fable review blob
> f2d04327999082d69f61623d69ecc9c5bacd1f96. I authorize the status-only
> transition to Accepted blob
> 1e593d9a8d0f5528f5de3812a3f8fe84457a1609 and execution under the
> six-additive-person-hour ceiling, including the mandatory
> frozen-implementation review before implementation commit, transfer, or
> remote mutation. The review must confirm the replay permutation, reconnect
> indices 13–15, and v1 evidence-shape compatibility.

This grants, in order:

1. the exact status-only transition to `Accepted` and this acceptance record;
2. implementation of only the three-file semantic, validation, adversarial,
   authority, and mechanical successor delta enumerated by LLP 0150;
3. freezing the three candidate identities and one canonical complete diff;
4. one fresh independent read-only frozen-implementation review, including
   host/static and target-independent tests;
5. only after unqualified frozen-review `READY`, implementation commit, push,
   and readback;
6. fresh read-only fleet and target preflight followed by strict-host-key,
   hash-attested transfer and the offline execution transaction on
   `expo-build-1000`; and
7. one attended Ubuntu Session B and one terminal LLP 0150 outcome.

No implementation commit, transfer, remote build or mutation, or execution
transaction may precede the frozen review. A supplemental local cached build
used by the read-only reviewer is non-authoritative. No phone, `adb`,
`fastboot`, boot, flash,
kernel/module work, dependency or Exact repin, package outside the reviewed
presenter closure, public VNC, production deployment, public evidence claim,
or LLP 0143 credit is authorized.

## Claim boundary

The maximum successful evidence class is `DeveloperPixelProof`. Every receipt
retains exactly:

```text
evidence_class=DeveloperPixelProof
llp_0143_credited_admission=false
pinned_real_producer_host_credit=false
complete_read_set_observed=false
complete_exec_set_observed=false
retroactive_credit_permitted=false
```

A blocker carrying that evidence-class field is not a successful proof.
Success cannot be reclassified as LLP 0143 credit.

## Ceiling and initial state

The six-additive-person-hour ceiling began at owner acceptance, recorded as
2026-07-26T22:52:30Z. Drafting and the two-family Plan review before
acceptance are outside the ceiling. Implementation, concurrent worker review,
host/static validation, transfer, remote execution, evidence return, and
closeout time are charged additively. Passive waiting for owner input or an
external state is not charged.

At activation:

- execution state: `STARTED`;
- charged person-hours: `0.00`;
- remaining person-hours: `6.00`;
- status-only transition and acceptance record: authorized, not yet committed;
- implementation correction under LLP 0150: not started;
- frozen implementation review: not started;
- implementation commit or transfer under LLP 0150: none;
- remote mutation under LLP 0150: none;
- evidence class if successful: `DeveloperPixelProof`;
- LLP 0143 credited admission: false.

The append-only execution ledger is maintained in
`docs/exact-native-host-gate.md`. The accepted Plan, this record, and both
review artifacts must be committed, pushed, and read back before any
implementation-source edit.
