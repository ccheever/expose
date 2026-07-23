# LLP 0073: Web Apps as a First-Class App Tier (URL-as-Identity)

**Type:** RFC
**Status:** Draft
**Systems:** Distribution, Browser, Runtime, Identity, Compositor, Security, SDK
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-09
**Revised:** 2026-07-23
**Related:** LLP 0002, LLP 0007, LLP 0009, LLP 0014, LLP 0016, LLP 0017, LLP 0021, LLP 0023, LLP 0029, LLP 0031, LLP 0033, LLP 0034, LLP 0036, LLP 0044, LLP 0046, LLP 0061, LLP 0069, LLP 0070, LLP 0072, LLP 0101, LLP 0104, LLP 0119, LLP 0141

> **Direction note (2026-07-23, LLP 0141):** This RFC's five-tier app-model
> table predates LLP 0141: its Tier 1 ("Exact-optimized Expo") described the
> old Expo-primary direction. Under LLP 0141 the native tier splits into
> Exact-primary (Contract or React on the Exact kernel) and Expo-secondary
> (RN Fabric/Yoga on an Expose RN host) sharing framework-neutral platform
> contracts. The installed-web-app tier this RFC defines is unaffected in
> substance and remains a first-class tier; its tier table should be read
> with that substitution until the table itself is revised.

## Summary

This RFC proposes treating **web apps as a first-class app tier on Expose**, alongside Exact-optimized Expo apps, baseline Expo apps, and UIKitCompat source ports. The core design idea:

> **A URL is an app identity, not an app store entry.**

Any origin on the web can become an installed Expose app. The launcher shows it, the system gives it its own install identity and lifecycle, the capability broker grants it permissions, and Expose presents it as its own standalone app surface. There is no app store gatekeeper between an HTTPS origin and a real Expose app icon.

For planning purposes, Tier 4 is a **secondary near-term platform tier**, not a coequal launch blocker with the reference-phone spine from LLP 0104. The v1 contract is intentionally narrow: install identity, launcher presence, isolated runtime, lifecycle, notifications, and capability bridging. Hosted handle namespaces, free hosting, and deeper Chromium/compositor fusion are follow-on service layers, not requirements for the first credible phone.

The trust and identity model is modeled on Bluesky's domain handles:

- **Apps are identified by their origin** — that's the durable trust principal, the same boundary the web platform already uses for cookies, storage, and service workers.
- **Developers are identified by a domain handle** — `@charlie.cheever.com` if they own a domain, `@charlie.expose.dev` if they don't. Domain control is proven via DNS or `.well-known`. An Expose-provided namespace is useful, but custom-domain handles should not depend on that namespace shipping on day one.
- **No app store account is required** to publish. The barrier to ship an Expose app is the barrier to put up a website.

The proposed model gives Expose:

1. A way to make the existing web instantly useful as installed apps — Gmail, Linear, GitHub, Notion, Figma, all the SaaS tools — without waiting for native ports.
2. A frictionless publishing path for indies and hobbyists: deploy a site → it's an app.
3. A way to make web apps feel first-class instead of "web app shaped," through standalone presentation, lifecycle and capability integration, system keyboard support, session continuity, and deeper rendering/input integration where it is actually justified.
4. A clean upgrade ramp: web app → installed web app → (optionally) baseline Expo app or Exact-optimized Expo app, all keyed to the same identity.
5. An identity layer that resists capture and doesn't depend on a central store.

This RFC does **not** contradict LLP 0009. LLP 0009 rejected PWA/web-origin trust as the **primary native** model — that's still right; native apps are signed xpk bundles. Web apps are a **parallel tier** with their own trust model and their own capability ceiling. The two coexist.

For v1, Tier 4's minimum viable contract is: install identity, launcher presence, isolated app context, lifecycle and notification participation, capability bridging, session continuity, and polished standalone browser chrome. Deep Chromium compositor/input unification is a **post-v1, benchmark-gated optimization**, not the minimum bar for a first-class installed-web-app tier.

## Motivation

### The web is already where most software lives

Most consumer software people use on a phone today is either an app store native app or a website pretending to be an app inside a webview. For productivity, content, communication, and tool-class apps, the web version is often the canonical version — the iOS app is a wrapper, the Android app is a wrapper, the desktop "app" is Electron. The native binary is a delivery vehicle for what is already a web app.

A new mobile OS that ignores this loses access to most of the world's software on day one. Expose has a Chromium decision (LLP 0016) precisely because the browser is the escape hatch for everything we don't natively support. But "open it in a tab" treats the web as second-class. The user experience of using Gmail on Android via Chrome vs. via the Gmail app is dramatically different even though the rendered HTML is mostly the same. The difference is **integration**, not rendering.

Expose has an opportunity that neither Apple nor Google has taken: make the web feel like a first-class app surface. Apple deliberately keeps PWAs second-class to protect the App Store. Google has the technical pieces (TWA, WebAPK, push) but the product experience is uneven and the strategic incentive to push hard isn't there. Expose has neither incentive against making the web great.

### What's wrong with Android's PWA / TWA story (the bar to clear)

To calibrate: Android technically supports installable PWAs. They are, in practice, second-class. The reasons are mostly fixable on Expose:

1. **No real app identity.** A PWA is a WebAPK shortcut. The launcher entry exists but the OS doesn't really treat it as a peer of native apps in Settings, in app switching, in capability prompts, in "what's installed."
2. **Browser chrome leaks.** Address bars peek through, "in-app browser" styling differs from standalone, splash screens are inconsistent.
3. **Input feel diverges.** Scroll physics, text selection, keyboard behavior, overscroll, gesture recognition all differ visibly from native apps because Chromium is doing its own thing in parallel to the system.
4. **Push notifications feel bolted on.** They work, but they don't participate in channels, focus modes, summarization, or any of the structure native notifications get (LLP 0070).
5. **No widgets.** No share-target in many contexts. No proper intents. No deep-link routing.
6. **Icons are auto-generated** from favicons or coarse manifest entries. They look out of place next to native app icons.
7. **Lifecycle is browser-managed**, not OS-managed. Background throttling, wake budgets, and resume behavior follow Chromium's heuristics rather than the system's.
8. **No clean credential continuity.** Promoting a logged-in tab to an installed app loses the session because the installed app has a separate cookie jar.

Every item on that list is a design choice, not a constraint. Expose owns the compositor (LLP 0007), the input stack (LLP 0014, 0033, 0034, 0047), the notification system (LLP 0070), the launcher, the capability broker (LLP 0021), and — critically — its own port of Chromium (LLP 0016). All of these are under our control.

### URL-as-identity, not URL-as-link

The novel claim of this RFC is that **a URL is the right primitive for app identity** in a way that the web platform already mostly believes, but the existing platforms have refused to act on:

- The web's origin model is already the trust boundary for cookies, storage, service workers, push subscriptions, and WebAuthn credentials. Apps that share an origin already share trust on the web. We're not inventing anything new — we're just letting the OS *honor* the boundary the web has been using all along.
- Origins are global, free to mint, and don't require permission from a central authority. They're as close to a permissionless app namespace as exists.
- Origins are human-meaningful in a way that opaque app IDs (`com.example.appname`) are not. `gmail.com` is the app's name *and* its identity *and* its update channel.
- Origins are already verifiable: TLS proves you're talking to the right one. We get most of the trust primitives for free.

The natural extension of this is to let *developers* also be identified by domains, not by store accounts. This is where the Bluesky model comes in.

### Bluesky-style developer identity

Bluesky decouples the durable identity (a `did:plc:xyz`) from the human-readable handle (`@alice.com`), and lets users prove ownership of a domain to claim it as their handle. The durable ID is portable; the handle is whatever domain (or subdomain) the user controls. Bluesky also operates a default domain (`bsky.social`) so users without their own domain can still get a real handle.

This maps onto Expose almost perfectly:

- **App identity = origin** (the equivalent of Bluesky's DID — durable, machine-readable, the actual trust principal).
- **Developer identity = domain handle** like `@charlie.cheever.com` or `@nytimes.com`. Proven via DNS TXT or `.well-known`. The same human-readable, decentralized, verifiable model.
- **Default domain for users without one** = `*.expose.dev` (or whatever we end up calling the namespace). A new user can pick `@alice.expose.dev` at signup. Their app gets to live at `https://alice.expose.dev/notes` and the launcher shows it as a real app, signed off by `@alice.expose.dev`.

Anyone who can buy a domain — or anyone who can sign up for an Expose account — can ship an app. There is no review process, no signing key escrow, no developer program, no annual fee. The web's existing distribution model becomes the app distribution model.

## Non-goals

- **Replacing native apps for performance-critical surfaces.** Web apps have a real ceiling. The fast paths in LLP 0031 (scene-graph native feeds), LLP 0008 (compositor-native motion), LLP 0053 (cross-modal feedback), and LLP 0052 (text editing fast path) are not reachable through a web app. Tiers 1–3 exist for a reason.
- **Replacing the xpk model from LLP 0009.** Native apps are still signed content-addressed bundles. Web apps are a parallel tier, not a replacement.
- **Becoming a browser company.** We are not trying to compete with Chrome on the desktop. We are taking advantage of the fact that we ship Chromium to make web-origin apps feel first-class on our device. Deep compositor unification is optional and must earn its complexity with benchmarks.
- **Supporting arbitrary plugin APIs that only work on Expose.** The Expose Web Extensions defined here are a small, opinionated set of capabilities exposed under a clear namespace, not a sprawling parallel platform. Every one of them must degrade gracefully on other browsers.
- **Reviewing or curating sites.** There is no app store. The trust signals are (1) the origin's TLS identity, (2) the developer's domain handle, (3) capability prompts at runtime, and (4) the user's own choice to promote a site to an installed app.

## Design

### 1. The five-tier app model

For grounding, here is the full tier model this RFC slots into:

| Tier | Source | Package | Trust principal | Process | Perf ceiling |
|---|---|---|---|---|---|
| 1. Exact-optimized Expo | Expo SDK + Exact-backed layout/rendering where available | xpk | xpk signer | Own Hermes | Highest |
| 2. Expo baseline | Expo SDK + adapters | xpk | xpk signer | Own Hermes | High |
| 3. UIKitCompat | iOS source recompile (LLP 0061) | xpk | xpk signer | Own | High |
| 4. **Installed web app** | URL + manifest | App record (this RFC) | Origin + developer handle | Isolated Chromium app context | Web-bound |
| 5. Browser-hosted site | URL only | None | Browser profile | Shared browser context | Web-bound |

The dividing line between native and web is the trust principal. Tiers 1–3 are signed xpk packages and trust attaches to the signing identity. Tier 1 is the direction Expose should optimize hardest: Expo strengthened by Exact or equivalent native layout/runtime improvements, rather than a separate non-Expo app model. Tier 4 is an origin and trust attaches to the origin (and, optionally, the developer handle that origin is bound to). Tier 5 is "just a tab" — no app identity at all.

The dividing line between Tiers 4 and 5 is **promotion** (§4 below). Tier 5 is what every URL starts as. Tier 4 is what a URL becomes when the user installs it.

This RFC is mostly about Tier 4. Tier 5 already works because we ship Chromium.

### 2. URL as app identity

#### 2.1. Origin is the trust principal

An installed web app is identified by its **origin**: `scheme://host[:port]`. For example, `https://app.example.com`. Two installs from different origins are two different apps. Two installs from the same origin are the same app.

Origin is the trust boundary for:
- Storage (IndexedDB, localStorage, Cache API, OPFS)
- Cookies
- Service workers
- Push subscriptions
- WebAuthn credentials
- Capability grants (this RFC)
- Notification channel registrations
- Deep link claims

We do not invent a new identity layer. We use the one the web already has. This is deliberate: the web platform has been refining the origin model for two decades and it's better-tested than anything we could invent.

#### 2.2. Origin scope and path scope

An installed web app declares a **scope** within its origin — the set of paths that "belong" to the app. The scope is a path prefix on the origin, e.g., `https://example.com/notes/`. URLs inside the scope navigate within the app; URLs outside the scope open in the browser.

This matches the existing Web App Manifest `scope` field (W3C). We use it directly.

A single origin can host multiple apps with non-overlapping scopes (`example.com/notes/`, `example.com/calendar/`), but in practice most large publishers will use subdomains (`notes.example.com`, `calendar.example.com`) because subdomains give cleaner cookie/storage isolation and a cleaner user-facing identity.

#### 2.3. Why not application IDs

LLP 0009 uses reverse-DNS app IDs like `dev.example.notes` for native apps. We deliberately don't use those for web apps. Reasons:

- The origin already names the app, in a way that's verifiable via TLS.
- A separate ID layer creates the possibility of mismatch ("the app says it's `dev.example.notes` but it's served from `evilcdn.example`") that doesn't exist when the origin *is* the ID.
- Users can read URLs. They cannot read reverse-DNS package names.
- Integration with the existing W3C Web App Manifest is cleaner if we don't introduce a parallel identifier scheme.

The native and web app namespaces are kept separate. A native xpk app `com.notion.app` and a web app `notion.so` are distinct apps with distinct trust principals, even if they happen to be from the same vendor. Linking them is a job for §3 (developer identity), not for the app identifier.

### 3. Developer identity: domain handles (Bluesky-style)

This is a separate axis from app identity. An app's identity is its origin. A *developer's* identity is a handle, optionally proven by domain control. Multiple apps can share a developer identity. The handle is what shows up in the launcher, in capability prompts, and in app history as "by @charlie.cheever.com" or "by @nytimes.com."

#### 3.1. Handle format

A handle is a domain, prefixed with `@` for human display:

- `@charlie.cheever.com` — Charlie owns `cheever.com` and uses the apex.
- `@apps.cheever.com` — Charlie uses a subdomain dedicated to apps.
- `@nytimes.com` — The New York Times.
- `@alice.expose.dev` — Alice doesn't own a domain and uses the Expose-provided namespace.

Internally, a handle is just a domain string. The `@` is presentation only.

#### 3.2. Proof of control

To claim a handle, a developer must prove they control the domain. Two methods, modeled on Bluesky and on `.well-known` standards:

**Method A — DNS TXT record:**
```
_expose-handle.cheever.com. TXT "expose-handle=did:expose:plc:xyz789"
```

**Method B — `.well-known` file:**
```
https://cheever.com/.well-known/expose-handle
```
containing the durable Expose developer ID (DID-style — see below).

The system verifies one of these on handle claim and re-verifies periodically. If verification fails for a sustained period, the handle goes into a "unverified" state and the launcher shows it as such until re-verified.

#### 3.3. Durable developer ID

Behind the handle is a durable developer ID (analogous to Bluesky's `did:plc:xyz`). The durable ID is what the system actually stores. The handle is an alias that maps to the durable ID. This means:

- A developer can change their handle (move from `@charlie.cheever.com` to `@cheever.dev`) without losing reputation, history, or installed-app links.
- If a developer loses their domain, they can re-bind their durable ID to a new handle without losing everything.
- The system can enforce "this app was published by the same developer who published that other app" without requiring the human-readable handles to match.

The durable ID can live in the Expose account system (LLP 0058) for users who use Expose accounts, or be a self-sovereign DID for users who don't. Both should be supported. **Open question** in §9: how aggressively to push the federated/self-sovereign model vs. the Expose-account-backed model.

#### 3.4. Default domain for users without one

A user signing up for Expose can pick a free handle under `@<name>.expose.dev` (or whatever final namespace we choose). This handle is automatically verified by the Expose account service. They can:

- Deploy a site to `https://<name>.expose.dev/<app>/` and ship it as an app, with the developer handle pre-attached.
- Use the handle as their developer identity for apps hosted elsewhere.
- Migrate to a custom domain later without losing the durable ID.

This is the "normie path." It removes the requirement to buy a domain just to publish an app. The user-facing message is: **if you can sign up for Expose, you can ship an app.**

A free hosting tier on `*.expose.dev` is a separate question (and a real cost we'd be taking on), but at minimum we should provide the *namespace* even if hosting goes to a partner or a Cloudflare-Pages-style integration.

#### 3.5. Subdomain delegation

A developer who controls `nytimes.com` automatically controls `*.nytimes.com`. They can ship `cooking.nytimes.com`, `games.nytimes.com`, and `wirecutter.com` (separate domain, separate handle) as separate apps. The user sees three distinct apps; the launcher can group them by developer if there's a shared handle, or treat them independently.

Trust accrues at the eTLD+1 level by default: if the user has trusted `nytimes.com` for one app, the system can offer a default-trust prompt for the next subdomain ("You trust @nytimes.com — install this app with the same defaults?"). This is a UX optimization, not a security relaxation: per-origin grants are still per-origin.

#### 3.6. Display in the UI

Wherever Expose surfaces an app's provenance, it shows the handle:

- Launcher long-press: "by @charlie.cheever.com"
- Settings → Apps → Notes: "Origin: notes.cheever.com — Developer: @charlie.cheever.com"
- Capability prompts: "@charlie.cheever.com wants to use your camera"
- Notification source: "Notes (@charlie.cheever.com)" when ambiguous
- Install prompt: "Install Notes from @charlie.cheever.com?"

If the handle and origin disagree visibly (an app at `notes.cheever.com` published by `@nytimes.com`), the UI shows both, prominently. This is how we avoid handle-laundering — you can't claim to be `@nytimes.com` to make your app at `evilcdn.example` look legitimate; the origin is right there.

### 4. Promotion: turning a URL into an installed app

Most apps start as a tab. The user visits the URL, uses the site, and at some point either the system or the user decides this is a real app.

#### 4.1. Manifest-driven eligibility

A site is **eligible for installation** if it provides a Web App Manifest (W3C) with at least the required fields (`name`, `icons`, `start_url`, `display`). Sites without a manifest can still be "shortcut-installed" but they don't get the full first-class treatment. We deliberately don't try to make non-manifest sites into apps automatically — the dev needs to opt in by writing the manifest.

#### 4.2. Manifest format

We consume the **standard W3C Web App Manifest** as the base, so the same site works as a PWA on every other platform without modification. We add an Expose-specific extension block under the namespaced key `expose`:

```json
{
  "name": "Notes",
  "short_name": "Notes",
  "icons": [
    { "src": "/icon-512.png", "sizes": "512x512", "type": "image/png" }
  ],
  "start_url": "/",
  "scope": "/",
  "display": "standalone",
  "theme_color": "#000000",
  "background_color": "#ffffff",

  "expose": {
    "developer_handle": "@charlie.cheever.com",
    "capabilities": [
      "notifications",
      "share_target",
      "deep_links:notes.cheever.com/n/*"
    ],
    "widgets": [
      { "id": "today_note", "size": "medium", "url": "/widgets/today" }
    ],
    "intents": [
      { "id": "create_note", "description": "Create a new note", "url": "/new" }
    ],
    "lifecycle": {
      "background_sync": true,
      "wake_budget": "default"
    }
  }
}
```

The `expose` block is ignored by other platforms and is purely additive on Expose. Everything outside the block is the standard W3C manifest.

The full set of fields under `expose` is defined in a separate spec doc; the example above shows the shape, not the complete schema.

#### 4.3. Promotion paths

There are several paths from "URL" to "installed app":

1. **Explicit user install.** The user is on a site, taps the address bar, and picks "Install as app." Always available for any site with a valid manifest.
2. **System suggestion.** After the user visits an eligible site repeatedly (configurable threshold; default ~5 visits over a few days), the system can offer to install it. Suggestion is silent and dismissable; it never blocks the page.
3. **Developer-initiated prompt.** The site can call `window.expose.requestInstall()` (or the standardized `BeforeInstallPromptEvent` for cross-platform compatibility), and the system shows the install UI. This is rate-limited and gated on user engagement to prevent install spam.
4. **Deep-linked install.** A link like `expose://install?url=https://notes.cheever.com` (or an Expose-aware HTTPS link with appropriate metadata) can trigger an install prompt. Useful for app catalogs, social media, and "install this on Expose" buttons.
5. **Pre-bundled install.** Built-in apps and OEM bundles can install web apps as part of system setup. The same install machinery, just driven by the system rather than the user.

Every install is an explicit user action. The system never silently turns a tab into an app.

#### 4.4. What install actually does

On install, the system:

1. Fetches the manifest, icons, and minimum bootstrap assets.
2. Verifies the developer handle (if claimed) by checking DNS or `.well-known`.
3. Creates an app record (the Tier-4 equivalent of an xpk install record from LLP 0009): origin, scope, manifest snapshot, developer handle, declared capabilities, install timestamp.
4. Creates a launcher entry with the app icon and name.
5. Migrates relevant cookies/session storage from the browser profile to the app's isolated storage (§7 below).
6. Allocates an isolated app runtime context and a bounded warm-up budget (LLP 0029). Active or prewarmed installs may get their own top-level app process, but install does not imply permanent residency.
7. Registers any declared deep links, widgets, intents, and notification channels.
8. Tells the user it's done.

#### 4.5. Uninstall

Uninstall removes the app record, the icon, the deep-link claims, the notification channels, and the app's isolated storage. The origin's data in the *browser profile* is unaffected — visiting the site in the browser still works, the user is still logged in there, and they can re-install at any time.

This is symmetric with native apps: install creates state, uninstall removes state.

### 5. Process model and isolation

Each installed web app has an **isolated installed-app runtime context** separate from the general browser profile and separate from other installed web apps. When active or prewarmed, it normally runs with its own top-level Chromium app process or process group, while shared Chromium utility, GPU, and network processes may still be reused where that does not blur identity or accounting. This is critical for several reasons:

1. **Trust principal isolation.** The capability broker grants permissions to *this app*, not to "Chromium." A grant has to be enforceable at the process level.
2. **Lifecycle independence.** The system suspends, resumes, and schedules the app independently of the browser. If the user kills the browser, installed web apps keep running.
3. **Resource accounting.** The app's CPU, memory, and energy use show up under its own name in Settings → Battery and Settings → Storage, not under "Chromium."
4. **Crash isolation.** A crash in one installed web app shouldn't take down the browser or other installed web apps.

The process model leans on Chromium's existing site isolation, but the *boundary* is "this installed app's origin and scope" rather than Chromium's default behavior. The platform is not committing to one permanently resident process group per installed app; it is committing to isolated identity, lifecycle, storage, grants, and accounting.

Each installed web app gets its own:
- Cookie jar (initially seeded from the browser profile on install — see §7)
- IndexedDB / localStorage / Cache API / OPFS storage
- Service worker registration
- Push subscription
- Permission grants
- HTTP cache (optionally shared for static assets via the system-wide package cache, LLP 0067)
- WebAuthn credential scope (linked to the system credential store, see §7)

The browser profile and the installed app are deliberately separate trust contexts. The browser profile represents "I'm browsing the web." The installed app represents "I'm using this app."

### 6. Rendering and input integration

Tier 4 does **not** need a full Chromium compositor rewrite to be first-class. The v1 bar is: installed apps get standalone presentation, system lifecycle and notification integration, capability bridging, system keyboard support, readiness hooks, and predictable app-surface behavior inside the Expose compositor.

#### 6.1. V1 surface-level integration

In v1, Chromium renders installed web apps into ordinary app surfaces that the Expose compositor already knows how to manage. Specifically:

- Expose owns app windowing, task switching, snapshots, wake budgets, and app-surface presentation.
- Chromium renders standalone app content without browser chrome by default.
- Expose can still apply surface-level frame-phase alignment, launch/resume choreography, and readiness policy at the app boundary.
- Input, scrolling, and text behavior should use upstream-friendly hooks and targeted integration first, not a deep compositor fork by default.

This gives installed web apps a real system identity and a polished app presentation without making "replace Chromium Viz" the minimum viable Tier-4 contract.

#### 6.2. Optional deeper compositor and input unification (benchmark-gated)

Longer-term, Expose may integrate Chromium more deeply if benchmarks show the v1 surface model still leaves meaningful gaps in feel for common installed-web-app workloads. The long-term ideal looks like this:

- Chromium produces compositor layers, not only flat framebuffers, that the Expose compositor can consume directly.
- The Expose compositor owns final frame scheduling, vsync alignment, and tighter touch-frame coupling (LLP 0048).
- Scroll uses more of the unified scroll-physics path (LLP 0034) rather than relying solely on Chromium defaults.
- Touch input uses deeper integration with the unified input pipeline (LLP 0014, LLP 0033, LLP 0047) with prediction and resampling before dispatch to DOM events.

This is a real Chromium fork, not a configuration toggle. It should only proceed if measured user-facing gains justify the maintenance burden.

LLP 0044 (YouTube client) already implies a Chromium WebView wrapper that participates in system PiP and media session. Tier 4 generalizes that installed-web-app integration. Deeper compositor unification is an optional follow-on, not the definition of the tier.

#### 6.3. Text input

Web text inputs use the system keyboard (LLP 0014) through the same path as native apps. The keyboard does not know it's talking to a web input vs. a native input; the input service does the bridging. Text editing fast-paths (LLP 0052) apply where they can (single-line inputs, simple textareas); rich editors fall back to the web editing model.

#### 6.4. Haptics

Web apps can trigger system haptics (LLP 0046) via a small `window.expose.haptics` API. The standard W3C Vibration API is also supported but mapped to coarser haptic patterns. Haptics are a capability — not gated, but rate-limited and respect the user's haptic settings.

#### 6.5. Browser chrome

Installed web apps run **without browser chrome by default**: no address bar, no tab strip, no browser controls. The window is the app.

A subtle gesture (a small pull from the top edge, or a long-press on the system back area) reveals a minimal "trust panel" showing the current URL, the developer handle, and a link to open in the browser. This is the security-critical surface — users must always be able to see what URL they're actually on, even when the app looks like a native app — but it's hidden when the app is in active use.

### 7. Credential continuity

The friction killer for installed web apps is "I logged into this site, I install it as an app, and now I have to log in again." We fix this in two places.

#### 7.1. Cookie / session migration on install

When the user installs a site they're already signed into, the install flow **migrates the relevant cookies and storage** from the browser profile to the installed app's isolated context. The user never sees a re-login prompt for any site they were already using.

This migration is one-shot: it happens on install, not continuously. After install, the browser profile and the installed app have separate session state. If the user logs out of one, the other is unaffected. This is the right tradeoff — users expect "the app" and "the browser tab" to have separate sessions in the same way they expect Gmail in the Gmail app and Gmail in Chrome to have separate sessions.

The migration is selective: only cookies and storage scoped to the installed app's origin and scope move. Cookies from third-party domains (analytics, fonts, ads) are not migrated; they'll re-establish themselves as the user uses the app.

#### 7.2. Passkeys via system credential store

Passwords and passkeys live in a **system credential store**, not in each browser profile or each installed app. WebAuthn requests from installed web apps go through the same store native apps and the browser use. This means:

- Logging into a site once registers a passkey in the system store.
- Promoting that site to an installed app — the passkey is already there, available without migration.
- The user manages all passkeys in one place (Settings → Passwords) regardless of which app uses them.

This is a separate subsystem (worth its own LLP) but the dependency is real and critical for Tier 4 to feel right.

### 8. Capability broker bridge

Installed web apps are first-class clients of the capability broker (LLP 0021). They request capabilities the same way native apps do, get the same prompts, and the same picker-first patterns apply.

#### 8.1. Capability request API

Web apps request capabilities through `window.expose.capabilities.*` (Expose-specific) or, where applicable, through standard W3C APIs that the system bridges:

- `navigator.permissions.query({ name: 'camera' })` → bridged to the broker
- `navigator.mediaDevices.getUserMedia({ camera: true })` → bridged to the camera capability + system camera UI
- `navigator.geolocation.getCurrentPosition(...)` → bridged to the location capability
- `navigator.share(...)` → bridged to the system share sheet
- `Notification.requestPermission()` → bridged to the notification capability (LLP 0070), which uses channel declarations from the manifest's `expose` block

For capabilities that don't have a W3C analog, the namespaced `window.expose.*` APIs apply:

- `window.expose.contacts.pick()` → photo-picker-style contact picker (broker mediates)
- `window.expose.photos.pick()` → system photo picker
- `window.expose.files.pick()` → system file picker
- `window.expose.intents.register(...)` → register an app intent (LLP 0069)
- `window.expose.widgets.update(id, payload)` → update a widget surface
- `window.expose.assistant.exposeAction(...)` → expose an action to the system assistant (LLP 0024)
- `window.expose.agent.semanticHint(...)` → contribute hints to the agent introspection tree (LLP 0023, LLP 0069)

Every Expose-namespaced API must be defined to **degrade gracefully** when the namespace doesn't exist (i.e., on other browsers). The check is `if (window.expose) { ... }`. The site still works elsewhere; it just can't use the extensions.

#### 8.2. Capability ceiling for web apps

Some capabilities are reachable only by signed xpk apps (Tiers 1–3) and never by web apps regardless of trust level. These are the privileged roles from LLP 0020:

- System keyboards
- Accessibility services
- Always-on VPNs
- Device administration
- Kernel-shortcut compositor surfaces (LLP 0008 fast paths)
- Direct device hardware access (raw camera, raw sensor streams)

The reason is twofold: (1) origin-based trust is a weaker proof than xpk signature for these high-stakes roles, and (2) the implementation paths for these capabilities are deeply native and don't reach into Chromium's process model anyway.

The full list of allowed/denied capabilities for web apps deserves its own decision doc and should be revisited as Tier 4 matures.

### 9. Lifecycle integration

Installed web apps participate in the system app lifecycle (LLP 0017) the same way native apps do:

- **Suspend.** When the user backgrounds the app, the system suspends it. Chromium's per-tab throttling is *disabled* for installed web apps; the OS does the suspending.
- **Resume.** Predictive launch and resume (LLP 0029) treats installed web apps the same as native apps. Frequently-used web apps get warm starts.
- **Wake budgets.** Background work is governed by the same wake budget system as native apps. Service workers run when the system says they can, not when Chromium feels like it.
- **Memory pressure.** The memory pressure policy (LLP 0050) treats installed web apps as tier-equivalent to native apps. They are not first to be killed just because they're "the browser."
- **Thermal degradation.** Installed web apps observe the same thermal policy (LLP 0055) as native apps and can be asked to shed work via standard system signals.

The system treats installed web apps as peers of native apps for scheduling, not as second-class browser tabs.

### 10. Notifications and channels

Installed web apps participate in the notification system (LLP 0070) directly:

- Channels are declared in the manifest's `expose.capabilities.notifications.channels` array, just like native apps.
- The notification service routes web-app pushes through the same priority tiers, focus modes, summarization, and lock-screen rendering as native notifications.
- Push subscriptions are owned by the installed app's process, not the browser profile. Uninstalling the app revokes the push subscription.
- The standard W3C `Notification` API and Push API are bridged to the Expose notification service. Channel selection is required (the manifest must declare at least one channel), so Expose web apps cannot send unclassified notifications.

This means the user controls web-app notifications with the same per-channel granularity as native apps. Promotional notifications can be silenced without losing transactional ones. This is materially better than the current PWA push model on any platform.

### 11. Deep links and intents

Installed web apps can claim:

- **HTTPS deep links** within their declared scope. Tapping `https://notes.cheever.com/n/abc123` from another app opens the installed Notes app at that path, not the browser. If the user doesn't have the app installed, the browser handles the link as normal.
- **App intents** (LLP 0069) — named actions the app exposes to the rest of the system, the assistant, and other apps. `create_note`, `search`, etc. The intent-handling URL is declared in the manifest.
- **Share targets** — the app can register itself as a share destination. Sharing a photo from another app shows the installed Notes app in the share sheet; selecting it opens Notes' share-target URL with the file attached.

Deep link claims are verified by domain control (the same DNS/`.well-known` proof as the developer handle). This is the same model as Android App Links and iOS Universal Links. Without verification, the link goes to the browser.

### 12. Widgets

Installed web apps can declare widget surfaces in their manifest. A widget is a small HTML document rendered into a system widget container at fixed sizes, updated on a system-controlled schedule. The widget runs in the same Chromium process as the app but is rendered into a separate compositor surface.

Widgets are one of the most-requested features that PWAs lack on every existing platform. We get them basically for free: a widget is just an HTML doc at a URL with a declared size and update cadence. The widget container is a system surface that hosts the page.

Widget update cadence is governed by the system wake budget, same as native apps.

### 13. Update model

Web apps update through the existing web mechanism: service workers and HTTP caching. There is no Expose-specific update channel for web apps, deliberately, because the web already has one.

What the system *does* track:

- The manifest snapshot at install time, so we can detect when the manifest meaningfully changes and re-prompt for capability changes.
- The declared capability set, so a manifest change that adds capabilities triggers a re-grant prompt the next time the app launches.
- Major version markers (optional, in the manifest), so the system can show "Updated to v3" in the app's history.

Manifest changes that increase the app's privileges always require user re-approval. Manifest changes that decrease privileges or change cosmetics (icon, name) apply silently with a passive notification.

### 14. The "Expose Web Extensions" namespace

Beyond the bridges to standard W3C APIs, we ship a small set of Expose-specific extensions under `window.expose.*`. The design rules for this namespace:

1. **Every extension must degrade gracefully on other browsers.** Check `if (window.expose)` before use.
2. **No extension breaks the security model.** Each extension is gated by the capability broker.
3. **Extensions are progressive enhancements**, not requirements. A site that uses extensions still works as a plain PWA on any other browser.
4. **The namespace is small and stable.** We resist the urge to add a hundred APIs. Each addition is RFC'd.
5. **Where W3C has a standard, we use it**, and the namespaced extension only exists for things W3C doesn't cover.

Initial extension surface (illustrative, not exhaustive):

- `window.expose.haptics` — system haptics
- `window.expose.intents` — register/handle app intents
- `window.expose.widgets` — declare and update widget surfaces
- `window.expose.assistant` — expose actions and state queries to the system assistant (LLP 0024)
- `window.expose.agent` — contribute to the agent introspection tree (LLP 0023, LLP 0069)
- `window.expose.lifecycle` — observe system lifecycle events (suspend, resume, thermal, memory pressure)
- `window.expose.continuity` — participate in cross-device continuity (LLP 0022)
- `window.expose.share` — richer share-sheet integration than `navigator.share`

Each of these gets its own short spec under `llp/specs/web-extensions/` (or similar) once this RFC is accepted.

## UX model

### What the user sees

A user installs an Expose phone, signs in with their Expo account, and uses it for a week. They visit Notion, Linear, GitHub, Gmail, Figma, and a few smaller sites. The system notices the recurring visits to Notion and Linear and, on the third visit each, offers a small banner: "Install Notion as an app?" The user taps yes.

Now Notion has an icon in the launcher. It opens without a browser address bar. Scrolling feels exactly like a native app — same overscroll, same momentum, same haptic ticks. They were already logged into Notion in the browser, so they're logged in here too, with no additional step. Notifications from Notion go through the standard notification channels — the user can mute the "comment mentions" channel without muting "DMs," because Notion declared them as separate channels in its Expose manifest.

A week later, Charlie ships a small note-taking app at `notes.cheever.com`. The user follows a link from a friend, visits the site, and taps "Install." It's now an app on their phone, signed off by `@charlie.cheever.com`. It works offline, has a widget, and shows up in the share sheet. The user never went to an app store. Charlie never paid a developer fee. The whole pipeline was: write a webpage, deploy it, share the link.

A few months later, Charlie wants to do something a web app can't easily do — say, a custom feed surface that uses the LLP 0031 fast path. He ships a native Expo version of the same app. The user is offered an upgrade: "Notes (@charlie.cheever.com) has a native version. Replace?" One tap, the data carries over (because the developer used the Expose continuity APIs to migrate state), and the icon stays the same. The user notices the app is faster but otherwise their experience is unchanged.

### What the developer sees

A developer who has a website can ship an app today by adding a Web App Manifest with an `expose` block. No new tooling, no SDK install, no signing keys, no store account.

A developer who wants more — system widgets, intents, agent integration, haptics, deep system integration — adds Expose Web Extensions API calls behind feature checks. The site still works on every other browser unchanged.

A developer who wants the highest performance ceiling moves to Tier 1, 2, or 3, keeping the same developer handle so users see continuity.

The progression from "I have a website" to "I have a native app" is a smooth ramp, not a cliff.

## Tradeoffs and risks

### What this costs

1. **Deep Chromium fork divergence.** If Expose later plugs Chromium into the unified compositor and the unified input stack, that is a substantial patch set on top of upstream Chromium. It increases the maintenance burden flagged in LLP 0058 and LLP 0036. Every Chromium upgrade would have to re-apply those patches. This is the single largest optional cost in this RFC.
2. **Capability broker complexity.** The broker has to handle two distinct kinds of clients (xpk apps, web origins) with two slightly different identity models. The internal model needs to be cleanly bifurcated.
3. **Domain handle infrastructure.** The Expose-provided handle namespace (`*.expose.dev`) needs to be operated. Verification, abuse handling, takedown of impersonators — this is real work.
4. **Spec surface for Expose Web Extensions.** Once we ship `window.expose.*`, we have to support it forever. Any API we add is a commitment.
5. **User confusion potential.** Tier 4 web apps and Tier 1–3 native apps look the same in the launcher but have different capability ceilings. Users will sometimes wonder why the app can't do X. The UI needs to surface this gracefully.

### What we lose

1. **Web app security guarantees are weaker than xpk signing.** An origin can be compromised; a key can be stolen, but key-rotation and revocation are cleaner under xpk. The capability ceiling for web apps reflects this.
2. **Web apps cannot reach the highest performance ceiling.** Anything that needs the LLP 0031 scene-graph fast path or the LLP 0008 compositor-native motion path stays on Tiers 1–3.
3. **We are taking on the responsibility of making web apps feel good.** Once we say "web is first-class," users will judge us by whether their installed Notion feels native. If the integration is mediocre, the whole tier looks bad.

### Why we accept these costs

Because Tier 4 is the only realistic way to have a usable phone with most of the world's software on day one without depending on developers porting things to a brand-new platform. The base cost of install identity, lifecycle integration, notifications, capability bridging, and standalone presentation is worth paying. The deeper Chromium fork should be paid only if benchmarks show that it materially changes feel across a large class of installed web apps.

## Alternatives considered

### Just ship Chromium with PWA install (Android-style)

Rejected. This is what Android does and the result is the second-class experience this RFC exists to fix. Without system identity, capability brokering, lifecycle integration, polished standalone presentation, and developer identity, an "installed PWA" is a shortcut, not an app.

### Make web apps a separate "browser feature," not a system tier

Rejected. Web apps need to be peers of native apps in the launcher, in Settings, in the capability broker, in the lifecycle system, and in notifications. Putting them under "the browser" replicates Android's mistake of treating them as a curiosity.

### Use signed manifests instead of origin-based trust

Considered. This would mean web app developers sign their manifests with a key registered to their developer handle, and the system verifies the signature on install and update. Gives stronger trust guarantees than pure origin trust.

Rejected for the **base** model because it adds a key-management step that defeats the "if you can put up a website, you can ship an app" goal. We can offer signed manifests as an *optional* trust upgrade — a signed manifest unlocks a higher capability ceiling — but the base case is unsigned and origin-trusted.

### Use Expo's existing OTA update infrastructure for web apps

Considered. Expo's OTA system (LLP 0009 references it) is designed for bundling React Native code. Web apps already have service workers and HTTP caching. Bolting OTA on top would be more confusing than helpful. We use the web's existing update mechanism and accept that it's the dev's responsibility.

### Make every URL automatically an app

Rejected. Auto-installing every visited URL would create launcher chaos and capability-grant fatigue. Promotion is always an explicit user (or developer-prompted) action.

### Skip Tier 4 entirely and just have a great browser

Rejected. A great browser is necessary (we have one) but not sufficient. A site running in a browser tab cannot have a launcher icon, an isolated installed-app runtime context, system-managed lifecycle, real notifications, widgets, deep links, intents, or capability grants. Tier 4 exists because all of those matter for the user experience of "using an app."

## Open questions

1. **Default Expose-provided handle namespace.** `*.expose.dev`? `*.expose.app`? Something else? Whatever we pick, we own it forever. Should be decided before this RFC moves to Accepted.

2. **Free hosting under the default namespace.** Do we operate hosting for `*.expose.dev` (à la Bluesky operating `bsky.social` PDSes)? Partner with a static-hosting provider? Just provide the namespace and let users point it at their own hosting? Real cost implications either way.

3. **Self-sovereign vs. account-backed developer IDs.** Should the durable developer ID be a `did:plc`-style federated ID, an Expose-account-backed ID, or both? Bluesky chose federated; Apple/Google chose account-backed. Each has tradeoffs.

4. **Capability ceiling — exact list.** §8.2 lists the categories of capabilities web apps cannot have. The exact line per-capability needs its own decision doc.

5. **Compositor integration scope.** Full unified-compositor integration (every web frame goes through Expose's compositor) is the ideal but it's also the most expensive. Exactly which incremental steps earn their keep after the v1 surface model?

6. **Cookie migration consent.** When the user installs an app from a logged-in tab, we migrate cookies silently. Should we surface this ("We brought your login over from the browser") so it's not magic? Or is silence the right answer because re-login friction is the thing we're trying to eliminate?

7. **Handle squatting on the default namespace.** First-come-first-served for `@<name>.expose.dev` will be gamed. Reserved names? Verification for common-word handles? Some kind of trust score?

8. **Browser-profile / installed-app data sharing.** Strict isolation is the safe default but creates real friction (login twice, settings twice, themes twice). Are there cases where opt-in sharing makes sense, and what's the consent model?

9. **Promotion threshold.** What's the right default for the system to suggest installing a frequently-visited site? Too aggressive and it nags; too conservative and users never discover the feature.

10. **Update-on-launch vs. update-in-background.** Service workers update on their own schedule. Should the system force a check on app launch for installed web apps to keep them fresh, or trust the SW lifecycle?

11. **Relationship to LLP 0044 (YouTube client).** The YouTube client is a hand-built Chromium WebView wrapper because Tier 4 didn't exist when it was scoped. Once Tier 4 ships, should YouTube be redone as a Tier 4 install? Probably yes, eventually.

12. **What "developer handle" means for cross-platform apps.** A site that runs on Expose, iOS, and Android — the Expose handle is just a label there. Useful for Expose but the developer might have other identities elsewhere. Is there value in cross-platform developer identity portability?

## Implementation phases

### Phase 1 — Foundations

- Define the manifest extension format (`expose` block in the W3C manifest)
- Define the developer handle format and verification (DNS + `.well-known`)
- Support custom-domain handles first; treat the `*.expose.dev` namespace as an optional service rollout rather than a prerequisite for Tier 4
- Define the app record format for Tier 4 (the analog of LLP 0009's install record)
- Decide on the capability list for Tier 4 (the explicit allow/deny lists)

### Phase 2 — Install pipeline

- Implement manifest fetch + parse + validation
- Implement install flow: app record creation, launcher entry, icon installation, capability grant
- Implement uninstall: cleanup of records, links, channels, storage
- Cookie migration on install
- Basic isolated app-runtime model with standalone app surfaces, without any deep Chromium compositor fork

### Phase 3 — Optional post-v1 compositor and input integration (benchmark-gated)

- Only proceed if real installed-web-app traces show meaningful user-facing gaps after Phase 2 + Phase 4 integration
- Chromium fork: deeper compositor integration
- Chromium fork: more unified scroll/input behavior where it clearly improves feel
- Chromium fork: tighter frame scheduling and text-input integration where upstream-friendly hooks are insufficient

This is the heaviest phase. It is deliberately optional until the benchmark evidence says it is worth the maintenance burden.

### Phase 4 — System integration

- Capability broker bridge for W3C standard APIs
- Notification channels for installed web apps
- Push integration through the system push service
- Lifecycle integration (suspend, resume, wake budgets, memory pressure)
- Deep link claims and verification
- Share targets

### Phase 5 — Expose Web Extensions

- `window.expose.*` namespace definition
- Initial extension set: haptics, intents, widgets, assistant, agent, lifecycle
- Documentation and developer guide
- Reference apps using the extensions

### Phase 6 — Promotion UX and polish

- Browser → install promotion UI
- System suggestions for frequently-visited sites
- Trust panel (the pull-from-top reveal of the URL and developer handle)
- Settings → Apps integration for installed web apps
- Migration story from Tier 4 to Tier 1/2/3 for developers who want to upgrade

## Appendix: relationship to other LLPs

This RFC interacts with a lot of other parts of the system. Quick map:

- **LLP 0007** (unified renderer / compositor): a possible longer-term integration target for Chromium rendering, not the v1 minimum.
- **LLP 0009** (signed content-addressed bundles): the parallel tier for native apps. This RFC explicitly does not replace it.
- **LLP 0014** (keyboard / text input): web apps use the system keyboard.
- **LLP 0016** (key decisions): records the "ship full Chromium" decision this RFC depends on.
- **LLP 0017** (power management / app lifecycle): installed web apps participate.
- **LLP 0021** (capability broker): web apps are first-class clients.
- **LLP 0022** (cross-device continuity): web apps can opt in via `window.expose.continuity`.
- **LLP 0023** (agent introspection): web apps contribute to the introspection tree.
- **LLP 0024** (assistant and app actions): web apps expose actions.
- **LLP 0029** (predictive launch): installed web apps are warmed.
- **LLP 0031** (scene graph fast paths): web apps cannot reach these — they're the perf ceiling.
- **LLP 0033** (gesture recognition): unified.
- **LLP 0034** (scroll physics): unified.
- **LLP 0036** (built-in apps): the "lean on the browser" guidance can lean even harder once Tier 4 exists.
- **LLP 0044** (YouTube client): may eventually be re-implemented as a Tier 4 install.
- **LLP 0046** (haptics): exposed via `window.expose.haptics`.
- **LLP 0047** (touch prediction): unified.
- **LLP 0050** (memory pressure): web apps are tier-equivalent to native.
- **LLP 0052** (text editing fast path): applies where it can.
- **LLP 0055** (thermal degradation): web apps observe the same policy.
- **LLP 0061 / LLP 0119** (iOS source compatibility): a source-port tier (Tier 3), secondary to the Expo/Exact path.
- **LLP 0067** (system-wide package cache): web apps' static asset caches can opt into the shared cache.
- **LLP 0069** (agent-native OS): web apps participate in the agent substrate.
- **LLP 0070** (notifications): installed web apps are first-class notification producers with channels.
- **LLP 0072** (system policy orchestration): web apps obey the same policies as native apps.

## Companion: browser profiles (short form)

A full RFC on browser integration is out of scope here, but the multi-profile question is related and small enough to summarize:

- Multi-profile is a **Chromium feature**, not a Chrome feature. Edge, Brave, Arc, Vivaldi, Thorium all support it. We get it by virtue of shipping Chromium.
- What we lose by not being Google Chrome is **Chrome Sync** (Google's proprietary cloud sync of bookmarks/passwords/tabs/history). We don't want this anyway — sync runs through the Expo account, not Google.
- Layered model:
  1. **Device identity** = Expo account (one per user).
  2. **Browser profiles** = usage contexts within an Expo account. Work, personal, school. Each has its own cookie jar, history, bookmarks, and saved passwords. Sync via Expose Sync.
  3. **Google accounts** = a separate axis. Users sign into `accounts.google.com` inside whichever browser profile they want. Google's own multi-account switcher handles signing into Gmail/Drive/Calendar with multiple Google accounts inside one browser profile.
- Passwords/passkeys live in the **system credential store**, not in browser profiles. Browser profiles surface the store; they don't own credentials.
- Don't call them "Google profiles" — call them browser profiles. The Google multi-account piece lives one layer below.

The relationship to this RFC: an installed web app's identity is independent of which browser profile the user installed it from. Once installed, the app has its own isolated context. The browser profile was just the place the user happened to be when they tapped Install.
