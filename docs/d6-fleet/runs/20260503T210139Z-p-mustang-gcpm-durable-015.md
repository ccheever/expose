# 20260503T210139Z P-MUSTANG GCPM Durable 015

Lane: `P-MUSTANG`
Attention: attended
Status: negative, recovered
Capsule: `docs/pixel-d4-card0-gcpm-durable-nohandoff-015-capsule.yaml`

## Run

- Label: `pixel-d4-card0-gcpm-durable-nohandoff-015-run-20260503T210139Z`
- Device: Pixel 10 Pro XL Porcelain, serial `58160DLCQ001ZL`
- Host: `build-machine`
- Initial state: stock Android, slot `_b`, `sys.boot_completed=1`
- Probe image sha256: `4694b89802c3a0a634328e7786352178792c8e7b38c6f1b9434a7e9139393058`
- Common/GKI boot image sha256: `38fda9fed29394c47bd24fd14ab809686c9f0f0c31c697f77d53d5a1c0b935d3`
- Stock restore image sha256: `65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7`

## Evidence

- Summary:
  `/home/ccheever/expose-build/images/pixel-d4-card0-gcpm-durable-nohandoff-015-run-20260503T210139Z/pixel-d4-card0-gcpm-durable-nohandoff-015-run-20260503T210139Z.summary.txt`
- Summary sha256:
  `aa06316ef29bf819a1885592a836f9c82ebcb9f9cb0242d5bb61f0b61df02225`
- Poll log sha256:
  `f65e8368c76847dcf96a016e581f5c1f2cf3765b29342ae2a18f3b6ce91e296f`
- Post-restore evidence:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T211218Z`
- Metadata bundle index sha256:
  `1afbd3412c77617e075b0e444e29f84c6c31c8fb4879c99de50dc2dda4538936`

## Result

The run fixed the previous diagnostic gap. The retained marker was
`version=1,label=pixel-d4-gcpm-durable-015,phase=done`, and the collector pulled
the run-specific `expose-pixel-d4-015-*.txt` files after stock Android returned.

The read-only `gcpm` hypothesis did not hold: `/sys/class/power_supply/gcpm`
was absent before and after the powered-hub attach, and `gcpm/online` returned
`open_errno=2`. The powered hub did attach electrically: post-hub state showed
`port0-partner`, orientation `normal`, partner PD support `yes`, USB present and
online, `tcpm` online, `tcpm` type `[PD]`, `tcpm_voltage=5000000`, and
`tcpm_current=3000000`.

That did not become D4 keyboard progress. The Pixel remained a sink/device:
`typec/data_role` stayed `host [device]`, `typec/power_role` stayed
`source [sink]`, both USB role switches were `device`, and `desired_role` was
`device`. `xhci-hcd.6.auto` was absent, `/sys/bus/usb/devices` was empty,
`hidraw` was empty, and input stayed at the built-in baseline `event0/input0`.

Recovery was clean. The runner saw fastboot return at second 588, restored stock
`init_boot_b`, rebooted, and captured post-restore Android with
`sys.boot_completed=1` and fingerprint
`google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys`.

## Classification

This is a useful negative, not D6 progress. Do not rerun the read-only
`gcpm` artifact unchanged. The next Pixel keyboard candidate needs a different
host-role trigger while the powered hub is attached, or a hardware switching
route; it should not assume the `gcpm` power supply will appear from the current
module list.
