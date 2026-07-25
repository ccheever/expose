# LLP 0142 super-refine residue (round-3 close-out)

**Opened:** 2026-07-25
**Context:** The llp-super-refine loop on LLP 0142 ran its full 3-round budget
(2026-07-24/25) and terminated with both families NOT READY on rev 3
(`0733c1d`, blob `c3418ff…`). Both delta rounds found **zero MATERIAL
concerns in pre-existing text** — every open item below is a defect in text
the loop itself added. Full verbatim reviews and the terminal record:
`llp/reviews/0142-android-compatibility-gravity-ratchet.{fable,codex}.md`.

## Open MATERIAL queue (fix in a rev 4, then re-review)

1. **`target-assembly` closure/authority bar** (Fable r3 C1 + Codex r3 C1):
   add the "may not itself enter any target package closure" rule, and give
   the real probe-image builders — which embed Android runtime semantics
   (`build.prop` edits, generated PID-1 wrapper, `init.rc` edits in
   `scripts/build-*-boot-probe-image.sh`) — a valid home: an
   admission-pinned probe/runtime-template zone, adapter-broker routing, or
   explicit pre-activation retirement. Define root-owned builder subgraphs.
2. **`analysis` zone contract** (Codex r3 C2; Fable r3 C2): permit exact
   declared stock-runtime dependencies for collection only; device-executing
   entries must pin a scoped bench-operation authority (device identity,
   privileges, mutations, recovery, stop conditions, evidence handling, risk
   acceptance); define "stock OS" as unmodified boot chain; reconcile Active
   LLP 0132 and its existing captures into the acceptance list.
3. **Containment floor** (Codex r3 C3): supplementary groups cleared;
   seccomp allowlist across all current and future threads.
4. **Critical-subsystem list** (Codex r3 C4): add power/thermal; decide
   GPU/media and USB or add a fail-closed residual category; count effective
   transitive providers.
5. **Debt-clock derivability** (Codex r3 C5 + Fable r3 C4): immutable
   debt-root/lineage identity in growth records, constituent-predecessor
   enumeration, defined clock arithmetic, ambiguity → inherit oldest clock
   or permanent-debt path.
6. **Evidence validity coupling** (Codex r3 C6): floor ≤ ceiling invariant;
   credited-claim validity coextensive with evidence validity; deletion and
   age expiry added to re-evaluation triggers (ties to Open Question 8).
7. **Firmware exemption action-scoping** (Codex r3 C7): exempt only in-situ
   presence/continued use of already-loaded firmware; later Expose-controlled
   dumping/analysis/packaging/reload still gated.

## Implementation-phase residue

- Fable r3 C3: "shipped default configuration" vs "any distribution posture"
  wording (Spec).
- Fable r3 C5: when an `analysis` entry's rights-determination pin updates.
- Codex r3 C8: canonical builder manifests + checker fixtures for
  nested-builder ownership, rights pins, unknown inputs, multiple owners,
  machine-local paths (belongs in the companion Plan / Active gate).
- Growth: rev 3 is +23% over the entering revision (~20% guidance).

## Resolution

Owner options recorded at close-out: (a) authorize rev 4 + a fourth
dual-family delta round (recommended); (b) fold the queue into
pre-acceptance work while 0142 stays in Review; (c) revert to Draft.
Record the choice and outcome here.
