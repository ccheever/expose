# 20260505T003502Z P-MUSTANG 018 TCPM Watcher Surface

Lane: `P-MUSTANG`
Attention: unattended
Status: source-only hardening, phone still blocked
Classification: watcher handoff field propagation

## Purpose

The attended 018 review path now records the TCPM/TCPC discriminator fields
that matter for the next Porcelain audit. The remaining no-device gap was the
watcher handoff path: progress files, final summaries, and status-change
environments surfaced the review packet headline fields but not the TCPM/TCPC
details.

## Changes

- `scripts/watch-p-mustang-lane-status.sh` now carries the TCPM/TCPC review
  packet fields into progress, final summary, and status-change environment
  output.
- `scripts/watch-p-mustang-build-machine-status.sh` mirrors the same field
  surface for build-machine polling.
- `scripts/test-p-mustang-watcher-source-ref-env.sh` asserts the local watcher
  handoff path preserves these fields.

## Verification

```text
for f in scripts/watch-p-mustang-lane-status.sh scripts/watch-p-mustang-build-machine-status.sh scripts/test-p-mustang-watcher-source-ref-env.sh; do bash -n "$f" || exit $?; done
scripts/test-p-mustang-watcher-source-ref-env.sh
for t in $(rg --files scripts | rg '^scripts/test-p-mustang-.*\.sh$' | sort); do "$t" || exit $?; done
git diff --check -- scripts/watch-p-mustang-lane-status.sh scripts/watch-p-mustang-build-machine-status.sh scripts/test-p-mustang-watcher-source-ref-env.sh
```

No phone, ADB, fastboot, board claim, lock mutation, or `say` was used.

## Result

P-MUSTANG remains blocked for unattended physical progress. The next attended
018 packet can now carry `tcpm_debug_mux_host`, `tcpm_debug_pd_traffic`,
`tcpm_debug_usb_comm_false`, `tcpm_debug_usb_comm_true`, `tcpc_regmap_present`,
and `tcpc_regmap_range_0_95` through the watcher handoff path.
