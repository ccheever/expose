# N-CLEAR `2601281407` Exact Package — Owner-Reported Unavailability

<!-- @ref LLP 0137#stock-kmi-kernel-module-contract — records an availability
outcome only; it authorizes no artifact, rebaseline, or phone action -->

**Status:** `OWNER_REPORTED_EXACT_UNAVAILABLE`
**Recorded:** 2026-07-31T09:02:11Z
**Lane:** N-CLEAR (`00339362A001843`)
**Authorizes artifact receipt or access:** no
**Authorizes rebaseline:** no
**Authorizes phone action:** no

## What the owner reported

Charlie asked Nothing for the exact `2601281407` service/full package and was
told that Nothing does not provide that package to anyone.

This maps to outcome `exact_unavailable` in the outcome list of
`docs/d6-fleet/runs/20260724T123438Z-nothing-support-2601281407-voice-call-record.md`.

## Provenance and limits of this record

This is an owner report, not a completed contemporaneous inquiry record. The
distinction matters and must not be smoothed over later:

- The pinned voice inquiry was never placed. That record remains
  `DEFERRED_NOT_PLACED`, per the 2026-07-24 owner decision that no verified
  voice-only origin was available.
- The contact therefore did not run through the reviewed call script
  (`…availability-inquiry-draft.md`, SHA-256
  `b8617201d5c4c7bcd8019cb571f54213e241eb2bfc4c5be163233e94b1ec2b55`), and the
  script's origin, return-channel, and response-handling controls were not in
  force.
- No support agent identifier, case identifier, catalog identifier, provenance
  metadata, checksum metadata, signature status, or terms were captured.
- No artifact, link, attachment, credential, or download was offered, received,
  opened, stored, extracted, or analyzed.

Consequently this record supports exactly one conclusion — that the exact-build
acquisition path from Nothing support is closed — and supports no positive
claim about package identity, provenance, or terms.

## Consequence under the standing decision rule

The same rule appears in three places
(`…availability-inquiry-draft.md:126-131`,
`…voice-call-record.md:108-111`,
`…gate-a0-owner-determination.md:391-397`): unavailability does not authorize
substituting an adjacent build, and it forces one explicit owner choice between

1. a separately authorized complete `2603231635` A/B rebaseline, requiring its
   own Gate A-0 determination, claims/locks, package/AVB/rollback review,
   recovery plan, and attended capsule — persistent, with unproven rollback,
   and with adjacent-build evidence unable to carry forward; and
2. the host/native path.

The choice remains open. Nothing in this record makes it.

## Third option the decision rule does not consider

Neither documented fallback considers acquiring the exact `2601281407` boot
chain and module-bearing roots by extraction from a device already running that
build. That option should be evaluated before the owner chooses, because most
of the work is already done and nobody appears to have noticed.

`roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-silver-20260414/` holds a
Firehose readback from **N-SILVER**, which runs the same `2601281407` build
(`docs/d6-fleet/lanes/n-silver.md:16`). It covers slot-A `boot_a`,
`vendor_boot_a` — itself a module-bearing root carrying the 121-entry
`modules.load` — `dtbo_a`, the three `vbmeta` images, `xbl_a`, `xbl_config_a`,
`misc`, `metadata_1`…`5`, and full GPTs. The gap is two partitions:
`init_boot_a` (`llp/0111…:520-527`) and `super`, which holds `vendor_dlkm` and
`system_dlkm`.

This did not surface earlier because `roms-etc/` is gitignored
(`.gitignore:170`) and so is invisible to repository search.

It also needs reconciling with `…item12-bench-no-go.md:39-42`, which records
that no exact `2601281407` boot-chain container set was found in the local
workspace. That holds for "complete" and for "N-CLEAR-sourced"; it does not hold
for "exists". Whether Silver-sourced artifacts can serve an N-CLEAR run is an
open owner/contract question, since unit-specific values such as vbmeta device
state, slot, and GPT plainly do not transfer.

Scoped in `issues/20260731-device-sourced-2601281407-acquisition-probe.md`.
Not a recommendation to act, and it authorizes nothing.

## Follow-up

- Item 12's remaining checklist (necessity audit, dual-sink provisioning and
  independence, exact-identity pinning, attended qualification boot) survives
  this outcome unchanged and must be satisfied against whichever build is
  finally selected.
- The 2026-08-05 item-12 hard cutoff is unchanged. Its miss-default is
  self-executing and needs no owner action (`llp/0137…:568-574`).
