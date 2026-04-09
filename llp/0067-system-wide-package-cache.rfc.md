# LLP 0067: System-Wide Package Cache for Instant App Loading

**Type:** RFC
**Status:** Draft
**Systems:** Distribution, Runtime, SDK, Storage, Performance
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-09
**Related:** LLP 0002, LLP 0009, LLP 0032, LLP 0037, LLP 0062, LLP 0066

## Summary

This RFC proposes a **system-wide shared cache of JavaScript packages and other app dependencies** that all Expo apps on an Exposé device can reference rather than carrying their own private copies. The cache is content-addressed (LLP 0009's object model, generalized across apps), so deduplication is automatic, and it is load-bearing for the "apps load like websites" instant-app model described in LLP 0002.

The thesis is simple: most Expo apps share the same core dependencies (React Native, Expo SDK modules, lodash, date-fns, popular UI libraries). Every Expo app today bundles these into its own package. On a device with a dozen apps, that is ten-plus redundant copies of React Native. If the OS provides a shared package store, the first app pays the full download cost, and every subsequent app pays only for the packages that are genuinely new.

Combined with LLP 0002's URL-based instant app loading model, this turns a multi-megabyte "first launch" download into a sub-megabyte download for most apps. The first-launch experience becomes closer to "open a website" than "install an app."

The cache is also relevant for native modules, fonts, shaders, ICU data, and other shared resources — not just JavaScript.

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

## Design

### The core idea

LLP 0009 already describes apps as trees of content-addressed objects: blobs (JS bundles, binaries, assets), trees (directory structures), manifests, and signatures. The local store (on the `store` partition per LLP 0066) holds these objects indexed by content hash. **Every object is already shareable by construction** — two apps that reference a blob with the same hash automatically share that blob.

This RFC adds nothing new to the object format. What it adds is **intentional sharing at the package level**, not just the blob level:

1. **Package-level manifests.** When Expo bundles an app, instead of producing one giant JS bundle that inlines every dependency, it produces multiple bundles — one per package (or per logical unit of reuse). Each package bundle is a blob with a content hash. The app's manifest references these bundles by hash.
2. **Shared resolution.** At load time, the Exposé runtime reads the app's manifest, sees the list of required package bundles, and resolves each one from the local content-addressed store. Any that are missing are fetched over the network. Any that are present are reused across every app that needs them.
3. **Package-graph-level dedup.** Multiple apps that bundled with the same versions of the same libraries will reference the same hashes. Deduplication is automatic.

### The store is already the right abstraction

LLP 0066's `store` partition is the physical home. LLP 0009's content-addressed object model is the data format. This RFC is a policy layer on top: use the existing infrastructure for cross-app sharing, not just per-app caching.

No new filesystem, no Blobfs port, no new storage format. The F2FS partition holds objects named by their content hash; the installer writes them; the runtime reads them. The store is the cache.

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

**Recommendation:** Start with **per-package sharing with logical grouping**. The Metro bundler (Expo's build tool) already knows which npm packages are in the graph. Emit one blob per package, with common grouping heuristics (e.g., all `@react-native/*` packages as a single group). Address each blob by content hash.

This is a change to the Expo bundling pipeline, not just the runtime. The Expo team would need to emit bundles in a format Exposé's runtime can consume. See "Implementation plan" below for the proposed sequence.

### Versioning and version conflicts

Two apps may depend on different versions of the same package. Content-addressing handles this naturally: different versions have different hashes, so they are different blobs, and both can coexist in the store without conflict. App A references `lodash@4.17.21` by hash `abc...`; App B references `lodash@4.17.15` by hash `def...`; the store holds both.

This also means the store grows as the set of installed apps' dependencies grows. Without garbage collection, the store would eventually fill up with old versions of packages no longer used by any installed app. A reference-counting GC (or periodic sweep) reclaims space. Details in the implementation plan.

### Native modules

The same model applies to native modules (compiled C++, Rust, Swift, Zig code that apps link against). A compiled `.so` or `.dylib` is a blob with a content hash. Apps that link the same version of the same native module share the blob.

Tree shaking does not apply to native modules the same way it does to JS, so this is actually a cleaner story for native code than for JavaScript: two apps that use `expo-camera` link against the exact same compiled library, and only one copy needs to exist on the device.

### Shared resources: fonts, ICU data, shaders

Beyond code, several categories of data are shareable:

- **Fonts.** Inter, JetBrains Mono, Literata, and Noto (LLP 0006). Every app that uses these fonts references them from the shared cache.
- **ICU data.** Internationalization data is large (~20 MB for full CLDR). Every app that does anything locale-aware would otherwise bundle a subset of this. Shared ICU data means no bundling, better coverage, smaller apps.
- **Shaders.** Compiled GPU shaders (LLP 0032 discusses derived artifact caches). Shaders specific to a rendering pattern (e.g., Skia's default shader set) can be shared across apps.
- **Icon sets.** Material Icons, Feather, Heroicons, SF Symbols-equivalent — typically bundled per-app, could be shared.
- **Translation tables.** Common error messages, date/time format strings, number formatting — often bundled per-app.

All of these are blobs with content hashes. All of them fit the same pattern.

### Trust and security

The shared cache introduces some security considerations:

1. **Cache poisoning.** If a malicious app could write to the shared cache, it could potentially replace a package used by other apps with a malicious version. **Mitigation:** The store is write-only by a privileged system installer. Apps have read-only access via the capability broker. The installer verifies the signature on every package before adding it to the store.

2. **Content-hash collision.** If two different blobs hashed to the same value, one could be served when the other was requested. **Mitigation:** Use SHA-256 or SHA-3. Collisions are computationally infeasible.

3. **Side-channel leaks.** If an app can detect which packages are in the cache (by timing differences between "already cached" and "needs to fetch"), it could infer which other apps are installed. **Mitigation:** This is a real concern. For apps that care about privacy, the load-time resolver should avoid publishing timing differences. For the instant-app UX, some timing signal is unavoidable.

4. **Supply-chain attacks.** The shared cache is an attractive target for an attacker who compromises a popular npm package. This risk exists whether or not the cache is shared — the difference is blast radius. **Mitigation:** All packages in the cache are signed. Signature verification happens at install time and at load time. Reproducible builds and signed publishes (Sigstore-style, per LLP 0020) allow verifying that the cache contents match what the package publisher actually shipped.

5. **Downgrade attacks.** An attacker who can control the network could potentially serve an older, vulnerable version of a package. **Mitigation:** Apps pin their dependencies by hash in the manifest. The runtime only loads the exact hash specified. If the package is not in the local cache, it must be fetched and its hash must match — there is no version-range matching at load time.

### Relationship to Hermes bytecode

LLP 0016 establishes that each Expo app runs its own Hermes instance. This is orthogonal to the shared package cache: the *code* (Hermes bytecode) is what gets shared, not the *runtime*.

LLP 0032 (Derived Artifact Cache) already proposes ahead-of-time compilation of JS bundles to Hermes bytecode at install time, with the resulting bytecode cached on the store partition. The natural extension is that the derived artifact cache keys off the content hash of the source bundle — if two apps bundle the same React Native version, they share the AOT-compiled bytecode too, not just the source.

This is a significant additional win: Hermes bytecode compilation is slow, and avoiding redundant compilation means faster first-launch for shared dependencies.

## Instant app loading with the shared cache

The full "instant app" flow with shared cache:

1. User taps a URL (or a link in a message, or a shortcut). The URL points to an Exposé app manifest.
2. The runtime fetches the manifest (small, < 10 KB).
3. The manifest lists the content hashes of every package the app needs.
4. The runtime checks the local store for each hash. Most are already present because other apps use them.
5. For hashes not in the store, the runtime fetches them in parallel. These are typically the app-specific bundles, which are small.
6. As soon as the minimum viable set is present, the runtime starts the app. Non-critical resources (less commonly used routes, lazy-loaded chunks) can fetch in the background.
7. The app is usable. Typical first-launch time on a good connection: 1-3 seconds for a typical app whose dependencies are already cached.

Compare to the current model (Android or iOS): download the full app bundle (10-30 MB), wait 10-60 seconds, install, launch, wait for cold start. 30-90 seconds vs. 1-3 seconds.

## Implementation plan

### Phase 1: Generalize LLP 0009's object model for cross-app sharing

- [ ] Clarify in LLP 0009 that content-addressed blobs are shared across apps by default (not just across versions of the same app).
- [ ] Add garbage collection: reference counting on blobs, periodic sweep for unreferenced blobs, with configurable retention policies (keep recently-referenced blobs for some grace period after their last reference is removed).
- [ ] Store layout on the `store` partition: directory structure, naming scheme, ACLs.
- [ ] The installer has write access to the store; apps have read-only access via broker-mediated open handles.

### Phase 2: Expo bundler changes

- [ ] Metro (Expo's bundler) needs a new output mode: instead of a single JS bundle, produce one bundle per package (or logical group of packages), with a manifest listing the content hashes.
- [ ] This is a change to the Expo toolchain, not just Exposé. Coordinate with the Expo team on the format and timing.
- [ ] Backwards compatibility: existing Expo apps should continue to build as single bundles; the split-bundle mode is opt-in initially.

### Phase 3: Exposé runtime loader

- [ ] The Hermes runtime integration (LLP 0016) needs to load JS from multiple blobs via the manifest, resolve module imports across bundles, and handle missing bundles by fetching them from the network.
- [ ] Native module loader: native `.so` files are similarly loaded from the store by hash.
- [ ] Load-time performance: minimize latency between "blob is available" and "code is running."

### Phase 4: Instant app URL flow

- [ ] URL-based app invocation: user taps a URL, runtime fetches the manifest, resolves blobs against the store, fetches missing ones, launches the app.
- [ ] Cache warming: when the user installs popular apps, pre-populate the cache with common dependencies so subsequent instant apps have maximum hit rates.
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

Verdict: A lightweight version of this is worth doing for the Expo SDK itself, which updates on Exposé's own cadence. For arbitrary npm packages, the content-addressed store is more flexible.

### Per-app bundling with delta downloads

Keep per-app bundling but use delta downloads (like Android's APK delta updates): on update, only ship the bytes that changed. This reduces update size but not install size, and it does not help with cross-app sharing at all.

Verdict: This is a useful optimization layered on top of per-app bundling, but it does not solve the cross-app sharing problem. The content-addressed store does, and delta updates fall out naturally (if you already have 90% of the new package's blobs, you only fetch the 10% that are new).

### Shared libraries via dynamic linking

The traditional Unix approach: ship shared libraries (`libreact-native.so`) in a shared directory, and apps link against them at runtime. Works for native code, does not work for JavaScript the same way.

Verdict: Rejected as the primary model because JavaScript does not have a stable ABI for shared linking the way C does. But the content-addressed store gives us effectively the same deduplication benefit without requiring a stable ABI.

## Risks and open questions

1. **Coordination with the Expo team.** This RFC requires changes to Metro and the Expo SDK packaging model. The Expo team must be on board. This is a Charlie-has-inside-track situation, but still needs actual engagement.

2. **GC policy tuning.** Reference-counted GC on the store is conceptually simple but the policies matter. How long do we keep unused blobs? What about blobs that were popular but have not been referenced in a week? Measure and tune.

3. **Store size growth.** Without good GC, the store could grow unbounded as apps come and go. Need hard caps and visible user control ("Exposé is using 8 GB for shared app data — clear old unused packages?").

4. **Instant app trust model.** Loading an app from a URL raises the same trust questions as visiting a website. The signature model (LLP 0020) tells us the package is authentic, but it does not tell us whether the user wanted to run this specific app. How do we prevent drive-by-install from malicious URLs? This is partially addressed in LLP 0009 (no automatic execution without user interaction) but deserves more thought in the instant-app context.

5. **Privacy leakage via cache state.** As noted above, cache hit/miss timing can leak which apps are installed. Is this a serious concern, and if so, what mitigations?

6. **Tree shaking and dead code elimination.** Modern JS bundlers tree-shake: if your app imports only `lodash/get` and `lodash/debounce`, the bundle does not include the rest of lodash. Per-package sharing loses this optimization — you ship the whole lodash package even if most of it is unused. Chunk-based sharing keeps tree shaking but breaks cross-app sharing. This is a real tension that needs empirical resolution: measure the total bytes saved by sharing vs. the total bytes lost by not tree-shaking, for real apps.

7. **Metro changes.** The changes to the Expo bundler are non-trivial. Is Metro the right tool to extend, or should we build an Exposé-specific bundler that emits the content-addressed format directly?

8. **Native module ABI compatibility.** When a shared native module is updated, existing apps that reference the old hash continue to use the old binary. This is fine — no ABI break can happen. But it means multiple versions of the same native module coexist in memory if multiple apps are running. Memory cost of this is bounded but should be measured.

9. **Package ownership vs. delivery URL.** npm packages are typically fetched from registry.npmjs.org, but the `store` partition references them by hash. When a user installs an Exposé app, where does the runtime fetch missing packages from? A dedicated Exposé package CDN? The original npm registry? Both? The URL in the manifest needs to be clear about this.

## Relationship to the web

One way to frame this RFC: **Exposé is bringing the web's sharing model to native apps.** The web is fast in part because shared libraries (React, jQuery, analytics scripts, fonts) are cached at the browser level and reused across sites. Every native app platform has rejected this model in favor of siloed bundling. Exposé has the opportunity to adopt it for native apps by virtue of (a) controlling the distribution model, (b) using content-addressed objects as the foundation, and (c) having a single compositor and runtime that can enforce the rules consistently.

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
