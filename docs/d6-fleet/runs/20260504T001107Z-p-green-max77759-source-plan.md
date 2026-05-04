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

## Evidence Shape

The future Green artifact should preserve the 017 evidence shape and add only
the data-switch variable:

- pre/t+3/t+15/t+60 snapshots for Type-C role, orientation, DWC3 children,
  USB device tree, HID/input, and kmsg USB lines;
- an explicit marker for whether the diagnostic hook reached the driver path;
- kmsg capture around `Setting usb_comm capable true`;
- retained metadata/aconfig bundle copied after stock restore;
- stock `init_boot` restore and Android boot-complete proof.

## Current Blocker

No implementation is committed yet. The shared stage0 source file
`src/phase0/nothing-builtin-init/payload/expose-tool.c` is currently dirty from
other lane work, so P-GREEN should not edit it in this turn. The next
unattended implementation step is to choose a disjoint patch surface or wait
for the source worktree to settle, then build the source-backed hook as a
separate Green-owned artifact.
