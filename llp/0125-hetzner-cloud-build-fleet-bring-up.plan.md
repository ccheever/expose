# LLP 0125: Hetzner Cloud Build Fleet Bring-Up

**Type:** Plan
**Status:** Draft
**Systems:** Build, Operations
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-28
**Revised:** 2026-04-29
**Related:** LLP 0105, LLP 0114, LLP 0116, LLP 0120

## Summary

Three Hetzner Server Auction machines were ordered on 2026-04-28 to serve as the cloud kernel builders that LLP 0120 Pre-sprint Action A.1 calls for. They were delivered the same day, are currently sitting in the Hetzner Rescue System, and have the `ccheever@M5MacBookPro` ED25519 public key pre-authorized. The live inventory (server numbers, IPv4/IPv6 addresses, rescue host-key fingerprints, and installed-OS host keys once generated) is recorded separately in [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md); that file is the source of truth and is intentionally not duplicated in this LLP because the repository is private and the inventory is sensitive.

This plan defines the bring-up: the ordered sequence of work that takes each machine from rescue-mode auction box to "the build dispatcher can `ssh expose-builder-<role>` and produce a reproducible Pixel or Nothing kernel artifact." The plan succeeds when all three builders pass two build-only smoke tests:

1. the current LLP 0116 Pixel 10 Pro XL common/GKI reproducibility smoke test, explicitly understood as a common/GKI comparison artifact rather than proof of production Tensor device-source coverage; and
2. a current LLP 0114 Nothing source-kernel or built-in-initramfs smoke test that proves the Qualcomm/Nothing build lane is installed, pinned, and able to emit the standard manifest and boot-image artifacts.

The local Minisforum remains the phone-side orchestration host for `fastboot`, `adb`, and evidence capture. Heavy compilation moves to Hetzner. Each builder is configured once, the configuration is captured in an idempotent runbook script, and the final state is verified on all three machines. After that the machines are treated as cattle - if one fails, redeploy from the same runbook rather than nursing it back.

The plan deliberately does not invest in a configuration management framework (Ansible/Salt/etc.) at this scale. Three near-identical builders set up over a day or two is below the threshold where a full configuration-management system pays for itself, but the shell runbook still needs to be good enough to rebuild any one builder from scratch.

## Motivation

LLP 0120 turned the D6 sprint into a bandwidth problem on the build side. Kleaf/Bazel Android kernel builds and repeated `expose-init` rebuilds against both the Nothing source-built kernel (LLP 0114) and the Pixel `init_boot` lane (LLP 0116) are slow enough on a single local box that the sprint's iteration cadence depends on having real cloud throughput. The Minisforum stays close to the phones for `fastboot`/`adb` work; heavy compilation moves to Hetzner.

Three builders is not arbitrary. The active device tracks - Pixel 10 Pro XL pair, Pixel 10a (when it lands), Nothing 4a Pro fleet - have different toolchains, sysroots, and ccache working sets. Sharing one builder serializes them; three builders lets each track keep a warm ccache and a checked-out source tree without thrashing.

Hetzner Server Auction was chosen over hyperscaler instances because:

- the auction inventory regularly lists 32-core / 64GB-class boxes for ~€85-110/mo with no setup fee, well under the equivalent on-demand cost on AWS/GCP for the build hours we expect;
- Hetzner's network is fast enough that pulling Android kernel sources and pushing artifacts back to the laptop is not a bottleneck;
- the rescue system makes recovery from a bad install trivial - reboot into rescue, reinstall, done.

Cost target: ~€260-330/mo across the three boxes plus ~€5/mo for the sccache S3 bucket. This is well inside the project's tooling budget envelope and an order of magnitude cheaper than the equivalent hyperscaler plan for the same throughput.

## Scope

### In scope

- OS install on each builder from the Hetzner Rescue System.
- Trust handoff from rescue SSH host keys to installed-OS SSH host keys. Rescue host keys are not final host keys; `installimage` is expected to regenerate the installed system's host keys.
- Hostname assignment per the LLP 0120 track-to-builder affinity table.
- A consistent non-root build user, `ccheever`, with fixed home directory `/home/ccheever` and fixed build root `/home/ccheever/expose-build`. Reproducibility tests should run as that user, not under `/root`.
- SSH lockdown: key-only auth, no password logins, root SSH limited to key auth for administrative recovery, and routine build dispatch through the non-root build user.
- Build prerequisites: `build-essential`, Bazel/Kleaf support matched to the current Pixel common/GKI path, `python3`, `git`, Android boot-image tools, and kernel-build dependencies for both the Pixel (LLP 0116) and Qualcomm/Nothing (LLP 0114) toolchains.
- A recorded build-input manifest for the current smoke tests: source refs, toolchain refs, build numbers, expected hashes or expected manifest fields, stock image inputs, and exact scripts/commands.
- ccache 4+ on a dedicated NVMe-backed cache path.
- sccache configured against a Hetzner Object Storage S3-compatible bucket, with credentials stored outside the repo and installed on each builder through an explicit secret-injection step.
- Tailscale enrollment so each builder is reachable as `expose-builder-<role>` from MagicDNS, with a stable `~/.ssh/config` entry on the laptop and on the Minisforum.
- Mirroring the Pixel common/GKI checkout, the future Pixel/Tensor device-source checkout slot once available, and the Nothing source-built-kernel tree onto local NVMe; warming ccache with one cold build per active device track.
- Verifying both the Pixel and Nothing build-only smoke tests on every builder.
- Capturing the manual first-builder procedure into `scripts/build-machine/bring-up-hetzner-builder.sh` and proving that the script accounts for all three machines, including Builder 1.

### Out of scope

- Full configuration management framework (Ansible/Salt/etc.). At three boxes this is overhead, not leverage.
- A custom build dispatcher beyond `ssh expose-builder-<role>` plus a small wrapper script. LLP 0120 Pre-sprint Action B.5 (probe-automation harness) is a separate workstream.
- Backups of build state. ccache and sccache are caches - if a builder is lost, the next cold build refills them. Source trees come from Git remotes.
- Release signing, artifact attestation, or persistent builder identity beyond the Tailscale tailnet. These builders do not sign artifacts or hold release credentials in this plan.
- General-purpose public-service hardening. Public IPv4/IPv6 SSH remains a fallback access path, so the machines are not assumed to be private-network-only. They should expose no public service other than SSH, and SSH must be key-only with installed host keys pinned by clients.

## Starting State

As of 2026-04-28:

- All three machines are powered on, network-reachable, and booted into the Hetzner Rescue System.
- The `ccheever@M5MacBookPro` ED25519 public key is in `/root/.ssh/authorized_keys` on the rescue system.
- Rescue-system host-key fingerprints have been captured by Hetzner and are recorded in [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md). Those fingerprints identify the rescue session only. They are legitimate for verifying rescue-mode SSH, but they are not the installed operating system's final host keys.
- No OS has been installed yet. No installed-OS host keys exist yet. No hostnames have been set. No services are running beyond rescue-mode SSH.

The bring-up walks each machine forward from this baseline.

## Build And Trust Contracts

### SSH trust contract

`installimage` regenerates host keys for the installed system. Therefore the plan uses two distinct trust records:

1. **Rescue host keys** from Hetzner, used only to authenticate the rescue session and the install procedure.
2. **Installed-OS host keys** generated by the installed system, captured before final client trust is accepted, then pinned for the public IPs and the final `expose-builder-*` aliases.

A fingerprint is not itself a `known_hosts` line. For each installed builder, record either the full ED25519 public host key or a verified `ssh-keyscan` result plus the matching fingerprint in [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md). The laptop and Minisforum should pin the installed ED25519 host key for both the fallback public IP and the Tailscale/MagicDNS name. Any unexpected key change after pinning is a stop condition.

### Build reproducibility contract

The Pixel smoke test is the current LLP 0116 common/GKI comparison artifact. It proves that a builder can reproduce the known public common/GKI kernel packaging path; it does not close the still-open Pixel/Tensor device-source question recorded in LLP 0116. The current expected Pixel artifact is the `pixel10xl-common-gki-builtin-initramfs-001/boot.img` SHA256 `38ee142ef6b41f0451727d3748b4a517a65bec25333f12d577d3270f1a536218`, built with the exact source ref, `BUILD_NUMBER=14739656`, stock `CP1A.260405.005` inputs, and staged paths recorded by LLP 0116.

That SHA includes path-sensitive build inputs such as `CONFIG_INITRAMFS_SOURCE`. To make the test meaningful across builders, all builders should run reproducibility tests as `ccheever` with `/home/ccheever/expose-build`. If a different path is intentionally used, the expected hash must be recalculated and recorded as a deliberate new smoke-test baseline rather than silently accepted.

The Nothing smoke test proves the Qualcomm/Nothing lane. It should run the current LLP 0114 source-kernel or built-in-initramfs builder script without phone interaction, verify that the standard `inputs.txt` and `manifest.txt` are emitted, and check the expected source refs, stock image hashes, stock-cert fingerprint, toolchain path, marker fields, and output boot-image shape. If Builder 1 creates the first canonical Nothing cloud-builder baseline, Builders 2 and 3 must either match it exactly or record the deterministic reason their hashes differ.

## Bring-Up Sequence

The work splits into per-builder steps that must run on each box and shared steps that only run once. Run the shared steps first so the per-builder script can pull from a known-good state.

### Phase 0: Shared Setup (do once)

1. **Verify rescue access without treating rescue keys as final.** Connect to each rescue system using a temporary alias such as `hetzner-builder-1-rescue`, verify the prompt or `ssh-keyscan` result against the rescue fingerprints in [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md), and keep those entries separate from the future `expose-builder-*` aliases.
2. **Reserve final SSH aliases.** Add three `~/.ssh/config` entries - `expose-builder-pixel`, `expose-builder-pixel-a`, `expose-builder-nothing` - but do not pin them to rescue host keys and do not use them for rescue sessions. Use temporary rescue aliases for rescue-mode SSH. After install, the final aliases get pinned installed host keys and later switch to Tailscale MagicDNS.
3. **Provision the sccache bucket.** Create a Hetzner Object Storage S3-compatible bucket (one bucket, all three builders share it). Generate one access key/secret pair. Record the endpoint, region, bucket name, and credentials in `1Password` under the Expose vault. Do not put credentials in the repo.
4. **Define secret injection.** The bring-up script should read sccache credentials from `1Password` through `op` or from a caller-supplied local env file, then install a root-owned `0600` builder env file such as `/etc/expose-build/sccache.env`. The env file should include `SCCACHE_BUCKET`, `SCCACHE_ENDPOINT`, `SCCACHE_REGION`, and the required S3 access-key variables. Restart the sccache server after changing these values because server-side config is read at startup.
5. **Capture the canonical build input manifest.** Record the exact Pixel and Nothing smoke-test commands and inputs before the first cloud build: source refs, toolchain refs, stock image hashes, Pixel `BUILD_NUMBER`, expected Pixel SHA, Nothing builder script path, stock-cert fingerprint, and expected Nothing manifest fields. The Phase 2 script must consume this manifest or generate an equivalent one before running smoke tests.

### Phase 1: First Builder (do one, validate, then duplicate)

Pick one machine - by default Builder 1 - and walk it through the full bring-up by hand. The point is to surface every gotcha before scripting it.

1. **Boot the installer from rescue.** Run `installimage`, choose Ubuntu 24.04 LTS, set the target hostname, and accept the suggested partition layout with one change: carve a dedicated NVMe-backed mount at `/var/cache/expose-build` for ccache and local cache state. If the box has two NVMe drives, dedicate the second drive to that mount.
2. **Carry the ED25519 login key forward.** The Hetzner installer normally copies `/root/.ssh/authorized_keys` from rescue into the new install. Verify the key is present in the target filesystem before rebooting.
3. **Capture installed host keys before trusting final SSH.** After `installimage` writes the target root, read the installed ED25519 public host key from the target filesystem, normally `/mnt/etc/ssh/ssh_host_ed25519_key.pub`, and record the full key plus fingerprint in [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md). If the key is only generated on first boot, use the Hetzner console or reboot back into rescue, mount the installed root, and capture the key before accepting the final SSH prompt.
4. **Reboot into the installed OS and pin the installed key.** Update `known_hosts` on the laptop and Minisforum with the installed ED25519 host key for the public IP and the final builder alias. A mismatch from this point forward aborts the session.
5. **Create the build user and fixed paths.** Create `ccheever`, install the same ED25519 public key for that user, create `/home/ccheever/expose-build`, and make `/var/cache/expose-build` writable by the build user through explicit ownership or a narrow group.
6. **Lock down SSH.** Set `PasswordAuthentication no`, keep root SSH limited to key auth for administrative recovery, and restrict accepted user-key algorithms to ED25519 if that remains compatible with the client keys in use. Reload `sshd` and verify both root admin access and `ccheever` build-user access from the laptop before dropping the rescue session.
7. **Install build prereqs.** Install `build-essential`, Bazel/Kleaf support at the pinned version or through the pinned repo wrapper, `python3`, `git`, and kernel-build dependencies (`bc`, `bison`, `flex`, `libssl-dev`, `libelf-dev`, `cpio`, `kmod`, `rsync`, `zip`, Android boot-image tooling). Match LLP 0116 and LLP 0114 for anything path- or toolchain-specific.
8. **Install and configure ccache 4+.** Configure `CCACHE_DIR=/var/cache/expose-build/ccache`, `CCACHE_MAXSIZE=200G`, `CCACHE_COMPRESS=1`, and stable compiler wrappers only where the underlying build system supports them. Verify with one trivial cached compile and record `ccache --version` plus `ccache -s`.
9. **Install and configure sccache.** Install the root-owned env file from Phase 0, start the sccache server, verify it can write to the S3-compatible backend, and run one trivial cached compile. If sccache does not help the kernel path, leave it available for general C/C++ work but keep ccache as the primary local kernel-build cache.
10. **Install Tailscale.** Run `tailscale up --hostname=expose-builder-pixel` for Builder 1. Authenticate against the Expose tailnet. Verify MagicDNS by pinging the Minisforum from the builder and the builder from the laptop.
11. **Switch final SSH aliases to MagicDNS.** After Tailscale works and the installed host key is pinned, update the laptop and Minisforum `~/.ssh/config` entries so `Host expose-builder-pixel` uses the build user by default and resolves through Tailscale MagicDNS, with the public IP kept as the documented fallback access path.
12. **Mirror kernel source trees.** Clone or sync the Pixel common/GKI checkout needed for the current LLP 0116 smoke test, reserve the Tensor/device-source checkout slot separately for when LLP 0116 resolves that source question, and clone the Nothing source-built-kernel tree and stock inputs needed by LLP 0114. Keep source paths stable under `/home/ccheever/expose-build`; do not symlink across mountpoints in a way that changes compiler-visible paths.
13. **Run the Pixel common/GKI smoke test.** Execute the LLP 0116 Pixel common/GKI build recipe as `ccheever` and verify the produced artifact against the recorded `38ee142ef6b41f0451727d3748b4a517a65bec25333f12d577d3270f1a536218` baseline. If it does not match, first check path stability, build number, source refs, stock image inputs, and toolchain wrapper behavior before accepting any new hash.
14. **Run the Nothing build smoke test.** Execute the current LLP 0114 build-only smoke command as `ccheever`. Verify the expected manifest fields, stock-cert fingerprint, source refs, toolchain path, output artifact set, and any canonical hash baseline recorded in Phase 0. No phone-side `fastboot` or `adb` operation is part of this smoke test.
15. **Record post-install state.** Update [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md) with the installed hostname, OS version, installed host-key fingerprint, Tailscale node identity, cache paths, toolchain pins, smoke-test timestamps, and any deliberate deviations from the canonical input manifest.

### Phase 2: Capture And Prove The Runbook

Before bringing up Builders 2 and 3, lift the Phase 1 sequence into a single shell script (`scripts/build-machine/bring-up-hetzner-builder.sh`) parameterized by builder number, hostname, public IP, expected installed host key, Tailscale hostname, and track-specific knobs. The script lives in the repo and is the canonical record of what was done.

Builder 1 must not remain a hand-configured snowflake. After the script exists, either run it idempotently on Builder 1 or run a drift audit generated by the script that compares packages, users, mountpoints, cache config, sccache config, source checkout refs, toolchain versions, Tailscale identity, and smoke-test outputs against the manifest. Any manual-only step must be added to the script or explicitly documented as an operator precondition.

### Phase 3: Builders 2 and 3 (do in parallel)

Run the Phase 2 script against Builders 2 and 3 with hostnames `expose-builder-pixel-a` and `expose-builder-nothing` (or the inverse - finalize the affinity once the per-box specs are known and prefer the highest-core box for whichever track is most build-bound at the time). Both runs can proceed in parallel; they share the sccache bucket and do not contend for any other resource.

Each Phase 3 builder must independently pass both smoke tests before it counts as sprint-ready. Do not rely on "it worked on Builder 1, so it'll work here" - the auction-server hardware is heterogeneous and one of the boxes may have a quirk that surfaces only in the kernel build.

## Done Criteria

The plan is done when all of the following hold:

1. All three builders are reachable via Tailscale MagicDNS as `expose-builder-pixel`, `expose-builder-pixel-a`, and `expose-builder-nothing`.
2. Rescue host keys and installed-OS host keys are recorded separately in [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md), and the laptop and Minisforum pin the installed ED25519 host keys for both Tailscale aliases and fallback public IPs.
3. SSH key-only auth is enforced on every box; password auth is disabled; routine build dispatch works as the non-root `ccheever` user.
4. Every builder has the fixed build root `/home/ccheever/expose-build` and the dedicated cache path `/var/cache/expose-build`.
5. ccache and sccache are operational on every box and a trivial test compile shows cache hits on a re-run.
6. Every builder has reproduced the LLP 0116 Pixel common/GKI smoke-test artifact SHA at least once from a cold build, or the plan has recorded a deliberate new baseline with the reason the old path-sensitive hash cannot apply.
7. Every builder has passed the LLP 0114 Nothing build-only smoke test and emitted the expected manifest/artifact shape from the current source-built-kernel or built-in-initramfs builder.
8. `scripts/build-machine/bring-up-hetzner-builder.sh` exists, is committed, and has either been run idempotently on all three builders or produced a passing drift audit for any builder that was initially configured by hand.
9. [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md) is updated to reflect the post-install state: hostnames, OS version, installed host keys, Tailscale node IDs, build-user details, cache paths, toolchain pins, and the date each smoke test passed for each builder.
10. The build dispatcher on the laptop and the Minisforum can submit a Pixel or Nothing kernel build to any of the three builders with a single `ssh expose-builder-<role> <command>` invocation and without the laptop doing compilation work.

## Risks And Mitigations

- **SSH trust confusion during install.** Rescue host keys and installed host keys are different. Mitigation: keep rescue aliases separate, capture installed ED25519 host keys from the target filesystem or console path before accepting final SSH trust, and record both sets in [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md).
- **Auction hardware variance.** Two boxes from the same auction listing can have different CPU generations, NVMe vendors, or RAM speeds. Mitigation: run both smoke tests on every box, not just the first. If one box is meaningfully slower, route the most build-bound track to the fastest box rather than fighting the variance.
- **Path-sensitive reproducibility drift.** Pixel/Kleaf artifacts can include absolute staged paths such as `CONFIG_INITRAMFS_SOURCE`. Mitigation: standardize the build user and build root across all builders, and treat any new SHA baseline as a documented input change rather than an incidental success.
- **Toolchain drift.** A Bazel point release or clang prebuilt change between Builder 1 and Builder 2 setup could silently change build outputs. Mitigation: pin exact versions in the Phase 0 manifest and Phase 2 script, then capture the pinned versions in [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md) once Builder 1 is green.
- **Nothing lane omitted by accident.** A Pixel-only smoke test would not prove Qualcomm/Nothing readiness. Mitigation: Done Criteria require the LLP 0114 build-only smoke test on every builder.
- **sccache regression.** sccache occasionally misses on Bazel/Kleaf builds because of how Kleaf wraps clang. Mitigation: ccache is the primary cache; sccache is the cross-builder layer. If sccache turns out to be useless for the kernel path, leave it for general C/C++ work and stop investing in it for kernel builds.
- **Public SSH exposure.** Public IPv4/IPv6 SSH fallback remains useful for recovery but is not private. Mitigation: expose no public service except SSH, enforce key-only login, disable password auth, keep installed host keys pinned, and prefer Tailscale for routine access.
- **Tailscale outage.** If Tailscale's coordination plane is down, MagicDNS stops resolving but existing sessions persist. Mitigation: the pinned public IP entries in [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md) are a fallback access path. Do not let those drift out of sync.
- **A builder is lost or replaced.** Hetzner auction boxes can be reclaimed if billing lapses; one could also fail. Mitigation: the bring-up script is the recovery procedure. Replacement is a one-day operation, not a multi-day rebuild. Cache state is rebuildable.
- **Sensitive inventory leak.** [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md) carries IPs and host-key fingerprints. The repo is private, but a future open-sourcing pass would expose it. Mitigation: keep the file marked as sensitive and, if the repo is ever made public, move it out before the publish step rather than scrubbing in place.

## Open Questions

- **Should the third builder be reserved for the Pixel 10a track even before that device arrives?** The track-affinity table assumes yes, but if the Pixel 10a slips by more than a week, redirecting that builder to the Nothing track for the duration of the sprint may be higher leverage. Decide this once the Pixel 10a delivery date is firm.
- **Do we want a fourth (warm spare) builder?** Three builders matches three active tracks with no slack. A fourth builder would absorb a single-box failure without slowing the sprint. The tradeoff is ~€85-110/mo for capacity that may go unused. Defer the decision until at least one of the three builders has been in production use for a week.
- **Should sccache point at a regional Hetzner bucket or at the laptop?** A laptop-hosted Minio bucket would keep credentials inside the project's control plane, but Hetzner Object Storage in the same datacenter region as the builders has lower latency and higher availability. Defaulting to Hetzner; revisit if egress costs become noticeable.
- **Should root SSH remain enabled after the fleet is stable?** Root key auth is useful during initial Hetzner recovery, but steady-state operation could move to `ccheever` plus `sudo` and keep root login disabled. Decide after the first replacement drill.

## Tracking

- **Operational log:** see [`../docs/build-infrastructure.md`](../docs/build-infrastructure.md) "Operational log" section. Record OS install completion, installed host-key capture, smoke-test pass dates, and any operational issues there rather than in this LLP.
- **Cost:** ~€260-330/mo all-in. Reconcile against the Hetzner Robot invoices monthly.
- **Sprint dependency:** LLP 0120 Pre-sprint Action A.1 is satisfied when the Done Criteria above are met. Until then, the D6 sprint runs at single-builder cadence.
