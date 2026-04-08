# LLP 0012: Hardware Security and Trusted Execution Environment

**Type:** Research
**Status:** Draft
**Systems:** Security, Kernel, OS
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-04-08
**Related:** LLP 0002, LLP 0009, LLP 0020

## Summary

Research into the hardware security capabilities available on Expose's target devices (Pixel 10 Pro XL and Nothing Phone (4a) Pro), covering ARM TrustZone, discrete secure elements, TEE operating systems, attestation, and what Expose needs to build to use them.

The main conclusion is narrower than the earlier draft: on shipping hardware, Expose should assume the secure-world components are vendor-specific and mostly non-replaceable. The practical job is to build Expose-side services and per-device adapters that can use those components truthfully on unlocked devices, not to assume a generic "KeyMint over /dev/tee*" path.

> **Note on device naming.** The current LLP set uses `Snapdragon 7 Gen 4` for the Nothing Phone (4a) Pro. Exact marketing and SKU identifiers should still be confirmed on the device itself before Expose depends on SoC-specific claims such as StrongBox presence, codec blocks, or ISP details that may vary by sub-SKU.

---

## 1. Threat Model

Before cataloguing hardware capabilities, we need to state what Expose is trying to preserve.

### 1.1 Security goal

**At minimum, parity with stock Android on the same hardware.** Users switching from stock Pixel or stock Nothing OS should not lose the core hardware-backed properties they already had:

- encrypted storage tied to hardware-backed keys
- credential verification with secure rate limiting
- hardware-backed app and device keys
- truthful boot-state reporting
- passkey support backed by secure hardware

Expose may exceed stock Android in transparency or policy, but the floor should be at least equivalent device security on the same phone.

### 1.2 Threats we need to handle

| Threat | What secure hardware helps with |
|---|---|
| **Device theft while locked** | Credential verification in TEE or SE, rate limiting, and file encryption keys wrapped by hardware-backed secrets |
| **Kernel or root compromise** | Private key material in TEE or SE should remain non-extractable even if the normal world is compromised |
| **Tampered boot chain** | Verified boot state and hardware-backed attestation can report whether the device booted trusted firmware |
| **Credential phishing / replay** | Hardware-backed passkeys and signing keys make credentials non-exportable |
| **Cross-app secret theft** | Per-app or per-service key namespaces can prevent another process from using a protected key directly |

### 1.3 Threats we defer

- state-level physical attacks such as decapping, invasive fault injection, and advanced side-channel work
- DRM licensing and Widevine L1 business constraints
- modem / baseband security
- NFC payments and eSIM provisioning

### 1.4 Implication for the Nothing target

Until Expose confirms otherwise on actual hardware, the safe assumption is that the Nothing Phone offers **TEE-class** security and may or may not offer a discrete StrongBox-class element. That is acceptable for a mid-range Android-equivalent threat model, but it is not the same security ceiling as a Pixel with Titan M2.

---

## 2. Background: What a Mobile "Secure Enclave" Actually Is

Apple's Secure Enclave is a discrete processor with its own boot chain and isolated memory. Android devices reach similar outcomes through a mix of two mechanisms:

- **ARM TrustZone / TEE**: the main application processor runs a normal world and a secure world. The secure world hosts trusted applications for key management, credential verification, biometrics, DRM, and similar sensitive operations.
- **Discrete secure element / StrongBox**: some devices add a physically separate security processor with stronger isolation than a TEE alone.

The key implementation detail from AOSP is that hardware-backed features are split into two layers:

1. **A normal-world service or HAL** that the OS talks to.
2. **A secure-world trusted application (TA)** that performs the sensitive work.

Android's authentication documentation is explicit that these two pieces are connected by a **vendor-specific communication mechanism**. That means the Android-facing API contract and the TEE transport are different layers. Expose cannot assume that implementing an Android HAL API automatically gives it a transport to the vendor TA.

---

## 3. Pixel 10 Pro XL (Tensor G5 + Titan M2)

For security work, the Pixel is the stronger and better-documented platform.

### 3.1 Trusty OS: open source helps, but only up to a point

Google's Trusty documentation says Trusty consists of:

- a small TEE OS kernel
- a Linux kernel driver used to transfer data between the secure environment and Android
- a userspace library used to talk to Trusty trusted apps

This is important for Expose because it means the host-side boundary is inspectable. We can study how Google structures communication with Trusty, and some of that host-side code may be portable or adaptable.

However, AOSP is also explicit that:

- all Trusty apps are developed by a single party
- they are packaged with the Trusty kernel image
- the whole image is signed and verified at boot
- third-party Trusty app development is **not supported**

So the practical interpretation is:

- **yes**, Trusty being open source helps us understand the system and perhaps port host-side pieces
- **no**, it does **not** mean Expose can count on shipping arbitrary new Trusty apps on production Pixel hardware

Expose should assume it is reusing Google's existing secure-world components, not replacing them.

### 3.2 Tensor Security Core and Titan M2

Pixel security is layered:

- **Trusty in TrustZone** handles TEE-resident services such as KeyMint, Gatekeeper, and related security plumbing
- **Tensor Security Core** hardens secure boot and key handling around the main SoC
- **Titan M2** provides a discrete secure element / StrongBox-class root of trust

Titan M2 is the major differentiator. It is the reason Pixel can provide stronger isolation for some keys and stronger resistance to direct hardware attacks than a TEE-only design.

### 3.3 What this means for Expose

The encouraging evidence is that custom ROMs such as GrapheneOS run on Pixels while preserving hardware-backed keystore, attestation, and storage security features. That shows unlocked Pixels can still make meaningful use of Google's secure hardware stack.

But that precedent has to be interpreted correctly:

- it proves a **non-stock Android-based OS** can keep using the secure hardware
- it does **not** prove a brand-new Linux userland can talk to those services without Android-compatible host-side glue

For Phase 0 security prototyping, Pixel remains the best first target because the architecture is documented and the custom ROM precedent is strong.

---

## 4. Nothing Phone (4a) Pro (Qualcomm Snapdragon Target)

The Nothing target is still viable, but it is more opaque and should be treated with lower confidence until Expose validates it on actual hardware.

### 4.1 QTEE and the mainline Linux path

Qualcomm uses **QTEE** (also called QSEE/QTEE in different contexts) for the secure world. Unlike Trusty, it is proprietary.

The good news is that Linux now has a documented **qcomtee** driver in the mainline TEE subsystem. Kernel documentation shows that:

- user space can reach QTEE through the generic TEE ioctl layer and `/dev/tee*`
- under the hood, QTEE services are object-based
- transport rides on Qualcomm SCM / SMC calls and QTEE transport messages

That is useful because it gives Expose a Linux-native kernel path. But it is narrower than the original draft implied:

- it means Expose has a kernel access mechanism
- it does **not** mean the Android KeyMint HAL wire format is now generic or portable
- it does **not** remove the need for Qualcomm-specific user-space adapters

### 4.2 StrongBox / discrete secure element status is still unconfirmed

The reviewed public material for Snapdragon 7 Gen 4 confirms modern TEE / crypto / trusted-memory capabilities, but it does **not** establish that this SoC includes a discrete StrongBox-class secure element comparable to Titan M2.

Until on-device evidence says otherwise, Expose should assume:

- TEE-backed keystore is available
- a discrete secure element may **not** be
- StrongBox-grade guarantees should be treated as an open question, not a design input

### 4.3 Hardware crypto and compliance claims

Qualcomm security hardware is still valuable without StrongBox:

- hardware-backed keys
- inline storage encryption support
- secure boot participation
- attestation rooted in Qualcomm provisioning, where supported

But Expose must be careful with compliance language. FIPS and Common Criteria claims are **module-specific** and often **operational-environment-specific**. Using a Qualcomm SoC with security hardware does **not** make Expose itself FIPS validated or Common Criteria certified.

At most, this can support a narrower "validated component inside" style claim if the exact validated module and operating conditions still apply.

### 4.4 Replacing QTEE is a research path, not a Phase 0 plan

Qualcomm now has public OP-TEE-related code and client libraries. That is useful as reference material and may help explain the hardware interfaces.

However, shipping devices typically enforce signatures on secure-world firmware. Expose should therefore treat "replace QTEE with OP-TEE" as a research path only, not as the baseline integration plan.

### 4.5 TA packaging and firmware preservation remain open questions

For the Nothing target, the current public material reviewed here does not establish exactly where the relevant security TAs live, how they are packaged, or what a full Expose install would need to preserve.

That means Expose must verify, on stock hardware:

- which firmware partitions or filesystems contain the security components
- which ones survive normal flashing workflows
- which components are required for KeyMint, Gatekeeper, and storage encryption to keep working

The expected patterns differ by vendor and should guide what to look for during bring-up. On Pixel, TAs are typically packaged inside the Trusty image on a dedicated secure partition (`trusty_a`/`trusty_b`) that standard OS flashing does not touch. On Qualcomm, TAs have historically been loaded from the normal-world filesystem (e.g. `/vendor/firmware_mnt/image/` or `/vendor/firmware/`) at runtime, meaning an OS install that replaces the vendor partition could break them. Neither pattern should be assumed to hold on the Nothing target without verification, but they indicate where to start looking.

This is a bring-up question, not a solved property.

---

## 5. Comparison

| Capability | Pixel 10 Pro XL | Nothing Phone (4a) Pro |
|---|---|---|
| **TEE OS** | Trusty (documented, open source) | QTEE (proprietary) |
| **Host-side transport** | Trusty-specific Linux driver and userspace IPC stack | `qcomtee` via Linux TEE subsystem, plus Qualcomm-specific object protocol |
| **Discrete secure element** | Titan M2 present | Unconfirmed; do not assume StrongBox |
| **Can Expose replace secure-world OS on stock hardware?** | Effectively no for Phase 0 | Probably no; treat as research only |
| **Public implementation visibility** | High relative to Android devices | Moderate at kernel boundary, low inside secure world |
| **Custom ROM precedent** | Strong for Android-based Pixel ROMs | Limited public precedent |
| **Phase 0 security confidence** | High | Medium to low until hardware is inspected |

**Bottom line:** Pixel is the best platform for initial security integration work. Nothing is still important, but its security plan should be validated on hardware rather than inferred from Qualcomm marketing or Android assumptions.

---

## 6. What Expose Actually Needs to Build

The earlier draft framed this as "implement a KeyMint service over `/dev/tee*`." That is too simple. The real requirement is a layered Expose design:

1. **Expose-facing security services** with stable OS semantics.
2. **Per-device adapters** that know how to talk to the available secure hardware on each platform.

### 6.1 Expose hardware-key service

Expose needs an OS service that offers:

- key generation and storage
- signing and decryption using non-exportable keys
- key wrapping for encrypted storage
- attestation when available
- policy around app / service identity and key namespaces

This service may reuse Android KeyMint concepts, data models, or even some host-side code paths where practical. But it should not assume the Android HAL contract is the same thing as the vendor TA transport.

The adapter layer will likely differ per device:

- **Pixel adapter**: Trusty-oriented host-side path, not generic `/dev/tee*` assumptions
- **Qualcomm adapter**: `qcomtee` plus Qualcomm-specific object invocation

### 6.2 Credential verification and AuthToken plumbing

Credential verification is not just "check a PIN in the TEE." Android's authentication design ties together:

- Gatekeeper (or Weaver, when available)
- biometric TAs
- KeyMint
- shared HMAC-based AuthTokens

If Expose wants Android-equivalent security semantics for lockscreen-gated keys, it needs a normal-world coordinator that preserves these relationships. This is a bigger integration problem than a simple keystore wrapper.

### 6.3 Attestation and passkeys

Android key attestation is useful because it can report:

- whether a key is TEE-backed or StrongBox-backed
- the verified boot key
- whether the device was locked
- the verified boot state (`Verified`, `SelfSigned`, `Unverified`, `Failed`)
- patch level and related metadata

That makes it valuable for Expose-aware services and for truthful device claims.

Two constraints matter:

- unlocked devices must report truthful degraded state; Expose should not try to spoof stock verified state
- ordinary app installation should **not** depend on remote attestation, matching LLP 0020

For passkeys, the most important primitive is hardware-backed key storage. Full attestation should remain a deliberate feature, not an ambient requirement for every app.

### 6.4 Storage encryption lifecycle

Expose needs Android-equivalent lifecycle handling for encrypted storage:

- device-encrypted storage available before first unlock
- credential-encrypted storage unlocked only after successful user authentication
- key release, relock, credential change, and wipe flows coordinated with secure hardware

Mainline Linux already has inline encryption and block-layer support. The hard part is the OS lifecycle daemonry and secure key release policy, not the crypto primitive itself.

### 6.5 Expose attestation layer

Per LLP 0020, Expose may add its **own** attestation root for Expose-aware services. That can be useful, but it is an additive layer:

- it does not replace OEM attestation
- it must not misrepresent an unlocked device as OEM-verified stock
- it should be claim-based and explicit about what is actually being attested

There is precedent for non-stock OSes achieving non-degraded attestation on Pixel hardware. GrapheneOS has its signing key included in the Pixel's `avb_custom_key` mechanism, which allows StrongBox/KeyMint attestation certificates to report a valid verified-boot state rather than "unlocked bootloader." This is a specific arrangement with Google, not a generic capability — but it demonstrates that the mechanism exists and could in principle be extended to Expose if Google were willing.

---

## 7. Relevant Standards and Interfaces

| Standard / interface | What it is | Relevance to Expose |
|---|---|---|
| **GlobalPlatform TEE** | Common TEE architecture and client API conventions | Useful for OP-TEE and parts of the Linux TEE ecosystem, but not a universal contract for Pixel Trusty |
| **Android KeyMint / Gatekeeper / Weaver HALs** | Android-facing contracts for hardware-backed keys and authentication | Important for semantics, token formats, and attestation schema; not the same thing as the secure-world transport |
| **Android key attestation** | Certificate format and claims for hardware-backed keys | The best existing model for truthful boot and security-level claims on these devices |
| **WebAuthn / FIDO2** | Passkey and authenticator standards | Relevant for passkey support; hardware-backed keys matter more than universal attestation by default |
| **FIPS 140-2 / 140-3** | Validation program for cryptographic modules | Relevant only if Expose targets certified deployments; validated components do not automatically make Expose a validated product |
| **Common Criteria** | Evaluation framework for secure components | Useful for understanding hardware claims, but not something Expose inherits automatically |
| **PKCS#11** | Standard userspace crypto-token API | Potential convenience layer Expose could expose on top of its own key service, if it helps standard tooling |

---

## 8. Open Questions

1. **What is the exact security tier of the Nothing target on real hardware?** Confirm the exact SoC / SKU, attestation security level, and StrongBox status on-device instead of inferring it.

2. **What is the minimum viable Pixel host stack?** Determine which Trusty and Titan host-side pieces can be reused or ported into Expose's non-Android userspace.

3. **What is the minimum viable Qualcomm host stack?** Determine what user-space code is required on top of `qcomtee` to reach existing QTEE-backed services.

4. **Where do the Nothing security components live?** Verify which partitions, firmware images, or filesystems hold the necessary TAs and whether Expose must preserve or mount them explicitly.

5. **Do we bootstrap via Android-compatible host services or go straight to Expose-native adapters?** This is the most consequential architectural fork in the security stack. The Android-compatible path means carrying AOSP host-side code (HAL implementations, `hwservicemanager`-like infrastructure) and accepting its maintenance burden, but it de-risks initial bring-up because the host-side glue is known to work with the vendor TAs. The Expose-native path means less AOSP baggage and a cleaner long-term design, but requires reverse-engineering or reimplementing the vendor TA transport from the start. This decision should be made explicitly, not by accident.

6. **How should biometrics fit into the model?** Fingerprint and other biometric flows need to interoperate with the same AuthToken and key-release machinery as PIN / password authentication.

7. **What attestation model is useful for Expose-aware services?** OEM attestation, Expose attestation, and app trust should stay separate, per LLP 0020.

8. **How much of the surface is security architecture versus ecosystem work?** Widevine, NFC payments, eSIM, and some privileged app compatibility questions are not blocked by the TEE architecture alone.

9. **Rollback protection.** Both Titan M2 and Qualcomm's secure boot maintain rollback counters — the hardware refuses to boot firmware older than the current counter value, preventing downgrades to known-vulnerable versions. How does this interact with Expose's update mechanism? If Expose bumps a rollback counter during an OTA update, users cannot downgrade past that point. This needs to be understood before designing the OTA process, and ties into LLP 0009's update model.

---

## 9. Recommended Next Steps

1. **Confirm device facts on actual hardware.** On the Nothing target, inspect the stock device's reported keystore security level, attestation chain, and firmware layout before making further architecture claims.

2. **For the security subsystem specifically, start with Pixel.** This is compatible with LLP 0016's broader choice to prioritize the Nothing device for graphics and driver bring-up. Security and graphics can have different "device #1" choices.

3. **Map the host-side transport for each platform.** Treat Pixel Trusty IPC and Qualcomm `qcomtee` as separate integration efforts from day one.

4. **Design an Expose-native service boundary first.** Do not start by hard-coding Android HAL assumptions into the OS boundary. Put the vendor-specific behavior behind adapters.

5. **Assume TEE-class security on Nothing until StrongBox is proven.** If StrongBox is present, treat it as an upgrade path, not a baseline dependency.

6. **Defer secure-world replacement and compliance claims.** Replacing QTEE or claiming FIPS-level properties should not be on the critical path for Phase 0.

7. **Keep attestation truthful.** Align all future design work in this area with LLP 0020's rule that unlocked devices must say they are unlocked.

---

## 10. Sources

- [AOSP: Authentication](https://source.android.com/docs/security/features/authentication)
- [AOSP: Trusty TEE](https://source.android.com/docs/security/features/trusty)
- [AOSP: Trusty API reference](https://source.android.com/docs/security/features/trusty/trusty-ref)
- [AOSP: Key and ID attestation](https://source.android.com/docs/security/features/keystore/attestation)
- [Linux kernel docs: QTEE](https://www.kernel.org/doc/html/next/tee/qtee.html)
- [Qualcomm: Snapdragon 7 Gen 4 product brief](https://www.qualcomm.com/content/dam/qcomm-martech/dm-assets/documents/Snapdragon-7-Gen-4-Mobile-Platform-Product-Brief.pdf)
- [NIST CMVP FAQ](https://csrc.nist.gov/Projects/cryptographic-module-validation-program/faqs)
- [NIST FIPS 140-3 CMVP Management Manual](https://csrc.nist.gov/csrc/media/Projects/cryptographic-module-validation-program/documents/FIPS-140-3-CMVP%20Management%20Manual.pdf)
- [GrapheneOS: Attestation compatibility guide](https://grapheneos.org/articles/attestation-compatibility-guide)
