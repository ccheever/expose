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
