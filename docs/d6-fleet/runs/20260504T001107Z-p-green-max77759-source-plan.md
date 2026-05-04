# 20260504T001107Z P-GREEN MAX77759 Source-Backed Implementation Plan

Lane: `P-GREEN`
Attention: unattended
Status: complete
Classification: source review / implementation planning

## Purpose

Convert the P-MUSTANG 017 split into a safe implementation shape for the
P-GREEN MAX77759 handoff. This is not a phone run and not a build artifact.

## Primary Source Facts

Public Android common kernel source for the project Pixel common/GKI tag
`android15-6.6-2025-10_r22` shows the relevant path:

- `drivers/usb/typec/tcpm/tcpci_maxim_core.c` defines
  `TCPC_VENDOR_USBSW_CTRL = 0x93`,
  `TCPC_VENDOR_USBSW_CTRL_ENABLE_USB_DATA = 0x9`, and
  `TCPC_VENDOR_USBSW_CTRL_DISABLE_USB_DATA = 0`.
- The Maxim driver callback
  `max_tcpci_set_partner_usb_comm_capable(..., bool capable)` writes that
  register through the driver regmap.
- The driver installs that callback as
  `chip->data.set_partner_usb_comm_capable`.
- `drivers/usb/typec/tcpm/tcpm.c` has
  `tcpm_set_partner_usb_comm_capable(...)`, logs
  `Setting usb_comm capable true/false`, and calls the TCPC callback when it
  exists.
- `tcpm.c` calls that TCPM helper from both source-side and sink-side PD
  negotiation paths when the peer advertises USB-communication capability.

Source links:

- https://android.googlesource.com/kernel/common/+/refs/tags/android15-6.6-2025-10_r22/drivers/usb/typec/tcpm/tcpci_maxim_core.c
- https://android.googlesource.com/kernel/common/+/refs/tags/android15-6.6-2025-10_r22/drivers/usb/typec/tcpm/tcpm.c

## Implementation Decision

The P-GREEN handoff must not be another userspace role ladder and must not be
a blind SPMI/register write. The acceptable implementation shapes are:

1. Preferred: a reviewed kernel-side diagnostic hook in the TCPCI/MAX77759 or
   TCPM path that invokes the same `set_partner_usb_comm_capable(true)` route
   used by stock negotiation, with a matching false/reset path.
2. Acceptable fallback: a tiny, source-backed kernel module or patch that uses
   the existing Maxim driver/regmap-owned device context and records before/
   after evidence.
3. Rejected for the first Green handoff: userspace raw writes to register
   `0x93`, broad SPMI pokes, or another sequence that only rewrites
   `/sys/class/typec` and `/sys/class/usb_role` files.

Prepared patch artifact:

- `scripts/kernel-patches/pixel-max77759-force-usb-comm-diagnostic.patch`
- Target source:
  `drivers/usb/typec/tcpm/tcpci_maxim_core.c` from
  `android15-6.6-2025-10_r22`
- Shape: adds a diagnostic module parameter,
  `force_usb_comm_capable`, that keeps the existing Maxim TCPCI callback on
  the driver/regmap path while forcing false requests to write the USB switch
  enabled state.
- Status: source artifact only; not built, not loaded, and not approved for a
  phone run until P-GREEN admission gates pass.
- Verification: `git apply --check` passed against the exact
  `android15-6.6-2025-10_r22` `tcpci_maxim_core.c` fetched from
  android.googlesource.com.

Build-machine source staging:

- Clean P-GREEN command snapshot refreshed to
  `/home/ccheever/projects/expose-p-green-main-20260504T001614Z`
  and linked from `/home/ccheever/projects/expose-p-green-main`.
- Separate common-kernel worktree:
  `/home/ccheever/expose-build/kernel/worktrees/pixel-green-max77759-usbsw-20260504T001614Z`
- Base commit: `6eb5b2a8c46b6393ccde67a51f2e2f56277791c6`
  (`android15-6.6-2025-10_r22`).
- The diagnostic patch applies there and the applied diff is saved as:
  `/home/ccheever/expose-build/kernel/worktrees/pixel-green-max77759-usbsw-20260504T001614Z/expose-p-green-max77759-usbsw-applied.diff`
- Applied diff sha256:
  `28ad864004a2fdcf331c7be4927bea6f20e8c4d57e32a1b2ad0828004305ab50`

## Evidence Shape

The future Green artifact should preserve the 017 evidence shape and add only
the data-switch variable:

- pre/t+3/t+15/t+60 snapshots for Type-C role, orientation, DWC3 children,
  USB device tree, HID/input, and kmsg USB lines;
- an explicit marker for whether the diagnostic hook reached the driver path;
- kmsg capture around `Setting usb_comm capable true`;
- retained metadata/aconfig bundle copied after stock restore;
- stock `init_boot` restore and Android boot-complete proof.

## Build Follow-Up

Follow-up build note:
`docs/d6-fleet/runs/20260504T002540Z-p-green-max77759-common-gki-build.md`

A disjoint thin Kleaf workspace successfully built a Green common/GKI dist from
the patched `common` worktree plus a defconfig fragment that enables
`CONFIG_TYPEC_TCPCI_MAXIM=y`. A second dist build added
`--extra_git_project common`, producing the expected dirty stamped kernel
release `6.6.102-android15-8-g6eb5b2a8c46b-dirty-ab14739656-4k`. The output
kernel contains:

- `tcpci_maxim.force_usb_comm_capable`
- `Expose diagnostic forcing usb_comm capable true`
- `Setting usb_comm capable %s`

The build is still a host-side diagnostic artifact, not a phone-run artifact.
Before phone use, package through the Pixel `init_boot` wrapper route with this
stamped kernel provenance, and only after P-GREEN unlock/restore proof plus
qualification smoke.
