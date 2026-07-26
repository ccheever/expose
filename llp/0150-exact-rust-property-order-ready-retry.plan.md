# LLP 0150: Exact Rust Property-Order Ready Retry

**Type:** Plan
**Status:** Accepted
**Systems:** Exact Native, Graphics, Input, Build, Evidence
**Author:** Charlie Cheever / Codex
**Date:** 2026-07-26
**Revised:** 2026-07-26
**Related:** LLP 0001, LLP 0141, LLP 0143, LLP 0147, LLP 0148, LLP
0149; Exact repo: LLP 0331, LLP 0332, LLP 0333, LLP 0334

## Summary

Retry the closed LLP 0149 Ubuntu `DeveloperPixelProof` tranche after
correcting only the increment button's Ready property order. LLP 0149's
offline build and all 27 self-checks passed, but real Session A stopped at
operation 12: pinned Rust `contract-native` emitted
`testId="rust-counter-increment"` while Expose's hand-authored fixture and
matcher expected `accessibilityLabel="Increment"`.

The stale order matches Exact's separate TypeScript encoder-table order. The
producer in this transaction is the pinned Rust path, which preserves
`testId`, `accessibilityLabel`, `accessibilityRole`, then `BindEvent`.
LLP 0149 dynamically observed only the first mismatch at operation 12.
Operations 13 through 29 remain statically derived from pinned source and
build metadata, not dynamically observed by that terminal packet.

This Plan reorders operations 12 through 14 in the Ready fixture and matcher,
corrects the reconnect negative to model the same real producer, rejects all
five wrong permutations, and adds a positive self-check that compares the
actual pinned Rust producer's decoded operations 12 through 15 with the
independently hand-authored allowlist slice. All other Ready and Interactive
operations, inputs, process and presentation behavior, evidence fields, and
claim boundaries remain fixed.

Success still means only `DeveloperPixelProof` and
`DeveloperUbuntuPixelObservation`. It does not satisfy, reopen, imply, or
retroactively upgrade LLP 0143 `PinnedRealProducerHostCredit`.

## Predecessor disposition

LLP 0149 is closed as terminal Outcome 2, **Reproducible blocker**, under:

- accepted Plan blob `08a6d6d361da29c67ad4df5da155bff6fc36cc90`,
  SHA-256
  `c6ac7991f38e2be5c91cf22bb92371cc943748fdf251fe95be801ae8390d17cf`,
  20,268 bytes;
- acceptance-record blob
  `d440d90ce08a0fb780bbcb0edb5c3b22dcd64375`, SHA-256
  `446e8b345900b1a2eca3e2a9537e4cf276de9d536401c8ba05a1d37b3248375b`,
  8,045 bytes;
- frozen implementation commit/tree
  `e7a094a4b75f85415e71b395e999c21b66dfd4e5` /
  `16cd793343b40c0185c3278f89431e1a22fb95a1`;
- execution commit/tree
  `4adf3a46018231e39123ce0d3afc7df7c0ff6db7` /
  `c981e6795b2e87b65130a13fa93adff64f69dfe5`; and
- terminal closeout commit/tree
  `d036ec9dfac95f0eb6dec0e2e8039724efa54040` /
  `2f5538a144b68bfe72069c9b03d5fe228cc8c504`.

The checked-in packet is
`docs/exact-developer-pixel-runs/20260726T202050Z-ubuntu-24.04/`.
Its 20-entry `SHA256SUMS` has SHA-256
`49717dcbac7b9221f7e85c68b7fab9fb751e9fabba52720603a991644c566b9c`;
the canonical receipt has SHA-256
`c814c5c54b762a02de0d37e734d7da439b51c1c00bb7d1739d21586ebf7d96c0`.
The packet validates as `EVIDENCE_VALID`.

Exact authority and immutable inputs re-attested, the offline build passed,
and all 27 synthetic self-checks passed. The real 30-operation frame then
matched operations 0 through 11 and failed at operation 12. Its stderr
SHA-256 is
`66cd40ed235528e34681e61dd4cf323e397fbe42fcead6f1abb120deaad1377f`.
Because the gate reports its first mismatch, the packet does not dynamically
observe operations 13 through 29.

Targeted Drop/reap and transient-unit teardown passed. Presenter staging,
package installation, Xfce/TigerVNC, Session B, an attended prompt, a window,
native-pointer observation, and device work never began. LLP 0149 consumed
3.34 additive person-hours; its unused 1.66 hours and its one execution slot
are extinguished.

This Plan must not edit or reuse LLP 0149's remote root, source checkout,
workspace, Cargo home, target, controls, unit names, nonce, receipt, marker,
evidence root, or person-hour ledger.

## Normative baseline and allowed delta

The complete execution contract remains LLP 0147 at accepted Git blob
`bbe40282b7ef232c333d42a88e35d55a2dd59505`, SHA-256
`09392e0a9a486a8d1190169af9d50092fe5631786523bf48aa58f99b80916d04`,
28,677 bytes, together with its acceptance-record Git blob
`3e4f4ff6aea1f178adfd01df69f74254484216a1`, SHA-256
`c90c3ab3e6e632af4aadfd8b5d930dc81cd5bc9962584d7a2e7db496d2a1edf7`,
6,774 bytes. LLP 0149 supplies the otherwise-correct 30-operation,
caller-viewport Ready contract at the exact identities above.

The frozen LLP 0149 implementation baseline is:

| File | Git blob | SHA-256 | Bytes |
|---|---|---|---:|
| `tools/exact-native-host/src/main.rs` | `8beb4583fc3c936c16ef17cea81fd4d313f63998` | `dcfe5ca1dada468170e3fea2f91b9ff7b1f344d859e7d3c526a193050708996f` | 107,992 |
| `tools/exact-native-host/developer_runner.py` | `4c4ae2150bb031f7e718ff3e035cbb1d2125cdd0` | `e0cc35b684d2f285e04fc50bc2158aa073fe78166358eea499019de9c20ca709` | 397,801 |
| `tools/exact-native-host/test_developer_runner.py` | `21801b14db47783762e9a45ed0532164b0ec71c1` | `732a31bd989683298a321558d85b631125fd2b9f1dcca59ef4813b5e8b5270c5` | 205,336 |

The only permitted implementation-semantic and evidence-validation delta is:

1. reorder Ready fixture and matcher operations 12 through 14 from
   `accessibilityLabel`, `accessibilityRole`, `testId` to
   `testId`, `accessibilityLabel`, `accessibilityRole`;
2. give the 29-operation reconnect negative the same Rust property
   subsequence at its own operations 13 through 15, so its rejection proves
   the reconnect shape is inadmissible rather than relying on a second
   modeling error;
3. add executable rejection of every other permutation of those exact three
   key/value operations; and
4. add an executable real-Rust-producer parity triangle for operations 12
   through 15: actual producer equals the corrected fixture slice, actual
   producer differs from the stale TypeScript-order slice, and the exact
   full-frame matcher admits the actual frame;
5. individually attest the eight ordering-proof objects below and admit the
   exact integration-lock `serde_json` feature set from locked/offline Cargo
   metadata after its offline boundary is proven;
6. make success evidence validation require and exact-join the self-check
   report, process invocation, complete ordered 33-name result, transient-unit
   teardown, post-self-check re-attestation, and authority; and
7. add the corresponding host-only pin, feature, authority, self-check
   evidence, removal, mutation, and stale-predecessor adversaries.

The non-semantic expected-property map literal may be reordered to match the
producer for readability. Mechanical successor plumbing may bind the
reviewed and accepted LLP 0150 identities, use `expose-llp0150-*` namespaces,
require the expanded self-check corpus, preserve LLP 0149 as historical input,
create fresh output roots, and update tracked status/evidence documentation.

No fourth implementation-source file and no Exact file may change. Tracked
LLP, review, acceptance, status, and terminal-evidence documents remain
governance artifacts rather than implementation-source exceptions. Add
specific `@ref LLP 0150#...` annotations to the non-obvious property-order,
real-producer parity, and fail-closed pin checks.

Do not sort the three properties, compare them as a set or map, accept more
than one order, accept “Rust or TypeScript” order, or change Exact to
reproduce Expose's stale fixture. Do not change operation count, any other
operation, style predicate, topology, handler rule, viewport, Interactive,
adapter, renderer, window, input, presenter, evidence schema, teardown, or
claim field.

These validation changes consume the existing v1 artifact shapes. They do not
add a receipt field, new evidence format, review-only runner mode, or remote
pause. Any further semantic discrepancy, new input, missing byte, source or
feature drift, control-flow change outside the bounded producer-parity
self-check, or need to alter a shared subsystem exceeds this Plan and stops
for a fresh decision.

## Why the Rust property order is exact

The fixed Rust source chain is deterministic:

1. `packages/exact-native-ui/src/counter.rs` authors the increment button
   kind, test ID, label, and press handler.
2. `packages/exact-native-ui/src/node.rs` materializes the button semantics
   and press event.
3. `contract-native/src/lowering.rs` supplies the `Pressable` host type and
   the effective static `accessibilityRole="button"` value.
4. `packages/exact-native-ui/src/reconcile.rs` collects semantic properties as
   `testId`, `accessibilityLabel`, then `accessibilityRole`.
5. `contract-native/src/stylenorm.rs` inserts the canonical properties in
   that same order.
6. `contract-native/Cargo.toml` enables `serde_json/preserve_order`; returned
   metadata from the fixed Expose integration lock resolves
   `serde_json@1.0.151` with exactly
   `default,float_roundtrip,indexmap,preserve_order,std`.
7. `contract-native/src/host.rs` iterates the insertion-ordered map and emits
   style, properties, then events.
8. `contract-native/src/encoder.rs` appends and drains operations in call
   order.

The five primary ordering-authority identities first isolated by LLP 0149
are:

| Exact path | Git blob | SHA-256 | Bytes |
|---|---|---|---:|
| `packages/exact-native-ui/src/counter.rs` | `c526c12a8795641e0075824eab6b5f7faa921245` | `49da7f9066be56457b89ee7264addcccd29726fceecd79c65132a745e2376095` | 10,291 |
| `packages/exact-native-ui/src/reconcile.rs` | `8f3f2faa304299acf293f2e6ddc804c8d8105d1a` | `e5ed19949a06cf32baa625e66d93fa3d7d4fae57a308dea9ca9baa3306e65a21` | 11,635 |
| `contract-native/src/stylenorm.rs` | `f33636d5b2b560096037ef3984e92c7a757da28b` | `2280666bc400bd61ffa866d3b5e260a78cfa90312a0c009d31c5da2719acc24c` | 22,139 |
| `contract-native/Cargo.toml` | `599b5b6c481b577d2c4b6e95561accd722cec55b` | `167cf5317c332dd3b3c1f001d7eb5b10c6f8bfd883105ef56af3e41cccf5d83b` | 1,954 |
| `contract-native/src/host.rs` | `32cf4f385e610db792c5e8cfdfdc1c51a0ebe45a` | `dd7464240948b09c12f1828b3e8bbb6e91e6728bb150723afdd4b40659ff87cb` | 41,704 |

Three supporting identities close the builder-to-wire proof while remaining
inside the same already-fixed Exact commit:

| Exact path | Git blob | SHA-256 | Bytes |
|---|---|---|---:|
| `packages/exact-native-ui/src/node.rs` | `abf1c07d3a77784f95bd699b4e1551b5bf423055` | `f82778fb3958f2bcf041fe54603c35aab48337a18b3ca443340cbabb65b87836` | 18,978 |
| `contract-native/src/lowering.rs` | `b6ee35f038e72d93de7f25a0e015e34e09b4ccbe` | `aa1031fba88792750294ee417aaf17faf08c1374d36651867d7fd8c38fd559d4` | 13,712 |
| `contract-native/src/encoder.rs` | `ab7d88b2cd442a0faac8bca8c515363b05e23b91` | `0ce97c2c91d7a8b22a1585fdb8b393f3d79fe8fc8f0514168955d35bfe33ca64` | 54,277 |

The LLP 0149 transaction supplies independent runtime corroboration:
operation 12 was `testId`. That evidence does not establish the remaining
runtime sequence, so this Plan requires both the pinned static chain and a
fresh actual-producer parity self-check before fresh Session A.

<!-- @ref LLP 0150#why-the-rust-property-order-is-exact — preserve-order
Rust lowering, not the separate TypeScript encoder tables, defines this
producer-specific wire order. -->

## Exact initial Ready allowlist

Admit exactly this ordered initial pending-mount sequence:

| Index | Exact operation |
|---:|---|
| 0 | `CreateView(0, View)` |
| 1 | `CreateView(1, View)` |
| 2 | `SetStyle(1, mask_lo=0x00000003200443c3, mask_hi=0x300)` |
| 3 | `SetProp(1, testId="rust-counter-root")` |
| 4 | `CreateView(2, Text)` |
| 5 | `SetStyle(2, mask_lo=0x1800800000044000, mask_hi=0x300)` |
| 6 | `SetProp(2, testId="rust-counter-count")` |
| 7 | `CreateView(3, Text)` |
| 8 | `SetProp(3, text="Count: 0")` |
| 9 | `SetStyle(3, mask_lo=0x0800800000000000, mask_hi=0x100)` |
| 10 | `CreateView(4, Pressable)` |
| 11 | `SetStyle(4, mask_lo=0x10000030a00443c0, mask_hi=0x300)` |
| 12 | `SetProp(4, testId="rust-counter-increment")` |
| 13 | `SetProp(4, accessibilityLabel="Increment")` |
| 14 | `SetProp(4, accessibilityRole="button")` |
| 15 | `BindEvent(4, Press, issued_handler_id)` |
| 16 | `CreateView(5, Text)` |
| 17 | `SetStyle(5, mask_lo=0x0000000000044000, mask_hi=0x300)` |
| 18 | `SetProp(5, selectable="false")` |
| 19 | `CreateView(6, Text)` |
| 20 | `SetProp(6, text="Increment")` |
| 21 | `SetStyle(6, mask_lo=0, mask_hi=0x100)` |
| 22 | `CreateView(0, View)` |
| 23 | `SetChildren(0, [1])` |
| 24 | `SetChildren(1, [2, 4])` |
| 25 | `SetChildren(2, [3])` |
| 26 | `SetChildren(4, [5])` |
| 27 | `SetChildren(5, [6])` |
| 28 | `SetStyle(0, exact_root_style(width=320, height=240))` |
| 29 | `ComputeLayout(0, 320, 240)` |

Operation 22 remains intentional. Require exactly 30 decoded and parsed
operations, `header.op_count=30`, root ID 0, first-seen dirty-parent flush
order, and the caller-owned `320 x 240` viewport. Do not normalize properties,
remove the repeated root create, admit the 29-operation reconnect snapshot,
accept Exact's `393 x 852` reference viewport, or accept “29 or 30.”

After Ready admission, the existing fresh Exact-kernel replay remains
authoritative. Interactive remains exactly:

1. `SetProp(3, text="Count: 1")`; and
2. `ComputeLayout(0, 320, 240)`.

<!-- @ref LLP 0150#exact-initial-ready-allowlist — the increment property
slice is testId, label, role, then the dynamically issued press binding. -->

## Fixed inputs

All LLP 0147 and LLP 0149 immutable inputs remain byte-for-byte fixed:

| Input | Fixed identity |
|---|---|
| Exact commit / tree | `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` / `f900cd86e9e8c70bef8492fb87b2315133ec6b77` |
| LLP 0143 V5 acceptance-record blob | `d1452ae10d3f4382fe601638ce414ab425261238` |
| Expose integration lock (`tools/exact-native-host/Cargo.lock`) SHA-256 / size | `90c1f15ab71b4eb6a90a1a48708b14cc33b0d8171914667e5ee2f59b3f04661e` / 60,113 |
| Resolved graph SHA-256 / size | `e744a2553309efeb7f3db88ac862faa91fc2b4211136e179cf0647a8c055a321` / 532,286 |
| Input lock SHA-256 / size | `051b73c116ddc33c00569bfe31ed72c42d4d18a7e230612b45eb881475537f9b` / 8,110 |
| Cargo closure SHA-256 / files | `38723a6a1589c2d68ff7d7f0bbcae1cc5f58d85070103d97d5d1a5270578b9f2` / 17,847 |
| Ubuntu host manifest SHA-256 | `21425de0d19d3f360bf630976ac0e2555fa7e976194a398b05a2d8e11d78e28d` |
| Ubuntu native closure SHA-256 | `81ad0e3f7003c6530a9964f463cedfd73a768ad13d8deb069bf408a907480f73` |
| Presenter manifest blob / SHA-256 | `0480785844a1db5e9f1068b8c4de81530b473b43` / `5597d52f921e912e89caa43b53591606bacce1a6a790113ad6e7ffc5c1eb6360` |
| Presenter closure | 159 `.deb` files / 89,450,494 bytes |
| Host / target / Rust | `expo-build-1000` / `x86_64-unknown-linux-gnu` / 1.93.1 |
| Strict known-hosts SHA-256 | `68f79bb13c75b7321224d02c757c453f472b7305731fdfc870da5ea30eccdcdd` |

Preflight must dual-attest the eight ordering-proof blobs above. After the
metadata unit proves its offline boundary, it must run
`cargo metadata --locked --offline` against the fixed Expose integration
lock and admit the resolved-graph node only when
`serde_json@1.0.151` has exactly
`default,float_roundtrip,indexmap,preserve_order,std`. Exact's repository-level
lock is not the authority for that integration resolution. Any absent or
different byte, source identity, feature set, package, host identity, or fixed
closure input is a blocker; do not acquire or substitute it.

An immutable transfer input may be reused only after complete re-attestation.
Every workspace, Cargo home, target, transaction control, log, checkpoint,
receipt, marker, local evidence root, and remote evidence root is fresh and
exclusive to LLP 0150.

## Required producer parity and adversarial fixtures

The integration binary's bounded self-check mode must retain all 27 LLP 0149
names in their exact current order, then append exactly these six names in
this order, for one canonical 33-name corpus:

- `positive-real-rust-producer-ready-parity`;
- `typescript-fixture-rejected-by-real-producer-parity`;
- `typescript-property-order-as-ready`;
- `property-order-label-testid-role-as-ready`;
- `property-order-role-testid-label-as-ready`; and
- `property-order-role-label-testid-as-ready`.

Each name is appended to the report only after its corresponding executable
assertion passes. The runner requires positional equality with this exact
27-plus-6 sequence, not set equality.

Together with inherited `replay-order-mutation`, the property fixtures reject
all five non-authoritative permutations:

| Self-check | Operations 12–14 |
|---|---|
| `replay-order-mutation` | `testId`, `accessibilityRole`, `accessibilityLabel` |
| `property-order-label-testid-role-as-ready` | `accessibilityLabel`, `testId`, `accessibilityRole` |
| `typescript-property-order-as-ready` | `accessibilityLabel`, `accessibilityRole`, `testId` |
| `property-order-role-testid-label-as-ready` | `accessibilityRole`, `testId`, `accessibilityLabel` |
| `property-order-role-label-testid-as-ready` | `accessibilityRole`, `accessibilityLabel`, `testId` |

Each negative retains the exact authoritative key/value operations and every
unrelated Ready operation. The corrected reconnect fixture must internally
carry `testId`, label, role at its own operations 13 through 15 before the
whole 29-operation reconnect frame is rejected as Ready.

The positive parity self-check must:

1. start one actual pinned `ExternalRootSession` using the selected
   integration executable and worker, `RootKind::RustNative`, generation and
   descriptor identities fixed for the self-check, the caller viewport
   `320 x 240`, and bounded deadlines;
2. require a distinct worker PID, the same executable identity, the exact
   FullSnapshot schema/generation, header tuple `(30, 30, 30, root=0)`, and
   the full existing Ready matcher;
3. obtain the issued handler ID from the real projection, decode through the
   real kernel path, and compare only actual operations 12 through 15 with
   corrected `counter_ready_operation_fixture(real_handler_id)[12..16]`;
4. require the same actual slice to differ from an explicit stale
   TypeScript-order slice with identical values and handler ID; and
5. only after all comparisons pass, accept the projection and perform orderly
   targeted shutdown, verifying the shutdown worker identity.

Do not compare all 30 parsed operations by Debug equality: the synthetic style
fixtures intentionally model admitted masks while real parsed styles contain
additional values. Do not derive the producer side from
`counter_ready_operation_fixture`, the matcher, a fake worker, or a synthetic
vector. Failure before acceptance must enter the targeted
`ExternalRootSession` Drop/reap path; that internal synchronous loop is not
itself claimed bounded. During canonical execution, the enclosing transient
unit's watchdog supplies the external bound and its teardown proves an empty
cgroup. No broad process kill is allowed.

The actual-producer parity check and the eight-blob static proof are both
required. Neither substitutes for fresh real Session A.

Host-only runner fixtures must reject any missing, duplicate, failed,
reordered, or unexpected self-check name; a stale 27-name LLP 0149 report;
any ordering-proof blob or `preserve_order` feature mismatch; LLP 0147,
LLP 0148, or LLP 0149 authority substituted for LLP 0150 authority; a wrong
successor blob; and disagreement among the existing authority-bearing
preflight result, required `started.preflight`, re-attestations, completed
checkpoint-authority sidecar, and terminal receipt.

`failure.v1.json` retains its existing shape and does not gain an authority
field. A failure packet instead exact-joins that log to the authoritative
started/receipt records through blocker phase, code, expected/observed values,
retained-log name, process exit, and stderr SHA-256. A partial checkpoint has
no independent authority or observation claim: a success packet requires the
existing authority sidecar to cover the complete checkpoint set, while a
failure packet binds any partial files to its run nonce, process evidence,
terminal blocker, and teardown and leaves observation credit false.

Success validation must require both existing self-check artifacts. It
exact-joins the canonical report's ordered 33 names, passed status, and fixed
non-credit fields with the process record's exact binary `--self-checks`
argv, zero return code, stdout SHA-256, transient-unit identity, inactive
final state, empty cgroup, and post-self-check re-attestation. Host fixtures
must cover artifact removal, stale 27-name reports, name/order/status or
non-credit mutation, wrong argv or stdout hash, authority drift, and failed
unit teardown.

## Execution

Execution is forbidden until the exact Draft passes the review and owner
acceptance boundary below and the accepted implementation passes its frozen
review.

Then use `expo-build-1000` only after fleet, strict-host-key, competing-load,
memory, disk, OS, architecture, package, process, and residual-state
preflights pass. Preserve LLP 0147 reviewer conditions M1 through M5. Use the
single hash-attested Git bundle handoff; verify bundle applicability only
after cloning, with `git -C <checkout> bundle verify <absolute-bundle>`.

The fail-closed order is:

1. re-attest authority, Expose source, Exact source, all eight
   ordering-proof blobs, the Expose integration lock and reviewed resolved
   graph, every other V5 input, Cargo and native closures, presenter closure,
   and any reused immutable transfer input;
2. prove the root-created metadata unit's systemd offline boundary by
   property, namespace, descriptor, and address-family readback;
3. run `cargo metadata --locked --offline` inside that proven boundary and
   admit the exact `serde_json@1.0.151` feature set before any build;
4. build the selected integration binary with `--locked --offline`;
5. run the complete ordered 33-name self-check corpus, including the actual
   Rust-producer parity session, and exact-join the report, process, unit
   teardown, re-attestation, and authority before Session A;
6. run fresh Session A through Ready `Count: 0`, Expose pointer dispatch,
   authenticated causally newer Interactive `Count: 1`, parity, and teardown;
7. verify and offline-install exactly the reviewed 159-package presenter
   closure only if still absent and only after exact simulation;
8. prove in-unit X11 reachability, start a new loopback-only
   TigerVNC/Xfce display, and run fresh attended Session B;
9. bind the operator nonce/checkpoints, window-only before/after captures,
   native pointer observation, authenticated update, close, process identity,
   and teardown; and
10. return, validate, document, commit, and push one new immutable evidence
   packet.

Every started phase enters targeted teardown on success, failure,
evidence-write failure, or operator abort; the enclosing unit/controller
supplies the external deadline and proves final process/cgroup absence.
Presenter packages may remain installed exactly as LLP 0147 permits; evidence
records their actual disposition.

The runner and receipt retain exactly:

```text
evidence_class=DeveloperPixelProof
llp_0143_credited_admission=false
pinned_real_producer_host_credit=false
complete_read_set_observed=false
complete_exec_set_observed=false
retroactive_credit_permitted=false
```

No Internet acquisition, repository-backed package fetch, Exact or dependency
change, package outside the reviewed presenter closure, public VNC, phone
attachment, `adb`, `fastboot`, boot, flash, kernel/module work, production
deployment, or public evidence claim is authorized.

## Evidence and outcomes

Create one new finalized directory under
`docs/exact-developer-pixel-runs/<UTC>-ubuntu-24.04/`. Reuse
`exact-developer-pixel-proof-v1` and the LLP 0147 artifact schema without
semantic change, but bind the reviewed Draft, status-only accepted LLP 0150
Plan, acceptance record, implementation commit/tree, eight ordering-proof
blobs and Cargo features, fresh transaction, and fresh run root. Preserve
`historical_input_only=true` around LLP 0143, LLP 0147, LLP 0148, and LLP 0149
inputs. Terminal validation must consume and exact-join the self-check report,
self-check process/unit teardown, post-self-check re-attestation, and complete
ordered 33-name corpus as specified above whenever the transaction claims
that boundary passed; mere presence in `SHA256SUMS` is insufficient. A
self-check failure instead requires the failed process, exact stderr/exit,
unit teardown, and terminal blocker joins and must not claim a completed
report or post-success re-attestation. A blocker carrying
`evidence_class=DeveloperPixelProof` is not a successful proof.

The execution ceiling is **six additive person-hours** after owner acceptance.
Drafting and two-family Plan review are outside the ceiling. Concurrent worker
time is additive; passive owner wait is not. Record an append-only UTC ledger
in `docs/exact-native-host-gate.md`. Predecessor time does not carry forward.
Exactly one result closes LLP 0150:

1. **Developer pixel round trip:** static proof, all 33 self-checks, Session A,
   attended Session B, evidence validation, and teardown pass.
2. **Reproducible blocker:** stop at the earliest named boundary with exact
   expected/observed identity, retained reproducer/log, targeted clean
   teardown, and one bounded next experiment.
3. **Ceiling stop:** no single blocker explains the incomplete state at six
   hours; record last satisfied, earliest unmet, exact residual state, and
   uncertainty.

Any result consumes this Plan's one execution slot and extinguishes unused
hours. Update `docs/current-state.md`, `docs/exact-native-host-gate.md`, and
the relevant host-window evidence boundary with the exact non-credit result.
Success cannot later be reclassified as LLP 0143 credit; that requires a
fresh run under separate closure-bound authority.

## Acceptance boundary

Two independent model families must review one exact Draft byte set and both
must return unqualified `READY`. Record both verbatim, provenance-bound review
artifacts and return the reviewed Draft Git blob, SHA-256, size, findings, and
status-only accepted-blob projection to Charlie. Any substantive revision
requires both families to review the new exact bytes.

Only Charlie may accept those bytes and authorize execution. Do not infer
acceptance from LLP 0149, its unused hours, prior review-disclosure
authorizations, the standing `expo-build-*` grant, prior attendance, or this
correction's apparent obviousness.

After explicit acceptance:

1. change only lifecycle `Status` from `Draft` to `Accepted`;
2. write a byte-pinned acceptance record binding both reviews, predecessor
   closure, the eight ordering-proof identities, three-file baseline, host,
   ceiling, fixed claim fields, and Charlie's exact authority;
3. commit, push, and read back that authority before implementation;
4. implement only the exact three-file delta and freeze each candidate blob,
   SHA-256, size, and one canonical complete diff against the baseline above;
5. obtain one fresh independent read-only frozen-implementation review that
   traces the actual Rust producer, verifies all eight source identities and
   the fixed integration-lock/resolved-graph feature proof, compares the
   complete diff with this allowed delta, runs all host/static and
   target-independent checks, and inspects the producer-parity, evidence-join,
   and teardown paths. It must return unqualified `READY` before
   implementation commit, transfer, or remote mutation;
6. after that source-frozen `READY`, commit, push, and read back the exact
   implementation; and
7. perform fresh target preflights, transfer, and canonical execution. The
   target offline build and complete 33-name run are execution gates, must
   repeat in the fresh execution root, and stop Outcome 2 before Session A on
   any failure.

A frozen-implementation `NOT READY` after acceptance closes Outcome 2 before
transfer. The pre-commit reviewer is not required or authorized to manufacture
a target-only Ubuntu build or self-check result before transfer; any
supplemental local cached build is non-authoritative. No second runner mode,
review-only remote transaction, or post-build reviewer pause is introduced.
Before acceptance, no implementation-source edit, transfer, build, package
mutation, remote run root, or execution transaction is authorized.

## Completion

This Plan completes when one outcome is recorded, every started process and
temporary control is torn down, evidence validates, and tracked documentation
states the claim boundary exactly. A successful attended run advances Exact
as Expose's practical primary UI path; it does not mature LLP 0144, qualify a
production operating-system host, or create LLP 0143 credit.
