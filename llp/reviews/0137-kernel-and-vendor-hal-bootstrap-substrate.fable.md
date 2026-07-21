# Reviews of LLP 0137 — Claude (Fable) family

Review artifacts per LLP 0001 / llp-super-refine. Each round section preserves the received review verbatim; orchestrator notes appear outside the verbatim body.

## Round 1 — 2026-07-20

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose agent, model `claude-fable-5`), spawned from a Claude Code session running the `llp-super-refine` skill; session-inherited reasoning effort
- **Date:** 2026-07-20
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` as of 2026-07-20 (initial draft, untracked in git; Date 2026-07-20, no Revised field)
- **Redaction:** none — the reviewer read the repository directly; nothing was sent outside the local machine
- **Method:** fresh-context subagent instructed to read LLP 0137 in full plus governing/referenced LLPs and evidence docs, answer the LLP 0001 standard review questions, and return a structured review with an explicit READY / NOT READY verdict. The reviewer was not shown any other round-1 review.

### Verbatim review

All three verification agents have reported and I've independently checked the display-path evidence and N-CLEAR lane state. Here is the complete review.

---

# Review: LLP 0137 — Kernel and Vendor HAL Bootstrap Substrate (Decision, Draft)

Reviewer: independent review agent (Claude). Date: 2026-07-20. Documents verified against their actual text: LLP 0001, 0002, 0011, 0016, 0039, 0059, 0089, 0091, 0104, 0117, 0118, 0120, 0122, 0133, 0134, 0136, 0138, `docs/nothing-phone-4a-pro-display-path-decision.md`, `docs/d6-fleet/lanes/n-clear.md`.

## 1. Overall assessment

This is a good and overdue document. The core move — explicitly separating "product architecture" from "bootstrap substrate," and admitting in writing that the working Nothing path already runs on an Android common kernel with stock-KMI vendor modules — is honest and correct. The Context section's claim that "continuing to describe the architecture as mainline-only while relying on GKI and stock vendor modules makes it impossible to tell which dependencies are deliberate, temporary, shippable, or accidental" is accurate: I verified that LLP 0002 ("mainline Linux... Not the Android-patched kernel") and LLP 0016 ("mainline Linux, not... Android's long-lived kernel fork") both state a position the repo's actual boot images have not satisfied since at least April. The tiered substrate ladder, the per-device/per-subsystem declaration rule, the island admission test, and the isolation contract are all well-designed, and the flattened-buffer display contract is exactly the right size of carve-out — mechanism without policy.

The document is also unusually honest about its own weakest joints: it admits LLP 0136's conjunctive evidence gate "has not strictly fired," admits it is replacing an evidence gate with a calendar timebox for opportunity-cost reasons, and admits the native-budget prerequisite for the first spike is being satisfied retroactively by prior work rather than by a written stop condition. That candor is a strength, but candor about a shortcut does not fully discharge it — three of my material concerns live in exactly these joints.

My main reservations are: (1) the Relationship section reconciles 0002/0016/0039 but does not acknowledge that LLP 0059 explicitly *rejected* GKI-style kernels for Expose, which is the most directly contradicted prior text; (2) the compliance bar for counting a "compliant isolated-compatibility D6" (enforced kernel isolation or broker, shared conformance suite, measured budgets) looks very hard to satisfy inside a five-person-day spike plus a thirty-day window that also contains 0138's entire host-slice workstream — which quietly biases the gate toward outcome 3 without saying so; and (3) the paraphrase of LLP 0133's reopening triggers softens the actual text in a direction that favors the proposal. All three are fixable with modest edits. The decision structure itself — dual-acceptance gate, dated pivot, four-outcome closure aligned with LLP 0120's actual "Done When" list — checks out against the referenced documents and against LLP 0138, which is genuinely consistent with 0137 on every cross-reference I tested.

## 2. Strengths

- **The factual premise is verified.** The display-path doc confirms everything 0137's Context asserts: the 170-module stock-KMI closure exposes DRM/KMS and the corrected RM69260 panel (lines 11, 1342); the fbcon/VT/DRM-fbdev config "fail[s] KMI symbol-version checks" (lines 95, 177), and 0137 is careful to say this "does not prove that every more-native configuration must do so"; generic KMS atomic commits return 0 and latch while `num_bl_frames=0`, `VSYNC=0`, and the panel stays dark — i.e., "stable scanout still appears to require policy normally supplied by Qualcomm's SDM userspace" is a fair reading of the evidence. LLP 0122 (§D1a/D1b) independently confirms the stock-KMI/166-vs-170-module symbol facts.
- **Terminology section (§Terminology).** The firmware-vs-running-vendor-HAL distinction, and the explicit statement that a "mainline-friendly target" label "does not claim that it has cleared Expose's Reference or Supported device bars," pre-empt two classic equivocations. The demand that the repo "classify them separately rather than calling both simply 'blobs'" (§Permitted substrate tiers) is a real improvement over LLP 0039's undifferentiated "firmware blobs as a separate compromise."
- **The eligibility table (§Permitted substrate tiers) is a ceiling, not an authorization**, with per-device promotion Decisions required — this correctly preserves LLP 0089's "Reference: native-only for critical subsystems" (0089 §Recommended boundary #4) by keeping Tier 4 outside the Reference and Supported ceilings.
- **The flattened-buffer contract (§Interface and isolation contract)** is the strongest part of the design. LLP 0089 says compositor rendering, display timing policy, and input must never be compat-owned ("If a device requires compat for these to function, it does not fit Expose's architecture"). 0137's island receives "one final, flattened buffer already composited by Expose," may not receive layer trees, app buffers, input, or semantic state, and Expose retains mode/refresh/timing policy. This threads 0089's needle about as well as it can be threaded, and 0137 explicitly says broader display ownership "would require a Decision explicitly superseding LLP 0089" (§Relationship).
- **The Tier 3 contract (§Stock-KMI kernel-module contract)** honestly states that kernel-context vendor code "cannot be protected by a userspace sandbox" and demands manifests, fail-closed identity checks, taint recording, and an owner. This is more rigorous than anything currently governing the modules the project is *already* running.
- **Dual-acceptance mechanics are coherent.** I cross-checked every 0137↔0138 interlock: the 2026-07-27 acceptance deadline, the non-resetting 2026-08-19 window, "If LLP 0138 is Accepted but this Decision is not, LLP 0138's native-only closure rules govern" (0137 §Dated closure) matches 0138's "Under LLP 0137's dual-acceptance gate, no vendor-island userspace code is authorized" (0138 §Activation), and the outcome taxonomies map cleanly onto LLP 0120's four "Done When" outcomes, which 0137/0138 characterize accurately.
- **Draft self-limitation.** "While this Decision is `Draft` or `Review`, this section authorizes no vendor-island userspace execution and triggers no pivot by itself... This Draft cannot make its own non-acceptance binding" (§Dated closure) — a correct and unusual piece of process hygiene.
- **Option D's expected-value framing** ("A final bounded attempt has positive expected value; an unbounded attempt does not") is the right decision logic, and the evidence base supports it: the N-CLEAR lane shows the last phone run was 2026-05-04, fix artifact `014` was built and never run, and the lane has been stalled for ~2.5 months. Opportunity cost is real, and 0137 is right that it now belongs in the decision.

## 3. Concerns

### C1. LLP 0059's explicit rejection of GKI is not reconciled — **material**

Evidence: 0059 §"Kernel strategy: per-SoC-family, not unified" states: "The original draft proposed a GKI-style unified kernel at scale. On reflection, this is likely wrong for Expose's situation... Expose does not have the uncooperative-OEM problem — it controls its own kernel... Recommended: per-SoC-family kernels." 0137's Relationship section cites 0059 only for its "targeted, per-subsystem compatibility model" and reconciles the GKI question only against 0039 (which, I verified, never mentions GKI at all). So the one prior document that explicitly considered and rejected GKI is the one whose kernel-strategy text goes unaddressed. The contradiction is arguably shallow — 0059 rejected GKI as a *unified scale strategy*, while 0137 admits it as a *per-device bootstrap tier* — but a Decision whose title is "Kernel and Vendor HAL Bootstrap Substrate" must say that explicitly rather than leaving the strongest contrary text uncited.

Resolution: add one sentence to the 0059 bullet in §Relationship (and ideally §Context) acknowledging 0059's per-SoC-family-not-GKI recommendation and stating that Tier 2/3 GKI use is a per-device bootstrap exception that does not reinstate a unified-GKI platform strategy.

### C2. Outcome-2 compliance bar vs. the five-person-day spike is a feasibility mismatch that biases the gate — **material**

Evidence: §Dated closure counts outcome 2 "only if the declared dependency set, **enforced** isolation, flattened-buffer boundary, real non-vendor implementation, shared conformance suite, and predeclared resource budgets are **already satisfied and measured**," while §Interface and isolation contract requires "kernel isolation controls or a mediating broker" where "declaration alone is insufficient." Meanwhile the spike is capped at five person-days, one of at most three total display experiments (0138 §Experiment budget), inside a thirty-day window whose other Must workstream is building the very host slice that would supply the "real non-vendor implementation" (0138 Workstream C), under a two-attended-sessions-per-week operator cap (0138 accountability table), for a program whose last phone run was 2026-05-04. Building an enforced broker/namespace/seccomp grant system plus a shared conformance suite plus a measured spike in that envelope is very optimistic. The practical effect is that outcome 2 is nearly unreachable and outcome 3 (pivot) is the quiet default. That may even be the intended revealed preference — but a Decision should say so rather than encode it structurally.

Resolution: either (a) predefine a named *minimum viable enforcement profile* for the first spike (e.g., dedicated uid, mount/pid/net namespaces, seccomp allowlist, device-node and sysfs-path allowlist; full broker deferred to any second admission) and state that this profile satisfies "enforced isolation" for outcome-2 counting; or (b) explicitly acknowledge in §Dated closure that outcome 2 is expected to be hard to reach in-window and that outcome 3 is the anticipated default, so the gate's realism is on the record.

### C3. The paraphrase of LLP 0133's reopening triggers is softened in the proposal's favor — **material**

Evidence: 0137 §Context: 0133 "says that runtime HAL reuse deserves a dedicated Decision if a hard D6 deadline arrives, the learning workstreams exhaust their useful candidates, or a clean isolation mechanism becomes plausible." 0133's actual triggers (§"Why we don't just run the vendor HAL") are stricter: a hard deadline "**that the learning path cannot meet**, and a runtime-HAL fallback is **the difference between shipping and not**"; workstreams that "exhaust their candidate lists **without producing a working keyboard replay on either phone family**"; an isolation mechanism that keeps a vendor daemon "**not part of Expose proper**." 0137 then supplies its own deadline (2026-08-19) — so the softened first trigger is satisfied by a date this very document creates. To 0137's credit, it separately admits it is "deliberately replac[ing] the undated evidence-only gate with a calendar timebox," but that admission is made about LLP 0136, not about 0133, and the 0133 paraphrase as written overstates how close the prior text comes to authorizing this move. The same applies to admission-test item 3's escape hatch ("or a prior body of native experiments is explicitly accepted as satisfying that condition"), which §Dated closure immediately invokes: a written stop condition that is waived on first use is not doing the work the admission test claims.

Resolution: quote or paraphrase 0133's triggers with their qualifiers intact, and state plainly that none of 0133's triggers has strictly fired either — the same honest framing already used for 0136 — with the calendar timebox owned as this Decision's contribution. For item 3, either write the retroactive native-budget acceptance as a one-time, named waiver ("first display spike only, never again invocable") in the admission-test text itself, or require the spike packet to enumerate which prior experiments (by run ID, from the display-path doc) constitute the satisfied budget.

### C4. "LLP 0120's D6 contract... remain[s] unchanged" undersells a real reinterpretation — **minor**

Evidence: 0120's D6 requires Expose-controlled code, Expose-built kernel, Expose-owned PID 1, and no `execve` of stock `/init`; its display Path B covers stock kernel modules and "userspace-provided setup" only as an abstract category — 0120 never contemplates a running vendor userspace executable during the demo session. Counting a vendor-island D6 as "D6 achieved" (0138's disposition table does this "with the compatibility dependency stated prominently") does not violate 0120's letter but extends its spirit. 0137 §Relationship flatly says 0120 is "unchanged."

Resolution: change the 0120 bullet to say the D6 contract and outcomes are unchanged *and* that a compliant island result satisfies 0120's letter (Expose PID 1 spawns the island; no stock `/init`) with the dependency stated prominently, per 0138's table — i.e., name the reinterpretation instead of denying it.

### C5. Open question 2 ignores that LLP 0117 already partially answers it — **minor**

Evidence: 0137 Open question 2 asks "Which host/mainline hardware target should become product schedule-driving if the 2026-08-19 gate produces a pivot?" as if from scratch. 0117 already evaluated this space: OnePlus 6T is "probably the most mature Linux-mobile phone in existence" but "a bench device, not a target"; Fairphone 5 is "the leading candidate for a planned second Qualcomm device"; Sony Open Devices is the only candidate that could "replace" Nothing, gated on the post-unlock camera penalty. 0138 (day 7) requires naming a provisional fallback; the person doing that will need 0117, and 0137 should route them there. Note also that a non-Qualcomm mainline-friendly pivot would contradict more of LLP 0091 than 0137's Relationship bullet admits (0091: Qualcomm-first is "the only credible way to produce a strong first phone"; letting research devices drive architecture is a named "dangerous distraction") — a Qualcomm mainline-friendly target (Fairphone 5 / SDM845-class bench) is the pivot that stays consistent with 0091.

Resolution: cite 0117 in Open question 2 and note that Qualcomm mainline-friendly candidates minimize the 0091 contradiction.

### C6. Tier ordering conflates architectural distance with risk — **minor**

Evidence: §Permitted substrate tiers orders Tier 3 (vendor code in kernel context, unsandboxable, ~170 modules on the current path) below Tier 4 (one sandboxed userspace executable). By security exposure the ordering is arguably inverted: a digest-pinned vendor executable in a locked-down namespace is a smaller trusted-computing-base delta than 170 stock kernel modules. The document knows this ("Tier 3 code executes in kernel context and cannot be protected by a userspace sandbox") but the table still invites reading tier number as risk rank — e.g., Supported devices may use Tier 3 but never Tier 4, which is defensible on entanglement/update-matrix grounds but not on attack-surface grounds.

Resolution: add one sentence stating that tiers rank Android-architecture entanglement, not security exposure, and that Tier 3's kernel-context risk can exceed Tier 4's — so the Supported-device Tier 3 ceiling rests on maintainability/identity grounds, which the promotion Decision must argue explicitly.

### C7. No blocking concerns on safety or truthfulness

I looked for, and did not find: unverified factual claims about the referenced documents (every checked citation is accurate or conservatively stated, with the C3/C4 shading noted above); safety regressions (0134's serial-pinning, destructive-write, attended-operation rules are preserved by reference in both documents, and 0138 adds a write-capable-payload freeze); or provenance violations (§Replacement and shipping rules correctly restates LLP 0118 §3.5's never-commit / local-evidence-bundle rules, which I verified).

## 4. Suggestions

- **Make the spike an oracle first, a backend second.** The single highest-value output of running the vendor SDM component is not scanout — it is the *ordered ioctl/register/property trace* of whatever side effect arms frame-done/retire progression, which the display doc shows is the one missing latch (accepted commits, engines on, vblank IRQs firing, `num_bl_frames=0`). Add to the spike's predeclared success criteria: capture the full syscall/DRM trace of the vendor component under instrumentation, so that even a "successful" island immediately feeds the native replacement and becomes self-eliminating. This also unifies the spike with 0133's trace-oracle philosophy instead of standing apart from it.
- **Consider an even smaller island contract than flattened-buffer submission:** panel/video *kickoff arming only*, after which Expose's already-accepted native atomic commits drive scanout. The evidence shows native commits latch fine; the missing piece may be a one-time arming sequence. A "run once at display bring-up, then exit" vendor process is easier to sandbox, budget, and remove than a resident buffer-submission daemon, and trivially cannot own timing policy.
- **Name the bus-side observation explicitly as a competing use of one experiment slot.** 0136's third conjunct (MIPI DSI / panel power-rail observation) is the one avenue that would answer whether video data ever reaches the panel — which determines whether the blocker is even in userspace at all (vs. TrustZone/hw-fence/Cesta SCC state). 0137 should say whether one of 0138's three slots is expected to go there, since a bus-side negative ("panel receives frames, stays dark") would disprove the island hypothesis for free.
- **Record the review pathway.** LLP 0001 exempts Decisions from multi-model review, but 0137 revises the stated position of an RFC (0002). A sentence committing this Decision to the full LLP 0001 review loop despite the exemption (which this artifact suggests is already happening) closes an otherwise arguable process gap cheaply.
- **Housekeeping:** LLP 0004 and 0011 appear in Related; 0011 is discussed but 0004 is never mentioned in the body — either cite it (its principles are relevant to the substrate-independence section) or drop it. Also consider adding `docs/d6-fleet/lanes/n-clear.md` to Related, since the errno=13 state it records is the concrete gate the whole document orbits.

## 5. Open questions

1. Where is the blocker, physically? Is the missing frame-done/retire latch in userspace-reachable state at all, or in TrustZone/hypervisor-mediated state (hw-fence, Cesta SCC) that a vendor userspace island also cannot arm without additional firmware interfaces? (A bus-side observation largely answers this; see Suggestions.)
2. What is the minimum enforcement profile that counts as "enforced isolation" for the first spike (C2), and can it be built in the window alongside Workstream C?
3. Which named vendor component is the spike candidate — a full SDM/composer HAL process, or a smaller extracted executable path — and does its dependency closure actually fit "one hardware-specific vendor executable plus its dependency-closed library set"? (No candidate is named anywhere; admission test item 2 requires one.)
4. If the pivot fires, is the mainline-friendly target required to stay Qualcomm (minimizing the 0091 contradiction and preserving the QRTR/QMI telephony thesis), or is that constraint deliberately released? 0137's 0091 bullet is silent on this.
5. What does the shared conformance suite concretely test for a contract as thin as "initialize panel, submit one flattened buffer" — and who owns writing it, given 0138 assigns no owner for island-side work?
6. Does running extracted proprietary vendor userspace binaries in a modified environment raise any rights question *beyond* redistribution (which open question 5 in 0137 covers) — e.g., firmware EULA terms — and does LLP 0118's local-only rule fully cover the island's build artifacts (patched loaders, wrapper libs derived from tainted analysis)?
7. When outcome 3 fires, what happens to LLP 0136 (whose entire launch thesis is Nothing-family-first) — Tombstoned, or revised to a research charter? §Relationship covers 0136's gate but not its disposition.

## 6. Readiness verdict

VERDICT: NOT READY

The proposal's direction is right, its factual grounding checks out against the underlying evidence, its safety and provenance posture is sound, and its decision structure is coherent with LLP 0120/0138. But three material concerns remain unresolved: the one prior document that explicitly rejected GKI (LLP 0059) is not reconciled by the section whose job is reconciliation (C1); the outcome-2 compliance bar is structurally unreachable within the declared budgets without a defined minimum enforcement profile, which silently predetermines the gate (C2); and the characterization of LLP 0133's triggers, plus the self-waiving native-budget prerequisite, shade the prior guidance in the proposal's favor rather than owning the calendar timebox as squarely as the 0136 discussion does (C3). All three are resolvable with targeted edits — no restructuring is needed — after which I would expect this document to be READY.

### Orchestrator verification notes (round 1)

Spot-checks performed by the orchestrating session against the repository, independent of the reviewer:

- LLP 0002 line 57 states "mainline Linux, with minimal device-specific patches" and rejects "the Android-patched kernel" — matches the reviewer's and 0137's characterization. ✔
- LLP 0016 §"Kernel foundation: mainline Linux" records mainline-not-Android-fork as the working decision. ✔
- LLP 0039 §"Out-of-tree proprietary kernel modules are a bad fit" warns against depending on proprietary out-of-tree modules and prefers upstreamable work; the reviewer's claim that 0039 never mentions GKI was checked by grep (no "GKI" occurrences). ✔
- LLP 0133 line 158 gives the hard-deadline trigger with the qualifiers the reviewer quotes ("that the learning path cannot meet, and a runtime-HAL fallback is the difference between shipping and not"). ✔ — supports concern C3.
- LLP 0136 line ~700 gives the conjunctive display gate (source-informed SDM tests, trace-oracle replay, bus-side observation) as 0137 describes. ✔
- LLP 0089 records "Reference: native-only for critical subsystems" and the never-compat list. ✔
- LLP 0059 (plan) — concern C1's quoted §"Kernel strategy: per-SoC-family, not unified" text was verified present in `llp/0059-broad-device-support-strategy.plan.md`. ✔
- Display-path doc confirms RM69260 panel selection, accepted TEST_ONLY and real atomic commits, and the fbcon/VT KMI symbol-compatibility failure. ✔

No decisive factual claim in the review was found to be incorrect.

## Round 2 — 2026-07-20

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose agent, model `claude-fable-5`), new context (not resumed from round 1), spawned from the same orchestrating `llp-super-refine` session; session-inherited reasoning effort
- **Date:** 2026-07-20
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r2 (Revised 2026-07-20, revision history entry "2026-07-20 (r2)")
- **Redaction:** none — repository read directly; nothing sent off-machine
- **Method:** same brief as round 1, plus an explicit independence rule forbidding reading `llp/reviews/0137-*`. The reviewer was not shown round 1's findings or the round-1 Codex review.

### Verbatim review

All verification reports are in. Here is the complete review.

---

# Independent Review: LLP 0137 (r2) — Kernel and Vendor HAL Bootstrap Substrate

Reviewer note on method: I read the full r2 text of `/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` and verified its load-bearing claims against the actual text of LLPs 0001, 0002, 0004, 0011, 0016, 0039, 0059, 0089, 0091, 0104, 0114, 0117, 0118, 0120, 0122, 0133, 0134, 0136, 0138, `docs/nothing-phone-4a-pro-display-path-decision.md`, `docs/d6-fleet/lanes/n-clear.md`, and the implementation artifacts `src/phase0/nothing-builtin-init/expose-init.c`, `scripts/build-nothing-phone-source-kernel-boot-probe.sh`, and `scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh`. I did not read anything under `llp/reviews/0137-*`.

## 1. Overall assessment

This is a good decision document about a real problem, and the problem statement is exactly right: the repository has been describing itself as mainline-only while the working Nothing path runs a source-built Android common kernel with stock-KMI vendor modules, and that gap "makes it impossible to tell which dependencies are deliberate, temporary, shippable, or accidental" (Context). Naming the substrate explicitly, tiering it, and bounding vendor reuse behind staged admission gates is the correct move, and Option C is the right choice among the four options considered. The document is unusually honest for its genre — it admits that LLP 0133's triggers have not strictly fired and that it is substituting a calendar timebox for the prior undated gates ("That substitution is this Decision's own contribution and responsibility," Context), it admits the tier ordering does not track security risk (Permitted substrate tiers), it names its own implementation gaps (Stock-KMI kernel-module contract), and it states on the record that outcome 3 is the anticipated default (Dated closure and pivot gate). That kind of self-honesty is rare and valuable.

My verification found the document's citations to be overwhelmingly accurate. The three code-level claims are all true: the stage0 module loader in `expose-init.c` (`load_stage0_vendor_modules`, ~line 2635) logs and counts failures and continues boot; the initramfs builder emits "WARN: skipping missing vendor module" and proceeds (`build-nothing-phone-builtin-initramfs-boot-probe.sh`, ~line 974); and both build scripts default `DISABLE_MODULE_SIG_PROTECT=1` even though LLP 0114's `bootimg-stockcert-001` proved the protected stock-certificate path works. The characterizations of LLPs 0039, 0059's GKI rejection, 0089's "Reference: native-only for critical subsystems," 0091, 0114, 0117, 0118, 0120's D6 definition and four terminal outcomes, 0133's three triggers, 0136's conjunctive gate, and the display-path decision document all check out against source text.

The two things that keep this from being ready are not citation errors but coherence and decision-quality gaps at the seam with LLP 0138. First, 0137 makes the Tier 3 fail-closed contract "a precondition for recording either D6 success outcome" and says "LLP 0138 must assign this work an owner and a dated deliverable" — but LLP 0138 as drafted contains no such assignment: its only mention of stock-KMI modules is one activation-context sentence (line 48), its Workstream B safety gate covers the Stage0 recipe/payload runner (parser, raw-block writes), not module-load manifest verification or fail-closed abort, and its Must list and acceptance checklist do not include this work. Since the two documents are designed to be co-accepted by 2026-07-27, this is a hole in the co-acceptance package. Second, the fail-closed precondition as written can convert a genuine native display success into a forced, "immediate and unconditional" pivot on process grounds, with no stated handling for that case. Both are cheaply fixable.

## 2. Strengths

- **The taxonomy is genuinely useful.** The Terminology section's distinction between "Expose-native-userspace" and "portable-native" — Expose-owned userspace driving a pinned vendor kernel ABI counts as the former but not the latter — resolves a classification ambiguity that would otherwise be exploited later. Similarly, the firmware-vs-running-vendor-daemon distinction (Native backend; Permitted substrate tiers) matches LLP 0039's actual analysis rather than collapsing everything into "blobs."
- **The tier-order risk caveat is correct and important.** The explicit statement that tier order ranks entanglement, not security exposure, and that Tier 3 kernel-context vendor code "can exceed" a digest-pinned Tier 4 sandboxed executable in attack-surface delta (Permitted substrate tiers) prevents the most likely future misreading of the table.
- **Staged gates A/B/C fix a real circularity.** A conformance requirement on an implementation that does not yet exist cannot gate the authorization to build it; the split (Vendor-island admission gates) is the right structure, and "dependency reconnaissance... cannot receive schedule credit as a D6 path" (Gate A item 2) is a sharp, enforceable line.
- **The display authority matrix is the best section in the document.** Assigning ownership "operation by operation, not by slogan," with the island confined to panel-init/power/backlight/fence mechanism-policy below the flattened-buffer contract, and naming this plainly as "a limited bootstrap exception to LLP 0089's recommended native-only Reference posture" — verified against 0089's actual "Reference: native-only for critical subsystems" recommendation — is exactly how to prevent island creep. The one-shot init-and-handoff preference and the oracle requirement (any vendor execution must produce an ordered syscall/ioctl/property/fence trace feeding LLP 0133's trace-oracle workstream) make even a failed spike produce durable value.
- **Implementation honesty.** The Stock-KMI kernel-module contract section names the three current gaps (continue-on-failure loader, warn-on-missing closure, signing disabled by default), and all three are verifiably true in the code. Documents that admit their own repo does not meet their contract are the ones that get complied with.
- **The activation matrix and LLP 0120 pinning requirement** (Dated closure and pivot gate) close two loopholes reviewers usually find later: partial-acceptance ambiguity, and a Draft dependency (0120's D6 definition) drifting under the documents bound to it.
- **The outcome-realism statement** — "outcome 3 is the anticipated default... That expectation is on the record so the gate cannot be read as neutrally balanced when it is not" — is a model of honest decision documentation.
- **Provenance sharpening** (Replacement and shipping rules): making tainted-analysis locality unconditional ("redistribution rights to a binary never launder analysis derived from it") is a correct strengthening of LLP 0118, which implements this structurally but never states the maxim.

## 3. Concerns

**C1. The Tier 3 fail-closed precondition has no handling for "display works, tooling doesn't" — severity: material (decision quality).**
Evidence: "Bringing the load path up to this contract... is a precondition for recording either D6 success outcome" (Stock-KMI kernel-module contract), combined with outcome 3's consequence: "Remove Nothing from the product critical path and make host execution schedule-driving immediately and unconditionally" and the demotion to "at most two attended operator sessions per month" (Dated closure and pivot gate). If the RM69260 panel lights up on, say, 2026-08-15 via a fully native-userspace path, but the manifest-verification/fail-closed/signing work (a nontrivial engineering item touching `expose-init.c` and two build scripts) is not finished by 2026-08-19, the document forces outcome 3 — a hard pivot away from a device that just demonstrated the thing the whole window existed to find. The only escape is "a superseding Decision accepted by the project owner," in tension with "'One more probe' is not grounds for extension." Integrity-gating success claims is defensible; leaving the near-miss case entirely to an undefined superseding Decision is not, because it makes the most valuable possible result the one with the least-defined disposition.
Resolution criteria: add one explicit clause covering this case — e.g., a technical display success achieved without the completed fail-closed contract is recorded as LLP 0120's "intentionally descoped partial demo" (or an explicitly named provisional state) with a short, dated completion gate for the contract work (for example, 7 calendar days), after which it either converts to outcome 1/2 or falls to outcome 3. The clause must be written now so it is not negotiated under deadline pressure.

**C2. LLP 0138 does not contain the owner/dated-deliverable assignment 0137 requires of it — severity: material (cross-document coherence).**
Evidence: 0137 says "LLP 0138 must assign this work an owner and a dated deliverable" (Stock-KMI kernel-module contract). I searched LLP 0138 for this: its sole stock-KMI mention is line 48 (activation context); Workstream B ("Make privileged Stage0 execution fail safely") is entirely about the recipe/payload runner — parser truncation, raw-block preimage/postimage hashes, bundle manifests — not module-load manifest verification, fail-closed module abort, or `MODULE_SIG_PROTECT` restoration; the Must list, seven required outcomes, schedule, and acceptance checklist never mention the Tier 3 precondition work. Both documents are same-day drafts intended for co-acceptance by 2026-07-27, so 0137 is currently conditioning its own success-recording rule on an assignment that its partner document does not make. 0137's own open question 5 shows awareness of a sibling gap ("LLP 0138 assigns no island-side owner") for the conformance suite, which is likewise unassigned.
Resolution criteria: either (a) LLP 0138 is revised before co-acceptance to add the Tier 3 fail-closed work (and the island conformance-suite ownership) as a Must deliverable with an owner and date — the acceptance-checklist mechanism in 0138 is the natural anchor — or (b) 0137 carries the assignment itself (it already names the deliverable precisely) and drops the delegation sentence. Either fix resolves this; the current split resolves nothing.

**C3. LLP 0002 is characterized as an "Accepted-direction RFC" but its Status is Draft — severity: minor (accuracy/framing).**
Evidence: 0137's Scope and document type section justifies its voluntary full-review loop on the grounds that it "revises the stated position of an Accepted-direction RFC (LLP 0002)." LLP 0002's metadata reads "**Status:** Draft" (line 4). LLP 0138's own audit corroborates the broader picture: "All 69 RFCs were Draft." The mainline-Linux position 0137 revises is genuinely load-bearing — it is recorded in the Active LLP 0016 ("Kernel foundation: mainline Linux," line 108) — so the review loop is still warranted, but the justification cites the wrong document's authority. "Accepted-direction" reads as an evasion of the fact that the architecture RFC was never accepted.
Resolution criteria: reword to ground the review-loop justification in what is actually true — this Decision revises a position recorded in the Active LLP 0016 and in the Draft-but-load-bearing LLP 0002 — and drop "Accepted-direction."

**C4. LLP 0059's per-subsystem compat model is cited as adopted machinery when 0059 frames it as unadopted — severity: minor (accuracy).**
Evidence: 0137's Relationship section says "this uses its targeted, per-subsystem compatibility model." In LLP 0059 that model appears under "Per-Subsystem Compat Bridge Architecture (Possible Future Approach)" (line 161), with "this document does **not** adopt a compat-first device strategy" (line 186) and a note that such a layer "would warrant its own architectural RFC" (line 15). 0137's scope section partially reconciles this (a standing island framework requires an RFC; the single spike is a Decision), but the Relationship bullet never acknowledges that 0059 called for an RFC, nor that the model it "uses" was explicitly conditional.
Resolution criteria: revise the 0059 bullet to say the Decision borrows 0059's *vocabulary and conditional model* for one bounded spike, note 0059's own statement that a general compat layer warrants an RFC, and point at the scope section's existing RFC requirement for any promotion. One sentence fixes it.

**C5. Everyone in the accountability structure is the same person, and the precondition work adds unbudgeted load — severity: minor (feasibility; mitigated by the document's own realism statement).**
Evidence: LLP 0138's ownership table assigns all four accountability rows to Charlie Cheever, with a two-attended-sessions-per-week cap; 0137 adds the Tier 3 fail-closed engineering (C1/C2), a five-person-day spike with a Gate C bar that includes a shared conformance suite and measured budgets, and Gate A's candidate-capsule enumeration — all inside a thirty-day window shared with the host slice, Stage0 safety, and CI work. The document already concedes this is "expected to be difficult, and outcome 3 is the anticipated default," which is the honest mitigation; the residual concern is only that the precondition work (C1/C2) is *outside* every stated budget rather than merely difficult within one.
Resolution criteria: give the fail-closed precondition its own person-day estimate and calendar slot when C2 is resolved; no other change needed.

**C6. The 0133 exhaustion-trigger paraphrase silently generalizes "keyboard replay" to "replay" — severity: minor (precision).**
Evidence: LLP 0133 trigger 1 reads "without producing a working **keyboard** replay on either phone family" (line 157) — it was written about the USB/D4 problem. 0137's Context paraphrases it as "without producing a working replay on either phone family" and applies it to display. Since 0137 concedes the trigger has not fired anyway, nothing turns on this today, but a precise restatement costs nothing and prevents a future reader from thinking 0133 had already defined a display-exhaustion trigger.
Resolution criteria: restore the word "keyboard" (or add "(written for the USB workstreams)") in the Context paraphrase.

No blocking concerns. I found no misrepresentation of the display evidence: `docs/nothing-phone-4a-pro-display-path-decision.md` confirms the stock 170-module closure loads `msm_drm` and drives the RM69260 tuple, the fbcon/VT config broke four modules on symbol versions, generic KMS commits are accepted while stock SDM/HWC activity remains unreproduced, and the document contains abundant run IDs (024 through 156, plus full `bootimg-*` artifact IDs) sufficient for Gate A's waiver-enumeration requirement.

## 4. Suggestions

Non-blocking improvements:

- **Make the bus-side observation a required predecessor of the spike, not a weighed option.** The document already notes that a bus-side negative "would disprove the island hypothesis before any vendor code runs" (Dated closure and pivot gate). That is the cheapest possible falsifier of the entire vendor-island premise, and it also bears directly on open question 2 (TrustZone/hw-fence reachability — if the latch is hypervisor-mediated, the island cannot arm it either and the spike is wasted). Ordering it first converts a "should be weighed" into a five-person-day insurance policy.
- **Flip `DISABLE_MODULE_SIG_PROTECT` to default 0 now.** LLP 0114's `bootimg-stockcert-001` already proved the protected path boots with `sig_ok=1` on 89 stock modules. This is the cheapest item in the fail-closed precondition list and requires no review cycle — change the default in `scripts/build-nothing-phone-source-kernel-boot-probe.sh:312` and `scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh:492`, keeping the opt-out for the diagnostic silver lane.
- **Run the spike as spike-and-oracle in one session.** The Oracle requirement already mandates trace capture; make the mechanics concrete: execute the one-shot vendor component under strace/eBPF from the first attended run, so even a failed spike discharges part of LLP 0133's trace-oracle workstream and part of LLP 0136's gate. This raises the expected value of the five person-days regardless of outcome.
- **Prefer a DRM lease over full-master handoff in the one-shot design.** The authority matrix already mentions "granting a bounded DRM lease to the island" — for the resident-island fallback, a lease scoped to the specific connector/CRTC/plane objects is a kernel-enforced instantiation of the authority matrix, strictly stronger than namespace/seccomp confinement for the DRM boundary specifically. Worth naming as the preferred mechanism.
- **Add a small "definition of done" for the exit record.** The Replacement and shipping rules list the exit-record fields; stating where exit records live (one file per exception, path convention) would make the "the repository tells the truth" benefit auditable by grep rather than by promise.
- **Novel, slightly non-standard idea — a "substrate ledger" checked in CI.** Since LLP 0138 is building a `./dev check` spine anyway, add a machine-readable per-device substrate declaration (device, subsystem, tier, artifact digests, exception status) that the manifest checks validate against the actual initramfs module list. This turns 0137's central promise — no undeclared vendor dependencies — from a documentation norm into a failing check, and it is nearly free given Workstream D's existing manifest-determinism gate.
- **Novel idea for the pivot branch:** if outcome 3 fires, consider making the "mainline-friendly physical target" Decision default to *acquiring the Fairphone 5 immediately in parallel* (LLP 0117's leading second-device candidate) rather than deciding by 2026-08-26 whether to acquire — hardware lead time is the long pole, and a device in a drawer costs less than a week of window lost to shipping delays if the Decision lands that way.

## 5. Open questions

The document's own seven open questions are good; the following need answers to refine the Decision itself:

1. What is recorded on 2026-08-19 if a native display success exists but the Tier 3 fail-closed contract is incomplete (C1)? Who decides, and within what dated bound?
2. Who owns the Tier 3 fail-closed deliverable and by what date, given LLP 0138 currently assigns it to no one (C2)? And who writes the shared conformance suite (0137's own open question 5)?
3. Has any candidate capsule actually been identified from the existing decompile/trace evidence (open question 1)? If none can be named by a stated date within the window, does the spike slot revert to a native experiment rather than reconnaissance?
4. What is the expected person-day cost of the fail-closed precondition work, and does it fit the window alongside the spike and LLP 0138's Must outcomes (C5)?
5. Is the missing frame-done/retire latch userspace-reachable at all (open question 2)? Concretely: is the bus-side observation scheduled before or after the spike?
6. When 0137 and 0138 are co-accepted, which exact revision of LLP 0120's D6 definition is being pinned, and does LLP 0120 get accepted in the same change? (The document requires this be answered at acceptance; it should be answered in the acceptance draft, not discovered then.)
7. For the second-operator reproducibility requirement implicit in D6 evidence norms: how does a non-owner operator lawfully obtain the vendor artifacts to reproduce an island result (0137's open question 6) — and if they cannot, is a compliant-island D6 reproducible at all?

## 6. Readiness verdict

`VERDICT: NOT READY`

The proposal is directionally right, well-structured, and unusually honest, and my verification found its factual claims about other documents and about the code to be accurate with only minor framing slips (C3, C4, C6). What blocks readiness are two material gaps at the seam with LLP 0138: the fail-closed precondition can force an immediate, unconditional pivot even in the face of a genuine native display success, with no written handling for that case (C1); and the precondition's owner-and-date assignment is delegated to a partner document that does not contain it, in a co-acceptance package due within seven days (C2). Both are resolvable with small, concrete edits — one clause in 0137 for the near-miss case, and one Must-line with an owner and date in 0138 (or in 0137 itself) — after which, with the minor accuracy fixes applied or explicitly deferred as polish, I would expect this document to be READY.

### Orchestrator verification notes (round 2)

Spot-checks by the orchestrating session:

- LLP 0002 metadata is `**Status:** Draft` (line 4) — concern C3's premise confirmed; the r2 phrase "Accepted-direction RFC" is inaccurate. ✔
- LLP 0133 trigger 1 (line 157) reads "without producing a working **keyboard** replay on either phone family" — C6 confirmed. ✔
- LLP 0059: line 161 heading "Per-Subsystem Compat Bridge Architecture (Possible Future Approach)"; line 186 "this document does **not** adopt a compat-first device strategy"; line 15 "would warrant its own architectural RFC" — C4 confirmed. ✔
- `scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh` line 975 emits "WARN: skipping missing vendor module" and continues; line 492 defaults `DISABLE_MODULE_SIG_PROTECT` to 1 — code claims confirmed. ✔
- C1/C2 (near-miss handling absent; LLP 0138 lacks the Tier 3 owner/date assignment) confirmed by inspection of 0137 r2 and 0138: 0138's Workstream B is recipe/payload-runner safety only, and its Must list and acceptance checklist do not mention Tier 3 fail-closed module enforcement. ✔

No decisive factual claim in the round-2 review was found to be incorrect.

### Round 2 — final emission (same reviewer session)

**Orchestrator note:** the round-2 reviewer session stopped twice. The review above was its interim emission; after its internal verification sub-tasks completed, the same session emitted the fuller final review below, which supersedes the interim text as the operative round-2 verdict (both are preserved here; neither has been altered). Verdict is unchanged: NOT READY, with the same two material seam concerns, refined.

### Verbatim review (final emission)

All verification is complete. Every load-bearing claim has been checked against the actual documents and code. Here is the complete review.

---

# Independent Review — LLP 0137 (r2, 2026-07-20): Kernel and Vendor HAL Bootstrap Substrate

## 1. Overall assessment

This is a strong, unusually self-aware decision document, and the underlying proposal is a good idea. The core move — separating "product architecture" from "bootstrap substrate," admitting that the working Nothing path already violates the letter of LLP 0002/0016/0039, and converting an undated research posture into a dated closure gate — is exactly the decision the project needs. I verified the document's claims about its references in detail, and the verification results are notably good: the characterizations of LLP 0001 (Decisions exempt from multi-model review; author-as-decision-maker), LLP 0016 (Active; mainline; glibc+systemd; Nothing primary), LLP 0039 ("Out-of-tree proprietary kernel modules are a bad fit"), LLP 0059 (explicit GKI-unified-kernel rejection at "Kernel strategy: per-SoC-family, not unified"; the Basic tier exists), LLP 0089 ("Reference: native-only for critical subsystems"), LLP 0114 (`bootimg-stockcert-001` "satisfied M5 acceptance without disabling protected module signing"), LLP 0117, LLP 0118 (tainted artifacts "Keep in local evidence bundles"), LLP 0120 (Draft; D6 definition and the four Done-When terminal outcomes), LLP 0133 (the three reopening triggers, quoted qualifiers intact), and LLP 0136 (the conjunctive source/trace/bus-side gate at its gate table) are all accurate. The three code claims are also true as stated: `load_stage0_vendor_modules()` in `/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c` counts and logs failures but continues boot; `/Users/ccheever/projects/expose/scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh` emits `WARN: skipping missing vendor module` and proceeds; and `DISABLE_MODULE_SIG_PROTECT` defaults to `1` in `/Users/ccheever/projects/expose/scripts/build-nothing-phone-source-kernel-boot-probe.sh`. A document that reports its own repository's non-compliance this precisely has earned trust.

The r2 revisions solved the hardest first-round problems well: the staged A/B/C gates remove the conformance circularity, the display authority matrix converts "isolation" from slogan to an operation-by-operation contract, the activation matrix removes ambiguity about what a Draft can bind, and the outcome-realism statement ("outcome 3 is the anticipated default") prevents the gate from being read as neutral when it is not.

What keeps this short of READY is not the decision itself but two coherence/feasibility gaps at its seams. First, the Tier-3 fail-closed precondition — which 0137 makes a hard prerequisite "for recording either D6 success outcome" — is required to be owned and dated by LLP 0138, and LLP 0138 (drafted the same day, intended for atomic co-acceptance) contains no such assignment: its Workstream B hardens the Stage0 *recipe/payload runner*, not the module-load path, manifest verification, or signature protection, and "stock-KMI" appears in 0138 exactly once, in an activation clause. Second, that same precondition, as written, can coerce a genuinely successful native D6 into the outcome-3 pivot on a hardening technicality, and the document neither scopes a minimally achievable in-window version of the contract nor states that this coercion is intended. Both are small, targeted fixes.

## 2. Strengths

- **Owning the trigger substitution (Context).** The document states plainly that none of LLP 0133's three triggers "has strictly fired" and that LLP 0136's conjunctive gate has not fired, and that the calendar timebox is "this Decision's own contribution and responsibility." I verified both source documents; the restatement is faithful, including the qualifiers. This is the intellectually honest way to depart from prior guidance, and notably LLP 0136's own gate row prescribes exactly this artifact ("Write a Decision LLP choosing among runtime-HAL fallback, successor-device pivot, or stopping") — 0137 is that Decision, written early and saying so.
- **Staged admission gates (Vendor-island admission gates).** Splitting authorization-to-build / first-execution / D6-credit removes the circularity a single gate would have, and the "candidate capsule vs. dependency reconnaissance" distinction (Gate A.2) is a genuinely useful schedule-honesty device.
- **Display authority matrix and one-shot handoff preference (Interface and isolation contract).** Assigning ownership operation-by-operation, naming the island row as "a limited bootstrap exception to LLP 0089's recommended native-only Reference posture," and requiring the resident-island fallback to be recorded as a distinct result are all correct. LLP 0089 does say "Reference: native-only for critical subsystems," so naming the exception rather than hand-waving it is the right treatment.
- **Tier-order risk caveat (Permitted substrate tiers).** The explicit statement that tier order ranks entanglement, not security exposure — and that Tier 3 kernel-context code can exceed a sandboxed Tier 4 executable's attack-surface delta — preempts the most likely future misreading of the tier table.
- **Accurate self-report of implementation gaps (Stock-KMI kernel-module contract).** All three named gaps verified true in code, and the `bootimg-stockcert-001` citation is exact (LLP 0114: M5 satisfied "without disabling protected module signing").
- **Activation matrix and LLP 0120 pinning (Dated closure and pivot gate).** The four-row matrix removes the "Draft binds its own non-acceptance" trap, and requiring the acceptance change to pin LLP 0120's D6 revision is a real catch — LLP 0120 is indeed Draft, and its Done-When section (four terminal outcomes) is exactly what 0137 and 0138 both build on.
- **Outcome-realism statement (Dated closure and pivot gate).** Putting "outcome 3 is the anticipated default" on the record is rare and valuable decision hygiene.
- **Provenance scoping (Replacement and shipping rules).** The unconditional-locality rule for tainted analysis artifacts ("redistribution rights to a binary never launder analysis derived from it") is a correct strengthening of LLP 0118's table, which it accurately cites.
- **Oracle requirement.** Requiring any vendor execution to emit an ordered syscall/ioctl/property/fence trace turns even a failed island into progress toward the native path, aligned with LLP 0133's trace-oracle workstream.

## 3. Concerns

**C1 — The Tier-3 fail-closed precondition is unowned in the document that must own it. (material)**
Evidence: 0137, "Stock-KMI kernel-module contract" / "Current implementation status and precondition": the fail-closed load path is "a precondition for recording either D6 success outcome," and "LLP 0138 must assign this work an owner and a dated deliverable." LLP 0138 contains no such assignment: its ownership/capacity table covers plan acceptance, N-CLEAR operation, host slice, and "Stage0 safety and CI"; Workstream B's eleven items are all about the recipe/payload runner (parser limits, risk classes, raw-block preimage/postimage hashing) and never mention module manifests, module-load fail-closed behavior, or `MODULE_SIG_PROTECT`; the string "stock-KMI" appears once (activation context, line 48). Since the two documents are designed for atomic co-acceptance by 2026-07-27, accepting both as-is creates a binding precondition with no owner, no date, and no slot in the schedule — likely to surface only on 2026-08-19 as a reason a success cannot be recorded.
Resolution: before acceptance, either (a) revise LLP 0138 to add the Tier-3 fail-closed contract work as a named deliverable with an owner and date (naturally adjacent to Workstream B), or (b) revise 0137 to carry the owner/date itself and drop the delegation sentence. Either change resolves this.

**C2 — The precondition can convert a real native D6 success into the pivot outcome, and the document doesn't say whether that is intended. (material)**
Evidence: 0137 makes the full contract — pinned artifact tuple (or validated compatibility matrix), manifest verification before module loading, fail-closed abort on mismatch *or load failure*, and signature protection "preserved or narrowly and explicitly excepted" — prerequisite to recording outcome 1 as well as outcome 2. Three feasibility facts bear on this: (i) the window is ≤30 days, shared with the host slice, Stage0 runner safety, CI, and LLP repair, under a single accountable owner and a two-attended-sessions-per-week cap (LLP 0138 ownership table); (ii) `bootimg-stockcert-001` proved the protected-signing path for *booting stock Android*, not for the far larger D6 vendor display closure plus Expose's own out-of-tree helpers (e.g., the SGM force helper in the `062` closure, LLP 0120), so "signature protection preserved" for the D6 image is an unvalidated extrapolation; (iii) the current warn-and-continue behavior exists partly because stock `modules.dep` references modules absent from the partition (`pcie-pdc.ko`, `qcom_glink_spss.ko` — comment in `build-nothing-phone-builtin-initramfs-boot-probe.sh` line 974), so naïve fail-closed-on-load-failure would brick every boot unless the allowlist curation lands first. If display starts working on day 25 but hardening hasn't landed, the letter of this Decision forces outcome 3 — pivoting away from a device that just succeeded.
Resolution: any one of: (a) scope a named minimum in-window contract (e.g., fail-closed on manifest mismatch and on allowlisted-module load failure, with the known missing-from-partition set excluded at manifest-build time; signature-protection validation as a named follow-up gate rather than a recording prerequisite); (b) add an explicit recorded-exception clause ("D6 achieved, Tier-3 hardening precondition outstanding," with a dated close-out obligation, analogous to LLP 0138's disposition-table honesty); or (c) an explicit sentence stating that coercion into outcome 3 on this technicality is intended and why. The document currently does none of these.

**C3 — LLP 0002 is mischaracterized as "an Accepted-direction RFC." (minor)**
Evidence: 0137 "Scope and document type": "this document revises the stated position of an Accepted-direction RFC (LLP 0002)." LLP 0002's status is `Draft`, and LLP 0138's own audit records that "All 69 RFCs were Draft." The substantive direction (mainline, glibc+systemd, Nothing-first) is genuinely governing — but via LLP 0016, which is `Active` and which 0137 elsewhere cites correctly. The error is harmless in effect (it justifies *more* review than required), but a Decision this careful about status semantics elsewhere (it pins LLP 0120's Draft status explicitly) should not get a status wrong in its own governance rationale.
Resolution: reword to something like "revises a direction recorded in the Active decisions log (LLP 0016) and articulated in LLP 0002 (Draft)."

**C4 — The five-person-day spike cap has ambiguous scope. (minor)**
Evidence: "The first island spike is capped at five person-days and one hardware-specific vendor executable plus its dependency-closed library set" (Dated closure and pivot gate). But Gate A items 2, 4, and 5 require, before integration begins: a candidate capsule with transitive ELF/`dlopen` closure and IPC substitutions, a defined Expose-owned interface, and a real non-vendor host implementation with conformance fixtures. None of that exists today (open question 1 concedes the capsule is unidentified; open question 5 concedes the suite is unowned). If the cap covers only post-Gate-A integration, the true cost of reaching Gate C is materially larger than five days and the "expected to be difficult" statement understates it; if the cap includes the prerequisites, the spike is almost certainly infeasible and the document should say the pivot is near-certain rather than merely anticipated.
Resolution: one sentence stating what the five days cover, and where capsule identification and conformance-fixture authorship are budgeted (e.g., as one of LLP 0138's bounded support tasks with an owner).

**C5 — Single-acceptance of 0137 leaves no dated closure at all. (minor)**
Evidence: activation matrix row 2: if 0137 is Accepted but 0138 is not, "LLP 0138 owns the operational deadline and without it only existing Accepted/Active guidance schedules work" — and 0138's own non-acceptance clause tombstones it. So the failure mode of a missed 2026-07-27 on 0138 alone reproduces exactly the undated drift this Decision's Context section identifies as the problem ("stalled since 2026-05-11" per the project record). Native-only closure needs no island authorization, so nothing structurally prevents 0137 from carrying a native-only 2026-08-19 recording obligation on its own. This may be a deliberate Decision/Plan separation; if so it deserves one sentence of rationale.
Resolution: either make the native-only 2026-08-19 outcome-recording obligation bind under 0137-only acceptance, or state explicitly why the deadline must live solely in the Plan.

**C6 — The one-shot handoff design collides with recorded evidence that DRM state releases on fd close, and the document doesn't flag it. (minor)**
Evidence: the preferred spike design has the vendor component "establish the missing hardware state … then exit or relinquish DRM authority to Expose's native path." But the evidence corpus repeatedly shows latched display state releasing when the committing DRM fd closes (LLP 0120 run `121`: "after the committing fd closed, connector/CRTC/plane state released"; display-path decision doc runs `128`/`129`: engines off after the foreground window). Whether armed scanout state would survive a vendor-process exit plus DRM master transfer is precisely the kind of state-retention question this device has already answered pessimistically for simpler transitions. The DRM-lease row in the authority matrix hints at the right primitive but the handoff-survival question is not named anywhere.
Resolution: add state-survival-across-handoff (master transfer vs. lease vs. fd inheritance through a broker) to open question 3 or to the spike's predeclared disproof criteria.

**C7 — LLP 0133's exhaustion trigger is slightly broadened in restatement. (minor)**
Evidence: LLP 0133 line 157: workstreams "exhaust their candidate lists without producing a working *keyboard* replay on either phone family" (USB context). 0137's Context restates it as "without producing a working replay on either phone family." Since 0137 concedes the trigger has not fired either way, nothing turns on this today, but the document that scrupulously restates qualifiers should restate this one too.
Resolution: add "keyboard" (or note the trigger's USB scope) in the Context restatement.

## 4. Suggestions (non-blocking)

- **Instrumented-stockcert trace capture — possibly the highest-leverage idea available, and it needs no island at all.** `bootimg-stockcert-001` proves a source-built kernel with preserved signature protection boots the phone to full stock Android (LLP 0114 M5), and `bootimg-modsigdiag-001` proves the team can carry instrumentation patches in that vehicle. Combine them: boot an instrumented source-built kernel (kprobes/tracepoints on `msm_drm` ioctls, atomic property writes, and fence transitions) *into stock Android itself*, and capture the complete ordered trace of the real SDM userspace bringing up the display — the exact oracle the island's "Oracle requirement" hopes to obtain, but with zero vendor execution under Expose, no Gate A/B, and no isolation engineering. The stock oracle work already hit the SELinux/no-root wall from userspace ("Direct stock KMS dumping … is blocked"); kernel-side capture routes around it. If this lands, it could either replay the missing kickoff sequence natively (outcome 1) or prove the latch is TrustZone-held (answering open question 2 and disproving the island) — either way the island spike may never need to run. Consider naming this as a candidate for one of LLP 0138's three experiment slots alongside the bus-side observation.
- **Make the bus-side observation ordering-normative, not just "weighed."** The document already notes a bus-side negative "would disprove the island hypothesis before any vendor code runs." Given outcome 3 is the anticipated default, cheap disproof should run *before* island investment, and the text could say so rather than leaving it to LLP 0138's discretion.
- **Give Gate C's conformance suite a concrete minimal shape.** For a contract as thin as "initialize panel, hand off scanout," the evidence corpus already defines the success vocabulary: `num_bl_frames > 0`, advancing `VSYNC`/frame count, bounded `framedone`/`retire` trace hits, engines held ON across the hold. A conformance suite that asserts those counters against both backends is small, honest, and writable now — which would also close open question 5's ownership gap.
- **Add a "review consumed the window" tripwire.** Since review time counts against 2026-08-19, consider a sentence requiring the acceptance note to record days remaining, so the outcome record can distinguish "the spike failed" from "the spike never had time to run."
- **Consequences section: name the governance concentration.** Author, project owner, and accepting authority are the same person, and multi-model review is the only independent check — which this document uses well, but the risk register ("Costs and risks") could say so explicitly.

## 5. Open questions

The document's own seven open questions are good; questions 1 (candidate capsule) and 2 (TrustZone-held latch) are correctly identified as gating. In addition:

1. Who owns the Tier-3 fail-closed contract work, by what date, and what is its minimal in-window scope? (C1/C2 — must be answered before acceptance.)
2. If a native D6 lands without the fail-closed precondition met, what outcome is recorded on 2026-08-19 — and is coercion into outcome 3 intended? (C2.)
3. Does the five-person-day cap include Gate A prerequisite work (capsule identification, interface definition, host implementation, conformance fixtures), and where is that work budgeted if not? (C4.)
4. Can armed panel/scanout state survive vendor-process exit and DRM authority transfer at all on this hardware, given the recorded state-release-on-fd-close behavior? Should this be a predeclared disproof criterion for the one-shot design? (C6.)
5. If LLP 0138 misses 2026-07-27 but 0137 is Accepted, does *anything* dated bind the native lane, or does the project deliberately return to undated drift? (C5.)
6. For the stockcert extrapolation: does `CONFIG_MODULE_SIG_PROTECT=y` with the stock certificate actually admit the full D6 display module closure plus Expose's own helper modules, or does the signing story differ for out-of-tree Expose modules? This is testable before the window opens.

## 6. Readiness verdict

VERDICT: NOT READY

The proposal is directionally right, exceptionally honest, and nearly all of its cross-document and code claims verified exactly against the sources — this is close. But two material concerns remain unresolved: the Tier-3 fail-closed precondition that gates *both* D6 success outcomes is delegated to LLP 0138 for ownership and a dated deliverable, and LLP 0138 as drafted contains neither (C1); and that same precondition, unscoped for the 30-day window, can force a genuine native success into the pivot outcome without the document acknowledging or intending that behavior (C2). Both are resolvable with small, targeted revisions to one or both documents before the 2026-07-27 dual-acceptance date; the remaining concerns (C3–C7) are minor and non-blocking polish. Once C1 and C2 are addressed, I would expect this Decision to be READY.

### Orchestrator verification notes (round 2, final emission)

Additional spot-checks beyond the interim-emission notes:

- LLP 0120 run `121` (line 634): "after the DRM fd closed connector/CRTC/plane state released (`conn_crtc=0 active=0 fb=0 plane_crtc=0`)" — C6's state-release evidence confirmed. ✔
- `build-nothing-phone-builtin-initramfs-boot-probe.sh` line 974 comment confirms stock `modules.dep` references modules absent from the partition (`pcie-pdc.ko`, `qcom_glink_spss.ko`) — C2's brick-on-naïve-fail-closed point confirmed. ✔
- LLP 0114 line 518: `bootimg-modsigdiag-001` carried a module-loader diagnostics patch with preserved `CONFIG_MODULE_SIG_PROTECT=y` — the instrumented-stockcert suggestion's factual basis confirmed. ✔
- `docs/nothing-phone-4a-pro-display-path-decision.md` line 21: "Direct stock KMS dumping from `/dev/dri/card0` is blocked by Android SELinux/no-root policy" — quote confirmed. ✔

No decisive factual claim in the final emission was found to be incorrect.

## Round 3 — 2026-07-20

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose agent, model `claude-fable-5`), new context (not resumed from earlier rounds), spawned from the same orchestrating `llp-super-refine` session; session-inherited reasoning effort
- **Date:** 2026-07-20
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r3 (Revised 2026-07-20, revision history entry "2026-07-20 (r3)")
- **Redaction:** none — repository read directly; nothing sent off-machine
- **Method:** same brief as prior rounds, with the independence rule forbidding `llp/reviews/0137-*`; not shown any prior round's findings.

### Verbatim review

All four verification reports are in. Every load-bearing cross-document and code claim checked out, with only sourcing nuances. I now have what I need to write the review.

---

# Independent Review — LLP 0137 (r3, 2026-07-20): Kernel and Vendor HAL Bootstrap Substrate

Reviewer note on method: I read the full r3 text of LLP 0137 and verified its load-bearing claims against LLP 0001, 0002, 0004, 0011, 0016, 0039, 0059, 0089, 0091, 0104, 0114, 0117, 0118, 0120, 0122, 0133, 0134, 0136, 0138, `docs/nothing-phone-4a-pro-display-path-decision.md`, the composer static-review run doc, `src/phase0/nothing-builtin-init/expose-init.c`, and `scripts/build-nothing-phone-*.sh`. I did not read anything under `llp/reviews/` matching `0137-*`.

## 1. Overall assessment

This is a good proposal, and an unusually honest one. Its core move — separating "mainline is the destination" from "every bootstrap image must be mainline" — is correct and overdue. The repository's actual practice (source-built Android common kernel preserving stock KMI, 170 stock modules, vendor-derived display knowledge) has drifted from what LLP 0002/0016/0039 say, and the document is right that the worst state is the current implicit one, where nobody can tell which dependencies are deliberate, temporary, shippable, or accidental (Context). Naming the substrate, tiering it, and forcing per-device/per-subsystem declarations converts a slow architectural lie into a managed exception. The dated closure gate is the other correct move: LLP 0133's triggers and LLP 0136's conjunctive gate are undated, and the document is candid that neither has fired and that it is substituting a calendar timebox on opportunity-cost grounds ("That substitution is this Decision's own contribution and responsibility"). That candor is a decision-quality strength, not a weakness.

Factually, the document is in excellent shape. I verified essentially every characterization it makes of other documents against their text, and all of them held: LLP 0059's GKI rejection and "would warrant its own architectural RFC" condition, LLP 0089's "native-only for critical subsystems" Reference posture and display-stays-native recommendation, LLP 0133's three triggers verbatim (including the "keyboard replay" and "outside Expose proper" qualifiers, and the USB-workstream context of trigger 2), LLP 0136's two distinct gates and its gate-table instruction to write exactly this kind of Decision, LLP 0114's `bootimg-stockcert-001`/`bootimg-modsigdiag-001` results, LLP 0120's Required list, Interactive Text Input Contract, and four terminal outcomes, and LLP 0138's dates, disposition table, native-only mode, and verification spine. The code claims are also accurate: `expose-init.c` really does count module load failures and continue (`pass_failed++`, `stage0_marker_modules_failed = total_failed;` with no abort path), the initramfs script really does warn-and-skip `pcie-pdc.ko`/`qcom_glink_spss.ko`, and `build-nothing-phone-source-kernel-boot-probe.sh` really does default `DISABLE_MODULE_SIG_PROTECT=1`. A design document whose empirical claims all survive independent checking is rare, and it matters here because the whole document is an argument from evidence.

My remaining concerns are therefore not about honesty or correctness of claims but about executability and two residual coherence gaps in the binding machinery. The document stacks several substantial engineering deliverables — the Tier 3 fail-closed contract, Gate A capsule identification against admittedly adverse evidence, interface + host implementation + conformance fixtures, and an operation-mediating DRM broker with negative tests — onto one owner, a two-attended-sessions-per-week cap, and a window that review time is already consuming. The document partially defuses this by declaring outcome 3 the anticipated default and by prioritizing two cheap native disprovers ahead of island investment, which is the right ordering. But the budget boundary around the broker is ambiguous in a way that could make the one authorized spike arithmetically impossible, and the activation matrix — the document's central binding mechanism — has an undefined cell. Both are small, precisely fixable, and worth fixing before acceptance, because this document's stated purpose is that every default be written down before deadline pressure arrives.

## 2. Strengths

- **The tier model ranks the right axis, and says so.** "Tier order ranks Android-architecture entanglement and migration distance, not security exposure" (Permitted substrate tiers) is a genuinely sharp observation — Tier 3 kernel-context vendor code can be worse for security than a digest-pinned Tier 4 executable in a namespace, and the document forbids promotion Decisions from treating a lower tier number as lower risk. Most documents of this kind get this wrong.
- **The Tier 3 contract is grounded in verified reality, including its own violations.** The "Current implementation status, owner, and precondition" subsection names the exact three gaps — continue-on-failure in `expose-init.c`, warn-on-missing-dependency in the initramfs build (with the correct `pcie-pdc.ko`/`qcom_glink_spss.ko` explanation for why naive fail-closed would break every boot), and `DISABLE_MODULE_SIG_PROTECT=1` by default despite LLP 0114's proven `bootimg-stockcert-001` protected path. All three check out against the code. Making the contract unconditional across the activation matrix, with an owner and a dated deliverable, closes the classic loophole where safety work is waived in exactly the runs that matter.
- **Staged admission gates fix a real circularity.** Splitting admission into Gate A/B/C, with the explicit note that a single admission test "whose conformance requirement would otherwise be circular" cannot work, is correct design. The candidate-capsule requirement (Gate A item 2), with its verified acknowledgment that the composer static review is *adverse* to the obvious candidate ("a binder front end above SDM" with no named lower payload — confirmed in the 2026-05-04 n-silver static-review run doc), prevents "run enough Android until it works" from earning schedule credit.
- **The broker requirement is technically well-reasoned.** The observation that once `DRM_IOCTL_MODE_ATOMIC` is admitted, device-node and seccomp filtering cannot validate the nested object/property graph, and that a DRM lease "limits objects but not all operations on them" (Enforcement subsection), is accurate DRM mechanics, and it correctly demotes the namespace/seccomp profile to non-credit reconnaissance. Making the broker double as the trace oracle is elegant: containment, evidence, and migration path in one component.
- **The one-shot handoff is correctly downgraded to a hypothesis.** The fd-close state-release evidence (runs 121, 122, with 105 as the same-fd lifetime test — verified against the display-path doc) is adverse to the naive handoff, and the document pre-registers a handoff-survival preflight as a disproof criterion rather than assuming success (Display authority matrix section).
- **Honest ownership of the trigger substitution.** The Context section restates LLP 0133's triggers with their qualifiers verbatim-faithfully, states plainly that none has strictly fired, distinguishes LLP 0136's disjunctive D3 gate from its conjunctive fallback gate correctly, and owns the timebox substitution as this Decision's own act. This is exactly how to depart from prior documents without gaslighting the record.
- **The activation matrix's "Accepted / Not accepted" row.** Making the native-only outcome-recording obligation bind under 0137-only acceptance so that 0138's non-acceptance cannot restore undated drift is a thoughtful failure-mode closure.
- **Outcome realism.** "outcome 3 is the anticipated default" (Dated closure and pivot gate) plus the governance-concentration risk (Costs and risks) put the document's own odds and its own conflict-of-interest on the record. The pinning requirement for Draft LLP 0120 (by commit, not `Revised` date) and the atomic authority notes on 0002/0016/0059 prevent contract drift and Active-vs-Accepted contradiction.
- **The two prioritized native disprovers are the best ideas in the document.** The bus-side observation (a negative cheaply disproves the island hypothesis "before any vendor code runs") and the instrumented-stockcert oracle (combining verified LLP 0114 results to capture the real SDM bring-up trace with zero vendor execution, routing around the verified SELinux `errno=13` wall) both have higher value-of-information per session than the island itself.

## 3. Concerns

**C1. The broker's construction budget is unassigned, which may make the authorized spike arithmetically impossible. (material)**
Evidence: the five-person-day cap "covers post-Gate-A integration and device execution; Gate A prerequisite work (capsule identification, interface definition, host implementation, conformance fixtures) is budgeted separately as bounded support tasks under LLP 0138" (Dated closure and pivot gate). The operation-mediating DRM/buffer broker — required for *any* Gate B or Gate C-creditable run, with object/property/operation allowlists and a suite of negative tests — appears in neither list: it is a Gate B item (item 8), not a Gate A prerequisite, so by elimination it falls inside the five-day cap alongside integration and device execution. A validating DRM proxy with negative tests is plausibly more than five person-days by itself. As written, the spike this Decision authorizes may be unable to reach creditable execution within its own budget, which would make the Gate B/C machinery dead text and the real decision "outcome 3 by construction" — defensible, but then it should be said, not implied.
Resolution: one sentence assigning broker construction explicitly — either to the separately budgeted pre-Gate-B support tasks under LLP 0138 (my recommendation, since the broker doubles as the trace oracle and has native-migration value even if the island never runs), or inside the cap with an acknowledgment that this makes Gate B unlikely to be reached in-window.

**C2. The activation matrix has an undefined cell: dual acceptance after 2026-07-27 but before 2026-08-19. (material)**
Evidence: row 1 requires both documents "Accepted by 2026-07-27"; row 2 is "Accepted / Not accepted"; row 3 "Not accepted / Accepted"; row 4 "Neither." If both documents are accepted on, say, 2026-07-30, no row matches: the dual-acceptance condition ("by 2026-07-27") is unmet, but 0138 is not "Not accepted." The likely intent — late dual acceptance yields row 2 semantics (native-only obligations bind, no island credit) or a pro-rated window — is inferable but unwritten. This document's entire theory is that defaults must be written before deadline pressure; its own central mechanism should not contain an unspecified combination, especially given review time is explicitly expected to consume window days.
Resolution: add one row or one sentence defining the late-dual-acceptance case (e.g., "Both accepted after 2026-07-27: native-only rules bind as in row 2; the spike slot is forfeit" — or whatever is intended).

**C3. The 2026-08-05 deliverable pile-up on a single owner is not reconciled with the session cap. (material, borderline minor)**
Evidence: by 2026-08-05 the same owner (Charlie Cheever, per the Tier 3 subsection and Conformance suites section) must deliver: the Tier 3 hardening minimum (curated allowlist, manifest verification, fail-closed abort, four classes of executable negative tests, signature-policy resolution), Gate A in full (capsule naming against adverse evidence, interface definition, host implementation, conformance fixtures) if the island slot is not to convert, and ideally the stockcert-coverage test (open question 5) — under LLP 0138's two-attended-sessions-per-week cap (verified at 0138 L56) and alongside 0138's host-slice workstream. Roughly four to five attended sessions exist between acceptance and 2026-08-05. The document discloses difficulty for outcome 2 generally but never states which of these deliverables yields when they collide. Note the mitigation already present: much of the Tier 3 work (manifest curation, negative tests) and the host conformance fixtures are bench/host work not consuming attended sessions, which is why this is borderline.
Resolution: a short priority ordering — e.g., "Tier 3 hardening outranks Gate A work; if both cannot land by 2026-08-05, the island slot converts and the window is spent on outcome-1 candidates" — so the collision default is written rather than improvised.

**C4. "Testable before the window opens and should be tested" is already impossible on the document's own dates. (minor)**
Evidence: the stockcert-coverage question (Tier 3 subsection; open question 5: "Testable before the window opens") sits in a document dated 2026-07-20 whose proposed window "begins on 2026-07-20" (Dated closure). The window is open now; there is no "before."
Resolution: reword to "testable early in the window, before the first Tier 3 D6 candidate run" (which is the evident intent) or give it a date.

**C5. LLP 0104 is listed as Related but never engaged. (minor)**
Evidence: LLP 0104 (reference-phone exit criteria: Bars A/B/C) appears in the Related header but nowhere in the body. Verification confirms 0104 says nothing about D6 or substrate, so nothing is misrepresented — but the tier table's Reference/Supported rows and the shipping rules interact with 0104's Bar C supportability contract (documented firmware path, OTA, maintainer ownership), and a promotion Decision per the tier table would need to satisfy both.
Resolution: either drop 0104 from Related or add one sentence in Replacement and shipping rules noting that per-device promotion Decisions must also satisfy LLP 0104's applicable bars.

**C6. The near-miss clause creates a seven-day tail past the gate without naming who verifies conversion. (minor)**
Evidence: the near-miss clause allows a provisional "D6 technically demonstrated, Tier 3 hardening outstanding" state converting to outcome 1/2 within seven days — i.e., through 2026-08-26, the same date as the outcome-3 pivot-target Decision. Given the governance-concentration risk the document itself names (Costs and risks), a same-person judgment call under maximum motivated reasoning ("it almost worked") decides whether the pivot fires. The clause is well-motivated and I would keep it; it just lacks the evidentiary teeth the rest of the document has.
Resolution: require the conversion record to include the same artifact classes as a normal D6 record (run IDs, manifests, negative-test output) and state that absence of that record on day seven auto-converts to outcome 3 without further action — matching the Gate A conversion-date pattern already used elsewhere.

I found **no blocking concerns**, and — notably — no misrepresentation of any referenced document, which was the primary independence check requested.

## 4. Suggestions (non-blocking)

- **Build the broker record-first, enforce second.** Since profile-only execution is already legal as non-credit reconnaissance, ship the broker in two stages: stage 1 is a *record-only* pass-through (the trace-oracle half — every ioctl, property, and fence transition logged, no enforcement), usable immediately for reconnaissance and for the instrumented-stockcert oracle's userspace twin; stage 2 adds the enforcing allowlists compiled *from a reviewed recording*, which is both less work and a better allowlist than one written a priori. This directly relieves C1 and makes the broker useful even under outcome 3.
- **Order the pivot hardware now.** Open question 6 already notes that "ordering hardware in parallel with the Decision may be cheaper than losing window days to shipping." Make that a dated action: acquiring a Fairphone 5 (LLP 0117's leading second-device candidate, verified) during the window costs little if outcome 1 lands and saves a week if outcome 3 fires. Similarly, the 2026-08-26 target Decision can be drafted in parallel as a Draft that activates only under outcome 3.
- **Add `@ref` annotations when the Tier 3 deliverable lands.** The fail-closed changes to `expose-init.c` and the two build scripts implement non-obvious decisions from this document (e.g., why certain `modules.dep` entries are excluded at manifest-build time rather than tolerated at load time); per CLAUDE.md they should carry `// @ref LLP 0137#stock-kmi-kernel-module-contract` annotations.
- **Specify the Tier 3 manifest format under LLP 0138's spine now.** The document asks for a "preferably machine-readable" manifest; since 0138's Workstream D already validates artifact-manifest determinism and hashes (verified), naming the schema (even a 20-line one) in the deliverable turns "preferably" into checkable.
- **Small attribution polish:** the "principle that Expose-owned contracts define the platform" attributed to LLP 0004 is a fair synthesis of its Principles 2 and 7 but not a named principle there; consider "per LLP 0004's principles" rather than the definite-article phrasing. Likewise "0089's native-only Reference posture" could carry 0089's own qualifier "for critical subsystems" at first mention, as the tier table already does.
- **Non-standard idea — treat the island spike as a *measurement instrument* even in failure.** The pre-registered value-of-information paragraph is good; go one step further and predeclare that the spike's mandatory output is a machine-checked *capability map* (which operations the capsule attempted, which the broker would have had to permit) regardless of display outcome. That artifact prices future islands on any device: if the map shows the minimal viable grant set is huge, that is durable evidence against Tier 4 anywhere, which is worth more than one panel lighting up.

## 5. Open questions

The document's own eight open questions are well-chosen (the candidate-capsule and blocker-location questions are genuinely decision-relevant). Beyond them:

1. Who is the non-operator for LLP 0120's reproduction requirement in either outcome 1 or outcome 2, and does that person exist within the window? Gate B's second-operator rights determination presupposes an answer the project has not yet written down anywhere I could find.
2. Where is the broker's construction budgeted (C1), and is an enforcing broker with negative tests realistically buildable in-window at all, or should Gate B be redefined around the record-first design?
3. What governs dual acceptance after 2026-07-27 (C2)?
4. When the 2026-08-05 deliverables collide, which yields (C3)?
5. Does `CONFIG_MODULE_SIG_PROTECT=y` with the stock certificate admit Expose's own (necessarily non-stock-signed) helper modules at all — LLP 0114's evidence shows unsigned vendor modules logged `sig_ok=0` but loaded; is that the intended steady-state security posture for Tier 3, or does the Tier 3 contract need a signing story for Expose modules?
6. Under outcome 3, what is the disposition of the *Pixel* lanes (LLP 0134's other four phones)? The document pivots "Nothing" specifically; whether host-first demotes all physical lanes or only Nothing is left to inference and should be answered by the 2026-08-26 Decision's scope statement.

## 6. Readiness verdict

VERDICT: NOT READY

The proposal's direction is right, its evidence discipline is exemplary, and every characterization it makes of the seventeen documents and the code it cites survived independent verification — this is close to acceptance. But three material items remain, each fixable with a sentence or two: the broker's construction budget is unassigned in a way that may make the single authorized spike infeasible under its own five-day cap (C1); the activation matrix — the document's binding core — leaves the late-dual-acceptance combination undefined, which contradicts the document's own thesis that every default must be written before deadline pressure (C2); and the 2026-08-05 single-owner deliverable collision has no written priority order (C3). Because this Decision's distinctive claim is that nothing about the window will be negotiated ad hoc, these gaps are material to its coherence rather than polish; resolving them (plus, optionally, the minor items C4–C6) should take one short revision, after which I would expect the document to be READY.

### Orchestrator verification notes (round 3)

Spot-checks by the orchestrating session:

- LLP 0114 line 532: "89 stock `system_dlkm` modules logged `sig_ok=1`, while unsigned vendor modules still logged `sig_ok=0` but no longer blocked boot" — the review's open-question-5 claim confirmed. ✔
- LLP 0104 contains no occurrences of "D6" or "substrate" — the C5 claim that 0104 is unengaged but unmisrepresented is confirmed. ✔
- C1 (broker in neither budget list), C2 (no matrix row for dual acceptance after 2026-07-27), and C3 (no written priority order for 2026-08-05 collisions) confirmed by inspection of r3's text. ✔
- Prior-round code and cross-document verifications (expose-init.c, initramfs warn-skip, `DISABLE_MODULE_SIG_PROTECT`, fd-close state release, composer front-end finding) remain as previously confirmed. ✔

No decisive factual claim in the round-3 review was found to be incorrect.

## Round 4 — 2026-07-20

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose agent, model `claude-fable-5`), new context (not resumed from earlier rounds), spawned from the same orchestrating `llp-super-refine` session; session-inherited reasoning effort
- **Date:** 2026-07-20
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r4 (Revised 2026-07-20, revision history entry "2026-07-20 (r4)")
- **Redaction:** none — repository read directly; nothing sent off-machine
- **Method:** same brief as prior rounds, with the independence rule forbidding `llp/reviews/0137-*`; not shown any prior round's findings.

### Verbatim review

All five verification reports are complete. I now have everything needed to write the review.

---

# Independent Review — LLP 0137: Kernel and Vendor HAL Bootstrap Substrate (r4, 2026-07-20)

Reviewer note on method: I read the full r4 text of `/Users/ccheever/projects/expose/llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` and verified its load-bearing claims against the actual text of LLP 0001, 0002, 0011, 0016, 0039, 0059, 0089, 0091, 0104, 0114, 0117, 0118, 0120, 0122-adjacent evidence, 0133, 0134, 0136, 0138, `docs/nothing-phone-4a-pro-display-path-decision.md`, `docs/d6-fleet/lanes/n-clear.md`, the composer static-review run doc, `src/phase0/nothing-builtin-init/expose-init.c`, and the `scripts/build-nothing-phone-*.sh` family. I did not read anything under `llp/reviews/` matching 0137-*, per the independence rule.

## 1. Overall assessment

This is a good decision document proposing a fundamentally sound decision. The core move — separating product architecture from bootstrap substrate, naming the Android-derived dependencies the Nothing lane already has, and converting an undated drift into a dated, self-terminating decision — is exactly what the project needs at this point. The repository's actual state (a fail-open stage0 module loader, an initramfs build that warns rather than fails on missing dependency closure, module-signature protection disabled by default, no curated allowlist) contradicts the mainline-only story told by Active LLP 0016 and Draft LLP 0002, and I verified every one of those code-status claims against the code: they are all accurate. A document that makes the repository tell the truth about its substrate, while binding that truth to fail-closed hardening with an owner, a date, and a budget, is worth accepting.

The document's most distinctive quality is its honesty about its own weakest points: it admits that none of LLP 0133's reopening triggers strictly fired and that the calendar timebox is its own substitution; it admits the one-shot handoff design is a hypothesis contradicted by the recorded fd-close evidence; it states on the record that outcome 3 (pivot to host) is the anticipated default; and it names the governance concentration (author, owner, and accepting authority are one person) as a risk. My verification confirmed that nearly every cross-reference is faithful — including several claims I expected to be shaded, such as LLP 0059's verbatim "would warrant its own architectural RFC" condition, LLP 0016's exact "primary bring-up and shipping target" wording, LLP 0138's disposition-table quote, and LLP 0114's `bootimg-stockcert-001`/`sig_ok=0` results.

Two material factual errors survive in r4, however, and both matter precisely because this document trades on evidentiary rigor. First, the run-104 attribution ("run 104's parent observed the post-child-exit drop") is not supported by `docs/nothing-phone-4a-pro-display-path-decision.md` — run 104 is the all-plane pre-null pruning run; the recorded state-release-on-fd-close evidence belongs to runs 121 and 122. Worse, r4's revision history claims this attribution was itself a round-3 "correction." Second, the outcome-reconciliation list asserts LLP 0133 is "already carrying its acceptance-time authority note," which is false — 0133 contains no reference to 0137 at all — and contradicts 0137's own acceptance machinery, which correctly treats that note as future work. Both are one-line fixes, but a Decision whose central argument is "we will now be precise about evidence" cannot be accepted with a wrong run attribution and a wrong claim about an Active document's current text. Beyond those, my remaining concerns are about feasibility arithmetic (the island prerequisites plus Tier 3 hardening plausibly cannot all land by 2026-08-05, which the document partially anticipates but never sums) and small labeling drifts.

## 2. Strengths

- **Owned substitution of triggers for a timebox** (Context). The restatement of LLP 0133's three triggers is verbatim-faithful, including the qualifiers, and the document explicitly says none fired and that the calendar substitution "is this Decision's own contribution and responsibility." Same for LLP 0136's two gates: the disjunctive D3 work gate (0136 lines ~270-275) and the conjunctive fallback-decision gate (0136's gate table) are both real and correctly contrasted, and 0136's gate table does prescribe writing exactly this kind of Decision.
- **Accurate self-indictment of implementation status** (Stock-KMI kernel-module contract). Every claim checked out against code: `load_one_stage0_module()`/`load_stage0_vendor_modules()` in `/Users/ccheever/projects/expose/src/phase0/nothing-builtin-init/expose-init.c` log and count failures but continue; the initramfs script's WARN-and-continue on missing modules names `pcie-pdc.ko`/`qcom_glink_spss.ko` exactly as 0137 says; `DISABLE_MODULE_SIG_PROTECT` defaults to 1 in both relevant scripts. The contract's in-window minimum (identity tuple, fail-closed abort semantics, negative tests) is concrete and testable, and the `sig_ok=0` clarification correctly tracks LLP 0114's M5 record.
- **Tier ordering decoupled from risk ordering** (Permitted substrate tiers). The explicit statement that Tier 3 kernel-context code can carry a larger attack-surface delta than a digest-pinned Tier 4 island is correct and prevents the most likely future misuse of the tier table.
- **Staged admission gates with a conversion default** (Vendor-island admission gates). Splitting the previously circular conformance precondition into Gates A/B/C, plus the 2026-08-05 automatic conversion needing "no owner action," is well-designed one-person-governance machinery: the default is the safe outcome.
- **No-bypass broker topology and record-first staging** (Interface and isolation contract). The analysis that seccomp/device-node filtering cannot validate nested atomic-commit object graphs is technically correct, and the trace-oracle-first broker has value (native replay recipe) even if the island never earns credit — the best kind of hedged investment.
- **Display authority matrix** (Interface and isolation contract). Assigning ownership operation-by-operation, and plainly naming the island row as a bounded exception to LLP 0089 — whose native-only-for-critical-subsystems Reference posture and display-stays-native recommendation I verified — is far better than a slogan-level boundary. The binding tier table correctly restores 0089's "critical product backends remain native" qualifier.
- **Activation matrix including the late-acceptance row** (Dated closure and pivot gate). Verified consistent with LLP 0138 (shared dates, native-only mode, island forfeiture on late acceptance, tombstone rule). The known 0138 gap (no independent Tier 3 contract) is accurately stated, not papered over.
- **Native alternatives weighed before island investment** (Dated closure). The corrected bus-side observation framing (a pre-registered comparison matrix rather than a naive disproof) is right: since the island owns panel init/power/backlight, "frames reach panel, panel dark" genuinely does not disprove the island. The instrumented-stockcert oracle idea is strong (see Suggestions).
- **Honest odds statement** (Dated closure). "Outcome 3 is the anticipated default" prevents the gate from being read as neutral when it is not.

## 3. Concerns

**C1 — Run-104 evidence misattribution (material).**
Evidence: 0137's handoff-hypothesis paragraph says "run 104's parent observed the post-child-exit drop; runs 121 and 122 confirmed release after fd close; run 105 is the held-open control." In `docs/nothing-phone-4a-pro-display-path-decision.md`, run 104 is consistently the all-plane pre-null pruning run ("`103` and `104` proved stock-SDM-style all-plane pre-null pruning can unset all 12 target-CRTC planes…"), grouped with 105 in the "all-plane null-prune plus foreground-fd lifetime closure"; no post-child-exit state drop is recorded for 104, and the doc's explicit same-fd child observations (runs 078, 097) found the latch persists. Runs 121/122 and 105 are cited correctly. Compounding this, r4's revision history says it "corrected the fd-close run attribution (104, not 105)" — the "correction" introduced an unsupported claim. The design conclusion (state releases on fd close, so the handoff-survival preflight is mandatory) survives on 121/122 alone, but the citation is wrong in a document that requires spike packets to enumerate evidence "by run ID" from this very file.
Resolution: reword to rest the fd-close-release claim on runs 121/122 (optionally 134/144), keep 105 as the held-open control, and either drop run 104 or describe it accurately (all-plane pre-null pruning); amend the r4 revision-history line so it does not present the misattribution as a correction.

**C2 — False claim that LLP 0133 already carries its authority note (material).**
Evidence: the Outcome reconciliation list says "LLP 0133 (trigger posture, already carrying its acceptance-time authority note)." `/Users/ccheever/projects/expose/llp/0133-vendor-hal-and-learning-the-dance.explainer.md` (Status: Active) contains no such note and no reference to 0137 anywhere. This contradicts 0137's own acceptance requirements ("the acceptance change must also atomically add dated authority notes to … LLP 0133") and its statement that documents "are not revised while this Decision remains Draft." The risk is concrete: at acceptance time, the checklist reader may skip adding the 0133 note believing it exists, leaving an Active document silently contradicting an Accepted one — the exact failure mode this Decision exists to end.
Resolution: change the phrase to something like "LLP 0133 (trigger posture; receives its acceptance-time authority note per the acceptance requirements above)."

**C3 — Budget and schedule arithmetic for the island path is never summed and likely does not close (material, decision-quality).**
Evidence: the island critical path carries, by 0137's own numbers: Tier 3 hardening at most 4 person-days due by 2026-08-05; capsule reconnaissance up to 2; interface + host implementation + conformance fixtures up to 3; broker stage 1 up to 2 and stage 2 up to 3; spike itself 5 — roughly 19 person-days, most due at or before the 2026-08-05 Gate A conversion date. If dual acceptance lands at the 2026-07-27 deadline, that leaves nine calendar days for the pre-Gate-A set, under LLP 0138's two-attended-sessions-per-week cap and a protected weekly host slice, and starting from a position where Gate A item 2 has no named candidate (the composer static review — verified: "The composer service is a binder front end above SDM/HWC" with no named lower payload — is adverse to the obvious candidate). The document partially anticipates this (collision-priority rule, conversion default, "outcome 3 is the anticipated default"), but it never states the aggregate, so a reader can accept the document believing the island spike is a live option when it is close to structurally foreclosed. That matters for decision quality: roughly half the document's operative machinery (gates, broker, authority matrix, conformance suites) most plausibly never activates.
Resolution: add a short paragraph stating the summed prerequisite budget against the realistic post-acceptance calendar, and either (a) explicitly acknowledge that Gate A conversion is the expected path and that candidates (a)/(b) plus Tier 3 hardening are the expected actual in-window work, or (b) adjust the machinery (e.g., pre-window start for bench-only prerequisites, which the "testable before the window opens" stockcert question already gestures at) so the spike has a genuine chance. Either is acceptable; silence on the sum is not.

**C4 — "Stop conditions per LLP 0091" imputes a label 0091 does not use (minor).**
Evidence: outcome 1 requires a successor Decision "including modem, power, and camera stop conditions per LLP 0091." LLP 0091 names modem + power + camera as the "decisive subsystem trio" and existential blockers but never defines "stop conditions"; that framing is 0137's own.
Resolution: reword to "modem, power, and camera gates informed by LLP 0091's decisive-subsystem findings," or similar attribution-accurate phrasing.

**C5 — 0137 and 0138 are not yet under version control, while the acceptance machinery depends on git-level pinning (minor, process).**
Evidence: `git status` shows both `llp/0137-…` and `llp/0138-…` untracked. 0137 requires the acceptance change to pin LLP 0120 "by git commit (or blob hash)" and to apply atomic authority-note edits; none of that is executable against documents that are not themselves committed, and the multi-model review artifacts cannot reference a stable revision of the text they reviewed.
Resolution: commit both documents (and each subsequent revision) to `main` per the project's own git workflow before the next review round.

**C6 — Minor citation looseness (minor).**
Evidence: (i) "Binder front end above SDM" vs. the source's "above SDM/HWC" in the composer static-review doc; (ii) prose "native-only Reference posture" drops 0089's "for critical subsystems" qualifier (the binding tier table restores it); (iii) the 170-module set is called the "display closure" throughout the display-path doc while 0137 calls it a combined display/touch/GPU/fingerprint set — 0137's characterization appears substantively right (and the ACM-expanded sets run 177-178), but the terminology mismatch with the source doc is worth one clarifying clause.
Resolution: tighten each phrase; none changes the decision.

## 4. Suggestions (non-blocking)

- **Elevate the instrumented-stockcert oracle to first in-window device work.** Combining `bootimg-stockcert-001` and `bootimg-modsigdiag-001` (both verified in LLP 0114's M5 record) to trace real SDM display bring-up from inside stock Android is the highest-leverage experiment on the table: it needs zero vendor execution under Expose, routes around the SELinux dump wall, and its output (an ordered ioctl/property/fence trace) is simultaneously the broker stage-1 recording, the native replay recipe, and the strongest capsule-or-no-capsule signal for Gate A item 2. Consider making its feasibility preflight the first attended session rather than one of two "deserve explicit weighing" candidates.
- **Run the handoff-survival preflight against stock Android itself, cheaply.** Stock keeps a resident composer holding DRM authority for the panel's whole lifetime; you can probe whether armed panel state ever survives authority transfer on this hardware by instrumenting fd transfer/lease mechanics in the stockcert-instrumented boot before building any broker. If the answer is "never survives," the resident-island fallback (and its steady-state authority-matrix change) becomes the only island shape worth designing for, and the one-shot handoff machinery can be cut from the spike plan up front.
- **State the identity-tuple check order relative to slot selection.** The Tier 3 minimum scope lists "boot slot and boot-chain identity" in the tuple; given the fleet's history of wrong-slot incidents (LLP 0134's safety rules), spell out that the manifest is slot-qualified and that the negative test for wrong-slot artifacts runs against a deliberately mismatched slot.
- **Add the missing `@ref` annotations as part of the Tier 3 deliverable.** The boot-path code currently references LLPs 0114/0120/0128/0135 but not 0137; the fail-closed rework is exactly the kind of non-obvious design decision CLAUDE.md's `@ref` rule exists for.
- **Consider naming the acceptance-note author for window-days accounting.** The acceptance note must record remaining window days; given single-person governance, say who computes it and where it lives (the document header? `llp/reviews/`?) so it is not skipped.
- **Novel, slightly non-standard idea:** treat the broker's stage-1 trace format as a product asset, not spike scaffolding — define it as the canonical "display bring-up recipe" format that any future device lane (Pixel, Fairphone 5 under outcome 3's 2026-08-26 Decision) must produce during bring-up. That turns the one component with unconditional value into cross-device infrastructure and makes the 2026-08-26 pivot Decision cheaper to execute.

## 5. Open questions

The document's own eight open questions are good; these are additional:

1. Can Gate A item 2 be satisfied at all, given the adverse composer finding? Is there any named smaller extracted-library candidate today, or is the honest current state "reconnaissance only," which would make the island slot's conversion on 2026-08-05 a near-certainty worth stating?
2. What does "Accepted" operationally mean under single-person governance — is completion of the multi-model review loop plus owner sign-off the definition, and is that written anywhere binding (LLP 0001 is itself still Draft)?
3. Are the required co-acceptance edits to LLP 0138 (Tier 3 precondition incorporation or Tier 3 D6-credit denial; near-miss provisional-state mirroring) drafted yet? Both were verified absent from 0138 as written; acceptance by 2026-07-27 requires them to exist within days.
4. For the second-operator reproduction requirement: is the intended lawful path "a second operator who owns their own Nothing 4a Pro extracts their own artifacts," and if so, does the project actually have such a person available inside the window, or is the single-operator evidence limitation the realistic outcome?
5. Under outcome 3, does any Tier 3 obligation survive for the research-only Nothing fleet (the "persist" clause says the Tier 3 contract persists as long as the substrate exists) — and who maintains the update/security-response ownership for a device that is no longer schedule-driving?
6. Should the 2026-08-26 pivot-target Decision's hardware order be placed now, in parallel, as open question 6 hints — and if so, does placing an order require any decision authority before outcome 3 is recorded?

## 6. Readiness verdict

VERDICT: NOT READY

The proposal itself is sound and I expect a lightly revised r5 to be acceptable, but two verified material correctness errors remain in r4: the run-104 fd-close attribution contradicts the cited evidence document (and is presented in the revision history as a correction), and the outcome-reconciliation list falsely states that Active LLP 0133 already carries its acceptance-time authority note, contradicting both 0133's actual text and 0137's own acceptance machinery. In a Decision whose entire posture is evidentiary precision — and which requires future spike packets to cite run IDs from the very document it misquotes — these must be fixed before acceptance. The budget-arithmetic concern (C3) additionally needs a stated aggregate so the accepting authority knows the island spike is close to structurally foreclosed before binding the window. All three fixes are small and none undermines the decision's substance; concerns C4-C6 and all Suggestions are non-blocking polish.

### Orchestrator verification notes (round 4)

Spot-checks and one adjudication by the orchestrating session:

- **C1 adjudication — the reviewer's claim is partially incorrect.** The run-104 post-child-exit state drop **is** recorded in the corpus, in LLP 0120's D3 run log (line 624): "`104` extended the window: ... the parent later observed the state drop after the child exited, identifying fd/process lifetime as a measurement hazard." The reviewer checked `docs/nothing-phone-4a-pro-display-path-decision.md`, whose summary (line 15) indeed describes 103/104 only as all-plane pre-null pruning and does not mention the drop. So 0137 r4's attribution is *supported by LLP 0120 but not by the display-path doc*, and 0137's text names no source — a genuine ambiguity worth fixing (cite LLP 0120 explicitly), but not a fabricated claim, and the r4 revision-history line was a correction against LLP 0120's record. The round-3 Codex review's original attribution ("LLP 0120 §D3 records run 104...") was accurate.
- **C2 confirmed:** LLP 0133 contains no reference to LLP 0137 or any authority note; the phrase "already carrying its acceptance-time authority note" is wrong as present-tense fact (it was intended as "will by then," but that is not what it says). ✔
- **C3 arithmetic confirmed** from r4's own numbers (≈19 person-days across Tier 3 + island prerequisites + spike, most due by 2026-08-05). ✔
- **C5 confirmed:** both documents are untracked in git. ✔
- **C6(i) confirmed:** the composer static run doc says "SDM/HWC." ✔

Two of six concerns (C1 as stated) required adjudication; the rest verified.

## Round 5 — 2026-07-20

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose agent, model `claude-fable-5`), new context, spawned from the same orchestrating `llp-super-refine` session; session-inherited reasoning effort
- **Date:** 2026-07-20
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r5, commit `575e6f8`
- **Redaction:** none — repository read directly; nothing sent off-machine
- **Method:** same brief as prior rounds, with the independence rule forbidding `llp/reviews/0137-*`; not shown any prior round's findings.

### Verbatim review

All five verification reports are complete. I now have everything needed to write the review.

---

# Independent Review: LLP 0137 (r5, commit 575e6f8) — Kernel and Vendor HAL Bootstrap Substrate

## 1. Overall assessment

This is a strong, unusually honest decision document, and the underlying proposal is a good idea. The project's real situation — a "mainline-only" architecture story (LLP 0002, LLP 0016, LLP 0039) coexisting with a working Nothing lane built on a stock-KMI GKI kernel and 170 stock vendor modules — is exactly the kind of implicit drift that corrodes a decision log, and LLP 0137 names it plainly and ends it with dated machinery. The core moves are all correct: separating product architecture from bootstrap substrate; a four-tier substrate vocabulary with an explicit warning that tier order ranks entanglement rather than security exposure; staged admission gates that fix the circular-conformance problem; an operation-mediating broker with a single no-bypass fd topology grounded in the actual fd-close evidence; and a calendar timebox that the document explicitly owns as its own substitution for LLP 0133's and LLP 0136's undated triggers rather than pretending those triggers fired.

I verified the document's load-bearing claims against the sources, and the verification results are unusually good for a document of this density. The run attributions match LLP 0120's D3 run log exactly (run 104's parent-observed state drop, run 105 as the held-open control, runs 121/122 confirming release after fd close, at lines 624–636), and the sourcing note — that the display-path doc's summary describes 103/104 only as pre-null pruning while the drop observation lives in LLP 0120's record — is itself correct as stated. The `num_bl_frames` caveat matches LLP 0120's static SDE counter closure verbatim. The code-status admissions are accurate: `expose-init.c`'s `load_stage0_vendor_modules()` (lines 2635–2725) counts failures and continues; the initramfs script warns-and-continues on missing `pcie-pdc.ko`/`qcom_glink_spss.ko` (build-nothing-phone-builtin-initramfs-boot-probe.sh lines 973–977); and `DISABLE_MODULE_SIG_PROTECT` defaults to 1 in the source-kernel build (line 312). The characterizations of LLPs 0001, 0002, 0016, 0039, 0059, 0089, 0091, 0104, 0114, 0117, 0118, 0133, 0134, 0136, and 0138 all check out, including the subtle ones (0059's "would warrant its own architectural RFC" is verbatim; 0016 does name Nothing "the primary bring-up and shipping target"; 0138 genuinely does not carry the Tier 3 contract, exactly as the document's "known gap" admits).

The remaining problems are few but real. The most important is an ordering incoherence between Gate A's brokerability proof and Gate B0: the proof requires executing a vendor entry point, but the gate that authorizes any vendor execution — including the owner-signed rights determination — is defined as a *later* gate that "an earlier gate never implies." As written, the document's own sequencing would permit (or at least fails to clearly forbid) vendor code execution before the rights determination it elsewhere treats as a hard precondition. Second, one factual claim (fingerprint support inside the 170-module closure) is not verifiable from any artifact in the repository. Third, there are several minor wording drifts against sources that matter only because this document demands pinning-level precision of itself. All are cheaply fixable; none undermines the decision's direction.

## 2. Strengths

- **The document tells the truth about its own gap between policy and code** ("Stock-KMI kernel-module contract" → "Current implementation status, owner, and precondition"). Every stated deficiency was verified true in the repository: fail-open module loading in `expose-init.c`, warning-only dependency closure naming the exact missing modules, and signature protection disabled by default. Very few decision documents audit their own codebase this honestly.
- **Evidence handling is precise** ("Interface and isolation contract" → handoff paragraph; "Conformance suites" item 2). The run 104/105/121/122 attributions, the explicit correction that the fd-close observation is sourced to LLP 0120's D3 run log rather than the display-path doc's summary, and the `num_bl_frames` interpolation-counter caveat all match the primary records exactly. The handoff-survival preflight is correctly framed as a disproof criterion for a hypothesis the evidence is currently adverse to.
- **It owns its trigger substitution** ("Context"). The restatement of LLP 0133's three triggers matches LLP 0133 lines 157–159 including qualifiers, and the document explicitly concedes none has fired and that the timebox is its own contribution. Same for LLP 0136's conjunctive gate. This converts what could have been a rationalization into an accountable opportunity-cost decision — and LLP 0136's gate table (line 700) does in fact prescribe writing exactly this Decision.
- **The staged gates fix real defects** ("Vendor-island admission gates"). Splitting authorization-to-build from authorization-to-execute from authorization-to-credit removes the circular conformance precondition, and the Gate A conversion date with automatic, no-action-needed conversion is well-designed against deadline-pressure renegotiation — as is the pre-written collision-priority rule.
- **"Aggregate budget honesty" is exemplary decision hygiene.** Stating that the island spike is "close to structurally foreclosed as written," and that outcome 3 is the anticipated default, prevents the gate from being misread as neutrally balanced. The arithmetic is correct given LLP 0138's two-attended-sessions cap (0138 line 56) and protected host cadence (line 57).
- **The activation matrix confronts partial-acceptance states** ("Dated closure and pivot gate"), including the one cell the document honestly cannot bind (0138-only acceptance), routed through co-acceptance requirements rather than papered over. Verified: LLP 0138 indeed lacks any independent Tier 3 fail-closed contract and even permits Tier 3 stock-KMI modules "under existing rules" in native-only mode (0138 lines 48–49) — precisely the gap 0137 flags.
- **The security framing is sophisticated**: the tier-order caveat that Tier 3 kernel-context code can exceed Tier 4's attack surface; the "artifact consistency, not adversarial integrity" admission about digest manifests under an unlocked boot chain; and the no-bypass single-topology broker rule with fd-holding for its lifetime, directly motivated by the fd-close evidence.
- **Cross-document arithmetic quietly works**: the two prioritized native candidates plus one spike exactly fit LLP 0138's "at most three display experiments in total" budget (0138 line 200).

## 3. Concerns

**C1. Gate A's brokerability proof requires vendor execution before any gate authorizes vendor execution — material.**
Evidence: Gate A ("Vendor-island admission gates") requires that "the chosen entry point loads against the proxy boundary, receives no real DRM fd, completes one benign typed operation, and demonstrably rejects an undeclared ioctl or property payload." Loading a proprietary entry point and completing an operation *is* vendor code execution, in whatever environment it runs. But the gates are declared strictly ordered ("Each gate authorizes strictly more than the previous one, and an earlier gate never implies a later one"), and Gate B0 is the gate for "any vendor execution," carrying the pinned digests (item 7), the owner-signed execution-rights determination (item 8), and the minimum profile (item 9). As written, either (a) the brokerability proof can be run without B0's rights determination — contradicting the document's own principle that "Recording unresolved uncertainty does not authorize execution" and B0's opening rule that "No vendor code executes under Expose in any gap between gates" — or (b) Gate A cannot be completed before Gate B0, contradicting the strict gate ordering. The document never says which.
Resolution criteria: one clarifying edit stating explicitly that the brokerability proof is executed only after Gate B0's requirements (items 7–9) are satisfied for the artifacts involved — i.e., Gate A's non-execution items can be assessed first, but Gate A *passes* only once the proof has been run under B0 authority — or, alternatively, defining a strictly non-executing (static/linker-level) form of the proof for Gate A and moving the executed proof into B0/B1. Either resolves it.

**C2. The fingerprint-in-the-closure claim is not verifiable from any repository artifact — minor.**
Evidence: The Tier 3 contract states "the current 170-module Nothing closure is a combined display/touch/GPU/etc. set (it includes, for example, fingerprint support)." The display-path doc describes the closure's contents as "the display, panel notifier, touch, and DRM stack" (line 93) and never ties fingerprint to it; no in-repo module list for Nothing exists (the closure is the device's stock `modules.load`, consumed at build time), and the only `goodix` hit in the repo is an unrelated touch grep pattern in `collect-nothing-phone-probe-evidence.sh` line 128. The claim may well be true of the stock list on-device, but the repository cannot show it, and this document elsewhere holds itself to citable-evidence standards.
Resolution criteria: either cite the artifact (e.g., commit the current stock `modules.load` snapshot or an evidence-bundle reference naming the fingerprint module), or soften to a verifiable statement ("a combined multi-subsystem set not audited down to per-subsystem need").

**C3. Quoted and named constructs attributed to other documents are paraphrases, not their text — minor.**
Evidence: (a) The near-miss clause invokes "LLP 0120's 'intentionally descoped partial demo'" in quotation marks; LLP 0120's actual label is "Partial demo recorded and intentionally descoped" (line 1003), and its other outcome labels are "All lanes hit hard walls" and "Plan superseded," not the paraphrases used in outcome 3. (b) The Context section names LLP 0136's "earlier disjunctive D3 work gate" and "fallback-decision gate"; LLP 0136 defines neither label — the earlier disjunction is a D3 *cost-estimate* condition ("gated on one of three things landing," lines 270–274) and the conjunctive condition is a row in its Decision-gates table (line 700). The substance of both characterizations is correct. This matters only because the document (rightly) requires pinning LLP 0120 by commit precisely so contracts cannot drift; quoting labels that don't exist verbatim invites exactly the ambiguity pinning is meant to prevent.
Resolution criteria: match LLP 0120's outcome labels verbatim (or drop the quotation marks), and mark the 0136 gate names as this document's own shorthand.

**C4. Absolute-date machinery has no anchor in LLP 0138's relative-day schedule — minor.**
Evidence: The Gate A conversion date and Tier 3 deliverable date (2026-08-05) appear only in 0137; LLP 0138 contains no 2026-08-05 and schedules by "day 1 / day 3 / day 7 / Week 2 / Weeks 3–4" (0138 lines 39–40, 472–513), with days anchored to acceptance — which may occur any time up to 2026-07-27, or later under the late-acceptance row. The acceptance-requirements list in "Dated closure and pivot gate" enumerates several co-acceptance obligations (0120 pinning, authority notes, 0138's Tier 3 incorporation, near-miss mirroring) but not reconciliation of 0138's relative schedule against 0137's absolute dates, so "day 7" work in 0138 could straddle 0137's conversion date without either document noticing.
Resolution criteria: add one item to the acceptance requirements: the acceptance change maps LLP 0138's day/week schedule onto 0137's absolute dates (or restates 0137's dates as offsets from the same anchor).

**C5. The document performs scheduling work it assigns to LLP 0138 — minor.**
Evidence: "LLP 0138 owns the remaining lane allocation, experiment count, and operator schedule so those operational rules have one source of truth" — yet 0137 itself fixes per-task person-day ceilings, a collision-priority rule, the default first in-window device step, and the 2026-08-05 dates. These are defensible as decision-level constraints rather than scheduling, and the spheres are mostly separable, but the boundary is asserted rather than defined, and a future conflict (e.g., 0138 reallocating a session that 0137's collision rule protects) has no stated tiebreaker beyond the collision paragraph.
Resolution criteria: one sentence stating the precedence rule in general form (e.g., 0137's dated gates and priority defaults bind; 0138 allocates everything within them), rather than only for the one named collision.

No blocking concerns. The decision's direction, evidence base, and safety architecture are sound.

## 4. Suggestions (non-blocking)

- **Pre-draft the acceptance change now.** The acceptance transaction is heavy — accept/pin 0120 by commit, authority notes on 0002/0016/0059/0133, 0138's Tier 3 incorporation and near-miss mirroring, window-days-remaining note, and (per C4) schedule reconciliation. Drafting it as a ready-to-apply change alongside this Decision converts a deadline-pressure task into a review task and directly protects the 2026-07-27 date.
- **Make open question 6 an action.** The document itself notes "ordering hardware in parallel with the Decision may be cheaper than losing window days to shipping." Ordering a Fairphone 5 (LLP 0117's leading second-device candidate) now is cheap, reversible, and hedges the anticipated-default outcome 3; waiting for the 2026-08-26 Decision to trigger procurement burns exactly the calendar this document exists to stop burning.
- **Machine-readable activation state.** The activation matrix, gate states, conversion dates, and provisional near-miss state are all mechanically checkable. A small YAML/JSON "decision ledger" (alongside the machine-readable Tier 3 manifest the document already prefers) would let LLP 0138's verification spine — or a pre-commit check — refuse D6 credit claims in disallowed states, replacing prose-enforced discipline with tooling, which matters given the acknowledged governance concentration.
- **Lean harder into the instrumented-stockcert oracle as the window's primary product.** The document already makes its preflight the default first device step; consider stating that a captured stock-side bring-up trace is a *success condition of the window in its own right* (it survives outcome 3 and prices any future native replay), so the outcome record can distinguish "pivoted with the map in hand" from "pivoted blind." One nuance to carry into the preflight plan: LLP 0114's `bootimg-modsigdiag-001` instrumentation vehicle intentionally did not reach boot-complete, so "stockcert boot + instrumentation patch" is a genuinely untested combination — the document's "could" hedge is correct and worth preserving through any future revision.
- **Terminology nit:** the display-path doc attributes the missing policy to "Android display userspace" / "Android/HWC" (lines 1051, 1240); 0137 says "Qualcomm's SDM userspace." Same substance; aligning wording avoids a reader concluding they name different components.

## 5. Open questions

The document's own eight open questions are well-chosen (the candidate-capsule and blocker-location questions are the load-bearing ones). Beyond those:

1. Which environment does the Gate A brokerability proof run in — device, bench aarch64, or host emulation — and does each environment carry the same B0 rights-determination burden? (Follows from C1; host-side capsule reconnaissance could also relieve attended-session pressure.)
2. If the island slot converts on 2026-08-05, does the freed third slot in LLP 0138's three-display-experiment budget become available for an additional native candidate, and who decides?
3. How many of the Tier 3 negative tests (identity mismatch, wrong-slot, load failure, evidence-write failure) can be executed on bench/emulation versus consuming attended device sessions — i.e., is the four-person-day/2026-08-05 Tier 3 deliverable actually schedulable under the session cap alongside the two native candidates?
4. Under the near-miss clause, who adjudicates on day seven whether the revalidated artifact classes are "complete," given that author, owner, and accepting authority are one person and the auto-conversion is the only backstop?
5. What is the disposition of already-collected vendor-adjacent artifacts (e.g., the composer static-review evidence bundles) under the Gate B0 rights framework — are past analysis artifacts grandfathered, or does the rights determination apply retroactively before they may seed the capsule?
6. Does the stock `modules.load` that defines the 170-module closure get snapshotted into the repository (or an evidence bundle) as part of the Tier 3 manifest work, so the allowlist curation has a pinned baseline? (Currently it is consumed live from the partition at build time.)

## 6. Readiness verdict

VERDICT: NOT READY

The proposal is directionally right, exceptionally honest, and nearly all of its dozens of cross-document and code-level claims verified exactly against their sources — this is close to acceptance quality. But one material coherence/safety concern remains unresolved: as written, Gate A's brokerability proof requires executing vendor code while the strictly-later Gate B0 is the sole gate authorizing any vendor execution and carrying the owner-signed rights determination (C1). In a document whose central contribution is that vendor execution happens only in a declared order under declared authority, an internal ordering that permits — or fails to clearly forbid — pre-rights-determination vendor execution must be fixed before acceptance. The fix is a single clarifying edit; the remaining concerns (C2–C5) are minor and could be resolved in the same revision or clearly labeled as non-blocking polish. With C1 resolved, I would expect the next revision to be READY.

### Orchestrator verification notes (round 5)

Spot-checks by the orchestrating session:

- LLP 0120 line ~1003: the actual outcome label is "Partial demo recorded and intentionally descoped" (with "All lanes hit hard walls," "Plan superseded") — C3's paraphrase point confirmed. ✔
- `collect-nothing-phone-probe-evidence.sh` line 128: `goodix` appears only in a grep pattern; no repo artifact ties fingerprint modules to the 170-module closure (LLP 0122 mentions `goodix_fp` in stock logs, not in the closure list) — C2 confirmed; the claim should be softened or cited. ✔
- Display-path doc line 93 describes the recovery module list as "the display, panel notifier, touch, and DRM stack" — as quoted. ✔
- C1 confirmed by inspection: the r5 brokerability proof does require loading and executing the vendor entry point while sitting inside Gate A, before B0's rights determination — a genuine r5-introduced ordering incoherence. ✔

No decisive factual claim in the round-5 review was found to be incorrect.

### Round 5 — final emission (same reviewer session)

**Orchestrator note:** as in round 2, the round-5 reviewer session stopped twice; the review above was its interim emission and the fuller review below, emitted after its verification sub-tasks completed, supersedes it as the operative round-5 verdict (both preserved verbatim). The verdict is unchanged (NOT READY) but the concern set differs: the final emission **retracts** the interim C2 (fingerprint unverifiable) — it verified `goodix_fp.ko` in the display-path doc's closure lists (lines 116/173/198) — and adds a Tier-3-deadline default gap (final C2) and stale gate cross-references (final C3). **Correction to the interim verification notes above:** the orchestrator's "C2 confirmed" note was based on incomplete greps (`goodix` only); `goodix_fp` does appear in the display-path doc's module lists, so the fingerprint-in-closure claim in LLP 0137 is verifiable and correct as written.

### Verbatim review (final emission)

All verification is complete. Every load-bearing claim in LLP 0137 has been checked against the cited sources and the code. I can now write the review.

---

# Independent Review — LLP 0137 (r5, commit 575e6f8): Kernel and Vendor HAL Bootstrap Substrate

## 1. Overall assessment

This is a strong, unusually honest decision document, and the core proposal is a good idea. The project has been running for months on a substrate (source-built Android common kernel, stock-KMI vendor modules, proprietary firmware) that flatly contradicts what its Accepted/Active architecture documents say ("Expose builds on **mainline Linux**, not… Android's long-lived kernel fork" — LLP 0016, "Kernel foundation" section, and LLP 0002/0039). LLP 0137's central move — legalize the substrate explicitly, tier it, bound it to one device and one window, and attach a hard calendar pivot — is the right structural correction. The document's second major virtue is that it owns its own reasoning: it states plainly (Context) that none of LLP 0133's three reopening triggers has fired and that LLP 0136's conjunctive fallback gate has not fired, and that the timebox is a substitution driven by opportunity cost, "this Decision's own contribution and responsibility." I verified LLP 0133's trigger list (lines 155–161) and LLP 0136's two gates (the disjunctive D3 work gate at line ~271 and the conjunctive fallback-decision row in its gate table, which does prescribe "Write a Decision LLP" of exactly this kind), and 0137's characterizations are accurate, qualifiers included.

The factual spine holds up under adversarial checking, which is rare for a document this dense. The run-104 sourcing note is exactly right: LLP 0120's D3 run log records the parent observing the latched display state drop after its child exited, run 105 as the held-open control, and runs 121/122 confirming release on fd close, while `docs/nothing-phone-4a-pro-display-path-decision.md` describes 103/104 only as pre-null pruning. The Tier 3 "current implementation status" paragraph is accurate against the code: `src/phase0/nothing-builtin-init/expose-init.c` counts `modules_failed` markers and continues boot (the display doc's own run records show "170 requested, 166 loaded, 4 failed" with boot proceeding); `scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh` line 974 skips `pcie-pdc.ko`/`qcom_glink_spss.ko` with a warning; `scripts/build-nothing-phone-source-kernel-boot-probe.sh` defaults `DISABLE_MODULE_SIG_PROTECT=1`. The composer-service claim matches the static-review artifact verbatim ("The composer service is a binder front end above SDM/HWC," `docs/d6-fleet/runs/20260504T112424Z-n-silver-gralloc-qos-composer-static.md`, line 87). The 170-module closure does include `goodix_fp.ko` (display doc, lines 116/173/198).

My remaining concerns are not about direction or honesty but about two coherence seams left by the r5 gate restructuring: the Gate A brokerability proof appears to require vendor execution that only Gate B0 authorizes, and the interaction between the Tier 3 hardening deadline, the expiring lab exception, and the two prioritized native candidates (especially the instrumented-stockcert oracle) is underspecified on exactly the path the document itself predicts will be the actual in-window work. Both are one-paragraph fixes. Beyond those, the document's biggest structural oddity — spending roughly half its normative machinery on an island spike it admits is "close to structurally foreclosed as written" — is defensible because that machinery doubles as the template for any future island Decision, but the expected-path content (Tier 3 hardening plus native candidates) deserves the same finish quality the island got.

## 2. Strengths

- **Truth-telling about the substrate** (Summary; Context). The gap between LLP 0016/0002/0039's mainline claims and the actual GKI/stock-KMI reality is real and verified; ending "undated drift" is the document's most valuable act.
- **Accurate representation of every governing document I checked.** LLP 0001's Decisions-don't-need-review statement (0001 line 149) with a justified exception; LLP 0059's GKI rejection (0059 line 279 ff.) and the "would warrant its own architectural RFC" condition (0059 line 15), honored by the Scope section; LLP 0089's "native-only for critical subsystems" Reference posture and "compositor and display ownership" remain-native list (0089 lines 52–54, 186), handled by an explicitly named, bounded exception; LLP 0136's gate table; LLP 0138's tombstone rule, 2026-07-27 date, and "D6 achieved, with the compatibility dependency stated prominently" disposition row (0138 line 241) — all verbatim-verified.
- **Evidence-grounded design of the display island** (Interface and isolation contract; Display authority matrix). The single no-bypass broker-holds-all-fds topology is directly motivated by the verified fd-close state-release evidence (LLP 0120 runs 104/105/121/122), and the handoff-survival preflight is correctly framed as a disproof criterion, not an assumption. The `num_bl_frames` caveat matches LLP 0120's static SDE counter closure.
- **Honest risk taxonomy** (Permitted substrate tiers). The statement that tier order ranks entanglement, not security — and that Tier 3 kernel-context code can be worse than a sandboxed Tier 4 executable — is correct and rarely said out loud.
- **Self-enforcing defaults** (Gate A conversion date; near-miss clause; activation matrix; collision-priority rule). Writing the deadline-pressure decisions now, with auto-conversion requiring no owner action, is the right mitigation for the acknowledged governance concentration (Costs and risks).
- **The activation matrix's honesty about its own limits** — an unaccepted document cannot bind the 0138-only path, and 0138 indeed does not carry the Tier 3 contract (0138 line 48 permits "Tier 3 stock-KMI modules" under "existing rules"); routing the fix through the co-acceptance change is correct.
- **Aggregate budget honesty** (Dated closure section). Stating that the island spike is close to structurally foreclosed, so the accepting authority binds the window knowingly, is exemplary decision hygiene.

## 3. Concerns

**C1 — Gate A's brokerability proof requires execution that only Gate B0 authorizes (material).**
Evidence: Gate A (Vendor-island admission gates) requires a brokerability proof in which "the chosen entry point loads against the proxy boundary… completes one benign typed operation" — that is vendor code executing, on device or bench. But the same section says "No vendor code executes under Expose in any gap between gates" and defines Gate B0 as "authorization for **any** vendor execution," including its owner-signed rights determination (item 8). As written, passing Gate A (required by 2026-08-05 to avoid slot conversion) needs an act that B0 must first authorize, yet the gates are presented as strictly ordered A → B0 → B1 → C with "an earlier gate never implies a later one." Resolution: one sentence stating either (a) the brokerability proof is executed under Gate B0 authority, making B0's items 7–9 effective prerequisites of Gate A completion before the conversion date, or (b) the proof may be satisfied without vendor execution (e.g., static closure analysis plus a stub-linked load on a bench host is explicitly out — or in — of scope), and reorder or cross-reference the gates accordingly.

**C2 — The expected path (Tier 3 hardening + native candidates) has an unstated failure default and a scope ambiguity (material).**
Evidence: The Tier 3 lab exception expires "when the deliverable lands or on 2026-08-05, whichever is first," and the contract is a precondition for Tier 3 D6 credit. Two gaps: (a) If the hardening deliverable itself misses 2026-08-05 and no display success has occurred, the document never states the default — presumably no further Tier 3 runs of any kind, ending the device window two weeks early — whereas the analogous Gate A miss gets an explicit named conversion. (b) The instrumented-stockcert oracle (named "the default first in-window device step") boots *stock Android* under an instrumented kernel; whether that run is governed by the Tier 3 contract/lab exception at all is unstated. Under a broad reading, a missed hardening deadline forecloses the document's own preferred native candidate; under a narrow reading it doesn't. Since the document itself predicts (Aggregate budget honesty) that Tier 3 hardening plus the two native candidates are "the expected actual in-window device work," this ambiguity sits on the most probable execution path. Resolution: add (a) an explicit Tier-3-deliverable-missed default mirroring the Gate A conversion pattern, and (b) one sentence classifying the stockcert-oracle and bus-side-observation runs relative to the Tier 3 contract and the lab exception's expiry.

**C3 — Stale gate-item cross-reference and residual "Gate B" naming after the r5 split (minor).**
Evidence: The Conformance suites section cites "Gate A item 5 and Gate C item 10," but after the B0/B1 renumbering, item 10 is Gate B1's broker requirement; Gate C's conformance requirement is item 11. The same section requires "fixtures… before Gate B," and the broker is budgeted "as a pre-Gate-B bounded support task" — "Gate B" no longer exists as a single gate. Resolution: renumber the citation to item 11 and disambiguate "Gate B" to B0 or B1 (fixtures before B0 appears intended, since B0 runs precede B1).

**C4 — Post-window dated obligations have no named tracking home (minor).**
Evidence: The document creates obligations that outlive it: the 2026-08-26 target-or-host-only Decision (outcome 3), the 2026-09-02 successor-Decision deadline (outcome 1), the seven-day near-miss gate, and its own append-outcome-then-Supersede/Tombstone rule — while also allowing itself to be Tombstoned at close-out. LLP 0138's close-out checklist is the natural carrier but is not explicitly assigned these dates. Resolution: name the surviving document (presumably 0138's close-out or the outcome record itself) that carries each post-2026-08-19 date, so a Tombstoned 0137 cannot orphan them.

**C5 — Expiring machinery outweighs persistent content (minor, decision-quality).**
Evidence: By its own Scope section, the admission gates, activation matrix, and window machinery expire on 2026-08-19, and by its own budget honesty the island they govern will likely never run; the persistent content (tier vocabulary, Tier 3 contract, provenance rules) is a minority of the text. This is not wrong — the machinery is the template for the standing RFC — but it makes the document harder to review and increases the chance the durable norms get Tombstoned along with the dead spike. Resolution (non-blocking): none required now; at close-out, extract the persistent norms into the standing RFC skeleton the Scope section already names, rather than leaving them inside a Superseded decision.

Nothing in the document strikes me as definitely wrongheaded. The one candidate — authorizing an elaborate spike the document expects to be foreclosed — survives scrutiny because the alternative (silently not authorizing it) would leave "we never really tried the island" as a permanent reopening argument; a self-converting authorization that expires unused closes that argument cheaply.

## 4. Suggestions

- **Mechanize the calendar.** The Decision's integrity rests on unattended date-triggered defaults (Gate A conversion, lab-exception expiry, near-miss day-seven auto-conversion, window end). Encode them in a small machine-readable manifest checked by LLP 0138's verification spine or CI, emitting a dated no-op record when a gate passes without action. Given the acknowledged single-person governance, a mechanical witness is worth more than another paragraph of prose.
- **Start the bench-only prerequisites immediately.** The document already notes host implementation, fixtures, broker stage 1, and manifest curation "require no new authority and may begin before acceptance." Given the ~19-person-day math, this is the difference between the spike being notionally and actually possible; consider listing them in 0138's workstream table now.
- **Elevate the oracle from candidate to centerpiece.** The instrumented-stockcert oracle is the highest-leverage artifact in the whole plan: it seeds the broker allowlist, the native replay recipe, and the Gate A capsule signal simultaneously, with zero vendor execution under Expose. Consider making its feasibility preflight the explicit first deliverable of the window (with its own mini-deadline), not just "default first step."
- **Order pivot hardware now.** Open question 6 already observes that ordering a mainline-friendly device (Fairphone 5 per LLP 0117) in parallel is cheaper than losing days to shipping; converting that observation into a pre-authorized purchase (hardware acquisition needs no architectural authority) would make the 2026-08-26 Decision real rather than aspirational.
- **Non-standard idea — synthetic-endpoint capsule screening on host.** Since the broker topology already contemplates "a synthetic/virtualized endpoint, never a real fd," build the stage-1 trace oracle against `vkms` on an aarch64 bench host and attempt vendor-library loads there first (under the B0 rights determination). A capsule that cannot even initialize against a synthetic endpoint dies for free, before any attended phone session — turning Gate A screening into unattended bench work.
- **Non-standard idea — pre-register the outcome record now.** Draft the empty 2026-08-19 outcome record (all three branches, blanks for run IDs) and commit it with the acceptance change. Filling in a pre-registered form under deadline pressure is far more drift-resistant than composing one.

## 5. Open questions

The document's own eight open questions are well chosen (capsule identity, blocker location, handoff survival, buffer contract, stockcert coverage, pivot target, rights, Community budgets). I would add:

1. When the hardening deliverable and the lab exception both expire on 2026-08-05, what exactly may still touch the Nothing device — and are the stockcert oracle and bus-side observation inside or outside that boundary? (C2.)
2. Under which gate's authority does the Gate A brokerability proof execute, and can any part of it be satisfied without vendor execution? (C1.)
3. Is Gate B0 item 8's second-operator lawful-artifact path satisfiable at all for this device? If it is likely unsatisfiable, outcome 2 is unreachable regardless of engineering success (its non-operator reproduction requirement comes from LLP 0120's contract), and the window should be planned as outcome-1-or-3 from day one.
4. Who reviews and accepts by 2026-07-27? With author, owner, and accepting authority the same person, is the acceptance note itself the only artifact distinguishing "reviewed and accepted" from "self-declared"? Does the multi-model loop constitute the acceptance evidence?
5. Which surviving document carries the 2026-08-26 and 2026-09-02 obligations if this Decision is Tombstoned at close-out? (C4.)
6. LLP 0120 remains Draft and is being pinned by commit — but who owns updating 0120 itself if the pinned revision and its live text diverge during the window?

## 6. Readiness verdict

`VERDICT: NOT READY`

The document's direction, honesty, safety posture, and factual accuracy are excellent — every load-bearing claim I adversarially checked against LLP 0001/0002/0016/0039/0059/0089/0091/0104/0114/0117/0118/0120/0133/0134/0136/0138, the display-path decision doc, the composer static-review artifact, `expose-init.c`, and the build scripts is correct, including the subtle run-104 sourcing distinction. But two material coherence gaps remain in r5 as committed: the Gate A brokerability proof requires vendor execution that only Gate B0 authorizes (C1), and the Tier 3 hardening deadline's failure default and its applicability to the document's own preferred native candidates are unspecified on precisely the execution path the document predicts is most likely (C2). Both are narrow, both sit on normative text that will govern real device work inside a 30-day window, and both are resolvable with a few sentences; with C1 and C2 fixed (and ideally the C3 renumbering), I would expect the next revision to be READY.

### Orchestrator verification notes (round 5, final emission)

- `goodix_fp.ko` confirmed in the display-path doc at lines 116 (recovery `modules.load.recovery` list), 173, and 198 — the final emission's fingerprint verification is correct and the interim emission's C2 is retracted. ✔
- Stale cross-references confirmed in r5: "Gate A item 5 and Gate C item 10" (line 607), "required before Gate B" (line 609), "pre-Gate-B bounded support task" (line 532). ✔
- The C1 ordering gap and C2 deadline-default/classification gaps confirmed by inspection of r5's text. ✔

No decisive factual claim in the final emission was found to be incorrect.

## Round 6 — 2026-07-20

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose agent, model `claude-fable-5`), new context, spawned from the same orchestrating `llp-super-refine` session; session-inherited reasoning effort
- **Date:** 2026-07-20
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r6, commit `332b358`
- **Redaction:** none — repository read directly; nothing sent off-machine
- **Method:** same brief as prior rounds, with the independence rule forbidding `llp/reviews/0137-*`; not shown any prior round's findings. Given the established stock-config fact (missing PID_NS/CGROUP_PIDS/CFS_BANDWIDTH) as background rather than re-verifying the out-of-repo file.

### Verbatim review

Here is my review.

---

# Independent Review — LLP 0137: Kernel and Vendor HAL Bootstrap Substrate (r6, commit 332b358)

## 1. Overall assessment

This is an unusually rigorous and self-aware Decision. Over five review rounds it has grown into a ~1200-line document that legalizes a bounded Android-derived bootstrap substrate for one device (Nothing 4a Pro) and one display-island spike, inside a hard 2026-08-19 timebox, while re-anchoring "mainline" as a destination rather than a per-image prerequisite. The central move — separating **product architecture** from **bootstrap substrate**, ranking dependencies into four tiers, and gating any vendor execution behind staged admission gates and an operation-mediating broker — is sound and materially better than the undated, trigger-based drift it replaces. I verified its factual claims against the documents it cites (0001, 0002, 0004, 0011, 0016, 0039, 0059, 0089, 0091, 0104, 0114, 0117, 0118, 0120, 0122, 0133, 0134, 0136, 0138, and the Nothing display-path doc) plus the actual stage0/initramfs/kernel-build code. **Every load-bearing cross-document claim I checked is accurate**, including subtle ones the document deliberately hedges (e.g., that the display-path doc's summary describes runs 103/104 only as all-plane pre-null pruning while the run-104 state-drop and the run-121/122 fd-close observations live in LLP 0120's D3 run log — confirmed at 0120 lines 624/634/636; the num_bl_frames SDE-counter closure at 0120:720; the stock GKI's missing PID-namespace/cgroup controls; the fail-open stage0 module loader; the source-kernel build defaulting to `DISABLE_MODULE_SIG_PROTECT=1`). This is a document that has earned trust on its facts.

The strongest thing about it is intellectual honesty: it states plainly (Aggregate budget honesty; Dated closure and pivot gate) that the island spike is "close to structurally foreclosed as written," that Gate A conversion is the expected path, and that outcome 3 (host pivot) is the anticipated default. It refuses to let a compliant island D6 restart Nothing's product schedule (outcome 2 inherits outcome 3's scheduling). That anti-motivated-reasoning discipline is exactly what a Decision this emotionally and financially loaded needs.

The weaknesses are the mirror image of that honesty. First, the document authorizes a large, elaborate machine (gates A/B0/B1/C, the broker, the authority matrix, ~19+ person-days) for an outcome it expects not to occur — a proportionality question it surfaces but does not fully answer. Second, and more concretely, its own safe operation is conditioned on a **heavy, not-yet-written co-acceptance bundle** (Tier 3 incorporation into 0138, 0120 git-pinning, authority notes on 0002/0016/0059/0133, schedule-to-date mapping, near-miss mirroring). Until that bundle exists and is verified, at least one activation cell leaves kernel-context vendor modules running under a fail-open loader with no hardening. These are resolvable, but they are open today.

## 2. Strengths (with citations)

- **Product/substrate separation and the tier ladder** (Terminology; Permitted substrate tiers). The four-tier ranking plus the explicit statement that tier order ranks "Android-architecture entanglement and migration distance, not security exposure" — and that a Tier 3 kernel module can be a *worse* attack-surface risk than a Tier 4 sandboxed binary — is a genuinely subtle, correct point that most compat-boundary designs get wrong.
- **Staged admission gates that dissolve the circularity** (Vendor-island admission gates). Splitting Gate B into B0 (any vendor execution, non-credit) and B1 (creditable) and making Gate A fully static resolves the "conformance-before-existence" paradox cleanly. The "no vendor code executes during Gate A" invariant is crisp.
- **Record-first broker and stock-side oracle** (Interface and isolation contract; native candidates a/b). The pass-through trace oracle → compiled-allowlist staging, and collecting the initial trace *stock-side* via the instrumented-stockcert kernel (0114's `bootimg-stockcert-001` + `bootimg-modsigdiag-001`, both verified real) so that no vendor code runs under Expose at all, is the best idea in the document. It carries native-migration value regardless of island outcome.
- **The single no-bypass DRM topology** (Enforcement; Display authority matrix). "The broker holds every real DRM primary/lease fd for its lifetime; handoff is an in-broker permission transition, never an fd transfer; a lease fd is a real fd and is never given to the island; broker death fails the island closed" is exactly the right containment invariant, and it is backed by the recorded fd-close state-release evidence (0120:634/636).
- **Operation-by-operation display ownership** (Display authority matrix) rather than a slogan, with panel-init/power/backlight assigned to the island as bounded mechanism-policy while composition, timing, page-flip scheduling, and DRM master stay with Expose — and honestly labeled as an exception to LLP 0089 (verified: 0089:186 "Reference: native-only for critical subsystems," and 0089's must-stay-native list includes display ownership and display timing policy).
- **Evidence discipline** (Conformance suites). Correctly retiring `num_bl_frames` as a universal pass condition per 0120's static SDE-counter closure, and treating engine-state readouts as path-specific diagnostics, prevents the suite from baking in an invalid invariant.
- **Honest expected-value framing** (Aggregate budget honesty; the outcome-3-default statements). The document tells the accepting authority the spike will probably not run, so the timebox is bound with eyes open.

## 3. Concerns

**C1 — [Material, safety+coherence] The 0138-only activation cell permits unhardened kernel-context vendor-module execution, and the fix is named but not written.**
Evidence: The activation matrix row "Not accepted / Accepted" says "LLP 0138's native-only closure rules govern… Known gap: LLP 0138 does not independently carry the Tier 3 fail-closed contract." The Tier 3 section concedes "an unaccepted document cannot bind that path, and LLP 0138 as drafted does not independently adopt this contract." I confirmed this against 0138 directly: its line 48 allows "Expose-native-userspace research… including Tier 3 stock-KMI modules" with no fail-closed precondition. Meanwhile the code is fail-open today (verified: `load_stage0_vendor_modules()` counts failures and continues boot; initramfs treats missing dep-closure as a warning; source build defaults to disabling `MODULE_SIG_PROTECT`). So if only 0138 is accepted, Tier 3 modules can load in kernel context with taint, no manifest verification, and no fail-closed behavior — the precise hazard 0137's Tier 3 contract exists to prevent.
Resolution: The pre-drafted acceptance change must actually incorporate the Tier 3 fail-closed precondition into LLP 0138 (or make 0138 deny Tier 3 D6 credit on its own authority) **before** either document is accepted, and this review should not treat the gap as closed until that 0138 edit text exists and is verified. The document asks for this ("Closing that gap requires LLP 0138 to incorporate the precondition…"); it just hasn't been produced.

**C2 — [Material, decision quality / proportionality] The document builds a large island apparatus for an outcome it expects to be structurally foreclosed, and does not decisively answer why that apparatus (as opposed to its persistent core) should be accepted now.**
Evidence: Aggregate budget honesty concedes ~19 person-days "before counting the source-kernel config delta and full requalification that Gate A item 8 now requires… which alone can rival the rest," inside "at most nine calendar days between the latest acceptance date and the Gate A conversion date," concluding the spike is "close to structurally foreclosed as written" with Gate A conversion "the expected path." Option D admits pivoting now "may be the right final result." The value the document claims for the machinery is real but mostly *native* (Tier 3 legalization/truth-telling; the trace-oracle/broker's native-migration value; pre-deciding the valuable-result disposition). The genuinely-needed, persistent items are separable from the expiring spike machinery — the document's own "What expires versus persists" paragraph draws exactly that line.
Resolution: Either (a) strengthen the positive case that the spike apparatus earns its complexity given the stated near-zero probability (e.g., quantify the value-of-information such that even an expected-to-convert slot is worth pre-authorizing), or (b) restructure so the persistent core (terminology, tier vocabulary, Tier 3 contract, provenance rules, dated pivot) is the Decision and the spike is a clearly-bounded appendix/spike-plan — accepted in the same atomic change, which preserves the atomicity the document wants (see C3).

**C3 — [Minor→material, coherence] The "must be one whole document for atomic acceptance" justification conflates atomic *acceptance* with single-*document* structure.**
Evidence: Scope and document type argues the material "is deliberately kept whole because the timebox only binds if the substrate legalization, the security/broker boundary, and the dated pivot are accepted **atomically** — splitting them invites partial acceptance." But the activation matrix already defines and handles multiple partial-acceptance states across 0137/0138, and acceptance changes routinely bind multiple documents at once (the document itself demands an atomic multi-document acceptance bundle touching 0002/0016/0059/0133/0120/0138). Atomic acceptance therefore does not require a single 1200-line artifact; a Decision + a bounded spike-plan accepted in one change would bind identically.
Resolution: Either accept the whole-document form explicitly on cognitive-load-for-a-solo-operator grounds (a legitimate but different rationale), or split per C2(b). If kept whole, drop the atomicity argument for the whole-document choice since it does not actually support it.

**C4 — [Material, feasibility] The blocker-location risk (Open Q2) could foreclose not just the island but outcome 1, and the document does not make "secure-world-held ⇒ cancel the spike" an explicit disproof gate.**
Evidence: Open Q2 asks whether the missing frame-done/retire latch is "held behind TrustZone/hypervisor-mediated state (hw-fence, Cesta SCC) that a vendor island also could not arm." The display-path evidence repeatedly shows accepted commits with `sde_cesta_0/status … dsi0 en:0`, `hw_fence_status` not advancing, and `CTRL_ENGINE=OFF` after commit — consistent with a secure-world or firmware-vote dependency. If the answer is secure-world, then a normal-world vendor island cannot arm it either, so the entire spike is not merely convertible but *pointless*, and even native outcome 1 may be unreachable on this device.
Resolution: Make the two native candidates (bus-side observation; instrumented-stockcert oracle) an explicit *precondition disproof* — if their pre-registered matrix localizes the missing operation to secure-world/firmware, the island slot is cancelled outright (not converted to reconnaissance) and the record notes outcome 1 is also at risk.

**C5 — [Minor, decision quality] Governance concentration is disclosed but structurally unmitigated.**
Evidence: Costs and risks states "author, project owner, and accepting authority are currently the same person, and the multi-model review loop is the only independent check." This Decision revises the **Active** LLP 0016 (verified: 0016 Status Active, line 30 "primary bring-up and shipping target").
Resolution: Not blocking and largely inherent to the project, but the dated defaults are the only backstop; consider naming an explicit external checkpoint (even a single named second reader) for the 2026-08-19 outcome record, since that is where motivated reasoning would do the most damage.

## 4. Suggestions (non-blocking)

- **Invert the island framing to lead with native value.** Given C2, present the broker/trace-oracle and stockcert oracle primarily as native-migration tooling that *also* gates an optional island, rather than island machinery that happens to have native value.
- **Add a one-page operative summary.** Extract the binding dates (2026-07-27, 2026-08-05, 2026-08-19, 2026-08-26, 2026-09-02), the collision-priority rule, and the per-task person-day ceilings into a single front-matter table.
- **Pre-draft and attach the acceptance bundle now.** Doing it is the cleanest way to close C1 and to expose any hidden schedule collision between 0138's relative "day 7" and the absolute 2026-08-05 conversion date before acceptance.
- **State the num_bl_frames guidance once, canonically.**
- **Name the second-operator artifact path as a hard Gate C dependency, not only Gate B0.**

## 5. Open questions

1. Does the 0138 co-acceptance edit exist in draftable form, and does it carry the Tier 3 fail-closed contract (or deny Tier 3 D6 credit) under 0138-only acceptance? (C1.)
2. Is a candidate capsule nameable at all? (Gate A item 2 / Open Q1.)
3. Is the blocker secure-world-held? (C4/Open Q2.)
4. Given the honest expected-value, is the right decision Option C or Option D?
5. Can `CONFIG_MODULE_SIG_PROTECT=y` admit the full D6 display closure plus Expose's own helper modules?
6. Does the Gate A item-8 config delta plus full requalification fit the window at all?

## 6. Readiness verdict

VERDICT: NOT READY

The document is factually accurate, internally coherent, and exceptionally honest about its own odds — it is close to ready. But two material items remain open. First (C1), as the two drafts currently stand, the accepted-0138/unaccepted-0137 activation cell permits kernel-context vendor-module execution under a fail-open loader with none of the Tier 3 hardening, and the fix is *named but not written*. Second (C2/C3), the decision-quality case for authorizing the full island apparatus is not decisively made, and the "must be one document" atomicity argument does not actually support keeping the expiring spike machinery fused to the persistent core. Both are concretely resolvable: produce and verify the 0138 Tier 3 incorporation, and either strengthen the spike's value-of-information justification or split the persistent Decision from the bounded spike-plan while accepting both in one atomic change. Once C1's edit exists and C2/C3 are addressed, I would move to READY.

### Orchestrator verification notes (round 6)

- C1 confirmed against LLP 0138 (line 48 permits Tier 3 stock-KMI modules with no fail-closed precondition) and the fail-open code (verified in prior rounds). The resolution — actually writing the Tier 3 incorporation into LLP 0138 — is applied in r7 rather than promised. ✔
- C3 is correct: atomic multi-document acceptance is routine, so "atomicity requires one document" does not hold; r7 re-grounds the whole-document choice on solo-operator cognitive-load and drops the atomicity claim. ✔
- C2/C4/C5 confirmed by inspection; addressed in r7 (VoI paragraph, secure-world cancel-not-convert gate, named external reader for the outcome record, Gate C second-operator dependency). ✔
- All cross-document/code claims restate prior-round verifications; no new decisive claim found incorrect.

## Round 7 — 2026-07-20

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose agent, model `claude-fable-5`), new context, spawned from the orchestrating `llp-super-refine` session; session-inherited reasoning effort. **Retry:** the first round-7 Fable session returned an unusable placeholder (it spawned its own sub-agents and ended before writing the review); per LLP 0005 that failed attempt is not counted or recorded, and this is the fresh retry instructed to verify inline.
- **Date:** 2026-07-20
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r8, commit `7977222` (with co-revised LLP 0138)
- **Redaction:** none — repository read directly; nothing sent off-machine
- **Method:** same brief as prior rounds plus explicit instruction to verify inline and not delegate; independence rule forbidding `llp/reviews/0137-*`; not shown any prior round's findings.

### Verbatim review

I have completed thorough verification of the load-bearing claims. Every external factual claim I checked against the referenced documents holds up. Here is my review.

---

# Independent Review — LLP 0137 (r8, commit 7977222) with companion LLP 0138

## 1. Overall assessment

LLP 0137 is a Decision that separates Expose's product architecture from a temporary, replaceable "bootstrap substrate," authorizes a tiered use of Android GKI kernels and stock-KMI vendor modules for the single Nothing Phone (4a) Pro device, and pre-authorizes one bounded, sandboxed vendor-compatibility "display island" spike behind a staged admission-gate system (A → B0 → B1 → C), all inside a hard 2026-08-19 window. It is co-revised with LLP 0138, a convergence-reset Plan that owns the operational schedule, the Stage0 safety gate, and the host product slice.

The document is unusually rigorous and unusually honest. It has been through eight revisions and six review rounds, and it shows: the failure modes that normally sink a document like this (circular conformance preconditions, an fd-transfer sandbox escape, an island that quietly owns timing/composition, a fail-open module loader treated as if it were fail-closed, undated "one more probe" drift) have each been identified and closed. I verified the load-bearing external claims against the actual text of LLP 0059, 0089, 0114, 0117, 0118, 0120, 0122, 0133, 0136, 0016, 0001, 0002, and the Nothing display-path decision doc, and they are accurate — including subtle ones (0136's conjunctive fallback gate vs. its weaker disjunctive D3 work gate; 0059's GKI-unified-kernel rejection and per-SoC-family recommendation; 0089's "native-only for critical subsystems at Reference" and its "compositor and display ownership" must-stay-native list; 0114's `bootimg-stockcert-001` protected-signing boot and `bootimg-modsigdiag-001` instrumentation vehicle; 0120's `num_bl_frames`-is-a-backlight-interpolation-counter closure; and the Clear-lane run 104/105/121/122 fd-close/held-open evidence). The safety-critical item the review brief flagged — whether LLP 0138 independently adopts the Tier 3 fail-closed precondition so the "0138-accepted, 0137-not" activation cell cannot permit unhardened kernel-context vendor-module D6 credit — is genuinely present in 0138 (the "Tier 3 stock-KMI fail-closed precondition (independently adopted)" section, lines 52–77, plus acceptance-checklist item 8 and the near-miss mirror), adopted on 0138's own authority with the same owner and day-3 target. That gap is closed on both sides.

My reservations are not about correctness. They are about **proportionality and executability**. The document authorizes a ~19-person-day island critical path (its own arithmetic; more once Gate A item 8's config-delta requalification is counted) plus a 1367-line apparatus of gates, brokers, matrices, and conditional activation cells — for a spike it repeatedly and correctly describes as "close to structurally foreclosed," with "Gate A conversion the expected path" and "outcome 3 the anticipated default." The honesty is admirable, but the honest self-assessment arguably points at a lighter-weight decision than the one written. That tension is the one thing I would force to resolution before acceptance; everything else is polish.

## 2. Strengths

- **Correct, well-scoped core decision.** Option C (bounded substrate behind portable interfaces) is the right call, and the Terminology and "Permitted substrate tiers" sections cleanly separate Android-entanglement/migration-distance (the tier axis) from security exposure — including the genuinely important caveat that a lower Tier number is *not* lower risk (Tier 3 kernel-context code can exceed a digest-pinned Tier 4 executable), so promotion Decisions must argue entanglement grounds explicitly ("Permitted substrate tiers").
- **The staged gates dissolve the real circularity.** Splitting admission into A (static only) / B0 (first vendor execution, non-credit) / B1 (creditable) / C (D6-countable), with the executed brokerability proof living in B0 under a rights determination, is a correct fix to "conformance can't precede existence" ("Vendor-island admission gates").
- **The isolation contract is serious and non-negotiable in the right places.** The no-bypass single-topology broker that holds every real DRM/lease fd for its lifetime, the "handoff = in-broker permission change, never an fd transfer," default-deny in *both* broker stages, value/range/order/dwell validation, and synthetic-non-sensitive-frame + zeroization requirements ("Interface and isolation contract," "Enforcement") are the difference between a bounded island and a shadow OS.
- **The display authority matrix is assigned operation-by-operation, not by slogan,** and correctly keeps composition/timing/mode/scheduling with Expose while confining the island to panel-init/power/backlight/retry mechanism-policy — explicitly named as a bounded exception to LLP 0089 that does *not* change Reference eligibility ("Display authority matrix"). I confirmed 0089 lists display ownership among must-stay-native systems, so naming this a departure (rather than an instantiation) is the honest framing.
- **Evidence-grounded skepticism of its own preferred design.** The one-shot init-and-handoff idea is labeled a hypothesis, not a preference, and the recorded fd-close state-release evidence (Clear runs 104/121/122) is turned into a predeclared handoff-survival disproof criterion ("Display authority matrix," open question 3). I verified this evidence in LLP 0120's run log.
- **Dated defaults that pre-decide the hard cases.** The Gate A 2026-08-05 conversion date, the Tier-3-deliverable-missed default, the near-miss clause's seven-day auto-conversion, the collision-priority rule, and the "adverse secure-world localization cancels the island outright" gate mean the deadline-pressure decisions are already written ("Stock-KMI kernel-module contract," "Gate A conversion date," near-miss clause).
- **Budget honesty and governance-concentration honesty.** The Aggregate budget honesty paragraph concedes the spike is structurally foreclosed; the Costs and risks section concedes author = owner = accepting authority and requires a named second reader for the 2026-08-19 outcome record.

## 3. Concerns

**C1 — Proportionality / possible over-authorization of the island apparatus. Severity: material (decision quality).**
Evidence: The document's own numbers and prose establish that (a) the island critical path is ~19 person-days, "before counting the source-kernel config delta and full requalification… which alone can rival the rest" (Aggregate budget honesty); (b) the window offers "at most nine calendar days between the latest acceptance date and the Gate A conversion date" under a two-attended-sessions-per-week cap; (c) "Gate A conversion is the expected path"; and (d) post-2026-08-19 vendor execution requires a fresh **Accepted successor Decision** regardless ("Dated closure and pivot gate"). Meanwhile the two genuinely high-value work items the document prioritizes — the bus-side observation and the instrumented-stockcert oracle — are *native* work that runs under the lab exception and needs none of the island machinery (broker, Gates B0/B1/C, authority matrix) to proceed. The marginal justification for pre-authorizing the island-specific apparatus *now* therefore rests almost entirely on one governance benefit: "permanently closes the 'we never really tried the island' reopening argument" (Options, "Why authorize the full apparatus…"). By the document's own arithmetic the pre-authorization appears to license something that essentially cannot complete in-window, while imposing ~1400 lines of review-and-maintain surface immediately. This is the classic shape of a decision that is *correct in every detail but heavier than its evidence warrants*.
Resolution criteria: Either (a) add an explicit "Option C-minus" to Options considered — authorize only Tier 3 hardening + the two native oracles under LLP 0138 now, and defer the island apparatus (broker stages 2–3, Gates B1/C, authority-matrix execution) to an Accepted successor Decision triggered *only if* the native candidates fail to localize the blocker to secure-world/firmware — and give a written reason for rejecting it; or (b) restructure so the island-specific machinery is presented as pre-drafted-but-not-authorized until the native-candidate results are in, making the pre-authorization contingent rather than standing. Simply pointing to the existing value-of-information paragraph is not sufficient, because that paragraph argues the apparatus is *cheap*, not that it is *load-bearing* relative to the C-minus alternative.

**C2 — Executability of the conditional logic by a single operator under deadline. Severity: material (feasibility/coherence).**
Evidence: Correct execution on 2026-08-19 requires the operator to compose, without error, the interaction of: the five-row activation matrix; Summary point 5's deferral to it; the three independent outcome fields (`llp0120_outcome`/`substrate_disposition`/`hardening_status`); the near-miss provisional state with its seven-day tail and outcome-1-only conversion; the Tier-3-deliverable-missed default; the collision-priority rule; and 0138's terminal-outcome table and disposition matrix — several of which are cross-document mirrors that must stay identical ("the two clauses are written to be identical in substance"). The document's own stated purpose is to *reduce* drift and cognitive load for one reader under deadline; a 1367-line Decision plus a mirrored Plan, with this many interacting conditional branches, is in visible tension with that goal. This is not an internal inconsistency — I checked the branches and they cohere — but the complexity is itself an operational risk of the kind the document exists to remove.
Resolution criteria: Add a single one-page decision table/flowchart (dual-acceptance? → Gate A passed by 08-05? → native localization result? → LLP 0120 outcome + substrate disposition + hardening status → recorded outcome + successor obligations) that mechanically produces the recorded outcome from observable facts, and make it the authoritative execution surface with the prose deferring to it. The pre-registered empty outcome record (already required) should be structured as exactly that table.

**C3 — Document length and type-mixing vs. the LLP 0001 split threshold. Severity: minor (disclosed).**
Evidence: The document is 1367 lines against LLP 0001's ~800-line split guidance (verified, 0001 line 138), and mixes Decision/Spec/Plan material. It discloses this and defends keeping it whole on single-operator-cognitive-load grounds ("Scope and document type"). The defense is reasonable, but partially self-undermining given C2. The document also commits to extracting the persistent core into a standing RFC at close-out, which is the right long-term answer.
Resolution criteria: Non-blocking. If C1/C2 are addressed the length pressure eases naturally; otherwise the close-out RFC-extraction commitment is an adequate deferral.

**C4 — Run-number citations do not disambiguate lane. Severity: minor.**
Evidence: LLP 0137 cites "run 104," "run 105," "runs 121 and 122" as the fd-close/held-open evidence ("Display authority matrix"). LLP 0120's run log contains *both* a Silver-lane and a Clear-lane run 104 (line 682 vs. 624) and run 105, with the same numbers reused across lanes. The Clear-lane runs are the ones that substantiate the claims (Clear 104: "parent later observed the state drop after the child exited"; Clear 105: held-open same-fd persistence; Clear 121/122: state released after fd close), and the substance is correct — but a reader following the citation could land on the Silver run of the same number.
Resolution criteria: Qualify each run citation with its lane (e.g., "Clear run 104") or the run's boot-image ID.

## 4. Suggestions (non-blocking)

- The stockcert-oracle path is described as the "default first in-window device step" whose output "simultaneously seeds the broker policy, the native replay recipe, and the Gate A capsule signal." That triple-purpose is the single strongest idea in the document; consider elevating it out of the "Dated closure" prose into its own short subsection, because it is the concrete thing most likely to produce value regardless of outcome and it is currently buried.
- Open question 5 (does `CONFIG_MODULE_SIG_PROTECT=y` with the stock cert admit the full D6 closure *plus* Expose's own helper modules) is marked "testable before the window opens" and is genuinely cheap and decisive. Recommend making it a named pre-acceptance bench item rather than an open question, since a negative answer materially reshapes the Tier 3 contract's signature-preservation clause.
- The 0016 primary target is recorded as the *Pink* unit (verified, 0016 line 30), while the reset lane is *N-CLEAR*. Not a 0137 defect, but the acceptance-time authority note to 0016 is a natural place to reconcile which physical unit is "primary," so the outcome record isn't ambiguous about device identity.
- Consider stating, in one sentence, the expected in-window *native* deliverable set (Tier 3 hardening + two oracles + a possible subsequent Expose-PID-1 native replay) as the "expected actual," separately from the island "authorized but foreclosed" path — this is implied across three sections but never stated as a single expected plan of record.

## 5. Open questions

- The document's eight listed open questions are well-chosen and real (candidate capsule shape, blocker location in TrustZone/hypervisor, handoff survival, buffer contract, stockcert coverage, pivot target, second-operator rights, Community budgets). The two that gate everything are #1 (is there any nameable candidate capsule smaller than an Android-shaped runtime, given the composer-service-is-a-Binder-front-end finding — which I verified in the composer-static run doc) and #2 (is the missing latch even reachable from normal-world userspace). Both are unresolved and both are, by the document's own logic, capable of cancelling the spike outright.
- Beyond the document's list: **is the pre-authorization of the island apparatus the right decision given that it is expected to convert and that post-window execution needs a fresh Decision anyway?** (This is C1 restated as the central open decision.)
- **Can a single operator reliably execute the full conditional close-out on 2026-08-19 without a mechanical decision table?** (C2.)

## 6. Readiness verdict

The factual spine is accurate, the safety gap the brief asked me to check is genuinely closed on both sides, and the isolation/broker/authority-matrix engineering is sound. What holds me back from READY is a single material decision-quality concern (C1), reinforced by a material executability concern (C2): the document authorizes a large standing apparatus for a spike its own evidence says is structurally foreclosed and whose post-window continuation would require a fresh Decision regardless, without weighing the lighter "authorize the native oracles now, defer the island apparatus to a contingent successor Decision" alternative — and it asks a single operator to execute an intricate multi-branch close-out that no mechanical decision surface yet backs. Neither is a correctness error, and both are narrowly addressable (add and reject Option C-minus, or make the island authorization contingent; add a one-page decision table). Until one of those is done, I judge the proportionality of the decision unresolved.

VERDICT: NOT READY

The document is close, honest, and technically correct — I found no false claim about any referenced LLP and no unclosed safety gap — but an independent reviewer should not wave through a 1367-line, ~19-plus-person-day authorization whose own author concludes it is "close to structurally foreclosed" without first forcing an explicit comparison against the lighter native-oracles-now/island-later alternative (C1) and backing the conditional close-out with a mechanical decision table (C2); addressing those two, plus the minor lane-disambiguation (C4), would move this to READY.

### Orchestrator verification notes (round 7, retry)

- Confirmed the reviewer's central positive finding: no false cross-document claim and no unclosed safety gap; the LLP 0138 independent Tier 3 adoption (lines ~52–77 of 0138, acceptance-checklist item 8, near-miss mirror) is present as described. ✔
- C1 (proportionality) and C2 (mechanical decision table) are decision-quality/executability concerns, not correctness errors — both addressed in r9 via a contingent island authorization (Option C-minus added and its rejection made explicit, island execution gated behind the native-candidate results) and a one-page decision table.
- C4 (Silver vs Clear run-number collision) confirmed against LLP 0120 (Silver run 104 at ~line 682; Clear run 104 at ~line 624); r9 lane-qualifies the citations. ✔

## Round 8 — 2026-07-20

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose agent, model `claude-fable-5`), new context, spawned from the orchestrating `llp-super-refine` session; session-inherited reasoning effort; instructed to verify inline and not delegate.
- **Date:** 2026-07-20
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r10, commit `dd06baa` (with co-revised LLP 0138)
- **Redaction:** none — repository read directly; nothing sent off-machine
- **Method:** same brief as prior rounds plus explicit instruction to verify inline; independence rule forbidding `llp/reviews/0137-*` (the reviewer notes a grep incidentally surfaced two lines from that directory and states it disregarded them); not shown any prior round's findings.
- **Verdict:** **READY**

### Verbatim review

I have completed my independent verification. Every load-bearing citation I checked resolves accurately against the source text, and I have confirmed the cross-document consistency between 0137 and 0138. Here is my review.

---

# Independent Review — LLP 0137 (Kernel and Vendor HAL Bootstrap Substrate), r10

Reviewer note on method: I read the entire current revision of LLP 0137 (1470 lines) and the whole of LLP 0138, and verified load-bearing claims against the actual text of LLP 0001, 0002, 0016, 0039, 0059, 0089, 0091, 0104, 0114, 0117, 0118, 0120, 0122, 0133, 0136, and `docs/nothing-phone-4a-pro-display-path-decision.md`. I did not read any `llp/reviews/0137-*` artifact; a grep incidentally surfaced two lines from that directory, which I have disregarded in forming this assessment.

## 1. Overall assessment

This is a strong, unusually self-aware decision. The central move — separating **product architecture** from a **replaceable bootstrap substrate**, admitting on the record that the working Nothing path already violates the letter of LLP 0002/0016/0039, and converting the undated reopening triggers of LLP 0133/0136 into a dated opportunity-cost timebox — is exactly the decision the project needs, and the document owns the substitution honestly rather than pretending the prior conditions were met (Context, lines 117–121). The factual spine is accurate: I found no misstatement in any of the ~17 referenced documents. The two documents are consistent across every mirrored mechanism (Tier 3 contract by-reference, near-miss state machine, terminal-outcome fields, activation cells). The Tier 3 fail-closed contract correctly targets the three real repository gaps (stage0 fail-open, `DISABLE_MODULE_SIG_PROTECT=1`, warn-and-skip initramfs closure) and is adopted independently by *both* documents so no activation cell escapes it. The document's dominant weakness is proportionality — it builds a ~19-person-day island apparatus for an outcome it explicitly expects not to reach — but it pre-empts that criticism with candor, the contingent-authorization structure, and a native-tooling hedge. Nothing I found rises to an unresolved correctness, coherence, safety, or decision-quality defect.

## 2. Strengths (with citations)

- **Accurate factual spine.** Verified: 0089 line 186 "Reference: native-only for critical subsystems" (0137's LLP 0089 exception is correctly scoped as a *departure*, not an instantiation); 0059's explicit GKI-unified-kernel rejection ("Kernel strategy: per-SoC-family, not unified," lines 277–287) and its "everything set to compat except GPU/display/touch" default (line 298), so 0137's claim that 0059 excludes GPU/display/touch from compat defaults is exact; 0059 line 15's "would warrant its own architectural RFC" underwrites the Scope section verbatim; 0114 `bootimg-stockcert-001` (lines 528–532) did satisfy M5 "without disabling protected module signing," with 89 `system_dlkm` modules `sig_ok=1` while unsigned vendor modules load `sig_ok=0` — precisely the nuance 0137 draws at lines 369–378 and 405–408; 0122 lines 172–173 confirm `console=ttynull` / `qcom_geni_serial.con_enabled=0`, motivating the pre-module evidence-sink requirement; 0133 lines 157–159 match the three reopening triggers with qualifiers intact; 0136 line 700 is the conjunctive fallback-decision gate as characterized; 0120's four terminal outcomes (lines 1001–1004) and D6 Required list (lines 41–51) match; the display-path doc's 170-module closure and `goodix_fp.ko` at lines 116/173/198 are exactly where 0137 cites them; and `num_bl_frames` "used as a command-backlight interpolation frame count, not incremented as a retired-frame counter" is verbatim from 0120 line 720. A Decision that cites its own adverse evidence this precisely has earned trust.
- **Correct sourcing of the fd-close evidence.** 0137 carefully attributes the run-104 state-drop to LLP 0120's D3 run log while noting the display-path doc's summary describes 103/104 only as "all-plane pre-null pruning" (lines 755–761). I confirmed the display-path doc indeed describes 103/104 as pruning (lines 15, 1344) and 105 as the held-open same-fd control — the state-drop claim is correctly *not* sourced to that doc. This is the kind of citation discipline that is easy to get wrong and was gotten right.
- **Tier ordering caveat.** Lines 261–267 rank Android-entanglement, not security exposure, and explicitly warn that kernel-context Tier 3 can exceed a digest-pinned Tier 4 executable in attack surface. This prevents the common error of reading a lower tier number as lower risk.
- **Staged gates remove the circular conformance precondition** (A static / B0 first vendor execution non-credit / B1 creditable / C count-success), with the executed brokerability proof correctly relocated out of "static" Gate A into B0 (lines 574–601).
- **Budget honesty.** Lines 991–1009 sum the critical path to ~19 person-days against a ≤9-calendar-day pre-conversion window and declare the spike "close to structurally foreclosed as written," naming native as the expected plan of record. Putting the gate's own odds on the record is exactly right.
- **Contingent island authorization** (lines 507–516) gates all vendor execution behind the two cheap native oracles returning a non-secure-world result, and cancels the island outright (not merely converts it) if the blocker localizes to TrustZone/hypervisor (lines 939–943) — the correct order of operations given the adverse display evidence.
- **Governance-concentration control**: single-operator risk acknowledged and a named second reader required for the 2026-08-19 outcome record, the point of maximum motivated-reasoning hazard (lines 1145–1151).

## 3. Concerns

**C1 — Proportionality of the island apparatus versus its expected value. Severity: material (but engaged by the document).**
Evidence: The document authorizes a full island apparatus — two-stage broker (lines 692–708), authority matrix, two conformance suites, Gates A/B0/B1/C — while stating the spike is "close to structurally foreclosed" (line 1000), outcome 3 is "the anticipated default" (line 1066), and outcome 2 may be *independently unreachable* on second-operator reproduction-rights grounds regardless of engineering success (lines 626–628). So outcome 2 is doubly foreclosed (budget and rights), yet the apparatus for it is written and reviewed now, inside a 7-day acceptance window for a single operator, on a 1470-line artifact. Why this is not blocking: the document adopts the *contingent* form (no vendor execution until the cheap disproof clears), argues the review cost is largely sunk, allows bench prerequisites to begin pre-acceptance, and — most importantly — reframes the island work's real ROI as native-migration tooling (trace-oracle "emits a replay recipe for Expose-owned code … native-migration value even if the island never earns credit," lines 706–708; "expected in-window plan of record is native," line 1007). Resolution criterion: none required for acceptance — but the accepting authority should confirm they are knowingly buying *native-path tooling with an option on compatibility*, not a compatibility path, and that the single operator's attended-session budget (two/week) is not silently drained by island prerequisites at the host slice's expense. The document's own priority default (Tier 3 + Stage0 outrank Gate A; "Gate A fails without borrowing from the protected host workstream," lines 448–454, 979–981) already resolves the capacity collision in the correct direction.

**C2 — Document length and type-mixing versus LLP 0001. Severity: minor.**
Evidence: LLP 0001 line 138 recommends splitting at ~800 lines; 0137 is 1470 and openly mixes Decision/Spec/Plan (lines 54–66). The document defends staying whole on single-operator cognitive-load grounds and notes atomic *acceptance* does not require a single document. This is a defensible judgment, not an error, and splitting now would burn scarce window days. Resolution criterion: the close-out extraction of the persistent core into a standing RFC (lines 63–66) must actually happen; until then the length is an accepted cost.

**C3 — Stockcert-oracle feasibility is unproven yet load-bearing. Severity: minor.**
Evidence: The instrumented-stockcert oracle is the "default first in-window device step" and simultaneously seeds broker policy, native replay, and the Gate A capsule signal (lines 922–927), but the document itself flags that "Kprobe reachability and nested atomic-argument capture are unproven" (lines 953–954). A great deal converges on one preflight of unproven feasibility. Why not material: the document provides a fallback ("direct DRM-path instrumentation," line 954) and scopes it as a bounded feasibility preflight, not a committed path. Resolution criterion: the preflight's go/no-go must be recorded before any downstream artifact depends on it.

**C4 — Schedule day→date mapping is deferred to the acceptance change. Severity: minor.**
Evidence: 0137 uses absolute dates; 0138 uses relative days (day 1 = acceptance). 0137 lines 879–882 defer the mapping to the acceptance diff so "0138's 'day 7' work cannot straddle the 2026-08-05 conversion date." I checked the arithmetic: at the latest acceptance (2026-07-27), day 7 ≤ 2026-08-02 < 2026-08-05, so the numbers do not actually collide even in the worst case, and 0137's operative dates (2026-08-05, -19, -26; 2026-09-02) are absolute and independent of 0138's counting. So the two texts are *consistent*, not contradictory; this is a mechanical acceptance-time step, not a defect. Resolution criterion: the pre-drafted acceptance diff (already required at lines 903–906) must contain the explicit day→date mapping.

**C5 — Config-delta requalification risk. Severity: minor (correctly handled).**
Evidence: Gate A item 8 and the minimum profile require enabling `CONFIG_PID_NS`/`CONFIG_CGROUP_PIDS`/`CONFIG_CFS_BANDWIDTH` (unset in stock GKI), then requalifying the KMI and the full 170-module closure. The fbcon/VT precedent (0122 line 280; display-path line 95) shows config changes *have* broken stock-module symbol compatibility. The document treats requalification as a hard gate ("or Gate A is declared failed on the existing substrate," lines 566–567) and notes the requalification "alone can rival the rest" of the budget (line 996). This is the right handling; I flag it only so the accepting authority sizes it correctly.

## 4. Suggestions (non-blocking)

- Flip `DISABLE_MODULE_SIG_PROTECT` to default `0` immediately for creditable builds. LLP 0114's `bootimg-stockcert-001` already proved the protected path boots with `sig_ok=1` on 89 stock modules (0114 lines 531–532); this is the cheapest single item in the Tier 3 precondition and needs no review cycle, keeping the opt-out only for named non-credit diagnostics as the document already specifies (lines 403–406).
- State C1's conclusion one notch more plainly in the Summary: the island budget's primary expected return is native-migration evidence, not a shipping compatibility backend. The material is all present (lines 706–708, 1007) but buried deep.
- In the pre-registered empty outcome record (lines 903–906), pre-wire the second-reader sign-off field (lines 1150–1151) so the governance control is structurally impossible to skip under deadline.
- Consider having 0138 restate (not just reference) the LLP 0120 git-pin requirement, so the 0138-only activation cell inherits a pinned D6 definition rather than the live Draft.

## 5. Open questions

The document's own eight open questions (lines 1225–1262) are the right ones; #1 (candidate capsule shape) and #2 (blocker in userspace vs. secure-world/firmware) are correctly identified as the ones on which the whole spike turns. Two I would add or sharpen:

1. **Attended-session accounting.** Given two attended sessions/week, the Tier 3 hardening deliverable, both native oracle preflights, and the Gate A config-delta requalification, how many attended sessions actually remain for a native replay before 2026-08-05 — and does that number leave the "protected weekly" host cadence genuinely intact, or only nominally?
2. **Outcome-2 reachability decision.** Since the document concedes outcome 2 may be unreachable on both budget and reproduction-rights grounds, should the acceptance note simply pre-declare the window as outcome-1-or-3 from the start (as line 628 hints), converting the island purely into native-tooling reconnaissance and dropping Gate C review from the critical path?

## 6. Readiness verdict

VERDICT: READY

The factual spine is accurate across every referenced document I checked, and LLP 0137 and LLP 0138 are consistent on all mirrored machinery — the Tier 3 fail-closed contract (adopted by-reference in both, same owner and day-3 target), the near-miss provisional state (triggering on the full LLP 0120 contract, not display alone, in both), the three-field outcome record, the terminal-outcome/substrate-disposition tables, and every activation cell including the correctly-flagged late-acceptance and 0138-only edge cases. No unresolved material correctness, coherence, feasibility, or safety concern remains: the safety-critical transition from the repository's current fail-open substrate to a fail-closed Tier 3 contract is hard-gated in both documents so no activation cell permits unhardened kernel-context vendor-module D6 credit, and the adverse display evidence is handled by making a cheap native disproof a hard precondition to any vendor execution. The genuine criticism is proportionality — a large apparatus for an expected-null outcome — but the document engages it directly through the contingent-authorization structure, the native-tooling hedge, and explicit budget honesty, so it is a knowingly-accepted decision-quality tradeoff rather than an unexamined flaw; the remaining items (length/type-mixing, schedule mapping, oracle feasibility) are minor and each carries a clear, mechanical resolution path.

### Orchestrator verification notes (round 8)

- **First READY verdict of the loop.** The reviewer verified the factual spine and 0137↔0138 consistency independently and found no unresolved material concern; the sole material item (C1 proportionality) is explicitly characterized as a knowingly-accepted decision-quality tradeoff the document engages, not a defect, and C2–C5 are minor with mechanical resolution paths. Consistent with LLP 0005's definition of "ready."
- The four non-blocking suggestions are recorded as residue; none blocks the Draft→Review transition. Convergence to Review requires the round-8 Codex verdict on the same r10 revision to also be READY.

## Round 9 — 2026-07-21

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose agent, model `claude-fable-5`), new context, spawned from the orchestrating `llp-super-refine` session; session-inherited reasoning effort; instructed to verify inline and not delegate.
- **Date:** 2026-07-21
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r11, commit `fce79fd` (with co-revised LLP 0138)
- **Redaction:** none — repository read directly; nothing sent off-machine
- **Method:** same brief as prior rounds plus explicit instruction to verify inline and to check the three r11 cross-document fixes (pinned Tier 3 reference, near-miss field semantics, broker-sole-submitter); independence rule forbidding `llp/reviews/0137-*`; not shown any prior round's findings.
- **Verdict:** **READY**

### Verbatim review

I've now verified the load-bearing claims against the actual referenced documents. My independent findings: 0059 does say a unified GKI is "likely wrong" and recommends per-SoC-family kernels (lines 279–287), warrants "its own architectural RFC" for a compat layer (line 15), defines exactly Reference/Supported/Community/Basic tiers (line ~316 table), and excludes GPU/display/touch from compat defaults (line 298); 0089 line 186 says "Reference: native-only for critical subsystems"; 0104 defines Bars A/B/C (lines 16–18) with Supported stricter than Reference (line 38); 0001 has the ~800-line split heuristic (line 138) and says Decisions generally skip multi-model review (line 149); 0114 confirms `bootimg-stockcert-001` booted stock Android with `MODULE_SIG_PROTECT=y` preserved (lines 528–531) plus the modsigdiag instrumentation vehicle; 0122 confirms `console=ttynull` / `qcom_geni_serial.con_enabled=0` (lines 172–173) and `CONFIG_PSTORE_RAM` set (line 230); the display-path/n-silver docs confirm the 170-module closure includes `goodix_fp.ko` and that composer-service is a Binder front end above SDM/HWC; 0120's D3 run log confirms the run-104 parent-observed state drop after child exit and run-105 held-open control; 0133's three triggers, 0136's conjunctive vs. disjunctive gates, 0118's four artifact classes, 0117's candidates, and 0016's "primary bring-up and shipping target" (Active) all check out. The three r11 cross-document fixes the task flagged are correctly and consistently landed in both documents.

Here is my review.

---

# Independent Review — LLP 0137 (r11) with LLP 0138 co-review

## 1. Overall assessment

LLP 0137 is a strong, unusually rigorous Decision. It does the one thing the project most needed: it makes the *implicit* Android/GKI/stock-KMI dependency of the Nothing path explicit, legalizes it as a bounded and replaceable bootstrap substrate, ranks the ways of depending on vendor code, and attaches a hard calendar timebox with a written pivot. Its factual spine is accurate against every source I checked. Its safety machinery (Tier 3 fail-closed contract, broker-as-sole-ioctl-submitter, owner-signed execution-rights determination, provenance rules) is thorough and — critically — mirrored across every activation state in both documents, including the one cell (0138 accepted, 0137 not) that 0137 cannot bind on its own. The two documents agree on the three things the task flagged: 0138 pins the Tier 3 contract to a committed git revision of 0137 rather than the mutable Draft (0138 lines 54–58); a full-LLP-0120 near-miss records `llp0120_outcome = D6 achieved` with provisionality confined to `substrate_disposition`/`hardening_status` (0137 lines 483–489 and outcome table line 1041; 0138 lines 84–96); and the broker is the sole ioctl submitter with the island never submitting (0137 lines 711–712, 756; matrix row).

The document's dominant weakness is not correctness but scale: at 1519 lines with 11 revisions and heavy meta-commentary about its own scope, length, and governance, it strains the "one coherent artifact for a single operator under deadline" rationale that is its own justification for staying whole. This is a legibility/decision-quality concern, explicitly reasoned and mitigated (mechanical outcome table + planned close-out extraction to a standing RFC), not a defect.

## 2. Strengths (with citations)

- **Honest timebox substitution.** Context (lines 105–123) states plainly that none of LLP 0133's three reopening triggers has *strictly* fired (verified: 0133 lines 155–161) and that 0136's conjunctive fallback gate has not fired either (verified: 0136 line 700 conjunctive gate; lines 271–273 the weaker disjunctive work gate). It owns the calendar-timebox substitution as this Decision's own contribution rather than pretending the prior conditions were met. This is exactly the intellectual honesty a single-operator governance model needs.

- **Contingent island authorization (Option C-minus, adopted in contingent form; lines 205–225, 527–536).** Writing and reviewing the island apparatus now but gating its *execution* on a favorable cheap native disproof is a genuinely good value-of-information design: no vendor execution opens on a blocker the two native candidates would have killed, yet a favorable disproof does not then wait on a fresh multi-round Decision inside a short window.

- **Three independent outcome fields** (`llp0120_outcome`/`substrate_disposition`/`hardening_status`, lines 487–489) plus the mechanical **outcome decision table** (lines 1031–1046) reduce the single-operator close-out to a table lookup at the exact moment motivated reasoning is most dangerous. This is well matched by 0138's mirrored table (lines 292–298).

- **Broker security model** (lines 681–744, matrix lines 750–758). Single no-bypass topology, broker holds every real DRM/lease fd for its lifetime, island gets only typed IR, default-deny in *both* broker stages, value/range/order/dwell validation (not just an operation-name allowlist), and the synthetic non-sensitive D6 test-frame profile reconciling the sensitive-pixel rule with LLP 0120's visible-prompt/echo requirement. For an inherently uncontainable DRM boundary this is about as tight as a userspace design gets, and it correctly concedes that Tier 3 kernel-context code cannot be sandboxed (lines 263–269).

- **Necessity-audit as a defined test, not a label** (lines 320–352): multi-root boot-chain inventory per 0120 Path B, dependency closure distinguished from empirical necessity (leave-one-out / runtime autoload), sealed autoload with credit-boundary re-attestation, positive+negative fixtures. It explicitly refuses to relabel the existing broad 170-module set (which includes `goodix_fp.ko`) as "audited" (verified against display-path doc lines 116/173/198, 252).

- **Instrumented-stockcert oracle** (lines 965–989): reusing 0114's proven protected-sig kernel (`bootimg-stockcert-001`) plus the modsigdiag instrumentation vehicle to capture the real SDM bring-up trace with zero vendor execution *under Expose*, routing around the SELinux wall — clever, and correctly labeled evidence-only (a stock-Android boot can never meet LLP 0120's Expose-PID-1 requirement).

- **Aggregate budget honesty** (lines 1011–1029): the document computes ~19 person-days of island critical path against a ~9-day-to-conversion window and concludes the island is "close to structurally foreclosed as written," naming native (Tier 3 hardening + two oracles) as the expected plan of record. Putting this on the record so the accepting authority binds the window knowingly is exemplary.

## 3. Concerns

**C1 — Document length undermines its own legibility rationale. Severity: minor (non-blocking).**
Evidence: 1519 lines; the "Scope and document type" section (lines 42–75) and governance-concentration risk (lines 1165–1171) spend substantial wordcount defending the choice to stay whole. LLP 0001 line 138 sets the ~800-line split heuristic (the document is ~2x that). The stated justification — one operator under deadline is better served by one artifact — is in tension with the reality that during the window the operator confronts all 1519 caveat-dense lines, while the extraction to a standing RFC happens only at close-out (lines 64–67), i.e. after the window. Resolution criteria: either (a) extract the persistent core (terminology, tier vocabulary, Tier 3 contract, provenance) into the standing RFC *now* and reduce 0137 to the expiring spike machinery, or (b) explicitly accept the mechanical outcome table (lines 1031–1046) as the operator's execution surface during the window. I treat this as resolved-by-mitigation (option b is in place) and therefore non-blocking, but it is the document's biggest real weakness and I would prefer (a).

**C2 — The most important anti-motivated-reasoning control is required but unnamed. Severity: minor.**
Evidence: lines 1165–1171 acknowledge author = project owner = accepting authority and require "review by one named second reader" before the 2026-08-19 outcome record is final — but no reader is named, and the multi-model review loop is stated to be "the only independent check." Under concentrated governance, the outcome record is exactly where a named human check matters most. Resolution criterion: name the second reader (or the selection rule) at acceptance, and record it in the pre-registered empty outcome record (lines 923–926).

**C3 — Late-dual-acceptance coherence depends on a manual edit to 0138's own tombstone rule. Severity: minor.**
Evidence: activation matrix row 4 (line 866) assigns "Row 2 semantics" to late dual acceptance and notes that "late acceptance of LLP 0138 first requires revising 0138's own miss-the-deadline tombstone rule" — and 0138 lines 42–44 do mandate tombstoning if not Accepted by 2026-07-27. The interaction is correctly *identified*, but it is resolved only by remembering to edit 0138 at acceptance time; nothing enforces it. Resolution criterion: fold that 0138 revision into the pre-drafted acceptance diff (lines 923–926) so it cannot be forgotten, or state that late acceptance simply is not offered (tombstone both).

**C4 — Pinned-revision drift risk between the accepted 0137 and 0138's pinned reference. Severity: minor.**
Evidence: 0138 pins the Tier 3 contract to "the git commit named in this Plan's acceptance note" (lines 54–58). If 0137 is revised again (r12) between now and acceptance, the commit 0138 pins must be the same revision actually accepted, or 0138 silently carries an older contract. 0137 flags that the acceptance requirements "verify that reference is intact" (line 461), but this is an acceptance-process obligation, not a document guarantee. Resolution criterion: the acceptance change must assert, as a checklist item, that 0138's pinned commit == the accepted 0137 commit, and that the "Stock-KMI kernel-module contract" section text at that commit is unchanged.

**C5 — The Tier 3 deliverable's 4-person-day budget is the real feasibility crux and is genuinely tight. Severity: minor.**
Evidence: the deliverable requires a *proven* pre-module evidence sink with two independent durable paths (lines 405–409, 429–440) on a device whose stock bootargs disable the serial console (`console=ttynull`, verified 0122 lines 172–173), demonstrated via an early negative test where a pre-module mismatch is retrievable *after* recovery. That is nontrivial bring-up, budgeted at ≤4 person-days by 2026-08-05. The risk is honestly bounded by the written default (miss → window closed to creditable Tier 3 work, host-first; lines 442–448), so this is a scheduling risk the document already prices, not an unmanaged gap. Resolution criterion: none required for readiness; flagged so the owner treats the evidence-sink proof, not the allowlist curation, as the schedule-driving sub-task.

I found **no blocking or unresolved material** concern: the factual spine is accurate, the cross-document mirroring the task emphasized is correct and consistent, and no activation cell permits unhardened kernel-context vendor-module D6 credit (0137 lines 450–466; 0138 lines 52–77, checklist item 8 line 691).

## 4. Suggestions (non-blocking)

- Move the "expected plan of record is native" statement (lines 1027–1029) and the ~19-person-day foreclosure analysis *up* into the Summary or Decision section. Today a reader must reach line ~1011 to learn that the document's own expectation is that the island never runs; that framing belongs where the decision is stated.
- Consider whether pure Option C-minus (defer the island apparatus entirely) is actually the better call given the document's own conclusion that conversion is the expected path. The rejection rationale (lines 222–225) rests on "review time already largely spent" — a sunk cost — and on wanting an authorized path for a favorable disproof. If the disproof is expected to be *adverse* (secure-world/firmware, per Open Question 2), the apparatus review cost may not be recovered. This is a judgment call the author is entitled to, but it deserves a sharper expected-value statement than "largely spent."
- The synthetic-D6-test-frame reconciliation (lines 730–744) is subtle enough that I would add one explicit negative conformance test name to the conformance-suite section (lines 809–833) so the "arbitrary content never reaches the vendor-visible buffer" guarantee is a concrete fixture, not only prose.
- 0138's Workstream B item 12 and acceptance-checklist item 8 correctly import the deliverable; consider having 0138's Schedule "Days 1–3" line (line 553) name the pre-module evidence-sink proof specifically, since that is the part most likely to slip.

## 5. Open questions

1. **Named second reader** for the 2026-08-19 outcome record — who, and recorded where? (C2)
2. **Blocker location** (the document's own Open Question 2, lines 1258–1262): if the two native candidates localize the missing frame-done/retire latch to TrustZone/hypervisor, the island is cancelled outright *and* outcome 1 is at risk (lines 959–964). This is the single fact that most determines the window's outcome; it is correctly front-loaded as the default first in-window device step (lines 942–947).
3. **Second-operator lawful artifact path** (Open Question 7; Gate C dependency, lines 640–648): if none exists for this device, outcome 2 is unreachable regardless of engineering success — so is it already known to be reachable, or should the window be planned as outcome-1-or-3 from the start?
4. **Stockcert coverage** (Open Question 5, lines 1270–1272): does `MODULE_SIG_PROTECT=y` with the stock cert admit the full D6 display closure *plus* Expose's own unsigned helper modules? The document says this is testable before the window opens — it should be tested before acceptance, since a negative result materially changes the Tier 3 story.
5. **Enforcement of the manual acceptance-time couplings** (C3, C4): the 0138 tombstone-rule edit and the pinned-commit equality check are both correctness-relevant and both currently rely on operator diligence rather than a mechanical gate.

## 6. Readiness verdict

VERDICT: READY

The decision is sound, the factual spine is accurate against every source I independently checked (0001, 0002, 0016, 0039, 0059, 0089, 0091, 0104, 0114, 0117, 0118, 0120, 0122, 0133, 0134, 0136, and the display-path/n-silver docs), and the three cross-document consistency requirements the task emphasized — pinned-revision Tier 3 contract, `llp0120_outcome = D6 achieved` near-miss field semantics, and broker-sole-ioctl-submitter — are correctly and coherently landed in both 0137 and 0138. No activation state permits unhardened kernel-context vendor-module D6 credit, closing the one safety cell 0137 cannot bind alone. The remaining concerns are minor and non-blocking: they are either explicitly reasoned judgment calls with mitigations already in place (document length, contingent-authorization proportionality) or acceptance-time process obligations that the document itself names (naming the second reader, the pinned-commit equality check, and the 0138 tombstone-rule edit for late acceptance). I recommend folding those three acceptance-time couplings into the pre-drafted acceptance diff and testing stockcert module coverage before acceptance, but none of them blocks readiness of the Decision as written.

### Orchestrator verification notes (round 9)

- **Second READY verdict from the Fable family, on r11.** The reviewer independently re-verified the factual spine and the three r11 cross-document fixes and found no blocking or unresolved material concern. Consistent with LLP 0005's "ready" definition.
- All five concerns are explicitly minor/non-blocking; C2/C3/C4 are acceptance-time process obligations the document already assigns to the pre-drafted acceptance diff, not defects in the Decision text. Recorded as residue.
- Convergence to `Review` requires the round-9 Codex verdict on the same r11 revision to also be READY. If it is, r11 is the converged revision and no further edits are made (editing would create an unreviewed r12).

## Round 10 — 2026-07-21

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose agent, model `claude-fable-5`), new context, spawned from the orchestrating `llp-super-refine` session; session-inherited reasoning effort; instructed to verify inline and not delegate.
- **Date:** 2026-07-21
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r12, commit `b4fa695` (with co-revised LLP 0138)
- **Redaction:** none — repository read directly; nothing sent off-machine
- **Method:** same brief as prior rounds plus explicit instruction to verify inline and to check the r12 cross-document fixes; independence rule forbidding `llp/reviews/0137-*`; not shown any prior round's findings.
- **Verdict:** NOT READY (single material coherence defect — a regression introduced by r12's pre-hardening-boundary edit)

### Verbatim review

I have completed verification of all load-bearing claims. The factual spine of LLP 0137 is unusually accurate, and I found one genuine residual cross-document contradiction at the exact seam the task flagged. Here is my review.

---

# Independent Review — LLP 0137 (r12) + companion LLP 0138

## 1. Overall assessment

This is a strong, honest, and technically careful Decision that does the right core thing: it stops the repository from describing a GKI-plus-stock-vendor-module bring-up as "mainline-only," legalizes a bounded and replaceable bootstrap substrate behind Expose-owned interfaces, and puts a hard calendar timebox and pivot gate on the Nothing display effort. The factual spine is accurate — I checked roughly twenty load-bearing citations against the referenced documents and every one held, several with impressive precision (e.g., the document correctly distinguishes that the run-104 fd-close state-drop observation lives in LLP 0120's D3 run log, not in the display-path doc's summary, which describes 103/104 only as all-plane pre-null pruning — verified: display-path doc line 15 vs. LLP 0120 line 624). The safety contract (fail-closed module loading, two independent durable evidence sinks, global `kernel.modules_disabled=1` seal, broker-as-sole-ioctl-submitter, no-bypass single-fd topology) is thorough and fail-closed. The governance-concentration risk is named and given a second-reader check.

The document is also admirably self-aware: it states outright that the island spike is "close to structurally foreclosed as written" and that outcome 3 (host-first pivot) is the anticipated default. That honesty is a feature.

I found **one material coherence defect**: LLP 0137 line 490 and LLP 0138 line 84–88 give literally opposite answers to the single most consequential question the exercise records — "can a pre-hardening Tier 3 run be recorded as `llp0120_outcome = D6 achieved`?" That must be reconciled before acceptance. Everything else is minor or is a defensible, explicitly-owned judgment call.

## 2. Strengths (with citations)

- **Factual accuracy under scrutiny.** The GKI/per-SoC framing matches LLP 0059 lines 279–285 ("likely wrong… Recommended: per-SoC-family kernels"); the "compat warrants its own RFC" claim matches 0059 line 15; Tier eligibility respects LLP 0089 line 186 ("Reference: native-only for critical subsystems"); the stock-KMI Kconfig facts, the `bootimg-stockcert-001`/`bootimg-modsigdiag-001` M5 artifacts (LLP 0114 lines 518, 528–531), the `console=ttynull`/`con_enabled=0` adverse bootargs (LLP 0122 lines 172–173), the 170-module closure and `goodix_fp.ko` at display-path doc lines 116/173/198, the composer-service Binder-front-end characterization (LLP 0133 lines 44/204), Bars A/B/C with commercial stricter than Reference (LLP 0104 lines 16–18, 38), and the fd-close run log (LLP 0120 lines 624/634/636) all check out.
- **Precise, honest sourcing of the pivot substitution.** Context (lines 116–132) does not overclaim: it states plainly that none of LLP 0133's three triggers (verified: 0133 lines 157–159) has *strictly* fired and that LLP 0136's conjunctive fallback-decision gate (verified: 0136 line 700) has not fired, then owns the calendar-timebox substitution as "this Decision's own contribution and responsibility."
- **The three-field outcome model** (`llp0120_outcome` / `substrate_disposition` / `hardening_status`) and the authoritative outcome-decision table (lines 1071–1079) are exactly the right instrument for a single-operator close-out under deadline, converting a judgment call into a mechanical table lookup.
- **Genuine closure of the 0138-only activation cell.** The historically-blocking gap (0137 unaccepted, 0138 accepted) is closed on the correct side: LLP 0138 §"Tier 3 stock-KMI fail-closed precondition" (lines 52–77) independently adopts the pinned contract on its own authority, so no activation cell permits unhardened kernel-context vendor-module D6 credit.
- **Contingent island authorization (adopted Option C-minus form, lines 214–234, 553–562)** is a proportionate answer to the "don't authorize vendor execution on a blocker the cheap disproof would kill" concern, and the secure-world/firmware localization is correctly made a *cancel-the-island* gate (lines 993–998), not a mere conversion.

## 3. Concerns

### C1 — Cross-document contradiction on whether a pre-hardening run is "D6 achieved" (severity: **material**)

**Evidence.** LLP 0137 line 489–490, describing any Tier 3 stock-KMI run before the hardening deliverable lands: *"Such runs can never satisfy a D6 outcome."* But LLP 0138 lines 84–88, describing the identical near-miss run: *"Such a run **does establish `llp0120_outcome = D6 achieved`** — D6 is one of LLP 0120's terminal outcomes and the run met its contract — but it cannot earn final substrate credit (outcome 1) until Tier 3 hardening lands."* LLP 0137's own near-miss clause (lines 507–518) and outcome-decision table row (line 1075) side with 0138 — `llp0120_outcome = D6 achieved`, provisionality confined to `substrate_disposition`/`hardening_status`. So line 490, taken at face value, contradicts both 0138 and the rest of 0137.

The root cause is that line 490 uses the un-disambiguated phrase "a D6 outcome" — the exact overloading the r10/r11 three-field split was introduced to eliminate. The field-separation apparatus was added but line 490 was never updated to match it. This lands precisely on the seam the review was asked to scrutinize, and it governs the single most valuable recorded output of the whole window.

**Resolution criteria.** Reword line 490 to use the disambiguated field names, e.g.: "Such runs can never earn a **creditable substrate outcome (outcome 1 or 2)**; where a run separately meets the full LLP 0120 contract, `llp0120_outcome` may still record *D6 achieved* under the near-miss clause, with credit withheld in `substrate_disposition`/`hardening_status`." After the edit, confirm no other sentence in either document uses bare "D6 outcome" to mean substrate credit where the three-field model would read it as `llp0120_outcome`.

### C2 — Acceptance is a heavy atomic bundle whose pins do not yet exist, on a 6-day fuse (severity: **material**, but with a built-in resolution path)

**Evidence.** Acceptance requires (lines 913–960, 1254–1271; 0138 acceptance checklist items 6–9): dual acceptance by 2026-07-27; a validated LLP 0137 commit/blob + "Stock-KMI kernel-module contract" section-heading pin carried in *both* documents; a validated LLP 0120 blob pin in *both* documents; atomic dated authority notes on LLP 0002/0016/0039/0059/0089/0133; a committed external-evidence provenance record (Kconfig lines + digest, display-decision blob, waiver run IDs); the LLP 0134 routing note; and a schedule-to-absolute-date mapping. Today is 2026-07-21. LLP 0137's r12 history explicitly states the Tier 3 pin is still "to be pinned in the acceptance note" (not yet populated), and acceptance "fails if any pin is absent or a named heading does not exist."

This is correct design (it prevents contract drift under a still-`Draft` LLP 0120), but it is a lot of exact, mechanically-gated work to land atomically in six days for a single operator who is also expected to be running the Tier 3 hardening deliverable and the host slice.

**Resolution criteria.** The pre-drafted ready-to-apply acceptance diff and pre-registered empty outcome record (line 957–960) must actually exist and be reviewed *before* 2026-07-27, and the pin-validation checklist (0138 item 9) must be dry-run against the intended commit so that heading text and blob hashes are confirmed present rather than discovered missing at acceptance. This is a state-of-readiness gate, not a design change.

### C3 — Specification weight vs. expected execution path (severity: **material**, but explicitly owned)

**Evidence.** The document is 1581 lines and, by its own aggregate-budget-honesty section (lines 1045–1063), the island critical path costs ~19 person-days plus the Gate A item-8 source-kernel config delta and full requalification, inside a window with at most nine calendar days to the Gate A conversion date, under a two-attended-sessions-per-week cap and a protected host workstream — so the island is "close to structurally foreclosed as written," with outcome 3 the "anticipated default." The bulk of the document (Gates A/B0/B1/C, the two-stage broker, the display authority matrix, the isolation profile, the conformance suites, eight open questions) therefore specifies a path the author expects not to run, and it consumed twelve revisions of multi-model review. Pure Option C-minus (defer the apparatus, write it only if the native candidates return a favorable disproof) is lighter; the document rejects it only on the ground that a favorable disproof would then arrive with no authorized path before 2026-08-19 (lines 231–234).

The concern is decision-quality/proportionality, not correctness. It is largely mitigated because (a) the author surfaces it explicitly and asks the accepting authority to "bind the window knowing it" (line 1057), (b) the contingent-authorization form ensures no vendor execution opens until the cheap native disproof clears it, and (c) the persistent core (tier vocabulary, Tier 3 contract, provenance rules) survives as the seed of the standing RFC regardless of the spike outcome.

**Resolution criteria.** No text change required; the accepting owner should explicitly record that they accept the review/complexity cost of pre-authorizing a contingent-and-expected-to-convert island rather than deferring it — which the document already structurally invites. I flag it so that acceptance of the complexity is a conscious act, not a default.

### C4 — `num_bl_frames` "command-backlight interpolation" characterization not fully traceable (severity: **minor**)

**Evidence.** The conformance section (lines 849–856) attributes to "LLP 0120's static SDE counter closure" the claim that `num_bl_frames` "is a command-backlight interpolation frame count, not a scanout counter." The run logs use `num_bl_frames=0` pervasively as a negative signal (consistent with the caution), but I could not locate the specific static-closure text asserting the "backlight interpolation" interpretation in LLP 0120 or the display-path doc. The guidance itself (do not treat it as a universal pass condition) is sound and conservative regardless.

**Resolution criteria.** Either cite the exact LLP 0120 line/run establishing the `num_bl_frames` semantics, or soften "Per LLP 0120's static SDE counter closure" to "Treat `num_bl_frames` as a path-specific diagnostic" without the specific provenance claim.

## 4. Suggestions (non-blocking)

- **Retire the loose word "outcome" project-wide in these two documents.** The corpus overloads "outcome" across LLP 0120's four terminal outcomes, this Decision's substrate outcomes 1/2/3, and the `llp0120_outcome` field. C1 is the acute case, but a one-time global disambiguation pass (always writing `substrate_outcome_N` and `llp0120_outcome`) would remove a recurring foot-gun for the single operator recording the 2026-08-19 result.
- **Cross-check the near-miss 7-day tail against the 2026-08-05 hard cutoff explicitly.** For outcome-1 conversion, the tail requires "the hardening deliverable landed and the result revalidated" (line 522). Since the deliverable's own hard cutoff is 2026-08-05, add one sentence stating that a near-miss revalidation run in the tail executes under the (by-then-landed) *hardened* Tier 3 contract, so it is creditable Tier 3, not a lab-exception run — closing the loop that C1's reword opens.
- **Consider stating the expected plan-of-record in the Summary, not only deep in the "Dated closure" section.** The honest "expected in-window plan of record is native" statement (lines 1060–1063) is buried at line ~1060; a reader who stops at the Summary could over-weight the island. One clause in point 5 of the Summary would fix this.

## 5. Open questions

- **Is the island apparatus worth pre-authorizing at all given the stated odds?** The document's own analysis (secure-world/firmware localization would *cancel* the island and put outcome 1 itself at risk; ~19 person-days vs. a ~9-day pre-conversion window) suggests the joint probability that the island survives the native disproof *and* fits budget is low. Pure C-minus remains a legitimate lighter alternative; the accepting owner should confirm the contingent-authorization tradeoff knowingly (C3).
- **Does a lawful second-operator artifact path exist for this device?** The document correctly makes this a hard Gate C dependency (lines 664–674) and open question 7, and notes that without it outcome 2 is unreachable "regardless of engineering success." If the answer is already "no," the island path is dead on arrival and the window should be planned outcome-1-or-3 from the start, further strengthening C3.
- **Blocker location** (open question 2): if the missing frame-done/retire latch is TrustZone/hypervisor-held, both the island *and* native outcome 1 fail. The two native oracles are the right first spend; the document should be read as betting the window primarily on them.
- **Stockcert coverage** (open question 5): whether `CONFIG_MODULE_SIG_PROTECT=y` with the stock certificate admits the full D6 display closure *plus* Expose's own unsigned helper modules is testable before the window opens and is correctly flagged as a pre-acceptance bench item — it should actually be run before acceptance, since a negative result reshapes the Tier 3 deliverable.

## 6. Readiness verdict

VERDICT: NOT READY

The Decision is substantively sound, factually accurate, safe, and honestly calibrated, and it is close to acceptable. It is held back by one material coherence defect (C1): LLP 0137 line 490 states that a pre-hardening Tier 3 run "can never satisfy a D6 outcome," while LLP 0138 lines 84–88, the LLP 0137 near-miss clause, and the authoritative outcome-decision table all state that such a run *does* establish `llp0120_outcome = D6 achieved` with credit withheld only in the other two fields — a literal contradiction between the two governing documents on the single most important recorded output, sitting on the exact seam this review was asked to verify. The fix is a one-sentence disambiguation, and the acceptance-bundle readiness (C2) and complexity-acceptance (C3) items should be discharged in the same pass; once C1 is reconciled and C2's pins are confirmed to exist, I would expect this to be READY.

### Orchestrator verification notes (round 10)

- **C1 is a real regression introduced by r12's pre-hardening-boundary edit.** The new lab-exception sentence ("Such runs can never satisfy a D6 outcome") uses bare "D6 outcome," contradicting the near-miss clause and LLP 0138's `llp0120_outcome = D6 achieved`. Confirmed by inspection. r13 rewords it to the disambiguated field language (creditable *substrate* outcome 1/2 withheld; `llp0120_outcome` may still record D6 achieved under the near-miss clause) and sweeps for other bare-"D6 outcome" uses.
- C2 (acceptance-bundle readiness) and C3 (proportionality) are explicitly acceptance-time / owned judgment items, not design defects; recorded as residue. C4 (num_bl_frames provenance) — r13 softens the provenance claim.
- Fable went READY (r11) → NOT READY (r12) purely because of the r12-introduced C1 contradiction; this is exactly the value of fresh per-revision review. Convergence still requires both families READY on one revision.

## Round 11 — 2026-07-21

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose agent, model `claude-fable-5`), new context, spawned from the orchestrating `llp-super-refine` session; session-inherited reasoning effort; instructed to verify inline and not delegate.
- **Date:** 2026-07-21
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r13, commit `07413c1` (with co-revised LLP 0138)
- **Redaction:** none — repository read directly; nothing sent off-machine
- **Method:** same brief as prior rounds plus explicit instruction to verify inline and to check the four r13 consistency properties directly; independence rule forbidding `llp/reviews/0137-*`; not shown any prior round's findings. The brief included an explicit instruction not to manufacture concerns to avoid READY nor to pass a real material defect.
- **Verdict:** **READY**

### Verbatim review

I have verified the entire text of both documents and independently checked the load-bearing external claims against the primary sources (LLP 0059 lines 15/279–287/298/320; LLP 0089 lines 54/106/186; LLP 0104 lines 16–18/38; LLP 0114 lines 518–521/528–532; LLP 0117 lines 16–24; LLP 0118 lines 186–203; LLP 0120 lines 37/50/53/1003; LLP 0133 lines 44/155–161/204; the display-path doc lines 95/114/116/172–173/197–198). I deliberately did not rely on anything under `llp/reviews/0137-*`. The following is my complete, independent review.

---

# Independent Review — LLP 0137 (Kernel and Vendor HAL Bootstrap Substrate), r13, with LLP 0138

## 1. Overall assessment

This is a strong, unusually rigorous and self-aware Decision. Its core move — separating Expose's *product architecture* from a temporary, replaceable *bootstrap substrate*, legalizing a bounded Android/GKI + stock-KMI dependency behind Expose-owned interfaces, and putting the whole thing under a dated pivot gate — is the right response to the actual situation the repository is in (source-built boot + Expose PID 1 + input + persistence + transient display, but no native display-policy closure). The document does not over-reach: it refuses Option B (adopt Android/GKI as the platform), keeps mainline as destination, confines the vendor-island material to one device and one spike, and is honest to the point of stating that the island spike is "close to structurally foreclosed as written" (0137 ~line 1113).

I checked the four consistency properties the brief flagged, and all four now hold:

- **(a)** Pre-hardening runs "can never earn a **creditable substrate outcome (outcome 1 or 2)**" while a full-LLP-0120 run "may still record *D6 achieved* under the near-miss clause" with credit withheld in `substrate_disposition`/`hardening_status` (0137 lines 507–510; near-miss clause lines 531–545; mirrored in 0138 lines 83–100). Consistent — provisionality lives only in the two disposition fields, never in `llp0120_outcome`.
- **(b)** "**No Expose-side Tier 3 stock-KMI module insertion happens before the hardening deliverable lands**" (0137 lines 512–521), with the only permitted pre-hardening device work being the stockcert oracle (stock-Android boot, no Expose insertion) and passive bus-side observation. Mirrored in 0138 lines 74–81. Consistent, and it is the *safe* direction (the Workstream B freeze wins over the lab exception).
- **(c)** The outcome decision table explicitly resolves acceptance-timing "first, by the activation matrix (authoritative), not by this table" and correctly routes late dual acceptance to Row-2 native-only semantics rather than "inoperative" (0137 lines 1128–1133; activation matrix lines 937–945). Consistent.
- **(d)** 0137 and 0138 agree on the mirrored machinery: the Tier 3 contract adopted by reference to the pinned commit (0138 lines 52–70), the near-miss provisional row and three-field record (0138 lines 83–100, 299–309), the global autoload seal / two evidence sinks / runtime firmware integrity / preserved `MODULE_SIG_PROTECT` (0138 item 12, lines 355–368; success criteria item 3, lines 191–194), and the 2026-08-05 hard cutoff binding in every activation state. Consistent.

The factual spine is accurate. I confirmed independently: `bootimg-stockcert-001` did boot stock Android with `CONFIG_MODULE_SIG_PROTECT=y` preserved and unsigned vendor modules at `sig_ok=0` still loading (0114 lines 528–532), and `bootimg-modsigdiag-001` deliberately did **not** reach `boot_completed` (0114 line 521) — so the document's "could" hedge on combining them into a boot-complete instrumented oracle (0137 lines 1058–1067) is warranted, not overclaimed. The panel-selector loss (`dsi_display0=...rm69260...`) is real (display-path doc line 95; Silver 024). The 170-module closure really includes `goodix_fp.ko` (display-path lines 116/173/198), supporting the claim that relabeling it "audited" would not satisfy the necessity contract.

## 2. Strengths

- **Safety property is closed on both sides.** The most important invariant — no unhardened kernel-context vendor-module D6 credit in *any* activation cell — is genuinely closed: 0138 independently adopts the full Tier 3 fail-closed contract on its own authority (0138 lines 52–81), covering the "0138 accepted, 0137 not" cell that 0137 cannot bind itself (0137 lines 488–498). The fail-open stage0 loader (given) is correctly identified as a *gap*, not a capability, and the freeze plus no-insertion rule means the current fail-open state cannot produce credit.
- **The pre-module evidence sink is required to be proven, not named.** Given the genuinely adverse `console=ttynull` / `qcom_geni_serial.con_enabled=0` bootargs (0122, cited 0137 lines 466–476), the contract demands **two independent durable evidence paths** with safe-halt-to-bootloader if both fail, and an early negative test demonstrating retrievability after the recovery action (0137 lines 436–476). This is the right standard and resists the easy hand-wave.
- **The DRM broker topology is sound.** "No-bypass, exactly one topology": the broker holds every real DRM primary/lease fd for its lifetime; the island never receives a real fd by open, inheritance, or `SCM_RIGHTS`; "handoff" is an in-broker permission change, not an fd transfer (0137 lines 751–765). The deep-copy-into-broker-owned-memory-before-validation rule to close TOCTOU (lines 767–773), and the recognition that device-node/seccomp filtering *cannot* validate the nested atomic-commit object graph (lines 748–751), are correct and non-obvious.
- **The Gate A kernel-capability audit is empirically grounded and cannot be waved through.** It names the actual missing controls (`CONFIG_PID_NS`/`CONFIG_CGROUP_PIDS`/`CONFIG_CFS_BANDWIDTH` unset while `CGROUP_BPF`/`NET_NS`/`SECCOMP_FILTER` set — given, and consistent) and forces a source-kernel config delta with full requalification or declared Gate-A failure (0137 lines 633–642).
- **Honest about its own odds and its own governance.** The ~19-person-day aggregate-budget-vs-~9-calendar-day statement (lines 1104–1122), the "outcome 3 is the anticipated default" statement (lines 1180–1185), and the governance-concentration risk with a required named second reader for the outcome record (lines 1262–1268) are exactly the disclosures a single-operator decision under deadline should carry.
- **The stockcert oracle is the best idea in the document** and is correctly labeled evidence-only: a stock-Android boot can never satisfy LLP 0120's Expose-PID-1/no-stock-`init` requirement, so it earns outcome 1 only indirectly via a later native replay (0137 lines 1077–1082). It routes around the SELinux userspace-dump wall, needs zero vendor execution under Expose, and its output simultaneously seeds broker policy, the native replay recipe, and the Gate A capsule signal.

## 3. Concerns

**C1 — Legibility of the lab-exception → nullified interaction (minor).**
The document spends a full paragraph specifying a "narrow, expiring lab exception" for pre-hardening Tier 3 runs (0137 lines 498–510), then the next paragraph declares that no Expose-side Tier 3 insertion happens at all pre-hardening, "mak[ing] the lab exception effectively empty for Expose-side Tier 3 insertion" (lines 512–521). This is *safe* (errs restrictive) and the r13 note explains it as the deliberate fix for the r12 contradiction, but a reader can easily mistake the still-present exception text as licensing attended insertion. Evidence: 0137 lines 498–521.
*Resolution criteria:* Non-blocking. Optionally, tighten the lab-exception paragraph to state up front that for Expose-side Tier 3 insertion the exception is empty by construction (freeze wins), leaving the exception's descriptive machinery only for the non-Expose-insertion cases it actually governs.

**C2 — Proportionality of fully specifying island machinery expected to be foreclosed (minor, decision-quality).**
The document itself judges the island spike "close to structurally foreclosed" and states the expected in-window plan of record is native (0137 lines 1113–1122). It nonetheless fully specifies Gates A/B0/B1/C, the broker two-stage design, the authority matrix, and per-task budgets. The Option C-minus analysis (lines 214–234) and the "contingent island authorization" (lines 582–591) directly address this: the apparatus is written now so a favorable native disproof has an authorized path before 2026-08-19, but stays dormant unless the cheap native disproof clears it. This is a defensible answer, and I do not think it is wrong — but the reviewer/author cost of specifying-to-close machinery that is expected not to run is a real decision-quality tradeoff that the *accepting authority* should sign off on with eyes open, not just the author.
*Resolution criteria:* Non-blocking; the document already discloses this. Consider one explicit sentence in the acceptance checklist asking the owner to affirm they accept paying the specification cost for expected-dormant apparatus.

**C3 — The candidate capsule (open question 1) is the real crux and is unanswered by construction (material — but correctly handled as an open question, not a defect).**
Gate A cannot pass without a named candidate capsule (0137 Gate A item 2, lines 597–609), and the document itself records that the evidence is *adverse* to the obvious candidate: the composer-service is a Binder front end above SDM/HWC "without a named lower payload" (verified against 0133 lines 44/204). So the one thing that would make the island real is precisely the thing not yet in hand. This is not a flaw in the Decision — it is honestly surfaced as Open Question 1 and as the Gate A gating item, and the contingent-authorization design means nothing unsafe happens while it is unresolved. I raise it only to confirm the Decision does not paper over it: it does not.
*Resolution criteria:* Already resolved as a matter of document quality — the item is correctly gated and the adverse evidence is stated. No change required for acceptance; the capsule is legitimately spike-time work.

**C4 — LLP 0120, the definitional bedrock, is still Draft (material, but mechanically mitigated).**
Both documents rest entirely on LLP 0120's D6 definition and terminal outcomes, and 0120 is `Draft` (0137 lines 964–969). The mitigation — pin the exact blob at acceptance, with a two-step annotated-tag procedure to avoid the self-referential-pin cycle, and a checklist item that *fails acceptance* if any pin is absent or a named heading/section digest mismatches (0137 lines 970–981; 0138 acceptance item 9, lines 711–716) — is genuinely sufficient to prevent drift.
*Resolution criteria:* Satisfied on paper. The only residual is operational: the pins must actually be populated and validated at acceptance. Both documents make that a hard, mechanically-checked gate, so this is closed provided the checklist is honored.

## 4. Suggestions (non-blocking)

- **Elevate the stockcert-oracle trace to a first-class window success condition.** It already is the "default first in-window device step" (0137 line 1037). Consider stating that a captured stock-side SDM bring-up trace is itself a valuable window output that survives outcome 3 (it prices any future native replay and answers Open Question 2), so the outcome record can distinguish "pivoted with the map in hand" from "pivoted blind."
- **In the pre-registered outcome record, make the near-miss sub-case explicit.** Given (b), a Tier 3 near-miss can only arise when the hardening *deliverable* landed (possibly late, per lines 482–484) but full attestation/revalidation of the crediting run is incomplete at 2026-08-19. The pre-registered fields would be clearer if they named that sub-case so the seven-day tail is not misread as reopening pre-hardening insertion.
- **Consider whether the whole-document form should be split at close-out sooner rather than "eventually."** The expires-versus-persists note (lines 76–84) already commits to extracting the persistent core into a standing RFC. Naming a dated trigger for that extraction (e.g., tied to the 2026-08-19 outcome) would prevent the fused artifact from outliving its justification.

## 5. Open questions

1. **Candidate capsule (0137 OQ1):** which exact extracted library path, given the composer-service is an adverse Binder front end with no named lower payload? Gate A is blocked on this.
2. **Blocker location (0137 OQ2):** is the missing frame-done/retire latch reachable from normal-world userspace at all, or TrustZone/hypervisor-held (hw-fence, Cesta SCC)? If the latter, the island is cancelled outright and outcome 1 is itself at risk (lines 1052–1056). The two native candidates are the cheap disproof.
3. **Handoff survival (0137 OQ3):** can armed panel/scanout state survive an in-broker permission transition given the recorded state-release-on-fd-close evidence (Clear runs 104/121/122; run 105 held-open control — 0137 lines 853–859)?
4. **Second-operator lawful artifact path (0137 OQ7):** without one, a compliant-island D6 (outcome 2) is unreachable regardless of engineering success (lines 698–703). This should be resolved *before* island investment, not discovered at Gate C.
5. **Stockcert coverage (0137 OQ5):** does `MODULE_SIG_PROTECT=y` + stock cert admit the full D6 display closure *plus* Expose's own unsigned helper modules? The document flags this as testable before the window opens — it should actually be tested early, because a negative answer reshapes the whole Tier 3 plan.

## 6. Readiness verdict

`VERDICT: READY`

The four flagged consistency properties (a)–(d) hold, and I verified them directly in the current text rather than trusting the revision notes. The load-bearing external claims check out against the primary sources. The one safety-critical invariant — no unhardened kernel-context vendor-module D6 credit in any activation cell — is closed on both sides via 0138's independent adoption of the Tier 3 contract, and the current fail-open stage0 loader is correctly treated as a gap that the freeze plus the no-pre-hardening-insertion rule prevents from producing credit. The document is feasibility-honest to a fault (it declares its own island spike near-foreclosed) and structures the outcome as a mechanical, pre-registered table so the concentrated single-operator governance cannot silently extend the window. My remaining concerns are legibility (C1), a disclosed proportionality tradeoff (C2), and an unresolved-by-design candidate capsule (C3) — none of which is a correctness, coherence, safety, or feasibility defect: C1 is safe-direction polish, C2 is explicitly surfaced for the owner, C3 is correctly gated as spike-time work behind contingent authorization, and C4's drift risk is closed by hard mechanical pins. The only true precondition to accepting is operational, not textual: the LLP 0137 commit/section-digest and LLP 0120 blob pins must be populated and validated at acceptance, which both documents already make a fail-the-acceptance gate.

### Orchestrator verification notes (round 11)

- **Fable-family READY on r13**, verifying all four r13 consistency fixes directly in the text (not from revision notes) and re-checking the factual spine. Consistent with LLP 0005's "ready" definition; all four concerns are explicitly minor/non-blocking or correctly-gated-open-question.
- Convergence to `Review` requires the round-11 Codex verdict on the same r13 revision to also be READY. If it is, r13 is the converged revision and no further edits are made.

## Round 12 — 2026-07-21

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose agent, model `claude-fable-5`), new context, spawned from the orchestrating `llp-super-refine` session; session-inherited reasoning effort; instructed to verify inline and not delegate.
- **Date:** 2026-07-21
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r14, commit `e5d848f` (with co-revised LLP 0138)
- **Redaction:** none — repository read directly; nothing sent off-machine
- **Method:** same brief as prior rounds plus explicit instruction to verify inline and to check the five r14 consistency properties directly; independence rule forbidding `llp/reviews/0137-*`; not shown any prior round's findings; the brief explicitly instructed neither to manufacture concerns to avoid READY nor to pass a real material defect.
- **Verdict:** **READY**

### Verbatim review

I have verified the full text of both documents and the load-bearing claims against the source LLPs. All factual citations check out. Here is my review.

---

# Independent Review — LLP 0137 (r14) + companion LLP 0138

## 1. Overall assessment

LLP 0137 is a mature, heavily-iterated Decision (14 revisions, 11 rounds of dual-model review) that does exactly what a bootstrap-exception Decision should: it separates Expose's durable product architecture from a temporary, replaceable, per-device substrate; it legalizes what the repository is already doing (GKI + stock-KMI modules) so dependencies become legible; and it puts a dated stop condition on an open-ended phone effort. The r14 revision resolves the genuine circularity that r13 introduced — a categorical pre-hardening insertion freeze that would have forbidden the very exact-device runs needed to validate the hardening deliverable — via a bounded, attended, temporary-boot, non-credit **hardening-qualification phase**. That fix is coherent and correctly mirrored in LLP 0138.

The factual spine is accurate. I independently confirmed every load-bearing external claim (see Strengths). The two documents are mirror-consistent on all shared machinery. The document is unusually honest about its own odds (it states the island spike is "close to structurally foreclosed" and outcome 3 is the anticipated default). I find no unresolved material correctness, coherence, safety, or feasibility defect. Remaining items are clarity-level.

## 2. Strengths (with citations)

- **The r14 freeze/qualification reconciliation is logically sound.** The freeze is scoped to "no Expose-side Tier 3 stock-KMI insertion *for D6-candidate or creditable purposes* before the deliverable is validated" (0137 §"'Implemented candidate' versus 'validated deliverable'"). Qualification runs are neither D6-candidate nor creditable, so permitting them is not a contradiction — it is the narrow carve-out the deliverable's own validation requires (leave-one-out necessity, a real `request_module()` autoload-seal negative test, post-recovery evidence-sink proof, which "host and static preflight cannot establish"). Packaging "mechanically rejects any other module-loading artifact while qualification is incomplete." Check (a) passes.
- **The "D6 with hardening outstanding" near-miss state is genuinely eliminated, not merely renamed.** Because validation always precedes any D6-candidate run, a full-LLP-0120 D6 "always occurs on the already-hardened substrate," so `hardening_status = met` by construction for a native Tier 3 D6, and `n/a` for a Tier 1/2 native D6 that uses no stock-KMI (0137 §"No 'hardening outstanding' near-miss state exists" and the outcome decision table rows; 0138 lines 85-96, 299-300). The outcome decision table contains no "hardening outstanding" row. The only residual provisional is the documentation-completeness tail (7-day, auto-converts to outcome 3). Check (b) passes.
- **The 0059↔0104 crosswalk is corrected.** 0059's Reference maps to "Bar B plus minimum Bar C, native-only for critical subsystems" — no longer the Bar-A-only bug of an earlier revision — and explicitly preserves LLP 0089's native-only-for-critical rule (0137 admissibility table + following paragraph). I verified 0059 defines Reference as its highest tier and Basic as lowest (0059 lines 319-320), 0104 defines Bars A/B/C with Supported/commercial stricter than reference phone (0104 lines 16-18, 22, 38), and 0089 states "Reference: native-only for critical subsystems" / "Supported: native-first" (0089 lines 186-187). Check (c) passes.
- **The stockcert oracle is correctly framed as an explicit `runtime_mutation` exception, not "zero vendor execution."** 0137 §"Dated closure" candidate (b): "This is *not* 'zero vendor execution' — Expose builds, instruments, selects, and boots the kernel, and stock Android then loads `sig_ok=0` vendor modules in kernel context." I confirmed against LLP 0114 that `bootimg-stockcert-001` satisfied M5 with preserved `CONFIG_MODULE_SIG_PROTECT=y` (89 `system_dlkm` modules `sig_ok=1`, unsigned vendor modules still `sig_ok=0` but no longer blocking boot), and that `bootimg-modsigdiag-001` is the instrumentation vehicle (0114 lines 518, 528-532). The oracle is evidence-only and can never be a D6 outcome (stock-Android boot cannot satisfy LLP 0120's Expose-PID-1 requirement). Check (d) passes.
- **0137 and 0138 agree on all mirrored machinery.** Freeze, qualification phase, near-miss removal, three independent outcome fields, completeness tail, the Tier 3 contract adopted **by reference to a pinned commit** (0138 lines 54-63, not the mutable Draft), the `runtime_mutation`/bus-side pre-validation carve-outs, and the pin-validation acceptance gates all correspond. The complete-coverage argument for the Tier 3 contract holds across every activation cell: 0137 binds it whenever 0137 is operative; 0138 independently adopts it for the 0137-not-accepted/0138-accepted cell; the "neither accepted" cell correctly binds nothing. Check (e) passes.
- **Every other external citation I spot-checked is accurate:** LLP 0136's conjunctive fallback-decision gate (0136 line 700) vs the weaker disjunctive D3 gate; LLP 0133's three qualified reopening triggers (0133 lines 157-159); LLP 0016 naming Nothing "primary bring-up and shipping target" (0016 line 30, load-bearing for the outcome-2 "substantive amendment" claim); LLP 0122 bootargs `console=ttynull` / `qcom_geni_serial.con_enabled=0` and PSTORE present (0122 lines 172-173, 230); LLP 0117 candidate map (Fairphone 5 leading second, OnePlus 6T bench-only, Sony post-unlock camera penalty); LLP 0118's provenance classes; the display-path doc `goodix_fp.ko` at lines 116/173/198, the `rm69260` selector-loss at line 1206, the 170-module closure, and the 103/104-are-only-pre-null-pruning caveat (doc line 15) that justifies sourcing the fd-close observation to 0120's D3 log rather than the display-path doc. The document's care about *which* document records *which* fact is exemplary.
- **The global autoload seal is technically correct** (`kernel.modules_disabled=1` read-back, not a process-local `CAP_SYS_MODULE` drop, with a real-`request_module()` negative test), and the DRM broker no-bypass topology (broker holds every real fd/lease for its lifetime; island never receives a real fd by open, inheritance, or `SCM_RIGHTS`; "handoff" = in-broker permission change) closes the fd-close state-release evidence coherently.

## 3. Concerns

**C1 — 0059↔0104 crosswalk floor is non-monotonic across support tiers. Severity: minor.**
The admissibility table gives 0059-Supported a floor of "Bar B plus **enough** Bar C" and 0059-Reference a floor of "Bar B plus **minimum** Bar C." Since Reference is 0059's *highest* tier, a reader treating the column ("Minimum admissible `product_bar_0104`") as a monotone ladder will find the highest tier carrying a *lower* product-maturity floor than the tier below it. The document is aware of and repeatedly flags the 0059/0104 naming cross (0104-Supported/commercial is stricter than 0104-reference-phone), and the native-only rider adds strictness to Reference on a different axis, so this is defensible as written and the mapping the task certifies is present and correct. *Evidence:* the two adjacent table rows plus the "Reference"/"Supported" name-different-things note. *Resolution criteria:* add one sentence at the table stating the floors are intentionally non-monotonic because the 0059 support-tier label and the 0104 posture label cross, so no reader infers Reference < Supported in product maturity. Non-blocking.

**C2 — Qualification runs' Gate A-0 rights coverage is implicit, not restated at the carve-out. Severity: minor.**
Qualification runs perform Expose-side Stage0 module insertion, so they require the owner-signed Gate A-0 execution-rights determination. That is covered by the universal "One rule governs execution rights … Stage0 module loading … ordinary Tier 3 diagnostics, and creditable runs are all covered," but the hardening-qualification paragraph itself does not cross-reference it. *Resolution criteria:* add "(governed by the Gate A-0 execution-rights determination, like every Expose-controlled module load)" to the qualification-phase description. Non-blocking; no actual gap exists.

**C3 — The completeness tail records `llp0120_outcome = D6 achieved` while a Required LLP 0120 item (non-operator reproduction) is outstanding. Severity: minor.**
0137 lists non-operator reproduction as part of the pinned LLP 0120 contract (Gate C necessary-not-sufficient paragraph), yet the completeness tail records "D6 achieved" provisionally before it is captured. This is a defensible operational compromise — it is explicitly provisional, host execution is schedule-driving regardless, and it auto-converts to outcome 3 on day seven — but "D6 achieved" for a run still missing a Required item is a slight overstatement of the label. *Resolution criteria:* either keep as-is (acceptable, since the provisionality and auto-conversion are explicit) or annotate the field as "D6 achieved (provisional — reproduction pending)" so the raw label is never read as final. Non-blocking.

**C4 — Document scale. Severity: minor (decision-quality).**
At ~1,708 lines the Decision is roughly 2× LLP 0001's ~800-line split heuristic and fuses Decision/Spec/Plan material. The document confronts this directly and justifies staying whole (single-operator cognitive load; the expiring spike machinery is only legible against the persistent tier vocabulary; extraction into a standing RFC at close-out). The rationale is honest and the atomic-acceptance-bundle argument shows a split is not required for atomicity. This is an accepted judgment call, not a defect. *Resolution criteria:* none required; I would only ask that the close-out extraction of the persistent core (terminology, tier vocabulary, Tier 3 contract, provenance rules) into the standing RFC be an explicit dated close-out action so "extract later" does not silently lapse.

## 4. Suggestions (non-blocking)

- The "Aggregate budget honesty" section already concludes the island is "close to structurally foreclosed as written." Consider stating the recommended reading of that plainly at the top of the Decision section: the plan of record is native (Tier 3 hardening + two oracles + possible Expose-PID-1 replay), and the island apparatus is authorized-but-dormant insurance. It is there in the prose; surfacing it earlier would prevent a reader from over-weighting the island machinery that dominates the page count.
- Open question 5 (does `CONFIG_MODULE_SIG_PROTECT=y` with the stock cert admit the full D6 display closure plus Expose's own unsigned helper modules?) is flagged as testable before the window opens and is genuinely cheap given `bootimg-stockcert-001` already exists. Recommend making that bench check a named day-1/pre-acceptance item rather than an open question, since a negative result reshapes the whole Tier 3 deliverable.
- The two-step annotated-tag pin procedure (to escape the self-referential-pin cycle) is correct but subtle; a one-line worked example in the acceptance note would de-risk execution under deadline.

## 5. Open questions

- The document's own eight open questions are well-chosen and correctly scoped (candidate capsule identity; blocker location — userspace vs TrustZone/hypervisor; handoff survival; buffer contract; stockcert coverage; pivot target; rights beyond redistribution; Community-tier budgets). None of these needs to be *answered* for acceptance — they are the spike's value-of-information — but Q2 (blocker location) is the load-bearing one: if either native candidate localizes the missing operation to secure-world/firmware, the island is cancelled outright and outcome 1 itself is at risk on this device. That dependency is correctly wired into the contingent-authorization gate.
- One residual governance question the document acknowledges but cannot fully resolve: author = project owner = accepting authority are the same person, and the multi-model loop plus one named second reader for the 2026-08-19 outcome record are the only independent checks. This is the best available mitigation under single-operator reality; it is a standing project condition, not a defect in this Decision.

## 6. Readiness verdict

VERDICT: READY

All five load-bearing checks the review targeted pass on the actual text: the hardening-qualification carve-out is correctly scoped so it does not contradict the creditable-insertion freeze; the "D6 with hardening outstanding" near-miss state is genuinely removed with `hardening_status = met` by construction (`n/a` for Tier 1/2 native, and only a documentation-completeness tail remaining provisional); the 0059↔0104 crosswalk maps Reference to Bar B + minimum Bar C and preserves 0089's native-only-for-critical rule; the stockcert oracle is an explicit `runtime_mutation` exception rather than "zero vendor execution"; and LLP 0137 and LLP 0138 agree on every mirrored invariant, with the Tier 3 contract pinned to a committed revision and cross-adopted so no activation cell permits unhardened kernel-context vendor-module D6 credit. I independently verified the factual spine against LLP 0016/0039/0059/0089/0104/0114/0117/0118/0120/0122/0133/0136 and the display-path decision doc, and every citation holds. The remaining concerns (C1–C4) are clarity- and decision-quality-level and are explicitly labeled non-blocking; none is a correctness, coherence, safety, or feasibility defect. The document is ready to proceed to acceptance under the LLP 0001 process.

### Orchestrator verification notes (round 12)

- **Fable-family READY on r14** — the third Fable READY (r11, r13, r14), here verifying all five r14 consistency fixes directly and re-checking the factual spine. All four concerns explicitly minor/non-blocking.
- Convergence to `Review` requires the round-12 Codex verdict on the same r14 revision to also be READY. If it is, r14 is the converged revision and no further edits are made.

## Round 13 — 2026-07-21

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose agent, model `claude-fable-5`), new context, spawned from the orchestrating `llp-super-refine` session; session-inherited reasoning effort; instructed to verify inline and not delegate.
- **Date:** 2026-07-21
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r15, commit `cf45da1` (with co-revised LLP 0138)
- **Redaction:** none — repository read directly; nothing sent off-machine
- **Method:** same brief as prior rounds plus explicit instruction to verify inline and to check the four r15 consistency properties directly (including that non-operator reproduction is a Required LLP 0120 item and that LLP 0126/0134 contain the named safety sections); independence rule forbidding `llp/reviews/0137-*`; not shown any prior round's findings; instructed neither to manufacture concerns nor to pass a real defect.
- **Verdict:** NOT READY (one isolated blocking coherence defect — a stale prose paragraph in LLP 0138 that r15's edit missed)

### Verbatim review

I have completed all verification. The factual spine checks out; I found one material coherence defect. Here is my review.

---

# Independent Review — LLP 0137 (r15) + companion LLP 0138

## 1. Overall assessment

This is a strong, unusually self-aware pair of documents. LLP 0137 does the hard and correct thing: it makes the Android/GKI/stock-KMI dependency *explicit and bounded* instead of letting "mainline-only" quietly coexist with a vendor-module boot path. The Tier 3 fail-closed contract, the contingent (not standing) island authorization, the dated pivot, and the candid "close to structurally foreclosed" budget honesty are all high quality. The factual spine is accurate: I independently verified the stock GKI Kconfig claims, the stage0 fail-open loader, the `DISABLE_MODULE_SIG_PROTECT=1` default, the `bootimg-stockcert-001`/`bootimg-modsigdiag-001` M5 results in LLP 0114, `num_bl_frames` as a command-backlight interpolation counter (LLP 0120 SDE-counter closure), the `console=ttynull` bootargs (LLP 0122), non-operator reproduction as a *Required* LLP 0120 item, all six named LLP 0134 safety sections, and LLP 0126's host-and-serial rule.

However, there is one material internal contradiction in LLP 0138 that reintroduces exactly the false-positive-D6 defect the r13→r15 revision chain fought to eliminate. Because LLP 0138 is designed to be a safety-critical *standalone carrier* in the 0138-only activation cell, a governing-prose statement that records D6 achieved while a Required item is missing is not cosmetic. This blocks READY.

## 2. Strengths (with citations)

- **The Tier 3 seal is technically correct where a weaker draft would be wrong.** The contract requires a *global* autoload seal (`kernel.modules_disabled=1` read-back) and explicitly notes that a process-local `CAP_SYS_MODULE` drop does not stop the kernel servicing `request_module()` via its usermode helper, with a negative test on a real autoload path (0137 lines 369–378). That is the right kernel-level reasoning.
- **Two independent durable evidence sinks with safe-halt**, justified against the genuinely adverse substrate — I confirmed LLP 0122 lines 172–173 record `console=ttynull` and `qcom_geni_serial.con_enabled=0`, so the demand for a *proven* pre-module sink (0137 lines 482–492) is well-grounded, not boilerplate.
- **Contingent island authorization + secure-world cancel gate** (0137 lines 217–237, 600–609, 1078–1083): the island apparatus is reviewed now but cannot execute until the two cheap native candidates run and return a non-adverse result, and a TrustZone/firmware localization *cancels* the island outright. This is proportionate and is the correct use of value-of-information.
- **Budget honesty.** The ~19-person-day aggregate and the explicit statement that Gate A conversion is the expected path and the plan-of-record is native (0137 lines 1136–1154) is rare and valuable candor for a single-operator, deadline-bound decision.
- **Dual adoption of the Tier 3 contract** (0138 lines 52–70) genuinely closes the 0138-only activation gap so no cell permits unhardened kernel-context vendor-module D6 credit — verified against the activation matrix (0137 lines 958–966).
- **Global phone-side safety rule** (0137 lines 540–548) correctly pins LLP 0126 + the six enumerated LLP 0134 sections to *every* phone-side action, not just Gate B0; I verified all six sections exist (0134: Claim Rules §436, Atomic Locks §468, Run Capsule §534, Common Safety §556, Destructive Write §985, Stop Conditions §1077).

## 3. Concerns

### C1 — LLP 0138's "completeness tail" prose records `D6 achieved` while a Required item is outstanding, contradicting its own table and LLP 0137 — **material (blocking)**

**Evidence.** LLP 0138 lines 91–97 (inside "Tier 3 stock-KMI fail-closed precondition"):

> "The only residual provisional case is a **completeness tail**: a full-LLP-0120 D6 on the hardened substrate with one documentation item (e.g. non-operator reproduction) not yet captured on 2026-08-19 records `llp0120_outcome = D6 achieved` with a seven-calendar-day tail … This mirrors LLP 0137's outcome decision table so both documents agree."

This is wrong on three counts and is the exact defect r15 claims to have fixed:

1. **It records `llp0120_outcome = D6 achieved`.** But non-operator reproduction is a *Required* LLP 0120 item — I verified LLP 0120 line 50 ("A non-operator can reproduce the demo from the documentation") and line 827 (Interactive Text Input Contract). The whole r15 fix (0137 revision history lines 1420–1427) was that the tail must record the **nonterminal** `d6_candidate_pending_reproduction`, **never** `D6 achieved`, while any Required item is outstanding.
2. **It contradicts LLP 0138's own disposition table** three sections later (line 303), which correctly says `llp0120_outcome = d6_candidate_pending_reproduction (nonterminal, NOT D6 achieved)`. The document flatly disagrees with itself.
3. **It contradicts LLP 0137** (reproduction tail, lines 568–580: "**never recorded as D6 achieved** while a Required LLP 0120 item is outstanding"; and outcome decision table, line 1171). So the claim "both documents agree" is now false, and the stale term "completeness tail" and the mischaracterization "one documentation item" both survive in 0138 (line 718 of the same file already uses the corrected "reproduction tail," so 0138 is internally inconsistent in terminology too).

**Why it is material, not minor.** In the 0138-only activation cell, 0137 is inoperative and LLP 0138 is the sole governing carrier. A single operator following 0138's *prose* on 2026-08-19 would record a terminal "D6 achieved" with a Required contract item unmet — precisely the false-positive-D6 outcome the entire r8→r15 chain exists to prevent, at the exact point "where motivated reasoning would do the most damage."

**Resolution criteria.** Rewrite LLP 0138 lines 91–97 to mirror 0137 exactly: rename "completeness tail" → "reproduction tail"; stop calling non-operator reproduction "one documentation item" and name it a Required LLP 0120 item; and record `llp0120_outcome = d6_candidate_pending_reproduction` (nonterminal, NOT D6 achieved), converting to `D6 achieved`/outcome 1 only if reproduction lands within the seven-day tail, else outcome 3. After the edit, 0138's precondition prose, 0138's disposition table (line 303), and 0137's tail + outcome table must be word-consistent.

## 4. Suggestions (non-blocking)

- **S1.** 0137's heading "No 'hardening outstanding' near-miss state exists" is legitimate meta-text explaining a removal, but retaining the phrase invites future confusion with the live machinery. Consider folding it into a one-line revision-history note rather than a standing section heading.
- **S2.** The enumerated-section phone-side safety pin (six 0134 sections + 0126) lives only in 0137. In the 0138-only cell it relies on 0138's general "LLP 0134 remains authoritative" statement rather than the same enumerated pin. This is probably adequate since LLP 0134 is independently Active, but mirroring the enumerated list into 0138 would make the standalone carrier fully self-sufficient.
- **S3.** LLP 0016 names *Pink* the primary shipping target, while the lead integration lane is N-CLEAR; the acceptance-time authority note to 0016 is a good moment to reconcile that naming so the "substantive LLP 0016 amendment" lands against current reality.

## 5. Open questions

- The document's own eight open questions are well-chosen; the two that actually gate the go/no-go are Q2 (is the missing frame-done/retire latch reachable from userspace at all, or held behind TrustZone/hypervisor state a vendor island also could not arm?) and Q1 (does a nameable candidate capsule exist below the composer Binder front-end, or is the dependency closure itself proof the approach needs an Android-shaped runtime?). Both are correctly framed as hard gates, not paperwork.
- Q7 (a lawful second-operator artifact path) is correctly promoted to a hard Gate C dependency; worth confirming at acceptance that outcome 2 is planned as unreachable if no such path exists for this device.

## 6. Readiness verdict

`VERDICT: NOT READY`

The factual spine, safety contract, activation matrix, and decision quality are all sound, and every external citation I checked verifies. But LLP 0138 lines 91–97 still record `llp0120_outcome = D6 achieved` for the reproduction tail while non-operator reproduction — a verified *Required* LLP 0120 item — is outstanding, contradicting LLP 0138's own disposition table, LLP 0137's reproduction tail and outcome table, and the r15 revision-history claim that this was fixed and mirrored. Because LLP 0138 is the safety-critical standalone carrier in the 0138-only cell, this is a material coherence/correctness defect (C1) that reinstates the false-positive-D6 outcome the revision chain exists to prevent. Fixing that one paragraph to match the (already-correct) table and 0137 is the sole blocker; once done, I would expect this to be READY.

### Orchestrator verification notes (round 13)

- **C1 is a real, isolated defect** confirmed by inspection: r15's string-replace on the 0138 precondition paragraph silently failed to match (a line-break difference from the intended `old_string`), so the stale "completeness tail … records `llp0120_outcome = D6 achieved`" prose survived at 0138 lines 91–97 while the disposition table (line ~303) and 0137 were correctly updated. This is the single blocker; everything else in the review is strengths/suggestions. r16 rewrites the paragraph to match.
- The reviewer verified non-operator reproduction is a Required LLP 0120 item and that all six named LLP 0134 sections + LLP 0126's rule exist — so the global-safety and false-D6 findings rest on confirmed source text.
- Convergence still requires both families READY on the same revision; r16 fixes C1 and re-runs.

## Round 14 — 2026-07-21

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose agent, model `claude-fable-5`), new context, spawned from the orchestrating `llp-super-refine` session; session-inherited reasoning effort; instructed to verify inline and not delegate.
- **Date:** 2026-07-21
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r16, commit `41df392` (with co-revised LLP 0138)
- **Redaction:** none — repository read directly; nothing sent off-machine
- **Method:** same brief plus explicit instruction to verify inline and to check the four r16 consistency fixes directly; independence rule forbidding `llp/reviews/0137-*`; not shown any prior round's findings. The brief included the LLP 0005 readiness calibration (READY = no unresolved *material* defect; acceptance-time deliverables and reasonably-rejected structural preferences are not material blockers; do not manufacture concerns to avoid READY nor pass a real defect).
- **Verdict:** **READY**

### Verbatim review

I have completed my independent verification. All load-bearing external citations check out against the actual source text, and the four targeted consistency requirements hold across both documents. Here is my review.

---

# Independent Review — LLP 0137 (r16) + companion LLP 0138

## 1. Overall assessment

LLP 0137 is a bootstrap-substrate Decision that legalizes, under tight and dated conditions, the Android-common/GKI + stock-KMI-module + optional vendor-island dependencies the Nothing Phone (4a) Pro lane already relies on, while keeping mainline Linux and Expose-owned interfaces as the destination. It is paired with LLP 0138, an orchestration Plan that timeboxes the whole program to 2026-08-19.

This is r16, after fifteen prior revisions and thirteen rounds of dual-model review. I verified the factual spine independently rather than trusting the revision history, and it holds up unusually well: every load-bearing external claim I checked is accurate, and the four specific consistency requirements this round targeted (reproduction-tail nonterminal state, two pin modes, fail-closed load transaction, Gate B1/C enforcing stage 2) are correctly and consistently implemented in both documents. The decision itself is sound: the substrate is already in use, so making the dependency explicit and replaceable is strictly better than the current "mainline-only" fiction, and the dated pivot converts an open-ended hardware chase into a bounded bet with a written default. I find no unresolved material correctness, safety, or coherence defect.

The document's main liability — length and the mixing of Decision/Spec/Plan material across 1806 lines — is real but self-acknowledged, and it is discharged with a dated, owner-assigned extraction close-out and a stay-Active-until-carrier failure disposition. That is a reasonably-rejected structural preference, not a blocker.

## 2. Strengths (with citations)

- **Factual spine is accurate.** I verified against source: stock GKI has `CONFIG_PID_NS`/`CONFIG_CGROUP_PIDS`/`CONFIG_CFS_BANDWIDTH` unset (Gate A item 8); `num_bl_frames` is characterized correctly as a command-backlight interpolation frame count, matching LLP 0120's "N-SILVER static SDE counter/readout closure" ("used as a command-backlight interpolation frame count, not incremented as a retired-frame counter"); the fd-close state-release runs are correctly lane-qualified (Clear 104 parent-observed-drop-after-child-exit, 105 held-open control, 121/122 release-after-fd-close — all confirmed verbatim in LLP 0120's run log); LLP 0114's `bootimg-stockcert-001` (protected `MODULE_SIG_PROTECT=y` boot to `sys.boot_completed=1`) and `bootimg-modsigdiag-001` (instrumentation vehicle) both exist as described; LLP 0122's `console=ttynull` / `qcom_geni_serial.con_enabled=0` bootargs and the ramoops-returned-zero-files / EDL-`9008` history are accurately used to justify the two-independent-sink proof; the 170-module closure including `goodix_fp.ko` is real (display-path doc lines 116/173/198), correctly used to show the current set is not "audited." LLP 0059 ("would warrant its own architectural RFC," GKI "likely wrong"/per-SoC-family, Community = boot+connectivity+call+basic-camera, the compat scaffold "everything set to compat except GPU/display/touch"), LLP 0089 ("Reference: native-only for critical subsystems"), LLP 0104 (Bars A/B/C), LLP 0117 (Fairphone 5 leading second-device, OnePlus 6T bench-only), LLP 0118 (four provenance buckets), and LLP 0133 (three reopening triggers) all match.

- **The four r16-targeted consistency requirements all hold.** (a) The reproduction tail records the nonterminal `d6_candidate_pending_reproduction` (explicitly *not* `llp0120_outcome = D6 achieved`) in 0137 prose (§Stock-KMI, "The only residual provisional case…"), 0137's outcome decision table (row 3), AND 0138's precondition prose (lines 91–100) and terminal-outcome table (line 309) — the exact stale paragraph the round-13 reviewers caught is now fixed in every location. (b) 0138's acceptance checklist item 9 defines the two mechanically distinct pin modes: dual-acceptance (pinned 0137 commit must equal the accepted revision) vs 0138-only (approves and pins a reviewed 0137 section as incorporated text since no 0137 revision is accepted in that cell), both further bound by a canonical heading+body digest. (c) The Tier 3 load transaction is fail-closed throughout construction: autoload disabled + read-back before the first insertion (empty `kernel.modprobe`, only the pinned explicit-fd loader retained), `EEXIST` rejected unless the loaded instance's identity is separately established, `modules_disabled=1` set + read-back after the verified union, mid-sequence-failure stop-record-safe-halt with the honest acknowledgment that already-loaded kernel code keeps running until reset, and the negative suite adds the preloaded-wrong-artifact/`EEXIST` and `request_module()`-during-init cases. The kernel reasoning is correct (emptying the usermode helper defeats `request_module()` before `modules_disabled=1` seals it). (d) Gate B1 item 12 and Gate C unambiguously require the broker's enforcing stage 2 before vendor code affects the device, with stage 1 confined to stock-side compilation and Gate B0 reconnaissance.

- **Honest about its own odds.** The "Aggregate budget honesty" section states the island critical path is ~19 person-days against a ≤9-calendar-day pre-conversion window under a two-sessions/week cap, and declares the spike "close to structurally foreclosed as written," with native as the expected plan of record. A document that pre-registers its own likely failure is far more trustworthy than one that reads as balanced when it is not.

- **Safety layering is genuinely fail-closed.** The no-bypass single-topology broker (holds every real DRM/lease fd for its lifetime; island never receives a real fd by open, inheritance, or `SCM_RIGHTS`; "handoff" = in-broker permission change), the deep-copy-before-validate TOCTOU closure, the global phone-side import of LLP 0126/0134 safety rules across every activation cell, and the TCB table that refuses to pretend kernel-context Tier 3 code is sandboxable are all strong.

## 3. Concerns

**Concern 1 — Document scope/length (minor, non-blocking).** 1806 lines mixing Decision, Spec, and Plan material for a self-described "one device, one spike" exceeds LLP 0001's ~800-line heuristic. *Evidence:* the Scope section itself concedes this. *Why non-blocking:* the document commits to extracting the persistent core into a standing RFC as a required dated close-out action (owner Charlie Cheever, due by the 2026-08-26 Decision at latest) with an explicit failure disposition (remains `Active`, may not be `Tombstoned` until an Accepted carrier absorbs every persistent obligation), and argues coherently that single-operator cognitive load favors one artifact under deadline. *Resolution criteria (if ever escalated):* none required for acceptance; the close-out action is the resolution.

**Concern 2 — Decision-quality tension in authorizing a foreclosed apparatus (minor, non-blocking).** The document authorizes writing and reviewing the full island apparatus (~19 person-days) while simultaneously predicting Gate A conversion is the expected path. *Evidence:* "Aggregate budget honesty" + "Contingent island authorization." *Why non-blocking:* this is explicitly resolved by adopting a contingent form of Option C-minus (apparatus written now, execution gated behind a non-adverse native-candidate result) plus a stated value-of-information rationale (a favorable cheap-disproof result would otherwise arrive with no authorized path to act before 2026-08-19, and the broker/oracle tooling has native-migration value regardless). Reasonable people could prefer pure C-minus; the doc engages that and rejects it narrowly and defensibly. *Resolution criteria:* none — this is a judgment call the accepting authority is entitled to make with the tradeoff on the record.

**Concern 3 — Minor characterization imprecision (minor, non-blocking).** 0137 says LLP 0133's candidate-list-exhaustion trigger "was written for the USB workstreams." LLP 0133 actually names LLP 0128 (static decompile), 0129 (Cynthion bus-side), and 0132 (trace oracle), keyed on "a working keyboard replay." The trace-oracle workstream is not strictly USB, though the keyboard-replay signal is input/USB-shaped. *Why non-blocking:* the surrounding claim (that trigger has not strictly fired) is correct regardless; the imprecision does not carry any load.

I found no material or blocking concern.

## 4. Suggestions (non-blocking)

- Consider pre-committing the "expected in-window plan of record is native" statement into LLP 0138's `docs/current-state.md` next-gate entry, so the operator's day-to-day view reflects the honest foreclosure expectation rather than the island machinery's prominence in 0137.
- The pre-drafted ready-to-apply acceptance diff and the pre-registered empty outcome record (both called for in "Dated closure and pivot gate") are the single highest-leverage acceptance-time deliverables given the deadline compression; recommend producing them before the 2026-07-27 acceptance rather than at it.
- Minor: fix the LLP 0133 "USB workstreams" gloss to "the learning workstreams" to match 0133's own framing.

## 5. Open questions

1. Is writing/reviewing a ~19-person-day apparatus the best use of the single operator's scarce review capacity inside the window, versus deferring the island apparatus entirely to a successor Decision (pure C-minus)? The document answers this, but it remains the central judgment the accepting authority is signing.
2. Candidate capsule (0137 Open Q1) and blocker location (Q2) are genuinely unresolved and are hard Gate A dependencies; if the missing frame-done/retire latch is TrustZone/hypervisor-held, the island slot cancels outright and outcome 1 is itself at risk. This is correctly flagged as a hard cancel-gate, but it means the whole spike's viability is not yet knowable.
3. Second-operator lawful artifact path (Q7): the document correctly makes this a hard Gate C dependency and notes that without it outcome 2 is unreachable regardless of engineering success — an acceptance-time answer would let the window be planned as outcome-1-or-3 from the start, as the document itself recommends.

## 6. Readiness verdict

VERDICT: READY

I independently verified every load-bearing external citation against the actual text of LLP 0059/0089/0104/0114/0117/0118/0120/0122/0133/0136 and the display-path decision doc, and all are accurate. The four consistency requirements this round targeted — the nonterminal `d6_candidate_pending_reproduction` reproduction tail in both documents' prose and tables, the two mechanically distinct pin modes in 0138's acceptance checklist, the fail-closed-throughout-construction Tier 3 load transaction, and the Gate B1/C enforcing-stage-2 requirement — are correctly and consistently implemented, with no stale "D6 achieved" or "hardening outstanding" wording surviving in current (non-history) text. The kernel-level fail-closed reasoning is sound, the safety imports bind in every activation cell, and the decision is well-grounded and honest about its own low odds. The remaining items (document length, the foreclosed-apparatus tradeoff, one characterization gloss) are non-blocking and either explicitly resolved by the document or are legitimate judgment calls left to the accepting authority. No unresolved material defect remains.

### Orchestrator verification notes (round 14)

- **Fable-family READY on r16**, verifying all four r16 consistency fixes directly and re-checking the factual spine; no material or blocking concern, three explicitly non-blocking minors. Consistent with LLP 0005's "ready" bar.
- The one actionable minor (LLP 0133 "USB workstreams" → "the learning workstforms" gloss) is cosmetic and non-load-bearing; recorded as residue.
- Convergence to `Review` requires the round-14 Codex verdict on the same r16 revision to also be READY.

## Round 15 — 2026-07-21

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose agent, model `claude-fable-5`), new context, spawned from the orchestrating `llp-super-refine` session; session-inherited reasoning effort; instructed to verify inline and not delegate.
- **Date:** 2026-07-21
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r17, commit `8be64f0` (with co-revised LLP 0138)
- **Redaction:** none — repository read directly; nothing sent off-machine
- **Method:** same brief plus explicit instruction to verify inline and to check the four r17 consistency fixes directly; independence rule forbidding `llp/reviews/0137-*`; not shown any prior round's findings; included the LLP 0005 readiness calibration.
- **Verdict:** **READY**

### Verbatim review

I have now read both documents in full and verified the load-bearing claims against the source LLPs. Here is my review.

---

# Independent Review — LLP 0137 (Kernel and Vendor HAL Bootstrap Substrate), r17, with LLP 0138

## 1. Overall assessment

This is a mature, unusually self-critical safety-critical Decision paired with its execution Plan. I read the entire current LLP 0137 (1846 lines) and the relevant parts of LLP 0138, and independently verified the factual spine against LLP 0059, 0089, 0104, 0114, 0117, 0118, 0122, 0120, and the Nothing display-path decision doc. The four r17 fixes named in my charge are all genuinely present and correct in both documents. The factual citations I was able to line-check all held up precisely. The remaining issues are one small cross-section coherence seam in LLP 0138 and acknowledged, reasonably-defended structural choices — none of them material. This is READY.

The core decision (Option C: bounded, replaceable bootstrap substrate behind Expose-owned interfaces, mainline as destination not prerequisite, dated pivot) is sound and honestly argued. The document's central virtue is that it argues *against its own optimism*: it states plainly that the island spike is "close to structurally foreclosed as written" (line 1187) and that outcome 3 is the anticipated default (line 1264), then designs the gates so that expectation is on the record for the accepting authority.

## 2. Strengths (with citations)

- **The four required consistency points all check out in prose AND tables of both documents.**
  - (a) Reproduction tail split native→outcome 1 / island→outcome 2, preserving `substrate_disposition`: 0137 prose (605–607) and outcome table (1212–1213); 0138 prose (98–102) and table (315–316). Both explicitly say "never silently relabeled native."
  - (b) Nonterminal tail as explicit named exception to "one terminal outcome by 2026-08-19," provisional on 08-19 / terminal by 08-26: 0137 (1219–1225); 0138 (183–187). Both frame it as *the* single explicit exception, both cite 2026-08-26, both keep host execution schedule-driving on 08-19 regardless.
  - (c) Gate B0 benign op cannot reach the physical device with stage-1-unenforced values: 0137 (702–712) — synthetic/non-physical endpoint, or enforced value/range/ordering/dwell/brightness/refresh/timeout/retry limits; "No stage-1-only operation ever drives the real panel."
  - (d) 0138-only pin requires pinned-section digest = complete current contract's digest (the one carrying the construction-time fail-closed load transaction), so an earlier weaker revision fails acceptance: 0138 checklist item 9 (738–745).
- **The Tier 3 stock-KMI fail-closed contract is genuinely careful.** Global autoload seal (`kernel.modules_disabled=1` read-back, not a process-local `CAP_SYS_MODULE` drop), fail-closed *throughout construction* (autoload disabled before the first insertion, unidentified-`EEXIST` rejection, mid-sequence safe-halt that acknowledges already-loaded kernel code keeps running until reset, `request_module()`-during-init negative test), two independent durable evidence sinks with safe-halt on total failure, preserved `MODULE_SIG_PROTECT` with correct `sig_ok`-classification semantics (not `MODULE_SIG_FORCE`), and runtime (not just build-time) firmware integrity. This correctly confronts the given facts that stage0 is currently fail-open and the source build defaults `DISABLE_MODULE_SIG_PROTECT=1`.
- **The qualification carve-out cleanly resolves the r14 circularity.** "Implemented candidate" vs "validated deliverable," with bounded, attended, temporary-boot, non-credit hardening-qualification runs permitted precisely because host/static preflight cannot prove exact-device autoload/closure/post-recovery behavior, and no creditable substrate outcome (1 or 2) before validation. This eliminates the "D6 with hardening outstanding" near-miss state (588–593) — a real prior defect.
- **Independent dual-carrier design.** LLP 0138 adopts the full Tier 3 contract on its own authority (52–105), so no activation cell — including 0137-not/0138-accepted — permits unhardened kernel-context vendor-module D6 credit. Both tombstone guards prevent orphaning the persistent obligation while any Nothing Tier 2–4 substrate is in use.
- **Factual spine verified.** LLP 0059 "would warrant its own architectural RFC" (0059 L15) and "GKI-style unified kernel… likely wrong / per-SoC-family" (L279/285); Reference as highest tier; Basic = boot+display+touch+WiFi, Community = +connectivity/call/basic-camera (L319/320). LLP 0089 "Reference: native-only for critical subsystems," display ownership stays native (L54/186). LLP 0104 Bars A/B/C (L16–18). LLP 0114 `bootimg-stockcert-001` (protected stock-cert path booting stock Android, `sig_ok=1` signed / `sig_ok=0` unsigned vendor) and `bootimg-modsigdiag-001` both exist and match (0114 L518/528–532). LLP 0122 `console=ttynull`, `con_enabled=0`, ramoops-zero-files / EDL malformed-path (L172/402/432). LLP 0118 four provenance buckets (L186). LLP 0117 Fairphone 5 / OnePlus 6T bench / Sony camera penalty (L16–18). LLP 0120 fd-close runs verified: run 104 parent saw the state drop after child exit (0120 L624), run 105 is the held-open same-fd control where state persisted (L624). `num_bl_frames` correctly characterized as a command-backlight interpolation counter, not a scanout invariant.
- **Governance-concentration honesty (1343–1349)** plus a required named second reader for the 2026-08-19 outcome record — the exact point where motivated reasoning would do the most damage.

## 3. Concerns

**C1 — 0138 success/failure criteria omit the reproduction-tail exception. Severity: minor.**
LLP 0138's authoritative "Outcomes required by 2026-08-19" section explicitly grants the reproduction-tail exception (183–187: nonterminal on 08-19, terminal by 08-26). But the later "Success criteria" restatement says success requires "a recorded terminal outcome" (622) and "It fails if the deadline arrives without recording a terminal outcome" (648) — without restating the tail carve-out. A strict reader applying line 648 literally to a spec-compliant 2026-08-19 `d6_candidate_pending_reproduction` state would wrongly declare failure.
- *Evidence:* 0138 L622, L648 vs. L183–187 and the terminal-outcome table row (315–316).
- *Why not material:* the Outcomes section is the governing enumeration and the outcome tables are unambiguous; the success-criteria block is explicitly a "Concretely:" concretization of it, so the operative rule never actually mislabels a tail as a failure.
- *Resolution criteria (non-blocking):* add "except the named reproduction-tail state, which resolves to a terminal outcome by 2026-08-26" to 0138 lines 622 and 648.

**C2 — Apparatus/length disproportion for an expected-to-foreclose spike. Severity: minor (decision-quality, already addressed).**
~19 person-days of island critical-path work plus a source-kernel config delta + full requalification, inside a window with as few as nine calendar days to the Gate A conversion date, for a spike the document itself expects to convert to native/outcome-3; and a 1846-line document mixing Decision/Spec/Plan against LLP 0001's ~800-line heuristic.
- *Evidence:* 1177–1195 (aggregate budget honesty), 62–80 (whole-document rationale).
- *Why not material:* the document explicitly adopts the *contingent* form of Option C-minus (no vendor execution opens until the cheap native disproof clears it), argues the value-of-information for pre-writing the apparatus, and makes standing-RFC extraction of the persistent core a dated, owned close-out obligation with a stay-`Active`-until-carrier failure disposition. This is a reasonably-rejected structural preference, not a defect.
- *Resolution criteria:* none required for READY; the dated close-out action already governs it.

**C3 — Fine-grained citation anchors not independently line-verifiable. Severity: minor.**
A few precise anchors (display-path doc "lines 116/173/198" and "~line 1206"; 0120 "runs 121 and 122 confirmed release after fd close") I could not line-confirm, though the underlying substance is confirmed elsewhere (goodix_fp.ko is in the 170-module closure per 0120 L402; the msm_drm `dsi_display0=…rm69260…` selector-loss-selected-wrong-panel is confirmed at 0120 L496 and display-path L11; run 122 appears as an fd-lifetime liveness anchor at 0120 L638).
- *Resolution criteria (non-blocking):* the acceptance bundle already requires pinning external evidence into a committed provenance record (1073–1081); folding these exact anchors into that pin at acceptance closes any drift.

I found no blocking or material correctness, coherence, feasibility, or safety concern. In particular, the specific bug r17 targeted — a Gate-C island reproduction-tail result relabeling as native outcome 1 — is fully closed in both documents, and Gate B0 can no longer drive the physical panel with unenforced values.

## 4. Suggestions (non-blocking)

- Apply the C1 one-line carve-out to 0138's success and failure criteria so all three of 0138's own statements about the deadline agree.
- Consider a single cross-reference from 0137's Gate B0 benign-op paragraph (702–712) to the Enforcement section's "profile alone = Gate B0 non-credit reconnaissance" line (825), making explicit that any *physical* B0 op necessarily pulls in the broker's enforcing stage while profile-alone recon stays synthetic-only.
- Fold the C3 anchors into the required committed provenance record at acceptance.

## 5. Open questions

The document's own Open Questions (1428–1465) are the right ones and are candidly unresolved: the candidate capsule identity, whether the missing frame-done latch is userspace-reachable or TrustZone/hypervisor-held, handoff survival under the single broker-held-fd topology, the buffer contract, stockcert coverage of the full display closure plus Expose helper modules, the outcome-3 pivot target, and whether a second operator can lawfully obtain the artifacts (which, if not, makes outcome 2 unreachable regardless of engineering success). None of these needs to be answered *before acceptance* — the gates are structured so they must be answered before they can be relied on, and the two native candidates are prioritized precisely because they cheaply bear on questions 1–3. My only addition: question 7 (second-operator lawful path) is load-bearing enough that a preliminary answer before committing island person-days would de-risk the whole outcome-2 branch.

## 6. Readiness verdict

VERDICT: READY

All four charged consistency points are correctly implemented in both documents' prose and tables; every load-bearing factual claim I could check against LLP 0059/0089/0104/0114/0117/0118/0122/0120 and the display-path doc verified precisely; and the r17 fixes (native/island tail split preserving `substrate_disposition`, the nonterminal-tail named exception, Gate B0 physical-effect closure, and the 0138-only digest-equality pin) are real and complete. The Tier 3 fail-closed contract closes the safety gap created by the given fail-open stage0 and `DISABLE_MODULE_SIG_PROTECT=1` defaults, and the qualification carve-out resolves the earlier validation circularity without ever authorizing a creditable run on an unhardened substrate. The only residual items are one minor cross-section wording seam in LLP 0138 (its authoritative Outcomes section and outcome tables already govern unambiguously), an explicitly argued and dated-close-out-governed disproportion concern, and a few citation anchors whose substance is confirmed elsewhere — all clearly non-blocking under LLP 0005. A safety-critical document of this size need not be free of every future refinement to be READY, and no unresolved material defect remains.

### Orchestrator verification notes (round 15)

- **Fable-family READY on r17** — fifth Fable READY (r11/r13/r14/r16/r17), verifying all four r17 fixes directly in prose and tables and re-checking the factual spine; no blocking or material concern.
- C1 is a real but minor wording seam (0138 Success-criteria block does not restate the reproduction-tail exception that its own governing Outcomes section grants); recorded as non-blocking residue to fold in with any final polish.
- Convergence to `Review` requires the round-15 Codex verdict on the same r17 to also be READY.

## Round 16 — 2026-07-21

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose agent, model `claude-fable-5`), new context, spawned from the orchestrating `llp-super-refine` session; session-inherited reasoning effort; instructed to verify inline and not delegate.
- **Date:** 2026-07-21
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r18, commit `1f679be` (with co-revised LLP 0138)
- **Redaction:** none — repository read directly; nothing sent off-machine
- **Method:** same brief plus explicit instruction to verify inline and to check the three r18 consistency fixes directly; independence rule forbidding `llp/reviews/0137-*`; not shown any prior round's findings; included the LLP 0005 readiness calibration.
- **Verdict:** **READY** (one cosmetic non-blocking minor)

### Verbatim review

I have now read both documents in full and verified the load-bearing claims against the source LLPs. My verification results:

- **LLP 0114** (lines 528–548): `bootimg-stockcert-001` preserved `CONFIG_MODULE_SIG_PROTECT=y`, 89 stock `system_dlkm` modules `sig_ok=1`, vendor modules still `sig_ok=0` but load; `bootimg-modsigdiag-001` is the instrumentation vehicle. Matches 0137's candidate (b) and Tier 3 contract exactly.
- **LLP 0122** (lines 172–173, 402, 432): `console=ttynull`, `qcom_geni_serial.con_enabled=0`; ramoops retrieval returned zero files; one malformed path reached EDL-only. Matches 0137's adverse-sink argument.
- **Display-path doc**: `dsi_display0=…rm69260…` selector loss selected the wrong panel (Silver 024); `goodix_fp.ko` present in the module set; `num_bl_frames` stays 0. Matches.
- **LLP 0089** (line 186): "Reference: native-only for critical subsystems" — verbatim match to 0137's preserved rule.
- **LLP 0059** (lines 279–285, 317–320, 186): GKI "likely wrong," per-SoC recommended; tier definitions; native-first with compat-behind-RFC. Matches.
- **LLP 0120** (line 50): non-operator reproduction is Required item 9; fd-close release runs match.
- **LLP 0136** (lines 271–273 disjunctive work gate; line 700 conjunctive fallback-decision gate): both gates exist as 0137 describes.
- **LLP 0016** (line 30, Active): "primary bring-up and shipping target" — verbatim.
- **LLP 0118** (line 186): "Use four buckets" provenance classes — matches.
- **LLP 0001** (line 138 ~800-line split; lines 104–113 skip-review): matches.
- **LLP 0117, 0133**: Fairphone/OnePlus/Sony framing and the three reopening triggers match verbatim.

The factual spine is accurate. Below is my review.

---

1. **Overall assessment**

LLP 0137 (with its companion Plan 0138) is a strong, unusually rigorous piece of decision-making. It takes a genuinely hard and emotionally loaded situation — months of native display work on the Nothing 4a Pro that has not produced stable scanout — and converts an undated, trigger-based drift ("one more probe") into a dated, opportunity-cost decision with a mechanical outcome surface. The central moves are sound: (1) separate product architecture from a replaceable bootstrap substrate; (2) legalize what the repo is *actually* doing (GKI + stock-KMI modules) instead of pretending mainline-only; (3) put a fail-closed safety contract around kernel-context vendor code that today boots fail-open; and (4) time-box a single, contingent vendor-island spike behind two cheap native disproofs. The self-aware "this spike is close to structurally foreclosed as written; outcome 3 is the anticipated default" framing is exactly the right honesty for a single-operator project under deadline.

The three r18-targeted consistency items all check out. The reproduction tail is native-only in both documents' prose and (with one cosmetic exception noted below) their tables; the stockcert oracle's full safety conditions are inlined into 0138's 0138-only cell; Gate B0 is correctly defined as the first vendor-island-*userspace* execution with the stockcert run reclassified as kernel-context vendor execution under a bounded pre-B0 `runtime_mutation` exception; and EEXIST-fatal-on-creditable-boots plus the write-sealed-memfd load are present. I found no residual "no vendor execution under Expose at all" contradiction — the surviving instance (0137 line 621) is correctly scoped to vendor-island userspace.

The dominant real cost is size and legibility: 1877 lines mixing Decision/Spec/Plan material. The document confronts this head-on and makes a defensible (if debatable) call to stay whole for single-operator cognitive load, with a dated, non-tombstonable extraction obligation. That is a reasonably-rejected structural preference, not a material defect.

2. **Strengths** (with citations)

- **The Tier 3 fail-closed load transaction is genuinely well-engineered.** The construction-time (not just post-load) autoload seal, the pre-first-insertion `kernel.modprobe` disable+read-back retaining only the pinned explicit-fd loader, EEXIST-fatal reasoning ("neither `/sys/module/<name>` nor name-set equality can prove the loaded instance's bytes/arguments"), the `request_module()`-during-init negative test, and the explicit acknowledgment that already-loaded kernel code keeps running until reset (0137 §Stock-KMI, lines ~370–396) show real systems understanding of the threat model, correctly grounded against the established fail-open loader and `DISABLE_MODULE_SIG_PROTECT=1` defaults.
- **The circular-conformance problem is cleanly solved** by staging admission A → B0 → B1 → C, with the executed brokerability proof living in B0 (vendor execution) rather than A (static). Gate A remains static except the honestly-carved item-8 requalification, which is correctly routed through the Tier 3 contract and its rights determination (lines 619–630, 646–648).
- **The no-bypass DRM broker topology** (broker holds every real primary/lease fd for its lifetime, island never receives a real fd by open/inherit/`SCM_RIGHTS`, "handoff" = in-broker permission change, broker death fails closed) plus deep-copy-before-validate for TOCTOU (lines 820–842) is a correct answer to a subtle problem, and the doc correctly notes that seccomp/device-node filtering cannot validate nested `DRM_IOCTL_MODE_ATOMIC` object graphs.
- **The contingent island authorization (Option C-minus adaptation)** is the right proportionality call: the apparatus is reviewed now but its execution stays dormant unless the two cheap native disproofs clear it, and an adverse secure-world/firmware localization *cancels* the island outright rather than converting it (lines 632–641, 1126–1133). This is honest expected-value reasoning.
- **Factual discipline.** Every load-bearing external claim I checked is pinned to a real run ID or config line, and the acceptance bundle requires committing the stock config lines/digest, display-decision blob, and waiver run IDs into the repo (lines 1082–1090) so the factual spine does not rest on un-pinned local artifacts. The `num_bl_frames`-is-not-a-scanout-counter caveat (lines 972–977) is a good instance of not reusing a discredited invariant.
- **Cross-document carrier robustness.** The Tier 3 contract binds in all four activation cells, with 0138 independently adopting the pinned contract so the 0137-not-accepted / 0138-accepted cell cannot permit unhardened kernel-context D6 credit, and tombstone guards on both sides prevent orphaning the persistent obligations (0137 lines 529–541, 1031–1038; 0138 lines 52–70, 719–723).

3. **Concerns**

- **[minor] Malformed table row in 0138's terminal-outcome table.** 0138's disposition table (lines 320–328) is declared two-column ("| Substrate disposition | Compatible LLP 0120 outcome |"), but the compliant-island row (line 325) carries five pipe-delimited cells: `| Compliant-island D6 … not complete by 2026-08-19 | not D6 (no tail …) | — | — | **Outcome 3** |`. This is a copy-paste artifact from 0137's five-column outcome decision table. *Evidence:* line 325 vs. the two-cell rows 322/326/327/328. *Impact:* rendering-only — the meaning (island D6 without reproduction by 2026-08-19 = outcome 3, no tail) is correct, is stated correctly in the prose above (0138 lines 106–112), and 0138 explicitly defers the authoritative field-recording to 0137's outcome decision table (0138 lines 330–332). *Resolution criteria:* delete the trailing `| — | — | **Outcome 3**` so the row reads as two columns. Non-blocking because it is cosmetic and the governing surface is elsewhere.

I found no blocking or material correctness, coherence, feasibility, or safety concern. In particular, I specifically checked and cleared: the native-vs-island tail split (consistent in both prose bodies and in 0137's authoritative outcome table rows 1221–1226); the `hardening_status = n/a-or-met` generalization for the native pending-reproduction row (0137 line 1221, 0138 line 324 agree); the stockcert reclassification (no unscoped "no vendor execution" contradiction survives); and EEXIST/memfd (present and correctly reasoned).

4. **Suggestions** (non-blocking)

- Beyond the single broken row, 0138's disposition table mixes information density across rows. Consider normalizing it to the same three-field shape 0137 uses, or explicitly labeling it "summary — see 0137 outcome decision table for the authoritative fields."
- The 0118 citation calls them "four provenance classes"; 0118 phrases the four as *buckets* (line 186) distinct from the five *walls* (line 13). A parenthetical "(0118's four redistribution buckets, not its five walls)" would preempt confusion.
- Consider stating the single most likely *actual* in-window sequence (Tier 3 hardening → stockcert oracle preflight → bus-side observation → possible native replay) even more prominently at the top of the Decision, since that is the realistic plan of record and the island is contingent.

5. **Open questions**

The document's own eight open questions are the right ones and are correctly gated (capsule blocks Gate A; second-operator path is a hard Gate C dependency for outcome 2). The two I would most want answered *before* spending window days are (5) stockcert `MODULE_SIG_PROTECT=y` coverage of the full D6 closure plus Expose helper modules — testable before the window opens and should be run first — and (7) whether a second operator can lawfully obtain the artifacts at all, since a negative there makes outcome 2 unreachable regardless of engineering success.

6. **Readiness verdict**

VERDICT: READY

I verified the factual spine against every cited source and it holds; the three r18-targeted consistency items (native-only reproduction tail in prose and tables, stockcert conditions inlined into 0138's 0138-only cell with Gate B0 correctly defined as first vendor-island-userspace execution, EEXIST-fatal + write-sealed-memfd) are all correctly and consistently resolved across both documents. The only defect I found is a single cosmetic table-row column mismatch in 0138 (line 325) whose meaning is correct, is stated correctly in the surrounding prose, and is not the authoritative recording surface — a non-blocking minor. The document's size and mixed type are acknowledged and rest on a reasonably-rejected structural preference with a dated, enforced extraction obligation, which under LLP 0005/0001 is not a material blocker. No unresolved material correctness, coherence, feasibility, safety, or decision-quality concern remains.

### Orchestrator verification notes (round 16)

- **Fable-family READY on r18**, verifying all three r18 fixes directly and re-checking the factual spine. The single finding is a cosmetic 2-vs-5-column table-row mismatch in 0138 (introduced by r18's row replacement using 0137's 5-column format), explicitly non-blocking; it will be corrected as trivial editorial cleanup.
- Convergence to `Review` requires the round-16 Codex verdict on the same r18 to also be READY.

## Round 17 — 2026-07-21

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose agent, model `claude-fable-5`), new context, spawned from the orchestrating `llp-super-refine` session; session-inherited reasoning effort; instructed to verify inline and not delegate.
- **Date:** 2026-07-21
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r19, commit `fd08530` (with co-revised LLP 0138)
- **Redaction:** none — repository read directly; nothing sent off-machine
- **Method:** same brief plus explicit instruction to verify inline and to check the five r19 consistency items directly; independence rule forbidding `llp/reviews/0137-*`; not shown any prior round's findings; included the LLP 0005 readiness calibration.
- **Verdict:** **READY**

### Verbatim review

I have completed my independent verification. All load-bearing citations check out, and the five task-specified checks (a)–(e) all pass. Here is my complete review.

---

# Independent Review — LLP 0137 (r19) with companion LLP 0138

## 1. Overall assessment

LLP 0137 is a mature, safety-critical Decision that has been sharpened across eighteen review rounds, and r19 closes the two cross-cell coherence gaps its own history flagged. The document does something genuinely hard well: it separates a durable product-architecture stance ("mainline is the destination, not a per-image prerequisite") from a tightly time-boxed, self-expiring bootstrap exception for exactly one device and one display spike, and it surrounds the exception with fail-closed machinery calibrated to the *actual* weaknesses of the current substrate (fail-open Stage0 loader, `DISABLE_MODULE_SIG_PROTECT=1` default, stock GKI missing the isolation Kconfigs, an unsafe recipe runner). I verified the factual spine against the referenced LLPs and it holds. The companion LLP 0138 is consistent with it on every mirrored mechanism I checked. The central decision — a dated opportunity-cost timebox replacing an undated trigger set, with a native-first expected plan of record and a contingently-authorized island — is well-reasoned and unusually honest about its own odds. My verdict is READY; remaining items are non-blocking polish and decision-quality observations that the document already surfaces to the accepting authority.

## 2. Strengths (with citations)

- **The r19 all-cell Stage0 pin is correct and closes a real gap.** 0137 lines 581–592 independently adopt and acceptance-pin LLP 0138 Workstream B items 1–11 as a hard precondition for every `runtime_mutation`/persistent-write/raw-write/qualification/D6-candidate payload, naming the concrete runner defects (1024-byte line buffer, 32-arg cap, continue-after-failure). I confirmed 0138 WS-B has exactly 12 items, that items 1–11 are precisely the general parser/fail-fast/allowlist/manifest gate, and that item 12 (Tier 3) is correctly excluded from the "1–11" pin and handled separately. In the one cell where this matters (0137 accepted / 0138 not), 0137 is the operative instrument and the import binds; in the 0138-only cell those same items are 0138's own native content. Coverage is complete.
- **The Tier 3 fail-closed load transaction is technically sound and targets verified substrate facts.** The construction-time sequence — disable+read-back `kernel.modprobe` before the *first* insertion, write-sealed memfd load, every-`EEXIST`-fatal-on-creditable-boot, `modules_disabled=1` read-back, credit-boundary re-attestation, and the honest acknowledgment that already-loaded kernel code runs until reset (lines 384–398) — correctly addresses the fail-open loader and the `request_module()`-during-init race. The `EEXIST` reasoning (name and `/sys/module` cannot prove in-memory bytes) is correct.
- **The DRM broker no-bypass topology is good security engineering.** Lines 819–889 and the authority matrix (911–919) correctly identify that seccomp/device-node filtering cannot validate the nested object/property graph of an atomic commit through userspace pointers, that a lease fd is a real fd, and that deep-copying nested payloads into broker-owned memory under a canonical schema is required to close TOCTOU. The single-topology / broker-holds-every-fd rule is coherent with the fd-close state-release evidence.
- **Intellectual honesty about foreclosure and hypothesis status.** The aggregate-budget section (1206–1224) states plainly that the island spike is "close to structurally foreclosed as written" (~19 person-days into a ~9-day window), and the display-cause premise is repeatedly labeled a *hypothesis* the display record does not confirm (lines 900–907), with a hard cancel-the-island gate if the blocker localizes to secure-world/firmware (1148–1153). This is exactly the framing an accepting authority needs.
- **Citations verify.** I confirmed against source: LLP 0134 section names (Claim Rules 436, Atomic Locks 468, Run Capsule Requirements 534, Common Safety Rules 556, Destructive Write Policy 985, Stop Conditions 1077); LLP 0130 §Run Capsules (125) and `docs/run-capsule.template.yaml` exist; LLP 0059 "would warrant its own architectural RFC" (verbatim, line 15) and GKI "likely wrong"/per-SoC recommendation; LLP 0089 "Reference: native-only for critical subsystems" (line 186); LLP 0114 `bootimg-stockcert-001`/M5/MODULE_SIG_PROTECT; LLP 0122 `console=ttynull`/`con_enabled=0`, ramoops-returned-no-file, malformed-path-to-EDL; LLP 0136's conjunctive fallback gate (line 700); and LLP 0120's run-104 parent-observed-drop / 105 held-open / 121–122 fd-close-release records with `num_bl_frames=0` throughout. The careful note that the display-path doc describes 103/104 only as pre-null pruning while the drop observation lives in 0120's record (line 940) is accurate.

## 3. Concerns

**Concern 1 — Activation-matrix Row 2 / Row 5 wording seam for the "one document accepted in-window, the other accepted after 2026-08-19" ordering. Severity: minor.**
Evidence: Row 2 (line 1030) predicates on "0138 **Not accepted**," and Row 5 (1033) on "Either or both accepted **after 2026-08-19**." For the concrete case 0137-accepted-2026-07-25 / 0138-accepted-2026-09-01, the literal "0138 Not accepted" in Row 2 does not cleanly describe "0138 accepted, but after the window." The *effects* are nonetheless fully determinate and safe: 0137 governs native-only (Row 2 effect) during the window and records the 2026-08-19 outcome; the late 0138 has no operational effect and is tombstoned (Row 5 effect). Because both effects are consistent and jointly exhaustive, this is a drafting seam, not a correctness defect. Resolution criteria (optional): add "(or accepted only after 2026-08-19)" to Row 2's "Not accepted" cell, or a one-line note that Row 5 governs the *late document's* disposition while the in-window document's row governs the outcome. Not required for READY.

**Concern 2 — Decision-quality: writing/reviewing the full island apparatus that the document expects to be foreclosed. Severity: minor (already reasoned through).**
Evidence: Gate A conversion by 2026-08-05 is stated as the expected path (1216), the expected plan of record is native (1222–1224), and outcome 3 is the "anticipated default" (1293). Yet the document authorizes the full broker/capsule/fixture apparatus (~8 person-days beyond the 5-day spike cap). The document adopts a *contingent* form of Option C-minus and defends it with an explicit value-of-information argument (lines 236–247, 646–655): the reviewed machinery exists so a favorable native disproof has an authorized path to act on inside a short window, review time is largely already spent, and bench prerequisites need no new authority. This is a defensible answer to a legitimate proportionality question, and the accepting authority binds it knowingly. Resolution criteria: none required — this is a reasonably-rejected alternative, not a defect. It remains the sharpest open judgment call and belongs in the accepting authority's field of view.

I found **no blocking or material** correctness, coherence, feasibility, or safety concern. Specifically, the five task-flagged items all verify as closed: (a) the WS-B 1–11 all-cell Stage0 pin exists and is correctly scoped; (b) the activation matrix is temporally exhaustive and mutually exclusive under first-match, rows bounded to acceptance ≤ 2026-08-19, with an explicit after-2026-08-19 no-effect/tombstone row and cutoff instants in America/Los_Angeles; (c) the reproduction tail is native-only with the parentheticals reading "(1 or 3, native-only)" in both docs and no residual "1/2 or 3" wording (the only "(1 or 2)" strings correctly denote *creditable substrate outcomes*, a different concept); (d) 0138's terminal-outcome table has no malformed rows (all two-column); (e) 0137 and 0138 agree on the reproduction tail, the three outcome fields, the 2026-08-05 hard cutoff, the 2026-08-26 tail resolution, and the Tier 3 contract carried by pinned reference.

## 4. Suggestions (non-blocking)

- For symmetry with the Tier 3 discussion, the Stage0 items-1–11 import at line 592 ("This global import binds in every activation cell") could add a half-clause noting that in the 0138-only cell 0138's own WS-B carries it. Purely belt-and-suspenders; the coverage is already complete.
- The document (1916 lines) again exceeds LLP 0001's ~800-line split heuristic and mixes Decision/Spec/Plan material. The author has considered and reasonably rejected a physical split (Scope section, lines 66–84), commits to extracting the persistent core into a standing RFC as a dated, owner-assigned close-out action with a stay-`Active`-until-carrier failure disposition, and preserves atomic acceptance via the multi-document bundle. I agree with keeping it whole for single-operator legibility during the window; I flag it only so the close-out extraction is not forgotten. Non-blocking under LLP 0005.
- Consider a one-line pointer in 0137 from the outcome decision table (1237) to the fact that the 2026-08-26 tail resolution date is shared with the outcome-3 target-or-host Decision. Cosmetic.

## 5. Open questions

These are the document's own open questions that remain genuinely unresolved and gate execution:
1. **Candidate capsule (Q1):** no concrete vendor entry point is yet named; Gate A cannot pass until it is, and the composer-service-is-a-Binder-front-end finding suggests the viable capsule (if any) is a smaller extracted library path.
2. **Blocker localization (Q2):** whether the missing frame-done/retire latch is userspace-reachable at all or held in TrustZone/hypervisor/firmware. If the latter, the island is cancelled *and* outcome 1 is at risk.
3. **Stockcert coverage (Q5):** does `CONFIG_MODULE_SIG_PROTECT=y` admit the full D6 display closure plus Expose helper modules? Testable before the window opens; cheap; gates the Tier 3 credit path.
4. **Second-operator lawful artifact path (Q7):** if none exists, a compliant-island D6 (outcome 2) is unreachable regardless of engineering success.

## 6. Readiness verdict

VERDICT: READY

I verified the two task-critical r19 additions and the three coherence checks directly against the text, and confirmed the factual spine against LLP 0114/0122/0134/0130/0136/0120/0059/0089 and the display-path decision. The Stage0 WS-B 1–11 all-cell pin is present and correctly scoped; the activation matrix is temporally exhaustive, mutually exclusive under first-match, and carries the after-window tombstone row with defined cutoff instants; the reproduction tail is native-only with no residual "1/2 or 3" wording; 0138's terminal table is well-formed; and the two documents agree on all mirrored machinery (reproduction tail, three outcome fields, 2026-08-05 cutoff, 2026-08-26 resolution, Tier 3 contract by pinned reference). The safety-critical mechanisms are technically sound and target the real, established substrate weaknesses. The only remaining items are a minor activation-matrix wording seam whose effects are already determinate and safe, a reasonably-rejected document-split preference with a dated close-out obligation, and a proportionality judgment the document explicitly reasons through and surfaces to the accepting authority. None is a material defect. A 1916-line safety-critical Decision that has survived eighteen adversarial rounds does not need to be free of all future refinement to be READY, and this one has no unresolved material correctness, coherence, feasibility, safety, or decision-quality blocker.

### Orchestrator verification notes (round 17)

- **Fable-family READY on r19**, verifying both r19 additions (the all-cell Stage0 WS-B 1–11 pin and the temporally-exhaustive activation matrix) and the three coherence checks directly, plus the factual spine. No blocking or material concern; two explicitly non-blocking minors (an activation-matrix wording seam with determinate/safe effects, and the reasoned-through proportionality judgment).
- Convergence to `Review` requires the round-17 Codex verdict on the same r19 to also be READY.

## Round 18 — 2026-07-21

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose agent, model `claude-fable-5`), new context, spawned from the orchestrating `llp-super-refine` session; session-inherited reasoning effort; instructed to verify inline and not delegate.
- **Date:** 2026-07-21
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r20, commit `7e36ccd` (with co-revised LLP 0138)
- **Redaction:** none — repository read directly; nothing sent off-machine
- **Method:** same brief plus explicit instruction to verify inline and to check the four r20 consistency items directly; independence rule forbidding `llp/reviews/0137-*`; not shown any prior round's findings; included the LLP 0005 readiness calibration.
- **Verdict:** **READY**

### Verbatim review

I've completed full verification. I read the entire LLP 0137 (1968 lines) and LLP 0138, and checked every load-bearing factual claim against the actual text of the referenced LLPs (0059, 0089, 0104, 0114, 0117, 0118, 0120, 0122, 0016, 0136) and the display-path doc. All four required consistency checks (a)-(d) pass in both documents. Here is my review.

---

# Independent Review — LLP 0137 (Kernel and Vendor HAL Bootstrap Substrate), r20, with LLP 0138 co-review

## 1. Overall assessment

This is a strong, unusually rigorous Decision that does exactly the thing its title promises: it separates Expose's product architecture from a temporary, replaceable substrate needed to bring that product up on Android-designed hardware, and it puts a dated, self-enforcing stop condition on the Nothing phone effort. After 17 rounds of dual-model review the document is internally coherent, its factual spine checks out against the referenced LLPs claim-for-claim, and the two documents (0137 and 0138) are mutually consistent on every mirrored mechanism I examined. The core decision — legalize a bounded Tier 2/3 bootstrap exception behind Expose-owned interfaces, gate any vendor island behind staged admission, pin a fail-closed kernel-module contract, and default to a host pivot on 2026-08-19 — is sound and well-reasoned. The document is honest about its own odds (it states outcome 3 is the anticipated default and the island is "close to structurally foreclosed as written"), which is the right posture for a safety-critical bootstrap exception authored, owned, and accepted by the same person.

The dominant risk is not correctness but density: a ~1968-line Decision executed under an effective ~9-day window by a single operator. The document is aware of this and mitigates it (mechanical outcome table, pre-registered outcome record, required second reader, pre-drafted acceptance diff, whole-document legibility argument). I found no unresolved material defect.

## 2. Strengths (with citations)

- **The four flagged consistency properties all hold in both documents.**
  - (a) *Bus-side capture classification.* Only the stock-side capture is non-insertion pre-validation work; the Expose-side capture requires loading the stock-KMI closure and is therefore insertion, run during the hardening-qualification fixture or after validation. Stated identically in 0137 (§"Implemented candidate…", lines 573–578; candidate (a) scheduling note, lines 1172–1178) and 0138 (lines 80–83). This is factually correct: the display-path doc confirms the Expose path brings up `/dev/dri/card0` only by loading the 170-module closure (display-path doc lines 95, 197–198).
  - (b) *Pre-module evidence-sink non-circularity.* "Both sinks must be operational before the module transaction begins and must not depend on loading any module from the closure under test … (a bootstrap-module tranche … does not qualify — that option is removed)" (0137 lines 516–519), with a prior-boot-*proven* ramoops region plus a second independent pre-insertion channel. Mirrored in 0138 item 12 and adopted by reference. The requirement is well-grounded: LLP 0122 shows ramoops *registered* (line 689) but `pstore-pull.txt reports 0 files pulled` (line 699), and a malformed persistent path reached an EDL-only state (0122 lines 432, 436) — exactly the adverse substrate 0137 cites.
  - (c) *Activation-matrix monotonicity.* "Activation is keyed on each document's immutable first-acceptance timestamp, not its current status, and is monotonic … a *later* acceptance … after 2026-08-19 … cannot retroactively reclassify or erase that obligation" (0137 lines 1039–1048). The mixed-history cases resolve cleanly, and the after-2026-08-19 no-op/tombstone row (line 1056) makes the matrix temporally exhaustive.
  - (d) *Mirrored machinery agrees.* The Tier 3 fail-closed contract, reproduction-tail (native-only, nonterminal `d6_candidate_pending_reproduction`, 7-day tail to 2026-08-26), three-field outcome record, and dual-acceptance island gating are consistent across 0137 and 0138.

- **The factual spine is accurate.** Every non-given claim I verified held: LLP 0059 "would warrant its own architectural RFC" (0059 line 15) and "recommends against" unified GKI in favor of per-SoC-family kernels (0059 lines 279, 285); the Community suite = "Boot + connectivity + call + basic camera" (0059 line 319); LLP 0089 "native-only for critical subsystems" at Reference (0089 line 186) and codification-conditional-on-viability (0089 line 242); LLP 0114 `bootimg-stockcert-001` satisfied M5 with `CONFIG_MODULE_SIG_PROTECT=y`, 89 `system_dlkm` modules `sig_ok=1` while unsigned vendor modules stayed `sig_ok=0` but no longer blocked boot (0114 lines 528–533) — precisely matching 0137's nuance; LLP 0136's *conjunctive* fallback-decision gate (0136 line 700) distinguished correctly from its earlier *disjunctive* D3 work gate (0136 lines 271–272); LLP 0016 names Nothing "primary bring-up and shipping target" (0016 line 30); LLP 0104 Bars A/B/C (0104 lines 16–18); LLP 0117 Fairphone 5 / OnePlus 6T bench / Sony camera penalty (0117 lines 16–24); display-path doc `goodix_fp.ko` at lines 116/173/198 and the RM69260 selector-loss story all confirmed. `num_bl_frames` correctly characterized and warned against as a universal pass condition.

- **The staged gates dissolve a genuine circularity** (a vendor backend cannot pass conformance before it exists), and Gate A is now fully static except the item-8 requalification, correctly re-scoped as Tier 3 kernel-module execution under the module contract rather than vendor-island userspace. The contingent authorization (Option C-minus adopted in contingent form) is a genuinely good design: apparatus reviewed now but does not execute unless the two cheap native disproofs clear it, and an adverse secure-world/firmware localization *cancels* the island outright.

- **The no-bypass DRM broker topology** (broker holds every real fd for its lifetime, island holds none, "handoff" is an in-broker permission change, TOCTOU closed by canonical deep-copy) is the right shape for kernel-context-adjacent vendor code, and the TCB table honestly states Tier 3 modules are in the kernel TCB and *not* containable — resisting the temptation to overclaim sandbox protection.

## 3. Concerns

I found **no blocking and no material** concerns. The items below are minor.

- **[Minor] Basic → "below Bar A" crosswalk is directionally imprecise.** The admissibility table (line 332) maps `support_tier_0059 = Basic` to "below Bar A (boot + display + touch + WiFi)." But 0104's Bar A is "boot and render" (0104 line 16), while 0059's Basic requires display + touch + WiFi (0059 line 320) — i.e., Basic *exceeds* Bar A on some axes, so "below Bar A" reads backwards as a minimum-admissible-bar statement. *Resolution criteria:* reword to "Basic is the lowest support tier; it does not require the full daily-driver bars" or state the minimum admissible bar as "≥ Bar A" with the 0059 Basic contents as a parenthetical. Non-blocking; the adjacent Community row already establishes "Bar-A-only never suffices," so the intent is unambiguous.

- **[Minor] "This global import binds in every activation cell" is slightly overstated for the 0137-not-accepted cell.** 0137 line 604 says the WS-B 1–11 import "binds in every activation cell," but an unaccepted 0137 cannot bind anything in the 0138-only cell — as the document itself acknowledges elsewhere. Harmless in practice because WS-B items 1–11 are natively 0138's own Workstream B content and therefore govern the 0138-only cell directly. *Resolution criteria:* add a half-clause noting the 0138-only cell is carried by 0138's native Workstream B rather than by this import. Non-blocking.

- **[Minor / decision-quality, acknowledged and mitigated] Single-operator cognitive load against a ~1968-line artifact in a ~9-day effective window.** Explicitly on the record; mitigated by the mechanical outcome decision table, the pre-registered blank outcome record and pre-drafted acceptance diff, and a required second reader for the 2026-08-19 record; structurally bounded by the Gate A conversion default that makes native the plan of record. No further action required for readiness; the required-close-out extraction of the persistent core into a standing RFC is the correct long-term relief.

## 4. Suggestions (non-blocking)

- Consider stating, at the head of the activation matrix, the one-line invariant "only Row 1 (both accepted by 2026-07-27) ever authorizes vendor-island execution; every other operative cell is native-only." Derivable from the rows but would save the single operator a re-derivation under deadline.
- The composer-service "Binder front end above SDM/HWC without a named lower payload" finding (Open Question 1) is attributed to "the composer static review"; a pinned pointer to that review artifact would strengthen the Gate A candidate-capsule reasoning.
- Since Gate A item 8's whole premise is the missing `CONFIG_PID_NS`/`CONFIG_CGROUP_PIDS`/`CONFIG_CFS_BANDWIDTH`, consider having the acceptance validator assert those three are *unset* in the pinned config digest (not merely that the digest is recorded), so a later stock OTA that quietly enables them is caught mechanically.

## 5. Open questions

The document's own eight open questions are the right ones and are honestly unresolved. Two I would emphasize as gating:

1. **Blocker location (their #2).** If the missing frame-done/retire latch is held behind TrustZone/Cesta SCC state a normal-world vendor island also cannot arm, the island is cancelled *and outcome 1 itself is at risk*. This single fact determines whether the entire island apparatus was worth reviewing; the two native candidates should run first, as the document already sequences.
2. **Second-operator lawful artifact path (their #7).** Non-operator reproduction is a Required LLP 0120 item, and outcome 2 is unreachable without a lawful second-operator artifact path. If none exists, the window should be planned outcome-1-or-3 from the start — worth resolving *before* 2026-07-27, not discovering at Gate C.

## 6. Readiness verdict

VERDICT: READY

The document is factually accurate against every referenced LLP I verified, internally coherent, and consistent with LLP 0138 on all four flagged properties and all mirrored machinery. The central decision is sound, proportionate, and honestly hedged, with self-enforcing dated defaults and a fail-closed safety contract that binds in every activation cell (carried natively by 0138 where 0137 cannot bind). No unresolved material correctness, coherence, feasibility, safety, or decision-quality defect remains: the two concerns of substance are minor wording imprecisions with unambiguous intent, and the single-operator/density risk is explicitly acknowledged and mitigated rather than latent. The remaining items are acceptance-time deliverables (pin population, the standing-RFC extraction) and reasonably-rejected structural preferences (the document/split), which under LLP 0005 are not material blockers. This ~1968-line safety-critical Decision does not need to be free of all future refinement to be READY, and it clears that bar.

### Orchestrator verification notes (round 18)

- **Fable-family READY on r20**, verifying all four r20 fixes directly and re-checking the factual spine claim-for-claim. No blocking or material concern; two minor wording imprecisions (Basic/Bar-A directionality; the "every cell" overstatement for the WS-B import in the 0138-only cell) and the acknowledged density risk.
- Convergence to `Review` requires the round-18 Codex verdict on the same r20 to also be READY.

## Round 19 — 2026-07-21

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose agent, model `claude-fable-5`), new context, spawned from the orchestrating `llp-super-refine` session; session-inherited reasoning effort; instructed to verify inline and not delegate.
- **Date:** 2026-07-21
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r21, commit `87ea222` (with co-revised LLP 0138)
- **Redaction:** none — repository read directly; nothing sent off-machine
- **Method:** same brief plus explicit instruction to verify inline and to check the four r21 consistency items directly; independence rule forbidding `llp/reviews/0137-*`; not shown any prior round's findings; included the LLP 0005 readiness calibration.
- **Verdict:** **READY**

### Verbatim review

I have completed all verification. All load-bearing factual claims check out against the referenced LLPs. Here is my review.

---

# Independent Review — LLP 0137 (r21) and LLP 0138

## 1. Overall assessment

LLP 0137 is a bootstrap-substrate Decision that legalizes, bounds, and time-boxes Expose's dependence on Android GKI kernels, pinned stock-KMI vendor modules, and — as a contingent, sandboxed last resort — a single vendor-compatibility display island on the Nothing Phone (4a) Pro, all inside a 2026-08-19 window. LLP 0138 is the companion orchestration Plan that carries the same deadline, the mirrored Tier 3 safety machinery, and the host-product-slice counterweight.

This is fundamentally a good idea executed with unusual rigor. The core move — separating the *product architecture* (mainline destination, Expose-owned interfaces) from a *replaceable, declared, expiring substrate* — is exactly the right way to stop the repository from lying about what it depends on, and it does so without reinstating a GKI platform strategy or a Halium shadow OS. After 21 revisions and many rounds of dual-model review, the factual spine is accurate, the safety contract is conservative and fail-closed, and the document is candid to the point of self-indictment about its own odds (it states plainly that the island spike is "close to structurally foreclosed as written" and that the expected plan of record is native). The r21 material change — decoupling the *global* LLP 0120 D6 milestone from the *Nothing-lane* state — is implemented correctly and consistently in both documents. I found no unresolved material defect.

The document's principal liability is not correctness but bulk: ~2011 lines mixing Decision/Spec/Plan altitude, which the author has consciously considered and rejected splitting for a stated reason (single-operator legibility), while committing to a dated close-out extraction into a standing RFC. That is a reasonably-rejected structural preference, not a blocker.

## 2. Strengths (with citations)

- **Factual spine verified accurate.** Every load-bearing external claim I checked holds against the source LLPs: the stock GKI missing `CONFIG_PID_NS`/`CONFIG_CGROUP_PIDS`/`CONFIG_CFS_BANDWIDTH`; `bootimg-stockcert-001` as a genuine LLP 0114 M5 result proving a protected stock-certificate boot where "89 stock `system_dlkm` modules logged `sig_ok=1`, while unsigned vendor modules still logged `sig_ok=0` but no longer blocked boot" (matching 0137 exactly); `bootimg-modsigdiag-001` as the instrumentation vehicle; the fd-close run citations Clear 104/105/121/122 (all Clear-lane, confirming 0137's note that 0120 reuses run numbers across lanes); `num_bl_frames=0` as a command-backlight counter; LLP 0122's `console=ttynull`/`con_enabled=0` and the "0 files pulled" ramoops retrieval failure plus the EDL-only malformed-path outcome; and LLP 0133's three exact reopening triggers.

- **The global-vs-Nothing-lane decoupling is correct and consistent.** 0137's outcome table now scopes its state column as `nothing_d6_state`, requires outcomes 1/2 to be a qualifying D6 *on Nothing*, and adds an explicit "Global D6 achieved on another lane, no qualifying Nothing D6 → Nothing outcome 3" row. 0138 mirrors the rule in its scope note. This correctly reconciles with LLP 0120's own definition that "the plan succeeds when at least one device reaches D6, not when every lane converges." The layering — 0137's outcomes 1/2/3 are Nothing *product-path* dispositions; LLP 0120's four terminal outcomes are the *global* milestone recorded by 0120/0138 — is coherent.

- **Broker exclusivity is correctly scoped.** The broker is the sole kernel-facing ioctl submitter only "for the island's scanout-control / KMS / primary-node path," explicitly not disturbing "ordinary per-process Mesa/render-node GPU access, which LLP 0002/0016 preserve." This closes what would otherwise be an accidental system-wide DRM-mediation amendment. Verified 0002 (Draft) and 0016 preserve the Mesa/Turnip render path.

- **The UFS-sink correction is sound and load-bearing.** The document now states the UFS-backed data/rootfs path "does not qualify as pre-insertion evidence" because Nothing storage appears only after `qcom_ice`/`ufshcd-crypto-qti`/`ufs-qcom` load, and names the mechanical consequence: absent a genuinely pre-transaction second sink, "Tier 3 is mechanically **ineligible** and the pivot applies." This is a real, non-obvious circularity closed correctly.

- **Contingent island authorization (Option C-minus adaptation).** Writing and reviewing the island apparatus now but gating its *execution* behind two cheap native disproofs (bus-side observation, stockcert oracle), with an outright *cancel* — not mere conversion — if the blocker localizes to secure-world/firmware, is a genuinely good decision-theoretic design: it buys the value-of-information without authorizing vendor execution on a blocker cheap disproof would kill.

- **Fail-closed Tier 3 contract is conservative and honest about the current gap.** Given the stage0 loader is presently fail-open, the contract's construction-time autoload seal, every-`EEXIST`-fatal-on-creditable-boot rule, write-sealed memfd loading, two independent pre-module durable evidence sinks with safe-halt on total failure, and the frank admission that "already-loaded kernel code may continue running… reset the only true stop" are appropriately paranoid for kernel-context vendor code. The TCB table correctly refuses to pretend a userspace sandbox contains Tier 3 modules.

- **Cross-cell coherence via independent adoption.** 0138 independently adopts the Tier 3 fail-closed precondition *and* pins it by git commit + canonical section digest, and 0137 independently adopts 0138's Workstream B items 1-11, so no activation cell permits unhardened kernel-context vendor-module D6 credit. The pin-mode analysis (dual-acceptance equality vs. 0138-only incorporated-text, with a digest-must-equal-current-contract guard against silently pinning a weaker earlier revision) is thorough.

## 3. Concerns

**C1 — Outcome-record field name is not canonical across the two documents (minor).**
Evidence: 0137's three-field prose names the state field `llp0120_outcome`, but the authoritative outcome-table column header renames it `nothing_d6_state` with a "read it as" bridge. 0138's terminal-outcome table uses `llp0120_outcome` in its cells and mentions `nothing_d6_state` only once in scope-note prose. Because both documents insist the outcome record is "structured as exactly these fields" and "followed mechanically," a strictly pre-registered record is left ambiguous about the canonical field name. Semantics fully reconciled by the bridging clause, so cosmetic.
Resolution criteria: state one canonical field name in the pre-registered outcome-record schema (e.g., `nothing_d6_state` with `llp0120_outcome` declared as its alias once), and have 0138's table use the same header. Non-blocking.

**C2 — Cross-document table asymmetry for the other-lane case (minor).**
Evidence: 0137 encodes "global D6 on another lane → Nothing outcome 3" as an explicit outcome-table row; 0138 encodes the identical rule only as scope-note prose, not as a row in its substrate-disposition table. Both agree in substance; the asymmetry is a legibility wrinkle, not a contradiction.
Resolution criteria: optionally mirror the other-lane case as a row in 0138's table for parity. Non-blocking.

**C3 — "LLP 0118's four provenance classes" is a paraphrase, not a verbatim enumeration (minor).**
Evidence: 0137 governs provenance via "LLP 0118's four provenance classes (proprietary artifacts, tainted analysis, clean protocol findings, clean implementation)." LLP 0118's headline framing is instead "five overlapping problems" on a different axis; the four artifact categories are real in 0118 but distributed across its recommendations rather than enumerated as "four provenance classes." The governance rules 0137 derives are faithful to 0118's actual recommendations, so the substance is correct.
Resolution criteria: soften to "LLP 0118's artifact taxonomy" or cite the specific lines. Non-blocking.

I did not find any blocking or material concern. The safety contract, the activation matrix's temporal exhaustiveness/monotonicity, the reproduction-tail native-only scoping, the "no hardening-outstanding state" reachability argument, and the budget/feasibility disclosures are all internally coherent and cross-consistent between the two documents.

## 4. Suggestions (non-blocking)

- **Front-load the persistent-core RFC extraction rather than deferring it to close-out.** If the native-plan-of-record expectation holds, most of the expiring spike machinery never executes, and the standing tier/contract vocabulary is what actually survives. Extracting the persistent core earlier would shrink the live document during the window it is most heavily used, at low cost. The close-out obligation is adequate as a floor; earlier is better.
- **Give the pre-registered empty outcome record an explicit field schema** with the canonical names from C1, so the 2026-08-19 recording is a pure fill-in under deadline.
- **Consider naming the candidate capsule as a pre-acceptance bench item**, alongside the already-flagged Q5 stockcert-coverage test. Both are cheap, both are Gate-A-gating, and both can begin before acceptance without new authority.

## 5. Open questions

The document's own eight open questions are the right ones. The two that genuinely gate the island — cheapest-first — are Q1 (candidate capsule identity, given the composer-service front-end finding makes a smaller extracted path the plausible shape; Gate A cannot pass until named) and Q2 (blocker location — userspace-reachable vs TrustZone/hypervisor-held; the hard cancel-the-island gate). Additionally testable before the window opens: Q5 — does `CONFIG_MODULE_SIG_PROTECT=y` with the stock cert admit the full D6 display closure plus Expose's own helper modules? The cheapest disqualifier; should be run first.

## 6. Readiness verdict

VERDICT: READY

LLP 0137 (r21) and its companion LLP 0138 are ready. I independently verified the load-bearing factual claims against LLPs 0059, 0089, 0104, 0114, 0120, 0122, 0133, 0136, 0016, 0117, 0118, 0002 and the display-path decision doc; all are accurate, including the previously fragile `bootimg-stockcert-001` protected-cert claim and the fd-close run citations. The four items the review specifically targeted — the global-vs-Nothing-lane outcome decoupling, the scanout-control-scoped broker exclusivity, the UFS-sink non-qualification, and 0137/0138 mirrored machinery — are each correctly implemented and mutually consistent across both documents. The safety contract is fail-closed and conservative, the activation matrix is temporally exhaustive and monotonic, and the document is exceptionally candid about its own feasibility odds and governance concentration, with a named second-reader check at the point of maximum motivated-reasoning risk. The remaining concerns (a non-canonical outcome-field name, a table/prose asymmetry, and a paraphrased 0118 citation) are all minor and explicitly labeled non-blocking; none affects correctness, safety, coherence, or decision quality. Under LLP 0005's standard, a ~2000-line safety-critical document need not be free of all future refinement to be READY, and no material defect remains.

### Orchestrator verification notes (round 19)

- **Fable-family READY on r21**, verifying all four r21 fixes directly and re-checking the factual spine. No blocking or material concern; three minor cosmetic items (field-name canonicalization, a 0138 table/prose asymmetry, and a paraphrased 0118 citation), all explicitly non-blocking.
- Convergence to `Review` requires the round-19 Codex verdict on the same r21 to also be READY.

## Round 20 — 2026-07-21

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose agent, model `claude-fable-5`), new context, spawned from the orchestrating `llp-super-refine` session; session-inherited reasoning effort; instructed to verify inline and not delegate.
- **Date:** 2026-07-21
- **Revision under review:** `llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md` r22, commit `b11e8ca` (with co-revised LLP 0138)
- **Redaction:** none — repository read directly; nothing sent off-machine
- **Method:** same brief plus explicit instruction to verify inline and to check the four r22 consistency items directly; independence rule forbidding `llp/reviews/0137-*`; not shown any prior round's findings; included the LLP 0005 readiness calibration.
- **Verdict:** **READY**

### Verbatim review

I have read the entire LLP 0137 (2060 lines), the full LLP 0138, and verified the load-bearing factual claims against the referenced documents. All citations I checked resolve accurately. Here is my review.

---

# Independent Review — LLP 0137 (r22) + LLP 0138 co-revision

## 1. Overall assessment

This is a mature, unusually rigorous safety-and-governance Decision that has converged over 22 revisions of dual-model review. Its core judgment — separate the durable *product architecture* from a *temporary, replaceable bootstrap substrate*, timebox the Nothing display effort, and pivot to host execution if no qualifying D6 lands by 2026-08-19 — is sound and well-motivated. The r22 changes I was asked to scrutinize are all present, correctly implemented, and consistent across both documents. The factual spine (stock GKI Kconfig gaps, the stockcert/modsigdiag artifacts, the fd-close state-release evidence, the 170-module closure, `num_bl_frames` semantics, the pivot-target landscape) checks out against the cited sources. The document is candid about its own weakest points (structural foreclosure of the island spike, governance concentration, whole-document size), which materially raises my confidence rather than lowering it.

## 2. Strengths (with citations)

- **The four r22 items are correctly landed.** (a) The outcome decision table is now explicitly redefined over the *best* qualifying result with a stated precedence — completed native D6 → outcome 1; else completed Gate-C compliant-island D6 → outcome 2; else native reproduction tail → provisional; else outcome 3 (0137 lines 1298–1307), and the 0137 table rows (1321–1329) are physically ordered to match, so "read top-to-bottom, first match governs" yields the precedence result. A completed outcome 2 is above every outcome-3 row and can only be *upgraded* to outcome 1 (0137 line 1304; 0138 line 327). (b) Monotonicity is scoped to obligations only, with execution authority explicitly revocable (0137 lines 1056–1074): "Vendor-island execution *authority* is not monotonic and is revocable … a supersession, tombstoning, or a named emergency revocation … immediately stops new vendor-island execution — while the outcome-recording and pivot obligations still survive." This is a genuinely sophisticated and correct split. (c) The activation-matrix rows are keyed on immutable `first_accepted_at` half-open intervals in America/Los_Angeles (lines 1051–1056), which closes the fractional-final-second gap and makes the rows temporally exhaustive and mutually exclusive. (d) 0138 mirrors the machinery and, where it does not restate it, explicitly defers to 0137 (0138 lines 115–116, 334).

- **Factual accuracy verified.** stockcert/modsigdiag artifacts and preserved `CONFIG_MODULE_SIG_PROTECT=y` (0114 lines 518, 528–531); `console=ttynull` / `qcom_geni_serial.con_enabled=0` and ramoops-returned-no-file / EDL-9008 (0122 lines 172–173, 402, 432); the `msm_drm.ko dsi_display0=…rm69260…` selector-loss wrong-panel fallback (display doc line 11; 0120 line 496); `goodix_fp.ko` in the closure at doc lines 116/173/198; the 170-module closure (doc line 95); Fairphone 5 leading / OnePlus 6T bench / Sony camera-key penalty (0117 lines 16–18, 23); 0059's "likely wrong" GKI + per-SoC-family recommendation and the literal Community suite "boot + connectivity + call + basic camera" (0059 lines 279, 285, 319); 0089 "Reference: native-only for critical subsystems" (line 186); 0136's conjunctive fallback gate that itself prescribes writing a Decision (0136 line 700); 0016's "primary bring-up and shipping target" (line 30). Every load-bearing citation I checked is correct.

- **The Gate A item-8 kernel-capability argument is technically real, not decorative.** The minimum isolation profile requires PID/mount/net namespaces, `pids.max`, CPU budgets, seccomp, and `BPF_CGROUP_DEVICE` (lines 850–852), while the stock GKI lacks `CONFIG_PID_NS`/`CONFIG_CGROUP_PIDS`/`CONFIG_CFS_BANDWIDTH` (given, restated line 726). The Decision correctly makes a requalified source-kernel config delta a *pass condition* for island admission rather than hand-waving it (lines 725–732).

- **Honest budget accounting.** Lines 1264–1282 sum the island critical path to ~19 person-days before the item-8 config delta, in a window with ≤9 calendar days to the Gate A conversion date, and conclude the spike is "close to structurally foreclosed as written" with outcome 3 the anticipated default.

- **Fail-closed Tier 3 contract is dual-carried.** 0138 independently adopts the pinned Tier 3 contract (0138 lines 52–116) so no activation cell — including 0137-not/0138-accepted — permits unhardened kernel-context vendor-module D6 credit. The pin has two mechanically distinct modes with a digest-equality guard against silently incorporating a weaker earlier revision (0138 lines 751–772).

## 3. Concerns

**C1 — 0138's outcome table is not physically reordered to match the precedence; it relies on an annotation. (minor)**
Evidence: In 0138's table (lines 325–327) the native-reproduction-pending row physically precedes the completed-compliant-island row, the reverse of 0137's corrected order (0137 lines 1323–1324). 0138 avoids incorrectness only via the row's parenthetical "evaluated before any incomplete/native-pending row," the row's own "never downgraded to 3" text, and the explicit deferral "Record the three fields per LLP 0137's outcome decision table" (line 334). A reader who follows 0138's table strictly top-to-bottom while ignoring the parenthetical could hit the provisional native-tail row first and, if that tail lapses, record outcome 3 for a state that also contains a *completed* outcome-2 island D6 — precisely the downgrade r22 set out to forbid.
Resolution criteria: Physically reorder 0138's table rows so the completed-compliant-island (outcome 2) row appears above the native-reproduction-pending row, matching 0137. This is non-blocking because (i) both explicit annotations and (ii) the deferral to 0137's authoritative, correctly-ordered table make every *correct* reading produce outcome 2; no reading that honors the stated rules produces the wrong result. But the asymmetry is an avoidable trap and should be closed at the next edit.

**C2 — Central decision-quality judgment: reviewing heavy apparatus expected not to run. (minor / non-blocking)**
Already addressed, adequately, via Option C-minus and the contingent-authorization construct: the apparatus is written now but its *execution* does not open until the two cheap native candidates run and return a non-secure-world result. A defensible value-of-information trade; recorded as a judgment call the accepting authority should consciously ratify, not a defect.

**C3 — Whole-document size and type-mixing. (minor / reasonably rejected)**
~2060 lines mixing Decision/Spec/Plan, exceeding LLP 0001's ~800-line heuristic (acknowledged). The document rejects the split for a stated reason and commits to a dated, enforced close-out that extracts the persistent core into a standing RFC, keeping 0137 `Active` and un-tombstonable until an Accepted carrier absorbs every persistent obligation. Under LLP 0005/0001 this is a reasonably-rejected structural preference with a real guard, not a material defect.

I found **no blocking or material correctness, coherence, feasibility, or safety defect.** In particular, the specific failure modes the task flagged — outcome-2 downgrade, non-monotonic authority leaking past revocation, interval gaps in the activation matrix, and 0137/0138 divergence on mirrored machinery — are all correctly handled.

## 4. Suggestions (non-blocking)

- Reorder 0138's outcome table rows to match 0137 (see C1); it costs nothing and removes the last ambiguity.
- The pivot-target open question names "Sony Open Devices" where 0117 names "Sony Xperia 1 V/1 VI." A parenthetical tying it to the Xperia SKUs would keep the cross-reference frictionless.
- Consider a one-line pointer in 0138's table caption itself stating "rows are not in precedence order; evaluate per LLP 0137's table."

## 5. Open questions

The document's own eight open questions are the right ones and are honestly unresolved: (1) the concrete candidate capsule, (2) whether the blocker is userspace-reachable or TrustZone/hypervisor-held, (3) handoff survival across fd/authority transfer, (5) whether `MODULE_SIG_PROTECT=y` admits the full D6 closure plus Expose helper modules, and (7) whether a second operator can lawfully obtain the artifacts at all (which alone can make outcome 2 unreachable). Of these, #5 and #7 are the most schedule-critical and are both correctly flagged as pre-acceptance / early-window bench items; #2 is the true make-or-break, and the design correctly makes an adverse secure-world localization a hard island-cancel gate. No *additional* open question is required for acceptance.

## 6. Readiness verdict

VERDICT: READY

The four r22 changes are present, technically correct, and mutually consistent across LLP 0137 and LLP 0138: the outcome table selects the best qualifying result with an explicit, physically-ordered precedence in 0137; monotonicity is cleanly scoped to obligations while execution authority is revocable on supersession/tombstoning/emergency-revocation; the activation matrix is keyed on immutable `first_accepted_at` half-open intervals that are exhaustive and mutually exclusive; and the mirrored machinery agrees. Every load-bearing factual claim I verified against LLPs 0016/0059/0089/0104/0114/0117/0120/0122/0136 and the display-path decision doc is accurate. The remaining items are one minor table-ordering asymmetry in 0138 (which no rule-following reading turns into a wrong outcome, and which 0138 explicitly resolves by deferring to 0137's authoritative table), a consciously-accepted value-of-information judgment on the contingent island apparatus, and a reasonably-rejected whole-document structural preference already bound by a dated close-out with a hard un-tombstone guard. None is a material correctness, coherence, feasibility, safety, or decision-quality defect, so under LLP 0005 this safety-critical Decision is ready to advance without waiting for optional polish.

### Orchestrator verification notes (round 20)

- **Fable-family READY on r22** — verifying all four r22 fixes directly and re-checking the factual spine. No blocking or material concern; one minor (0138 table not physically reordered, resolved for every rule-following reading by the row annotation + deferral to 0137's authoritative table) plus the acknowledged/reasonably-rejected decision-quality and size items.
- This is the convergence test: if the round-20 Codex verdict on the same r22 is also READY, both reviewers have independently marked r22 ready and 0137 advances Draft→Review.
