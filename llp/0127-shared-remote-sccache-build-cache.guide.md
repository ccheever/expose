# LLP 0127: Shared Remote sccache Build Cache

**Type:** Guide
**Status:** Active
**Systems:** Build, Operations
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-29
**Related:** LLP 0125, LLP 0126, docs/build-infrastructure.md

## Summary

The Hetzner builder fleet uses a shared remote `sccache` backend so object files can be reused across builders instead of being trapped in per-machine local caches. The current backend is a password-protected Redis instance hosted on Builder 2 (`expose-builder-pixel`) over Tailscale:

- Redis host: `expose-builder-pixel`
- Tailscale IPv4: `100.65.137.99`
- Redis port: `6379`
- Cache prefix: `/expose/`
- Redis memory cap: `64gb`
- Redis eviction policy: `allkeys-lru`
- Credential file on builders: `/etc/expose-build/sccache.env`, mode `0640`, owner `root:expose-build`
- sccache binary: upstream Mozilla `sccache 0.14.0` at `/usr/local/bin/sccache`
- systemd service: `expose-sccache.service`

This is a sprint-pragmatic shared cache. Redis state is disposable. If Builder 2 is lost or Redis is flushed, builds fall back to cold cache behavior and refill the backend.

## Motivation

Before this setup, each builder ran `sccache` in local-disk mode under `/var/cache/expose-build/sccache`. That helped only on the same machine. It did not let Builder 3 reuse outputs from Builder 2, or Builder 1 reuse outputs from a Pixel build already warmed elsewhere.

The goal is not perfect caching for every Android kernel build path. The goal is to remove the obvious per-machine cache wall and make reuse possible where the compiler invocation, absolute paths, source contents, and toolchain are identical.

## Decision

Use Builder 2 as the bootstrap shared-cache host for the sprint. Builder 2 is the largest machine in the fleet and already has the Tailscale identity `100.65.137.99`. Redis is bound to loopback and that Tailscale address only. The local `nftables` rules allow `6379/tcp` only on `tailscale0`.

Use upstream `sccache 0.14.0` instead of Ubuntu's `sccache 0.7.7` package. Validation showed the Ubuntu package starting only a local-disk backend even when Redis or S3 environment variables were present. Upstream `0.14.0` correctly reports:

```text
Cache location                  redis, name: redis://100.65.137.99:6379, prefix: /expose/
Version (client)                0.14.0
```

Keep Hetzner Object Storage as a future option, not the current dependency. The intended S3 path needs object-storage credentials from the project password manager; they were not available on the workstation during setup. Redis over Tailscale had enough security and speed for immediate cross-builder reuse.

## Redis Bootstrap Backend

The Redis backend is configured by:

```sh
scripts/cloud-builders/configure-shared-sccache-redis.sh
```

Default behavior:

- installs upstream `sccache 0.14.0` on all selected builders;
- installs `redis-server` on Builder 2;
- binds Redis to `127.0.0.1` and Builder 2's Tailscale IPv4;
- writes `/etc/redis/redis-expose-sccache.conf` on Builder 2;
- writes `/etc/expose-build/sccache.env` on each builder;
- restarts `redis-server`, `nftables`, and `expose-sccache.service`;
- preserves the existing Redis password on rerun.

Use `--rotate-password` only when intentionally rotating the shared cache password. Without that flag, reruns preserve the current password from Builder 2.

Use `--password-file FILE` when an operator wants to install a known password from a secret manager. The password file must not be committed.

## Builder Environment

The idempotent builder provisioning script installs the shared-cache-compatible baseline:

```sh
scripts/cloud-builders/bring-up-hetzner-builder.sh --builder N --known-hosts .cache/cloud-builders/known_hosts-builderN
```

The provisioned state includes:

- `/usr/local/bin/sccache` from upstream Mozilla release tarball;
- `/etc/systemd/system/expose-sccache.service` using `/usr/local/bin/sccache`;
- `SCCACHE_DIR=/var/cache/expose-build/sccache`;
- `SCCACHE_IDLE_TIMEOUT=0`;
- `/etc/profile.d/expose-build.sh` sourcing `/etc/expose-build/sccache.env` for interactive build shells;
- `nftables` allowing Redis only on `tailscale0`;
- `/var/cache/expose-build` group-owned by `expose-build`, mode `2775`.

The service reads backend settings at startup. After changing `/etc/expose-build/sccache.env`, restart:

```sh
sudo systemctl restart expose-sccache.service
```

## Verification

Check all builders report Redis:

```sh
for h in expose-builder-pixel-a expose-builder-pixel expose-builder-nothing; do
  ssh "$h" 'hostname; sccache --version; systemctl is-active expose-sccache; sccache -s | sed -n "/Cache location/p;/Version (client)/p"'
done
```

Expected:

```text
sccache 0.14.0
active
Cache location                  redis, name: redis://100.65.137.99:6379, prefix: /expose/
Version (client)                0.14.0
```

Check Redis health from Builder 2:

```sh
ssh expose-builder-pixel-root '
  set -euo pipefail
  . /etc/expose-build/sccache.env
  redis-cli -h 100.65.137.99 -p 6379 -a "$SCCACHE_REDIS_PASSWORD" --no-auth-warning \
    info keyspace memory stats |
    sed -n "/^used_memory_human:/p;/^maxmemory_human:/p;/^evicted_keys:/p;/^keyspace_hits:/p;/^keyspace_misses:/p;/^db0:/p"
'
```

As of setup, Redis reported:

```text
used_memory_human:1.02M
maxmemory_human:64.00G
evicted_keys:0
keyspace_hits:8
keyspace_misses:3
db0:keys=3,expires=0,avg_ttl=0
```

## Cross Builder Smoke Test

The setup was proven with a same-path C compile:

1. Builder 1 compiled `/home/ccheever/expose-build/sccache-smoke/shared.c` and missed, writing the result to Redis.
2. Builder 3 compiled identical source at the same path and hit Redis.

The validation marker was:

```text
shared_remote_sccache_20260429T112039Z
```

Builder 3 reported:

```text
Cache hits                             1
Cache hits (C/C++)                     1
Cache misses                           0
Cache location                  redis, name: redis://100.65.137.99:6379, prefix: /expose/
Version (client)                0.14.0
```

This proves cross-builder reuse. It does not prove that every kernel build path is currently using `sccache` in the hot path.

## Operational Rules

Use clean, standardized paths when measuring cache benefit:

- repo: `/home/ccheever/projects/expose-clean-main`
- build root: `/home/ccheever/expose-build`
- user: `ccheever`
- cache mount: `/var/cache/expose-build`

Do not use ad hoc worktree paths for cache-hit measurements unless the test is explicitly about path sensitivity. `sccache -s` currently reports `Base directories (none)`, so absolute paths remain part of practical cache behavior for many C/C++ invocations. Consider `SCCACHE_BASEDIR` only after testing it against the Android/Kleaf and Nothing build paths.

Do not enable Redis persistence by default. This cache is disposable. Persistence would mostly increase operational surface area without protecting unique source or release artifacts.

Do not expose Redis on public IPv4 or IPv6. If Tailscale ACLs are tightened later, allow Redis only between the three builder nodes.

## Failure Modes

### Builder 2 Reboots Or Is Lost

Redis cache entries disappear if Redis is flushed or Builder 2 is replaced. This is acceptable. Rerun `configure-shared-sccache-redis.sh` after replacement, then rebuild to refill the cache.

### Password Drift

All builders must share the same Redis password. The setup script now preserves the existing Builder 2 password by default. Use `--rotate-password` only when rotating the fleet together.

### Local Disk Fallback

If `sccache -s` says `Local disk`, the builder is not using the shared backend. Check:

- `/usr/local/bin/sccache --version`
- `/etc/systemd/system/expose-sccache.service`
- `/etc/expose-build/sccache.env`
- `systemctl restart expose-sccache.service`

### Low Hit Rate

Low hit rate can be legitimate. Android kernel builds may hide compiler calls behind wrappers, use absolute paths, embed environment-sensitive values, or prefer `ccache` in some lanes. Measure with `sccache -s` around a real Pixel or Nothing rebuild before changing cache policy.

## Future Work

1. Add Redis and `sccache` backend checks to `scripts/cloud-builders/check-builder-health.sh`.
2. Run before/after `sccache -s` and wall-clock measurements around real Pixel and Nothing rebuilds.
3. Test `SCCACHE_BASEDIR` on the clean checkout path before enabling it globally.
4. Add a Tailscale ACL that limits `6379/tcp` to builder nodes.
5. Decide later whether to migrate from Redis to Hetzner Object Storage S3 for cache durability across Builder 2 loss.
