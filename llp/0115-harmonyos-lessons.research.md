# LLP 0115: HarmonyOS - Lessons For Expose

**Type:** Research
**Status:** Draft
**Systems:** OS, Kernel, Runtime, AppModel, Ecosystem, Distribution
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-14
**Revised:** 2026-04-14
**Related:** LLP 0011, LLP 0039, LLP 0060, LLP 0089, LLP 0099, LLP 0100

## Summary

HarmonyOS is still the most relevant real-world comparison point for Expose, but the first draft of this LLP overstated one part of the story and understated another.

What changed after a deeper review:

- **HarmonyOS 5/NEXT is not an ecosystem non-event.** Huawei's own Pura X support page said that as of **March 2025**, HarmonyOS 5 had **20,000+ apps and services**, and named **WeChat, Douyin, Alipay, Amap, and JD** among the apps with downloads above 2 million. By the end of **2025**, Huawei said **36+ million devices** were running HarmonyOS 5/6, **10+ million developers** had registered, and AppGallery had **350,000+ apps and services**.
- **But it is still not a global third platform.** Counterpoint's **June 2, 2025** OS-share report put HarmonyOS at **5% global share** and **19% in China** for **Q1 2025**. That is real China-scale traction and still only low-single-digit global traction.
- **HarmonyOS is hardware-locked in a way Expose's fleet strategy cannot absorb.** HarmonyOS 5/NEXT only ships on Huawei-made devices, and the shipping consumer stack is not portable to non-Huawei phones in any practical sense. OpenHarmony's third-party hardware reach concentrates on Rockchip-class SBCs (RK3568, RK3588), MCU/IoT silicon, and Chinese smart-home/industrial products — not modern phone-class ARM64 with working modem, camera, and display drivers. There is no OpenHarmony bring-up path for the Pixel 10 Pro XL or the Nothing Phone (4a) Pro, so "start from HarmonyOS instead of Linux" would not remove driver work; it would just move that work further from where it compounds.
- **The cross-device model remains the strongest thing in the stack.** Huawei's own DeviceVirtualization material explicitly describes phones using external screens, cameras, speakers, and wearable sensors as virtualized peripherals. This is the one part Expose should study as a design input rather than as a warning.
- **ArkTS and ArkUI are still the clearest cautionary tale.** Huawei built a serious ecosystem around them, but the research literature now has to build OpenHarmony-specific analysis tooling because ordinary JS/TS tooling does not understand ArkUI semantics well enough. Expose should not create its own language or framework fork if it can possibly avoid it.
- **The real lesson is narrower and stronger than "HarmonyOS failed."** It did not fail inside China. The real lesson is that even with hardware control, major funding, geopolitical pressure, and enormous domestic distribution leverage, forcing a third native app ecosystem into existence is slow, regional, and expensive. Expose will not have Huawei's leverage. It therefore needs compatibility leverage instead.

The main conclusion survives, but in a better form: **the app moat is still the thing that kills you, but HarmonyOS shows that the moat is not binary.** A well-resourced company can force open a meaningful domestic ecosystem. What it cannot do cheaply or quickly is make the ecosystem problem disappear. Expose should treat its compatibility path as load-bearing architecture, not as an implementation detail.

## Why HarmonyOS Matters To Expose

HarmonyOS matters because it is one of the few modern attempts to do several things Expose is also considering:

- replace Android-era assumptions with a new system foundation
- center a custom declarative UI stack
- push a cross-device computing model instead of a phone-only model
- build ecosystem gravity around new runtime and packaging assumptions

It is therefore useful both as:

- a **positive reference** for distributed device and continuity ideas
- a **negative reference** for language/runtime ecosystem fracture

It is also one of the rare cases where there are enough public signals to study actual outcomes instead of only architecture decks.

## What HarmonyOS 5/NEXT Appears To Be In Practice

The terminology here is messy, so it is worth separating a few things.

### 1. HarmonyOS is a product line, not just one technical artifact

Huawei uses "HarmonyOS" across multiple generations and device classes. The important current line for this document is **HarmonyOS 5 / HarmonyOS NEXT**, which Huawei positions as the modern native-app era of the platform rather than the earlier Android-shadow era.

### 2. OpenHarmony and HarmonyOS are related but not identical

Huawei's own **2025 annual report** discusses **OpenHarmony** and **HarmonyOS** separately:

- OpenHarmony is presented as an open-source ecosystem with community contributors, compatibility programs, and broad industrial deployments.
- HarmonyOS is presented as Huawei's product ecosystem, with consumer devices, AppGallery, HarmonyOS 5/6 devices, and application-level innovation.

That distinction matters for Expose. OpenHarmony's existence does not mean the shipping HarmonyOS phone stack is fully open or easily auditable.

### 3. Huawei is explicitly pushing a native HarmonyOS application stack

Official developer material puts **ArkTS**, **ArkUI**, **DevEco Studio**, and HarmonyOS application APIs at the center of the development story. Huawei's ArkUI page describes it as a **declarative UI development framework** for distributed applications. The official HarmonyOS support/resources page describes ArkTS declarative development as the main learning path for developers.

That is enough to treat HarmonyOS 5/NEXT as a genuine platform bet, not just an Android skin with services attached.

## Ecosystem Reality: Stronger Than The First Draft Claimed, Narrower Than Huawei Needs

This is the section that most needed revision.

### Domestic traction is real

Huawei's own **Pura X HarmonyOS 5 support FAQ** says that by **March 2025**:

- HarmonyOS 5 had received more than **4 million** user feedback suggestions
- the system had iterated through **30+ versions**
- it had added **150+ features**
- there were **20,000+ HarmonyOS 5 apps and services**
- **WeChat, Douyin, Alipay, Amap, and JD** were among more than 20 apps with downloads above **2 million**

That is not a picture of "no major apps shipped." It is a picture of a platform that has already brute-forced a substantial domestic ecosystem into existence.

Huawei's **2025 annual report** pushes the same conclusion further. It says that by the end of **2025**:

- **more than 36 million devices** ran HarmonyOS 5 and HarmonyOS 6
- **more than 10 million developers** had registered with the HarmonyOS ecosystem
- AppGallery offered **more than 350,000 apps and services**

Those are Huawei numbers and should be read as ecosystem-scale claims, not neutral measurements. Even so, they are too large to ignore. The stronger claim now is not "HarmonyOS could not get major apps." The stronger claim is "HarmonyOS needed extraordinary leverage to get this far, and even then the result remained regionally concentrated."

### Global traction is still limited

Counterpoint's **June 2, 2025** "Global Smartphone Sales Share by Operating System" report put HarmonyOS at:

- **5% global share** in **Q1 2025**
- **19% share in China** in **Q1 2025**

That gives the correct shape of the platform:

- **inside China:** real platform, real volume, real ecosystem gravity
- **globally:** still a niche OS with limited footprint

So the right framing is not "HarmonyOS failed" and not "HarmonyOS proved a third OS can win globally." It is:

**Huawei proved that a third mobile OS can be made real in a protected or highly favorable market. It did not prove that a new native stack becomes globally self-sustaining just because the architecture is good.**

### Migration pain is still visible in Huawei's own support story

The same Pura X support page makes another point that matters to Expose: Huawei says HarmonyOS 5 already covers most daily-use scenarios, but if some apps still do not meet user needs, users can search AppGallery and choose applications provided by the third-party service **Zhuoyitong**.

That is important evidence because it shows two things at once:

- the native ecosystem is already materially stronger than the first draft claimed
- Huawei still needs transition scaffolding because native coverage is not complete

This supports LLP 0089's broader argument that transition bridges and explicit fallback boundaries matter during ecosystem bring-up.

## Hardware Portability: HarmonyOS Is Not A Drop-In Alternative Base

A question that is worth settling explicitly is whether Expose could meaningfully start from HarmonyOS instead of Linux. The answer breaks cleanly once the product line and the open-source layer are kept separate.

### HarmonyOS 5/NEXT (the consumer product) is effectively Huawei-only

The shipping HarmonyOS 5/NEXT stack is tightly controlled by Huawei. It runs on Huawei's own phones (Mate, P, Nova, and Pura families and adjacent lines) and on Huawei tablets, watches, and first-party peripherals. There is no public, supported path that takes a Snapdragon or Tensor-class flagship and runs HarmonyOS 5 on it. The hardware integration, certification, distribution pipeline, and modem/camera/display drivers all live inside Huawei's own vertical stack.

Practically, this means HarmonyOS 5 is simply not available on Expose's fleet hardware. It is not a question of porting effort — the upstream is not positioned for third-party phones in the first place.

### OpenHarmony's hardware reach is real but not phone-class

OpenHarmony is the part of the stack that third parties can actually use. Its hardware footprint concentrates in a few well-known categories:

- **Rockchip-class SBCs and dev boards**, especially RK3568 and RK3588, which are the most common phone-adjacent ARM64 targets in the OpenHarmony community
- **MCU/IoT silicon** such as the Hi3861 family and STM32-class parts, targeting OpenHarmony's L0/L1 "lite" profiles
- **Chinese industrial and smart-home products** from vendors such as BOE, Midea, and Haier, where OpenHarmony has been adopted for appliances, panels, and domain-specific devices
- **Hobby and educational boards** maintained by the OpenHarmony developer community

What is conspicuously missing from that list is modern phone-class hardware with working modem, camera, ISP, and display pipelines. There is no OpenHarmony port for the Nothing Phone (4a) Pro. There is no OpenHarmony port for the Pixel 10 Pro XL. There is no adjacent phone port that would carry most of that work for free.

### The bring-up math does not improve by switching bases

If Expose started from OpenHarmony instead of Linux, it would still have to do:

- ARM64 SoC bring-up for Snapdragon and Tensor-class parts
- Qualcomm modem integration and the equivalent of ModemManager plumbing
- GPU driver work (Mesa/Turnip for Adreno on the Nothing Phone 4a Pro, PowerVR/Mesa for Tensor G5 on the Pixel 10 Pro XL)
- camera and ISP integration
- display, touch, and input pipeline bring-up
- power management and suspend/resume tuning

Almost all of that work currently compounds on Linux through postmarketOS, Mobian, Droidian, Mesa, and upstream LKML — including Google's own early-2026 Pixel 10 mainline device-tree postings referenced in LLP 0011. Essentially none of it compounds on OpenHarmony for this class of device. Switching bases would not remove the driver problem; it would only move Expose further from where other people are already solving it.

### The conclusion is narrower than "Linux wins on merit"

This is not an argument that Linux is technically superior to OpenHarmony's kernel tree in the abstract. It is an argument that Expose's specific fleet strategy — reused Android flagships with live upstream driver ecosystems — is already load-bearing on Linux-adjacent work. HarmonyOS is a valuable source of product-model ideas (distributed devices, continuity, capability virtualization). It is not a usable substrate for the hardware Expose actually has.

## The Technical Parts Worth Studying Seriously

### Distributed devices and continuity

This remains the strongest part of HarmonyOS from Expose's point of view.

Huawei's official **DeviceVirtualization Engine** page describes the phone as able to use:

- TV screens as phone screens
- external cameras as phone cameras
- external speakers as phone speakers
- wearables as phone sensors

It also explicitly frames those capabilities as **virtualized external devices and components**, and says distributed virtualized peripherals can improve social, media, live-streaming, and fitness applications.

This is the closest large-scale commercial design language to LLP 0099 and LLP 0100. Even if the exact HarmonyOS implementation is tightly coupled to Huawei's platform and not directly portable, the product model is worth studying:

- devices treated as a shared capability pool
- application continuity treated as a first-class system concern
- peripherals treated as attachable resources, not just pairable accessories

Expose should not copy the lock-in story around this. It should study the capability model and the lifecycle shape.

### Declarative UI and language fork

Huawei's official material is clear that **ArkUI** and **ArkTS** are the intended path. ArkUI is presented as a declarative distributed-app UI framework. That alone is not a problem. The problem is what happened next: Huawei created enough semantic distance from mainstream JS/TS tooling that a parallel tooling world now has to exist.

The clearest public evidence comes from the research papers now emerging around OpenHarmony:

- **ArkAnalyzer** describes ArkTS as a new language for OpenHarmony and says an essential shared static-analysis framework did not yet exist for the community.
- the **APAK / context-sensitive pointer analysis** paper says traditional JS/TS analysis workflows fail to interpret ArkUI component tree semantics well enough for advanced analysis tasks

That is a strong signal. It means the cost of the language/UI fork is not hypothetical. It is already visible in the fact that basic developer tooling has to be rebuilt around platform-specific assumptions.

This does not mean ArkTS or ArkUI were "mistakes" in the narrow Huawei context. Huawei may have judged that vertical control was worth the cost. But it does mean Expose should be very careful here. Expose does not have the leverage to ask the world to rebuild its tooling stack around an Expose-only dialect.

The safe lesson is:

- do not invent an Expose-specific language
- do not fork TypeScript semantics if standard TypeScript can be preserved
- do not invent a component model that leaves React/React Native/Expo tooling behind unless there is an overwhelming measured reason

### Kernel/security posture

HarmonyOS still matters as evidence that a microkernel-oriented phone OS can ship at scale. But the security lesson is more bounded than "microkernel wins."

What the public evidence suggests:

- Huawei has obtained serious security certifications around HarmonyOS NEXT
- independent evaluation from **DarkNavy** argues HarmonyOS NEXT reduces kernel TCB meaningfully versus Android-class kernels
- the same evaluation says **PAC** and **CFI** protections present in HarmonyOS 4.2 were not being used in the inspected HarmonyOS NEXT kernel path

That suggests a more precise takeaway:

- reducing privileged kernel surface is useful
- microkernel structure can improve isolation and attack-surface posture
- but it does not remove the need for ordinary modern hardening work

This supports LLP 0039's current direction rather than overturning it. HarmonyOS is evidence that a microkernel phone is viable, not evidence that Linux is the wrong substrate for Expose. Huawei controls its hardware, its integration path, and much of its stack. Expose is trying to stand up on reused phone hardware and existing Linux-adjacent driver ecosystems. Those are different constraints.

### Open-source story and trust story are not the same thing

Huawei's annual report shows that the **OpenHarmony** ecosystem is real: contributors, partners, compatible products, and industrial deployments are all substantial. But that should not be confused with the consumer-phone trust question.

For Expose, the relevant question is not "does an open-source foundation project exist?" The question is:

- which parts of the shipping phone stack are actually inspectable
- which parts of the security model can be independently audited
- how much of the system can be modified without going through one vendor

HarmonyOS gives mixed answers there. Expose should bias the other way where practical: open system layers buy trust cheaply compared with trying to reconstruct trust later.

## What HarmonyOS Proves, And What It Does Not

### It does prove

- a non-AOSP mobile platform can become commercially real
- a declarative UI stack can be pushed as the platform-default model
- distributed device/resource thinking can ship as an actual product surface
- a company with enough leverage can bootstrap a meaningful native ecosystem in its home market

### It does not prove

- that a new native stack can get global app coverage quickly
- that language/runtime forks are cheap
- that microkernels automatically deliver best-in-class security
- that Expose should mimic Huawei's distribution, store, or lock-in posture

## Implications For Expose

### 1. The compatibility path is still load-bearing

The first draft's conclusion survives, but for a more defensible reason.

It is no longer enough to say "HarmonyOS could not even get WeChat and Douyin." That claim is outdated. The stronger argument is:

- Huawei did get a real domestic ecosystem moving
- it took years, leverage, money, and concentrated market conditions
- Expose will not have those conditions

Therefore Expose should treat **compatibility with existing Expo / React Native / TypeScript expectations** as strategic leverage, not as a nice-to-have.

### 2. Borrow the distributed-device idea, not the language fork

HarmonyOS is still the best reference for:

- resource virtualization across user-owned devices
- continuity as an app lifecycle concern
- treating devices as one compute surface rather than a hub-plus-peripherals tree

It is still the wrong reference for:

- creating an Expose-only language
- creating an Expose-only UI syntax
- assuming developer tooling will magically catch up later

### 3. HarmonyOS strengthens, rather than weakens, LLP 0089

Huawei's own support material points users to transition scaffolding when native app coverage is incomplete. That is exactly the kind of evidence that says fallback boundaries matter during platform migration.

Expose should keep explicit escape hatches and compat boundaries available where they protect the native-first strategy rather than undermining it.

### 4. HarmonyOS does not overturn the Linux decision

HarmonyOS makes the microkernel path look more credible as a shipped product, but it does not change Expose's foundation choice in LLP 0039.

The reasons are unchanged:

- Linux is where the phone-driver and graphics bring-up ecosystem lives
- Linux preserves more plausible compatibility options
- Expose cannot assume Huawei-style hardware integration leverage

The hardware-portability section above settles a related question: even if the abstract kernel comparison were closer, Expose's fleet has no OpenHarmony bring-up path. HarmonyOS 5/NEXT does not run on non-Huawei phones at all, and OpenHarmony's third-party hardware story sits on Rockchip SBCs, MCU/IoT silicon, and Chinese smart-home products — not on Snapdragon or Tensor flagships with working modems. Starting from HarmonyOS would not replace Linux driver work; it would just redo that work against a kernel tree that is much further from where Android-era phone drivers actually land.

The practical lesson is to borrow ideas from HarmonyOS's product model while keeping Expose grounded in the substrate that matches its actual device strategy.

### 5. Do not inherit the store-and-lock-in model by accident

Huawei's solution to ecosystem transition is still centralized around AppGallery, official migration funnels, and vertically managed distribution. That is understandable for Huawei and not a good default for Expose.

If Expose adopts HarmonyOS's best idea, it should be the cross-device capability model. It should not be the centralized distribution and lock-in posture.

## Open Questions

- **How much of Huawei's "350,000+ apps and services" figure is directly relevant to phone-native HarmonyOS 5 applications?** That number is clearly broader than just phone-native apps and should not be over-read.
- **What is the exact portability story for HarmonyOS-style distributed capabilities onto Linux/Binder/shared-memory primitives?** This still deserves a follow-up LLP focused on implementation mapping.
- **What are the exact technical boundaries between OpenHarmony and shipping HarmonyOS 5 phone builds?** The strategic distinction is clear, but the implementation boundary still needs better primary-source clarity.
- **What does hands-on comparison on real HarmonyOS 5 hardware reveal about developer tooling, app performance, and system continuity behavior?** Public material is good enough to shape strategy, but not good enough to replace device-level study.
- **What is the precise current OpenHarmony hardware compatibility catalog, sourced directly?** The "Hardware Portability" section above summarizes the community-known shape of OpenHarmony's third-party device portfolio (Rockchip SBCs, MCU/IoT, Chinese smart-home/industrial gear), but a follow-up pass should pin this to the OpenHarmony project's own compatibility lists and SIG-Device catalogs rather than relying on background knowledge. The conclusion is unlikely to change, but the citations should be firmed up.

## Sources

### Official Huawei sources

- [HUAWEI Pura X phone HarmonyOS 5 FAQ](https://consumer.huawei.com/cn/support/content/zh-cn16038777/)
- [Huawei 2025 Annual Report](https://www.huawei.com/en/annual-report/2025)
- [ArkUI - Huawei Developer](https://developer.huawei.com/consumer/cn/arkui/)
- [HarmonyOS support and resources overview - Huawei Developer](https://developer.huawei.com/consumer/cn/hmos/overview/)
- [DeviceVirtualization Engine - Huawei Developer](https://developer.huawei.com/consumer/en/device-virtualization/)
- [HarmonyOS NEXT EAL5+ certification](https://consumer.huawei.com/content/dam/huawei-cbg-site/greate-china/cn/mkt/campaign/privacy/certification/hms/CCRC-2024-VP-1397-NEXT%20EAL5%2B.pdf)

### Market data

- [Counterpoint: Global Smartphone Sales Share by Operating System](https://counterpointresearch.com/insights/global-smartphone-os-market-share)

### Independent technical analysis

- [AVSS Report: System Security Adversarial Capability Preliminary Evaluation of iOS, Android, and HarmonyOS - Kernel](https://www.darknavy.org/blog/avss_report_kernel/)

### Research papers

- [ArkAnalyzer: The Static Analysis Framework for OpenHarmony (arXiv:2501.05798)](https://arxiv.org/abs/2501.05798)
- [Context-Sensitive Pointer Analysis for ArkTS (arXiv:2602.00457)](https://arxiv.org/abs/2602.00457)
