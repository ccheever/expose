# Stage0 should reload UI/physics bundles without rebuilding and rebooting

- Status: Open
- Date: 2026-08-23
- System: Stage0 development loop
- Feedback: N-BLACK rung-6 attended evaluation

## Problem

Every UI or physics change currently requires rebuilding a static AArch64
host, embedding it in the initramfs, relinking the kernel, repacking a boot
image, and temporarily rebooting the phone. That loop is too slow for tuning
interaction feel.

## Proposed direction

Keep a stable, digest-pinned Stage0 runtime booted and let it accept a bounded,
hash-checked scene/application bundle over the existing USB control plane.
Validate the whole candidate before activation, then swap it at a frame
boundary with an explicit rollback path. Kernel, driver, and trusted runtime
changes would still require a rebuild/reboot; scene, styling, and physics
changes should not.

## Resolution required

- Specify the bundle schema, size/resource ceilings, digest identity, and
  compatibility version.
- Define USB transfer, validation, atomic activation, rollback, and evidence
  markers.
- Keep input ownership and Exact authenticated action/projection boundaries
  unchanged across reloads.
- Add a host tool and physical-phone proof of multiple reloads in one boot.

@ref LLP 0157#5-direct-manipulation-scroll
