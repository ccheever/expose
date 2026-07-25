# Build Infrastructure

Inventory of build machines available to the Expose project, including the local Minisforum and the Hetzner Server Auction cloud builders provisioned for the D6 On-Device Shell sprint per LLP 0120 Pre-sprint Action A.1.

## Local build machine

- **`build-machine` / `build-machine-ts`** — Minisforum mini PC, WiFi-attached, repo at `~/projects/expose`. LAN/mDNS reachable as `build-machine`; Tailscale fallback as `build-machine-ts`.
- Used for: phone-side operator orchestration (`fastboot`, `adb`, evidence capture). Stays close to phones; not a heavy-build target.

## Hetzner Server Auction cloud builders

All Hetzner builders are root-accessible by SSH using the `ccheever@M5MacBookPro` ED25519 public key (fingerprint `75:47:82:08:f6:33:8c:f8:c0:d0:74:54:e4:93:43:68`). Builders 1 and 3 are auction servers ordered 2026-04-28 for the LLP 0120 D6 sprint. Builder 2 is an AX162-R dedicated server (#2985407, AMD EPYC 9454P) provisioned 2026-04-29 as the replacement for the original Hetzner Server Auction #2987214 box, which was cancelled the same day after the post-install reboot never returned to a networked state on either the installed OS or rescue PXE. All three builders are currently operational.

This is sensitive infrastructure inventory; the repository is private. Do not publish this file as-is.

Steady-state builder expectations come from LLP 0125 and the runbooks under `scripts/cloud-builders/`:

- installed OS: Ubuntu 24.04 LTS;
- build user: `ccheever`;
- build root: `/home/ccheever/expose-build`;
- clean smoke-test checkout: `/home/ccheever/projects/expose-clean-main`, refreshed from an operator-side git bundle by `scripts/cloud-builders/sync-clean-checkout.sh`;
- shared local cache mount: `/var/cache/expose-build`, group-owned by `expose-build`;
- public ingress: SSH only, plus Tailscale UDP; `fail2ban` and `nftables` enabled;
- Tailscale enrolled on each provisioned box with MagicDNS names matching the installed hostnames;
- sccache service installed as `expose-sccache` using upstream `sccache 0.14.0`; current shared backend is Redis on Builder 2's Tailscale IP (`100.65.137.99:6379`) with the password stored only in `/etc/expose-build/sccache.env` on the builders.

### Builder 1 — Hetzner Server Auction #2984658

- **IPv4:** `162.55.135.198`
- **IPv6:** `2a01:4f8:271:61c6::2`
- **Installed hostname:** `expose-builder-pixel-a`
- **Status:** provisioned and reachable over public SSH
- **Routine SSH user:** `ccheever`
- **Admin SSH user:** `root`
- **Installed OS:** Ubuntu 24.04.3 LTS, kernel `6.8.0-100-generic`
- **Installed ED25519 host key:** `ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEG1RB2XjFaNDYvSEM+P7pYhvD5CYsf3eyfj3351mV4m root@expose-builder-pixel-a`
- **Installed ED25519 fingerprint:** `SHA256:o+uJc2kG3PGVXA79NO5SvgCyUNc0ucoLkyplrqT4ZbY`
- **Build root:** `/home/ccheever/expose-build`
- **Cache mount:** `/var/cache/expose-build` from `/dev/nvme1n1p1`, UUID `80d4d271-3de6-404e-9eed-04271bbb4487`, ext4 `rw,noatime`
- **ccache:** version 4.9.1, max size `350G`; trivial two-compile smoke produced a cache hit on 2026-04-29
- **sccache:** upstream version 0.14.0, shared Redis backend at `100.65.137.99:6379` with prefix `/expose/`; env file `/etc/expose-build/sccache.env` is `0640 root:expose-build`
- **Tailscale:** enrolled as `expose-builder-pixel-a.tailb248b0.ts.net`; IPs `100.85.211.16`, `fd7a:115c:a1e0::cb37:d310`; Tailscale SSH disabled, routes not accepted
- **Services:** `expose-sccache`, `fail2ban`, and `nftables` active
- **Smoke tests:** Role-scoped clean Pixel smoke passed on 2026-04-29 from `/home/ccheever/projects/expose-clean-main` at repo `775c6e7` with `repo_dirty=no`; output `boot.img` SHA256 `7fbdac76278e015ab539fe44b620ddebf2926178cdb5b488d1beb6edf7313075`, common/GKI head `6eb5b2a8c46b6393ccde67a51f2e2f56277791c6`, native init SHA256 `93bad90fe9145a7faf2e3245aa55523aaba104edc2d63e7b9e1a6fd0585e484c`, and log `/home/ccheever/expose-build/cloud-smoke-logs/pixel-clean-main-775c6e7-expose-builder-pixel-a.log`. Nothing smoke inputs are not fully staged on Builder 1.
- **Rescue state before install:** booted into Hetzner Rescue System
- **Rescue system host keys (for rescue-only `~/.ssh/known_hosts` aliases):**
  - ECDSA 256: `89KOtU7AjB5wEWMb+yfdCgsuUKvwChBfEbOKbXisOoc`
  - ED25519 256: `xoai5aWQBPS6Wpo13si+BIaV8QE869V2qj2QtN1jFRQ`
  - RSA 3072: `WJBTdafZfXziBm1P3mjJJt/b8Bg0YlS/gLHDSCTIcqY`
- **Rescue inventory captured 2026-04-29:**
  - CPU: AMD Ryzen 5 3600, 6 cores / 12 threads
  - RAM: 125 GiB
  - Boot mode: BIOS
  - Disks: `/dev/nvme0n1` Samsung 512 GB serial `S675NF0R397037` used for OS; `/dev/nvme1n1` Samsung 512 GB serial `S675NF0R397034` used for cache

### Builder 2 (decommissioned) — Hetzner Server Auction #2987214

- **IPv4:** `142.132.214.221` (released)
- **IPv6:** `2a01:4f8:262:5354::2` (released)
- **Intended hostname:** `expose-builder-pixel`
- **Status:** cancelled in Hetzner Robot on 2026-04-29, effective 2026-04-29. After the original install completed and the installed host key was captured, the host never returned to SSH on the installed OS. Two subsequent rescue activations + hardware resets each produced no TCP/22 response over a 13-minute polling window from this Mac. Cross-checked against Builders 1 and 3 (both reachable on the same day) so this was box-specific, not a Hetzner-wide issue. Most likely cause: hardware fault. Replaced rather than diagnosed further.
- **Installed ED25519 host key captured before the failing reboot:** `ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAID0nveZDcESt3x/6v+DBtaQP692NnvKJjpeLTT4FE1Ie root@expose-builder-pixel`
- **Installed ED25519 fingerprint:** `SHA256:IiAxE36GpqbL4LupmCNO1wMcpIUXZfE5y5BhBse3P3o`
- **Installed root partition reported by rescue before reboot:** `/dev/nvme0n1p4`
- **Disposition:** cancelled in Robot rather than recovered. Replacement AX162-R ordered 2026-04-29; see "Builder 2 — AX162-R replacement" below. Retain this entry for audit trail, including any future Hetzner support response on hardware refund or replacement.

### Builder 2 — AX162-R #2985407

- **IPv4:** `91.98.185.209`
- **IPv6:** `2a01:4f8:2210:29ec::2`
- **Datacenter:** Hetzner DE (reverse DNS `static.209.185.98.91.clients.your-server.de`); confirm specific DC (FSN1 / HEL1 / NBG1) in Hetzner Robot — `91.98.x.x` is a newer allocation than the FSN1 ranges Builders 1 and 3 sit on
- **Installed hostname:** `expose-builder-pixel`
- **Status:** provisioned 2026-04-29 and reachable over public SSH; reboot-tested as part of the `installimage` flow (post-install SSH returned ~3.5 minutes after reboot, fingerprint matched the in-rescue capture)
- **Routine SSH user:** `ccheever`
- **Admin SSH user:** `root`
- **Installed OS:** Ubuntu 24.04.3 LTS, kernel `6.8.0-100-generic`
- **Installed ED25519 host key:** `ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIMwEFKOwj3hEdfv3WqQ2eVbaxFfZ59pDtRDEzmzEwg03 root@expose-builder-pixel`
- **Installed ED25519 fingerprint:** `SHA256:O9l4+Ur22WYw6w6GFHg+IUq8A5w44uH+0yv7h6iry9Q`
- **Build root:** `/home/ccheever/expose-build`
- **Cache mount:** `/var/cache/expose-build` from `/dev/nvme1n1p1`, UUID `2a7d074e-d5ab-461a-a170-cf8c439e311a`, label `expose-cache`, ext4 `rw,noatime,stripe=32`
- **ccache:** version 4.9.1, max size `1000G` (~52% of the 1.92 TB cache disk; leaves room for sccache); configured at `/var/cache/expose-build/ccache`; trivial two-compile smoke produced a cache hit on 2026-04-29
- **sccache:** upstream version 0.14.0, shared Redis backend at `100.65.137.99:6379` with prefix `/expose/`; env file `/etc/expose-build/sccache.env` is `0640 root:expose-build`
- **Tailscale:** enrolled as `expose-builder-pixel.tailb248b0.ts.net`; IPs `100.65.137.99`, `fd7a:115c:a1e0::cd37:8963`; Tailscale SSH disabled, routes not accepted
- **Services:** `expose-sccache`, `redis-server`, `fail2ban`, and `nftables` active; Redis is bound to `127.0.0.1` and Builder 2's Tailscale IPv4 only, with `maxmemory 64gb` and `allkeys-lru`
- **Smoke tests:** Role-scoped clean Pixel and Nothing smokes passed on 2026-04-29 from `/home/ccheever/projects/expose-clean-main` at repo `775c6e7` with `repo_dirty=no`. Pixel common/GKI output SHA256 `606042e655b5a5b269bc641fa33257d979af998eda957048fbbcb1703bdeb059`, common/GKI head `6eb5b2a8c46b6393ccde67a51f2e2f56277791c6`, native init SHA256 `93bad90fe9145a7faf2e3245aa55523aaba104edc2d63e7b9e1a6fd0585e484c`, log `/home/ccheever/expose-build/cloud-smoke-logs/pixel-clean-main-775c6e7-expose-builder-pixel.log`. Nothing output SHA256 `cb5f344fe9505a39f71cf8b71b22b4b4a1d2c3ef76eddbbe043952a8a8faec2e`, replacement kernel SHA256 `90db6e46e624f194329e1bfc22c5cb0f6366fc4a7f85f9594ae569c0d4d6f43d`, stock input `119191c2641ab69d329200b5af3046a03e0d25e85d7b7947ec667fe6ee7377d4`, stock-cert X.509 SHA256 fingerprint `F2:4E:19:40:1D:2E:DC:E0:15:DC:DB:BA:42:64:D6:F3:11:7F:25:0B:1B:6A:D7:8E:86:09:FE:CF:95:0F:43:01`, log `/home/ccheever/expose-build/cloud-smoke-logs/nothing-clean-main-775c6e7-expose-builder-pixel.log`. Builder 2 remains staged as a dual-lane compile worker with `/home/ccheever/projects/expose`, canonical Nothing clang `11368308` / `r510928`, Nothing stock boot/vendor-module/cert/config/ABI/source inputs, Pixel CP1A stock `boot.img` and `init_boot.img`, and the Pixel common/GKI checkout pinned to `android15-6.6-2025-10_r22` / `6eb5b2a8c46b6393ccde67a51f2e2f56277791c6`.
- **Rescue state before install:** booted into Hetzner Rescue System (Debian GNU/Linux 12 bookworm, kernel `6.12.67`, UEFI)
- **Rescue system host keys (for rescue-only `~/.ssh/known_hosts` aliases):**
  - ECDSA 256: `15wKzQl4A6SrmZsRSXxjCCyJFH/bXPFD4qDMJ21SKno`
  - ED25519 256: `4y4aD8QaRzjF2mmvvwOZqideBl8Q8o9ww5k/PxfsUgo`
  - RSA 3072: `wqC1K1uFQsaA+GBMXMJ4KHtI0KXcMNBVqOP5AhP2PkA`
- **Hardware inventory captured 2026-04-29:**
  - CPU: AMD EPYC 9454P (48 cores / 96 threads, Zen 4, max boost 3.81 GHz)
  - RAM: 251 GiB (8 × 32 GB DDR5 ECC reg., base config)
  - Boot mode: UEFI
  - Disks: `/dev/nvme0n1` Kioxia KCD8XRUG1T92 1.92 TB serial `16S0A0BVTM7J` used for OS (root partition `nvme0n1p4`, 32 GiB swap on `nvme0n1p1`, 256 MiB ESP on `nvme0n1p2`, 1 GiB `/boot` ext3 on `nvme0n1p3`); `/dev/nvme1n1` Kioxia KCD8XRUG1T92 1.92 TB serial `16U0A1FWTM7J` used for cache
- **Order:** Hetzner Robot order `B20260429-3425843-3000550`, AX162-R, ordered and activated 2026-04-29

### Builder 3 — Hetzner Server Auction #2986106

- **IPv4:** `142.132.203.62`
- **IPv6:** `2a01:4f8:261:4f4b::2`
- **Installed hostname:** `expose-builder-nothing`
- **Status:** provisioned, reachable over public SSH, and reboot-tested after GRUB repair
- **Routine SSH user:** `ccheever`
- **Admin SSH user:** `root`
- **Installed OS:** Ubuntu 24.04.3 LTS, kernel `6.8.0-100-generic`
- **Installed ED25519 host key:** `ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEVfScCLq1Jg+s0xlkcSFN4iODPRn6H3Jzq3fldIZaFu root@expose-builder-nothing`
- **Installed ED25519 fingerprint:** `SHA256:NgKL/AnvojJbvesi/QYZIHS+4kS1xMJbTCbisvl7+a4`
- **Build root:** `/home/ccheever/expose-build`
- **Cache mount:** `/var/cache/expose-build` from `/dev/nvme0n1p1`, UUID `e0af561a-72f2-4502-9c8f-56f26034f872`, ext4 `rw,noatime`
- **Root disk after installed boot:** `/dev/nvme1n1`; the rescue-time root disk enumerated as `/dev/nvme0n1`
- **ccache:** version 4.9.1, max size `350G`; trivial two-compile smoke produced a cache hit on 2026-04-29
- **sccache:** upstream version 0.14.0, shared Redis backend at `100.65.137.99:6379` with prefix `/expose/`; env file `/etc/expose-build/sccache.env` is `0640 root:expose-build`
- **Tailscale:** enrolled as `expose-builder-nothing.tailb248b0.ts.net`; IPs `100.84.186.119`, `fd7a:115c:a1e0::9c37:ba77`; Tailscale SSH disabled, routes not accepted
- **Services:** `expose-sccache`, `fail2ban`, and `nftables` active
- **Smoke tests:** Role-scoped clean Nothing smoke passed on 2026-04-29 from `/home/ccheever/projects/expose-clean-main` at repo `775c6e7` with `repo_dirty=no`; output SHA256 `0089dd1ae59641c67494a145820126517538c4d519ec13f0f02b53259e2228ae`, replacement kernel SHA256 `1c26eadd58329b2bcfda8f34c4f68c2ea2b4ee7bd0ef84b10a38d852ddf50f39`, stock input `119191c2641ab69d329200b5af3046a03e0d25e85d7b7947ec667fe6ee7377d4`, stock-cert X.509 SHA256 fingerprint `F2:4E:19:40:1D:2E:DC:E0:15:DC:DB:BA:42:64:D6:F3:11:7F:25:0B:1B:6A:D7:8E:86:09:FE:CF:95:0F:43:01`, log `/home/ccheever/expose-build/cloud-smoke-logs/nothing-clean-main-775c6e7-expose-builder-nothing.log`. The Nothing lane is staged with repo copy at `/home/ccheever/projects/expose`, stock boot bundle, vendor modules, stock module-signing cert, kernel config, ABI symlist, `android-common-6.6-2025-07_r10` source, and canonical Android clang prebuilt `11368308` / `r510928`; Pixel inputs are not staged on Builder 3.
- **Rescue state before install:** booted into Hetzner Rescue System
- **Rescue system host keys:**
  - ECDSA 256: `W+RxBRNQUaDwrYFXWpO///A436bTmu149WAjX8pz9B0`
  - ED25519 256: `Yu0/gAQCUvA3rWM1oKzZdrf7WRDmXmdImW232aZ1t/I`
  - RSA 3072: `6rEfRTNCVPjD+t2bbev+5uVPEw8WMha/3PeUKQRX010`
- **Rescue inventory captured 2026-04-29:**
  - CPU: AMD Ryzen 5 3600, 6 cores / 12 threads
  - RAM: 125 GiB
  - Boot mode: BIOS
  - Disks: rescue `/dev/nvme0n1` Samsung 512 GB serial `S675NX0R801946` used for OS; rescue `/dev/nvme1n1` Samsung 512 GB serial `S675NX0R822592` used for cache after installed-OS enumeration resolved it as `/dev/nvme0n1`
  - Note: NVMe enumeration changed between rescue and installed OS. The post-install runbook now defaults `--cache-disk auto` and resolves the non-root NVMe from the installed OS before formatting.

## Project remote build-host dispatch policy

The `expo-build-*` pool is project build capacity covered by standing
authorization for any ordinary, in-scope Expose project work. This includes
project dependency acquisition, package/tool or OCI provisioning, builds, and
verification when they are normal implementation steps; no per-host approval
is required. The authorization does not reserve a particular host, make old
observations current, broaden a task beyond Expose, or waive the repository's
destructive-action and credential rules. Every dispatch must first check
present capacity, repository state, and platform suitability and choose
another host or wait when the candidate is overloaded.

For the bounded Hermes/Fabric gate, the 2026-07-25
`expo-build-1000` preflight was read-only. OCI provisioning stopped before any
remote mutation: no package install, source clone, image pull/build, or
Yarn/Gradle dependency resolution occurred. The executor result records only
that exact observation and is not a current executor-availability claim. The
runtime round trip is deferred, and no `expo-build-*` capacity is reserved for
it.

## Suggested track-to-builder affinity

Per LLP 0120 resource sharing rules, each device track has a preferred builder. Current practical affinity:

| Track | Suggested hostname | Affinity |
|-------|--------------------|----------|
| Nothing 4a Pro | `expose-builder-nothing-primary` | Builder 2 (AX162-R, EPYC 9454P, 48C/96T); primary Nothing compile lane because the fleet has multiple active Nothing phones |
| Nothing 4a Pro secondary | `expose-builder-nothing-secondary` | Builder 3; secondary Nothing lane for parallel jobs or when Builder 2 is occupied |
| Pixel 10 Pro XL pair | `expose-builder-pixel-a` by default, `expose-builder-pixel` when the EPYC host is idle | Builder 1 is the default Pixel lane; Builder 2 keeps Pixel inputs and smoke-test coverage but is now Nothing-primary |
| Pixel 10a / second Pixel lane | `expose-builder-pixel-a` until the unit lands | Planning-only; revisit if Pixel 10a becomes the active bottleneck |

The installed hostnames remain `expose-builder-pixel`, `expose-builder-pixel-a`, and `expose-builder-nothing` because SSH host keys, Tailscale node names, smoke-test logs, and historical artifacts are tied to those names. Logical aliases such as `expose-builder-nothing-primary` are generated by `scripts/cloud-builders/install-operator-ssh-access.sh` and point at the current preferred build host without renaming the machine. Builder MagicDNS is active; public-IP SSH remains the fallback path for operator laptops that are not yet on Tailscale or that deliberately install aliases with `--host-mode public`.

Clean smoke-test builds should run from `/home/ccheever/projects/expose-clean-main`, not from the live working tree at `/home/ccheever/projects/expose`. Refresh that clean tree from the operator laptop with `scripts/cloud-builders/sync-clean-checkout.sh --all --ref <ref>`; this uses a local git bundle so the builders do not need GitHub credentials. Use `scripts/cloud-builders/check-builder-health.sh --all` for a read-only fleet summary of Tailscale, services, disks, clean/live repo state, and active build processes.

2026-04-29 operational note: during the Clear `bootimg-d6-clear-drm-smoke-hid-009` build, the Mac did not yet resolve `ssh expose-builder-nothing`. Direct public-IP SSH to Builder 3 now works when pinned to the installed ED25519 host key, and Builder 3 has the core Nothing source, stock inputs, canonical clang prebuilt, and project-staged boot-image tools available. Builder MagicDNS was later enabled for all three builders. The macOS Tailscale desktop app on this Mac resolves MagicDNS and exposes the bundled CLI at `/Applications/Tailscale.app/Contents/MacOS/Tailscale`; this Mac's managed builder aliases now use MagicDNS via `install-operator-ssh-access.sh --all --host-mode tailscale`. Future attended phone probes still need artifacts copied back to the host that physically owns the phone.

2026-04-29 follow-up: Builder 3 successfully produced the Clear target-child Nothing artifact `bootimg-d6-clear-drm-target-child-hid-001` (`sha256=8ed5ee576a45901dc04cbcc3f5f468dae731fbca80b4c9f1379d44848e44028e`) from `/home/ccheever/projects/expose-codex-llp0120` after project-staged `mkbootimg`/`unpack_bootimg` were put ahead of Ubuntu's broken `/usr/bin/mkbootimg`. The build used system Ubuntu clang 18.1.3 rather than the canonical Android clang prebuilt, so it is an operational probe artifact, not the final LLP 0114 smoke-test baseline. Builder 3 remains valid secondary Nothing capacity; current default Nothing builds should use Builder 2 through `expose-builder-nothing-primary` and use `build-machine` only for attached-phone orchestration unless a runbook explicitly says otherwise.

2026-04-29 follow-up: Builder 3 successfully produced the Clear focused IN_FORMATS/SDE property artifact `bootimg-d6-clear-drm-informats-hid-010` from `/home/ccheever/projects/expose` over pinned public-IP SSH, using Android clang `11368308` / `r510928` and the project-staged `mkbootimg`/`unpack_bootimg` pair. The output was copied back to `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-informats-hid-010/boot.img` and hashed `159a39bb0f3df9b027e2f803454abf918517a75f019eb4fd7a66b0cdbcac4f47`. This validates Builder 3 for iterative LLP 0120 Nothing artifacts; other local operator laptops still need Tailscale installed before their SSH aliases should default to MagicDNS.

2026-04-29 follow-up: Builder 3 then produced the Clear post-commit minimal latch artifact `bootimg-d6-clear-drm-postmin-hid-013` from `/home/ccheever/projects/expose-codex-llp0120`, using Android clang `11368308` / `r510928`. The output was copied back to `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-postmin-hid-013/boot.img` and hashed `d1721f02741746e25b0e86c85083d787069d0f9d90b30f7b61f5f8acd5d095b4`.

2026-04-29 follow-up: Builder 3 produced the Clear post-commit SDE debugfs artifact `bootimg-d6-clear-drm-postdebugfs-hid-016` (`sha256=e2a0444cd3fa2f3fdced61a316e8cfd2e14b66df251b68aac23815218ed8e2a0`) and the corrected retained-pmsg no-commit control `bootimg-d6-clear-drm-debugfs-panic-hid-016` (`sha256=64e23acbfdaef8ccbb3b7d20bf45e01f0f21a876321b5a1ce23823480a90ec0d`) with canonical Android clang `11368308` / `r510928`. The attended Clear runs still happened on the Mac that physically owned serial `00339362A001843`.

2026-04-29 follow-up: Builder 2 is now the Nothing-primary compile worker. Keep the installed hostname `expose-builder-pixel` for trust continuity and historical Pixel smoke-test paths, but route normal Nothing builds through the logical alias `expose-builder-nothing-primary`. Builder 2 still has Pixel inputs staged and can take Pixel work when the Nothing lane is idle. Phone-attended operations still run only on the physical host that owns the attached phone.

2026-04-29 follow-up: Builder 2 produced the Clear targeted SDE debugfs read probe `bootimg-d6-clear-drm-debugfs-sde-hid-015` from `/home/ccheever/projects/expose` with canonical Android clang `11368308` / `r510928`; the output was copied back to `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-debugfs-sde-hid-015/boot.img` and hashed `066ee4801c7cfc7787bdd265f07747607abfde33c95f302b7900662a5c17b348`. This validates Builder 2 as a practical Nothing worker, not just a staged host.

2026-04-29 follow-up: Builder 2 also produced the quieter Clear post-commit SDE debugfs probe `bootimg-d6-clear-drm-postdebugfs-hid-016` from `/home/ccheever/projects/expose`; the output was copied back to `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-postdebugfs-hid-016/boot.img` and hashed `a2f3a8d043c2ffa01edf880754d337ea57d4f464945e2f0935864e28f2c9834b`. The attended Clear run stayed on the Mac that physically owns serial `00339362A001843`.

2026-04-29 follow-up: Builder 2 produced the silver command-DMA post-commit probe `bootimg-d1b-stockkmi-drm-postdebugfs-cmd-dma-acm-016-silver` from `/home/ccheever/projects/expose` with canonical Android clang `11368308` / `r510928`; the output was copied to `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-postdebugfs-cmd-dma-acm-016-silver/boot.img` on the Linux phone host and hashed `0e4dcf8bdfd17663a6f9a9ca16119fa0bc84f2e0b91018fd6cc562b6d258042f`.

2026-04-29 follow-up: Builder 2 produced the silver posted-start frame-trigger probe `bootimg-d1b-stockkmi-drm-ft-posted-acm-017-silver` from `/home/ccheever/projects/expose` with canonical Android clang `11368308` / `r510928`; the output was copied to `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-ft-posted-acm-017-silver/boot.img` on the Linux phone host and hashed `e50973c1836e1b9ad970f1099bdfaca7748ba18cfb3886dd83b04f22a8eb1a62`.

2026-04-29 follow-up: Builder 2 produced the silver serialized frame-trigger probe `bootimg-d1b-stockkmi-drm-ft-serialize-acm-018-silver` from `/home/ccheever/projects/expose` with canonical Android clang `11368308` / `r510928`; the output was copied to `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-ft-serialize-acm-018-silver/boot.img` on the Linux phone host and hashed `3df32cf3d012dc1ae010666b2743a5e758b914ebb05fdf39a6e1bbd0dbf0cfa7`.

2026-04-29 follow-up: Builder 2 produced the silver DSC-enabled connector-property probe `bootimg-d1b-stockkmi-drm-dsc-enabled-acm-019-silver` from `/home/ccheever/projects/expose` with canonical Android clang `11368308` / `r510928`; the output was copied to `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-dsc-enabled-acm-019-silver/boot.img` on the Linux phone host and hashed `7398575bc70dfb85ca5b4c454e8740d818fafe166c13716961206ea8d96239d9`.

2026-04-29 follow-up: Builder 2 produced the first silver ftrace kickoff probe `bootimg-d1b-stockkmi-drm-ftrace-kickoff-acm-020-silver` from `/home/ccheever/projects/expose` with canonical Android clang `11368308` / `r510928`; the output was copied to `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-ftrace-kickoff-acm-020-silver/boot.img` on the Linux phone host and hashed `a82425e6e42bd4e4f74b63827c75490c0022cc8618aa8b331e4ceca2895aad6d`.

2026-04-29 follow-up: Builder 3 produced the Clear long posted-start observe probe `bootimg-d6-clear-drm-ft-posted-observe-hidmark-026` from `/home/ccheever/projects/expose` with canonical Android clang `11368308` / `r510928`; the output was copied back to `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-ft-posted-observe-hidmark-026/boot.img` and hashed `c99f1769dcde35189ae109f18dccf33a4ccace794e2e9d3a09918422b9fe2aad`. Its replacement kernel SHA256 was `a7e37be4821c501f65514982b3c62154d2be3972264999742b18ab09403fd557`.

2026-04-29 follow-up: Builder 3 produced the Clear DSC-plus-posted-start observe probe `bootimg-d6-clear-drm-dsc-ft-posted-observe-hidmark-027` from `/home/ccheever/projects/expose` with canonical Android clang `11368308` / `r510928`; the output was copied back to `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-dsc-ft-posted-observe-hidmark-027/boot.img` and hashed `673f858e1a7634e75f7017089abc0d0c11c0b4a09eb391f19e3116e9335938f6`. Its replacement kernel SHA256 was `ea6a4ac24e50283adbee5ca24c5a4405f9288c13e850f303b61ea04e36bcf2c5`.

2026-04-29 follow-up: Builder 3 produced the Clear panel-selection cross-check artifacts from `/home/ccheever/projects/expose` with canonical Android clang `11368308` / `r510928`. `bootimg-d6-clear-drm-platform-dsi-hid-032` was copied back to `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-platform-dsi-hid-032/boot.img`, hashed `55c7c469e3c3d08170cba4b721148d7600678c571cda197c1e1466d1671c877a`, and used replacement kernel SHA256 `c9efdf2d8a0cac21c59cf6ed0575f57eaf2d98d5768abc96a4fb93641033cba5`. `bootimg-d6-clear-drm-panel-dt-props-hid-033` was copied back to `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-panel-dt-props-hid-033/boot.img`, hashed `43f9c4572c54dee3da37044f89d901662df72b23b5b99f7fb3390806b22eb87a`, and used replacement kernel SHA256 `2cf4cc4bf13c0fc8b65886f547dc9d337dbf8cb26c03815eb6ec8f9dd74a8902`. `bootimg-d6-clear-drm-selector-link-hid-034` was then built and copied back to `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-selector-link-hid-034/boot.img`; it is pending the attached Clear run, has boot SHA256 `13f7247465775517e7d84c6508fd76a60cfdb98c02fa097b9213ca690499a8e2`, replacement kernel SHA256 `0cb5f2cef0e1eb692fb8b1a82185102d493b2398bced5a6b72b14801151aa2b5`, and marker `KBUILD_BUILD_HOST=expose-d3-selector-link`.

2026-04-29 follow-up: all three Hetzner builders enrolled in the `tailb248b0.ts.net` tailnet with Tailscale SSH disabled and accepted routes disabled. `build-machine` resolves and pings bare MagicDNS names and FQDNs for `expose-builder-pixel`, `expose-builder-pixel-a`, and `expose-builder-nothing`; `tailscale ping` from `build-machine` returns pongs from all three builders.

## Rescue SSH access

First rescue-mode connection to each builder, with strict host key verification:

```sh
# Replace SHA256:... with the ED25519 fingerprint from the server entry above.
ssh -o "StrictHostKeyChecking=ask" \
    -o "UserKnownHostsFile=~/.ssh/known_hosts" \
    root@162.55.135.198
```

Verify the fingerprint matches one of the rescue fingerprints listed above before accepting. If the prompt's fingerprint does not match, abort and contact Hetzner support — do not proceed.

These keys identify the Hetzner Rescue System only. Do not pin them to the final `expose-builder-*` aliases. LLP 0125 defines the post-install host-key capture path and requires installed-OS host keys to be recorded separately after `installimage`.

## Bring-up authority

LLP 0125 is the authoritative bring-up plan for these builders. The old shorthand setup list is intentionally not repeated here because it hid important trust and smoke-test details.

For a new laptop or operator workstation, start with [`operator-workstation-bootstrap.md`](operator-workstation-bootstrap.md). It regenerates repo-local builder `known_hosts` files and managed SSH aliases from tracked installed host keys, without copying private keys or this Mac's whole `~/.ssh` directory.

Current requirements from LLP 0125:

1. Keep rescue and installed-OS host keys separate.
2. Capture per-builder disk inventory before partitioning.
3. Use `ccheever` and `/home/ccheever/expose-build` as the fixed build identity/path.
4. Configure ccache, sccache, Tailscale, SSH hardening, and packet filtering through the `scripts/cloud-builders/` runbook.
5. Pass the role-scoped smoke tests from the clean checkout: Pixel on Builders 1 and 2, Nothing on Builders 2 and 3. Stage additional inputs before expecting a builder to pass the other lane.
6. Record installed hostname, OS version, installed host keys, Tailscale node IDs, cache paths, toolchain pins, disk inventory, and smoke-test pass dates in this file.

## Canonical cloud-builder smoke-test manifest

See LLP 0125 "Canonical smoke-test manifest". This document records live inventory and pass/fail dates; LLP 0125 owns the manifest values and update process.

## Tracking

- **Cost:** target ~€260-330/mo across the two auction builders (Builders 1 and 3) plus the AX162-R dedicated server for Builder 2 (regular pricing, one-time setup fee, higher monthly base than auction). Shared sccache currently uses Builder 2 Redis over Tailscale, so there is no Hetzner Object Storage charge unless the backend later moves to S3. Update this line with the actual AX162-R monthly once the first invoice is in.
- **Billing portal:** Hetzner Robot — active: `#2984658` (Builder 1), `#2985407` (Builder 2, AX162-R), `#2986106` (Builder 3). Cancelled: `#2987214` on 2026-04-29 (original Builder 2 auction box).
- **Status notes:** record any operational issues (downtime, hardware faults, unusual builds) below as they happen.

### Operational log

- 2026-04-28 — All three Hetzner Server Auction builders ordered and activated (#2984658, #2986106, #2987214). All three booted to Rescue System; OS install and provisioning pending.
- 2026-04-29 — Rescue ED25519 host-key fingerprints verified for all three builders, and CPU/RAM/disk inventory captured.
- 2026-04-29 — Builder 2 installed Ubuntu 24.04 as `expose-builder-pixel`; installed ED25519 host key captured from the installed root via verified rescue SSH. The host did not return to SSH after reboot and is blocked pending Hetzner Robot/KVM/rescue recovery.
- 2026-04-29 — Builder 1 installed Ubuntu 24.04 as `expose-builder-pixel-a`, then provisioned through `scripts/cloud-builders/bring-up-hetzner-builder.sh`. Public SSH, `ccheever`, `/home/ccheever/expose-build`, NVMe cache mount, ccache, local sccache, SSH hardening, `fail2ban`, and `nftables` verified.
- 2026-04-29 — Builder 3 installed Ubuntu 24.04 as `expose-builder-nothing`, then provisioned through `scripts/cloud-builders/bring-up-hetzner-builder.sh`. NVMe device enumeration changed between rescue and installed OS; the root disk partition table was repaired, GRUB was reinstalled to `/dev/nvme1n1`, and the host was reboot-tested successfully. Public SSH, `ccheever`, `/home/ccheever/expose-build`, NVMe cache mount, ccache, local sccache, SSH hardening, `fail2ban`, and `nftables` verified.
- 2026-04-29 — Builder 1 produced the Pixel role-force ACM `init_boot` probe `pixel-d1b-display-usb-drm-core-prekbd-acm-roleforce-nohandoff-001` (`sha256=ee49052aedc8225acf5b48a67f7a06685d9643ef321c1057de2a11f26e6e7920`) after repo and minimal Pixel inputs were staged under `/home/ccheever/expose-build`. The system `/usr/bin/mkbootimg` package on Builder 1 imports a missing `gki` Python module, so the working Android boot-image tools from the Linux phone host were staged under `/home/ccheever/expose-build/tools/android-bootimg` and placed first in `PATH` for this build.
- 2026-04-29 — Builder 1 also produced the Pixel handoff-marker D1b artifacts `pixel-d1b-display-usb-drm-core-prekbd-handoff-props-001` (`sha256=f007f12692699e757306ed13af58ff910a29c30efedba8c0517e3422b3eb7e1e`) and `pixel-d1b-display-usb-drm-core-prekbd-handoff-props-final-001` (`sha256=11d2f4dc5c6801136de48edd649720f2383c34e6dc5b28de1388026728fe94d5`). Both used the staged `android-bootimg` tools and were copied to `build-machine` for physical Pixel orchestration; no build was performed on the phone host.
- 2026-04-29 — Builder 1 produced the Pixel display-driver diagnostic handoff-marker artifact `pixel-d1b-display-driver-diag-handoff-props-001` (`sha256=55ef38580ae938f8cd6ad17437d0e065ecfe6e5bb66db70ef13963d8f7c3bcd2`). It used the staged `android-bootimg` tools, was copied to `build-machine` for physical Pixel orchestration, and retained the named display blocker `dp-encoder` / `icc_gsw` waiting on `icc_gmc` for the `ee00000.dc9x00` path.
- 2026-04-29 — Builder 1 produced the Pixel aggressive display supplier-bind artifacts `pixel-d1b-display-icc-bind-handoff-props-001` (`sha256=5766f076e0566675053defa5a243c2238387f13d74f4bd84f56964a1b1f3fe9a`), `pixel-d1b-display-icc-irm-handoff-props-001` (`sha256=7396aa97fa5a9fb3e7f1e47c2c356164b48e339013efb5794bc72dfb9dae7458`), `pixel-d1b-display-dc9-suppliers-handoff-props-001` (`sha256=8eb7cc077ecdea9cc1f196df347e99a5e8acb7af2aae1b65dad937c7f0bea05a`), and `pixel-d1b-display-dsi-i2c-handoff-props-001` (`sha256=dbb3ca879bdf06553838ee12b346881a00f331f2a24066d98bd989e1152cfd5c`). These builds stayed on Hetzner and were copied to `build-machine` only for serial-pinned Pixel phone orchestration.
- 2026-04-29 — Builder 1 produced the Pixel MIPI/panel and DPU/CDPHY follow-up artifacts `pixel-d1b-display-mipi-panel-bind-handoff-props-001` (`sha256=59ca13e6df4f59a9a8102964f3dd033640a510a6f26dbc2d1d0df4967222bbca`) and `pixel-d1b-display-dpu-block-bind-handoff-props-001` (`sha256=5d3351f782f1b07def9546196d9cd422ace7cbb689f09de122361db618f79680`). The latter retained CDPHY and DPU FE/BE/WB binding but still no `card0`, narrowing the Pixel display blocker to the `vs_dp` / `dp-encoder` bind path.
- 2026-04-29 — Builder 1 produced the Pixel DA9188/BMEA/SLG display-substrate artifact `pixel-d1b-display-da9188-gpio-bmea-slg-handoff-props-001` (`sha256=9a51407d81bebf1cea3807ed7be52752f3d538c527e96d92ccf589be232502a1`). The serial-pinned `build-machine` run retained `/sys/class/drm/card0=1`, `/dev/dri/card0=1`, bound `vs-drm`, bound `dsi2host`, active `panel-gs-bmea` / `google_gs-mtea`, DA9188 GPIO, and SLG core/regulator/GPIO with zero module failures.
- 2026-04-29 — Builder 1 produced the Pixel KMS payload inventory artifact `pixel-d1b-display-card0-inventory-control-handoff-props-002` (`sha256=a4e5ad41b6e8bc0eac5cedf4e399c0c76486ec827450ccb2aa9c4ab7c311d710`). The phone run selected connector `497`, encoder `468`, CRTC `31`, primary plane `252`, mode `1344x2992`, and format `XR24`.
- 2026-04-29 — Builder 1 produced the Pixel KMS target smoke artifact `pixel-d1b-display-card0-target-postmin-handoff-props-001` (`sha256=1002911f46be9fdc5ce492406ed7663fa8dba7f345b12211ce4afb38a2f32901`). The phone run retained `target-atomic-child-nonblock` success with `errno=0`, proving the Pixel display substrate before the later attended no-handoff visibility proof.
- 2026-04-29 — Builder 1 produced the Pixel no-handoff visible-hold artifact `pixel-d3-card0-visible-nohandoff-bootloader-001` (`sha256=f94b946b61d32ddbc0bb7ca8b5f618996fa5355710f4e0e670e128ca44003f77`) and the no-handoff ACM variant `pixel-d3-card0-acm-nohandoff-bootloader-001` (`sha256=d48196a455de545daa773e4505a484d65b335353ada7f1c371cd57cedb351fd1`). Both ran only on `build-machine` with Pixel serial `58160DLCQ001ZL`, returned to fastboot, restored stock `init_boot_b`, and booted stock Android. The attended visible-hold rerun showed `Expose D3 DRM` plus color bars on the built-in panel, cycled through another boot screen, returned to the rainbow D3 screen, reached fastboot after 458 seconds, and restored stock Android. Internal no-handoff evidence remains weak; the ACM monitor ended `result=no_device`, so the next Pixel build should be D4 keyboard-observe rather than another unchanged visibility/ACM repeat.
- 2026-04-29 — Builder 1 produced the Pixel D4 keyboard-observe no-handoff artifact `pixel-d4-card0-keyboard-observe-nohandoff-001` (`sha256=011106793652ebfbdb64155a0b773d7e8c6b2daa135d55f5f4e646ab6f738706`; build log `sha256=93d20c3de12f7c52df4f74a62dd44c168fb15ccebfd087784fe828f47f5a2dc1`). It was copied to `build-machine` and run with Pixel serial `58160DLCQ001ZL`; the run timed out without automatic fastboot return because the Pixel was absent from `build-machine` during cleanup, while the visible `18d1:4e11` USB device was the Nothing phone. A manual restore watcher later caught Pixel fastboot, restored stock `init_boot_b`, and stock Android returned. Treat the run as a D4 topology miss, not a negative keyboard result.
- 2026-04-30 — The Pixel powered-hub topology was proven under stock Android: the phone charged through the hub and accepted USB keyboard typing. The attended Expose rerun of `pixel-d4-card0-keyboard-observe-nohandoff-001` then failed before the keyboard phase because the visible D4 renderer never appeared; recovery still succeeded through a manual fastboot watcher. Builder 1 produced and staged the safer after-DRM artifact `pixel-d4-card0-keyboard-afterdrm-nohandoff-001` (`sha256=b41c1eb4b8e39e656220bff40a068853f3b3105e24a4fd0d67c37d8e50f0871c`; build log `sha256=60d929f3d0109f53db942b0977c2e3ebea442cd6b8440d6273ca1d97cf4497d1`). This build keeps the known-good D3 DRM sequence before host-role keyboard polling.
- 2026-04-29 — Builder 2 (#2987214) cancelled in Hetzner Robot after two rescue activations + hardware resets each produced no TCP/22 response over 13-minute polling windows. Cross-checked against Builders 1 and 3 the same day (both reachable) to rule out a Hetzner-wide issue. Replacement AX162-R dedicated server (AMD EPYC 9454P, target FSN1) ordered the same day; awaiting Hetzner order review before rescue boot and bring-up. Cancellation effective 2026-04-29.
- 2026-04-29 — Builder 3 Nothing lane staging began from `build-machine`: `/home/ccheever/projects/expose`, the `FroggerPro_B4.1-260323-1635` stock boot bundle and vendor modules, stock module-signing cert, kernel config, ABI symlist, and `android-common-6.6-2025-07_r10` source are present. A noncanonical D6 Clear build was observed running from `/home/ccheever/projects/expose-codex-llp0120`; the LLP 0114 smoke-test gate is not closed yet.
- 2026-04-29 — The observed Builder 3 D6 Clear build reached boot-image repackaging and failed because `/usr/bin/mkbootimg` on Ubuntu 24.04 imports a missing `gki` Python module. The repo runbook and Builder 3 live profile now put `$EXPOSE_BUILD_ROOT/tools/bin` ahead of `/usr/bin`, so builds use the project-staged `mkbootimg`/`unpack_bootimg` pair when present.
- 2026-04-29 — Canonical Nothing clang prebuilt staged on Builders 1 and 3 through `scripts/cloud-builders/stage-nothing-clang-prebuilt.sh`. The script downloads the exact AOSP Gitiles archive for `platform/prebuilts/clang/host/linux-x86` commit `42d100b025eb5f4a41781348016c148e9e912cf9` directly on each builder, verifies Android clang build `11368308` / `r510928`, and installs it at `/home/ccheever/expose-build/prebuilts/clang/host/linux-x86/clang-prebuilts-11368308/clang-r510928`.
- 2026-04-29 — Builder 3 then completed the Nothing Clear target-child D3 probe build `bootimg-d6-clear-drm-target-child-hid-001` from `/home/ccheever/projects/expose-codex-llp0120`; the output was copied back to `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-target-child-hid-001/boot.img` and hashed `8ed5ee576a45901dc04cbcc3f5f468dae731fbca80b4c9f1379d44848e44028e`.
- 2026-04-29 — Builder 3 also completed the Clear visibility/post-state probe build `bootimg-d6-clear-drm-visibility-post-hid-011` from `/home/ccheever/projects/expose-codex-llp0120`; the output was copied back to `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-visibility-post-hid-011/boot.img` and hashed `05dd44aa265a611a88dd4ba0396e002151d23586683f3bdf99a7f2e73be7e4de`. This invocation used system Ubuntu clang 18.1.3, so treat it as an operational probe artifact rather than the canonical LLP 0114 cloud-builder smoke baseline.
- 2026-04-29 — Builder 3 completed the Clear focused IN_FORMATS/SDE property probe `bootimg-d6-clear-drm-informats-hid-010` from `/home/ccheever/projects/expose` with canonical Android clang `11368308` / `r510928`; the output was copied back to `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-informats-hid-010/boot.img` and hashed `159a39bb0f3df9b027e2f803454abf918517a75f019eb4fd7a66b0cdbcac4f47`.
- 2026-04-29 — Builder 3 completed the Clear post-commit minimal latch probe `bootimg-d6-clear-drm-postmin-hid-013` from `/home/ccheever/projects/expose-codex-llp0120` with canonical Android clang `11368308` / `r510928`; the output was copied back to `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-postmin-hid-013/boot.img` and hashed `d1721f02741746e25b0e86c85083d787069d0f9d90b30f7b61f5f8acd5d095b4`.
- 2026-04-29 — Builder 3 completed the Clear post-commit SDE debugfs probe `bootimg-d6-clear-drm-postdebugfs-hid-016` (`sha256=e2a0444cd3fa2f3fdced61a316e8cfd2e14b66df251b68aac23815218ed8e2a0`) and the retained-pmsg no-commit debugfs control `bootimg-d6-clear-drm-debugfs-panic-hid-016` (`sha256=64e23acbfdaef8ccbb3b7d20bf45e01f0f21a876321b5a1ce23823480a90ec0d`) with canonical Android clang `11368308` / `r510928`; both were copied back to the Mac for attended Clear runs.
- 2026-04-29 — Replacement Builder 2 activated as Hetzner Robot order `B20260429-3425843-3000550`, server `#2985407`, IPv4 `91.98.185.209`, IPv6 `2a01:4f8:2210:29ec::2`. Rescue ED25519 fingerprint matched the order email; hardware inventory matched the ordered configuration (EPYC 9454P 48C/96T, 251 GiB DDR5, 2 × 1.92 TB Kioxia NVMe; UEFI). Installed Ubuntu 24.04 as `expose-builder-pixel` via `scripts/cloud-builders/bring-up-hetzner-builder-install.sh --execute --reboot`; post-install SSH returned ~3.5 minutes after reboot with the captured installed ED25519 fingerprint, demonstrating the failure mode of the original #2987214 box was not present on this hardware. Provisioned through `scripts/cloud-builders/bring-up-hetzner-builder.sh --format-cache-disk`; ccheever user, `/home/ccheever/expose-build`, NVMe cache mount on `/dev/nvme1n1p1`, ccache (1000G), local sccache, SSH hardening, `fail2ban`, and `nftables` verified end-to-end via both `root` and `ccheever` SSH. `scripts/cloud-builders/common.sh` updated so `--builder 2` resolves to the new IP / server number / rescue fingerprint / 1000G ccache cap.
- 2026-04-29 — Builder 2 staged for both Pixel and Nothing compile lanes. Repo copy synced to `/home/ccheever/projects/expose`; Nothing inputs were copied from Builder 3 (`android-common-6.6-2025-07_r10` source at `3637f4904cf55eb3e7eccb9d747d754a4e199740`, stock boot `sha256=119191c2641ab69d329200b5af3046a03e0d25e85d7b7947ec667fe6ee7377d4`, stock cert `sha256=901e3b8b74caa726c418e6b646ac3fa77fcbcd900975e2acc1693e63abababb8`, vendor modules, seed `.config`, and `abi_symbollist.raw`); canonical Nothing clang `11368308` / `r510928` was staged with `scripts/cloud-builders/stage-nothing-clang-prebuilt.sh`; Pixel CP1A stock `boot.img` (`sha256=5d1d15f641a9e621c82cf76eeacdd5d702447ec0d521629036ff21d4cdf6c580`) and `init_boot.img` (`sha256=65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7`) were staged; Pixel common/GKI checkout was prepared by `scripts/setup-pixel-10-pro-xl-common-kernel-source.sh` and pinned to `android15-6.6-2025-10_r22` / `6eb5b2a8c46b6393ccde67a51f2e2f56277791c6`. Full LLP 0114/0116 smoke builds are still pending.
- 2026-04-29 — Builder 2 completed the Nothing Clear targeted SDE debugfs read artifact `bootimg-d6-clear-drm-debugfs-sde-hid-015` (`sha256=066ee4801c7cfc7787bdd265f07747607abfde33c95f302b7900662a5c17b348`) using canonical Android clang `11368308` / `r510928`; it was copied back to the Mac for the attended Clear run.
- 2026-04-29 — Builder 2 completed the quieter Nothing Clear post-commit SDE debugfs artifact `bootimg-d6-clear-drm-postdebugfs-hid-016` (`sha256=a2f3a8d043c2ffa01edf880754d337ea57d4f464945e2f0935864e28f2c9834b`) using canonical Android clang `11368308` / `r510928`; it was copied back to the Mac for the attended Clear run.
- 2026-04-29 — Builder 2 completed the silver command-DMA post-commit probe `bootimg-d1b-stockkmi-drm-postdebugfs-cmd-dma-acm-016-silver` (`sha256=0e4dcf8bdfd17663a6f9a9ca16119fa0bc84f2e0b91018fd6cc562b6d258042f`) using canonical Android clang `11368308` / `r510928`; it was copied to the Linux host that physically owns silver for the attached-phone run.
- 2026-04-29 — Builder 2 completed the silver posted-start frame-trigger probe `bootimg-d1b-stockkmi-drm-ft-posted-acm-017-silver` (`sha256=e50973c1836e1b9ad970f1099bdfaca7748ba18cfb3886dd83b04f22a8eb1a62`) using canonical Android clang `11368308` / `r510928`; it was copied to the Linux host that physically owns silver for the attached-phone run.
- 2026-04-29 — Builder 2 completed the silver serialized frame-trigger probe `bootimg-d1b-stockkmi-drm-ft-serialize-acm-018-silver` (`sha256=3df32cf3d012dc1ae010666b2743a5e758b914ebb05fdf39a6e1bbd0dbf0cfa7`) using canonical Android clang `11368308` / `r510928`; it was copied to the Linux host that physically owns silver for the attached-phone run.
- 2026-04-29 — Builder 2 completed the silver DSC-enabled connector-property probe `bootimg-d1b-stockkmi-drm-dsc-enabled-acm-019-silver` (`sha256=7398575bc70dfb85ca5b4c454e8740d818fafe166c13716961206ea8d96239d9`) using canonical Android clang `11368308` / `r510928`; it was copied to the Linux host that physically owns silver for the attached-phone run.
- 2026-04-29 — Builder 2 completed the first silver ftrace kickoff probe `bootimg-d1b-stockkmi-drm-ftrace-kickoff-acm-020-silver` (`sha256=a82425e6e42bd4e4f74b63827c75490c0022cc8618aa8b331e4ceca2895aad6d`) using canonical Android clang `11368308` / `r510928`; it was copied to the Linux host that physically owns silver for the attached-phone run.
- 2026-04-29 — All three Hetzner builders enrolled in Tailscale through `scripts/cloud-builders/bring-up-hetzner-builder.sh --tailscale-authkey-file /tmp/expose-tailscale-authkey` after the runbook was tightened to pass `--ssh=false --accept-routes=false`. Builder 1 is `expose-builder-pixel-a.tailb248b0.ts.net` / `100.85.211.16`; Builder 2 is `expose-builder-pixel.tailb248b0.ts.net` / `100.65.137.99`; Builder 3 is `expose-builder-nothing.tailb248b0.ts.net` / `100.84.186.119`. Verified from each builder with `tailscale status --json` reporting `BackendState=Running`, and from `build-machine` with MagicDNS resolution, ICMP ping, and `tailscale ping` to all three builders.
- 2026-04-29 — Builder 1 was brought up to the standard repo path with `/home/ccheever/projects/expose`, Pixel common/GKI source `android15-6.6-2025-10_r22` / `6eb5b2a8c46b6393ccde67a51f2e2f56277791c6`, CP1A stock `boot.img` (`sha256=5d1d15f641a9e621c82cf76eeacdd5d702447ec0d521629036ff21d4cdf6c580`), and project-staged `mkbootimg`/`unpack_bootimg` under `/home/ccheever/expose-build/tools/bin`. The first Pixel validation attempt exposed the missing stock `boot.img`; the second exposed Ubuntu's broken `/usr/bin/mkbootimg`; after staging both inputs/tools, the Pixel current-WIP build-role validation completed with `boot.img` SHA256 `7fbdac76278e015ab539fe44b620ddebf2926178cdb5b488d1beb6edf7313075`. The manifest recorded repo `4013749`, `repo_dirty=yes`, stock input `5d1d15f641a9e621c82cf76eeacdd5d702447ec0d521629036ff21d4cdf6c580`, common head `6eb5b2a8c46b6393ccde67a51f2e2f56277791c6`, native init SHA256 `93bad90fe9145a7faf2e3245aa55523aaba104edc2d63e7b9e1a6fd0585e484c`, and Kleaf boot image SHA256 `cc79ad19894db39d88bd261b0537eb19f058e6d80995b0765d96fa9dc3c9e07b`.
- 2026-04-29 — Current-WIP cloud build validations were run across the fleet. Builder 2 completed the LLP 0116 Pixel common/GKI build-only path with `boot.img` SHA256 `606042e655b5a5b269bc641fa33257d979af998eda957048fbbcb1703bdeb059`, and completed the LLP 0114 Nothing build-only path with `boot.img` SHA256 `1a7f537c805740c58840656fad1af41c3a36e1d0b9e2ebd3b269d5004a88e56b`, replacement kernel SHA256 `580ba7d55d921cac7acc16c3f7cbe7ad90ec1bb58cad2cbb4159fef0aae6a72e`, stock input `119191c2641ab69d329200b5af3046a03e0d25e85d7b7947ec667fe6ee7377d4`, and expected stock-cert X.509 fingerprint `F2:4E:19:40:1D:2E:DC:E0:15:DC:DB:BA:42:64:D6:F3:11:7F:25:0B:1B:6A:D7:8E:86:09:FE:CF:95:0F:43:01`. Builder 3 completed a secondary LLP 0114 Nothing build-only path with `boot.img` SHA256 `cccd74239dabfe1bbd717acbf0c7e830779401fd8b8272773e312af1a58edf19` and replacement kernel SHA256 `f82a5543e7facee5cf2b9e4d3e79c4a5f73135f674e378dd56d7996ba172f87e`. These are not canonical SHA gate passes: all three smoke manifests reported `repo_dirty=yes`, Builders 2 and 3 were still at repo commit `7430238`, and the produced hashes do not match the older LLP 0125 baselines (`38ee142e...` for Pixel and `cf92f3be...` for Nothing). Treat them as build-capability validation until a clean repo baseline is run and accepted.
- 2026-04-29 — Clean smoke-test checkouts were installed on all three builders at `/home/ccheever/projects/expose-clean-main` from an operator-side git bundle for repo commit `775c6e7`; `git status --short` returned zero files on every clean checkout. `scripts/cloud-builders/sync-clean-checkout.sh` now codifies this path, and `scripts/cloud-builders/check-builder-health.sh` reports Tailscale, service, disk, repo, and active-build state across the fleet.
- 2026-04-29 — Role-scoped clean smoke tests passed from repo `775c6e7` with `repo_dirty=no`. Builder 1 passed the Pixel clean smoke with output SHA256 `7fbdac76278e015ab539fe44b620ddebf2926178cdb5b488d1beb6edf7313075`. Builder 2 passed the Pixel clean smoke with output SHA256 `606042e655b5a5b269bc641fa33257d979af998eda957048fbbcb1703bdeb059` and the Nothing clean smoke with output SHA256 `cb5f344fe9505a39f71cf8b71b22b4b4a1d2c3ef76eddbbe043952a8a8faec2e`. Builder 3 passed the Nothing clean smoke with output SHA256 `0089dd1ae59641c67494a145820126517538c4d519ec13f0f02b53259e2228ae`; it ran while another Nothing build was active, so wall-clock timing is not a useful baseline.
- 2026-04-29 — Shared remote sccache is active across the fleet. `scripts/cloud-builders/configure-shared-sccache-redis.sh` installed upstream `sccache 0.14.0` on all three builders, configured Builder 2 (`expose-builder-pixel`, Tailscale `100.65.137.99`) as a password-protected Redis cache host on port `6379`, and installed `/etc/expose-build/sccache.env` on each builder. Redis reports `maxmemory_human:64.00G` and `allkeys-lru`; `nftables` allows `6379/tcp` only on `tailscale0`. Cross-builder smoke `shared_remote_sccache_20260429T112039Z` missed on Builder 1, then hit from Builder 3 with `Cache hits (C/C++) 1`, `Cache misses 0`, and `Cache location redis, name: redis://100.65.137.99:6379, prefix: /expose/`.
