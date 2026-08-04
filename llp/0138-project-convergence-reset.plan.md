# LLP 0138: Project Convergence Reset

**Type:** Plan
**Status:** Accepted
**Systems:** Product, D6, Stage0, Runtime, Compositor, Security, Build, Operations, LLP
**Author:** Charlie Cheever / Codex
**Date:** 2026-07-20
**Revised:** 2026-07-25
**Related:** LLP 0000, LLP 0001, LLP 0002, LLP 0004, LLP 0005, LLP 0010, LLP 0016, LLP 0039, LLP 0058, LLP 0059, LLP 0089, LLP 0091, LLP 0104, LLP 0110, LLP 0112, LLP 0118, LLP 0120, LLP 0125, LLP 0126, LLP 0133, LLP 0134, LLP 0136, LLP 0137, LLP 0142, docs/d6-on-device-shell-demo.md, docs/d6-fleet/board.md, docs/d6-fleet/lanes/n-clear.md

> **Dated gates retired 2026-08-04.** The 2026-08-05, 2026-08-19, and
> 2026-08-26 dates in this document no longer bind anything; see
> [LLP 0154](./0154-retire-the-dated-window-machinery.decision.md). Every
> substantive requirement they were attached to survives unchanged. The dated
> clauses below are kept in their accepted form as the historical record.


> **Accepted 2026-07-21.** Owner approval: Charlie Cheever, by direct
> instruction to execute LLPs 0137/0138 (2026-07-21). Acceptance-checklist
> confirmations (all ten items — item 9, the fleet control-plane conversion,
> executed same-day via the dated correction in the acceptance record), pins
> (mode i, dual acceptance, on time), the
> absolute day mapping (day 1 = 2026-07-21; day-3 gate <= 2026-07-23; day-7
> gate <= 2026-07-27; 2026-08-05 stock-KMI cutoff; window end 2026-08-19;
> reproduction tail closes 2026-08-26), the write-capable-payload freeze, the
> LLP 0134 routing note, and the owner sequencing note (host-side work
> proceeds immediately; the first attended session validates Workstream B item
> 12 first, then may proceed to admitted display experiments in-session) are
> recorded in `llp/acceptance-records/2026-07-21-llp-0137-0138-acceptance.md`.

## Summary

This Plan proposes a reset ending on **2026-08-19** that turns Expose from a
broad hardware-research program into a narrow program with two parallel
outputs:

1. a recorded D6 terminal outcome on the lead phone lane; and
2. a host-runnable Rust product slice plus a bounded Hermes/Fabric integration
   result.

The reset also closes immediate safety gaps in the privileged probe runner,
creates one repository verification entry point, restores a trustworthy source
of current project state, and forces an interim decision about what kind of
public product the current team can credibly pursue.

This is an orchestration plan, not a replacement for the architecture or
long-term roadmap. LLP 0120 continues to define D6. LLP 0058 continues to
define the broader implementation sequence. This Plan constrains what is
schedule-driving during the reset and requires an explicit outcome at its end.

## Activation, ownership, and capacity

This Draft is not operative. Given its scope, it moves from `Draft` to `Review`
while LLP 0001 review artifacts are gathered, then to `Accepted` only when the
author is satisfied with the review and the project owner approves the Plan.

The proposed acceptance deadline is **2026-07-27** and the end date remains
**2026-08-19**; review time consumes the window and acceptance does not reset
it. **Day 1** is the calendar day on which this Plan reaches `Accepted`; day 3
is no later than two calendar days after acceptance and day 7 is no later than
six calendar days after acceptance.

If the Plan has not reached `Accepted` by 2026-07-27, record it as deferred or
rejected and mark it `Tombstoned` rather than treating its fallback clauses as
operative. Existing Accepted and Active guidance remains authoritative, and
any change in product priority requires a separate owner action. Under LLP
0137's dual-acceptance gate, no vendor-island userspace code is authorized;
Expose-native-userspace research may continue, including Tier 3 stock-KMI
modules — but only subject to the Tier 3 fail-closed contract below, which
this Plan adopts on its own authority so the requirement binds even in the
activation state where this Plan is Accepted and LLP 0137 is not.

### Tier 3 stock-KMI fail-closed precondition (independently adopted)

Whether or not LLP 0137 is Accepted, this Plan **adopts, as its own normative
requirement, the Stock-KMI kernel-module contract fixed at the pinned revision
of LLP 0137** — the "Stock-KMI kernel-module contract" section of
`llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` at the git
commit named in this Plan's acceptance note (not the live, mutable Draft) —
comprising — non-exhaustively; the pinned full text controls — the multi-root
(boot-chain-inventory) necessity audit, the pre-load identity tuple, fail-closed
abort with **two independent durable pre-module evidence paths** and safe-halt
if both fail, the global autoload seal, the executable negative tests
(including the real-autoload negative test), source/license/provenance and
taint/attack-surface recording, the owner-signed execution-rights
determination, the update and security-response owner, and the
native-replacement/demotion/retirement gate.
Reading that pinned text under this Plan's authority: "this Decision is
operative" means this Plan is operative; the "2026-08-05 deliverable" date and
"day-3 target" apply unchanged. **If LLP 0137 is later revised or tombstoned,
this pinned contract remains the surviving carrier** of the obligation for as
long as any Nothing Tier 2–4 substrate is in use, unless an Accepted successor
carries it. No reset-window phone run that loads stock-KMI vendor kernel
modules may earn a D6 credit under this Plan until that full contract is met.
This is Workstream B work with the same owner (Charlie Cheever, with agent
implementation support) and the same day-3 target as the Stage0 runner safety
gate, and **2026-08-05 is the hard cutoff in every activation state**. No
Expose-side Tier 3 stock-KMI insertion runs for D6-candidate or creditable
purposes before the deliverable is *validated*; the deliverable's own
validation uses the bounded, attended, temporary-boot, **non-credit
hardening-qualification runs** defined in the pinned LLP 0137 contract, which
are permitted precisely because host/static preflight cannot prove
exact-device autoload behavior, closure, or post-recovery persistence. The
pre-validation device runs are (a) the passive **stock-side** bus capture and
(b) the stockcert oracle — both **no-Expose-Stage0-controlled-insertion** work
(the stockcert oracle boots stock Android, which inserts `sig_ok=0` vendor
modules, but not under Expose Stage0 control) — plus (c) the non-credit
hardening-qualification runs, which *are* Expose-Stage0 insertion permitted
only to validate item 12. The Expose-side bus capture requires loading the
stock-KMI closure and so is insertion — it runs during the
hardening-qualification fixture or after validation, per LLP 0137. The stockcert oracle is a single
explicit `runtime_mutation` exception whose full conditions bind under this
Plan even in the 0138-only cell — inlined here, not left dangling in a
non-operative 0137 section: exact stock build/partition/KMI/module identities;
preserved stock-certificate `MODULE_SIG_PROTECT`; bounded instrumentation;
attended temporary boot with a proven recovery path and predeclared stop
conditions; the owner-signed execution-rights determination; synthetic /
no-personal-data operation; and permanent non-credit status (a stock-Android
boot can never be an Expose-PID-1 D6). No Expose-side stock-KMI run —
qualification or otherwise — may earn a creditable substrate outcome (1 or 2)
before validation.

Because validation always precedes any D6-candidate run, a full-LLP-0120 D6
always occurs on the already-hardened substrate; there is **no "D6 with
hardening outstanding" near-miss state**. The outcome record still uses three
independent fields (`llp0120_outcome`/`substrate_disposition`/
`hardening_status`), and for a native Tier 3 D6 `hardening_status` is `met` by
construction (`n/a` for a Tier 1/2 native D6 that uses no stock-KMI). The only
residual provisional case is a **reproduction tail**, and it is **never
recorded as `D6 achieved` while a Required LLP 0120 item is outstanding**.
Non-operator reproduction is a *Required* LLP 0120 item, so if every other
Required item is met but reproduction is not yet captured on 2026-08-19, record
the **nonterminal** state `d6_candidate_pending_reproduction` (not
`llp0120_outcome = D6 achieved`), which stays provisional through the
seven-calendar-day tail; host execution is schedule-driving on 2026-08-19
regardless. The reproduction tail is **native-only**: a native run (Tier 1/2 or hardened
Tier 3) converts to `D6 achieved` / outcome 1 if reproduction lands within the
tail, else outcome 3. A compliant-island D6 gets no tail — island non-operator
reproduction after 2026-08-19 would need a fresh vendor-island run whose
authority has expired, so an island D6 must have reproduction complete by
2026-08-19 or it records outcome 3. A display-only result is not D6 — it is an ordinary LLP 0120
"Partial demo recorded and intentionally descoped" (outcome 3). This matches
LLP 0137's reproduction tail and outcome decision table, and this Plan's own
terminal-outcome table below, so all three agree.

Human accountability is assigned as follows unless a dated revision names a
replacement:

| Responsibility | Accountable owner | Capacity rule |
| --- | --- | --- |
| Plan acceptance, priority, and product decisions | Charlie Cheever | One decision queue; unresolved choices do not create new workstreams |
| N-CLEAR operator and recovery authority | Charlie Cheever | At most two attended phone sessions per week |
| Host product slice | Charlie Cheever, with agent implementation support | Protected progress every week; it does not wait for a phone run |
| Stage0 safety and CI | Charlie Cheever, with agent implementation support | May block all write-capable runs and artifact packaging |

The scope is divided into **Must** and **Stretch** outcomes. Must outcomes are
the D6/substrate disposition, Stage0 safety gate, base Rust product slice,
minimum CI, current-state repair, reference integrity, license-boundary clarity,
live-secret removal, and product-channel decision. Stretch outcomes are complete
Fabric integration, broad fuzz and sanitizer coverage, a generated experiment
dashboard, exhaustive toolchain locking, and corpus-wide editorial cleanup.
Stretch work never displaces a Must outcome.

## Motivation

Expose has built a capable phone bring-up laboratory. The repository contains
source-built boot paths, Expose-owned PID 1, recovery procedures, persistent
evidence, physical keyboard input, display experiments, and careful operator
safety controls. Those are real accomplishments.

The program has not yet made the corresponding transition into product
implementation:

- N-CLEAR has input, shell semantics, persistence, and recovery; visible D6
  display is the remaining integration blocker.
- Multiple phone, analyzer, and operator lanes continue to compete for
  attention even though LLP 0120 requires only one complete device.
- The D6 reproduction document remains a stub and the fleet board is stale.
- LLP 0005 chooses Rust for core OS work, but the repository has no Rust source
  or Cargo workspace.
- LLP 0058 calls compositor plus Hermes/Fabric the first real Expose code and
  the hardest integration milestone, but sequences it behind phone bring-up.
- The privileged Stage0 payload runner has accumulated mutation capabilities
  without a schema, fail-fast default, or direct regression suite.
- There is no root build/test command or tracked CI configuration.
- The pre-reset audit, before LLPs 0137 and 0138 were drafted, found 136 primary
  documents, of which 116 were Draft. All 70 RFCs were Draft, while stale links
  and `@ref` annotations weakened the intended code-to-rationale chain.

The problem is therefore not missing activity. It is the lack of a small,
accepted decision spine that converts evidence into a bounded next step.

## Governing documents and precedence

This reset does not redefine existing contracts:

- **LLP 0120** remains authoritative for what counts as D6 and for the four
  legitimate terminal outcomes. This Plan only narrows resource allocation and
  adds a date.
- **LLP 0126** remains authoritative for machine identities, serials, access
  paths, and physical routing. **LLP 0134** remains authoritative for fleet
  claims, destructive-write safety, attended-operation rules, and stop
  conditions. The change that marks this Plan `Accepted` must atomically add a
  dated note to LLP 0134 saying that LLP 0138 owns routing during the reset
  while those named safety rules remain in force.
- **LLP 0058 Steps 3 and 4** define the durable compositor and Hermes/Fabric
  goals. This Plan builds a host preflight slice and does not claim those phone
  milestones complete.
- **LLP 0010** requires device evidence for final Golden Interaction claims.
  Host metrics produced here are provisional engineering baselines.
- **LLP 0000 and LLP 0001** continue to define LLP structure and lifecycle.
  This Plan applies those rules; it does not replace them.
- **LLP 0137**, if accepted, governs the proposed bootstrap-substrate boundary
  and the same 2026-08-19 Nothing pivot gate. This Plan does not pre-accept that
  Draft Decision. Vendor-island userspace code executes only if both documents
  reach `Accepted` by 2026-07-27. Otherwise only Expose-native-userspace
  experiments and host work continue under this Plan and existing safety
  authority, and the deadline does not move.

## Outcomes required by 2026-08-19

The reset is complete only when all of the following are recorded. **One
explicit exception to "a terminal LLP 0120 result by 2026-08-19":** the
reproduction tail records the nonterminal `d6_candidate_pending_reproduction`
state on 2026-08-19 and resolves to a terminal outcome (1 or 3, native-only) by 2026-08-26;
host execution is schedule-driving from 2026-08-19 regardless.

1. D6 has one explicit LLP 0120 terminal outcome and one substrate disposition,
   with evidence and no cross-device composition, recorded as the three
   independent fields per the precedence-ordered terminal-outcome table below.
   If both LLPs met the 2026-07-27 dual-acceptance gate, use LLP 0137's outcome
   taxonomy; otherwise record one of the native-mode rows under this Plan's own
   authority without treating LLP 0137 as operative.
2. A new contributor can build and run the headless base host Expose product
   slice in the pinned Ubuntu 24.04 container used as the canonical CI
   environment. The visible backend runs in one separately named and documented
   supported Linux desktop environment.
3. Write-capable Stage0 payloads pass a machine-checked safety contract before
   packaging, and the **full pinned Tier 3 stock-KMI fail-closed contract**
   (identity tuple with parameters/selectors, two durable evidence sinks with
   safe-halt, global autoload seal with a real-autoload negative test, runtime
   firmware integrity, preserved `MODULE_SIG_PROTECT`) is validated before any
   **non-qualification, D6-candidate, or creditable** Expose-side stock-KMI
   insertion (the bounded non-credit hardening-qualification runs and the
   stockcert `runtime_mutation` exception are the only pre-validation device
   runs; 2026-08-05 hard cutoff).
4. One root verification command runs in CI and reports actionable failures.
5. The README points to `docs/current-state.md`, and that page names the next
   gate for each active workstream, its owner, next actions, and pivot date.
6. Load-bearing LLPs are identified; tracked first-party LLP IDs, anchors, and
   local Markdown links resolve or have explicit checked-in exceptions; and
   historical plans are explicitly superseded or tombstoned rather than left
   ambiguously current. At minimum, LLP 0110's nonstandard status field is
   repaired and LLP 0134 carries the acceptance-time routing note.
7. An Accepted product-channel Decision names the first public artifact and the
   organization required to support it. Until that happens, the binding posture
   is Community/developer only.

## Operating constraints during the reset

### Work-in-progress limit

Only two schedule-driving engineering workstreams run concurrently:

1. N-CLEAR D6 closure or pivot.
2. The host Rust/Expo product slice.

Safety and CI work may interrupt either stream because they protect all later
work. Corpus cleanup and product-position work are bounded support tasks, not
new implementation programs.

### Paused work

Until the reset closes:

- do not create new speculative feature RFCs;
- do not add new phone lanes or broad probe matrices;
- do not run Pixel, Exynos, Cynthion, or secondary-Nothing experiments unless
  the run states the N-CLEAR display hypothesis it can prove or disprove before
  2026-08-19;
- do not refactor the Stage0 monolith broadly while D6 is open, except for the
  immediate safety changes in this Plan; and
- do not imply a Supported or commercial phone launch from D6 evidence.

Every exception names an owner, a finite time budget, a proof signal, a
disproof signal, and which required reset outcome it advances.

## Workstream A: Close or pivot D6

### Lane allocation

- **Integration:** N-CLEAR is the sole schedule-driving unit.
- **Recovery/control:** reserve one additional Nothing unit only when needed to
  protect recovery or compare a known-good condition.
- **Hedge:** permit at most one bounded experiment on another target when it
  directly answers the active N-CLEAR display hypothesis.

Keyboard, shell command, persistence, and recovery work already demonstrated
on N-CLEAR are reusable evidence and prerequisites, not completed D6 gates.
They must be revalidated on the integrated visible-shell path. The remaining
work begins from the transient successful D3 primer/atomic-child path and the
current `errno=13` shell-display failure; it does not restart from generic
format or USB-role exploration.

### Experiment budget

Before any reset-window phone run, name at most three display experiments in
total. Each must be source-, trace-, or stock-oracle-backed and vary one
meaningful factor. The experiment packet records:

- current evidence and exact hypothesis;
- artifact and source hashes;
- expected proof and disproof;
- operator, device, recovery, and evidence requirements;
- result; and
- the decision changed by either outcome.

If both this Plan and LLP 0137 are Accepted by 2026-07-27, one of the three
slots may be the smallest-possible vendor-display-island spike. It does not
authorize a general Android runtime. Otherwise all three slots remain
Expose-native-userspace experiments.

**Phone-run classes and slot accounting.** The three-slot budget covers
**display experiments** — runs whose hypothesis is about making the N-CLEAR
display path work (the optional island spike consumes one such slot). The two
pre-authorized evidence runs (the instrumented-stockcert oracle preflight,
which LLP 0137 makes the default first in-window device step, and the passive
bus-side observation) and the bounded non-credit Tier 3
hardening-qualification runs do **not** consume display slots, but every
attended run of any class consumes the two-attended-sessions-per-week
capacity and requires its own packet with proof and disproof signals. Any
evidence run beyond those named classes consumes a display slot. Recovery
validation, integrated revalidation, and the non-operator reproduction slot
are session-capacity consumers, not display experiments.

By day 7, name one provisional mainline-friendly physical fallback and an
access or acquisition plan. This preparation does not promote that device, but
it makes LLP 0137's pivot executable rather than aspirational.

**By day 7, also name the non-operator reproducer** and reserve the
reproduction bench slot early — same required host OS, cable, hub/keyboard,
stock images, and recovery path as the demo-doc environment contract — per
LLP 0120's rule that an unstaffable slot is recorded as a D6 blocker rather
than silently downgraded. While that staffing gap is recorded in
`docs/current-state.md`, no run can record `D6 achieved`; the reproduction
tail (`d6_candidate_pending_reproduction`) is the only path, and scheduling
the reproducer inside the tail window satisfies both the tail and the slot in
one attended session.

### Terminal outcome

On or before 2026-08-19, update the D6 documentation with exactly one LLP 0120
outcome:

1. D6 achieved;
2. all permitted lanes hard-walled;
3. an intentionally descoped partial demo recorded; or
4. LLP 0120 superseded by a narrower target or substrate plan.

If D6 is achieved, complete `docs/d6-on-device-shell-demo.md` and perform the
required non-operator reproduction. If it is not achieved, record the exact
highest proven state and remove D6 from open-ended active execution.

If both LLPs met the 2026-07-27 dual-acceptance gate, any of the four
substrate dispositions in the table below is eligible with its corresponding
LLP 0137 outcome. Otherwise (native-only mode) the **compatibility-island**
disposition is not available, but every *native* LLP 0120 outcome remains
eligible — native D6 achieved, all permitted native lanes hard-walled, an
intentionally descoped partial demo, or LLP 0120 superseded — as the native
rows of the table record; recording one does not change LLP 0137's status or
make its other provisions operative. (The earlier phrasing "only the first or fourth
disposition" was too narrow and is corrected here.)

The rows below are in **precedence order** (matching LLP 0137's authoritative
outcome decision table, which governs the actual field recording): take the
first that holds.

| Substrate disposition | Compatible LLP 0120 outcome |
| --- | --- |
| Expose-native-userspace D6 | D6 achieved |
| Full LLP 0120 D6 met natively on Tier 1/2 (no stock-KMI) | `llp0120_outcome` = **D6 achieved**; `substrate_disposition` = Expose-native-userspace; `hardening_status` = **n/a** |
| **Completed** compliant-island D6 (dual-accepted, Gate C, reproduction done) — evaluated **before** any incomplete/native-pending row | `llp0120_outcome`/`nothing_d6_state` = **D6 achieved**; `substrate_disposition` = compliant-island; `hardening_status` = met. **Outcome 2** (upgradeable to outcome 1 only if a native D6 also completes; never downgraded to 3) |
| Every Required LLP 0120 item met on a **native** substrate (Tier 1/2 or hardened Tier 3) except non-operator reproduction, and no completed island D6 above | `llp0120_outcome` = **`d6_candidate_pending_reproduction`** (nonterminal, NOT D6 achieved); `substrate_disposition` = Expose-native-userspace; `hardening_status` = `n/a` (Tier 1/2) or `met` (Tier 3). 7-day reproduction tail (native only) → `D6 achieved`/**outcome 1** if reproduction lands, else outcome 3 |
| Compliant-island D6 with non-operator reproduction not complete by 2026-08-19 (and no completed D6 above) | Not D6 — no tail (island reproduction after 2026-08-19 needs an Accepted successor Decision); **outcome 3** |
| Global D6 achieved on another lane, no qualifying Nothing D6 | Not D6 (Nothing) — Nothing product path **outcome 3**; global LLP 0120 outcome recorded here as **D6 achieved (other lane)** |
| Compliant isolated-compatibility D6 after dual acceptance | D6 achieved, with the compatibility dependency stated prominently |
| Neither admitted substrate succeeds after dual acceptance | All permitted lanes hard-walled, intentional partial demo, or Plan superseded, according to the evidence |
| Native-only budget closes without D6 because LLP 0137 was not activated | All permitted native lanes hard-walled, intentional partial demo, or Plan superseded, according to the evidence; this makes no claim about compatibility feasibility |

Record the three fields per LLP 0137's outcome decision table. **Scope note:**
LLP 0120's D6 is a project-wide milestone (any lane suffices), so its *global*
terminal outcome is recorded here/in LLP 0120, while LLP 0137's substrate
disposition and the `nothing_d6_state` field are Nothing-lane-specific — if
another permitted lane reaches D6 while Nothing does not, the global outcome is
"D6 achieved (other lane)" and Nothing's product path takes outcome 3.

A partial LLP 0120 result does not count as substrate success. Conversely, a
large or unenforced vendor-HAL proof is compatibility evidence, not a compliant
LLP 0137 outcome or this Plan's native-only disposition.

## Workstream B: Make privileged Stage0 execution fail safely

No new write-capable phone payload may run during the reset until these minimum
changes are implemented and tested — **except** that the bounded, attended,
non-credit Tier 3 hardening-qualification runs (which exist precisely to
validate item 12 after host/static preflight) and the stockcert
`runtime_mutation` oracle waive **only prior validation of item 12**, never
items 1–11 (parser/fail-fast/allowlist/manifest), which must be in place first;
both are governed by the pinned LLP 0137 contract. The target is to complete
this gate by the end of day 3:

1. Reject recipe lines that exceed the parser buffer; never interpret the
   remainder as another command.
2. Reject argument overflow rather than silently truncating at the argument
   array limit.
3. Stop on the first non-optional command failure. Continuing must require an
   explicit, reviewable construct.
4. Parse and validate every recipe on the host before packaging it.
5. Classify recipes as `read_only`, `runtime_mutation`,
   `persistent_filesystem_write`, or `raw_block_write`. Sysfs mutation is never
   classified as read-only merely because it is not persistent. Classification
   covers each command's **transitive internal effects** — helpers that write
   fixed, discovered, or dynamically selected sysfs or device paths count as
   mutations even when no destination appears in the recipe arguments — and
   the resolved destination, operation, and range are enforced at the
   centralized lowest-level mutation primitives, not per call site.
6. Require raw-block writes to declare exact target, offset, length, a preimage
   hash over that exact range, postimage hash, recovery artifact, and an
   explicit operator authorization identifier. The recovery artifact must
   provably contain the overwritten preimage range and bind to a tested
   restore command, per LLP 0134's rollback rule — a hash of an unverified
   blob does not satisfy this.
7. Enforce destination and byte-range allowlists inside the runner, not only in
   outer shell wrappers. Targets resolve to a canonical block-device identity
   (symlink-safe resolution to the actual device node) before the allowlist
   check, so a substituted path cannot bypass it.
8. At packaging time, produce a bundle manifest containing the runner binary
   hash, recipe hash, policy and allowlist hash, target device identity,
   permitted destinations and ranges, and recovery-artifact hash. Bind the boot
   image or outer artifact manifest to that bundle-manifest digest. Host
   preflight verifies the runner and recovery artifact and records the explicit
   operator authorization and verification attestation.
9. At runtime, have the runner embed the expected recipe-and-policy manifest
   hash or verify a detached signed manifest. It fail-closes on locally
   observable mismatches in recipe, policy, device identity, destination,
   range, or required preimage. It does not attempt to hash itself or inspect a
   host-only recovery artifact; those are packaging and preflight obligations.
   Neither stage relies on wall-clock expiry in early boot.
10. After a raw-block write, synchronize it to the target, reread the exact
    declared range through the validated path, and compare it with the declared
    postimage hash before reporting success. Retain the verification result. A
    mismatch, short read, partial write, or synchronization failure enters an
    explicit failure-and-recovery state and never reports success.
11. Add parser and policy fixtures for truncation, overflow, failed
   prerequisites, malformed numbers, forbidden paths, and partial writes —
   plus negative fixtures for hidden transitive writes, path substitution,
   and missing, mismatched, or unrestorable recovery artifacts.
12. **Tier 3 stock-KMI fail-closed deliverable** (see the precondition section
    above): implement the pinned LLP 0137 Stock-KMI kernel-module contract in
    full, **including without limitation** the multi-root necessity-audited
    allowlist and loaded-union re-attestation, the pre-load identity tuple
    (with module argument strings, effective parameters, and DT/cmdline
    selectors), **two independent durable pre-module evidence sinks with
    safe-halt when both fail**, the **global autoload seal**
    (`kernel.modules_disabled=1` with a real-`request_module()` negative test),
    the runtime firmware-integrity requirements, the full module-load
    negative-test suite, and preserved `MODULE_SIG_PROTECT`. Owner: Charlie
    Cheever with agent implementation support; at most four person-days (mostly
    bench); **day-3 target, 2026-08-05 hard cutoff**. Until it is validated,
    the only permitted Expose-side stock-KMI insertion is the bounded
    non-credit hardening-qualification run, and no stock-KMI phone run earns D6
    credit in any activation state.

Longer-term decomposition of PID 1, device logic, and evidence backends waits
until the D6 outcome is recorded. Immediate safety does not.

## Workstream C: Build a host-runnable product slice

Create the smallest runnable implementation that tests Expose's distinctive
product architecture without depending on a phone panel.

### Must: base Rust slice

1. A root Cargo workspace using the accepted Rust policy from LLP 0005.
2. A headless backend and a developer-visible host window backend.
3. Stable surface/layer identities, transforms, clipping, opacity, and a
   minimal transaction format.
4. Text plus a moving rectangle or status surface rendered deterministically —
   where deterministic means versioned scenario fixtures render to identical
   per-backend golden-image hashes across runs, giving the "deterministic
   before Hermes/Fabric" gate an objective trigger.
5. Keyboard/pointer input routed through the same logical input boundary a
   phone backend will use.
6. A semantic tree with stable node IDs, roles, labels, state, actions, focus
   traversal, and a textual dump suitable for tests.
7. Versioned frame-time, transaction-time, startup-time, and memory output that
   records host, build, backend, and scenario identity.

The host backend may use proven compositor/windowing scaffolding. A custom
kernel interface, Binder stack, or from-scratch display server is not required
for this reset. Those investments must be earned by a benchmark or contract
that the simpler implementation cannot satisfy.

### Bounded Hermes/Fabric gate

After the base slice is deterministic, spend at most five person-days on a
minimal Hermes/Fabric proof: a component tree renders into an app-owned surface
and one input event reaches application logic and produces a visible state
change.

The required outcome is either:

1. the complete round trip; or
2. a reproducible host integration test that isolates the remaining blocker,
   plus a named owner, next experiment, and dated follow-up gate.

Outcome 2 does not prove the Expo product thesis. It prevents the first month
from becoming all-or-nothing while still making the unproven boundary concrete.

### Portability contract

Hardware backends implement product interfaces; they do not define them. The
same scene, input, semantic, and application fixtures must run against the host
backend and any phone backend. Android/vendor details terminate below that
boundary as specified by LLP 0137.

Host measurements are development baselines only. Claims about touch-to-pixel
latency, battery, camera, modem, suspend, or supportability still require real
hardware.

## Workstream D: Establish one engineering verification spine

Add one documented root command, provisionally `./dev check`, and run its
host-safe subset in CI on every update to `main`.

The mandatory reset gate covers:

- shell syntax and ShellCheck (new or changed scripts must be clean; legacy
  scripts may carry a checked-in per-file baseline that may shrink but never
  grow);
- a pinned Python environment and tests;
- C host builds plus the Stage0 feature combinations used by admitted runs;
- Stage0 recipe schema, command, risk-class, and path validation;
- LLP metadata, ordinary links, `@ref` document IDs, and heading anchors;
- artifact-manifest determinism and expected hashes; and
- the base Rust product-slice tests.

Staged checks, added only after the mandatory gate is reliable, include Python
lint/type checks, Node checks where applicable, ASan/UBSan, parser fuzzing,
license and dependency scans, and secret/private-inventory detection.

Attended phone tests remain a separate manual tier and are never triggered by
ordinary CI. The workflow runs on every push to `main`. Packaging invokes
`./dev check --artifact` against the exact source tree, records its content or
commit identity and result in the bundle attestation, and refuses to proceed
when that check is missing or failed. A release additionally verifies that CI
is green for the same commit. These are the enforcement points even if `main`
remains a direct-push branch.

Create a versioned toolchain lock for reset-critical host and Stage0 paths,
containing immutable source commits, download URLs, and SHA-256 digests. Their
builder image and language dependencies must be pinned. Locking unrelated or
historical builder inputs is Stretch work. A clean checkout should either
reproduce a host build or fail with one precise missing-prerequisite message.

## Workstream E: Restore a trustworthy source of project state

### Current-state page

Create `docs/current-state.md` as the sole mutable program-state entry point.
It contains only:

- product thesis and interim public posture;
- accepted or governing decisions;
- active milestone and passed gates;
- the current blocker or next gate for each of the two active workstreams;
- the next two experiments or implementation increments per workstream;
- owner and decision date; and
- links to evidence and recovery documentation.

The README keeps a stable summary and links to that page rather than duplicating
volatile milestone facts. Remove claims such as "first hour" that no longer
describe the repository. Reconcile the current-state portions of LLP 0058, LLP
0120, LLP 0134, the fleet board, and the D6 demo document.

### LLP repair

Classify current LLPs into:

1. **Load-bearing guidance:** directly constrains current architecture or work.
2. **Near-term hypothesis:** may become load-bearing after a named experiment
   or decision.
3. **Backlog:** valuable but not current guidance.
4. **Historical:** supersede or move to `tombstones/` with an explanation.

These are index labels for triage, not new LLP lifecycle statuses.

Review only the load-bearing spine first. Its architecture and decision set is
LLP 0002, LLP 0004, LLP 0005, LLP 0010, LLP 0058, LLP 0091, LLP 0104, LLP
0120, LLP 0137, and this Plan. Its operating constraints are LLP 0000, LLP
0001, LLP 0118, LLP 0126, and the still-applicable safety sections of LLP 0134.

The mechanical gate is zero unresolved LLP IDs, heading anchors, and local
Markdown links in tracked first-party files. Vendored or generated paths may be
excluded only by a checked-in allowlist; every other exception is explicit.
Repair known renumbered and broken `@ref` targets before adding broad new
annotations.

Do not turn this into a manual rewrite of every document. Implement validation,
fix objective failures, and update status only where the governing truth is
understood. The minimum lifecycle repair set is LLP 0110, whose status must be
the standard `Superseded` value with `Superseded by: LLP 0120` in separate
metadata, plus the acceptance-time LLP 0134 routing note. Broader status cleanup
is Stretch.

Field-level authority during the reset is explicit: `docs/current-state.md`
owns program state (blockers, next gates, owners, dates); the fleet board and
lane files are historical records and generated views, not planning
authorities; run capsules and evidence directories remain authoritative for
their own runs; and LLP 0134's named safety sections (claims, locks,
destructive-write rules, stop conditions) remain live operational authority.
Where two surfaces disagree on program state, `docs/current-state.md` wins and
the other surface is corrected or marked stale.

### Evidence records

Keep raw evidence and exact run metadata, but stop growing hand-maintained
prose boards as the primary query mechanism. Define a structured experiment
manifest and generate the active board, result index, and concise run summary
from it. Large raw evidence belongs in content-addressed storage; the
repository keeps hashes, provenance, interpretation, and reproducible access
instructions.

The manifest schema is Must if another phone run occurs. Migrating historical
runs and generating the full dashboard are Stretch outcomes.

## Workstream F: Set an honest interim product posture

On acceptance of this Plan, Expose is a **research and developer OS program**
and its default first public artifact is a Community/developer image or
development kit with explicit limitations. It is not a Supported consumer
phone, and D6 does not change that. This posture remains binding until an
Accepted Decision replaces it.

By 2026-08-19, write and accept a separate Decision that confirms or replaces
the Community/developer default by choosing among:

1. a **host / developer-preview artifact only** (no phone target) — the branch
   LLP 0137's outcome 3 pivot can require, and the default if no physical
   target clears admission;
2. community self-install image;
3. hybrid developer/reference batch plus flashable image; or
4. supported/preloaded consumer device.

Option 4 selects a future strategic channel only; it cannot authorize a
current "Supported" claim or shipment, which still requires LLP 0104's bars
and a separate release decision.

That Decision must name the required organization, not only the software. A
supported device requires owners for kernel/device maintenance, display/GPU,
modem and carrier behavior, audio, camera, power, security, OTA/recovery,
accessibility, developer platform, support, firmware rights, and legal work.

The reset's **Must** scope includes clarifying the README license boundary
between permissively licensed Expose userland and GPL-governed Linux-derived
kernel work, and removing any live secrets or credentials from tracked
artifacts. Before accepting outside derived implementations, the project must
also promote reverse-engineering provenance and clean-room rules to normative
guidance. If the repository is already public, it must immediately separate
public architecture and redacted lab configuration from live machine
identities, device serials, network topology, and private operator state, then
perform a history-aware disclosure review. Otherwise those steps gate first
publication. Broad historical privacy cleanup beyond live-secret removal is
Stretch if no release occurs during this reset.

## Schedule

### Days 1–3: Stop, secure, and state

- Treat the acceptance date as day 1; the day-3 gate is acceptance plus at most
  two calendar days.
- Announce the work-in-progress limit and paused work.
- Publish `docs/current-state.md` and reduce the README to a stable summary and
  link for volatile status.
- Confirm that the dated routing-precedence note landed atomically with
  acceptance.
- Name the native N-CLEAR experiment budget.
- Implement the minimum Stage0 runner safety gate and the Tier 3 stock-KMI
  fail-closed deliverable (Workstream B item 12).
- Scaffold the Cargo workspace and root verification command.

Priority order when the day-3 window binds (one owner, agent support):
Workstream B items 1–11 first, then item 12's host/static preflight, then the
current-state page and board conversion, then the Cargo scaffold and `./dev
check` skeleton — the last two may slip to days 4–7 without penalty. Any
day-1–3 item still open at day 7 is recorded in `docs/current-state.md` with a
new date and owner; the phone-run gate items (B 1–11, the freeze, item 12's
cutoff) never slip silently and never yield to schedule pressure. If total
capacity is exceeded, Stretch work drops first, then scaffold dates slip, then
the hedge experiment slot is surrendered; a drop is recorded, never implicit.

### Days 4–7: Decide interfaces

- Define the product/backend seam shared by host and phone.
- Name the provisional mainline-friendly fallback target and access plan.
- Name the non-operator reproducer and reserve the reproduction slot (or
  record the staffing gap as a D6 blocker).
- Name the CI substrate (hosted provider or self-managed runner) and the
  canonical Ubuntu 24.04 container image by immutable digest, and name the
  supported Linux desktop environment for the visible backend.
- Land the headless scene, input, semantic-tree, and deterministic test
  skeleton.
- Add CI for the checks that already run locally.

### Week 2: Produce visible, repeatable progress

- Run only the admitted N-CLEAR experiment or experiments.
- Render the first host surface and route input through the product interface.
- Validate all Stage0 recipes on the host.
- Add LLP/link/ref checks and lock the first reproducible toolchain inputs.

Week labels are relative to day 1. At the latest permitted acceptance date
(2026-07-27) the reset spans 24 calendar days and "weeks 3–4" compresses
accordingly; the 2026-08-19 end date, the 2026-08-05 Tier 3 cutoff, and the
2026-08-26 reproduction-tail resolution are absolute and do not move.

### Weeks 3–4: Integrate and close

- Complete the permitted native and any authorized compatibility-island
  experiment budget.
- Complete the bounded Hermes/Fabric gate with either the round trip or the
  specified reproducible blocker artifact and follow-up date.
- Generate the first structured experiment dashboard if Must outcomes remain
  on track.
- Repair the load-bearing LLP spine and mark replaced routing/status documents
  accurately.
- Accept the public-product-channel Decision and resource map.
- On 2026-08-19, record every required outcome and remove open-ended reset
  language from the current-state page.

The outcome record itself is pre-registered: acceptance creates
`docs/reset-outcome-2026-08-19.md` containing the three outcome fields
(`llp0120_outcome`, `substrate_disposition`, `hardening_status`), the
per-outcome evidence links, and blank run identifiers, and `./dev check`
validates its schema — so "record exactly one outcome" is mechanically
checkable rather than exhortative, and a pre-drafted file cannot be silently
forgotten under deadline pressure.

## Success criteria

The reset succeeds only when all seven required outcomes above and every
applicable Must obligation are satisfied. Concretely:

- the D6 state is a recorded terminal outcome (or the named nonterminal
  `d6_candidate_pending_reproduction` reproduction-tail state, which resolves
  to a terminal outcome by 2026-08-26), not an indefinitely active fleet, and
  the separately recorded substrate disposition obeys the dual-acceptance
  eligibility rules;
- the headless host product slice builds and tests from a clean checkout through
  one command in the pinned Ubuntu 24.04 CI container, and the visible backend
  runs in its declared supported Linux desktop environment;
- the unconditional base Rust scene/input/semantics slice is complete, and the
  bounded Hermes/Fabric gate produced either its round trip or its specified
  reproducible blocker plus an owned, dated follow-up;
- the privileged runner enforces the two-stage manifest contract, rejects
  truncated, overflowing, unsafe, and prerequisite-violating recipes, and
  reports raw-block success only after synchronizing, rereading the exact range,
  and matching the postimage hash;
- CI runs and is green on `main`, artifact packaging records a passing local
  attestation for the exact tree, and releases verify CI for the exact commit;
- tracked first-party LLP IDs, anchors, and local links resolve or appear in the
  reviewed allowlist, LLP 0110 has standard supersession metadata, and LLP 0134
  contains the acceptance-time routing note;
- the README links to `docs/current-state.md` without duplicating volatile
  status, and that page contains the required owner, next gate, next actions,
  and pivot date for each active workstream;
- the README license boundary is clear, tracked artifacts contain no live
  secrets or credentials, and any already-public repository has completed the
  applicable lab-state separation and history-aware disclosure review; and
- the product-channel Decision is Accepted.

The reset does not fail merely because D6 remains incomplete. It fails if the
deadline arrives without recording a terminal outcome — except the named
reproduction-tail state, which resolves to a terminal outcome by 2026-08-26 —
or if product work is again allowed to wait behind open-ended hardware
investigation.

## Non-goals

- Completing the reference-phone Bar B or Bar C requirements.
- Claiming host performance equals phone performance.
- Refactoring all Stage0 code before the D6 outcome.
- Reviewing or rewriting the entire LLP corpus during the reset.
- Adding more supported devices.
- Selecting a final consumer launch SKU.
- Shipping proprietary artifacts without a separate rights decision.

## Risks and mitigations

### The reset becomes another document instead of a change in behavior

Mitigation: the work-in-progress limit, dated gate, binary artifacts, and
terminal outcomes are normative. Progress-note volume is not a success metric.

### Host work diverges from phone reality

Mitigation: share explicit backend contracts and fixtures; reserve final
performance and supportability acceptance for real hardware.

### Compatibility work expands into a shadow OS

Mitigation: enforce LLP 0137's admission test, product-policy prohibitions,
device manifest, resource budgets, and kill switch.

### Safety work turns into a premature Stage0 rewrite

Mitigation: land parser and mutation-policy protections first; defer broad
modularization until the D6 state closes.

### Corpus cleanup consumes the month

Mitigation: fix objective link/ref failures and the small load-bearing spine.
Backlog documents may remain Draft without blocking implementation.

## Document reconciliation at reset close

After the 2026-08-19 outcome is recorded:

- revise LLP 0058 so host product work is no longer described as strictly
  serial behind phone bring-up;
- update or supersede LLP 0134's six-lane routing only after moving its durable
  serial, recovery, destructive-write, and stop-condition rules into an Active
  Guide or Spec together with the corresponding LLP 0126 constraints;
- update LLP 0120 and `docs/d6-on-device-shell-demo.md` with the actual terminal
  outcome;
- update LLP 0016 with any accepted substrate and product-posture decisions;
- reconcile LLP 0002, LLP 0039, LLP 0059, LLP 0089, LLP 0133, and LLP 0136 if
  LLP 0137 is accepted; and
- append a concise outcome to this Plan and then mark it `Superseded` by the
  next execution plan or `Tombstoned` as a completed historical timebox. Use
  `Active` only if ongoing obligations remain here and will actually be kept
  current. Do not leave it as an apparently current Draft. **Guard:** in the
  0138-only activation state this Plan is the sole carrier of the Tier 3
  contract, so it may not be `Superseded` or `Tombstoned` while any Nothing
  Tier 2–4 substrate remains in use unless an already-`Accepted` successor
  carries the full pinned contract and remaining dated obligations.

## Acceptance checklist

After LLP 0001 review artifacts are received and before changing this Plan from
`Review` to `Accepted`, the project owner must:

1. accept the accountability and phone-session capacity table;
2. confirm that the 2026-08-19 gate will not reset after review;
3. confirm the Must/Stretch boundary and two-workstream limit;
4. confirm `docs/current-state.md` as the state authority;
5. authorize the immediate write-capable-payload freeze;
6. record either that LLP 0137 is already Accepted or included in the same
   acceptance change, or that this Plan is entering native-only mode with LLP
   0137 non-operative;
7. include, in the same acceptance change and in every activation cell: the
   dated LLP 0134 routing note; a dated interim-authority note on LLP 0016
   recording that Workstream F's research/developer posture governs public
   posture during the reset and that 0016's "shipping target" language is
   suspended pending the product-channel Decision; and a dated note on LLP
   0133 stating that its trigger posture is subordinate to this Plan's
   experiment budget during the window — so no Active document silently
   contradicts an Accepted one in any activation cell;
8. confirm the Tier 3 stock-KMI fail-closed precondition above binds under
   this Plan even in native-only mode, so no activation cell allows unhardened
   kernel-context vendor-module D6 credit;
9. **convert the fleet control plane atomically**: the acceptance change marks
   the fleet board's pre-reset "Proposed Phone Runs" queue suspended with a
   dated banner (superseded by this Plan's admitted N-CLEAR queue), keeps all
   destructive-write locks and LLP 0134 claim rules in force, declares every
   pre-existing built write-capable artifact — including the staged N-CLEAR
   ladder `014` artifact — subject to the Workstream B freeze until
   revalidated under the new gate, and requires a fresh read-only N-CLEAR
   admission and attachment record per LLP 0126's fresh-agent checklist before
   the first reset-window run; and
10. **populate and validate the pins**: the exact LLP 0137 commit/blob and the
   "Stock-KMI kernel-module contract" section heading this Plan references, and
   — because the reproduction tail invokes the "full pinned LLP 0120 D6
   contract" and this Plan must carry that pin in its own (0138-only) activation
   cell — the exact LLP 0120 commit/blob. Pinning has **two mechanically
   distinct modes**: (i) **dual acceptance** — the pinned LLP 0137 commit must
   equal the LLP 0137 revision actually accepted; (ii) **0138-only** — since no
   LLP 0137 revision is accepted in that cell, this Plan's acceptance record
   explicitly approves and pins a *specific reviewed* LLP 0137 commit and its
   "Stock-KMI kernel-module contract" section as **incorporated text**, leaving
   the rest of LLP 0137 non-operative. The pinned section's canonical digest
   **must equal the digest of the complete current contract** (the one carrying
   the construction-time fail-closed load transaction — pre-first-insertion
   autoload disable/read-back, every-`EEXIST`-fatal-on-creditable-boot, mid-sequence
   safe-halt, and the `request_module()`-during-init negative test); pinning
   an *earlier* reviewed revision with a weaker section digest fails
   acceptance, so a superseded contract can never be silently incorporated. In both modes the pinned section is additionally
   identified by a **canonical digest of its heading + body** (multiple
   historical revisions share the heading with different bodies), the exact LLP
   0126 host/serial rule and named LLP 0134 safety sections are pinned, and a
   validator fails acceptance if any pin is absent, a named heading does not
   exist, the commit is wrong for the mode, or a section digest mismatches.
   The current candidate for the 0138-only mode, as of this revision, is the
   LLP 0137 revision at commit `195fe49` (the converged `Review` revision of
   its own dual-model refine loop); acceptance revalidates it against the
   digest-equality rule rather than trusting this sentence.

The exact host foundation and provisional fallback hardware target are day-7
deliverables with a default: choose the smallest proven host scaffolding that
supports the Must slice, and keep the product host-driven if no physical target
clears admission in time. Their absence must not reopen the plan's scope.

## 2026-07-25 post-acceptance addendum: Workstream C disposition

This addendum records a later owner disposition without rewriting the Accepted
Plan's history, dates, or original success criteria. In this section,
“Outcome 2” means **the bounded Hermes/Fabric gate's reproducible-blocker
outcome under Workstream C**, not the unrelated D6/substrate Outcome 2 in the
terminal-outcome table.

### Bounded Hermes/Fabric gate closed at Outcome 2

Charlie Cheever closed the bounded Hermes/Fabric gate at Workstream C Outcome
2 on 2026-07-25. The frozen host/static evidence is:

- `docs/hermes-fabric-host-gate.md`, including the reviewed pins, explicit
  acquisition stop boundary, evidence classes, and earliest named blocker;
- `tools/hermes-fabric-gate/input.lock` and `verify.py`, which provide the
  offline pin and artifact-schema verifier while retaining the explicit
  build-ready activation fence;
- `scripts/test-hermes-fabric-host-gate.sh`, which runs the static, artifact,
  and builder command-contract fixtures; and
- `product/fabric-adapter`, whose strict synthetic round-trip and negative
  fixtures remain labeled `SyntheticNonCredit`.

The earliest unresolved boundary is **pinned upstream dependency/build**. No
creditable C++ Hermes/Fabric/Yoga runner was built, and the synthetic adapter
does not prove the Expo product thesis. That limitation is the reason this is
Outcome 2 rather than the complete round trip.

The frozen record is reproducible and remains available if a future release
elects to claim Expo compatibility. Its next experiment remains the bounded
one already named in `docs/hermes-fabric-host-gate.md`: provide an admitted
OCI executor, produce and retain the reviewed derived image and source-derived
dependency closures, activate the exact-image fixture in a reviewed change,
then attempt the pinned real runner. Owner: Charlie Cheever. The required
dated follow-up is recorded as **2026-08-12**; it is an owner reconsideration
date, not an automatic restart, authorization, or schedule-driving gate.
Resuming the experiment requires a new owner action tied to an actual Expo
compatibility claim or a separately authorized comparison; core Expose/Exact
releases do not wait for it under LLP 0141.

### Owner-directed WIP substitution

Charlie Cheever directed that Exact become the official and primary way to
make UI for Expose, that Expo/React Native become a secondary option, and that
the project focus on Exact and Exact Native. The Workstream C WIP slot is
therefore offered to
`llp/0143-exact-native-expose-host-vertical.plan.md` instead of further
Hermes/Fabric acquisition.

At the time of this addendum LLP 0143 was still `Draft`; this addendum recorded
priority and substitution without accepting it. Charlie Cheever subsequently
accepted the exact independently reviewed r5 blob on 2026-07-25, and the
repository recorded that identity while changing the Plan to `Accepted`.
Workstream C is therefore assigned to LLP 0143 under
`llp/acceptance-records/2026-07-25-llp-0143-acceptance.md`; generated
integration inputs still require separate exact-byte approval before
compilation. The slot does not revert implicitly to Hermes/Fabric work.

## Addendum (2026-07-25): LLP 0142 standing architecture accepted

LLP 0142 (Accepted 2026-07-25) is the standing Android-compatibility
containment architecture mandated by LLP 0137. For this Plan:

- LLP 0142 schedules no work and introduces no reset-window workstream; its
  companion implementation Plan is post-reset work, or an explicit exception
  under this Plan's paused-work rules with the required owner, budget, and
  signal fields. The work-in-progress limit is unchanged.
- This Plan is cited by LLP 0142 as the operative authority for
  write-capable Stage0 execution during the reset (Workstream B item 12 and
  the imported LLP 0134 obligations); the lane documents remain historical
  provenance, not operative authority, for the frozen `target-runtime`
  legacy set.
- The reset-close document-reconciliation set gains LLP 0142: the close-out
  record must reconcile LLP 0137's 2026-08-26 carrier obligation against
  LLP 0142's persistent-obligation table (transfer pinned
  obligation-by-obligation, or LLP 0137 remains governing).
