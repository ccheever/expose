# Stage0 safety gate — remaining on-device work

LLP 0138 Workstream B. This file records what items 9 and 10 still need, and
where each hooks into the existing code, so the remainder is a wiring task, not
a design task. Items 1–8 and 11 are implemented (C guards in `expose-tool.c`,
host validator + tests in this directory).

## Item 9 — runtime recipe/policy manifest verification

**Landed (scaffold, fail-closed):**
- `EXPOSE_EXPECTED_RECIPE_SHA256` compile-time macro in `expose-tool.c`
  (default empty → inert).
- A gate at the top of `main()` immediately after the recipe `fopen()` succeeds
  and **before** the read loop. When the macro is non-empty it currently emits
  `event=payload_manifest_verify_unimplemented result=refuse` and exits 1 —
  i.e. a build that asks for verification refuses to run an unverified recipe
  rather than silently skipping the check.

**Remaining:**
1. Add a bounded SHA-256 implementation to the translation unit (no hash
   primitive exists there today; that absence is why the compare is not wired).
   Keep it self-contained — the runner links no external crypto.
2. In the `main()` gate, stream the already-open recipe file through SHA-256,
   `rewind()` it, and compare the digest to `EXPOSE_EXPECTED_RECIPE_SHA256`
   (constant-time compare). On mismatch, emit a distinct `event=` and exit
   non-zero **before** dispatching any command. On match, emit a positive
   attestation event and proceed.
3. Extend the pinned manifest beyond the recipe digest to the **policy** the
   runner enforces locally: the destination allowlist
   (`g_stage0_write_allowlist`) and, for raw-block writes, the permitted
   target/offset/length. The packaging manifest (host validator, item 8) already
   emits recipe hash, max risk class, and destinations; bind the same fields
   here so a recipe/policy/destination/range/preimage mismatch that is *locally
   observable* fail-closes. Device-identity and detached-signature checks are
   also acceptable per the plan; self-hashing and host-only recovery-artifact
   inspection are explicitly **not** the runner's job.
4. Do not add any wall-clock-expiry logic — the plan forbids relying on it in
   early boot.

Hook point: `main()`, the `if (EXPOSE_EXPECTED_RECIPE_SHA256[0] != '\0')` block.

## Item 10 — postimage reread after a raw-block write

**Not started in C (needs the item-6 declaration syntax first).** The current
`cmd_write_block` / `cmd_write_block_from_file` (in `expose-tool.c`) write,
`fsync`, and report success. Item 10 requires, after the write:

1. `fsync`/`fdatasync` the target (already partially present — make it
   mandatory, not a warning).
2. Reread the **exact declared range** through the validated (realpath-resolved)
   path — reopen `O_RDONLY`, `lseek` to the declared offset, read `length`
   bytes.
3. Compare the reread bytes to the declared **postimage hash**. A mismatch,
   short read, partial write, or sync failure must enter an explicit
   failure-and-recovery state and **never** report success. Retain the
   verification result in the evidence channel (`kmsgf` + durable marker).

This depends on the declared `length`, `offset`, and `postimage-hash` fields
that item 6 requires. Those fields do not yet exist in the recipe command
syntax; the host validator enforces them today via the
`# raw-block-declare cmd=... target=... offset=... length=... preimage-hash=...
postimage-hash=... recovery-artifact=... operator-authorization=...` directive
(see `tests/fixtures/rawblock_declared.rc`). To finish item 10, thread those
declared fields into `cmd_write_block*` (a new argument-carrying command form or
an in-band declaration parsed by the runner) and add the reread-and-compare tail
described above.

Hook point: the tail of `cmd_write_block` and `cmd_write_block_from_file`, after
the existing `fsync`/`close`.

## Host-only vs on-device coverage

The host validator and `tests/run_tests.py` cover, on the host:
truncated/over-length lines, argument overflow (as arity violation), malformed
numbers, forbidden destinations, symlink path substitution (via the shared
realpath-parent resolver), and missing/satisfied raw-block declarations.

Only observable **on-device** (asserted here only by grepping the compiled-in
guards): the runner actually refusing an over-length line's tail
(`event=payload_line_too_long`), rejecting argument overflow at the argv[] cap
(`event=payload_arg_overflow`), stopping on the first non-optional failure
(`event=payload_fail_fast_stop`), denying an out-of-allowlist write at the
open() boundary (`event=payload_write_denied`), and the item 9/10 manifest and
postimage checks once wired.
