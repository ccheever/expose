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

Initial commands:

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

That build proved the patch and config compile, but the thin workspace did not
carry repo metadata, so Kleaf could not stamp SCM status. The final reviewed
build command adds the Kleaf-supported symlinked-project stamp hint:

```sh
BUILD_NUMBER=14739656 \
  tools/bazel run --config=stamp \
  --extra_git_project common \
  --defconfig_fragment=//expose/llp0134/p_green_max77759:p_green_max77759_defconfig \
  //common:kernel_aarch64_dist -- \
  --destdir=/home/ccheever/expose-build/kernel/workspaces/pixel-green-max77759-usbsw-config-20260504T0026Z/out/dist-p-green-max77759-usbsw-stamped-extra-git-ab14739656
```

## Result

The config build, initial dist build, and stamp-corrected dist build completed
successfully.

- Dist:
  `/home/ccheever/expose-build/kernel/workspaces/pixel-green-max77759-usbsw-config-20260504T0026Z/out/dist-p-green-max77759-usbsw-stamped-extra-git-ab14739656`
- Dist file count: `134`
- Build log:
  `/home/ccheever/expose-build/kernel/workspaces/pixel-green-max77759-usbsw-config-20260504T0026Z/p-green-max77759-dist-extra-git-build.log`
- Summary:
  `/home/ccheever/expose-build/kernel/workspaces/pixel-green-max77759-usbsw-config-20260504T0026Z/p-green-max77759-dist-extra-git-summary.txt`
- Artifact hashes:
  `/home/ccheever/expose-build/kernel/workspaces/pixel-green-max77759-usbsw-config-20260504T0026Z/p-green-max77759-dist-extra-git-artifacts.sha256`
- Stable status:
  `/home/ccheever/expose-build/kernel/workspaces/pixel-green-max77759-usbsw-config-20260504T0026Z/p-green-max77759-extra-git-stable-status.txt`
- Kernel release:
  `6.6.102-android15-8-g6eb5b2a8c46b-dirty-ab14739656-4k`

Key output hashes:

```text
Image_sha256=57534603762b7c54ae5628e5e4e6bf4eb48b6f144228898da3ce64689fe49227
Image.lz4_sha256=387519b273290945500068655a24ec4bacac4f5921d27d1f09abe07c15d6cd96
boot.img_sha256=364a44ab4693aba7a34ae9c407b04063241dda4ba745515a6ce489628d9bd998
vmlinux_sha256=fed0a92d06f26a6782317cc892162f679d9b785517537d345811332f0c0365a1
gki-info.txt_sha256=3880a9429ce8a98aa80f7963bd9716753c770709e647c68e9fdeeabd6cc75120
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

Stable status check:

```text
STABLE_SCMVERSIONS {"common": "-g6eb5b2a8c46b-dirty-ab14739656"}
STABLE_SOURCE_DATE_EPOCHS {"common": "1768788369"}
```

## Caveat

The stamp-corrected build now has an expected dirty SCM string for the patched
common worktree. It is still not a final phone-run boot image: P-GREEN lacks
unlock/restore proof, and the D6 route still needs packaging through the Pixel
`init_boot` wrapper plus a run capsule with restore proof.

## Next

Before this can become a Green run artifact:

- preserve the source patch and config fragment in a repo script or capsule;
- use `--extra_git_project common` or an equivalent reviewed workspace-status
  path whenever building from the thin symlinked workspace;
- package the approved kernel with the existing Pixel `init_boot` wrapper route;
- wait for P-GREEN unlock/restore proof and qualification smoke.

Packaging follow-up:

- `docs/d6-fleet/runs/20260504T003755Z-p-green-max77759-boot-image-packaging.md`
  records the host-only boot-image artifact that combines this MAX77759 config
  with the generated built-in initramfs and
  `tcpci_maxim.force_usb_comm_capable=1`.
