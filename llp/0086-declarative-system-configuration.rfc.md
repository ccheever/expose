# LLP 0086: Declarative System Configuration

**Type:** RFC
**Status:** Draft
**Systems:** OS, Settings, Distribution, Security, Enterprise
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-10
**Related:** LLP 0002, LLP 0004, LLP 0009, LLP 0021, LLP 0058, LLP 0066, LLP 0067, LLP 0068, LLP 0070, LLP 0080

## Summary

This RFC proposes making the entire user-facing configuration of an Exposé device expressible as a single, declarative, human-readable document — a **system profile**. A system profile describes the desired state of a device: which apps are installed, how permissions are set, what the home screen looks like, which settings are active, and which policies are enforced. Applying a profile to a device converges the device to match that description, installing or removing apps, toggling settings, and arranging the home screen as specified.

This is not backup and restore (LLP 0080). Backup preserves *data* — messages, photos, app state. A system profile describes *configuration* — what the device should look like and how it should behave, independent of any particular user's data. You can apply the same profile to a thousand devices and each will have the same apps, settings, and policies, but different data.

**Key design decisions:**

1. **Profiles are TOML documents.** Human-readable, diffable, editable with a text editor, versionable in git. Not JSON (too noisy), not YAML (too surprising), not a binary format. TOML is simple enough for a non-developer to read and edit.

2. **Profiles are layered.** A device's effective configuration is the merge of zero or more profiles, applied in order. A base "Exposé defaults" profile ships with the OS. A user's personal profile overlays it. An enterprise MDM profile can overlay that with enforced policies. Layers compose cleanly because profiles are declarative — they describe desired state, not imperative steps.

3. **Profiles are partial by default.** A profile only needs to specify what it cares about. Omitted fields are inherited from the layer below. A kiosk profile might specify only "these three apps, nothing else, lock the home screen" and leave everything else at defaults.

4. **Two enforcement modes: advisory and enforced.** Advisory fields are defaults that the user can override. Enforced fields are locked — the user sees them but cannot change them. Enterprise profiles use enforced mode for policy compliance. Personal profiles are always advisory.

5. **Profiles can reference apps by ID without pinning versions.** The profile says "install `dev.example.notes`" and the OS resolves the latest signed version. Pinning a specific version is optional and primarily useful for kiosk/enterprise deployments.

6. **A `expose profile export` command captures the current device configuration as a profile.** This is how users create profiles — configure the device the way you want it, then export. No need to write TOML by hand (though you can).

7. **Profile application is atomic and idempotent.** Applying a profile is a transaction: it either converges the device fully or rolls back. Applying the same profile twice is a no-op. This is the NixOS property that makes declarative configuration trustworthy.

8. **Enterprise profiles are delivered via MDM and signed.** An organization signs its profile with its own key. The device verifies the signature before applying. The user can see exactly what the profile specifies (transparency), but enforced fields cannot be overridden while the profile is active. The user can always remove the enterprise profile entirely (and the MDM can respond by revoking access to corporate resources, but cannot brick the device).

## Motivation

### Setting up a new phone is tedious

The typical new-phone experience in 2026:

1. Sign in to your account.
2. Wait for apps to download (30-90 minutes).
3. Sign in to each app individually.
4. Rearrange the home screen.
5. Adjust 50+ settings (notification preferences, display brightness curve, keyboard settings, accessibility, Do Not Disturb schedules, default apps, etc.).
6. Re-grant permissions to apps that need them.
7. Discover three weeks later that some obscure setting you relied on is still at the default.

This is a terrible experience that both iOS and Android have tried to solve with backup-and-restore, and it mostly works — if you're moving between devices on the same platform and you don't care about which settings you're getting. But backup-and-restore is opaque: you can't inspect what's in it, you can't edit it, you can't share a subset of it, and you can't apply it to a device that isn't yours.

### Reproducibility is a superpower

NixOS proved that declarative system configuration transforms the relationship between a user and their computer. When your system is described by a document:

- **You can diff two configurations.** "What changed between my old setup and my new one?" is answerable by looking at a text diff.
- **You can version-control your configuration.** Check it into git. See the history. Roll back a settings change that broke something.
- **You can share your configuration.** "Here's my setup, try it" becomes as easy as sending a file.
- **You can reproduce your environment.** A new device with the same profile is identical (modulo data) to the old one.
- **You can reason about your device.** Instead of clicking through 15 settings screens to understand the current state, you read one document.

No mobile OS offers this today. The closest is Apple Configurator for enterprise iOS, which is a proprietary GUI tool that produces opaque XML profiles. Android's managed configurations are similarly opaque and enterprise-only.

### Enterprise, fleet, and kiosk use cases

The enterprise value alone justifies this feature:

- **Fleet provisioning.** A company issues 500 phones to employees. Today: each phone is manually configured or goes through a clunky MDM enrollment flow. With profiles: create one profile, apply it to 500 devices. Done.
- **Kiosk mode.** A restaurant uses phones as ordering terminals. The profile specifies: install the ordering app, lock the home screen, disable the browser, enforce always-on display. The profile is a few lines of TOML.
- **Classroom deployment.** A school distributes tablets to students. The profile installs educational apps, enforces content filtering, and disables app installation. A teacher can update the profile to add a new app and push it to all devices.
- **Compliance.** A security team requires all company devices to have disk encryption, a minimum passcode length, and no sideloading. The profile enforces these as non-negotiable. Auditing is trivial: diff the device's effective configuration against the required profile.
- **Accessibility presets.** A profile for low-vision users with bold text, large fonts, high contrast, and VoiceOver enabled. A profile for motor-impaired users with dwell control and switch access configured. These are high-value, shareable archetypes — "my grandmother got an Exposé phone, what profile should I apply?"
- **Developer environments.** An open-source project publishes a profile for contributors: "install these tools, set up these developer options, enable USB debugging." New contributors get a working environment in minutes.

### How hard is this?

This RFC is feasible because Exposé already has most of the prerequisites:

- **Content-addressed package store (LLP 0009, 0067).** App installation is already declarative — specify an app ID, the store resolves it. Profiles just need to list app IDs.
- **Structured settings system.** Exposé's settings service stores preferences as typed key-value pairs. Exporting and importing them is straightforward.
- **Capability-based permissions (LLP 0021).** Permissions are already declarative: an app declares capabilities, the user grants them. A profile can pre-grant or pre-deny capabilities.
- **Atomic OTA updates (LLP 0068).** The OS already knows how to atomically apply system-level changes. Profile application extends this to user-level configuration.
- **Backup format (LLP 0080).** The backup system already enumerates every category of device state. The profile system needs to manipulate the same categories, just declaratively rather than as opaque blobs.

**Shared prerequisite: a structured settings service.** Both this RFC and LLP 0090 (on-device development) depend on the settings service storing preferences as typed, enumerable key-value pairs — not opaque blobs or scattered config files. The settings service must support: enumerating all settings and their current values, reading/writing settings programmatically, and subscribing to changes. This is a core system service that should be designed with profile support in mind from the start, even if profiles ship later.

The genuinely new work is:

1. Designing the profile schema (and keeping it aligned with the settings service's key namespace).
2. Building the profile application engine (convergence logic).
3. Building `expose profile export`.
4. Enterprise profile signing and delivery.
5. The settings UI showing which values are profile-managed and which are user-overridden.

This is meaningful work, but it is not a research problem. Every piece has prior art (NixOS, Apple Configurator, Android Enterprise, Ansible, Terraform). The innovation is bringing it to a consumer mobile OS where ordinary users can benefit, not just IT departments.

## Design

### Profile document structure

A system profile is a TOML file with well-defined sections. Here is a representative example:

```toml
[profile]
name = "Charlie's Setup"
description = "Personal daily driver configuration"
version = 1                       # schema version
author = "charlie@expo.dev"

# ──────────────────────────────────────────────
# Apps
# ──────────────────────────────────────────────
[apps]
# Apps to add on top of whatever the base layer provides.
# Using install_append (not install) so this extends the base list
# rather than replacing it. System apps are always present regardless,
# but install_append is the right default for personal profiles —
# you're saying "also install these," not "install only these."
install_append = [
  "com.slack.app",
  "com.linear.app",
  "com.spotify.app",
  "org.signal.app",
  "dev.expo.terminal",
]

# To replace the base layer's app list entirely (e.g., for kiosk):
# install = ["com.example.kiosk"]

# Optional: pin a specific version (for kiosk/enterprise)
# [apps.pins]
# "com.example.kiosk" = "2.1.0"

# Apps to explicitly exclude (useful when layering on a base profile)
# exclude = ["dev.expo.games"]

# ──────────────────────────────────────────────
# Home screen
# ──────────────────────────────────────────────
[home]
# Wallpaper (content-addressed hash or built-in name)
wallpaper = "builtin:granite-dark"

# Dock apps (left to right)
dock = [
  "dev.expo.phone",
  "dev.expo.messages",
  "dev.expo.camera",
  "dev.expo.browser",
]

# Home screen pages
# Omit for "auto-arrange installed apps"
# [[home.pages]]
# rows = [
#   ["com.slack.app", "com.linear.app", "org.signal.app"],
#   ["com.spotify.app", "dev.expo.terminal", "dev.expo.photos"],
# ]

# ──────────────────────────────────────────────
# System settings
# ──────────────────────────────────────────────
[settings]
display.brightness_auto = true
display.refresh_rate = "adaptive"        # "adaptive" | "60" | "120"
display.font_size = "default"            # "small" | "default" | "large" | "x-large"
display.dark_mode = "auto"               # "light" | "dark" | "auto"

sound.haptics = true
sound.keyboard_clicks = false

keyboard.autocorrect = true
keyboard.autocapitalize = true
keyboard.default = "dev.expo.keyboard"   # app ID of preferred keyboard

accessibility.bold_text = false
accessibility.reduce_motion = false
accessibility.screen_reader = false
accessibility.font_scale = 1.0           # 1.0 = default, 1.5 = 150%, etc.

notifications.default_sound = "builtin:chime"
# Per-app notification channel overrides (mirrors LLP 0070 channel model)
# [notifications.channels."com.slack.app"]
# "direct-messages" = { sound = "builtin:note", vibrate = true }
# "mentions" = { sound = "builtin:note", vibrate = true }
# "marketing" = { enabled = false }

privacy.analytics = false                # opt out of anonymized telemetry
privacy.crash_reports = true

developer.usb_debugging = true
developer.show_layout_bounds = false

# ──────────────────────────────────────────────
# Permissions (pre-grant or pre-deny)
# ──────────────────────────────────────────────
[permissions]
# Per-app capability grants. Values: "allow", "deny", "ask" (default)
[permissions."com.slack.app"]
notifications = "allow"
camera = "ask"
microphone = "ask"

[permissions."com.spotify.app"]
notifications = "allow"
background_audio = "allow"

# ──────────────────────────────────────────────
# Accounts (metadata only — never secrets)
# ──────────────────────────────────────────────
[accounts]
# Account types to prompt for during setup. No tokens are stored in profiles.
prompt = ["expo", "google", "github"]

# ──────────────────────────────────────────────
# Network
# ──────────────────────────────────────────────
[network]
dns = "system"                           # "system" | "cloudflare" | "quad9" | custom IP
vpn.always_on = false
wifi.prefer_5ghz = true

# ──────────────────────────────────────────────
# Focus modes
# ──────────────────────────────────────────────
[[focus]]
name = "Sleep"
schedule = { start = "22:30", end = "07:00" }
allow_calls_from = "favorites"
silence_notifications = true

[[focus]]
name = "Work"
schedule = { days = ["mon", "tue", "wed", "thu", "fri"], start = "09:00", end = "17:00" }
allow_apps = ["com.slack.app", "com.linear.app", "dev.expo.messages"]
```

### Enterprise and kiosk profiles

Enterprise profiles add two concepts: **enforcement** and **restrictions**.

```toml
[profile]
name = "Acme Corp — Standard Employee"
description = "Required configuration for corporate devices"
version = 1
author = "it@acme.com"
signing_identity = "acme.com"        # verified via Sigstore

# ──────────────────────────────────────────────
# Enforcement mode
# ──────────────────────────────────────────────
[enforcement]
# Which sections are locked (user cannot override)
locked_sections = [
  "security",
  "restrictions",
  "network.vpn",
  "apps.required",
]

# ──────────────────────────────────────────────
# Security policy
# ──────────────────────────────────────────────
[security]
passcode_required = true
passcode_min_length = 6
biometric_allowed = true
encryption_required = true             # enforced: cannot disable
auto_lock_seconds = 300
max_failed_attempts = 10               # lock device + require recovery, not wipe

# ──────────────────────────────────────────────
# App policy
# ──────────────────────────────────────────────
[apps]
# Apps the organization requires (cannot be uninstalled while profile active)
required = [
  "com.acme.portal",
  "com.acme.vpn",
  "com.slack.app",
]

# Apps the organization forbids
blocked = [
  "com.tiktok.app",
]

# Allow user to install other apps?
allow_user_installs = true

# ──────────────────────────────────────────────
# Restrictions
# ──────────────────────────────────────────────
[restrictions]
allow_usb_debugging = false
allow_developer_mode = false
allow_unsigned_apps = false
allow_screen_recording = false         # prevent data exfiltration
camera_allowed = true

# ──────────────────────────────────────────────
# Network policy
# ──────────────────────────────────────────────
[network]
[network.vpn]
always_on = true
provider = "com.acme.vpn"
config_url = "https://vpn.acme.com/config"   # VPN auto-configuration

[network.wifi]
# Pre-configured corporate Wi-Fi
[[network.wifi.known]]
ssid = "AcmeCorp"
security = "wpa3-enterprise"
eap_method = "tls"
certificate_url = "https://certs.acme.com/wifi"

# ──────────────────────────────────────────────
# Kiosk mode (for single-purpose devices)
# ──────────────────────────────────────────────
# [kiosk]
# enabled = true
# app = "com.acme.pos"                # single app, full-screen, no escape
# allow_settings = false
# allow_notifications = false
# auto_restart_on_crash = true
# display_always_on = true
```

### Kiosk mode

Kiosk mode is a special case of an enterprise profile where a single app takes over the device. When `[kiosk]` is present and `enabled = true`:

- The device boots directly into the specified app, full-screen.
- The system navigation gestures (swipe home, swipe for recents) are disabled.
- The status bar is hidden or shows only essential indicators (battery, connectivity).
- If the kiosk app crashes, the OS restarts it automatically.
- An admin escape sequence (e.g., five-finger long-press + passcode) exits kiosk mode.
- Optional: `display_always_on = true` for point-of-sale, museum, or signage use.

This is a clean alternative to Android's "lock task mode" and its complex APIs. The profile declares the intent; the OS implements it.

### Profile layers and merge semantics

A device's effective configuration is computed by merging layers bottom-to-top:

```
Layer 0: Exposé defaults (ships with OS, read-only)
Layer 1: User's personal profile (if any)
Layer 2: Enterprise/MDM profile (if enrolled)
```

Merge rules:
- **Scalars** (strings, numbers, booleans): higher layer wins.
- **Lists** have two merge modes, controlled by a `_mode` suffix key:
  - **Replace (default):** `dock = [...]` in a higher layer replaces the lower layer's dock entirely.
  - **Append:** `install_append = [...]` adds to the lower layer's `install` list without removing existing entries. This is the common case for app lists — a personal profile adds apps on top of the system defaults, not instead of them.
  - System apps (those shipped in the OS image) are always-installed and cannot be removed by any profile layer. They can be hidden from the home screen but not uninstalled.
- **Enforced fields**: cannot be overridden by lower-priority layers from the user's perspective. In practice, the enterprise layer is higher priority, so its values always win for locked sections.
- **Conflicts**: if a user profile installs an app that an enterprise profile blocks, the enterprise profile wins and the user is told why.

### Profile lifecycle

```
┌──────────┐     ┌──────────┐     ┌───────────┐     ┌──────────┐
│  Author   │────▶│  Share    │────▶│  Review    │────▶│  Apply   │
│ (export / │     │ (file /   │     │ (inspect / │     │ (converge│
│  write)   │     │  URL /    │     │  diff vs   │     │  device) │
│           │     │  MDM)     │     │  current)  │     │          │
└──────────┘     └──────────┘     └───────────┘     └──────────┘
```

1. **Author.** User configures device manually and runs `expose profile export > my-setup.toml`, or writes/edits the TOML directly.
2. **Share.** The profile is a file. Send it by email, post it on GitHub, host it at a URL, or push it via MDM.
3. **Review.** Before applying, the user (or the OS) can diff the profile against the current device state: "This profile will install 3 apps, change 7 settings, and remove 1 app. Proceed?"
4. **Apply.** The profile application engine converges the device to the desired state. This is atomic: if any step fails (e.g., an app can't be resolved), the entire application rolls back.

### Profile application engine

The engine works in three phases:

**Phase 1: Plan.** Read the profile, read current device state, compute a diff. Produce a plan: "install these apps, uninstall these apps, change these settings, grant these permissions." Show the plan to the user for confirmation.

**Phase 2: Execute.** Apply the plan. App installs go through the content-addressed store (LLP 0067), so they benefit from deduplication and caching. Settings changes are written to the settings service. Permission grants are written to the permission broker (LLP 0021). Home screen layout is written to the launcher.

**Phase 3: Verify.** Re-read the device state and confirm it matches the profile. If any divergence is detected, report it. (This catches edge cases like "the app was installed but immediately crashed and was disabled by the OS.")

**Idempotency.** Applying a profile that is already fully applied is a no-op. This is critical for enterprise profiles that are re-pushed periodically — the device should not churn through reinstalls.

**Rollback.** Before applying, the engine snapshots the current effective configuration. If application fails partway through, the snapshot is restored. The snapshot is also retained so the user can manually "unapply" a profile later.

### Enterprise MDM integration

Enterprise profiles are delivered and managed via a lightweight MDM protocol:

1. **Enrollment.** User scans a QR code or opens an enrollment URL. The device fetches the organization's profile and displays what it will change. The user accepts or declines.
2. **Profile delivery.** The MDM server hosts the signed profile at a stable URL. The device polls for updates (or receives push notifications when the profile changes).
3. **Compliance checking.** The device periodically verifies that its effective configuration matches the enrolled profile. If the user has somehow diverged (e.g., manually changing an enforced setting via adb), the device self-heals by re-applying the profile, and reports compliance status to the MDM server.
4. **Unenrollment.** The user can always remove the enterprise profile. When they do:
   - All enforced settings revert to user/default values.
   - Required enterprise apps are uninstalled.
   - Enterprise-provisioned Wi-Fi/VPN configs are removed.
   - Enterprise app data may be wiped (per organization policy, declared in the profile).
   - The MDM server is notified, and can revoke access to corporate resources (email, VPN, etc.).
   - The device is never bricked or wiped as punishment for unenrollment. The user's personal data is never touched.

**A note on `max_failed_attempts`:** When the threshold is reached, the device locks and requires recovery (recovery key or Exposé account), not a wipe. An enterprise profile can optionally request remote wipe of *enterprise-managed data* (the corporate app sandbox, enterprise-provisioned credentials), but cannot wipe user data (photos, messages, personal apps). Full-device wipe requires physical user action via recovery mode. This is a deliberate constraint: the enterprise profile controls the corporate data boundary, not the entire device.

This is a critical philosophical choice: **the device belongs to the user, even when managed.** An enterprise profile is a contract — "we will provide you with corporate resources if you accept these policies" — not a seizure of control. The user can always walk away, and the worst consequence is losing access to corporate services.

### Relationship to backup and restore (LLP 0080)

Backup and restore (LLP 0080) preserves data: messages, photos, contacts, app state. Profiles preserve configuration: apps, settings, permissions, policies.

They are complementary:

- **New device, same user:** Restore backup (get your data) + apply profile (get your setup). Together, the new device is indistinguishable from the old one.
- **New device, fresh start:** Apply profile only. You get your preferred configuration without any old data.
- **Fleet provisioning:** Apply enterprise profile only. No backup involved — every device starts clean with the same configuration.
- **Export for sharing:** Profiles are safe to share publicly because they contain no user data — no messages, no photos, no credentials, no tokens. A backup would be private; a profile is publishable.

### Relationship to OTA updates (LLP 0068)

Profiles describe user-space configuration. OTA updates change the system itself. They do not conflict:

- An OTA update might add new settings that a profile doesn't mention. Those settings take their defaults.
- An OTA update might remove or rename a setting that a profile references. The profile application engine treats unknown keys as warnings, not errors — the profile still applies cleanly, and the user is told that `display.old_setting` is no longer recognized.
- An enterprise profile might pin an OS version range: `[os] minimum_version = "1.2.0"`. The device will still install OTA updates but will warn the MDM server if an update would take it outside the required range.

### Privacy and security

- **Profiles never contain secrets.** No passwords, no tokens, no private keys. Account configuration is limited to "prompt the user to sign in to these account types." Wi-Fi passwords for enterprise networks are fetched at apply-time from a secure URL, not stored in the profile.
- **Enterprise profiles are signed.** The device verifies the signature before applying. Profile tampering (e.g., MITM on the MDM URL) is detected and rejected.
- **Profile contents are transparent.** The user can always read the full profile — every setting, every enforced restriction. "What is my company requiring?" is a question with a concrete, readable answer.
- **Export is privacy-safe.** `expose profile export` deliberately excludes anything that could leak private information: no contact names, no message content, no location history, no app usage data.

### CLI and UI

**CLI (developer / power user):**

```bash
# Export current device configuration as a profile
expose profile export > my-setup.toml

# Show what applying a profile would change (dry run)
expose profile plan ./work-setup.toml

# Apply a profile
expose profile apply ./work-setup.toml

# Show the effective merged configuration
expose profile show

# Show which values come from which layer
expose profile show --layers

# Diff two profiles
expose profile diff personal.toml work.toml

# Validate a profile (schema check, resolve app IDs)
expose profile validate ./kiosk.toml
```

**Settings UI (all users):**

- A "System Profile" section in Settings shows:
  - The active profile(s) and their source (personal, enterprise, etc.).
  - A per-setting indicator: "default," "set by you," or "managed by Acme Corp."
  - An "Export my setup" button that produces a shareable profile.
  - An "Apply a profile" option that accepts a file or URL.
- Enforced settings show a lock icon and "Managed by [organization]" label, with a tap-to-see-why explanation.

### Schema versioning

The profile schema is versioned via the `version` field in `[profile]`. The OS ships with a schema registry that maps version numbers to supported keys and types.

- **Forward compatibility:** An older OS encountering a newer-schema profile ignores unrecognized keys with a warning. The profile still applies for the fields the OS understands.
- **Backward compatibility:** A newer OS encountering an older-schema profile applies it as-is. New settings take their defaults.
- **Breaking changes:** If a key is renamed or its semantics change, the new schema version documents the migration, and the profile engine can auto-upgrade old profiles.

## Implementation priority

This feature is not on the critical path for first boot or first launch. It becomes valuable at two moments:

1. **When the team has multiple test devices.** Even before public launch, being able to converge three dev phones to the same configuration is useful. A minimal `expose profile apply` that handles apps + settings is the MVP.
2. **When enterprise or fleet customers appear.** The enterprise profile, kiosk mode, and MDM integration are the features that make Exposé viable for business use. These are post-launch but should be designed now so the settings system and permission broker are profile-aware from the start.

**Suggested sequence:**

- **Phase 1 (development tool):** `expose profile export` and `expose profile apply` for apps and settings. No enforcement, no layering. Useful for the dev team immediately.
- **Phase 2 (personal profiles):** Layering, home screen layout, permissions, focus modes. Settings UI for "Export my setup" and "Apply a profile." Useful for early adopters and power users.
- **Phase 3 (enterprise):** Enforcement mode, kiosk mode, signed profiles, MDM enrollment, compliance checking. Useful for business customers.

## Alternatives considered

### Apple Configurator / Apple Business Manager

Apple's approach is GUI-first and enterprise-only. Profiles are opaque XML (`.mobileconfig`) that users cannot reasonably read or edit. The profiles are powerful — Apple's MDM protocol is mature — but the opacity means users cannot reason about what their device is doing or share configurations with each other. Exposé's profiles should be readable by anyone who can read a configuration file.

### Android Enterprise / Managed Google Play

Android's managed configurations are per-app and require a DPC (Device Policy Controller) app with broad system permissions. The configuration format is app-specific XML, not a unified device profile. Setting up Android Enterprise requires a Google account and enrollment in Google's management ecosystem. Exposé should not require any third-party account for device management.

### NixOS configuration.nix

NixOS is the closest precedent and the primary inspiration. The key differences for a phone:

- NixOS rebuilds the entire system on `nixos-rebuild switch`. Phone profiles only touch user-space configuration — the OS image is managed separately by OTA (LLP 0068).
- NixOS uses Nix (the language) for configuration. Phone profiles use TOML because the audience is broader — IT administrators, power users, and occasionally regular users, not just Nix experts.
- NixOS profiles include the kernel, bootloader, services, and packages. Phone profiles are scoped to what a user or administrator would configure through Settings. System-level changes are the domain of OTA updates.

### Ansible / Terraform

These are infrastructure-as-code tools that describe desired state and converge to it. The mental model is correct — profiles are Ansible for phones. The difference is audience and scope: Ansible targets servers and requires YAML playbooks; profiles target phone users and use simpler TOML declarations. The convergence engine is similar in principle.

## Open questions

1. **Should profiles support conditional sections?** E.g., "if the device has a 6.7" screen, use this home screen layout; otherwise use this one." This adds complexity but is useful for organizations deploying profiles across heterogeneous hardware. Initial answer: no, keep it simple. If needed later, a `[conditions]` section could gate other sections on device properties.

2. **Should profiles support secrets via reference?** E.g., `wifi_password = { vault = "https://vault.acme.com/wifi" }` to fetch a secret at apply-time rather than storing it in the profile. This is useful for enterprise Wi-Fi and VPN configuration. Initial answer: yes, but only for enterprise profiles, and only via URL fetch at apply-time. Never store secrets in the profile document itself.

3. **How do profiles interact with the setup wizard?** On first boot, the setup wizard could offer to apply a profile (from a URL, QR code, or nearby device). This is the smoothest onboarding path for enterprise and "friend recommended Exposé" scenarios. This interaction should be designed when the setup wizard is built.

4. **Should there be a public profile registry?** A place where users share profiles — "here's my privacy-focused setup," "here's a good config for elderly users," "here's a developer setup." This is a community feature, not a technical one, and can be a simple GitHub repo or a section of the Exposé community site.

5. **Where does this land in the implementation sequence (LLP 0058)?** Phase 1 (dev-team tool) could begin as early as Phase 5 of LLP 0058 (system services), since it depends on the settings service and package store. Enterprise features (Phase 3) are post-launch. If this RFC is accepted, LLP 0058 should be updated to include profile support in its timeline.

6. **How do profiles handle device-specific settings?** A profile created on a Nothing Phone might reference display settings that don't exist on a Pixel (different display hardware, different refresh rate options). The profile engine should silently skip settings that don't apply to the current device, with a warning in `expose profile plan` output. This is analogous to NixOS's `config.hardware` module.
