# LLP 0139: LLP 0138 Post-Acceptance Review Residue

**Type:** Issue
**Status:** Active
**Systems:** LLP, Product, D6, Stage0, Operations
**Author:** Claude (llp-super-refine orchestrator, session 7de2714d)
**Date:** 2026-07-21
**Related:** LLP 0001, LLP 0120, LLP 0130, LLP 0134, LLP 0137, LLP 0138, llp/reviews/0138-project-convergence-reset.fable.md, llp/reviews/0138-project-convergence-reset.codex.md, llp/acceptance-records/2026-07-21-llp-0137-0138-acceptance.md

## Summary

LLP 0138 was accepted (`f029a7c`, dual acceptance with LLP 0137) while round 2
of its `/llp-super-refine` dual-model review loop was in flight. Both round-2
reviewers returned NOT READY on the accepted revision (`eb71538` /
blob `eda4c8e0`). Acceptance is the owner's call and is not in question — per
LLP 0001, model reviews are inputs, not approvals. This Issue records the
round-2 findings that survive acceptance, plus two acceptance-execution gaps
found by the orchestrator, so they can be dispositioned as dated addenda,
execution tasks, or explicit rejections rather than lost. Full reviews with
provenance are in `llp/reviews/0138-project-convergence-reset.{fable,codex}.md`
(Round 2 sections).

## Items needing owner disposition

1. **Terminal-outcome table repair** (both reviewers, verified). LLP 0138's
   table declares first-match precedence but its legacy umbrella row 1 shadows
   the field-precise rows; the hardened-Tier-3 native-D6 row present in LLP
   0137's authoritative table is absent; the last two rows carry no values for
   the three schema-validated fields; and unreachable row 7 is cross-referenced
   by LLP 0137's §Relationship, so it cannot be deleted unilaterally. Under the
   actual activation cell (dual acceptance) LLP 0137's table governs recording,
   so the risk is latent, but LLP 0138 remains the surviving carrier if 0137 is
   ever tombstoned. Suggested fix: a dated addendum replacing the table with an
   incorporation-by-reference of LLP 0137's table as recording surface in every
   activation cell, plus a short 0138-only delta.
2. **Missing transitive run-capsule pin** (fable r2 material 2, verified). The
   acceptance record pins LLP 0134's safety sections but not LLP 0130 §Run
   Capsules / `docs/run-capsule.template.yaml`, which LLP 0134's Run Capsule
   Requirements delegate to and which LLP 0137 pins transitively. No `0130`
   reference exists under `llp/acceptance-records/`. Suggested fix: append the
   two pin rows (with digests) to the acceptance record as a dated correction.
3. **Fleet-board suspension banner not applied** (orchestrator). Acceptance
   checklist item 9 requires the acceptance change to mark the board's
   pre-reset "Proposed Phone Runs" queue suspended with a dated banner, freeze
   pre-existing write-capable artifacts (including N-CLEAR ladder `014`), and
   require a fresh read-only N-CLEAR admission record before the first
   reset-window run. `docs/d6-fleet/board.md` is unchanged (still
   `Updated: 2026-05-11`, no banner). The acceptance block's "all nine items"
   phrasing also predates the ten-item checklist, suggesting the accepting
   session worked from a stale item count. Suggested fix: execute item 9 now
   and correct the acceptance block's count.
4. **Tier 3 terminal-state mapping** (codex r2 material 4). Whether
   `closed_ineligible` / `cutoff_missed` satisfies the reset's Must obligation
   by safely disabling creditable Tier 3 work (routing the phone path to
   outcome 3) is unstated in 0138's own success model.
5. **Per-device distribution ceiling in the surviving-carrier scenario** (codex
   r2 material 5). 0138's Workstream F does not itself require an Accepted
   per-device distribution Decision before any Tier 2–4 phone artifact goes
   public; LLP 0137 does, but 0138 is the carrier if 0137 is tombstoned.
6. **Capacity ledger** (codex r2 material 6). No bottom-up person-day /
   attended-session ledger demonstrates the 24-day window closes; only Tier 3
   and Hermes/Fabric have estimates. The drop-order machinery added in rev 2
   mitigates but does not demonstrate feasibility.
7. **LLP 0136 reconciliation trigger** (codex r2 material 7). Closeout
   reconciles LLP 0136 only if LLP 0137 is accepted, but the product-channel
   Decision can replace 0136's launch thesis in any cell. (Moot in the current
   cell, latent otherwise.)
8. **Factual correction: RFC count** (fable r2 minor 3, verified). Motivation
   says "All 69 RFCs were Draft"; the correct count is 70. One-word fix,
   eligible as an immediate correction since it is motivation, not design.
9. **Digest-rule operationalization** (fable r2 minor 4). Item 10's
   anti-downgrade digest rule names no algorithm/normalization; the acceptance
   record de facto used sha256 over heading+body — a dated addendum can adopt
   that as the defined check.

## Resolution

Owner (or a delegated session) dispositions each item; items 3 and 2 are
execution/record corrections, item 8 is a factual fix, the rest are candidate
dated addenda to LLP 0138 or inputs to its successor plan. Mark this Issue
`Active` while items remain, then `Tombstoned` with a closing note.
