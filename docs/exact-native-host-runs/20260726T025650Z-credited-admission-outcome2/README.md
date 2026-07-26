# LLP 0143 credited admission — terminal Outcome 2

<!-- @ref LLP 0143#outcomes — exact approved inputs reached the earliest
source/admission blocker before Cargo. -->

The single owner-authorized offline evidence run started at
`2026-07-26T02:56:50.130837Z` and terminated at
`2026-07-26T02:56:55.234098Z`.

- Expose source: commit `0bafb839970f658856c497c9d248dbc8058e8173`,
  tree `eace5f3b2ace6ab3aff85ed8c154b230f7cfba79`, pristine before and
  after.
- Exact source: commit `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f`,
  tree `f900cd86e9e8c70bef8492fb87b2315133ec6b77`, pristine before and
  after.
- Approved input lock: SHA-256
  `051b73c116ddc33c00569bfe31ed72c42d4d18a7e230612b45eb881475537f9b`.
- Passing admission phases: 9, including 21 dependency manifests, all 17,847
  Cargo closure files, and both native closure structures.
- Earliest blocker: `SANDBOX_CAPABILITY_UNAPPROVED` at
  `source/admission`; the approved input lock has no `credited_admission`
  field and neither approved host manifest names a
  `credited_admission_launcher`.
- Evidence class: `ReproducibleBlockerNonCredit`; no
  `PinnedRealProducerHostCredit` is claimed.

The durable external originals remain at
`/Users/ccheever/expose-build/llp0143/credited-admission-20260726T025636Z/`.
The checked-in copies are byte-for-byte identical:

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `started.v1.json` | 526 | `4be4562b5c8f76c0ba81a378801798c48a9f6daec18dc6496d823f4a7d940bc2` |
| `receipt.v1.json` | 9,809 | `f25a5adfef65feb645c76b9095ac57dab93a691cb44ec60507e3e60e93268da3` |

The receipt intentionally reports process counts and external activity as
unobserved. The missing approved wrapper is also the missing complete process
observer; only the runner's fixed control-flow stop before its build phase is
asserted.
