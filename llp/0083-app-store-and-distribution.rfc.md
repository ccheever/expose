# LLP 0083: App Directory and Distribution

**Type:** RFC
**Status:** Draft
**Systems:** Distribution, Developer Experience, Monetization, Trust, Discovery
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-10
**Revised:** 2026-04-28
**Related:** LLP 0004, LLP 0009, LLP 0020, LLP 0036, LLP 0073, LLP 0076, LLP 0077, LLP 0101, LLP 0102, LLP 0119

## Summary

This RFC defines the Expose App Directory: the primary (but not exclusive) surface for discovering, installing, and updating apps on Expose. The design follows from decisions already made elsewhere in the system — content-addressed bundles (LLP 0009), open developer identity (LLP 0020), web apps as first-class citizens (LLP 0073), 4.7% IAP fee with opt-out (LLP 0076), and optional accounts (LLP 0077).

Per LLP 0101, the directory is a cloud convenience service and discovery surface, not the trust root of installation and not a prerequisite for a usable phone.

The central framing:

> **The Expose App Directory is a directory, not a store.** It helps people find software. It does not control who can distribute software.

The word "store" implies a gatekeeper who decides what's on the shelves. A directory is a reference — it indexes what exists, provides trust signals, and lets people make informed choices. Apps can be installed from anywhere — a URL, a file, ADB, another directory. The Expose App Directory earns its position by being the best place to find good software, not by being the only place.

Key design points:

1. **No mandatory review for listing.** Developers submit apps; automated safety checks run (malware scanning, manifest validation, capability audit). Human review is reserved for apps requesting dangerous capabilities or flagged by automated systems. Most apps go live within minutes, not days.
2. **Transparent trust signals, not opaque approval.** Every listing shows: developer identity verification level, capability summary, build reproducibility status, community ratings, and install count. Users make informed decisions; the directory does not make decisions for them.
3. **Progressive warnings for risky apps.** The directory does not silently hide bad apps — it warns you. Apps with unverified developers, suspicious capability requests, low ratings, or flagged behavior get increasingly prominent warnings and confirmation steps. The worse the signals, the more hoops you jump through to install.
4. **Proactive AI-driven review at popularity thresholds.** The directory tracks install velocity. When an app crosses popularity milestones (100, 1K, 10K, 100K installs), it triggers an automated deep review — behavioral analysis, capability audit, network traffic inspection — looking for abuse and malware that may not have been visible at submission time.
5. **Web apps appear in directory search alongside native apps.** A search for "gmail" surfaces the web app (gmail.com) and any native clients. Web apps get listings automatically from their web app manifest — no developer action required.
6. **App hosting as a service.** Expose provides CDN hosting for app bundles. This is plain hosting — functionally identical to hosting the bundle yourself. No lock-in, no special treatment in the directory.
7. **The directory is itself an Expose app** — not a privileged system surface that other apps cannot compete with. Alternative directories install and operate with the same capabilities.
8. **All apps in the directory are free to download.** There are no paid app listings. Developers who want to charge for their app use IAP — a lifetime unlock, a subscription, or whatever model they choose — through the IAP infrastructure in LLP 0076 (4.7% fee, or 0% if they use their own payment processor).
9. **No ads at launch.** Promoted listings and paid placement may be introduced later when volume justifies it, but are not a launch priority and will never be deceptive (always clearly labeled).
10. **The directory client works without an Expose account.** Browsing, searching, and installing free apps require no login. An account is needed only for IAP, reviews, and cross-device install sync.
11. **Public API.** The directory catalog is queryable via a public API, enabling alternative clients, comparison sites, and research.

## Motivation

### Why a directory matters even when sideloading is allowed

Expose is philosophically committed to open distribution. Apps install from URLs, files, and third-party sources. Web apps run natively without any directory involvement. Given this, why build a directory at all?

Because discovery is the hard problem. A developer who builds a great app needs users to find it. A user who wants a good podcast player needs to compare options. Sideloading solves the freedom problem but not the discovery problem. The directory is the answer to "where do I find good software?" — a searchable, rated catalog that makes the ecosystem legible.

The directory also provides a trust anchor. When a user installs an app from a random URL, they're relying on the developer's signature and their own judgment. When they browse the Expose App Directory, they get additional signals: automated safety checks passed, the developer identity was verified to a certain level, other users have rated the app, and the directory is actively watching for abuse at scale. The directory doesn't gatekeep — it provides information and warns you when something looks wrong.

### What's wrong with existing app stores

**Apple App Store:** Review is slow (days), opaque (rejections cite vague guidelines), inconsistent (identical apps get different outcomes), and extractive (30% fee, mandatory for most transactions). The store is a monopoly enforced by the OS. Apple has improved under regulatory pressure, but the architecture is still gatekeeping-first.

**Google Play Store:** Review is faster but lower quality. Malware regularly slips through. The store's search is polluted by clones and ad-driven results. The 30% fee (15% for small developers) is the same extractive model. Alternative stores exist on Android but are second-class — users must navigate scary warnings to install them.

**F-Droid:** Proves that open-source, community-driven distribution works for a niche audience. But the build process is slow, the UX is dated, and it's not a model for mainstream users who expect polish and speed.

**Expose's opportunity:** Build a directory that is fast (automated checks, minutes not days), transparent (show trust signals, not opaque verdicts), fair (4.7% fee, optional), and honest (warns you about bad apps instead of silently hiding them). Make it the best place to find software — so good that most users never bother sideloading, but never prevent them from doing so.

## Design

### Directory architecture

The Expose App Directory has four components:

1. **Directory Service (backend).** Hosts the app catalog, runs automated checks, manages developer accounts, processes payments (via the IAP infrastructure from LLP 0076), serves search results, syncs install history, and runs proactive AI reviews.
2. **Directory App (client).** A first-party Expose app that provides the browsing, search, and install UX. Preinstalled but not privileged — it uses the same system APIs that any alternative directory app would use.
3. **Directory CLI (`expose directory`).** A command-line interface for developers to submit apps, manage listings, and check review status. Also usable by power users for scripted installs.
4. **Directory API (public).** A REST/GraphQL API exposing the full catalog — listings, trust signals, ratings, categories. Third parties can build alternative clients, search engines, comparison tools, or research dashboards against this API. Rate-limited but free.

```
┌──────────────────────────────────────────────────┐
│                Directory Service                  │
│  ┌───────────┐ ┌──────────┐ ┌─────────────────┐  │
│  │  Catalog   │ │  Search  │ │ Safety Pipeline │  │
│  │  & Index   │ │  Engine  │ │ (automated)     │  │
│  └───────────┘ └──────────┘ └─────────────────┘  │
│  ┌───────────┐ ┌──────────┐ ┌─────────────────┐  │
│  │  Developer │ │ Payments │ │ Proactive AI    │  │
│  │  Accounts  │ │ (LLP0076)│ │ Review Engine   │  │
│  └───────────┘ └──────────┘ └─────────────────┘  │
│  ┌───────────┐ ┌──────────┐                       │
│  │  Hosting   │ │Public API│                       │
│  │  CDN       │ │          │                       │
│  └───────────┘ └──────────┘                       │
└──────────────────────┬───────────────────────────┘
                       │ HTTPS / gRPC
          ┌────────────┼────────────┐
          ▼            ▼            ▼
   ┌─────────────┐ ┌──────────┐ ┌───────────┐
   │ Directory   │ │Directory │ │ Alt Dirs / │
   │ App (client)│ │CLI       │ │ 3rd Party  │
   └─────────────┘ └──────────┘ └───────────┘
```

### App hosting service

Expose provides optional CDN hosting for app bundles. Developers who don't want to run their own infrastructure can upload their bundle and get a URL:

```bash
expose directory host ./my-app.expose-bundle
# → https://bundles.expose.dev/com.example.myapp/1.0.0/bundle.expose
```

This is plain hosting — a static file on a CDN. It carries no special privilege in the directory. An app hosted on `bundles.expose.dev` and an app hosted on `example.com/myapp.expose-bundle` are treated identically. Expose hosting is a convenience, not a requirement or an advantage.

Hosting is free up to a reasonable bandwidth threshold (TBD), with pay-as-you-go pricing above that. The economics should be straightforward CDN costs passed through at roughly cost, not a profit center.

### Submission and review pipeline

When a developer submits an app:

1. **Bundle validation.** The signed content-addressed bundle (LLP 0009) is verified: valid signature, well-formed manifest, declared capabilities match actual usage.
2. **Automated safety scan.** Static analysis for known malware signatures, dynamic analysis in a sandboxed environment (install, launch, exercise declared capabilities, check for undeclared behavior). This runs in minutes, not hours.
3. **Capability audit.** Apps requesting sensitive capabilities (background location, accessibility service, device admin, camera/mic in background) are flagged for closer scrutiny. If the declared purpose is plausible and the automated scan is clean, the app proceeds. If not, it enters the human review queue.
4. **Human review (flagged apps only).** A small team reviews apps that were flagged by automated systems, reported by users, or request the most sensitive capabilities. Target turnaround: 24 hours. Reviewers can approve, request changes, or reject with a specific, citable reason.
5. **Publication.** The app appears in search results. The listing shows the developer identity, verification level, capability summary, and "new — no ratings yet" badge.

Apps that fail automated checks get immediate, specific feedback: "Your app accesses the camera but does not declare the camera capability in your manifest. Add `camera` to your capability list or remove the camera access." No vague "your app does not comply with guideline 4.3.2."

#### Review scope

The review process checks for:

- **Malware and exploits.** Does the app attempt to escape its sandbox, access undeclared resources, or exhibit known malicious behavior?
- **Manifest accuracy.** Do declared capabilities match actual behavior?
- **Minimum functionality.** Does the app launch and do something? (Rejects empty shells and placeholder apps.)
- **Legal compliance.** CSAM detection (mandatory, hash-based, on-device). Copyright claim handling via standard DMCA/takedown process.

The review process explicitly does **not** check for:

- **Business model.** The directory does not judge whether an app's pricing is fair, whether a subscription is worth it, or whether a free app has too many ads.
- **Taste.** The directory does not reject apps for being ugly, niche, or weird. A fart soundboard is welcome.
- **Competition with built-in apps.** A third-party app that replaces a built-in Expose app is encouraged, not blocked.
- **Content (beyond legal requirements).** Apps with adult content are allowed but must self-rate accurately. Content filtering is a user/parental-control concern (LLP TBD), not a directory policy.

### Proactive AI-driven review

Submission-time review catches obvious problems, but sophisticated abuse often looks clean at submission and only reveals itself at scale — after the app has users, after it's earned trust, after the initial scan is a distant memory.

The directory tracks install counts and triggers progressively deeper automated reviews at popularity milestones:

| Milestone | Review depth |
|-----------|-------------|
| **100 installs** | Re-run automated safety scan against current malware signatures. Check for capability creep since submission. |
| **1,000 installs** | Full behavioral analysis: sandboxed execution with synthetic user data, network traffic inspection, battery/resource profiling. |
| **10,000 installs** | Deep audit: decompilation and static analysis of all code paths, comparison against known malware patterns, review of all network endpoints contacted. Flag for human review if anything is ambiguous. |
| **100,000 installs** | Mandatory human review. At this scale, the app affects enough people that a human should look at it regardless of what automated systems say. |

Between milestones, the system also watches for anomalies: sudden spikes in install rate (could indicate a botnet or viral campaign), capability changes in updates, user reports, and changes in network behavior.

This is not a gate — the app remains available throughout the review process. If a review finds problems, the app enters the warning/escalation system described below.

### Progressive warnings for risky apps

The directory does not silently remove or hide apps that have problems. Instead, it tells you what's wrong and makes you increasingly deliberate about proceeding. This treats users as adults while still protecting them from the worst outcomes.

**Tier 0 — Clean.** No warnings. One-tap install.

**Tier 1 — Informational.** Yellow banner on the listing: "This developer's identity is not verified" or "This app was last updated over a year ago" or "This app requests unusual capabilities for its category." One-tap install still available, but the information is visible.

**Tier 2 — Caution.** Orange banner with specific concern: "Multiple users have reported unexpected battery drain" or "This app contacts servers in a jurisdiction with no data protection laws." Install requires tapping through a confirmation dialog that states the specific concern.

**Tier 3 — Warning.** Red banner: "Automated review found this app accesses contacts without declaring the capability" or "This app was flagged for deceptive behavior." Install requires tapping through a warning, then typing "I understand" (or similar friction). The app's listing is de-ranked in search results.

**Tier 4 — Blocked.** The app is removed from the directory. It can still be sideloaded (the directory does not control distribution), but the directory will not help you find it. This tier is reserved for confirmed malware, fraud, and illegal content. The removal is logged in the public moderation log with the specific reason.

The key insight: tiers 1-3 keep the app available while being honest about the risk. Users who want the app can still get it — they just can't sleepwalk into it. This is more respectful than the binary approve/reject model of traditional app stores, and more protective than doing nothing.

### Trust signals

Every app listing displays:

| Signal | What it means |
|--------|--------------|
| **Developer identity level** | Unverified (self-signed), Domain-verified, Organization-verified (LLP 0020) |
| **Capability summary** | Plain-language list: "Uses camera, location, internet" |
| **Build reproducibility** | Whether the published bundle can be reproduced from the declared source |
| **Source available** | Link to source repo if the developer provides one |
| **Compatibility profile** | Runtime profile for source-ported apps, such as `ios-uikit-basic`, when declared |
| **Porting provenance** | Optional source-port summary for developer-owned ports, without implying Apple binary compatibility |
| **Install count** | Total installs (not inflatable — counted by the directory service) |
| **Rating** | Average user rating + count |
| **First published** | When the app first appeared |
| **Last updated** | When the current version was published |
| **Size** | Download size and installed size |
| **Safety review status** | "Passed automated safety checks on [date]" and which milestone review tier has been completed |
| **Warning tier** | Current warning tier (0-3) and reason, if any |

No opaque "Editor's Choice" or "Verified" badges that conflate multiple signals into one. Each signal is independent and visible.

#### iOS-origin source ports

The Directory may label apps built from developer-owned iOS source as source ports when the developer opts in or when the package manifest declares a compatibility profile from LLP 0009 / LLP 0119.

Rules:

- Use labels such as "Built from iOS source" or "Uses `ios-uikit-basic` compatibility profile."
- Do not say "runs iOS apps", "runs IPAs", "App Store compatible", or anything that implies Apple review, Apple services, or Apple binary compatibility.
- Show capability manifests and compatibility profiles as normal package signals.
- Treat source-ported apps as ordinary `.xpk` packages for install, update, review, and warning policy.
- If the app uses StoreKit compatibility, disclose that purchases use Expose IAP or the developer's own payment processor, not Apple commerce.

### Discovery and search

#### Search

Search covers:
- Native Expose apps in the directory catalog
- Web apps indexed from the open web (via web app manifests)
- Categories and tags (developer-assigned, machine-verified)

Search ranking considers: relevance to query, rating, install count, recency of update, capability match, and warning tier (tier 3 apps are de-ranked). At launch, search ranking does not consider payment. Promoted listings may be introduced in the future if volume justifies it — they will always be clearly labeled as promoted and never disguised as organic results.

#### Browse surfaces

- **Categories.** Standard categories (Productivity, Games, Social, etc.) with subcategories. Developer-chosen, editable by directory moderation if miscategorized.
- **New and updated.** Chronological feed of recently published and updated apps.
- **Top charts.** Most installed (this week), highest rated (minimum threshold), trending (growth rate).
- **Editorial.** A small editorial team writes app spotlights, roundups ("best podcast apps"), and new-release highlights. Editorial is clearly labeled and not paid placement.
- **Collections.** Curated and community-created lists ("apps for photographers", "games that work offline").

#### Web app integration

Web apps appear in search results alongside native apps. A search for "email" returns both native email clients and web-based ones (Gmail, Outlook, etc.). Web app listings are auto-generated from the site's web app manifest (name, icons, description) and enriched if the developer claims the listing.

Web apps install directly from the directory with a single tap — the same UX as a native app. The user does not need to know or care whether an app is native or web-based. The listing indicates the type, but installation and launch feel identical.

### Developer experience

#### Submitting an app

```bash
# Authenticate (one-time)
expose directory login

# Submit a new app
expose directory submit ./my-app.expose-bundle

# Check status
expose directory status com.example.myapp

# Update listing metadata
expose directory metadata set com.example.myapp \
  --description "A great app" \
  --category productivity \
  --screenshots ./screens/

# Host your bundle on Expose CDN
expose directory host ./my-app.expose-bundle
```

The CLI is the primary submission interface. A web dashboard exists for managing listings and responding to reviews, but the CLI handles the critical path.

#### Listing metadata

Developers provide:
- App name and short description (required)
- Long description with markdown support (required)
- Screenshots and optional video preview (required for listing, up to 8 screenshots)
- Category and tags (required)
- Privacy summary: what data the app collects and why, in a structured format (required)
- Contact/support URL (required)
- Content rating (self-assessed, verified against automated analysis)

#### Developer analytics

What analytics the directory provides to developers — crash reporting, usage metrics, and the privacy implications of those features — is governed by LLP 0102 rather than being an ad hoc directory-local policy.

### Pricing and payments

All apps in the directory are free to download. There is no concept of a "paid app" listing.

Developers who want to monetize use in-app purchases through the infrastructure in LLP 0076. Common patterns:

- **Lifetime unlock.** Free download, single IAP to unlock the full app. This is the closest equivalent to a traditional "paid app."
- **Subscription.** Free download, recurring IAP for ongoing access.
- **Freemium.** Free download with a useful free tier, IAP to unlock additional features.
- **Tip jar / patronage.** Free app, optional IAP for users who want to support the developer.

The directory does not prescribe or limit monetization models. Developers can also use their own payment processor (Stripe, etc.) and bypass Expose IAP entirely, at 0% to Expose.

Refund policy for IAP is defined in LLP 0076.

### Alternative directories

Alternative app directories are ordinary Expose apps. They can:

- Install apps using the same system API the built-in directory uses
- Maintain their own catalogs, review processes, and payment systems
- Be set as the user's default directory (affecting the "Get App" button in system surfaces)

The system does not show warnings like "this app was not installed from the Expose App Directory" — that would be a thumb on the scale. An app's trust signals (signature, identity verification, capability summary) are the same regardless of how it was installed.

The only constraint: alternative directories must declare the `app-installer` capability, which triggers a one-time user confirmation ("This app wants to install other apps. Allow?"). This is a security measure, not a competitive barrier.

### Sideloading

Users can install apps from:

- **A URL.** Tapping a link to an `.expose-bundle` file triggers the system installer, which shows the app's trust signals and asks for confirmation.
- **A file.** Opening a bundle file from the file manager or a file transfer app.
- **Developer tools.** `expose install ./my-app.expose-bundle` from the command line, or push from an IDE.
- **ADB equivalent.** For development and automation.

Sideloaded apps are not second-class. They receive updates if the developer publishes a signed update to a URL the app knows about. They appear in the app drawer alongside directory-installed apps. Their trust signals are displayed the same way — the only difference is that the "installed from" field says the source URL instead of "Expose App Directory."

### Update mechanism

Apps update through whichever channel they were installed from:

- **Directory-installed apps** check the directory for updates. Updates that don't add new capabilities install silently in the background (user-configurable). Updates that add new capabilities prompt the user.
- **Sideloaded apps** check their declared update URL, if any. Same silent/prompted split based on capability changes.
- **Web apps** update on navigation per standard web caching behavior.

The system provides a unified "Updates" surface that shows pending updates from all sources — directory, sideloaded, and alternative directories.

Delta updates are the default. The content-addressed bundle format (LLP 0009) makes this efficient: only changed content blocks are downloaded.

### Content policy

The directory's content policy is minimal and rules-based:

1. **No malware.** Apps that exploit vulnerabilities, steal data, or damage the device are removed immediately.
2. **No fraud.** Apps that impersonate other apps, developers, or services are removed.
3. **No illegal content.** CSAM (detected via hash matching), content illegal in the developer's declared jurisdiction.
4. **Accurate capability declaration.** Apps must declare what they access. Undeclared access is treated as a bug (first offense: warning and fix window) or malware (if deliberate).
5. **Accurate content rating.** Apps must self-rate accurately. Inaccurate ratings are corrected by moderation.
6. **No manipulation of directory signals.** Fake reviews, fake installs, review brigading, or other attempts to game trust signals result in listing removal.

Six rules, all objective, all enforceable.

### Moderation and appeals

- **Automated enforcement** handles most cases: malware removal, capability mismatch detection, fake review detection.
- **Human moderation** handles edge cases, user reports, and appeals.
- **Appeals process:** Developer receives specific reason for any adverse action. Developer can respond within 14 days. A different moderator reviews the appeal. Final decision is published (anonymized) to a public moderation log so developers can see how rules are applied.
- **Public moderation log.** All removals and their reasons are published (with developer consent to include app name, or anonymized if the developer prefers). This keeps moderation accountable and lets developers understand the rules through precedent, not just policy text.

### Privacy

- **The directory does not track users across apps.** Install history is stored locally and synced to the user's Expose account (if they have one) via E2E encryption. Expose cannot read a user's install history.
- **Reviews are pseudonymous.** Users can choose a display name for reviews that is not their real name or account ID.
- **Search history is local.** The directory client does not send search queries to the backend for analytics or profiling. Search is functional only.

## Open questions

1. **Editorial team size and structure.** How large does the editorial team need to be at launch? Can it be community-driven initially?
2. **Age rating systems.** ESRB, PEGI, IARC — which rating systems to integrate, and whether to require them or make them optional.
3. **Developer program fee.** Should there be a one-time or annual fee to publish on the directory? Apple charges $99/year; this is a barrier for hobbyists. A free tier with a paid tier for additional features (priority review, extended hosting) is one option.
4. **Dispute resolution for developer-to-developer conflicts.** Trademark disputes, clone apps, etc. What process, and who decides?
5. **Proactive review thresholds.** The milestone numbers (100, 1K, 10K, 100K) are starting points. The right thresholds depend on platform scale and will need tuning as the ecosystem grows.
6. **Hosting pricing tiers.** What's the free bandwidth threshold for app hosting? How should pricing scale above that?
