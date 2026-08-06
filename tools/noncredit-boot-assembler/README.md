# Noncredit diagnostic boot-image assembler

This tool builds one deliberately narrow image class: a source-kernel,
compiled-in-initramfs boot image for an attended, temporary, **noncredit
diagnostic** run. It does not weaken or invoke the LLP 0137 qualification
builder.

The distinction is contractual, not a bypass:

- The qualification path proves the necessity-audited stock-KMI closure,
  exact matching identities, sealed loading, signature/firmware policy, and
  two independent pre-insertion evidence sinks.
- This path permits an explicitly acknowledged archive/installed-build
  mismatch for a research-only run. It never claims item-12 qualification,
  LLP 0147 `DeveloperPixelProof`, or LLP 0151 credit. It stages only declared,
  hash-pinned inputs and never force-loads a module.

The manifest must positively say all of that. Unknown or duplicate JSON keys,
missing files, symlinks, noncanonical paths, missing hashes/sizes, changed
inputs, ambiguous initramfs destinations, undeclared build identity relations,
or unsupported build drivers are fatal.

<!-- @ref LLP 0137#stock-kmi-kernel-module-contract — qualification remains a separate proof-producing transaction. -->
<!-- @ref LLP 0142#hard-redlines — this target assembly introduces no Android userspace or vendor policy owner. -->
<!-- @ref LLP 0155#what-this-actually-changes — the driver boundary is reusable across rungs and admits additional devices only through understood adapters. -->

## Output identity

An artifact name must end in `-noncredit-diagnostic`; the image filename then
ends in `.noncredit-diagnostic.boot.img`. The assembler embeds canonical JSON
at `/expose-noncredit-image.json` and adds these boot-command-line assertions:

```text
expose.image_class=noncredit-diagnostic
expose.llp_0137_item_12_qualified=false
expose.module_archive_build=<declared>
expose.installed_build=<declared>
expose.archive_installed_build_relation=<match-declared|mismatch-acknowledged>
expose.noncredit_manifest_sha256=<sha256>
expose.module_load_manifest_sha256=<sha256>
expose.module_load_ordered_count=<decimal>
```

The generated `noncredit-diagnostic-evidence.json` repeats the same facts and
binds them to the final image digest; `declared-inputs.manifest.json` preserves
the exact raw manifest bytes whose SHA is in the image. The dedicated
`noncredit_init.c` PID-1 shim first mounts the runtime filesystems, then
validates/announces the compiled identities and loads the declared modules.
The working runtime treats the UDC as a polled readiness surface and reaches
its successful bind only later in the boot. The shim now does the same bounded
wait after its validated module sequence, creates and binds its CDC ACM
evidence gadget using the same complete configfs sequence as
`/expose-init-runtime`, and requires the endpoint to be ready before exec. The
runtime adopts that exact pre-bound gadget, so the operator keeps one
continuous ACM capture across handoff.

A marker refusal necessarily precedes the validated module/readiness sequence,
so ACM is not a reliable channel for that refusal. Those early records use
Android's framed pmsg format and are fsynced before the bootloader return; after
booting stock Android, the operator can recover them without root using
`adb logcat -L` and the `EXPOSE-NONCREDIT` tag. Later refusals continue to retry
the shim-owned ACM endpoint before reboot as well as writing pmsg, so failure
evidence does not depend on the runtime being reached. The stage0 recipe
re-emits the raw marker and module-list result over its evidence channel, and
the Exact payload strictly parses the embedded JSON and prints the same claim
ceiling before it opens DRM.

### Gate-less `noncredit_init` isolation mode

**This mode cannot produce telemetry as originally specified.** It removes
`noncredit_init`, which is the component that loads the declared module list,
and installs `expose-init-runtime` at `/expose-init`; that runtime is compiled
without `EXPOSE_ENABLE_STAGE0_LOAD_VENDOR_MODULES`. With neither loader in the
boot path, the USB gadget and ACM endpoint cannot appear. A zero-byte capture
from this mode does not test, exonerate, or implicate `noncredit_init`.

The legacy mode remains separately gated to preserve its artifact identity and
make accidental reuse conspicuous. It is selected through the unattended
runner only with the full, case-sensitive option:

```sh
tools/run-nothing-rung1-unattended-build.sh \
  --DANGEROUSLY-BUILD-GATELESS-NONCREDIT-INIT-DIAGNOSTIC-ONLY
```

There is no environment-variable alias and it is never the default. The
runner uses a separate work root and calls the separately named assembler
commands `validate-gateless-noncredit-init-diagnostic-only` and
`assemble-gateless-noncredit-init-diagnostic-only`.

That contract requires the leaf artifact named `expose-init-runtime` to be
installed directly at `/expose-init` and forbids `/expose-init-runtime` in the
same archive, so `noncredit_init` is genuinely absent rather than bypassed by
an ignored boot argument. Module-list parsing, the exact module-root allowlist,
root ownership, `finit_module(..., 0)`, marker-first recipe ordering, and the
structural comparator remain enforced.

The manifest marker's `artifact_name` must end in
`-gateless-noncredit-init-diagnostic-only-noncredit-diagnostic`; the final
filename ends in the conspicuous uppercase suffix
`.GATELESS-NONCREDIT-INIT-DIAGNOSTIC-ONLY.boot.img`. Its separate evidence file
is `GATELESS-NONCREDIT-INIT-DIAGNOSTIC-ONLY-evidence.json` and records
`noncredit_init_interposed=false` and `runtime_init_path=/expose-init`.
The existing marker schema and `image_class=noncredit-diagnostic` are retained
so the pinned Exact payload can parse the marker; the artifact name is the
positive gate-less marker. Item-12 qualification, DeveloperPixelProof, and
LLP 0151 credit remain false in the same marker and evidence.

### Built-in-only, no-installed-`init_boot`-overlay diagnostic mode

The kernel prints `Trying to unpack rootfs image as initramfs...` only after it
has already unpacked the compiled-in `CONFIG_INITRAMFS_SOURCE` archive. That
banner introduces the second pass over the bootloader-supplied initrd, which on
this device is the installed `init_boot` generic ramdisk. A log ending at that
banner therefore does not show the built-in archive parser hanging.

The narrower diagnostic preserves the ordinary declared payload set and path
layout, `noncredit_init`, module-list checks, marker contract, source pins,
structural readback, and force-load prohibition. Its only functional kernel delta is
`CONFIG_INITRAMFS_FORCE=y`, which skips the bootloader initrd overlay. Select it
only with the full, case-sensitive runner option:

```sh
tools/run-nothing-rung1-unattended-build.sh \
  --DANGEROUSLY-BUILD-BUILTIN-ONLY-NO-INSTALLED-INITBOOT-OVERLAY-DIAGNOSTIC-ONLY
```

The artifact name must end in
`-builtin-only-no-installed-initboot-overlay-diagnostic-only-noncredit-diagnostic`;
the final filename ends in
`.BUILTIN-ONLY-NO-INSTALLED-INITBOOT-OVERLAY-DIAGNOSTIC-ONLY.boot.img`. Its
separate evidence records `builtin_initramfs_force=true`,
`bootloader_initrd_overlay=false`, and `noncredit_init_interposed=true`. It is
still noncredit and cannot claim item-12 qualification, DeveloperPixelProof, or
LLP 0151 credit.

## Commands

```sh
python3 tools/noncredit-boot-assembler/noncredit_boot_assembler.py \
  hash-file /absolute/input

python3 tools/noncredit-boot-assembler/noncredit_boot_assembler.py \
  hash-git-archive /absolute/kernel/source <40-hex-commit>

python3 tools/noncredit-boot-assembler/noncredit_boot_assembler.py \
  validate --manifest /absolute/manifest.json

python3 tools/noncredit-boot-assembler/noncredit_boot_assembler.py \
  assemble --manifest /absolute/manifest.json \
  --output-dir /absolute/fresh-output-directory

python3 tools/noncredit-boot-assembler/noncredit_boot_assembler.py \
  validate-gateless-noncredit-init-diagnostic-only \
  --manifest /absolute/gateless-manifest.json

python3 tools/noncredit-boot-assembler/noncredit_boot_assembler.py \
  assemble-gateless-noncredit-init-diagnostic-only \
  --manifest /absolute/gateless-manifest.json \
  --output-dir /absolute/fresh-gateless-output-directory

python3 tools/noncredit-boot-assembler/noncredit_boot_assembler.py \
  validate-builtin-only-no-installed-initboot-overlay-diagnostic-only \
  --manifest /absolute/builtin-only-manifest.json

python3 tools/noncredit-boot-assembler/noncredit_boot_assembler.py \
  assemble-builtin-only-no-installed-initboot-overlay-diagnostic-only \
  --manifest /absolute/builtin-only-manifest.json \
  --output-dir /absolute/fresh-builtin-only-output-directory

python3 tools/noncredit-boot-assembler/noncredit_boot_assembler.py \
  inspect --image /absolute/image.boot.img \
  --output /absolute/fresh-inspection.json

python3 tools/noncredit-boot-assembler/noncredit_boot_assembler.py \
  propose-d3-inputs --image /absolute/acm-163.img \
  --output-dir /absolute/fresh-d3-proposal-directory

python3 tools/noncredit-boot-assembler/noncredit_boot_assembler.py \
  compare --golden /absolute/acm-163.img \
  --candidate /absolute/candidate.noncredit-diagnostic.boot.img \
  --policy tools/noncredit-boot-assembler/acm-163-comparison-policy.json \
  --output /absolute/fresh-comparison.json
```

`propose-d3-inputs` extracts the built-in initramfs into a conspicuously
unreviewed proposal bundle. It writes module bytes to
`d3-module-closure.proposed-from-artifact/`, a module filename list in cpio
archive order, a size/SHA-256 closure inventory, extracted non-module regular
files, and a separate six-field auxiliary inventory TSV. Every proposal name
contains `proposed-from-artifact`, and the directory contains a prominent
`PROPOSAL-DERIVED-FROM-ARTIFACT.txt` notice. The ordinary reviewed module-list
format has three fields (`filename`, module name, arguments), while the
proposal filename list deliberately has only filenames; the proposal does not
guess names, arguments, dependency/necessity status, or reviewed load order.
Likewise, its six-field auxiliary inventory is deliberately not the reviewed
three-field auxiliary-input format.

The closure inventory columns are `archive_index`, `filename`, `runtime_path`,
`size`, and `sha256`. The auxiliary inventory columns are `archive_index`,
`extracted_source`, `runtime_destination`, `mode`, `size`, and `sha256`.
Extracted proposal sources are mode `0444`; the observed runtime mode is
retained in the TSV for review.

`validate` and `assemble` do not discover or consume any proposal filename.
A human must select the D3-specific closure, establish its loader order and
arguments, select the non-module necessities, and copy those decisions into
separately named reviewed files referenced explicitly by a manifest.

`assemble` currently understands the `nothing-source-kernel-v1` driver. That
driver calls the repository's generic source-kernel packer in its ordinary
non-qualification mode and never calls the qualification assembler. The
wrapper independently enforces this different noncredit contract and verifies
the final header, zero boot ramdisk, full command line, extracted compiled-in
initramfs, and exact marker before it exposes the distinct final artifact
name. Adding a device means adding an understood driver contract here; a
manifest cannot name an arbitrary command.

Regular-file initramfs entries declare `source`, `destination`, and `mode`.
Directories have no source bytes and are represented explicitly with
`kind: "directory"`, `destination`, `mode`, `uid`, and `gid`. The image class
requires `/dev`, `/proc`, and `/sys` as root-owned mode-`0755` directories;
validation rejects a manifest that omits or weakens any of those boot mount
points, and structural readback rejects an image that fails to contain them
exactly.

For this driver, `/expose-init` is the dedicated shim and
`/expose-init-runtime` is the ordinary no-handoff runtime built without the
qualification loader. `module_loading` must name `/expose-modules.load` and
`/lib/modules`. The list is ASCII TSV with exactly three fields per row:
`filename`, kernel module name, and module arguments (which may be empty). The
assembler requires every listed `.ko` to be a hash-pinned initramfs input,
and rejects every unlisted file under `/lib/modules` except the exact named
metadata allowlist: `modules.alias`, `modules.blocklist`, `modules.dep`,
`modules.load`, and `modules.softdep`. Those metadata files are inputs but are
not module-load rows. The assembler binds the list digest/count into the
marker, boot arguments, and evidence. `/expose-rc` must emit the marker first
and invoke `load-noncredit-module-list` second. PID 1 defaults to the four-pass
retry behavior proven by D3. Only `ENOENT` returned by `finit_module` is treated
as a potentially missing supplier and deferred; a full pass with no progress
fails. Invalid input and every other kernel refusal fail immediately. In
particular, `ENOEXEC`, `ELIBBAD`, `ENOKEY`, `EKEYREJECTED`, and `EBADMSG` are
recorded as identity refusals. Linux reports symbol-version failures through
an `EINVAL` class that is not cleanly distinguishable here from invalid module
parameters/format, so the shim conservatively records that whole class as a
hard `identity-or-parameter-refusal`. Every call to `finit_module` keeps flags
exactly `0`; no retry path enables force-loading or ignore-vermagic/modversion
flags.

## Structural equivalence

The comparator requires Android boot header version 4 and extracts the
compiled-in newc initramfs from a raw, gzip, bzip2, or xz kernel stream. It
compares:

- header fields, including `ramdisk_size` and boot signature identity;
- command-line tokens by unique key;
- kernel byte size, SHA-256, and the materialized kernel banner (all materialized occurrences must agree);
  and
- initramfs entries by path, type, uid/gid, link count, permission mode, byte
  size, content hash, symlink target, or device number as applicable.

It deliberately ignores cpio inode numbers, archive-source device numbers,
mtimes, record order, and padding; absolute `CONFIG_INITRAMFS_SOURCE` path
leakage when the extracted tree is unchanged; internal kernel layout beyond
the reported whole-kernel facts; and AVB/footer layout beyond whole-image
identity and boot-signature facts. These exclusions do not hide semantic
filesystem or boot-contract changes.

Every observed difference must have one unambiguous explanation and a
substantive reason in the policy. Most explanations use an exact
`difference_id`. The only scoped matcher currently supported is an
`initramfs-mode-transition`, which requires an exact entry kind, path prefix,
path suffix, and before/after modes and can match only the `mode` field.
Overlapping exact and scoped explanations fail rather than selecting one. An
unexplained difference fails. An exact or scoped explanation that no longer
matches any difference also fails. The checked-in `acm-163` policy explains
only the differences guaranteed by this new image class; preserve any
remaining report for review rather than broadening the policy on the build
machine.

## Tests

```sh
PYTHONDONTWRITEBYTECODE=1 \
  python3 tools/noncredit-boot-assembler/test_noncredit_boot_assembler.py
```

Fixtures cover the shim's multi-pass/errno/flags-zero, post-module ACM
ordering, and framed-pmsg fallback source contract, raw and embedded-gzip
initramfs extraction, comparison metadata
handling, exact and narrow scoped explanation accounting, required mount-point
directory readback, duplicate-key rejection, the fixed
modprobe-metadata allowlist (with arbitrary module-root files still rejected),
staging, positive marker readback, and the distinct final artifact name. The
unattended runner's `--self-test` also exercises the empty auxiliary-plan file
contract through the same file predicate used by preflight and resume checks.
