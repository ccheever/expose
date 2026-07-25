# LLP 0062: JavaScript Engine Strategy for Expose Apps

**Type:** Research
**Status:** Draft
**Systems:** Runtime, SDK, Performance, Security
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Revised:** 2026-07-25
**Related:** LLP 0002, LLP 0010, LLP 0016, LLP 0029, LLP 0031, LLP 0032, LLP 0141, LLP 0143, LLP 0144

> **Scope note (2026-07-22, LLP 0141):** This document now governs the **app
> tier only**. Exact Native and other no-JS profiles carry no JavaScript
> engine. Draft LLP 0144 proposes which system-UI surfaces, if any, use Exact
> Native; this document does not settle that placement.
> Correction (r2): **ibex is not an engine candidate.** Ibex (Exact LLP
> 0175/0180) is Exact's JS/TS *runtime layer* — it **embeds Hermes** behind a
> stable host ABI, and Exact's public runtime surface is Hermes-only by
> decision. The architecture therefore keeps three choices separate:
> execution profile (Contract Native/no-JS, Contract-on-JS,
> React-through-Exact, Expo/RN), runtime host layer (`ibex` for active Exact
> profiles, React Native's integration for a future Expo host, or a
> research-only Expose-owned direct embedding), and engine inside that layer.
> Hermes is the engine today; any V8 move remains separately gated by this
> document's analysis.
> It touches app bundles, AOT/HBC artifacts and cache keys (LLP 0032), and
> per-app isolation. Hermes per-app remains the standing default; the no-JS
> Contract Native profile sits outside the engine decision entirely.

> **Active sequencing note (2026-07-25):** Hermes is the engine embedded by
> `ibex` for Exact JS/TS profiles and the engine for Exact custom worklets.
> Exact Native/no-JS profiles carry no engine; their system-UI use remains a
> Draft LLP 0144 proposal. Expo/React Native remains a future secondary
> compatibility tier that also uses Hermes, but Fabric bring-up is not the
> current renderer-host gate. Exact commit
> `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` satisfies Draft LLP 0143's prior
> source/API precondition. That bounded Exact Native host Plan remains
> non-operative pending exact-byte review and owner acceptance, separately
> authorized acquisition/handoff and integration-input approval,
> implementation, and required host evidence. Expo-primary comparisons
> retained below are historical engine research for that future tier, not
> current sequencing.

## Summary

This document evaluates JavaScript engine options for Expose's JS-capable app and worklet profiles: **Hermes**, **V8**, **JavaScriptCore (JSC)**, and a small set of "other" engines. The central conclusion is:

- **Exact is not the JS engine question** — but the original reason given here ("a possible layout successor to Yoga") understated it. Exact is the primary app framework (LLP 0141); its Rust kernel is not a JS engine, and Exact-tier apps in JS profiles still need a JS/TS runtime for Contract and the React adapter. Active Exact JS profiles use Hermes through `ibex`, custom worklets use Hermes, and Contract Native/no-JS needs no engine at all. Direct embedding remains research, not an alternative current host path.
- **Hermes remains the best default engine for Expose today** because Exact already embeds it through `ibex`, custom worklets use it, and its startup time, memory footprint, and app size fit phone workloads. It is also the natural engine for the future Expo/React Native tier.
- **If Expose wants a JIT-capable engine, V8 is the only serious alternative worth prototyping.**
- **JSC is technically strong but strategically weak for Expose** because React Native has moved away from first-party JSC support and the WebKit/JSC release model is a worse fit for an OS-owned runtime.

The recommended engine-strategy direction (not current LLP 0143 implementation work) is:

1. keep **Hermes as the default JS/worklet engine**
2. design the runtime boundary so the engine is **swappable**
3. retain **V8** as a separately authorized, benchmark-gated alternate-engine prototype
4. do **not** invest in JSC as a primary Expose app engine unless some larger WebKit-driven strategy appears

## Scope Clarification

There are three different choices that are easy to blur together:

- **UI framework / layout**: the Exact kernel (Taffy) on the primary path per LLP 0141; Yoga on the RN/Expo path today
- **Runtime profile and host**: Contract Native/no-JS, Exact JS/TS or worklet profiles hosted through `ibex`, and the future Expose RN host
- **JavaScript engine / VM**: Hermes, V8, or JSC executing app JavaScript (ibex is a runtime *layer* that embeds Hermes, not a fourth engine)

These are related but not the same decision. Earlier drafts here and in LLP 0031 described Exact as "a successor to Yoga"; LLP 0141 corrects that — Exact is the full primary framework. Either way, the framework choice does **not** by itself decide the JS engine: JS-hosted Contract and the React adapter execute on a JS VM at the app tier, while Contract Native/no-JS does not.

## Why This Matters

Expose's performance story is explicitly centered on avoiding the historical Android/JVM tax and making launch, resume, scrolling, and interaction quality feel immediate. The JS engine matters because it sits directly on the path for:

- bundle load
- first useful frame
- warm resume
- long-list updates
- state restoration
- memory pressure behavior
- power draw during prolonged foreground use

At the same time, the engine decision is constrained by Expose's broader architecture:

- **Exact's kernel/protocol is the primary UI path**, with no-JS and
  Hermes-backed JS/worklet profiles; Draft LLP 0144 separately proposes where
  Exact Native is used for system UI
- **Expo / React Native is a separate secondary compatibility tier** whose future host also uses Hermes
- **per-app isolation** is preferred over a shared runtime instance
- **launch and resume quality** are first-class product goals
- **install-time and idle-time artifact preparation** are already part of the architecture
- **open distribution** means untrusted code is a normal case, not an edge case

The right engine for a browser benchmark shootout is not automatically the right engine for a phone OS whose primary UI foundation is Exact and whose JS-capable profiles optimize for startup, memory, and bounded worklet execution.

## Evaluation Criteria

The engine should be judged on the following axes, in order of importance for Expose:

1. **Cold and warm startup**
2. **Memory footprint under many suspended apps**
3. **Power efficiency on real phone workloads**
4. **Integration quality with Exact's `ibex` host and worklet profiles**
5. **Throughput on hot long-running code**
6. **Specification correctness and compatibility**
7. **Security posture for running untrusted code**
8. **Operational maintainability as an OS component**

This order is deliberate. On phones, startup, suspend/resume, and memory pressure shape perceived speed more often than peak benchmark throughput.

## Current Project Context

Several existing LLPs already imply strong requirements:

- **LLP 0016** currently records that Hermes runtime state is **per-app, not shared**.
- **LLP 0029** assumes launch/readiness work such as mapping **Hermes bytecode** and priming runtime state ahead of activation.
- **LLP 0031** argues that app feel may still be limited by the app-side runtime even if the compositor becomes excellent.
- **LLP 0032** assumes install-time and idle-time preparation of engine artifacts.

This means Expose is not choosing an engine in a vacuum. It is choosing an engine for a platform that already expects:

- strong prewarm/readiness support
- per-app isolation
- good behavior under memory pressure
- stable integration with Exact's `ibex` host ABI and custom-worklet restrictions
- future compatibility with a separately activated React Native host

## Candidate 1: Hermes

### What Hermes is good at

Hermes exists specifically to optimize React Native workloads. The official React Native docs, updated on **2026-04-08**, still describe Hermes as the default engine and say it often improves startup time, memory usage, and app size compared with JSC. Hermes's design bias is clear:

- ahead-of-time bytecode instead of source parsing at startup
- strong integration with React Native's host interfaces
- deliberate focus on launch and TTI
- smaller footprint than browser-grade engines

This aligns unusually well with Expose's priorities.

For Expose in particular, Hermes also fits naturally with:

- install-time bytecode generation
- readiness snapshots and prewarm stages
- many suspended-but-resident apps
- a platform goal of making ordinary app launch feel instant

### What Hermes is bad at

Hermes's biggest weakness is the obvious one: **no production JIT today**.

That means:

- lower peak throughput for long-running hot JavaScript
- weaker story for compute-heavy JavaScript and WebAssembly workloads
- less upside on devices where executable memory and JIT are allowed

React Native 0.82, released on **2025-10-08**, introduced experimental **Hermes V1** and reported improvements in bundle load and TTI, but it also explicitly stated that Hermes V1 did **not yet** include JIT or JS-to-native compilation. So Hermes may improve materially, but the JIT upside should not be assumed until it actually ships.

### Correctness and compatibility

Hermes is much better than its early reputation, but it is still a more specialized engine than V8 or JSC. Historically it has had to catch up on ecosystem-requested features such as `Proxy`, `Reflect`, and `Intl`. For mainstream React Native apps this is often fine. For "run broadly arbitrary JS/Wasm and expect browser-grade corner-case behavior" it is less reassuring than V8 or JSC.

### Bottom line on Hermes

Hermes is still the strongest default for **Exact's JS/worklet profiles** and the planned phone-first Expo compatibility runtime. Its weaknesses are real, but they mostly show up in workloads that are not the dominant source of perceived phone speed.

## Candidate 2: V8

### What V8 is good at

If Expose wants a JIT-capable engine, V8 is the best fit.

Reasons:

- it is explicitly documented and supported as an **embeddable** C++ engine
- it runs well on Linux and ARM
- it has mature **snapshots**, **code caching**, and extensive performance tooling
- it has strong spec conformance and broad ecosystem familiarity
- it gives Expose a serious **JIT** and **Wasm** story

V8 is also operationally legible. The project publishes embedding documentation, build guidance, security guidance for untrusted code, and clear knobs for snapshots and mitigations. That matters for an OS team that would own the runtime as platform infrastructure rather than as an app-local dependency.

### Why V8 is tempting for Expose

The case for V8 is not "V8 is generally fast." The stronger case is:

- Expose can let the **OS own snapshot generation**
- Expose can install engine artifacts during app install/update/idle time
- Expose can reuse a shared system engine rather than shipping it inside every app
- Expose can use V8's JIT only where it actually pays off

In other words, Expose could use its platform control to narrow V8's traditional startup disadvantage.

This is particularly interesting for:

- long-lived foreground apps
- browser-like apps
- developer tools
- compute-heavy JavaScript
- WebAssembly-heavy workloads

### What V8 is bad at

V8 is a bigger, more general engine. That usually means:

- more code size
- more moving parts
- more complex optimization behavior
- more executable-memory and side-channel considerations when JIT is enabled
- likely higher idle and warm-start footprint than Hermes

This matters on phones. "JIT exists" is not free performance. JIT has warm-up cost, executable-memory cost, and security cost. For many mobile UI interactions, the code does not stay hot long enough to amortize the compile work.

### Security and untrusted code

V8's own documentation on untrusted code mitigations is useful precisely because it makes the trade-off explicit: JIT introduces speculative-execution and executable-memory concerns that embedders must consider. Expose's open-distribution model makes this more relevant, not less.

This does not disqualify V8. It just means:

- V8 should run with strong per-app process isolation
- JIT policy should be explicit, not accidental
- performance measurement must include energy and security costs, not just throughput

### Bottom line on V8

V8 is the **only serious JIT alternative** worth Expose engineering time right now. If Expose ever moves away from Hermes, V8 is the engine to test against it.

## Candidate 3: JavaScriptCore (JSC)

### What JSC is good at

JSC is a high-quality engine with excellent performance, multiple execution tiers, and years of browser-grade optimization. Technically, it is not a weak option.

JSC also supports both JIT and non-JIT execution modes, which is useful in principle for a platform with different security environments.

### Why JSC is a poor strategic fit

The problem is not that JSC is bad. The problem is that it is the wrong fit for Expose's platform position.

1. **React Native is moving away from first-party JSC support.** React Native 0.80, released on **2025-06-12**, said it was the last version with first-party JSC support and that JSC support would continue through a community package.
2. **WebKit's release model is awkward for this use case.** WebKit's own documentation says there are no cross-platform WebKit releases; ports are responsible for their own releases and security advisories. That is a weaker operational story for an OS-owned app runtime than V8's embedding-focused project model.
3. **It provides less strategic leverage than either Hermes or V8.** Hermes is the best React Native-specific engine. V8 is the best "big embeddable engine with JIT" candidate. JSC sits in the middle.

### Why Bun chose JSC and why that does not decide Expose

Bun is the clearest counterexample to any claim that JSC is weak or irrelevant. Bun's own materials say:

- Bun is powered by **JavaScriptCore**
- this helps reduce **startup times** and **memory usage**
- Bun's fast start times are a major selling point for CLIs and short-lived tools

That matters. Bun is good evidence that JSC can be an excellent engine choice for the right workload.

But Bun's choice does **not** automatically transfer to Expose because Bun is solving a different problem:

- Bun is a **Node.js replacement** and all-in-one developer/server toolkit
- Expose is a **phone OS app runtime** centered on Exact, with Expo / React Native retained as a secondary compatibility tier

Those are materially different environments.

Bun also gets much of its performance from factors beyond JSC itself:

- a tightly integrated native runtime
- a large amount of functionality implemented directly in **Zig**
- built-in tooling rather than layered external tools
- native and multi-threaded bundling / parsing paths

So the right inference from Bun is:

> JSC can be a strong choice for a runtime optimized around CLI, server, bundling, and short-lived process startup.

It is **not**:

> therefore JSC is the best primary engine for a phone-first React Native OS runtime.

In other words, Bun is a good argument against dismissing JSC on quality grounds. It is not a strong argument that Expose should prefer JSC over Hermes or V8.

### When JSC could still make sense

JSC would make more sense if Expose had a broader strategy tightly coupled to WebKit itself. For example:

- a WebKit-based browser stack
- a platform effort already invested heavily in WebKit ports
- a strong need to align app runtime internals with WebKit internals

Expose currently leans the other way: LLP 0016 explicitly says to ship **full Chromium** for the browser. That removes most of the strategic argument for adopting JSC as the primary app VM.

### Bottom line on JSC

JSC is technically respectable and Bun is proof that it can be part of a very fast product. But for Expose it is still strategically redundant. Expose should not make it the main app engine.

## Other Engines

### SpiderMonkey

SpiderMonkey is a serious engine and should not be dismissed on technical grounds. But for Expose it is still a weaker candidate than V8 because it lacks Hermes's React Native specialization and lacks V8's embedder documentation, tooling visibility, and current ecosystem gravity in this particular context.

It may deserve curiosity, but not primary-engine investment.

### QuickJS / Boa / similarly small interpreters

These are attractive for:

- tiny footprint
- simple embedding
- scripting
- automation
- configuration

They are **not** good candidates for Expose's JS-capable app UI or worklet profiles. Their throughput and ecosystem expectations are in a different class.

They may still be useful later for:

- assistant automation scripts
- trusted local rule engines
- developer tooling

But that is a separate design problem from the main app VM.

## The "OS-Provided VM" Question

The most promising part of the user's question is not "which engine is fastest in the abstract?" It is:

> Can the OS provide the JS VM as a platform runtime and do better than app-bundled engines?

The answer is **yes, potentially**, but only if Expose is disciplined about the boundary.

### What the OS should provide

Expose should consider providing the JS engine as a **platform runtime library and runtime contract**, not as a shared global app VM instance.

That means:

- the engine binary is shipped and updated by the OS
- apps target a versioned **runtime profile**
- each app still gets its own **process**, **isolate/runtime instance**, and **heap**
- install/update/idle time can prepare **engine-specific artifacts**

This preserves isolation while capturing the advantages of a system runtime.

### Advantages of an OS-provided runtime

- **smaller apps** because the engine does not ship inside each app
- **shared code pages** in memory rather than duplicated engine text segments
- **centralized security and engine updates**
- **device-specific preparation** at install/update/idle time
- **unified telemetry and profiling**
- **controlled rollout** of engine upgrades

This pairs naturally with LLP 0029 and LLP 0032.

### Risks of an OS-provided runtime

- the OS now owns **runtime compatibility**
- engine upgrades become a **platform contract**, not just an app dependency
- multiple runtime profiles increase matrix complexity
- third-party libraries may accidentally rely on engine-specific behavior

So the runtime contract must be versioned and explicit.

## Recommended Platform Shape

Expose should define a small number of runtime profiles rather than exposing "any JS engine."

Suggested shape (descriptive classes, not new manifest identifiers):

- **Profile A: Contract Native / no-JS**
  - primary no-JS Exact application profile; a system-UI profile only for
    surfaces later promoted under an accepted successor to Draft LLP 0144
  - no JavaScript engine
- **Profile B: Exact JS/TS and custom worklets / Hermes**
  - default JS/TS and custom-worklet engine through Exact's `ibex` host ABI
  - optimized for startup, memory, app size, and ordinary phone workloads
- **Profile C: Expo/React Native / Hermes**
  - future secondary compatibility profile
  - activated with the separate React Native/Fabric host rather than implied by engine availability
- **Experimental engine profiles**
  - allowed only after benchmark evidence shows clear value
  - intended for workloads that genuinely benefit from JIT or stronger Wasm support

Do **not** define a JSC profile unless a future platform strategy creates a real need.

Crucially, this should still preserve the principle already present in LLP 0016:

- **per-app runtime instance**
- **not shared across apps**

The system can share engine code and build artifacts without sharing runtime state.

## Recommendation

### Near-term recommendation

For Expose's v1 JS-capable profiles (without adding work to the current renderer-host gate):

1. **Keep Hermes as the Exact JS/worklet engine and the planned future Expo engine.**
2. **Make the runtime interface engine-pluggable internally.**
3. **Prototype V8 only under a separately authorized benchmark effort; do not switch defaults based on intuition.**
4. **Do not invest in JSC as a primary app-engine path.**

This keeps the current architecture coherent while preserving the ability to change course if benchmarks justify it.

### Why not switch to V8 immediately

Because Expose's product goals are not generic JS throughput goals. They are:

- launch fast
- resume fast
- stay memory-efficient with many apps resident
- waste as little power as possible

Hermes is optimized for exactly that class of problem. V8 may still win eventually, but it should have to **prove** that it wins on Expose's real workloads, not just in abstract.

### What would justify switching the default to V8

V8 should become the default only if Expose can demonstrate all of the following on real devices:

- materially better or equal **cold launch**, **warm launch**, and **resume**
- materially better **interactive latency** on important workloads such as feed scroll and typing
- no unacceptable regression in **RSS / suspended-app memory footprint**
- no unacceptable regression in **energy per task**
- a maintainable integration and update story

If V8 only wins on long-running hot code while losing on launch, memory, or power, it should remain optional rather than default.

## Benchmark Plan

Expose should benchmark engines using the same philosophy as LLP 0010 rather than relying on generic JS benchmarks alone.

### Core product workloads

- cold app launch to first useful frame
- warm app launch
- suspend / resume
- long-list scroll under moderate CPU pressure
- keyboard open + first keystroke latency
- sustained text input in a large document
- route transition with moderate background memory pressure

### Engine-specific workloads

- bundle load / parse / ready time
- steady-state JS throughput on hot code
- WebAssembly workload
- memory footprint with 1, 4, 8, and 12 suspended apps
- foreground energy drain over 5-minute and 30-minute runs

### Configurations to test

- Hermes current stable
- Hermes V1 when practical
- V8 with snapshots / code caching
- V8 with JIT disabled
- V8 with JIT enabled
- JSC only if needed as a one-time control, not as a primary investment

### Devices

- Nothing Phone (4a) Pro
- Pixel 10 Pro XL

The benchmark should answer the product question:

> Which engine makes Expose feel fastest on a phone, not just which engine wins generic JS benchmarks?

## Open Questions

1. How much Exact app work remains on the JS hot path once Contract Native profiles, restricted worklets, and LLP 0031's retained-runtime ideas advance?
2. How much startup gap can V8 close if Expose owns snapshots, code caches, and install-time preparation?
3. How much battery cost does JIT impose on realistic long-lived foreground sessions versus the throughput it saves?
4. Does Hermes V1 become good enough that the "Hermes but with more throughput" path is better than switching engines?
5. Beyond the required no-JS and Exact-Hermes profiles, which additional engine profiles justify their compatibility and security cost?
6. How much WebAssembly performance actually matters for the kinds of first-party and third-party apps Expose wants to encourage?

## Sources

Official sources consulted for this research:

- React Native docs, "Using Hermes," current page updated **2026-04-08**
  - https://reactnative.dev/docs/hermes
- React Native blog, "React Native 0.80," published **2025-06-12**
  - https://reactnative.dev/blog/2025/06/12/react-native-0.80
- React Native blog, "React Native 0.82 - A New Era," published **2025-10-08**
  - https://reactnative.dev/blog/2025/10/08/react-native-0.82
- React Native blog, "Toward Hermes being the Default," published **2021-10-26**
  - https://reactnative.dev/blog/2021/10/26/toward-hermes-being-the-default
- V8 documentation, overview and embedding docs
  - https://v8.dev/docs
- V8 documentation, untrusted code mitigations
  - https://v8.dev/docs/untrusted-code-mitigations
- V8 blog, pointer compression
  - https://v8.dev/blog/pointer-compression
- V8 docs, cross-compiling for iOS, noting `jitless` on iOS
  - https://v8.dev/docs/cross-compile-ios
- WebKit documentation, ports and release model
  - https://docs.webkit.org/Ports/Introduction.html
- WebKit blog, "Speculation in JavaScriptCore"
  - https://webkit.org/blog/10308/speculation-in-javascriptcore/
- Bun homepage
  - https://bun.sh/
- Bun GitHub README
  - https://github.com/oven-sh/bun
- Bun docs, plugins
  - https://bun.sh/docs/runtime/plugins
- Bun docs, benchmarking
  - https://bun.sh/docs/project/benchmarking
