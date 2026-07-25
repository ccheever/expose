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

**2026-07-25:** Charlie authorized two further rounds ("do another round or
two on it and see if it converges"). Rounds 4 and 5 ran; the round-3 queue
above was fully resolved (rev 4/rev 5), and each round's new findings
narrowed: 5 MATERIAL (r4) → 3 (r5), all in loop-added text, with zero
pre-existing MATERIAL concerns from either family in any delta round.
Rev 6 (`15daf14`) applied the three surgical round-5 fixes (0099→0122
lineage + provenance/authority separation; frozen legacy set with
Accepted as authority boundary; firmware-exemption override removed) and
is UNREVIEWED. Remaining for the owner: run one final delta round on rev 6
(likely converges — the rev5→rev6 diff is ~50 mechanical lines), or accept
under LLP 0001 with rev-5 verdicts recorded and rev 6 unreviewed. Also
outstanding for implementation: repair the 15 stale `@ref LLP 0099`
annotations recorded in `tools/llp-check/allowlist.txt` (renumbered to
LLP 0122).

## Cross-LLP amendment plan (prepared 2026-07-25, for the acceptance change)

Two scouts surveyed every document on 0142's reconciliation list plus the
product-bar, provenance, bench, and lane documents. No document in the
corpus references LLP 0142 yet. House style for notes: dated blockquote
directly under `**Related:**` (precedent: 0133 L11, 0134 L11, and the
2026-07-21 0137/0138 notes in 0002/0016/0039/0059/0089).

### Documents on 0142's criterion-4 list (notes required at acceptance)

| Doc | Status | What the note must do |
| --- | --- | --- |
| 0002 (architecture RFC) | Draft | Stacked note at L19: standing tier regime replaces the expired-window 0137 note's one-device exception; scope §"Android compatibility (future consideration)" (L250) to app-compat only — hardware-enablement compat is now 0142-governed; the L172 modem "compat fallback" needs an admission gate pointer. |
| 0016 (key decisions log) | Active | Note at L23 + one-liner in "Kernel foundation: mainline Linux" (L154): mainline = destination, Tiers 2-4 = governed substrates; L271 "Android compat bridge" for telephony now collides with Reference-native-only; add 0142's open items to the open-questions roster. |
| 0039 (kernel rationale) | Draft | Note at L16 (its window expired): blanket "avoid proprietary out-of-tree modules" is now the graded Tier 3 regime with ratchet; firmware-blob "separate compromise" is now Ledger B dim 1. |
| 0059 (broad device support) | Draft | Note at L19 resolving its three explicit standing-RFC placeholders (L24/L195/L521); binding ceilings at the tier table (L320): Tier 4 outside Supported/Reference, Community/Basic Tier 4 needs a distribution Decision; the "everything set to compat" scaffold default (L307) is void under the wildcard redline. |
| 0089 (compat boundaries) | Draft | Note at L15 resolving its "codify in a real RFC" call (L248): advisory tier policy became binding ceilings; absolute display boundary refined to ownership-vs-containment; parity tests alone can never promote Tier 4 to Supported (contradicts L240-244). |
| 0132 (USB trace oracle) | Active | Note at Provenance Rules (L63) + stock-equivalent gate (L248): `admitted-stock-equivalent` modified-image captures (KernelSU Pink) transition per 0142's legacy-evidence path; the lane is no longer "gated ... not on policy" — bench-operation authority + rights gate apply; no-product-edge check at the stage0 replay seam (L410). |
| 0133 (vendor HAL explainer) | Active | Append to existing note block (L11): 0142's existence does NOT satisfy reopen trigger 3 (L174) — islands still need per-device Accepted Decisions; redlines narrow the open shapes; also fix the broken 0118 link at L127. |
| 0137 (bootstrap Decision) | Accepted | Note adjacent to the dated close-out (L92-99): a candidate carrier exists in Review; carries only the "Adopt here on acceptance" rows; the 2026-08-26 action is NOT discharged by 0142 acceptance alone; state adoption direction (0142 adopts vocabulary on its own authority; 0137 non-normativity outside Nothing unchanged). Add 0142 bullet at "Relationship to existing LLPs" (L1481). |
| 0138 (reset Plan) | Accepted | Dated addendum (L906) + Governing-documents bullet (L186): record 0142's non-workstream admissibility finding (compare 0140's "Standing under LLP 0138" section); companion Plan is post-reset or an L276-277 exception (WIP slot already offered to 0143); add 0142 to the reset-close reconciliation list (L818); record 0138 as cited operative authority for write-capable Stage0. |
| 0140 (portable core Principle) | Review | Note at Enforcement (L84): membership artifact = the shared two-axis registry; cost exception cannot waive zero contamination (L111 has no carve-out today); add 0142 to reconciliation-at-activation (L158); align the two @ref lint regimes. |

### Gaps in 0142's own criterion 4 (recommend adding in the acceptance change)

- **LLP 0104** (Reference-phone exit criteria): directly bound (product bar,
  Reference Bar-B native-only) but absent from the list; has NO authority
  note at all, not even for 0137. Its Bar B is capability-only — a Tier 4
  island satisfying "voice calls" would currently pass by silence.
- **LLP 0118** (provenance classification): 0142 adopts its four buckets on
  its own authority and its workflow lacks the pre-action rights gate;
  terminology collision ("clean implementation" vs "Android-clean") needs
  one disambiguating note at §3.5 (L182).

### Lane/bench documents (short notes; first governance layer they get)

- **0114, 0116, 0120, 0122**: the frozen-legacy lane docs; none mentions
  0137/0138/0142. Sharpest conflict: 0116's Pixel stock vendor-module
  closure (L359-373) is Tier 3 execution with no admission Decision (0137
  is Nothing-only), and its wrapper lane flashes init_boot_b despite "no
  persistent flashing" scope. Notes: M6 gate (0114 L578), Scope (0116 L39),
  Coordination map (0120 L929, referencing the 0137-pinned blob), Capture
  Artifacts (0122 L41, splitting "canonical tools" across the three zones).
- **0126, 0130, 0134**: no contradictions; add one-liners that 0142's
  bench-operation authority + rights gate are additional and never looser
  (0126 checklist L575; 0130 Safety Rules L75 — its run-capsule schema
  lacks authority/rights fields; 0134 append to existing note L11).
- **0130/0132 sequencing**: both still schedule Pixel work with no 0138
  pause note — flag during the sweep.

### Timing

Execute as the atomic acceptance change (0142 criterion 4), matching the
0137/0138 and 0141 sweep precedents.

## Convergence (2026-07-25)

Round 6 converged **dual-READY** on rev 6 (blob `08a8d36e…`, commit
`15daf14`). Six rounds: 13 → 9 → 7 → 5 → 3 → 0 MATERIAL concerns; zero
pre-existing MATERIAL in every delta round. Remaining implementation-phase
residue for the companion Spec / registry work:

1. Registry fields: lane documents populate `historical_provenance`;
   Accepted LLP 0138 obligations populate `operative_authority`; per-device
   Decisions post-reauthorization (Codex r6 C1; Fable r5 C2 lineage).
2. Frozen legacy set: enumerate every frozen entry (builder roots AND
   emitted runtime nodes with controlling input, closure scope, digest)
   against the pinned revision at initial-registry landing (Codex r6 C2,
   Fable r6 C2).
3. Manifest completeness: sandbox-with-declared-inputs-only or verified
   tracing rejecting undeclared access (subprocesses, symlinks, env,
   network, clock, randomness); omitted-input fixture exercises a real
   undeclared read (Codex r6 C3; add manifest completeness to the Spec's
   enumerated contents per Fable r6 C3).
4. Delete/merge the redundant activation-scoped admission sentence and
   update the zone-table gloss at next revision (Fable r6 C1).
5. Represent per-key authority status so partially re-authorized entries
   don't inherit the stronger key's status (Fable r6 C4).
6. Repair the 15 stale `@ref LLP 0099` → LLP 0122 annotations (0138's
   mechanical link gate).

**Companion documents drafted 2026-07-25:** LLP 0145 (Spec — registry
contract, v1 schemas, evidence lattice, Tier 3 floor, attestation,
manifest completeness; residue items 1–3 and 5 land there: §3 registry
fields incl. historical_provenance/operative_authority and per-key
authority, §3 frozen-set enumeration, §10 manifest completeness, §6
debt-identity/lineage) and LLP 0146 (Plan — Phase 0 carries residue item
6, the @ref 0099→0122 repairs; item 4's editorial fixes landed in the
acceptance change). Both Draft; LLP 0145 needs two-family review before
acceptance.

**Accepted 2026-07-25** by Charlie Cheever; the atomic acceptance change
executed the twelve-document sweep, the criterion-4 additions (LLP 0104,
LLP 0118), and the round-6 editorial fixes — see
`llp/acceptance-records/2026-07-25-llp-0142-acceptance.md`. This ticket
stays open for the numbered implementation-phase residue above (companion
Spec / registry work and the `@ref LLP 0099` → 0122 repairs); close it when
those land or graduate into the companion Plan.

## LLP 0145 + 0146 acceptance (2026-07-25)

Both companions **Accepted** (split verdict recorded;
`llp/acceptance-records/2026-07-25-llp-0145-0146-acceptance.md`).
Fable's three surgical fixes rode the acceptance change. **Codex
round-4 ledger (20 items, verbatim in
`llp/reviews/0145-gravity-schemas-and-floors.codex.md` Round 4) is
routed to LLP 0146 Phase 1**: treat each item as validator/fixture/
framing work to settle mechanically during implementation; none blocks
acceptance, none may weaken a recorded decision. This ticket now tracks:
(1) the numbered 0142 residue above, (2) the Codex Phase 1 ledger,
(3) the @ref 0099→0122 repairs (0146 Phase 0). Close when these land or
graduate into Phase 1 execution tracking.
