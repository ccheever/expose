# Stock-KMI Item 12 Host Preflight

<!-- @ref LLP 0137#stock-kmi-kernel-module-contract — host implementation and explicit boundary before attended qualification -->

**Date:** 2026-07-23 · **Revised:** 2026-07-24 · **Scope:** host/static only ·
**Status:** implemented for preflight; not yet a creditable Nothing 4a Pro
admission package

## What the host implementation enforces

Stage0 consumes a bounded, canonical `stock-kmi-manifest-v1` rather than the
old streaming recipe. Before the first insertion it preflights two independent
evidence sinks, matches the pinned stock-build/KMI/slot/boot-chain identity,
verifies signature and firmware policy, empties and reads back
`kernel.modprobe`, and opens the exact dependency-ordered module union.
Manifest V1 admits only firmware requested synchronously during PID 1's
active `finit_module` window; late or asynchronous firmware is rejected by
both the compiler and runtime before any insertion. The kernel build forbids
built-in extra firmware, while Stage0 requires the live
`firmware_class.path` override to remain empty before insertion and at the
credit boundary, so request-name evidence cannot be credited against bytes
outside the attested read-only store.

Each module is copied to a write-sealed memfd, hashed there, and loaded from
that same fd. `EEXIST`, any read or insertion failure, an observed autoload
request, parameter or firmware drift, and union drift are fatal. At the credit
boundary Stage0 sets and reads back `kernel.modules_disabled=1`, re-attests
the union and taint, writes evidence to both sinks, and only then returns to
boot. A mid-transaction failure stops further insertion, attempts both
evidence writes, and enters reset/safe-halt recovery without returning to
userspace.

The initramfs builder compiles a reviewed multi-root audit specification into
the runtime manifest and an exact hash-checked copy plan. It refuses warning
or skip behavior for a missing dependency, firmware file, identity pin, or
policy pin; preserves `CONFIG_MODULE_SIG_PROTECT=y`; rejects firmware
userspace fallback; locks the loader to the repository's canonical PID 1
source; requires a clean exact repository commit for a creditable build; and
refuses a write-capable/D6 payload unless the audit mode is `creditable`.
The reviewed boot-root digest is checked against the builder input, passed to
the source-kernel builder, and used to create a private verified snapshot
before boot-header, ramdisk, bootconfig, DT, or AVB metadata is consumed.

## Independent pre-UFS sink candidate

<!-- @ref LLP 0137#stock-kmi-kernel-module-contract — the second sink is
built into the base kernel and has no dependency on UFS or the tested union -->

The host substrate now includes a pinned `CONFIG_EXPOSE_EMERGENCY_RECORD=y`
character driver at `/dev/expose-emergency-record`. It reserves ordinary
physical memory during early command-line parsing, marks the range `NOMAP`,
uses an I/O mapping, and never clears the range at init. Writes are bounded
append-only and stop with `ENOSPC`; there is no ring overwrite. Each
1,024-byte slot carries a monotonically increasing sequence, a maximum
512-byte payload, the reviewed provisioning SHA-256, payload and whole-record
CRCs, canonical zero padding, and separate leading/trailing commit markers.
A torn, noncanonical, or corrupt committed slot poisons later writes while
leaving prior valid records readable. Reads expose integrity-checked slots and
zero-fill free/corrupt ordinary DRAM so collection cannot disclose unrelated
residual memory. `fsync` drains posted writes and validates the just-written
slot. Sysfs exposes format, range, geometry, provisioning identity, record
count, and poison state.

There is deliberately **no repository or device default physical address**.
Every module-loading build requires audit sink kind `reserved_memory`, path
`/dev/expose-emergency-record`, a reviewed fixed major/minor, a non-pending
provisioning proof, and explicit:

```text
STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR=0x<reviewed-lowercase-address>
STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE=0x<reviewed-power-of-two-size>
```

The source builder accepts only a 64-KiB-aligned 64 KiB–1 MiB range. It
generates `stock-kmi-emergency-record-provisioning.txt`, binding the range,
device number, record format, integration-patch digest, and driver-source
digest; that exact file must hash to the audit's sink-1 provisioning proof.
The same tuple is compiled into Kconfig and repeated in one automatically
added `expose_emergency_record=<address>,<size>,<proof>` command-line token.
The driver registers only if those copies agree and the range is ordinary,
not already reserved memory. Kernel source identity now separately pins the
base archive, `sig_ok` trace patch, emergency-record integration patch, and
driver source.

This is an implemented **candidate**, not proof that an N-CLEAR range is safe
or persistent. No range may be supplied until exact stock DT,
kernel/initramfs load-placement, ramoops-layout, and bootloader-use evidence
proves it unclaimed and non-overlapping. Retained DRAM also shares
reset/bootloader failure modes with ramoops, so separate code and ranges alone
do not prove the contract's independence requirement. On the pinned Android
common commit, `memblock_mark_nomap()` makes `pfn_is_map_memory()` false for
the range and arm64's `ioremap_prot()` therefore permits the mapping; the
driver also compiles against that exact source. That source-specific result is
not a general endorsement of `ioremap()` for ordinary RAM and does not prove
cache/controller durability, bootloader non-overwrite, or warm-reset
retention. Those remain explicit exact-device qualification failures until
bench evidence closes them.

The read-only recovery helper requires a serial, the reviewed provisioning and
sysfs identities, exact range/dev_t, a hash-pinned recovery-reader artifact,
the exact component manifest compiled into that reader, the reviewed helper
binary, a serial-pinned temporary-boot transcript, and the expected
transaction nonce/event. The component-manifest digest is a non-circular build
identity; it is not represented as the final recovery-image self-hash. The
externally recorded immutable-capsule digest binds that identity to the
separately hashed image, reviewed temporary-boot wrapper, and boot transcript.

The recovery-side helper opens `/dev/expose-emergency-record` once with
`O_NOFOLLOW`, `fstat()`s that same fd, requires the reviewed character-device
major/minor, streams exactly the reviewed region length, and rejects a short
or overlong read. The collector independently verifies the node and exact
`/sys/dev/char/<major>:<minor>` identity before and after the read. It refuses
a recovery reader with any entry in `/proc/modules`, requires empty
`kernel.modprobe` and irreversible `kernel.modules_disabled=1`, and rechecks
all three conditions after the retained-record read and driver re-attestation.
It captures the sanitized character-device image and sysfs identity, then
invokes the strict parser with the expected nonce and terminal. Creditable
evidence requires exactly one canonical same-nonce sink-1 preflight followed
by exactly one canonical failure or credit-boundary record; malformed,
duplicate, wrong-code, wrong-primary, wrong-sink, or additional same-nonce
records fail collection.

The transaction nonce originates in the **qualification Stage0 boot**, not in
either recovered sink and not in the later reader boot. Stage0 parses the
qualification boot's canonical `/proc/sys/kernel/random/boot_id` UUID and XORs
its two 64-bit halves. Both sink records independently corroborate that derived
nonce. The recovery wrapper records a different `boot_id` solely to bind its
transcript and collector to one reader boot; the capsule records both
identities without conflating them.

The only supplied device-driving helper is explicitly attended and
temporary-boot-only. It requires the exact pre-reviewed wrapper, recovery
image, immutable capsule, runtime identity, helper, transport-client,
collector, and parser hashes before issuing anything. The reviewed `adb` and
`fastboot` files are copied from stable fds into a private execution directory.
The wrapper starts the copied `adb` as a private server on a private endpoint;
every recovery command names that endpoint and the wrapper terminates it on
exit, so an ambient port-5037 daemon cannot silently implement the reviewed
client's operations. It records the exact serial-pinned
`fastboot getvar product`, `fastboot getvar current-slot`, `fastboot boot`,
recovery `adb get-state`, and recovery `boot_id` results plus the
private-server lifecycle in a canonical bounded transcript. It contains no
flash, erase, or slot mutation:

```sh
scripts/run-stock-kmi-recovery-reader-temporary-boot.sh --execute \
  --serial DEVICE_SERIAL \
  --expected-wrapper-sha256 64_lowercase_hex \
  --recovery-image /reviewed/recovery-reader.img \
  --expected-recovery-image-sha256 64_lowercase_hex \
  --runtime-identity-sha256 64_lowercase_hex \
  --reader-helper-sha256 64_lowercase_hex \
  --authorization-capsule /reviewed/signed-capsule.yaml \
  --expected-authorization-capsule-sha256 64_lowercase_hex \
  --output-transcript /new/serial-pinned-boot.transcript
```

This helper is not admissible until Gate A-0 and every capsule prerequisite
passes. The authorized copy must replace `template_status`, approval expiry,
transport/tool paths and hashes, and every other placeholder; merely hashing
the checked-in template is not authority. Its transcript records only a
successful temporary boot after product and current-slot readback; Stage0
still re-attests the slot and full boot-chain tuple independently. It does
not convert missing authorization, exact artifacts, recovery, or
retained-memory proof into a pass.

```sh
scripts/collect-stock-kmi-emergency-record.sh \
  --serial DEVICE_SERIAL \
  --expected-product PRODUCT \
  --expected-current-slot _a \
  --output-dir /new/evidence/directory \
  --expected-provisioning-sha256 64_lowercase_hex \
  --expected-sysfs-identity-sha256 64_lowercase_hex \
  --expected-major CANONICAL_DECIMAL \
  --expected-minor CANONICAL_DECIMAL \
  --expected-physical-address 0x<16-reviewed-lowercase-hex> \
  --expected-region-size 0x<16-reviewed-lowercase-hex> \
  --expected-nonce CANONICAL_DECIMAL \
  --expected-event failure \
  --expected-failure-code IDENTIFIER \
  --expected-primary-failure-code IDENTIFIER \
  --recovery-image /reviewed/recovery-reader.img \
  --expected-recovery-image-sha256 64_lowercase_hex \
  --recovery-runtime-manifest /reviewed/runtime-components.manifest \
  --expected-recovery-runtime-identity-sha256 64_lowercase_hex \
  --expected-reader-helper-sha256 64_lowercase_hex \
  --recovery-boot-transcript /reviewed/serial-pinned-boot.transcript \
  --expected-recovery-boot-transcript-sha256 64_lowercase_hex \
  --expected-recovery-boot-wrapper-sha256 64_lowercase_hex \
  --expected-authorization-capsule-sha256 64_lowercase_hex \
  --expected-adb-path /reviewed/absolute/adb \
  --expected-adb-sha256 64_lowercase_hex \
  --expected-fastboot-path /reviewed/absolute/fastboot \
  --expected-fastboot-sha256 64_lowercase_hex \
  --expected-collector-path /reviewed/absolute/collector \
  --expected-collector-sha256 64_lowercase_hex \
  --expected-parser-path /reviewed/absolute/parser \
  --expected-parser-sha256 64_lowercase_hex
```

Before its first remote helper, the collector binds the live recovery
`boot_id` to the wrapper transcript and proves `/proc/modules` is empty,
`kernel.modprobe` is empty, and `kernel.modules_disabled=1`; it repeats all
four checks after the read. It uses another private server from the
hash-pinned `adb` snapshot, never an ambient daemon. It never clears the
region and never falls back to `/dev/mem`; the private capture receives a
complete SHA-256 manifest. Stock Android does not contain this driver. The
repository supplies
`build-stock-kmi-emergency-record-recovery-reader.sh`, a canonical
component-manifest compiler, and the same-fd helper fragment, but it does not
yet supply or claim a complete built-in-transport recovery image. That image,
its transport independence, serial-pinned temporary-boot transcript, and
reload behavior remain qualification inputs. A stale record from a different
provisioning identity poisons the region by design. Before a new provisioning
run, the owner must prove an empty region after a reviewed cold power
transition or authorize a separate clear-only initializer artifact; the
qualification kernel has no clear interface.

The shell orchestration also has an explicit host trusted base. Before a
device operation, the wrapper reads the capsule's absolute host-identity and
trusted-base evidence files from stable nonsymlink fds and verifies their
hashes; the capsule must also assert the matching live claims and immutable
workspace/session lock. Device clients and private servers receive a minimal
explicit environment with private `HOME`/`TMPDIR`, no inherited loader or
`ADB_*` variables, and no ambient host ADB keys. Snapshotting and those
evidence records do not recursively attest the already-running shell,
Python/PyYAML, hashing utilities, system libraries, or repository lookup
machinery. This boundary is not represented as stronger proof than it
provides.

## Host evidence

The host suites cover the portable transaction core, the audit compiler, the
request-module fixture, and the independent record format/builder:

```sh
bash scripts/test-stock-kmi-loader.sh
bash scripts/test-stock-kmi-audit.sh
bash scripts/test-stock-kmi-request-module-fixture.sh
bash scripts/test-stock-kmi-signature-policy-fixture.sh
bash scripts/test-stock-kmi-emergency-record.sh
```

The negative cases include identity/KMI and slot mismatches, missing
dependencies, read and load failures, signature-policy failure, either
evidence sink failing, an ordinary preloaded wrong artifact rejected at
closure preflight, a separate post-preflight `EEXIST` fault fixture, an
overlong or unterminated option line, and an autoload request during module
init. The
request-module fixture includes a trigger module whose `module_init` calls
`request_module()` and a target module; its default test is static and its
optional fresh-guest path is documented alongside the fixture. It never loads
a module into the host kernel. A second positive/negative module pair exercises
Android GKI protected-export enforcement; its default host check is static,
and its real denial path remains an optional disposable guest plus an attended
exact-kernel qualification.

The audit compiler requires the stock `boot` root and inventories every
declared `vendor_kernel_boot`/`vendor_boot`/`init_boot`, `*_dlkm`, and vendor
ramdisk fragment root; resolves cross-root dependencies explicitly; derives
the exact closure and load order; and carries empirical necessity and sink
proof IDs. Qualification output remains visibly non-creditable when either
class of evidence is pending.

The emergency-record suite currently runs 36 parser/reader tests. It covers
valid multi-record and strict transaction matches plus torn commit, payload
and record corruption, sequence gaps, records after a free slot, provisioning
drift, malformed/duplicate/missing/same-nonce terminal records, wrong sink,
wrong code/primary, deterministic sysfs identity, wrong running-reader
identity, wrong node `dev_t`, an unpinned helper, regular-file substitution,
short reads, and noncanonical reader arguments. It checks shell syntax, the
no-address default, and exact patch/config/source pins. The integration patch
applies against Android common commit
`3637f4904cf55eb3e7eccb9d747d754a4e199740`; on 2026-07-24 the driver object
also compiled successfully from that exact commit with Android clang
`11368308` / `r510928`. Full boot-image compilation still requires the exact
reviewed physical-range and identity inputs.

## Attended control-artifact templates

The owner/operator handoff starts from these two deliberately incomplete
templates:

- [Gate A-0 owner determination](templates/stock-kmi-gate-a0-owner-determination.template.md)
  — contains the exact typed audit projection and artifact-by-artifact review
  surface. It remains `pending`, unsigned, and non-authorizing as checked in.
- [N-CLEAR item-12 qualification run capsule](templates/n-clear-stock-kmi-item-12-qualification-run-capsule.template.yaml)
  — predeclares the fresh-boot sink, signature, autoload, integrated-negative,
  necessity-audit, and final exact-union sequence, with claims/locks, hashes,
  stop conditions, recovery, and a categorical no-flash boundary.

Complete and owner-sign Gate A-0 before the first scoped proprietary-artifact
acquisition, receipt, extraction, or analysis. Independently, copy both
templates to dated records, replace every owner/operator placeholder, hash the
completed bytes, and review them before any phone action. Their presence is
not evidence that Gate A-0 or item 12 passed.

## What remains before N-CLEAR `015`

The current 170-module Nothing closure is only a candidate input. It is not an
audited allowlist. The owner must still:

1. Complete and owner-sign Gate A-0 before acquiring, receiving, extracting,
   or analyzing any scoped proprietary stock input.
2. From the resulting authorized source, extract and pin the exact `_a`
   boot-chain artifacts and all module-bearing roots, then review the
   compiler-derived union and cross-root resolution.
3. Supply per-module necessity evidence from a boot-chain inventory plus
   leave-one-out, `request_module`, controlled-failure, or attended
   observation. Run the real autoload fixture against the exact Nothing kernel.
4. Prove the reserved ramoops/pstore region can be retrieved on this build;
   a prior zero-file retrieval is not proof. From exact stock DT and boot
   placement evidence, select an unclaimed emergency-record range with no
   overlap with ramoops, the kernel/initramfs, or bootloader use; then compile
   the pinned driver and prove post-reset readback through the reviewed
   recovery reader. `/data`, rootfs, or any path that appears only after
   `qcom_ice`/UFS loads is ineligible. Shared retained-DRAM failure modes must
   be resolved in the independence proof rather than assumed away.
5. Pin and validate the exact stock build, kernel release/config/KMI/ABI,
   compiler, signing certificate, slot, boot chain, bootconfig, bootloader
   version, vbmeta device state/digest, verified-boot state, cmdline, FDT,
   synchronous firmware store/requests, expected parameters, and taint. The
   bootloader/vbmeta values are read from the exact hashed `/proc/bootconfig`,
   not accepted as build-time claims. Discovery of any late or asynchronous
   request blocks V1 rather than being waived into qualification.
6. In an attended disposable qualification boot, exercise positive admission
   and the fatal cases, retrieve matching-nonce records from both sinks after
   forced failure, and prove that the emergency record survives the actual
   warm-reset and recovery-kernel reload path. Also prove reset/safe-halt, the
   autoload monitor, protected-symbol denial and expected `sig_ok` classes,
   read-only firmware store, and irreversible module seal on the exact kernel.
7. Only after those proofs exist, compile a `creditable` manifest and use it
   for the item-12 gate. `brightness-shell-setmaster-015` may be built and run
   only after that gate passes.

No host test in this document is a claim that the attended qualification has
passed.
