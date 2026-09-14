#!/bin/bash
# Stage the smallest in-process AGM plugin closure for the rung-11 probe.
# Does not vendor the blobs into git.
#
# @ref LLP 0157#11-sound - the rate-ch-fmt mixer control is created by
# libagm_mixer_plugin on virtual card 100. Plugin DT_NEEDED is libagmclient;
# we install libagm.so under that name so the plugin talks to GSL in-process
# instead of binder agmservice.

set -euo pipefail

EXTRACT="${EXTRACT:-/home/ccheever/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/selected-extract}"
DEST="${DEST:-/home/ccheever/expose-agm-stage}"

die() { echo "ERROR: $*" >&2; exit 1; }
require_file() { [ -f "$1" ] || die "missing: $1"; }

require_file "$EXTRACT/vendor/bin/agmplay"
require_file "$EXTRACT/vendor/lib64/libagm.so"
require_file "$EXTRACT/vendor/lib64/libagm_mixer_plugin.so"
require_file "$EXTRACT/vendor/lib64/libagm_pcm_plugin.so"
require_file "$EXTRACT/vendor/lib64/libsndcardparser.so"
require_file "$EXTRACT/vendor/etc/backend_conf.xml"
require_file "$EXTRACT/vendor/etc/card-defs.xml"
require_file "$EXTRACT/vendor/etc/acdbdata/kera_qrd/QRD_kera_acdb_cal.acdb"
require_file "$EXTRACT/vendor/etc/audio/sku_kera/mixer_paths_kera_qrd.xml"
require_file "$EXTRACT/system/system/bin/bootstrap/linker64"
require_file "$EXTRACT/system/system/lib64/bootstrap/libc.so"

grep -Fq 'name="CODEC_DMA-LPAIF_RXTX-RX-0"' \
    "$EXTRACT/vendor/etc/backend_conf.xml" ||
    die "backend_conf.xml no longer names the kera speaker RX backend"
grep -Fq 'libagm_mixer_plugin.so' "$EXTRACT/vendor/etc/card-defs.xml" ||
    die "card-defs.xml no longer names libagm_mixer_plugin.so"
grep -Fq '<id>100</id>' "$EXTRACT/vendor/etc/card-defs.xml" ||
    die "card-defs.xml no longer registers virtual card 100"

rm -rf "$DEST"
install -d "$DEST/system/bin" "$DEST/system/lib64" "$DEST/system/etc" \
    "$DEST/vendor/bin" "$DEST/vendor/lib64" \
    "$DEST/vendor/etc/audio/sku_kera" \
    "$DEST/vendor/etc/acdbdata/kera_qrd"

install -m 0755 "$EXTRACT/system/system/bin/bootstrap/linker64" \
    "$DEST/system/bin/linker64"
install -m 0644 "$EXTRACT/system/system/lib64/bootstrap/libc.so" \
    "$DEST/system/lib64/libc.so"
install -m 0644 "$EXTRACT/system/system/lib64/bootstrap/libm.so" \
    "$DEST/system/lib64/libm.so"
install -m 0644 "$EXTRACT/system/system/lib64/bootstrap/libdl.so" \
    "$DEST/system/lib64/libdl.so"
install -m 0644 "$EXTRACT/system/system/lib64/bootstrap/libdl_android.so" \
    "$DEST/system/lib64/libdl_android.so"
install -m 0644 "$EXTRACT/system/system/lib64/ld-android.so" \
    "$DEST/system/lib64/ld-android.so"
install -m 0755 "$EXTRACT/vendor/bin/agmplay" "$DEST/vendor/bin/agmplay"
install -m 0644 "$EXTRACT/vendor/etc/backend_conf.xml" \
    "$DEST/vendor/etc/backend_conf.xml"
install -m 0644 "$EXTRACT/vendor/etc/card-defs.xml" \
    "$DEST/vendor/etc/card-defs.xml"
if [ -f "$EXTRACT/vendor/etc/mem_logger_config.xml" ]; then
    install -m 0644 "$EXTRACT/vendor/etc/mem_logger_config.xml" \
        "$DEST/vendor/etc/mem_logger_config.xml"
fi
install -m 0644 "$EXTRACT/vendor/etc/audio/sku_kera/mixer_paths_kera_qrd.xml" \
    "$DEST/vendor/etc/audio/sku_kera/mixer_paths_kera_qrd.xml"
install -m 0644 "$EXTRACT/vendor/etc/audio/sku_kera/mixer_paths_kera_qrd.xml" \
    "$DEST/system/etc/mixer_paths.xml"
install -m 0644 "$EXTRACT/vendor/etc/acdbdata/kera_qrd/"* \
    "$DEST/vendor/etc/acdbdata/kera_qrd/"
# libagm get_acdb_files_from_directory uses /vendor/etc/acdbdata/ itself,
# not the kera_qrd sku subdir. Stage the cal files at that top level too.
install -m 0644 \
    "$EXTRACT/vendor/etc/acdbdata/kera_qrd/QRD_kera_acdb_cal.acdb" \
    "$DEST/vendor/etc/acdbdata/QRD_kera_acdb_cal.acdb"
install -m 0644 \
    "$EXTRACT/vendor/etc/acdbdata/kera_qrd/QRD_kera_workspaceFileXml.qwsp" \
    "$DEST/vendor/etc/acdbdata/QRD_kera_workspaceFileXml.qwsp"

python3 - "$EXTRACT" "$DEST" <<'PY'
import os, shutil, subprocess, sys

extract, dest = sys.argv[1], sys.argv[2]
search = [
    os.path.join(extract, "vendor/lib64"),
    os.path.join(extract, "system/system/lib64"),
    os.path.join(extract, "system/system/lib64/bootstrap"),
]
skip = {
    "libc.so", "libm.so", "libdl.so", "ld-android.so", "libdl_android.so",
}
# Resolve plugin agm_* via in-process libagm, not binder libagmclient.
alias_skip = {"libagmclient.so"}
roots = [
    "libagm_mixer_plugin.so",
    "libagm_pcm_plugin.so",
    "libagm.so",
    "libsndcardparser.so",
    "libagmmixer.so",
    "libtinyalsa.so",
    "libc++.so",
]

def needed(path):
    out = subprocess.check_output(["readelf", "-d", path], text=True)
    libs = []
    for line in out.splitlines():
        if "(NEEDED)" in line and "[" in line:
            name = line.split("[", 1)[1].split("]", 1)[0]
            if name not in alias_skip:
                libs.append(name)
    return libs

def find_lib(name):
    for directory in search:
        path = os.path.join(directory, name)
        if os.path.isfile(path):
            return path
    return None

seen = set()
missing = []
queue = list(roots)
copied = []
while queue:
    name = queue.pop(0)
    if name in seen:
        continue
    seen.add(name)
    if name in skip or name in alias_skip:
        continue
    src = find_lib(name)
    if src is None:
        missing.append(name)
        continue
    if "/vendor/lib64/" in src.replace("\\", "/"):
        out = os.path.join(dest, "vendor/lib64", name)
    else:
        out = os.path.join(dest, "system/lib64", name)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    shutil.copy2(src, out)
    os.chmod(out, 0o644)
    copied.append(name)
    for dep in needed(src):
        if dep not in seen:
            queue.append(dep)

if missing:
    raise SystemExit("missing libs: " + ", ".join(missing))

agm = os.path.join(dest, "vendor/lib64/libagm.so")
client = os.path.join(dest, "vendor/lib64/libagmclient.so")
shutil.copy2(agm, client)
os.chmod(client, 0o644)
print("copied", len(copied), "libs plus libagmclient alias")
PY

file "$DEST/system/bin/linker64" | grep -q 'ARM aarch64' ||
    die "staged linker64 is not aarch64"
file "$DEST/vendor/bin/agmplay" | grep -q 'ARM aarch64' ||
    die "staged agmplay is not aarch64"
[ ! -L "$DEST/system/bin/linker64" ] || die "staged linker64 must not be a symlink"
require_file "$DEST/vendor/lib64/libagm.so"
require_file "$DEST/vendor/lib64/libagmclient.so"
require_file "$DEST/vendor/lib64/libagm_mixer_plugin.so"
require_file "$DEST/vendor/lib64/libar-gsl.so"
cmp -s "$DEST/vendor/lib64/libagm.so" "$DEST/vendor/lib64/libagmclient.so" ||
    die "libagmclient alias is not a copy of libagm"

echo "Staged in-process AGM plugin closure at $DEST"
find "$DEST" -type f -printf '%s\t%p\n' | sort
