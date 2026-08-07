# N-SILVER Glyph AW20144 discriminator preparation

**Prepared:** 2026-08-07T23:31:23Z

**Device:** N-SILVER, serial `00339362A000940`

**Image:** `bootimg-exactphone-n-silver-glyph-aw20144-from-acm163-186`

**Image SHA-256:**
`211d5c3c59a4c62a73a583b414a551cd3ba4ed06b9b623bebd38cc01c33b5cba`

**Lineage:** known-good `acm-163`, never the initramfs-failing rung-1 image

**Device contact during preparation:** one read-only stock preflight
(`adb devices`, incremental, `sys.boot_completed`); no boot, flash, or write

## Purpose and boundary

Rung 3's blocker was stale: the exact `2601281407` `leds-aw20144.ko`
(SHA-256 `53df141e5edfe5db47dd921984057f8ed788f6bbea9ece8fafc36d5e42bc5e48`,
95,008 bytes, byte-identical to the `2603231635` OTA module, no module
dependencies) was already present in the local N-SILVER `vendor_dlkm`
recovery archive and is covered by
`docs/d6-fleet/manifests/20260806-n-silver-2601281407-vendor_dlkm-modules-sha256.txt`.

Image 186 packages that module into the proven image-185 construction and
arms a tap-gated whole-bank Glyph discriminator beside the completed RT6010
haptic path:

- stage0 loads the module through the new fixed `load-glyph-led-module`
  command (path compile-time constant, `finit_module` flags 0, verified by
  `/sys/module/leds_aw20144`);
- the native host arms only after identifying exactly two LED-class nodes
  whose `device/driver/module` resolves to `leds_aw20144`, on I2C clients
  `0x20` and `0x21`, with `max_brightness >= 64` and idle brightness zero —
  arming performs zero writes;
- each accepted genuine `fts_ts` tap, after the unchanged RT6010 RTP pulse,
  writes brightness 64 to both banks, requires 64/64 readback, holds 400 ms,
  writes zero, and requires 0/0 readback; any failure forces both banks to
  zero and fails closed;
- the new `glyph-aw20144` selector is admitted through stage0's fixed
  command whitelist (the image-184 lesson), as the optional sixth
  `run-exact-drm-touch` argument mapped to `EXPOSE_GLYPH_MODE`.

Scope stays whole-bank light/off only: no `/dev/led_strips`, no stock effect
bins, no animation reproduction, no per-slot mapping.

## Build and verification

Built on `expose-builder-nothing` from clean worktree
`/home/ccheever/expose-build/worktrees/glyph-186-build` at Expose commit
`1bf269b` (`repo_dirty=no`), by
`scripts/build-nothing-phone-exact-rung3-glyph-from-acm163.sh` under
`LC_ALL=C` (the preserved-root manifest evidence hash is C-locale sort
order). All recorded ACM-163 inputs re-verified: base boot `0331cc6c...`,
root manifest, 171-row module closure, kernel commit `3637f490...`,
exact-build touch/haptic modules, and the 357-byte `haptic_config.bin`. The
kernel source diff is empty and the AVB-footer-restored image is exactly
100,663,296 bytes.

Pinned integration inputs rebuilt for this image:

| Input | SHA-256 |
| --- | --- |
| `expose-exact-native-host-gate` (Stage0Glyph; Rust 1.93.1 static `aarch64-unknown-linux-musl`, Exact `fc8775a9`, `-C link-self-contained=no`, zig-shim linker) | `dc5ea0a708a1a64e0e2816dbe7a6b79bb58799845813c5c824201a6d675ed8e9` |
| `expose-tool` (glyph mode/loader plumbing) | `34b38cedb2a3e193913ccd603c74788254bdd7c0a2a9e1d0f0cc5c7b6d29f873` |
| `expose-init` (tag `exactphone-n-silver-glyph-aw20144-from-acm163-186`) | `14fac4a6b1a950fdb767d590189af0988bedc4aabaeb413d2a170b4938064f01` |
| `leds-aw20144.ko` (exact `2601281407`) | `53df141e5edfe5db47dd921984057f8ed788f6bbea9ece8fafc36d5e42bc5e48` |
| payload `expose-rung3-n-silver-glyph-target.rc` | `c916a308839cce14300a376d35d74678ef4c502e72e013acec5bfe7ef86b8950` |

Host checks before staging: stage0 validator 27/27 including registry/C
dispatch sync for the new command and six-argument admission;
`test-dev-stage0-recipe-gate.sh`; AArch64 `-Wall -Wextra -Werror` C
cross-compile; `cargo check`/clippy of the integration workspace against
pinned Exact `fc8775a9`; rustfmt, ShellCheck, `bash -n`.

The noncredit marker records
`module_archive_build=2603231635-plus-exact-2601281407-touch-haptics-glyph-config`
with the installed-build mismatch explicitly acknowledged. The artifact
remains stage0 noncredit and claims no LLP 0137 item 12, LLP 0147
developer-pixel, or LLP 0151 credit.

## Staging and pending boundaries

The image and serial-pinned runner are staged on the Minisforum at
`/home/ccheever/n-silver-glyph-186`. Two boundaries remain:

1. **Unattended zero-input validation boot** (LLP 0151 standing authority,
   image-182/185 precedent): one temporary `fastboot boot` with nobody
   touching the panel, expected to show `payload_glyph_led_module_result ...
   result=loaded`, `glyph=armed`, both-client bind, `accepted_exact_taps=0`,
   and zero brightness writes, then clean stock return. Deferred while the
   owner's current attended bench window is open; it must take the phone
   lock only after the bench is clear.
2. **The attended run itself.** Rung 3 completes only when the owner
   physically sees the Glyph light and return to off on accepted taps.
   Machine readbacks cannot substitute for that observation.
