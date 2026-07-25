# LLP 0060: Why Fuchsia Is Not A Reasonable Foundation For Expose

**Type:** Research
**Status:** Draft
**Systems:** OS, Kernel, Runtime, Graphics, Security
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Revised:** 2026-07-25
**Related:** LLP 0002, LLP 0004, LLP 0013, LLP 0016, LLP 0039, LLP 0141

> **Direction note (2026-07-25):** The conclusion about Fuchsia remains, but
> its repeated Expo-primary premise is superseded by Active LLP 0141. Substitute
> the Exact kernel/protocol and Exact renderer host for the primary app-model
> and graphics-integration argument. Expo/React Native remains a secondary
> compatibility tier, so its runner questions no longer drive the foundation
> choice.

## Summary

Fuchsia is a useful source of ideas for Expose, especially around capabilities, component isolation, and clean system composition. It is not, however, a reasonable foundation for Expose's first several years.

The main reason is not simply "Linux has better drivers." That is true, but it is only part of the problem. Choosing Fuchsia would also force Expose to adopt or fight a different **app model**, **IPC model**, **graphics integration model**, and **product/session model** at the same time. Expose is not looking for a kernel in isolation. It is trying to build a phone OS whose primary app path is Expo/Hermes/React Native talking as directly as possible to a custom compositor and native system services.

On Linux, that direction is difficult but coherent. On Fuchsia, it becomes a stack rewrite.

Even if one imagines away the app-model mismatch entirely and assumes Expo could map cleanly onto Fuchsia, the answer still remains no. The layers "below Flutter" in Fuchsia are not a thin neutral substrate. They are an opinionated platform organized around the component framework, FIDL, the product/session model, Scenic / Flatland, the input pipeline, and the driver framework.

## The Question

When someone asks whether Expose should start from Fuchsia instead of Linux, there are really two separate questions hiding inside it:

1. Is Zircon a more elegant kernel architecture than Linux?
2. Would a Fuchsia-based system make Expose easier to build or better aligned with its goals?

The answer to the first question can be "possibly yes in some respects" without changing the answer to the second. Expose does not need the most theoretically elegant kernel substrate. It needs the substrate that best supports its actual product goals on its actual target devices.

## What Fuchsia Would Actually Mean

Starting from Fuchsia would not mean "keep the Expose architecture and swap Linux for Zircon underneath it."

It would mean building Expose on top of:

- Zircon as the kernel
- the Fuchsia component framework as the unit of packaging, launch, and capability routing
- FIDL as the native service interface language and IPC model
- Scenic / Flatland view composition and the surrounding product-session / system-shell model for graphics and input policy
- Fuchsia's runner model for language/runtime integration

That is a platform model, not just a kernel choice.

This is the first reason Fuchsia is a poor fit here: it changes too many architectural layers at once.

## Expose's Planned App Model

Expose's current direction is explicit:

- **Expo/Hermes/React Native is the primary app path**
- **native binaries and terminal apps are first-class**
- **the primary path should be as direct as possible**
- **Expo apps should talk to Expose's compositor and services natively, not through an Android guest or a generic display protocol**

LLP 0002 and LLP 0004 already establish the important constraint: the system is trying to exploit vertical control of the stack to remove layers, not add them.

That leads naturally to:

- a Linux process model
- Expose-defined app identity and packaging
- Binder for service IPC
- shared-memory scene graph transport for the render hot path
- a custom compositor with an Expose-native fast path for Expo apps

Those choices may evolve, but they are all pulling in the same direction.

## The App-Model Mismatch

The deepest mismatch is that Fuchsia's native app model is not "arbitrary process plus native API surface." It is **component-based**.

That means:

- launch and lifecycle are mediated by the component framework
- capabilities are routed through manifests and realms
- language/runtime integration happens through runners
- graphical apps participate in Fuchsia's view and product-session model

None of those are inherently bad ideas. But Expose is not trying to become "a Fuchsia product that hosts Expo." It is trying to become "a phone OS optimized around Expo as the native platform."

Those are different ambitions.

### Why this matters for Expo

On Linux, "make Expo a first-class native app framework" mostly means:

- port Hermes and React Native to Expose's userspace and compositor
- define the Expose system APIs and bindings
- optimize the hot paths between React Native Fabric, the render service, and Binder services

On Fuchsia, the same goal becomes:

- define how Expo apps map onto components
- decide whether Expo apps run in a dedicated custom runner, an ELF runner, or some hybrid
- map Expose capabilities onto Fuchsia capability routing, or wrap one model inside the other
- map Expose's compositor-native fast path onto Scenic / Flatland view ownership rules
- decide whether Expose services are FIDL-native, Binder-inside-Fuchsia, or dual-stack

That is not a port. It is a platform adaptation layer for the entire product concept.

## Even If Expo Mapped Cleanly

Suppose the app-model mismatch disappeared. Suppose Expo apps could run on Fuchsia cleanly enough that the framework question stopped being the main blocker.

Fuchsia would still not become the obvious choice.

The reason is that "everything below Flutter" in Fuchsia is not a small reusable base. Fuchsia's own architecture documentation describes the component framework as the basis for most software outside the kernel, including:

- user-facing applications
- device drivers
- filesystems
- media codecs
- network stacks

That means there are only two realistic interpretations of "use the layers below Flutter":

1. **Take most of the Fuchsia platform as-is and replace Flutter with Expo.**
   This still means inheriting component manager, capability routing, manifests, runners, FIDL, session management, Scenic / Flatland, and the input pipeline. In practice, Expose becomes a Fuchsia product with a different preferred UI framework.

2. **Take only Zircon and a few low-level pieces, then replace most of the rest.**
   This means replacing or heavily bypassing the component framework, service model, UI stack, and probably large parts of the platform integration story. That is not simplification. It is a research project.

So even after removing the framework mismatch, the question becomes:

- do we want to build Expose as a Fuchsia product?
- or do we want to build a largely custom platform on top of Zircon?

Neither is attractive compared to Linux.

### Why "below Flutter" is still opinionated

If Expose keeps the Fuchsia UI stack, it inherits:

- Scenic / Flatland as the platform composition model
- Scene Manager and the product session boundary
- the platform input pipeline and its product customization hooks

If Expose replaces those pieces to preserve its own compositor-native architecture, then it is no longer meaningfully "using the layers below Flutter" except for Zircon and a shrinking set of low-level runtime pieces.

The same pattern shows up in other subsystems:

- **drivers:** Fuchsia drivers are user-space components managed by the driver framework and routed through FIDL
- **services:** the native RPC and capability model is still FIDL plus component capability routing
- **product structure:** sessions are the platform boundary for product UX, not just an optional shell convention

This is a coherent platform design. It is just not a thin substrate waiting for a different UI toolkit.

### Starnix does not change the conclusion

Starnix is useful and technically impressive. It makes Linux user-space compatibility on Fuchsia much better by implementing the Linux userspace API on top of Fuchsia.

But that does not solve the Expose problem.

Expose does not merely want to run Linux binaries. It wants a Linux-hosted mobile OS architecture with:

- reuse of Linux-centric device bring-up knowledge
- direct leverage of the Linux graphics, kernel, and mobile middleware ecosystem
- Binder interoperability for native IPC
- the option for future Android compatibility, if that is ever pursued

Starnix helps with Linux binary compatibility. It does not turn Fuchsia into Linux for mobile device bring-up.

## The UI And Compositor Mismatch

Expose's graphics direction depends on a very specific bet:

- Expo apps should avoid a conventional "render to my own opaque surface, then hand it to the compositor" model on the primary path
- the compositor should understand enough of the app-side scene representation to produce a tighter, lower-latency, more synchronized whole-system render path

This is central to LLP 0002, LLP 0007, LLP 0008, and LLP 0013.

Fuchsia's UI model is built around the platform view system. The system shell, product session, and Scenic / Flatland stack own the rules for what appears on screen, where it lives in the view tree, and how input focus flows.

Again, that is not inherently wrong. But it means Expose would have two options:

1. **Accept the Fuchsia UI model as primary.**
   Then Expose gives up much of the reason it wanted a custom compositor-native app fast path in the first place.

2. **Fight the Fuchsia UI model with a custom bridge.**
   Then Expose takes on a large integration tax to recreate inside Fuchsia the direct renderer/compositor relationship it could build more straightforwardly on Linux.

Either way, the "use Fuchsia for elegance" argument collapses. The integration becomes less direct, not more.

## The IPC And Service-Model Mismatch

Expose's current service model assumes two distinct traffic classes:

- **shared memory + eventfd** for the render hot path
- **Binder** for app-to-service and service-to-service RPC

This is not an arbitrary detail. LLP 0013 argues for Binder specifically because:

- it is already in mainline Linux
- it is fast
- it gives kernel-verified caller identity
- if Android compatibility is ever pursued, Binder would simplify that bridge

Fuchsia's native answer is different:

- FIDL for service interfaces
- capability routing through the component framework
- Zircon handles/channels and the surrounding runtime model

That is a coherent system on its own terms. But Expose would then have to choose among three unattractive paths:

1. **Adopt FIDL as the native Expose service model.**
   Then large parts of the current Expose architecture stop being the current Expose architecture.

2. **Implement Binder as a foreign subsystem inside Fuchsia.**
   Then Expose is carrying around an Android-shaped IPC stack inside a platform that already wants a different native IPC model.

3. **Run both models.**
   Then the system has two native RPC worlds, two sets of tooling, and more integration edges to debug.

The clean answer is to not create that problem.

## Android Compatibility Is Harder on Fuchsia (A Future Consideration)

Android binary compatibility is not a current project goal, but it remains a possible future consideration. If Expose ever pursues it, Linux provides a legible path:

- namespaces
- cgroups
- seccomp
- mainline Binder
- a plausible Waydroid-style containerized Android environment

That path is still difficult, but it is conceptually straightforward.

Fuchsia does have Linux compatibility work and Android-adjacent runtime work, but that would not solve the problem. If Android compatibility were pursued, Expose would want:

- containerized Android with good integration
- Binder interoperability
- notification, intent, storage, and service bridges that feel native
- a path that reuses the ambient Android/Linux community work already happening around devices, drivers, containers, and middleware

Linux compounds with that work. Fuchsia largely does not. While this is no longer a driving reason to reject Fuchsia, it remains a meaningful additional factor alongside the stronger arguments around app model mismatch, IPC mismatch, UI/compositor mismatch, and driver ecosystem.

## Hardware And Driver Reality Still Matters

Even if the app-model mismatch did not exist, the hardware story would still make Fuchsia a bad starting point.

Expose's initial devices are Android phones. Their bring-up depends on:

- ARM64 SoC support
- device trees and boot-chain understanding
- display and touch drivers
- modem plumbing
- Wi-Fi and Bluetooth bring-up
- Mesa and Vulkan driver quality
- camera and ISP work

That ecosystem exists overwhelmingly in the Linux world. It is where upstream LKML work lands. It is where Mesa mobile GPU work lands. It is where postmarketOS, Mobian, Droidian, and similar projects accumulate knowledge.

Fuchsia would not just require Expose to solve its own product problems. It would require Expose to step away from the ecosystem that already contains most of the relevant device knowledge.

## Fuchsia Solves Different Problems Than Expose Is Trying To Solve

Fuchsia's strongest ideas are about:

- capability-oriented composition
- explicit interface definition
- principled component isolation
- reducing inherited Unix baggage

Those are real strengths.

But Expose's hardest near-term problems are not:

- "how do we escape Unix process conventions?"
- "how do we replace Linux's capability model with a cleaner one from first principles?"

They are:

- "how do we boot and drive real Android phones well?"
- "how do we get Vulkan, touch, display, modem, and audio working reliably?"
- "how do we make Expo the primary native app path without paying Android's historical runtime and UI taxes?"
- "how do we keep the option open for future Android compatibility without turning the whole system into Android?"

Linux is a much better substrate for those questions.

## Governance And Product-Control Concerns

There is also a strategic issue: Fuchsia is not just technology, it is a platform with a governance and product direction centered at Google.

That matters because Expose is explicitly trying to:

- own more of its stack
- avoid inheriting the strategic constraints of Android
- remain open in ways the major mobile platforms are not

Depending on Fuchsia would not recreate Android's exact dependency pattern, but it would still place Expose on top of a platform whose roadmap, abstractions, and priorities are largely external to the project.

Linux is not free of outside influence, but it is a much broader commons. Expose can take the kernel and driver ecosystem while still defining a radically different userland and product direction on top.

## What Expose Should Borrow From Fuchsia Anyway

Rejecting Fuchsia as the foundation does not mean ignoring it.

Expose should still study and borrow:

- **capability-oriented thinking** for service design and app isolation
- **clean interface definition discipline** where it helps public system APIs
- **handle/object capability ideas** as inspiration for capability tokens and delegated authority
- **component-style reasoning** for certain internal services, where it clarifies ownership and routing

This is the right relationship: borrow ideas, not the whole substrate.

## Recommendation

For Expose's first several years:

- **Do not use Fuchsia as the execution substrate**
- **Continue using mainline Linux as the kernel and device bring-up foundation**
- **Keep the primary app path centered on Expo/Hermes/React Native talking natively to Expose services and the compositor**
- **Use Fuchsia as a source of security and composition ideas, not as the base platform**

If, years later, Fuchsia develops a dramatically stronger device and driver ecosystem story on the exact kinds of hardware Expose targets, the question can be reopened.

Today, the answer should be no.

## References

- Fuchsia architecture: https://fuchsia.dev/fuchsia-src/get-started/learn/intro/architecture
- Fuchsia component-based software: https://fuchsia.dev/fuchsia-src/get-started/sdk/learn/intro/components
- Building a cohesive Fuchsia product: https://fuchsia.dev/fuchsia-src/get-started/learn/components/build-product
- Fuchsia component framework and runners: https://fuchsia.dev/fuchsia-src/concepts/components/v2/capabilities/runner
- Fuchsia driver framework (DFv2): https://fuchsia.dev/docs/concepts/drivers/driver_framework
- FIDL overview: https://fuchsia.dev/fuchsia-src/development/languages/fidl
- Fuchsia one UI stack RFC: https://fuchsia.dev/fuchsia-src/contribute/governance/rfcs/0166_ui_stack
- Fuchsia user input architecture RFC: https://fuchsia.dev/fuchsia-src/contribute/governance/rfcs/0096_user_input_arch
- Fuchsia window management RFC: https://fuchsia.dev/fuchsia-src/contribute/governance/rfcs/0189_window_management
- Starnix kernel: https://fuchsia.dev/fuchsia-src/concepts/starnix/kernel
- LLP 0002: Expose OS Architecture
- LLP 0004: Architecture Principles
- LLP 0013: IPC Mechanisms for Expose
- LLP 0016: Key Decisions Log
- LLP 0039: Kernel Foundation Rationale
