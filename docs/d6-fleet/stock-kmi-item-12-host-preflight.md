# Stock-KMI Item 12 Host Preflight

<!-- @ref LLP 0137#stock-kmi-kernel-module-contract — host implementation and explicit boundary before attended qualification -->

**Date:** 2026-07-23 · **Scope:** host/static only · **Status:** implemented
for preflight; not yet a creditable Nothing 4a Pro admission package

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

## Host evidence

The host suites cover the portable transaction core, the audit compiler, and
the request-module fixture:

```sh
bash scripts/test-stock-kmi-loader.sh
bash scripts/test-stock-kmi-audit.sh
bash scripts/test-stock-kmi-request-module-fixture.sh
bash scripts/test-stock-kmi-signature-policy-fixture.sh
```

The negative cases include identity/KMI and slot mismatches, missing
dependencies, read and load failures, signature-policy failure, either
evidence sink failing, preloaded-artifact/`EEXIST`, an overlong or
unterminated option line, and an autoload request during module init. The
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

## What remains before N-CLEAR `015`

The current 170-module Nothing closure is only a candidate input. It is not an
audited allowlist. The owner must still:

1. Extract and pin the exact `_a` boot-chain artifacts and all module-bearing
   roots, then review the compiler-derived union and cross-root resolution.
2. Supply per-module necessity evidence from a boot-chain inventory plus
   leave-one-out, `request_module`, controlled-failure, or attended
   observation. Run the real autoload fixture against the exact Nothing kernel.
3. Prove the reserved ramoops/pstore region can be retrieved on this build;
   a prior zero-file retrieval is not proof. Independently select and prove a
   second pre-transaction, pre-UFS channel. `/data`, rootfs, or any path that
   appears only after `qcom_ice`/UFS loads is ineligible.
4. Pin and validate the exact stock build, kernel release/config/KMI/ABI,
   compiler, signing certificate, slot, boot chain, bootconfig, cmdline, FDT,
   synchronous firmware store/requests, expected parameters, and taint.
   Discovery of any late or asynchronous request blocks V1 rather than being
   waived into qualification.
5. In an attended disposable qualification boot, exercise positive admission
   and the fatal cases, retrieve both sink records after forced failure, and
   prove reset/safe-halt, the autoload monitor, protected-symbol denial and
   expected `sig_ok` classes, read-only firmware store, and irreversible
   module seal on the exact kernel.
6. Only after those proofs exist, compile a `creditable` manifest and use it
   for the item-12 gate. `brightness-shell-setmaster-015` may be built and run
   only after that gate passes.

No host test in this document is a claim that the attended qualification has
passed.
