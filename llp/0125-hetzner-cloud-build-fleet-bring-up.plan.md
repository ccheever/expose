# LLP 0125: Hetzner Cloud Build Fleet Bring-Up

**Type:** Plan
**Status:** Draft
**Systems:** Build, Operations
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-28
**Revised:** 2026-04-29
**Related:** LLP 0105, LLP 0114, LLP 0116, LLP 0120, LLP 0127

## Summary

Three Hetzner Server Auction machines were ordered on 2026-04-28 to serve as the cloud kernel builders that LLP 0120 Pre-sprint Action A.1 calls for. They were delivered the same day in the Hetzner Rescue System with the `ccheever@M5MacBookPro` ED25519 public key pre-authorized. The live inventory (server numbers, IPv4/IPv6 addresses, rescue host-key fingerprints, installed-OS host keys, disk inventory, and provisioning state) is recorded separately in [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md); that file is the source of truth and is intentionally not duplicated in this LLP because the repository is private and the inventory is sensitive.

This plan defines the bring-up: the ordered sequence of work that takes each machine from rescue-mode auction box to "the build dispatcher can `ssh expose-builder-<role>` and produce a reproducible Pixel or Nothing kernel artifact." The plan succeeds when the role-scoped builder lanes pass their clean build-only smoke tests:

1. the current LLP 0116 Pixel 10 Pro XL common/GKI reproducibility smoke test on Builders 1 and 2, explicitly understood as a common/GKI comparison artifact rather than proof of production Tensor device-source coverage; and
2. a current LLP 0114 Nothing source-kernel or built-in-initramfs smoke test on Builders 2 and 3 that proves the Qualcomm/Nothing build lane is installed, pinned, and able to emit the standard manifest and boot-image artifacts.

The local Minisforum (separately referred to as `build-machine` / `build-machine-ts` in [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md)) remains the phone-side orchestration host for `fastboot`, `adb`, and evidence capture. Heavy compilation moves to Hetzner. The cloud-builder bring-up splits into a one-shot destructive install step (`installimage`) and an idempotent post-install configure step; the configure step is captured in a runbook script and must be safe to rerun on any provisioned builder. After that the machines are treated as cattle: if one fails, redeploy from the same scripts rather than nursing it back.

The plan deliberately does not invest in a configuration management framework (Ansible/Salt/etc.) at this scale. Three near-identical builders set up over a day or two is below the threshold where a full configuration-management system pays for itself, but the shell scripts still need to be good enough to rebuild any one builder from scratch. To avoid a naming clash with the Minisforum, the cloud-builder scripts live under `scripts/cloud-builders/`, not `scripts/build-machine/`.

## Motivation

LLP 0120 turned the D6 sprint into a bandwidth problem on the build side. Kleaf/Bazel Android kernel builds and repeated `expose-init` rebuilds against both the Nothing source-built kernel (LLP 0114) and the Pixel `init_boot` lane (LLP 0116) are slow enough on a single local box that the sprint's iteration cadence depends on having real cloud throughput. The Minisforum stays close to the phones for `fastboot`/`adb` work; heavy compilation moves to Hetzner.

Three builders is not arbitrary. The active device tracks have different toolchains, sysroots, and ccache working sets, but the current phone fleet is Nothing-heavy. The practical split is now one default Pixel lane plus two Nothing-capable lanes, with Builder 2 serving as the Nothing primary because it is the largest machine. Pixel 10a remains planning-only until a unit is in hand; if it becomes the active bottleneck, the affinity can shift again without renaming installed hosts.

Hetzner Server Auction was chosen over hyperscaler instances because:

- the auction inventory regularly lists 32-core / 64GB-class boxes for ~€85-110/mo with no setup fee, well under the equivalent on-demand cost on AWS/GCP for the build hours we expect;
- Hetzner's network is fast enough that pulling Android kernel sources and pushing artifacts back to the laptop is not a bottleneck;
- the rescue system makes recovery from a bad install trivial - reboot into rescue, reinstall, done.

Cost target: ~EUR260-330/mo across the three boxes, with no object-storage charge while the shared sccache backend is Builder 2 Redis over Tailscale. If the cache later moves to Hetzner Object Storage, expect roughly EUR5/mo more for the bucket. This is well inside the project's tooling budget envelope and an order of magnitude cheaper than the equivalent hyperscaler plan for the same throughput.

## Scope

### In scope

- OS install on each builder from the Hetzner Rescue System.
- Trust handoff from rescue SSH host keys to installed-OS SSH host keys. Rescue host keys are not final host keys; `installimage` is expected to regenerate the installed system's host keys.
- Hostname assignment per the LLP 0120 track-to-builder affinity table.
- A consistent non-root build user, `ccheever`, with fixed home directory `/home/ccheever` and fixed build root `/home/ccheever/expose-build`. Reproducibility tests should run as that user, not under `/root`. A `expose-build` Unix group owns the shared cache and secret paths and includes `ccheever`.
- SSH lockdown: key-only auth, no password logins, root SSH limited to key auth for administrative recovery, and routine build dispatch through the non-root build user.
- Baseline public-SSH log-noise mitigation: `MaxAuthTries 3`, `LoginGraceTime 20s`, `MaxStartups 5:30:10`, `fail2ban` with the SSH jail, and a packet filter (Hetzner Robot's free packet filter or local `nftables`) that drops ingress except 22/tcp and Tailscale UDP.
- Build prerequisites: `build-essential`, Bazel/Kleaf support pulled from the kernel source trees themselves (Kleaf checks in its own pinned `bazel`/`bazelisk` and clang prebuilts; the system package install only needs to satisfy what the source tree's wrappers cannot), `python3`, `git`, Android boot-image tools, and kernel-build dependencies for both the Pixel (LLP 0116) and Qualcomm/Nothing (LLP 0114) toolchains.
- A recorded canonical build-input manifest for the current smoke tests: source refs, toolchain refs, build numbers, expected hashes, stock image inputs, exact scripts/commands, expected manifest fields. Builders must consume this manifest verbatim; new baselines require an explicit manifest update, not silent drift.
- ccache 4+ on a dedicated NVMe-backed cache path, sized to per-builder disk inventory captured during Phase 0.
- sccache configured with a shared remote backend rather than per-machine local disk. The current sprint bootstrap backend is password-protected Redis on Builder 2 over Tailscale, installed by `scripts/cloud-builders/configure-shared-sccache-redis.sh`; a future Hetzner Object Storage S3-compatible bucket remains acceptable if durability across Builder 2 loss becomes more important than setup speed. The credential file is `0640` root-owned and group-readable by `expose-build`. Idempotent reruns preserve the env file unless a new `--sccache-env` or shared-cache setup run explicitly replaces it.
- Tailscale enrollment so each builder is reachable as `expose-builder-<role>` from MagicDNS, with a stable `~/.ssh/config` entry on the laptop and on the Minisforum, and the Tailscale node name pinned to the OS hostname.
- Pinning installed-OS host keys on both the laptop and the Minisforum, with a documented procedure to copy or re-derive the pinned `known_hosts` block on the Minisforum.
- Mirroring the Pixel common/GKI checkout, the future Pixel/Tensor device-source checkout slot once available, and the Nothing source-built-kernel tree onto local NVMe; warming ccache with one cold build per active device track.
- Verifying role-scoped build-only smoke tests: Pixel on Builders 1 and 2, Nothing on Builders 2 and 3, with extra lane tests required only after the corresponding inputs are staged.
- Capturing the bring-up into two scripts under `scripts/cloud-builders/`: a one-shot `bring-up-hetzner-builder-install.sh` (or equivalent `installimage` config) for the destructive install step, and an idempotent `bring-up-hetzner-builder.sh` for post-install configuration. The idempotent script must account for all three machines, including Builder 1.
- A stock-input provenance boundary for cloud builders: the builders may hold the minimum stock boot containers, stock module-signing certificates, and unpacked vendor-ramdisk module files needed for reproducible LLP 0114/0116 build packaging. Those inputs are operational build inputs, not a reverse-engineering corpus, and must stay out of git.

### Out of scope

- Full configuration management framework (Ansible/Salt/etc.). At three boxes this is overhead, not leverage.
- A custom build dispatcher beyond `ssh expose-builder-<role>` plus a small wrapper script. LLP 0120 Pre-sprint Action B.5 (probe-automation harness) is a separate workstream.
- Backups of build state. ccache and sccache are caches - if a builder is lost, the next cold build refills them. Source trees come from Git remotes.
- Release signing, artifact attestation, or persistent builder identity beyond the Tailscale tailnet. These builders do not sign artifacts or hold release credentials in this plan.
- General-purpose public-service hardening. Public IPv4/IPv6 SSH remains a fallback access path, so the machines are not assumed to be private-network-only. They should expose no public service other than SSH, and SSH must be key-only with installed host keys pinned by clients.

## Starting State

As of 2026-04-28, before implementation:

- All three machines are powered on, network-reachable, and booted into the Hetzner Rescue System.
- The `ccheever@M5MacBookPro` ED25519 public key is in `/root/.ssh/authorized_keys` on the rescue system.
- Rescue-system host-key fingerprints have been captured by Hetzner and are recorded in [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md). Those fingerprints identify the rescue session only. They are legitimate for verifying rescue-mode SSH, but they are not the installed operating system's final host keys.
- No OS has been installed yet. No installed-OS host keys exist yet. No hostnames have been set. No services are running beyond rescue-mode SSH.

The bring-up walks each machine forward from this baseline. As of the 2026-04-29 implementation pass, Builder 1 and Builder 3 are provisioned and reboot-verified, while Builder 2 has completed the install step but is unreachable after reboot and needs Hetzner Robot/KVM/rescue recovery. The current per-builder truth is in [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md).

## Build And Trust Contracts

### SSH trust contract

`installimage` regenerates host keys for the installed system. Therefore the plan uses two distinct trust records:

1. **Rescue host keys** from Hetzner, used only to authenticate the rescue session and the install procedure.
2. **Installed-OS host keys** generated by the installed system, captured before final client trust is accepted, then pinned for the public IPs and the final `expose-builder-*` aliases.

A fingerprint is not itself a `known_hosts` line. For each installed builder, record either the full ED25519 public host key or a verified `ssh-keyscan` result plus the matching fingerprint in [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md). The laptop and Minisforum should pin the installed ED25519 host key for both the fallback public IP and the Tailscale/MagicDNS name. Any unexpected key change after pinning is a stop condition.

### Build reproducibility contract

The Pixel smoke test is the current LLP 0116 common/GKI comparison artifact. It proves that a builder can reproduce the known public common/GKI kernel packaging path; it does not close the still-open Pixel/Tensor device-source question recorded in LLP 0116. The older single-host expected Pixel artifact `38ee142ef6b41f0451727d3748b4a517a65bec25333f12d577d3270f1a536218` is superseded for the Hetzner fleet by the role-scoped clean baselines in the canonical smoke-test manifest below. Builder 1 and Builder 2 produce different Pixel hashes even with the same clean repo commit, common/GKI ref, build number, stock input, `CONFIG_INITRAMFS_SOURCE` path, and native init hash, so those hashes are tracked per builder until the remaining host-sensitive Kleaf output difference is deliberately eliminated.

That SHA includes path-sensitive build inputs such as `CONFIG_INITRAMFS_SOURCE`. To make the test meaningful across builders, all builders should run reproducibility tests as `ccheever` with `/home/ccheever/expose-build`. If a different path is intentionally used, the expected hash must be recalculated and recorded as a deliberate new smoke-test baseline rather than silently accepted.

The Nothing smoke test proves the Qualcomm/Nothing lane. It should run the current LLP 0114 source-kernel or built-in-initramfs builder script without phone interaction, verify that the standard `inputs.txt` and `manifest.txt` are emitted, and check the expected source refs, stock image hashes, stock-cert fingerprint, toolchain path, marker fields, and output boot-image shape. Builder 2 is the primary Nothing host because the active phone fleet is Nothing-heavy and Builder 2 has the most CPU, RAM, and disk headroom. Builder 3 is the secondary Nothing host. Builder 1 is the default Pixel lane unless the Nothing stock/kernel inputs are intentionally staged there later.

### Shared sccache backend

The fleet now uses Redis as the shared remote sccache backend for the sprint. Builder 2 (`expose-builder-pixel`, Tailscale `100.65.137.99`) hosts `redis-server` bound only to loopback and its Tailscale IPv4 address, with `maxmemory 64gb`, `allkeys-lru`, and a password stored outside git in `/etc/expose-build/sccache.env` on each builder. `nftables` permits `6379/tcp` only on `tailscale0`, so Redis is not exposed on public IPv4/IPv6. LLP 0127 is the operational guide for this shared cache.

The builders use upstream `sccache 0.14.0` from Mozilla's release tarball instead of Ubuntu's `sccache 0.7.7` package because the Ubuntu package started only a local-disk backend in validation even when Redis or S3 environment variables were present. The runbook installs `/usr/local/bin/sccache`, points `expose-sccache.service` there, and exports the Redis backend through `/etc/expose-build/sccache.env`. A same-path smoke on 2026-04-29 missed on Builder 1 and then hit from Builder 3, proving cross-builder reuse through Redis.

### Stock input boundary

The original instinct was to keep proprietary vendor blobs off the cloud builders entirely. That is too strict for this plan: the LLP 0114 Nothing build path already needs stock boot containers, the extracted stock module-signing certificate, and sometimes unpacked vendor-ramdisk module files to reproduce the same boot-image packaging shape the phone accepts. Pretending those inputs are absent would either make the Nothing smoke test toothless or push operators into undocumented local copies.

The relaxed boundary is:

- Allowed on cloud builders: stock boot/init_boot/vendor_boot containers, stock module-signing public certificates, unpacked vendor-ramdisk modules, and stock-image metadata required by the canonical smoke-test manifest.
- Required handling: store these under `/home/ccheever/expose-build/firmware/...`, record original source paths and SHA256 values in the canonical manifest or [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md), and keep them out of git.
- Not allowed on cloud builders under this LLP: Ghidra/IDA-style analysis projects, decompiled source, protocol notes derived from blob analysis, prompt logs containing proprietary material, or any LLP 0118 vendor-blob reverse-engineering workflow. Those remain separate from the build fleet until a later LLP deliberately moves them.

### Canonical smoke-test manifest

This LLP carries the current manifest so the smoke tests are not implicit operator lore. If any value changes, update this section first and treat the change as a new baseline.

Common invariants:

- Run as user: `ccheever`
- Build root: `/home/ccheever/expose-build`
- Clean smoke-test repo path: `/home/ccheever/projects/expose-clean-main`
- Live working repo path: `/home/ccheever/projects/expose`
- Clean repo sync: `scripts/cloud-builders/sync-clean-checkout.sh --all --ref <ref>` from an operator laptop; this uses a local git bundle and does not require builder-side GitHub credentials.
- Artifact roots: `/home/ccheever/expose-build/firmware/...` and `/home/ccheever/expose-build/probes/...`

Pixel common/GKI smoke test:

- Builder script: `scripts/build-pixel-10-pro-xl-builtin-initramfs-boot-probe.sh`
- Source branch/ref: `common-android15-6.6-2025-10` at tag `android15-6.6-2025-10_r22` / commit `6eb5b2a8c46b6393ccde67a51f2e2f56277791c6`
- Build number: `14739656`
- Stock input family: Pixel 10 Pro XL `CP1A.260405.005`
- Output path: `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/pixel10xl-common-gki-builtin-initramfs-001/boot.img`
- Clean baseline repo: `775c6e763b4639bafcd59c35a2d1f651413a0ab0` with `repo_dirty=no`
- Required native init SHA256: `93bad90fe9145a7faf2e3245aa55523aaba104edc2d63e7b9e1a6fd0585e484c`
- Expected Builder 1 output SHA256: `7fbdac76278e015ab539fe44b620ddebf2926178cdb5b488d1beb6edf7313075`
- Expected Builder 2 output SHA256: `606042e655b5a5b269bc641fa33257d979af998eda957048fbbcb1703bdeb059`
- Builder 3 Pixel status: not staged; Builder 3 is the secondary Nothing host.

Nothing built-in-initramfs smoke test:

- Builder script: `scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh`
- Label: `bootimg-builtin-native-initramfs-001-silver`
- Probe tag: `builtin-native-initramfs-001`
- Stock boot container: `/home/ccheever/expose-build/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/image-boot/boot.img`
- Stock boot container SHA256: `119191c2641ab69d329200b5af3046a03e0d25e85d7b7947ec667fe6ee7377d4`
- Kernel base: `/home/ccheever/expose-build/kernel/android-common-6.6-2025-07_r10`
- Kernel commit: `3637f4904cf55eb3e7eccb9d747d754a4e199740`
- Clang prebuilt: `/home/ccheever/expose-build/prebuilts/clang/host/linux-x86/clang-prebuilts-11368308/clang-r510928`
- Stock module-signing cert: `/home/ccheever/expose-build/firmware/nothing-4a-pro/module-signing-certs/from-stock-kernel/cert-00-020a9b00.pem`
- Expected cert X.509 SHA256 fingerprint: `F2:4E:19:40:1D:2E:DC:E0:15:DC:DB:BA:42:64:D6:F3:11:7F:25:0B:1B:6A:D7:8E:86:09:FE:CF:95:0F:43:01`
- Expected output path: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-initramfs-001-silver/boot.img`
- Clean baseline repo: `775c6e763b4639bafcd59c35a2d1f651413a0ab0` with `repo_dirty=no`
- Expected Builder 2 output SHA256: `cb5f344fe9505a39f71cf8b71b22b4b4a1d2c3ef76eddbbe043952a8a8faec2e`
- Expected Builder 3 output SHA256: `0089dd1ae59641c67494a145820126517538c4d519ec13f0f02b53259e2228ae`
- Builder 1 Nothing status: not staged; Builder 1 is a Pixel auxiliary host.
- Required emitted files: `inputs.txt`, `manifest.txt`, `boot.img`, `boot.img.sha256`, and `native-init/expose-init`
- Required manifest fields: `stock_input_sha256`, `kernel_source_commit`, `system_trusted_keys_x509_sha256`, `boot_cmdline_append`, `output_boot_image_sha256`, and nonempty built-in-initramfs manifest fields.

## Bring-Up Sequence

The work splits into per-builder steps that must run on each box and shared steps that only run once. Run the shared steps first so the per-builder script can pull from a known-good state.

### Phase 0: Shared Setup (do once)

1. **Verify rescue access without treating rescue keys as final.** Connect to each rescue system using a temporary alias such as `hetzner-builder-1-rescue`, verify the prompt or `ssh-keyscan` result against the rescue fingerprints in [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md), and keep those entries separate from the future `expose-builder-*` aliases.
2. **Capture per-builder disk inventory.** From each rescue session, run `lsblk -o NAME,SIZE,ROTA,MODEL`, `df -h`, and `nvme list` (where supported), and record results in [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md). Use this to decide per-builder partition layout - in particular, whether `/var/cache/expose-build` lives on a second NVMe drive (preferred when present) or on a partition of the only drive, and what `CCACHE_MAXSIZE` each builder can sustain alongside Pixel common/GKI, Tensor device-source slot, and Nothing source-built-kernel checkouts plus per-build Bazel out trees that can each reach 50-150 GB.
3. **Reserve final SSH aliases.** Add three `~/.ssh/config` entries - `expose-builder-pixel`, `expose-builder-pixel-a`, `expose-builder-nothing` - but do not pin them to rescue host keys and do not use them for rescue sessions. Use temporary rescue aliases for rescue-mode SSH. After install, the final aliases get pinned installed host keys and later switch to Tailscale MagicDNS.
4. **Provision the shared sccache backend.** Current default: run `scripts/cloud-builders/configure-shared-sccache-redis.sh` to install upstream `sccache`, configure Builder 2 as the Redis cache host over Tailscale, and install `/etc/expose-build/sccache.env` on all builders. Future S3 option: create one Hetzner Object Storage bucket shared by all builders, generate one access key/secret pair, and install an S3-shaped env file instead. Do not put credentials in the repo.
5. **Define secret injection.** The bring-up script reads sccache credentials from a caller-supplied local env file, and future work may add `1Password` / `op` integration. It installs `/etc/expose-build/sccache.env` with mode `0640`, owned `root:expose-build`. The build user `ccheever` is added to the `expose-build` group in Phase 1 and reads the file via group permission; root retains write. The sccache server runs as `ccheever` under a systemd service that sources this file at startup. Restart the sccache server after changing these values because server-side config is read at startup.
6. **Validate the canonical build input manifest.** Before the first cloud build, check the `Canonical smoke-test manifest` section above against the current repo and local stock-input archive. The Phase 2 idempotent configure script must consume this manifest verbatim; any new baseline is a documented manifest revision, not an "equivalent" alternative.

### Phase 1: First Builder (do one, validate, then duplicate)

Pick one machine after Phase 0 inventory rather than by server number. Prefer the highest-core box for the most build-bound track, but if that machine hits a boot or rescue blocker, validate the runbook on a reachable smaller box and return to the blocked machine through Hetzner Robot/KVM/rescue. The point is to surface every gotcha before treating the script as fleet-wide automation.

1. **Boot the installer from rescue.** Run `installimage`, choose Ubuntu 24.04 LTS, set the target hostname to the affinity-table value from [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md), and keep the OS install limited to the chosen root disk. The dedicated `/var/cache/expose-build` disk is intentionally left for the post-install script because NVMe device names can change between rescue and the installed OS.
2. **Carry the ED25519 login key forward.** The Hetzner installer normally copies `/root/.ssh/authorized_keys` from rescue into the new install. Verify the key is present in the target filesystem before rebooting.
3. **Capture installed host keys after first boot.** Ubuntu 24.04 may generate SSH host keys during install or first boot, so rescue-mode host keys are not the trust root. Primary no-KVM procedure: boot the installed OS once, do not accept it as trusted, then reboot into the Rescue System, verify the rescue host key again, mount the installed root, read `/etc/ssh/ssh_host_ed25519_key.pub`, and record the full public key plus fingerprint in [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md). If Hetzner console/KVM access is available, it can replace the rescue reboot: run `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub` on the console and compare it with the candidate key from the network. A one-shot SSH connection may be used only to collect a candidate key; it is not authority until the same key is independently confirmed through rescue or console.
4. **Pin the installed key.** Update `known_hosts` on the laptop with the installed ED25519 host key for the public IP and the final builder alias. A mismatch from this point forward aborts the session.
5. **Create the build user, group, and fixed paths.** Create the `expose-build` Unix group. Create `ccheever` with primary group `ccheever` and supplementary membership in `expose-build`. Install the same ED25519 public key in `/home/ccheever/.ssh/authorized_keys`. Create `/home/ccheever/expose-build` owned `ccheever:ccheever`. Set `/var/cache/expose-build` group-owned by `expose-build` with mode `2775` (setgid so new files inherit the group). Install `/etc/expose-build/sccache.env` with mode `0640`, owned `root:expose-build`, populated from Phase 0 step 5; verify `ccheever` can read it via group permission.
6. **Lock down SSH and add baseline log-noise mitigation.** Set `PasswordAuthentication no`, `PermitRootLogin prohibit-password`, `MaxAuthTries 3`, `LoginGraceTime 20s`, `MaxStartups 5:30:10`, and restrict accepted user-key algorithms to ED25519 if that remains compatible with the client keys in use. Install `fail2ban` with the SSH jail enabled and a long ban time. Configure a packet filter: prefer Hetzner Robot's free packet filter to drop new public ingress except 22/tcp and the Tailscale UDP port, while preserving loopback, established/related traffic, ICMP needed for basic diagnostics, and all outbound package, Git, S3, and Tailscale traffic. If using local `nftables`, make those allow rules explicit before the default drop. Reload `sshd`, verify both root admin access and `ccheever` build-user access from the laptop, then drop the rescue session.
7. **Install build prereqs.** Install `build-essential`, `python3`, `git`, and kernel-build dependencies (`bc`, `bison`, `flex`, `libssl-dev`, `libelf-dev`, `cpio`, `kmod`, `rsync`, `zip`, Android boot-image tooling). Bazel/Kleaf is pulled from the kernel source trees themselves once cloned in step 12 - the source tree's checked-in `bazelisk` and clang prebuilts pin the toolchain version; the system package install only needs to satisfy what those wrappers cannot.
8. **Install and configure ccache 4+.** Configure `CCACHE_DIR=/var/cache/expose-build/ccache`, set `CCACHE_MAXSIZE` from Phase 0 step 2's per-builder disk budget (default 200 GB when disk allows), `CCACHE_COMPRESS=1`, and stable compiler wrappers only where the underlying build system supports them. Verify with one trivial cached compile and record `ccache --version` plus `ccache -s`.
9. **Install and configure sccache.** Install upstream `sccache 0.14.0` at `/usr/local/bin/sccache`. Run it as `ccheever` under the `expose-sccache` systemd service with `SupplementaryGroups=expose-build`, loading `/etc/expose-build/sccache.env` at startup. Start the server, verify `sccache -s` reports the shared backend (`redis` today, S3 if later swapped), and run one trivial cached compile. If sccache does not help the kernel path, leave it available for general C/C++ work but keep ccache as the primary local kernel-build cache.
10. **Install Tailscale.** Run `tailscale up --hostname="$(hostname)"` so the Tailscale node name follows the OS hostname set in step 1. Authenticate against the Expose tailnet. Verify MagicDNS by pinging the Minisforum from the builder and the builder from the laptop.
11. **Switch final SSH aliases to MagicDNS and propagate to the Minisforum.** After Tailscale works and the installed host key is pinned, update the laptop's `~/.ssh/config` so `Host expose-builder-*` uses `User ccheever` by default and resolves through Tailscale MagicDNS, with the public IP kept as the documented fallback. Then propagate to the Minisforum: copy the relevant `known_hosts` lines and `ssh_config` block from the laptop to the Minisforum, or run `ssh-keyscan` on the Minisforum and verify each result against the fingerprints recorded in [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md) before pinning. Verify the Minisforum can `ssh expose-builder-pixel true` without prompts and without key-mismatch warnings.
12. **Mirror kernel source trees.** Clone or sync the Pixel common/GKI checkout needed for the current LLP 0116 smoke test, reserve the Tensor/device-source checkout slot separately for when LLP 0116 resolves that source question, and clone the Nothing source-built-kernel tree and stock inputs needed by LLP 0114. Keep source paths stable under `/home/ccheever/expose-build`; do not symlink across mountpoints in a way that changes compiler-visible paths.
13. **Run the Pixel common/GKI smoke test.** Execute the LLP 0116 Pixel common/GKI build recipe as `ccheever` from `/home/ccheever/projects/expose-clean-main` and verify the produced artifact against the per-builder baseline in this LLP. Expect a cold build of roughly 30-90 minutes on a 32-core auction box with empty ccache and sccache; do not assume the build has hung inside that window. If the SHA does not match, first check repo cleanliness, path stability, build number, source refs, stock image inputs, and toolchain wrapper behavior before accepting any new hash.
14. **Run the Nothing build smoke test.** Execute the canonical Nothing recipe captured in Phase 0 step 6 as `ccheever` from `/home/ccheever/projects/expose-clean-main`. Verify the expected manifest fields, stock-cert fingerprint, source refs, toolchain path, output artifact set, and any canonical hash baseline recorded in the manifest. Expect a cold build comparable in order of magnitude to the Pixel smoke test (Qualcomm/Nothing source-built kernel + built-in initramfs). No phone-side `fastboot` or `adb` operation is part of this smoke test.
15. **Record post-install state.** Update [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md) with the installed hostname, OS version, installed host-key fingerprint, Tailscale node identity, cache paths, toolchain pins, smoke-test timestamps, and any deliberate deviations from the canonical input manifest.

### Phase 2: Capture And Prove The Runbook

Before bringing up Builders 2 and 3, lift the Phase 1 sequence into the repo. The bring-up splits cleanly into two scripts because the install step is destructive and cannot be made idempotent end-to-end:

- **`scripts/cloud-builders/bring-up-hetzner-builder-install.sh`** (or an equivalent `installimage` config snippet): the destructive install step. Run once per machine. Parameterized by builder number, hostname, partition layout from Phase 0 step 2, and authorized key. Not idempotent; re-running wipes the disk.
- **`scripts/cloud-builders/bring-up-hetzner-builder.sh`**: the post-install configuration (Phase 1 steps 4-15 plus any cleanup). Idempotent. Re-running on an already-configured builder must be a no-op apart from sccache restart and a re-verification pass. This is the canonical record of "what makes a builder a builder."

Builder 1 must not remain a hand-configured snowflake. Once the configure script exists, run it idempotently on Builder 1 and confirm it makes no changes; alternatively, run a drift audit emitted by the configure script that compares installed packages, users and group membership, mountpoints, cache config, sccache config and credential file mode/ownership, source checkout refs, toolchain pins, Tailscale identity, and smoke-test outputs against the canonical manifest. Any manual-only step must be added to the configure script or explicitly documented as an operator precondition.

### Phase 3: Builders 2 and 3 (do in parallel)

Run `bring-up-hetzner-builder-install.sh` followed by `bring-up-hetzner-builder.sh` against the remaining builders using the affinity in [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md). The 2026-04-29 inventory now treats Builder 2, the 96-thread EPYC AX162-R, as the Nothing-primary worker while preserving its installed hostname `expose-builder-pixel`; the generated operator SSH alias `expose-builder-nothing-primary` points there. Builder 3 remains `expose-builder-nothing` and is the secondary Nothing worker, while Builder 1 (`expose-builder-pixel-a`) is the default Pixel lane. Runs can proceed in parallel when the machines are reachable; they share the sccache backend and do not contend for any other resource.

Each Phase 3 builder must independently pass the smoke tests for the lanes staged on that builder before it counts as sprint-ready. Do not rely on "it worked on Builder 1, so it'll work here" - the auction-server hardware is heterogeneous and one of the boxes may have a quirk that surfaces only in the kernel build. Stage the other lane's stock/source inputs before expecting a builder to pass that lane.

## Done Criteria

The plan is done when all of the following hold:

1. All three builders are reachable via Tailscale MagicDNS as `expose-builder-pixel`, `expose-builder-pixel-a`, and `expose-builder-nothing`. As of 2026-04-29 this is true from `build-machine` and this Mac; this Mac's managed SSH aliases use MagicDNS through `scripts/cloud-builders/install-operator-ssh-access.sh --all --host-mode tailscale`.
2. Rescue host keys and installed-OS host keys are recorded separately in [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md), and the laptop and Minisforum pin the installed ED25519 host keys for both Tailscale aliases and fallback public IPs.
3. SSH key-only auth is enforced on every box; password auth is disabled; routine build dispatch works as the non-root `ccheever` user.
4. Every builder has the fixed build root `/home/ccheever/expose-build` and the dedicated cache path `/var/cache/expose-build`.
5. ccache and sccache are operational on every box and a trivial test compile shows cache hits on a re-run.
6. Builders 1 and 2 have reproduced their LLP 0116 Pixel common/GKI smoke-test artifact SHA at least once from a clean repo baseline, or the plan has recorded a deliberate new baseline with the reason the old path-sensitive hash cannot apply.
7. Builders 2 and 3 have passed the LLP 0114 Nothing build-only smoke test from a clean repo baseline and emitted the expected manifest/artifact shape from the current source-built-kernel or built-in-initramfs builder.
8. `scripts/cloud-builders/bring-up-hetzner-builder-install.sh` and `scripts/cloud-builders/bring-up-hetzner-builder.sh` exist, are committed, and the idempotent configure script has either been run cleanly (no changes) on all three builders or produced a passing drift audit for any builder that was initially configured by hand.
9. The `expose-build` Unix group exists on every builder, `ccheever` is a member, `/etc/expose-build/sccache.env` is mode `0640` owned `root:expose-build`, and `ccheever` can read it without `sudo`.
10. `MaxAuthTries`, `LoginGraceTime`, `MaxStartups`, and `fail2ban` SSH-jail settings from the Phase 1 step 6 baseline are applied on every builder, and a packet filter (Robot or local `nftables`) drops new public ingress except 22/tcp and Tailscale UDP while preserving loopback, established/related traffic, needed ICMP diagnostics, and outbound package/Git/S3/Tailscale traffic.
11. [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md) is updated to reflect the post-install state: hostnames, OS version, installed host keys, Tailscale node IDs, build-user details, cache paths, toolchain pins, per-builder disk inventory, and the date each smoke test passed for each builder.
12. The build dispatcher on the laptop and the Minisforum can submit a Pixel or Nothing kernel build to any of the three builders with a single `ssh expose-builder-<role> <command>` invocation and without the laptop doing compilation work.

## Risks And Mitigations

- **SSH trust confusion during install.** Rescue host keys and installed host keys are different. Mitigation: keep rescue aliases separate, capture installed ED25519 host keys from the target filesystem or console path before accepting final SSH trust, and record both sets in [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md).
- **Auction hardware variance.** Two boxes from the same auction listing can have different CPU generations, NVMe vendors, or RAM speeds. Mitigation: run every staged lane's smoke test on the builder assigned to that lane. If one box is meaningfully slower, route the most build-bound track to the fastest box rather than fighting the variance.
- **Path-sensitive reproducibility drift.** Pixel/Kleaf artifacts can include absolute staged paths such as `CONFIG_INITRAMFS_SOURCE`. Mitigation: standardize the build user and build root across all builders, and treat any new SHA baseline as a documented input change rather than an incidental success.
- **Toolchain drift.** A Bazel point release or clang prebuilt change between Builder 1 and Builder 2 setup could silently change build outputs. Mitigation: pin exact versions in the Phase 0 manifest and Phase 2 script, then capture the pinned versions in [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md) once Builder 1 is green.
- **Nothing lane omitted by accident.** A Pixel-only smoke test would not prove Qualcomm/Nothing readiness. Mitigation: Done Criteria require the LLP 0114 build-only smoke test on Builder 2, the Nothing-primary host, and on Builder 3, the secondary Nothing host.
- **Stock input sprawl.** Relaxing the vendor-input boundary could turn the build fleet into an untracked blob-analysis workspace. Mitigation: this LLP allows only the stock inputs named in the canonical smoke-test manifest, stores them outside git under `/home/ccheever/expose-build/firmware`, records hashes, and keeps LLP 0118 reverse-engineering artifacts off the cloud builders.
- **sccache regression.** sccache occasionally misses on Bazel/Kleaf builds because of how Kleaf wraps clang. Mitigation: ccache is the primary cache; sccache is the cross-builder layer. If sccache turns out to be useless for the kernel path, leave it for general C/C++ work and stop investing in it for kernel builds.
- **Public SSH exposure and bot noise.** Public IPv4/IPv6 SSH fallback remains useful for recovery but is not private. Mitigation: expose no public service except SSH, enforce key-only login, disable password auth, keep installed host keys pinned, and apply the Phase 1 step 6 baseline (`MaxAuthTries`, `LoginGraceTime`, `MaxStartups`, `fail2ban`, packet filter with loopback/established/outbound allowances) to keep the log noise and CPU cost of bot traffic bounded.
- **Disk pressure on a single-NVMe builder.** A 32-core / 64GB-class auction box may ship with a single 512 GB NVMe. Pixel common/GKI + reserved Tensor device-source slot + Nothing source-built-kernel checkouts plus per-build Bazel out trees (50-150 GB each) plus 200 GB ccache can exceed that. Mitigation: Phase 0 step 2 captures per-builder disk inventory, partition layout adapts in Phase 1 step 1, and `CCACHE_MAXSIZE` adapts in Phase 1 step 8. Route the Tensor slot to whichever builder has the most disk headroom once that lane opens.
- **NVMe enumeration drift between rescue and installed OS.** Device names such as `/dev/nvme0n1` and `/dev/nvme1n1` can swap after reboot. Mitigation: the destructive install script only touches the explicit rescue root disk, while the idempotent post-install script defaults to `--cache-disk auto` and resolves the non-root NVMe from the installed OS before any formatting.
- **Bring-up-script idempotence is partial.** `installimage` is destructive; only the post-install configure script can be idempotent. Mitigation: the bring-up is split into a one-shot install script and an idempotent configure script (Phase 2). The drift audit covers the steady-state surface, not the install step.
- **Tailscale outage.** If Tailscale's coordination plane is down, MagicDNS stops resolving but existing sessions persist. Mitigation: the pinned public IP entries in [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md) are a fallback access path. Do not let those drift out of sync.
- **A builder is lost or replaced.** Hetzner auction boxes can be reclaimed if billing lapses; one could also fail. Mitigation: the bring-up scripts are the recovery procedure. Replacement is a one-day operation, not a multi-day rebuild. Cache state is rebuildable.
- **Naming confusion with the local Minisforum.** The Minisforum is also called `build-machine` per [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md). Mitigation: the cloud-builder scripts live under `scripts/cloud-builders/` (not `scripts/build-machine/`) so paths in this plan and in repo tooling stay distinct from anything that runs on the Minisforum.
- **Sensitive inventory leak.** [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md) carries IPs and host-key fingerprints. The repo is private, but a future open-sourcing pass would expose it. Mitigation: keep the file marked as sensitive and, if the repo is ever made public, move it out before the publish step rather than scrubbing in place.

## Open Questions

- **Should the third builder stay on the Nothing track once Pixel 10a arrives?** The current affinity gives Nothing the EPYC primary and Builder 3 as secondary capacity because there are multiple active Nothing phones. Revisit if Pixel 10a becomes the active bottleneck.
- **Do we want a fourth (warm spare) builder?** Three builders now gives one Pixel lane plus two Nothing-capable lanes, with no spare if one machine fails or Pixel 10a becomes active. A fourth builder would absorb a single-box failure without slowing the sprint. The tradeoff is ~€85-110/mo for capacity that may go unused. Defer the decision until at least one of the three builders has been in production use for a week.
- **Should the Redis sccache backend graduate to Hetzner Object Storage?** Current sprint answer: use Builder 2 Redis over Tailscale because it required no unavailable object-storage credentials and cross-builder hits are proven. Revisit Hetzner Object Storage if cache durability across Builder 2 loss/reboot or Redis memory pressure becomes a real issue.
- **Should root SSH remain enabled after the fleet is stable?** Root key auth is useful during initial Hetzner recovery, but steady-state operation could move to `ccheever` plus `sudo` and keep root login disabled. Decide after the first replacement drill.
- **When does this LLP graduate from `Draft` to `Active`?** Most clauses (fixed user `ccheever`, fixed build root `/home/ccheever/expose-build`, role-scoped SHA gates, the scripts under `scripts/cloud-builders/`) are already load-bearing for reproducibility. Plan to promote to `Active` once the configure script's idempotent rerun or drift audit is closed across the fleet and the Nothing-primary alias is installed on operator workstations.

## Tracking

- **Operational log:** see [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md) "Operational log" section. Record OS install completion, installed host-key capture, smoke-test pass dates, and any operational issues there rather than in this LLP.
- **Cost:** ~€260-330/mo all-in for the builders. Shared sccache currently uses Builder 2 Redis over Tailscale, so there is no object-storage charge unless the backend later moves to S3. Reconcile against the Hetzner Robot invoices monthly.
- **Sprint dependency:** LLP 0120 Pre-sprint Action A.1 is satisfied when the Done Criteria above are met. Until then, the D6 sprint runs at single-builder cadence.
