# Review of LLP 0147 — Codex (OpenAI) family

Review artifact per LLP 0001. The review prose below is preserved verbatim;
inconsequential Markdown hard-break whitespace is normalized to repository
conventions.

## Initial Draft review — 2026-07-25

- **Family:** Codex (OpenAI)
- **Provider/runtime:** Fresh OpenAI Codex collaboration subagent; model identifier and reasoning setting were not exposed to the orchestrator
- **Date:** 2026-07-25
- **Revision under review:** Working-tree Git blob `9cff9f8853ded8bf8a95bac64b3e166e1acbfa22`, SHA-256 `e5f850fe3c138d1c9c85b87c6ce4edac0329cb7c176c730097e87dcd76061187`
- **Topology:** Single-target independent family review
- **Method:** Read-only binding review against the Plan, accepted V5 records, governing repository context, and current builder state; required readiness verdict
- **Prior-artifact exposure:** No LLP 0147 review artifacts existed
- **Redaction:** None; local repository and read-only builder context
- **Verdict:** **REVISE AND STAY DRAFT**

### Verbatim review

Codex-family review complete (read-only; no artifact written by me). Overall:
REVISE AND STAY DRAFT. The non-credit boundary is unusually strong and the V5
hashes I checked match the accepted record, but the current blob cannot
honestly or feasibly reach its attended outcome on expo-build-1000. This is one
Codex-family review only, not multi-family completion.

BLOCKING 1 — the named presentation premise is false (§Summary, §Authority and
relationship to LLP 0143, §Attended Ubuntu pixel observation, §Non-goals; lines
22–30, 60–78, 282–287, 375). The qualified Xfce/TigerVNC host in the retained
20260725 packet was expo-build-450b, not expo-build-1000. Fresh preflight says
1000 lacks Xtigervnc, Xfce, and required X11 runtime/tools. As written, package
installation is forbidden, so acceptance would deterministically terminate at
a known prerequisite rather than “proceed through” pixels. Prefer SAME-HOST
correction, not split-host: it preserves the user-selected 1000, keeps
producer/action/window causality on one host, and avoids presenting a V5-built
binary on an unpinned second runtime. Add a separately named non-V5 presenter
package closure from 450b’s retained 159-deb/89,450,494-byte cache, canonical
manifest SHA-256
`0d9bf713a8fae89ef61cec9952c1ba56973b0221944be655941ae04e82e45065`.
Require a checked-in canonical package manifest and verifier before
acceptance; authorize only hash-attested transfer and offline install on 1000,
with no apt/network acquisition. Suggested text:

“`expo-build-1000` is the V5 build/headless/attended host but is not yet an
X11-qualified installation. A prior qualification exists only for
`expo-build-450b`. Before window mutation, verify the separately recorded
`DeveloperPresenterClosure` (159 `.deb` files, 89,450,494 bytes, canonical
manifest SHA-256 `0d9bf…5065`), transfer it from `expo-build-450b`, and install
it offline on `expo-build-1000` under the standing provisioning grant. These
bytes are not V5 inputs, are not admitted read/execute bytes, and can never
support LLP 0143 credit. Build/headless proof occurs before presenter
installation against an exact V5 root; after installation, verify every V5
entry unchanged and attest the exact union of V5 entries plus the presenter
closure. Never report the post-install root as an exact V5-only closure.”

Also record dpkg pre/post state, maintainer-script exits, changed paths,
tool/library hashes, and whether packages intentionally remain. If that cache
is incomplete, stop before install. Split-host (build on 1000, window on 450b)
should be only an explicitly owner-accepted alternative, not a silent fallback;
it needs separate build_host/presentation_host fields and
`presentation_host_v5_admitted=false`.

BLOCKING 2 — no available offline mechanism matches the current abstract
requirement (§Developer execution boundary / §Offline means offline; lines
136–180). bwrap is absent and `unshare -Urn` is denied by AppArmor. Root SSH
and systemd 255 offer a plausible same-host solution, but “likely” is not an
evidence gate. Name and test the mechanism before Cargo. Suggested text:

“Run Cargo, tests, the integration process, and its worker as descendants of a
root-created systemd transient unit with `PrivateNetwork=yes`,
`RestrictAddressFamilies=AF_UNIX`, `NoNewPrivileges=yes`, an explicit
unprivileged `User=`, and no inherited non-stdio/network file descriptors.
Before Cargo, read back the unit properties and a distinct network-namespace
identity; within that exact unit require AF_UNIX socket/socketpair success and
AF_INET/AF_INET6/AF_NETLINK socket creation failure. The X11 client uses
`DISPLAY=:N` over AF_UNIX. Xtigervnc and SSH/VNC transport remain outside this
unit. Any failed property/readback/probe is
`OFFLINE_BOUNDARY_UNAVAILABLE`; no bwrap/unshare/unconfined fallback.”

Record systemd/sudo/runtime identities as ambient developer-control bytes and
keep `complete_read_set_observed=false` /
`complete_exec_set_observed=false`. This is a network-only developer control,
explicitly not the missing LLP 0143 admission launcher.

BLOCKING 3 — mandatory session count contradicts the gates (§Admitted pixel
transaction vs §Required verification and §Attended observation; lines
207–211 versus 242–256 and 293–300). “Exactly one real session and one pointer
activation” cannot coexist with a completed real headless pointer round trip
before a later attended native-pointer run. Make two fresh sessions explicit.
Suggested text:

“Two fresh real sessions are mandatory. Session A is
`DeveloperExactRoundTrip`: one Expose-issued programmatic pointer release,
authenticated Interactive receipt, Count:1, parity, and teardown. Session B is
`DeveloperUbuntuPixelObservation`: one native X11 pointer release in the
attended window, its own receipt/update, and teardown. No nonce, handler,
generation, replay history, token, owner, or surface crosses sessions. Only
Session B supports the attended observation claim.”

If the author truly wants one session, the automated transaction must be
folded into the attended invocation before presentation and the ‘before
attended session’ language removed; two fresh sessions is simpler and safer.

BLOCKING 4 — lifecycle authority is underspecified (§Draft notice, §Developer
execution boundary; lines 11–18, 125–127). “Independent review” can mean one
family, while the runner requires an undefined “accepted
Plan/acceptance-record blob.” For this high-consequence remote/evidence plan,
require final-byte two-family review and a Plan-specific acceptance record.
Suggested text:

“Implementation begins only after reviews of the same substantive Draft bytes
from at least two independent model families are recorded under
`llp/reviews/`, all blocking findings are resolved or explicitly
dispositioned, and Charlie accepts the exact reviewed pre-acceptance Git blob.
Record that authority in
`llp/acceptance-records/2026-07-26-llp-0147-acceptance.md`, binding the
pre-acceptance blob/SHA-256, review-artifact blobs, exact owner quote, UTC,
selected host(s), transfer method, presenter-closure authority, and execution
ceiling. Only the mechanical status edit follows.”

Any substantive revision after this review needs fresh Codex review of the
revised bytes as well as the other family; my current review cannot cover
future bytes.

BLOCKING 5 — the core receipt/publication claim lacks the ordering that makes
it true (§Admitted pixel transaction, §Required verification; lines 185–216,
266–278). At this pin Exact exposes an authenticated `Interactive`
`ExternalRootProjection`; there is not a standalone Exact action-receipt
object. The adapter derives its local `ActionReceipt` from the acknowledged
host sequence plus projection sequencing. Define that precisely and preserve
the fail-closed order already required by LLP 0143 / implemented in the
adapter. Add:

“Here `action receipt` means the authenticated Interactive projection for
which `acknowledged_host_sequence >= dispatch.host_sequence`, joined to its
preceding authenticated protocol frames and a terminal/observation sequence
newer than the accepted projection. It is not a Snapback receipt and is never
manufactured from visible output.”

Then require: parse every declared op with
`header.op_count == ops_decoded == parsed_ops.len`; replay the accepted bounded
history plus candidate frames into a fresh Exact kernel (64 frames/8 MiB);
derive Exact layout; stage scene+semantics privately; atomically publish; only
then call Exact `accept_projection()`. For update, stage protocol output
without publication until the Interactive receipt and causally newer Count:1
projection both validate; publish atomically; only then accept Exact’s token.
Any failure after visibility calls the adapter’s visible-failure path, removes
scene+semantics/handler state together, poisons the session, and tears down.
Add negative fixtures for over/under-declared op count, accept-before-publish,
accept-after-publication-failure, replay overflow, and
output-before-receipt. This is necessary even for DeveloperPixelProof:
otherwise “real Exact kernel/layout + receipted pixels” can be true only by
convention.

Feasibility note to add here: use the integration executable itself as
`worker_program`; its `--worker` arm must immediately call public
`exact_native_worker::run_worker_from_inherited_descriptors()`. Record the
same executable hash with distinct presenter/worker PIDs. That avoids trying
to build an Exact package binary not declared as a root bin in the approved
integration template.

BLOCKING 6 — define a distinct non-credit receipt schema and narrow the
overbroad naming rule (§Developer execution boundary, §Evidence packet; lines
148–163, 314–333). Require `format=exact-developer-pixel-proof-v1`; reject the
LLP 0143 credit receipt format; include build host, presentation host, both
session IDs/results, fixed false fields, and claim scope. Current “no
filename/summary may use credited admission” would also reject legitimate
references to immutable LLP 0143 artifacts whose existing paths contain that
phrase. Replace with:

“No newly generated success label, status, or artifact name may assert
`PinnedRealProducerHostCredit`, `credited admission`, or
`UbuntuNativeWindowProof`. Immutable historical artifacts retain their names;
every enclosing reference records `llp_0143_credited_admission=false` and
`historical_input_only=true`.”

NON-BLOCKING / SHOULD FIX:

- §Runner teardown: launch integration and UI services in unique tracked
  process groups/transient units; bind PID + `/proc` start time + exe hash;
  bounded graceful close then targeted TERM/KILL fallback; never broad
  `pkill`. Evidence-write failure must still enter `finally` teardown.
  Preflight an exclusive writable evidence root before process mutation.
- §Attended observation: add run nonce/checkpoint IDs to operator
  prompts/transcription and bind before/after window-only captures to X11
  window ID, state/projection hash, and monotonic time. Hash/record the capture
  tool. A post-hoc free-form transcription alone is weak.
- §Timebox: define active agent/human accounting and a fixed implementation
  order. Suggested priority: authority/host/offline preflight → self-host
  worker + real initial projection → receipt-gated update/teardown → automated
  parity → essential negatives → attended run → evidence/docs. Otherwise
  “earliest unmet” at ceiling is ambiguous.
- §Evidence inventory: say SHA256SUMS excludes itself and is finalized only
  after an exclusive run-complete marker; never call a live mutable directory
  immutable.
- §Documentation: reconcile the stale maturity-status paragraphs in LLP 0141
  and Draft LLP 0144 as status-only updates after outcome, without changing
  their decisions/statuses.
- §Fixed inputs: explicitly say only the Ubuntu physical native closure is
  rehashed; the immutable input lock’s macOS references are checked
  declaratively but macOS CAS is not a run prerequisite.

STRENGTHS:

- V5 commit/tree/lock/graph/input/Cargo/native identities and sizes in §Fixed
  inputs match the accepted record and checked-in bytes.
- The historical `AWAITING_OWNER_APPROVAL` spelling is handled honestly rather
  than rewritten.
- The non-credit fields, no-retroactive-upgrade rule, fresh future credited run
  requirement, macOS/deployment-target disclaimers, no-phone scope, Exact-free
  ordinary workspace, real-producer requirement, observer-aware evidence
  values, and source/manifest invalidation boundary are all sound.
- The Plan correctly leaves LLP 0143 terminal Outcome 2 and LLP 0144 Draft
  maturity untouched.

Recommended next step: revise the Draft for same-host offline GUI provisioning
+ a proven systemd network boundary, resolve the two-session and
receipt-ordering contradictions, then send the revised exact blob through a
fresh Codex-family re-review and an authorized Fable-family review. Do not
accept the current blob.

## r1 binding review — 2026-07-25

- **Family:** Codex (OpenAI)
- **Provider/runtime:** Fresh OpenAI Codex collaboration subagent; model identifier and reasoning setting were not exposed to the orchestrator
- **Date:** 2026-07-25
- **Revision under review:** Working-tree Git blob `0d1542ebc721d5672e98095a50ccc8f73973581e`, SHA-256 `63aaec4cef0489a181ea374ba8bee4b800c8bb8f52957390f13444c3c22c7bb9`
- **Topology:** Single-target independent family review
- **Method:** Read-only binding review against the Plan, governing LLPs, current documentation, pinned Exact source, and the fixed presenter manifest; required READY / NOT READY verdict
- **Prior-artifact exposure:** No LLP 0147 review artifacts were opened or listed; no communication with other review agents
- **Redaction:** None; local repository context
- **Verdict:** **READY**

### Verbatim review

# Independent Codex/OpenAI-family binding review — LLP 0147 r1

**Binding verdict: READY**

This verdict means the reviewed bytes are ready for the owner’s acceptance
decision after the required review artifacts are recorded. It is not
acceptance, implementation authority, or evidence that the experiment
succeeded.

## Reviewed identity

- Document: `llp/0147-ubuntu-first-exact-pixel-tranche.plan.md`
- Git blob: `0d1542ebc721d5672e98095a50ccc8f73973581e`
- SHA-256: `63aaec4cef0489a181ea374ba8bee4b800c8bb8f52957390f13444c3c22c7bb9`

Both identities were independently recomputed before and after review and
match the supplied values.

## Overall assessment

The plan is appropriately narrow, executable, and unusually honest about what
V5 reuse can and cannot prove. It preserves LLP 0143’s terminal Outcome 2,
does not manufacture the missing admission capability, and defines a separate
`DeveloperPixelProof` whose receipt fields mechanically deny retroactive or
implied LLP 0143 credit.

The pinned Exact source is clean at commit
`fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f`, tree
`f900cd86e9e8c70bef8492fb87b2315133ec6b77`. Inspection confirms that its
public APIs support the proposed transaction:

- `ExternalRootSession` creates a fresh session nonce and owns the worker
  lifecycle.
- Projection acceptance tokens and handler identities are session- and
  generation-bound.
- `dispatch_action()` returns the host sequence used by the receipt test.
- `receive_projection()` requires the authenticated Interactive observation
  acknowledging that sequence.
- `accept_projection()` advances accepted state without emitting an immediate
  transport frame.
- Explicit shutdown and fail-safe cleanup retain worker kill/reap ownership.
- `run_worker_from_inherited_descriptors()` supports the proposed same-binary
  `--worker` arm.
- Public `exact-kernel` parsing, decoded-operation accounting, execution, and
  absolute-layout access support the proposed Expose adapter.

The plan’s initial and update publication order is consistent with those APIs
and prevents output-before-receipt from becoming visible or creditable.

## Blockers

None.

I found no unresolved lifecycle, authority, source-identity, API-feasibility,
transaction-causality, evidence-class, presenter-host, teardown, or timebox
contradiction that requires revising these substantive Plan bytes before owner
consideration.

## Material implementation concerns and precise resolutions

These do not block review readiness, but they must remain fail-closed during
implementation.

1. **Bind the SSH identity explicitly in the acceptance/run evidence.**

   The Plan requires a pinned SSH identity but does not enumerate its digest in
   the Fixed Inputs table. The acceptance record and runner should bind the
   tracked `known_hosts.expo-build-1000` bytes, currently SHA-256
   `68f79bb13c75b7321224d02c757c453f472b7305731fdfc870da5ea30eccdcdd`,
   and require the exact installed-host ED25519 key before transfer or
   mutation. A mismatch must close at the host-admission boundary.

2. **Make presenter provisioning observably no-download.**

   The fixed `.deb` manifest is internally consistent: SHA-256
   `5597d52f921e912e89caa43b53591606bacce1a6a790113ad6e7ffc5c1eb6360`,
   17,883 bytes, 159 unique entries, and 89,450,494 payload bytes. The
   implementation should run the local-package transaction with repository
   transports disabled and preferably inside a separate network-denied root
   transient unit, retaining the exact package-manager plan, commands,
   maintainer-script results, and network-denial readback. Any attempted
   repository contact, missing dependency, or package outside the manifest
   must stop before Session B.

3. **Treat failed provisioning as persistent host state, not teardown
   success.**

   The Plan correctly says installed packages may remain. If installation or a
   maintainer script fails, the receipt should also retain `dpkg --audit`,
   exact post-state, changed paths, and an explicit dirty-host/recovery
   disposition. Process teardown must not imply package-state rollback.

4. **Exercise presenter-specific negative fixtures.**

   In addition to the listed minimum corpus, implementation should cover
   malformed manifest headers/counts, missing/extra/duplicate `.deb` files,
   package-plan expansion, maintainer-script failure, repository-access
   attempts, mutation of a pre-existing V5 entry, and post-install union
   drift. These follow directly from the normative stop conditions in §Fixed
   inputs.

5. **Honor the ceiling without pruning mandatory truth conditions.**

   Sixteen person-hours is aggressive for implementation, provisioning, two
   real sessions, negatives, and evidence finalization. The explicit blocker
   and ceiling-stop outcomes make that acceptable. At the ceiling, record
   Outcome 2 or 3 using the fixed order; do not convert an incomplete fixture
   or teardown corpus into Outcome 1.

## Strengths

- The Draft/Review/Accepted authority chain is explicit and exact-byte bound.
  Prior directional authorization is correctly distinguished from acceptance
  of these bytes.
- V5 reuse is honest: approved source, lock, graph, Cargo closure, and Ubuntu
  toolchain bytes are reused, while complete read/execute observation remains
  explicitly false.
- The historical `AWAITING_OWNER_APPROVAL` spelling is preserved rather than
  rewriting an immutable approved input.
- The systemd boundary combines `PrivateNetwork`, address-family restriction,
  namespace/property readback, and actual positive/negative socket probes.
- Session A and Session B are genuinely fresh; no handler, token, generation,
  replay state, owner, surface, or process can cross between them.
- Receipt validation precedes update publication, and failed visible
  transactions remove scene, semantics, handlers, and replay state together.
- The evidence-class barrier is mechanically prominent and forbids
  `PinnedRealProducerHostCredit`, credited-admission, and
  `UbuntuNativeWindowProof` substitution.
- The same-host sequence is coherent: V5-only build/headless proof first on
  `expo-build-1000`, fixed presenter provisioning second, attended pixels
  third, with union state honestly recorded.
- Screenshot scope, process identity, exclusive evidence-root handling,
  targeted teardown, and no-broad-`pkill` rules are strong.
- Outcome 1 cannot later be upgraded by reinterpretation; credited evidence
  requires a fresh run under fresh authority and a real admission mechanism.

## Limitations of this review

This was a read-only design and source-feasibility review. I did not compile,
execute the runner, contact or mutate any remote host, inspect the retained
`.deb` payloads on `expo-build-450b`, or perform the attended observation.
Those facts remain implementation evidence, not review assumptions.

I did not open or list any `llp/reviews/0147*` artifact and did not communicate
with other review agents.

## Recommended next step

Record this review with its provenance, obtain the required independent
second-family review of the same blob, disposition any findings without
changing substantive bytes unnoticed, and then present the exact blob plus
both review-artifact identities to Charlie Cheever for the owner acceptance
decision.

**No files were edited. No remote host was mutated.**

## r3 binding re-review — 2026-07-25

- **Family:** Codex (OpenAI)
- **Provider/runtime:** The same fresh OpenAI Codex collaboration subagent that reviewed r1; model identifier and reasoning setting were not exposed to the orchestrator
- **Date:** 2026-07-25
- **Revision under review:** Working-tree Git blob `c508b82a924dc423f1b1d5229ada6c5b55ef864c`, SHA-256 `aaa6485eb2f6209f9a064c5030a964dd3b29670cb4d3a1aa22197bb8f60397ee`
- **Topology:** Full single-target same-family re-review
- **Method:** Complete read-only re-review after the presenter-package identity and exact offline-plan amendment; required READY / NOT READY verdict
- **Prior-artifact exposure:** Prior exposure to the r1 Plan through its own review; no LLP 0147 review artifact opened or listed and no communication with another reviewer
- **Redaction:** None; local repository context
- **Verdict:** **READY**

### Verbatim review

# Codex/OpenAI-family binding re-review — LLP 0147 r3

**Binding verdict: READY**

This is readiness for the owner’s acceptance decision, not acceptance or
implementation authority.

## Bound identity

- Git blob: `c508b82a924dc423f1b1d5229ada6c5b55ef864c`
- SHA-256: `aaa6485eb2f6209f9a064c5030a964dd3b29670cb4d3a1aa22197bb8f60397ee`

Both hashes were recomputed and matched after the complete reread.

I previously reviewed r1 and returned READY. This is a full re-review of r3,
not an additional independent reviewer or model-family input.

## Assessment

The Plan remains lifecycle-correct, bounded, technically feasible, and honest
about evidence. LLP 0143 stays closed at Outcome 2; V5 reuse does not inherit
the missing read/execute admission capability; and `DeveloperPixelProof` is
mechanically prevented from becoming `PinnedRealProducerHostCredit`.

The pinned Exact public APIs support the proposed two-session transaction,
acknowledgement-bound receipt, private staging, acceptance ordering,
same-binary worker, Exact-kernel layout, and bounded teardown.

The revised presenter transaction resolves the material r1 implementation
concern:

- only absolute paths to the 159 hash-manifested `.deb` files are used;
- every package source is disabled;
- simulation and installation require
  `--no-install-recommends --no-download`;
- the simulation must produce exactly the manifest-derived 159-package
  name/version/architecture set, with no extra package, upgrade, downgrade,
  removal, held change, or unresolved dependency;
- the real installation runs in a root-created network-disabled unit;
- package identity comes from hash-verified `dpkg-deb` control fields,
  including Debian epochs, never filenames;
- duplicate control identities fail;
- the evidence correctly states that local `.deb` installation supplies
  neither archive-signature assurance nor LLP 0143 admission credit.

## Blockers

None.

## Nonblocking execution conditions

- The acceptance/run evidence should bind the existing pinned SSH host-key file
  by byte identity, not only the hostname.
- Any presenter simulation expansion, package/control mismatch,
  repository-access attempt, maintainer-script failure, V5-path mutation, or
  post-install union drift must terminate before Session B, as specified.
- A failed package transaction must retain `dpkg` audit/post-state and an
  explicit persistent-host disposition; process teardown must not imply
  package rollback.
- The 16-hour ceiling remains aggressive, but Outcomes 2 and 3 are adequate
  provided mandatory receipt, causality, teardown, and evidence checks are not
  pruned to manufacture Outcome 1.

## Strengths

- Exact-byte lifecycle and owner authority are explicit.
- Two fresh real sessions prevent identity or replay inheritance.
- Receipt validation precedes update publication.
- Non-credit fields and prohibited labels are mechanically clear.
- Offline build/execution uses a verified systemd boundary with actual
  address-family probes.
- The presenter environment is honestly described as newly provisioned on
  `expo-build-1000`, not inherited qualification from `expo-build-450b`.
- Evidence-root exclusivity, PID/start-time binding, targeted teardown, and no
  broad `pkill` are strong.
- A later credited result requires a fresh run and cannot reinterpret this
  outcome.

## Limitations

This was read-only. I did not compile, execute, contact or mutate either host,
validate current availability of the retained `.deb` payloads, or perform the
attended observation. Those remain execution evidence.

I did not open or list any `llp/reviews/0147*` artifact or communicate with
another reviewer.

**Recommended next step:** record this re-review with provenance, obtain the
independent second-family verdict on the same r3 blob, then present the exact
bytes and review identities to Charlie Cheever for acceptance.

**No files were edited. No remote host was mutated.**

## r4 binding re-review — 2026-07-25

- **Family:** Codex (OpenAI)
- **Provider/runtime:** The same fresh OpenAI Codex collaboration subagent that reviewed r1/r3; model identifier and reasoning setting were not exposed to the orchestrator
- **Date:** 2026-07-25
- **Revision under review:** Working-tree Git blob `49459f918f60eb4ffdcef2d98c45e8196dde48ae`, SHA-256 `42b58c15c9a9e05635bda1d5715f0fc081f45fb429135d91160c6b6dda0bef4e`
- **Topology:** Full single-target same-family binding re-review
- **Method:** Complete read-only re-review after correcting the adapter activation edge from pointer release to pointer-down; required READY / NOT READY verdict
- **Prior-artifact exposure:** Prior exposure to the r1/r3 Plans through its own reviews; no LLP 0147 review artifact opened or created
- **Redaction:** None; local repository context
- **Verdict:** **READY**

### Verbatim review

# LLP 0147 r4 binding re-review

**Verdict: READY** — review readiness only; this is not owner acceptance or
implementation authority.

- Git blob: `49459f918f60eb4ffdcef2d98c45e8196dde48ae`
- SHA-256:
  `42b58c15c9a9e05635bda1d5715f0fc081f45fb429135d91160c6b6dda0bef4e`
- Full document reread: 532 lines
- The `pointer release` → `pointer-down` correction now matches the adapter’s
  public activation edge and removes the semantic mismatch.
- Draft status, exact-blob acceptance binding, offline package controls,
  transaction evidence, teardown requirements, and non-credit boundary remain
  coherent.
- No blocking findings.

I previously reviewed r1/r3; this is a binding re-review, not another
independent model-family review. Read-only review only: no files or hosts
mutated, no review artifacts opened or created.
