# 20260504T002540Z P-GREEN MAX77759 Common/GKI Build

Lane: `P-GREEN`
Attention: unattended
Status: complete
Classification: build-only diagnostic artifact

## Purpose

Turn the reviewed Green MAX77759 source patch into a reproducible host-side
common/GKI build artifact without mutating the shared Pixel kernel checkout or
touching the phone.

This is not a runnable P-GREEN capsule. It is blocked from phone use until
Green unlock/restore proof, qualification smoke, and artifact packaging review
are complete.

## Inputs

- Base manifest workspace:
  `/home/ccheever/expose-build/kernel/pixel-10-pro-xl/common-android15-6.6-2025-10-r22`
- Patched `common` worktree:
  `/home/ccheever/expose-build/kernel/worktrees/pixel-green-max77759-usbsw-20260504T001614Z`
- Patched common commit:
  `6eb5b2a8c46b6393ccde67a51f2e2f56277791c6`
- Patch diff sha256:
  `28ad864004a2fdcf331c7be4927bea6f20e8c4d57e32a1b2ad0828004305ab50`
- Defconfig fragment:
  `//expose/llp0134/p_green_max77759:p_green_max77759_defconfig`
- Defconfig fragment contents:
  `CONFIG_TYPEC_TCPCI_MAXIM=y`
- Defconfig sha256:
  `f8d4fcda3c4fc43bf42803271f767fa6decdf0b1d1404548de6e26c30036084d`

## Build

A thin disjoint Kleaf workspace was created at:

`/home/ccheever/expose-build/kernel/workspaces/pixel-green-max77759-usbsw-config-20260504T0026Z`

It symlinks the large shared `prebuilts`, `external`, `kernel`, and
`common-modules` trees, copies only the small Kleaf `build` and `tools` trees,
and points `common` at the patched Green worktree.

Commands:

```sh
BUILD_NUMBER=14739656 \
  tools/bazel build --config=stamp \
  --defconfig_fragment=//expose/llp0134/p_green_max77759:p_green_max77759_defconfig \
  //common:kernel_aarch64_config

BUILD_NUMBER=14739656 \
  tools/bazel run --config=stamp \
  --defconfig_fragment=//expose/llp0134/p_green_max77759:p_green_max77759_defconfig \
  //common:kernel_aarch64_dist -- \
  --destdir=/home/ccheever/expose-build/kernel/workspaces/pixel-green-max77759-usbsw-config-20260504T0026Z/out/dist-p-green-max77759-usbsw-stamped-ab14739656
```

## Result

The config and full dist build completed successfully.

- Dist:
  `/home/ccheever/expose-build/kernel/workspaces/pixel-green-max77759-usbsw-config-20260504T0026Z/out/dist-p-green-max77759-usbsw-stamped-ab14739656`
- Dist file count: `134`
- Build log:
  `/home/ccheever/expose-build/kernel/workspaces/pixel-green-max77759-usbsw-config-20260504T0026Z/p-green-max77759-dist-build.log`
- Summary:
  `/home/ccheever/expose-build/kernel/workspaces/pixel-green-max77759-usbsw-config-20260504T0026Z/p-green-max77759-dist-summary.txt`
- Artifact hashes:
  `/home/ccheever/expose-build/kernel/workspaces/pixel-green-max77759-usbsw-config-20260504T0026Z/p-green-max77759-dist-artifacts.sha256`

Key output hashes:

```text
Image_sha256=3bca71f094454631b6b44cb24d65a0ea850351cbb17c65e350969f3ebe8a4ce6
Image.lz4_sha256=c75d1cd2ab91ffcba278f1e7d0389b4c38072d5b0fa4d179b7895782e90e5f61
boot.img_sha256=c19b43649e55eecc7be121342babea84da858204a61bf7b52960c367798e7dd0
vmlinux_sha256=6327e20af2434733a08cd819abf129b437668bf9a8814139bd0d9f42f98a8bee
gki-info.txt_sha256=4072eec2a8d2e9598dd1c4b2d1968ee48377e3780744b8326591404df6d45886
```

Generated config check:

```text
CONFIG_TYPEC_TCPM=y
CONFIG_TYPEC_TCPCI=y
CONFIG_TYPEC_TCPCI_MAXIM=y
```

Kernel image string check found:

```text
tcpci_maxim.force_usb_comm_capable
Expose diagnostic forcing usb_comm capable true
Setting usb_comm capable %s
```

## Caveat

The thin workspace does not carry the original `.repo` metadata, so Kleaf
reported that it could not determine SCM status. The built `gki-info.txt`
kernel release is `6.6.102-android15-8-4k`, not the stock-like stamped
`6.6.102-android15-8-g6eb5b2a8c46b-ab14739656-4k` string from the canonical
unmodified build. Treat this artifact as proof that the Green diagnostic patch
and config build cleanly, not as a final phone-run boot image.

## Next

Before this can become a Green run artifact:

- preserve the source patch and config fragment in a repo script or capsule;
- decide whether the final build must use the canonical workspace with intact
  SCM metadata or an equivalent workspace-status override;
- package the approved kernel with the existing Pixel `init_boot` wrapper route;
- wait for P-GREEN unlock/restore proof and qualification smoke.
