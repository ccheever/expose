# Pixel 10 Pro XL Recovery Ladder

Host-assisted recovery notes for the **Pixel 10 Pro XL** (`mustang`) during Expose Phase 0 work.

This is the recovery/supportability companion to [Phase 0: Pixel 10 Pro XL Getting Started](./phase0-pixel-10-pro-xl-getting-started.md) and exists to satisfy LLP 0103's requirement for concrete host-assisted recovery documentation.

## Reality Check

Tensor/Pixel recovery is narrower than the Nothing Phone path described in LLP 0106.

- There is no public Qualcomm-style `9008` / Sahara / firehose / EDL escape hatch to assume exists here.
- If the device still presents a fastboot-capable USB target, recovery is usually possible.
- If the device drops below that point, the practical fallback becomes Google support / RMA much faster than on Qualcomm devices.

Treat that as a safety constraint, not a philosophical difference.

## Known-Good Prerequisites

- Use a known-good USB-C data cable.
- Keep one checksum-verified staged factory image on disk.
- Know the physical bootloader key combo:

```text
power the phone off
hold Volume Down
press Power while still holding Volume Down
```

- Distinguish the two fastboot modes:
  - `adb reboot bootloader` -> **bootloader fastboot**
  - `adb reboot fastboot` -> **userspace fastbootd**

## Recovery Ladder

### 1. Android still boots

Use this state to gather evidence, not to improvise.

- Re-run stock capture scripts.
- Stage or verify the current factory image.
- Reboot intentionally into bootloader before experimenting further.

### 2. Android does not boot, but bootloader fastboot is reachable

This is the main recoverable failure mode.

Primary path:

- Use **Android Flash Tool**: <https://flash.android.com>

Secondary path:

- Use the guarded wrapper, `./scripts/restore-pixel-10-pro-xl-stock.sh --execute <staged-bundle-dir>`, if you need a repo-local scripted flow and the preflight confirms the staged bundle matches the device well enough to be a safe restore target.

After recovery:

- Re-enable USB debugging.
- Re-capture stock Android and bootloader state.

### 3. Device returns to fastboot after a failed temporary probe

Treat that as a controlled failure, not an invitation to flash more things.

- Capture the fastboot-visible state:

```bash
./scripts/capture-pixel-10-pro-xl-bootloader-state.sh --label post-probe-fastboot
```

- Review the probe evidence and decide whether the next step is:
  - better observability
  - a stock restore
  - or stopping the probe track

### 4. Device enters userspace fastbootd during stock flashing

This is expected during modern Pixel stock flashing.

- Do not disconnect the cable just because the screen or USB mode changes.
- Let Android Flash Tool or the guarded local restore flow continue.

### 5. Device is not visible over `adb`, but physical bootloader entry still works

Use the physical key combo to reach bootloader, then recover through:

1. Android Flash Tool
2. `./scripts/restore-pixel-10-pro-xl-stock.sh --execute <staged-bundle-dir>`

The absence of `adb` alone is not yet a disaster.

### 6. Device is not visible over `adb` or `fastboot`

Checklist:

1. Try a different known-good cable.
2. Try a different USB port.
3. Retry the physical bootloader key combo from a powered-off state.
4. Retry on Android Flash Tool once more if the device enumerates again.

If the device still will not present as a fastboot-capable USB target, the practical next step is **Google support / RMA**, not a speculative low-level rescue workflow.

## Restore Preference Order

For Tensor Pixels, prefer recovery paths in this order:

1. **Android Flash Tool** for the first restore proof and for most operator recovery
2. **Local staged `flash-all.sh` via `restore-pixel-10-pro-xl-stock.sh`** when the exact bundle is known-good and the operator wants a local scripted path
3. **RMA / vendor service** once the device no longer exposes a viable USB recovery target

## Operator Notes

- Do not treat an older archived factory bundle as automatically safe for a newly delivered device.
- Compare the delivered device's build fingerprint, bootloader version, and baseband against the candidate restore bundle first.
- Preserve a reviewable artifact of the successful restore path, such as an Android Flash Tool note naming the flashed build or the local guarded-wrapper transcript bundle.
- If the local restore preflight fails or the stock round-trip is not repeatable, record the track as `Blocked on restore path` and stop before custom probes.
- Do not escalate from a failed transient probe to persistent flashing unless the restore path has already been functionally proven on this device.
