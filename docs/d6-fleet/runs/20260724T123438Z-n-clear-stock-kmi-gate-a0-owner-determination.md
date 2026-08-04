# N-CLEAR Stock-KMI Gate A-0 Owner Determination — Working Copy

<!-- @ref LLP 0137#stock-kmi-kernel-module-contract — Gate A-0 must
affirmatively authorize the exact proprietary-artifact scope before the first
Expose-controlled acquisition, receipt, extraction, analysis, packaging,
loading, or execution -->

**Record status:** `DRAFT_NOT_AUTHORIZED`
**Expected owner:** Charlie Cheever
**Created:** 2026-07-24T12:34:38Z
**Scope:** exact N-CLEAR `2601281407` path only

> This working copy grants no authority and is not legal advice. Exact source,
> terms, artifact identities, provider policy, legacy treatment, risk
> acceptance, and owner signature remain unresolved. Do not request transfer,
> receive, open, download, store, extract, analyze, package, load, execute, or
> expose any scoped artifact while this record remains a draft.

## Record identity

```yaml
schema: stock-kmi-gate-a0-owner-determination-v1
record_status: draft_not_authorized
record_id: 20260724T123438Z-n-clear-stock-kmi-gate-a0-owner-determination
created_utc: "2026-07-24T12:34:38Z"
supersedes_record_id: none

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
  device_serial: "00339362A001843"
  expected_slot: _a
  stock_system_fingerprint: "Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys"
  stock_bootimage_fingerprint: "Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2601281407:user/release-keys"
  artifact_inventory_path: docs/d6-fleet/runs/20260724T123438Z-n-clear-2601281407-prospective-artifact-scope.yaml
  artifact_inventory_sha256: "a135c84232d4f6042d8f659e1405ed0473f0ff18c4890259e544186653763943"
  inventory_status: prospective_metadata_only_not_a_received_artifact_inventory
  first_planned_expose_action: acquisition
  first_planned_action_utc: pending_not_scheduled
```

The inventory above pins only the metadata requested in the availability
inquiry. It is intentionally insufficient for a signed receipt/analysis gate.
After Nothing supplies catalog, checksum, provenance, and terms metadata, a
new revision must replace it with the exact receipt-specific inventory before
any artifact transfer.

The following builds are outside this determination:

- Pink readback `2602042215`;
- available package `2603231635`; and
- any partial, regional, successor, or mixed-build package whose complete
  identity differs from the two fingerprints above.

A `2603231635` A/B rebaseline requires a separate Gate A-0 determination,
claims/locks, rollback and AVB review, recovery plan, and attended capsule.

## Bound availability inquiry

```yaml
availability_inquiry:
  path: docs/d6-fleet/runs/20260724T123438Z-nothing-support-2601281407-availability-inquiry-draft.md
  sha256: "b8617201d5c4c7bcd8019cb571f54213e241eb2bfc4c5be163233e94b1ec2b55"
  status: draft_not_placed
  permitted_by_current_no_go: true
  owner_call_authorized: false
  response_channel: pending_owner_selected_voice_only_origin
  response_channel_artifact_ingress_capable: pending
  response_channel_owner_verified: false
  permits_spoken_metadata_only: true
  permits_artifact_transfer: false
  permits_attachment_or_link_access: false
```

The current no-go permits this bounded inquiry protocol; it does not constitute
owner authorization to place the call. The voice-only route may establish
availability, authoritative identity, catalog, checksum, provenance, terms,
and the official later request process. It does not itself authorize
acquisition or receipt. Email, live chat, and contact-form routes remain
blocked because an artifact-bearing response could arrive before operator
rejection. An ordinary mobile call also remains blocked until the owner proves
a call origin with no SMS, MMS, data, voicemail, or other electronic return
destination; caller-ID suppression is not that proof.

## Required typed Gate A-0 projection

Every value remains `pending`. This block is deliberately rejected by the
audit compiler and temporary-boot authorization parser.

```yaml
gate_a0:
  determination: pending
  lawful_source: pending
  extraction_static_analysis: pending
  modified_environment_execution: pending
  provider_exposure: pending
  evidence_handling: pending
  second_operator_path: pending
  legacy_evidence: pending
  evidence_id: pending
```

The only permitted final classes are those in the checked-in
`stock-kmi-gate-a0-owner-determination.template.md`. No uncertainty may be
converted to `affirmative`.

## Prospective artifact groups

These groups describe the facts that must be established. They are not
received artifacts, and their non-hash placeholder values make this working
copy non-final by construction.

```yaml
artifact_records:
  - artifact_id: exact_2601281407_full_or_service_container
    artifact_class: policy_input
    path_or_manifest_selector: official_exact_build_container_not_received
    sha256: pending_not_received
    source:
      obtained_from: pending_official_nothing_response
      obtained_at_utc: pending_not_received
      acquisition_proof_path: pending
      acquisition_proof_sha256: pending
      lawful_source_facts: pending_owner_review
    terms:
      license_or_terms_identifier: pending
      device_or_firmware_restrictions: pending
      extraction_static_analysis_limits: pending
      modified_environment_execution_limits: pending
      redistribution: pending
      qualified_review_reference: pending
    exposure:
      artifact_bytes: pending
      derived_text: pending
      evidence: pending
      permitted_tools_models_providers: []
      prohibited_tools_models_providers: []
      redaction_or_local_only_rules: pending
    evidence_handling:
      storage_locations: []
      access_group: pending
      retention_rule: pending
      publication_rule: pending
      deletion_or_quarantine_rule: pending
    second_operator:
      classification: pending
      lawful_acquisition_steps: pending
      restrictions: pending
    legacy:
      acquired_or_analyzed_before_gate_a0: false
      classification: pending
      retrospective_record_path: none
      retrospective_record_sha256: none
      quarantine_reacquisition_proof_path: pending
      quarantine_reacquisition_proof_sha256: pending

  - artifact_id: exact_2601281407_boot_chain_modules_and_firmware
    artifact_class: policy_input
    path_or_manifest_selector: complete_contents_of_exact_container_not_extracted
    sha256: pending_not_received
    source:
      obtained_from: pending_official_nothing_response
      obtained_at_utc: pending_not_received
      acquisition_proof_path: pending
      acquisition_proof_sha256: pending
      lawful_source_facts: pending_owner_review
    terms:
      license_or_terms_identifier: pending
      device_or_firmware_restrictions: pending
      extraction_static_analysis_limits: pending
      modified_environment_execution_limits: pending
      redistribution: pending
      qualified_review_reference: pending
    exposure:
      artifact_bytes: pending
      derived_text: pending
      evidence: pending
      permitted_tools_models_providers: []
      prohibited_tools_models_providers: []
      redaction_or_local_only_rules: pending
    evidence_handling:
      storage_locations: []
      access_group: pending
      retention_rule: pending
      publication_rule: pending
      deletion_or_quarantine_rule: pending
    second_operator:
      classification: pending
      lawful_acquisition_steps: pending
      restrictions: pending
    legacy:
      acquired_or_analyzed_before_gate_a0: false
      classification: pending
      retrospective_record_path: none
      retrospective_record_sha256: none
      quarantine_reacquisition_proof_path: pending
      quarantine_reacquisition_proof_sha256: pending

  - artifact_id: matching_2601281407_kernel_and_source
    artifact_class: source
    path_or_manifest_selector: official_matching_source_not_received
    sha256: pending_not_received
    source:
      obtained_from: pending_official_nothing_response
      obtained_at_utc: pending_not_received
      acquisition_proof_path: pending
      acquisition_proof_sha256: pending
      lawful_source_facts: pending_owner_review
    terms:
      license_or_terms_identifier: pending
      device_or_firmware_restrictions: pending
      extraction_static_analysis_limits: pending
      modified_environment_execution_limits: pending
      redistribution: pending
      qualified_review_reference: pending
    exposure:
      artifact_bytes: pending
      derived_text: pending
      evidence: pending
      permitted_tools_models_providers: []
      prohibited_tools_models_providers: []
      redaction_or_local_only_rules: pending
    evidence_handling:
      storage_locations: []
      access_group: pending
      retention_rule: pending
      publication_rule: pending
      deletion_or_quarantine_rule: pending
    second_operator:
      classification: pending
      lawful_acquisition_steps: pending
      restrictions: pending
    legacy:
      acquired_or_analyzed_before_gate_a0: false
      classification: pending
      retrospective_record_path: none
      retrospective_record_sha256: none
      quarantine_reacquisition_proof_path: pending
      quarantine_reacquisition_proof_sha256: pending

  - artifact_id: prior_composer_module_and_firmware_evidence
    artifact_class: derived_evidence
    path_or_manifest_selector: legacy_evidence_scope_requires_inventory
    sha256: pending_legacy_inventory
    source:
      obtained_from: prior_project_work_before_gate_a0
      obtained_at_utc: before_20260724T123438Z
      acquisition_proof_path: pending_legacy_inventory
      acquisition_proof_sha256: pending
      lawful_source_facts: pending_retrospective_owner_review
    terms:
      license_or_terms_identifier: pending
      device_or_firmware_restrictions: pending
      extraction_static_analysis_limits: pending
      modified_environment_execution_limits: pending
      redistribution: pending
      qualified_review_reference: pending
    exposure:
      artifact_bytes: pending
      derived_text: pending
      evidence: pending
      permitted_tools_models_providers: []
      prohibited_tools_models_providers: []
      redaction_or_local_only_rules: pending
    evidence_handling:
      storage_locations: []
      access_group: pending
      retention_rule: pending
      publication_rule: pending
      deletion_or_quarantine_rule: pending
    second_operator:
      classification: pending
      lawful_acquisition_steps: pending
      restrictions: pending
    legacy:
      acquired_or_analyzed_before_gate_a0: true
      classification: pending
      retrospective_record_path: pending_or_none
      retrospective_record_sha256: pending_or_none
      quarantine_reacquisition_proof_path: pending_or_none
      quarantine_reacquisition_proof_sha256: pending_or_none
```

`legacy_evidence: none` is not available: the repository records prior
composer/module/firmware analysis. The owner must choose and substantiate
either an artifact-specific retrospective record or quarantine plus lawful
reacquisition/reanalysis.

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

This inventory cannot be completed without exact build inputs and evidence of
the load stage. Stage0-selected or Stage0-requested firmware cannot be placed
here.

## Scope-specific risk decision

The mechanical envelope is prefilled; acceptance remains pending.

```yaml
risk_decision:
  status: pending
  operation_class: runtime_mutation
  allowed_purpose: bounded_attended_non_credit_item_12_hardening_qualification
  temporary_boot_only: true
  boot_chain_flash_allowed: false
  non_sink_persistent_or_raw_writes_allowed: false
  declared_durable_sink_writes_authorized: pending
  declared_durable_sink_writes_only: true
  durable_sink_scope:
    - exact_bounded_sink_0_record
    - exact_bounded_sink_1_record
  run_capsule_requirements: exact_hashes_live_claims_atomic_locks_bounded_recovery_no_flash
  recovery_requirements: temporary_boot_bounded_bootloader_or_stock_return_deeper_recovery_separately_authorized
  accepted_residual_risks: pending_owner_review
  owner_accepted: false
```

Current facts prevent acceptance: the exact package and module roots are
absent; the 170-module set is unaudited; no N-CLEAR emergency-record range is
proven safe; ramoops retrieval, retained-memory persistence, recovery-reader
reload, and genuine sink independence remain unproved.

## Owner-only decisions

The owner must answer all six groups. An unanswered or qualified answer keeps
this record non-authorizing.

1. **Scope:** authorize only exact N-CLEAR `2601281407` acquisition and later
   qualification, or decline? A `2603231635` rebaseline is not included.
2. **Source and terms:** for each final artifact group, what official source,
   acquisition proof, terms, restrictions, and rights basis authorize
   acquisition, extraction/static analysis, selection/packaging, Stage0
   loading, and modified-environment execution?
3. **Provider and evidence policy:** are artifact bytes, derived text, and
   evidence `authorized`, `restricted`, or `prohibited` for each named person,
   tool, model, and provider? What storage, access, retention, redaction,
   publication, deletion, and local-only rules apply?
4. **Legacy evidence:** create a pinned retrospective artifact-specific record,
   or quarantine and lawfully reacquire/reanalyze?
5. **Second operator:** record a real reproducible lawful acquisition route, or
   explicitly classify this evidence `single_operator`?
6. **Risk and signature:** after the exact artifacts and sink/recovery proofs
   exist, does Charlie accept the bounded runtime-mutation, declared sink
   writes, kernel/reset/retained-memory residual risks, and recovery limits,
   then affirm and sign?

## Owner answers received

Answers recorded as they arrive. This section does not sign the record and
does not make it authorizing; groups still marked pending keep it
non-authorizing under the rule stated above.

### Group 3 — Provider and evidence policy: ANSWERED 2026-08-04 (provisional)

Charlie's words: "AI providers can see whatever firmware derived bytes they
want as far as i'm concerned for now."

Recorded as: artifact bytes, derived text, and derived evidence are
`authorized` for the named people, tools, models, and providers already in use
on this project, for analysis and processing.

Two boundaries this answer does **not** cross, because it was not asked about
them and they are separable decisions:

1. **Processing is not publication.** Sending bytes to a provider for analysis
   is distinct from publishing them. `roms-etc/` is gitignored
   (`.gitignore:170`), which is the project's existing line between the two.
   That line stays until an owner says otherwise: no firmware bytes or
   verbatim firmware-derived blobs get committed to a repository that pushes
   to GitHub, and no evidence artifact publishes them.
2. **Processing is not redistribution rights.** LLP 0137 still requires
   per-module source/license/provenance/redistribution classification, and
   distribution above Tier 1 still requires either redistribution rights or
   user extraction plus GPLv2 corresponding-source review. This answer does
   not satisfy that and does not waive it.

Marked **provisional** because the owner said "for now." Revisit before any
public evidence claim, release, or third-party handoff.

### Groups 1, 2, 4, 5, 6 — pending

Scope; source/terms/rights basis; legacy-evidence treatment; second operator
versus `single_operator`; and risk acceptance plus signature all remain
unanswered.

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
  statement: pending_complete_scope_facts_restrictions_legacy_provider_evidence_second_operator_and_risk_review
```

No SHA-256 of this record is embedded in itself. After every factual field is
complete and the owner signs, hash the final bytes externally, create the
catalog entry, and bind that catalog ID/hash into the qualification capsule.

## 48-hour checkpoint

**Checkpoint:** 2026-07-26T12:34:38Z

- Support confirmation with sufficient metadata leads to a new
  receipt-specific Gate A-0 revision; it does not make this draft affirmative.
- Unavailability or timeout leads to an owner decision between a separately
  authorized complete `2603231635` A/B rebaseline and the host/native path.
- No outcome automatically authorizes transfer, rebaseline, flashing, or a
  phone run.

**Unsigned working copy ends here.**
