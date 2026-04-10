# LLP 0090: First-Class On-Device Development

**Type:** RFC
**Status:** Draft
**Systems:** Runtime, SDK, Terminal, Compositor, Apps, Distribution
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-10
**Related:** LLP 0002, LLP 0004, LLP 0009, LLP 0014, LLP 0036, LLP 0067, LLP 0073, LLP 0088

## Summary

This RFC proposes that Exposé should support developing Expo apps **on the device itself** — a complete author-to-run loop that does not require a laptop, desktop, or external computer. A user should be able to write an Expo app, run it, debug it, iterate on it, and publish it, entirely on their Exposé phone.

This is not about bolting a code editor onto a phone as a novelty. It is about three things:

1. **Philosophical statement.** A platform that can build itself is a platform that takes itself seriously. If the development experience requires escaping to macOS or Windows, the phone is a client, not a computer. Exposé should be a computer.

2. **Practical access.** There are hundreds of millions of people — students, hobbyists, developers in emerging markets — whose primary or only computing device is a phone. Telling them "to build for this platform, first buy a laptop" is exclusionary. On-device development removes this barrier entirely.

3. **Tight feedback loop.** Developing on the target device eliminates an entire class of "works on my machine" problems. The screen you're coding on is the screen your app runs on. Touch interactions are real touch interactions. Performance characteristics are authentic. There is no simulator-to-device gap.

**Key design decisions:**

1. **The editor is an Expo app.** Not a web-based editor in Chromium, not a ported desktop editor — a native Expo app built for the Exposé input model (touch + keyboard, phone + desktop mode). It ships as a first-party app, preinstalled.

2. **Hermes runs the app directly.** The app-under-development runs in a Hermes instance on the same device. No transpilation server, no Metro bundler on a laptop. The development toolchain runs locally.

3. **Hot reload works.** Change a file, see the result immediately. The same Fast Refresh that Expo developers know, running entirely on-device.

4. **Git is a first-class citizen.** Clone, commit, push, pull, branch, diff — all from the device. The editor integrates git visually (staged changes, inline diffs, commit history).

5. **Publishing is one tap.** From the editor, the developer can build a signed .xpk bundle (LLP 0009) and publish it to the Exposé Directory or any URL. No CI/CD pipeline required for simple apps.

6. **Desktop mode (LLP 0088) is the power mode.** On-device development works on the phone screen (for quick edits, small projects, learning), but the serious experience is with a keyboard, mouse, and external display. The editor adapts its layout for desktop mode: file tree sidebar, tabbed editor, terminal panel, preview pane.

## Motivation

### The development barrier is a platform adoption barrier

Every successful platform in history has lowered the barrier to building for it:

- **The web** won partly because "View Source" let anyone learn and "save as HTML" let anyone publish. The development tool (a text editor + browser) was already on every computer.
- **HyperCard** on the classic Mac let non-programmers build interactive applications on the device they were using. It generated an entire generation of developers.
- **iOS** succeeded despite requiring a Mac and Xcode because the App Store provided distribution. But the Mac requirement still locks out millions of potential developers.
- **Android** has Android Studio, which runs on any desktop OS. This is better than requiring a specific platform, but still requires a desktop.
- **Scratch** proved that the right tool on the right device can teach millions of children to code.

Exposé has a unique opportunity: the primary app framework (Expo/React Native) uses JavaScript, which is interpreted. There is no compilation step that requires a powerful build server. A phone SoC can run the entire development toolchain — editor, bundler, runtime, debugger — with performance to spare. The technical barrier that forces other platforms to require desktop development machines does not apply here.

### The Expo ecosystem is uniquely suited to this

Expo's development model is already close to on-device:

- **Expo Go** lets developers preview apps on their phone by scanning a QR code. The app runs on the phone; only the code lives on the laptop.
- **Expo Snack** is a web-based editor that runs Expo apps in the browser or on a connected device. It proves that the edit-preview loop can work without a local Node.js installation.
- **Metro** (the JavaScript bundler) is lightweight compared to webpack or native compilation toolchains. A phone SoC can run it.
- **Fast Refresh** (React's hot reload) is designed for instant feedback. It works by patching the running JavaScript, not rebuilding from scratch.

The gap between "preview an app on your phone while editing on a laptop" and "edit and preview on your phone" is smaller than it appears. The main work is building a good editor and running the bundler locally.

### The market is large and underserved

- **Students learning to code.** A phone with a built-in development environment and a Bluetooth keyboard is a $400 programming workstation. Compare to a $1000+ MacBook for iOS development or a $500+ laptop for general development.
- **Developers in emerging markets.** In many countries, a phone is the primary computing device. Android has >80% market share in India, Africa, and Southeast Asia. A mobile OS where you can build apps on the device you own opens development to populations currently locked out.
- **Hobbyists and tinkerers.** People who want to build a small tool, automate something, or learn React Native without committing to a full development setup.
- **Professional developers on the go.** Quick bug fixes, code reviews, small features — tasks that don't justify opening a laptop but are too fiddly for GitHub's mobile app.

## Design

### The editor: Expose Studio

The first-party development app is called **Expose Studio**. It is an Expo app — built with the same framework developers use to build their own apps. This is deliberate: the editor is a proof that Expo apps can be sophisticated productivity tools, and any improvements made to the editor's components (text editing, file management, terminal) benefit the broader Expo ecosystem.

#### Core features

**Code editor:**
- Syntax highlighting for JavaScript, TypeScript, JSX, TSX, JSON, TOML, Markdown, CSS.
- Autocomplete powered by the TypeScript language service (running locally on Hermes or via a lightweight LSP).
- Inline error diagnostics (syntax errors, type errors if using TypeScript).
- Find and replace (including regex).
- Multi-cursor editing (in desktop mode with mouse).
- Minimap (in desktop mode).
- Vim/Emacs keybinding presets (for power users in desktop mode).

**File management:**
- File tree sidebar (collapsible on phone, persistent in desktop mode).
- Create, rename, delete, move files and folders.
- File icons by type.

**Terminal:**
- Integrated terminal panel (bottom of screen in desktop mode, full-screen toggle on phone).
- Runs a real shell (the same shell available in the Terminal app).
- Supports git commands, npm/yarn/pnpm, expo-cli, and any other CLI tools installed.

**Git integration:**
- Visual diff viewer (inline and side-by-side in desktop mode).
- Staged/unstaged file list.
- Commit with message.
- Branch management (create, switch, merge).
- Push/pull to remotes (GitHub, GitLab, Bitbucket, any git remote).
- GitHub authentication via Expo account or SSH key.

**Preview:**
- Split-pane or overlay preview of the running app.
- On phone: swipe between editor and preview.
- On desktop: side-by-side (editor left, preview right) or floating preview window.
- Fast Refresh: edits appear in the preview within ~200ms.

**Debugger:**
- JavaScript console (view logs, run expressions).
- Breakpoint support (tap line numbers to set breakpoints).
- Variable inspection at breakpoints.
- Network request inspector (see API calls the app makes).
- React DevTools integration (component tree, props, state).

#### Phone-mode layout

On the phone screen (no external display):

```
┌──────────────────────────────┐
│ [≡] app.tsx          [▶] [⚙]│  ← file name, run, settings
│──────────────────────────────│
│                              │
│  export default function     │
│  App() {                     │
│    const [count, setCount]   │
│      = useState(0);          │
│    return (                  │
│      <View style={styles}>   │
│        <Text>{count}</Text>  │
│        <Button               │
│          title="+"           │
│          onPress={() =>      │
│            setCount(c=>c+1)} │
│        />                    │
│      </View>                 │
│    );                        │
│  }                           │
│                              │
│──────────────────────────────│
│ > console.log output here    │  ← collapsible terminal/console
│──────────────────────────────│
│ [Files] [Search] [Git] [Run] │  ← bottom tab bar
└──────────────────────────────┘
```

Swipe left on the editor to see the live preview. Swipe right to see the file tree.

#### Desktop-mode layout

With an external display, keyboard, and mouse:

```
┌────────┬──────────────────────────┬────────────────────┐
│ FILES  │ app.tsx  ×  │ styles.ts  │                    │
│        │──────────────────────────│   PREVIEW          │
│ ▾ src  │                         │                    │
│   app  │  export default function │   ┌──────────┐    │
│   comp │  App() {                │   │          │    │
│   hooks│    const [count, set    │   │    0     │    │
│ ▾ assets│      = useState(0);    │   │   [+]    │    │
│   icon │    return (             │   │          │    │
│        │      <View style=...>   │   └──────────┘    │
│ SEARCH │        <Text>{count}    │                    │
│        │        <Button          │                    │
│ GIT    │          title="+"      │                    │
│ 2 staged│          onPress=...   │                    │
│ 1 mod  │        />               │                    │
│        │──────────────────────────│────────────────────│
│        │ TERMINAL                │ CONSOLE            │
│        │ $ git status            │ [Log] count: 0     │
│        │ M src/app.tsx           │ [Log] count: 1     │
└────────┴──────────────────────────┴────────────────────┘
```

This is a familiar, VS Code-like layout. The difference is it's running on a phone connected to a monitor.

### The toolchain

#### Bundler

The JavaScript bundler runs on-device. Options:

**Option A: Metro on Hermes.**
Metro is the standard React Native bundler. It's a Node.js application. Running it on Hermes (which implements enough of the Node.js API for many use cases) would provide the most faithful development experience. The risk is that Metro has Node.js-specific dependencies that Hermes doesn't support.

**Option B: A lightweight custom bundler.**
For on-device use, a full Metro may be overkill. A simpler bundler that handles JSX transformation, module resolution, and Fast Refresh injection — the minimum viable bundler for Expo apps — would be faster and more reliable. This could be written in Rust for speed and compiled for the target SoC.

**Option C: A Rust-based bundler (SWC/OXC-derived).**
SWC (Rust-based JS/TS compiler) and OXC (Rust-based JS toolchain) are fast enough to run on mobile hardware. A bundler built on these tools would be the fastest option and would avoid the Node.js dependency entirely.

**Recommended approach:** Start with Option C (Rust-based bundler) for the transform/bundle pipeline. It's the most performant path and avoids the Node.js-on-Hermes compatibility risk. Use SWC for JSX/TS transformation and a simple module resolver for bundling. If full Metro compatibility is needed for advanced features, pursue Option A as a later enhancement.

#### TypeScript

TypeScript type-checking can run on-device via the TypeScript compiler (tsc) running on Hermes, or via a Rust-based type checker. For the MVP, type checking can be optional — syntax highlighting and JSX transformation work without it. Autocomplete can use a simplified type inference engine rather than the full TypeScript language service.

#### Package management

Developers need to install npm packages. Options:

- **On-device npm/yarn/pnpm** running on Hermes. Feasible but slow for large installs.
- **Content-addressed store integration (LLP 0067).** If a package is already in the device's shared store (because another app uses it), it's available instantly. This is a major advantage of Exposé's architecture — `npm install react-native` on a device that already has react-native installed via another app is a no-op.
- **Pre-built template projects.** For beginners, "Start a new app" provisions a project with common dependencies already resolved from the store. No install step needed.

**Recommended approach:** Use the content-addressed store as the primary package source. Fall back to npm registry fetch for packages not in the store. This makes common dependencies instant and uncommon ones still available.

### Publishing from device

The development loop ends with publishing. From Expose Studio:

1. **Build.** The bundler produces a production bundle (minified, tree-shaken).
2. **Package.** The bundle is wrapped in an .xpk package (LLP 0009) with the app's manifest.
3. **Sign.** The package is signed with the developer's Sigstore identity (LLP 0020). If the developer hasn't set up signing, the app walks them through it — sign in with GitHub or email, get a signing certificate, done.
4. **Publish.** The signed package is uploaded to the Exposé Directory, or to any URL the developer chooses. One tap.

This means a developer can go from "I have an idea" to "my app is published and installable" without ever touching a laptop.

### Templates and learning

Expose Studio ships with:

- **Starter templates.** "Hello World," "Todo App," "Counter," "API Fetch," "Navigation Example." Each is a complete, runnable project that teaches a concept.
- **Interactive tutorials.** Step-by-step guides that live alongside the editor. "Build your first app in 10 minutes" — with each step showing what to type and what to expect in the preview.
- **Example gallery.** A curated set of open-source Expo apps that can be cloned and modified. "Learn by reading and modifying real apps."
- **Documentation browser.** The Expo docs and React Native docs, accessible in a panel within the editor. Context-sensitive: when the cursor is on `<FlatList>`, the docs panel shows the FlatList documentation.

The goal is that a curious teenager with an Exposé phone and a Bluetooth keyboard can teach themselves to build apps without any external resources.

### Performance expectations

On a Snapdragon 7 Gen 4 (Nothing Phone 4a Pro):

- **Editor responsiveness.** Typing latency should be indistinguishable from the system keyboard's latency. The editor is an Expo app rendered by the compositor — it benefits from all the same performance infrastructure as any other app.
- **Bundler speed.** A small-to-medium Expo app (50-200 source files) should bundle in under 3 seconds for a full build, under 200ms for an incremental Fast Refresh. A Rust-based bundler (SWC) should achieve this easily — SWC transforms hundreds of files per second even on modest hardware.
- **Preview startup.** The preview app (a Hermes instance running the bundled code) should start in under 1 second for a typical app.
- **Memory.** The editor + bundler + preview together should stay under 500 MB of RAM. This is feasible: VS Code on desktop uses ~300-500 MB, and Expose Studio is simpler. The preview app is a standard Expo app (~50-150 MB).

On the phone screen, the total memory budget for editor + preview + system is ~3-4 GB (on an 8 GB device), which is comfortable.

In desktop mode with an external display, memory pressure increases (more windows, larger editor viewport, potentially a terminal and debugger running simultaneously), but 8-12 GB should handle a typical development session.

### Limitations (honest)

Things on-device development will not do well, at least initially:

- **Large monorepo projects.** A 10,000-file monorepo with complex build configurations is not the target. On-device development is for small-to-medium projects.
- **Native module development.** Building native Rust/C++ modules requires a toolchain (cross-compiler, linker) that is heavy. On-device native development is a stretch goal, not an MVP feature.
- **CI/CD.** Complex build pipelines with testing, linting, and deployment stages should still run on servers. On-device publishing is for simple "build and ship" workflows.
- **Collaborative editing.** Real-time multiplayer editing (like VS Code Live Share) is not in scope for v1. Git-based collaboration works fine.

## Implementation priority

On-device development is a headline feature that distinguishes Exposé from every other mobile OS. It should ship with the platform, not be added later:

**Phase 1 (pre-launch): Minimal editor + preview.**
- Code editor with syntax highlighting and basic autocomplete.
- Bundler (SWC-based) running on device.
- Live preview with Fast Refresh.
- Create new project from template.
- No git, no publishing, no debugger.
- Target: "a student can write and run their first Expo app on-device."

**Phase 2 (launch): Full editor + git + publishing.**
- Git integration (clone, commit, push, pull).
- Publish to Exposé Directory from device.
- Terminal panel.
- JavaScript console/debugger.
- Desktop-mode layout.
- Target: "a developer can build and ship a real app without a laptop."

**Phase 3 (post-launch): Advanced features.**
- Full TypeScript support (type checking, rich autocomplete).
- React DevTools integration.
- Network inspector.
- Extensions/plugins for the editor.
- Collaborative features (shared projects, code review).
- Native module development support (stretch).

## Alternatives considered

### Web-based editor (Expo Snack in Chromium)

Run Expo Snack or a similar web editor in the device's Chromium browser. This works today and requires no new development.

**Why not:** The experience is limited by browser capabilities. No filesystem access (beyond the Origin Private File System), no git, no terminal, no native performance. It's a demo, not a tool. And it requires an internet connection — the Snack editor runs server-side.

Expo Snack is a good complement (for sharing small examples, for embedding in tutorials), but not a substitute for a native editor.

### Port VS Code (code-server)

Run VS Code's server component on-device and access it via the browser. code-server exists and works on ARM64 Linux.

**Why not:** VS Code's server requires Node.js, which is heavy (~100 MB). The browser-based UI is not optimized for mobile touch input. And it's someone else's project — we'd be maintaining a fork rather than building something designed for our platform.

VS Code's *concepts* are the right model (file tree, tabs, terminal, extensions), but the implementation should be native to Exposé.

### Do nothing (require a laptop)

Accept that development requires a separate computer, as every other mobile OS does.

**Why not:** This concedes a core value of the project. If the phone is a real computer (LLP 0004, LLP 0088), it should be able to build software for itself. And practically, requiring a laptop excludes the demographics most likely to adopt a new, open mobile OS.

## Open questions

1. **Should Expose Studio support languages other than JavaScript/TypeScript?** Python, Rust, and Go are reasonable on ARM64. But the primary use case is Expo app development, and expanding to general-purpose development dilutes the focus. Initial answer: JavaScript/TypeScript only in v1. The terminal supports any language that runs on ARM64 Linux.

2. **How does on-device development interact with EAS (Expo Application Services)?** EAS Build and EAS Submit are cloud services. On-device development should integrate: "build locally for quick iteration, use EAS for production builds and submissions." The on-device bundler is for development; EAS is for release engineering.

3. **Should there be an "Expose Studio for desktop" companion?** A macOS/Windows/Linux app that provides the same editor experience, syncing projects via git. This would let developers switch seamlessly between phone and desktop. Worth considering post-launch.

4. **What about debugging on-device performance issues?** A built-in performance profiler (frame timing, JS execution time, memory usage) would be valuable for on-device development. This overlaps with the golden interactions benchmark suite (LLP 0010) — the profiler could use the same measurement infrastructure.
