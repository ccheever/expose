# Stock-KMI emergency-record tools

<!-- @ref LLP 0137#stock-kmi-kernel-module-contract — independent evidence must be strict, post-reset retrievable, and bound to the reviewed reader -->

This directory contains host validation and the minimal recovery-side reader
for item 12. It does not contain or authorize a complete recovery image.

- `stock_kmi_emergency_record.py` validates the fixed record format, sysfs
  identity, and one exact transaction. A transaction match requires one
  canonical sink-1 preflight and one later canonical failure or credit
  boundary with the reviewed nonce; any malformed, duplicate, or additional
  same-nonce record is fatal.
- `expose_emergency_record_reader.c` opens the fixed character device once,
  validates that fd's exact `dev_t`, and streams exactly the reviewed region
  length. Its `--identity` result is compiled from the canonical recovery
  component manifest.
- `build-stock-kmi-emergency-record-recovery-reader.sh` builds a static
  AArch64 initramfs fragment from that manifest. The manifest hash is a
  non-self-referential build-input identity, not the final recovery-image
  hash. Qualification separately pins the final image and the serial-pinned
  temporary-boot transcript.
- `run-stock-kmi-recovery-reader-temporary-boot.sh` is the explicitly attended
  temporary-boot-only wrapper. Before any device command it checks the exact
  wrapper, recovery image, externally hashed immutable capsule, transport
  clients, collector, and parser. It executes private transport snapshots,
  runs `adb` through a private server rather than an ambient daemon, and emits
  the strict serial/product/current-slot/image/runtime/helper/tool/boot-ID-
  bound transcript consumed by the collector; it has no flash, erase, or
  slot-changing path.
- `collect-stock-kmi-emergency-record.sh` requires that strict transcript,
  rechecks the live recovery `boot_id`, uses its own private attested `adb`
  server plus the reviewed same-fd reader, and verifies empty `/proc/modules`,
  empty `kernel.modprobe`, and `kernel.modules_disabled=1` both before and
  after collection.

Run all host fixtures through:

```sh
bash scripts/test-stock-kmi-emergency-record.sh
```

The complete no-module recovery image, built-in transport, safe physical
range, warm-reset retention, and independence from ramoops remain attended
qualification inputs. The authorized capsule must also declare the reviewed
host orchestration base and immutable session/workspace lock; snapshotting the
device clients does not recursively attest the already-running shell, Python,
or hashing utilities. Transport clients and their private servers run with a
minimal private environment and no inherited host ADB authentication material.
