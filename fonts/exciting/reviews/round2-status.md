# Per-glyph critique loop — status after verification round 1

> Historical snapshot. Final outcome (all 52 signed off) is in
> [FINAL-STATUS.md](./FINAL-STATUS.md).

## Signed off (verifier said fixed, no remaining defects)
b i j l m n o t u v x z — B C D E F G H I L T V W Y Z

(V/W carry a ~1px vestigial foot flare noted as sub-visible; crossing overlap
since reduced 0.05→0.02 DIAG to flatten it.)

## Recorded design decisions (accepted, documented, not defects)
- l stays a plain bar (Chicago-faithful); Il1 ambiguity accepted.
- Flat crests at exact x-height for all arch glyphs (n h m r): arches align
  with flat stems; only true rounds overshoot. Resolves the contradictory
  n-vs-h verifier rulings; overrules the h note.
- p/q keep flat stem tops at x-height beside overshooting bowls — the exact
  configuration the verifier accepted at b/d's baselines.
- q-vs-p (and d-vs-b) stem weight delta ≈ 0.45px is pixel-phase of mirrored
  positions, per the N verifier's finding of the same artifact; not chased.
- i/j dot at 84% stem width: consistent pair, recorded as family choice.
- k leg angle now matched to arm (was flagged as unmatched compensation).

## Fixes applied since round 1, awaiting verification round 2
- a d g q b p: bowl walls to ~full stem weight (counter_scale 0.97)
- k: leg angle matched; springs at stem edge
- r: arm rebuilt as flat bar (kills the junction scoop)
- s: rings deepened so flat walls span the waist; cuts realigned
- w: widened to 0.88, middles thinned to 0.88 (counter interleave)
- y: arm buried into tail line above baseline (knuckle fix)
- A: apex overlap corrected (0.45 DIAG) after slot regression
- K: vertex to 52%, leg matched, foot extended
- M N: diagonals run to exact cap/baseline with flat cuts (no extensions)
- P R: mid bar lowered (taller counters); R leg spring under the bar band
- Q: tail entry below counter bottom (no trapped whites)
- S: rings deepened like s (waist bite)
- U: taper removed (the 19.8→17.5 narrowing WAS the taper)
- X: crossing insets swapped to lift it above centre
- c e f g: delegated to codex iteration against pixel criteria (in flight)

## Open items after codex round
- O counter 0.25px off-centre (sub-pixel; likely accept)
- P/R counter corner chamfer-vs-turn mismatch (expander corner asymmetry)
