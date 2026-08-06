# LLP 0152: Console-Direct R4 Read-Only Acquisition

**Type:** Plan
**Status:** Draft
**Systems:** Exact Native, Ubuntu R4, Evidence, Fleet Operations
**Author:** Charlie Cheever / Codex
**Date:** 2026-07-28
**Revised:** 2026-07-28
**Related:** LLP 0126, LLP 0147, LLP 0150, LLP 0151

## Summary

This Plan turns the console-direct successor selected under LLP 0151 into a
reviewable implementation tranche. One attended Ubuntu console process will
eventually receive an exact configuration and an integrated read-only
verifier, establish a causally later `PROCEED` event, take three joined
snapshots, and return one canonical result. It does not provision SSH,
systemd services, helper processes, remote roots, or teardown state.

The first implementation is deliberately hard-disabled. It is useful only for
host/static review and adversarial fixtures. It has unresolved commissioning
sentinels, an unconditional execution guard, and no callable fleet, console,
or device entry point. Removing that guard or resolving a sentinel is a
substantive revision requiring a new exact implementation review.

This Plan does not reopen any bounded predecessor transaction. It operates
under LLP 0151's standing authority for routine host/static implementation,
while preserving the attended observation boundary for the later console run.

## Claim boundary

The strongest future claim is narrowly observational:

> Under an explicitly non-hostile guest-root/kernel model, exact sealed
> verifier/configuration bytes and their preloaded runtime closure established
> a current-state boundary. After a durable local prestate and a causally later
> attended `PROCEED` event were acknowledged, the verifier performed only the
> reviewed no-atime reads, exact query-only `GetUnit` calls, and one bounded
> result transfer. Stable state matched at P, S1, and S2, and a local terminal
> validator accepted the complete evidence namespace.

This is not package mutation credit, LLP 0143 admission,
`DeveloperPixelProof`, on-phone pixel credit, LLP 0137 module credit, or
authority for any physical-device action. Equality at three boundaries is
corroborating evidence; the reviewed reachable operation set carries the
no-mutator claim.

## Hard-disable and activation boundary

The host/static candidate has all of these independent barriers:

1. a literal build-time `EXECUTION_BUILD_DISABLED = True`;
2. unresolved, recognizable commissioning sentinel values;
3. an execution entry point whose first operation is the unconditional guard;
4. no CLI mode that binds, connects, or contacts a peer;
5. an unimplemented direct-D-Bus wire transport;
6. fixtures that require `remote_contact=false`; and
7. a static audit that rejects SSH, `systemctl`, subprocess, package, phone,
   USB, `adb`, and `fastboot` paths.

A later activation is new reviewed bytes, not a runtime flag. It must replace
the sentinels from a protected commissioning record, incorporate the exact
direct-D-Bus codec/transport, bind the protected fleet identity, pass the
complete Linux fixture suite, receive independent review, and stop at the
attended console.

## Sealed loader contract

The reviewed loader-template renderer has one deterministic argv and display
encoding. The loader receives independently commissioned byte counts and
SHA-256 values for two different artifacts:

- canonical `run-config.v1`; and
- the integrated verifier/collector source.

It reads the exact source-channel framing and EOF, creates two different
`MFD_ALLOW_SEALING` memfds, writes each artifact completely, adds and reads
back `F_SEAL_WRITE|F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL`, rereads and hashes
each same fd, and compiles only the bytes reread from the sealed source fd.
The config cannot carry an authoritative self-digest, and the source server
cannot select either length or digest.

The host/static renderer emits only an explicitly labeled non-executable
preview containing sentinels. The embedded loader also exits at its own
literal hard-disable before opening a socket.

## Three-channel causal lifecycle

The eventual local runner owns exactly three one-use servers:

1. source/config;
2. prestate/operator control; and
3. canonical result.

The remote console process initiates all three connections. Before any bind,
the local side durably creates `0000-started.json`; each server then receives
its own durable latch. The closed sequence is:

```text
STARTED
 -> SOURCE_LATCHED
 -> CONTROL_LATCHED
 -> RESULT_LATCHED
 -> PRESTATE_PERSISTED_ACKED
 -> OPERATOR_EVENT_PERSISTED
 -> OBSERVATION_AUTHORITY_PERSISTED_ACKED
 -> RESULT_VALIDATED
 -> PENDING_PERSISTED
 -> SUCCEEDED_CANDIDATE_PERSISTED
 -> TERMINAL_VALIDATED
```

Every failure after STARTED consumes the profile and has zero credit. There is
no remote terminal, receipt-as-success, service stop, cleanup authority, or
retry restoration.

## Canonical data and privacy

All protocol and evidence objects use duplicate-free, float-free, bounded
ASCII canonical JSON. Booleans never satisfy integer fields. Every schema has
an exact key set and rejects unknown fields.

Raw protected evidence stays mode `0600`. The privacy projection is a
positive allowlist, not a redaction blacklist. It contains semantic status,
claim limits, non-secret artifact identities, and coarse fixture counts; it
contains no endpoint, bearer, address, machine ID, environment, process
command line, credential, clipboard, or unrelated host data. Projection
validation rejects sensitive key names at every nesting depth.

## No-atime observation

Credited project/package/transaction roots are opened from stable directory
fds. Root and descendant directory fds carry
`O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC|O_NOATIME`; regular files carry the
corresponding no-follow/no-atime flags. `F_GETFL` must read back
`O_NOATIME`.

Linux descendant acquisition uses `openat2` with
`RESOLVE_BENEATH|RESOLVE_NO_MAGICLINKS|RESOLVE_NO_XDEV`. Directory enumeration
uses an already-open fd and never `scandir(path)` or `listdir(path)`. Each
directory is enumerated twice, and file bytes are hashed from the same fd
whose before/after identity includes atime. Unsupported or cleared
`O_NOATIME`, a mount/device crossing, a symlink traversal, an atime change, or
any bound overrun is fatal.

The first tranche supplies the Linux implementation and a fake-fd adversarial
model. The live Linux safe-open fixture remains mandatory before activation.

## Direct systemd query

No subprocess or `systemctl` call is permitted. The collector depends on a
small direct-D-Bus interface whose only legal operation is
`org.freedesktop.systemd1.Manager.GetUnit`. The reply validator admits only a
matching `org.freedesktop.systemd1.NoSuchUnit` error for the exact serial and
unit name. Success object paths, signals, file descriptors, extra messages,
and every other member are fatal.

The first tranche isolates the concrete systemd-v255 wire codec and private
bus transport behind a fail-closed placeholder. It cannot execute a manager
query until the independently developed exact codec is incorporated and
reviewed. There is no fallback to `systemctl`, `busctl`, or another D-Bus
library.

## Three-snapshot credit

`P` is captured before the prompt and must not contain a future operator
event. After local acknowledgment, the operator types exactly `PROCEED`; local
persists that actual event and the resulting observation authority. Only
after its acknowledgment does the collector capture `S1`, derive the
in-memory observation projection, and capture `S2`.

Every stable role must satisfy:

```text
P.stable == S1.stable == S2.stable
```

Dynamic readiness facts are preserved as an ordered, bounded sample sequence
and are never mislabeled as equal. All three snapshots join the same boot,
source/config fd identities, mount namespace, protected fleet record, and
claim limit.

## Terminal evidence

The local namespace is closed:

```text
0000-started.json
0010-source-server-latched.json
0020-control-server-latched.json
0030-result-server-latched.json
0100-prestate.json
0110-operator-event.json
0120-observation-authority.json
0200-pending-result.json
0300-succeeded.json | 0300-failed.json
raw/
privacy/
```

Writes use `O_EXCL|O_NOFOLLOW|O_CLOEXEC`, full-write loops, file fsync,
same-fd readback, and parent-directory fsync. The terminal validator reopens
from a stable parent dirfd and verifies file type, mode, ownership, link
count, canonical bytes, exact leaf set, mutually exclusive terminal, and
every digest join. A persisted SUCCEEDED candidate without a positive
terminal verdict has no credit.

## Host/static gate

Before any commissioning or contact, executable fixtures must cover:

- loader framing, independent pins, separate memfds, seals, same-fd hashing,
  compile source, EOF, and ambient-source rejection;
- canonical parsing, schema overflow/type/unknown/duplicate adversaries, and
  privacy projection;
- all legal and illegal lifecycle transitions, causal operator ordering,
  partial persistence, terminal ambiguity, and second invocation;
- no-atime root/directory/file flags, path-reopen, symlink, mount, atime,
  content, enumeration, and resource-bound adversaries;
- direct `GetUnit` allowlisting and all mutating/extra/wrong reply shapes;
- P/S1/S2 equality and dynamic-bound failures;
- a transitive static reachable-callgraph audit including exception/finalizer
  edges; and
- explicit absence of remote, SSH, helper, unit-provisioning, package,
  phone, USB, `adb`, and `fastboot` execution paths.

Every host/static report states `remote_contact=false`. Tests may create only
temporary local fixture directories.

## Remaining attended work

After this candidate passes host/static review, the remaining work is:

1. incorporate and freeze the exact systemd-v255 direct-D-Bus codec;
2. resolve protected host/runtime/fleet/config inputs;
3. run the Linux no-atime and protocol fixtures on a non-target builder;
4. freeze and independently review the complete implementation tuple;
5. create fresh mode-`0400` commissioning authority and prove namespace
   absence; and
6. stop at the Ubuntu console for semantic host/run/profile observation and
   the exact `PROCEED` interaction.

No package mutation, presenter run, or phone action belongs to this Plan's
acquisition transaction.
