# Vendor boot inspector

`vendor_boot_inspect.py` parses Android `vendor_boot` header versions 3 and 4,
decompresses gzip and LZ4 ramdisk fragments, reads `newc` cpio archives, and
reports:

- every kernel module's path, size, SHA-256, and ELF `.modinfo` fields;
- every `modules.load*` file in exact order, including unresolved entries;
- `modules.dep` edges and the presence/hashes of other module metadata; and
- image/header/fragment metadata with section offsets and hashes.

Inspection is metadata-only unless `--output` is given. Extraction writes the
image sections, compressed and decompressed ramdisks, safe regular cpio files,
and `inventory.json`. Symlinks and device nodes are recorded but not
materialized. The tool has no Python package dependencies.

```sh
python3 tools/vendor-boot-inspect/vendor_boot_inspect.py \
  roms-etc/path/to/vendor_boot.img

python3 tools/vendor-boot-inspect/vendor_boot_inspect.py \
  roms-etc/path/to/vendor_boot.img \
  --output roms-etc/vendor-boot-inventory/device-build

python3 tools/vendor-boot-inspect/vendor_boot_inspect.py \
  roms-etc/path/to/vendor_boot.img --json
```

Vendor-derived extraction output must remain local-only. For this repository,
the tool refuses an output directory inside the checkout unless it is under
gitignored `roms-etc/`; a temporary directory is also suitable.

Run the host-only tests with:

```sh
tools/vendor-boot-inspect/run-tests.sh
```
