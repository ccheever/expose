# Main Exact host references DRM backend methods absent from main

- Status: Open
- Date: 2026-08-23
- System: Rust native Exact host Linux build
- Evidence: N-BLACK rung-6 static AArch64 host rebuild

## Symptom

Building `tools/exact-native-host/src/main.rs` from current main for Linux
fails because it references DRM backend APIs and constants that are absent
from the checked-in backend crates, including CRTC reactivation, Qualcomm CWB,
retained-front-buffer refresh, DPMS preparation, and owner-exit guardian
helpers.

The mismatch begins with the accumulated host landing at `49fa9c37`. The
N-BLACK rung-6 retry therefore had to use the last Linux-consistent parent
`630bd2cc` plus the already-reviewed direct-scroll/physics and pointer-capture
changes. That composition passed 25 Linux tests and produced a static AArch64
binary, but it should not be the normal build path.

## Resolution required

- Recover and land the matching DRM backend implementation, or remove/gate
  host calls that are not part of the admitted backend contract.
- Add a clean Linux host build to CI, including static AArch64 cross-linking
  or an equivalent compile-only target.
- Require host/backend source consistency before future phone image packaging.

