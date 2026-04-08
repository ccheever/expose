# LLP 0045: Developer Mode and Expert Overrides

**Type:** RFC
**Status:** Draft
**Systems:** Security, Distribution, Shell, System Services
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Related:** LLP 0002, LLP 0016, LLP 0020, LLP 0021, LLP 0023

## Summary

Expose should have a **narrow developer mode** for persistent debug surfaces and repeated development workflows, but it should not make ordinary openness depend on that mode.

The platform should distinguish three things:

1. **Normal openness** -- terminal access, inspectability, install of signed apps from any source, and other power-user features that are part of the product by default.
2. **Expert overrides** -- high-friction, per-app or per-action confirmation for exceptional risky actions such as running an unsigned app once.
3. **Developer mode** -- an explicit persistent mode that enables ambient debug surfaces such as remote debug bridges, raw automation injection, and fast iteration from paired development hosts.

Developer mode should be **discoverable, reversible, and runtime-only**. It should not require a hidden tap sequence, a typed incantation, or a device reboot unless a future feature genuinely changes boot-time state.

## Motivation

Two bad outcomes are easy to stumble into:

- make "developer mode" so broad that Expose feels like a consumer device with a permanent weakened-security switch
- make "developer mode" so central that ordinary openness requires secret rituals copied from Android

Neither fits the project.

Expose already wants to be a real computer in your pocket, with a terminal, open distribution, and self-signed apps as the normal open baseline. That means many actions commonly treated as "developer features" elsewhere should simply be first-class product features here.

At the same time, some capabilities are genuinely different:

- a persistent USB or network debug bridge exposes a new attack surface
- raw input injection and broad automation are stronger powers than ordinary app behavior
- repeated install/update/launch of unsigned builds from a laptop is a development workflow, not a normal distribution model

Those need explicit gating. The key is to gate the **right things**.

## Design

### Goals

This RFC aims to:

- keep Expose open by default without collapsing meaningful security boundaries
- make developer workflows fast once explicitly enabled
- avoid security theater such as hidden "tap 7 times" entry rituals
- avoid unnecessary reboots for policy changes that are purely runtime concerns
- separate one-off expert overrides from persistent ambient debug surfaces

### Non-goals

This RFC does not define:

- bootloader unlock policy
- root shell policy
- kernel debugging or boot-time tracing flows that genuinely require a reboot
- the full package schema for signed apps
- the full special-access policy for accessibility, assistant, or enterprise roles

### 1. Three classes of advanced behavior

Expose should classify advanced behavior into three buckets.

#### 1.1 Normal openness

These are part of the product and do **not** require developer mode:

- terminal and shell access
- viewing package metadata, signer information, manifests, and install source
- viewing logs and diagnostics on the device, subject to ordinary app/data boundaries
- installing signed apps from any source
- installing self-signed apps from any source
- ordinary runtime permissions, special-access prompts, and privileged-role approvals that have their own product UX

Self-signed apps are the open-distribution baseline. Developer mode must not become a disguised requirement for shipping independent software on Expose.

#### 1.2 Expert overrides

Some actions are too risky or too exceptional for the default flow, but they do not justify a persistent global mode.

Examples:

- installing and running an unsigned app once
- re-running an unsigned app that was downloaded outside a paired development workflow
- granting a rare expert-only override for a privileged entitlement, where policy allows it

These should use **per-app** or **per-action** expert override flows with strong warnings and explicit user intent.

#### 1.3 Developer mode

Developer mode exists for persistent or ambient capabilities that remain risky until explicitly turned off.

Examples:

- USB debug bridge
- paired local-network debug bridge
- raw automation injection and low-level DevTools transport
- repeated install/update/run of development builds from a paired development host without redoing the full expert-override ceremony every time

Developer mode is therefore about **persistent debug posture**, not generic "power user" identity.

### 2. What developer mode enables

Enabling developer mode should unlock a set of subordinate toggles and request paths. It should not automatically turn every risky surface on.

The initial scope should be:

#### 2.1 USB debug bridge

- disabled by default until developer mode is enabled
- usable only after host pairing
- revocable at any time

#### 2.2 Network debug bridge

- disabled by default even after developer mode is enabled
- requires a separate explicit toggle because the attack surface is larger than USB
- limited to paired hosts and ordinary local-network policy unless a stronger user choice expands it

#### 2.3 Low-level automation and DevTools transport

Capabilities such as `automation.bridge` and `automation.inject` from LLP 0023 should require developer mode in addition to any client-side approval.

This is narrower than cross-app semantic automation in general. Accessibility services, assistants, and other product-facing special-access roles keep their own approval flows rather than being forced through developer mode.

#### 2.4 Repeated development-build workflows

Developer mode should allow a paired host or approved on-device dev tool to:

- install unsigned development builds
- replace them with new unsigned builds
- launch them repeatedly

without making the user repeat the full "scary" expert-override flow on every edit-build-run cycle.

This is the main practical reason developer mode exists. Without it, one-off expert overrides are acceptable; iterative development becomes miserable.

### 3. What developer mode does not do

Developer mode must **not**:

- disable sandboxing
- disable verified boot
- unlock the bootloader
- grant root by itself
- suppress ordinary permission prompts
- automatically grant privileged entitlements
- upgrade an app's trust tier
- make unsigned apps look like signed apps
- remove user-visible warnings from risky actions

Turning on developer mode changes policy around specific debug surfaces. It is not a global "trust everything" switch.

### 4. Unsigned apps and expert override flow

Unsigned apps are allowed, but not through the ordinary signed-install flow.

The default model should be:

1. the installer detects that the package is unsigned
2. the ordinary install sheet stops and explains that continuity and publisher authenticity cannot be verified
3. the user may cancel or continue into an expert-override flow
4. the expert-override flow requires device authentication and a high-friction confirmation gesture
5. the installed app is marked as `Unsigned` everywhere relevant in system UI

The flow should clearly show:

- source location or transfer origin
- package hash
- claimed app ID, if any
- declared capabilities and privileged-entitlement requests
- the fact that future replacements are not continuity-verified

The high-friction confirmation should be something deliberate but not theatrical. The initial proposal is:

- unlock with biometric or device credential
- then hold an "Install Unsigned App" control for a short dwell period

Typed phrases are not the default recommendation here. They add annoyance more reliably than they add safety. If later testing shows accidental confirmations are still too common, a typed confirmation can be added specifically to the unsigned-app override flow without becoming the general model for developer mode entry.

Unsigned apps installed outside a paired development workflow should be treated as lacking update continuity. Replacing them with a new unsigned package should require a fresh explicit approval.

### 5. Entry UX for developer mode

Developer mode should be easy to find and hard to enable accidentally.

#### 5.1 Discoverability

Developer mode should live in ordinary Settings and be searchable.

Initial placement:

- `Settings > Security & Privacy > Developer Mode`

If Expose later grows a dedicated Developer section in Settings, this can move, but it should remain reachable through search and direct deep links.

Rejected pattern:

- hidden build-number tap sequences

Those sequences are cargo-cult security theater. They do not meaningfully protect users who do not know what they are doing; they only make the system feel coy and unprincipled.

#### 5.2 Activation flow

The first-run enablement flow should be:

1. open the Developer Mode settings page
2. read a concise explanation of what changes when developer mode is on
3. authenticate with device credential
4. flip the top-level `Developer Mode` toggle on
5. choose subordinate toggles such as USB bridge, network bridge, and development-build installs

This flow should not require a typed phrase or a reboot.

#### 5.3 Why no reboot

Ordinary developer mode only changes runtime policy and the availability of certain system services. That does not justify rebooting the device.

If a future feature genuinely changes boot-time or kernel-time state, that feature may require a reboot, but it should be modeled as a separate advanced-debug capability rather than bundled into ordinary developer mode.

Examples that might justify a reboot in the future:

- boot-time kernel tracing
- early-boot remote debugging
- alternate verified-boot or dm-verity policy

Those are different from "allow USB debug bridge" and should not dictate the UX for ordinary developer mode.

### 6. Host pairing and transport policy

Developer mode by itself is not enough for a computer to control the phone. Remote surfaces should also require host pairing.

The initial pairing model should be:

1. developer mode enabled on the phone
2. user starts a pairing flow from the phone or the host tool
3. phone displays a pairing code or QR payload
4. user confirms the pairing on the phone with device authentication
5. the host receives a scoped pairing credential

Pairing records should be visible and revocable in Settings.

Recommended distinctions:

- USB pairing is lower-friction than network pairing
- network pairing should expire if unused for a long window or after major security changes
- active sessions should terminate immediately when developer mode is turned off

### 7. Indicators, logs, and user visibility

Developer mode should be visible but not obnoxious.

The system should provide:

- a persistent developer-mode indicator in Settings and other security-status surfaces
- a stronger live indicator when a debug bridge or recording session is active
- a list of paired hosts with last-seen timestamps
- an audit log for developer-mode enable/disable events and host pairings

The persistent indicator does not need to be giant red text in the status bar forever. It does need to be easy for the device owner to verify that the mode is on.

### 8. Relationship to trust tiers and special-access roles

Developer mode is **not** a trust tier.

Unsigned apps remain Tier 0 whether they were installed through a one-off expert override or through an active development workflow. Developer mode changes how those apps may be installed and updated during development; it does not grant them a stronger identity or continuity story.

Likewise, developer mode is not the universal gate for all powerful roles:

- accessibility remains a product special-access role
- assistant agents remain a product special-access role
- enterprise/device-admin surfaces follow their own policy

Developer mode should gate the specifically developer-facing and debug-oriented surfaces, not become a junk drawer for every powerful capability on the system.

## Alternatives considered

### No developer mode at all

Rejected. Per-app scary dialogs are tolerable for one-off unsigned installs, but they are a bad fit for repeated edit-build-run loops and persistent remote debug surfaces.

### Always-on developer mode

Rejected. That collapses meaningful distinctions between ordinary openness and ambient debug posture. Expose should be open by default without shipping every device in a standing debug configuration.

### Hidden build-number incantation

Rejected. Poor discoverability, weak security value, and an Android cargo cult.

### Mandatory reboot for ordinary developer mode

Rejected. Ordinary developer mode changes runtime policy. Rebooting would be ceremony without benefit.

### Typed confirmation phrase for enabling developer mode

Rejected. Device authentication plus clear explanation is enough here. Typed phrases are better reserved, if at all, for narrower expert overrides where testing shows they materially reduce mistakes.

## Implementation plan

1. Define the policy model separating normal openness, expert overrides, and developer mode.
2. Add Developer Mode settings UI, search integration, and device-auth-gated enable/disable flow.
3. Implement per-app unsigned install override UX and persistent unsigned-app markings.
4. Implement paired-host infrastructure for USB and network debug bridges.
5. Integrate LLP 0023 developer-facing capabilities with the new developer-mode and pairing gates.
6. Add audit surfaces, paired-host management UI, and active-session indicators.

## Open questions

1. Should the unsigned-app expert override use only device auth plus hold-to-confirm, or also require text entry the first time a device ever installs an unsigned app?

2. How long should paired-host credentials remain valid by default, especially for network debugging?

3. Should developer mode include an optional "allow unsigned builds from this paired host only" toggle, so a developer can enable fast iteration without broadly relaxing unsigned install friction from other sources?

4. Which profiling and diagnostics surfaces should require developer mode versus remaining available to ordinary on-device terminal tools?
