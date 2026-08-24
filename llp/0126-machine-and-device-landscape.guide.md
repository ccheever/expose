# LLP 0126: Machine And Device Landscape

**Type:** Guide
**Status:** Active
**Systems:** Operations, Hardware, Device Support
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-29
**Revised:** 2026-08-23 (N-BLACK-CASE rung 7b complete; exact stock restored)
**Related:** LLP 0107, LLP 0113, LLP 0114, LLP 0116, LLP 0120, LLP 0125, docs/build-infrastructure.md, docs/nothing-phone-4a-pro-pink-windows-bench.md

## Summary

This guide orients a fresh agent to the physical and remote machines available to the Expose project, the phones that may be attached to those machines, and the first commands to run before touching a phone.

It exists because phone work is host-bound. A Nothing phone attached to the Windows bench is not reachable from the Linux build machine; a Pixel attached to the Linux build machine must not be driven by unqualified `adb`; and a cloud builder is good for compilation but not for USB recovery. Before running any `adb`, `fastboot`, flashing, or Windows service-tool command, read this guide and identify both:

1. the host that physically owns the USB session; and
2. the device serial the command is meant to address.

This is sensitive infrastructure inventory. The repository is private. Do not publish this file as-is.

## First Rule: Find The Host Before The Phone

Never assume the current shell is the right place to operate a phone. Start with a host inventory check:

```sh
# Current Mac, if platform tools are installed.
adb devices -l
fastboot devices

# Linux build machine.
ssh build-machine 'adb devices -l; fastboot devices'

# Windows bench.
ssh cchee@100.85.26.90 \
  'powershell -NoProfile -Command "& C:\Users\cchee\Android\platform-tools\adb.exe devices -l; & C:\Users\cchee\Android\platform-tools\fastboot.exe devices"'
```

If more than one Android or fastboot target is visible on a host, all commands must pin serials:

```sh
export ANDROID_SERIAL=<target-serial>
export FASTBOOT_SERIAL=<target-serial>
adb -s "$ANDROID_SERIAL" devices -l
fastboot -s "$FASTBOOT_SERIAL" getvar product
```

The Linux build machine / Minisforum currently has three Nothing units visible
over ADB: Pink, Silver, and Clear. Unqualified `adb` or `fastboot` is unsafe
there. Device visibility varies by lane state, and all phone commands on this
host must be serial-pinned.

## Machine Summary

| Machine | Main access | Useful for | Current phone role |
|---|---|---|---|
| This MacBook Pro | local shell | repo editing, macOS USB monitoring, Clear/macOS temporary control when the Clear unit is attached | no local `adb` device seen on 2026-04-29 |
| Other Mac laptops | Tailscale names below; currently unverified | spare operator shells; exact role needs confirmation when online | none verified |
| Palo Alto Mac mini | `ssh ccheever@100.106.94.95` | remote Mac utility host; no Android tools installed yet | none verified |
| Linux build machine / Minisforum | `ssh build-machine`, `ssh build-machine-ts`, or `ssh ccheever@100.126.225.7` | Linux `adb`/`fastboot`, kernel/source builds, evidence capture, Tailscale inventory, Cynthion USB analysis | Pink (`5-1`), Silver (`3-2`), and Clear (`3-1`) Nothing units; one Cynthion currently enumerated |
| Windows bench | `ssh cchee@100.85.26.90` | Nothing service tooling, Qualcomm/EDL recovery, pink Windows bench drills | pink Nothing |
| Hetzner builders | public SSH with pinned installed host keys | heavy cloud compilation and warm caches | no USB devices |

## Local MacBook Pro

Current local host as captured on 2026-04-29:

- Hostname: `Charlies-MacBook-Pro.local`
- Computer name: `Charlie's MacBook Pro`
- LocalHostName: `Charlies-MacBook-Pro`
- OS: macOS 26.4.1 build `25E253`
- Hardware: MacBook Pro `Mac17,6`
- Chip: Apple M5 Max
- CPU: 18 cores
- Memory: 128 GB
- Repo path: `/Users/ccheever/projects/expose`
- Artifact root: `/Users/ccheever/expose-build`
- Tailscale: not installed locally as of this capture; other tailnet nodes see a `charlies-macbook-pro.tailb248b0.ts.net` entry at `100.88.75.121`

Use this Mac for repo editing, macOS-only USB monitoring scripts, local review of evidence copied back from other hosts, and Clear/macOS same-boot control runs when the Clear phone is physically attached. As of this guide's creation, `adb devices -l` on this Mac showed no attached Android devices.

2026-05-02 update: this Mac now has PowerShell installed from Homebrew's stable
`powershell` formula (`pwsh` 7.6.1 at `/opt/homebrew/bin/pwsh`). Use it for
local parser checks of Windows bench `.ps1` scripts before pushing changes; it
does not replace running those scripts on the Windows bench for device-specific
validation.

Relevant scripts:

- `scripts/monitor-macos-usb-enumeration.sh`
- `scripts/monitor-macos-usb-serial-console.sh`
- `scripts/monitor-macos-usb-hid-control.sh`
- `scripts/run-nothing-phone-clear-pre-keyboard-status-probe.sh`

## Other Mac Laptops

The Linux build machine's Tailscale view currently lists several Mac laptop entries:

| Tailnet name | Tailscale IP | OS | Status at capture |
|---|---:|---|---|
| `charlies-macbook-air.tailb248b0.ts.net` | `100.70.173.122` | macOS | offline, last seen 5m |
| `charlies-macbook-pro-2.tailb248b0.ts.net` | `100.72.251.34` | macOS | offline, last seen 5m |
| `charlies-macbook.tailb248b0.ts.net` | `100.73.223.94` | macOS | offline, last seen 4h |

The phrase "the other Mac laptop" is therefore ambiguous in this repo until a human names which tailnet entry is meant. Do not assume any phone is attached to one of these machines without checking its own `adb devices -l` / `fastboot devices` output after SSH or local login.

## Palo Alto Mac Mini

The Palo Alto Mac mini is now reachable by SSH as of 2026-04-29.

- Tailnet name: `charlies-mac-mini-bones-m416.tailb248b0.ts.net`
- Tailscale IP: `100.106.94.95`
- Hostname: `Charlies-Mac-mini-bones-M416.local`
- Computer name: `Charlie's Mac mini-bones M4/16`
- LocalHostName: `Charlies-Mac-mini-bones-M416`
- OS: macOS 26.4.1 build `25E253`
- Hardware: Mac mini `Mac16,10`
- Chip: Apple M4
- CPU: 10 cores
- Memory: 16 GB
- Android tools: `$HOME/Library/Android/sdk/platform-tools/adb` and `fastboot`
  (installed but not on the non-interactive SSH `PATH` as of 2026-08-21)

Access:

```sh
ssh ccheever@100.106.94.95
```

Use this as a remote Mac utility host when a task needs macOS but not the local
MacBook Pro. It currently hosts both new black Nothing intake units. On
2026-08-21 macOS first matched both retail serials over USB in MTP-only mode.
After Developer Options and USB debugging were enabled and authorized, both
became serial-pinned ADB devices and completed stock and locked-fastboot intake.
Invoke platform tools by full path or prepend
`$HOME/Library/Android/sdk/platform-tools` to `PATH` in SSH sessions.

A second older Mac mini entry, `charlies-mac-mini--durand.tailb248b0.ts.net` / `100.85.133.74`, was offline and last seen 55 days before the capture.

## Linux Build Machine

This is the local Minisforum-style Linux workstation documented in `docs/build-infrastructure.md`.

- SSH aliases from this Mac: `build-machine`, `build-machine-ts`
- LAN/mDNS hostname: `ccheever-minisforum-ai-series.local`
- Tailscale hostname: `ccheever-minisforum-ai-series.tailb248b0.ts.net`
- Tailscale IPs: `100.126.225.7`, `fd7a:115c:a1e0::2337:e107`
- User: `ccheever`
- Repo path: `/home/ccheever/projects/expose`
- Artifact root: `/home/ccheever/expose-build`
- OS/kernel at capture: Linux `6.17.0-20-generic`
- CPU: AMD Ryzen AI 9 HX 370 w/ Radeon 890M, 12 cores / 24 threads
- Memory: 59 GiB
- Disk: 1 TB Kingston NVMe, root on `/dev/nvme0n1p2`
- Android tools: `/usr/bin/adb`, `/usr/bin/fastboot`

Access:

```sh
ssh build-machine
ssh build-machine-ts
```

Current ADB inventory captured on 2026-08-21: Pink
(`003163628001520`, USB `5-1`), Silver (`00339362A000940`, USB `3-2`), and
Clear (`00339362A001843`, USB `3-1`). The two new black intake units were not
USB-visible on this host or the local Mac at that capture. Pixel devices were
also absent from ADB/fastboot in this snapshot; their last-known operational
routing remains recorded below and must be rechecked before use.

2026-05-10 Cynthion update: the operator reports two Cynthions are physically
attached on the Linux build machine: one inline/on `P-GREEN`, and one
inline/on `N-SILVER`. A read-only USB inventory from this Mac found two
high-speed Cynthions already enumerated as analyzer devices:

```text
/sys/bus/usb/devices/3-1  serial=293784df30c460de  id=1d50:615b  product="USB Analyzer"
/sys/bus/usb/devices/7-1  serial=2a3a4adf30c460de  id=1d50:615b  product="USB Analyzer"
```

The serial-to-lane mapping is now confirmed:

```text
P-GREEN  = hardware_serial=X2ENFJ2MGJJVCIBAEA3FUGQN74 flash_uid=293784df30c460de
N-SILVER = hardware_serial=ZQOKKKKMGJJVCIBAEA3FSOQN74 flash_uid=2a3a4adf30c460de
```

At the initial inventory, the build machine did not have `cynthion` or
`packetry` on `PATH`. A user-local Cynthion/Facedancer
venv was then installed at `~/expose-build/tools/cynthion-venv`, but
`cynthion setup --check` initially reported that `54-cynthion.rules` was
missing and passwordless sudo was unavailable; the operator then installed the
rules interactively, and `cynthion setup --check` passed. `cynthion info
--force-offline` reports Cynthion r1.4 devices with firmware `v1.0.3`, USB API
`1.1`, hardware serials `X2ENFJ2MGJJVCIBAEA3FUGQN74` / `ZQOKKKKMGJJVCIBAEA3FSOQN74`,
and flash UIDs `293784df30c460de` / `2a3a4adf30c460de`. Packetry v0.5.0 was
staged at `~/expose-build/tools/packetry/packetry-x86_64.AppImage` and
`--version` runs successfully. The first use should be laptop/known-keyboard
validation before any phone run.

2026-05-10T11:36Z follow-up: a later live check found both Cynthions in Apollo
Debugger mode. Because `cynthion run` still has no serial selector, a
lower-level PyUSB/Apollo path was used to select by Apollo hardware serial and
return P-GREEN and N-SILVER to the passive USB Analyzer bitstream while both
were attached. `cynthion info` without `--force-offline` now reports both
analyzer stubs again. Do not use unqualified `cynthion run` with both Cynthions
attached unless the non-target unit is isolated or the verified
`scripts/cynthion-run-selected.py` helper is used. P-GREEN itself was absent
from build-machine ADB/fastboot at that check, so no Green phone run or
Cynthion capture was attempted.

2026-05-11T02:16Z N-SILVER wiring update: the ADB/device-mode inline topology
that recovered Silver transport was `CONTROL -> build-machine`,
`TARGET C -> build-machine`, and `TARGET A -> N-SILVER`. In that topology the
build machine is both Cynthion control host and the USB host that sees the
phone as an Android device. The passive inventory showed Silver as
`00339362A000940` on `usb:7-1`, FroggerPro/A069P, slot `_a`, orange verified
boot, and boot-completed stock Android. This topology is for ADB/device-mode
recovery; it is not the phone-host keyboard topology. The selected N-SILVER
Cynthion remained present as `2a3a4adf30c460de`, but listed analyzer
`protocol=0`, and the current selected headless helper refused capture/AUX
dry-runs as older gateware. Do not rely on N-SILVER Cynthion capture until that
helper/gateware mismatch is resolved or explicitly gated.

2026-05-11T02:30Z follow-up: the N-SILVER Cynthion was restored to analyzer
protocol `1` by selecting hardware serial `ZQOKKKKMGJJVCIBAEA3FSOQN74` with
`scripts/cynthion-run-selected.py run analyzer --hardware-serial ... --execute`.
The P-GREEN Cynthion was restored to analyzer mode too. N-SILVER returned to
ADB, selected capture/AUX dry-runs are guarded again, and a power-preserving
capture during serial-pinned `adb -s 00339362A000940 get-state` observed live
bus tokens. This validates analyzer observation in the current ADB/device-mode
topology only; it is not a phone-host keyboard or HID baseline.

Historical 2026-04-29 capture, before the new units arrived:

```text
00339362A000940        device usb:7-1 product:FroggerPro model:A069P device:FroggerPro
58160DLCQ001ZL         device usb:5-1 product:mustang model:Pixel_10_Pro_XL device:mustang
```

Use this host for Linux-side `adb`/`fastboot`, Pixel 10 Pro XL bounded work, silver Nothing Linux-side probes, stock-artifact inventory, source builds that need direct phone feedback, and Tailscale peer discovery. Do not use it for pink-unit EDL/service-tool work; that belongs on the Windows bench.

Serial discipline on this host:

```sh
# Silver Nothing.
export ANDROID_SERIAL=00339362A000940
export FASTBOOT_SERIAL=00339362A000940

# Pixel 10 Pro XL Porcelain.
export ANDROID_SERIAL=58160DLCQ001ZL
export FASTBOOT_SERIAL=58160DLCQ001ZL
export EXPECTED_FASTBOOT_PRODUCT=mustang

# Pixel 10 Pro XL Green.
export ANDROID_SERIAL=63180DLCQ000AN
export FASTBOOT_SERIAL=63180DLCQ000AN
export EXPECTED_FASTBOOT_PRODUCT=mustang

# Pixel 10a Lavender (do NOT assume `EXPECTED_FASTBOOT_PRODUCT=mustang` - Pixel 10a is a different generation).
export ANDROID_SERIAL=5B281JEA315841
export FASTBOOT_SERIAL=5B281JEA315841
```

Known local issue: silver no-handoff ACM can enumerate on `/dev/ttyACM0`, but user permissions have blocked opening it in at least one D1b run. See `docs/nothing-phone-4a-pro-display-path-decision.md`.

2026-05-03 attachment update, revised 2026-05-04: Pixel 10 Pro XL Green
(`63180DLCQ000AN`) and Pixel 10a Lavender (`5B281JEA315841`) are present on
this host alongside the existing silver Nothing and Porcelain units. Lavender
has completed stock capture, bootloader capture, unlock, official
`CP1A.260405.005` restore proof, post-restore Android/bootloader recapture,
and guarded qualification smoke. It remains a hardware-diversity D6 lane, not
a destructive storage lane. Per-unit identifiers and serial-pinning command
templates are in `## Pixel Devices` below.

Current Pixel lane note, 2026-04-29 (Porcelain-specific): Pixel 10 Pro XL
Porcelain has been restored to stock after the latest no-handoff runs and must
still be addressed with serial `58160DLCQ001ZL`. Pixel builds now belong on the
Hetzner builders, especially Builder 1/2; this host should only receive copied
artifacts for physical `adb`/`fastboot` orchestration and evidence capture.
Porcelain is now a D3-visible co-lead candidate: the handoff-marker lane has
`card0` and a successful KMS target commit, and the attended no-handoff
visible-hold run showed `Expose D3 DRM` plus color bars on the built-in panel
before recovering. Do not repeat no-handoff visible/ACM probes unchanged. The
first D4 keyboard-observe payload built and recovered, but the attended run
missed the physical topology. The OTG/powered hub plus keyboard was later
proven under stock Android, but the first Expose hub rerun did not reach the D4
renderer. The next Porcelain move is the staged after-DRM D4 artifact
`pixel-d4-card0-keyboard-afterdrm-nohandoff-001`, which preserves the visible
D3 commit before host-role keyboard polling.

## Windows Bench

The Windows machine is the reliable path into Nothing Phone service tooling and pink-unit recovery operations.

- Hostname: `DESKTOP-L4B2E3H`
- Tailscale name: `desktop-l4b2e3h.tailb248b0.ts.net`
- Tailscale IPs: `100.85.26.90`, `fd7a:115c:a1e0::f137:1a5a`
- SSH user: `cchee`
- OS: Microsoft Windows 11 Home 10.0.22621
- CPU: AMD Ryzen 9 3900X, 12 cores / 24 threads
- Memory: 63.9 GB
- Disks: `C:` 563.9 GB, `D:` 186.3 GB
- Repo path: `C:\Users\cchee\projects\expose`
- Android platform tools: `C:\Users\cchee\Android\platform-tools`

Access:

```sh
ssh cchee@100.85.26.90

ssh cchee@100.85.26.90 \
  'powershell -NoProfile -Command "$env:COMPUTERNAME"'
```

Current attached device at capture:

```text
003163628001520        device product:FroggerPro model:A069P device:FroggerPro
```

Use this host for:

- `NothingFlashTool` / `25111Pro` service-package work;
- Qualcomm `9008` recovery and readback workflows;
- pink-unit Windows bench state capture;
- persistent `boot_a` flash/restore drills on pink where Windows has the proven recovery path.

Do not use Windows as the default build host for kernel artifacts. Build artifacts on a Mac/Linux/cloud builder, stage them into the Windows repo or inbox, then run the Windows-side script.

Preferred Windows scripts:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\capture-nothing-phone-pink-windows-bench-state.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\run-nothing-phone-pink-windows-bench-session.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\export-nothing-phone-pink-windows-bench-evidence.ps1 -NoDrill
```

When invoking from another host:

```sh
ssh cchee@100.85.26.90 \
  'powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\cchee\projects\expose\scripts\capture-nothing-phone-pink-windows-bench-state.ps1'
```

Operational companion docs:

- `docs/nothing-phone-4a-pro-pink-windows-bench.md`
- `docs/nothing-phone-4a-pro-windows-unbrick.md`
- LLP 0113
- LLP 0114

## Hetzner Cloud Builders

The Hetzner machines are for heavy compilation and warm caches. They do not have phones attached and should not be used for USB work.

The source of truth is `docs/build-infrastructure.md`; this section is only a quick orientation.

| Builder | Hostname | Public IPv4 | Status | Best use |
|---|---|---:|---|---|
| Builder 1 | `expose-builder-pixel-a` | `162.55.135.198` | provisioned, Tailscale `100.85.211.16`, clean checkout at repo `775c6e7`, clean Pixel smoke passed | default Pixel lane / urgent compile spillover |
| Builder 2 | `expose-builder-pixel` | `91.98.185.209` | provisioned, reboot-tested, Tailscale `100.65.137.99`, Pixel+Nothing inputs staged, clean Pixel and Nothing smokes passed (AX162-R, EPYC 9454P, 48C/96T) | primary Nothing builder through local alias `expose-builder-nothing-primary`; Pixel-capable when Nothing is idle |
| Builder 3 | `expose-builder-nothing` | `142.132.203.62` | provisioned, reboot-tested, Tailscale `100.84.186.119`, clean checkout at repo `775c6e7`, clean Nothing smoke passed | secondary Nothing lane through local alias `expose-builder-nothing-secondary` |

Current access pattern for provisioned builders:

```sh
# Pin installed host keys first. Do not accept unknown host-key prompts casually.
ssh -o UserKnownHostsFile=.cache/cloud-builders/known_hosts-builder1 ccheever@162.55.135.198
ssh -o UserKnownHostsFile=.cache/cloud-builders/known_hosts-builder2 ccheever@91.98.185.209
ssh -o UserKnownHostsFile=.cache/cloud-builders/known_hosts-builder3 ccheever@142.132.203.62
```

On a new operator laptop, run `scripts/cloud-builders/install-operator-ssh-access.sh --all` from the repo to regenerate these `.cache` host-key files and install managed `expose-builder-*` SSH aliases. This copies no private keys; the laptop still needs an authorized SSH key.

All three builders are enrolled in Tailscale as `expose-builder-pixel-a.tailb248b0.ts.net`, `expose-builder-pixel.tailb248b0.ts.net`, and `expose-builder-nothing.tailb248b0.ts.net`, with Tailscale SSH disabled and accepted routes disabled. `build-machine` verifies bare MagicDNS and FQDN resolution plus `tailscale ping` to all three. This Mac has the Tailscale desktop app and resolves MagicDNS; its managed builder aliases were switched to MagicDNS with `scripts/cloud-builders/install-operator-ssh-access.sh --all --host-mode tailscale`. Keep public-IP SSH fallback available for operator laptops that are not individually enrolled.

Builder 2 was originally Hetzner Server Auction #2987214. It was cancelled on 2026-04-29 after two rescue activations + hardware resets each produced no TCP/22 response over a 13-minute polling window from this Mac, while Builders 1 and 3 stayed reachable on the same day. The replacement is an AX162-R dedicated server (#2985407, AMD EPYC 9454P 48C/96T, 251 GiB DDR5, 2 × 1.92 TB Kioxia NVMe, UEFI), ordered and provisioned 2026-04-29 — installed Ubuntu 24.04 via `scripts/cloud-builders/bring-up-hetzner-builder-install.sh` and provisioned via `scripts/cloud-builders/bring-up-hetzner-builder.sh`, with post-install SSH confirmed against the captured installed ED25519 fingerprint. It now has both the Pixel common/GKI checkout and the Nothing clang/source/stock inputs staged, so it can take either compile lane. Route normal Nothing builds to Builder 2 through `expose-builder-nothing-primary`; keep the installed hostname `expose-builder-pixel` because host keys, Tailscale identity, and historical Pixel smoke logs already use it. See `docs/build-infrastructure.md` for the full inventory entry on the new box and the audit-trail entry on the cancelled #2987214.

Clean checkouts live at `/home/ccheever/projects/expose-clean-main` and are refreshed from this Mac with `scripts/cloud-builders/sync-clean-checkout.sh --all --ref <ref>`. That script sends a local git bundle, so the builders do not need private GitHub credentials. Use `scripts/cloud-builders/check-builder-health.sh --all` before scheduling work; it reports Tailscale, service, disk, live repo, clean repo, and active-build state.

Role-scoped clean build-only validations were run on 2026-04-29 from repo `775c6e7` with `repo_dirty=no`: Builder 1 Pixel SHA256 `7fbdac76278e015ab539fe44b620ddebf2926178cdb5b488d1beb6edf7313075`, Builder 2 Pixel SHA256 `606042e655b5a5b269bc641fa33257d979af998eda957048fbbcb1703bdeb059`, Builder 2 Nothing SHA256 `cb5f344fe9505a39f71cf8b71b22b4b4a1d2c3ef76eddbbe043952a8a8faec2e`, and Builder 3 Nothing SHA256 `0089dd1ae59641c67494a145820126517538c4d519ec13f0f02b53259e2228ae`. Builder 3's clean smoke ran while another Nothing build was active, so do not use that wall-clock timing as a capacity baseline.

Provisioned builder baseline:

- OS: Ubuntu 24.04.3 LTS
- user: `ccheever`
- build root: `/home/ccheever/expose-build`
- clean repo path: `/home/ccheever/projects/expose-clean-main`
- cache mount: `/var/cache/expose-build`
- services: `expose-sccache`, `fail2ban`, `nftables`; Builder 2 also runs `redis-server` for shared sccache
- local ccache: active
- Tailscale: enrolled on all three builders as of 2026-04-29; MagicDNS names match installed hostnames; Tailscale SSH disabled and routes not accepted
- sccache: upstream `sccache 0.14.0` with a shared Redis backend on Builder 2 (`100.65.137.99:6379`) over Tailscale; `/etc/expose-build/sccache.env` is mode `0640 root:expose-build`

Use `scripts/cloud-builders/` for install/provisioning work. Read LLP 0125 before changing builder layout, trust handling, or cache behavior.

## Device Summary

| Device | Serial | Primary host | Current use |
|---|---|---|---|
| Nothing Phone (4a) Pro Pink | `003163628001520` | Minisforum (`100.126.225.7`, USB `5-1`) | temporary-boot Wi-Fi/Exact validation; Windows remains the recovery host |
| Nothing Phone (4a) Pro Silver | `00339362A000940` | Minisforum (`100.126.225.7`, USB `3-2`) | Linux-side reversible probes and display/storage work |
| Nothing Phone (4a) Pro Clear | `00339362A001843` | Minisforum (`100.126.225.7`, USB `3-1`) | temporary-boot native camera/Exact validation; Clear/macOS remains a proven alternate control route |
| Nothing Phone (4a) Pro Black 8/128 (`N-BLACK-CASE`) | `00333366J002730` | Bones Mac mini (`100.106.94.95`, USB location `0x02110000`, ADB `2-1.1`) | clear-cased experiment unit; EEA `2604241447`; unlocked; rung 7b completed with candidate 012; exact stock `boot_a` restored and verified |
| Nothing Phone (4a) Pro Black 12/256 (`N-BLACK`) | `003383658003733` | Bones Mac mini (`100.106.94.95`, USB location `0x02120000`, ADB `2-1.2`) | uncased deep reserve; non-EEA `2603231635`; stock and locked-bootloader intake complete |
| Pixel 10 Pro XL Porcelain | `58160DLCQ001ZL` | Linux build machine | D3-visible Pixel/Tensor co-lead candidate; D4 keyboard topology pending |
| Pixel 10 Pro XL Green | `63180DLCQ000AN` | Linux build machine | admission, locked bootloader baseline, unlock, and official restore transcript complete; post-restore stock/unlocked recaptures pending |
| Pixel 10a Lavender | `5B281JEA315841` | Linux build machine | stock admission + unlock + official restore proof + post-restore recapture + qualification smoke PASS; Exynos display/USB inventory captured; no D6 phone proof |

## Nothing Phone Fleet

The detailed fleet registry is LLP 0107. This guide records only operational routing.

### Pink

- Model: Nothing Phone (4a) Pro, `A069P`, `FroggerPro`
- Serial: `003163628001520`
- Color: pink
- Capacity: 12 GB / 256 GB
- Current attachment: Minisforum `100.126.225.7`, USB port `5-1`
- Recovery host: Windows bench `DESKTOP-L4B2E3H`
- Recovery posture: strongest recovery history; recovered from EDL through Windows service tooling per LLP 0113
- Use for: serial-pinned Linux temporary boots on the Minisforum; Windows
  bench readiness, `NothingFlashTool` / `25111Pro`, installed `boot_a`
  flash/restore validation, and pink recovery drills remain available after a
  deliberate physical move
- Avoid for: assuming same-boot ACM/HID endpoint availability; pink/Windows has not matched Clear/macOS same-boot control

Windows command template:

```sh
ssh cchee@100.85.26.90 \
  'powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\cchee\projects\expose\scripts\run-nothing-phone-pink-windows-bench-session.ps1 -Serial 003163628001520'
```

### Silver

- Model: Nothing Phone (4a) Pro, `A069P`, `FroggerPro`
- Serial: `00339362A000940`
- Current attachment: Minisforum `100.126.225.7`, USB port `3-2`
- Use for: Linux-side source-built kernel probes, display module inventory, silver/no-handoff evidence, parallel non-persistent work
- Important constraint: Pink and Clear are attached to the same host, so serial pinning is mandatory

Linux command template:

```sh
ssh build-machine
export ANDROID_SERIAL=00339362A000940
export FASTBOOT_SERIAL=00339362A000940
adb -s "$ANDROID_SERIAL" devices -l
fastboot -s "$FASTBOOT_SERIAL" getvar product
```

### Clear

- Model: Nothing Phone (4a) Pro, `A069P`, `FroggerPro`
- Serial: `00339362A001843`
- Color: silver phone in clear case
- Capacity: 12 GB / 256 GB
- Current attachment: Minisforum `100.126.225.7`, USB port `3-1`
- Current route: serial-pinned Linux temporary `fastboot boot` on the
  Minisforum. Clear/macOS remains a proven alternate same-boot control route
  after a deliberate physical move.
- Use for: native camera/Exact validation and temporary no-handoff
  experiments. Clear/macOS has operational ACM and HID command/ACK evidence
  in the M10 path; do not assume that host topology while Clear is attached to
  the Minisforum.

Command template on the current Minisforum attachment:

```sh
export ANDROID_SERIAL=00339362A001843
export FASTBOOT_SERIAL=00339362A001843
adb -s "$ANDROID_SERIAL" devices -l
fastboot -s "$FASTBOOT_SERIAL" getvar product
```

### Black intake units

- `N-BLACK-CASE`: clear-cased black A069P, 8 GB / 128 GB, serial
  `00333366J002730`, SKU `A10400333`; attached to Bones at USB location
  `0x02110000` / ADB `usb:2-1.1`. Stock EEA build `2604241447`; bootloader
  unlocked, current slot `a`. Its exact stock `boot_a` restore and exact-build
  rung-7b candidate are staged under
  `~/expose-build/firmware/nothing-4a-pro/n-black-case-7b/`. Do not assume
  compatibility with the 12 GB / 256 GB restore sets. Candidate 012 completed
  the host-command-free untethered cold-boot observation on 2026-08-23/24 UTC;
  the exact stock `boot_a` was then restored and the full EEA fingerprint and
  kernel were verified. See
  `docs/exact-drm-pixel-runs/20260823T234933Z-n-black-case-rung7b-untethered-cold-boot.md`.
- `N-BLACK`: uncased black A069P, 12 GB / 256 GB, serial
  `003383658003733`, SKU `A10400338`; attached to Bones at USB location
  `0x02120000` / ADB `usb:2-1.2`. Stock non-EEA build `2603231635`; locked
  intake and OEM-unlock eligibility captured.
- Keep the clear case with `N-BLACK-CASE`; if it is removed, apply another
  physical identifier before the two black phones share a bench.
  2026-08-23: both black units are unlocked experiment units by owner
  instruction. `N-BLACK` serves the rung-6/12 lane; `N-BLACK-CASE` is the
  rung-7b unit. Always retain the distinct serial pins.

### Cellular SIM routing

The canonical line-to-phone allocation and live verification state are in
LLP 0107 under `## Cellular SIM registry`. In brief: T-Mobile cards `1` through
`5` map in order to `N-PINK`, `N-SILVER`, `N-CLEAR`, `N-BLACK-CASE`, and
`N-BLACK`. `N-CLEAR` already carries a Verizon SIM in SIM 2, so its T-Mobile
card belongs in the empty SIM 1 position. Carrier credentials and PUK codes
belong only in the private `$HOME/Dropbox/APIKeys/t-mobile.md` sidecar.

## Pixel Devices

The Pixel lane has three units as of 2026-05-03: two Pixel 10 Pro XL bodies (Porcelain and Green) and one Pixel 10a (Lavender). All three are physically attached to the Linux build machine. Prose that says "the Pixel" without a bench name is ambiguous; always say Porcelain, Green, or Lavender.

### Pixel 10 Pro XL Porcelain (current primary)

- Model: Pixel 10 Pro XL
- Codename/product: `mustang`
- SoC: Tensor G5
- Color: Porcelain
- Serial: `58160DLCQ001ZL`
- Host: Linux build machine
- Stock family: `CP1A.260405.005`
- Use for: Pixel/Tensor co-lead work, common/GKI comparison artifacts, Pixel `init_boot` wrapper/storage probes, D3 visible DRM/KMS, and D4 keyboard-observe topology repeats
- Recovery posture: reversible/transient probes remain preferred, but riskier no-handoff Pixel runs are acceptable when the run carries a serial-pinned fastboot restore path and a 600-second return window

Linux command template:

```sh
ssh build-machine
export ANDROID_SERIAL=58160DLCQ001ZL
export FASTBOOT_SERIAL=58160DLCQ001ZL
export EXPECTED_FASTBOOT_PRODUCT=mustang
adb -s "$ANDROID_SERIAL" devices -l
fastboot -s "$FASTBOOT_SERIAL" getvar product
```

Relevant docs:

- LLP 0105
- LLP 0116
- `docs/phase0-pixel-10-pro-xl-getting-started.md`
- `docs/pixel-10-pro-xl-recovery.md`
- `docs/pixel-display-path-decision.md`
- `docs/pixel-s0p-platform-device-diagnostic.md`

### Pixel 10 Pro XL Green

Full identity from the retail box (captured 2026-05-03):

- Model: Pixel 10 Pro XL
- Codename/product: `mustang`
- SoC: Tensor G5
- Color: Green
- Box SN: `63180DLCQ000AN`
- IMEI (1): `357006524508922`
- IMEI (2): `357006524508930`
- EID: `89033023553439009100064570994872`
- SKU: `GA10432-US`
- EAN/UPC: `840353927537`
- Storage: TBD (not visible on the captured side of the box label; record after bootloader or settings capture)
- Host: Linux build machine (plugged in 2026-05-03 alongside Porcelain and the silver Nothing; serial pinning is mandatory)
- Status: in hand and physically connected on 2026-05-03. ADB handshake, stock Android admission capture, locked bootloader baseline, bootloader unlock, and official CP1A.260405.005 restore transcript review are complete. The 2026-05-03T23:29Z admission capture reports serial `63180DLCQ000AN`, model Pixel 10 Pro XL, product `mustang`, platform `laguna`, Tensor G5, build fingerprint `google/mustang/mustang:16/CP1A.260305.018/14887507:user/release-keys`, slot property `_a`, locked bootloader properties, verified boot green, `flash_locked=1`, bootloader `deepspace-16.4-14791471`, and baseband `g5400i-251201-260127-B-14784805,g5400i-251201-260127-B-14784805`. The 2026-05-04T00:23Z locked bootloader baseline reviewed PASS with slot `b`, `unlocked=no`, `secure=yes`, and matching bootloader/baseband. The operator confirmed `fastboot flashing unlock`; fastboot then reported `unlocked=yes`. The serial-pinned official CP1A.260405.005 restore run `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/restore-runs/20260504T004535Z` reviewed PASS with `pass_count=16`, `gap_count=0`, `result=PASS`. Post-restore stock Android capture and post-restore unlocked bootloader capture remain pending; a 2026-05-04T01:32Z passive build-machine USB inventory sees Green as MTP-only on USB path `4-1` with serial `63180DLCQ000AN`, but Green is absent from ADB and fastboot until USB debugging is enabled/authorized or the phone is manually placed in bootloader.

Linux command template:

```sh
ssh build-machine
export ANDROID_SERIAL=63180DLCQ000AN
export FASTBOOT_SERIAL=63180DLCQ000AN
export EXPECTED_FASTBOOT_PRODUCT=mustang
adb -s "$ANDROID_SERIAL" devices -l
fastboot -s "$FASTBOOT_SERIAL" getvar product
```

Relevant docs (shared with Porcelain until Green has its own evidence):

- LLP 0105
- LLP 0116

### Pixel 10a Lavender

Full identity from the retail box (captured 2026-05-03):

- Model: Pixel 10a
- ADB serial: `5B281JEA315841`
- Codename/product: `stallion`
- SoC: Tensor G4
- Color: Lavender (Google's official color name; sometimes referred to as "Blue" informally)
- IMEI (1): `351558613133729`
- IMEI (2): `351558613133737`
- EID: `89033023553439009100063882592953`
- SKU: `GA09603-US`
- EAN/UPC: `840353949881`
- Storage: 128 GB
- Hardware revision: MP1.0
- Pre-install software: `BD6A.251031.001.A4`
- Box label number: `251206`
- Host: Linux build machine (plugged in 2026-05-03)
- Status: in hand and physically connected on 2026-05-03. ADB transport serial and stock Android identity capture are complete. The 2026-05-03T23:33Z capture reports serial `5B281JEA315841`, model Pixel 10a, product `stallion`, platform `zumapro`, Tensor G4, Mali EGL/Vulkan properties, hardware SKU `GE1GQ`, build fingerprint `google/stallion/stallion:16/BD6A.251031.001.A4/14430399:user/release-keys`, slot property `_a`, locked bootloader properties, verified boot green, `flash_locked=1`, bootloader `stallion-16.4-14387552`, and baseband `g5400i-250922-251029-B-14352203,g5400i-250922-251029-B-14352203`. The 2026-05-04 pre-unlock fastboot capture reports product `stallion`, `unlocked=no`, current slot `b`, bootloader `stallion-16.4-14791556`, and baseband `g5400i-251201-260127-B-14784805`; the operator then confirmed bootloader unlock, and the guarded local restore wrapper flashed official `CP1A.260405.005` with review `PASS`. The later post-restore recapture passed with stock Android fingerprint `google/stallion/stallion:16/CP1A.260405.005/15001963:user/release-keys`, Android slot `_b`, bootloader current slot `b`, unlocked/orange state, and `partition-size:metadata=0x4000000`. The guarded qualification smoke at `/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-qualification-chain-runs/20260504T043107Z` reviewed `PASS_QUALIFICATION_SMOKE`, restored stock `init_boot_b`, and returned to stock Android with ADB `device`. A later read-only stock inventory captured Exynos display/USB facts and a host-side module inventory for the next D1/D4 capsule. P-LAVENDER still has no no-handoff display text, keyboard input, shell loop, metadata rootfs write/readback, reboot/power-cycle proof, or non-operator D6 reproduction.

Linux command template:

```sh
ssh build-machine
export ANDROID_SERIAL=5B281JEA315841
export FASTBOOT_SERIAL=5B281JEA315841
# Do NOT export EXPECTED_FASTBOOT_PRODUCT=mustang - Pixel 10a is a different generation.
```

Relevant docs:

- LLP 0135
- `docs/d6-fleet/lanes/p-lavender.md`
- `docs/d6-fleet/runs/20260503T232951Z-p-lavender-stock-admission.md`

## Canonical Host Selection

Use these defaults unless the current task says otherwise:

| Task | Default host | Reason |
|---|---|---|
| Pink Nothing recovery / service-tool work | Windows bench | proven `NothingFlashTool` / `25111Pro` path |
| Pink installed `boot_a` validation | Windows bench | proven flash/restore drill and stock readbacks |
| Silver Nothing Linux probe | `build-machine` | phone is attached there |
| Clear temporary no-handoff control | Minisforum while currently attached; this Mac after a deliberate move | current USB ownership is Minisforum; Clear/macOS remains the proven ACM/HID alternate |
| Pixel 10 Pro XL probes | `build-machine` | phone is attached there |
| Heavy kernel compile without phone IO | Hetzner builder | cloud CPU/cache; no USB dependency |
| Evidence review after Windows export | this Mac | local repo and review scripts |

When the default host changes, update this LLP and the task-specific LLP or doc that made the change.

## Fresh-Agent Checklist

1. Read this LLP before any physical-device work.
2. Identify the host that owns the USB connection.
3. Run host-local `adb devices -l` and `fastboot devices`.
4. Export `ANDROID_SERIAL` and `FASTBOOT_SERIAL`; use `adb -s` / `fastboot -s` anyway.
5. Check the task-specific LLP for the device:
   - Nothing fleet: LLP 0107, LLP 0114, LLP 0120
   - Pink Windows bench: `docs/nothing-phone-4a-pro-pink-windows-bench.md`
   - Pixel: LLP 0105, LLP 0116
   - Hetzner build fleet: LLP 0125 and `docs/build-infrastructure.md`
6. Do not move a probe between hosts without updating evidence paths and serial assumptions.
7. Do not treat cloud builders as USB hosts.

## Open Gaps

1. Confirm which tailnet entry is the user's "other Mac laptop" and record its specs/access path when it is online.
2. Decide whether the old `charlies-mac-mini--durand` node is still part of the project or should be ignored.
3. Keep public-IP SSH fallback until every active operator workstation is on Tailscale and has pinned host keys for the MagicDNS names.
4. Keep this LLP synchronized when phones move between hosts.
