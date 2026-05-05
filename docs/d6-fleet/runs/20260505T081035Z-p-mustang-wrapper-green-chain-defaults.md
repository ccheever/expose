# 20260505T081035Z P-MUSTANG Wrapper Green Chain Defaults

Lane: `P-MUSTANG`
Attention: unattended
Status: ready, no phone run
Classification: host-side wake-up packet wrapper fix

## Purpose

Fix a no-device wrapper failure found while refreshing the pushed P-MUSTANG
wake-up packet.

After the 018 dry-run was refreshed to the current source, the build-machine
wake-up packet wrapper hit an unset shell variable while copying Green 018
deferred-probe chain hint fields into `local-wrapper-summary.txt`. The fields
are optional in older or partial packet summaries, so the wrapper should emit
`missing` rather than aborting.

No `adb`, `fastboot`, phone boot, Pixel metadata write, board mutation, lock
mutation, or `say` alert was run.

## Change

`scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh` now initializes
these Green 018 review fields before reading the remote packet summary:

```text
remote_green_018_review_deferred_probe_chain_hint
remote_green_018_review_deferred_probe_chain_hint_status
remote_green_018_review_effective_deferred_probe_chain_hint
remote_green_018_review_effective_deferred_probe_chain_hint_status
```

`scripts/test-p-mustang-018-build-machine-wakeup-packet.sh` asserts the wrapper
emits `missing` for those optional fields when the synthetic remote packet does
not provide them.

## Verification

```text
bash -n scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh
bash -n scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
./scripts/test-p-mustang-018-wakeup-packet-current.sh
./scripts/test-p-mustang-018-wakeup-packet.sh
git diff --check -- scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
```

## Result

Porcelain remains blocked on attended 018 execution, operator availability, and
shared claims/locks. The unattended gain is that wrapper packet refreshes no
longer depend on optional Green chain-hint fields being present.
