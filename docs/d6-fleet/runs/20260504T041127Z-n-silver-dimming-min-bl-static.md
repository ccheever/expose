# N-SILVER `dimming_min_bl` static review

Status: source/static only; no Silver phone run queued

## Summary

This pass followed the sibling `SetDimmingMinBl()` path left open after Clear
run `157` closed duplicate `SetDimmingEnable(1)` / `dimming_dyn_ctrl=1` work.
It confirms `dimming_min_bl` is a real, separate stock API and a live DRM
connector property, but it does not expose a concrete stock caller or nonzero
stock value. Treat it as source-reviewed/no-run unless future stock evidence
names the missing value or callsite.

No phone, `adb`, `fastboot`, or build-machine device action was run for this
review.

## Source Findings

- `libsdmclient.so` exposes parallel service/client entries for dimming enable
  and min-backlight:
  `SDMServices::SetDimmingEnable` at `0xae08c`,
  `SDMServices::SetDimmingMinBl` at `0xae1a8`,
  `ConcurrencyMgr::SetDimmingEnable` at `0x44c50`,
  `ConcurrencyMgr::SetDimmingMinBl` at `0x49ea0`,
  `SDMDisplayBuiltIn::SetDimmingEnable` at `0x8e94c`, and
  `SDMDisplayBuiltIn::SetDimmingMinBl` at `0x8eaa0`.
- `libsdmcore.so` exports `DisplayBase::SetDimmingEnable(int)` at `0x5b840`
  and `DisplayBase::SetDimmingMinBl(int)` at `0x5ba80`. The two methods are
  adjacent but distinct.
- `SetDimmingEnable` loads the 16-byte PP payload header at rodata `0x1d110`:
  feature id `0x15`, version `1`, payload size `8`.
- `SetDimmingMinBl` loads the adjacent header at rodata `0x1d120`: feature id
  `0x16`, version `1`, payload size `8`. It clamps negative input to zero
  with `bic w9, w20, w20, asr #31`, stores the clamped value into the payload,
  and calls `SetPPConfig` with a 40-byte payload.
- `libsdedrm.so` maps connector property names through
  `DRMPropertyManager::GetPropertyEnum`: `dimming_bl_lut` to enum `0x99`,
  `dimming_dyn_ctrl` to enum `0x9a`, and `dimming_min_bl` to enum `0x9b`.
  `DRMDppsManagerImp::InitConnProps()` then caches live connector property ids
  by those enum slots.
- Retained live connector inventories repeatedly expose connector `62`
  property `dimming_min_bl` as range `0..16383`, current `0`, property id `66`.
  The sibling `dimming_dyn_ctrl` is property id `65`.
- A broad extracted-firmware string pass did not find a display XML/property
  config, displayconfig client, or other stock caller that names a concrete
  `SetDimmingMinBl` value. Outside retained Expose logs and debug-symbol text,
  the relevant names appear only in the SDM client/core/DRM display libraries.

## Decision

Do not queue a Silver `dimming_min_bl` phone run from property existence alone.
The only safe stock-backed facts are the separate API boundary, payload feature
id, and live connector property range/current value. A run would still require
one of:

- a stock caller with a concrete value;
- a stock log or trace showing `SetDimmingMinBl()` being invoked;
- a reviewed reason to run an explicitly non-stock exploratory value under a
  different risk label.

Do not combine `dimming_min_bl` with `dimming_dyn_ctrl=1` just because the
methods are adjacent. Clear `157` already closed the dimming-enable side effect
as accepted-but-insufficient.

## Next

Keep N-SILVER source-only. Reopen `dimming_min_bl` only if new stock evidence
names the caller/value, or if the board deliberately authorizes a value-guess
experiment outside the current stock-equivalence lane.
