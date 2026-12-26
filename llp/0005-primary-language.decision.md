# LLP 0005: Primary Implementation Language

**Type:** Decision
**Status:** Accepted
**Systems:** OS, Kernel, Runtime, Graphics
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-12-26
**Related:** LLP 0002, LLP 0004, LLP 0141, LLP 0170

> **Scope (2026-12-26).** This decision applies to the original Linux-based
> Expose. For Expose2-Astra, [LLP 0170](./0170-expose2-astra.decision.md#direction)
> selects Laser, starting with Laser S.

## Decision

**Rust is the primary implementation language for Expose.** All core OS components — kernel modules, system services, compositor, runtime, and system frameworks — are written in Rust by default.

A **thin C ABI layer** is exposed at key system boundaries so that drivers, native modules, and third-party system components can be written in C, C++, Zig, Swift, or any language with C FFI.

## Context

Expose is a greenfield mobile OS (LLP 0002). We need a primary language for
the core system — the code *we* write and maintain. This is distinct from the
app-framework decision: Exact is the primary UI substrate, Exact Native uses
Rust for no-JS UI roots, and JS/Hermes remains available through Exact's JS
profiles and the secondary Expo/React Native tier (LLP 0141).

The candidates considered were Rust, C++, Swift, and Zig.

## Rationale

### Why Rust

1. **Memory safety without a garbage collector.** The borrow checker eliminates use-after-free, double-free, buffer overflow, and data-race bugs at compile time. These are the dominant classes of security vulnerabilities in systems code. Android's own data shows that memory safety bugs account for ~70% of high-severity security vulnerabilities, and Google is already adopting Rust in Android's kernel and system components for this reason.

2. **Performance parity with C/C++.** Rust compiles to native code with no runtime overhead. Zero-cost abstractions mean high-level patterns (iterators, pattern matching, generics) compile down to the same machine code as hand-written loops. This aligns with LLP 0004's principle that performance is foundational.

3. **Ecosystem momentum.** Rust has the largest and fastest-growing systems programming community. Crates exist for Vulkan bindings, Wayland protocols, input handling, cryptography, and most of the building blocks we need. The Linux kernel itself accepts Rust modules as of 6.1.

4. **Tooling.** Cargo provides a unified build system, package manager, and test runner. `clippy` catches common mistakes. `miri` detects undefined behavior. The toolchain is mature and cross-compiles to ARM targets out of the box.

5. **Hiring and community.** Rust consistently ranks as the most-loved language in developer surveys. A greenfield Rust OS project will attract strong contributors.

### Why not C++

C++ has the largest existing ecosystem for OS work, and every hardware vendor ships C++ SDKs. However:

- Memory safety is entirely the developer's responsibility. At the scale of an OS, this is a losing battle — decades of CVEs in C++ systems code prove this.
- The language is enormous and still growing. Subsetting it (e.g., "we use C++20 but not exceptions") creates friction and still doesn't solve the safety problem.
- Build systems (CMake, Bazel, etc.) are fragmented and painful compared to Cargo.

We still get full access to C++ libraries via the C ABI layer, so we don't lose the ecosystem — we just don't write new core code in C++.

### Why not Swift

Swift is a well-designed language with ARC-based memory management, but:

- Apple controls the language direction. Non-Apple platform support is improving but remains second-class.
- ARC has runtime overhead (reference counting) and can cause retain cycles. Rust's ownership model is both safer and faster.
- Swift is not battle-tested for OS kernel or low-level system work.
- The systems programming community around Swift is small compared to Rust.

Swift remains a first-class language for *apps* on Expose, and we may provide Swift-friendly bindings for system APIs.

### Why not Zig

Zig is compelling — simple, no hidden control flow, excellent C interop, and designed for exactly the kind of low-level work an OS needs. However:

- Zig is pre-1.0. The language and standard library are still changing. Betting the core of an OS on a pre-stable language is too much risk.
- The community and ecosystem are much smaller than Rust's.
- Zig's C interop advantage (importing C headers directly) is less important when we're writing new code rather than wrapping existing C codebases.

Zig is a great choice for native modules and drivers via the C ABI layer, and we should revisit this decision if Zig reaches 1.0 and the ecosystem matures.

## C ABI Interop Layer

The OS exposes a stable C ABI at defined system boundaries:

- **Driver interfaces.** Hardware drivers can be written in any language that speaks C FFI. This is critical because hardware vendors ship C/C++ code and we need to use it.
- **System service APIs.** Core system services (notifications, permissions, sensors, etc.) expose a C-callable interface so that native apps in any language can use them.
- **Native module interface.** Native module and language bindings use the
  versioned C ABI where FFI is required. Exact receives the primary binding
  over Expose's framework-neutral service contracts; an activated Expo/React
  Native adapter binds the same authority rather than defining it. Module
  authors can write in C, C++, Rust, Swift, or Zig.

The C ABI layer is intentionally thin — it defines calling conventions and data layout, not business logic. The implementation behind the ABI is Rust.

### Design principles for the ABI

1. **Opaque handles, not structs.** Pass handles (integers or pointers to opaque types) across the boundary, not complex structs. This keeps the ABI stable when internal representations change.
2. **Error codes, not exceptions.** C ABI functions return error codes. Rust code converts these to `Result` types internally.
3. **No allocator sharing.** Each side of the boundary owns its own allocations. Pass data by copy or by caller-allocated buffers, not by handing out pointers to internally-allocated memory.
4. **Versioned interfaces.** Each ABI surface carries a version number. Old versions remain supported for a deprecation period.

## Consequences

- **All core team members need to know Rust.** This narrows the hiring pool compared to C++, but the pool is growing fast and self-selects for strong systems programmers.
- **Compile times will be slower than C.** Rust's compile times are improving but remain a real cost. We should invest in incremental compilation, caching (`sccache`), and modular crate structure from day one.
- **`unsafe` will be necessary in some places.** Kernel interfaces, hardware registers, and some performance-critical paths will require `unsafe` blocks. We should establish clear guidelines: `unsafe` must be justified, documented, and encapsulated behind safe APIs.
- **C/C++ driver code works via the ABI.** We don't need to rewrite vendor drivers in Rust — they plug in through the C ABI layer.
