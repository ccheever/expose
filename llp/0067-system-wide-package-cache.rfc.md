# LLP 0067: System-Wide Package Cache for Instant App Loading

**Type:** RFC
**Status:** Draft
**Systems:** Distribution, Runtime, SDK, Storage, Performance
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-09
**Revised:** 2026-04-10 (trust model, measurement methodology, store-budget refinements, and LLP 0032 boundary clarified)
**Related:** LLP 0002, LLP 0009, LLP 0032, LLP 0037, LLP 0062, LLP 0066, LLP 0068

## Summary

This RFC proposes a **system-wide shared cache of JavaScript dependency blobs and other app resources** that Expo apps on an Exposé device can reuse rather than carrying private copies. The cache is content-addressed (LLP 0009's object model, generalized across apps), so deduplication is automatic, and it is load-bearing for the "apps load like websites" instant-app model described in LLP 0002.

The thesis is simple: most Expo apps share the same core dependencies (React Native, Expo SDK modules, lodash, date-fns, popular UI libraries). Every Expo app today bundles these into its own package. On a device with a dozen apps, that is ten-plus redundant copies of React Native. If the OS provides a shared package store, the first app pays the full download cost, and every subsequent app pays only for the packages that are genuinely new.

Combined with LLP 0002's URL-based instant app loading model, this turns a multi-megabyte "first launch" download into a sub-megabyte download for most apps. The first-launch experience becomes closer to "open a website" than "install an app."

The cache is also relevant for native modules, fonts, ICU data, and other shared resources — not just JavaScript.

The key scope constraint is important: **v1 does not introduce a new independent trust model for third-party npm packages.** Shared third-party dependency blobs are trusted because signed app manifests pin their digests. Exposé-signed system components (Hermes, Chromium, Expo SDK base bundles, ICU, fonts) may also live in the same store, but they are a separate publisher-controlled update stream.

## Motivation

### Expo apps are mostly duplication

A minimal modern Expo app ships with a bundled copy of:

- React Native (core runtime)
- The Expo SDK modules the app uses (`expo-camera`, `expo-file-system`, `expo-notifications`, etc.)
- React
- React Native's bundled dependencies (metro runtime, the Fabric renderer, TurboModules, etc.)
- Commonly used libraries: `react-navigation`, `react-native-reanimated`, `@shopify/flash-list`, `date-fns`, `lodash`, `zod`, `immer`, etc.
- Icons, fonts, and asset bundles

A realistic production Expo app is 15-40 MB after bundling and minification, of which the *app-specific* code is typically 1-5 MB. The other 10-35 MB is dependencies that are identical across apps that use the same versions of the same libraries.

On a phone with twenty Expo apps installed, that is potentially 200-700 MB of redundant bytes. On a 128 GB device this is not catastrophic, but:

- It bloats downloads and updates.
- It slows app install and launch (more data to read from flash).
- It uses flash write cycles unnecessarily.
- It makes instant-app loading from URLs slower than it needs to be.

### The instant-app opportunity

LLP 0002 proposes a "web-like instant loading" model: apps can be loaded from a URL on demand, cached locally after first use. This is attractive because it collapses the distinction between "I want to try this app" and "I have to commit to a download-and-install flow." The app is available the moment you want it.

The problem is latency. On a typical cellular connection, even a 10 MB download is 30-60 seconds. A 1 MB download is 3-6 seconds. The difference is the difference between "instant" and "not."

If the OS already has React Native, the Expo SDK, react-navigation, and all the other common dependencies cached, an instant-app download only needs to fetch the 500 KB to 2 MB of app-specific code. That is under a second on a reasonable connection. That is instant in the way web pages feel instant.

### The browser cache as a model

Every web browser already does this. When you visit a new website that loads React from a CDN, the browser checks whether it has already cached that exact version of React (by URL and hash). If yes, no download. This is why the web feels fast after the first time you visit a few sites that share libraries.

Native app platforms have historically done the opposite: every app is a self-contained silo. Apple, Google, and Microsoft have dabbled with shared libraries (iOS shared frameworks, Android's dynamic feature modules, Windows side-by-side assemblies), but the default is bundling. This is a coordination problem as much as a technical one — on platforms where Apple or Google do not ship every app, there is no shared trust layer to manage the shared cache.

Exposé is in a different position. We control the app distribution model (LLP 0009). We can make content-addressed sharing the default because every app is already built from content-addressed objects.

## Why shared-library CDNs failed on the web, and which failure modes apply here

This RFC's thesis is, in part, "bring the web's sharing model to native apps." It is worth being specific about what the web actually did with that sharing model — which is mostly that it *abandoned* it. For a decade, JavaScript library CDNs (Google Hosted Libraries, jsDelivr, cdnjs, unpkg) were pitched as the way to make the web fast: host React/jQuery/lodash at a stable URL, let every site reference that URL, let browsers cache across sites. It did not work out. By 2025, most production sites bundle their dependencies and few use third-party CDN libraries. Understanding why is essential for this design.

### The seven reasons CDN libraries died, and their relevance to Exposé

| Reason | Details | Applies to Exposé? |
|--------|---------|---------------------|
| **Cache partitioning** | Chrome, Safari, and Firefox partitioned HTTP cache by top-level origin in 2020-2021 to prevent cache-timing tracking attacks. After partitioning, two sites loading the same CDN URL still result in two separate downloads. The entire cross-site sharing argument became false overnight. | **No.** Exposé's store is local device storage, shared across apps on a device the user trusts. There is no cross-origin tracking concern. |
| **Bundling and tree-shaking won** | Modern bundlers (webpack, Rollup, Vite, esbuild, Turbopack) aggressively tree-shake: if you import `lodash/get`, you ship ~3 KB of code, not the ~70 KB of full lodash. CDN-served libraries cannot tree-shake — the CDN serves "the lodash package" as one artifact. Bundlers routinely achieve 5-10x size reductions on big libraries via tree shaking. | **Yes, partially. This is the real risk for LLP 0067 and is treated in its own section below.** |
| **Version fragmentation** | In theory, every site uses "the same jQuery." In practice, sites picked `1.11.3`, `1.12.4`, `2.2.4`, `3.1.0`, etc. The long tail of versions shattered the cache-hit rate. The theoretical maximum sharing was never achieved. | **Yes, partially.** Mitigated by the Expo SDK release cadence and Exposé's incentive structure, but still a real concern. |
| **HTTP overhead for many small requests** | Under HTTP/1.1, each library was a separate TCP connection, adding hundreds of milliseconds to page load. HTTP/2 multiplexing helped but did not eliminate the cost. Bundlers collapsed many libraries into one file, avoiding this entirely. | **No.** Exposé's cache is local disk, not network. No per-file HTTP overhead for cache hits. |
| **Subresource Integrity friction** | To safely load a library from a CDN, you had to specify its SHA-384 hash in the HTML. If the CDN was compromised or the file changed, the browser would refuse to load. Good for security, annoying for developers to maintain. | **No — in fact, it is a feature.** Exposé is content-addressed by default. Hash-based integrity is the baseline, not an optional add-on. No friction, no forgotten integrity strings. |
| **Supply-chain attacks on CDNs** | BootstrapCDN issues, the polyfill.io compromise in 2024. A compromised CDN can silently serve a malicious version of a popular library to every site using it. Risk-averse sites preferred self-hosting or bundling. | **Partially.** The same threat exists, but LLP 0020's signature model raises the bar. All packages are signed by trusted publishers; a compromised registry cannot serve a maliciously modified package without also compromising a signing key. Not immune, but much better than an unverified CDN. |
| **Privacy / GDPR** | Loading libraries from third-party CDNs tangles sites in privacy regulations. The CDN sees user IPs and can fingerprint visitors. Some jurisdictions treat CDN calls as third-party data sharing requiring consent. | **No.** The cache is local storage. No third parties are involved at load time. |

**Six out of seven failure modes do not apply to Exposé's design.** The seventh — the tree-shaking vs. sharing tension — is the real design question. Everything else that killed CDN libraries on the web is either irrelevant to Exposé's threat model or solved by Exposé's existing architecture.

### The tree-shaking vs. sharing tension (the one that actually matters)

This is the core empirical question for LLP 0067 and it deserves to be front and center rather than buried in open questions.

**The bundler's per-app tree shaking case:**

Modern JS bundlers produce per-app artifacts that only contain the code the app actually uses. If an app imports only `lodash/get` and `lodash/debounce` from a 70 KB library, the bundler ships ~3 KB. The other 67 KB never enters the app bundle. This is an enormous optimization — for a typical app, tree shaking produces bundles roughly 10-50% the size of "the sum of all dependencies" in naive accounting.

**The cross-app sharing case:**

If Exposé shares at the package level, the cache holds *the whole lodash package* — all 70 KB — and every app references the shared copy. Apps no longer ship lodash in their own bundles, which saves bytes across apps. But the cost is that the single copy of lodash is larger than any single app's tree-shaken slice.

**The math:**

Let's say lodash is:
- 70 KB unshaken
- 3 KB after tree shaking for a typical app that uses 2-3 functions
- 15 KB after tree shaking for an app that uses many functions

And suppose N apps on a device use lodash:
- **Without sharing (bundled per-app):** each app ships its own tree-shaken copy. Total bytes on disk: `N × 3 KB` (for small users) to `N × 15 KB` (for heavy users). At N=5, that's 15-75 KB. At N=20, 60-300 KB.
- **With package-level sharing:** one copy of the full 70 KB package, referenced by all apps. Total bytes: `70 KB` regardless of N.

The crossover point (where sharing wins) is at:
- N = 70/3 ≈ 23 apps for light users
- N = 70/15 ≈ 5 apps for heavy users

So for *light* library usage, tree shaking + bundling is more space-efficient until you have many apps. For *heavy* library usage, sharing wins at smaller N.

**Important: lodash is the worst case for sharing.** The math above uses a small, heavily-tree-shakeable library as the example. The case for sharing is dramatically stronger for the big, mostly-used packages:

- **React Native core** is ~2-4 MB. Apps use nearly all of it. Tree shaking saves very little. Crossover: N=1 (sharing wins immediately on the second app).
- **Expo SDK** is ~1-3 MB of JS + native modules. Similar story — most apps use most of it. Crossover: N=1-2.
- **Chromium/WebView** is hundreds of MB of compiled native code. Not tree-shakeable at all. Crossover: N=1.

The packages that dominate download size and storage are the ones where sharing is unambiguously a win. The tree-shaking tension is real only for the long tail of small-to-medium JS libraries, and even there, the download-time benefit often outweighs the storage cost.

**And the real advantage of sharing is not storage — it's download time.**

Storage on a 128 GB phone is cheap. What is not cheap is the time between "user taps install" and "app is running." Even if shared caching uses more disk space than optimal bundling, if it turns a 15 MB first-launch download into a 1 MB first-launch download (because 14 MB of dependencies are already cached), that is the win.

The trade-off is:
- Per-app bundling: smaller storage footprint, but every install is a full download
- Shared caching: slightly larger total storage (in some cases), but installs are much faster after the first few apps populate the cache

For Exposé's "instant app" thesis (LLP 0002), the download time win is the whole game. Even a 2x storage cost would be acceptable for a 10x install speed improvement.

### Mitigation strategies for the tree-shaking tension

Exposé has several knobs it can turn to preserve most of tree shaking's benefits while still capturing most of cross-app sharing's wins. None of them is fully worked out; all of them need empirical validation.

#### 1. Chunk-based sharing instead of package-based sharing

Instead of "the whole lodash package" as a shared blob, share at the chunk level. Metro already splits output into chunks during bundling; each chunk becomes a content-addressed blob.

**Pros:**
- Preserves tree shaking (chunks only contain the code the app actually uses).
- Still deduplicates across apps — if two apps produce the same chunk bytes, they share the blob.

**Cons:**
- Chunks are app-specific outputs of the bundler. Two apps that use identical subsets of lodash may still produce different chunks because the bundler inlines them differently (different hoisting decisions, different minification, different surrounding context).
- Cross-app cache-hit rate is much lower than package-level sharing. May be close to zero for complex apps.

**Verdict:** This is worth evaluating, but it may not deliver the sharing benefit LLP 0067 is pitching. Measurement needed.

#### 2. Standard shared subsets for popular libraries

For very popular libraries (lodash, date-fns, react-navigation), pre-build several "standard shared subsets" representing common usage patterns. For example:

- `lodash-common`: the 20 most-used functions, pre-shaken
- `lodash-full`: the complete library
- `lodash-minimal`: just array and object utilities

Apps declare which subset they need. The bundler picks the smallest subset that covers the app's imports. Multiple subsets can coexist in the cache.

**Pros:**
- Apps get tree-shaking-like benefits without custom shaking.
- Subsets are content-addressed and shareable like any other blob.
- The number of distinct subsets is small, so sharing is high.

**Cons:**
- Requires coordination: who decides what the standard subsets are? How do they evolve?
- Some apps will need functions not in any subset and will fall back to full.
- Not automatic — libraries need explicit subset definitions.

**Verdict:** Worth trying for a few load-bearing libraries where the payoff is large (React Native core, Expo SDK, react-navigation). Not a general solution.

#### 3. Bundler cooperation with a size-aware heuristic

Modify Metro to make a per-library decision based on "how much of this library does the app use?"

- If the app uses <30% of a library's exported surface, bundle it app-locally with tree shaking.
- If the app uses ≥30%, reference the shared full package.
- The threshold is tunable.

**Pros:**
- Tree shaking is preserved for apps that use only a small slice of a library.
- Cross-app sharing kicks in when an app uses most of a library.
- Per-library, automatic.

**Cons:**
- Makes the bundler more complex.
- The threshold is arbitrary and workload-dependent.
- Still does not fully solve the problem for the "uses 20% of a library, has many of those apps" case.

**Verdict:** Probably the best general-purpose mitigation. Requires Metro changes but is mechanical once the policy is defined.

#### 4. Hermes bytecode sharing below the bundle level

Even when two apps bundle different subsets of the same library, they may share individual function implementations at the Hermes bytecode level. If the derived artifact cache (LLP 0032) content-addresses **deterministic** bytecode artifacts at the function or module level, shared bytecode recovers some of the deduplication benefit even for apps that bundled differently.

**Pros:**
- Transparent. Works regardless of bundler decisions.
- Lowest-level sharing; catches cases the bundler misses.

**Cons:**
- Hermes bytecode is currently cached at the bundle level, not the function level. Requires Hermes changes.
- Only deterministic artifacts are eligible for this kind of sharing. LLP 0032's adaptive / learned artifacts remain per-install and per-user, not global store entries.
- Marginal benefit if the bundler already shares chunks aggressively.

**Verdict:** Interesting as a future optimization, not Phase 1.

### Approach: start measured, not theoretical

Rather than choosing a mitigation strategy up front, Phase 1 and Phase 2 of the implementation plan should answer the empirical question: *for real apps, how much sharing do we actually get under various policies?*

1. Build a corpus of 20-50 realistic Expo apps (a mix of simple and complex, covering the most popular SDK modules and libraries).
2. Measure bundling results under the policies we are actually considering for v1: per-app with tree shaking (baseline), raw per-package sharing, grouped per-package sharing, and a size-aware grouped heuristic. Chunk-based sharing can be measured as an exploratory control, but it is no longer sufficient on its own because it is not the leading v1 candidate.
3. For each policy, compute: total storage used, per-install download size (assuming apps install in random order with cache warming), first-launch latency.
4. Pick the policy that wins on first-launch latency for a typical multi-app device, and use the storage impact as the secondary criterion.

This empirical approach protects LLP 0067 against both the optimist's bias ("sharing must be great!") and the pessimist's critique ("tree shaking is better!"). The answer depends on the realistic mix of apps and libraries, and that data does not exist yet for Exposé.

The corpus methodology needs to be explicit, because every downstream design choice depends on it being representative:

- Source apps from three buckets: official Expo examples, real open-source Expo apps, and Exposé-owned prototype / product-style apps.
- Freeze dependency resolution to a dated snapshot so the experiment is reproducible rather than drifting with npm.
- Judge representativeness by coverage of common Expo SDK modules, bundle-size distribution (small / medium / large), navigation patterns, and inclusion of both pure-JS apps and native-module-heavy apps.
- Simulate install order in two ways: uniform-random permutations and popularity-weighted orderings. Report median and p90 incremental download / first-launch results across those runs, not just a single cherry-picked sequence.

## Design

### The core idea

LLP 0009 already describes apps as trees of content-addressed objects: blobs (JS bundles, binaries, assets), trees (directory structures), manifests, and signatures. The local store (under the `/store` namespace per LLP 0066) holds these objects indexed by content hash. **Every object is already shareable by construction** — two apps that reference a blob with the same hash automatically share that blob.

This RFC adds nothing new to the object format. What it adds is **intentional bundler output that preserves cross-app blob identity**, not a new package format:

1. **Split bundle outputs.** When Expo bundles an app, instead of producing one giant JS bundle that inlines every dependency, it may produce multiple blobs — one per package or per logical unit of reuse. The *app manifest* references those blobs by digest.
2. **Shared resolution.** At load time, the Exposé runtime reads the signed app manifest, sees the list of required blobs, and resolves each one from the local content-addressed store. Any that are missing are fetched over the network. Any that are present are reused across every app that needs them.
3. **Blob-graph-level dedup.** Multiple apps that bundled with the same versions of the same libraries will reference the same blob hashes. Deduplication is automatic without making those libraries independent installable trust roots.

### Trust boundary: shared blobs are not standalone packages

This RFC intentionally does **not** say "every npm package becomes its own first-class signed installable unit on the device." LLP 0009 and LLP 0020 do not define that trust model today. **Exposé-published Tier 2 system components** (Hermes, Chromium, Expo SDK, fonts, ICU) are a different matter — they *are* independently signed and updated via LLP 0068's Tier 2 OTA channel. The distinction: Tier 2 components have an Exposé-controlled signing key and update lifecycle; third-party dependency blobs do not.

Instead, there are two valid sharing paths:

1. **App-published shared blobs.** A third-party app manifest references dependency blobs by digest. The blobs may be fetched from any transport URL or mirror, but they are trusted only because the signed app manifest pins their digests.
2. **Exposé-published shared components.** The OS may ship Exposé-signed Tier 2 component manifests for platform-owned shared bases such as Hermes, Chromium, Expo SDK core bundles, fonts, and ICU data. These *are* independent update streams because Exposé is the publisher and signing authority.

Canonical boundary statement: **Exposé-signed Tier 2 components are part of LLP 0068's platform update trust model; third-party app blobs in `/store` are not.** Third-party blobs remain authorized only through LLP 0009's signed app manifests, even when the bytes are shared across apps.

What is explicitly out of scope for v1:

- a separate signing identity for arbitrary third-party libraries
- independent library-level rollback and update channels for npm packages
- direct runtime trust in "whatever registry served this blob"

If Exposé later wants third-party libraries to become first-class independently published system components, that needs a follow-on LLP that extends LLP 0009 / LLP 0020 with a library identity and signing model.

### The store is already the right abstraction

LLP 0066's `/store` namespace on the shared writable pool is the physical home. LLP 0009's content-addressed object model is the data format. This RFC is a policy layer on top: use the existing infrastructure for cross-app sharing, not just per-app caching.

No new filesystem, no Blobfs port, no new storage format. The F2FS-backed store holds objects named by their content hash; the installer writes them; the runtime reads them. The store is the cache.

### Why not Blobfs?

Fuchsia's Blobfs is purpose-built for content-addressed blob storage and is an elegant design. It is also:

- Tied to Fuchsia's user-space filesystem architecture.
- Not a Linux filesystem and has no Linux port.
- Solving a problem (content-addressed storage with OS-level deduplication) that LLP 0009's object model already solves on top of a conventional filesystem.

Porting Blobfs to Linux would be a multi-month research project for no gain over "use F2FS with hash-named files." The interesting parts of Blobfs are its abstractions, not its implementation, and the abstractions we already have via LLP 0009.

### Package granularity

The level at which we share matters. Options:

1. **Whole-bundle sharing.** If two apps happen to have byte-identical final bundles, share them. Useless in practice — final bundles differ by a few bytes.
2. **Per-package sharing.** Each npm package is its own blob; apps reference it by hash. Good granularity, but npm packages are heterogeneous: some are tiny (`is-odd`), some are huge (`lodash`), most are in between. Bundling millions of tiny packages individually creates filesystem overhead.
3. **Chunk-based sharing.** Split the JS bundle into fixed-size chunks (like BitTorrent or rsync), hash each chunk, share at the chunk level. Maximum deduplication, but breaks tree shaking and dead code elimination.
4. **Package-group sharing.** Group related packages into logical units (e.g., "all of the React Native core" as one blob, "the Expo SDK modules the app uses" as another blob) and share at that level.

**Recommendation:** The default v1 candidate, pending Phase 0 results, is **grouped per-package sharing with an optional size-aware local-bundle fallback for lightly-used libraries**. Keep trust rooted in the signed app manifest. The Metro bundler (Expo's build tool) already knows which npm packages are in the graph. Emit one blob per package or package-group, with common grouping heuristics (e.g., all `@react-native/*` packages as a single group); let the bundler keep tiny or lightly-used libraries app-local when the heuristic says sharing loses. Address each emitted blob by content hash and list those hashes in the app manifest.

**Who defines the groups?** For v1, groups are defined by a bundler-side configuration file maintained by the Exposé/Expo team. The initial list is small and hand-curated: React Native core, Expo SDK, react-navigation, and a handful of other high-impact packages. The bundler reads this configuration and emits grouped blobs for listed packages; unlisted packages are emitted individually. Over time, telemetry from Phase 5 cache-hit-rate metrics can inform which packages should be grouped or split. The grouping config ships as part of the Expo CLI / EAS Build toolchain, not as a runtime concern.

This is a change to the Expo bundling pipeline, not just the runtime. The Expo team would need to emit bundles in a format Exposé's runtime can consume. See "Implementation plan" below for the proposed sequence.

### Versioning and version conflicts

Two apps may depend on different versions of the same package. Content-addressing handles this naturally: different versions have different hashes, so they are different blobs, and both can coexist in the store without conflict. App A references `lodash@4.17.21` by hash `abc...`; App B references `lodash@4.17.15` by hash `def...`; the store holds both.

This also means the store grows as the set of installed apps' dependencies grows. Without garbage collection, the store would eventually fill up with old versions of packages no longer used by any installed app. A reference-counting GC (or periodic sweep) reclaims space. Details in the implementation plan.

### Native modules

The same model applies to native modules (compiled C++, Rust, Swift, Zig code that apps link against). A compiled `.so` or `.dylib` is a blob with a content hash. Apps that link the same version of the same native module share the blob.

Tree shaking does not apply to native modules the same way it does to JS, so this is actually a cleaner story for native code than for JavaScript: two apps that use `expo-camera` link against the exact same compiled library, and only one copy needs to exist on the device.

### Shared resources: fonts, ICU data, and shader inputs

Beyond code, several categories of data are shareable:

- **Fonts.** Exposure Sans, JetBrains Mono, Source Serif 4, and Noto (LLP 0006; Literata retired 2026-08-12 per LLP 0094). Every app that uses these fonts references them from the shared cache.
- **ICU data.** Internationalization data is large (~20 MB for full CLDR). Every app that does anything locale-aware would otherwise bundle a subset of this. Shared ICU data means no bundling, better coverage, smaller apps.
- **Shader sources / warm seeds.** Package-declared shader sources or warm-up seeds can be shared as immutable inputs.
- **Icon sets.** Material Icons, Feather, Heroicons, SF Symbols-equivalent — typically bundled per-app, could be shared.
- **Translation tables.** Common error messages, date/time format strings, number formatting — often bundled per-app.

All of these are blobs with content hashes. **Compiled** shader binaries do not fit this pattern directly; they belong to LLP 0032's derived-artifact cache because they depend on driver and OS state.

### Trust and security

The shared cache introduces some security considerations:

1. **Cache poisoning.** If a malicious app could write to the shared cache, it could potentially replace a blob used by other apps with a malicious version. **Mitigation:** The store is write-only by a privileged system installer. Apps have read-only access via the capability broker. The installer accepts a blob only when it is referenced by a signed app manifest or an Exposé-signed component manifest.

2. **Content-hash collision.** If two different blobs hashed to the same value, one could be served when the other was requested. **Mitigation:** Use SHA-256 or SHA-3. Collisions are computationally infeasible.

3. **Side-channel leaks.** If an app can detect which packages are in the cache (by timing differences between "already cached" and "needs to fetch"), it could infer which other apps are installed. **Decision:** Exposé accepts this leak. Partitioning the cache per-app would defeat the sharing benefit entirely, and every existing native app platform already exposes equivalent side channels (file presence, process enumeration, installed-app queries). The threat model is: apps on the same device can infer which other apps are installed via cache timing. This is not a secret Exposé claims to protect. If a future requirement demands stronger isolation (e.g., multi-user profiles with privacy separation), per-profile cache namespaces can be added then.

4. **Supply-chain attacks.** The shared cache is an attractive target for an attacker who compromises a popular npm package. This risk exists whether or not the cache is shared — the difference is blast radius. **Mitigation:** Third-party library blobs are not trusted as standalone artifacts; they are trusted only as digest-pinned children of a signed app manifest. Exposé-owned shared components are signed by Exposé as Tier 2 system components. Reproducible builds and signed publishes (Sigstore-style, per LLP 0020) remain useful, but they are not the cache's root of trust.

5. **Downgrade attacks.** An attacker who can control the network could potentially serve an older, vulnerable version of a package. **Mitigation:** Apps pin their dependencies by hash in the manifest. The runtime only loads the exact hash specified. If the package is not in the local cache, it must be fetched and its hash must match — there is no version-range matching at load time.

### Relationship to Hermes bytecode

LLP 0016 establishes that each Expo app runs its own Hermes instance. This is orthogonal to the shared package cache: the *code* (Hermes bytecode) is what gets shared, not the *runtime*.

LLP 0032 (Derived Artifact Cache) already proposes ahead-of-time compilation of JS bundles to Hermes bytecode at install time. The natural extension is that the derived-artifact cache keys off the content hash of the source bundle **plus runtime/device/OS state**. If two apps bundle the same React Native version on the same device/runtime combination, they may share the resulting **deterministic** compiled bytecode too, but that sharing is a LLP 0032 concern rather than a raw package-store concern. Learned warm sets or other adaptive artifacts remain per-install and per-user.

This is a significant additional win: Hermes bytecode compilation is slow, and avoiding redundant compilation means faster first-launch for shared dependencies. The important boundary is that compiled bytecode is a derived artifact, not a portable install object.

## Instant app loading with the shared cache

The full "instant app" flow with shared cache:

1. User taps a URL (or a link in a message, or a shortcut). The URL points to an Exposé app manifest.
2. The runtime fetches the manifest (small, < 10 KB).
3. If this is a first install or the signed contract changed materially, LLP 0009's review/install flow still runs before privileged execution: resolve signer identity, present capability diffs where required, and create the install record atomically.
4. The manifest lists the content hashes of every dependency blob group the app needs.
5. The runtime checks the local store for each hash. Most are already present because other apps use them.
6. For hashes not in the store, the runtime fetches them in parallel. These are typically the app-specific bundles, which are small.
7. Once the install record has committed and the minimum viable blob set is present, the runtime starts the app. Non-critical resources (less commonly used routes, lazy-loaded chunks) can fetch in the background.
8. The app is usable. Typical first-launch time on a good connection: 1-3 seconds for a typical app whose dependencies are already cached.

Compare to the current model (Android or iOS): download the full app bundle (10-30 MB), wait 10-60 seconds, install, launch, wait for cold start. 30-90 seconds vs. 1-3 seconds.

## Implementation plan

### Phase 0: Measurement corpus (before committing to a sharing policy)

- [ ] Assemble a corpus of 20-50 realistic Expo apps covering a mix of complexity and dependency patterns, sourced from official examples, open-source production apps, and Exposé-owned prototypes.
- [ ] Freeze dependency resolution to a dated registry snapshot so measurements are reproducible.
- [ ] Verify representativeness: cover common Expo SDK modules, small/medium/large bundle sizes, navigation-heavy apps, media-heavy apps, and at least a few native-module-heavy apps.
- [ ] Build each app with the policies we are seriously considering for v1: per-app with tree shaking (baseline), raw per-package sharing, grouped per-package sharing, and a size-aware grouped heuristic. Chunk-based sharing may be included as an exploratory control.
- [ ] Measure for each policy: total storage for N=1, 5, 10, 20 apps installed; per-install incremental download size; first-launch latency with a simulated cold cache and a warm cache.
- [ ] Simulate both uniform-random and popularity-weighted install orders; report median and p90 results rather than a single sequence.
- [ ] Compare results. Pick the policy that wins on first-launch latency, with storage as the tiebreaker.
- [ ] Document the findings. This is the empirical foundation the rest of LLP 0067 depends on.

**Exit criterion:** a concrete policy decision backed by real measurements, not theory.

### Phase 1: Generalize LLP 0009's object model for cross-app sharing

- [ ] Clarify in LLP 0009 that content-addressed blobs are shared across apps by default (not just across versions of the same app), while trust still comes from the signed top-level manifest that references them.
- [ ] Add garbage collection: reference counting on blobs, periodic sweep for unreferenced blobs, with configurable retention policies (keep recently-referenced blobs for some grace period after their last reference is removed).
- [ ] Store layout in the `/store` namespace on the shared writable pool: directory structure, naming scheme, ACLs, quotas, and reservations.
- [ ] The installer has write access to the store; apps have read-only access via broker-mediated open handles.
- [ ] Define Exposé-signed Tier 2 base components separately from app-published dependency blobs.

### Phase 2: Expo bundler changes

- [ ] Metro (Expo's bundler) needs a new output mode: instead of a single JS bundle, produce one bundle per package (or logical group of packages), with the *app manifest* listing the content hashes.
- [ ] This is a change to the Expo toolchain, not just Exposé. Coordinate with the Expo team on the format and timing.
- [ ] Backwards compatibility: existing Expo apps should continue to build as single bundles; the split-bundle mode is opt-in initially.

### Phase 3: Exposé runtime loader

- [ ] The Hermes runtime integration (LLP 0016) needs to load JS from multiple blobs via the manifest, resolve module imports across bundles, and handle missing bundles by fetching them from the network.
- [ ] Native module loader: native `.so` files are similarly loaded from the store by hash.
- [ ] Load-time performance: minimize latency between "blob is available" and "code is running."
- [ ] Transport hints: manifests may list mirrors/CDNs for missing blobs, but transport remains non-authoritative. Digest pinning is the trust boundary.

### Phase 4: Instant app URL flow

- [ ] URL-based app invocation: user taps a URL, runtime fetches the manifest, resolves blobs against the store, fetches missing ones, launches the app.
- [ ] Cache warming: pre-populate Exposé-signed shared bases (Hermes, Expo SDK core bundles, ICU data, fonts) and blobs already authorized by installed / user-approved manifests; do not silently fetch arbitrary third-party library blobs just because they are popular.
- [ ] User experience: progress indication during initial fetches, smooth transition from "loading" to "running."

### Phase 5: Metrics and tuning

- [ ] Cache hit rate: measure what fraction of bytes an app requires are already in the store.
- [ ] Store size over time: measure store growth, GC effectiveness.
- [ ] First-launch latency: measure "tap URL to usable app" for a range of apps and connections.
- [ ] Iterate on package granularity based on real data. If per-package sharing has too much overhead, coarser grouping. If not enough sharing, finer grouping.

## Alternatives considered

### Pre-bundled "system packages"

An alternative is to ship a set of common packages with the OS itself, as part of the system partition. Every Exposé device would then have React Native, the Expo SDK, and popular libraries pre-installed, and apps could reference them without any download.

Advantages:
- Maximum cache hit rate. Apps that use only "system packages" have zero download.
- No GC needed — the system packages are always there.

Disadvantages:
- **Version lock-in.** System packages update only with the OS. Apps that need a newer version have to bundle their own.
- **Bloat.** Every device pays for the full set of packages, including ones it never uses.
- **OS update burden.** Security updates for dependencies require full OS updates.

Verdict: A lightweight version of this is worth doing for the Expo SDK itself, which updates on Exposé's own cadence. For arbitrary npm packages, the content-addressed store is more flexible, but only as app-manifest-pinned blobs rather than as independent system packages.

### Per-app bundling with delta downloads

Keep per-app bundling but use delta downloads (like Android's APK delta updates): on update, only ship the bytes that changed. This reduces update size but not install size, and it does not help with cross-app sharing at all.

Verdict: This is a useful optimization layered on top of per-app bundling, but it does not solve the cross-app sharing problem. The content-addressed store does, and delta updates fall out naturally (if you already have 90% of the new package's blobs, you only fetch the 10% that are new).

### Shared libraries via dynamic linking

The traditional Unix approach: ship shared libraries (`libreact-native.so`) in a shared directory, and apps link against them at runtime. Works for native code, does not work for JavaScript the same way.

Verdict: Rejected as the primary model because JavaScript does not have a stable ABI for shared linking the way C does. But the content-addressed store gives us effectively the same deduplication benefit without requiring a stable ABI.

## Risks and open questions

1. **Coordination with the Expo team.** This RFC requires changes to Metro and the Expo SDK packaging model. The Expo team must be on board. This is a Charlie-has-inside-track situation, but still needs actual engagement.

2. **GC policy tuning.** Reference-counted GC on the store is conceptually simple but the policies matter. How long do we keep unused blobs? What about blobs that were popular but have not been referenced in a week? Measure and tune.

3. **Store size growth.** LLP 0066 owns the top-level `/store` quota / reservation policy. LLP 0067 still needs to tune GC and retention *within* that budget, plus visible user control ("Exposé is using 8 GB for shared app data — clear old unused packages?").

4. **Instant app trust model.** Loading an app from a URL raises the same trust questions as visiting a website. The signature model (LLP 0020) tells us the package is authentic, but it does not tell us whether the user wanted to run this specific app. How do we prevent drive-by-install from malicious URLs? This is partially addressed in LLP 0009 (no automatic execution without user interaction) but deserves more thought in the instant-app context.

5. **Privacy leakage via cache state.** As noted above, cache hit/miss timing can leak which apps are installed. Is this a serious concern, and if so, what mitigations?

6. **Tree shaking vs. sharing tension.** Addressed in the main body above. The resolution is empirical: build a corpus of real apps, measure the actual sharing benefit vs. tree-shaking cost, and pick the policy that wins on first-launch latency.

7. **Metro changes.** The changes to the Expo bundler are non-trivial. Is Metro the right tool to extend, or should we build an Exposé-specific bundler that emits the content-addressed format directly?

8. **Native module ABI compatibility.** When a shared native module blob is updated, existing apps that reference the old hash continue to use the old binary. This is fine — no ABI break can happen. But it means multiple versions of the same native module coexist in memory if multiple apps are running. Memory cost of this is bounded but should be measured.

9. **Blob transport discovery policy.** The trust boundary is already chosen: manifests may list transport URLs or mirrors, and trust comes from digest pinning rather than the origin server. The remaining design work is operational: which mirrors are listed by default, how aggressive prefetching should be, and how the runtime ranks candidate transports.

10. **Version fragmentation mitigation.** The Expo SDK release cadence is the main lever, but how do we actively encourage apps to use the blessed versions? Incentives (smaller downloads, faster startup) and nudges in the developer tooling are options. Not a blocker, but worth thinking about.

## Relationship to the web

One way to frame this RFC: **Exposé is bringing the web's caching and reuse model to native apps, but not the web's loose trust model.** The web is fast in part because shared libraries (React, jQuery, analytics scripts, fonts) are cached at the browser level and reused across sites. Every native app platform has rejected this model in favor of siloed bundling. Exposé has the opportunity to adopt the *reuse* part for native apps by virtue of (a) controlling the distribution model, (b) using content-addressed objects as the foundation, and (c) keeping trust rooted in signed manifests rather than mutable origins.

This is not just a performance optimization. It is a statement about what native apps could be: small, fast, instantly loadable, and connected to the open package ecosystem rather than re-implementing everything in a silo.

## References

- LLP 0002: Expose OS Architecture (instant app loading concept)
- LLP 0009: Signed Content-Addressed App Bundles (the object model this builds on)
- LLP 0016: Key Decisions Log (per-app Hermes instances)
- LLP 0020: App Trust and Developer Identity (signature model)
- LLP 0032: Derived Artifact Cache (AOT-compiled bytecode sharing)
- LLP 0037: Compiled Reactive Rendering
- LLP 0062: JavaScript Engine Strategy
- LLP 0066: Filesystem and Partition Layout (where the cache lives)
- Metro bundler: https://metrobundler.dev/
- Fuchsia Blobfs (architectural inspiration): https://fuchsia.dev/fuchsia-src/concepts/filesystems/blobfs
- Nix content-addressed store: https://nixos.org/manual/nix/stable/store/store-object.html
- npm package registry: https://docs.npmjs.com/
- Subresource Integrity (the web's equivalent for shared scripts): https://developer.mozilla.org/en-US/docs/Web/Security/Subresource_Integrity
