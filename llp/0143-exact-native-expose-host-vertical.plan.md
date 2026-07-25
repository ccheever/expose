# LLP 0143: Exact Native Expose Host Vertical

**Type:** Plan
**Status:** Draft
**Systems:** Product, Runtime, Graphics, Input, Semantics, Build, Security
**Author:** Charlie Cheever / Codex
**Date:** 2026-07-25
**Related:** LLP 0005, LLP 0010, LLP 0023, LLP 0024, LLP 0058, LLP 0069, LLP 0071, LLP 0138, LLP 0140, LLP 0141, LLP 0144; Exact repo: LLP 0331, LLP 0332, LLP 0334

> **Not operative while Draft.** On 2026-07-25 the owner directed that this
> Plan replace the completed LLP 0138 Hermes/Fabric gate as the product-side
> work in progress, but implementation is authorized only after Charlie
> Cheever explicitly accepts the **exact pre-acceptance Draft blob of this
> Plan**. A generic direction given before these bytes existed does not accept
> them. Acceptance records that immutable Git blob identity and SHA-256 in an
> acceptance record, then changes only lifecycle metadata to `Accepted`; it
> must not skip directly to `Active`, which LLP 0001 reserves for completed
> implementation. Any substantive change after owner approval requires a new
> reviewed Draft blob and fresh acceptance. Until then, only review and
> read-only preflight are permitted.
>
> **Known precondition — current bytes must not be accepted.** Static review
> of the pinned Exact revision found no public canonical streaming
> host-session/action API. Exact must expose that boundary first; this Plan
> must then be amended, repinned, reviewed, and presented for owner acceptance.

## Summary

After the known Exact API precondition is satisfied and this Plan is repinned
and accepted, spend at most **five person-days** on one host/static Exact
Native vertical: run Exact's real, admitted Rust Native counter producer
through its pinned external-worker substrate; present its output through
Expose's existing scene, input, semantics, headless, and window interfaces;
route an Expose-owned action back to the Exact handler; and render the
resulting state change.

The credited round trip is:

1. a real pinned Exact `CounterSession` emits the `Count: 0` tree/style,
   handler, semantics, and protocol records in an external process;
2. the pinned `exact-kernel` parser/executor applies those records, computes
   Taffy layout, and exports absolute rectangles for the matching generation;
3. Expose joins the authenticated semantics to that Exact-kernel layout by
   stable `viewId`, atomically admits the matching scene and semantics
   projection, and
   renders it through both the deterministic headless backend and the host
   window;
4. in one fresh session, a routed pointer activation targets the Exact-issued
   handler identity; in a second fresh session, semantic `Activate` targets
   that identity;
5. each session receives its own valid Exact action receipt and causally newer
   projection for `Count: 1`; and
6. Expose atomically commits each update, produces a distinct golden frame and
   synchronized semantic dump, and tears down the producer and surface.

This is the smallest evidence-bearing step toward the Exact renderer host
required by Active LLP 0141. It is input to Draft LLP 0144, not acceptance or
promotion of that system-UI proposal. It is not a production renderer, shell,
compositor, phone backend, or release claim.

In this counter vertical, **action receipt** means the authenticated terminal
`Interactive` observation whose producer frame cumulatively acknowledges the
specific host-event sequence and is joined to the causally newer projection.
It does not mean or manufacture a Snapback `OperationTerminalReceipt`, and a
newer protocol payload by itself is not a receipt.

## Authority and work-in-progress disposition

LLP 0141 is the Active product-direction authority. LLP 0138 remains the
accepted historical reset record; its 2026-07-25 addendum records that the bounded
Hermes/Fabric gate closed with its reproducible-blocker Outcome 2 and that the
owner selected this Plan as the replacement WIP **pending this Plan's own
acceptance and preconditions**.

Acceptance of this Plan authorizes only the host/static work below. It does not
authorize a phone command, device attachment, `adb`, `fastboot`, flashing,
booting, fleet access, remote builder mutation, dependency repin, Exact source
modification, or an Expo compatibility claim.

## Static admission result: missing public Exact host boundary

The pinned Exact revision already fixes the earliest blocker:

- `exact_native_worker::run_external_root()` is public, but it is a closed
  one-shot harness. It starts the worker, receives readiness, dispatches the
  hard-coded increment through private `execute_root_actions()`, shuts down,
  and returns only after completion.
- The live `HostCommand`, `WorkerObservation`, receive-frame, and
  action-dispatch pieces needed by Expose are private or `pub(crate)`.
- A public frame decoder exists, but it does not provide a supported live
  session in which Expose can present `Count: 0`, route its own pointer or
  semantic action, bind the resulting receipt, and accept `Count: 1`.

Calling the one-shot helper after an Expose click would create a different
session and fail causality. Copying the private JSON/wire protocol would create
a second authority and violate this Plan's reuse boundary.

The Exact-side prerequisite is therefore a public canonical streaming API that
can start one admitted external root, expose authenticated readiness and
observations, accept an externally routed action bound to an Exact-issued
handler/generation, deliver the newer authenticated Interactive observation
whose transport acknowledgement covers that host command (the counter action
receipt), acknowledge accepted projections, and shut down with bounded
teardown. It should encapsulate the private wire format rather than publishing
private transport details. After that API lands, this Plan must pin the new
Exact commit and compatibility tuple and receive fresh review and owner
acceptance.

### Requested Exact-side work package

The narrow upstream priority is a supported embedder/session façade in
`exact-native-worker`, not a second Expose-specific protocol and not simply
changing `pub(crate)` to `pub` on `HostCommand`, `WorkerObservation`, or the
wire helpers. Exact should remain the sole transport, admission, sequencing,
authentication, acknowledgement, and child-lifecycle authority.

The public boundary may choose different Rust names, but it must provide these
semantics:

- start one explicitly supplied, admitted package/root and worker executable
  with a caller-supplied generation, viewport, and bounded deadlines; do not
  silently select the built-in M2 fixture;
- return a session object that owns the supervisor, authenticated connection,
  worker process, and teardown obligation;
- yield bounded typed events for the authenticated full-snapshot/readiness
  transaction, protocol payloads with their frame type/schema/generation/
  sequence identity, matching handler and semantics projections, interactive
  observations with their acknowledged host-command sequence, fatal
  diagnostics, and orderly close;
- accept a typed root action bound to the session's root, generation, issued
  handler identity, caller correlation identity, and deadline, returning a
  host-command sequence identity that the later authenticated Interactive
  observation's frame acknowledgement must cover;
- give each complete staged projection an opaque acceptance token. Exact may
  advance its private authenticated receive state while decoding the input,
  but it must emit no outbound frame carrying the corresponding cumulative
  acknowledgement and accept no next caller command until the embedder accepts
  that token. Rejection poisons and terminates the session; it does not ask the
  supervisor to roll back an already authenticated receive;
- provide explicit bounded shutdown plus fail-safe `Drop` cleanup that cannot
  leave an unowned worker running; and
- keep credential bytes, private JSON envelopes, raw socket ownership, MAC
  keys, and wire serialization out of the public embedder API.

The existing `run_external_root()` one-shot parity helper should be
reimplemented on that façade or retained as a compatibility wrapper, so its
current security tests continue exercising the same authority rather than a
forked path.

Minimum upstream conformance tests must prove that an external caller can:

1. stop after authenticated `Count: 0` readiness and inspect the exact
   protocol/handler/semantics generation before choosing an action;
2. dispatch the caller-selected issued handler in that same live session and
   bind a causally newer Interactive observation whose authenticated frame
   acknowledgement covers the dispatched host-command sequence;
3. delay projection acceptance without emitting that cumulative
   acknowledgement, then accept and continue;
4. reject wrong-root, wrong-generation, stale/unknown-handler, duplicate,
   out-of-order, and post-close commands;
5. observe bounded fatal/timeout/EOF states and prove the child is gone after
   explicit shutdown, error, or dropped session; and
6. run the existing closed one-shot parity fixture through the new façade
   without weakening its admission or transport checks.

No renderer, Expose scene type, or Expose policy belongs in this upstream API.
Once this seam exists, Expose can own presentation and action routing while
reusing Exact's actual security and lifecycle machinery.

## Fixed Exact input

The static review revision is the following clean Exact commit, observed at
`origin/main` on 2026-07-25:

`1f84d4864888fa9eea70b3aaa6f140c85f516564`

Its commit subject is `llp: LLP 0392 local-first stress test of the Contract
data seam (Active)`, dated 2026-07-25. The initial reviewed file hashes at that
commit are:

| Exact path | SHA-256 |
|---|---|
| `packages/exact-native-ui/src/counter.rs` | `49da7f9066be56457b89ee7264addcccd29726fceecd79c65132a745e2376095` |
| `packages/exact-native-ui/src/lib.rs` | `a05d16da8e4835780a95901b555cf6a3e55217a7f69ff03b2ae670ec1e8a5fdd` |
| `packages/exact-native-ui/include/exact_native_ui.h` | `defcff5972e6680da74acd7aa83be4cb81d8e443852293a3a8cb81e167fcc11d` |
| `packages/exact-native-worker/src/lib.rs` | `31bf0d2f14676e8f85ad3f91bbb1438fbfb84bd94352f54981e225eb7bf5847e` |
| `packages/exact-native-supervisor/src/lib.rs` | `21e831dc704bc43386fc1fba404fbc4e5defb822f4614da4063bdecf05e2539d` |
| `Cargo.lock` | `ec48cfd16127ace3b26941df636e4989a74d123723ddea64071ffffd45117b6f` |

These hashes are review aids, not a substitute for binding the complete Git
tree to the full commit. The implementation must:

- accept an explicit Exact source path; it must never silently discover or
  trust a mutable sibling such as `../exact`;
- resolve its canonical Git top level and require the exact commit above;
- reject modified, staged, untracked, ignored, symlink-substituted, or
  submodule/gitlink-altered input;
- force Cargo targets and caches outside the pinned Exact tree so the build
  cannot create ignored `target/` state inside the admitted source;
- record the full commit, clean-status proof, `Cargo.lock` hash, Rust
  toolchain, target, build profile, and built artifact hashes;
- query and record Exact's actual compatibility tuple, including host API,
  app ABI, deployment manifest, state identity/capsule, transport, protocol,
  Contract IR/semantics, Rust compiler, CLI, and schema package hash where the
  pinned API exposes them; and
- fail closed rather than weakening a version or feature check when the pinned
  producer and Expose presenter disagree.

The credited command re-attests the source commit and complete clean-tree
identity after the build and before reporting credit. Dependency use is
`--locked --offline` (or a mechanically equivalent no-network mode) from an
identified content-addressed Cargo closure. A missing offline closure is a
named build blocker, not permission to fetch during the credited command.

Changing the Exact commit, dependency lock, protocol interpretation, runtime
profile, or any other substantive Plan text requires a new reviewed Draft blob
and fresh owner acceptance. The mechanical `Draft` to `Accepted` metadata
transition is the only allowed change to the Plan file; a separate acceptance
record binds the owner-approved pre-acceptance blob.

## Reuse boundary

### Exact owns

The vertical reuses Exact's production authorities rather than cloning them:

- `exact-native-ui::CounterSession` and its admitted package/root manifest;
- retained application state and reconciliation;
- canonical protocol parsing/execution through
  `exact_kernel::protocol::{OpParser, execute_ops}`;
- Taffy layout and absolute geometry exported from the resulting Exact
  `Kernel` tree through the supported equivalent of
  `Kernel::get_absolute_layout`;
- node and handler identities;
- protocol framing, sequence, acknowledgement, and action receipts;
- the native semantics projection;
- external-worker package admission, authenticated local transport,
  supervisor lifecycle, readiness, and producer-loss behavior.

Contract Native and Rust Native already share the Exact retained producer,
protocol, and kernel execution path. Expose must not create a second Exact
producer, translate raw style operations directly into Expose geometry, run
its own layout for Exact content, manufacture handler IDs or action receipts,
or copy a private wire decoder. It must use a supported canonical Exact
streaming boundary plus the pinned Exact parser/executor/layout authority. The
current pin does not expose the required streaming boundary; §Static admission
result records that pre-acceptance blocker.

### Expose owns

Expose owns the platform presentation boundary:

- binding one admitted Exact app/root owner to one Expose surface;
- strict conversion of the minimal Exact-kernel-produced absolute-layout
  allowlist into `expose-scene` transactions;
- joining authenticated Exact semantics—which intentionally omit
  geometry—to the matching Exact-kernel layout generation by stable `viewId`,
  then projecting that same admitted generation into `expose-semantics`;
- Expose-side hit testing, focus, pointer routing, and semantic action routing;
- atomic acceptance or rejection of the scene and semantics for a generation;
- deterministic headless pixels, semantic dumps, metrics, and the host-window
  presentation;
- resource/queue bounds, diagnostics, poisoning, teardown, and removal of all
  owner state after failure or normal exit.

The adapter is a new Exact-tier boundary. It must not be implemented inside or
as an extension of `product/fabric-adapter`; Exact and Expo share
framework-neutral platform contracts, not a renderer kernel or protocol.

## Admitted vertical

The allowlist contains only what the pinned counter actually requires:

- one app owner, root, and Expose surface;
- `column`, `text`, and `button` nodes;
- the finite style/property set emitted by the pinned counter fixture;
- canonical execution of the admitted protocol batch through `exact-kernel`
  and Taffy before any geometry reaches Expose;
- text content `Count: 0`, `Increment`, and then `Count: 1`;
- one press handler and the corresponding pointer/semantic activation paths;
- initial mount, one state update, and complete ordered teardown.

The Exact kernel supplies all layout rectangles. Expose may quantize validated
finite coordinates for its current integer renderer, but it may not recompute
percentages, flex layout, text layout constraints, or hit targets. A decoded
frame without canonical Exact-kernel execution is non-credit. Any operation,
node, style, event, capability, extra surface, or lifecycle transition outside
this allowlist is rejected before publication.

## Fail-closed transaction

The implementation performs these steps in order:

1. Verify the explicit Exact source, commit, clean tree, lockfile, toolchain,
   built artifacts, package/deployment admission, and complete compatibility
   tuple.
2. Start the admitted producer through Exact's external worker/supervisor and
   authenticated local transport. Do not substitute an in-process counter for
   credited evidence.
3. Wait within a bounded deadline for authenticated readiness and the initial
   complete projection.
4. Decode with the canonical Exact boundary; execute the complete admitted
   operation batch through the pinned Exact kernel; obtain the matching
   absolute-layout tree; join the authenticated semantics to that layout by
   `viewId`; stage both Expose projections privately; and publish neither
   unless owner, generation, topology, geometry, handler, sequence, and
   semantics checks all pass.
5. Atomically publish the `Count: 0` scene and semantics generation; acknowledge
   the frame only after Expose has accepted it.
6. Route exactly one Expose-issued input/action identity to the Exact-issued
   press handler. Bind the dispatch to app, root, surface, generation, input
   sequence, handler, and deadline.
7. Stage any causally newer protocol/semantics frames that arrive before the
   terminal authenticated interactive observation, but require a valid Exact
   action receipt before publishing or crediting `Count: 1`. Output alone is
   not proof that the action crossed the producer boundary.
8. Atomically publish the matching scene and semantics update, acknowledge it,
   and record frame hashes, semantic dumps, receipts, identities, versions,
   timings, and artifact provenance.
9. Request orderly shutdown, observe bounded worker exit, remove all
   owner-scoped scene/input/semantic/handler state, and prove no stale event can
   mutate the removed surface.

Any failure before publication leaves the prior credited generation unchanged.
Any failure after a generation has become visible poisons the session, stops
further input and frame acceptance, removes the affected owner surface and
semantics together, captures the diagnostic, and tears down the worker. A
partial scene or semantics commit is never retained.

## Required fixtures

### Positive fixtures

Host tests must cover:

1. initial real-producer mount to synchronized `Count: 0` pixels and semantics;
2. pointer activation to receipted `Count: 1`;
3. semantic `Activate` to the same receipted state transition from a fresh
   session;
4. deterministic initial and updated headless golden hashes;
5. the same admitted scene and input path through `backend-window`; and
6. complete normal teardown with no retained owner, node, handler, focus, or
   surface state.

### Negative fixtures

Executable host tests must reject at least:

- wrong Exact commit, dirty source, wrong artifact hash, package/deployment
  admission failure, and every relevant compatibility-version mismatch;
- malformed, truncated, oversized, trailing, unknown, duplicate, stale,
  out-of-order, sequence-gap, or post-teardown frames;
- unknown node/opcode/style/property/event/capability and any second root or
  surface;
- cross-owner/root/surface/generation mutation or handler dispatch;
- non-finite, negative, overflowing, or out-of-budget geometry/resource
  values;
- semantics missing a visible actionable node, semantics naming an absent
  scene node, scene topology absent from semantics, handler disagreement, or
  any generation mismatch between the two projections;
- publication or credit of update output without the bound action receipt, a
  receipt for the wrong input/handler/generation, failure to stage safely when
  output arrives before the receipt, duplicate receipt, or receipt without the
  required newer projection;
- frame acknowledgement failure, write/read failure, queue overflow,
  backpressure violation, readiness timeout, action timeout, worker crash,
  premature clean exit, hang, and teardown timeout; and
- any failure injection between private staging and publication, proving the
  old generation remains intact and scene/semantics never split.

The corpus must include both checked recorded protocol fixtures and
programmatically perturbed negatives. Fuzzing the bounded decode/validation
entry point is desirable if it fits the timebox but does not replace the named
cases.

## Evidence classes

Recorded frames are useful for deterministic CI and rejection testing, but
they are explicitly **`RecordedNonCredit`**. Synthetic application output is
also non-credit. Neither can report the round trip complete.

Only **`PinnedRealProducerHostCredit`** may satisfy the successful outcome. It
requires:

- the exact clean source and compatibility evidence above;
- a real admitted `CounterSession` running through the external worker and
  authenticated transport;
- actual producer-issued operations, Exact-kernel-produced layout, handler
  identity, semantics, action receipt, newer protocol output, and teardown in
  each of the two fresh action sessions;
- Expose headless golden and semantic evidence before and after the action; and
- one reproducible host command from a clean Expose checkout. An attended host
  window observation is useful presentation evidence but is not a substitute
  for the automated real-producer proof.

No evidence produced by this Plan is phone, compositor, mobile accessibility,
IME, production-shell, energy, or release evidence.

## Work plan and ceiling

The total implementation and debugging budget, after the Exact API
precondition lands and an amended Plan is accepted, is at most **five
person-days**. One person-day is eight person-hours, for a hard stop at 40
person-hours. All post-acceptance Plan-directed implementation, build, test,
debugging, and review effort counts. Effort is the sum of active human and
agent wall-clock work on this gate; two workers active for one hour consume
two person-hours even when concurrent. The clock starts at the first
Plan-directed action after the acceptance commit.

Maintain an append-only ledger with UTC start/end, worker, activity, hours,
cumulative hours, remaining hours, and evidence pointer. Review/preflight
performed to decide whether these Draft bytes are acceptable is recorded
separately and does not silently consume or authorize the future
implementation budget.

The upstream Exact API prerequisite is outside this unaccepted Plan and needs
its own Exact-side authority and budget. It cannot be charged invisibly to
this future 40-hour ceiling or treated as authorized by these Draft bytes.

1. **Day 1:** lock/provenance verifier, compatibility/feature admission, and
   canonical Exact host-boundary confirmation.
2. **Day 2:** external producer lifecycle plus the minimal strict scene and
   semantics staging adapter.
3. **Day 3:** Expose input/action dispatch, receipt binding, atomic update, and
   deterministic goldens.
4. **Day 4:** named negative corpus, poisoning, teardown, and resource bounds.
5. **Day 5:** clean-checkout command, Ubuntu host/static validation, evidence
   packet, documentation, and outcome record.

Stop when the ceiling is reached. Do not consume the timebox by broadening the
node/style surface, replacing Expose's renderer, implementing a new transport,
or repairing unrelated Exact functionality.

## Outcomes

Exactly one outcome is recorded when the timebox closes:

1. **Round trip:** `PinnedRealProducerHostCredit` passes the complete
   `Count: 0` → receipted activation → `Count: 1` transaction in two fresh
   sessions—one pointer route and one semantic route—with separate receipts,
   deterministic headless goldens, window build/path, negative suite, and
   teardown from one reproducible clean-checkout command.
2. **Reproducible blocker:** the repository contains a host-runnable test or
   verifier that stops at one earliest named boundary, with exact observed and
   expected values, the pinned inputs, person-days consumed, remaining
   uncertainty, owner Charlie Cheever, and one bounded next experiment. Valid
   blocker boundaries are source/admission, build/link, supported decoded-host
   API, external-worker start/auth/readiness, initial protocol, atomic
   scene/semantics projection, Expose routing, Exact event dispatch/receipt,
   update protocol, pixels, or teardown.

Outcome 2 is a completed Plan outcome, not permission to manufacture a local
protocol or credit recorded fixtures. Either outcome ends this WIP slot and
requires an owner decision before a larger renderer-host tranche.

## Verification and artifacts

The implementation adds one documented host-safe command that:

- performs no network or device operation;
- verifies the Expose and Exact identities before building, forces
  `CARGO_TARGET_DIR` and caches outside the Exact source tree, uses
  `cargo --locked --offline` or an equivalent frozen/no-network invocation,
  and verifies the identified offline dependency closure;
- re-attests the Exact commit and complete clean-tree identity after building
  and before assigning evidence credit;
- runs formatting and the affected Rust workspace tests;
- runs all positive and named negative fixtures;
- records the evidence class and refuses `PASS` unless the real external
  producer participated; and
- emits a compact manifest containing source/artifact hashes, compatibility
  tuple, scenario/version identities, frame hashes, semantic dumps, action
  receipt, teardown result, and timings.

The existing root `./dev check` remains the general Expose verification spine.
Any optional real-Exact integration mode must fail with one precise
missing-source message when the pinned clean source is not supplied; ordinary
offline CI may run `RecordedNonCredit`, but it must not silently report the
vertical credited.

## Non-goals

- Phone attachment, boot, flash, `adb`, `fastboot`, or hardware validation.
- A full Exact opcode/style/node implementation.
- A new layout, protocol, transport, producer, supervisor, or application
  framework.
- Extending the Expo/Fabric adapter or comparing performance with Hermes.
- Skia/Vulkan/compositor integration, compositor embedding, shared memory, or
  zero-copy performance work.
- The production system shell, direct Rust system services, independent
  recovery shell, Introspection Service completion, IME, accessibility
  promotion, lifecycle promotion, packaging/reload, motion conformance, or
  mobile security claims.
- Changing the Exact repository or pin during an accepted execution, or
  treating a dirty local checkout as evidence. The pre-acceptance Exact API
  prerequisite necessarily requires this Draft to be amended and repinned
  before it can be accepted.

## Completion and follow-on

This Plan completes only with one of the two recorded outcomes and the
five-person-day ledger. A successful host counter is evidence that the narrow
producer/host transaction is real; it does not accept or mature Draft LLP
0144's system-UI architecture. The next tranche, if any, needs separate owner
authorization and uses the observed boundary to plan text measurement,
focus/accessibility, Introspection Service commits, lifecycle, motion,
production graphics, and phone evidence without assuming this laboratory
renderer is already the product host.
