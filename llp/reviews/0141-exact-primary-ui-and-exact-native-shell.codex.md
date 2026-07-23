# Reviews of LLP 0141 — OpenAI Codex family

Review artifacts per LLP 0001 / llp-super-refine. Each round section preserves the received review verbatim; orchestrator notes appear outside the verbatim body.

## Round 1 — 2026-07-22

- **Family:** OpenAI (Codex)
- **Provider/runtime:** OpenAI Codex CLI v0.145.0 (`codex exec`), model `gpt-5.6-sol`, reasoning effort `ultra`, sandbox `read-only`, approval `never`, session id `019f8db8-4fc9-7491-9121-925d5ab64cea`
- **Date:** 2026-07-22
- **Revision under review:** `llp/0141-exact-primary-ui-and-exact-native-shell.decision.md` at commit `f0ab5c25df7bd8a4c7ed458262ad64b2d757230c`, blob `df20a0672ae7b5e9b1389a8f12f27d317c8aaf86` (clean tree; reviewer verified identity itself). Cross-repo verification used Exact HEAD `5ddb804fc6f89becfda9b815b59a686b9ffba5a4`.
- **Redaction:** none — the CLI ran read-only against the local repositories per explicit human invocation of `/llp-super-refine`
- **Method:** fresh non-interactive `codex exec` run with the LLP 0001 standard review questions and a required structure including an explicit READY / NOT READY verdict, instructed not to read `llp/reviews/`. The reviewer was not shown the round's other review.

### Verbatim review

## 1. Overall assessment

Revision identity:

- `git rev-parse HEAD` → `f0ab5c25df7bd8a4c7ed458262ad64b2d757230c`
- `git rev-parse HEAD:llp/0141-exact-primary-ui-and-exact-native-shell.decision.md` → `df20a0672ae7b5e9b1389a8f12f27d317c8aaf86`
- `git status --porcelain=v1 --untracked-files=all` → no output
- The working file hashes to `df20a0672ae7b5e9b1389a8f12f27d317c8aaf86`, so it exactly matches the committed blob and the Expose worktree is clean.

Cross-repository verification used Exact HEAD `5ddb804fc6f89becfda9b815b59a686b9ffba5a4`. All specified Exact source paths were present and unmodified relative to that HEAD. Exactly one `0328-*.md` and one `0297-*.md` existed. No requested or expected source file was absent.

The strategic direction is good: owning the primary native UI substrate is sensible for an OS, and a no-JS implementation for genuinely boot-, unlock-, and input-critical shell surfaces is a strong fit. The durable bet on Exact’s kernel/protocol rather than compulsory Contract adoption is particularly sound.

The document is not yet a good enough decision record, however. Its central Expo compatibility claim conflates an Expo SDK module adapter with an Expo/React Native UI renderer; several documents it claims to amend still direct implementation toward the opposite architecture; and the shell topology, adoption gates, security boundary, and semantic authority model remain underspecified. Those are correctness and feasibility defects, not optional implementation detail.

Process-wise, treating this Draft Decision as current working direction is consistent with LLP 0016. I am not applying an RFC acceptance standard: LLP 0001 §Applicability to other LLP types says Decisions generally need only normal editorial review. The issue is the quality and coherence of the recorded direction itself.

## 2. Strengths (with section citations)

- **The durable strategic boundary is well chosen.** LLP 0141 §What Exact is (lines 54–57) explicitly makes the bet the Exact kernel and protocol, not Contract adoption per se. Exact’s `README.md` §§Architecture and Using React with Exact corroborates that Contract and the React-family adapters produce the same protocol for the same kernel.

- **The document identifies a real sovereignty concern without eliminating ecosystem access.** LLP 0141 §Decision 1—Why (lines 74–96) makes a reasonable case for controlling the primary framework while retaining React through Exact and keeping Expo first-class.

- **The Expo anti-rot guardrail is falsifiable.** LLP 0141 §Decision 1—Guardrail (lines 98–103) requires a published Expo app to run unchanged and explicitly reopens the decision if that fails. That is the right shape of consequence, even though the execution path and test corpus are not yet defined.

- **The no-JS shell argument is directionally strong and evidence-aware.** LLP 0141 §Decision 2—Guardrails (lines 127–137) says to benchmark rather than assume and preserves the reset’s scheduling authority. Exact LLP 0331 §9.3 confirms that a pure Contract Native/Rust release is intended not to link Hermes, while Exact LLP 0332 supplies concrete later performance and packaging gates.

- **The motion decision recognizes the real no-JS limitation.** LLP 0141 §Decision 3 (lines 139–153) correctly observes that Exact’s UI worklet runtime is Hermes-backed and that no-JS profiles must fail closed on worklet-only features. This agrees with Exact LLP 0297 §Summary and Exact LLP 0331 §5.4.

- **The document separates settled direction from known design work.** LLP 0141 §Open questions (lines 155–168) at least identifies the runtime, renderer-host ownership, motion mapping, and adapter completeness as unresolved rather than implying they have already landed.

## 3. Concerns

1. **Blocking — The central Expo execution claim is factually unsupported and internally contradictory.**

   **Evidence:** LLP 0141 §Summary and §Decision 1—Guardrail say an existing Expo/React Native app will run unchanged “through Exact’s adapter” on the same Exact kernel/protocol (lines 20–22 and 98–103). Exact RFC 0079 is instead an **Expo SDK native-module adapter**: its §Summary and §Architecture (lines 11–59) place `expo-modules-core`, Hermes/JSI, `AppContext`, and foreign native views inside an Exact runtime. It does not define how an ordinary React Native/Fabric component tree becomes Exact host operations. It also excludes Expo Go/dev-client integration and `expo-updates`, and requires special handling for modules coupled to Fabric/TurboModules (§What We Don’t Support, lines 275–283).

   Exact’s current implementation evidence is narrower still: `docs/react-native-parity-gates.md` lines 75–92 and 150–154 say the adapter is partial, unmodified `expo-modules-core` is not proven, and foreign-view hosting is a one-module spike. `docs/expo-function-module-adapter.md` lines 3–8 and `docs/expo-foreign-native-view-hosting.md` lines 3–8 make the same limitation explicit. `EXACT_UNIFIED_SPEC.md` lines 2067–2073 and 2091–2094 explicitly describe Expo compatibility as using Expo native code, **not React Native UI rendering**. Meanwhile, amended Expose LLP 0002 §Graphics and §App framework retain a separate Fabric/Skia path (lines 123 and 190–194).

   **Resolution criterion:** Select and document one end-to-end Expo architecture:

   - React/Expo UI lowered through Exact’s React adapter plus an Expo module adapter;
   - a separate RN/Fabric renderer host sharing framework-neutral Expose services;
   - or an explicit dual path.

   Name the JS runtime, renderer, layout owner, native-module mechanism, config-plugin/build behavior, navigation, text/IME, accessibility, motion, OTA/update posture, and unsupported-module policy. Then define “unchanged” with pinned Expo/RN versions and a representative published-app corpus that continuously passes. If Fabric remains separate, remove the “same kernel/protocol” claim and price both hosts.

2. **Material — This is a real platform-direction change, but the amendment corpus still contains mutually exclusive instructions.**

   **Evidence:** LLP 0141 §Summary says Expo “moves from primary” to secondary, then calls that a “sharpening” rather than a reversal (lines 20–24). LLP 0031 remains Expo-primary and treats Exact principally as a layout experiment (§Summary, lines 14–21; §Guardrails, lines 84–92; §Experiment 4, lines 364–388).

   Documents listed as updated together are also internally stale:

   - LLP 0008 adds co-equal-client wording, but §Product goal, §Architecture, §Public SDK, §Alternatives, and §Implementation plan remain Expo-specific (lines 59–69, 133–155, 219–241); it still excludes non-Expo apps from the fast path at line 54.
   - LLP 0014’s direction note settles Exact Native (lines 11–18), while Open Question 2 still asks Rust versus Expo/Exact and leans toward a split Expo visual layer (lines 462–467).
   - LLP 0036 §Principles says Exact/Exact Native (lines 17–22), while Home and Settings still say Expo (lines 39–45 and 125–132).
   - LLP 0073’s authoritative five-tier table still makes Tier 1 “Exact-optimized Expo” and explicitly prefers strengthening Expo rather than a separate non-Expo model (§The five-tier app model, lines 97–109).
   - LLP 0002 simultaneously says Expo is served through Exact’s adapter and describes Expo as a separate Fabric path (§Layer model, lines 65–70; §Graphics, line 123; §App framework, lines 190–194).

   **Resolution criterion:** State plainly that LLP 0141 supersedes the previous Expo-primary native-framework choice while preserving Expo as a supported secondary path. Reconcile operative architecture, metrics, alternatives, and implementation sections—not only direction notes—or tombstone superseded research. Update the amendment ledger to include at least LLPs 0031, 0032, and 0073. Produce one authoritative app-tier table distinguishing the primary signed native path, Expo, UIKitCompat/native binaries, installed Chromium web apps, and browser-hosted sites.

3. **Material — “Hermes versus ibex” is currently a category error, and the execution profiles are conflated.**

   **Evidence:** LLP 0141 §Open question 1 asks whether Exact apps run Contract/React “on Hermes or on ibex” (lines 157–161). Exact’s Implemented LLP 0175 §Summary says Ibex is the JS/TS **runtime**, using “Hermes today (V8 later, if adopted)” (lines 11–20). Exact LLP 0180 §Summary and §Non-goals say the public runtime is Hermes-only and Ibex is not a second engine (lines 20–41 and 131–135). `vendor/ibex/README.md` lines 3–6 are unambiguous: Ibex embeds Hermes.

   LLP 0062 repeats the confusion: its scope note adds ibex as an engine candidate, while its body still defines only `expo-hermes` and `expo-v8` profiles and says Contract necessarily needs JS (lines 11–25, 333–354). That conflicts with the no-JS Contract Native profile in Exact LLP 0331 §§2, 5.1, and 9.3.

   **Resolution criterion:** Rewrite the question as three separate choices:

   1. execution profile: Contract Native/no-JS, Contract-on-JS, React-through-Exact, or Expo;
   2. runtime host layer: Ibex versus an Expose-specific direct embedding;
   3. engine inside that runtime: Hermes today, with any future V8 choice separately gated.

   Update LLP 0062 and LLP 0032 accordingly, including artifact formats, AOT/cache keys, isolation, and invalidation. No-JS Contract Native must remain outside the engine decision.

4. **Material — “System shell” combines unlike surfaces and leaves process, privilege, and failure topology undefined.**

   **Evidence:** LLP 0141 §Summary places the status bar, lock screen, launcher, notification shade, quick settings, keyboard, setup wizard, and settings-class surfaces into Rust “shell processes” (lines 25–28), while §Decision 2 broadly characterizes shell processes as always resident (lines 107–125). LLP 0036 treats Settings and setup as first-party apps rather than compositor-resident shell authority. LLP 0014 §Architecture requires the system keyboard to be compositor-integrated with zero IPC for touch delivery (lines 38–46), which conflicts with an ordinary out-of-process Exact producer unless the exact embedding boundary is explained.

   Making all settings/setup UI part of the always-resident privileged shell would also unnecessarily enlarge memory use and the trusted computing base.

   **Resolution criterion:** Add a per-surface disposition table naming:

   - Exact Native shell, ordinary Exact app, deliberate Expo canary, or Chromium;
   - process boundary and kernel ownership;
   - residency/freeze policy;
   - privilege and capability set;
   - crash containment and restart behavior;
   - boot/unlock/input criticality;
   - temporary bootstrap substitute.

   For the keyboard, explicitly choose in-compositor versus out-of-process. If separate, withdraw the zero-IPC claim and budget the hop. If embedded, define how malformed app state, Exact kernel faults, and reload are isolated from compositor failure. Define a minimal recovery shell independent of the full product stack.

5. **Material — The maturity and transition gates are far too early for a mobile system-shell commitment, and the reset is not wholly “below this layer.”**

   **Evidence:** LLP 0141 says the commitment hardens as Exact M0–M2 evidence lands and calls LLP 0137/0138 work “below this layer and unaffected” (§Decision 2—Guardrails, lines 133–137). Exact LLP 0332 shows:

   - M0 is principally the ABI/governance decision gate (lines 424–434);
   - M1 proves one production presenter (lines 436–479);
   - M2 proves a placement-neutral Hello World and local transport (lines 481–523);
   - M5 supplies distributable no-Hermes packaging and real performance gates (lines 726–775);
   - M6 supplies physical-mobile IME, accessibility, lifecycle, packaging, and security evidence (lines 777–815);
   - M8 is where breadth is completed and Exact Native may be promoted from incubator to a release lane (lines 870–899).

   Its current-state section also says Contract Native does not yet drive shared production presenters, lacks a no-Hermes build pipeline and complete native Acto surface, and lacks sufficient Android/Windows breadth (Exact LLP 0332 §2.2, lines 196–218).

   Accepted LLP 0138 is not entirely below the framework boundary: §Summary requires a host Rust slice plus bounded Hermes/Fabric integration (lines 24–32), and Workstream C expressly includes a Hermes/Fabric round trip or reproducible blocker (lines 470–518).

   **Resolution criterion:** Replace the M0–M2 hardening statement with an Expose adoption ladder tied to the capabilities actually required. Production-shell hardening should require, at minimum, producer-neutral presentation, the Expose renderer-host spike, mobile text/IME/accessibility/input/lifecycle evidence, no-JS packaging, crash/recovery behavior, security review, and representative shell verticals—roughly the evidence classes spread across Exact M1, M5, M6, and M8. Preserve LLP 0138’s Hermes/Fabric work unchanged as secondary-Expo evidence and explicitly forbid adding Exact implementation to the reset without an authorized successor Plan.

6. **Material — Exact supplies useful app-local semantics, but it does not satisfy Expose’s trusted agent and app-action commitments “for free.”**

   **Evidence:** LLP 0141 §Decision 1—Why says Exact gives the LLP 0023/0024/0069 substrate “for free” (lines 85–88). In contrast:

   - LLP 0023 §Core architecture makes the trusted Expose Introspection Service the canonical surface (lines 58–75); its §Privilege model and §Data minimization require signed roles, broker-issued leases, redaction, and suppression (lines 189–280); §Security treats app-provided semantic content as hostile (lines 378–389).
   - LLP 0069 says the compositor owns the authoritative semantic tree and it must remain synchronized with rendering (§Summary and §The semantic tree is the base layer, lines 23–40 and 108–155).
   - LLP 0024 prefers direct system APIs and signed app-declared actions over UI automation (§Principles and §Fulfillment ladder, lines 37–105), requires signed action manifests and authority metadata (§Signed declaration and §App action model, lines 163–206), and requires prepare/commit for high-stakes effects (§Prepared actions, lines 287–317).
   - LLP 0024 §Runtime neutrality expressly says Exact must not receive a uniquely privileged assistant lane (lines 318–331).

   The “Exact modules first” wording in LLP 0141 lines 65–70 similarly risks making a framework API, rather than an Expose service contract, the platform authority.

   **Resolution criterion:** Declare a language- and framework-neutral Expose service IDL/wire/capability contract as canonical. Exact, Expo, native, and UIKitCompat APIs are bindings over it. Exact may contribute app-scoped semantic fragments atomically with visual commits, but Expose remains authoritative for observed geometry, clipping, focus, protected-state redaction, provenance, and authorization. Exact’s agent API on production Expose must be a capability-brokered façade, not a bypass. Exact tooling must emit the same signed action/state-query manifests, authority metadata, acknowledgements, and prepare/commit protocol as other runtimes.

7. **Material — The new renderer host is a large untrusted boundary, while “cheaper and cleaner” is asserted without comparative evidence or portability ownership.**

   **Evidence:** LLP 0141 §Technical fit says an Exact opcode-to-Skia/Vulkan host is cheaper than Fabric/Yoga bring-up (lines 79–84), but Exact LLP 0331 §2.5 assigns the host responsibility for presentation, input, accessibility, text measurement, capabilities, and lifecycle (lines 248–257). Exact LLP 0332 §2.2 and M1 demonstrate that even reusing its existing Apple presenters requires significant extraction and conformance work (lines 196–218 and 436–479). Expose’s presenter is a new production host, not a small adapter.

   Open Question 2 asks only which repository owns the host (LLP 0141 lines 163–165). It omits protocol negotiation, malformed-opcode handling, resource exhaustion, shared-memory ownership, capability identity, and crash isolation. It also leaves cross-repository Exact code outside LLP 0140’s path-based portability enforcement, whose default-in scope is Expose library crates under `product/` (§Enforcement, lines 69–79).

   **Resolution criterion:** Before treating the cost claim as fact, run a time-boxed Expose host vertical proving text, input, focus, accessibility, semantic/action commits, lifecycle, and one motion transaction. Publish comparative work estimates for Exact-host and Fabric-host paths. Specify the presenter’s trust contract: protocol/feature negotiation, exhaustive validation, object/handle lifetime, quotas, queue bounds and backpressure, app identity, crash containment, fuzzing, ABI ownership, and security-response ownership. Extend LLP 0140’s ARM64/x86_64 and container-size/scale/resize checks to the relevant Exact artifacts regardless of repository.

8. **Material — The no-JS motion decision lacks a mandatory coverage and fallback bar.**

   **Evidence:** LLP 0141 §Decision 3 leaves the mapping and feature gating as future design work (lines 139–153). LLP 0008 only supports a narrow compositor property set and explicitly excludes ordinary per-frame relayout/rasterization (§Supported animatable properties, lines 102–115). Its remaining operative API and implementation plan are still Expo-specific (lines 133–155 and 227–253), and its open questions leave Reduce Motion and unsupported-feature policy unresolved (lines 255–265). Exact LLP 0331 §5.4 requires unsupported worklet features to fail closed in no-JS profiles.

   For ordinary apps, fail-closed feature gating can be acceptable. For a launcher, keyboard, lock screen, or notification shade, silently losing an essential interaction is not acceptable.

   **Resolution criterion:** Produce a versioned Exact-Motion-to-Expose mapping matrix with supported, projected, degraded, and rejected behavior. Identify mandatory shell interactions and prove launcher/home gestures, task switching, shade/quick-settings drag, keyboard show/hide and animated hit-testing, lock/incoming-call transitions, interruption, rotation/resize, app-runtime stall, and Reduce Motion. Every unsupported essential interaction needs a native fallback or must block that surface’s no-JS promotion.

9. **Minor — The boot/wake performance claim conflates cold initialization with warm resume.**

   **Evidence:** LLP 0141 §Decision 2 says every Hermes shell instance pays engine initialization and bundle parsing on the “boot/wake path” (lines 107–111). LLP 0016’s lifecycle model keeps processes resident but frozen; a warm wake does not ordinarily recreate the VM or parse the bundle.

   **Resolution criterion:** Separate cold boot, process restart, warm resume, first interaction, and steady-state residency. Measure PSS/private dirty memory, peak heap, aggregate system memory, time to first frame, time to first input, and functional parity—not RSS alone.

## 4. Suggestions (non-blocking improvements)

- Define “first-class” as a versioned conformance SLO: supported Expo/RN releases, native/config-plugin coverage, update cadence, accessibility/text/navigation/motion requirements, regression budget, and documented exclusions.

- Build one framework-neutral golden-trace corpus. Run the same scenarios through Contract Native, Contract-on-JS, React-through-Exact, and the selected Expo path; compare normalized visual transactions, pixels, semantic diffs, focus/input events, actions, lifecycle, and motion. This would test the kernel/protocol thesis far better than framework-specific smoke tests.

- Maintain both a pinned real-world Expo canary and a synthetic capability matrix. The real app catches ecosystem reality; the synthetic corpus localizes regressions.

- Preserve a minimal recovery shell capable of boot diagnostics, unlock/recovery, critical prompts, and safe restart without depending on the full Exact application stack.

- Measure the AI-authoring thesis rather than relying on intuition: representative build/edit tasks, verifier detection of seeded defects, repair-loop success, maintenance readability, and comparison with the React adapter.

- Replace “sharpening” with “supersedes the former Expo-primary framework choice,” and replace “for free” with “provides strong app-local primitives and architectural alignment.”

## 5. Open questions

1. Is Exact primary only for signed native/`.xpk` applications, with installed Chromium web apps remaining a separate first-class tier?
2. Which exact renderer/runtime/module architecture makes an existing Expo app run, and what pinned app corpus defines “unchanged”?
3. What is the canonical framework-neutral Expose service ABI, and which parity categories—security, lifecycle, accessibility, semantics, and app actions—may never lag between bindings?
4. What are the distinct execution profiles for Contract Native/no-JS, Contract-on-JS, React-through-Exact, Expo, and Chromium, and where do Ibex and Hermes sit in each?
5. For every shell surface, what process owns it, what is its privilege level and residency policy, and what is its crash/recovery fallback?
6. Is the system keyboard inside the compositor process or an external Exact producer? What latency, security, and failure-isolation contract follows?
7. Who owns the Expose Exact presenter, protocol compatibility, vulnerability response, and cross-repository CI?
8. How are visual transactions, semantic fragments, focus, motion, and action availability committed atomically into the compositor-authoritative state?
9. What Exact Native evidence changes the decision from working direction to product default, and what threshold reopens or reverses it?
10. Which compositor-motion features are mandatory per shell surface, and what happens when an Exact feature requires a gated-off worklet?
11. How do LLP 0140’s ISA, form-factor, container-metrics, and provenance checks cover Exact artifacts outside the Expose repository?
12. What evidence would cause Contract to stop being the flagship authoring layer while retaining the Exact kernel/protocol strategy?

## 6. Readiness verdict

NOT READY

### Orchestrator verification notes (round 1, outside verbatim body)

Spot-checked decisive claims; all verified: Exact RFC 0079 is a module-level adapter excluding RN UI; Exact LLP 0175/0180 make Ibex a Hermes-embedding runtime, not a second engine ("Not a second engine", 0180); LLP 0024 §Runtime neutrality "should not get a uniquely privileged assistant lane"; LLP 0138 Workstream C bounded Hermes/Fabric slice; LLP 0073 five-tier table Tier 1 "Exact-optimized Expo"; LLP 0014 Open Question 2 still asks Rust vs Expo/Exact. Verdict: NOT READY (concern 1 blocking, 2–8 material, 9 minor). Disposition: concerns 1–9 addressed in revision 2; see LLP 0141 revision note.
