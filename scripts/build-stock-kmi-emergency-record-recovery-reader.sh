#!/usr/bin/env bash
# Build the same-fd reader fragment for a separately reviewed recovery image.
# @ref LLP 0137#stock-kmi-kernel-module-contract — the recovery channel is
# built from a hash-pinned no-closure manifest and carries a non-self-
# referential runtime identity that the attended boot transcript binds to the
# locally reviewed recovery image.

set -euo pipefail
umask 077

usage() {
    cat >&2 <<'EOF'
Usage:
  AARCH64_CC=/path/to/aarch64-linux-musl-gcc \
    scripts/build-stock-kmi-emergency-record-recovery-reader.sh \
      /reviewed/runtime-components.manifest /new/output-directory

The input is canonical UTF-8/ASCII:

  stock-kmi-recovery-reader-runtime-v1
  component adb_transport_config 64_lowercase_hex
  component adb_transport_source 64_lowercase_hex
  component compiler 64_lowercase_hex
  component emergency_record_driver 64_lowercase_hex
  component emergency_record_provisioning 64_lowercase_hex
  component init_source 64_lowercase_hex
  component kernel_config 64_lowercase_hex
  component kernel_source 64_lowercase_hex
  component reader_source 64_lowercase_hex

Component rows must be complete, unique, and sorted by name. The SHA-256 of
those exact bytes is compiled into the reader and installed at
/etc/expose-recovery-reader.identity. It is a reviewed build-input identity,
not a self-hash of the final image. The attended capsule must separately pin
the final recovery image and the serial-pinned temporary-boot transcript.

The output directory receives an initramfs/ fragment, source/input copies,
and SHA-256 build evidence. This script does not build transport, a kernel, or
a boot image and does not execute any device command.

Set STOCK_KMI_READER_HOST_TEST=1 only for the executable host fixture. That
mode emits a native, non-static, explicitly non-creditable test binary.
EOF
}

if [ "$#" -ne 2 ]; then
    usage
    exit 1
fi

RUNTIME_MANIFEST="$1"
OUTPUT_DIR="$2"
AARCH64_CC="${AARCH64_CC:-aarch64-linux-musl-gcc}"
STOCK_KMI_READER_HOST_TEST="${STOCK_KMI_READER_HOST_TEST:-0}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel)"
READER_SOURCE="$REPO_ROOT/tools/stock-kmi-emergency-record/expose_emergency_record_reader.c"

for command in file git python3 sha256sum strings "$AARCH64_CC"; do
    if ! command -v "$command" >/dev/null 2>&1; then
        echo "ERROR: missing required command: $command" >&2
        exit 1
    fi
done
case "$STOCK_KMI_READER_HOST_TEST" in
    0|1) ;;
    *)
        echo "ERROR: STOCK_KMI_READER_HOST_TEST must be 0 or 1" >&2
        exit 1
        ;;
esac
if [ ! -f "$RUNTIME_MANIFEST" ] || [ -L "$RUNTIME_MANIFEST" ]; then
    echo "ERROR: runtime manifest must be a reviewed regular file" >&2
    exit 1
fi
if [ ! -f "$READER_SOURCE" ] || [ -L "$READER_SOURCE" ]; then
    echo "ERROR: reader source is missing or is a symlink" >&2
    exit 1
fi
OUTPUT_DIR="$(
    python3 - "$OUTPUT_DIR" <<'PY'
import pathlib
import sys

print(pathlib.Path(sys.argv[1]).resolve(strict=False))
PY
)"
if [ -e "$OUTPUT_DIR" ]; then
    echo "ERROR: output path already exists; refusing to overwrite: $OUTPUT_DIR" >&2
    exit 1
fi

COMPILER_PATH="$(
    python3 - "$(command -v "$AARCH64_CC")" <<'PY'
import pathlib
import sys

print(pathlib.Path(sys.argv[1]).resolve(strict=True))
PY
)"
COMPILER_SHA256="$(sha256sum "$COMPILER_PATH" | awk '{ print $1 }')"

mkdir -p \
    "$OUTPUT_DIR/initramfs/etc" \
    "$OUTPUT_DIR/inputs"
chmod 0700 "$OUTPUT_DIR" "$OUTPUT_DIR/inputs"

# @ref LLP 0137#stock-kmi-kernel-module-contract — validate, hash, compile,
# and package private snapshots, not mutable caller pathnames.
python3 - \
    "$RUNTIME_MANIFEST" \
    "$OUTPUT_DIR/inputs/runtime-components.manifest" \
    "$READER_SOURCE" \
    "$OUTPUT_DIR/inputs/expose_emergency_record_reader.c" <<'PY'
import os
import pathlib
import stat
import sys

def snapshot(source_text: str, destination_text: str, maximum: int) -> None:
    source = pathlib.Path(source_text)
    destination = pathlib.Path(destination_text)
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(source, flags)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_size > maximum:
            raise SystemExit(f"snapshot input is not a bounded regular file: {source}")
        chunks = []
        remaining = before.st_size
        while remaining:
            chunk = os.read(fd, min(remaining, 65536))
            if not chunk:
                raise SystemExit(f"snapshot input ended early: {source}")
            chunks.append(chunk)
            remaining -= len(chunk)
        if os.read(fd, 1):
            raise SystemExit(f"snapshot input grew while reading: {source}")
        after = os.fstat(fd)
        current = os.lstat(source)
        identity = (
            "st_dev",
            "st_ino",
            "st_mode",
            "st_size",
            "st_mtime_ns",
            "st_ctime_ns",
        )
        if any(getattr(before, name) != getattr(after, name) for name in identity):
            raise SystemExit(f"snapshot input changed while reading: {source}")
        if any(getattr(after, name) != getattr(current, name) for name in identity):
            raise SystemExit(f"snapshot pathname changed while reading: {source}")
        data = b"".join(chunks)
    finally:
        os.close(fd)
    output_fd = os.open(
        destination,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL,
        0o400,
    )
    try:
        view = memoryview(data)
        while view:
            count = os.write(output_fd, view)
            if count <= 0:
                raise SystemExit(f"snapshot write failed: {destination}")
            view = view[count:]
        os.fsync(output_fd)
    finally:
        os.close(output_fd)

snapshot(sys.argv[1], sys.argv[2], 64 * 1024)
snapshot(sys.argv[3], sys.argv[4], 1024 * 1024)
PY

RUNTIME_MANIFEST="$OUTPUT_DIR/inputs/runtime-components.manifest"
READER_SOURCE="$OUTPUT_DIR/inputs/expose_emergency_record_reader.c"

python3 - "$RUNTIME_MANIFEST" "$READER_SOURCE" "$COMPILER_SHA256" <<'PY'
import hashlib
import pathlib
import re
import sys

manifest_path = pathlib.Path(sys.argv[1])
reader_path = pathlib.Path(sys.argv[2])
raw = manifest_path.read_bytes()
if not raw.endswith(b"\n") or b"\r" in raw or b"\0" in raw:
    raise SystemExit("runtime manifest must be LF-terminated without CR/NUL")
try:
    text = raw.decode("ascii")
except UnicodeDecodeError as error:
    raise SystemExit("runtime manifest must be ASCII") from error
lines = text.splitlines()
if not lines or lines[0] != "stock-kmi-recovery-reader-runtime-v1":
    raise SystemExit("runtime manifest has the wrong header")
required = {
    "adb_transport_config",
    "adb_transport_source",
    "compiler",
    "emergency_record_driver",
    "emergency_record_provisioning",
    "init_source",
    "kernel_config",
    "kernel_source",
    "reader_source",
}
rows = []
for number, line in enumerate(lines[1:], 2):
    match = re.fullmatch(r"component ([a-z][a-z0-9_]{0,63}) ([0-9a-f]{64})", line)
    if match is None:
        raise SystemExit(f"runtime manifest line {number} is noncanonical")
    rows.append(match.groups())
names = [name for name, _digest in rows]
if names != sorted(names) or len(names) != len(set(names)):
    raise SystemExit("runtime manifest component names must be unique and sorted")
if set(names) != required:
    missing = sorted(required - set(names))
    extra = sorted(set(names) - required)
    raise SystemExit(f"runtime manifest component set mismatch: missing={missing} extra={extra}")
digests = dict(rows)
reader_digest = hashlib.sha256(reader_path.read_bytes()).hexdigest()
if digests["reader_source"] != reader_digest:
    raise SystemExit("runtime manifest reader_source digest differs from repository source")
if digests["compiler"] != sys.argv[3]:
    raise SystemExit("runtime manifest compiler digest differs from selected compiler")
PY

RUNTIME_IDENTITY_SHA256="$(
    sha256sum "$RUNTIME_MANIFEST" | awk '{ print $1 }'
)"
READER_SOURCE_SHA256="$(
    sha256sum "$READER_SOURCE" | awk '{ print $1 }'
)"

install -m 0444 "$RUNTIME_MANIFEST" \
    "$OUTPUT_DIR/initramfs/etc/expose-recovery-reader.runtime-manifest"
printf '%s\n' "$RUNTIME_IDENTITY_SHA256" \
    >"$OUTPUT_DIR/initramfs/etc/expose-recovery-reader.identity"
chmod 0444 "$OUTPUT_DIR/initramfs/etc/expose-recovery-reader.identity"

reader_cflags=(
    -Os \
    -std=c11 \
    -Wall \
    -Wextra \
    -Werror \
    "-DEXPOSE_RECOVERY_RUNTIME_IDENTITY_SHA256=\"$RUNTIME_IDENTITY_SHA256\""
)
if [ "$STOCK_KMI_READER_HOST_TEST" = "0" ]; then
    reader_cflags=(-static -s "${reader_cflags[@]}")
fi

"$COMPILER_PATH" \
    "${reader_cflags[@]}" \
    "$READER_SOURCE" \
    -o "$OUTPUT_DIR/initramfs/expose-emergency-record-reader"
chmod 0555 "$OUTPUT_DIR/initramfs/expose-emergency-record-reader"

file "$OUTPUT_DIR/initramfs/expose-emergency-record-reader" \
    >"$OUTPUT_DIR/reader.file.txt"
if [ "$STOCK_KMI_READER_HOST_TEST" = "0" ]; then
    if ! grep -q 'ARM aarch64' "$OUTPUT_DIR/reader.file.txt" ||
            ! grep -q 'statically linked' "$OUTPUT_DIR/reader.file.txt"; then
        echo "ERROR: recovery reader is not a static AArch64 executable" >&2
        exit 1
    fi
else
    observed_host_identity="$(
        "$OUTPUT_DIR/initramfs/expose-emergency-record-reader" --identity
    )"
    if [ "$observed_host_identity" != "$RUNTIME_IDENTITY_SHA256" ]; then
        echo "ERROR: host-test reader returned the wrong runtime identity" >&2
        exit 1
    fi
fi

if [ "$(strings "$OUTPUT_DIR/initramfs/expose-emergency-record-reader" |
        grep -Fxc "$RUNTIME_IDENTITY_SHA256")" -ne 1 ]; then
    echo "ERROR: recovery reader does not carry exactly one runtime identity" >&2
    exit 1
fi

{
    echo "stock_kmi_recovery_reader_build_v1"
    echo "non_creditable_host_test=$STOCK_KMI_READER_HOST_TEST"
    echo "runtime_identity_sha256=$RUNTIME_IDENTITY_SHA256"
    echo "reader_source_sha256=$READER_SOURCE_SHA256"
    echo "reader_binary_sha256=$(sha256sum "$OUTPUT_DIR/initramfs/expose-emergency-record-reader" | awk '{ print $1 }')"
    echo "runtime_manifest_sha256=$(sha256sum "$OUTPUT_DIR/inputs/runtime-components.manifest" | awk '{ print $1 }')"
    echo "identity_file_sha256=$(sha256sum "$OUTPUT_DIR/initramfs/etc/expose-recovery-reader.identity" | awk '{ print $1 }')"
    echo "compiler=$COMPILER_PATH"
    echo "compiler_sha256=$COMPILER_SHA256"
} >"$OUTPUT_DIR/build-evidence.txt"

if [ "$(sha256sum "$RUNTIME_MANIFEST" | awk '{ print $1 }')" != \
        "$RUNTIME_IDENTITY_SHA256" ] ||
        [ "$(sha256sum "$READER_SOURCE" | awk '{ print $1 }')" != \
            "$READER_SOURCE_SHA256" ] ||
        [ "$(sha256sum "$COMPILER_PATH" | awk '{ print $1 }')" != \
            "$COMPILER_SHA256" ] ||
        ! cmp -s \
            "$RUNTIME_MANIFEST" \
            "$OUTPUT_DIR/initramfs/etc/expose-recovery-reader.runtime-manifest" ||
        [ "$(cat "$OUTPUT_DIR/initramfs/etc/expose-recovery-reader.identity")" != \
            "$RUNTIME_IDENTITY_SHA256" ]; then
    echo "ERROR: recovery reader input or packaged identity changed during build" >&2
    exit 1
fi

python3 - "$OUTPUT_DIR" >"$OUTPUT_DIR/sha256sums.txt" <<'PY'
import hashlib
import pathlib
import sys

root = pathlib.Path(sys.argv[1])
for path in sorted(root.rglob("*")):
    if path.name == "sha256sums.txt":
        continue
    if path.is_symlink():
        raise SystemExit(f"unexpected symlink in reader output: {path}")
    if path.is_file():
        print(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(root).as_posix()}")
PY

echo "Built stock-KMI recovery-reader fragment: $OUTPUT_DIR"
