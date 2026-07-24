# Stock-KMI Gate A-0 Owner Determination — Template

<!-- @ref LLP 0137#stock-kmi-kernel-module-contract — Gate A-0 must authorize every Expose-controlled proprietary-artifact action before qualification -->

**Template status:** `DRAFT_NOT_AUTHORIZED`
**Expected owner:** Charlie Cheever (assigned by LLP 0137; no signature is
present here)
**Scope:** N-CLEAR Tier 3 stock-KMI item-12 qualification and any later use of
the same proprietary artifact set

> **OWNER MUST REVIEW/SIGN.** This template records no legal conclusion,
> grants no authority, and is not legal advice. Copy it to a dated,
> content-addressed determination, replace every `OWNER MUST ...` and
> `pending` value, and sign that completed copy. An unresolved fact,
> restriction, or placeholder means **do not acquire, extract, analyze,
> expose, package, load, or execute the artifact**.

## Record identity

```yaml
schema: stock-kmi-gate-a0-owner-determination-v1
record_status: draft_not_authorized
record_id: "OWNER MUST ASSIGN A UNIQUE DATED ID"
created_utc: "OWNER MUST RECORD"
supersedes_record_id: "OWNER MUST RECORD none OR THE PRIOR RECORD ID"

authority:
  governing_section: "LLP 0137#stock-kmi-kernel-module-contract"
  gate: A-0
  expected_owner: "Charlie Cheever"
  owner_role: "project owner"
  owner_reviewed: false
  owner_signed: false

scope:
  project: Expose
  lane_id: N-CLEAR
  device_product: FroggerPro
  device_model: A069P
  device_serial: "00339362A001843"
  expected_slot: _a
  stock_system_fingerprint: "OWNER MUST PIN THE EXACT STOCK SYSTEM BUILD"
  stock_bootimage_fingerprint: "OWNER MUST PIN THE EXACT STOCK BOOTIMAGE BUILD"
  artifact_inventory_path: "OWNER MUST PIN THE COMPLETE INVENTORY"
  artifact_inventory_sha256: "OWNER MUST RECORD 64 LOWERCASE HEX"
  first_planned_expose_action: "OWNER MUST NAME acquisition|extraction|static_analysis|selection|packaging|stage0_loading|execution"
  first_planned_action_utc: "OWNER MUST RECORD"
```

The device values above are expected values from LLP 0126, not live
attestation. The attended capsule must stop if the live serial, product, or
slot differs.

## Required typed Gate A-0 projection

This is the exact projection consumed as `governance.gate_a0` by
`stock-kmi-audit-v1`. It deliberately remains non-creditable:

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

The owner may replace the values only with these compiler-supported final
classes:

| Field | Final value(s) | What the signed record must establish |
| --- | --- | --- |
| `determination` | `affirmative` | All scoped actions are affirmatively authorized subject to the recorded restrictions. Uncertainty is not affirmative. |
| `lawful_source` | `authorized` | The lawful source and acquisition path of every scoped artifact. |
| `extraction_static_analysis` | `authorized` | The basis and limits for extraction, disassembly, decompilation, symbol/string inspection, and other static analysis. |
| `modified_environment_execution` | `authorized` | The basis and restrictions for selecting, packaging, loading, and executing the artifacts in the modified Expose environment. |
| `provider_exposure` | `authorized`, `restricted`, or `prohibited` | Which tools, model providers, hosted services, and people may receive artifact bytes, derived text, or evidence. |
| `evidence_handling` | `approved` | Storage, access, retention, redaction, publication, and deletion rules for raw and derived evidence. |
| `second_operator_path` | `reproducible` or `single_operator` | A lawful artifact-acquisition/reproduction path for another operator, or an explicit limitation of the evidence to one operator. |
| `legacy_evidence` | `none`, `retrospective_record`, or `quarantined_reacquired` | Treatment of every artifact acquired or analyzed before this prospective gate. |
| `evidence_id` | catalog ID | The audit catalog entry for the completed, owner-signed determination bytes. |

No final `creditable` audit may contain `pending`. The catalog entry must pin
the SHA-256 of the **signed completed copy**, not this template.

## Artifact-by-artifact facts and restrictions

The owner must either enumerate every item below or bind a complete annex by
path and SHA-256. Grouping is allowed only when every artifact in the group has
the same source, terms, rights basis, restrictions, provider policy, and
legacy treatment. The list must cover modules, firmware, source drops,
generated policy inputs, vendor userspace if any, and derived evidence from
the first Expose-controlled action onward.

```yaml
artifact_records:
  - artifact_id: "OWNER MUST RECORD; ADD ONE RECORD PER ARTIFACT OR VALID GROUP"
    artifact_class: "OWNER MUST SELECT module|firmware|source|userspace|policy_input|derived_evidence"
    path_or_manifest_selector: "OWNER MUST RECORD"
    sha256: "OWNER MUST RECORD 64 LOWERCASE HEX"

    source:
      obtained_from: "OWNER MUST RECORD THE ACTUAL SOURCE"
      obtained_at_utc: "OWNER MUST RECORD"
      acquisition_proof_path: "OWNER MUST RECORD"
      acquisition_proof_sha256: "OWNER MUST RECORD 64 LOWERCASE HEX"
      lawful_source_facts: "OWNER MUST REVIEW; NO LEGAL FACT IS ASSERTED BY THIS TEMPLATE"

    terms:
      license_or_terms_identifier: "OWNER MUST RECORD"
      device_or_firmware_restrictions: "OWNER MUST RECORD"
      extraction_static_analysis_limits: "OWNER MUST RECORD"
      modified_environment_execution_limits: "OWNER MUST RECORD"
      redistribution: pending # OWNER MUST SELECT permitted|restricted|prohibited
      qualified_review_reference: "OWNER MUST RECORD none OR A PINNED REVIEW"

    exposure:
      artifact_bytes: pending # OWNER MUST SELECT authorized|restricted|prohibited
      derived_text: pending # OWNER MUST SELECT authorized|restricted|prohibited
      evidence: pending # OWNER MUST SELECT authorized|restricted|prohibited
      permitted_tools_models_providers: []
      prohibited_tools_models_providers: []
      redaction_or_local_only_rules: "OWNER MUST RECORD"

    evidence_handling:
      storage_locations: []
      access_group: "OWNER MUST RECORD"
      retention_rule: "OWNER MUST RECORD"
      publication_rule: "OWNER MUST RECORD"
      deletion_or_quarantine_rule: "OWNER MUST RECORD"

    second_operator:
      classification: pending # OWNER MUST SELECT reproducible|single_operator
      lawful_acquisition_steps: "OWNER MUST RECORD OR EXPLICITLY MARK SINGLE-OPERATOR"
      restrictions: "OWNER MUST RECORD"

    legacy:
      acquired_or_analyzed_before_gate_a0: "OWNER MUST RECORD true|false"
      classification: pending # OWNER MUST SELECT none|retrospective_record|quarantined_reacquired
      retrospective_record_path: "OWNER MUST RECORD none OR PATH"
      retrospective_record_sha256: "OWNER MUST RECORD none OR 64 LOWERCASE HEX"
      quarantine_reacquisition_proof_path: "OWNER MUST RECORD none OR PATH"
      quarantine_reacquisition_proof_sha256: "OWNER MUST RECORD none OR 64 LOWERCASE HEX"
```

The completed record must explicitly reconcile prior composer/module/firmware
analysis. A later signature cannot claim that Gate A-0 existed before those
actions: use a pinned retrospective artifact-specific record, or quarantine
and lawfully reacquire/reanalyze.

## Separately accepted pre-Expose platform firmware

Only firmware demonstrably loaded before any Expose-controlled stage is
outside Gate A-0 execution scope. It is not silently omitted; the stock-KMI
audit requires a non-empty, evidence-backed inventory. Do not place Stage0-
selected or Stage0-requested firmware here.

```yaml
accepted_platform_firmware:
  - artifact_id: "OWNER MUST RECORD"
    component: "OWNER MUST RECORD"
    load_stage: "OWNER MUST SELECT boot_rom|bootloader|secure_world|modem_dsp_pre_expose"
    sha256: "OWNER MUST RECORD 64 LOWERCASE HEX"
    evidence_id: "OWNER MUST RECORD A CATALOG ID"
    owner_reviewed: false
```

## Scope-specific risk decision

This block is separate from the compiler projection. It makes the item-12
qualification risk acceptance explicit without converting the qualification
run into a D6 candidate or creditable run.

```yaml
risk_decision:
  status: pending
  operation_class: runtime_mutation
  allowed_purpose: "bounded attended non-credit item-12 hardening qualification"
  temporary_boot_only: true
  boot_chain_flash_allowed: false
  non_sink_persistent_or_raw_writes_allowed: false
  declared_durable_sink_writes_authorized: pending
  declared_durable_sink_writes_only: true
  run_capsule_requirements: "OWNER MUST REVIEW the attended, exact-hash, claims/locks, bounded-recovery, no-flash profile before execution"
  recovery_requirements: "OWNER MUST REVIEW temporary boot, bounded bootloader/stock return, and separate authorization for any deeper recovery"
  accepted_residual_risks: "OWNER MUST REVIEW AND WRITE; NO ACCEPTANCE EXISTS HERE"
  owner_accepted: false
```

If any recovery action would require flashing, raw storage access, or a
boot-chain write, stop this packet and prepare a separately reviewed recovery
capsule. Qualification itself is temporary `fastboot boot` only.

## Escalation triggers

The owner must stop rather than sign if any of these remain unresolved:

- source or acquisition authority is unclear;
- extraction, reverse-engineering, modified-environment execution, or
  provider exposure is unclear or restricted beyond the proposed operation;
- artifact grouping masks different terms or provenance;
- legacy evidence has neither a retrospective record nor quarantine plus
  lawful reacquisition;
- a second-operator path is claimed without an actual lawful acquisition
  route;
- the proposed evidence handling conflicts with the recorded restrictions; or
- publication or distribution is proposed without the additional qualified
  review required by LLP 0137.

## Owner review and signature

```yaml
owner_signature:
  expected_signer: "Charlie Cheever"
  signer_name: "OWNER MUST REVIEW/SIGN"
  signer_role: "OWNER MUST REVIEW/SIGN"
  decision: pending # OWNER MUST SELECT affirmative OR decline
  signed_at_utc: "OWNER MUST REVIEW/SIGN"
  signature_method: "OWNER MUST REVIEW/SIGN"
  signature_value_or_detached_path: "OWNER MUST REVIEW/SIGN"
  statement: "OWNER MUST REVIEW/SIGN: I reviewed the complete pinned artifact scope, facts, restrictions, legacy treatment, provider exposure, evidence handling, second-operator path, and qualification risk envelope."
```

After signing, hash the final determination bytes and record that SHA-256 in
the external evidence catalog and attended capsule. Do not embed the file's own
digest in itself. If the signature is detached, catalog and pin the detached
signature as a separate artifact too.

**OWNER MUST REVIEW/SIGN — unsigned template ends here.**
