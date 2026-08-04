# N-CLEAR Stock-KMI Gate A-0 Owner Determination — v2, Device-Sourced Route

<!-- @ref LLP 0137#stock-kmi-kernel-module-contract — Gate A-0 must
affirmatively authorize the exact proprietary-artifact scope before the first
Expose-controlled acquisition, receipt, extraction, analysis, packaging,
loading, or execution -->

**Record status:** `DRAFT_NOT_AUTHORIZED`
**Expected owner:** Charlie Cheever
**Created:** 2026-08-04T11:39:40Z
**Supersedes:** `20260724T123438Z-n-clear-stock-kmi-gate-a0-owner-determination`
**Scope:** exact `2601281407`, device-sourced (user extraction), N-CLEAR target

> This working copy grants no authority and is not legal advice. It is
> prepared for owner review. Fields marked `pending_owner` require a decision
> only Charlie can make. The signature block is deliberately unsigned: an
> agent must not sign an owner determination.

## Why this revision exists

The v1 record was built entirely around Nothing **supplying** the exact
`2601281407` service/full package. Every artifact `source.obtained_from` read
`pending_official_nothing_response`, and the record carried a bound
availability-inquiry protocol and a 48-hour support checkpoint.

That premise is dead. On 2026-07-31 Nothing told the owner it does not provide
the exact `2601281407` package to anyone
(`docs/d6-fleet/runs/20260731T090211Z-n-clear-2601281407-exact-package-unavailable-owner-report.md`).

On 2026-08-04 the owner determined that Silver-sourced artifacts satisfy item
12 for an N-CLEAR run
(`issues/20260731-device-sourced-2601281407-acquisition-probe.md`). That
replaces vendor redistribution with **user extraction from a device the owner
owns**, which LLP 0137 treats as a distinct basis:

> `| Community image (distribution posture) | Tier 4 | Accepted per-device
> distribution Decision for any Tier above 1, including redistribution rights
> **or user extraction**, … |` — `llp/0137…:336`

> `- **Proprietary binaries, modules, and firmware** remain local or
>   user-extracted unless documented redistribution rights permit otherwise.`
> — `llp/0137…:1451-1452`

Neither passage adjudicates user extraction as lawful per se; both establish
it as a class distinct from vendor redistribution. The rights basis below is
therefore still an owner determination, not a mechanical consequence.

## Record identity

```yaml
schema: stock-kmi-gate-a0-owner-determination-v1
record_status: draft_not_authorized
record_id: 20260804T113940Z-n-clear-stock-kmi-gate-a0-owner-determination-v2-device-sourced
created_utc: "2026-08-04T11:39:40Z"
supersedes_record_id: 20260724T123438Z-n-clear-stock-kmi-gate-a0-owner-determination

authority:
  governing_section: "LLP 0137#stock-kmi-kernel-module-contract"
  gate: A-0
  expected_owner: "Charlie Cheever"
  owner_role: project_owner
  owner_reviewed: false
  owner_signed: false
```

## Exact scope

```yaml
scope:
  project: Expose
  lane_id: N-CLEAR
  device_product: FroggerPro
  device_model: A069P
  target_device_serial: "00339362A001843"       # N-CLEAR, the run target
  artifact_source_device_serial: "00339362A000940"  # N-SILVER, the byte source
  expected_slot: _a
  stock_system_fingerprint: "Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys"
  stock_bootimage_fingerprint: "Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2601281407:user/release-keys"
  acquisition_class: user_extraction_from_owner_owned_device
  first_planned_expose_action: static_analysis
  first_planned_action_utc: pending_not_scheduled
```

Both units run the same build, so the signed images are expected to be
byte-identical. The owner's determination covers **build-identical,
device-independent** bytes only. Unit-specific values — vbmeta device state,
slot selection, GPT layout, serial/identity pinning — do not transfer and must
be sourced from N-CLEAR itself. Any consumer must disclose that the
build-identical bytes came from N-SILVER.

Out of scope, unchanged from v1: Pink readback `2602042215`; package
`2603231635`; any partial, regional, successor, or mixed-build package. A
`2603231635` rebaseline requires its own determination.

## Required typed Gate A-0 projection

Permitted final classes are fixed by
`docs/d6-fleet/templates/stock-kmi-gate-a0-owner-determination.template.md:72-85`.

```yaml
gate_a0:
  determination: pending_owner              # only `affirmative` is a final class
  lawful_source: pending_owner              # only `authorized` is a final class
  extraction_static_analysis: pending_owner # only `authorized` is a final class
  modified_environment_execution: pending_owner  # only `authorized` is final
  provider_exposure: authorized             # ANSWERED 2026-08-04
  evidence_handling: pending_owner          # only `approved` is a final class
  second_operator_path: single_operator     # ANSWERED 2026-08-04
  legacy_evidence: retrospective_record     # ANSWERED 2026-08-04
  evidence_id: pending_catalog_entry
```

Note the template admits no partial or qualified value for `determination`,
`lawful_source`, `extraction_static_analysis`,
`modified_environment_execution`, or `evidence_handling`. Each is either its
single final class or it stays `pending`. "Uncertainty is not affirmative"
(template `:77`).

## Owner answers received

### Group 3 — Provider and evidence policy: ANSWERED (provisional)

Charlie, 2026-08-04: "AI providers can see whatever firmware derived bytes
they want as far as i'm concerned for now."

Recorded as `provider_exposure: authorized` for the people, tools, models, and
providers already in use on this project, for analysis and processing.

Two boundaries this answer does not cross, because it was not asked about them:

1. **Processing is not publication.** `roms-etc/` is gitignored
   (`.gitignore:170`). That line stays: no firmware bytes or verbatim
   firmware-derived blobs are committed to a repository that pushes to GitHub,
   and no evidence artifact publishes them.
2. **Processing is not redistribution rights.** `llp/0137…:1453-1456`:
   redistribution rights to a binary never launder analysis derived from it.
   Per-module license/provenance classification and GPLv2
   corresponding-source review are untouched.

Marked provisional — the owner said "for now."

### Group 5 — Second operator: ANSWERED

Charlie, 2026-08-04: "someone else could probably do it but no one else is
around right now."

Recorded as `second_operator_path: single_operator`. The acquisition route is
not inherently unreproducible — it is a documented Windows/Firehose readback
(LLP 0109) that another operator with the bench and a unit could perform — but
no second operator is available to attest it, so the evidence is explicitly
limited to one operator rather than claimed reproducible.

### Group 4 — Legacy evidence: ANSWERED, but see the scope note below

Charlie, 2026-08-04: "Pinning is the pragmatic answer and the disclosure
already exists."

Recorded as `legacy_evidence: retrospective_record`. `none` was never
available (`…gate-a0-owner-determination.md:297-301`).

> **Scope correction requiring owner re-confirmation.** When this question was
> put to the owner it was described as "an investigation already read build
> fingerprints and computed hashes from the Silver readback images." That
> materially understated it. The actual legacy corpus is:
>
> 1. **Device firmware extraction by Firehose/EDL readback** — Pink
>    2026-04-13, Silver 2026-04-14 (LLP 0109).
> 2. **Vendor userspace blob extraction from device images** — bundles
>    `vendor-display-extract-20260429T2227Z` and
>    `aiqe-vendorimg-extract-20260504T0030Z`.
> 3. **Function-level static decompilation of stock closed blobs** —
>    approximately **40 run documents**, 2026-04-29 → 2026-05-04, covering
>    `libsdmdal.so`, `libsdedrm.so`, `libsdmcore.so`, `libsdmclient.so`,
>    `libsdmextension.so`, gralloc/QOS/composer binaries, and stock
>    `msm_drm.ko`. This is explicit function-level decompilation, not string
>    inspection: recovered call signatures, opcode/property mappings, ioctl
>    numbers, and payload layouts.
> 4. **DTBO/DT-node decode and payload hashing** from readback images,
>    2026-05-03/04.
> 5. **Fingerprint reading and hashing of the Silver readback images** —
>    2026-07-31, the disclosed act.
> 6. **Static reconstruction from retained stock evidence** — 2026-07-31.
>
> LLP 0137 names case (2)/(3) directly: "Legacy evidence already consumed
> (e.g. the May composer static review, which extracted and analyzed
> proprietary binaries) cannot be governed retroactively by a later signature;
> the rule is prospective" (`llp/0137…:521-528`).
>
> Pinning all of this is still a defensible choice, and quarantining it would
> invalidate most of the display-path corpus. But the owner should re-confirm
> knowing the answer covers ~40 decompilation runs against Qualcomm display
> blobs, not a single fingerprint read.

### Group 6 — Risk: ANSWERED, with preconditions kept separate

Charlie, 2026-08-04: "accept all risks related to devices."

Recorded as owner acceptance of the **residual** risks of the operation class
this determination covers. Deliberately **not** expanded beyond that scope:

```yaml
risk_decision:
  status: owner_accepted_residual_risk_preconditions_outstanding
  operation_class: runtime_mutation
  allowed_purpose: bounded_attended_non_credit_item_12_hardening_qualification
  temporary_boot_only: true
  boot_chain_flash_allowed: false          # unchanged; NOT authorized by this answer
  non_sink_persistent_or_raw_writes_allowed: false
  declared_durable_sink_writes_authorized: true
  declared_durable_sink_writes_only: true
  accepted_residual_risks: owner_accepted_2026_08_04
  owner_accepted: true
```

**Flashing remains out of scope.** A broad sentence must not be read later as
authorizing a boot-chain flash. A failed EDL attempt on N-PINK previously
required a service-package flash that left it on `2602042215`, and it has
never returned to `2601281407` (`llp/0113…:55`). If the owner wants flashing
in scope, that is a separate explicit decision.

**Risk acceptance is not fact substitution.** These remain unmet engineering
preconditions, not risk appetite. Accepting risk does not make an unproven
write location safe:

- no N-CLEAR physical memory range proven safe for the emergency/evidence sink;
- ramoops retrieval unproved;
- retained-memory persistence unproved;
- recovery-reader reload unproved;
- genuine sink independence unproved;
- the 170-module set is not audited.

A run must not proceed on the strength of this signature alone while these
are open.

## Artifact records

```yaml
artifact_records:
  - artifact_id: silver_sourced_2601281407_boot_chain
    artifact_class: firmware
    path_or_manifest_selector: roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-silver-20260414/
    present_on_disk: true
    source:
      obtained_from: user_extraction_n_silver_00339362A000940
      obtained_at_utc: "2026-04-14T03:23:47Z/2026-04-14T03:24:08Z"
      acquisition_method: qualcomm_edl_9008_firehose_readback_nothingflashtool_2_19_0_0
      acquisition_record: llp/0109-nothing-phone-4a-pro-windows-read-only-validation.research.md
      acquisition_log: roms-etc/NothingPhoneUnbrickFiles/LogFiles-silver-20260414/NT_Flash_Log_2026-04-13_11_38_28_968.txt
      chip_serial: "2407142883 (0x8f7a15e3)"
      write_actions_invoked: none
      lawful_source_facts: pending_owner   # see "What is still needed"
    contents_summary:
      complete: [boot_a, boot_b, vendor_boot_a, vendor_boot_b, dtbo_a, dtbo_b,
                 vbmeta_a, vbmeta_b, vbmeta_system_a, vbmeta_system_b,
                 vbmeta_vendor_a, vbmeta_vendor_b, xbl_a, xbl_b,
                 xbl_config_a, xbl_config_b, misc, metadata_1..5,
                 PrimaryGPT_0..5, BackupGPT_0..5]
      absent: [init_boot_a, super]
      absent_reason: >
        init_boot_a was omitted by the operator's interactive GUI partition
        selection on 2026-04-14; the 2026-04-13 Pink session did include it.
        super was never selected. vendor_dlkm and system_dlkm live inside
        super and are therefore absent.
      file_count: 36
      approximate_total_bytes: 1000000000
    recorded_hashes:
      boot_a_boot.img: "b15be8573819b82f2ecd16f54417e7a922279fe7cbcd8d91caec7f6ba2e23219"
      note: >
        This is the only SHA-256 recorded in-repo for this set
        (llp/0114…:4332-4337). Computing the remaining hashes is itself a
        Gate A-0-governed act and must not precede signature.
    exposure:
      artifact_bytes: authorized
      derived_text: authorized
      evidence: authorized
      redaction_or_local_only_rules: local_only_never_committed_roms_etc_gitignored
    evidence_handling:
      storage_locations: [roms-etc/ (gitignored, local), expose-build firmware trees]
      publication_rule: never_publish_verbatim_firmware_or_firmware_derived_blobs
      retention_rule: pending_owner
    second_operator:
      classification: single_operator
      lawful_acquisition_steps: llp/0109 sequence, Windows bench, unit + service tool required
    legacy:
      acquired_or_analyzed_before_gate_a0: true
      classification: retrospective_record

  - artifact_id: extracted_stock_vendor_display_userspace
    artifact_class: userspace
    path_or_manifest_selector: >
      expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/,
      aiqe-vendorimg-extract-20260504T0030Z/
    present_on_disk: true
    source:
      obtained_from: extraction_from_user_extracted_device_images
      obtained_at_utc: "2026-04-29T22:27Z, 2026-05-04T00:30Z"
      lawful_source_facts: pending_owner
    recorded_hashes:
      libsdmcore.so: "f912cf5f77e87f3907a57c940ec8e5b760eebbe188ceaf04468e74093e4a5c87"
      libsdmdal.so: "52c505ba12e380c9d66d949c0bd60a6f088b3cfff82b1a23b13da97095c7bdd3"
      libsdedrm.so: "54497fac32cc7aea62a29a5c844d080c1fc5f4f90bbdf272f275c5947c447861"
      msm_drm.ko: "b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556"
    analysis_already_performed: function_level_decompilation_approximately_40_run_documents
    legacy:
      acquired_or_analyzed_before_gate_a0: true
      classification: retrospective_record

  - artifact_id: matching_2601281407_kernel_source
    artifact_class: source
    path_or_manifest_selector: not_obtained
    present_on_disk: false
    source:
      obtained_from: not_obtained_vendor_route_closed
      lawful_source_facts: n/a_absent
    note: >
      GPLv2 corresponding-source review for any distributed kernel work still
      requires this. It is absent and the vendor route is closed. This does
      not block a local, non-distributed qualification run; it does block
      distribution at Community posture or above.
```

## Pre-Expose platform firmware inventory

```yaml
accepted_platform_firmware:
  - artifact_id: pending_exact_build_inventory
    component: pending
    load_stage: pending
    sha256: pending
    evidence_id: pending
    owner_reviewed: false
```

Still incomplete. Firmware demonstrably loaded before any Expose-controlled
stage (boot ROM, bootloader, TEE/secure world, modem/DSP) is out of Gate A-0
scope and is inventoried here instead — but the exact per-component inventory
needs the build inputs and load-stage evidence.

## What is still needed before this can be signed

1. **Group 1 — Scope confirmation.** Authorize exact `2601281407`
   device-sourced acquisition and qualification, or decline.

2. **Group 2 — Source, terms, and rights basis.** The factual acquisition
   history is filled in above. What remains is the owner's statement of the
   rights basis for: extraction, static analysis and decompilation, selection
   and packaging, Stage0 module loading, and modified-environment execution.
   Note `llp/0137…:501-503`: for distribution at Community posture or above,
   the owner's execution-rights determination **should be supplemented by
   qualified legal review**. That recommendation is unmet and is the one item
   here that an agent genuinely cannot draft.

3. **Group 4 re-confirmation.** See the scope correction above — the answer
   covers ~40 decompilation runs, not one fingerprint read.

4. **`evidence_handling` retention rule.** Storage, access, and deletion
   rules are drafted; retention duration is not stated.

5. **The engineering preconditions** listed under Group 6, which are facts
   rather than decisions.

6. **Catalog entry.** After signature, hash the final bytes externally and
   bind the catalog ID into the qualification capsule. No SHA-256 of this
   record is embedded in itself.

## Owner review and signature

```yaml
owner_signature:
  expected_signer: "Charlie Cheever"
  signer_name: pending
  signer_role: project_owner
  decision: pending
  signed_at_utc: pending
  signature_method: attended_owner_confirmation
  signature_value_or_detached_path: pending
  statement: pending_scope_rights_basis_legacy_reconfirmation_and_retention
```

**Unsigned working copy ends here.** Prepared by agent from repository
evidence on 2026-08-04. The signature block is intentionally untouched.
