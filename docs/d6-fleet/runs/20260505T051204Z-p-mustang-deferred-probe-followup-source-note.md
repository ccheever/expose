# P-MUSTANG Deferred-Probe Follow-Up Source Note

Date: 2026-05-05T05:12:04Z

Lane: P-MUSTANG / Pixel 10 Pro XL Porcelain `mustang` / serial `58160DLCQ001ZL`

Attention class: source-only, no-device

## Context

The user is unavailable for screen/cable/button work. No P-MUSTANG phone
commands, ADB/fastboot probes, cable-dependent checks, or `say` alerts were
run.

Porcelain remains blocked because the current P-MUSTANG 018 module/bind audit
is semi-attended. It needs fresh board rows and matching filesystem locks for
`operator`, `powered-hub-keyboard`, `build-machine-adb-server`,
`build-machine-fastboot`, `build-machine-usb-p-mustang`, and
`pixel-destructive-write`, plus an operator-attended hub move and possible
manual recovery. P-GREEN also still owns shared Pixel/operator resources for
unresolved recovery, so P-MUSTANG must not take the phone path.

## Useful Work

Green's reviewed 018 detail now reaches the P-MUSTANG wake-up/status packet.
That lets the Porcelain lane name a sharper source-review follow-up without
running Porcelain. The detail points to `pixel_deferred_probe_bind_followup`,
not to another role ladder:

- `goog_usb_role_sw` deferred because `eusb-role-sw` was not ready.
- `max77759tcpc-spmi` deferred because the downstream PHY mux was not found.
- `dwc3-google c450000.usb3` deferred because `dwc3_drd_sw` was not ready.
- Waiting-supplier detail was `none`, so this is not currently an active
  `waiting_for_supplier=1` leaf.
- The TCPC role-switch device link existed as
  `role-tcpc-device-t8:../../../0-04`.
- DP altmode was ambiguous: `mode1-active-t8:yes; dp-enabled-t8:N`.

This note updates `docs/pixel-usb-host-static-findings.md` to preserve that
interpretation for P-MUSTANG. It deliberately does not promote a new phone run
ahead of Porcelain 018. P-MUSTANG still needs its own 018 retained evidence
before any successor capsule is proposed.

## Successor Shape If Porcelain Reproduces It

If Porcelain 018 matches Green's deferred-probe pattern, prepare a single-delta
deferred-probe/bind-order capsule. It should focus on the narrow chain around
`eusb-role-sw`, MAX77759 downstream PHY mux readiness, `dwc3_drd_sw`,
`goog_usb_role_sw`, and `dwc3-google`, while preserving DP-altmode leaves before
and after any clear.

Do not combine that first follow-up with broad PMIC/VBUS-source module
broadening, raw MAX77759 data-switch forcing, or another userspace role ladder.

Proof signal: deferred probes resolve and the next role transition produces
downstream `1-1`/`2-1`, HID/input, keyboard events, or positive
`usb_comm_true`.

Disproof signal: the deferred-probe/device-link/DP-altmode chain is already
complete or resolves cleanly on Porcelain, but the same root-hub/no-downstream
split remains. In that case, close this branch and return to the separate
PMIC/VBUS-source or TCPM policy candidates.
