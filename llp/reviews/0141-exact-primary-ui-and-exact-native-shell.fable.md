# Reviews of LLP 0141 — Claude (Fable) family

Review artifacts per LLP 0001 / llp-super-refine. Each round section preserves the received review verbatim; orchestrator notes appear outside the verbatim body.

## Round 1 — 2026-07-22

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose workflow agent, model `claude-fable-5`, reasoning effort `max`), spawned via the Workflow tool from a Claude Code session running the `llp-super-refine` skill (workflow run `wf_bc54456f-092`, agent `a4b2612546a1e80d0`, label `fable-review:llp-0141-r1`; 55 tool calls, ~159k tokens, ~14 min). A prior launch attempt (`wf_7bfb6bcb-6fd`) failed to deliver the prompt (the subagent received the literal string "undefined", performed no review, and read nothing); it produced no review and is not counted.
- **Date:** 2026-07-22
- **Revision under review:** `llp/0141-exact-primary-ui-and-exact-native-shell.decision.md` at commit `f0ab5c25df7bd8a4c7ed458262ad64b2d757230c`, blob `df20a0672ae7b5e9b1389a8f12f27d317c8aaf86` (tree clean at review start; a sibling session's commit `3e4ee10` landed mid-review touching only `llp/reviews/` for LLP 0140 — the reviewed blob was unchanged, as the reviewer verified)
- **Redaction:** none — the reviewer read the repositories directly; nothing left the local machine
- **Method:** fresh independent subagent given the LLP 0001 standard review questions and a required structure with an explicit READY / NOT READY verdict, instructed not to read `llp/reviews/`. Cross-repo verification against `~/projects/exact` was in scope. The reviewer was not shown the round's other review.

### Verbatim review

I have now verified every load-bearing claim I can check in both repositories. Compiling the review.

---

# Review of LLP 0141: Exact as Primary UI Framework; Exact Native System Shell

**Reviewer:** Fresh independent reviewer (Claude Fable 5), 2026-07-22
**Repo:** /Users/ccheever/projects/expose

## Revision identity

- `git rev-parse HEAD` at review start: `f0ab5c25df7bd8a4c7ed458262ad64b2d757230c` (the LLP 0141 commit). During the review a new commit landed (`3e4ee10e2fc2a…`, LLP 0140 round-5 review artifacts only — under `llp/reviews/`, which I did not read). 
- `git rev-parse HEAD:llp/0141-exact-primary-ui-and-exact-native-shell.decision.md` = `df20a0672ae7b5e9b1389a8f12f27d317c8aaf86` at both HEADs.
- `git status --porcelain=v1 --untracked-files=all`: clean at review start; `git hash-object` on the working file = `df20a067…`. **The working file matches the committed blob exactly.** The reviewed document is unchanged by the mid-review commit.
- The seven amended documents (0002, 0008, 0014, 0016, 0036, 0062, 0069) landed together with 0141 in commit `f0ab5c2`, matching the amendment ledger.

All cross-repository files the review was asked to check exist in `~/projects/exact`: `llp/0331` (Spec, **Accepted**; Gate M0 jointly accepted 2026-07-10 per 0332/0334 — the "Accepted 2026-07-10" claim is correct), `llp/0332` (Plan, Accepted), `llp/0334` (Decision, Active), `llp/0328`, `llp/0297` (Implemented), `llp/0079` (Draft), `llp/0080` (Draft), `llp/0015`, `README.md`, `EXACT_UNIFIED_SPEC.md`. Nothing expected was absent.

## 1. Overall assessment

This is a good decision, and mostly a well-made document. The strategic core — bet on the Exact kernel and protocol as the UI substrate rather than on Contract adoption per se; put no JS runtime in always-resident shell processes; make LLP 0008 the framework-neutral no-JS motion contract — is coherent, well-argued, and unusually honest about what is evidence versus aspiration. The factual corrections to the April record check out almost everywhere I could verify them: the Exact README confirms the kernel/Taffy/opcode/absolute-frames/agent-API description nearly verbatim; Exact 0331 R-5.4-2 confirms the Hermes worklet runtime and fail-closed no-JS gating; §9.4 confirms paired Hermes baselines; §13.1 confirms the obligation ledger; the "off the 2026 critical path" posture is a direct quote of Exact 0331 §1; the Android host really is JVM Views bridging Hermes; and the pre-amendment LLP 0002 really did contain the "Expo/Exact … primary app path" ambiguity and the "layout engine" description. The amendment sweep is disciplined and all seven ledger claims are accurate.

The document is not ready yet, for one central reason: **its account of the Expo tier does not hold together across the documents amended in the same commit and the Exact repository's own stated scope.** The Summary says Expo is "served through Exact's adapter layer on the same kernel and protocol," but Exact's Expo compatibility plan is explicitly native-modules-only — "don't try to support rendering React Native UI" (EXACT_UNIFIED_SPEC.md:2093; restated as current plan in Exact LLP 0136:738-741) — while amended LLP 0002 §5 keeps Fabric/Yoga as the UI baseline "where the RN runtime is used." The standing gate ("a real published Expo app runs … through the adapter with no code changes") is the load-bearing safety mechanism of Decision 1, and as worded it cannot be met by the adapter layer as Exact defines it. This is fixable with a paragraph, but it is exactly the kind of ambiguity a Decision exists to remove.

## 2. Strengths

1. **The bet is hedged at the right layer** (§"What Exact is"): "the strategic bet is … the Exact kernel and protocol as Expose's UI substrate — not Contract adoption per se … survives even if most developers arrive via the React adapter." This is the correct falsifiable framing and it survives the weakest link (Contract is pre-launch: the Exact README's own burn-down still lists overlays, virtualized lists, and the notation freeze as "coming").
2. **Guardrails are honest and testable.** "Benchmark, don't assume … The numbers are the marketing; they must exist" (Decision 2) is the right posture for memory/boot claims, and it correctly mirrors Exact 0331 §9.4's paired-Hermes-baseline obligation rather than inventing a softer standard. The maturity gating ("direction, not a bring-up dependency") accurately reflects Exact 0332's state (Gate M0 closed 2026-07-10; M4/M6 and physical-device evidence still open).
3. **Reset non-interference is real, not decorative.** The status note's claim that nothing changes LLP 0137/0138 priorities holds up against 0138's WIP limit and paused-work rules; the document adds no workstream and 0137/0138 contain no Exact coupling to disturb.
4. **Decision 2's reasoning generalizes LLP 0014 correctly.** The keyboard RFC was indeed the original argument for a lower-than-Expo system tier, and "the shell must not recreate a JS tax" connects cleanly to LLP 0002 §4's process-model claims, which say what 0141 says they say.
5. **Decision 3 is an elegant reuse rather than new machinery.** Expose answers Exact's own open question ("What is the non-JS worklet execution design for no-JS profiles" — Exact 0331 open Q12) with an architecture Expose already committed to (LLP 0008), and the amended 0008 §"Relationship to Exact and Exact Native" states the mapping work honestly.
6. **The amendment ledger is complete and accurate.** All seven documents were actually amended as claimed, in the same commit, with correct content — including the subtle ones (0062's scope note and ibex addition; 0069's substrate note; 0036's dogfood principle with deliberate Expo-path built-ins, which is a nice touch that operationalizes the "stays genuinely good" guardrail).
7. **The AI-authoring argument is stated with unusual candor** ("The honest pitch is 'AI writes it, you can verify it,' not 'nobody has to learn anything'"), and the claimed machinery (contract blocks → verifier clauses against the semantics tree; prompt-as-test; agent-consumable capabilities guide) all exists in the Exact repo.

## 3. Concerns

**C1 — The Expo tier's technical shape is ambiguous, and the Summary misstates it. (material — coherence/correctness)**
Evidence: LLP 0141 Summary item 1 ("served through Exact's adapter layer on the same kernel and protocol") and Decision 1's "Technical fit" bullet ("RN would need a Fabric/Yoga bring-up" as the road not taken); versus `~/projects/exact/EXACT_UNIFIED_SPEC.md:2093` ("don't try to support rendering React Native UI"), Exact LLP 0136:738-741 ("Exact's plan for Expo-module compatibility (LLP 0079, still Draft) remains to host `expo-modules-core` … *not* to render RN UI"), and Expose LLP 0002 as amended (§2: "on the Expo path, App code -> React Native Fabric renderer -> Skia -> Vulkan"; §5: Fabric/TurboModules "baseline where the RN runtime is used"). Exact RFC 0079 is a module-level adapter; the shipped `exact-expo-adapter` package (~2.4k lines, v0.1.0) covers ~a dozen SDK modules and no UI. So either (a) the Expo tier runs RN Fabric/Yoga UI on Expose with SDK modules routed through Exact module surfaces — in which case the Expo app's UI is *not* on the Exact kernel, the Summary phrase is wrong, and the Fabric/Yoga bring-up the "Technical fit" bullet treats as avoided is still a committed cost of the first-class secondary tier (already begun via LLP 0138's bounded Hermes/Fabric gate); or (b) the Expo tier is React-on-Exact-kernel — in which case "a real published Expo app runs unchanged" requires a `react-native`-component compatibility layer over Exact that Exact explicitly disclaims and no document in either repo scopes. Downstream planners reading only 0141 could reasonably deprioritize the Fabric bring-up believing the adapter subsumes it.
Resolution criterion: 0141 states explicitly which architecture serves the Expo tier (UI runtime, layout engine, module path), reconciles the Summary phrase and the "Technical fit" cost framing with it, and LLP 0002/0016 wording matches. If (b) is intended, the RN-component-compat layer is named as scoped work with an owner.

**C2 — The standing gate is under-defined relative to what "a real published Expo app" contains. (material — decision quality/safety of the guardrail)**
Evidence: Decision 1 guardrail; open question 4 asks only "which SDK modules constitute the 'runs unchanged' gate." Real published Expo apps depend on RN core components, and typically on community native modules (reanimated, gesture-handler, svg, …); Exact's own philosophy notes say "Most npm native modules won't work; we'll port critical ones with AI when needed" (EXACT_UNIFIED_SPEC.md:2094). As written the gate is either far stronger than open question 4 implies, or trivially gameable by selecting a minimal app. Since this gate is the review trigger protecting the demoted tier, its definition is not polish.
Resolution criterion: the gate names its app class (e.g., a concrete published target app, or "top-N Expo directory apps using Expo SDK + RN core only"), the community-native-module policy, and when it is evaluated ("v1-class milestone" given a definition). Open question 4 expanded beyond SDK modules to the RN component/library surface.

**C3 — Keyboard process topology contradicts the LLP 0014 rationale it cites. (material — coherence, on the most latency-critical surface)**
Evidence: LLP 0141 Decision 2: shell surfaces "run as Rust processes on the Exact kernel," and "The system keyboard remains a privileged compositor surface (LLP 0014 architecture option 1)." LLP 0014 §1 defines option 1 as "part of the compositor's own scene graph, rendered in the same GPU pass … no IPC hop for touch events," and explicitly describes the out-of-process shared-memory path as the *third-party* tier with a ~0.5-1ms hop. A keyboard that is a separate Rust process cannot simultaneously be option 1's zero-IPC in-compositor surface. Either the keyboard's Exact kernel instance is hosted in-process in the compositor (then Decision 2's blanket "processes" wording is wrong for the keyboard) or the keyboard becomes an out-of-process surface (then 0014's option-1 latency rationale and the asymmetry note need revision).
Resolution criterion: 0141 (or amended 0014) states the hosting model per shell surface — which surfaces are separate Exact-kernel processes and which are in-compositor kernel instances — and the keyboard's input path preserves or explicitly re-prices 0014's zero-IPC claim.

**C4 — ibex is mischaracterized as an engine alternative to Hermes. (minor — factual precision with planning consequences)**
Evidence: open question 1 ("run Contract/React on Hermes or on ibex"); amended LLP 0062:42 lists "Hermes, V8, JSC, ibex" as engine candidates. But `~/projects/exact/vendor/ibex/README.md`: "Ibex … **embeds Hermes** and exposes a small, stable host ABI … a runtime, not an app framework." Choosing ibex does not avoid Hermes; the real question is Expose-owned Hermes embedding vs reusing ibex's runtime/host-ABI layer (with identical AOT/HBC implications for LLP 0032).
Resolution criterion: one clause in 0141 open question 1 (and LLP 0062) noting ibex embeds Hermes and reframing the question as runtime/host-ABI packaging, not engine choice.

**C5 — "Settings" is classified three inconsistent ways across the amended corpus. (minor — coherence)**
Evidence: 0141 Decision 2 puts "settings-class surfaces" in the no-JS shell tier; amended LLP 0036 principle 3 lists Settings among Exact (Contract) *apps*; unamended LLP 0036:132 still says Settings is a "Good candidate for an Expo app."
Resolution criterion: define "settings-class surfaces" (e.g., quick settings/system dialogs = shell; the Settings app proper = one named tier) and fix LLP 0036:132.

**C6 — Stale-description residue survives the sweep. (minor — corpus hygiene per CLAUDE.md's "don't leave stale docs unmarked")**
Evidence: LLP 0031:20 still reads "layout via Yoga or a successor such as Exact" though 0141 names 0031 as carrying the outdated description, and 0031 is absent from the amendment ledger (so no false claim — but the known-stale text is unmarked). LLP 0002 Phase 1 still plans "A single React Native app running as the 'launcher'" (now in tension with the Exact Native shell end-state unless labeled a bootstrap step), and the Motivation/Flutter-alternative passages still argue from Expo-primacy.
Resolution criterion: a one-line direction note in 0031, and either bootstrap-labeling or revision of 0002's Phase 1 launcher line; or the 0141 ledger records these as deliberately left.

**C7 — "Sharpens — rather than reverses" understates the change. (minor — historical honesty)**
Evidence: pre-amendment 0002 Summary said plainly "uses Expo/React Native as the primary app framework," and its Exact passage said Exact "should be treated as a way to make the Expo path stronger, not as a reason to shift platform energy" (git show f0ab5c2^). Resolving an ambiguity in Exact's favor is defensible; claiming it is not a reversal leans on the one ambiguous compound phrase while the surrounding text was unambiguous.
Resolution criterion: soften to something like "reverses the primary/secondary ordering that most of LLP 0002 assumed, resolving the 'Expo/Exact' ambiguity in Exact's favor." The owner may decide; the record should not undersell.

## 4. Suggestions (non-blocking)

1. **Add the missing biggest open question: Exact modules ↔ capability broker.** "Expose system APIs are designed as Exact modules first" is the largest new API-architecture commitment in the document, and there is no open question about how Exact's module system composes with Binder caller identity, broker-issued leases, and revocation (LLP 0021). Name it.
2. **Name the post-reset "Exact slice gate."** LLP 0138's Workstream C has a bounded Hermes/Fabric proof; the symmetric first evidence for this decision is a bounded Exact-kernel-opcodes → product-slice-transactions proof reusing the same scenario/golden fixtures. This would also give open question 2 (renderer-host ownership) its first concrete artifact, and the Hermes/Fabric slice doubles as the paired baseline Decision 2's benchmark guardrail needs — no throwaway comparator required.
3. **Bridge the agent story to the Expo tier.** Exact's contracts/semantics benefits accrue to the primary tier; the Expo tier — where the ecosystem volume is — gets only whatever accessibility/semantics bridge Fabric-on-Expose provides. Exact LLP 0380 (runtime-owned agent semantics for Expo/RN) is precisely this bridge; 0141 could reference it so agent-native parity across tiers is tracked, not assumed.
4. **Name the shell design-system work.** Shell surfaces in Contract/Rust will need an Expose-design-language component set (grayscale-first, Nico's direction) — Facet is Exact's design system, not Expose's. Cheap to name now, expensive to discover later.
5. **Novel idea — contracts as a distribution trust signal.** Since `.xpk` packages from the Exact path can carry Contract clauses, the Expose Directory (LLP 0020's trust tiers) could verify shipped clauses against the app's live semantics tree as an automated safety check. "AI wrote it, the store verified it" would be a platform capability no competitor has, and it makes Contract adoption pull rather than push.
6. **Novel idea — make "co-equal motion clients" a tested property.** Extend LLP 0010's golden interactions with motion-descriptor conformance fixtures that must produce identical compositor behavior when committed by an Exact Native surface, an Expo/Fabric surface, and a shell surface. That turns Decision 3's framework-neutrality claim into CI, in the spirit of LLP 0140's fixture-backed guardrails.

## 5. Open questions

The document's four open questions are the right ones as far as they go. To refine the decision, add:

1. Which architecture serves the Expo tier's UI (C1), and is the Fabric/Yoga bring-up therefore a committed Expose cost with an owner?
2. What app class and module policy define the "runs unchanged" gate, and when is it evaluated (C2)?
3. What is the shell hosting model per surface — in-compositor Exact kernel instances vs separate processes — and what does the keyboard's input path look like (C3)?
4. How do Exact module surfaces integrate with the capability broker/Binder/lease model (Suggestion 1)?
5. How do Exact-repo spec changes (0331 amendments, matrix changes) propagate into Expose planning — is the cross-repo obligation registration in open question 2 bidirectional?
6. How do shell surfaces' accessibility semantics flow from per-process Exact semantics trees into the compositor's authoritative tree (LLP 0069/0071) — part of the renderer-host design, but worth naming since shell accessibility is launch architecture per LLP 0016?

## 6. Readiness verdict

**NOT READY**

The direction is sound and I expect it to survive review intact; the factual record is impressively accurate everywhere except the Expo-tier account. But C1-C3 are material: C1/C2 leave the decision's own load-bearing guardrail ambiguous against the Exact repository's explicitly contrary scope, and C3 leaves the most latency-critical surface's architecture self-contradictory. All three are resolvable with small, specific text changes (a paragraph for C1, a sharper gate definition for C2, a hosting-model sentence for C3). C4-C7 are minor and non-blocking.

### Orchestrator verification notes (round 1, outside verbatim body)

Spot-checked decisive claims; all verified: `EXACT_UNIFIED_SPEC.md` "don't try to support rendering React Native UI" (project-feedback section); `vendor/ibex/README.md` "embeds Hermes ... a runtime, not an app framework"; Expose LLP 0014 §1 zero-IPC option-1 wording; LLP 0036 Home "Should be an Expo app" and Settings "Good candidate for an Expo app"; LLP 0031 "layout via Yoga or a successor such as Exact"; Exact LLP 0380 (`0380-expo-runtime-agent-semantics.rfc.md`) exists. Verdict: NOT READY (C1–C3 material). Disposition: all of C1–C7 addressed in revision 2; see LLP 0141 revision note.

## Round 2 — 2026-07-23

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose workflow agent, model `claude-fable-5`, reasoning effort `max`), spawned via the Workflow tool from the same orchestrating Claude Code session (workflow run `wf_abfe2969-80b`, agent `a3eb2706bd4d84008`, label `fable-review:llp-0141-r2`; 41 tool calls, ~210k tokens, ~9.5 min). Fresh context; not resumed from round 1.
- **Date:** 2026-07-23
- **Revision under review:** revision 2 — `llp/0141-exact-primary-ui-and-exact-native-shell.decision.md` at commit `0b433404af0b094d168929634d95fb11a1a23c2a`, blob `e35d8b726c1bf622e538cf731e123c72171d4fe0` (clean tree, verified by the reviewer)
- **Redaction:** none — the reviewer read the repositories directly; nothing left the local machine
- **Method:** as round 1 (fresh independent subagent, LLP 0001 standard questions, required structure with explicit verdict, `llp/reviews/` excluded, cross-repo verification in scope, not shown the round's other review).

### Verbatim review

# Review: LLP 0141 — Exact as Primary UI Framework; Exact Native System Shell

**Reviewer:** Fresh independent reviewer (Claude Fable 5), 2026-07-23

## Revision identity

- Expose repo HEAD: `0b433404af0b094d168929634d95fb11a1a23c2a` ("LLP 0141 r2 reconciliation: propagate Exact-primary direction into dependent LLPs")
- `HEAD:llp/0141-exact-primary-ui-and-exact-native-shell.decision.md` blob: `e35d8b726c1bf622e538cf731e123c72171d4fe0`
- `git status --porcelain=v1 --untracked-files=all`: empty (clean tree)
- `git hash-object` of the working file: `e35d8b726c1bf622e538cf731e123c72171d4fe0` — **the working file matches the committed blob.**
- Cross-repo reference state: exact repo HEAD `5ddb804fc6f89becfda9b815b59a686b9ffba5a4`, with local modifications confined to `issues/`, LLP 0376, and review artifacts — none of the documents relied on below. All files this review was asked to verify exist in both repos; nothing expected was absent. Per instructions, nothing under `llp/reviews/` was read (existence of the two 0141 artifacts was confirmed by filename only).

## 1. Overall assessment

This is a well-constructed decision record for a genuinely large bet. The r2 revision has already absorbed the most common failure modes of documents like this: the tier architecture is stated precisely (RN host on platform contracts, not RN-on-Exact-kernel), the memory/boot claims are decomposed into benchmark obligations rather than assumptions, "supersedes" is used honestly instead of "sharpens," the agent-substrate "for free" claim is withdrawn, and the reset window is explicitly protected. I verified the load-bearing cross-repo claims against the Exact repository and they are almost all accurate: LLP 0331 is Accepted (2026-07-10 joint acceptance record), §5.4/R-5.4-2 does gate worklet-dependent features off in no-JS profiles because LLP 0297's worklet runtime is a second restricted Hermes instance, §9.4/R-9.4-4 does establish the paired-Hermes-baseline discipline, ibex per LLP 0175/0180 is a Hermes-embedding runtime layer with a Hermes-only public surface, the M0–M2 / M5 / M6 characterizations match LLP 0332's actual gates (M5: "pure Contract/Rust artifact contains no Hermes/compiler/watcher symbols"; M6: real-device IME/accessibility/lifecycle/security), Exact's Android host is JVM Views, and the burn-down (overlays, virtualized lists, notation freeze) is open per the README.

The remaining problems are three material-grade defects — one over-crediting of LLP 0138 Workstream C as an already-scoped paired baseline, one asymmetry in revisit triggers (the Expo tier and the shell have evidence gates; Decision 1 itself has no falsification criterion), and one safety-coherence tension between the compositor-embedded containment claim and Exact 0331 §5.5's own embedded fault model — plus a handful of minor accuracy/residue items. All are fixable with targeted amendments; none requires redesign.

## 2. Strengths (with section citations)

- **The two-tier execution architecture is finally stated correctly and priced honestly** (Decision 1, "The two tiers, architecturally"). The Fabric/Yoga bring-up is named "a committed cost of this decision, not a cost it avoids," and the shared surface is correctly identified as Expose's framework-neutral contracts (LLP 0021 broker, `.xpk`, LLP 0008, LLP 0069/0023), not the Exact kernel. This matches LLP 0002 §5 as amended and eliminates the most dangerous ambiguity a decision like this could carry.
- **The strategic bet is scoped to the kernel/protocol, not Contract adoption** ("What Exact is," closing paragraph). "The bet survives even if most developers arrive via the React adapter" is the right shape of claim and inoculates the decision against Contract's pre-launch state, which the document itself discloses (burn-down: overlays, virtualized lists, notation freeze — verified against the Exact README).
- **The cost model in Decision 2 is precise where most documents hand-wave.** Separating cold boot/process restart (engine init + bundle parse) from warm wake under LLP 0016's iOS-style freeze, and from steady-state residency (heap), with PSS/private-dirty rather than RSS, is exactly right and mirrors Exact 0331 §9.4's measurement discipline.
- **Framework-neutrality of platform authority is preserved** (Decision 1, "What 'primary' means concretely"). The explicit preservation of LLP 0023's Introspection Service as canonical and LLP 0024 §Runtime neutrality ("no uniquely privileged assistant lane") is verbatim-faithful to those documents — I checked 0024's text, and 0141 restates it accurately, including signed action manifests and prepare/commit flows.
- **The adoption ladder replaces a date with evidence classes** (Decision 2, Guardrails), correctly noting M0–M2 are "necessary but nowhere near shell-grade" — an accurate reading of Exact 0332 (M0 governance, M1 one Apple presenter, M2 placement-neutral Hello World).
- **Decision 3's coverage bar is the strongest part of the document.** "Fail-closed is not acceptable for essential shell interactions," the versioned mapping matrix, the enumerated mandatory interactions (including gesture interruption, app-runtime stall, and Reduce Motion — partially answering LLP 0008 open question 4), and conformance fixtures making "co-equal clients" a tested property are all concrete and enforceable.
- **The keyboard story is coherent end-to-end.** Compositor-embedded hosting preserves LLP 0014 option 1's zero-IPC claim verbatim; LLP 0014's direction note and open question 2 resolution match this document exactly.
- **Reset discipline is airtight on paper** (Decision 2, "Reset discipline"; Status note). Nothing enters the 2026-08-19 window; Workstream C proceeds unchanged, merely re-labeled. Consistent with LLP 0137/0138 as read.
- **The r1/r2 amendment ledger is real, not aspirational.** I verified every claimed amendment: LLP 0002 (direction note, §5 rewrite, Phase 1 launcher labeled bootstrap), 0016 (two entries, r2-aligned), 0008 (framework-neutral scope + Exact Native relationship section), 0014, 0036 (Home/Settings moved off "Expo app"), 0062 (ibex re-characterized), 0031 and 0073 (direction notes present). This is unusually disciplined propagation.

## 3. Concerns

**C1 — material (correctness).** *The paired-baseline claim over-credits LLP 0138 Workstream C.*
Evidence: LLP 0141 Decision 2, Guardrails, "Benchmark, don't assume": "LLP 0138 Workstream C's Hermes/Fabric slice doubles as the paired baseline — no throwaway comparator needed." LLP 0138 §Workstream C defines that slice as a ≤5-person-day bounded gate: "a component tree renders into an app-owned surface and one input event reaches application logic," on the host. The guardrail itself requires "same shell surface in Exact Native vs. a Hermes-hosted equivalent" on the bench ladder across five scenario classes. Building a Hermes-hosted twin of each shell surface is real per-surface work that no plan scopes; the bounded gate supplies at most the Hermes/Fabric substrate on which comparators could later be built.
Resolution criterion: reword to "seeds the Hermes/Fabric substrate for paired baselines" (or equivalent) and explicitly assign comparator construction to the shell implementation plan this decision already obligates, so the benchmark guardrail's cost is not silently presumed covered.

**C2 — material (decision quality).** *Decision 1 has no revisit/falsification trigger of its own.*
Evidence: the Expo-tier guardrail ends with "If the gate is missed, this decision's premise is impaired and it comes back for review" (Decision 1, Guardrail), and Decision 2 hardens on the adoption ladder — but nothing states what Exact-side evidence would reopen *Exact-primary itself*. Decision 1 changes API-architecture ordering immediately ("Exact module bindings ... are authored first; new platform capabilities debut on the Exact binding") while the document simultaneously (and correctly) says the Exact-host-is-cheaper claim "is a hypothesis to be validated ... not a settled fact" (Decision 1, "Why: Technical fit"). If ladder item 1's comparative estimates decisively favor the Fabric host, or Exact's burn-down/M5/M6-class evidence slips badly, the document is silent on consequence.
Resolution criterion: add a review trigger symmetric to the Expo gate, naming the evidence classes (renderer-host vertical outcome, published comparative estimates, Exact burn-down state by a stated horizon) whose adverse result brings Decision 1 back for review.

**C3 — material (safety/coherence).** *The compositor-embedded containment claim is in tension with Exact's accepted embedded fault model.*
Evidence: Decision 2 mode 1 asserts, for six surfaces in-process with the compositor, that "kernel faults are contained per-instance; reload is surface-scoped." Exact LLP 0331 §5.5 (Accepted) specifies embedded placement the opposite way: "a Rust panic or abort in app code terminates the application process. Release builds compile with `panic = "abort"`." In-process per-instance containment of a Rust kernel needs a named mechanism (catch_unwind seams with abort-safety and shared-state-poisoning analysis, or process separation), which Exact's embedded contract does not supply. The document does route the embedding contract to open question 2, but it states the mode-1 surface list (status bar, lock screen, shade, quick settings, incoming call, keyboard) as decided, and only the keyboard carries a proven latency rationale (LLP 0014).
Resolution criterion: mark the mode-1 list as a provisional default binding only for the keyboard, empower the per-surface disposition table to demote surfaces to mode 2, and require the renderer-host design to reconcile explicitly with Exact 0331 §5.5 embedded fault semantics (or record a deliberate Expose deviation) before any surface is promoted to compositor-embedded.

**C4 — minor (accuracy).** *Present-tense over-statement of the RFC 0079 module adapter.*
Evidence: "What Exact is" says the adapter "hosts `expo-modules-core` native modules inside Exact apps," and Decision 1 relies on it ("Expo SDK native modules are usable inside these apps via Exact RFC 0079's module adapter"). Exact RFC 0079 is Draft (2026-03-27, unrevised), its central open question ("How coupled is expo-modules-core to React Native in practice?") unanswered; the shipped `packages/exact-expo-adapter` is a TS API-compatibility shim mapping ~10 `expo-*` APIs onto Exact's own native modules plus function/view-module "spikes" — not expo-modules-core hosting. The "explicitly scopes out" RN-UI claim rests on a deferred-list bullet in `EXACT_UNIFIED_SPEC.md` ("Use native code, not RN UI rendering"), which is supportive but thinner than "explicitly" suggests.
Resolution criterion: mark the adapter as design-stage (Draft RFC; shipped artifact is an API shim) wherever Decision 1 leans on it, or verify implementation depth before the primary-tier description states it as an existing capability.

**C5 — minor (decision quality).** *LLP 0380 as "designated parity bridge" leans on an unaccepted, externally-gated proposal.*
Evidence: Decision 1, "Agent-native alignment." Exact LLP 0380 is Status Review; its own scope note states it advances to Accepted only if "a named Expo decision authority approves a precisely scoped program" and "the author alone never advances it"; the current ask is merely authorization to prepare an M-1 brief. 0141's hedge ("tracked across tiers, not assumed") is good, but "designated" reads stronger than the artifact supports.
Resolution criterion: annotate 0380's status and external acceptance authority, and name the Expose-owned floor that holds regardless (the RN host's LLP 0069/0023 semantic-tree obligations bind the Expo tier with or without 0380).

**C6 — minor (coherence residue in amended corpus).** *Two reconciliation leftovers.*
Evidence: (a) LLP 0002's Motivation ("The Expo ecosystem has millions of developers ... If the OS is built around their tools...") and the "Use Flutter" alternative ("The project's identity is 'Expo's OS'") still argue from the exact rationale 0141 supersedes; the r1/r2 ledger for 0002 covers Summary/§5/layer diagram but not these sections. (b) LLP 0036 Principle 3 still says built-ins "ship as Expo-path apps **through the adapter**" — under r2's architecture the Expo tier runs on the RN host, not through Exact's adapter; the phrase is at best ambiguous (defensible only as "Expo SDK adapters for Expose").
Resolution criterion: extend the amendment ledger with a 0002 Motivation/Alternatives touch-up and reword 0036 to "through the Expo tier (Expose RN host)."

**C7 — minor (editorial).** Decision 2's parenthetical "'Rust processes' in the Summary means..." glosses a phrase that appears in amended LLP 0002/0016, not in 0141's own Summary. Resolution: point the gloss at the amended documents or adjust 0141's Summary wording.

**C8 — minor (completeness).** The Expo gate's "runs unchanged" definition ("installs from its published bundle and passes its golden-interaction fixtures") leaves fixture authorship/maintenance for a third-party app unowned, and does not say how the pinned bundle interacts with the app's own OTA self-updates over time. Resolution: fold fixture ownership and bundle-version pinning cadence into open question 4.

## 4. Suggestions (non-blocking)

- **Sum the committed program in one paragraph.** The decision commits Expose to two renderer hosts (Exact host and Fabric/Yoga host), a shell program, a motion matrix + fixtures, and an Expo conformance CI. Each is disclosed, but the aggregate is never stated; the successor Plan should inherit an explicit bill of commitments.
- **Anchor ladder item 1's comparative estimates in a measurement, not only estimates:** require the time-boxed renderer-host vertical to render the same Hello-World-class surface through the RN host in the same session, so the "cheaper, cleaner build" hypothesis gets one paired data point immediately.
- **Make one shell surface permanently dual-built** (quick settings is a good candidate): an Exact Native build and a Hermes-hosted build maintained side by side as the living paired benchmark. This is Decision 1's "keep it honest" mechanism applied to Decision 2, and it substantially discharges C1 for at least one surface class.
- **Use the minimal recovery shell as the first Exact Native production vertical.** It must exist anyway ("must exist independent of the full Exact application stack"), it is small, boot-critical, and no-JS by construction, and it would generate M6-class evidence on Expose hardware earlier than any launcher-scale surface.
- **Own LLP 0073's five-tier table revision.** The direction note honestly flags the drift, but no open question or ledger entry owns rewriting the tier table for the Exact-primary world (where does the web tier rank; what replaces "Exact-optimized Expo" Tier 1?).
- **Add a per-surface latency justification column to the disposition table** — the measured or budgeted reason each mode-1 surface merits compositor embedding, so embedding is earned the way the keyboard earned it in LLP 0014.
- **Consider a public-positioning open question:** when and how the Expo-secondary framing is communicated, sequenced against LLP 0138's product-channel Decision. The ecosystem 0002's viability argument leaned on is also the audience most sensitive to this change.

## 5. Open questions

The document's six open questions are well-chosen (the profile/host-layer/engine disentanglement in OQ1 and the untrusted-boundary framing of OQ2 are notably good). Additional questions the refinement loop should answer:

1. What evidence would reverse Decision 1, and by what horizon is it evaluated? (C2)
2. Who builds and maintains the Hermes-hosted shell-surface comparators, and in which plan does that cost live? (C1)
3. What is the Exact version-pinning and release-train contract for Expose images — kernel/protocol ABI cadence, security-fix propagation, and who arbitrates when Exact's product milestones (M5–M7) conflict with Expose shell needs?
4. Can compositor-embedded instances satisfy per-instance containment given Exact 0331 §5.5's panic=abort embedded semantics, or does Expose define a deliberate fork of the embedded contract? (C3)
5. On the Expo tier, who services Hermes on Expose — an OS-provided runtime per LLP 0062's recommended shape, or app-bundled engines — and does the answer differ from the Exact tier's ibex/direct-embedding choice in OQ1?
6. How does the pinned canary app's own OTA update stream interact with the gate's "published bundle" semantics? (C8)
7. Does the Expo-tier synthetic capability matrix double as the RN host's conformance suite (and as the eventual LLP 0380 evidence surface, if that program is ever approved), or are those separate corpora?

## 6. Readiness verdict

**NOT READY**

Rationale: three material concerns remain unresolved — C1 (a factual mis-scoping of what LLP 0138 Workstream C provides toward the benchmark obligation), C2 (no falsification/revisit trigger for Decision 1 itself, an asymmetry in an otherwise evidence-disciplined document), and C3 (the compositor-embedded containment claim conflicts with Exact 0331 §5.5's accepted embedded fault model and the mode-1 surface list is stated as decided rather than provisional). All three are resolvable with short, targeted amendments rather than redesign; the minor items (C4–C8) and all Section 4 suggestions are non-blocking polish. Once C1–C3 are amended, this document would merit READY as a working-direction Decision under LLP 0016 semantics.

### Orchestrator verification notes (round 2, outside verbatim body)

Spot-checked decisive claims; verified: Exact LLP 0331 §5.5 embedded placement panic=abort semantics (via reviewer citation, consistent with round-1 reading of §5.5's fault model); LLP 0138 Workstream C is a bounded ≤5-person-day host gate, not a shell-surface comparator; LLP 0002 r2 direction note did still carry the "same kernel" phrase; Exact LLP 0380 is Status Review with external Expo acceptance authority. Verdict: NOT READY (C1–C3 material, C4–C8 minor). Disposition: C1–C3 and C4–C8 addressed in revision 3; several Section-4 suggestions adopted (dual-built surface, recovery shell as first vertical, per-surface latency justification, public-positioning open question).
