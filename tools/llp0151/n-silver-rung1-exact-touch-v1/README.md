# N-SILVER rung-1 Exact touch v1

This directory defines the implementation candidate for the named LLP 0151
routine-successor profile `n-silver-rung1-exact-touch-v1`. It is deliberately
**not executable and not frozen yet**. The repository is uncommitted by owner
instruction, the final source commit does not exist, and this exact tuple has
not received independent machine review. Those are authorization boundaries,
not paperwork that may be filled in retroactively.

The bounded operation is one temporary `fastboot boot` of an attended N-SILVER
stage0 image, one real-finger tap after the `touch=waiting` marker, and
observation of whether Exact publishes `Count: 1`. It never flashes a
partition, force-loads a module, guesses an evdev number, sends a synthetic
panel event, or claims N-CLEAR credit.

## Operative contract

- Authority: LLP 0151 §Routine successor transaction binding and active LLP
  0157 rung 1 plus §Owner decisions.
- Lane: N-SILVER serial `00339362A000940`; installed build `2601281407`, slot
  `_a` must be re-attested before execution.
- Payload:
  `src/phase0/nothing-builtin-init/payload/expose-rung1-n-silver-exact-touch-target.rc`.
- Touch staging list:
  `src/phase0/nothing-builtin-init/modules/expose-focaltech-touch-modules.load`.
- SGM staging list:
  `src/phase0/nothing-builtin-init/modules/expose-sgm-force-modules.load`.
- Claim ceiling: attended, assembled developer integration on N-SILVER;
  `llp_0147_developer_pixel_proof=false`, `llp_0151_credit=false`, no N-CLEAR
  credit, no item-12 qualification, and no proof of the stock SGM sequence.
- Module rule: the `2603231635` archive may be attempted because D3 loaded that
  archive against `2601281407`, but every insertion uses flags `0`. Any
  vermagic, signature, or symbol-version refusal terminates the run.
- Input rule: `/sys/class/input/event*/device/name` must have exactly one
  `fts_ts` match. Zero and multiple matches are different terminal failures.
- Code-change boundary: the evdev decoder and strict DRM contract are
  unchanged. `EXPOSE_TOUCH_EVDEV` retains path precedence. The new
  `EXPOSE_TOUCH_EVDEV_NAME=fts_ts` branch is explicit opt-in; with both touch
  variables unset, the original synthetic-input path and pixels are unchanged.

The source authority fields that must be frozen together before use are:

```text
expose_commit=<40-hex commit containing this complete tuple>
exact_commit=fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f
profile_review_1=<review artifact identity>
profile_review_2=<review artifact identity, if required by the chosen review contract>
boot_image_sha256=<64-hex>
boot_image_size=<decimal>
exact_binary_sha256=<64-hex>
drm_probe_sha256=<64-hex>
expose_tool_sha256=<64-hex>
sgm_helper_sha256=<64-hex>
ledger_tool_sha256=<64-hex>
```

An empty field, working-tree build, review of different bytes, or hash mismatch
keeps this profile disabled.

The Exact identity above is already concrete. A host-only offline compile of
the integration against that commit passes. The ambient sibling Exact checkout
at `1598d4af18693eba4ceba7a822819f3a69a22a74` does not export the frozen
session API and fails the same compile, so it is explicitly inadmissible for
this profile rather than an available substitute.

## LLP 0151 five-requirement audit

1. **Historical closed transaction: not satisfiable from this checkout.** The
   D3 predecessor is recorded at
   `docs/exact-drm-pixel-runs/20260805T011407Z-n-silver-exact-on-nothing-phone.md`
   with image hash, terminal result, and preserved evidence pointer. It is
   historical input only. But its governing LLP 0120 remains Draft, and the
   repository contains no D3 acceptance record, named consumed slot, or
   append-only ledger. A transaction owner must identify a genuinely closed
   predecessor tuple or explicitly record that no closed Plan slot is being
   succeeded; this candidate must not invent one.
2. **Decision, profile, source commit: partially prepared.** This file binds
   LLP 0151 and the versioned profile name. The source commit and independent
   machine review cannot exist until the owner permits committing the final
   bytes and reviewers examine that exact commit.
3. **Re-attestation: prepared, runtime satisfaction pending.** The runbook
   re-attests lane/serial/build/slot, temporary-boot-only safety, exact artifact
   hashes, DRM-before-touch ordering, no-force module policy, evidence channel,
   attended action, and noncredit claim boundary. These checks become true
   only when recorded immediately before the run.
4. **Fresh identities: prepared, runtime satisfaction pending.** Use one fresh
   transaction ID
   `n-silver-rung1-exact-touch-v1-<YYYYMMDDTHHMMSSZ>-<16-lower-hex>`.
   Derive the artifact root, ACM capture root, boot label, nonce, and append-only
   ledger filename solely from it. Refuse an already-existing path. Never use
   the D3 `acm-163` evidence root as writable state. The profile-local
   `transaction_ledger.py prepare` command enforces and durably records these
   rules before the first device read.
5. **Profile-only closure: specified, runtime satisfaction pending.** The
   terminal record closes only this transaction/profile as `passed`, `failed`,
   or `aborted`. It does not close LLP 0151 or LLP 0157 and cannot alter their
   lifecycle status. `transaction_ledger.py close` hashes the complete regular
   evidence set, rejects symlinks and a second closure, and appends one fsynced
   terminal record.

Therefore none of the five is represented as fully satisfied today. Items 3–5
have complete contracts but require live, fresh evidence; item 2 additionally
requires a commit and review; item 1 needs provenance that is absent from the
host checkout.

<!-- @ref LLP 0151#routine-successor-transaction-binding — Candidate stays fail-closed until commit, review, re-attestation, fresh identities, and profile-only closure all exist. -->
<!-- @ref LLP 0157#owner-decisions — First rung-1 touch run is N-SILVER and tap-only. -->
