# LLP 0012: Hardware Security and Trusted Execution Environment

**Type:** Research
**Status:** Draft
**Systems:** Security, Kernel, OS
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Related:** LLP 0002, LLP 0009 (signed app bundles)

## Summary

Research into the hardware security capabilities available on Expose's target devices (Pixel 10 Pro XL, Nothing Phone (4a) Pro), covering ARM TrustZone, discrete secure elements, TEE operating systems, and what Expose needs to build to use them. The goal is to understand what the hardware gives us for free, what we need to implement, and where the risks are.

---

## 1. Background: What "Secure Enclave" Means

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

### 2.4 Proven path: Custom ROMs already do this

GrapheneOS, CalyxOS, and other custom ROMs run on Pixels and successfully use Titan M2 for hardware-backed crypto, attestation, and verified boot. **This is the strongest evidence that Expose can use the Pixel's full security stack.** The Pixel bootloader is unlockable, and the secure hardware cooperates with non-stock operating systems.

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

### 3.4 OP-TEE as an alternative path

Qualcomm now maintains an [official OP-TEE fork](https://github.com/qualcomm-linux/optee_os) and a [TEE client library](https://github.com/quic/quic-teec), signaling growing support for non-Android use of their hardware security features. If OP-TEE support covers the SM7750, this gives us more control than talking to the opaque QTEE. However, **replacing** QTEE with OP-TEE requires either Qualcomm's cooperation to sign the secure-world image, or an unlocked secure boot chain that doesn't enforce secure-world signature checks. In practice, we likely use QTEE as-is and implement the normal-world client.

---

## 4. Comparison

| Capability | Pixel 10 Pro XL | Nothing Phone (4a) Pro |
|---|---|---|
| **TrustZone TEE** | Trusty (open-source) | QTEE (proprietary) |
| **Discrete Secure Element** | Titan M2 (RISC-V) | SPU (unconfirmed on this SoC) |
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
- **Custom attestation root.** Expose provisions its own attestation keys and certificate chain, separate from Google/Qualcomm. Apps that trust Expose's root will get valid attestation; apps that only trust Google's root won't. GrapheneOS does something similar with their Auditor app.
- **Vendor partnership.** If Expose ever reaches a scale where it ships on devices, the OEM could provision Expose's keys in the factory. This is the long-term path but not relevant for Phase 0.

### 5.5 Encrypted storage

File-based encryption (FBE) using hardware-wrapped keys. The encryption keys are generated and stored in the TEE/SE; the kernel uses them for inline encryption but never has access to the raw key material. Both Tensor and Snapdragon support inline storage encryption hardware.

---

## 6. Relevant Standards and Interfaces

| Standard | What it is | Relevance to Expose |
|---|---|---|
| **GlobalPlatform TEE** (v1.3) | Defines TEE system architecture, client/internal APIs, TA management | Both OP-TEE and Trusty implement subsets. Our normal-world client follows the GP TEE Client API. |
| **Android KeyMint/Keymaster** | De facto interface for hardware-backed crypto on mobile | Even as a non-Android OS, we'll likely implement this protocol to talk to existing TAs. |
| **FIDO2 / WebAuthn** | Hardware attestation for passkeys | Requires hardware-backed attestation key. Both Titan M2 and QTEE support this. |
| **FIPS 140-2/140-3** | Crypto module validation | Qualcomm's crypto engines are FIPS-certified; certification transfers to any OS using them correctly. |
| **Common Criteria EAL 4+** | Security evaluation for secure elements | Relevant if we need to make security claims about the hardware. |

---

## 7. Open Questions

1. **Does the Snapdragon 7 Gen 4 include an SPU?** This determines whether the Nothing Phone has StrongBox-grade security or TEE-only. Need to check Qualcomm's documentation or the device's Android keystore attestation certificate.

2. **Can we use Qualcomm's OP-TEE fork on SM7750?** If yes, this gives us more control over the secure world on the Nothing Phone. If no, we're limited to QTEE's client interface.

3. **What attestation model do we want?** Accept unlocked state, provision our own root, or defer the decision? This affects how banking apps and other security-sensitive apps behave on Expose.

4. **How do we handle DRM (Widevine)?** Streaming services require Widevine L1 (TEE-backed) for HD content. The Widevine TA runs in the TEE and is licensed from Google. This is a business relationship question, not a technical one, but it affects user experience.

5. **Biometric binding.** Both devices have fingerprint sensors. The TEE handles biometric template storage and matching. Do we implement Android's BiometricPrompt-equivalent interface, or design our own? The TEE-side TAs are already there; we need the normal-world framework.

6. **Relationship to LLP 0009 (signed app bundles).** Hardware attestation could strengthen app bundle verification — the device could attest that it's running a genuine copy of Expose with an intact boot chain, which app developers could check. Worth exploring as part of the trust model.

---

## 8. Recommended Next Steps

1. **Start with the Pixel.** Trusty is open-source, Titan M2 has AOSP host-side code, and GrapheneOS provides a reference for how a custom OS integrates with the hardware security stack.

2. **Implement KeyMint client first.** It's the foundation everything else depends on. Study AOSP's KeyMint AIDL interface and the Trusty IPC mechanism.

3. **Verify SPU on Snapdragon 7 Gen 4.** Check `ro.hardware.keystore` property or attestation certificate chain on a stock Nothing Phone (4a) Pro to determine if StrongBox is present.

4. **Defer attestation model decision.** For Phase 0, accepting "unlocked" attestation is fine. The custom attestation root question becomes important when third-party apps care about device integrity.

5. **Defer DRM/Widevine.** It's a business deal, not a technical blocker. Focus on the security primitives first.
