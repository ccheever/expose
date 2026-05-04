# 20260504T012211Z P-MUSTANG Green MAX77759 Artifact Intake

Lane: `P-MUSTANG`
Attention: unattended
Status: complete
Classification: host-side replication-gate prep / no phone run

## Purpose

Update the blocked Porcelain controlled-replication capsule with the exact
P-GREEN source-backed MAX77759 USB data-switch artifact set. This gives
P-MUSTANG a concrete future comparison target while preserving the current
rule: no Porcelain phone run until Green produces reviewed phone evidence and
the board explicitly assigns a controlled replication back to P-MUSTANG.

## Upstream Candidate

Green host-only artifact set:

```text
label=p-green-max77759-usbsw-rootdiag-001-attended-wait
init_boot_image=/home/ccheever/expose-build/images/p-green-max77759-usbsw-rootdiag-001-attended-wait/init_boot.img
init_boot_image_sha256=e49ff8b201c199c0a8c1d3ec95ad343380a083c2b4bd71d95a33bf769badf8d0
boot_image=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/p-green-max77759-usbsw-builtin-initramfs-pmsg-poll-handoff-001/boot.img
boot_image_sha256=2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749
kernel_base=android15-6.6-2025-10_r22
kernel_commit=6eb5b2a8c46b6393ccde67a51f2e2f56277791c6
patch_diff_sha256=28ad864004a2fdcf331c7be4927bea6f20e8c4d57e32a1b2ad0828004305ab50
kernel_release=6.6.102-android15-8-g6eb5b2a8c46b-dirty-ab14739656-4k
cmdline_delta=tcpci_maxim.force_usb_comm_capable=1
payload_rc_sha256=58ff6dc43bfbb52574151318c7cfce1f02cfb20db099e453de123d7032c4ab70
module_list_sha256=e2acc7277dd61b165829165d91737dfbe9326881511c9b4917bf7a553d8fde66
wrapper_sha256sums_sha256=f84eeb04e750db784663a7522e2e490dd6c0e6662ccd8af94222a5921df5fff2
```

Source and build records:

- `docs/d6-fleet/runs/20260504T001107Z-p-green-max77759-source-plan.md`
- `docs/d6-fleet/runs/20260504T002540Z-p-green-max77759-common-gki-build.md`
- `docs/d6-fleet/runs/20260504T003755Z-p-green-max77759-boot-image-packaging.md`
- `docs/d6-fleet/runs/20260504T010126Z-p-green-max77759-init-boot-wrapper-build.md`
- `docs/d6-fleet/runs/20260503T235049Z-p-green-max77759-usbsw-handoff.md`

## P-MUSTANG Capsule Update

Updated
`docs/d6-fleet/runs/20260504T002411Z-p-mustang-controlled-replication-gate.md`
so the `artifact` block no longer has empty placeholders for the Green
candidate. The capsule now records the upstream Green artifact paths, hashes,
kernel provenance, runner payload, module list, and the remaining condition:
Green must first pass post-restore recaptures, qualification, and the attended
MAX77759 phone run before Porcelain can even be reviewed for replication.

The update intentionally does not name a Porcelain image to run. If Green later
passes the replication gate, the board still has to choose whether Porcelain
uses the same `mustang` artifact set or a rebuilt Porcelain-specific derivative.

## Artifact Existence Check

Build-machine hash check after the capsule update:

```text
e49ff8b201c199c0a8c1d3ec95ad343380a083c2b4bd71d95a33bf769badf8d0  /home/ccheever/expose-build/images/p-green-max77759-usbsw-rootdiag-001-attended-wait/init_boot.img
2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749  /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/p-green-max77759-usbsw-builtin-initramfs-pmsg-poll-handoff-001/boot.img
e2acc7277dd61b165829165d91737dfbe9326881511c9b4917bf7a553d8fde66  /home/ccheever/expose-build/images/p-green-max77759-usbsw-rootdiag-001-attended-wait/pixel-google-charger-gcpm.modules.load
f84eeb04e750db784663a7522e2e490dd6c0e6662ccd8af94222a5921df5fff2  /home/ccheever/expose-build/images/p-green-max77759-usbsw-rootdiag-001-attended-wait/SHA256SUMS
28ad864004a2fdcf331c7be4927bea6f20e8c4d57e32a1b2ad0828004305ab50  /home/ccheever/expose-build/kernel/worktrees/pixel-green-max77759-usbsw-20260504T001614Z/expose-p-green-max77759-usbsw-applied.diff
58ff6dc43bfbb52574151318c7cfce1f02cfb20db099e453de123d7032c4ab70  /home/ccheever/projects/expose-p-mustang-main/src/phase0/nothing-builtin-init/payload/expose-pixel-direct-role-vbus-rootdiag-017-attended-wait.rc
```

The recorded upstream artifact set exists on the phone host. This still does
not make it a phone-approved Green or Porcelain run.

## Current Scanner Result

Build-machine read-only scan:

```text
P-MUSTANG replication candidate scan
evidence_root=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence
baseline_dir=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z
baseline_prefix=expose-pixel-d4-017
include_baseline=no

blocked  | BLOCKED_NO_ACTIONABLE_USB_DELTA | expose-pixel-d4-014 | candidate differs from baseline but does not show downstream, HID/input, or usb_comm=true

scan_summary:
scanned=1
ready=0
malformed=0
scan_result=NO_READY_CANDIDATES
```

There is still no reviewed Green phone-run evidence and no ready candidate that
reopens Porcelain.

## Device State

The latest read-only Porcelain transport check before this note still showed
stock Android:

```text
adb_state=device
sys.boot_completed=1
fingerprint=google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys
fastboot_rows=0
```

No phone payload was booted, flashed, or written for this step.

## Gate Status

P-MUSTANG remains parked as the controlled Pixel evidence lane. The next
Porcelain action is still blocked on a reviewed Green MAX77759/non-role-ladder
phone result, `scripts/check-p-mustang-replication-gate.sh`, board assignment,
operator availability, and a fresh attended capsule.
