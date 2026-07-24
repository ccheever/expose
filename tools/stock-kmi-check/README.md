# Stock-KMI audit compiler

This host-only tool turns a reviewed multi-root module audit into the bounded
manifest consumed by Stage0. It reads files and writes build artifacts; it does
not use `adb`, `fastboot`, module syscalls, or a phone.

```sh
python3 tools/stock-kmi-check/stock_kmi_check.py compile \
  --spec /path/to/audit.json \
  --mode qualification \
  --output-dir /path/to/output
```

Use `--mode creditable` only after claimed-necessary module evidence, rights
and lifecycle governance, identities, and both pre-transaction sink proofs are
complete. Qualification mode may carry literal `pending` evidence and typed
classifications, but both `runtime.manifest` and `audit-report.json` label that
result non-creditable.

## Outputs

- `runtime.manifest` is canonical `stock-kmi-manifest-v1` TSV. Its record order
  is header, mode, sorted identities, policy, sink 0/1, indexed modules, sorted
  parameters, sorted firmware, and exact end counts. Variable strings are
  lowercase even-length hex and the file always ends in one LF. Module records
  carry the reviewed `sig_ok=0|sig_ok=1` class. V1 firmware records are
  restricted to reviewed synchronous requests.
- `copy-plan.tsv` contains no header. Each line is
  `module|firmware<TAB>absolute-host-source<TAB>absolute-initramfs-destination<TAB>sha256`.
  The builder must hash the copied destination again before packaging.
- `build.env` contains the fixed trusted `NAME=VALUE` assignments consumed by
  the builder. Values are restricted to `[A-Za-z0-9_./:-]+`; the file contains
  no quoting, expansion, or commands. It has 17 fixed keys: the original
  identity/sink keys plus sink-1 major, minor, sysfs-identity SHA-256, and
  provisioning-proof SHA-256.
- `audit-report.json` is sorted, compact JSON with the spec digest, verified
  root containers, deterministic boot-chain digest, inventory counts and
  metadata pins, exact admitted union and signature/empirical status, firmware
  request evidence, the digest-verified proof catalog and its uses, sink
  proofs, qualification label, and output digests.

No output file is created on a validation rejection.

## Input API: `stock-kmi-audit-v1`

The JSON file must end in LF, contain no duplicate or unknown keys, and use
printable ASCII strings. All pins named `sha256` are exactly 64 lowercase hex
characters. Relative host paths are resolved against the JSON file; absolute
host paths are also accepted. Runtime destinations are canonical absolute
paths.

Top-level object:

```text
schema                    "stock-kmi-audit-v1"
evidence_catalog          regular proof files and their pinned SHA-256 values
governance                Gate A-0, platform firmware, owners, lifecycle gate
identity                  object of reviewed/observed identity pairs
boot_chain                complete boot-chain root inventory
artifacts                 every module file in every module-bearing root
dependency_resolutions    explicit cross-root modules.dep resolutions
cycle_justifications      documented dependency SCCs (see below)
subsystems                function-specific roots and rationales
admission                 exact closure, load order, arguments, parameters,
                          and empirical state
firmware                   complete firmware request/store inventory
signature_policy          signature/fallback/expected-taint policy
evidence_sinks            exactly two pre-transaction evidence paths
```

Each identity value is
`{"reviewed": "...", "observed": "...", "evidence_id": "catalog-id"}`. The
two values must match, and the evidence ID must resolve to a verified catalog
artifact (or be literal `pending` only in qualification mode). Required
identity keys are:

```text
stock_build                 kernel_release
kernel_source_sha256        kernel_config_sha256
compiler                    compiler_sha256
kmi_sha256                  abi_sha256
slot                        boot_chain_sha256
bootconfig_sha256           bootloader_version
cmdline_sha256              device_tree_sha256
module_signing_cert_sha256  vbmeta_device_state
vbmeta_sha256               verified_boot_state
```

`slot` is exactly `_a` or `_b`; `vbmeta_device_state` is `locked` or
`unlocked`; and `verified_boot_state` is `green`, `yellow`, or `orange`.
Stage0 reads those values plus `bootloader_version` and `vbmeta_sha256`
directly from the exact hashed `/proc/bootconfig` bytes. This makes the
stock-build/slot predicate a bootloader-provided runtime observation rather
than only a compile-time claim. Additional, identifier-named identity pairs
are allowed. Ambiguous values such as `unknown`, `current`, `latest`, or `*`
are rejected.

`boot_chain_sha256` is not a free matching-string assertion. The compiler
derives it from the reviewed root inventory and requires both identity values
to equal that result. The preimage is printable ASCII JSON plus one LF:

```text
{"roots":[ROOTS_SORTED_BY_ID],"schema":"stock-kmi-boot-chain-inventory-v1"}\n
```

JSON keys are sorted with no spaces. Each root object contains exactly
`artifact_id`, `artifact_sha256`, `id`, `kind`, `partition`, `slot`, and
`state`. This binds additions, removals, slots, absence claims, artifact IDs,
and verified container hashes without binding machine-local extraction paths.

### Evidence catalog

Every non-pending evidence reference resolves through `evidence_catalog`:

```json
{
  "id": "display-loo-001",
  "path": "proofs/display-loo-001.txt",
  "sha256": "64-lowercase-hex"
}
```

The compiler requires the path to be a non-empty regular file (not a symlink)
of at most 2 MiB, hashes it, and compares the bytes to the pin. IDs and source
paths are unique.
The catalog covers every identity assertion, root inventory proof, every
metadata-absence proof, cross-root resolution and cycle evidence, subsystem
rationale evidence, necessary-module and module-signature evidence, firmware
request evidence, and sink proof. A non-`pending` reference missing from the
catalog always fails. Literal `pending` is allowed only in qualification mode,
whose outputs remain mechanically labeled non-creditable. In creditable mode
every such reference must resolve to verified bytes.

### Governance

`governance.gate_a0` is required and typed. It records an `affirmative`
determination; `authorized` lawful-source, extraction/static-analysis, and
modified-environment execution states; `authorized|restricted|prohibited`
provider exposure; `approved` evidence handling; a
`reproducible|single_operator` second-operator path; and
`none|retrospective_record|quarantined_reacquired` legacy-evidence treatment.
One catalog artifact is the owner-signed determination covering those fields.

`accepted_platform_firmware` is a non-empty, separately reported list of
artifact ID, component, SHA-256, proof, and a demonstrably pre-Expose load
stage (`boot_rom`, `bootloader`, `secure_world`, or
`modem_dsp_pre_expose`). `update_security` requires an owner and review
trigger. `lifecycle_gate` requires an owner, trigger, and one of
`native_replacement`, `device_demotion`, or `device_retirement`. Each record is
catalog-backed. Their typed values and evidence IDs may be literal `pending`
only in qualification mode; they cannot produce a creditable report.

`boot_chain` has three completeness assertions, two catalog-backed discovery
proofs, and `roots`:

```json
{
  "inventory_complete": true,
  "dlkm_partitions_complete": true,
  "vendor_ramdisk_fragments_complete": true,
  "dlkm_discovery_evidence_id": "partition-inventory-proof",
  "vendor_fragment_discovery_evidence_id": "fragment-inventory-proof",
  "roots": []
}
```

The inventory contains exactly one stock `boot`, `vendor_kernel_boot`,
`vendor_boot`, and `init_boot` partition root; explicit `vendor_dlkm`,
`system_dlkm`, `odm_dlkm`, `system_ext_dlkm`, and `product_dlkm` roots; every
additional discovered `*_dlkm` root; and one or more
`vendor_ramdisk_fragment` roots. A root may be `module-bearing`,
`non-module-bearing`, or `absent`, so absence is recorded rather than inferred:

```json
{
  "id": "vendor-dlkm-a",
  "kind": "dlkm",
  "partition": "vendor_dlkm",
  "slot": "_a",
  "state": "module-bearing",
  "artifact_id": "vendor-dlkm-build-id",
  "artifact_sha256": "64-lowercase-hex",
  "container_path": "containers/vendor_dlkm.img",
  "directory": "extracted/vendor_dlkm",
  "evidence_id": "inventory-proof-id",
  "metadata": {
    "modules_dep": {
      "state": "present",
      "path": "lib/modules/modules.dep",
      "sha256": "64-lowercase-hex"
    },
    "modules_softdep": {
      "state": "absent",
      "evidence_id": "softdep-absence-proof"
    },
    "modules_load": {
      "state": "present",
      "path": "lib/modules/modules.load",
      "sha256": "64-lowercase-hex"
    },
    "ueventd": {
      "state": "absent",
      "evidence_id": "ueventd-absence-proof"
    }
  }
}
```

Every non-absent root supplies `container_path`; the compiler hashes that
non-empty regular source artifact and requires it to equal `artifact_sha256`.
The builtin-initramfs builder additionally requires its actual stock
`boot.img` input to match the reviewed `boot` root before repacking it; the
source-kernel builder receives that digest, creates a private verified
snapshot, and rechecks the snapshot before and after unpacking.
An absent root uses `"artifact_sha256": "absent"`, null `container_path` and
`directory`, a cataloged inventory evidence ID, and cataloged explicit absence
declarations for all four metadata inputs (`modules.dep`, `modules.softdep`,
`modules.load`, and `ueventd`). A non-module-bearing root still
supplies and pins its container, but uses null `directory` and absent metadata.
Every `.ko`, `.ko.gz`, `.ko.xz`, or `.ko.zst` beneath a module-bearing
directory must have one `artifacts` record:

```json
{
  "kernel_name": "msm_drm",
  "source_root_id": "vendor-dlkm-a",
  "path": "lib/modules/msm-drm.ko",
  "sha256": "64-lowercase-hex",
  "artifact_id": "vendor-dlkm-msm-drm",
  "compliance": {
    "source_class": "stock_binary",
    "license_expression": "GPL-2.0-only",
    "provenance": "reviewed stock image and extraction record",
    "redistribution": "restricted",
    "evidence_id": "msm-drm-provenance-proof"
  }
}
```

Artifact IDs are globally unique; identity is root plus relative path. Duplicate
kernel names or relative paths in different roots are retained in inventory.
Admission selects one exact artifact ID/root/path, and ambiguity is rejected
only when resolving or constructing the union. The filename (with `-`
normalized to `_`) must match `kernel_name`. Manifest v1 accepts only raw
`.ko` files because Stage0 loads with flags zero; discovered `.ko.gz`, `.ko.xz`,
or `.ko.zst` artifacts are inventoried but compilation rejects them. A module
source must be a non-empty regular file no larger than 128 MiB; it is hashed by
the compiler and must equal the pin.

Every module and firmware input has a `compliance` object. `source_class` is
`stock_binary`, `source_built`, or `third_party_binary`; `license_expression`
and `provenance` are explicit printable reviewed strings; `redistribution` is
`permitted`, `restricted`, or `prohibited`; and `evidence_id` resolves to the
catalog. All four classification values plus the proof may be `pending` only
in qualification mode.

Each unresolved `modules.dep` RHS needs one exact cross-root resolution:

```json
{
  "from_root_id": "vkb-a",
  "from_module": "consumer",
  "dependency_path": "kernel/provider.ko",
  "to_root_id": "vendor-dlkm-a",
  "to_path": "lib/modules/provider.ko",
  "rationale": "why this is the reviewed artifact",
  "evidence_id": "resolution-proof-id"
}
```

Overrides are rejected when a same-root artifact exists, and unused
resolutions are rejected. `modules.load` and `modules.softdep` entries must
resolve to inventoried artifacts. Hard and soft-pre dependencies are prior
load constraints; soft-post members are added to the closure and ordered after
their primary.

`cycle_justifications` records exact artifact-ID SCC membership, rationale,
and evidence ID. `stock-kmi-manifest-v1` has no linear-cut representation, so
the compiler still rejects a justified load-order SCC instead of emitting a
runtime-invalid manifest. The justification changes the diagnostic from
“unreviewed cycle” to “reviewed but unrepresentable”; a future manifest version would need an
explicit reviewed cut before admitting one.

Each subsystem names one or more functional root artifact IDs:

```json
{
  "id": "display",
  "rationale": "DSI/panel/DRM/SDE roots needed by the D6 display tranche",
  "root_modules": ["vendor-dlkm-msm-drm"],
  "evidence_id": "display-root-review"
}
```

Subsystem roots and `admission.load_order` name globally unique artifact IDs,
not kernel names. `admission.load_order` and `admission.modules` must each equal
the compiler's artifact-ID closure exactly. A module record repeats the exact
root/path selector so a duplicate name in another root cannot be substituted:

```json
{
  "kernel_name": "msm_drm",
  "artifact_id": "vendor-dlkm-msm-drm",
  "source_root_id": "vendor-dlkm-a",
  "source_path": "lib/modules/msm-drm.ko",
  "staged_path": "/lib/modules/stock-kmi/msm-drm.ko",
  "args": "dsi_display0=qcom,mdss_dsi_panel",
  "expected_parameters": {
    "dsi_display0": "qcom,mdss_dsi_panel"
  },
  "dependency_closed": true,
  "expected_sig_ok": true,
  "signature_evidence_id": "msm-drm-signature-class-001",
  "empirical": {
    "status": "necessary",
    "method": "leave_one_out",
    "evidence_id": "display-loo-001"
  }
}
```

Arguments are either empty or single-space-separated `identifier=value`
tokens, without quoting or duplicate keys. Every argument key must have an
expected effective parameter value; extra expected parameters may attest
defaults. Empirical methods are `request_module`, `leave_one_out`,
`controlled_failure`, or `bench_observation`. Qualification mode additionally
allows status/method and evidence ID `pending`.

Graph-required dependencies that have no empirical necessity claim use
`{"status":"dependency_only","method":"dependency_graph","evidence_id":null}`.
They remain dependency-closed but are never reported as empirically necessary.
A subsystem root cannot be `dependency_only`.

`expected_sig_ok` is a required boolean for each admitted module. Its
`signature_evidence_id` must resolve to a cataloged proof in creditable mode
(or may be literal `pending` in qualification mode). The runtime record emits
the exact reviewed class as `sig_ok=0` or `sig_ok=1`; it is never inferred from
the global signature-policy switch.

Firmware records bind the kernel request name to an immutable staged file:

```json
{
  "request_path": "qcom/panel.bin",
  "source_path": "firmware/panel.bin",
  "staged_path": "/lib/firmware/qcom/panel.bin",
  "sha256": "64-lowercase-hex",
  "requester_module": "msm_drm",
  "request_timing": "synchronous",
  "evidence_id": "firmware-request-observation",
  "compliance": {
    "source_class": "stock_binary",
    "license_expression": "LicenseRef-Vendor-Firmware",
    "provenance": "reviewed stock firmware partition",
    "redistribution": "restricted",
    "evidence_id": "panel-firmware-provenance"
  }
}
```

Manifest V1 accepts only `synchronous` timing, and the requester must be in
the exact admitted union. Late or asynchronous firmware is a V1
qualification blocker: it needs a future monitor/credit-boundary design and
cannot be represented as a current qualification or creditable manifest. The
source must be a non-empty regular file no larger than 128 MiB, matching the
Stage0 per-artifact bound; its digest is checked. The hardened kernel build
also requires `CONFIG_EXTRA_FIRMWARE=""`, and Stage0 requires the live
`firmware_class.path` override to be empty before insertion and again at the
credit boundary. Thus a traced request cannot silently resolve to built-in
bytes or a redirected directory outside the attested read-only store.

The signature policy is:

```json
{
  "module_sig_protect": true,
  "firmware_fallback_disabled": true,
  "expected_taint": 0
}
```

Both booleans must remain true. Expected taint is an unsigned decimal value.

Exactly two sink records with indices 0 and 1 are required:

```json
{
  "index": 0,
  "kind": "pmsg",
  "path": "/dev/pmsg0",
  "independence_id": "reserved-ramoops-region",
  "proof_id": "pmsg-retrieval-proof-001",
  "pre_transaction": true,
  "required_modules": [],
  "provisioning": null
}
```

Supported kinds are `pmsg` and `reserved_memory`. Sink 0 is
exactly `pmsg` at `/dev/pmsg0`; sink 1 must be a non-`pmsg` channel. Paths
backed by data/metadata/system/vendor mounts, block devices, temporary/runtime
paths, or `/lib` are rejected. Paths, independence IDs, catalog IDs, and
verified proof digests must differ in creditable mode. The runtime manifest
carries the cataloged proof artifact's SHA-256, not its human-readable catalog
ID. Qualification mode permits literal `pending`. Names alone do not prove
physical independence: the two regular artifacts remain reviewed
bench/infrastructure proof inputs.

Sink 1 additionally has reviewed production provisioning:

```json
{
  "index": 1,
  "kind": "reserved_memory",
  "path": "/dev/expose-emergency-record",
  "independence_id": "built-in-emergency-record",
  "proof_id": "sink1-retrieval-proof",
  "pre_transaction": true,
  "required_modules": [],
  "provisioning": {
    "major": 240,
    "minor": 0,
    "driver_builtin": true,
    "sysfs_identity_sha256": "64-lowercase-hex",
    "evidence_id": "sink1-device-provisioning-proof"
  }
}
```

Major is 1..4095 and minor is 0..1048575. `driver_builtin` must be true,
and the empty `required_modules` proves the sink does not depend on the closure
under test. `sysfs_identity_sha256` is SHA-256 of exactly these bytes, with no
NUL or trailing bytes:

```text
stock-kmi-sink1-sysfs-v2\n
major=<canonical decimal>\n
minor=<canonical decimal>\n
link-size=<canonical decimal byte count>\n
<raw readlink(/sys/dev/char/MAJOR:MINOR) bytes>\n
uevent-size=<canonical decimal byte count>\n
<raw /sys/dev/char/MAJOR:MINOR/uevent bytes>
attribute-count=6\n
attribute=format\n
value-size=<canonical decimal byte count>\n
<raw format bytes>
attribute=physical_address\n
value-size=<canonical decimal byte count>\n
<raw physical_address bytes>
attribute=region_size\n
value-size=<canonical decimal byte count>\n
<raw region_size bytes>
attribute=slot_size\n
value-size=<canonical decimal byte count>\n
<raw slot_size bytes>
attribute=max_payload\n
value-size=<canonical decimal byte count>\n
<raw max_payload bytes>
attribute=provisioning_sha256\n
value-size=<canonical decimal byte count>\n
<raw provisioning_sha256 bytes>
```

The link must be 1..4096 printable ASCII bytes without CR/LF/NUL. The uevent
must be 1..16384 bytes, end in LF, contain no CR/NUL, and consist of printable
ASCII lines. Each attribute is the exact newline-terminated sysfs value. Stage0
also compares the physical address, region size, record format, slot geometry,
and provisioning digest to its compile-time pins before hashing this canonical
record. The builder receives the expected digest plus major/minor and the
provisioning proof digest; Stage0 creates and verifies the character node on
explicit `/dev` tmpfs before sink preflight.

## Bounds and tests

The compiler cannot emit more than 256 modules, 512 parameters, 256 firmware
records, 128 identities, or 2048 proof catalog records. Runtime files are at
most 256 KiB; each runtime TSV line is at most 1024 bytes; decoded runtime
paths are at most 255 bytes; arguments and other decoded values are at most
256 bytes; identifiers are shorter than 64 bytes. Proof files are at most
2 MiB; module and firmware inputs are at most 128 MiB. All schema strings are
printable ASCII.

Run all host fixtures with:

```sh
bash scripts/test-stock-kmi-audit.sh
```

The script builds the production C manifest checker and sets
`STOCK_KMI_MANIFEST_CHECKER`, so the positive compiler output must parse
successfully in the production parser. When running the Python tests directly,
the same variable may name any checker executable accepting one manifest path.

The suite covers deterministic positive/qualification output and the
production C-parser bridge; governance and pending/creditable separation;
derived boot-chain identity; dynamic DLKM, fragment, ueventd, and duplicate
cross-root inventory; exact artifact selection; `dependency_only` versus
empirical necessity; module/firmware compliance; verified root containers;
proof-catalog lookup/digest/type/size failures; per-module signature classes;
sink topology/provisioning; identity and KMI mismatch; wrong slot; missing or
oversize dependency/artifact/firmware; signature-policy failure; and
deferred-firmware rejection in both build modes; required stock-boot root;
and unrepresentable cycles.
