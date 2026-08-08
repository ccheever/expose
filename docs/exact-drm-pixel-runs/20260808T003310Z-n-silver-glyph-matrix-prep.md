# N-SILVER Glyph matrix-node discriminator preparation (image 187)

**Prepared:** 2026-08-08T00:33:10Z

**Device:** N-SILVER, serial `00339362A000940`

**Image:** `bootimg-exactphone-n-silver-glyph-matrix-from-acm163-187`

**Image SHA-256:**
`08db036148073f1377067929ce9032668ee7108fce89673567a5e30f0a50a721`

**Lineage:** known-good `acm-163`, never the initramfs-failing rung-1 image

**Device contact during preparation:** none

## Purpose and boundary

Image 186's unattended zero-input validation
(`/home/ccheever/n-silver-glyph-186/runs/20260807T233500Z`) loaded the exact
`2601281407` `leds-aw20144.ko` cleanly but found exactly one AW20144-owned
LED-class node, `matrix-leds`, so its exactly-two-node arming assumption
failed closed before the UI. That count does not by itself determine whether
the `0x21` client exists and bound. Image 187 corrects four things:

1. **As-found arming contract.** The host arms on the AW20144-owned node set
   as discovered (N >= 1), still fail-closed: canonicalized
   `device/driver/module` must resolve to `leds_aw20144`, canonical device
   paths must be distinct, `max_brightness >= 64`, brightness must read zero
   pre-arm, and arming performs zero writes. Markers now carry `node_count`,
   the node list, and per-node `glyph=led-node ... driver_dir=` evidence.
2. **Definitive second-client evidence.** During arming the host enumerates
   `/sys/bus/i2c/devices` (bounded) and emits `glyph=i2c-device id=... name=...
   driver=...` for every client whose name contains `aw20144` or whose driver
   module is `leds_aw20144` — an unbound `0x21` client still surfaces by its
   DT name. The rc also lists `/sys/bus/i2c/drivers` and
   `/sys/bus/i2c/devices` and readlinks the now-known
   `/sys/class/leds/matrix-leds` identity paths.
3. **Self-matching kmsg needle fixed.** The image label and init tag no
   longer contain `aw20144` (label family `glyph-matrix`), so the `aw20144`
   kmsg captures (budget raised to 240 lines, plus a targeted `aw20144_en`
   grep) now surface genuine driver/DT lines instead of tag echoes.
4. **Pre-acceptance shutdown wart fixed.** The image-186 error path issued an
   orderly Exact shutdown before initial projection acceptance and recorded
   `XN_OPERATION_ENVELOPE_INVALID`; the host now requests orderly shutdown
   only after acceptance and otherwise reports the documented
   "unavailable before initial projection acceptance" state.

Per-tap behavior is unchanged in kind: after the unchanged RT6010 RTP pulse,
one bounded brightness-64 light / 400 ms hold / zero-off sequence with
readbacks across every armed node, forced-off on any failure. Scope remains
whole-bank light/off only.

## Build and verification

Built on `expose-builder-nothing` from clean worktree at Expose commit
`90623f0` (`repo_dirty=no`) under `LC_ALL=C`, via
`scripts/build-nothing-phone-exact-rung3-glyph-from-acm163.sh`. All recorded
ACM-163 inputs re-verified; empty kernel source diff; AVB-footer-restored
image exactly 100,663,296 bytes.

Pinned inputs rebuilt for this image:

| Input | SHA-256 |
| --- | --- |
| `expose-exact-native-host-gate` (as-found arming, i2c inventory, shutdown fix) | `ed90c0f1cd1d5d779ce3ebb604b92ffad0c399824b90de360bf6406c3d287943` |
| `expose-init` (tag `exactphone-n-silver-glyph-matrix-from-acm163-187`) | `84b0913f4374cb6e754426a8d6807f1cb671a16f8a970404690176aacaf54ed1` |
| `expose-tool` (unchanged from image 186) | `34b38cedb2a3e193913ccd603c74788254bdd7c0a2a9e1d0f0cc5c7b6d29f873` |
| `leds-aw20144.ko` (exact `2601281407`) | `53df141e5edfe5db47dd921984057f8ed788f6bbea9ece8fafc36d5e42bc5e48` |
| payload `expose-rung3-n-silver-glyph-target.rc` | `2c879215b5935c55f99991e6e0289a649f18fcf188805d0c7131ed43d1818e36` |

Host checks: stage0 validator 27/27; recipe gate; ShellCheck/`bash -n`;
rustfmt; `cargo check` + clippy against pinned Exact `fc8775a9`; the built
gate binary contains the new `glyph=i2c-device`/`node_count=` markers and no
longer contains the retired exactly-two contract string.

The noncredit marker keeps
`module_archive_build=2603231635-plus-exact-2601281407-touch-haptics-glyph-config`
with the installed-build mismatch acknowledged; the artifact remains stage0
noncredit.

## Staging and pending boundaries

Image and runner staged at Minisforum `/home/ccheever/n-silver-glyph-187`.
Two boundaries remain, in order:

1. **Unattended zero-input validation boot** — held until the coordinator
   clears the bench (the owner's rung-4 attended spot-check is in progress).
   Expected decisive markers: `payload_glyph_led_module_result ...
   result=loaded`, `glyph=i2c-device` line(s) settling the `0x21` question,
   `glyph=led-node`, `glyph=armed ... node_count>=1`,
   `accepted_exact_taps=0`, zero brightness writes, clean stock return.
2. **The attended run.** Rung 3 completes only on the owner's physical
   light/off observation.
