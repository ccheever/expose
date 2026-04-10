# LLP 0089: Transparent Data Flow — A Concrete Privacy Dashboard

**Type:** Research
**Status:** Draft
**Systems:** Security, Privacy, Networking, Sandbox, Apps
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-10
**Related:** LLP 0002, LLP 0004, LLP 0009, LLP 0021, LLP 0023, LLP 0058, LLP 0073, LLP 0084

## Summary

This document explores whether Exposé could offer a **transparent data flow dashboard** — a system-level view that shows users exactly what data leaves their device, when, to whom, and from which app. Not permissions ("this app *can* access your location") but actual observed behavior ("this app *did* send your location to api.analytics.com 47 times today").

**This is a thought experiment, not a commitment.** The question is whether this is technically feasible at acceptable performance cost, and whether it would be genuinely useful to users or just overwhelming.

## Why this matters

### The permission model is necessary but insufficient

LLP 0021 defines Exposé's capability-based permission model. It answers the question: "What *can* this app do?" But it doesn't answer the question users actually care about: "What *is* this app doing?"

Granting camera permission to a QR code scanner is reasonable. But users have no way to know whether the QR scanner is also:
- Uploading the camera feed to a server.
- Sending their contact list hash to an analytics SDK.
- Pinging a tracking pixel every time they open the app.
- Exfiltrating clipboard contents.

iOS and Android both added "privacy reports" (iOS App Privacy Report, Android Privacy Dashboard) that show permission *usage* — how often apps access the camera, microphone, and location. This is better than nothing, but it stops at the sandbox boundary. It tells you the app read your location but not where that location data went afterward.

### The network is the real privacy boundary

The meaningful privacy question is not "did the app read my contacts?" but "did the app *send* my contacts to a server?" An app that reads contacts to display them locally is fine. An app that reads contacts and uploads them to a social graph API is not. The difference is network activity, and no mobile OS exposes network activity to users in a structured, understandable way.

### Exposé's business model advantage

This is worth stating explicitly: **Google and Apple cannot build this feature honestly.**

- Google's revenue depends on advertising, which depends on data collection. A transparent data flow dashboard on Android would show Google's own services as among the most prolific data collectors. Google has no incentive to make this visible.
- Apple has done more (App Tracking Transparency, App Privacy Report), but still stops short of showing network-level data flow because it would reveal the extent of third-party SDK data collection, which would antagonize developers and potentially reduce App Store revenue.

Exposé has no advertising business. Expo's revenue comes from developer tools and cloud services, not from user data. We can be fully transparent about data flow because we have nothing to hide, and our business model is not threatened by users knowing what their apps do.

## What the dashboard would show

### Per-app network activity summary

For each installed app, the dashboard shows:

```
┌─────────────────────────────────────────────────────┐
│ Slack (com.slack.app)                          Today│
│                                                     │
│ Data sent: 12.3 MB        Data received: 45.1 MB   │
│ Connections: 847           Unique domains: 6        │
│                                                     │
│ Domains contacted:                                  │
│   slack.com ··················· 812 connections  ✓   │
│   slack-edge.com ·············· 28 connections   ✓   │
│   sentry.io ·················· 4 connections    ⚠   │
│   segment.io ················· 2 connections    ⚠   │
│   google-analytics.com ······· 1 connection     ⚠   │
│                                                     │
│ Sensitive data observed leaving device:             │
│   Location: never                                   │
│   Contacts: never                                   │
│   Clipboard: never                                  │
│   Device identifiers: 2x (to segment.io)           │
│   Typed text: 812x (to slack.com) — expected        │
│                                                     │
│ [See detailed log]  [Block domain...]  [Report app] │
└─────────────────────────────────────────────────────┘
```

### Key data categories tracked

The dashboard categorizes outbound data into sensitivity tiers:

**Tier 1 — Expected (no flag):**
- App-specific API traffic to the app's own domain.
- CDN requests for images, fonts, assets.
- Push notification registrations.

**Tier 2 — Notable (⚠ flag):**
- Analytics SDKs (Segment, Amplitude, Mixpanel, Google Analytics).
- Crash reporting (Sentry, Crashlytics, Bugsnag).
- Device identifiers sent to third-party domains.
- Advertising identifiers or fingerprinting signals.

**Tier 3 — Concerning (🔴 flag):**
- Contact list or call log data sent to any server.
- Precise location sent to non-obvious domains.
- Clipboard contents sent to any server.
- Photos or camera data sent to unexpected domains.
- Audio or microphone data sent to unexpected domains.
- Data sent to domains known to be associated with surveillance or data brokers.

The categorization is based on:
1. **Domain reputation.** A curated, updatable list of known analytics, advertising, and data-broker domains.
2. **Data type detection.** Heuristic analysis of outbound payloads to detect structured PII (lat/long patterns, phone number formats, email addresses, contact-list-shaped data).
3. **App-declared domains.** Apps can declare their expected backend domains in their manifest. Traffic to undeclared domains is flagged as notable.

### System-wide summary

A top-level view shows aggregate statistics:

- Total data sent/received today, this week, this month.
- "Most talkative" apps (by connection count or data volume).
- Number of unique third-party domains contacted across all apps.
- "Quiet apps" (apps that made zero network connections — a positive signal).
- Trend over time: is your phone sending more or less data than last week?

### Real-time mode

For power users and security researchers, a real-time view shows network connections as they happen — like a simplified Wireshark for your phone. In Phase 1 (DNS + traffic accounting), the view shows domain-level activity and byte volumes, not HTTP paths or payloads (which are inside TLS):

```
12:03:41  Slack → slack.com:443         2.1 KB ↑  3.4 KB ↓
12:03:42  Slack → segment.io:443       0.4 KB ↑  0.1 KB ↓
12:03:45  Photos → storage.expo.dev    14.2 MB ↑  0.2 KB ↓
12:04:01  System → push.expose.dev     0.1 KB ↑  0.1 KB ↓  (keep-alive)
```

With optional deep inspection mode (Phase 3 / opt-in TLS interposition), the view can show HTTP methods and paths. But the default dashboard never requires TLS inspection — domain + byte volume is the privacy-preserving baseline.

## Technical approach

### Where to intercept

There are several points in the network stack where data flow can be observed:

**Option A: DNS-level monitoring**
- Intercept DNS queries to see which domains each app contacts.
- Pros: Lightweight, no TLS inspection needed, works for all traffic.
- Cons: Only sees domain names, not payload content or data types. Doesn't distinguish "the app loaded a font from google.com" from "the app sent your location to google.com."
- **Verdict:** Necessary but not sufficient. This is the baseline.

**Option B: Network namespace + traffic accounting**
- Each app runs in its own network namespace or cgroup, with per-app iptables/nftables rules for traffic accounting.
- **Prerequisite:** Per-app network isolation is not yet established in any existing LLP. LLP 0021 covers capability-based permissions; the sandbox model's process isolation is referenced but not fully designed. This RFC assumes per-app network accounting is feasible via Linux cgroups (net_cls/net_prio) or network namespaces — both are standard Linux kernel features — but the specific isolation mechanism must be decided as part of the sandbox architecture. This is a prerequisite for the dashboard, not an assumption we can take for granted.
- The OS tracks per-app, per-destination bytes sent/received.
- Pros: Accurate traffic accounting. Low overhead.
- Cons: Doesn't see inside TLS-encrypted payloads, so can't detect PII in transit.
- **Verdict:** This is the primary mechanism. Per-app, per-domain traffic accounting is the core of the dashboard.

**Option C: TLS inspection (MITM proxy)**
- The OS interposes on TLS connections, decrypting and re-encrypting traffic.
- Pros: Full visibility into payload content. Can detect PII, fingerprinting, etc.
- Cons: Breaks certificate pinning. Degrades performance. Creates a security risk (the proxy sees all traffic). Some apps refuse to work with MITM certificates.
- **Verdict:** Too invasive for default use. Could be offered as an opt-in "deep inspection" mode for security researchers, with clear warnings. Not the primary mechanism.

**Option D: Sandbox-level content tagging**
- When an app reads sensitive data (contacts, location, clipboard), the sandbox tags that data with a "taint" marker. If the app subsequently writes that tainted data to a network socket, the OS logs it.
- Pros: Precisely detects PII exfiltration without TLS inspection. Sees the semantics, not just the bytes.
- Cons: Requires taint tracking through the app runtime (Hermes, Chromium). Performance overhead. False positives (app reads location, then later sends unrelated data — was the location in it?). Complex to implement correctly.
- **Verdict:** The ideal solution but the hardest. Could be feasible for Expo apps (Hermes is our runtime, we control it) but not for web apps in Chromium or native binaries. A long-term research direction.

### Recommended approach

**Phase 1 (MVP): DNS + traffic accounting.** Per-app, per-domain connection counts and byte volumes. Domain reputation flagging. No payload inspection. This is cheap, reliable, and immediately useful.

**Phase 2: Manifest-declared domains.** Apps declare their expected backend domains. Traffic to undeclared domains is flagged as unexpected. This shifts the burden to app developers: if your app contacts a domain you didn't declare, the user sees a warning.

**Phase 3 (optional): Taint tracking for Expo apps.** For apps running on Hermes, instrument the runtime to track sensitive data flow. This is the most useful and the most expensive. Feasibility depends on Hermes performance overhead.

### VPN interaction

If the user has an always-on VPN active (LLP 0084), the raw traffic accounting shows all traffic going to a single VPN endpoint. This is technically correct but useless for privacy analysis.

**Resolution:** The dashboard hooks into DNS resolution *before* the VPN tunnel. Even with a VPN, apps still resolve domain names via the system resolver (which routes through the VPN, but the resolution request is visible to the OS before it enters the tunnel). So the dashboard can still attribute connections to destination domains via DNS, even though the IP-level traffic all goes through the VPN. The byte-volume accounting would be per-VPN-endpoint (less useful), but the domain-contact frequency and domain-reputation flagging still work.

If the VPN provides split tunneling (some traffic goes through VPN, some direct), the dashboard can account for both paths.

### DNS-over-HTTPS and DNS evasion

A growing number of apps and SDKs use DNS-over-HTTPS (DoH) or DNS-over-TLS (DoT) to bypass the system resolver. Firefox does this by default. Some analytics and advertising SDKs do it to evade DNS-level blocking. If an app resolves domains via its own DoH endpoint, the system DNS monitor sees nothing.

**Mitigation options:**
1. **Policy: all DNS must go through the system resolver.** The OS firewall blocks outbound DNS traffic (port 53, and known DoH endpoints) from app network namespaces, forcing resolution through the system resolver. This is aggressive but effective. It mirrors what enterprise networks and parental control systems do.
2. **Detection without blocking.** If an app makes HTTPS connections to IP addresses that were never resolved via the system DNS, flag it in the dashboard as "resolved DNS externally." This doesn't block the behavior but makes it visible.
3. **DoH interception.** If the OS provides a DoH-capable system resolver (which it should for privacy on untrusted networks), apps have less reason to bundle their own. The system resolver is already private; the app's DoH adds no benefit and the dashboard can explain this.

**Recommended approach:** Option 3 (system-level DoH) as the primary mitigation, combined with Option 2 (detection and flagging) as the dashboard layer. The OS should ship with a high-quality DoH-capable system resolver (configurable: Cloudflare, Quad9, or custom), making app-level DoH redundant for privacy. Apps that bypass the system resolver are flagged in the dashboard — "This app resolved DNS externally" — so the user can see it happening. Outright blocking (Option 1) should be available as an opt-in policy, useful for enterprise profiles (LLP 0086) and parental controls, but not the default. Blocking by default would alienate privacy-conscious users (the exact audience Exposé appeals to) and break apps like Firefox that use DoH for legitimate privacy reasons.

### Web apps and declared domains

Phase 2 proposes that apps declare expected backend domains in their manifest. For web apps (LLP 0073), which are URL-based and don't have an xpk manifest, the model is different:

- A web app's **origin** (e.g., `https://app.example.com`) implicitly declares its primary domain. Traffic to the origin domain is expected by definition.
- Third-party domains contacted by a web app (analytics, CDNs, APIs) are visible via the same DNS + traffic accounting used for native apps. Since web apps run inside Chromium, and Chromium's network stack goes through the system resolver, DNS monitoring works the same way.
- Web apps cannot declare additional "expected" domains in the way native apps can. Instead, the dashboard treats the web app's origin as expected and flags all other domains as third-party — which is exactly how browser privacy tools (uBlock Origin, Privacy Badger) already work.
- The Chromium integration should expose per-tab/per-origin traffic attribution to the dashboard, so that traffic from `app.example.com` is attributed to that web app, not to "Chromium" generically.

### Performance cost

**DNS monitoring:** Negligible. The system resolver already handles every query; adding a log entry per query is essentially free.

**Traffic accounting:** Low. Per-socket byte counters are a kernel feature (cgroups net_cls, or eBPF on socket operations). The overhead is in the single-digit microseconds per connection, not per packet.

**Storage:** The dashboard stores aggregate statistics (per-app, per-domain, per-day), not full packet captures. Storage cost is minimal — a few MB per month.

**Battery:** DNS and traffic accounting add no meaningful battery cost. They use data structures the kernel already maintains.

## Design questions

### Is this useful or overwhelming?

The biggest risk is that users see the dashboard once, feel overwhelmed by the volume of network activity (even legitimate apps make hundreds of connections per day), and never look at it again.

Mitigation:
- **Default to the summary view.** "3 apps contacted analytics services today" is digestible. The detailed per-domain log is one tap deeper.
- **Focus on anomalies.** Don't show everything — show what's *surprising*. If Slack contacts slack.com, that's expected. If Slack contacts data-broker.com, that's worth flagging.
- **Weekly digest notification.** "Your phone contacted 42 unique domains this week. 3 were analytics services. Tap to see details." This brings users back without requiring them to seek out the dashboard.
- **App reputation integration.** Apps in the Exposé Directory (LLP 0083) could earn a "transparent" badge if they contact only their declared domains and no known tracking services.

### How do we handle false positives?

An app contacting Sentry for crash reporting is legitimate. An app contacting Google Analytics is debatable. An app contacting an unknown domain could be anything.

The dashboard should inform, not judge. Flag analytics and tracking domains with ⚠, but don't call them "bad." Let the user decide. Provide context: "Sentry is a crash reporting service used by many apps. It typically receives error logs and device information."

The domain reputation list should be:
- **Open source.** Users and researchers can inspect and contribute to it.
- **Curated, not automated.** False positives in an automated blocklist erode trust.
- **Updatable via the content-addressed store.** New entries ship as component updates (LLP 0068), not requiring a full OS update.

### What about system services?

Exposé's own system services make network connections: push notifications, OTA update checks, time sync, certificate revocation checks, telemetry (if opted in). These should appear in the dashboard too — filed under "System" — for full transparency. Hiding our own traffic would undermine the feature's credibility.

## Competitive positioning

No mobile OS offers anything close to this:

- **iOS App Privacy Report** shows permission usage (camera, location, microphone access) and "network activity" (domains contacted). But it's buried in Settings, not prominently featured, and it doesn't categorize domains or flag analytics/tracking.
- **Android Privacy Dashboard** shows permission usage only. No network activity at all.
- **NetGuard / Blokada / Pi-hole** (third-party tools) offer DNS-level blocking but require technical knowledge and don't integrate with the OS permission model.

Exposé could be the first OS where "What is my phone doing?" has a clear, concrete, honest answer. This is a strong differentiator that aligns with the project's values (LLP 0004: "User owns their device") and is infeasible for competitors to copy honestly.

## Recommendation

Phase 1 (DNS + traffic accounting + domain reputation) is feasible with modest effort and would be a genuine first in mobile OS design. It should be on the roadmap for post-launch, after the core OS is stable.

The declared-domains manifest field (Phase 2) should be designed into the app manifest format (LLP 0009) now, even if enforcement comes later. It's a one-line addition to the manifest schema that becomes very powerful once the dashboard exists.

Phase 3 (taint tracking) is research-grade and should not be committed to, but it's worth noting that owning the Hermes runtime gives Exposé a unique capability here that no other mobile OS has.
