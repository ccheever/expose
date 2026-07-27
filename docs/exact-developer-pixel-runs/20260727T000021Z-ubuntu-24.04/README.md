# LLP 0150 Ubuntu Exact pixel tranche — presenter-install blocker

<!-- @ref LLP 0150#evidence-and-outcomes — the one execution slot stopped
fail closed after Session A and before any attended presentation. -->

The owner-authorized offline transaction ran on `expo-build-1000` from
`2026-07-26T23:58:26.868228Z` until the emergency failure record at
`2026-07-27T00:00:21.954698Z`.

- Outcome: **Reproducible blocker** at `presenter-install`.
- Expose commit/tree:
  `972058c4570658e243fbf5f2099ad23c896d610b` /
  `a131419bcf86aac6b2bca10070177e68854f7f32`.
- Exact commit/tree:
  `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` /
  `f900cd86e9e8c70bef8492fb87b2315133ec6b77`.
- Built integration binary SHA-256:
  `f9d9a40469e20f69451db691f8da9e3266f6c6b1d76047150e41a95f57c9bddb`.
- Session A passed; the 159-package simulation passed exactly.
- The real offline package installation exited 100 before changing package
  state or any package-declared path.
- No Xfce, TigerVNC, Session B, tunnel, attended prompt, capture, or phone
  action began.

## Satisfied boundaries

The strict-host-key handoff, source admission, complete fixed-input
re-attestation, offline Cargo metadata/build, all 33 ordered self-checks, and
fresh Session A passed.

The self-check report includes the actual pinned Rust producer parity check,
rejects the stale TypeScript property order and all other permutations, and
retains the exact reconnect ordering. Its process unit exited zero and tore
down to `not-found/inactive/dead`, PID 0, with an empty cgroup and no fallback.

Session A then completed the real Exact round trip:

1. admitted `Count: 0`;
2. routed Expose's pointer action to the issued Exact handler;
3. admitted the causally newer authenticated `Count: 1`;
4. matched the window-renderer/headless frame parity contract; and
5. closed, observed EOF, reaped the worker, and removed the owner and surface.

The initial and updated frame SHA-256 values are
`f6b65de1055146f42f4b847e86b3c04aaa85d4b37c87e3ee800ae6212cbc1020`
and
`a085c1325cbb4174d2a9eaac8f1522465a2c8ec64a12a5290af0b4b631766616`.
This is automated host evidence, not an attended pixel observation.

## Earliest blocker and root cause

The fixed package simulation resolved to exactly 159 new packages, with zero
upgrade, downgrade, removal, extra package, or unresolved dependency. The
real installation ran the same local `.deb` closure with repository sources
disabled, `--no-download`, and the proven private network/address-family
boundary. It then returned:

```text
E: seteuid 42 failed - seteuid (1: Operation not permitted)
E: seteuid 42 failed - seteuid (1: Operation not permitted)
```

`apt` attempted to enter its `_apt` sandbox user (UID 42) inside the transient
unit whose accepted implementation set `NoNewPrivileges=yes`. The minimal
successor correction is to set the already-root package transaction's
`APT::Sandbox::User=root` explicitly while retaining `PrivateNetwork=yes`,
`RestrictAddressFamilies=AF_UNIX`, `NoNewPrivileges=yes`, empty package
sources, `--no-download`, exact package paths, and complete poststate/audit
evidence. The next host run still has to prove all maintainer scripts and the
exact 159-package poststate; this packet does not assume that result.

## Evidence-finalizer defect

The runner wrote the primary `failure.v1.json` and the package recovery,
poststate, audit, path-delta, immutable-union re-attestation, and mutable-root
cleanup artifacts. Its canonical receipt finalizer then raised
`OFFLINE_BOUNDARY_PROPERTY_MISMATCH` because the v1 evidence validator
hardcoded `User=ccheever` for every offline process even though presenter
package-manager units are deliberately `User=root`.

The independent emergency sink therefore wrote
`evidence.emergency-failure.v1.json` with
`transaction_finalized=false` and `outcome_claimed=false`. Do not manufacture
a retroactive canonical receipt. This checked-in directory is an
integrity-verified emergency failure packet, not a runner-finalized
`EVIDENCE_VALID` packet. The successor correction must require an explicit,
closed expected unit user for each artifact class rather than trusting the
artifact's own `User` value.

## Host state and teardown

The package prestate and poststate each contain 815 installed packages.
`presenter-path-delta.v1.json` covers 17,354 package-declared paths and records
zero changes; its before and after snapshot SHA-256 values are identical.
`dpkg --audit` returned zero with empty output during recovery and again in a
separate strict-key read-only audit.

The transaction removed its workspace, Cargo home, target, and root-control
namespace. Every transient unit and related process is gone. Display `:43`,
its Unix socket, and loopback port 59043 are absent. The durable remote
original remains at:

```text
/home/ccheever/expose-build/llp0150/20260726T235403Z/
```

The source handoff used one 9,512,678-byte Git bundle with SHA-256
`2a777407938a1ff6338ddf87a5f13576733bd83768b5bbc087e7688c7b040b36`.
Besides `main`, it carried the already-pinned native closure manifest as a
tagged blob because the first path survey missed the durable native CAS. The
runner used and physically re-attested the pre-existing immutable native CAS
at `/var/cache/expose-build/llp0143-initial-acquisition-v5/native-cas`; the
extra bundle object did not enter the Expose worktree or build.

## Claim boundary

This packet retains:

```text
evidence_class=DeveloperPixelProof
llp_0143_credited_admission=false
pinned_real_producer_host_credit=false
complete_read_set_observed=false
complete_exec_set_observed=false
retroactive_credit_permitted=false
```

`DeveloperPixelProof` is the tranche's maximum evidence class, not a success
claim. No attended Ubuntu pixels, human readability, native presentation
pointer, LLP 0143 admission, Nothing Phone pixels, or device result was
earned.

LLP 0150's one execution slot is consumed. Under prospective LLP 0151, the
bounded host-only correction and successor transaction are routine delegated
work and do not require Charlie to approve machine hashes. The physical-phone
boundary remains separate: no `adb`, `fastboot`, boot, flash, kernel/module,
or other device action occurred here.
