# P-GREEN Corrected 018 Stock Hub Delta

Time: 2026-05-04T21:04:03Z
Lane: P-GREEN
Attention: host-only analysis
Classification: post-review evidence comparison, no phone command

## Summary

The corrected 018 direct-cable review proves that `google-cpm.ko` fixes the
original GCPM omission, but it does not answer the powered-hub keyboard path.
The reason is visible in the retained Type-C roles: the direct-cable run was
the normal phone-as-device case, while stock Android powered-hub captures for
the same Pixel class show the phone as USB host/source with keyboard input.

This comparison is host-only. It reads retained evidence and does not run
`adb`, `fastboot`, or any phone command.

## Corrected 018 Direct Cable

Evidence:
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T195615Z/metadata-aconfig`

Key fields:

```text
gcpm_present=yes
tcpm_present=yes
power-supply-t8=dc gcpm gcpm_pps main-charger max77779fg tcpm-source-psy-spmi-max77759tcpc usb vimon
tcpm-online-t8=1
tcpm-type-t8=[C] PD PD_PPS
typec-data-t8=host [device]
typec-power-t8=source [sink]
typec-orientation-t8=normal
role-c450-t8=device
role-eusb-t8=device
desired-role-t8=device
usb-devices-t8=<empty>
hidraw-t8=<empty>
input-t8=event0 input0
usb_comm_true=no
```

The selected roles are the bracketed values, so this run selected
`device`/`sink`.

## Stock Powered Hub

Evidence:
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/stock-hub-state/20260501T100704Z`

The stock capture is Porcelain serial `58160DLCQ001ZL`, not P-GREEN, but it is
the same Pixel 10 Pro XL platform and shows the platform's expected powered-hub
state:

```text
operator_note=white keyboard types on powered hub; user pressed n/u/l/caps_lock
typec-data-role=[host] device
typec-power-role=[source] sink
dumpsys-usb: host_connected=true source_power=true sink_power=false
dumpsys-input: external USB keyboards under xhci-hcd.6.auto/usb1/1-1
```

## Interpretation

The corrected direct-cable result is a valid bind/power-chain discriminator,
not a host/hub discriminator. After the pending `20260504T195752Z` recovery is
closed and stock Android is verified, the next useful P-GREEN phone step is
still a true powered-hub corrected 018 observation, unless another lane first
produces a stronger source-backed candidate.

Do not run that next step while the current recovery is open. P-GREEN still
needs stock `init_boot_b` restore evidence for the `20260504T195752Z` attempt.
