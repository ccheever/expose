# Build Infrastructure

Inventory of build machines available to the Expose project, including the local Minisforum and the Hetzner Server Auction cloud builders provisioned for the D6 On-Device Shell sprint per LLP 0120 Pre-sprint Action A.1.

## Local build machine

- **`build-machine` / `build-machine-ts`** — Minisforum mini PC, WiFi-attached, repo at `~/projects/expose`. LAN/mDNS reachable as `build-machine`; Tailscale fallback as `build-machine-ts`.
- Used for: phone-side operator orchestration (`fastboot`, `adb`, evidence capture). Stays close to phones; not a heavy-build target.

## Hetzner Server Auction cloud builders

All Hetzner auction servers are root-accessible by SSH using the `ccheever@M5MacBookPro` ED25519 public key (fingerprint `75:47:82:08:f6:33:8c:f8:c0:d0:74:54:e4:93:43:68`). All three were ordered 2026-04-28 to support the LLP 0120 D6 sprint workload.

This is sensitive infrastructure inventory; the repository is private. Do not publish this file as-is.

### Builder 1 — Hetzner Server Auction #2984658

- **IPv4:** `162.55.135.198`
- **IPv6:** `2a01:4f8:271:61c6::2`
- **Username:** `root`
- **Initial state:** booted into Hetzner Rescue System
- **Server host keys (for `~/.ssh/known_hosts`):**
  - ECDSA 256: `89KOtU7AjB5wEWMb+yfdCgsuUKvwChBfEbOKbXisOoc`
  - ED25519 256: `xoai5aWQBPS6Wpo13si+BIaV8QE869V2qj2QtN1jFRQ`
  - RSA 3072: `WJBTdafZfXziBm1P3mjJJt/b8Bg0YlS/gLHDSCTIcqY`

### Builder 2 — Hetzner Server Auction #2987214

- **IPv4:** `142.132.214.221`
- **IPv6:** `2a01:4f8:262:5354::2`
- **Username:** `root`
- **Initial state:** booted into Hetzner Rescue System
- **Server host keys:**
  - ECDSA 256: `RVmN7HVa5hENTe8HrVnGp2m9eVwDVmkjg2UecXp7qCU`
  - ED25519 256: `vHnKTPFDBTJMoE1gJoqXT9xzuXM65ntFP6Oo1w9jlPw`
  - RSA 3072: `jU9Wru4l6T0cEJKBWBVfRpcJewvjx2AJapUwknBDLJc`

### Builder 3 — Hetzner Server Auction #2986106

- **IPv4:** `142.132.203.62`
- **IPv6:** `2a01:4f8:261:4f4b::2`
- **Username:** `root`
- **Initial state:** booted into Hetzner Rescue System
- **Server host keys:**
  - ECDSA 256: `W+RxBRNQUaDwrYFXWpO///A436bTmu149WAjX8pz9B0`
  - ED25519 256: `Yu0/gAQCUvA3rWM1oKzZdrf7WRDmXmdImW232aZ1t/I`
  - RSA 3072: `6rEfRTNCVPjD+t2bbev+5uVPEw8WMha/3PeUKQRX010`

## Suggested track-to-builder affinity

Per LLP 0120 resource sharing rules, each device track has a preferred builder. Pin once initial OS install is complete:

| Track | Suggested hostname | Affinity |
|-------|--------------------|----------|
| Pixel 10 Pro XL pair | `expose-builder-pixel` | Builder 1 (or whichever has highest core count once specs known) |
| Pixel 10a | `expose-builder-pixel-a` | Builder 2 or 3 |
| Nothing 4a Pro | `expose-builder-nothing` | Builder 2 or 3 |

Hostnames are suggestions; finalize after initial setup. The build dispatcher only needs `ssh expose-builder-<track>` to resolve consistently across local LAN and Tailscale; pin via `~/.ssh/config` and Tailscale MagicDNS.

## SSH access

First connection to each builder, with strict host key verification:

```sh
# Replace SHA256:... with the ED25519 fingerprint from the server entry above.
ssh -o "StrictHostKeyChecking=ask" \
    -o "UserKnownHostsFile=~/.ssh/known_hosts" \
    root@162.55.135.198
```

Verify the fingerprint matches one of the three listed above before accepting. If the prompt's fingerprint does not match, abort and contact Hetzner support — do not proceed.

After verification, optionally pre-populate `~/.ssh/known_hosts` with all three host keys for each builder so SSH clients verify silently.

## Initial setup TODO (per builder)

To run before the builder is usable for the sprint. Done once per machine; identical script across all three.

1. Boot from rescue into installer (`installimage`), pick a recent Ubuntu 24.04 LTS or Debian 12 image.
2. Set hostname per the affinity table above (`expose-builder-pixel`, etc.).
3. Add `ccheever@M5MacBookPro` ED25519 key to `/root/.ssh/authorized_keys` (Hetzner installer carries this forward from rescue).
4. Disable password SSH (`PasswordAuthentication no` in `sshd_config`).
5. Install build prereqs: `build-essential`, `bazel`, `python3`, `git`, kernel-build dependencies (matching the LLP 0116 / Pixel 10 Pro XL toolchain notes).
6. Install ccache 4+ and configure `CCACHE_DIR` on a dedicated NVMe partition (use the second NVMe if the box has one).
7. Install sccache and configure the Hetzner Object Storage S3-compatible backend per LLP 0120 Pre-sprint Action A.2 (TODO: provision the bucket separately).
8. Install Tailscale and join the Expose tailnet so the builder is reachable as `expose-builder-<role>` from the Minisforum and from `~/.ssh/config` on the laptop.
9. Mirror the Pixel and Nothing kernel source trees onto local disk; warm ccache with one cold build per device.
10. Verify a Pixel 10 Pro XL Kleaf build reproduces the LLP 0116 SHA `38ee142e...` artifact end-to-end. This is the smoke test.

## Tracking

- **Cost:** target ~€260-330/mo across the three auction builders + ~€5/mo Hetzner Object Storage for sccache. No setup fees on auction servers.
- **Billing portal:** Hetzner Robot — server numbers `#2984658`, `#2986106`, `#2987214`.
- **Status notes:** record any operational issues (downtime, hardware faults, unusual builds) below as they happen.

### Operational log

- 2026-04-28 — All three Hetzner Server Auction builders ordered and activated (#2984658, #2986106, #2987214). All three booted to Rescue System; OS install and provisioning pending.
