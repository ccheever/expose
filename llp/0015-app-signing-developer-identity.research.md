# LLP 0015: App Signing and Developer Identity Models

**Type:** Research
**Status:** Draft
**Systems:** Security, Distribution
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Related:** LLP 0002, LLP 0004, LLP 0009, LLP 0012

## Summary

A comparison of how existing platforms handle app signing and developer identity, and what model fits Expose's open-distribution philosophy. This directly addresses open question 10 in LLP 0002 and informs the signing key lifecycle question in LLP 0009.

---

## 1. Apple (iOS)

**Signing:** Apple controls the entire chain. Developers enroll in the Apple Developer Program ($99/year), which issues a signing certificate tied to a verified real-world identity (individual or organization). Apps are signed with this certificate, then submitted for App Store review. Since iOS 17.4 (EU DMA compliance), alternative app marketplaces and direct website distribution are permitted, but all apps -- including sideloaded ones -- must still be submitted to Apple for "notarization," which scans for malware and re-signs the binary with an Apple-issued ticket. There is no path to run code Apple has not touched.

**Identity:** Strong and centralized. Apple verifies legal identity (government ID for individuals, D-U-N-S number for organizations). This creates high trust but also high friction: $99/year, multi-day enrollment, identity documents required.

**Tradeoffs:** Maximum security guarantees, maximum gatekeeping. Even under the DMA, Apple retains veto power via notarization. The EU alternative marketplace model still requires a 1M-euro letter of credit or prior App Store success to operate a marketplace.

## 2. Android

**Signing:** Android uses self-signed certificates. Any developer can generate a signing key and sign an APK -- no enrollment, no identity verification, no fee. The signing schemes have evolved (v1/JAR, v2 full-APK, v3 with key rotation support, v4 Merkle-tree for incremental installs), but the trust model remains: the key is self-asserted. Google Play adds a layer on top: Play App Signing holds the upload key, and Google re-signs with a distribution key. The Play Integrity API lets apps verify they were installed via Play on a certified device.

**Identity:** Split. Google Play requires identity verification (government ID, D-U-N-S) for Play Console accounts. But sideloaded APKs carry no verified identity at all -- just a self-signed certificate. Play Protect scans sideloaded apps for known malware, but an unknown-but-clean app from an unknown developer gets no signal either way.

**Tradeoffs:** Low friction for developers (free, self-signed), but identity is meaningless outside Play. The self-signed model means "same key = same developer" but says nothing about who that developer is. Key rotation (v3 scheme) is supported but complex.

## 3. Linux Package Distribution

**Debian/Ubuntu:** Repository-level GPG signing. The repository maintainer signs the package index; individual packages are verified against it. Trust is rooted in the distro's keyring, which ships with the OS. Adding a third-party repo means manually trusting a new GPG key. Developer identity is verified through the Debian New Maintainer process (human-reviewed, web-of-trust based), but this only applies to official repo maintainers, not the broader developer population.

**Flatpak/Flathub:** OSTree-based, with GPG signatures on commits and repository summaries. Flathub recently added a "verified" badge where developers confirm ownership of their app ID via a token. This is identity-light: it proves the Flathub publisher controls the upstream project, but not who they are in the real world. No individual package signing -- trust is at the repository level.

**Homebrew:** Trust is essentially social. Formulae are pull requests to a public GitHub repo, reviewed by maintainers. Bottles (prebuilt binaries) are built by Homebrew's CI and served over HTTPS. There is no cryptographic signing of individual packages. Trust is: "Homebrew's CI built this from reviewed source, served over TLS."

**Nix:** Content-addressed store where each package is identified by a hash of all its inputs (source, dependencies, build script). Substitutes (pre-built binaries) from the official cache are signed with the NixOS infrastructure key. Reproducible builds allow independent verification: if you rebuild from source and get the same hash, the binary cache was honest. This is the strongest trust model in the Linux ecosystem, but it relies on build reproducibility, which is not yet universal.

## 4. The Web

**TLS/CAs:** Trust is domain-based, not developer-based. A TLS certificate proves "this server controls example.com," not "the person behind example.com is trustworthy." Certificate Authorities verify domain control (DV), organization identity (OV), or extended validation (EV), but browsers have largely stopped distinguishing these in the UI. Let's Encrypt made DV certificates free and automated, which democratized HTTPS but also means domain-verified identity is nearly costless to obtain.

**Downloadable content:** The web has no standard for signing downloadable files. Users rely on HTTPS (transport security), plus optional out-of-band checksums (SHA256 hashes on the download page). There is no built-in system for verifying who built a binary or that it has not been tampered with after signing.

**Relevance:** Domain-based identity is interesting for Expose's URL-first app loading model. A URL already encodes an origin. But domain identity alone is too weak for native app trust -- domains change hands, CDNs serve content from many origins, and there is no capability contract.

## 5. Sigstore

**What it is:** An open-source project (Linux Foundation / OpenSSF) providing "keyless" code signing. The developer authenticates via OpenID Connect (GitHub, Google, Microsoft identity), Fulcio (a certificate authority) issues a short-lived signing certificate binding the OIDC identity to an ephemeral key, the developer signs the artifact, and the signature plus certificate are recorded in Rekor (an append-only transparency log). The private key is discarded immediately.

**Developer experience:** No key management. Run `cosign sign`, authenticate via browser, done. Verification checks the transparency log: "this artifact was signed by someone who proved they controlled this email/GitHub account at this timestamp."

**Strengths:** Eliminates key management (no long-lived keys to rotate, leak, or lose). Identity is tied to existing accounts developers already have. The transparency log provides public auditability. Adopted by npm, PyPI, Homebrew, and Kubernetes ecosystems.

**Limitations:** Depends on OIDC providers (GitHub, Google) as identity roots. The transparency log is a central service. "Keyless" means signatures are only as trustworthy as the OIDC provider's authentication. Not yet widely used for end-user-facing software distribution (mostly CI/CD pipelines and container images).

**Relevance to Expose:** Sigstore's model is a strong candidate for Expose's developer signing infrastructure. It solves the key management problem that plagues GPG-based systems. The identity layer (OIDC) maps naturally to developer accounts. The transparency log aligns with Expose's "inspectable before execution" goal from LLP 0009.

## 6. Recommendation for Expose

Expose needs a model that is **open** (no $99 gatekeeping fee, no mandatory store), **meaningful** (identity says something real), and **low-friction** (developers should not need to manage GPG keys or navigate a bureaucratic enrollment).

**Proposed approach -- layered trust:**

1. **Self-signed baseline.** Any developer can generate a signing key and sign an `.xpk` bundle. The OS installs it with clear warnings: "signed by an unverified developer." Same key across updates means "same developer as before" but nothing more. This is the Android-level floor.

2. **Sigstore-style identity binding.** Developers can optionally bind their signing key to a verified identity via OIDC (GitHub account, email, domain). Signatures are logged in a public transparency log. The OS displays "signed by github.com/alice" or "signed by alice@example.com." No fee, no enrollment process beyond proving you control the account. This is the practical middle ground.

3. **Expose Directory verification.** Apps listed in the Expose Directory get a "verified" badge indicating the Directory has confirmed the developer's identity claim and run automated safety checks. This is opt-in and free, like Flathub verification but with Expose's own review.

4. **Domain-attested identity.** For URL-loaded instant apps, the signing identity can be attested via the serving domain's TLS certificate, similar to how the web works. The app at `https://example.com/app` is trusted to the degree you trust example.com. This bridges web-style trust into the app model for the instant-loading case.

**Unsigned apps** are allowed in developer mode only, with a system-level toggle and persistent on-screen indicator (similar to Android's "USB debugging" notification). Developer mode is a first-class feature, not a hidden setting.

**Interaction with capabilities:** An app's capability manifest (LLP 0009) is part of the signed package. Broadening capabilities in an update requires re-consent. The trust tier (self-signed vs. identity-bound vs. Directory-verified) could influence default capability grants -- e.g., a Directory-verified app might get network access without a prompt, while a self-signed app requires explicit approval for everything.

**Key rotation and transfer:** Follow the Android v3 model -- the new key is co-signed by the old key, creating a proof-of-succession chain. For Sigstore-style identity-bound keys, the OIDC identity is the stable anchor, so key rotation is natural (new ephemeral key, same GitHub account).

---

## Sources

- [Sigstore Overview - Cosign Signing](https://docs.sigstore.dev/cosign/signing/overview/)
- [Sigstore FAQ](https://docs.sigstore.dev/about/faq/)
- [Apple DMA and Apps in the EU](https://developer.apple.com/support/dma-and-apps-in-the-eu/)
- [Apple EU Alternative App Marketplace Requirements](https://developer.apple.com/support/alternative-app-marketplace-in-the-eu/)
- [Android APK Signature Scheme v4](https://source.android.com/docs/security/features/apksigning/v4)
- [Google Play App Signing](https://support.google.com/googleplay/android-developer/answer/9842756)
- [Play Integrity API Overview](https://developer.android.com/google/play/integrity/overview)
- [Flathub Verified Apps Documentation](https://docs.flathub.org/docs/for-users/verification)
- [NixOS Reproducible Builds](https://reproducible.nixos.org/)
- [Nix Trust Model Discussion](https://discourse.nixos.org/t/trust-model-for-nixpkgs/9450)
- [OpenSSF - Implementing Sigstore](https://openssf.org/blog/2024/02/16/scaling-up-supply-chain-security-implementing-sigstore-for-seamless-container-image-signing/)
