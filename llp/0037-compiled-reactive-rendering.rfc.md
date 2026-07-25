# LLP 0037: Compiled Reactive Rendering

**Type:** RFC
**Status:** Draft
**Systems:** Exact, Runtime
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-07-25 (direction reconciliation; React/Fabric research retained)
**Related:** LLP 0002, LLP 0004, LLP 0007, LLP 0008, LLP 0010, LLP 0031, LLP 0051, LLP 0052, LLP 0057, LLP 0141, LLP 0144

> **2026-07-25 direction note:** LLP 0141 supersedes this RFC's April
> framework model. Exact is Expose's primary application framework and runtime,
> not merely a layout engine, renderer, or Yoga replacement. A current primary
> compiler investigation would target Exact's kernel protocol and its Contract
> or framework-adapter producers. The React Native/Fabric/Hermes formulation
> retained below is historical research for the conditional Expo compatibility
> tier; it is not a core Expose/Exact release prerequisite. Exact Native
> system-UI placement, containment, recovery, and motion remain non-operative
> proposals in Draft LLP 0144.

## Summary

Structurally static UI leaves work that a compiler may be able to move out of
the runtime path. This RFC preserves an April React Native formulation of that
idea; under LLP 0141, a primary implementation would lower Exact Contract or
framework-adapter producers through Exact's kernel protocol, while the
React/Fabric formulation is conditional compatibility-tier research.

The core observation: most UI is structurally static. A `<View>` with a `<Text>` inside a `<ScrollView>` always produces the same tree shape. What changes between renders is property values (text content, colors, dimensions), not tree structure. A compiler can exploit this by emitting code that patches only the values that changed, directly against the scene graph, without diffing trees at runtime.

## Motivation

### Where time goes today

On a typical React Native render cycle for a moderately complex screen (estimated; actual measurements pending):

1. **React reconciliation** (~1-3ms): Walk the virtual tree, diff old vs new, compute minimal update set
2. **Shadow tree construction** (~0.5-1ms): Create/update native shadow nodes for each changed React element
3. **Yoga layout** (~0.5-2ms): Compute positions and sizes for affected
   subtrees in this historical React Native baseline
4. **Native tree commit** (~0.5-1ms): Apply changes to the actual native view tree
5. **Scene graph update** (~0.2-0.5ms): Translate native views into compositor scene graph nodes

These historical estimates suggest 3-8ms of CPU work per render on the JS
thread. At 120Hz, the frame budget is 8.3ms. A complex render can consume the
entire budget before the GPU even starts. Current primary validation must use
representative Exact apps; an Expo corpus is relevant only to a conditional
compatibility-tier experiment (see Phase 1 in Next Steps).

### What a compiler could eliminate

Steps 1, 2, and parts of 3 are substantially redundant for structurally static UI. The compiler knows at build time:

- **Tree shape:** Which components produce which scene graph nodes, and in what hierarchy.
- **Static properties:** Background colors, font sizes, padding values, border radii that are literals in source code.
- **Dynamic bindings:** Which properties depend on state or props, and exactly which scene graph node fields they affect.
- **Layout constraints:** Which layout properties are fixed and which are data-dependent.

With this knowledge, the compiler can emit code that, on a state change, directly writes the new values to the affected scene graph nodes. No tree diff. No shadow tree. No layout recomputation for unchanged subtrees.

### Why this is an Exact idea, not just an Expose idea

This compilation strategy works best when the framework/runtime, layout
semantics, and rendering target can be designed together. Exact is the full
application framework and runtime; a primary implementation would lower
Exact's Contract or framework-adapter producers through its kernel protocol
to a supported Expose renderer host. It must not model Exact as only the
layout stage of a React Native pipeline.

The underlying staticness ideas may also benefit the conditional Expo tier or
other platforms, but each target would need separate semantic and performance
evidence. An Expo compatibility experiment does not define the primary Exact
architecture.

Expose is the right place to prototype because:
- No legacy native view tree to maintain compatibility with
- Scene graph protocol is simple and stable (8 node types per LLP 0007)
- Unified renderer means fewer abstraction layers to compile through
- Performance measurement infrastructure (LLP 0010) is built for exactly this kind of A/B comparison

### Relationship to LLP 0031 (Scene-Graph-Native Runtime)

LLP 0031 proposes retained-mode native primitives for performance-critical hot paths — feeds, keyboards, text editing. This RFC proposes compiling away the React reconciler for more of the general case. They are complementary layers, not alternatives, but the ordering matters:

- **LLP 0031 / LLP 0051 / LLP 0052 / LLP 0057** attack the highest-value phone hot paths directly through public primitives and runtime fast paths. These should land first because they move perceived speed most.
- **LLP 0037 (this RFC)** is only worth pursuing if measurements still show the general render/commit path dominating after those hot-path wins are in place.

The expected outcome, if the benchmark case holds, is that compiled rendering handles ordinary structurally static UI cheaply while native primitives continue to own the extreme hot paths (infinite scroll, live text editing, high-value navigation/sheet flows) where even compiled JS is not enough.

## Design

### Compilation model

The compiler operates as a build-time transform (Babel plugin, SWC plugin, or standalone pass over bundled output). It analyzes each component and classifies it:

**Fully static components** produce a fixed scene graph fragment. The compiler emits a function that constructs the fragment once and returns a handle. Re-renders are no-ops.

```
// Source
function Logo() {
  return (
    <View style={{ width: 48, height: 48, borderRadius: 24 }}>
      <Image source={logoAsset} style={{ width: 48, height: 48 }} />
    </View>
  );
}

// Compiled (conceptual)
function Logo_compiled(target: SceneGraphSlot) {
  // Executed once. Never re-executed.
  target.emitClip({ bounds: [0, 0, 48, 48], cornerRadius: 24 });
  target.emitImage({ bounds: [0, 0, 48, 48], textureId: logoAsset.id });
}
```

**Structurally static, data-dynamic components** always produce the same tree shape but with varying property values. The compiler emits a creation function and a lightweight patch function that writes only changed values.

```
// Source
function UserBadge({ name, color }) {
  return (
    <View style={{ padding: 8, backgroundColor: color, borderRadius: 12 }}>
      <Text style={{ fontSize: 14 }}>{name}</Text>
    </View>
  );
}

// Compiled (conceptual)
function UserBadge_create(target: SceneGraphSlot, props) {
  const clip = target.emitClip({ bounds: [0, 0, 0, 0], cornerRadius: 12 });
  const rect = clip.emitSolidRect({ color: props.color });
  const text = clip.emitTextRun({ fontSize: 14, content: props.name });
  return { clip, rect, text };
}

function UserBadge_patch(handles, prevProps, nextProps) {
  if (prevProps.color !== nextProps.color) {
    handles.rect.setColor(nextProps.color);
  }
  if (prevProps.name !== nextProps.name) {
    handles.text.setContent(nextProps.name);
  }
  // Layout re-run only if name changed (text width may differ)
}
```

**Structurally dynamic components** (conditional rendering, variable-length lists, portals) fall back to runtime reconciliation. The compiler wraps them in a boundary that uses the standard React reconciler for that subtree.

```
// Source — dynamic structure, falls back to runtime
function Feed({ items }) {
  return (
    <ScrollView>
      {items.map(item => (
        <FeedItem key={item.id} item={item} />
      ))}
    </ScrollView>
  );
}
```

The key insight: even in apps with complex logic, the majority of the component tree by node count is structurally static. Conditional rendering and lists are relatively few nodes; the dozens of `<View>`, `<Text>`, `<Image>` nodes inside each list item are structurally fixed.

### List rendering

Lists are the most performance-critical pattern in mobile apps and the core of the "long-list scroll" golden interaction (LLP 0010). The list container itself is structurally dynamic (`items.map(...)` produces a variable number of children), so it falls back to runtime reconciliation. But each list **item** is typically structurally static or data-dynamic — and that's where the win is.

The compiler handles this with a "compiled item inside a runtime list" pattern:

```
// Source
function FeedItem({ post }) {
  return (
    <View style={styles.card}>
      <Image source={{ uri: post.avatar }} style={styles.avatar} />
      <View style={styles.content}>
        <Text style={styles.name}>{post.author}</Text>
        <Text style={styles.body}>{post.text}</Text>
      </View>
    </View>
  );
}

// FeedItem compiles to create/patch — structurally static, data-dynamic.
// The list container uses runtime reconciliation for add/remove/reorder,
// but each item's internal rendering uses compiled patches.
function Feed({ items }) {
  return (
    <FlatList
      data={items}
      renderItem={({ item }) => <FeedItem post={item} />}
    />
  );
}
```

The list virtualization layer (FlatList / recycler) handles mounting, unmounting, and recycling item components at runtime. Two cases arise:

- **Same-item update** (e.g., a like count changes on a visible item): Only the changed props trigger scene graph writes. Most branches in the patch function are skipped. Very cheap.
- **Recycling** (scroll brings a new item into view, reusing a component instance): All props differ, so the patch function runs every branch. This is more work than a same-item update, but still O(props) scene graph writes rather than O(tree nodes) reconciliation — no tree diffing, no shadow tree updates, no intermediate allocations.

This is the highest-value case for compiled rendering. A feed with 50 visible items means 50 compiled patch calls per scroll frame instead of 50 reconciliation walks. The list container's reconciliation cost (managing which items are mounted) is O(visible items changed), which is typically 1-3 per frame during scroll.

### Layout optimization

For subtrees where layout depends on runtime data (text content determining width, dynamic flex proportions), the compiler emits a minimal layout re-evaluation that only runs the affected constraints, not the full subtree. If only a `TextRun`'s content changed, only that node and its ancestors need relayout — siblings with fixed or independent constraints are skipped.

### Incremental adoption

This is not an all-or-nothing rewrite. The compiler can operate per-component:

1. **Phase 1 — Analysis only.** The compiler analyzes components and reports classification (fully static / data-dynamic / structurally dynamic) and estimated savings. No code generation. Developers see a report: "72% of your component tree is structurally static."

2. **Phase 2 — Opt-in compilation.** Developers annotate components with `"use compiled"` (similar to `"use client"` / `"use server"` in React Server Components). Annotated components use compiled rendering; others use the standard path.

3. **Phase 3 — Benchmark-gated expansion.** Expand beyond opt-in only if real-app traces show clear wins after LLP 0031 / LLP 0051 / LLP 0052 / LLP 0057 work has already landed. Developers can still opt out with `"use runtime"` if the compiler misclassifies something.

### What changes in React semantics

Compiled rendering imposes constraints:

- **No side effects during render.** The compiler assumes render functions are pure. (This is already a React rule, but compiled rendering would actually enforce it.) If the compiler detects a potential side effect (external function call, mutation of non-local state), it falls back to runtime reconciliation for that component and emits a build warning. Silent miscompilation is not acceptable — the compiler must be conservative and fall back rather than risk wrong output.
- **No reading from refs during render.** Refs are mutable; the compiler can't track them statically. A component that reads `ref.current` during render is classified as structurally dynamic and falls back to runtime.
- **Hooks are preserved.** `useState`, `useEffect`, `useMemo`, `useCallback` work normally. The compiler only optimizes the JSX return path, not the hook execution.
- **Context works.** Context consumers are treated as dynamic bindings. When context changes, the compiler emits a patch for all nodes that read from it.
- **Suspense works.** Suspense boundaries are structurally dynamic (they switch between fallback and content), so they fall back to runtime reconciliation.

### Animation ownership

When the compositor is driving an animation on a scene graph node via compositor-native motion (LLP 0008) — e.g., a spring transition on a node's opacity or transform — the compositor owns those properties. If the app simultaneously re-renders and the compiled patch tries to write to the same property, there's a conflict.

The rule: **properties under active compositor animation are locked.** Compiled patches that target a locked property are buffered into a pending slot (one slot per animated property — only the most recent value is kept). When the animation completes, the compositor applies the pending value and releases the lock. This ensures animations are never interrupted by stale app-side values, while the app's intended final state is still respected.

This constraint applies equally to the runtime reconciler fallback path — it's a scene graph protocol rule, not a compilation-specific concern. But it's especially important for compiled rendering because the patch function runs unconditionally on prop change; there's no opportunity for app-level logic to check "is this property currently animating?" The lock must be enforced at the scene graph handle layer.

### Scene graph protocol fit

The Expose scene graph protocol (LLP 0007) has 8 node types: `SolidRect`, `Image`, `TextRun`, `Shadow`, `Blur`, `Clip`, `Transform`, `Opacity`. These map cleanly to what a compiler would emit:

- `<View style={{backgroundColor}}>`  →  `SolidRect + Clip`
- `<Image source={...}>`  →  `Image`
- `<Text>`  →  `TextRun`
- `<View style={{transform}}>`  →  `Transform`
- `<View style={{opacity}}>`  →  `Opacity`
- `<View style={{shadowRadius}}>`  →  `Shadow`

The mapping is mechanical and stable. A compiler targeting this protocol would be significantly simpler than one targeting React Native's current native view tree (which has dozens of view types with platform-specific behavior).

## Estimated impact

Historical conditional-tier estimates based on typical Expo app profiles; a
primary Exact investigation needs its own Phase 1 measurements:

| Metric | Current (est.) | With compiled rendering (est.) |
|--------|---------|------------------------|
| JS-side render time (typical screen) | 3-8ms | 0.5-2ms |
| Layout evaluation | Full subtree | Only dynamic-data nodes |
| Memory (per component instance) | Fiber node + shadow node + native node | Scene graph handle only |
| Cold start (JS init) | Parse + eval + first render | Parse + eval + compiled emit |

The biggest win is not the steady-state frame time (which is already okay for simple screens) but the **worst-case frame time** — complex screens with many nodes, or screens rendering during GC pressure. Compiled rendering turns O(tree-size) reconciliation into O(changed-props) patching.

## Risks

**Compiler complexity.** Analyzing arbitrary JavaScript/TypeScript for structural staticness is hard. Edge cases (computed property keys, spread props, higher-order components, render props) require careful handling. An incomplete compiler that misclassifies components would produce incorrect rendering.

*Mitigation:* Start with analysis-only (Phase 1) to validate classification accuracy against real apps. Be conservative — fall back to runtime for anything uncertain.

**Divergence from React semantics.** If compiled rendering behaves differently from standard React in any edge case, developers will hit confusing bugs.

*Mitigation:* Extensive test suite comparing compiled vs runtime output for the same inputs. The fallback path (standard reconciliation) is always available.

**Maintenance burden.** Two rendering paths means two things to maintain, test, and debug.

*Mitigation:* The fallback path is the existing one. Compiled rendering generates code that uses the same scene graph API. The compiler is the new surface area, not a new renderer.

**React evolution.** If React's reconciliation model changes significantly (e.g., React Forget, React Compiler), the compilation strategy may need reworking.

*Mitigation:* React Compiler and this proposal are complementary — React Compiler optimizes memoization and re-render avoidance; compiled rendering optimizes what happens when a re-render does occur. But compatibility needs active monitoring.

## Open questions

1. **How much UI is structurally static?** Measure representative Exact
   Contract and framework-adapter apps first. If the Expo tier is activated,
   measure a separate real-app corpus for that path. The historical hypothesis
   was >60%, but it is unvalidated.
2. **What's the right compilation target?** Directly to scene graph protocol? To an intermediate "compiled fiber" that plugs into the existing reconciler? The former is faster; the latter is more compatible.
3. **How does this interact with React Server Components?** RSC already moves work off the client. Does compiled rendering compose with it, or are they redundant?
4. **Is Hermes bytecode the right level for the compiler output?** Or should the compiler emit JS source that Hermes then compiles? The former avoids a compilation step; the latter is more debuggable.
5. **How much does React Compiler reduce the addressable surface?** If React Compiler already eliminates 80% of unnecessary re-renders, the remaining renders that compiled rendering optimizes are fewer. The combined savings need measurement.
6. **Where is the boundary between this RFC and LLP 0031?** For workloads like infinite scroll, does compiled rendering make native primitives (LLP 0031) unnecessary, or does compiled rendering hit a ceiling that only native primitives can break through? The answer likely depends on the workload — measure both approaches against the golden interactions.
7. **Where do scene graph handles live?** The `_create` functions return handle objects (`{ clip, rect, text }`) that `_patch` functions reference later. Where are these stored between renders? Options include component closures, a WeakMap keyed on component instance, or a parallel native data structure. This interacts with Hermes GC — if handles are JS objects wrapping native pointers, they need ref-counting or prevent-GC semantics. If they're pure JS, they're subject to GC tracing overhead. The choice affects both memory and per-frame cost.

## Future extensions

**Build-time layout evaluation.** For structurally static subtrees with fully fixed dimensions (explicit width/height, no text content, no flex), the compiler could theoretically evaluate layout at build time and emit pre-computed positions. This would eliminate runtime layout for those subtrees entirely. However, layout depends on viewport dimensions, dynamic type settings, and orientation — all unknown at build time. This is speculative and may only apply to a narrow set of components (icons, fixed-size containers). Investigate feasibility after the core create/patch compilation is proven.

## Next steps

1. Build the analysis tool (Phase 1). Run it first against representative Exact
   Contract and framework-adapter applications; add an Expo corpus only for an
   activated compatibility-tier investigation.
2. Profile the primary Exact rendering pipeline on Expose to establish
   baseline measurements for the golden interactions (LLP 0010).
3. Prototype compiled rendering for a single simple component (e.g., a static card) and measure the difference.
4. If results are promising, write a detailed spec for the compilation transform.
