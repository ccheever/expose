# Reviews of LLP 0138 — OpenAI Codex family

Review artifacts per LLP 0001 / llp-super-refine. Each round section preserves the received review verbatim; orchestrator notes appear outside the verbatim body.

## Round 1 — 2026-07-21

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.144.6 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f8395-37f5-7ef3-8f4e-e1bf8413f2b0`
- **Date:** 2026-07-21
- **Revision under review:** `llp/0138-project-convergence-reset.plan.md` at commit `b4fa695da042d6867b7c6790b4ecec45a098f10e`, blob `a045b350b249db5103020166562b602aa4311fc1` (clean tree)
- **Redaction:** none — the CLI ran read-only against the local repository per explicit human invocation of `/llp-super-refine`
- **Method:** fresh non-interactive `codex exec` run with the LLP 0001 standard review questions and a required structure including an explicit READY / NOT READY verdict, instructed not to read `llp/reviews/`. The reviewer was not shown the round's other review.

### Verbatim review

## Overall assessment

The reviewed working tree exactly matches the stated revision: HEAD is `b4fa695da042d6867b7c6790b4ecec45a098f10e`, the target blob is `a045b350b249db5103020166562b602aa4311fc1`, and the tree is clean.

The convergence reset is directionally strong. It replaces open-ended hardware exploration with a bounded D6 disposition, protects host-product progress, confronts privileged-runner risk, and demands an honest product posture. Its repository baseline is unusually well grounded: the LLP counts, missing Rust workspace and CI, stale board, D6-document stub, README drift, runner parser behavior, and N-CLEAR status all check out.

The Plan cannot be accepted as written, however. Its pre-hardening Tier 3 state machine is internally contradictory; its activation leaves the existing live fleet board actionable; and its normative pins, outcome namespaces, safety-enforcement model, capacity plan, and precedence handoff remain insufficiently deterministic. These are execution and safety defects, not editorial polish.

## Strengths

- The reset has a clear deadline, explicit terminal outcomes, and a useful two-workstream limit. That is a credible response to the repository’s current breadth and aligns with LLP 0120’s requirement to terminate in D6, hard walls, an intentional partial result, or supersession. ([LLP 0138 §Summary, lines 12–28](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:12); [LLP 0138 §Work-in-progress limit, lines 204–227](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:204); [LLP 0120 §Done When, lines 997–1004](/Users/ccheever/projects/expose/llp/0120-fastest-path-to-d6-on-device-shell.plan.md:997))

- The D6 discipline is good: one device, no cross-device composition, full visible/input/persistence/recovery evidence, and mandatory non-operator reproduction. The selected N-CLEAR starting point is accurately described: command/input, metadata persistence, and recovery are proven, while visible shell display remains the blocker. ([LLP 0138 §Workstream A, lines 233–280](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:233); [LLP 0120 §Required, lines 39–51](/Users/ccheever/projects/expose/llp/0120-fastest-path-to-d6-on-device-shell.plan.md:39); [N-CLEAR §Current State and Current Blocker, lines 13–42](/Users/ccheever/projects/expose/docs/d6-fleet/lanes/n-clear.md:13))

- The repository diagnosis is factually strong. Direct enumeration confirmed the pre-reset counts of 136 primary LLPs, 116 Drafts, and 69 RFCs—all Draft—and confirmed that the current repository has no tracked Rust source, Cargo workspace, root verification command, or CI configuration. The D6 document is indeed a stub, and the board was last updated on 2026-05-11. ([LLP 0138 §Motivation, lines 130–140](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:130); [D6 demo, lines 1–16](/Users/ccheever/projects/expose/docs/d6-on-device-shell-demo.md:1); [fleet board, lines 1–4](/Users/ccheever/projects/expose/docs/d6-fleet/board.md:1))

- Workstream B identifies real defects rather than hypothetical hardening. The runner uses a 1,024-byte `fgets` buffer without detecting truncated physical lines, silently stops tokenizing at 32 arguments, continues after command failures, and reports raw-block success without mandatory reread/postimage verification. ([LLP 0138 §Workstream B, lines 308–347](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:308); [expose-tool.c, lines 20211–20236](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/payload/expose-tool.c:20211); [expose-tool.c, lines 20532–20593](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/payload/expose-tool.c:20532); [expose-tool.c, lines 2277–2404](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/payload/expose-tool.c:2277))

- The host slice exercises the right architectural seams—scene/layer identity, input, semantics, determinism, metrics, and a bounded Fabric/Hermes boundary—without pretending host measurements prove phone performance. This is consistent with the compositor and Expo architecture and with LLP 0010’s real-hardware evidence rule. ([LLP 0138 §Workstream C, lines 365–409](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:365); [LLP 0002 §Graphics and compositor, lines 79–106](/Users/ccheever/projects/expose/llp/0002-expose-os-architecture.rfc.md:79); [LLP 0058 Steps 3–4, lines 91–154](/Users/ccheever/projects/expose/llp/0058-implementation-sequence.plan.md:91); [LLP 0010, lines 49–66](/Users/ccheever/projects/expose/llp/0010-golden-interactions-benchmark-suite.rfc.md:49))

- The Plan correctly separates D6 from supportability and notices genuine documentation and licensing drift. The README still says “first hour” and presents the repository simply as MIT-licensed, while tracked kernel-derived code is GPL-2.0. LLP 0104 confirms that a supported device requires far more than D6. ([LLP 0138 §Workstreams E–F, lines 448–539](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:448); [README, lines 21–22 and 57–63](/Users/ccheever/projects/expose/README.md:21); [GPL kernel module, lines 1 and 208–212](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/modules/expose_sgm_force_regulators.c:1); [LLP 0104, lines 26–116](/Users/ccheever/projects/expose/llp/0104-reference-phone-exit-criteria.spec.md:26))

## Concerns

1. **Blocking — The pre-hardening Tier 3/D6 state machine is contradictory.**

   **Evidence:** LLP 0138 permits pre-hardening stock-KMI runs only as attended, expiring, non-credit diagnostics, then says a full run in that state establishes `llp0120_outcome = D6 achieved`. It also freezes new write-capable phone payloads until all twelve Workstream B items, including Tier 3 hardening, pass. ([LLP 0138 §Tier 3 precondition, lines 69–96](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:69); [LLP 0138 §Workstream B, lines 310–355](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:310)) The incorporated LLP 0137 contract is itself irreconcilable: it says module insertion is write-capable and a pre-hardening exception “can never satisfy a D6 outcome,” then says a run satisfying LLP 0120 in exactly that state is D6 and receives a seven-day tail. ([LLP 0137 §Stock-KMI contract, lines 483–492](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:483); [LLP 0137 §Near-miss clause, lines 502–525](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:502)) The 2026-08-05 exception expiry also sits uneasily with a tail beginning on 2026-08-19.

   **Resolution criterion:** Choose one coherent policy in both documents: either hardening is a prerequisite to every D6-candidate Tier 3 run, or a precisely bounded pre-hardening candidate may establish factual LLP 0120 D6 while withholding substrate credit. If the latter is chosen, carve that run explicitly out of the payload freeze, define its authorization, mutations, evidence, recovery, deadline, and tail timing, and remove the statement that it can never satisfy D6.

2. **Blocking — Activation does not atomically replace or suspend the live fleet control plane.**

   **Evidence:** Acceptance atomically requires only a dated LLP 0134 routing note; board reconciliation and `docs/current-state.md` follow during days 1–3. ([LLP 0138 §Governing documents, lines 152–157](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:152); [LLP 0138 §Schedule and acceptance checklist, lines 543–555 and 679–690](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:543)) LLP 0134 still declares the board the current coordination surface and requires agents to reread and claim it before phone commands. ([LLP 0134 §Coordination surface, lines 320–330](/Users/ccheever/projects/expose/llp/0134-six-phone-d6-fleet-coordination.plan.md:320); [LLP 0134 §Claim Rules, lines 436–466](/Users/ccheever/projects/expose/llp/0134-six-phone-d6-fleet-coordination.plan.md:436)) That board still advertises the six-lane queue, puts N-PINK first, and retains a built-but-unrun N-CLEAR destructive artifact; the separate decision record says destructive-write resources remain locked. ([fleet board §Proposed Phone Runs, lines 704–715](/Users/ccheever/projects/expose/docs/d6-fleet/board.md:704); [fleet decisions, lines 3–9](/Users/ccheever/projects/expose/docs/d6-fleet/decisions.md:3)) LLP 0138 also calls `current-state.md` the sole mutable program-state entry point while leaving the board and lane files authoritative for overlapping blockers and next actions. ([LLP 0138 §Current-state page and Evidence records, lines 448–504](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:448))

   **Resolution criterion:** Make control-plane conversion part of the acceptance transaction: suspend or replace all old proposed runs, clear or expire claims, retain destructive locks, install the admitted N-CLEAR queue, and state whether existing artifacts are frozen. Define field-level authority among `current-state.md`, the board, lane files, locks, and manifests. Require a fresh read-only N-CLEAR admission record before the first run, consistent with LLP 0126’s attachment caveat and fresh-agent checklist. ([LLP 0126 §Clear, lines 434–451](/Users/ccheever/projects/expose/llp/0126-machine-and-device-landscape.guide.md:434); [LLP 0126 §Fresh-Agent Checklist, lines 575–587](/Users/ccheever/projects/expose/llp/0126-machine-and-device-landscape.guide.md:575))

3. **Material — The normative revisions under review are not actually pinned.**

   **Evidence:** LLP 0138 defers the LLP 0137 and LLP 0120 identities until acceptance. ([LLP 0138 §Tier 3 precondition, lines 54–58](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:54); [LLP 0138 §Acceptance checklist, lines 694–699](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:694)) The current blobs are `e6bb68d317db38acc04e209d2c1d85b72ee9707d` for LLP 0137 and `2978949a25c2bb7fb4cb0b9fe936b4ba63be6741` for LLP 0120, but neither appears in the reviewed Plan. Acceptance could therefore bind text that this review never examined. LLP 0137 further requires its final commit/blob to equal the revision being accepted, which is self-referential if implemented as a commit hash within the same atomic commit. ([LLP 0137 §Acceptance mechanics, lines 912–923](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:912))

   **Resolution criterion:** Put candidate blob hashes and exact headings into the Plan before review closes, require renewed review if either blob changes, and use one unambiguous identity mechanism. Prefer file blob hashes; otherwise specify a workable two-commit or external acceptance-record protocol rather than requiring a commit to contain its own hash.

4. **Material — Numbered outcomes use two incompatible namespaces and can corrupt close-out.**

   **Evidence:** LLP 0120’s outcomes 1 and 3 mean “D6 achieved” and “partial demo.” ([LLP 0120 §Done When, lines 997–1004](/Users/ccheever/projects/expose/llp/0120-fastest-path-to-d6-on-device-shell.plan.md:997)) LLP 0137 separately uses Outcome 1 for native substrate success and Outcome 3 for the host/pivot disposition. ([LLP 0137 §Outcome decision table, lines 1071–1115](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1071)) LLP 0138 says `llp0120_outcome` remains D6, but its table—under “Compatible LLP 0120 outcome”—says the tail becomes unqualified “outcome 1” or “outcome 3.” ([LLP 0138 §Near miss, lines 79–96](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:79); [LLP 0138 §Terminal outcome table, lines 292–302](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:292)) A hardening failure must not rewrite a factually satisfied LLP 0120 D6 into LLP 0120’s partial-demo outcome.

   **Resolution criterion:** Eliminate bare numbered outcomes. Define exact enum values for `llp0120_outcome`, `substrate_disposition`, and `hardening_status` in every table row and both tail branches. In native-only activation, define the substrate values under LLP 0138’s own authority without implying LLP 0137 became operative.

5. **Material — The safety gate omits transitive effects and a complete recovery binding.**

   **Evidence:** The Plan requires recipe risk classification and destination/range allowlists, but commands can perform argument-invisible mutations. USB and keyboard-shell helpers write fixed, discovered, and dynamically selected sysfs paths internally and repeatedly. ([LLP 0138 §Workstream B, lines 320–340](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:320); [expose-tool.c, lines 5040–5269](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/payload/expose-tool.c:5040); [expose-tool.c, lines 7499–7525](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/payload/expose-tool.c:7499)) Raw-block commands currently open caller-provided paths directly with `O_WRONLY`, without canonical block identity or symlink-resistant resolution. ([expose-tool.c, lines 2277–2404](/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/payload/expose-tool.c:2277)) The proposed manifest hashes a “recovery artifact” but does not require proof that it contains the overwritten preimage range or binds to a tested restore command, whereas LLP 0134 requires an exact rollback command and post-write verification. ([LLP 0138, lines 324–340](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:324); [LLP 0134, lines 1001–1013](/Users/ccheever/projects/expose/llp/0134-six-phone-d6-fleet-coordination.plan.md:1001))

   **Resolution criterion:** Require a complete transitive-effect schema for every command and enforce actual resolved destination, operation, value, and range at centralized lowest-level mutation primitives. Define canonical block-device identity and safe path resolution, choose a canonical manifest/signature format and trust root, bind recovery bytes to the exact preimage/device/range and restore command, and add negative tests for hidden writes, path substitution, and invalid recovery artifacts.

6. **Material — The schedule is not credibly reconciled with the implementation surface or human capacity.**

   **Evidence:** One accountable human has at most two attended phone sessions per week. ([LLP 0138 §Accountability, lines 98–107](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:98)) By day 3—at most two calendar days after acceptance—the Plan expects current-state repair, routing conversion, the complete Stage0 safety gate, Tier 3 hardening, Cargo scaffolding, and the root verification command. Tier 3 alone is budgeted at up to four person-days. ([LLP 0138 §Workstream B, lines 308–355](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:308); [LLP 0138 §Days 1–3, lines 543–555](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:543)) Direct audit found a 20,594-line runner with 92 dispatched verbs and 278 recipes; packaging currently checks, compiles, copies, and hashes inputs but performs no recipe-policy validation. ([build script, lines 509–512 and 830–890](/Users/ccheever/projects/expose/scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh:509)) The three-experiment budget also does not classify Tier 3 validation, recovery checks, integrated revalidation, power-cycle proof, or non-operator reproduction.

   **Resolution criterion:** Provide a staffed critical path with person-day and attended-session allocations for every Must, enumerate every permitted phone-run class and whether it consumes an experiment/session slot, and define the drop order when capacity is exceeded. Either narrow and stage the safety deliverables or move their dates; write-capable execution must remain frozen until the complete applicable gate passes.

7. **Material — The reset’s authority over existing schedule-driving guidance is deferred rather than made explicit.**

   **Evidence:** LLP 0138 says it is orchestration rather than a replacement for the architecture or roadmap, yet immediately makes host execution schedule-driving and changes the binding public posture. ([LLP 0138 §Summary, lines 25–28](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:25); [LLP 0138 §Work-in-progress limit, lines 204–211](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:204); [LLP 0138 §Workstream F, lines 508–527](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:508)) Active LLP 0016 still names Nothing as the primary bring-up and shipping target and one credible reference phone as schedule-driving; LLP 0058 keeps Steps 0–4 strictly serial on Nothing. ([LLP 0016 §Target hardware and Reference phone first, lines 28–34](/Users/ccheever/projects/expose/llp/0016-key-decisions-log.decision.md:28); [LLP 0058 §Notes on Sequencing, lines 656–670](/Users/ccheever/projects/expose/llp/0058-implementation-sequence.plan.md:656)) LLP 0138 postpones their reconciliation until reset close. ([LLP 0138 §Document reconciliation, lines 658–670](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:658)) LLP 0137 requires atomic authority notes when co-accepted, but 0138-only native mode does not.

   **Resolution criterion:** In every activation cell, atomically add dated temporary precedence notes to LLP 0016 and the relevant sequencing guidance, distinguishing execution priority from long-term architecture and shipping decisions. State exactly what reverts or is superseded at reset close.

8. **Minor — The document metadata does not reflect the review actually underway.**

   **Evidence:** The target remains `Draft` and has no `Revised` field, while its own activation section says it moves to `Review` while artifacts are gathered. ([LLP 0138 metadata and §Activation, lines 3–7 and 32–34](/Users/ccheever/projects/expose/llp/0138-project-convergence-reset.plan.md:3)) LLP 0001 defines `Review` as undergoing formal review and requires `Revised` after substantive draft changes. ([LLP 0001 §Lifecycle, lines 22–44](/Users/ccheever/projects/expose/llp/0001-rfc-process.guide.md:22)) Git history shows multiple substantive revisions after the original draft.

   **Resolution criterion:** Set the status to `Review` for the reviewed round and add the correct `Revised` date before recording formal review artifacts.

## Suggestions

- Mark the Tier 3 summaries explicitly non-exhaustive or mention the two independent durable evidence sinks, safe-halt behavior, global autoload seal, and real-autoload negative test. These are load-bearing requirements in the incorporated text but are absent from the summaries. ([LLP 0137, lines 331–367 and 406–427](/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:331))

- Pre-fill the D6 reproduction document with the provisional N-CLEAR identity, host route, stock baseline, topology, recovery assets, and known steps. Reserve and name the independent reproducer now rather than after a successful run. ([D6 demo, lines 9–16 and 182–193](/Users/ccheever/projects/expose/docs/d6-on-device-shell-demo.md:9))

- Describe N-CLEAR’s existing input proof as “bounded D6 command-interpreter semantics,” not an unqualified shell. The implementation intentionally supports a small command set, which LLP 0120 allows.

- State that product-channel option 4 selects only a future strategic channel. It cannot authorize current “supported” or shipping claims without LLP 0104’s Bars A–C and a separate release/promotion decision.

- Replace relative “weeks 3–4” language with absolute dates. At the latest acceptance date, the reset ends on day 24, not after a full fourth week.

- Define the pinned Ubuntu container by immutable image digest, name the visible Linux desktop environment, and specify the checked-in exceptions policy before making link/ref validation a global zero-failure gate.

## Open questions

- Is any pre-hardening stock-KMI run allowed to establish factual LLP 0120 D6, or are all such runs diagnostic-only and categorically ineligible?

- Which exact LLP 0137 and LLP 0120 blobs are intended to bind, and what concrete file or record constitutes the acceptance note?

- Are all existing board proposals and staged artifacts canceled at acceptance? Does “new write-capable payload” include already-built N-CLEAR `014` and every pre-existing Tier 3 artifact?

- Is N-CLEAR physically attached and recoverable now, which additional Nothing unit is the named recovery reserve, and who is the independent reproducer?

- Which phone-run classes consume the three experiment slots and the two weekly attended-session slots?

- What Must work is dropped first if the sole accountable owner cannot complete the stated critical path?

- What canonical schema, signature/trust model, device identity, and transitive-effect mechanism will implement the Stage0 policy?

- Is the GitHub repository currently public? Local evidence confirms that tracked documents contain machine topology and device identifiers, but remote visibility was not independently established.

- Does the product-channel Decision select only future direction, or is it intended to authorize a supported artifact during this reset?

## Readiness verdict

NOT READY

The reset’s strategic direction and factual baseline are strong, but two blocking defects remain in the Tier 3 execution state machine and activation-time fleet control plane. The unpinned normative inputs, ambiguous outcome namespaces, incomplete safety-enforcement contract, unresourced critical path, and missing precedence handoff also leave material correctness, safety, and feasibility questions unresolved.

### Orchestrator notes (round 1)

Spot-checks against `b4fa695`:

- **Confirmed:** LLP 0134 board-as-coordination-surface and claim rules; the live board's stale six-lane proposed-run queue with N-PINK first and the built-but-unrun N-CLEAR artifact; the LLP 0120 blob `2978949a25c2bb7fb4cb0b9fe936b4ba63be6741`; the 20,594-line runner; packaging performing no recipe-policy validation; the caller-provided `O_WRONLY` raw-block open; internal sysfs mutation helpers invisible to argument-level classification.
- **Corrections:** (a) the claimed LLP 0137 blob `e6bb68d317db38acc04e209d2c1d85b72ee9707d` is wrong — the actual blob at `b4fa695` is `707a80b1045ff68c117c03f4864f54e1864e66fb`; the concern's substance (candidate pins absent from the Plan) stands. (b) Blocking concern 1 attributes to the incorporated LLP 0137 contract the claim that a pre-hardening exception "can never satisfy a D6 outcome"; the pinned section actually states the opposite precedence ("its `llp0120_outcome` may still record *D6 achieved* under the near-miss clause", `llp/0137:505-509`) and resolves the freeze collision explicitly ("the freeze wins", `llp/0137:513-522`). The real defect — LLP 0138 itself never mirrors that harmonization, leaving its own lab-exception sentence and near-miss clause in apparent conflict — stands and is treated as the concern's substance.
- Concern 8's status recommendation is intentionally not followed: per the skill's convergence rule, the `Draft` -> `Review` transition happens only when both reviewers mark the same revision READY. A `Revised` field is added.

Disposition: revision 2 addresses blocking concerns 1–2 (1 as narrowed above), material concerns 3–7, and the actionable suggestions.

### Inter-round note (before round 2)

Between rounds 1 and 2, the concurrent LLP 0137 super-refine loop (its rounds
r13–r22, commits `07413c1`..`b11e8ca`, converged at `195fe49`) restructured the
machinery shared by both documents: the near-miss state was removed as
unreachable and replaced by hardening-qualification runs plus a native-only
reproduction tail (`d6_candidate_pending_reproduction`); the terminal-outcome
table became precedence-ordered with explicit field enums; and the pin gate
gained two mechanically distinct modes with a digest-equality guard. Several
round-1 concerns were therefore resolved by that loop rather than by this one;
revision 2 addresses the remainder (reproduction staffing, run-class/slot
accounting, LLP 0016/0133 interim-authority notes, fleet control-plane
conversion at acceptance, transitive-effect and recovery-binding hardening in
Workstream B, schedule priority/drop order, and the minors). This session also
restored the 0137 fable Round 11 record its stash had transiently displaced
(commit `c72eb52`).


## Round 2 — 2026-07-21

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.144.6 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`
- **Date:** 2026-07-21
- **Revision under review:** `llp/0138-project-convergence-reset.plan.md` at commit `eb71538d020e2800f6f574692c77f9a8a91d854b`, blob `eda4c8e0edffb1658631436ead9e15aa9174007c` (rev 2, clean tree)
- **Redaction:** none — the CLI ran read-only against the local repository per explicit human invocation of `/llp-super-refine`
- **Method:** identical to round 1; additionally told that LLP 0137 had converged at `195fe49` and to treat its current text as the pinned-contract candidate.

### Verbatim review

## Overall assessment

The revision identity is verified: the working tree is clean, `HEAD` is `eb71538d020e2800f6f574692c77f9a8a91d854b`, and the target blob is `eda4c8e0edffb1658631436ead9e15aa9174007c`. LLP 0137’s cited candidate commit also matches its current `Review` text.

The convergence reset is directionally strong. It replaces diffuse activity with a fixed window, one lead phone, a protected host-product track, explicit safety work, CI, current-state repair, and a product-channel decision. Its repository-state diagnosis is unusually well grounded.

It is not ready for acceptance, however. The outcome classifier—the Plan’s central closeout mechanism—is internally inconsistent and not equivalent to the LLP 0137 table it claims to mirror. Known Stage0 hazards also remain executable during review because the Draft cannot impose its own freeze. Acceptance pinning, Tier 3 closure semantics, public-distribution authority, capacity, and activation-cell document precedence need material clarification.

## Strengths

- The factual baseline is accurate. Historical audit confirms the stated pre-reset counts of 136 primary LLPs, 116 Drafts, and 69 RFCs all Draft (`llp/0138-project-convergence-reset.plan.md:154-168`). Direct tree inspection also confirms no Cargo workspace, Rust source, root verification command, tracked CI configuration, or `docs/current-state.md`; the README still says “first hour” (`README.md:57-63`), and LLP 0110 has the nonstandard combined status (`llp/0110-nothing-phone-expose-two-week-bring-up.plan.md:1-11`).

- The N-CLEAR focus follows the actual evidence rather than restarting discovery. The lane record corroborates working input, shell, persistence, and recovery prerequisites plus the current visible-shell `errno=13` blocker (`llp/0138-project-convergence-reset.plan.md:268-328`; `docs/d6-fleet/lanes/n-clear.md:6-42`). The reproduction document is indeed still a stub (`docs/d6-on-device-shell-demo.md:1-16`, `182-193`).

- The Stage0 diagnosis is precise. Physical lines exceeding the 1,024-byte buffer can be dispatched as multiple commands, argument collection stops silently at 32 entries, and command failures do not stop subsequent execution (`src/phase0/nothing-builtin-init/payload/expose-tool.c:20211-20236`, `20532-20593`). Raw block writes accept caller-supplied targets and lack mandatory reread/postimage verification (`src/phase0/nothing-builtin-init/payload/expose-tool.c:2343-2404`). Workstream B addresses these concrete defects rather than proposing a vague rewrite (`llp/0138-project-convergence-reset.plan.md:381-455`).

- The independently adopted Tier 3 contract faithfully captures LLP 0137’s load-bearing safeguards: multi-root necessity, pre-load identity, two durable pre-insertion evidence sinks, global autoload sealing, negative tests, signature protection, provenance, execution rights, and retirement ownership (`llp/0138-project-convergence-reset.plan.md:53-124`, `438-452`; `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:354-650`).

- The fleet-control conversion preserves the right operational safety authorities while suspending stale routing and artifacts (`llp/0138-project-convergence-reset.plan.md:180-185`, `852-860`; `llp/0126-machine-and-device-landscape.guide.md:575-588`; `llp/0134-six-phone-d6-fleet-coordination.plan.md:436-580`, `985-1018`). The stale proposed-run queue exists as claimed (`docs/d6-fleet/board.md:704-715`).

- The host slice is appropriately Rust-based, backend-oriented, and honest about the limits of host measurements (`llp/0138-project-convergence-reset.plan.md:457-509`; `llp/0005-primary-language.decision.md:10-15`; `llp/0010-golden-interactions-benchmark-suite.rfc.md:49-67`).

- The Community/developer posture correctly refuses to infer a supported phone from D6 and requires organizational ownership, licensing, privacy, and support analysis (`llp/0138-project-convergence-reset.plan.md:617-654`; `llp/0104-reference-phone-exit-criteria.spec.md:26-39`, `103-131`).

## Concerns

1. **Blocking — The normative outcome classifier is internally inconsistent and cannot safely drive closeout.**

   **Evidence:** The Plan says its table is precedence-ordered and matches LLP 0137 (`llp/0138-project-convergence-reset.plan.md:354-356`). Instead, its generic native-D6 row matches before the Tier 1/2-specific row, it omits the hardened Tier 3 native-success row, and it duplicates island success (`llp/0138-project-convergence-reset.plan.md:358-368`). It presents only two columns despite requiring independent global D6, Nothing-lane, substrate, hardening, and local-outcome data (`llp/0138-project-convergence-reset.plan.md:370-375`, `721-727`). LLP 0137’s actual execution surface distinguishes these cases explicitly (`llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1289-1335`).

   The Plan also says it merely narrows LLP 0120 and adds a date (`llp/0138-project-convergence-reset.plan.md:173-179`), but creates a new nonterminal state and seven-day tail (`llp/0138-project-convergence-reset.plan.md:103-124`, `202-206`). LLP 0120 requires reproduction for D6 and defines only four terminal outcomes, with no tail state (`llp/0120-fastest-path-to-d6-on-device-shell.plan.md:37-51`, `997-1004`).

   **Resolution criterion:** Replace the table with a faithful, mutually exclusive projection of LLP 0137’s five-column classifier, including distinct Tier 1/2, hardened Tier 3, island, reproduction-tail, and outcome-3 rows. Separate global LLP 0120 outcome from Nothing-lane state, validate exactly one precedence result, and explicitly amend or state the narrow precedence over the pinned LLP 0120 lifecycle contract for the reproduction tail.

2. **Blocking — The known Stage0 safety gap remains open during review.**

   **Evidence:** The Plan declares itself non-operative until acceptance (`llp/0138-project-convergence-reset.plan.md:31-51`), while the payload freeze begins only “during the reset” and is authorized by the acceptance transaction (`llp/0138-project-convergence-reset.plan.md:381-390`, `833-860`). The current runner has the verified parser, continuation, arbitrary-write, and missing-postimage defects described above. The staged N-CLEAR `014` recipe is already write-capable (`docs/d6-fleet/runs/20260504T104950Z-n-clear-sgm-metadata-rootfs-brightness-shell-014.md:3-31`; `src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-shell-d6-clear-sgm-metadata-rootfs-target.rc:17-28`). Active LLP 0134 still permits aggressive runtime and destructive work under its existing safeguards (`llp/0134-six-phone-d6-fleet-coordination.plan.md:167-210`, `985-1014`), which do not repair parser-transformation risk.

   **Resolution criterion:** Before further runtime-mutation or write-capable Stage0 execution, issue and record an immediately operative owner stop-work directive under existing authority. LLP 0138 must cite that directive and state that acceptance replaces it only after Workstream B’s machine-enforced gate passes.

3. **Material — The acceptance-pin transaction is underspecified and has no current validator.**

   **Evidence:** LLP 0138 requires exact commits/blobs and canonical section digests to be populated and mechanically validated before acceptance (`llp/0138-project-convergence-reset.plan.md:55-59`, `861-882`). LLP 0137 correctly recognizes the commit self-reference problem and specifies a two-step annotated-tag or separate-record mechanism (`llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1115-1133`). LLP 0138 does not name that carrier, a canonical byte algorithm, or an atomic publication procedure. No pin validator or acceptance record exists, while the root `./dev check` scaffold is scheduled after acceptance and may slip to days 4–7 (`llp/0138-project-convergence-reset.plan.md:658-675`).

   **Resolution criterion:** Explicitly adopt the LLP 0137 two-step mechanism, name the tag or acceptance-record path, define section extraction and newline canonicalization, land and run a pre-acceptance validator against the proposed tree, and require atomic publication of the acceptance commit and tag/record.

4. **Material — Safe Tier 3 ineligibility is not mapped into the Plan’s own success model.**

   **Evidence:** Tier 3 item 12 is presented as a Must and required outcome (`llp/0138-project-convergence-reset.plan.md:136-142`, `218-226`, `438-452`). The imported contract says a missing independent pre-insertion sink makes Tier 3 mechanically ineligible, and missing August 5 closes creditable Tier 3 work automatically (`llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:513-550`). LLP 0138 does not say whether `ineligible` or `cutoff_missed` safely satisfies its Must obligation, fails the entire reset, or changes which subsequent experiments remain authorized.

   **Resolution criterion:** Define machine-recorded Tier 3 states such as `validated`, `closed_ineligible`, and `cutoff_missed`. State that the latter two satisfy safety closure only by disabling further Tier 3 creditable work and routing the phone path toward outcome 3; keep that state distinct from D6 and substrate fields.

5. **Material — The 0138-only activation cell lacks a sufficient public-distribution ceiling.**

   **Evidence:** Workstream F defaults to a public Community/developer artifact and permits a community self-install or hybrid phone image (`llp/0138-project-convergence-reset.plan.md:617-637`). Its licensing and privacy requirements do not require a per-device distribution Decision (`llp/0138-project-convergence-reset.plan.md:644-654`). LLP 0137, whose broader text is non-operative in 0138-only mode, explicitly says substrate eligibility is not shipping authorization and requires an Accepted per-device Decision for any public Tier 2–4 phone artifact, including rights, GPL source, security, maintenance, limitations, and backend disclosure (`llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:303-317`, `1397-1418`).

   **Resolution criterion:** State that the product-channel Decision selects strategy but never authorizes release. Require an Accepted per-device distribution/promotion Decision with equivalent rights, GPL, security, update, maintenance, support, and disclosure gates before any Tier 2–4 phone artifact is made public in every activation cell.

6. **Material — The fixed-window capacity case is not demonstrated.**

   **Evidence:** One human owns phone/recovery, host implementation, Stage0 safety, CI, and product decisions (`llp/0138-project-convergence-reset.plan.md:126-142`). Latest acceptance leaves 24 calendar days (`llp/0138-project-convergence-reset.plan.md:702-705`). The attended cap must cover stockcert, passive capture, qualification, possible display experiments, recovery, integrated revalidation, and reproduction (`llp/0138-project-convergence-reset.plan.md:303-328`). The same window includes twelve Stage0/Tier 3 items, a new Rust product slice, CI/toolchain work, corpus repair, privacy/licensing work, and a separately Accepted Decision. Only Tier 3 and Hermes/Fabric have person-day estimates. LLP 0137 itself characterizes the larger route as close to structurally foreclosed under this cap (`llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:1269-1287`).

   **Resolution criterion:** Add a bottom-up engineering and attended-session ledger, define the week/session boundary and safe run coalescing, reserve qualification/recovery/reproduction first, verify current N-CLEAR availability, and either reduce Must scope, add accountable capacity, or predeclare which non-safety outcomes may explicitly defer.

7. **Material — The activation and closeout edits do not fully reconcile current authority.**

   **Evidence:** In 0138-only mode, the Plan authorizes bounded stock-KMI use (`llp/0138-project-convergence-reset.plan.md:43-74`) while Active LLP 0016 states that mainline Linux—not Android’s long-lived fork—is the foundation (`llp/0016-key-decisions-log.decision.md:108-112`). The acceptance checklist gives LLP 0016 only a public-posture note (`llp/0138-project-convergence-reset.plan.md:841-848`). Closeout also reconciles LLP 0136 only if LLP 0137 is accepted (`llp/0138-project-convergence-reset.plan.md:805-818`), even though Workstream F may replace LLP 0136’s current hybrid launch thesis in any activation cell (`llp/0136-most-plausible-nothing-phone-launch-attempt.research.md:20-47`, `65-99`).

   **Resolution criterion:** In every Tier 3 activation, atomically note in LLP 0016 that mainline remains the destination while LLP 0138 authorizes a bounded bootstrap exception. Reconcile LLP 0136 whenever the product-channel Decision changes its thesis, independent of LLP 0137 acceptance, and include LLPs 0016 and 0133 in the load-bearing/current-authority inventory.

## Suggestions

- Make the host transaction/interface work explicitly provisional and decision-neutral until LLP 0058’s Wayland-versus-custom choice is made (`llp/0058-implementation-sequence.plan.md:91-100`, `681-689`).

- Add `pivot_date` to the normative `docs/current-state.md` schema and define which of Workstreams A–F receive rows; the success criteria require this field, but the “contains only” schema omits it (`llp/0138-project-convergence-reset.plan.md:546-559`, `754-756`).

- When tombstoning, require both `Status: Tombstoned` and physical movement under `llp/tombstones/`, as LLP 0000 specifies (`llp/0138-project-convergence-reset.plan.md:43-45`, `819-826`; `llp/0000-linked-literate-programming.explainer.md:78-99`, `450-458`).

- Replace references to LLP 0137 as a “Draft” with “non-Accepted Review revision” (`llp/0138-project-convergence-reset.plan.md:57-60`, `193-195`; `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md:3-8`).

- Tighten item 2’s wording to require detecting tokens remaining after filling `argv[32]` and rejecting the whole line. The tokenizer truncates silently, but current dispatch generally rejects the resulting 32-argument form (`src/phase0/nothing-builtin-init/payload/expose-tool.c:20211-20236`).

## Open questions

- Has an immediately operative Stage0 stop-work directive already been issued? If so, where is it recorded?

- What exact tag or acceptance-record path will carry the pins, and what byte-level canonicalization algorithm produces the section digest?

- Which two credible pre-insertion evidence sinks can satisfy Tier 3 on N-CLEAR, and how many qualification boots are budgeted to prove them?

- What constitutes one attended “session,” which run classes may safely be combined, and how many sessions remain under the latest-acceptance calendar?

- Is N-CLEAR currently attached, serial-verified, stock-recoverable, and available through the window? What is the automatic single-lead failover if it is not?

- Is the repository currently public or private? LLP 0126 says it is private and contains sensitive infrastructure (`llp/0126-machine-and-device-landscape.guide.md:11-20`); the acceptance record should resolve which privacy branch applies.

- Which per-device Decision will authorize any Community phone image, and must it be Accepted by August 19 or only before eventual publication?

- Is the host slice intended to settle the long-term scene/transaction protocol, or only produce disposable evidence for the subsequent Wayland-versus-custom architectural Decision?

## Readiness verdict

NOT READY

The reset direction is good and its factual foundation is strong, but the broken outcome classifier and unclosed review-window safety hazard are acceptance blockers. Pin validation, Tier 3 terminal semantics, distribution authority, capacity, and activation-cell reconciliation also remain material correctness and feasibility issues.

### Orchestrator notes (round 2)

- **Verdict: NOT READY** — 2 blocking + 5 material.
- Blocking 1 (outcome classifier) is the same defect as the Fable round-2 material 1; confirmed. Blocking 2 (Stage0 hazards executable during review because a Draft cannot impose its own freeze) was **overtaken by events**: the owner accepted both documents mid-round (`f029a7c`), making the write-capable-payload freeze operative; the concern was correct at the reviewed revision. Material 3 (pin transaction/validator) was substantially executed by the two-step acceptance record `llp/acceptance-records/2026-07-21-llp-0137-0138-acceptance.md` (`b076d8e`), though the automated validator remains future `./dev check` work. Material 7's LLP 0016 mainline-vs-bootstrap note was covered by the acceptance bundle's authority notes (LLP 0002/0016/0039/0059/0089/0133).
- Residual items that survive acceptance (classifier repair, LLP 0130 transitive pin, Tier 3 terminal-state mapping, per-device distribution ceiling, capacity ledger, LLP 0136 reconciliation trigger, RFC count) are recorded in `issues/20260721-llp-0138-post-acceptance-review-residue.md` for owner disposition.
- Disposition: loop terminated by owner acceptance; no further rounds.
