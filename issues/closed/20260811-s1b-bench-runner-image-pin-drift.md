# S1b bench runner pinned stale image SHAs vs staged canonical images

**Opened:** 2026-08-11
**Systems:** Operations, Device Support (Nothing s1b / rung 7a), Tooling
**Related:** LLP 0162, `issues/20260811-inventory-hash-only-reduced-snapshot.md`,
main commits `87502a7` (canonical triplet re-pin) / `74f2c31` (canonical gate `c4b4621d`)
**Severity:** would fail-closed a live attended run (caught in preflight, no harm)

## Symptom

The rung-7a dry run on the bench (`build-machine` / `ccheever-minisforum-AI-Series`)
died at `verify_image`: `image SHA-256 mismatch for .../189-dry/boot.img`.

## Root cause — staging drift between images and runner

The three staged images under `/home/ccheever/n-silver-s1b-7a/{189-dry,190-mark,191-readmark}/boot.img`
were refreshed to the **canonical** triplet
(`5fb2fc19… / 2376fab5… / 3a8039a7…`, gate `c4b4621d`, main `87502a7`), but the
bench's s1b runner copies were left pinned to the **superseded hash-only**
triplet (`d59822e169… / a9b6c141… / ecb253b8…`, gate `4efddd56`, main `beab269`):

- `/home/ccheever/expose-s1b-merged-src/scripts/run-n-silver-s1b-7a-attended.sh` — stale (this is the live runner)
- `/home/ccheever/expose-s1b-src/scripts/run-n-silver-s1b-7a-attended.sh` — also stale

Both are **non-git source snapshots** (no `.git`), so they don't pull main's
re-pin. The bench's actual git checkout (`~/projects/expose`) is 931 commits
behind and doesn't contain the runner at all. The canonical triplet is the
correct one (the hash-only build came from a stale tree and does not reproduce
from HEAD; the canonical one does — see the runner comment / `inventory-hash-only` ticket).

## Fix applied

Deployed the reviewed main runner
(`scripts/run-n-silver-s1b-7a-attended.sh`, canonical pins matching the staged
images; diff vs the bench copy was **only** the pin block + its comment, every
line of safety logic identical) to `expose-s1b-merged-src`, keeping a backup at
`…/run-n-silver-s1b-7a-attended.sh.bak-staledrift-20260811`. Re-ran `--dry-run`:
**PASSED** (`inventory-complete` + budget + rasterizer + clean stage0 exit;
N-SILVER returned to stock). `expose-s1b-src` was left stale (not the live path);
update or remove it to avoid confusion.

## Prevention

The image-staging step should deploy the matching runner script alongside the
images (or the bench should run the runner from a git checkout synced to the
re-pin commit), so a canonical re-stage can never leave the runner pinned to a
superseded triplet. Consider having the staging tool write the expected triplet
into a sidecar the runner reads, rather than hard-pinning in two drifting places.

## Resolution (2026-08-12) — RESOLVED

Superseded by the rung-7a landing: the runner was re-pinned twice more (to the
canonical `5fb2fc19` triplet during the fix work, then to the validated fix
triplet `62d0b47b`/`777c8ec3`/`f0f414dc` = images 198/199/200, gate `c438b484`)
and the attended 7a write completed on it. Prevention note (deploy the runner
alongside re-staged images) still stands for the tooling.
