# N-SILVER Exact rungs 1b and 2 — attended artifact prepared

**Prepared:** 2026-08-06T22:41:35Z

**Device contact during preparation:** none

**Acceptance state:** attended 2026-08-07; real text accepted, QPNP haptic
shortcut physically negative

**Lineage:** known-good `acm-163`, never the failed rung-1 image

## Outcome

A combined temporary-boot artifact is ready for one attended N-SILVER run:

`bootimg-exactphone-n-silver-haptic-text-from-acm163-172`

Its `boot.img` is 100,663,296 bytes with SHA-256
`b1d8aa14a562780fbfc3970158dc127a1147fefd53f98a3e43100520bd87d584`.
It was built on `expose-builder-nothing` at:

`/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-exactphone-n-silver-haptic-text-from-acm163-172/`

The image derives from the proven `acm-163` boot artifact, SHA-256
`0331cc6c5fd7f63917131ab1ea5e77405152ecbb569cd15295b2b947f88477ee`.
The build admitted the preserved base root by its normalized manifest hash and
reused kernel commit `3637f4904cf55eb3e7eccb9d747d754a4e199740`. It did not use the
rung-1 image that fails at `Trying to unpack rootfs image as initramfs` before
userspace.

## What the run tests

The input remains genuine: `fts_ts` protocol-B `ABS_MT` events flow through
`product/input-evdev`, `product/input`, and `product/exact-adapter`. There is no
synthetic pointer fallback.

For rung 2, stage0 explicitly gives the Exact host
`EXPOSE_TEXT_RASTERIZER=exposure-sans`. The host embeds the Regular 400 and
Bold 700 faces, emits `text=rasterizer-selected mode=exposure-sans`, and uses
the CPU RGBA8 path for both counter frames.

For rung 1b, the image contains the exact installed-build modules:

| Input | SHA-256 |
| --- | --- |
| `hapticdrv.ko` | `038b74b8c288d111fe7520e970e3c77d0661b7e0cb79a04f3be6070bab2d0992` |
| `leds-qpnp-vibrator-ldo.ko` | `03f9238b636efb64fe0594f15b6f5c07b02d5060cae36f1b8bf3504311937e58` |

The latter is appended to the inherited ordered closure, making 172 entries;
the resulting list hash is
`fc89903d323313b1f2ef9484a1d3beadb5af4b6b4e46fee3381ae575f702dc2f`.
After Exact accepts the real tap, the host attempts one 20 ms brightness pulse
only on an LED-class node proven by sysfs to belong to
`leds_qpnp_vibrator_ldo`. It requires idle zero before arming and zero after
stopping. Missing hardware is reported as `haptic=unavailable`. The unsafe
five-second RT6010 `activate=101` diagnostic is not used.

## Built inputs and verification

The Exact integration was compiled against immutable Exact commit
`fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` with Rust 1.93.1 for
`aarch64-unknown-linux-musl`. Both runtime executables are static AArch64 ELF
files with no interpreter:

| Runtime input | SHA-256 |
| --- | --- |
| `expose-exact-native-host-gate` | `d7714171812efeb471952693490faa99a3f80314711b288aeeebb2ea83a6b2e9` |
| `expose-tool` | `0f63e6aea773f7e3fccc226b23a41839a1afb632ac82f2275165fd00cb28245e` |
| combined payload | `5c9bf55f4d078e40617e5fa0c4a397efce257fb1b0194010abb53f2cd7e31641` |

The final built-in initramfs manifest hash is
`76948394cef5c00a16d82d1354228eaad6a03c02836a997394cd9380e7449b18`.
The full build script, known-good script/hash, input ledger, kernel log, final
manifest, and root manifest are stored beside the artifact. The isolated
builder checkout recorded `repo_dirty=yes` because the not-yet-committed
source snapshot was overlaid onto clean main; the frozen payload, binaries,
modules, build script, and integration ledger carry their content hashes.

Host checks completed before staging:

- static AArch64 Rust release compile against the pinned Exact tree;
- static AArch64 C payload compile;
- stage0 registry generation and 27/27 parser-policy tests;
- recipe validation for the expanded command surface;
- shell syntax and build-script checks;
- final boot-container metadata, size, hashes, module count, and marker JSON.

## Attended boundary

The runner is `scripts/run-n-silver-exact-rung1b2-from-acm163-attended.sh`.
It pins N-SILVER serial `00339362A000940`, installed build `2601281407`, slot
`_a`, and the artifact hash. It shares `/home/ccheever/n-silver-phone.lock`
with the prior touch runner, streams ACM telemetry to the operator, and
returns the phone to stock after the temporary boot.

The attended result is recorded in
`20260807T071341Z-n-silver-multitap-haptic-text.md`. The owner accepted the
Exposure Sans appearance and the enlarged composition. Sixty-three genuine
Exact actions committed, but none of the 63 software-complete QPNP pulses was
felt. Rung 1b therefore remains incomplete and moves to the RT6010-native
backend.

The original completion boundary required both physical observations:

1. the Count label uses ordinary curved font glyphs; and
2. the accepted finger tap produces one short physical click or buzz.

`haptic=pulse-complete` proves only a sysfs write and zero stop readback. It is
not evidence that the actuator moved. If the runner reports
`haptic=unavailable` or no physical movement, rung 2 may still complete while
rung 1b proceeds to the narrow RT6010-native backend.
