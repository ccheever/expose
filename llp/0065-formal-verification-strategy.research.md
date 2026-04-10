# LLP 0065: Formal Verification Strategy for Critical System Components

**Type:** Research
**Status:** Draft
**Systems:** Security, IPC, Drivers, Kernel, Correctness
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-09
**Revised:** 2026-04-09 (expanded to cover OTA/update-state correctness)
**Related:** LLP 0005, LLP 0013, LLP 0021, LLP 0063, LLP 0068

## Summary

LLP 0063 (Adaptive Driver Architecture) and LLP 0013 (IPC Mechanisms) both commit Exposé to shared-memory ring buffer communication between the kernel, drivers, and user-space services. LLP 0068 (OTA System Updates) also commits Exposé to a high-stakes slot-state machine governing boot-success commit, rollback, and migration gates. These are exactly the sorts of protocol-heavy mechanisms that fail catastrophically when they are "locally plausible" but globally wrong. Linux's own `io_uring` subsystem is a warning here: concurrent shared-memory protocols are one of the hardest classes of systems software to get right, and `io_uring` has been a persistent source of security vulnerabilities since its introduction. Google disabled `io_uring` by default on Android and ChromeOS in 2023 after a sustained flow of high-severity CVEs.

Exposé has an opportunity to avoid that fate because it is starting fresh and because Rust (LLP 0005) mechanically prevents the largest class of `io_uring`-style bugs at compile time. But Rust does not prevent protocol-level races, logic bugs, or memory-ordering mistakes in unsafe code. For the critical core — ring buffers, the capability broker, Binder bindings, and kernel shims — Rust alone is not enough.

This document surveys the available verification and correctness techniques and recommends a layered strategy:

1. **Rust by default** (already required by LLP 0005)
2. **TLA+ or Alloy for protocol-level verification** of ring buffers, capability leases, mode-transition signaling, and OTA slot-state transitions
3. **Loom and weak-memory litmus testing** for implementation-level atomic ordering
4. **Kani for Rust bounded model checking** of the critical core and update-state validators
5. **Verus for functional correctness** on the very load-bearing pieces (optional, high effort)
6. **Continuous fuzzing** (syzkaller-equivalent) of the kernel/user boundary
7. **Target-device conformance testing** for bootloader / AVB / boot-control behavior
8. **Security review and audit** for the small C kernel shims

The goal is not formal verification of the entire OS. The goal is to apply the strongest practical technique to each layer of the critical security and concurrency path, in a way that catches the specific bug classes that have historically hurt systems like `io_uring`. Formal methods stop at the bootloader / firmware boundary, so hardware conformance testing is part of the verification story rather than an optional afterthought.

## Motivation

### What has actually gone wrong with io_uring

`io_uring`, added to Linux in 5.1 (2019), is a shared-memory ring buffer interface for asynchronous I/O submission and completion. It is conceptually similar to what Exposé's ring buffer architecture proposes. Since its introduction, it has accumulated dozens of CVEs, including several rated critical. The pattern of bugs is informative:

- **Use-after-free on completion callbacks.** Work completes out of order from submission; reference counts are tricky when operations can be cancelled, timed out, or linked. Multiple CVEs in this category (CVE-2022-2585, CVE-2022-2964, CVE-2023-2008, etc.).
- **Race conditions between submission and cancellation.** A caller submits a request and then cancels it; the cancellation races with the completion. Several CVEs.
- **Signal handling edge cases.** `io_uring` interacts with signals in complex ways, and several bugs stem from assumptions that do not hold when a syscall is interrupted.
- **Privilege escalation via crafted submission queue entries.** Specific operations (`IORING_OP_*`) have subtle permission check requirements; missing one lets an unprivileged user escalate.
- **Fixed-file and registered-buffer lifecycle bugs.** Resources that the kernel holds on behalf of user space need careful reference counting; several CVEs in this area.

The common thread: **these are bugs in the protocol, not in any one function.** They come from complex concurrent interactions between operations, lifetimes, and states. Type-system-level safety (the kind C does not provide) would prevent some of them, but not all. Even a hypothetical memory-safe rewrite of `io_uring` would still have logic bugs, race conditions, and protocol bugs unless the design itself was verified.

### What Exposé inherits and what it does not

Exposé plans to build its own ring buffer implementation (LLP 0013, LLP 0063) rather than using Linux's `io_uring`. This is important because:

- We control the scope. Linux's `io_uring` has grown to support dozens of operations with complex interactions. Exposé's ring buffer has a narrow purpose: zero-copy producer/consumer data flow with interaction-mode-aware signaling. A small surface is an auditable surface.
- We control the language. The entire user-space side is Rust (LLP 0005). This eliminates use-after-free, double-free, and data-race bug classes at compile time.
- We control the deployment. Phone-scale deployment is smaller than data-center deployment, and Exposé does not have to defend against adversaries the way `io_uring` does (multi-tenant cloud, hostile container escapes). But: the kernel/user-space boundary is still a trust boundary, and user apps on the device are still partially adversarial.

What we do not inherit for free:

- **Protocol correctness.** The ring buffer protocol — write position advancement, read position advancement, memory ordering, the producer-consumer handshake — needs to be proven correct or it will have the same class of bugs `io_uring` has.
- **Memory ordering.** Rust prevents data races on `Send`/`Sync` types, but atomics with the wrong memory ordering (`Relaxed` where `Acquire`/`Release` was needed) are not caught by the compiler and are notoriously hard to debug.
- **`unsafe` blocks.** Any shared-memory ring buffer implementation has to use `unsafe` at some point (raw pointer dereferences, direct atomic operations, manual lifetime management of shared memory). The `unsafe` blocks are where Rust's guarantees stop and careful reasoning begins.
- **Kernel shims.** The small C kernel modules that own hardware interrupts and ring buffer writes (LLP 0063) are not Rust. They are the most exposed attack surface, and they need separate treatment.

## Landscape of techniques

### Type-system-level memory safety (Rust)

**Effort:** Already baseline for Exposé.
**Catches:** Use-after-free, double-free, data races on safe types, null pointer dereferences, uninitialized reads, most buffer overflows.
**Misses:** Logic bugs, protocol-level races, memory-ordering mistakes, bugs inside `unsafe` blocks, FFI boundary issues.

Rust's ownership model prevents the largest class of bugs that have affected `io_uring`. This is the foundation, not the end of the story. LLP 0005 already commits to Rust; this RFC proposes additional techniques layered on top for the critical core.

### TLA+ and Alloy: protocol-level verification

**Effort:** Days to weeks to specify a protocol; model checking is automated after.
**Catches:** Concurrency races, deadlocks, protocol invariant violations, subtle interleaving bugs. Finds the bugs that only appear under specific thread schedules.
**Misses:** Bugs in the concrete implementation. TLA+ proves the *design* is correct; it does not prove that Rust code correctly implements the design.

**TLA+** is a specification language developed by Leslie Lamport. You write a mathematical model of a concurrent system — variables, actions, invariants — and the model checker (`TLC`) exhaustively explores all possible interleavings up to a bound to verify the invariants hold. It is the tool of choice for concurrent protocol verification at organizations that use it — Amazon S3 and DynamoDB, Microsoft Azure Cosmos DB, MongoDB, and others use TLA+ to verify distributed and concurrent protocols.

A TLA+ spec for Exposé's ring buffer models the producer and consumer as **separate concurrent processes** — this is TLA+'s core value, and the reason it catches bugs that unit tests miss. A minimal but meaningful spec:

```
------------------------------ MODULE RingBuffer ------------------------------
EXTENDS Integers

CONSTANTS Capacity, Values
VARIABLES write_pos, read_pos, buffer, producer_local, consumer_local

\* Producer and consumer are separate processes that interleave freely.
\* TLC explores every legal interleaving.

vars == <<write_pos, read_pos, buffer, producer_local, consumer_local>>

Init == /\ write_pos = 0
        /\ read_pos = 0
        /\ buffer = [i \in 0..Capacity-1 |-> "empty"]
        /\ producer_local = "idle"
        /\ consumer_local = "idle"

\* --- Producer steps (kernel shim / driver daemon) ---

ProducerWrite(val) ==
    /\ (write_pos - read_pos) < Capacity          \* capacity check
    /\ buffer' = [buffer EXCEPT ![write_pos % Capacity] = val]
    /\ producer_local' = val                        \* stage the write
    /\ UNCHANGED <<write_pos, read_pos, consumer_local>>

ProducerPublish ==
    /\ producer_local # "idle"
    /\ write_pos' = write_pos + 1                   \* release: advance write_pos
    /\ producer_local' = "idle"
    /\ UNCHANGED <<read_pos, buffer, consumer_local>>

\* --- Consumer steps (compositor / user-space service) ---

ConsumerRead ==
    /\ write_pos > read_pos                         \* acquire: observe write_pos
    /\ consumer_local' = buffer[read_pos % Capacity]
    /\ UNCHANGED <<write_pos, read_pos, buffer, producer_local>>

ConsumerAdvance ==
    /\ consumer_local # "idle"
    /\ read_pos' = read_pos + 1
    /\ consumer_local' = "idle"
    /\ UNCHANGED <<write_pos, buffer, producer_local>>

\* --- System ---

Next == \/ \E v \in Values: ProducerWrite(v)
        \/ ProducerPublish
        \/ ConsumerRead
        \/ ConsumerAdvance

\* --- Invariants TLC checks across every interleaving ---

NoOverwrite   == (write_pos - read_pos) <= Capacity
NoUnderread   == read_pos <= write_pos
NoPartialRead == consumer_local # "idle" =>
                    consumer_local \in Values    \* never see "empty"
=============================================================================
```

This demonstrates why TLA+ matters: the `ProducerWrite` / `ProducerPublish` split models the two-step pattern (write slot contents, then advance `write_pos` with release semantics). TLC explores every interleaving of these steps with the consumer's `ConsumerRead` / `ConsumerAdvance` and verifies that the consumer never observes a partially-written slot — the exact class of bug that has caused real CVEs in io_uring.

A production spec for Exposé's ring buffer would additionally model:

- The eventfd wake/sleep mechanism (can a consumer sleep forever while data is available?)
- Mode-transition interleaving (Active→Attentive while a spin-wait is in progress)
- Generation ID changes on crash recovery (does a restarted producer race with a stale consumer?)
- The interaction between the kernel shim (producer) and user-space consumer across the trust boundary

**Alloy** is a related but different tool: a lightweight modeling language for relational specifications, with a bounded model checker. Alloy is usually easier to learn than TLA+ but less widely adopted for concurrent protocol work. Either would work for the ring buffer spec.

**Recommendation:** TLA+ for the critical protocols (ring buffer, capability lease lifecycle, mode transitions). Keep the specs in the source tree alongside the Rust implementations. Run the model checker in CI.

### Loom and weak-memory litmus testing

**Effort:** Moderate. More expensive than ordinary unit tests, cheaper than full proofs.
**Catches:** Wrong `Acquire`/`Release`/`SeqCst` choices in concrete Rust code, missed wake-up races in lock-free code, reorderings that only appear under unusual schedules.
**Misses:** Bugs outside the modeled Rust code. Large-state-space behaviors that are not captured by the harness.

TLA+ is excellent for proving the protocol shape, but LLP 0063's ring buffer risk is not only "did we design the right protocol?" It is also "did the actual Rust atomics use the right ordering on ARM64?" That is a different question.

For the implementation-level memory-order problem, Exposé should add a tool such as **Loom** for Rust concurrency testing:

- Build the ring buffer core against Loom's atomics in test mode.
- Exhaustively explore small producer/consumer interleavings.
- Assert that the consumer never observes partially-written slots.
- Assert that wake/sleep state transitions cannot lose a wake-up.
- Assert that generation changes on ring teardown cannot race with stale reads from the old mapping.

This is the missing bridge between:

- **TLA+** proving that a protocol with acquire/release edges is sound, and
- the real Rust code choosing the correct atomic operations.

If a kernel shim ever grows beyond simple locked handoff into custom lock-free atomics, the kernel side should also gain **LKMM / herd7-style litmus tests**. The preferred v1 policy, however, is to keep kernel shims simple enough that the weak-memory burden stays primarily on the Rust side.

**Recommendation:** TLA+ for the abstract protocol, Loom for the concrete Rust atomic implementation, Kani for bounded functional properties and safety invariants.

### Kani: Rust bounded model checking

**Effort:** Hours to days per proof obligation. Integrates with `cargo`.
**Catches:** Bugs reachable in bounded-length executions. Race conditions in concurrent code up to a thread-interleaving bound. Invariant violations. Arithmetic errors.
**Misses:** Bugs that require longer executions than the bound. Issues outside the Rust code under test.

[Kani](https://github.com/model-checking/kani) is an open-source model checker for Rust developed primarily by AWS. It uses symbolic execution and SMT solving to prove that Rust code satisfies assertions for all inputs up to a specified bound. Kani is used in production at AWS for Firecracker (microVM) and s2n-quic (QUIC implementation) to verify critical correctness properties.

For Exposé's ring buffer, you'd annotate the Rust code with proof harnesses:

```rust
#[cfg(kani)]
mod verification {
    use super::*;

    #[kani::proof]
    fn ring_buffer_fifo_ordering() {
        let mut ring: RingBuffer<u32, 8> = RingBuffer::new();
        
        // Kani symbolically chooses any legal sequence of writes and reads
        let v1: u32 = kani::any();
        let v2: u32 = kani::any();
        
        ring.write(v1).unwrap();
        ring.write(v2).unwrap();
        
        let r1 = ring.read().unwrap();
        let r2 = ring.read().unwrap();
        
        // Property: FIFO ordering
        assert_eq!(r1, v1);
        assert_eq!(r2, v2);
    }

    #[kani::proof]
    fn ring_buffer_never_corrupts_on_overflow() {
        let mut ring: RingBuffer<u32, 4> = RingBuffer::new();
        
        // Fill to capacity
        for i in 0..4u32 {
            ring.write(i).unwrap();
        }
        
        // Further writes must fail, not corrupt state
        let result = ring.write(99);
        assert!(result.is_err());
        
        // Reads should still return the original values in order
        for i in 0..4u32 {
            assert_eq!(ring.read().unwrap(), i);
        }
    }
}
```

Kani is more limited than TLA+ for reasoning about concurrency — concurrent proofs require explicitly modeling thread interleavings with Kani's concurrency primitives, and the bound can be restrictive. But Kani has a key advantage: **it verifies the actual Rust code**, not a separate specification. This catches the "the spec is correct but the implementation diverges" bugs.

**Recommendation:** Kani for the ring buffer implementation's bounded safety properties, the capability broker's token validation, and the Binder serialization layer. Not for everything — only for the core components where bugs would have security implications. Use Loom, not Kani, as the primary implementation-level tool for atomic-ordering exploration.

**Loom vs Kani boundary:** These tools solve different problems and should not be confused:

| | Loom | Kani |
|---|---|---|
| **What it does** | Enumerates actual thread interleavings of real Rust atomics | SMT-solves invariants over Rust code for all inputs up to a bound |
| **Best for** | "Did I pick the right `Ordering` on this `AtomicU64`?" | "Does this function preserve FIFO ordering for all input sequences of length ≤ N?" |
| **Concurrency** | First-class — explores schedules exhaustively | Possible but awkward — requires explicit interleaving harnesses |
| **Runs on** | The actual production Rust code (swapped atomics) | The actual production Rust code (via CBMC backend) |
| **Limitation** | Only explores interleavings the harness sets up | Bounded — misses bugs that need longer traces |

### Verus: functional correctness verification

**Effort:** High. Writing proofs often takes as long as writing the code, sometimes longer.
**Catches:** Functional correctness — the code does what the specification says it does, for all inputs, without bound.
**Misses:** Bugs in the specification itself. Performance bugs. Bugs in external code that the verified module calls.

[Verus](https://github.com/verus-lang/verus) is a Microsoft Research verification tool that adds ghost code and proof obligations to Rust. Unlike Kani (bounded model checking), Verus does unbounded verification — it proves properties for all possible inputs, not just inputs up to a size limit. It is more powerful but more expensive to use.

```rust
struct RingBuffer {
    buffer: Vec<u8>,
    write_pos: usize,
    read_pos: usize,
}

impl RingBuffer {
    #[verifier::external_body]
    fn atomic_write(&mut self, value: u8) -> (result: Result<(), Error>)
        requires
            (self.write_pos - self.read_pos) < old(self).buffer.len(),
        ensures
            self.write_pos == old(self).write_pos + 1,
            self.buffer[old(self).write_pos as int % self.buffer.len() as int] == value,
    {
        // ... implementation
    }
}
```

Verus is the right tool when the cost of a bug is catastrophic and the code is small enough to justify the effort. It is overkill for routine code.

**Recommendation:** Defer Verus adoption until Kani + TLA+ coverage is in place and a specific component proves to need stronger guarantees. It is the escalation path, not the default.

### Fuzzing (syzkaller-equivalent)

**Effort:** Low to set up. Runs continuously. No manual proof work.
**Catches:** Empirical bugs. Crashes, hangs, memory corruption observable at runtime. Especially good at finding edge cases that hand-written tests miss.
**Misses:** Bugs that do not manifest as crashes or obvious failures. Infrequent races that the fuzzer happens not to trigger.

[syzkaller](https://github.com/google/syzkaller) is Google's kernel fuzzer that has found hundreds of Linux vulnerabilities, including many `io_uring` bugs. It generates sequences of syscalls based on a description of the kernel ABI and runs them under various instrumentation to detect crashes, use-after-frees, data races, and more.

For Exposé, the equivalent targets would be:

- **The kernel shim's ioctl/sysfs/register interface.** Fuzz with malformed arguments, unexpected ordering, interrupted syscalls.
- **The ring buffer boundary.** Fuzz the producer side by writing crafted sequences to the shared memory; verify the consumer never panics, never misreads, never leaks memory.
- **The mode-transition mechanism.** Fuzz rapid mode changes, concurrent with ring buffer activity.
- **The capability broker interface.** Fuzz permission requests with edge-case inputs.

Fuzzing is not a substitute for the verification techniques above — it finds bugs by exploration, not by proof — but it is the single most effective way to find real-world bugs in kernel interfaces, and it runs essentially for free once set up.

**Recommendation:** Set up a fuzzer (can be a fork/adaptation of syzkaller, or a simpler custom Rust fuzzer for user-space components) early. Run it continuously in CI. Any crash is P0.

### Manual audit

**Effort:** Variable. Hours to days per audit session per component.
**Catches:** Design issues, logic errors, unclear specifications, missing documentation.
**Misses:** Bugs that are not obvious on reading. Subtle concurrency issues.

The small C kernel shims (LLP 0063, target < 2000 lines per subsystem) are the one place Exposé has non-Rust code that handles a trust boundary. They cannot be verified with Rust type system guarantees. The practical answer is **aggressive manual audit** plus fuzzing.

Audit process for each kernel shim:

- Every `unsafe` pointer dereference is explicitly justified in a comment.
- Every IOMMU operation is explained (why it is needed, what happens on failure).
- Every interrupt handler is reviewed for reentrancy safety.
- The hardware-to-memory path is mapped end to end, showing how a bad hardware response cannot corrupt kernel memory.
- External security review for critical shims (touch, modem) before shipping.

## What Exposé should verify

Not every component in Exposé needs formal verification. The question is: where do bugs have security implications, and where would a bug be expensive to find in production?

### Tier 1: Must verify

These components are load-bearing for the security and correctness of the entire system. Bugs here are exploitable.

| Component | Technique |
|-----------|-----------|
| Shared-memory ring buffer (Rust impl) | TLA+ protocol spec + Loom tests + Kani proofs + fuzzing |
| Mode-transition broadcast and wake mechanism | TLA+ protocol spec + Loom tests if implemented with lock-free Rust atomics |
| Capability broker token validation | Kani proofs + manual audit |
| Binder userspace binding (Rust) | Kani proofs on serialization, fuzzing on message handling |
| Kernel shim for each driver subsystem | Manual audit + fuzzing + small LoC budget |
| App package signature verification | Kani proofs + fuzzing |
| OTA slot state machine, boot-success commit, and migration gate | TLA+ protocol spec + Kani proofs on state validators + fuzzing of updater inputs and interrupted-update edges + target-device conformance tests for AVB / rollback-index / boot-control behavior |

### Tier 2: Should verify where possible

These components are important but bugs are generally not directly exploitable.

| Component | Technique |
|-----------|-----------|
| Gesture recognition state machine | TLA+ if concurrency is involved, otherwise property-based testing |
| Scene graph serialization | Fuzzing, Kani if the hot path is small |
| Notification routing | Property-based testing |
| Clipboard and drag-and-drop security | Manual review, fuzzing |

### Tier 3: Do not verify formally

Most application-level code, UI code, and high-level system services. Standard testing (unit, integration, property-based) is sufficient. Trying to verify these is a poor return on effort.

## Integration with the development process

Formal verification is only useful if it catches bugs *before* they ship. That requires integration with everyday development, not as an afterthought.

### CI integration

- **TLA+ specs are part of the source tree** under `verification/tla/`. A CI job runs `TLC` on each spec on every PR that touches a verified component. Spec changes that cause the model checker to report a new counterexample block the PR.
- **Loom tests live in the same crate as the concurrent Rust code** and run in CI on every PR that touches ring-buffer or mode-transition logic. Reduced-state harnesses are acceptable; missing Loom coverage on a lock-free component is not.
- **Kani proofs are in the same crate as the code they verify**, guarded by `#[cfg(kani)]`. A CI job runs `cargo kani` on each critical crate. Failing proofs block the PR.
- **Fuzzers run continuously** on a dedicated machine or cloud resource. Crash reports go directly to the security triage queue.
- **Boot/update conformance suites run on real target hardware** (or faithful vendor test rigs) for release candidates and periodically on nightly builds. This is where Exposé validates boot-control block semantics, AVB rollback-index behavior, and "failed new slot reverts cleanly" behavior that no Rust proof can establish on its own.
- **Audit status is tracked** in a file (`verification/audit-status.md` or similar) listing each shim, its last audit date, and outstanding issues.

### When verification fails

The verifier saying "no" is usually correct — it has found a real bug. The response should be:

1. Understand the counterexample or crash. Treat it as a real bug until proven otherwise.
2. Fix the bug in the code, not in the specification, unless the specification is demonstrably wrong.
3. Re-verify. Commit the fix and the verification result together.
4. Add a regression test if appropriate.

Do not "suppress" or "ignore" verification failures. The whole value of the effort is to stop making the specific class of bug the verifier catches.

### When to escalate effort

Start with the cheapest technique that could catch a bug class, and escalate only if it is insufficient:

1. Start with Rust's type system and standard testing.
2. If the code is security-critical and has concurrent behavior, add a TLA+ spec.
3. If the Rust implementation is subtle, add Kani proofs for the critical properties.
4. If a specific property cannot be expressed in Kani's bounded model, consider Verus.
5. If bugs keep slipping through despite these, add manual audit.

## Relationship to other LLPs

- **LLP 0005 (Primary Language: Rust).** This RFC depends on Rust being the baseline. Without Rust's memory safety, the verification effort would need to be enormously larger.
- **LLP 0013 (IPC Mechanisms).** The shared-memory ring buffer described in LLP 0013 is the first and most important Tier 1 component. Its protocol should be specified in TLA+ and its Rust implementation checked with Kani.
- **LLP 0021 (Capability Broker).** The capability broker issues scoped leases and handles. Its token validation logic should be Kani-verified. Its protocol interactions with system services might warrant a TLA+ spec.
- **LLP 0063 (Adaptive Driver Architecture).** The mode-transition broadcast mechanism, the kernel shim interaction with the ring buffer, and the adaptive signaling protocol all fall into Tier 1. The kernel shims themselves require manual audit plus fuzzing because they are not Rust.
- **LLP 0068 (OTA System Updates).** The updater / bootloader handshake, slot-commit protocol, rollback-state transitions, and rollback-safe migration gate are Tier 1 correctness work. A bug here can brick devices or silently violate rollback guarantees. TLA+ and Kani can cover Exposé-controlled state machines; target-device conformance testing has to cover the bootloader / AVB half.
- **LLP 0020 (App Trust & Developer Identity).** Signature verification logic is security-critical and should be Kani-verified.

## Open questions

1. **Which TLA+ community ecosystem to adopt?** The standard is Leslie Lamport's TLA+ with `TLC` for model checking, plus TLAPS for theorem proving. PlusCal — a higher-level imperative syntax that *translates* to TLA+ for use with TLC — is worth considering; it is essentially "TLA+ for engineers who think in pseudocode" and lowers the learning curve for contributors who are not formal-methods specialists. There is also Apalache, an alternative model checker for TLA+ that handles some patterns `TLC` struggles with (e.g., symbolic model checking of unbounded state spaces). Decision needed before the first protocol spec is written.

2. **How much Kani coverage is the right target?** 100% coverage of Tier 1 components is unrealistic. 0% is insufficient. A middle ground is per-component "must prove these properties" lists. Specific list needs to be developed alongside the component implementations.

3. **Continuous fuzzing infrastructure.** Building and running a syzkaller-equivalent requires ongoing maintenance. Is this something a small team can sustain, or should we integrate with an existing fuzzing-as-a-service provider (OSS-Fuzz, for instance)?

4. **External audit budget.** Manual security audit of kernel shims by external reviewers costs money. What is the right cadence — one audit before major releases? Continuous? What is the budget?

5. **Verus adoption trigger.** Verus is significant additional effort. What is the concrete condition that would make us adopt it? A specific CVE class? A component we cannot verify with Kani?

6. **Proof decay.** Formal proofs can become wrong when the code changes in subtle ways. How do we ensure proofs stay valid across refactors? CI is the first line of defense; a cultural discipline ("proofs are part of the code, not documentation") is the second.

## References

- Leslie Lamport, "Specifying Systems: The TLA+ Language and Tools for Hardware and Software Engineers" — the canonical TLA+ reference.
- Amazon's use of TLA+ in S3 and DynamoDB: https://lamport.azurewebsites.net/tla/formal-methods-amazon.pdf
- Kani: https://github.com/model-checking/kani
- Verus: https://github.com/verus-lang/verus
- Alloy: https://alloytools.org/
- syzkaller: https://github.com/google/syzkaller
- `io_uring` CVE history: https://cve.mitre.org/cgi-bin/cvekey.cgi?keyword=io_uring
- Google disabling `io_uring`: https://security.googleblog.com/2023/06/learnings-from-kctf-vrps-42-linux.html
- RustBelt (formal soundness proof of Rust's type system): https://plv.mpi-sws.org/rustbelt/
- seL4 formal verification: https://sel4.systems/Info/FAQ/proof.pml
- LLP 0005: Primary Language
- LLP 0013: IPC Mechanisms
- LLP 0020: App Trust and Developer Identity
- LLP 0021: Capability Broker and System Service Model
- LLP 0063: Adaptive Driver Architecture
