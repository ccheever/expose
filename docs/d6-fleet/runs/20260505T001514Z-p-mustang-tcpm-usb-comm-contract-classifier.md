# P-MUSTANG TCPM USB-Comm Contract Classifier

Time: 2026-05-05T00:15:14Z
Lane: P-MUSTANG
Attention: host-only source review
Classification: no phone command, no board or lock mutation

## Summary

While Porcelain is blocked by the P-GREEN shared-resource claim and the
operator is asleep, I reviewed the Pixel TCPM/TCPCI source path that controls
the MAX77759 USB data switch. The source-backed split is:

- `tcpm_set_partner_usb_comm_capable()` logs `Setting usb_comm capable ...`.
- In source role, TCPM sets it true only when the sink request carries
  `RDO_USB_COMM`.
- In sink role, TCPM sets it true only when the source fixed PDO carries
  `PDO_FIXED_USB_COMM`.
- The MAX77759 TCPCI driver maps that capability to
  `TCPC_VENDOR_USBSW_CTRL`, enabling USB data with value `0x9` and disabling
  it with value `0`.

That means an 018 result with xHCI/root hubs, no downstream keyboard, TCPM mux
host, PD traffic, and `usb_comm capable false` should not collapse to a broad
DWC3/xHCI follow-up. It points at a narrower PD USB-communication contract or
data-switch follow-up. If mux-host is visible but PD traffic is missing, the
next useful action is to fix/capture TCPM PD traffic before preparing another
data-path payload.

## Change

- `scripts/classify-p-mustang-018-review-next-action.sh` now reads and emits:
  `tcpm_debug_mux_host`, `tcpm_debug_pd_traffic`,
  `tcpm_debug_usb_comm_false`, `tcpm_debug_usb_comm_true`,
  `tcpc_regmap_present`, and `tcpc_regmap_range_0_95`.
- It maps xHCI/no-downstream plus mux-host/PD/usb-comm-false evidence to
  `READY_USB_COMM_CONTRACT_FOLLOWUP` with candidate
  `pixel_usb_comm_pd_contract_or_data_switch_followup`.
- It maps xHCI/no-downstream plus mux-host but missing PD traffic to
  `READY_TCPM_PD_TRAFFIC_CAPTURE_FIX`.
- The P-MUSTANG review packet and lane status now preserve these TCPM/regmap
  fields for handoff.

## Verification

```text
bash -n scripts/classify-p-mustang-018-review-next-action.sh scripts/test-p-mustang-018-next-action.sh scripts/review-p-mustang-018-and-plan-next.sh scripts/check-p-mustang-lane-status.sh
scripts/test-p-mustang-018-next-action.sh
scripts/test-p-mustang-018-review-packet.sh
for t in $(rg --files scripts | rg '^scripts/test-p-mustang-.*\.sh$' | sort); do "$t" || exit $?; done
git diff --check -- scripts/classify-p-mustang-018-review-next-action.sh scripts/test-p-mustang-018-next-action.sh scripts/review-p-mustang-018-and-plan-next.sh scripts/check-p-mustang-lane-status.sh
```

The full P-MUSTANG no-device suite passed. Porcelain remains blocked on the
attended 018 module/bind audit before rootfs persistence; no device action was
authorized or run.
