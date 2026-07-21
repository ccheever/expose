# Reviews of LLP 0138 — Claude (Fable) family

Review artifacts per LLP 0001 / llp-super-refine. Each round section preserves the received review verbatim; orchestrator notes appear outside the verbatim body.

## Round 1 — 2026-07-21

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose workflow agent, model `claude-fable-5`, reasoning effort `max`), spawned via the Workflow tool from a Claude Code session running the `llp-super-refine` skill (workflow run `wf_8502baf7-9d2`, agent `aad046f9f6603b026`)
- **Date:** 2026-07-21
- **Revision under review:** `llp/0138-project-convergence-reset.plan.md` at commit `b4fa695da042d6867b7c6790b4ecec45a098f10e`, blob `a045b350b249db5103020166562b602aa4311fc1` (clean tree)
- **Redaction:** none — the reviewer read the repository directly; nothing left the local machine
- **Method:** fresh independent subagent given the LLP 0001 standard review questions and a required structure with an explicit READY / NOT READY verdict, instructed not to read `llp/reviews/`. The reviewer was not shown the round's other review.

### Verbatim review

# Review: LLP 0138 "Project Convergence Reset" (round 1)

Revision verified: working tree clean at `b4fa695da042d6867b7c6790b4ecec45a098f10e`; `llp/0138-project-convergence-reset.plan.md` is blob `a045b350b249db5103020166562b602aa4311fc1`, matching the stated identity. I did not read anything under `llp/reviews/`.

## Overall assessment

This is a good plan, and an unusually honest one. The core diagnosis — a capable phone-bring-up laboratory that has not converted into product implementation — is correct and, importantly, is *checkable*: I verified essentially every factual claim the Plan makes about the repository, and they all held. There is no Rust source, no `Cargo.toml`, and no tracked CI configuration anywhere in the tree; the D6 demo doc is an explicit stub (`docs/d6-on-device-shell-demo.md:3`); the fleet board's last update is `2026-05-11T09:11:53Z` (`docs/d6-fleet/board.md:3`), ten weeks stale; the pre-reset audit counts (136 primary documents excluding 0137/0138, 116 Draft, all 69 RFCs Draft) reproduce exactly against the current tree; the README still claims "first hour" (`README.md:59`); LLP 0110 carries the nonstandard status `Superseded by LLP 0120` (`llp/0110:4`); and there are concretely broken renumbered `@ref`s (e.g. `scripts/build-nothing-phone-boot-image.sh:4-5` pointing at `LLP 0099#bootloader-and-partition-facts`, but LLP 0099 is now the phone-as-computer research doc with no such content). The Stage0 safety claims are also accurate against the code: the payload runner reads recipes with `fgets` into a 1024-byte buffer so an over-length line's remainder is parsed as a new command, silently truncates tokens at a 32-entry `argv`, continues past non-optional command failures, and exposes unguarded raw-block writes with no allowlist, preimage, or readback (`src/phase0/nothing-builtin-init/payload/expose-tool.c:20211-20236, 20532-20594, 2344-2409`). Workstream B is therefore aimed at real, demonstrated defects, not hypothetical ones.

The Plan's structure is also right: a dated window with mechanically recorded terminal outcomes, a two-workstream WIP limit that protects the host product slice from open-ended hardware investigation, Must/Stretch separation, a bounded Hermes/Fabric gate whose failure mode is itself a deliverable, and activation semantics that mesh carefully with LLP 0137's activation matrix, near-miss clause, and outcome decision table (I checked the mirroring nearly clause-by-clause; it is faithful, including the three-field outcome record and the seven-day tail).

The remaining problems are narrow but material, and they cluster exactly where the Plan stakes its value — mechanical, unambiguous outcome recording under deadline pressure. First, the pinned LLP 0137 contract text that this Plan adopts by reference contains a sentence ("Such runs can never satisfy a D6 outcome," `llp/0137:489`) that collides with the near-miss clause both documents depend on; pinning freezes that contradiction into 0138's own normative text. Second, the full LLP 0120 D6 contract — and therefore both "D6 achieved" and the near-miss — requires non-operator reproduction, which is unstaffable as written under the acknowledged single-operator governance; LLP 0120 explicitly demands this slot be scheduled early (`llp/0120:202`), and 0138 never staffs it. Third, the three-experiment display budget does not say whether LLP 0137's mandated oracle runs consume slots, which makes the two documents' shared arithmetic ambiguous. Fourth, in the 0138-only activation cell, acceptance patches LLP 0134 but leaves Active LLP 0016 ("primary bring-up and **shipping** target," `llp/0016:30`) silently contradicted by Workstream F's binding posture. Each fix is surgical; none requires rethinking the design.

## Strengths

- **Factual grounding is verifiable and correct.** Motivation claims (§Motivation) about missing Rust/Cargo, missing CI, the stub demo doc, the stale board, and the 136/116/69 audit counts all check out against the repository (verified by direct search; counts reproduce exactly when 0137/0138 are excluded).
- **Workstream B targets demonstrated defects.** Items 1–3 correspond precisely to observable behavior in `expose-tool.c`: `fgets`-remainder-as-command (`main`, lines 20535–20560), 32-arg silent truncation (`run_command`, lines 20213–20236), continue-on-failure (lines 20560–20578). Items 6–10 correspond to the actually-unguarded `cmd_write_block`/`cmd_write_block_from_file` (lines 2278–2409: any path, any offset, no allowlist, no postimage verification). The item 9 runtime/packaging split (runner does not hash itself; no wall-clock in early boot) is well-reasoned.
- **Activation semantics are unusually careful.** The independent adoption of the pinned Tier 3 contract (§Tier 3 stock-KMI fail-closed precondition) closes the activation-matrix gap LLP 0137 names (`llp/0137:471-479`), with matching owner, day-3 target, and the 2026-08-05 cutoff (`llp/0137:414-420`); the mechanical pin gate (acceptance checklist item 9) mirrors 0137's (`llp/0137:929-940`).
- **The near-miss mirror is faithful.** §near-miss and the terminal-outcome table row 2 match LLP 0137's near-miss clause and outcome decision table (`llp/0137:502-534, 1091-1101`) on trigger condition, the three independent fields, the seven-day tail, and display-only-is-outcome-3.
- **The WIP limit and protected host workstream address the real failure mode.** LLP 0058 does describe compositor + Hermes/Fabric as "the first real Expose code" and "the hardest single step" (`llp/0058:93, 123`) sequenced strictly behind phone bring-up ("Each step builds on the previous one," `llp/0058:15`); building the host preflight slice without claiming Steps 3/4 complete (§Governing documents) is the right altitude.
- **Bounded Hermes/Fabric gate** (§Workstream C): outcome 2 (reproducible blocker test + owner + dated follow-up) makes the five person-day cap enforceable rather than aspirational.
- **License-boundary Must item is well-founded.** The repo is top-level MIT (`LICENSE`, `README.md:22`) yet tracks a `GPL-2.0` kernel module (`src/phase0/nothing-builtin-init/modules/expose_sgm_force_regulators.c:1,212`) — the boundary is genuinely unclear today.
- **Reconciliation-at-close list** (§Document reconciliation) and the anti-"apparently current Draft" self-disposition rule are consistent with LLP 0000's living-document doctrine and directly attack the corpus-drift problem the audit quantified.

## Concerns

1. **Severity: Material — the adopted pinned contract text contradicts the near-miss clause this Plan relies on.**
   Evidence: 0138 adopts "the full contract by reference (its complete text, not a summarized subset)" per LLP 0137 (`llp/0137:479-483`) and its own §Tier 3 precondition (lines 52–77). The pinned section contains: "Such runs can never satisfy a D6 outcome" for pre-deliverable Tier 3 runs (`llp/0137:489`), while the near-miss clause in the same pinned section — and 0138's own mirror (lines 79–96: a full-contract run "**does establish** `llp0120_outcome = D6 achieved`") — says exactly such a run establishes the D6 outcome with credit withheld. A pre-hardening run that unexpectedly satisfies the full LLP 0120 contract can be read as either outcome-3-partial (per line 489) or near-miss-provisional (per the clause) — precisely the deadline-pressure ambiguity both documents exist to preempt. The lex-specialis reading (near-miss governs) is plausible but nowhere stated, and pinning freezes the conflict.
   Resolution criterion: before the pin is populated, either LLP 0137's sentence is corrected (e.g. "can never by themselves earn final substrate credit; a run satisfying the full pinned LLP 0120 contract is governed by the near-miss clause") in the revision 0138 pins, or 0138's precondition section adds one explicit precedence sentence stating that the near-miss clause governs outcome recording over the lab-exception's non-credit phrasing.

2. **Severity: Material — non-operator reproduction is required but unstaffed, which can silently foreclose the best outcome.**
   Evidence: The near-miss trigger requires "non-operator reproduction" as part of the full pinned LLP 0120 contract (0138 lines 80–84; `llp/0137:504-508`), and §Terminal outcome requires it for "D6 achieved" (lines 278–280). LLP 0120 explicitly warns about this: "Schedule the non-operator reproduction slot early… If the team cannot staff that slot, record the gap as a D6 blocker rather than silently downgrading the requirement" (`llp/0120:202`). LLP 0137 acknowledges "single-operator governance" (`llp/0137:69-71`); the accountability table (0138 lines 101–107) names only Charlie Cheever. Nothing in 0138 names a reproducer, reserves the slot, or records the staffing gap — so even a perfect run inside the window cannot be recorded as D6 achieved (or trigger the near-miss) as written.
   Resolution criterion: Workstream A or the day-7 deliverables name the non-operator and the reserved reproduction (and near-miss revalidation) slot, or the Plan explicitly records the staffing gap as a known D6 blocker with its consequence for the outcome table.

3. **Severity: Material — the display-experiment budget does not say whether LLP 0137's mandated oracle runs consume slots, leaving the shared arithmetic ambiguous.**
   Evidence: §Experiment budget (lines 243–262): "Before any reset-window phone run, name at most three display experiments in total," with one slot optionally the island spike under dual acceptance. LLP 0137 makes "the instrumented-stockcert oracle's feasibility preflight … the **default first in-window device step**" and names the bus-side observation as a second prioritized native candidate (`llp/0137:976-1041`), while delegating "lane allocation, experiment count, and operator schedule" to LLP 0138 (`llp/0137:1004-1009`). If the two oracle runs occupy slots, at most one actual display-fix attempt (e.g. the built-but-never-run ladder `014`, `docs/d6-fleet/board.md` N-CLEAR row) remains and the island slot arithmetic in lines 259–262 cannot work; if they do not, the "at most three … before any reset-window phone run" cap is not what it appears to say. Under a two-attended-sessions-per-week cap this ambiguity is schedule-determining.
   Resolution criterion: one added sentence classifying oracle/evidence-gathering phone runs (stockcert preflight, bus-side observation) as inside or outside the three-experiment budget, with the resulting count reconciled against LLP 0137's default-first-step mandate and the optional spike slot.

4. **Severity: Material — in the 0138-only activation cell, Active LLP 0016 is left silently contradicting the binding Workstream F posture.**
   Evidence: §Workstream F (lines 508–512) makes "research and developer OS program … not a Supported consumer phone" binding on acceptance. Active LLP 0016 states "Nothing Phone (4a) Pro … is the primary bring-up **and shipping** target" (`llp/0016:30`). When LLP 0137 is accepted, its bundle atomically patches 0016 (`llp/0137:941-953`); when only 0138 is accepted (an activation state 0138 explicitly designs for, lines 45–51, 165–170), the acceptance checklist (lines 677–699) requires a dated note only to LLP 0134 — so an Active decisions log contradicts an Accepted Plan for the whole reset, violating the principle both documents state ("no Active or load-bearing document silently contradicts an Accepted one," `llp/0137:952-953`). 0138's own §Document reconciliation defers the 0016 update to reset close (line 669). The same question applies, more weakly, to Active LLP 0133's trigger posture.
   Resolution criterion: the acceptance checklist adds a dated LLP 0016 posture note (and states a decision about LLP 0133) applicable in every activation state, or the Plan states explicitly why Workstream F's posture does not amend LLP 0016 during the window.

5. **Severity: Minor — "Outcomes required" item 1 retains the too-narrow binary the Plan elsewhere corrects.**
   Evidence: lines 177–180: "record either Expose-native-userspace D6 or the native-only pivot under this Plan," but the corrected §Terminal outcome (lines 282–298) makes all four native LLP 0120 outcomes plus the near-miss provisional row eligible in native-only mode, and even notes "the earlier phrasing … was too narrow and is corrected here" (lines 289–290). Also "as the last table row records" (line 288) is imprecise — native D6 outcomes live in table rows 1–2, and the last row covers only the non-D6 case.
   Resolution criterion: item 1 references the terminal-outcome table and its three fields instead of a binary; the "last table row" phrase is corrected.

6. **Severity: Minor — the day 1–3 gate is overloaded with no stated priority order or dated fallback for Workstream B items 1–11.**
   Evidence: §Schedule days 1–3 (lines 543–556) packs the eleven-item safety gate, the four-person-day Tier 3 deliverable, the current-state page, README reduction, experiment budget, Cargo scaffold, and root verification command into at most three calendar days for one owner with agent support. The design is safe on slip (the write-capable freeze persists, lines 310–312), and item 12 has the 2026-08-05 cutoff with LLP 0137's default consequence (`llp/0137:485-492`) — but items 1–11 have only an aspirational target, and silent slip compresses the phone-experiment window against the 2-sessions/week cap.
   Resolution criterion: the schedule states an explicit priority order among day-1–3 items (what slips first) or moves the non-safety items to days 4–7, and states the consequence if items 1–11 are not landed by a named mid-window date.

7. **Severity: Minor — the "comprising" summary of the pinned contract is lossy on a load-bearing detail.**
   Evidence: line 59–63 summarizes the adopted contract as including "fail-closed abort with a proven pre-module evidence sink" (singular), but the pinned text requires **two independent durable evidence paths** with safe-halt if both fail (`llp/0137:427-434`). Full-text adoption controls, so this is not a normative gap, but a reader executing from 0138's summary would under-build.
   Resolution criterion: the summary says "two independent durable pre-module evidence paths" or drops the enumeration in favor of the reference alone.

8. **Severity: Minor — mandatory ShellCheck across the accreted script corpus is a larger lift than the sentence implies.**
   Evidence: §Workstream D mandatory gate includes "shell syntax and ShellCheck" (line 418); the tree has 187 tracked `.sh` files written without a lint gate. The Plan already invented the right mechanism for exactly this shape of problem — the checked-in link-check allowlist (lines 482–485) — but does not extend it here.
   Resolution criterion: the mandatory gate permits a checked-in per-file baseline/allowlist for legacy scripts (new/changed scripts clean), or the Plan states that full-corpus cleanliness is intended Must work.

## Suggestions

- **Pre-draft the acceptance change now.** LLP 0137 requires its heavy acceptance bundle be pre-drafted as a ready-to-apply diff with a pre-registered empty outcome record (`llp/0137:958-962`). 0138's acceptance change (routing note, pins, tombstone-on-miss, plus any notes added per concern 4) deserves the same treatment; it converts a deadline task into a review task and makes checklist item 9 mechanical.
- **Make the outcome record machine-checkable.** Pre-register `docs/reset-outcome-2026-08-19.md` (or similar) with the three fields and blank run IDs, and have `./dev check` validate its schema. This ties Workstream D to the Plan's central obligation and makes "record exactly one outcome" enforceable rather than exhortative.
- **Combine the near-miss revalidation and the non-operator reproduction.** If the seven-day-tail revalidation run is executed *by* the named non-operator, one attended session satisfies both requirements — valuable under the two-sessions-per-week cap.
- **Define "renders deterministically" as a golden-image hash test** in Workstream C item 4 (versioned scenario fixtures, per-backend hashes), so the "deterministic before Hermes/Fabric" gate has an objective trigger.
- **Name the CI substrate as a day-7 deliverable.** "The workflow runs on every push to `main`" (line 433) implies a provider; whether it is GitHub Actions on the private repo or a self-hosted runner on the Hetzner fleet (LLP 0125/0127) affects the pinned-container requirement and the disclosure posture of Workstream F.
- **Extend the interpretive note for the pinned contract.** Besides "this Decision is operative → this Plan is operative" (lines 64–66), state that references to island/Gate A machinery inside the pinned text are inapplicable in native-only mode; the Gate A-0 determination's content is defined in-section and survives on its own.
- **Fix the checklist punctuation** (items 7 and 8 both end "; and", lines 690–693) — trivial, but this is the checklist an accepting owner executes verbatim.

## Open questions

1. Who is the non-operator reproducer, and on which host/bench per the environment contract in `docs/d6-on-device-shell-demo.md`? (Concern 2 — this needs an answer, not just a clause.)
2. Do the stockcert-oracle preflight and bus-side observation consume display-experiment slots? (Concern 3.)
3. Is the repository public today? LLP 0126 states it is private ("Do not publish this file as-is," `llp/0126:23`) while the README reads as a public pitch; Workstream F's conditional (lines 535–539) branches on the answer, and it determines whether the lab-state separation is immediate Must work.
4. Where does CI execute, and can the "pinned Ubuntu 24.04 container" be the same image as a Hetzner builder environment to avoid maintaining two canonical environments?
5. What are the named candidates for the "smallest proven host scaffolding" default (e.g. winit+wgpu vs. smithay vs. SDL), and does any candidate's license or dependency posture constrain the product-channel Decision?
6. If the product-channel Decision is not Accepted by 2026-08-19, the reset fails on outcome 7 while the Community/developer posture persists — should the Plan state that this failure mode leaves the interim posture binding indefinitely (which appears intended)?
7. Does Active LLP 0133 need a dated authority note in the 0138-only cell, given its trigger posture is only patched by 0137's bundle?
8. `llp/tombstones/` is currently empty — is the Workstream E "Historical" classification expected to produce the first actual tombstone moves during the reset, and does the mechanical link gate treat tombstoned-document links specially?

## Readiness verdict

NOT READY

The Plan's diagnosis, structure, safety content, and activation machinery are strong, and every repository-fact claim I checked was accurate — this is close to acceptance quality for a round-1 draft. But four material concerns remain, each at the exact point where the Plan claims its value (mechanical, contradiction-free recording under deadline pressure): the pinned contract text it adopts contains a sentence that contradicts the shared near-miss clause; the non-operator reproduction that gates both "D6 achieved" and the near-miss is unstaffed under single-operator governance; the experiment-budget arithmetic is ambiguous against LLP 0137's mandated oracle runs; and the 0138-only activation cell leaves Active LLP 0016 silently contradicting the binding product posture. All four have one-to-three-sentence resolutions (one of which must land in the LLP 0137 revision before the pin freezes), so a second round after targeted edits should be able to return READY.

### Orchestrator notes (round 1)

Spot-checks against `b4fa695`:

- **Confirmed:** repo-fact claims (no Rust/Cargo/CI; demo-doc stub; board stale at 2026-05-11; 136/116/69 audit counts; README "first hour"; LLP 0110 nonstandard status; broken `LLP 0099` `@ref` in `scripts/build-nothing-phone-boot-image.sh`); Stage0 runner behaviors in `expose-tool.c` (1024-byte `fgets`, 32-arg truncation, continue-on-failure, unguarded raw-block writes); `llp/0120` line 202 non-operator staffing warning; `llp/0016` "primary bring-up and shipping target"; LLP 0137's oracle default-first-in-window mandate; 187 tracked `.sh` files.
- **Not confirmed (concern 1's central quote):** the sentence "Such runs can never satisfy a D6 outcome" does **not** exist at `llp/0137:489` or anywhere in LLP 0137 at this revision. The pinned "Stock-KMI kernel-module contract" section instead already contains the precedence sentence the concern requests: "Such runs can never earn a **creditable substrate outcome (outcome 1 or 2)**; where a run separately meets the full LLP 0120 contract, its `llp0120_outcome` may still record *D6 achieved* under the near-miss clause" (`llp/0137:505-509`). Residue accepted as real: the loose parenthetical "(attended, non-credit, never satisfying a D6 outcome)" at `llp/0137:1071` (outside the pinned section), and LLP 0138's failure to mirror LLP 0137's freeze-wins harmonization (`llp/0137:513-522`). Concern 1 is treated as Material for that narrower reason.
- Concerns 2, 3, and 4 verified accurate as cited.

Disposition: revision 2 addresses concerns 1 (as narrowed), 2, 3, 4, minors 5–8, and the actionable suggestions. Status left `Draft` per the skill's convergence rule (transition to `Review` happens only at convergence); a `Revised` field is added instead, with the disposition recorded here.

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
