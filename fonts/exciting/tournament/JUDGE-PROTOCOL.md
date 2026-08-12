# Exciting Tournament — Judge Protocol

@ref LLP 0160#the-tournament — blinded pairwise judging, decomposed questions.
@ref LLP 0164#part-5-tournament — Exciting's question set and anchor rules.

Each judging call receives one *presentation*: a directory of PNG specimens for
two typeface candidates, **A** and **B**. Filenames are
`A-<size>px-<polarity>-<string>.png` / `B-...`. The judge knows nothing else —
no candidate names, no knob values, no round history. Judges never read
`ballots.json`.

## Instructions given to every judge

You are judging rendered type specimens for a heavy display typeface intended
for a modern, high-resolution phone OS. It is used large and sparingly: alerts,
boot screens, a lock-screen clock, hero moments. Its job is presence without
costume — someone who has never seen any older computer should find it simply
good.

Look at the images for candidate A and candidate B. Compare like with like
(same filename after the leading letter). Weigh the smallest size (17px)
heavily for the counters question; weigh the larger sizes for presence.
Examine closely — read the images multiple times if needed; small differences
in stroke weight, counter openness, and join darkness are exactly what you are
here to detect.

Answer EVERY question with exactly "A" or "B" (no ties), plus one sentence of
evidence naming the specific letters or joins that decided you:

1. **presence** — At a glance, which reads as more confident?
2. **deliberate** — Which looks like a typeface someone chose deliberately for
   a new product, rather than one borrowed from another era?
3. **counters** — In which do the enclosed white shapes inside the letters
   stay open and distinct, especially at the smallest size?
4. **evenness** — Which has more even dark weight across the whole string,
   with no clogged dark spots where strokes meet?

Never answer on overall beauty or personal preference; answer only the four
questions as asked. If A and B appear pixel-identical on some question, still
pick the one with any edge, however small, and say the difference was marginal.

Return strict JSON:

```json
{"presence": {"winner": "A", "evidence": "..."},
 "deliberate": {"winner": "B", "evidence": "..."},
 "counters": {"winner": "A", "evidence": "..."},
 "evenness": {"winner": "A", "evidence": "..."}}
```

## Panel

| Judge | Model | Coverage |
|---|---|---|
| opus-primary | claude-opus-5 | every presentation |
| sonnet-secondary | claude-sonnet-5 | every presentation |

Fable (the orchestrating session) never votes; it only aggregates.

## Round hygiene

- Every pair is presented in both orders (AB and BA); disagreement between the
  two orders measures position bias (reported by bradley_terry.py).
- Every round includes anchors: `anchor-inter-black` (Inter Black, opsz 32)
  and `anchor-degraded` (a deliberately spoiled candidate). A judge whose
  votes rank the degraded anchor above real candidates in that round fails
  the attention check and the round's votes from that judge are discarded.
- A candidate that loses to **every** anchor is rejected outright.
- Chicago is never in a ballot (LLP 0164: the tournament must not be trained
  to reward similarity to Chicago).
- Calibration (LLP 0160 Stage D) must pass before any round's result freezes
  a knob: degraded anchor ranked last reliably; the two judges agree at
  better than chance on clear pairs.
