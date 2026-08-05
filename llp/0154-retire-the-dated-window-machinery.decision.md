# LLP 0154: Retire the Dated Window Machinery

**Type:** Decision
**Status:** Active
**Systems:** Governance, Nothing Phone, Stock-KMI Qualification
**Author:** Charlie Cheever / Claude
**Date:** 2026-08-04
**Related:** LLP 0039, LLP 0134, LLP 0137, LLP 0138, LLP 0151

## Summary

Charlie removed the dated window machinery on 2026-08-04. Verbatim: "just
remove the date. i don't remember where that timeline came from but who
cares."

The following dates no longer bind anything:

- **2026-08-05** — the item-12 / Gate A conversion cutoff, and the Tier 3
  deliverable deadline.
- **2026-08-19** — the pivot gate, the spike-authority expiry, and the
  expiry of the activation matrix and window machinery.
- **2026-08-26** — the reproduction tail and reset close-out.

Every substantive requirement those dates were attached to **survives
unchanged**: the tier model, Gate A-0 and Gate A, the stock-KMI kernel-module
contract, the necessity audit, the two-independent-sink requirement, the
evidence bars, the destructive-write rules, and every safety boundary. Only
the deadlines are gone.

## Why this is a new Decision rather than an edit

There are 269 references to those three dates across 12 files. They are load
bearing in interlocking ways inside LLP 0137 — window-day arithmetic, the
activation matrix, conversion dates, and expiry conditions that reference each
other. Editing them out by hand would very likely leave the accepted document
internally inconsistent, and the inconsistency would be silent.

More importantly, most of those references live in places that should never be
edited: `llp/reviews/*` and `llp/acceptance-records/*` are historical evidence
of what reviewers saw and what the owner accepted on 2026-07-21. Rewriting
them would falsify the record. LLP 0151 states the same principle for LLPs
0143 through 0150: accepted bytes are evidence of what was reviewed, and are
not retrofitted to later policy.

So this Decision supersedes prospectively. LLP 0137's and LLP 0138's dated
clauses remain in their accepted form as the historical record of a decision
made under a schedule that no longer applies.

## What this changes in practice

An agent or reviewer encountering a dated gate in LLP 0039, 0134, 0137, or
0138 treats the date as expired-and-retired, and the underlying requirement as
still in force. No work is blocked, converted, expired, or pivoted **because a
date passed**. Nothing becomes newly permitted.

Specifically:

- The item-12 qualification work continues on its merits. It is not late and
  it does not convert.
- The Nothing Phone lane does not automatically become a research target on
  2026-08-19.
- Spike authority in LLP 0137 does not expire by date. It remains bounded by
  its scope — one device, one spike — which was always the real limit.

## What this deliberately does not do

The 2026-08-19 gate was not only schedule pressure. It was the mechanism that
would eventually force an explicit answer to a real question: *is the Nothing
Phone a product prerequisite or a research target?* Removing the date removes
the forcing function. It does not answer the question, and it does not make
the question less real.

Recorded here so that the absence of a deadline is not later mistaken for the
absence of a decision to make. If the phone lane stalls indefinitely, someone
should raise that on the merits rather than waiting for a date that will now
never arrive.

> **Answered 2026-08-05.** Charlie: "right now Nothing Phone is our primary
> target. if we can get things to work we'll look at pixel." The Nothing lane
> is a **product target, not a research target**. The question this section
> preserved is closed; the lane did not stall — LLP 0157 rung 1 is executing
> against it. Pixel remains a real lane under LLP 0155, but sequenced behind
> Nothing rather than in parallel with it.

This Decision also does not relax any gate, evidence requirement, or safety
rule, and does not authorize any device action.

## Status

`Active` records Charlie's decision. It is a direct owner Decision recorded by
an agent as editor; the source authority is Charlie's instruction in the
retained project conversation on 2026-08-04.
