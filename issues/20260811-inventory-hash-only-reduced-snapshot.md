# Inventory intermittently misses inventory-complete — hash-only reduced snapshot

**Opened:** 2026-08-11
**Systems:** Stage0, Storage, Operations, Security
**Related:** LLP 0162 §7.2/§8.1/§12, `issues/20260808-s1b-inventory-preserves-fbe-key-material.md`, LLP 0107
**Severity:** intermittent dry/mark failure (A4/A5); fixed image-side

## Symptom

Two back-to-back dry runs, same runner/fix:

| Run | inventory lines (files) | base64 `marker=preserved` lines | b64 bytes | `inventory-complete` |
| --- | --- | --- | --- | --- |
| A (`070601Z`) pass | 76 | 162 | 25.8 KB | present |
| B (`072941Z`) fail | 104 | 180 | 24.7 KB | **absent** (ended at control-plane `tick=10`) |

## Mechanism (from the two runs)

The `/expose-metadata/aconfig/**` tree is **not static** — stock Android adds
flag files between boots (76 → 104 files here). The FBE fix made aconfig the
content-**preserve** allowlist, so each aconfig file streams a `marker=inventory`
line **plus** base64 `marker=preserved` chunk lines. Over the slow ACM serial
(the ~40s enumeration confirms a degraded/latent link, so per-line latency —
not just throughput — is the cost), that variable volume (~280 marker lines +
~25 KB base64) sometimes overruns the stage0 session window before
`inventory-complete` is emitted. It passes when the file count is low, fails
when it is higher — hence intermittent.

## Fix — hash-only reduced snapshot (drop content preservation)

`MARKER_PRESERVE_CONTENT = false`: the reduced snapshot is now a **hash-only
manifest** — one `marker=preserve-policy mode=hash-only` line, then per file a
single `marker=inventory path=… size=… sha256=…`, then `inventory-complete`.
No base64, no per-file skip lines.

Why this is correct, not a weakening of LLP 0107:

- **Forensic baseline intact.** The write only *creates* `/expose-metadata/d6/`;
  it never touches aconfig/vold/etc. A per-file path+size+sha256 manifest is a
  complete pre-write baseline — post-write re-hash proves row 11 ("nothing else
  was written"). Detecting *whether* a file changed needs its hash, not its
  content.
- **Content was never load-bearing.** aconfig is stock flag data, recoverable
  from a stock image; d6 is what we write; vold is key material we must never
  log. So preserving content added no recoverable value the write could destroy.
- **Strictly safer.** No file content (incl. FBE keys) reaches the log at all —
  stronger than the earlier allowlist.
- **Deterministic.** Cuts the stream ~60% by line count (~280 → ~110) and ~43%
  by bytes, so `inventory-complete` fits the window regardless of serial speed
  or aconfig file-count drift.

The allowlist predicate (`marker_path_may_preserve`) and the base64 path are
kept, referenced but gated off, so content preservation can be re-enabled for a
fast link without re-deriving the security policy.

## Coverage guaranteed by the hash-only snapshot (for the run record)

For every file under `/expose-metadata/**` (bounded 512 entries / depth 6):
relative path, byte size, and SHA-256. Plus partition total/used/free and the
d6 budget. This is the pre-write baseline; the acceptance table's row 11 is
satisfied by re-hashing post-write and comparing. No file content is captured.

## Status

Fixed image-side (gate `main.rs`); rebuild gate + 189/190/191, re-pin, re-stage,
fresh dry pass. Move to `issues/closed/` once a dry run deterministically reaches
`inventory-complete`.
