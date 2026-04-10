# LLP 0013: IPC Mechanisms for Expose

**Type:** Research
**Status:** Draft
**Systems:** OS, Compositor, Security
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-04-10
**Related:** LLP 0002, LLP 0004, LLP 0007, LLP 0008

## Summary

Expose has three IPC traffic classes with very different requirements: (1) app-to-render-service fast-path updates at 120Hz, (2) app-to-system-service requests (permissions, notifications, sensors) at low-to-moderate frequency, and (3) service-to-service coordination. This document evaluates the candidate IPC mechanisms and recommends a layered approach.

## The three traffic classes

| Path | Frequency | Payload | Latency budget | Key constraint |
|------|-----------|---------|----------------|----------------|
| App to render service fast path | 120 Hz (8.3ms budget) | Layer transactions, motion metadata, or future scene-graph diffs; 10-500 KB | < 1ms | Zero-copy; must not block render thread |
| App to system services | Sporadic, 1-100/sec | Structured messages, 0.1-10 KB | < 5ms | Capability enforcement per call |
| Service to service | Varies | Structured messages | < 5ms | Discoverable, introspectable |

## D-Bus

D-Bus is a message bus daemon. Every IPC message routes through the `dbus-daemon` process: sender serializes to the D-Bus wire format, writes to a Unix socket, the daemon reads it, looks up the destination, writes it to the destination's socket, the destination deserializes. Method calls, signals (pub/sub), and property reads are the three primitives.

**Performance.** Round-trip latency for a method call is typically 50-200 us on modern hardware. Throughput tops out around 50,000 messages/sec on fast hardware. The bottleneck is the daemon hop: every message crosses two process boundaries and gets copied twice (sender-to-daemon, daemon-to-recipient). The wire format (marshalled variant types) adds serialization overhead.

**systemd integration.** systemd uses D-Bus as its control interface (systemctl talks to systemd via D-Bus). Socket activation, service lifecycle management, and logind all expose D-Bus APIs. Using D-Bus for Expose's system services gets free interop with systemd's service management.

**Capability/policy support.** D-Bus has a policy system: XML rules in config files that restrict which connections can own names, call methods, or emit signals. Policies are UID/GID-based. This is coarser than Expose's capability model (per-app, per-resource grants), but could be extended: a capability daemon could act as a D-Bus policy enforcement point, intercepting calls and checking the caller's capability tokens.

**Known problems.** XML introspection format is verbose. The specification is complex (~200 pages). Head-of-line blocking in the daemon: a slow consumer can back up the bus. No zero-copy path for large payloads.

**Rust ecosystem.** `zbus` is a pure-Rust async D-Bus implementation with good ergonomics. It avoids the C libdbus dependency entirely.

**Verdict.** Good for system service IPC (traffic class 2 and 3). Not suitable for compositor fast-path updates (traffic class 1) due to latency and the daemon hop.

## Android Binder

Binder is a kernel driver (`/dev/binder`) that provides synchronous IPC with shared memory. The sender writes a transaction to the kernel driver; the kernel copies the data into a memory-mapped region in the receiver's address space (one copy, not two). Reference counting is kernel-managed, enabling cross-process object references.

**Why Android built it.** D-Bus was too slow for Android's IPC needs (hundreds of services, high-frequency communication with SurfaceFlinger). Binder's single kernel copy (vs D-Bus's two userspace copies through a daemon) cuts latency roughly in half. Binder also provides UID-based caller identification enforced by the kernel, which Android's permission model depends on.

**Performance.** Round-trip latency is 5-15 us for small payloads, roughly 10x faster than D-Bus. Throughput can exceed 100,000 transactions/sec.

**Mainline Linux status.** Binder was merged into mainline Linux (drivers/android/binder.c) in 2015. It works without Android patches. However, it expects Android's UID-based security model and is rarely used outside Android. The userspace libraries (libbinder) are Android-specific C++.

**Fit for Expose.** Binder's performance is excellent, and the main cost is taking on Android's IPC model and writing new userspace bindings. It is a kernel driver with Android-shaped assumptions, but it also gives Expose a strong control plane: kernel-verified caller identity, good latency, and a clean place to hang capability checks. If Android compatibility is ever pursued in the future, having Binder available in the kernel would be a secondary benefit rather than the primary reason to choose it.

## Unix domain sockets

Raw Unix domain sockets (`AF_UNIX`, `SOCK_STREAM` or `SOCK_SEQPACKET`) with a custom protocol. No daemon, no bus: direct connection between two processes. File descriptor passing via `SCM_RIGHTS` enables zero-copy buffer handoff (pass a dmabuf FD rather than copying data).

**Performance.** Round-trip latency is 2-10 us for small messages (comparable to Binder). Throughput depends on the protocol but can exceed 500,000 messages/sec for small payloads over `SOCK_SEQPACKET`. The key advantage over D-Bus: no daemon hop, no marshalling overhead beyond what your protocol requires.

**Complexity.** You design the wire protocol. This is both the advantage (optimize for your exact needs) and the cost (no free introspection, discovery, or type safety). For a custom OS where you control both sides, this is acceptable.

**Verdict.** Strong baseline for structured service IPC. Can match Binder performance without a kernel driver. Combine with shared memory for bulk data.

## Shared memory (memfd + futex)

For the render service path (traffic class 1), the dominant cost is data transfer, not signaling. Shared memory eliminates copying entirely.

**Mechanism.** `memfd_create()` creates an anonymous file in memory. Both processes `mmap()` it. The app writes compositor fast-path metadata into the shared region; the render service reads it. Synchronization uses `eventfd` (for signaling "new data available") or futexes (for fine-grained locking on specific regions).

**Performance.** Effectively zero-copy. The only IPC cost is the synchronization signal: an `eventfd` write+read is under 1 us. For a 100 KB compositor metadata update at 120 Hz, this avoids 12 MB/sec of unnecessary copies.

**Design pattern.** A ring buffer or double-buffer in shared memory. The app writes the next frame's metadata update into one slot; the render service reads from the other. An `eventfd` signals "slot ready." No locks on the hot path if the protocol is designed correctly (producer-consumer with atomic flip).

**This is the natural transport for Expose's compositor fast path.** LLP 0008 narrows v1 to layer/surface transactions and motion metadata rather than full scene-graph submission. LLP 0007 keeps scene-graph submission as a later option. Either way, shared memory is the natural bulk transport: the hot-path arena lives in shared memory, apps write metadata into it, and the render service reads it. The IPC is the signaling, not the data transfer.

## io_uring

`io_uring` is a kernel interface for asynchronous I/O using shared memory ring buffers between userspace and the kernel. Some projects (notably LKMM and experimental message-passing frameworks) have explored using io_uring's submission/completion queue pattern for IPC.

**State of the art.** io_uring for IPC is experimental. The main idea: two processes share io_uring rings, submitting work items that the other process completes. This avoids syscalls on the fast path (submissions and completions are memory writes to the shared rings). Latency could theoretically be sub-microsecond.

**Concerns.** io_uring has had a significant number of security vulnerabilities (it exposes a large kernel attack surface). Several container runtimes and cloud providers disable it. For a security-conscious mobile OS, this is a real concern. The IPC use case is also not io_uring's primary design goal, so the API is awkward for structured message passing.

**Verdict.** Interesting for future investigation, but not mature or secure enough to build on today. The shared-memory + eventfd approach achieves similar performance with a smaller attack surface.

## Rust IPC frameworks

| Library | What it does | Fit |
|---------|-------------|-----|
| **zbus** | Pure-Rust async D-Bus client/server | Best option if we use D-Bus for system services |
| **tarpc** | Rust RPC framework (serde-based, async) | Good ergonomics, but transport-agnostic (you pick sockets/shmem) |
| **Cap'n Proto (capnp)** | Zero-copy serialization + RPC | Compelling for compositor fast-path metadata: zero-copy reads from shared memory, schema evolution, capability-based RPC built into the protocol |
| **Flatbuffers** | Zero-copy serialization (no RPC) | Alternative to Cap'n Proto for the serialization layer |

**Cap'n Proto deserves attention.** Its wire format is designed to be read directly from memory without deserialization (zero-copy). If the compositor fast-path arena in shared memory uses Cap'n Proto encoding, the render service can read layer or future scene-graph metadata without any parsing or copying. Cap'n Proto also has a capability-based RPC system (object capabilities over the wire), which aligns with Expose's security model.

## Capability enforcement in the IPC layer

Expose's security model (LLP 0002, section 7) requires per-app, per-resource capability checks. The IPC layer must either enforce capabilities itself or delegate to a capability service.

**D-Bus approach.** D-Bus policies are static XML rules based on UID/GID, too coarse for dynamic capability grants. A capability broker service could sit on the bus: apps call the broker to obtain capability tokens, then present tokens when calling system services. The system service validates the token before proceeding. This adds one extra round-trip for the first call (token acquisition) but tokens can be cached.

**Binder approach.** Binder provides kernel-verified caller UID on every transaction. Android's permission system checks the caller UID against a permission database. This is robust but UID-granularity, not capability-granularity.

**Shared memory approach.** For the render service path, capability enforcement is simpler: the render service validates that a layer transaction or scene-graph fragment only references resources (textures, regions, surfaces) the app is authorized to use. This is a validation step in the render service, not an IPC-layer concern.

**Recommended pattern.** The capability daemon issues scoped, revocable tokens. System services validate tokens on each call. Binder is the preferred control-plane transport, carrying the caller identity and token-bearing request. If a non-Binder transport is ever used for a specific subsystem, it still needs an equivalent reliable caller-identity mechanism (`SO_PEERCRED`, kernel mediation, or similar).

## Decision

A two-layer IPC architecture:

**Layer 1 — Compositor fast-path side channel (shared memory + eventfd).** A per-app shared memory arena where the app writes high-rate render metadata and the render service reads it. In v1 this means layer/surface transactions and motion descriptors from LLP 0008; a future scene-graph protocol from LLP 0007 could reuse the same substrate. Signaling via `eventfd`. Encoding via Cap'n Proto or Flatbuffers for zero-copy reads. This is the hot path; it must be under 1ms per frame including all overhead.

**Layer 2 — System service IPC (Binder).** Binder for all app-to-system-service and service-to-service communication. 5-15 us latency, kernel-verified caller identity. Requires building a Rust Binder userspace stack (kernel ioctl bindings, service manager, serialization format, interface definition macros). This is a one-time investment of a few months that pays off in performance and security for every service interaction.

**D-Bus for systemd internals only.** systemd exposes its APIs over D-Bus. We use D-Bus (via zbus) to talk to systemd, but apps and Expose services use Binder.

**Why Binder over D-Bus for service IPC.** Performance (10-40x faster), stronger security (kernel-verified caller identity vs socket-based), and a clean design that stands on its own merits for Expose's native IPC needs. If Android compatibility is ever pursued in the future, having Binder as native IPC would also simplify that bridge — but this is a secondary benefit, not a driving reason. The cost is building the Rust userspace stack, but this is a one-time investment aligned with Expose's performance-first principle (LLP 0004).

**Why not a single mechanism.** No single IPC mechanism serves both traffic classes well. Shared memory side channels are the only realistic way to handle 120Hz compositor-path updates cheaply, but they are too unstructured for service discovery, capability management, and revocation. Binder is the right control plane for those responsibilities, and it can also set up and authorize the shared-memory side channels.

## Open questions

1. **Cap'n Proto vs Flatbuffers for the compositor fast-path wire format.** Cap'n Proto has capability-based RPC built in; Flatbuffers is simpler and more widely used. Which matters more for layer/motion metadata and any future scene-graph protocol?

2. **D-Bus session bus vs custom bus.** Should Expose run the standard D-Bus session bus, or a custom bus instance with tighter security defaults?

3. **Wayland protocol for non-Expo apps.** The fallback Wayland path for native apps (and potentially Android compat apps, if that is pursued in the future) is itself an IPC mechanism (Unix socket + dmabuf FDs). How does this interact with the render service's shared-memory fast path?

4. **Capability token format.** What does a capability token look like? A signed JWT-like structure? A kernel-backed file descriptor (like Capsicum capabilities)? An index into a kernel-managed capability table?
