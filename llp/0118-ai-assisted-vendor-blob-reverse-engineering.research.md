# LLP 0118: AI-Assisted Reverse Engineering of Vendor Binary Blobs

**Type:** Research
**Status:** Draft
**Systems:** Hardware, Device Support, Drivers, Reverse Engineering, Tooling
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-28
**Related:** LLP 0011, LLP 0012, LLP 0018, LLP 0019, LLP 0039, LLP 0087, LLP 0108, LLP 0110, LLP 0115

## Summary

The "binary blob problem" gets used as a single bucket, but it's really four overlapping problems: comprehension (we can't read the disassembly), regulation (we can't legally replace it), cryptography (we can't load our replacement onto the device), and integration (we don't have ABI-compatible glue). AI helps a lot with the first, almost nothing with the next two, and meaningfully with the fourth.

The practical implication for Expose is that **AI-assisted RE earns its keep on camera ISP firmware, GPU userspace, sensor HALs, and Wi-Fi/BT firmware**, where comprehension is the actual bottleneck. It is **mostly a non-starter for cellular modems and DRM**, where the wall is regulatory and cryptographic, not comprehension. For the project's two primary target families (Nothing Phone (4a) Pro on Snapdragon 7 Gen 4 and Pixel 10 Pro XL on Tensor G5), the highest-leverage RE work is at the HAL boundary: writing kernel and userspace shims that let extracted vendor blobs interoperate with a Linux-native Expose stack, not rewriting the blobs themselves.

This document also surveys the broader phone landscape — Fairphone, PinePhone, Librem 5, Sony Xperia, OnePlus, Volla, Sailfish-supported devices — to ground the question of "which phones make alternative-OS work easier" in the realities of bootloader policy, vendor source releases, and existing community RE.

## 1. The Binary Blob Problem, Decomposed

"Binary blob" is shorthand for any closed-source vendor component the OS depends on. The umbrella term hides four distinct walls:

| Wall | What it actually blocks | Yields to AI? |
|------|------------------------|---------------|
| **Comprehension** | We can't read the binary well enough to understand what it does or how to talk to it. | **Yes — directly.** This is the wall AI most directly attacks. |
| **Regulation** | Replacing the blob would require regulatory recertification (FCC/CE for RF, MPAA/Widevine for DRM). | No. Understanding is irrelevant if you can't legally ship a replacement. |
| **Cryptography** | Even if we wrote a replacement, the SoC's secure boot chain won't load anything we sign. Vendor signing keys are fused into the silicon. | No. Compromising signing keys is an offensive-security problem, not an RE problem. |
| **Integration** | The blob runs, but in an environment that doesn't match ours (Android-specific ABI, Binder IPC, vendor init, Android logging, libhybris-style mismatches). | **Yes — indirectly.** AI helps write the shims and glue once the interface is understood. |

**The key reframe:** the question isn't "can AI reverse engineer this blob?" but "which wall is actually blocking us?" If the wall is comprehension or integration, AI is a real lever. If the wall is regulation or cryptography, RE produces understanding without producing a deployable artifact.

This decomposition matters for prioritization. Spending months reverse-engineering Qualcomm modem firmware to perfectly understand its protocol does not translate into a shippable replacement, because the regulatory and cryptographic walls remain. Spending the same months on a camera ISP HAL shim or a sensor driver does translate, because there's no equivalent legal or cryptographic barrier to a clean reimplementation.

## 2. Blob Taxonomy: Where AI-RE Pays Off

This section walks the major blob classes on a modern smartphone and rates each on (a) where the wall actually is, and (b) how much AI-assisted RE helps.

### 2.1 Cellular modem firmware — non-starter

**Walls:** Regulation (FCC/CE/3GPP type approval), cryptography (modem subsystem signed boot), comprehension (Hexagon DSP for Qualcomm, proprietary architecture for Samsung Shannon).

**State of RE:** ShannonBaseband and shannon-ril have made partial progress on Samsung Shannon modems. Qualcomm modem firmware runs on Hexagon DSP, an architecture with very thin LLM training coverage compared to ARM/x86. Even where understanding is achievable (the QMI control plane is well-documented), the data plane and RF calibration code is firmly behind the regulatory wall.

**AI leverage:** Low for the firmware itself. **Higher for the kernel-side glue** — `qcom_q6v5_mss` remoteproc loaders, QMI message decoding, QRTR routing. AI helps write the host-side shims that load and talk to the blob, not the blob's replacement.

**Recommendation:** Per LLP 0019, treat the modem as something we *use*, not something we *replace*. Extract the firmware blobs, load via standard remoteproc paths, talk QMI on Qualcomm and (eventually) Shannon IPC on Samsung. Don't burn AI budget trying to rewrite cellular.

### 2.2 GPU userspace + kernel — high leverage

**Walls:** Comprehension (GPU command streams, shader compilers), integration (Android-specific allocator and synchronization conventions).

**State of RE:** This is the success story. **Asahi Linux** reverse-engineered the Apple M-series GPU well enough to run Vulkan and Wayland at usable performance. **Freedreno/Turnip** (Adreno) and **Panfrost/Panvk** (Mali) provide open Mesa drivers via human-led RE that increasingly uses LLMs for command stream documentation and shader compiler work. **Mesa's PowerVR driver** is Vulkan-conformant on BXS-4-64 but doesn't yet cover the Pixel 10 Pro XL's DXT-48-1536 (per LLP 0110).

**AI leverage:** High. GPU command streams have a lot of repetitive structure that LLMs are good at recognizing. Shader compiler reverse engineering benefits enormously from LLM-assisted decompilation cleanup. The integration wall — making vendor userspace blobs work outside Android's gralloc/dma-buf conventions — is exactly the kind of "write the shim that translates A to B" task LLMs handle well.

**Recommendation:** This is one of the highest-leverage AI-RE targets for Expose. For Tensor G5's PowerVR DXT, AI-assisted RE could meaningfully accelerate Mesa upstream work or, failing that, the bounded-probe path described in LLP 0110.

### 2.3 Camera ISP firmware and HALs — high leverage

**Walls:** Comprehension (ISP firmware is dense, full of tuning tables), integration (Android Camera HAL is one of the largest, most complex HALs).

**State of RE:** The libcamera project has been steadily adding open implementations for various ISPs (Raspberry Pi VC4/VC6, Rockchip RKISP, Intel IPU3/IPU6). Vendor-specific ISP tuning data (3A algorithms, lens shading, color matrices) is closed and effectively impossible to fully replicate from scratch — it's the result of months of per-sensor-per-module calibration.

**AI leverage:** High for the *control surface* (programming registers, kicking off captures, getting buffers out) and the HAL shim layer. **Low for image quality tuning** — that's a calibration problem, not an RE problem, and the tuning blobs are signed/encrypted on most modern phones.

**Recommendation:** Per LLP 0018, the realistic Camera v1 path is libcamera plus extracted vendor tuning data, not a clean reimplementation. AI-RE accelerates writing the HAL bridge and decoding tuning data formats. It does not replace the tuning itself.

### 2.4 Sensors and small HALs — high leverage, low risk

**Walls:** Comprehension (often modest — sensor HALs are usually small).

**State of RE:** Sensor HALs (accelerometer, gyro, magnetometer, light, proximity, fingerprint) are typically thin shims around standard I2C/SPI protocols. The sensors themselves often have public datasheets; the proprietary part is usually fusion/calibration logic, not the basic readout.

**AI leverage:** High. These are exactly the kind of small, self-contained binaries where a Ghidra+LLM workflow produces clean Linux drivers in days, not months.

**Recommendation:** Annotate as "low-hanging fruit" for AI-assisted bring-up. Each sensor we own end-to-end is one less Android dependency.

### 2.5 Audio DSP firmware — medium leverage

**Walls:** Comprehension (DSP architectures vary, often Hexagon or proprietary), integration (audio routing through ALSA/PipeWire vs. Android's tinyalsa + audio HAL).

**State of RE:** Qualcomm's audio DSP runs Hexagon firmware (the same DSP family as the modem); RE is non-trivial. MediaTek and Samsung audio DSPs are similarly opaque. PipeWire+WirePlumber on postmarketOS handles call audio routing through ModemManager today (per LLP 0019), but advanced audio effects (echo cancellation, noise suppression) often live in vendor blobs.

**AI leverage:** Medium. The integration glue (audio HAL shimming, routing) yields well. The DSP firmware itself is harder.

**Recommendation:** Use vendor audio DSP blobs as-is via remoteproc; replace only the host-side audio HAL.

### 2.6 Wi-Fi / Bluetooth firmware — medium leverage

**Walls:** Regulation (RF certification, similar to modem but smaller scope), comprehension.

**State of RE:** Wi-Fi/BT firmware has been a frequent vulnerability research target — projects like Project Zero's BCM4339 work (Nexmon for Broadcom Wi-Fi) demonstrate firmware modification is feasible. The regulatory wall is real but less stringent than cellular.

**AI leverage:** Medium-high for understanding firmware behavior and writing host-side drivers; lower for replacement firmware due to RF certification.

**Recommendation:** Use vendor Wi-Fi/BT firmware blobs; replace driver only. AI-RE helps mostly with debugging odd behavior in the host driver.

### 2.7 TEE / TrustZone / secure element — non-starter for replacement

**Walls:** Cryptography (signed boot of secure world), regulation (security certification regimes like FIPS, CC EAL).

**State of RE:** Trustlets running in Qualcomm QSEE and Samsung TEEGRIS have been reverse-engineered by security researchers (Quarkslab, Project Zero), but the goal is vulnerability research, not replacement. Pixel's Titan M2 secure element is a separate chip with its own secure boot chain.

**AI leverage:** Useful for vulnerability research and understanding TEE protocols. **Low for replacement** — the cryptographic wall is absolute.

**Recommendation:** Per LLP 0012, treat TEE as a service we call into for keystore/attestation, not something we replace. Don't burn budget here.

### 2.8 DRM (Widevine, PlayReady) — non-starter

**Walls:** Regulation (Widevine is CDM-licensed by Google; the CDM blob is a contract obligation to talk to license servers), cryptography (CDM signed and provisioned).

**State of RE:** Widevine has been broken at the L3 (software) level multiple times; L1 (hardware-backed) remains intact. None of these breaks produce a *legitimate* alternative.

**AI leverage:** Zero for any shippable purpose.

**Recommendation:** If we want streaming services that require Widevine L1 (Netflix HD, Disney+ in HD), we ship the licensed CDM blob. Otherwise we accept SD-only on protected content. Not an RE problem.

### 2.9 NFC and biometrics — case-by-case

**Walls:** Mostly integration. NFC stacks (libnfc-nci) are reasonably documented. Fingerprint sensors range from "trivial SPI device with public datasheet" to "deeply proprietary with on-sensor signed firmware" (e.g., Goodix's recent under-display sensors).

**AI leverage:** Medium-high for the easier cases, lower for under-display sensors with proprietary matching algorithms.

### 2.10 Summary table

| Blob class | Primary wall | AI-RE leverage | Expose recommendation |
|------------|--------------|----------------|----------------------|
| Cellular modem | Regulatory + Crypto | Low | Use blobs (LLP 0019) |
| GPU userspace | Comprehension + Integration | **High** | RE-friendly target |
| Camera ISP | Comprehension + tuning calibration | High (control), Low (tuning) | Hybrid (LLP 0018) |
| Sensor HALs | Comprehension (modest) | **High** | Replace cleanly |
| Audio DSP | Comprehension + Integration | Medium | Use blobs, replace HAL |
| Wi-Fi/BT firmware | Regulatory + Comprehension | Medium | Use blobs, RE driver |
| TEE / Secure element | Crypto + Regulatory | Low (replacement) | Treat as service (LLP 0012) |
| DRM (Widevine) | Regulatory + Crypto | Zero | License or live without |
| NFC | Integration | Medium-High | Mostly clean reimpl |
| Fingerprint | Variable | Variable | Per-sensor decision |

## 3. State of AI-Assisted Reverse Engineering (2026)

What you can actually do with AI in RE today, what you can't, and where the field is moving.

### 3.1 The standard toolchain

The conventional RE workflow is: extract firmware → load in Ghidra/IDA/Binary Ninja → run the decompiler → manually annotate types and symbols → write up findings. Every step has been augmented by LLMs in the last few years.

| Tool | LLM augmentation |
|------|-----------------|
| **Ghidra** (NSA, open source) | Multiple community plugins (GhidrAssist, GhidrAI, Sidekick) that pipe decompiler output through an LLM for variable renaming, function summarization, and type inference. MCP server integrations (e.g., Ghidra MCP) let agents drive Ghidra programmatically. |
| **IDA Pro / Hex-Rays** | Commercial plugins (DecompAI, Sidekick) and open ones (IDA Pro MCP) provide similar LLM hooks. Hex-Rays' decompiler is still the strongest non-LLM decompiler; the LLM cleans up its output. |
| **Binary Ninja** | First-party LLM features and plugin ecosystem; particularly strong on the scripting API for agent workflows. |
| **radare2 / Cutter** | Open-source, scriptable, well-suited for agent-driven workflows. |
| **Frida** | Dynamic instrumentation; not RE per se but feeds runtime observations into LLM-assisted analysis. |
| **binwalk, firmware-mod-kit** | Firmware extraction; LLM-assisted format guessing helps with unusual containers. |

### 3.2 What LLMs do well in RE

- **Function summarization.** Given decompiled C, an LLM produces a one-paragraph "what this does" that's roughly accurate for ARM/x86/ARM64 code in the training distribution.
- **Variable and field renaming.** Hex-Rays produces `v1`, `v2`, `a1`; LLMs guess `socket_fd`, `read_count`, `header_buf` based on call patterns and string references. Save hours per binary.
- **Type and struct recovery.** When a function takes a pointer that's used in N ways, LLMs propose plausible struct layouts. Often wrong on details, useful as a starting point.
- **Identifying common idioms.** State machines, parsers, crypto primitives (especially well-known constants like AES S-boxes, SHA round constants), networking protocols. LLMs flag these reliably.
- **Translating RE notes to working code.** Once you understand a protocol, asking an LLM to "write a Linux driver that does this" produces a working scaffold faster than typing it.

### 3.3 What LLMs do poorly in RE

- **Exotic ISAs.** Hexagon DSP (Qualcomm modem/audio/AI), various AI accelerators, custom microcontroller cores. Training data is thin; LLM output is unreliable. Asahi Linux's M1 GPU work was done largely by hand because LLMs of the time couldn't help much with the AGX command stream.
- **Obfuscated or anti-tamper code.** Modern DRM and TEE blobs use control-flow flattening, opaque predicates, and string encryption. LLMs get confused.
- **Calibration data.** Camera tuning tables, RF calibration — these aren't code. LLMs can't reverse-engineer image quality.
- **Verifying correctness.** LLM-proposed type recovery often looks plausible but is subtly wrong. Without runtime testing or symbolic execution backstop, you can ship bugs that took minutes to write and weeks to find.

### 3.4 Notable projects and prior art

- **Asahi Linux** (M-series Apple Silicon): Hand RE of GPU, USB, audio, NVMe, video codecs. Demonstrates that small teams can RE a closed platform to genuine usability. Increasingly uses LLM tools but the foundational work was largely hand-done. Worth studying as an existence proof for Expose.
- **postmarketOS**: Runs mainline Linux on hundreds of phones via the Halium/libhybris approach (Android driver blobs in a Linux userspace). The pragmatic baseline for "what does it look like to use vendor blobs cleanly?"
- **Replicant** (libsamsung-ipc): Older Samsung Shannon modem RE. Shows what's achievable when the wall is purely comprehension on a constrained interface.
- **Project Zero / BCM Wi-Fi work** (Nexmon): Shows firmware modification is feasible when you can reach signing-bypass primitives.
- **DARPA AMP / academic neural decompilation**: Research direction toward LLMs that produce more accurate decompilation than Hex-Rays. Not yet at production quality but worth tracking.

### 3.5 Practical workflow for an Expose RE task

A reasonable agent-assisted workflow for, say, reverse-engineering a fingerprint sensor HAL on the Nothing Phone:

1. Extract `vendor.fingerprint.so` from a stock OTA.
2. Load in Ghidra, run auto-analysis.
3. Run a Ghidra-MCP-driven agent to: identify exported symbols, propose function names/types, identify call sites that touch `/dev/spi*` or vendor ioctls.
4. Cross-reference with the Android fingerprint HAL spec and any known SDK calls.
5. Use Frida on a stock device to log call sequences during enrollment/match.
6. Triangulate static and dynamic findings into a protocol document.
7. Hand the protocol doc to an LLM to draft a Linux driver scaffold.
8. Iterate against real hardware.

Expected outcome on a small HAL like fingerprint: days to weeks, not months. On a large blob like camera HAL: months. On a modem: don't.

## 4. Target Hardware: Nothing Phone (4a) Pro

**SoC:** Qualcomm Snapdragon 7 Gen 4 (per LLP 0019).
**GPU:** Adreno (specific generation tied to 7 Gen 4).
**Modem:** Integrated Qualcomm.
**Camera ISP:** Qualcomm Spectra (integrated).
**Audio:** Qualcomm Aqstic + Hexagon audio DSP.
**Wi-Fi/BT:** Qualcomm FastConnect (integrated).
**Secure boot:** Qualcomm Secure Boot, with QSEE TEE.

**RE picture:**

- **GPU (Adreno):** This is the *easy* GPU case. Mesa's Freedreno/Turnip drivers cover Adreno well; for many Snapdragon generations the Linux-native graphics path is more or less ready. AI-RE leverage here is "fill gaps and chase regressions," not "build the driver."
- **Modem:** Qualcomm QMI/QRTR over the standard remoteproc path. We use the firmware blob, talk to it via mainline Linux (per LLP 0019).
- **Camera:** Qualcomm Spectra is closed but has had some libcamera attention. The bigger problem is tuning data; the 4a Pro's camera tuning is Nothing-specific. A workable Expose camera v1 here probably extracts vendor tuning data and uses it through libcamera.
- **Audio DSP:** Hexagon, used as-is.
- **Wi-Fi/BT:** ath11k/ath12k (mainline) plus firmware blob.
- **TEE:** QSEE used as a service, not replaced.

**Why this device is RE-friendly:** Qualcomm's surface is the most-trodden in the open Linux mobile world. postmarketOS, mainline Linux, and Mesa all have years of Qualcomm work to build on. AI-RE accelerates the *integration* layer here more than the comprehension layer, because most of the comprehension work has been done.

**Net:** Of the two primary targets, the Nothing Phone is the better AI-RE target precisely because it's the "easier" one — there's more open work to attach to, and AI helps most when there's an existing scaffold.

## 5. Target Hardware: Pixel 10 Pro XL

**SoC:** Google Tensor G5 (TSMC-fabbed; significant architectural change from Samsung-fabbed G1–G4).
**GPU:** Imagination PowerVR DXT-48-1536 (per LLP 0108, LLP 0110).
**Modem:** Samsung Exynos 5400 (per LLP 0019; subject to change in future Tensors).
**Camera ISP:** Google's own ISP block within Tensor.
**TPU:** Google Edge TPU (proprietary AI accelerator).
**Audio DSP:** TBD (Tensor G5 internal DSP block).
**Wi-Fi/BT:** Likely Broadcom or Synaptics; not yet confirmed in-tree.
**Secure boot:** Google Verified Boot + Titan M2 secure element (separate chip).

**RE picture:**

- **GPU (PowerVR DXT-48-1536):** Per LLP 0110, the public Mesa PowerVR driver does not yet cover this part. This is exactly the kind of gap AI-RE could attack — Mesa already has *a* PowerVR driver, so the RE problem is "extend an existing driver to a new SKU" rather than "build from zero." That said, it's still substantial work and benefits from coordination with the Mesa PowerVR upstream.
- **Modem (Exynos 5400):** Per LLP 0019, the single biggest telephony risk. Shannon modems have partial RE coverage but the 5400 specifically is undocumented. Not a candidate for replacement; the open question is whether the vendor RIL blobs can be shimmed cleanly enough to be useful. AI helps with the *shim*, not the modem.
- **Tensor TPU:** Closed. Google publishes very limited information. RE is theoretically possible but the AI accelerator instruction format is custom. Probably treat as "TPU-dependent features only work via vendor stack" for now.
- **Camera ISP:** Tensor's camera pipeline is heavily Google-tuned (HDR+ etc.). Even if the ISP itself were open, the secret sauce is in the post-processing. Realistically: extract and use, don't replace.
- **Titan M2:** Like other secure elements, not a replacement target.

**The Pixel 10 Pro XL paradox:** Pixels are usually the *easiest* phones for alternative-OS work — Google publishes factory images, lets you unlock the bootloader cleanly, and has a long history of supporting custom ROMs. *But* the Tensor G5 specifically is the hardest Pixel yet for Expose, because:

- The PowerVR GPU has no mature open driver for this SKU
- The Exynos modem has no open driver path at all
- The Tensor TPU is the most proprietary part of the system
- Google's Camera HAL is even more closely held than usual because it differentiates the product

So unlocking the bootloader is easy; *shipping a working OS* is hard.

**Net:** The Pixel 10 Pro XL is high-risk-high-reward for AI-RE. The PowerVR GPU work is the single most valuable RE target on the device — if we crack DXT-48-1536, we have a genuine answer for Pixels. But it's also the most work.

## 6. Other Notable Phones

For context: which other phones make alternative-OS work easier or harder, and why. This isn't a commitment to support them — it's a map of where the friction points are.

### 6.1 Friendlier territory

- **Sony Xperia (1 / 5 / 10 series):** Sony's **Open Devices Program** publishes complete AOSP sources for unlocked Xperia models, including kernel and many driver sources. Sailfish OS officially supports Xperia. The closest thing to "a major OEM that wants you to RE their phones." Snapdragon SoCs make the open Linux story tractable.
- **Fairphone 5 / 6:** Built around long-term support, modular design. Fairphone publishes kernel sources promptly and works with /e/OS, Ubuntu Touch, postmarketOS. Qualcomm-based. The open-mobile-OS community's favorite "production" phone.
- **OnePlus (older models, 6/6T/7/7T era):** Historically the easiest mainstream phones to unlock and ROM. SDM845-era OnePlus 6/6T are heavily covered by postmarketOS and mainline Linux. Newer OnePlus has tightened bootloader policy somewhat but is still friendlier than most.
- **Asus Zenfone / ROG Phone:** Bootloader unlock available; decent custom ROM support. Snapdragon-based.

### 6.2 Purpose-built Linux phones (limited reach, useful as references)

- **PinePhone / PinePhone Pro:** Designed from the start for mainline Linux. Allwinner A64 (PinePhone) or Rockchip RK3399S (Pro). Modem is a Quectel module that speaks AT/QMI directly — no Android RIL involved. **Excellent reference for what a fully open mobile stack looks like; weak hardware for shipping a flagship competitor.** Worth studying for Expose's reference architecture.
- **Librem 5:** Purism's fully libre phone, NXP i.MX 8M Quad. Hardware kill switches. **Even weaker hardware than PinePhone, but useful as a "no blobs anywhere" reference.** Demonstrates what RYF (Respects Your Freedom)-grade looks like in practice.
- **Volla Phone:** Sold as a partner device for Ubuntu Touch and other alt-OSes. MediaTek-based recent models. Limited hardware, decent OS partner story.

### 6.3 Hostile or impractical territory

- **iPhone:** Apple's secure boot chain is unbeatable on production hardware (requires Apple-signed firmware on every boot). Even with full software RE, you can't ship an OS to it. Not a candidate. Worth noting only because Asahi Linux works on Macs because the boot policy is *different there* — Apple deliberately allowed third-party OSes on Apple Silicon Macs but did not on iPhones.
- **Samsung Galaxy S/Note/Z series:** Knox flips a one-way fuse on bootloader unlock. Bootloader unlocking is region-locked (US carrier models often can't be unlocked at all). Hostile to alt-OS work. Even where unlockable, the Exynos modem RE problem is the same as on Tensor.
- **Xiaomi / Redmi / Poco:** Bootloader unlock is theoretically possible but Xiaomi has made it progressively harder (mandatory waiting periods, account verification). MediaTek-heavy lineup adds RE complexity (MTK is less open than Qualcomm).
- **Huawei (post-sanctions):** Hardware (Kirin) is opaque, no Google Mobile Services, HarmonyOS NEXT internals. Per LLP 0115, useful as a *case study* in shipping a non-Android mobile OS at scale, but the device family itself is impractical for Expose RE.

### 6.4 Notable historical and edge cases

- **HarmonyOS NEXT-capable Huawei devices:** The most interesting recent existence proof of "ship a non-Android mobile OS at scale." Studying their stack (per LLP 0115) is more valuable than trying to run Expose on their hardware.
- **KaiOS devices:** Feature-phone class, Mozilla-derived. Demonstrates that a small team can ship a mobile OS, but on much weaker hardware.
- **/e/OS, GrapheneOS, CalyxOS:** Not separate phones but separate *OSes for Pixels*, primarily. They illustrate what's achievable on Pixel hardware *with* the vendor blobs — i.e., the LineageOS/Halium playbook applied with security or privacy focus. Their existence is the strongest evidence that the blob-extraction approach works on Pixels.
- **Sailfish OS (Jolla) on Sony Xperia:** Real shipping non-Android mobile OS, on real hardware, today. Uses a hybrid stack (oFono on top, Android RIL blobs underneath). The "Xperia + libhybris" approach is the closest shipping precedent to what Expose's pragmatic Pixel/Nothing path would look like.

### 6.5 What this map suggests for Expose

Three observations:

1. **Snapdragon is the path of least resistance** for AI-RE in the Linux mobile world. Any time we need to compare approaches, comparing against postmarketOS on a Snapdragon device tells us what's achievable.
2. **Sony Xperia and Fairphone are the "third reference device" candidates** if we ever want to test the Expose stack outside the Nothing/Pixel pair. Both have legible kernel sources and a friendlier vendor relationship than typical OEMs.
3. **The Pixel 10 Pro XL is harder than its predecessors** for alt-OS work — which is the opposite of the historical Pixel pattern. The bootloader is still open; the silicon is more closed.

## 7. Recommendations for Expose

### 7.1 The priority stack for AI-RE work

In order of expected leverage per unit of effort:

1. **Sensor HALs and small device drivers** on both Nothing and Pixel. Small surface area, clear protocols, AI-RE produces clean Linux drivers in days. Get these into the project's HAL layer early.
2. **Camera HAL bridging to libcamera**, using extracted vendor tuning data. Per LLP 0018. AI helps write the bridge; vendor data stays closed.
3. **PowerVR DXT-48-1536 work for Tensor G5** — only if we commit to the Pixel as a real graphics target. This is the biggest single AI-RE bet on the Pixel side.
4. **Adreno gap-filling** on Nothing — usually unnecessary, but AI-RE accelerates any Snapdragon 7 Gen 4-specific issues that come up.
5. **Wi-Fi/BT host driver shims** — moderate work, moderate value; mostly we just use the firmware.

Explicitly **deprioritized for AI-RE**:

- Modem firmware (Qualcomm or Samsung)
- DRM / Widevine
- TEE / Titan M2 / QSEE replacement
- Tensor TPU

These are not where to spend AI-RE effort. They are where to *use vendor surfaces as services*, per LLP 0012 and LLP 0019.

### 7.2 The shape of the work

The dominant pattern should be: **don't replace the blob, replace the integration**. Most AI-RE tasks for Expose look like:

- Read the vendor blob's exported interface in Ghidra
- Identify what kernel ioctls / shared-memory regions / firmware images it expects
- Write a Linux-native shim that satisfies those expectations without depending on Android's `init`, Binder, properties, logging, or service manager
- Validate against real hardware

That's an integration problem, not a comprehension problem, and AI is good at it.

### 7.3 Tooling investments

If AI-RE becomes a real workstream, the project would benefit from:

- A standardized Ghidra+MCP setup so agent runs are reproducible
- A small "RE harness" repo with extraction scripts, common Ghidra scripts, and known-good firmware blob inventories
- Integration with the existing build-machine infrastructure for batch firmware extraction
- A protocol-document template (similar to existing LLP types) for capturing RE findings in a form that survives staff turnover

None of this is urgent; mention it here so we have a path if AI-RE becomes a recurring activity.

### 7.4 What would change the picture

The recommendations above are based on 2026 capabilities. Things that would shift them meaningfully:

- A purpose-built decompilation model (DARPA AMP-style, or whatever the next generation of neural decompilers looks like) that handles Hexagon at production quality. Would partially open up the modem and audio DSP frontiers.
- Mesa upstream gaining DXT-48-1536 support before we'd otherwise need to RE it. Would remove the largest single Pixel-side gamble.
- A regulatory shift around modem firmware RF certification (unlikely on the relevant timescale).

We should re-read this LLP every six to twelve months and update.

## 8. Open Questions

1. **Is the Tensor G5's modem actually still Exynos 5400, or has Google shifted to a MediaTek modem in G5?** Public reporting has been mixed; LLP 0019 currently assumes Exynos 5400. If the modem family changed, the Pixel telephony picture changes significantly.
2. **What's the realistic AI-RE budget the project can sustain?** A focused two-person AI-RE workstream over six months is one shape; opportunistic AI-RE alongside other work is a different shape with different blob-class priorities.
3. **Should we maintain a "Reference Phone B" outside the Nothing/Pixel pair?** A Sony Xperia 1 VI or Fairphone 5 would diversify our hardware exposure and provide a useful sanity check on portability claims (per LLP 0104, LLP 0116). The cost is real (another device to support), but the option is worth evaluating.
4. **How do we govern use of LLM-generated RE artifacts?** Some LLM-assisted RE produces output of uncertain provenance. We should have a clear policy on what gets checked into the repo vs. kept as ephemeral analysis. (Worth its own LLP if it becomes a recurring question.)

## Sources

Repo sources:

- LLP 0011: [Base System Selection](./0011-base-system-selection.research.md)
- LLP 0012: [Hardware Security and TEE](./0012-hardware-security-tee.research.md)
- LLP 0018: [Camera Pipeline](./0018-camera-pipeline.research.md)
- LLP 0019: [Telephony Stack Options](./0019-telephony-stack.research.md)
- LLP 0039: [Kernel Foundation Rationale](./0039-kernel-foundation-rationale.research.md)
- LLP 0087: [Secondary Target GPU Strategy](./0087-secondary-target-gpu-strategy.research.md)
- LLP 0108: [Pixel 10 Pro XL Initial Stock Findings](./0108-pixel-10-pro-xl-initial-stock-findings.research.md)
- LLP 0110: [Pixel 10 Pro XL Graphics Stack Paths](./0110-pixel-10-pro-xl-graphics-stack-paths.research.md)
- LLP 0115: [HarmonyOS Lessons](./0115-harmonyos-lessons.research.md)

External references (general orientation):

- Asahi Linux: <https://asahilinux.org/>
- postmarketOS device wiki: <https://wiki.postmarketos.org/wiki/Devices>
- Mesa PowerVR driver: <https://docs.mesa3d.org/drivers/powervr.html>
- Linux PowerVR kernel driver: <https://docs.kernel.org/gpu/imagination/index.html>
- Sony Open Devices Program: <https://developer.sony.com/develop/open-devices>
- Fairphone source releases: <https://code.fairphone.com/>
- PinePhone wiki: <https://wiki.pine64.org/wiki/PinePhone>
- libcamera: <https://libcamera.org/>
- ShannonBaseband: <https://github.com/grant-h/ShannonBaseband>
- shannon-ril: <https://github.com/cult-of-mari/shannon-ril>
- Ghidra: <https://ghidra-sre.org/>
- Project Zero on BCM Wi-Fi (Nexmon): <https://github.com/seemoo-lab/nexmon>
- Frida: <https://frida.re/>
