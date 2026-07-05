# 20260511T023014Z N-SILVER Cynthion Protocol-1 Restore

Lane: `N-SILVER`
Host: `build-machine`
Phone serial: `00339362A000940`
N-SILVER Cynthion hardware serial: `ZQOKKKKMGJJVCIBAEA3FSOQN74`
N-SILVER Cynthion flash UID: `2a3a4adf30c460de`

## Context

The earlier ADB recovery run left a real Cynthion tooling blocker:
N-SILVER was visible through the inline path, but the selected analyzer listed
protocol `0`, and the current selected headless helper refused capture and AUX
dry-runs as older gateware.

While inspecting Cynthion state, `cynthion info --force-offline` put both
Cynthions into Apollo/debugger mode. That temporarily removed the analyzer
pass-through and N-SILVER disappeared from ADB. This was a tooling-side
disturbance, not a phone command.

## Restore

Restored the N-SILVER Cynthion analyzer by selecting the hardware serial:

```text
ssh build-machine '/home/ccheever/expose-build/tools/cynthion-venv/bin/python \
  /home/ccheever/projects/expose/scripts/cynthion-run-selected.py \
  run analyzer --hardware-serial ZQOKKKKMGJJVCIBAEA3FSOQN74 --execute'
```

Result:

```text
using existing Apollo Debugger bus=5 address=93 serial=ZQOKKKKMGJJVCIBAEA3FSOQN74
ran analyzer on selected Cynthion
```

N-SILVER returned immediately as ADB `device`:

```text
00339362A000940        device usb:7-1 product:FroggerPro model:A069P device:FroggerPro transport_id:40
63180DLCQ000AN         device usb:4-2 product:mustang model:Pixel_10_Pro_XL device:mustang transport_id:38
```

Restored the P-GREEN Cynthion analyzer as well so the shared bench was not left
in Apollo mode:

```text
using existing Apollo Debugger bus=3 address=23 serial=X2ENFJ2MGJJVCIBAEA3FUGQN74
ran analyzer on selected Cynthion
```

Post-restore analyzer inventory:

```text
mode=analyzer bus=3 address=24 serial=293784df30c460de product=- hardware=r1.4 interface=0 alt=0 protocol=1 endpoint=0x81
mode=analyzer bus=5 address=94 serial=2a3a4adf30c460de product=- hardware=r1.4 interface=0 alt=0 protocol=1 endpoint=0x81
```

## Guarded Dry-Run Status

A fresh status checker at `2026-05-11T02:30:14Z` reported:

```text
silver_adb_state=device
silver_fastboot_present=no
lowlevel_usb_relevant_present=yes
cynthion_present=yes
cynthion_line=mode=analyzer bus=5 address=94 serial=2a3a4adf30c460de product=- hardware=r1.4 interface=0 alt=0 protocol=1 endpoint=0x81
cynthion_capture_dry_run_exit_code=0
cynthion_aux_dry_run_exit_code=0
cynthion_dry_run_guarded=yes
lane_status=TRANSPORT_ADB_VISIBLE_PASSIVE_INVENTORY_REQUIRED
next_action=run_serial_pinned_passive_inventory_only
d6_audit_result=FAIL_D6_INCOMPLETE
```

The protocol-0 helper mismatch is therefore closed for the current analyzer
bitstream. N-SILVER still lacks a known-host plus known-keyboard baseline on
this specific Cynthion.

## Passive Captures

First capture, with no intentional phone-side traffic, used `--power preserve`
and wrote:

```text
/home/ccheever/expose-build/cynthion/20260511T023014Z-n-silver-protocol1-restore-passive-capture/n-silver-adb-inline-passive-highspeed.pcap
```

It produced only the pcap header and one analyzer start event:

```text
capture stopped packets=0
first_events:
  0ns Capture started at Full Speed (12 Mbps)
```

A second capture used the same power-preserving analyzer path and a single
serial-pinned read-only host query, `adb -s 00339362A000940 get-state`, to
create a known bus transaction without display, reboot, fastboot, or rootfs
work. The query returned `device`, and the capture wrote:

```text
/home/ccheever/expose-build/cynthion/20260511T023014Z-n-silver-protocol1-restore-passive-capture/n-silver-adb-getstate-triggered.pcap
```

Capture summary:

```text
capture stopped packets=5253044
first_events:
  0ns Capture started at High Speed (480 Mbps)
records=5253044 duration_s=4.458296834
pid_counts:
  NAK 2608338
  IN 2608338
  0xa5 36367
token_counts:
  IN addr=1 endpoint=1 count=2608338
crc_status:
  token_crc5 valid=2608338 invalid=0
nonzero_data_payloads=0
```

Interpretation: the selected N-SILVER analyzer can now start, stay
power-preserving, and observe live USB bus traffic in the current inline ADB
topology. This capture does not prove HID keyboard traffic or any D6 gate.

## Evidence

- Status checker: `/home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-status/n-silver-cynthion-status-20260511T023014Z.txt`
- Capture root: `/home/ccheever/expose-build/cynthion/20260511T023014Z-n-silver-protocol1-restore-passive-capture/`
- Triggered pcap summary: `/home/ccheever/expose-build/cynthion/20260511T023014Z-n-silver-protocol1-restore-passive-capture/pcap-summary-adb-getstate.txt`

## Next Action

No more physical action is needed for the current ADB/device-mode topology.
To use this Cynthion for the D6 keyboard path, the next attended step would be
a separate phone-host/keyboard topology plan, not another ADB pass-through
check.
