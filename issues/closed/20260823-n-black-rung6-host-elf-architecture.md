# N-BLACK rung-6 image embedded a host-native Exact executable

- Status: Resolved 2026-08-24
- Date: 2026-08-23
- System: N-BLACK Stage0 Exact host packaging
- Evidence: `/Users/ccheever/n-black-rung6-001/runs/20260823T100508Z` on Bones

## Symptom

The first attended rung-6 temporary boot reached the correct N-BLACK payload,
loaded DRM and touch successfully, then failed before rendering:

```text
stage0 exec failed program=/expose-exact-native-host-gate errno=8
```

The payload recorded status 127 and returned N-BLACK to the bootloader. The
serial-pinned cleanup restored stock build `2603231635`, slot `_a`, with
`sys.boot_completed=1`. No rung-6 result was claimed.

## Root cause

Image `001` embedded Exact host SHA-256 `74559880…f7236`, an x86-64 PIE with
`/lib64/ld-linux-x86-64.so.2`, rather than a static AArch64 executable. The
image builder pinned its bytes but did not validate its ELF machine or
interpreter contract.

## Resolution required

- Rebuild rung 6 with the reviewed static AArch64 host used by rung 12.
- Make the inherited image builder reject non-AArch64 or interpreter-bearing
  Exact host and launcher binaries before creating an integration root.
- Repeat the attended rung-6 interaction and retain physical fling plus owner
  observation evidence before proceeding to rung 12.

## Resolution

The inherited image builder now rejects staged executables whose ELF machine
is not AArch64 or whose program headers request an interpreter. N-BLACK image
007 embedded static AArch64 Exact host SHA-256
`03a8c455190a1106ba95e37cf641c173e1c1196cd1758c440fbdc7c802de50af`.
Its attended run passed the physical-fling machine gate and owner observation
gate, then restored stock build `2603231635`, slot `_a`, fully booted. Evidence:
`/Users/ccheever/n-black-rung6-007/runs/20260824T050029Z` on Bones and
`docs/exact-drm-pixel-runs/20260824T050029Z-n-black-rung6-fling-attended.md`.
