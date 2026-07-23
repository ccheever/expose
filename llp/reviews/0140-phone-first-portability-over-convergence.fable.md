# Reviews of LLP 0140 — Claude (Fable) family

Review artifacts per LLP 0001 / llp-super-refine. Each round section preserves the received review verbatim; orchestrator notes appear outside the verbatim body.

## Round 1 — 2026-07-22

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose workflow agent, model `claude-fable-5`, reasoning effort `max`), spawned via the Workflow tool from a Claude Code session running the `llp-super-refine` skill (workflow run `wf_7f7f79db-222`, agent label `fable-review:llp-0140-r1`). A prior launch attempt (`wf_8ab4b535-c73`) failed to deliver the prompt (the subagent received the literal string "undefined", performed no review, and read nothing); it produced no review and is not counted.
- **Date:** 2026-07-22
- **Revision under review:** `llp/0140-phone-first-portability-over-convergence.principle.md` at commit `8c72f5ade94eda83a02c646bc437da13faae62df`, blob `17d230753dd138788b476c660b5a2a7e0997bdfa` (clean tree)
- **Redaction:** none — the reviewer read the repository directly; nothing left the local machine
- **Method:** fresh independent subagent given the LLP 0001 standard review questions and a required structure with an explicit READY / NOT READY verdict, instructed not to read `llp/reviews/`. The reviewer was not shown the round's other review.

### Verbatim review

# Review: LLP 0140 — Phone First, Portability Over Convergence (Principle, Draft)

**Revision identity verified.** `git rev-parse HEAD` = `8c72f5ade94eda83a02c646bc437da13faae62df`, working tree clean, and `git rev-parse HEAD:llp/0140-phone-first-portability-over-convergence.principle.md` = `17d230753dd138788b476c660b5a2a7e0997bdfa`. Both match the stated review identity. Reviewed against the actual tree at this commit; `llp/reviews/` was not read.

---

## 1. Overall assessment

This is a good document making the right call, and it is unusually honest about what it is: three sentences of direction plus six guardrails, with everything else scoped as anti-commitment. The core decision — desktop arrives by booting Expose on desktop hardware (portability), not by phone-drives-a-monitor (convergence), and neither happens until after the LLP 0138 window — is correctly argued from evidence the repo itself supplies. The single strongest argument is one the project has paid for in blood: the current schedule-driving blocker is D3, per-device vendor display bring-up (`docs/current-state.md:31-47`, the RM69260 video-kickoff saga), and convergence-first would multiply exactly that class of work (USB-C DP alt-mode per phone, LLP 0099:222) while portability-first sidesteps it. The document's factual claims about the codebase and sibling LLPs check out almost entirely (verified below), it does not conflict with the Accepted authorities (LLP 0137, 0138), and it explicitly manages its one real tension (LLP 0004 §2).

The weaknesses are concentrated in the guardrails — the part the document itself calls "the operative content." Three problems: the guardrails have no enforcement story in a repo whose accepted plan prizes mechanically checkable obligations over exhortation; guardrail 6 is worded absolutely enough to forbid things the project legitimately does (build-time backend selection, device-layer compile-time tuning); and the guardrail set omits at least one invariant (per-display scale/density) that belongs to precisely the cheap-now/expensive-to-retrofit class the document exists to capture. All three have small, crisp fixes. One revision away from ready.

## 2. Strengths

- **The decisive argument is evidence-backed, not aesthetic.** §Definitions (lines 22-25) grounds the portability/convergence split in the dependency difference: convergence needs per-phone DP alt-mode bring-up, "the same class of vendor-specific display work that is currently our hardest problem (the D3 gate)." This is verifiably true: LLP 0099:222 already classified DP alt-mode as "hard" and per-device, and the live program state (`docs/current-state.md:37-47`) shows months spent on exactly this class of work for the phone's *own* panel. The shared-engineering observation (window management, pointer input, lifecycle relaxation are common to both paths) is also correct per LLP 0099's difficulty assessment, and it is what makes "convergence later, on top of desktop mode" coherent rather than a dodge.

- **The load-bearing architecture claims are true against the tree.** I verified each §Why-the-architecture bullet (lines 27-37):
  - Mainline/glibc/systemd/DRM/Mesa: LLP 0002:64-123, LLP 0016:123, 203-208, LLP 0039:90-137. The parenthetical about LLP 0137 being a bootstrap exception that "does not change the destination" is exactly LLP 0137's own summary ("Mainline Linux ... remain the destination," LLP 0137:30) and matches the authority notes stamped onto LLP 0002:11-18 and LLP 0039:10-15.
  - Compositor RFCs contain no portrait/single-display assumption: verified by search over LLP 0007/0008 — the only hit is a bandwidth example (LLP 0007:213). The claim is carefully scoped to "the compositor RFCs today," which is the honest scope.
  - `product/input` unified vocabulary: verified at `product/input/src/lib.rs:11-49` (`Key`, `PointerPhase`); the crate's own doc comment cites the shared logical input boundary. (Precision caveat in Concerns C5.)
  - Host slice runs headless on x86 CI with `backend-window` as the planned real-display target: verified — `.github/workflows/check.yml:12` (`ubuntu-24.04` hosted runner, x86_64) runs `./dev check`, which runs `cargo test --workspace` (`dev:229-238`) over the root workspace (`Cargo.toml:5-15`); `product/backend-window/src/lib.rs:1-16` is exactly the described stub. The "desktop door and development-velocity path are the same door" observation is the best original insight in the document — it converts desktop optionality from speculation into a byproduct of LLP 0138 Workstream C work that is already Must-scoped (LLP 0138:470-482).

- **Guardrails 3, 4, and 5 restate or cheaply generalize decisions already made, which is what makes the "costs little today" claim credible.** Guardrail 3's declared-budget lifecycle matches LLP 0016:131-139 (power budgets, no wakelocks) and LLP 0017:50-66 (declared background modes); its "same API, different budgets" framing is a genuinely better articulation than LLP 0099:140-149's ad-hoc "desktop background state," and the trap it names (desktop-lenient execution teaching developers to ship phone-broken apps) is a real, non-obvious failure mode. Guardrail 5's immutable-base/A-B/sandbox posture is verified as the existing direction (LLP 0066:23-33, LLP 0068:15-25, LLP 0045:12-27). Guardrail 4 matches LLP 0059's backend-trait model (LLP 0059:274-284) and closes a real gap in it (0059 never specifies the "not present" story).

- **Non-goals are the right set and correctly cited.** "Becoming a Linux distribution" (line 54) correctly preserves LLP 0004 §2's "Linux desktop compatibility is not a goal" (LLP 0004:48) while correctly reclassifying `xdg-shell` as a possible *feature* rather than an identity — the Proton analogy is apt and clarifying. "x86 app emulation" matches LLP 0099:229. The Mac paragraph is appropriately hedged ("opportunistic tier-3," revisited only after generic-PC works) and its technical premise (Asahi is plausible *because* of the Vulkan/DRM/Mesa bet) is sound.

- **The LLP 0004 tension is handled head-on rather than papered over.** §Relationship to LLP 0004 (lines 67-69) is the correct move for a Principle that touches another Principle: it changes "which devices may someday be on the list," not the optimize-for-our-hardware philosophy, and names guardrail 6 as the mechanism. The N-CLEAR comparison is apt.

- **Sequencing adds no work to the reset window and defers correctly.** Line 58's "no schedule commitment" and line 62's "no new hardware targets" keep this compatible with LLP 0138's WIP limit and paused-work rules (LLP 0138:257-277). The trigger structure (line 63) is well-designed: its second disjunct ("explicit decision that the product layer needs a bootable non-phone display target") covers the LLP 0137/0138 host-pivot world where D6 never lands, so the principle stays coherent across both reset outcomes.

- **Cross-referencing was done in the same commit:** LLP 0099 now carries a dated note deferring convergence to post-desktop-mode and pointing at LLP 0140 §Guardrails (LLP 0099:10), and lists 0140 in Related. This is the LLP 0000 living-document discipline done right.

## 3. Concerns

**C1 (material) — The guardrails have no enforcement mechanism, in a repo whose own accepted plan treats unenforced obligations as a failure mode.**
Evidence: lines 39-48 present six invariants that "bind current work," but nothing says how conformance is observed. Contrast LLP 0138, which pre-registers its outcome record precisely so an obligation is "mechanically checkable rather than exhortative" (LLP 0138:734-740), and the existing `./dev check` spine (LLP 0138:524-539). Guardrails that are asserted but never exercised rot: guardrail 1 will silently break the first time a native module or product crate grows an arch-conditional path; guardrail 2 will silently break because no fixture ever renders two displays or a landscape/non-phone aspect. Several checks are nearly free *right now*: (a) add `cargo check --workspace --target aarch64-unknown-linux-gnu` alongside the existing x86 CI build (guardrail 1 — today `product/` has zero `target_arch` conditionals, verified by grep, so this locks in a currently-true property); (b) add a two-display and a landscape/non-1.0-scale scenario to the golden fixture corpus the moment the scene format grows display parameters (guardrail 2 — the fixture corpus is brand new, so this is cheapest now); (c) a `./dev check` lint denying `cfg(target_arch)`/form-factor cfg flags in `product/` (guardrails 1 and 6).
Resolution criterion: the document gains a short "Enforcement" subsection that, for each guardrail, either names a mechanical check (existing or to-be-added, with owner/timing) or explicitly records that the guardrail is review-enforced only and why. It need not implement the checks; it must not leave enforcement unaddressed.

**C2 (material) — Guardrail 6's absolute sentence forbids legitimate and already-planned practice, and as written rubs against LLP 0004 §1/§2.**
Evidence: line 48, "Nothing should compile-time-branch on 'is a phone.'" Read literally this forbids: cargo features selecting which backends ship in an image (a phone image has no reason to compile `backend-window`; the host binary today hard-wires `HeadlessBackend` — `product/expose-host/src/main.rs:9`); per-SoC kernel config fragments and device-package build-time specialization, which LLP 0059:288-296 recommends and §Relationship-to-0004 (line 69) itself endorses ("tuning lives in device support packages"); and any future compile-time performance specialization that LLP 0004 §1 ("no unnecessary abstraction layers," "prefer the direct path") would demand if a runtime branch on a hot path ever measured as a cost. The *intent* — interaction mode and form-factor policy are runtime inputs, and product-layer behavior must not fork at build time — is right and consistent with LLP 0063's runtime interaction-mode design (LLP 0063:60-87). The wording is not.
Resolution criterion: guardrail 6 is rescoped to distinguish (a) policy/behavior above the device layer: must branch on runtime signals, never build flags, from (b) code inclusion and device-layer tuning: build-time selection of backends/features/configs is permitted provided the selected components implement the same product interfaces and consume the same runtime policy vocabulary (which is exactly LLP 0138's portability contract, LLP 0138:514-522).

**C3 (material) — Guardrail 2 omits per-display scale/density, which is squarely in the cheap-now/expensive-to-retrofit class the document exists to capture.**
Evidence: line 44 forbids assuming "exactly one display, portrait orientation, or that surfaces are always maximized" — but says nothing about scale factor. Phones run at ~2.5-3x device-pixel ratio on one panel; a desktop session means heterogeneous per-display scales, including fractional ones. Baked-in single-global-scale assumptions are a notorious retrofit disaster in exactly the ecosystems this document studies (Wayland's fractional-scaling history), and the risk is live: the new scene/input code operates in "logical pixels" (`product/input/src/lib.rs:44`) with no scale concept yet, so the assumption is about to harden by default. The fix costs one clause now.
Resolution criterion: guardrail 2 adds "no code path may assume a single global scale factor; scale is per-display" (or equivalent), ideally paired with the C1 fixture.

**C4 (minor) — Optimism calibration on two claims: "convergence comes later, mostly for free," and "a desktop support package is mostly null backends."**
Evidence: line 17 and §Sequencing line 64 reduce post-desktop convergence to "per-phone DP alt-mode bring-up plus dock ergonomics," but LLP 0099's own inventory includes convergence-specific work that is neither: audio-routing policy across display outputs (LLP 0099:153-158), per-display window-state persistence (160-166), sustained-thermal policy on phone SoCs (177), and the undock lifecycle transition (146). Similarly, line 35's "mostly null backends" underplays that a desktop package needs a real keystore backend (TPM vs QTEE), real audio routing, and a laptop power-management story (the document's own open question 2 concedes this). The deferral posture doesn't depend on these claims, so the fix is wording, but a Principle should not seed future planning with a rosier inventory than the research it cites.
Resolution criterion: soften to "the hardest shared engineering is already done" framing and name the convergence-specific remainder (audio, persistence, thermals, undock) in one sentence; replace "mostly null backends" with "several backends are null (modem, haptics), others map to desktop equivalents (keystore, audio, power)."

**C5 (minor) — The input claim is slightly ahead of the code.**
Evidence: line 34 says the vocabulary covers "mouse and touch"; the code says "mouse and (later) touch" (`product/input/src/lib.rs:35`), and `PointerEvent` (lib.rs:43-49) has no pointer/device id, so multi-touch will require a (small, additive) vocabulary change. The separation claim is true in design; "covering ... touch" is aspiration stated as fact — worth precision in a document whose job is to keep claims and code honest.
Resolution criterion: reword to "designed to cover both; touch feeds the same boundary when a phone backend lands," or add pointer identity now.

**C6 (minor) — Metadata gaps.**
Evidence: the Related field (line 8) omits LLP 0138 even though the Summary (line 16) and §Sequencing bind to it normatively, and omits 0007/0008 (cited at lines 33, 54, 73) and 0016. `Systems` uses "Hardware Abstraction" where the corpus vocabulary is "Hardware" (LLP 0059:5); LLP 0000's Systems guidance says keep the vocabulary consistent.
Resolution criterion: Related includes at least LLP 0138, 0007, 0008; Systems term reconciled either way.

**C7 (minor) — Reset-window admissibility and the trigger's decision mechanism are left implicit.**
Evidence: LLP 0138's paused-work list includes "do not create new speculative feature RFCs" (LLP 0138:265-270). This document is a Principle that constrains rather than expands, and line 58 disclaims added work — I judge it admissible — but the document should say so in one sentence rather than leaving the first reader to adjudicate. Relatedly, §Sequencing's trigger ("an explicit decision that the product layer needs a bootable non-phone display target," line 63) names no artifact or owner; repo culture would make this an owner-accepted LLP Decision.
Resolution criterion: one sentence situating the document under LLP 0138's constraints (binds design, adds no workstream), and the trigger names its artifact ("an Accepted Decision") per the house process.

**C8 (minor) — Two citation nits.**
(a) Guardrail 5 (line 47) credits "LLP 0090's first-class terminal"; the first-class-terminal decision actually lives in LLP 0002:170-172 and LLP 0004 §4 — LLP 0090 presumes it. (b) Open question 1 (line 73) says the `xdg-shell` question is "Carried from LLP 0007/0099"; LLP 0007 defines the Wayland-compatible fallback path (LLP 0007:203, 261) but does not itself pose the desktop `xdg-shell` question — LLP 0099:235-242 does.
Resolution criterion: cite 0002/0004 for the terminal; cite 0099 (with 0007 as the protocol-substrate context) for the Wayland question.

**No conflicts found with Accepted authority.** LLP 0137: the document's mainline-destination parenthetical matches 0137's own summary exactly. LLP 0138: no added workstreams, no hardware targets, `backend-window` is already Must scope. LLP 0016 (Active): the lifecycle reframing (policy-not-axiom) preserves 0016's operative content (default suspended, no wakelocks, budgets) — it changes the *justification's scope*, not the phone behavior, and 0016 remains correct as written for phones. LLP 0004 is handled explicitly; LLP 0017/0059/0063/0090/0099 are Drafts and are extended, not contradicted (0099 was updated in the same commit).

## 4. Suggestions (non-blocking)

1. **Fold enforcement into the fixture corpus, not just CI flags.** The most durable form of guardrails 2 and 4 is scenario fixtures: a two-display scene, a landscape scene, a fractional-scale scene, and a "no modem/battery/GPS present" semantic/capability fixture. LLP 0138's portability contract already requires the same fixtures to run against host and phone backends — guardrail conformance can ride that exact mechanism for free.
2. **Rank the QEMU/x86_64 VM as the first "desktop device."** §Sequencing lists the VM image alongside the reference box; make it explicitly first. It proves guardrail 4 (capability absence) and the 0059 `device.toml`-for-a-non-phone story at zero hardware and zero maintenance cost, before any mini PC is bought.
3. **Add an arch dimension to derived-artifact caching now.** Guardrail 1 covers `.xpk` multi-arch packaging, but the adjacent trap is the derived-artifact/AOT cache (LLP 0032) and shared package store (LLP 0067): if cache keys harden without a target-arch component, retrofit is a migration. One sentence in guardrail 1 closes it.
4. **State the desktop tier's maintenance economics at trigger time.** LLP 0059:352-361 prices Reference/Supported devices at 0.1-0.5 FTE each, perpetual. "One mini PC and one laptop" is roughly two more Supported-class targets; the trigger-time plan should carry that number so the decision is made with 0059's cost model in view.
5. **Name the relationship to LLP 0022 (cross-device continuity).** If Expose desktop exists, phone-desktop continuity becomes the actual product story that convergence was reaching for; one Related-line and one sentence would connect the two documents.
6. **Add "single-user" to the non-goals.** Desktop-class hardware conventionally implies multi-user; LLP 0099:231 already scoped convergence to single-user. Saying it here keeps the desktop tier's scope honest.
7. **Clarify "never a separate shell" (guardrail 2).** SteamOS's sin is a separate *session/environment*; Expose desktop will legitimately have different shell *surfaces* (taskbar vs launcher, per LLP 0099:90-98). Word it as "one compositor, one session, one process — shell surfaces may vary by mode."
8. **Non-standard idea — make the desktop tier self-dogfooding from day one.** The first consumer of Expose-on-a-mini-PC need not be a consumer at all: the project's own bench/lab wants kiosk-style dashboards and build monitors (the fleet has Minisforum-class boxes already). "Expose runs our own bench displays" gives the desktop tier a real, internal user the day it boots, which is the same first-party-dogfood discipline LLP 0004 §7 mandates for apps.

## 5. Open questions

The document's four open questions are good. I would add:

1. What is the enforcement mechanism per guardrail, and which guardrails become fixtures in the shared host/phone corpus? (C1.)
2. What is the per-display scale/density model, and when does the scene format grow display parameters? (C3.)
3. Is there a desktop *product* hypothesis beyond optionality and dev velocity — who is the first user of a booted desktop Expose (bench appliance? developer workstation? the LLP 0090 Studio-with-keyboard story)? The Chrome analogy asserts one product; the document never says who wants the second form factor first.
4. Is the desktop tier single-user forever, or does desktop hardware reopen multi-user? (Suggestion 6.)
5. Are derived-artifact/AOT caches (LLP 0032/0067) keyed by target architecture? (Suggestion 3.)
6. When the trigger fires, does the desktop bring-up plan live as a revision of LLP 0059 (its spec table is named at line 63) or as a new Plan — and does LLP 0059's phone-shaped device-package structure (firmware extraction, DT overlays) get a parallel x86/UEFI shape?

## 6. Readiness verdict

**NOT READY** — but narrowly, and for fixable reasons. The direction is right, the argument is sound, the factual claims verify against the tree, and there is no conflict with Accepted authority. What blocks readiness is that the guardrails — the self-declared operative content — are not yet precise enough to bind work safely: C1 (no enforcement story), C2 (guardrail 6 as worded forbids legitimate practice and frictions with LLP 0004), and C3 (missing scale/density invariant of exactly the class the document exists to catch). All three are small edits plus one short new subsection; C4-C8 are wording, metadata, and citation polish, clearly non-blocking. With C1-C3 resolved, this should move to Accepted/Active as written — it is one revision away.


### Orchestrator verification notes (round 1)

Spot-checked the review's decisive factual claims against the tree at `8c72f5a`; all verified: `product/input/src/lib.rs:35` reads "mouse and (later) touch" and `:45` "logical pixels"; `grep -rn target_arch product/` returns nothing; `product/expose-host/src/main.rs:9` hard-wires `HeadlessBackend`; LLP 0138:269 contains the "no new speculative feature RFCs" paused-work rule; LLP 0059:356-361 contains the cited FTE cost table; LLP 0022/0032/0067 exist under the cited titles. Verdict recorded: **NOT READY** (material: C1 enforcement, C2 guardrail-6 scope, C3 scale/density; C4–C8 minor). Disposition: all of C1–C8 addressed in revision 2 of the document; suggestions 1–8 adopted except where noted in the document itself.

## Round 2 — 2026-07-22

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose workflow agent, model `claude-fable-5`, reasoning effort `max`), spawned via the Workflow tool from a Claude Code session running the `llp-super-refine` skill (workflow run `wf_e0788627-e01`, agent label `fable-review:llp-0140-r2`)
- **Date:** 2026-07-22
- **Revision under review:** `llp/0140-phone-first-portability-over-convergence.principle.md` at commit `6785df966f530a3d5e3f3d33fe70f6e9bf05ce5a`, blob `a4526975d60cdb0622c396c555cc22b2ca23cda4` (clean tree; revision 2)
- **Redaction:** none — the reviewer read the repository directly; nothing left the local machine
- **Method:** as round 1 (fresh subagent, LLP 0001 standard questions, READY/NOT READY structure, `llp/reviews/` excluded, other review not shown), with an added note that the target is revision 2 and prior external reviews must not be reconstructed.

### Verbatim review

# Review: LLP 0140 — Phone First, Portability Over Convergence (revision 2)

**Revision identity: VERIFIED.** `HEAD` = `6785df966f530a3d5e3f3d33fe70f6e9bf05ce5a`, working tree clean (`git status --porcelain` empty), and `git ls-tree HEAD` shows the target file at blob `a4526975d60cdb0622c396c555cc22b2ca23cda4`. This review covers exactly that revision. I did not read anything under `llp/reviews/`.

Documents read: the full target; LLP 0000, 0001; LLP 0002, 0004, 0006, 0007 (design sections), 0009, 0016, 0017, 0032, 0039 (summary), 0045, 0059, 0063, 0068 (topology sections), 0090, 0099, 0137 (summary, context, outcome table, and targeted sections), 0138 (full), 0139 (existence/status only); plus `docs/current-state.md`, the root `Cargo.toml`, all `product/*/Cargo.toml`, `product/input/src/lib.rs`, `product/scene/src/lib.rs`, `product/scene/src/backend.rs`, `product/semantics/src/lib.rs` (headers), `.github/workflows/check.yml`, and `./dev`.

---

## 1. Overall assessment

This is a good document making the right call, and revision 2 is close to done. The core position — phone-only execution now; a small set of cheap, enforced invariants that keep the codebase honest about a future native-desktop door; convergence (LLP 0099's dock mode) deferred until a native desktop presentation mode exists — is correctly argued and correctly scoped for a Principle. The ordering argument is the strongest part: portability and convergence share their hardest engineering (desktop window management, pointer-first input, lifecycle relaxation, per-display scale), and convergence *additionally* requires per-phone display-out bring-up, which is exactly the class of work (the D3 gate, `docs/current-state.md:34-47`) currently blocking the project. Building the shared core on hardware where drivers already work, and only then adding the phone-specific display-out residue, is the right dependency order.

What distinguishes this revision is discipline about claims. I verified roughly twenty load-bearing factual assertions about the codebase and other LLPs against the tree; essentially all hold (details in §2). The document consistently refuses to price what it hasn't measured ("this document deliberately prices neither; it only fixes the *order*", §Definitions), states enforcement per guardrail, and includes a cost rule that makes the phone-wins tiebreak auditable rather than silent.

The residual defects are small but real: one coherence problem where Guardrail 2's binding sentence, read literally, is violated by the already-authorized single-output host work the document elsewhere protects; and a handful of minor phrasing/enforcement-mechanism gaps. One targeted edit plus optional minors would make this READY.

## 2. Strengths

**The decision is right and the argument is honest about what it rests on.** §Definitions correctly separates portability from convergence and identifies the shared-hard-engineering structure; it also concedes the strongest counterpoint (LLP 0099's wireless-display fallback exists — verified, LLP 0099:75, 222) rather than hiding it. The claim that wired convergence requires per-phone DP alt-mode work matches LLP 0099's own "What's hard" assessment (0099:222) and the live D3 blocker (`docs/current-state.md:39-47`).

**Factual claims about the tree check out.** Spot-checks, all confirmed:
- `product/` has zero arch conditionals — `grep` for `cfg(target_arch`/`target_os` across `product/` returns nothing (G1's "currently-true properties" claim, line 61).
- `RenderBackend::render` has no output identity — `product/scene/src/backend.rs:38-44` (`fn render(&mut self, scene, width, height) -> Frame`).
- The input crate is a single-pointer scaffold using one logical vocabulary with touch "later" — `product/input/src/lib.rs:35` ("Pointer phase covers mouse and (later) touch with the same vocabulary"); the quoted word "later" is genuinely the crate's own.
- The host slice runs headless on x86 CI — `.github/workflows/check.yml` (ubuntu-24.04, `./dev check` → `cargo test --workspace`); `backend-window` exists as a stub in the workspace and is LLP 0138 Workstream C Must scope (0138:478-482; `docs/current-state.md:62-68`).
- LLP 0137's framing — "Mainline Linux … remain the destination" (0137:30-32); D6 pre-Bar-A excluding GPU/touch/Wi-Fi/telephony/power (0137:1360-1368); LLP 0138's "do not imply a Supported or commercial phone launch from D6 evidence" (0138:276) — all quoted accurately in §Sequencing's trigger paragraph (line 93).
- LLP 0032's derived-artifact keys carry device class *and* CPU architecture (0032:154-162), so "multi-arch is a cache dimension" is exactly right; LLP 0009 open question 4 is indeed the native-module ABI-metadata question (0009:345).
- LLP 0006's premise is explicitly 400+ ppi mobile panels (0006:27, 41, 126) — the low-DPI invalidation claim is correct.
- LLP 0068 deliberately keeps update topology open (classical A/B v1, Virtual A/B evaluation, btrfs longer-horizon — 0068:98-112), matching G5's semantics/mechanism split.
- LLP 0059's Supported-tier economics (~0.1–0.2 FTE perpetual, 0059:358) and its ARM64/Vulkan-1.1 minimum spec (0059:500-509) are cited accurately; the backend traits and `device.toml` are indeed unimplemented (no `devices/` directory, no trait code in the tree), so "intended seam, not implemented architecture" (line 42) is honest.
- LLP 0063's interaction mode is self-described as "a coarse power/coalescing hint, not the sole authority" with arbitration deferred to LLP 0072 (0063:19, 62) — G6's characterization is exact.

**Enforcement realism (§Enforcement, lines 57-68).** Each guardrail states how conformance is observed, and the two mechanical checks are genuinely minutes: the workspace has zero external dependencies (all seven `product/*/Cargo.toml` files depend only on sibling crates), so `cargo check --target aarch64-unknown-linux-gnu` will pass today with nothing but a `rustup target add`. "Guardrails that are asserted but never exercised rot" is the right instinct, and the fixture-triggered activation for G2/G3/G4 avoids speculative test scaffolding.

**The cost rule (line 72) is an unusually good mechanism.** Phone-wins-with-a-dated-exception-ledger converts LLP 0004 §1's measured-direct-path principle into an auditable process, and "the desktop trigger inherits an honest debt list" is exactly what a trigger-time Decision needs. The CI time-budget cap closes the "portability checks slow the phone lane" failure mode preemptively.

**Authority hygiene is careful and mostly correct.** The authority-context paragraph (line 25) ranks Active/Accepted/Draft explicitly; §Standing under LLP 0138 (line 99) correctly claims the document adds no workstream/hardware/milestone and marks its only concrete work severable; §Relationship to LLP 0004 (line 103) resolves the "optimize for our hardware" tension via G6 plus the cost rule rather than hand-waving. G3's treatment of Active LLP 0016 — refine without amending, phone behavior unchanged, explicit default-no on the one future amendment that would matter, with the developer-incentive rationale ("teaches developers to ship apps that feel broken on phones") — is the best paragraph in the document. The timing is also defensible rather than opportunistic: LLP 0138 days 4–7 define the product/backend seam (0138:697-706), so the cheap-now moment for these invariants is *during* the reset, not after.

**The witness ladder (§Sequencing, lines 83-95) is well-constructed.** "Architecture witnesses, none a product commitment," strictly increasing cost, an Accepted-Decision trigger for rung 4 that explicitly rejects "D6 achieved" as sufficient (accurate to 0137/0138 as verified above), and a bench-dogfood first-user candidate (Minisforum-class boxes the lab actually owns, per `docs/build-infrastructure.md`) that keeps the product hypothesis honest.

**Bidirectional linking is already done:** LLP 0099 carries a dated 2026-07-22 note deferring to LLP 0140 and lists it in Related (0099:8-10).

## 3. Concerns

**C1 — MATERIAL (coherence): Guardrail 2's binding sentence, read literally, is violated by the authorized work this document protects.**
G2 (line 50) says "**no new code path** may assume exactly one display, one global scale factor, portrait orientation, or maximized-only surfaces." But the currently-authorized, Must-scope Workstream C work (0138:478-482) is precisely new code that assumes one display: `RenderBackend::render(scene, width, height)` has one implicit output (`product/scene/src/backend.rs:38-44`), `InputRouter::route` operates in a single global coordinate space (`product/input/src/lib.rs:91-111`), and the next authorized increment is "a real host window in `backend-window`" (`docs/current-state.md:67-68`) — a single-output presentation path. The document *knows* the current state ("single-display framing is real today… multi-output is a new requirement this principle registers", line 40), and §Enforcement's G2 entry implicitly concedes the grading ("fixtures, when the scene format grows display parameters… Until then, review-enforced", line 62). But "review-enforced" means the guardrail text *is* the review standard, and the text as written is the strict version. The day this Principle goes Active, every increment of the protected host slice either violates G2 or reviewers must silently apply a laxer standard than the text — both outcomes corrode the document's own "guardrails that are asserted but never exercised rot" ethic.
*Resolution criterion:* reword G2's ban to bind **interface and data-model shape** rather than every code path — e.g., "product interfaces, the scene/transaction format, and package formats may not encode a singleton output, a single global scale, portrait orientation, or maximized-only surfaces as structural assumptions; single-output *implementations* remain fine until the multi-output fixtures activate" — so the guardrail text and §Enforcement's grading agree.

**C2 — MINOR (enforcement gap): the G1/G6 cfg lint has no stated exception mechanism, but the cost rule guarantees exceptions will exist.**
A performance-first OS (LLP 0004 §1) will almost certainly want `cfg(target_arch)` in product code eventually — SIMD intrinsics in a software rasterizer or blend path is the obvious case. The cost rule (line 72) anticipates recorded, dated exceptions, but the lint as specified (lines 61, 65) is a flat deny with no mechanical escape, so the first legitimate exception either breaks CI or gets an ad-hoc bypass.
*Resolution criterion:* name the escape in §Enforcement — e.g., an annotated allow that must carry an `@ref` to this document's exception list, so the lint and the debt ledger stay mechanically linked.

**C3 — MINOR (accuracy of authority phrasing): "affirmed as Active direction in LLP 0016" overstates.**
Line 38 describes mainline-not-AOSP as "affirmed as Active direction in LLP 0016." LLP 0016 is an Active *document*, but under its own semantics (0016:33-35) the kernel-foundation entry is a "**Current working direction** from LLP 0002" (0016:121-123), explicitly distinguished from "Accepted decision." The target's own authority-context paragraph is careful about exactly this distinction elsewhere, which makes the slip conspicuous.
*Resolution criterion:* rephrase to "a working direction recorded in Active LLP 0016" or equivalent.

**C4 — MINOR (misreadable status claim): G5's "Active LLP 0016 and LLP 0045 define *distinct* trust paths."**
LLP 0045 is Draft. The sentence (line 53) invites reading "Active" as covering both, and LLP 0045 is absent from the authority-context status list (line 25), so a reader has no correction nearby.
*Resolution criterion:* rephrase ("Active LLP 0016, together with LLP 0045 (Draft), …") and/or add 0045 to the authority-context list.

**C5 — MINOR (unacknowledged design reversal): G3 overrides LLP 0099's proposed desktop lifecycle resolution without naming it.**
LLP 0099's proposed resolution was that minimized-to-taskbar apps enter a not-frozen "desktop background" state (0099:140-149). G3 (line 51) takes the opposite default — non-visible means suspended, ambient execution only via declared classes, desktop blanket relaxation default-no. I think G3 is the *better* design (declared classes can cover Slack/music/downloads without a blanket entitlement), and 0099 is a Draft thought-experiment, so the stakes are low. But 0099's deferral note only says its "cheap-now guardrails are absorbed and extended" — it does not flag that its lifecycle proposal is superseded, leaving two in-tree documents proposing opposite defaults with no cross-reference on the disagreement.
*Resolution criterion:* one sentence, in either document, acknowledging that LLP 0140 G3 supersedes 0099's "desktop background state" sketch.

## 4. Suggestions (non-blocking)

1. **Upgrade the aarch64 CI lane from `cargo check` to `cargo test`.** GitHub's arm64 hosted runners (`ubuntu-24.04-arm`) — or the lab's existing aarch64 Hetzner builders — make a native test lane nearly as cheap as the check lane, and the zero-dependency workspace guarantees it passes today. This turns rung 1 into a genuine two-ISA *behavioral* witness (compile-only checks can't catch, e.g., float-behavior or endian-shaped bugs) years before rung 3. While doing so, state explicitly that golden hashes are per-backend identities (LLP 0138's own contract, 0138:483-486) and that cross-ISA hash equality is *not* claimed — this preempts a likely future confusion in the fixture corpus.
2. **Cite LLP 0059's GPU portability rule as the GPU analog of G1.** "Code to Vulkan 1.1 core, never assume Adreno-specific extensions, test with lavapipe" (0059:69, 478) is the same class of above-the-device-layer invariant this document fixes for ISA and display, it's already written down, and a desktop tier stresses the envelope from the other end (discrete GPUs, IMR vs TBDR). One sentence in §Why or G1 closes the gap without adding a guardrail.
3. **Add a page-size-neutrality note.** The Mac non-goal (line 79) floats Asahi as plausible; Apple Silicon Linux runs 16K pages, a known trap for allocators and Chromium-class dependencies that silently assume 4K. "No hardcoded page-size assumptions above the device layer" is exactly the cheap-now/expensive-later kind of invariant this document exists to record.
4. **Connect §Standing to LLP 0138 Workstream F.** If the product-channel Decision (due 2026-08-19) selects option 1 — a host/developer-preview artifact (0138:641-644) — then rung 2 of the ladder *is* the first public artifact. That's compatible with this document, but one sentence saying "a host developer artifact under Workstream F does not constitute rung 4 and does not trigger the desktop-tier Decision" would prevent a future ambiguity about whether the ladder was skipped.
5. **G6 SDK clarification.** The guardrail bans collapsed form-factor enums in *product and policy* code, which is right; but say whether the public SDK will ever expose a blessed coarse idiom to apps (the iOS `userInterfaceIdiom` precedent) or whether apps also get only independent context facts plus container metrics. That choice shapes the app/window contract this document registers as deferred work, and it's currently unaddressed.
6. **Novel, cheap G2 down-payment:** when the transaction format next changes, add a *degenerate* two-output fixture that renders one scene as two disjoint surface sets through two calls of the existing single-output backend. Zero new backend code, but it forces surface-to-output assignment to exist in the fixture vocabulary early and gives G2's "review-enforced" period one concrete artifact. Relatedly, rung 3's QEMU/virtio target is also the natural first *real* multi-output vehicle (virtio-gpu multi-head) — worth one clause in the ladder so G2's fixture trigger and rung 3 are explicitly the same event.

## 5. Open questions

The document's own eight open questions are well-chosen (the product-hypothesis question OQ1 and the "what must 'one OS' share" question OQ2 are the right top two). Beyond them:

1. **Low-DPI text scope decision:** when a desktop tier activates, is the first supported display class allowed to be high-DPI-only (sidestepping LLP 0006's premise for a while — a real scoping lever), or does the tier commit to ordinary 90–110 ppi monitors and therefore to hinting/AA work up front? The deferred-work list registers low-DPI rendering but not this cheaper intermediate option.
2. **Cross-ISA behavioral-equivalence policy beyond pixels:** per-backend golden hashes are the contract, but are semantics-tree dumps and metrics schemas required to be ISA-invariant? (They should be; saying so is free now.)
3. **Where do activated portability fixtures run?** When G2/G4 fixtures exist, do they sit inside the phone lane's merge gate under the cost rule's CI budget, or in a separate portability lane that can lag? The cost rule's eviction clause implies the answer but doesn't name the destination.
4. **Who arbitrates "essential" for G7?** "Everything essential is reachable via touch alone and keyboard+pointer alone" needs an owner and a definition source (presumably the semantics tree's action inventory) once fixtures can assert reachability.

## 6. Readiness verdict

**NOT READY** — one material concern (C1: Guardrail 2's binding text contradicts the authorized single-output host work and its own enforcement grading) must be resolved; it is a one-to-two-sentence rewording, not a design change. Concerns C2–C5 are minor and could be batched into the same edit. Everything in §4 and §5 is explicitly non-blocking polish. With C1 fixed, I would call this READY: the principle is the right call, the argument is sound, the guardrails (as intended, and as C1 would make them read) are the right set at honest cost, the non-goals are correct, no conflict with Accepted/Active authority goes unacknowledged, and the document's factual claims about the codebase and the LLP corpus are — unusually for a document of this scope — true.

### Orchestrator verification notes (round 2)

Spot-checked decisive claims at `6785df9`: LLP 0016:121-123 does say "Current working direction" for the kernel-foundation entry (C3 correct); LLP 0045 is Draft (C4 correct); LLP 0099:140-149 proposes the not-frozen "desktop background" state G3 rejects (C5 correct); the single-output shape of `RenderBackend::render` and the authorized `backend-window` increment (C1's evidence) were verified in round 1 and unchanged. Verdict recorded: **NOT READY** (material: C1 guardrail-2 text vs authorized single-output work; minors C2–C5), with an explicit statement that C1's fix alone would make it READY. Disposition: C1–C5 and suggestions 1–6 addressed in revision 3.

## Round 3 — 2026-07-22

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Fresh Claude Fable 5 subagent (general-purpose workflow agent, model `claude-fable-5`, reasoning effort `max`), spawned via the Workflow tool from a Claude Code session running the `llp-super-refine` skill (workflow run `wf_d5ffaa0d-1b7`, agent label `fable-review:llp-0140-r3`)
- **Date:** 2026-07-22
- **Revision under review:** `llp/0140-phone-first-portability-over-convergence.principle.md` at commit `c558ac19ba3688317113658b4a6a2404c12e6ae4`, blob `8d7d0c5925dbdfa2d084ea0cd62e571d59bcfacf` (clean tree; revision 3)
- **Redaction:** none — the reviewer read the repository directly; nothing left the local machine
- **Method:** as prior rounds (fresh subagent, LLP 0001 standard questions, READY/NOT READY structure, `llp/reviews/` excluded, other review not shown).

### Verbatim review

# Review: LLP 0140 — Phone First, Portability Over Convergence (revision 3)

**Revision identity: VERIFIED.** `git rev-parse HEAD` = `c558ac19ba3688317113658b4a6a2404c12e6ae4`; working tree clean (`git status --porcelain` empty); `git ls-tree HEAD` shows the target file at blob `8d7d0c5925dbdfa2d084ea0cd62e571d59bcfacf`. This review is of that revision. I did not read anything under `llp/reviews/`.

---

## 1. Overall assessment

This is a good document making the right call, and it is unusually honest for its genre. "Keep the desktop door open cheaply while all effort stays on the phone" is the correct strategic posture for this project in July 2026, and — more importantly — the document's engineering argument for *portability before convergence* is sound: the two paths share their hardest work (desktop window management, pointer-first input, lifecycle relaxation, per-display scale), and convergence adds per-phone display-out bring-up on top, which is exactly the class of vendor-specific display work that is currently the project's worst blocker (the D3 gate on N-CLEAR, per `docs/current-state.md:39-47`). Fixing only the *default* ordering and deferring the actual rung-4/5 ordering to a trigger-time Accepted Decision on evidence (§Summary commitment 2, §Sequencing rung 5) is epistemically disciplined rather than evasive.

I verified a large fraction of the document's factual claims against the tree and other LLPs, and nearly all of them check out — including several claims where a lazier document would have overclaimed (single-display framing of the current compositor, the single-pointer input scaffold, LLP 0059's seam being intended rather than implemented). That verification discipline is the document's core strength: its §Why-architecture section is a map of what is actually true, not a wish list.

Three defects keep this revision short of READY, all clustered in the G1 enforcement item — the one item the document leans on hardest to prove its guardrails are "mechanical, now" rather than aspirational: a false claim that the lab has aarch64 Hetzner builders, a false premise that a pinned Rust toolchain exists, and an unhandled interaction between the proposed arm64 `cargo test` lane and the document's own (correct) refusal to claim cross-ISA golden-hash equality. These are wording/mechanics fixes, not design flaws. No strategic or structural change is needed.

## 2. Strengths

- **The guardrails bind interface shape, not implementation, and grandfather single-target implementations** (§Guardrails scope paragraph, line 47). This is the correct altitude for a Principle: it prevents door-welding without taxing bring-up. The cost rule (§The cost rule, line 73) with its exception-record schema and empty ledger (line 75) gives the phone an explicit, auditable escape hatch — consistent with LLP 0004 §1's measure-everything posture.
- **Verified codebase claims.** "`RenderBackend::render` has no output identity" — confirmed, `product/scene/src/backend.rs:43` (`render(&mut self, scene, &Scene, width, height) -> Frame`). "The current scene code supports independently positioned, overlapping rectangular surfaces" — confirmed, `product/scene/src/lib.rs:123-135, 258-265` (z-ordered surfaces with screen-coordinate rects and topmost hit-testing). "`product/input` … a single-pointer scaffold … with touch to feed the same boundary 'later' (the crate's own words)" — confirmed, `product/input/src/lib.rs:35` ("Pointer phase covers mouse and (later) touch") and the crate doc comment; there is indeed no device identity, capture, buttons, modifiers, or IME. "The host product slice already runs headless on x86 CI" — confirmed (`.github/workflows/check.yml:12`, `dev:228-241`, `docs/current-state.md:60-66`). The portable-core crate list in §Enforcement matches the actual workspace (`Cargo.toml` members).
- **Verified cross-LLP claims.** LLP 0137 does scope D6 as pre-Bar-A excluding GPU/touch/Wi-Fi/telephony/power (0137:1360-1363); LLP 0138 Workstream C does make the host window backend Must scope (0138:478) and its portability contract does run shared fixtures across backends (0138:513-518); LLP 0099 does propose the opposite minimized-app lifecycle default (0099:145) and does flag wireless display as avoiding wired-DP at a latency cost (0099:222); LLP 0068 does select classical A/B while preserving Virtual A/B/snapshots (0068:25, 104-112); LLP 0032's cache keys do carry CPU architecture and device class (0032:157-160); LLP 0009's ABI metadata question is genuinely open (0009 open question 4); LLP 0006's premise is 400+ ppi mobile panels (0006:27); LLP 0063's signal is self-described as a coarse hint with arbitration in LLP 0072 (0063:19, 62, 402); LLP 0059's Vulkan 1.1-core rule (0059:69, 478) and ~0.1–0.2 FTE Supported figure (0059:357) are quoted accurately; LLP 0090:39 does still call desktop mode Studio's "power mode." The authority-status paragraph (line 25) matches every document's actual Status field.
- **Guardrail 3 is the sharpest and best content in the document.** Making suspension a power policy with declared execution classes — and defaulting *against* ambient execution for minimized desktop apps because it "teaches developers to ship apps that feel broken on phones" — is a genuinely strong ecosystem-shaping call, correctly routed as a future amendment to Active LLP 0016 rather than decided here, and the supersession of LLP 0099's sketch is explicit and cross-linked (0099:10 already carries the note, correctly conditioned on activation).
- **Registered-requirement honesty.** G2 registers multi-output as a *new* requirement instead of pretending the architecture already has it — correct, since LLP 0007:130-138 diagrams one global scene graph into one display framebuffer. The degenerate two-output fixture down-payment (two disjoint surface sets through two calls of the existing backend) is a clever zero-backend-cost way to force surface-to-output membership into the fixture vocabulary, and tying full G2 activation to ladder rung 3 (QEMU/virtio-gpu multi-head) is the right coupling.
- **The witness ladder (§Sequencing) is well-ordered and fenced.** Rung 3 (bootable VM, both ISAs, virtio-gpu multi-head, `device.toml`-for-a-non-phone, capability absence) is high-leverage and honestly priced as "not free." The explicit fence that a Workstream F host/developer-preview artifact is rung 2 and does *not* trigger the desktop-tier Decision closes a real ambiguity.
- **Non-goals are correct and include an honest closed door.** Keeping multi-user shut on every form factor (line 83) is the right counterexample to "keep everything open" — the document knows guardrails are chosen on cost, not ideology. Flagging LLP 0059's Supported-tier FTE figure as a phone-derived anchor requiring a desktop-specific re-price (line 80) preempts a classic estimating error.
- **Standing under LLP 0138 is argued, not assumed** (line 102), and holds up: it adds no workstream, hardware, or milestone; 0138:261-262 explicitly permits CI work; the checks are declared severable; and activation is deferred past the window.

## 3. Concerns

**C1 — material (correctness): "the lab's aarch64 Hetzner builders" do not exist.**
Evidence: G1 (line 62) offers "`cargo test` on an arm64 runner (GitHub `ubuntu-24.04-arm` or the lab's aarch64 Hetzner builders) if cheap." Per `docs/build-infrastructure.md` (the repo's authoritative inventory), the fleet is exactly three x86_64 machines: Builder 1 (Server Auction #2984658), Builder 2 (AX162-R, AMD EPYC 9454P — line 67), Builder 3 (`expose-builder-nothing`, Server Auction #2986106 — lines 98-102). A grep for aarch64/ARM/CAX/Ampere across that file and LLP 0125/0126 returns nothing. The confusion likely comes from shorthand like "compiles on aarch64 builder" (commit 73e9de7) and "canonical aarch64 recipe" (`docs/current-state.md:50-51`), which describe *cross-compiling aarch64 phone artifacts on x86 hosts*. Compounding: the repository is private (`docs/build-infrastructure.md:15`), and GitHub's `ubuntu-24.04-arm` hosted runners are free only for public repos — private repos get arm64 only as paid larger runners. So both named venues of the preferred branch are wrong or cost-qualified. The guardrail itself survives (the `cargo check --target aarch64-unknown-linux-gnu` floor is real, cheap, and runs on the existing x86 lane), but a false present-tense inventory claim inside the flagship "mechanical, now" enforcement item is a correctness defect in a document whose credibility rests on stated-and-checkable enforcement.
Resolution criterion: correct the venue list (e.g., name the `cargo check` floor as the now-mechanism, note paid arm64 runners for the private repo, and/or provision a Hetzner CAX arm64 cloud instance — ~€4–8/mo, which would make the claim true and genuinely cheap).

**C2 — material (correctness/feasibility, same item): the arm64 `cargo test` branch contradicts the document's own hash-identity stance.**
Evidence: G1 (line 62) both proposes `cargo test` on arm64 and states "cross-ISA hash equality is *not* claimed." But the workspace's tests assert golden SHA-256 pixel hashes (`product/scene/src/backend.rs:28-32`; determinism gate per `docs/current-state.md:63-66`). If those hashes are recorded per-backend only, an arm64 `cargo test` run either implicitly *depends* on the cross-ISA equality the document declines to claim, or fails spuriously the day f32 paths diverge. The floor branch (`cargo check`) sidesteps this, which is another reason it should be the stated mechanism.
Resolution criterion: one sentence specifying the policy — golden identities become per-(backend, ISA) when an arm64 test lane exists, or the arm64 lane runs a hash-free structural subset until equality is demonstrated and then claimed explicitly.

**C3 — minor (correctness): "the pinned toolchain" does not exist.**
Evidence: G1 (line 62) says the check floor runs "with `rustup target add`, the pinned toolchain, and `--locked`." There is no `rust-toolchain.toml` in the repo, and CI installs floating stable (`.github/workflows/check.yml:26-27`, `dtolnay/rust-toolchain@stable`). `Cargo.lock` exists, so `--locked` is fine.
Resolution criterion: pin the toolchain (aligned with LLP 0138 Workstream D's toolchain-lock direction, 0138:553-557) or reword to "a pinned toolchain (to be added)."

**C4 — minor (coherence): "now" is doing double duty against the Draft/Active boundary.**
Evidence: line 25 says guardrails "bind only once it is Active," with activation expected after the 0138 window; G1/G6 are labeled "mechanical, now" (lines 62, 66); §Standing (line 102) says the CI checks are proposed "during the window" and severable. These are reconcilable (proposed-now-optional vs. bound-at-activation), but the resolution is implicit.
Resolution criterion: one clarifying clause stating whether "now" means "may land during the window as severable support work" or "mandatory at activation" — the severability sentence suggests the former; say so where "now" first appears.

**C5 — minor (metadata): LLP 0072 is cited twice in the body ("LLP 0063/0072's pattern," lines 98 and 120) but missing from the Related list (line 9).**
Resolution criterion: add it.

**C6 — minor (wording): guardrail 3's bare "This supersedes LLP 0099's 'desktop background state' sketch" (line 51) reads as present-tense supersession by a Draft.** Line 25 and 0099's own note correctly condition it on activation, so this is only a quotability hazard.
Resolution criterion: "supersedes … once Active" in the guardrail text itself.

No blocking concerns. I looked specifically for unacknowledged conflicts with Active LLP 0016 (lifecycle, target hardware, key decisions), Accepted LLP 0137/0138 (paused-work rules, WIP limit, D6 taxonomy, posture rules), and LLP 0004 (§1/§2 tensions): none found; the document addresses each where tension exists (§Standing, §Relationship to LLP 0004, G3's amendment routing, the pre-Bar-A trigger note).

## 4. Suggestions (non-blocking)

1. **Provision one Hetzner CAX arm64 instance** as the portability lane host. It resolves C1 affirmatively, gives a native `cargo test` venue, and later becomes the natural runner for rung-3 arm64 VM work.
2. **Name companionship (LLP 0022) as the third strategic leg** in §Definitions or §Non-goals: portability, convergence, *and* continuity-with-existing-desktops. LLP 0022 is in Related but unused; a sentence noting that the companion-daemon path is the near-term answer to "my phone on a big screen" would complete the option space and strengthen the case that convergence hardware work can wait.
3. **A non-standard idea: a wireless remote-presentation witness.** Streaming compositor output to a companion app/browser over the LLP 0022 channel exercises G2's multiple-conforming-instances question, output-identity plumbing, and "convergence UX" with zero DP alt-mode work and mostly portable-core code. It could be the bounded convergence witness §Summary commitment 2 anticipates, and it is much cheaper than either wired dock or Miracast. Worth naming as a candidate in rung 5.
4. **Use `backend-window` to exercise G8 early.** The host WM gives resize for free; wiring container-size/resize notifications through the app-facing boundary in the already-authorized rung-2 work would make G8 fixture-checkable long before any desktop work.
5. **Make G7's "essential" inventory a checked-in artifact now** (a fixtures file enumerating essential semantic actions), so "review-enforced" has a named object and the eventual reachability fixtures have a spec to test against.
6. **Turn the G3/G5 review questions into a tracked checklist file** (e.g., `docs/review-checklists/portability.md`) referenced by the guardrails; review-enforcement without a named artifact tends to decay.
7. **Name the outcome-3 activation venue.** If LLP 0138 records outcome 3 (host pivot), the host slice becomes the product path and these guardrails become near-product constraints; LLP 0137's 2026-08-26 target-or-host Decision is the natural place to also decide 0140's activation. One sentence in §Standing or §Trigger would prevent the activation question from floating.
8. **Consider storage topology under G4.** Desktop-class hardware makes multiple volumes/external storage normal; the package store and filesystem layout (LLP 0066/0067 lineage) are stable contracts that could silently encode single-internal-volume assumptions. A clause or an open-question entry would cover it.

## 5. Open questions

Beyond the document's own (good) list:

1. Under outcome 3 of LLP 0137/0138, does this Principle's activation become urgent rather than optional — and should the host slice's guardrail conformance then gate the developer-preview artifact itself?
2. What is the golden-identity policy per ISA (C2), and who demonstrates/claims cross-ISA hash equality if it holds in practice?
3. How is the portable-core crate list mechanically linked to the G1/G6 lint (a checked-in config the lint reads, vs. prose)? The owner is named; the linkage artifact is not.
4. What evidence would settle open question 9 (blessed coarse idiom vs. facts-only) — is the decision deferrable until the first real two-form-factor app exists, and is that the trigger?
5. Is a high-DPI-only first desktop display class (the noted intermediate) acceptable product scope for rung 4, or does it undercut the bench-appliance first-user candidate (which implies ordinary monitors)?

## 6. Readiness verdict

**NOT READY** — narrowly, and for reasons that require no design change. The principle itself is the right call, correctly argued, correctly scoped as binding direction plus guardrails, consistent with all Accepted/Active authority, and its cross-document and codebase claims are otherwise verified true. What blocks READY is the cluster of factual/mechanical defects in the G1 enforcement item (C1, C2, with C3 adjacent): false infrastructure claims and an unhandled hash-identity interaction in exactly the section whose job is to prove the guardrails are honestly enforceable. Fix those (a few sentences, or one cheap arm64 provision) and address the minor coherence nits (C4–C6), and I would expect the next revision to be READY without further structural review.

### Orchestrator verification notes (round 3)

Spot-checked decisive claims at `c558ac1`: `docs/build-infrastructure.md` lists three x86_64 Hetzner builders and no arm64 machine (C1 correct — the revision-3 claim of "aarch64 Hetzner builders" was an orchestrator error introduced from an unverified round-2 suggestion, exactly what C1 caught); no `rust-toolchain.toml` exists and CI floats `dtolnay/rust-toolchain@stable` (C3 correct); `product/expose-host/tests/golden.rs` asserts an architecture-unqualified golden table (C2's interaction correct); LLP 0072 was indeed absent from Related (C5). Verdict recorded: **NOT READY** (material C1–C2 clustered in the G1 enforcement item; minors C3–C6), with an explicit expectation that the next revision would be READY without further structural review. Disposition: C1–C6 and suggestions 1–8 addressed in revision 4 (the CAX-provisioning suggestion is documented as the upgrade path rather than performed; the remote-presentation witness became optional ladder rung 3).
