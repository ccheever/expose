# LLP 0012: Hardware Security and Trusted Execution Environment

**Type:** Research
**Status:** Draft
**Systems:** Security, Kernel, OS
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Related:** LLP 0002, LLP 0009 (signed app bundles)

## Summary

Research into the hardware security capabilities available on Expose's target devices (Pixel 10 Pro XL, Nothing Phone (4a) Pro), covering ARM TrustZone, discrete secure elements, TEE operating systems, and what Expose needs to build to use them. The goal is to understand what the hardware gives us for free, what we need to implement, and where the risks are.

> **Note on SoC names.** This document refers to Tensor G5 (Pixel) and Snapdragon 7 Gen 4 / SM7750 (Nothing Phone) based on available spec sheets at the time of writing. Verify against the actual hardware when the devices arrive — naming varies across sources and pre-release leaks.

---

## 1. Threat Model

Before cataloguing hardware capabilities, we need to state what we're defending against and what security promise Expose makes to users.

### 1.1 Security goal

**At minimum, equivalent to stock Android.** Users switching from a Pixel or other Android device should not lose any hardware-backed security guarantees: encrypted storage, hardware-bound lock screen, passkey support, secure boot. Over time, Expose can exceed stock Android in specific areas (e.g. stronger app isolation, more transparent attestation) but the floor is parity.

### 1.2 Threats we must address

| Threat | What hardware security provides |
|---|---|
| **Device theft (locked)** | Lock screen credential bound to TEE/SE with rate-limiting. File-based encryption with hardware-wrapped keys. Attacker cannot brute-force or extract data without the credential. |
| **Device theft (after wipe)** | Factory reset protection. Previous owner's credential is required to re-provision. Requires Gatekeeper/Weaver in TEE/SE. |
| **Malicious app reads another app's secrets** | Per-app key namespaces in the keystore. Keys are bound to app identity and cannot be extracted by another app even with root. |
| **OS compromise (root exploit)** | Keys stored in TEE/SE are not extractable even with full kernel compromise. Attestation can detect a tampered OS. |
| **Supply chain (tampered firmware)** | Verified boot chain. Each stage cryptographically verifies the next. Titan M2 / secure boot ROM is the root of trust. |
| **Phishing / credential theft** | FIDO2/WebAuthn passkeys bound to hardware. Credentials cannot be exported or replayed on another device. |

### 1.3 Threats we defer

- **State-level adversaries with physical access** — hardware implants, decapping, side-channel attacks on the SoC. These are real but out of scope for Phase 0.
- **DRM** — Widevine L1 is a business relationship with Google, not a security architecture decision. Deferred.
- **Carrier-level interception** — baseband/modem security is a separate topic with its own deep rabbit hole.

### 1.4 Implication for the Nothing Phone

If the Snapdragon 7 Gen 4 lacks a discrete SPU, the Nothing Phone provides TEE-only security — no StrongBox. This is acceptable for the threat model above (stock Android mid-range devices also lack StrongBox), but it means the Pixel provides strictly stronger guarantees. The Nothing Phone is not a security downgrade from a comparable Android device; it just doesn't match the Pixel's ceiling.

---

## 2. Background: What "Secure Enclave" Means

Apple's Secure Enclave is a discrete, physically isolated processor inside Apple Silicon that handles cryptographic key storage, biometric data, and boot verification. It has its own boot ROM, AES engine, and secure memory — the application processor cannot read its secrets even if fully compromised.

Android devices achieve the same goals through a combination of two mechanisms:

**ARM TrustZone** is a CPU-level feature (present on all ARMv8-A cores) that partitions the same physical cores into a "Normal World" (where the OS runs) and a "Secure World" (where the TEE runs). The hardware enforces memory isolation between the two worlds via the TrustZone Address Space Controller (TZASC). The secure world runs a small OS that hosts Trusted Applications (TAs) for crypto, biometrics, DRM, etc. TrustZone is not a separate chip — it's the same cores running in a different privilege mode.

**Discrete Secure Elements** are physically separate processors with their own silicon, boot chain, and tamper-resistant packaging. They're harder to attack because they share no memory with the application processor. Google's Titan M2 and Qualcomm's Secure Processing Unit (SPU) are examples. Android calls this security tier "StrongBox."

Both of our target devices have TrustZone. The Pixel additionally has a discrete SE (Titan M2). This gives us a hardware security foundation comparable to what Apple provides.

---

## 2. Pixel 10 Pro XL (Tensor G5 + Titan M2)

The Pixel has a three-layer hardware security architecture. This is the strongest security stack of our two target devices.

### 2.1 Layer 1: ARM TrustZone + Trusty OS

Google runs **Trusty**, their open-source TEE OS, in TrustZone's secure world. Trusty hosts Trusted Applications for KeyMint (hardware-backed crypto), Gatekeeper (lock screen verification), and Confirmable UI (trusted display for payment confirmation, etc.).

Trusty's source is available at https://source.android.com/docs/security/features/trusty. This is a significant advantage — we can study the TEE we'll be talking to, and in principle build and deploy our own Trusted Applications.

### 2.2 Layer 2: Tensor Security Core

A dedicated security subsystem with its own CPU, ROM, OTP (one-time-programmable) memory, crypto engine, internal SRAM, and protected DRAM. It hardens secure boot and protects user data encryption keys at runtime. The Security Core works with Trusty but has hardware-level isolation beyond what TrustZone alone provides.

### 2.3 Layer 3: Titan M2

A discrete, tamper-resistant **RISC-V-based secure element** that serves as the hardware root of trust. It is a separate chip from the Tensor SoC.

What Titan M2 handles:
- **Bootloader verification** — verifies the boot chain before the application processor starts
- **Lock screen protection** — rate-limits PIN/password attempts in hardware (can't be bypassed by re-flashing the OS)
- **StrongBox Keymaster** — hardware-backed key generation, storage, signing, and encryption in a physically isolated environment
- **Hardware attestation** — generates attestation certificates chained to a Google-provisioned root key, used for FIDO2/WebAuthn passkeys

Titan M2 runs a proprietary firmware called Nugget OS. Communication from the application processor goes over SPI, through a host-side HAL (`platform/external/nos/host` in AOSP). The firmware is signed by Google and cannot be replaced, but **we don't need to replace it** — we just need to implement the normal-world client side.

### 2.4 TA loading: what survives a custom OS flash?

On Pixels, TAs (KeyMint, Gatekeeper, Weaver, etc.) are packaged inside the **Trusty image** on a dedicated partition (`trusty_a`/`trusty_b`, part of the A/B slot scheme). This image is signed by Google and verified by the secure bootloader independently of Android Verified Boot. The critical point: **flashing a custom OS to `system` or `userdata` does not touch the Trusty partition.** The TAs survive intact. Only reflashing `trusty.img` itself matters, and the bootloader rejects unsigned Trusty images.

This means Expose does not need to ship or extract TAs — they're already present in secure storage that we don't touch during OS installation.

### 2.5 Proven path: Custom ROMs already do this

GrapheneOS, CalyxOS, and other custom ROMs run on Pixels and successfully use Titan M2 for hardware-backed crypto, attestation, and verified boot. **This is the strongest evidence that Expose can use the Pixel's full security stack.** The Pixel bootloader is unlockable, and the secure hardware cooperates with non-stock operating systems.

GrapheneOS ships its own complete `vendor` image derived from the stock Pixel vendor partition, tracking Google's monthly releases. They use Android's hardware-backed KeyStore APIs (which call down to KeyMint in the TEE) for attestation.

---

## 3. Nothing Phone (4a) Pro (Snapdragon 7 Gen 4)

### 3.1 ARM TrustZone + QSEE/QTEE

Qualcomm runs **QSEE/QTEE** (Qualcomm Trusted Execution Environment) as the secure-world OS. Unlike Trusty, QTEE is proprietary. It runs Qualcomm-signed Trusted Applications for KeyMint, Gatekeeper, and DRM (Widevine, PlayReady).

The good news: the QTEE driver is now in the **mainline Linux TEE subsystem**, meaning the kernel-level interface is standard (`/dev/tee*`). A non-Android OS can talk to QTEE through this driver without needing Android-specific infrastructure.

### 3.2 Qualcomm Secure Processing Unit (SPU) — uncertain

Qualcomm's flagship Snapdragon 8 series includes a discrete SPU — a physically isolated subsystem with its own bootloader, clocks, crypto engines, and anti-replay protection. It's Common Criteria EAL 4+ certifiable and meets Android's StrongBox requirements.

**It is unclear whether the Snapdragon 7 Gen 4 (SM7750) includes an SPU.** Qualcomm typically reserves the full SPU for flagship parts. This needs verification — it determines whether we have TEE-only security (good) or TEE + discrete SE (better) on this device.

### 3.3 Hardware crypto

The SoC includes a General Purpose Crypto Engine (GPCE) providing hardware-accelerated AES, SHA, RSA, and ECC. It's FIPS 140-2 certified. Key storage uses hardware-fused keys. These crypto primitives are available to the TEE regardless of what normal-world OS is running.

### 3.4 TA loading: critical difference from Pixel

Unlike the Pixel, **Qualcomm historically loads TAs from the normal-world filesystem at runtime** — specifically from paths like `/vendor/firmware_mnt/image/` or `/vendor/firmware/`. The `.mdt` and `.bNN` segment files are loaded by the kernel's `qseecom` driver, passed to the secure world, and verified against a signature chain rooted in the SoC's hardware fuses. Some critical TAs may be part of early-boot firmware (`tz.img` or `devcfg` partitions), but most are filesystem-loaded.

**Implication: if we replace the vendor partition without preserving those TA blobs, KeyMint/Gatekeeper/Weaver will fail to load.** Expose must either:
- Ship the stock TA blobs alongside our OS (licensing implications — these are Qualcomm proprietary binaries)
- Require users to preserve the stock vendor partition or extract blobs first (like LineageOS does)
- Include a compatibility layer that mounts the stock vendor firmware path

This is the most significant practical difference between our two target devices. On the Pixel, TAs are self-contained in a partition we don't touch. On the Nothing Phone, we must actively manage TA availability.

### 3.5 OP-TEE as an alternative path

Qualcomm now maintains an [official OP-TEE fork](https://github.com/qualcomm-linux/optee_os) and a [TEE client library](https://github.com/quic/quic-teec), signaling growing support for non-Android use of their hardware security features. If OP-TEE support covers the SM7750, this gives us more control than talking to the opaque QTEE. However, **replacing** QTEE with OP-TEE requires either Qualcomm's cooperation to sign the secure-world image, or an unlocked secure boot chain that doesn't enforce secure-world signature checks. In practice, we likely use QTEE as-is and implement the normal-world client.

---

## 4. Comparison

| Capability | Pixel 10 Pro XL | Nothing Phone (4a) Pro |
|---|---|---|
| **TrustZone TEE** | Trusty (open-source) | QTEE (proprietary) |
| **Discrete Secure Element** | Titan M2 (RISC-V) | SPU (unconfirmed on this SoC) |
| **TA loading** | Self-contained in Trusty partition (survives OS flash) | Loaded from vendor filesystem (must be preserved) |
| **TEE kernel driver** | Standard Linux TEE subsystem | QTEE driver in mainline Linux |
| **TEE source available** | Yes (Trusty) | No (QTEE), but OP-TEE fork exists |
| **Custom ROM precedent** | Strong (GrapheneOS, CalyxOS) | Limited |
| **StrongBox-grade crypto** | Yes (Titan M2) | Only if SPU present |
| **Hardware attestation** | Yes (Titan M2 + Google root key) | Yes (QTEE + Qualcomm attestation key) |
| **Bootloader unlockable** | Yes | Yes (Nothing supports it) |

**The Pixel is the stronger platform for security work.** Trusty is open-source, Titan M2 is well-documented in AOSP, and the custom ROM ecosystem has proven the path. The Nothing Phone is viable but more opaque.

---

## 5. What Expose Needs to Implement

Neither device requires us to replace the secure-world OS. We implement the normal-world side — the services and interfaces that marshal requests to the existing TEE and secure element.

### 5.1 KeyMint service

A userspace system service that provides hardware-backed cryptographic operations: key generation, import, signing, encryption, HMAC, and key attestation. On Android this is the KeyMint HAL; the wire protocol is defined in AOSP's AIDL interfaces. We'd implement the same protocol as a Rust system service that talks to the TEE via `/dev/tee*`.

This is the most critical piece — nearly everything else (lock screen, passkeys, encrypted storage) depends on hardware-backed keys.

### 5.2 Gatekeeper / Weaver

**Gatekeeper** verifies the user's lock screen credential (PIN, password, pattern) against a hardware-enrolled secret. The TEE rate-limits attempts and binds the credential to a hardware key, preventing brute-force attacks even with full disk access.

**Weaver** (optional, requires discrete SE) provides a stronger version of the same thing — credential verification happens in the secure element, not just the TEE. On Pixel, Titan M2 serves as the Weaver.

### 5.3 Hardware attestation / FIDO2

For passkeys and WebAuthn, Expose needs to generate attestation certificates chained to the hardware root of trust. On Pixel, Titan M2 handles this — the OS relays the attestation request and returns the signed certificate chain. On the Nothing Phone, QTEE provides TEE-level attestation.

This is important for web authentication (passkeys) and could also be used for Expose's own app signing and verification (related to LLP 0009's trust model).

### 5.4 Verified Boot integration

Both platforms verify the boot chain. When the bootloader is unlocked (as it will be for Expose), hardware attestation will report the device as unlocked/unverified. This is a known trade-off for custom OSes.

Options:

- **Accept "unlocked" attestation state.** Simple, but some services (banking apps, SafetyNet/Play Integrity equivalents) reject unlocked devices.
- **Custom attestation root.** Expose provisions its own attestation keys and certificate chain, separate from Google/Qualcomm. Apps that trust Expose's root will get valid attestation; apps that only trust Google's root won't.
- **Vendor partnership.** If Expose ever reaches a scale where it ships on devices, the OEM could provision Expose's keys in the factory. This is the long-term path but not relevant for Phase 0.

**How GrapheneOS does it (reference model).** GrapheneOS has its signing key included in the Pixel's `avb_custom_key` mechanism — Google has specifically added support for this. This means StrongBox/KeyMint attestation certificates can report a valid verified-boot state for GrapheneOS, not just "unlocked bootloader." Their **Auditor** app performs attestation using Android's hardware-backed KeyStore APIs (calling down to KeyMint in the TEE), verifying the attestation chain, OS identity (via the verified boot fingerprint), and device integrity. It supports both peer-to-peer and scheduled remote checks.

This is a specific arrangement with Google; most custom ROMs get degraded attestation status. Whether Expose could obtain similar treatment is a business question worth exploring once we have a working prototype — it would significantly improve compatibility with security-sensitive apps.

### 5.5 Encrypted storage

File-based encryption (FBE) using hardware-wrapped keys. Both Tensor and Snapdragon support inline storage encryption hardware (the storage controller encrypts/decrypts on the fly without CPU involvement).

**Two tiers of encrypted storage:**

- **Device Encrypted (DE)** storage is accessible after boot but before the user unlocks the device. Uses a key derived from hardware-bound secrets. Needed for things like alarm clocks, incoming call display, and the lock screen itself. The TEE provides the key derivation.
- **Credential Encrypted (CE)** storage is only accessible after the user enters their PIN/password/biometric. The encryption key is derived from a combination of the user's credential and a hardware-bound secret (via Gatekeeper/Weaver in the TEE/SE). This is where app data, photos, messages, etc. live.

**Key wrapping flow:** The raw encryption keys never leave the TEE/SE. The kernel receives a "wrapped" key blob that the inline crypto engine can use but that cannot be unwrapped in software. On credential unlock, the TEE verifies the user's credential via Gatekeeper, then releases the wrapped CE key to the kernel. If the credential is wrong, the TEE refuses — and rate-limits further attempts.

**What Expose needs to implement:** A key management daemon that coordinates with the TEE (via KeyMint) to generate, store, and release wrapped keys at the right lifecycle moments (boot, unlock, lock, user switch). The kernel-side inline encryption support is already in mainline Linux (`blk-crypto` framework with hardware-wrapped key support). The complexity is in getting the lifecycle right — particularly around lock/unlock transitions and what happens when the user changes their credential.

---

## 6. Relevant Standards and Interfaces

| Standard | What it is | Relevance to Expose |
|---|---|---|
| **GlobalPlatform TEE** (v1.3) | Defines TEE system architecture, client/internal APIs, TA management | Both OP-TEE and Trusty implement subsets. Our normal-world client follows the GP TEE Client API. |
| **Android KeyMint/Keymaster** | De facto interface for hardware-backed crypto on mobile | Even as a non-Android OS, we'll likely implement this protocol to talk to existing TAs. |
| **FIDO2 / WebAuthn** | Hardware attestation for passkeys | Requires hardware-backed attestation key. Both Titan M2 and QTEE support this. |
| **FIPS 140-2/140-3** | Crypto module validation | Qualcomm's crypto engines are FIPS-certified; certification transfers to any OS using them correctly. |
| **Common Criteria EAL 4+** | Security evaluation for secure elements | Relevant if we need to make security claims about the hardware. |
| **PKCS#11** | Standard API for cryptographic tokens | Some TEE client libraries expose PKCS#11 interfaces, letting standard crypto libraries (OpenSSL, rustls) use hardware-backed keys transparently. Worth implementing as a convenience layer. |

---

## 7. Open Questions

1. **Does the Snapdragon 7 Gen 4 include an SPU?** This determines whether the Nothing Phone has StrongBox-grade security or TEE-only. Need to check Qualcomm's documentation or the device's Android keystore attestation certificate.

2. **Can we use Qualcomm's OP-TEE fork on SM7750?** If yes, this gives us more control over the secure world on the Nothing Phone. If no, we're limited to QTEE's client interface.

3. **What attestation model do we want?** Accept unlocked state, provision our own root, or defer the decision? This affects how banking apps and other security-sensitive apps behave on Expose.

4. **How do we handle DRM (Widevine)?** Streaming services require Widevine L1 (TEE-backed) for HD content. The Widevine TA runs in the TEE and is licensed from Google. This is a business relationship question, not a technical one, but it affects user experience.

5. **Biometric binding.** Both devices have fingerprint sensors. The TEE handles biometric template storage and matching. Do we implement Android's BiometricPrompt-equivalent interface, or design our own? The TEE-side TAs are already there; we need the normal-world framework.

6. **Relationship to LLP 0009 (signed app bundles).** Hardware attestation could strengthen app bundle verification — the device could attest that it's running a genuine copy of Expose with an intact boot chain, which app developers could check. Worth exploring as part of the trust model.

7. **NFC payments and eSIM.** The secure element is also involved in NFC payments (Google Pay) and SIM/eSIM provisioning. These use the NFC controller's embedded SE and the UICC, not just the TEE — they're a separate integration surface. Users will expect contactless payments and eSIM to work. This is out of scope for this research doc but needs its own investigation.

8. **TA blob licensing on Qualcomm.** If Expose needs to ship Qualcomm's proprietary TA binaries (KeyMint, Gatekeeper, etc.) to support the Nothing Phone, what are the licensing terms? LineageOS sidesteps this by requiring users to flash stock firmware first. We may need a similar approach or a licensing agreement.

9. **GrapheneOS-style attestation partnership.** GrapheneOS has its signing key in the Pixel's `avb_custom_key` mechanism, giving it valid verified-boot attestation. Could Expose obtain similar treatment from Google? This is a business question but has significant technical implications for app compatibility.

---

## 8. Recommended Next Steps

1. **Start with the Pixel.** Trusty is open-source, Titan M2 has AOSP host-side code, TAs are self-contained in the Trusty partition (no blob management), and GrapheneOS provides a reference for how a custom OS integrates with the full hardware security stack.

2. **Implement KeyMint client first.** It's the foundation everything else depends on. Study AOSP's KeyMint AIDL interface and the Trusty IPC mechanism. The `platform/external/nos/host` code in AOSP is the reference for Titan M2 communication.

3. **Solve the Nothing Phone TA blob problem early.** Before committing to the Nothing Phone as a target for security features, determine: (a) whether the TA blobs can be preserved during Expose installation, (b) what the licensing situation is for redistributing them, and (c) whether Qualcomm's OP-TEE fork is an alternative path for SM7750.

4. **Verify SPU on Snapdragon 7 Gen 4.** Check `ro.hardware.keystore` property or attestation certificate chain on a stock Nothing Phone (4a) Pro to determine if StrongBox is present.

5. **Defer attestation model decision.** For Phase 0, accepting "unlocked" attestation is fine. Explore the GrapheneOS-style `avb_custom_key` partnership with Google once we have a working prototype.

6. **Defer DRM/Widevine, NFC payments, and eSIM.** These are important for users but are business/integration problems, not security architecture decisions. Focus on the core security primitives first.
