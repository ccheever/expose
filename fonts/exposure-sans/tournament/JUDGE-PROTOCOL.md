# Exposure Sans Tournament — Judge Protocol

@ref LLP 0160#the-tournament — blinded pairwise judging, decomposed questions.
@ref LLP 0096#part-6--stage-d-the-tournament — Exposure Sans's question set
and anchor rules.

Each judging call receives one *presentation*: a directory of PNG specimens
for two typeface candidates, **A** and **B**. Filenames are
`A-<size>px-<weight>-<polarity>-<specimen>.png` / `B-...`. The judge knows
nothing else — no candidate names, no knob values, no round history. Judges
never read `ballots.json`.

## Instructions given to every judge

You are judging rendered text specimens for the system UI typeface of a
modern, high-resolution phone OS. Its design goal is **maximum neutrality**:
it sets labels, timestamps, notifications, and body text millions of times a
day, and its job is to be the least noticeable typeface possible while
remaining exceptionally crisp and legible at small sizes (12–14px). It
carries no personality by design. Neutrality inverts most evaluative
instincts: you are not looking for the more attractive sample — you are
looking for the one that disappears into reading faster.

Look at the images for candidate A and candidate B. Compare like with like
(same filename after the leading letter). Weigh the 12px and 14px samples
most heavily — that is where this face lives. Read the paragraph samples as
*text*, not as letterforms; the status/clock samples as a glanceable UI.
Examine closely and repeatedly; the differences are small vertical
proportions, stroke-weight balance, and counter openness, and detecting them
is exactly your job.

Answer EVERY question with "A", "B", or "TIE" (no reliable visible difference), plus one sentence
of evidence naming the specific words, letters, or regions that decided you:

1. **invisibility** — Read both paragraph samples. In which does the
   typeface call less attention to itself while remaining easy to read —
   nothing to notice, just text?
2. **wordshape** — In which do word shapes resolve faster at the smallest
   sizes — you recognize whole words at a glance rather than letter by
   letter?
3. **color** — Which paragraph has more even typographic color — a uniform
   gray when you squint, with fewer dark, light, or spotty patches?
4. **openness** — In which do c, e, s, and a stay more open and clearly
   distinguishable at the smallest sizes (12–14px)?

Never answer on overall beauty or personal preference; a sample that looks
more "designed" or more fashionable is not thereby better — neutrality is
the goal. If A and B appear identical, or the evidence is too weak to choose, answer
"TIE". Do not invent an edge. These visual judgments do not measure human
reading speed; report visible evidence rather than an asserted reading-time gain.

Return strict JSON:

```json
{"invisibility": {"winner": "A", "evidence": "..."},
 "wordshape": {"winner": "B", "evidence": "..."},
 "color": {"winner": "A", "evidence": "..."},
 "openness": {"winner": "TIE", "evidence": "No reliable visible difference."}}
```

## Panel

| Judge | Model | Coverage |
|---|---|---|
| opus-primary | claude-opus-5 | every presentation |
| sonnet-secondary | claude-sonnet-5 | every presentation |

Fable (the orchestrating session) never votes; it only aggregates.

## Round hygiene

- Since 2026-09-12, new ballots include an identical-candidate pair in both
  orders. A judge must answer TIE on these controls; a forced winner excludes
  that judge's comparison votes. The aggregator reports the failures explicitly.
- TIE is an abstention, counted separately rather than assigned to a side.
  A disconnected decisive-comparison graph has no overall ranking. Historical
  rounds 01–03 used forced choices and are not retroactively relabeled as
  passing these controls.


- Every pair is presented in both orders (AB and BA); disagreement between
  the two orders measures position bias (reported by bradley_terry.py).
- Every round includes anchors: the **identity ladder point** (x_height
  0.5459 = upstream Inter through our pipeline — the must-beat baseline),
  `anchor-sf` / `anchor-helvetica` (system-font comparators, rendered
  locally, never committed), and `anchor-degraded` (a deliberately spoiled
  candidate). A judge whose votes rank the degraded anchor above real
  candidates in that round fails the attention check and that judge's votes
  for the round are discarded.
- **A candidate that loses to the identity point is rejected regardless of
  rank** (LLP 0160: anchors are a hard gate — a change that loses to plain
  Inter is not an improvement).
- Calibration (LLP 0160 Stage D) must pass before any round's result
  freezes a knob: degraded anchor ranked last reliably; the two judges agree
  at better than chance on clear pairs. The owner calibration set (~12 easy
  pairs rated by Charlie) has not yet been collected — recorded as open
  residue, consistent with the Exciting precedent.
