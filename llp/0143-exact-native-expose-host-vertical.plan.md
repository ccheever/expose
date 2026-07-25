# LLP 0143: Exact Native Expose Host Vertical

**Type:** Plan
**Status:** Accepted
**Systems:** Product, Runtime, Graphics, Input, Semantics, Build, Security
**Author:** Charlie Cheever / Codex
**Date:** 2026-07-25
**Revised:** 2026-07-25 (r5 — byte-close every build-reachable native
toolchain/SDK input, bind declared and decoded protocol counts, and reconcile
the remaining living-corpus API status; still Draft pending review and
exact-blob owner acceptance)
**Related:** LLP 0005, LLP 0010, LLP 0023, LLP 0024, LLP 0058, LLP 0069, LLP 0071, LLP 0138, LLP 0140, LLP 0141, LLP 0144; Exact repo: LLP 0331, LLP 0332, LLP 0333, LLP 0334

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
> **The upstream API precondition is satisfied; Plan authority remains
> lifecycle-gated.** Exact commit
> `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` exposes the public canonical
> streaming host-session/action boundary described below and retains the
> one-shot helper on that authority. This revision pins that commit. While its
> status is `Draft`, it requires independent review and Charlie Cheever's
> explicit acceptance of its exact pre-acceptance Git blob before
> implementation may begin.

## Summary

After this exact pre-acceptance revision is independently reviewed and
owner-accepted, spend at most **five person-days** on one host/static Exact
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
   renders it through both the deterministic headless backend and the
   software `WindowBackend` path used by the host window;
4. in one fresh session, a routed pointer activation targets that session's
   freshly issued Exact handler identity; in a second fresh session, semantic
   `Activate` targets that second session's freshly issued identity; no
   handler, token, or replay history crosses sessions;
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

Charlie Cheever is the authority for two operational actions intentionally
left outside acceptance of this Plan: (a) one network-capable dependency
acquisition transaction, including initial generated integration-manifest and
dedicated-lock resolution plus closure materialization, and (b) hash-attested
source handoff to and use of one named Ubuntu host. Plan acceptance alone
grants neither. A durable prior standing grant counts only when it explicitly
covers the selected machine and action and is cited in the ledger; source
handoff does not authorize a GitHub push unless the grant names that push.
Before the first Plan-directed execution action, the ledger records both
authorizations, the named host, and the acquisition/transfer methods. If either
is absent, execution remains `NOT_STARTED` and the clock does not begin. Both
must be present by **2026-07-29T23:59:59Z**. A denied grant, an owner decision
not to start, or failure to record both by that deadline closes the Plan under
Outcome 0; it cannot occupy the WIP slot indefinitely. Once both are present,
the first acquisition, handoff, or implementation action starts the clock, and
active acquisition/handoff work counts. A later network-capable refresh or
retry requires fresh authorization. Every credited build remains locked and
offline.

## Static admission result: public Exact host boundary present

The new Exact pin resolves the previously named blocker without exposing the
private wire protocol:

- `exact_native_worker::ExternalRootSession::start()` accepts an explicit
  worker program, admitted `DescriptorBundle`, `RootKind`, generation,
  viewport, and bounded startup/action/shutdown deadlines. The returned
  session owns the supervisor, authenticated connection, exact child process,
  and teardown obligation.
- `ExternalRootProjection` exposes a complete authenticated `Ready` or
  `Interactive` staging unit: frame kind/schema/generation/producer sequence/
  acknowledged host sequence, payload bytes, semantics, Exact-issued handler
  handles, diagnostics, and an opaque `ProjectionAcceptanceToken`.
- `accept_projection()` emits no transport frame; `reject_projection()` is
  terminal. `ExternalRootAction` binds the accepted root, generation,
  unforgeable issued handler, correlation identity, and deadline.
  `dispatch_action()` returns the host-command sequence, and
  `receive_projection()` requires the terminal authenticated Interactive
  observation to acknowledge that sequence.
- `shutdown()` authenticates the orderly Close transaction and proves child
  exit/EOF. Fatal, timeout, malformed, stale, foreign, out-of-order, dropped,
  and failed-shutdown paths poison the session and synchronously retain
  kill/reap ownership until the exact child is gone. Raw socket ownership,
  credentials, MAC keys, private JSON envelopes, and wire serialization remain
  private.
- `run_external_root()` is now a compatibility wrapper over the same public
  façade rather than a forked authority.

Exact LLP 0333's façade amendment remains Draft. This Plan therefore admits
the verified API at the exact source pin as an experimental input; it does not
claim a stabilized or generally supported upstream contract.

Before the commit was recorded, the populated authoring checkout reported
`cargo test -p exact-native-worker --quiet -- --test-threads=1` (325 tests),
`cargo clippy -p exact-native-worker --all-targets -- -D warnings`,
`cargo fmt -p exact-native-worker -- --check`, and `git diff --check`. That
aggregate report is environment-dependent developer provenance, not admission:
a later clean-archive full package run reached 226 library tests passed and
then failed `publisher_generated_contract_artifact_is_byte_fresh` because Bun
could not resolve `@exact/contract/compiler`; that review did not rerun clippy
or fmt. The same clean archive, pinned Ibex gitlink, Rust 1.93.1, and
locked/offline dependency set independently passed the named streaming filter
(8 passed, 0 failed) and parity filter (1 passed, 0 failed) below. Only those
reproducible named results establish the public-API prerequisite; none is
Expose vertical credit.

### Satisfied Exact-side work package

The supported embedder/session façade is in `exact-native-worker`, not a
second Expose-specific protocol and not a visibility change on `HostCommand`,
`WorkerObservation`, or the wire helpers. Exact remains the sole transport,
admission, sequencing, authentication, acknowledgement, and child-lifecycle
authority.

The pinned public boundary provides these required semantics:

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

The existing `run_external_root()` one-shot parity helper is retained as a
compatibility wrapper on that façade, so its current security tests continue
exercising the same authority rather than a forked path.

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

At the pin, the following named tests in
`packages/exact-native-worker/tests/external_worker.rs` exist and passed the
independent clean-archive filters just described:

- `streaming_external_root_stages_ready_then_receipts_a_same_session_action`
  covers items 1–3 and the successful bounded-shutdown leg of item 5;
- `streaming_noop_action_is_receipted_without_manufacturing_output` strengthens
  item 2 by proving a receipt without fabricated protocol output;
- `streaming_identity_order_and_post_close_rejections_fail_closed` covers item
  4;
- `streaming_projection_rejection_and_drop_reap_the_exact_worker`,
  `streaming_deadline_and_eof_failures_poison_and_reap_the_worker`,
  `streaming_authenticated_fatal_requires_close_exit_and_eof_before_return`,
  `streaming_fatal_terminal_composite_failures_poison_and_reap`, and
  `streaming_shutdown_exit_and_trailing_byte_fail_closed_and_reap` cover the
  rejection, drop, timeout, EOF, authenticated-fatal, invalid fatal terminal
  composite, bad shutdown exit, trailing-byte, kill, and reap legs of item 5;
  the pin has additional wrong-Close-schema/payload rejection branches, but
  these named tests do not directly establish those branches; and
- `real_external_contract_and_rust_roots_match_embedded_traces` covers item 6.

Day 1 re-verifies that these exact tests remain present at the admitted commit
and passes both
`cargo test --locked --offline -p exact-native-worker --test external_worker
streaming_ -- --test-threads=1` and
`cargo test --locked --offline -p exact-native-worker --test external_worker
real_external_contract_and_rust_roots_match_embedded_traces -- --exact
--test-threads=1` before crediting the API prerequisite. An aggregate package
count without these named results is insufficient.

No renderer, Expose scene type, or Expose policy belongs in this upstream API.
The seam now exists at the pin, so an accepted execution can let Expose own
presentation and action routing while reusing Exact's actual security and
lifecycle machinery.

## Fixed Exact input

The implementation input is the following immutable Exact commit, created on
local `main` on 2026-07-25:

`fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f`

Its commit subject is `exact-native-worker: add streaming external-root
session`, authored at `2026-07-25T05:04:57-07:00`. The initial reviewed file
hashes at that commit are:

| Exact path | SHA-256 |
|---|---|
| `packages/exact-native-ui/src/counter.rs` | `49da7f9066be56457b89ee7264addcccd29726fceecd79c65132a745e2376095` |
| `packages/exact-native-ui/src/lib.rs` | `a05d16da8e4835780a95901b555cf6a3e55217a7f69ff03b2ae670ec1e8a5fdd` |
| `packages/exact-native-ui/include/exact_native_ui.h` | `defcff5972e6680da74acd7aa83be4cb81d8e443852293a3a8cb81e167fcc11d` |
| `packages/exact-native-worker/src/lib.rs` | `895d870cf8f4580961e32852a6712857a56aadafac0fdec562be7e344b6c5cb5` |
| `packages/exact-native-worker/src/host.rs` | `7fc2f99d027aa7f24d2b05c01b3c05ef7c94faf056b55f49fc5816ce79c8df20` |
| `packages/exact-native-worker/src/error.rs` | `4cb2b66959239b7a245f80e1f0bcb43244ee1dc0d9778086daa7644a51fedfef` |
| `packages/exact-native-supervisor/src/lib.rs` | `21e831dc704bc43386fc1fba404fbc4e5defb822f4614da4063bdecf05e2539d` |
| `Cargo.lock` | `ec48cfd16127ace3b26941df636e4989a74d123723ddea64071ffffd45117b6f` |

The admitted M2 external deployment has canonical compatibility-tuple SHA-256
`88568b515fef3a307e689f952dafb686427a9fac8f6ff96c72ca108b87800b4d`.
Its exact compatibility values are:

| Field | Pinned value |
|---|---|
| schema / host API / app ABI / deployment manifest | `0.1` / `0.1` / `0.1` / `0.1` |
| state identity / state capsule / reload receipt | `0.1` / `0.1` / `0.1` |
| transport / package report / protocol | `0.1` / `0.1` / `0.1` |
| Contract IR / semantics | `2` / `"1"` |
| Snapback data profile | `null` |
| toolchain identity | `rustc="workspace-stable"`, `exactCli="exact-m2"` |
| schema package SHA-256 | `37a3c2f9cbe356253bb87cede30a9660a87942dc3b9942317a1517de0dca71e4` |
| Motion identity | schema `1`, digest `0xe6a341a84ae3a2d8` |
| Motion descriptor layouts | `1:1,2:1,3:1,4:1,5:1,6:1,7:1,8:1,9:1,10:1,11:1,12:2,13:1,14:1,15:1` |
| Motion record layouts | `1:4,2:2,3:1,4:1,5:1,6:1,7:1,8:2,9:1,10:1,11:1` |

The canonical external-deployment artifact SHA-256 is
`b54833ae459b4c14356cdae4de9122d1bf2af0537d9908b9415523f70e84d569`;
the compatibility schema SHA-256 is
`3d7563c895c323c01c481dc4bc8c149fab674d0a363731a6a9b2333247a0e183`;
and `rust-toolchain.toml` is
`f066031653d887b7f6ee4d9e5eadce7a3fad395891b849f165e1000e5db5ca6e`
with channel `1.93.1`.

The deployment records Exact target `macos`, profile `external-dev`, and
placement `external` even when its Unix worker tests execute on Linux. These
are the pinned Exact package identities and must not be relabelled. Evidence
also records the actual host OS and Rust target triple separately; no
cross-host result may conflate the two. An Ubuntu pass is LLP 0143
Expose-host evidence only; it is not Exact M2/M5, Exact Linux GUI, or
Exact-presenter qualification.

These hashes are review aids, not a substitute for binding the complete Git
tree to the full commit. The implementation must:

- accept an explicit Exact source path; it must never silently discover or
  trust a mutable sibling such as `../exact`;
- resolve its canonical Git top level and require the exact commit above;
- reject modified, staged, untracked, ignored, symlink-substituted, or
  submodule/gitlink-altered input. Tracked symlinks are admitted only at their
  pinned mode and link-target bytes; every build-reachable gitlink is
  initialized at its pinned commit and recursively clean, or is proven outside
  the resolved build closure;
- force Cargo targets and caches outside the pinned Exact tree so the build
  cannot create ignored `target/` state inside the admitted source;
- materialize a dedicated integration manifest from the explicit canonical
  source path rather than hard-coding `../exact`. That build must inherit
  Exact's pinned `[patch.crates-io]` selection of
  `<Exact>/vendor/taffy` (Git tree
  `27e0fb66d1710e895e9fe730d0bda9b8868a1a45` at this commit); resolving
  crates.io Taffy instead is an identity failure, even if its version string
  matches;
- record the full commit, clean-status proof, `Cargo.lock` hash, Rust
  toolchain, target, build profile, and built artifact hashes;
- query and require Exact's actual compatibility tuple to equal the table
  above, including host API, app ABI, deployment manifest, state
  identity/capsule, reload receipt, transport, package report, protocol,
  Motion, Contract IR/semantics, Rust compiler, CLI, and schema package hash;
  and
- fail closed rather than weakening a version or feature check when the pinned
  producer and Expose presenter disagree.

The credited command re-attests the source commit and complete clean-tree
identity after the build and before reporting credit. Dependency use is
`--locked --offline` (or a mechanically equivalent no-network mode) from an
identified content-addressed Cargo closure. A missing offline closure is a
named build blocker, not permission to fetch during the credited command.

At amendment time the pinned commit is local-only and the ordinary Exact
checkout contains an unrelated modified Swift file, so that checkout is
deliberately non-creditable. Host credit requires a pristine detached checkout
or worktree at the pin. Before a different Ubuntu host can reproduce the run,
the commit must be pushed or transferred through a separately authorized,
hash-attested source handoff; this Plan does not silently fetch or mutate a
remote machine. §Authority and work-in-progress disposition names the
authorizing person and requires the exact host and transfer method in the
ledger.

### Hermetic integration build

The ordinary Expose workspace and `./dev check` must remain independent of an
Exact checkout. Exact-free bounded projection validation may live in a normal
workspace crate. The typed `ExternalRootSession`/`exact-kernel` binding is
compiled only through a generated integration manifest outside both source
trees, populated from the two explicit canonical roots. Neither a checked-in
`../exact` dependency nor environment-based sibling discovery is admissible.

Implementation creates and checks in
`tools/exact-native-host/Cargo.integration.toml.in`,
`tools/exact-native-host/Cargo.lock`,
`tools/exact-native-host/resolved-graph.v1.json`, and
`tools/exact-native-host/input.lock`, plus one
`tools/exact-native-host/native-toolchains/<host-id>.v1.json` per admitted
host. Each host manifest binds one external canonical native-toolchain closure
manifest and its content-addressed storage pointer as specified below. The
input lock records the other files' SHA-256 values, each toolchain-closure
manifest's format, SHA-256, byte size, and storage pointer, and the canonical
`cargo metadata --locked --offline` resolved-graph digest. The graph record
includes every package name/version/source/checksum. Immutable Exact path
packages carry their owning repository, commit, and pinned tree identity;
Expose/integration path packages under this implementation carry their
canonical logical path and exact dependency-manifest blob. Final Expose source
commit/cleanliness is attested separately at credit, so source-only edits do
not masquerade as dependency-graph changes. It must prove that Taffy resolves
to the pinned Exact vendor tree. The credited command never generates or
updates this lock; a missing or differing lock/graph/toolchain-closure identity
is a named blocker.

The graph digest is over a parsed canonical-v1 projection, never Cargo's raw
path-bearing JSON. It maps canonical roots to `<EXPOSE>/`, `<EXACT>/`,
`<INTEGRATION>/`, and `<CLOSURE>/`; rejects paths outside those roots;
slash-normalizes relative paths; replaces Cargo package IDs in resolve edges
with logical name/version/source-or-logical-path identities; retains registry
source/checksum, Exact path repository/commit/tree, and Expose/integration
dependency-manifest blob; sorts packages, nodes, and edges lexicographically;
and serializes canonical JSON. Machine-local `workspace_root` and
`target_directory` values are omitted.

Registry dependencies come from an external verified vendor closure, not an
ambient Cargo cache. Its canonical v1 manifest contains the Exact and
integration lock hashes, then one lexicographically ordered entry per regular
file with normalized relative path, executable bit, byte size, and SHA-256.
The closure identity is the SHA-256 of canonical JSON for that manifest.
`tools/exact-native-host/input.lock` stores the closure-manifest format
version and expected manifest SHA-256 beside the Exact and integration lock
identities.
Verification also checks Cargo package checksums and that the resolved graph is
an exact subset of the closure; non-regular entries and unmanifested files are
rejected. Creation or refresh of the closure is a separate, explicitly
authorized network-capable acquisition command; the credited command refuses
a missing entry and never fetches.

### Initial integration-input approval

Acceptance of this Plan does **not** accept the as-yet-unresolved first
integration dependency set. The one authorized acquisition transaction may
resolve the template, generate the dedicated lock and canonical graph, and
materialize the closure, but it may not compile, link, or execute the
integration target. It then stops at an exact-byte admission checkpoint.

Before any integration compilation, the repository owner must explicitly
approve an
`llp/acceptance-records/YYYY-MM-DD-llp-0143-integration-inputs.md` record that
binds:

- Git blob and SHA-256 identities for the manifest template, dedicated
  `Cargo.lock`, canonical graph JSON, and `input.lock`;
- the canonical closure-manifest SHA-256, byte size, format version, and
  storage pointer;
- the Exact commit/lock/Taffy identities and every Expose/integration
  dependency-manifest blob; and
- the per-host native-toolchain manifests and their bound canonical
  native-toolchain-closure manifest SHA-256 values, byte sizes, format
  versions, and content-addressed storage pointers described below.

The record includes the owner's exact approval, UTC, and review/verifier
results. Until it exists, the verifier reports
`INTEGRATION_INPUTS_AWAITING_OWNER` and no build or evidence may earn credit.
Mutation of any bound byte invalidates the record. Denial or non-approval
after acquisition is a source/admission Outcome 2 boundary; it is never
silently converted into the initial authority. After this initial checkpoint,
changing the dedicated lock or graph remains a substantive Plan change under
the rule below.

The build runs from the isolated generated workspace with a fresh external
`CARGO_HOME`, external target directory, the verified source-replacement
configuration, `CARGO_NET_OFFLINE=true`, and both `--locked` and `--offline`.
It invokes Rust `1.93.1`.

Each host's approved native-toolchain manifest pins canonical absolute roots,
executable SHA-256 values, and version output for Rust/Cargo, C/C++ compiler,
linker, archiver, ranlib, and any `pkg-config`; the exact deployment target;
native libraries permitted to link; and one canonical-v1 native-toolchain
closure identity. That closure includes every regular file build-reachable
from the Rust toolchain, C/C++ toolchain, compiler resource directories,
SDK/sysroot, CRT objects, headers, module maps, linker scripts, native
libraries, and ancillary executable tools. Its entries use logical
root-relative slash-normalized paths and are lexicographically ordered; each
regular-file entry records POSIX mode, byte size, and SHA-256. Directory
entries record normalized path and mode. A symlink entry records its exact
relative target and is admitted only when it remains inside a declared root
and resolves to a separately manifested entry; all other non-regular entries
are rejected. Canonical JSON binds the format version, host ID, logical-to-
canonical-root map, ordered entries, and deployment target. Its identity is
the SHA-256 of those canonical bytes. Both
`tools/exact-native-host/input.lock` and the per-host manifest bind that
SHA-256, byte size, format version, and content-addressed storage pointer.
The pre-compilation admission transaction may conservatively manifest complete
declared toolchain, compiler-resource, and SDK/sysroot trees; it must not learn
or expand the allowlist by first compiling the integration target. A later
build need for an omitted byte stops at the admission boundary and requires a
new owner-approved input record rather than silently widening the closure.

The credited build runs inside a deny-by-default filesystem/process admission
wrapper, not merely a post-link auditor. Reads, executable mappings, and
process execution are allowed only from: the re-attested Expose and Exact
source identities; the owner-approved integration bytes; the verified Cargo
closure; the approved native-toolchain closure; or files created during this
transaction beneath initially empty generated output/temp roots. A generated
executable is hashed before first execution and linked to its admitted inputs.
Only a fixed, recorded set of byte-free kernel/pseudo-device interactions may
sit outside those roots. Directory enumeration outside them, ambient
configuration reads such as `/etc/ld.so.cache`, and any unmanifested file read
or executable are denied and fail the build. The wrapper emits canonical
`read-set.v1.json` and `exec-set.v1.json` evidence mapping every successful
read/execute to its admitted manifest entry or generated-file provenance; a
host that cannot enforce or completely observe this contract reaches Outcome
2 rather than receiving credit.

The post-link trace must additionally prove that the actual native library set
is an exact subset of the approved native-toolchain closure. Bundled
`libsqlite3-sys`/`cc` resolution must use this authority. An unpinned system
library, tool, header, CRT object, compiler resource, SDK/sysroot byte,
pkg-config result, or source-influencing ambient read is a blocker.

The command starts from a closed generated environment with a minimal pinned
`PATH`, deterministic locale/timezone, and only named temporary/cache/source
roots. It rejects every non-generated value for `RUSTC`, `RUSTDOC`,
`RUSTC_WRAPPER`, `RUSTC_WORKSPACE_WRAPPER`, `RUSTFLAGS`,
`RUSTDOCFLAGS`, `CARGO_ENCODED_RUSTFLAGS`, `CARGO_BUILD_*`,
`CARGO_TARGET_*_LINKER`, `CC*`, `CXX*`, `AR*`, `RANLIB*`, `LD*`,
`CFLAGS*`, `CXXFLAGS*`, `CPPFLAGS*`, `LDFLAGS*`, `PKG_CONFIG*`,
`SDKROOT`, `DEVELOPER_DIR`, `MACOSX_DEPLOYMENT_TARGET`,
`IPHONEOS_DEPLOYMENT_TARGET`, `CPATH`, `LIBRARY_PATH`, `DYLD_*`,
`BINDGEN_EXTRA_CLANG_ARGS`, `CMAKE_*`, and `MAKEFLAGS`, plus target-dir,
registry, source-replacement, or Cargo configuration outside the generated
allowlist. The generated values, complete environment, tool and native-library
hashes, configs, metadata graph, link arguments, and build artifacts are
evidence.

Changing the Exact commit or `Cargo.lock`, and—after the initial implementation
establishes it—changing the dedicated integration lock, protocol
interpretation, runtime profile, or any other substantive Plan text requires a
new reviewed Draft blob and fresh owner acceptance. The mechanical `Draft` to
`Accepted` metadata transition is the only allowed change to the Plan file; a
separate acceptance record binds the owner-approved pre-acceptance blob.

## Reuse boundary

### Exact owns

The vertical reuses Exact's production authorities rather than cloning them:

- `exact-native-ui::CounterSession` and its admitted package/root manifest;
- retained application state and reconciliation;
- canonical protocol parsing/execution through
  `exact_kernel::protocol::OpParser` and
  `exact_kernel::protocol::parser::execute_ops`;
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
or copy a private wire decoder. It must use the pinned public Exact streaming
boundary plus the pinned Exact parser/executor/layout authority. §Static
admission result records the satisfied pre-acceptance prerequisite.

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

For this vertical, every declared protocol operation must decode and
materialize as one admitted `ParsedOp`: after each complete frame,
`header.op_count as usize == OpParser::ops_decoded() == parsed_ops.len()`.
The public `HostInterpositionFrame` declared count, decoded count, and
operation slice are an equivalent supported proof. Any discrepancy—including
an over-declared or under-declared header count, unknown property ID, or
another successfully decoded but skipped op—is fatal before kernel execution.
If the pinned real counter cannot meet this zero-skipped-op invariant through
the public API, the run records the supported decoded-host API as Outcome 2;
Expose must not reach into Exact's private dispatcher to explain or admit the
skipped operation.

Every admitted render-visible counter property is either represented by a
specified Expose primitive or rejected; validation followed by silent
presentation loss is forbidden. The pin currently requires background and
foreground colors, padding/gap-derived Exact geometry, a one-pixel button
border and its color, radius `8`, and the counter's font size/weight. The
implementation may add only the minimal framework-neutral deterministic
scene/headless/window primitives needed to preserve those pixels. If it cannot
represent one within the timebox, it records the presentation boundary as the
reproducible blocker rather than treating the property as a no-op.

## Fail-closed transaction

The implementation performs these steps independently for the pointer session
and the semantic session within one credited command. Each has a fresh worker,
session, generation, handler, acceptance tokens, accepted kernel, and replay
state. It performs these steps in order:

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
   semantics checks all pass. Because Exact `Kernel` is not cloneable and its
   transaction guarantee is per protocol frame rather than per multi-frame
   projection, retain a bounded history beginning at the admitted
   FullSnapshot and replay accepted history plus the candidate frames into a
   fresh private kernel. Never mutate the accepted kernel with candidate
   frames. The v1 bound is 64 frames and 8 MiB of cumulative raw protocol
   payload per session, candidate included, and is pinned in the input lock.
   Overflow is fatal before publication: never evict or truncate replay
   history; poison the session, preserve or remove the prior visible
   generation according to the failure rule below, kill/reap the worker, and
   deny credit. Evidence records the bound and observed use.
5. Atomically publish the `Count: 0` scene and semantics generation; acknowledge
   the projection to Exact only after Expose has accepted it.
   `accept_projection()` emits no transport frame: it authorizes Exact's
   private acceptance watermark, and only the next real outbound action or
   shutdown command may carry the cumulative transport acknowledgement.
6. Route exactly one Expose-issued input/action identity to the Exact-issued
   press handler. Bind the dispatch to app, root, surface, generation, input
   sequence, handler, and deadline.
7. Stage any causally newer protocol/semantics frames that arrive before the
   terminal authenticated interactive observation, but require a valid Exact
   action receipt before publishing or crediting `Count: 1`. Output alone is
   not proof that the action crossed the producer boundary.
8. Atomically publish the matching scene and semantics update, accept its
   projection token under the same no-immediate-frame rule, and record frame
   hashes, semantic dumps, receipts, identities, versions, timings, and
   artifact provenance.
9. Request orderly shutdown, observe bounded worker exit, remove all
   owner-scoped scene/input/semantic/handler state, and prove no stale event can
   mutate the removed surface.

Any failure before publication leaves the prior credited generation unchanged.
Any failure after a generation has become visible poisons the session, stops
further input and frame acceptance, removes the affected owner surface and
semantics together, captures the diagnostic, and tears down the worker. A
partial scene or semantics commit is never retained.

## Required fixtures

Two window-evidence terms are fixed:

- **`WindowBackendParity`** is the display-independent automated fixture. It
  runs the admitted real-producer scene and both Expose routes—pointer and
  semantic `Activate`—through `WindowBackend`, compares its raw RGBA8 frame
  bytes and hashes to `HeadlessBackend`, proves the initial and updated frames
  differ, and compiles/links `HostWindow`. It runs inside the credited
  clean-checkout command and does not claim an OS window was displayed.
- **`UbuntuNativeWindowProof`** is the attended additive proof in the already
  qualified Ubuntu 24.04 x86_64 Xfce/X11/TigerVNC environment. It creates and
  presents the real-producer `Count: 0` frame through `HostWindow`/minifb,
  accepts a native pointer activation, visibly presents the receipted
  `Count: 1` frame with synchronized semantic dumps, then closes and proves
  complete teardown. The separate automated semantic-route session remains
  required, but this proof does not claim desktop or mobile accessibility
  injection. Its record names the operator, UTC/session identity,
  `HostWindow` PID and executable hash, ordered native-pointer trace,
  screen-side capture hashes, exit status, and teardown readback.

### Positive fixtures

Host tests must cover:

1. initial real-producer mount to synchronized `Count: 0` pixels and semantics;
2. pointer activation to receipted `Count: 1`;
3. semantic `Activate` to the same receipted state transition from a fresh
   session;
4. deterministic initial and updated headless golden hashes;
5. `WindowBackendParity` plus `UbuntuNativeWindowProof`; and
6. complete normal teardown with no retained owner, node, handler, focus, or
   surface state.

### Negative fixtures

Executable host tests must reject at least:

- wrong Exact commit, dirty source, wrong artifact hash, wrong Taffy patch
  authority, wrong integration lock or resolved graph, missing/extra/corrupt
  closure entry, ambient Rust wrapper/Cargo-config injection, `PATH` tool
  substitution, C compiler/linker/archiver substitution, `CC`/target-qualified
  compiler/`AR`/`CFLAGS`/linker-variable injection, pkg-config/system-library
  substitution, wrong SDK/sysroot/deployment target, mutated Exact deployment
  target, host/deployment-target conflation, package/deployment admission
  failure, and every relevant compatibility-version mismatch;
- malformed, truncated, oversized, trailing, unknown, duplicate, stale,
  out-of-order, sequence-gap, or post-teardown frames, including explicit
  over-declared and under-declared operation-count headers and wrong
  orderly-Close schema/payload cases;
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
cases. Protocol, receipt, atomicity, poisoning, and teardown negatives are
implementation priority 1; source, supply-chain, and ambient-injection
negatives are priority 2; optional fuzzing is last. The ordering makes a
ceiling stop deterministic but does not make any named case optional for
Outcome 1. The fixed ceiling-accounting order is positive fixtures 1–6,
negative bullets top-to-bottom with named cases left-to-right, then the
Verification and artifacts bullets; optional fuzzing is outside the mandatory
order.

Each `RecordedNonCredit` fixture has a checked-in manifest or sidecar containing
the capture command and tool version, Exact commit and compatibility-tuple
hash, app/root/scenario/generation, capture UTC, raw-byte SHA-256, and a pointer
to successful real-producer/teardown evidence. The verifier rehashes it and
rejects missing or mismatched provenance. Each perturbed negative records its
parent fixture hash and deterministic mutation recipe. Neither provenance nor
replay promotes a recorded fixture to host credit.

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
- Expose headless golden and semantic evidence before and after the action;
- `WindowBackendParity`;
- one reproducible host command from a clean Expose checkout; and
- the separately authorized `UbuntuNativeWindowProof`. Its attended observation
  is required additive presentation evidence, not a substitute for the
  automated real-producer proof.

The initial and updated raw RGBA8 goldens are host-independent for the pinned
Exact commit, Expose commit, counter scenario, viewport, toolchain, font asset,
and rasterizer identity. One checked-in pair must match repeated runs and both
`HeadlessBackend` and `WindowBackend` on macOS and the admitted Ubuntu host.
Actual OS and target triples are still recorded. Any divergence is a blocker;
native-window screenshots are separately content-hashed per-run observation
artifacts and are not golden inputs.

No evidence produced by this Plan is phone, compositor, mobile accessibility,
IME, production-shell, energy, or release evidence.

## Work plan and ceiling

The total implementation and debugging budget, after this amended Plan is
accepted, is at most **five person-days**. One person-day is eight
person-hours, for a hard stop at 40 person-hours. All post-acceptance
Plan-directed implementation, build, test, debugging, and review effort
counts. Effort is the sum of active human and agent wall-clock work on this
gate; two workers active for one hour consume two person-hours even when
concurrent. §Authority and work-in-progress disposition defines the clock start
as the first authorized acquisition, handoff, or other Plan-directed action
after acceptance and after both execution authorizations are recorded.

Maintain an append-only ledger with UTC start/end, worker, activity, hours,
cumulative hours, remaining hours, and evidence pointer. Review/preflight
performed to decide whether these Draft bytes are acceptable is recorded
separately and does not silently consume or authorize the future
implementation budget.

The completed upstream Exact API prerequisite predates owner acceptance of
this Plan and is not charged to the 40-hour execution ceiling. The Exact
commit and its tests are input provenance, not evidence that Expose
implementation began before acceptance.

1. **Day 1:** lock/provenance verifier, authorized closure/native-toolchain
   acquisition, exact-byte integration-input approval checkpoint, and
   canonical Exact host-boundary confirmation including the named upstream
   conformance tests. No integration compilation precedes owner approval.
2. **Day 2:** external producer lifecycle plus the minimal strict scene and
   semantics staging adapter.
3. **Day 3:** Expose input/action dispatch, receipt binding, atomic update, and
   deterministic goldens.
4. **Day 4:** named negative corpus, poisoning, teardown, and resource bounds.
5. **Day 5:** clean-checkout command, `WindowBackendParity`, attended
   `UbuntuNativeWindowProof`, evidence packet, documentation, and outcome
   record.

Stop when the ceiling is reached. Do not consume the timebox by broadening the
node/style surface, replacing Expose's renderer, implementing a new transport,
or repairing unrelated Exact functionality.

## Outcomes

Exactly one terminal outcome is recorded:

0. **Not authorized / not started:** Charlie denies either operational grant,
   elects not to start, or both grants are not durably recorded by
   `2026-07-29T23:59:59Z`. Record the missing or denied grants, decision/deadline
   UTC, named Ubuntu host if any, zero charged person-hours, and confirmation
   that no Plan-directed acquisition, handoff, implementation, build, or run
   began. This releases the WIP slot. Reopening requires new explicit owner
   direction and a newly reviewed/accepted Plan; a late grant does not silently
   restart this one.
1. **Round trip:** `PinnedRealProducerHostCredit` passes the complete
   `Count: 0` → receipted activation → `Count: 1` transaction in two fresh
   sessions—one pointer route and one semantic route—with separate receipts,
   deterministic headless goldens, `WindowBackendParity`, the full named
   negative suite, teardown from one reproducible clean-checkout command, and
   `UbuntuNativeWindowProof`.
2. **Reproducible blocker or ceiling stop:** the repository contains a
   host-runnable test or verifier that stops at one earliest named failing
   boundary, with exact observed and expected values. Valid failing boundaries
   are source/admission, build/link, supported decoded-host API,
   external-worker start/auth/readiness, initial protocol, atomic
   scene/semantics projection, Expose routing, Exact event dispatch/receipt,
   update protocol, pixels, native-window proof, or teardown. If the
   40-person-hour ceiling is reached without a failing technical boundary but
   Outcome 1 is incomplete, record the last fully satisfied named requirement
   and the earliest unmet mandatory requirement in the fixed fixture order,
   its state (`not-started`, `partial`, or `implemented-not-verified`), exact
   expected completion criterion, and observed state/artifacts. This includes
   a passing round trip with an incomplete required negative/evidence corpus.
   Either branch records the pinned inputs, person-hours consumed, remaining
   uncertainty, owner Charlie Cheever, and one bounded next experiment.

Outcome 2 is a completed Plan outcome, not permission to manufacture a local
protocol or credit recorded fixtures. Any of Outcomes 0–2 ends this WIP slot
and requires an owner decision before reopening or starting a larger
renderer-host tranche.

## Verification and artifacts

The implementation adds one documented host-safe command that:

- performs no network or device operation;
- verifies the Expose and Exact identities before building, forces
  `CARGO_TARGET_DIR` and caches outside the Exact source tree, uses
  `cargo --locked --offline` or an equivalent frozen/no-network invocation,
  and verifies the owner-approved integration-input record, dedicated lock,
  resolved dependency graph, native-toolchain manifests, closed generated
  environment, Cargo configuration, canonical offline dependency closure,
  canonical native-toolchain closures, and complete admitted read/execute
  sets;
- re-attests the Exact commit and complete clean-tree identity after building
  and before assigning evidence credit;
- runs formatting and the affected Rust workspace tests;
- runs all positive and named negative fixtures;
- records the evidence class and refuses `PASS` unless the real external
  producer participated; and
- emits a compact manifest containing source/artifact hashes, compatibility
  tuple, unchanged Exact deployment target, actual host OS and Rust target
  triple, scenario/version identities, frame hashes, semantic dumps, action
  receipt, child PID and executable hash, non-secret authenticated
  supervisor/transport handshake identity, wait/exit/EOF/kill/reap result,
  teardown result, `WindowBackendParity` result,
  `UbuntuNativeWindowProof` result, and timings.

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
  treating a dirty local checkout as evidence. This revision is the required
  pre-acceptance amendment and repin after the Exact API prerequisite.

## Completion and follow-on

This Plan completes only with one of the three recorded outcomes. Outcomes 1
and 2 require the person-hour ledger; Outcome 0 requires the zero-action,
zero-hour pre-start record. A successful host counter is evidence that the
narrow producer/host transaction is real; it does not accept or mature Draft
LLP 0144's system-UI architecture. The next tranche, if any, needs separate
owner authorization and uses the observed boundary to plan text measurement,
focus/accessibility, Introspection Service commits, lifecycle, motion,
production graphics, and phone evidence without assuming this laboratory
renderer is already the product host.
