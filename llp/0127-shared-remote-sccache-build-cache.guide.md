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
- Redis DB: `0` (env var `SCCACHE_REDIS_DB`)
- Key prefix env var: `SCCACHE_REDIS_KEY_PREFIX=expose` (no slashes); `sccache -s` renders this as `prefix: /expose/`
- Redis memory cap: `64gb`
- Redis eviction policy: `allkeys-lru`
- Redis persistence: disabled (`save ""`, `appendonly no`)
- Fail-open flag: `SCCACHE_IGNORE_SERVER_IO_ERROR=1` so a Redis outage degrades to uncached builds, not failed builds
- Credential file on builders: `/etc/expose-build/sccache.env`, mode `0640`, owner `root:expose-build`
- sccache binary: upstream Mozilla `sccache 0.14.0` at `/usr/local/bin/sccache`
- systemd service: `expose-sccache.service`, runs as `User=ccheever` with `SupplementaryGroups=expose-build` (this is why the 0640 root-owned env file is group-readable to the service)

This is a sprint-pragmatic shared cache. Redis state is disposable. If Builder 2 is lost or Redis is flushed, builds fall back to cold cache behavior and refill the backend.

SSH host aliases like `expose-builder-pixel`, `expose-builder-pixel-a`, `expose-builder-nothing`, and the `-root` variants come from the operator SSH config described in [LLP 0126](./0126-machine-and-device-landscape.guide.md). Examples in this guide assume that config is in place.

## Motivation

Before this setup, each builder ran `sccache` in local-disk mode under `/var/cache/expose-build/sccache`. That helped only on the same machine. It did not let Builder 3 reuse outputs from Builder 2, or Builder 1 reuse outputs from a Pixel build already warmed elsewhere.

The goal is not perfect caching for every Android kernel build path. The goal is to remove the obvious per-machine cache wall and make reuse possible where the compiler invocation, absolute paths, source contents, and toolchain are identical.

## Decision

Use Builder 2 as the bootstrap shared-cache host for the sprint. Builder 2 is the largest machine in the fleet and already has the Tailscale identity `100.65.137.99`. Redis is bound to loopback and that Tailscale address only. The local `nftables` rules allow `6379/tcp` only on `tailscale0`, so the cache is unreachable on the public internet. Tightening the tailnet ACL to limit `6379/tcp` to builder nodes is additional defense in depth, not the primary boundary; see Future Work.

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
- `/etc/systemd/system/expose-sccache.service` using `/usr/local/bin/sccache`, running as `User=ccheever` with `SupplementaryGroups=expose-build` so the server can read the 0640 root-owned env file;
- `EnvironmentFile=-/etc/expose-build/sccache.env` so backend settings (`SCCACHE_REDIS_ENDPOINT`, `SCCACHE_REDIS_PASSWORD`, `SCCACHE_REDIS_DB=0`, `SCCACHE_REDIS_KEY_PREFIX=expose`, `SCCACHE_IGNORE_SERVER_IO_ERROR=1`) load at service startup;
- `SCCACHE_DIR=/var/cache/expose-build/sccache` (set via the unit and `/etc/profile.d/expose-build.sh`; unused while a Redis endpoint is configured, present so a future operator who deliberately unsets `SCCACHE_REDIS_ENDPOINT` ends up in local-disk mode rather than no-cache mode);
- `SCCACHE_IDLE_TIMEOUT=0`;
- `/etc/profile.d/expose-build.sh` sourcing `/etc/expose-build/sccache.env` for interactive build shells;
- `nftables` allowing Redis only on `tailscale0`;
- `/var/cache/expose-build` group-owned by `expose-build`, mode `2775`. The mount itself is the dedicated cache disk provisioned in [LLP 0125](./0125-hetzner-cloud-build-fleet-bring-up.plan.md) Phase 1.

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

At setup on 2026-04-29, Redis reported:

```text
used_memory_human:1.02M
maxmemory_human:64.00G
evicted_keys:0
keyspace_hits:8
keyspace_misses:3
db0:keys=3,expires=0,avg_ttl=0
```

That snapshot is historical evidence the backend was healthy after install; it is not a steady-state target. Use the live `info` command above to inspect current behavior.

## Cross Builder Smoke Test

The setup was proven with a same-path C compile.

Reproducible recipe (run as `ccheever` so the env file is readable via the `expose-build` group):

```sh
ssh expose-builder-pixel-a '
  set -euo pipefail
  set -a; . /etc/expose-build/sccache.env; set +a
  mkdir -p /home/ccheever/expose-build/sccache-smoke
  cat > /home/ccheever/expose-build/sccache-smoke/shared.c <<EOF
  #include <stdio.h>
  int main(void) { printf("shared_remote_sccache_smoke\n"); return 0; }
EOF
  /usr/local/bin/sccache --zero-stats >/dev/null
  /usr/local/bin/sccache cc -O2 -c \
    /home/ccheever/expose-build/sccache-smoke/shared.c \
    -o /home/ccheever/expose-build/sccache-smoke/shared.o
  /usr/local/bin/sccache -s
'
# expect: Cache misses 1
ssh expose-builder-nothing '
  set -euo pipefail
  set -a; . /etc/expose-build/sccache.env; set +a
  mkdir -p /home/ccheever/expose-build/sccache-smoke
  # write the same source at the same absolute path
  cat > /home/ccheever/expose-build/sccache-smoke/shared.c <<EOF
  #include <stdio.h>
  int main(void) { printf("shared_remote_sccache_smoke\n"); return 0; }
EOF
  /usr/local/bin/sccache --zero-stats >/dev/null
  /usr/local/bin/sccache cc -O2 -c \
    /home/ccheever/expose-build/sccache-smoke/shared.c \
    -o /home/ccheever/expose-build/sccache-smoke/shared.o
  /usr/local/bin/sccache -s
'
# expect: Cache hits 1
```

Historical run (2026-04-29) used the validation marker `shared_remote_sccache_20260429T112039Z` and went Builder 1 (miss, write to Redis) -> Builder 3 (hit). Builder 3 reported:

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

Keep Redis persistence disabled. The current `/etc/redis/redis-expose-sccache.conf` enforces this with `save ""` and `appendonly no`; the cache is disposable, and persistence would mostly increase operational surface area without protecting unique source or release artifacts.

Do not expose Redis on public IPv4 or IPv6. If Tailscale ACLs are tightened later, allow Redis only between the three builder nodes.

## Failure Modes

### Builder 2 Reboots Or Is Lost

Redis cache entries disappear if Redis is flushed or Builder 2 is replaced. This is acceptable. Builders are configured with `SCCACHE_IGNORE_SERVER_IO_ERROR=1`, so an unreachable Redis backend degrades to uncached compilation rather than failing the build. The local `SCCACHE_DIR` is not used as a hot fallback while the Redis endpoint env vars are set; it is a deliberate landing spot only if a future operator unsets the Redis variables.

Two distinct recovery paths:

1. **Replace Builder 2 in place** (same Tailscale identity `100.65.137.99`, same hostname). Rerun `configure-shared-sccache-redis.sh` with the default `--cache-builder 2`. Existing builders pick up the same env file content; sccache servers are restarted; the cache refills on next build.
2. **Move the cache to another builder**. Rerun the script with `--cache-builder 1` or `--cache-builder 3`. The script resolves the new host's Tailscale IPv4, reinstalls Redis there, and rewrites `/etc/expose-build/sccache.env` on every selected builder to point at the new endpoint. Default password preservation reads from the old cache host, so pass `--password-file` (or `--rotate-password`) when the old host is unreachable.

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
4. Add a Tailscale ACL that limits `6379/tcp` to builder nodes. Today's defense is host-side `nftables` allowing the port only on `tailscale0`; the ACL would additionally prevent non-builder tailnet members from even reaching it.
5. Decide later whether to migrate from Redis to Hetzner Object Storage S3 for cache durability across Builder 2 loss.
