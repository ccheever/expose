# 20260504T002206Z P-MUSTANG Build-Machine Analyzer Snapshot

Lane: `P-MUSTANG`
Attention: unattended
Status: complete
Classification: host-side evidence tooling

## Purpose

Make the P-MUSTANG 017 analyzer available from a clean build-machine checkout
without mutating the old, dirty default checkout at
`/home/ccheever/projects/expose`. This is a host-side setup and verification
step only. No phone command, reboot, fastboot command, flash, metadata write,
or USB topology change was run.

## Snapshot

- Host: `build-machine`
- Snapshot path:
  `/home/ccheever/projects/expose-p-mustang-main-20260504T002206Z`
- Stable symlink:
  `/home/ccheever/projects/expose-p-mustang-main`
- Source: `https://github.com/ccheever/expose.git`
- Branch: `main`
- Snapshot head: `9a9425e`

The shared default build-machine checkout was left untouched. It was still at
`4211198`, behind current `main`, with many local modifications and untracked
files. The clean snapshot avoids using that checkout as evidence tooling.

## Verification

Command shape:

```sh
ssh build-machine '
  cd /home/ccheever/projects/expose-p-mustang-main &&
  ./scripts/analyze-pixel-017-durable-evidence.sh \
    /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z/aconfig
'
```

Analyzer result:

```text
Pixel 017 Durable Evidence Analysis
bundle_dir=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z
evidence_dir=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z/aconfig

Signals:
yes     marker_done - label=pixel-d4-direct-role-vbus-rootdiag-017-attended-wait
yes     c450_or_desired_host - c450=host, desired=host
no      typec_host_source - data=host [device], power=source [sink]
yes     typec_orientation - t3=normal, t60=normal
yes     xhci_child - driver
yes     root_hubs - usb-device files with root-hub entries=3
no      downstream - usb-device or descriptor evidence for 1-1/2-1
no      hid - hidraw/bus-hid nonempty
no      input - class-input contains non-baseline event/input nodes
no      usb_comm_true - kmsg usb_comm capable true

Verdict:
SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW

Next:
Move the next risky variable to P-GREEN after admission: source-backed MAX77759 USB data-switch enablement.
```

## Result

The build-machine snapshot reproduces the local 017 verdict and is ready for
future P-MUSTANG controlled comparison or P-GREEN handoff review. This does not
unblock Porcelain phone work: P-MUSTANG remains blocked until a source-backed
non-role-ladder variable is assigned back to the lane or P-GREEN produces a
MAX77759 result that the board asks Porcelain to replicate.
