# LLP 0149 Ubuntu Exact pixel tranche — reproducible blocker

<!-- @ref LLP 0149#evidence-and-outcomes — this finalized Outcome 2 closes
the accepted execution slot without an attended or credited pixel claim. -->

The owner-authorized offline transaction began on `expo-build-1000` at
`2026-07-26T20:19:34.899759Z` and stopped fail closed at the Session A
`automated-session` boundary. The runner finalized the packet at
`2026-07-26T20:20:50.011429Z`.

- Outcome: **Reproducible blocker** (`SESSION_A_FAILED`).
- Expected: the hash-attested integration binary exits Session A with status
  0 after admitting the exact 30-operation Ready transaction.
- Observed: status 1; the first mismatch is real Ready operation 12,
  `SetProp { view_id: 4, key: "testId", value:
  String("rust-counter-increment") }`, while the reviewed Expose allowlist
  requires `accessibilityLabel="Increment"` at index 12.
- Session stderr SHA-256:
  `66cd40ed235528e34681e61dd4cf323e397fbe42fcead6f1abb120deaad1377f`.
- Expose execution commit/tree:
  `4adf3a46018231e39123ce0d3afc7df7c0ff6db7` /
  `c981e6795b2e87b65130a13fa93adff64f69dfe5`.
- Frozen implementation commit/tree:
  `e7a094a4b75f85415e71b395e999c21b66dfd4e5` /
  `16cd793343b40c0185c3278f89431e1a22fb95a1`.
- Exact commit/tree:
  `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` /
  `f900cd86e9e8c70bef8492fb87b2315133ec6b77`.
- Developer runner SHA-256:
  `e0cc35b684d2f285e04fc50bc2158aa073fe78166358eea499019de9c20ca709`.
- Built integration binary SHA-256:
  `0b752a4dd51dff9f81e22fdbae227036b9c1acdf78235e5ca2350ebae55e548c`.

## Earliest blocker and root cause

LLP 0149 corrected the two defects previously observed: the Ready fixture now
requires 30 operations and binds both viewport-bearing operations to the
caller's `320 x 240`. The real producer passed the exact operation count and
operations 0–11, then exposed a different property order for the increment
button:

```text
real operation 12:
  SetProp(view_id=4, key="testId", value="rust-counter-increment")

reviewed allowlist operation 12:
  SetProp(view_id=4, key="accessibilityLabel", value="Increment")
```

The synthetic fixture orders the increment button's properties as
`accessibilityLabel`, `accessibilityRole`, then `testId` at operations 12–14.
That is the separate TypeScript encoder-table order, but this transaction uses
Exact's Rust `contract-native` producer. Pinned Rust sources create, normalize,
and encode these properties as `testId`, `accessibilityLabel`, then
`accessibilityRole`; `contract-native` explicitly enables
`serde_json/preserve_order`, and the returned Cargo metadata confirms
`indexmap,preserve_order` in the built feature graph.

The ordering proof is pinned by `counter.rs` blob
`c526c12a8795641e0075824eab6b5f7faa921245`, `reconcile.rs` blob
`8f3f2faa304299acf293f2e6ddc804c8d8105d1a`, `stylenorm.rs` blob
`f33636d5b2b560096037ef3984e92c7a757da28b`,
`contract-native/Cargo.toml` blob
`599b5b6c481b577d2c4b6e95561accd722cec55b`, and `host.rs` blob
`32cf4f385e610db792c5e8cfdfdc1c51a0ebe45a`.

The full pinned Rust source path statically proves operations 12–15 as
`testId`, label, role, then `BindEvent`, and leaves operations 16–29 as
documented by the reviewed fixture, including the caller-owned `320 x 240`
root style and layout. Because runtime admission reports only its first
mismatch, this packet dynamically proves operation 12 but does not dynamically
observe operations 13–29. The static proof and runtime observation must remain
distinct.

The orderly external-root shutdown request was correctly refused because no
projection had been accepted. The runner then used its targeted Drop/reap and
unit teardown path. This is an Expose producer-allowlist modeling defect, not
permission to loosen the operation set or ordering.

The bounded next experiment is a separately reviewed Ready-only successor that
reorders operations 12–14, gives the reconnect negative the same Rust property
order, rejects the old TypeScript order and other permutations, and pins the
five Rust ordering-authority blobs. Its host/static gate should compare the
hand-authored allowlist against the real pinned Rust producer so fixture and
matcher cannot validate the same mistaken model. The unchanged operation
count, topology, styles, two-operation Interactive allowlist, caller viewport,
authority, inputs, offline boundary, presenter policy, evidence schema, and
non-credit fields remain fixed. A new Ubuntu build/run requires a fresh
reviewed Plan and owner authority.

## Handoff correction retained

The strict-host-key handoff used the single fresh root
`/home/ccheever/expose-build/llp0149/20260726T201033Z`. The transferred Git
bundle is 8,778,715 bytes with SHA-256
`ad0236961d7327ee6fc2fe4c592bd1b37e3d65a7b77ce61edda90613c2f15282`.

After the remote SHA-256 and size passed, an auxiliary pre-clone invocation of
`git bundle verify` returned exit 1 and
`error: need a repository to verify a bundle`: that Git command verifies
applicability against the current repository, but no repository existed yet.
The root then contained only the regular bundle; the clone, workspace, Cargo
home, target, evidence, controls, and units were absent. An independent
read-only governance audit returned `CONTINUE_SAME_ROOT`, requiring the failed
invocation to remain disclosed and prohibiting a replacement root.

From `2026-07-26T20:17:50Z` through `2026-07-26T20:17:52Z`, the same root
re-attested the bundle, cloned it once, ran
`git -C input/expose bundle verify <absolute-bundle-path>`, strict `git fsck`,
and exact commit/tree/blob/clean-status readback. All passed. This operational
command-context correction changed no reviewed input and did not mint a second
transaction.

## Teardown and mutation boundary

The offline build and all 27 binary self-checks passed. Session A's transient
unit stopped and reset successfully. Final readback was
`LoadState=not-found`, `ActiveState=inactive`, `SubState=dead`, `MainPID=0`,
an empty control group, and no fallback kill. The workspace, Cargo home,
target, root-control directory, unit, cgroup, and related processes are
absent.

The fixed runner order stopped before presenter provisioning. A separate
post-run strict-host-key read-only operator audit, outside the canonical
runner packet, found `dpkg --audit` clean, all 159 fixed presenter packages
still uninstalled, no `/tmp/.X11-unix/X42`, and no listener on port 59042. No
Xfce, TigerVNC, Session B, window, capture, tunnel, attended prompt,
native-pointer observation, or device action started.

The durable remote original remains under
`/home/ccheever/expose-build/llp0149/20260726T201033Z/evidence/`. No phone,
`adb`, `fastboot`, boot, flash, or kernel/module action occurred.

## Evidence and claim boundary

The remote original's `SHA256SUMS` covers all 19 runner evidence artifacts and
verifies completely; its SHA-256 is
`032f400a64f60e8860b0d22564a4ecfc6b637f03960eaa8d131c9448e9034aa4`.
The checked-in packet adds this tracked README as a twentieth checksum entry.
The README changes no runner artifact or receipt, and the canonical evidence
validator reports `EVIDENCE_VALID` for the complete checked-in packet.

- `receipt.v1.json`: 1,337 bytes, SHA-256
  `c814c5c54b762a02de0d37e734d7da439b51c1c00bb7d1739d21586ebf7d96c0`.
- `session-a-process.v1.json` SHA-256:
  `f2a9a8c4ea9a5608ec6c89d1a1c6a93e39ef74d83fcf7ce2af5c8329b8f8d78a`.
- `self-checks-report.v1.json` SHA-256:
  `8770a8850f93078e7d70d60c51a16adeb3c276ed18ac2c935715dc55e65c2e16`.

The packet's fixed boundaries are:

```text
outcome=Reproducible blocker
evidence_class=DeveloperPixelProof
llp_0143_credited_admission=false
pinned_real_producer_host_credit=false
complete_read_set_observed=false
complete_exec_set_observed=false
retroactive_credit_permitted=false
observation_name=not applicable
```

Here `evidence_class` names the tranche's maximum claim class; this blocker is
not a successful `DeveloperPixelProof`. It earns no attended pixels, human
readability, native-pointer, Session B, presenter, or LLP 0143 credited
admission claim. LLP 0143, LLP 0147, and LLP 0148 remain
`historical_input_only=true` as a governance/runner treatment; that phrase is
not a serialized receipt field. Per LLP 0149, Outcome 2 closes the accepted
execution slot; unused time does not authorize a retry.
