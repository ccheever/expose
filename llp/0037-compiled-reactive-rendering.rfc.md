# LLP 0037: Compiled Reactive Rendering

**Type:** RFC
**Status:** Draft
**Systems:** Exact, Runtime
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Related:** LLP 0002, LLP 0004, LLP 0007, LLP 0008, LLP 0010, LLP 0031

> **Note:** This RFC primarily concerns the **Exact** layout engine / renderer, not the Expose OS itself. The ideas here would benefit Expo apps on all platforms, but Expose's ownership of the full stack (framework + compositor + OS) makes it the natural place to prototype and validate them. If this direction proves out, the gains propagate upstream to Expo on Android and iOS.

## Summary

React Native's rendering pipeline does a lot of work at runtime that could be done at build time. This RFC proposes compiling React component trees into **direct scene-graph update instructions**, bypassing much of the runtime reconciliation, shadow tree construction, and layout evaluation that currently happens on every render.

The core observation: most UI is structurally static. A `<View>` with a `<Text>` inside a `<ScrollView>` always produces the same tree shape. What changes between renders is property values (text content, colors, dimensions), not tree structure. A compiler can exploit this by emitting code that patches only the values that changed, directly against the scene graph, without diffing trees at runtime.

## Motivation

### Where time goes today

On a typical React Native render cycle for a moderately complex screen:

1. **React reconciliation** (~1-3ms): Walk the virtual tree, diff old vs new, compute minimal update set
2. **Shadow tree construction** (~0.5-1ms): Create/update native shadow nodes for each changed React element
3. **Yoga/Exact layout** (~0.5-2ms): Compute positions and sizes for affected subtrees
4. **Native tree commit** (~0.5-1ms): Apply changes to the actual native view tree
5. **Scene graph update** (~0.2-0.5ms): Translate native views into compositor scene graph nodes

Total: 3-8ms of CPU work per render, on the JS thread. At 120Hz, the frame budget is 8.3ms. A complex render can consume the entire budget before the GPU even starts.

### What a compiler could eliminate

Steps 1, 2, and parts of 3 are substantially redundant for structurally static UI. The compiler knows at build time:

- **Tree shape:** Which components produce which scene graph nodes, and in what hierarchy.
- **Static properties:** Background colors, font sizes, padding values, border radii that are literals in source code.
- **Dynamic bindings:** Which properties depend on state or props, and exactly which scene graph node fields they affect.
- **Layout constraints:** Which layout properties are fixed and which are data-dependent.

With this knowledge, the compiler can emit code that, on a state change, directly writes the new values to the affected scene graph nodes. No tree diff. No shadow tree. No layout recomputation for unchanged subtrees.

### Why this is an Exact idea, not just an Expose idea

This compilation strategy works best when you control the layout engine and the rendering target. Exact is the layout engine; the Expose scene graph protocol (LLP 0007) is the rendering target. The compiler needs to understand both.

But the benefits apply everywhere Exact runs. An Expo app on stock Android or iOS could use compiled rendering against their respective native view trees. The compilation target changes; the source analysis is the same.

Expose is the right place to prototype because:
- No legacy native view tree to maintain compatibility with
- Scene graph protocol is simple and stable (8 node types per LLP 0007)
- Unified renderer means fewer abstraction layers to compile through
- Performance measurement infrastructure (LLP 0010) is built for exactly this kind of A/B comparison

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

### Layout optimization

For structurally static subtrees with fixed dimensions, the compiler can **evaluate layout at build time** and emit pre-computed positions. This eliminates Yoga/Exact layout for those subtrees entirely.

For subtrees where layout depends on runtime data (text content determining width, dynamic flex proportions), the compiler emits a minimal layout re-evaluation that only runs the affected constraints, not the full subtree.

### Incremental adoption

This is not an all-or-nothing rewrite. The compiler can operate per-component:

1. **Phase 1 — Analysis only.** The compiler analyzes components and reports classification (fully static / data-dynamic / structurally dynamic) and estimated savings. No code generation. Developers see a report: "72% of your component tree is structurally static."

2. **Phase 2 — Opt-in compilation.** Developers annotate components with `"use compiled"` (similar to `"use client"` / `"use server"` in React Server Components). Annotated components use compiled rendering; others use the standard path.

3. **Phase 3 — Default-on.** The compiler runs on all components. Structurally dynamic components fall back automatically. Developers can opt out with `"use runtime"` if the compiler misclassifies something.

### What changes in React semantics

Compiled rendering imposes constraints:

- **No side effects during render.** The compiler assumes render functions are pure. (This is already a React rule, but compiled rendering would actually enforce it.)
- **No reading from refs during render.** Refs are mutable; the compiler can't track them statically.
- **Hooks are preserved.** `useState`, `useEffect`, `useMemo`, `useCallback` work normally. The compiler only optimizes the JSX return path, not the hook execution.
- **Context works.** Context consumers are treated as dynamic bindings. When context changes, the compiler emits a patch for all nodes that read from it.
- **Suspense works.** Suspense boundaries are structurally dynamic (they switch between fallback and content), so they fall back to runtime reconciliation.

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

Based on profiling typical Expo apps:

| Metric | Current | With compiled rendering |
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

1. **How much of a typical Expo app is structurally static?** Need to measure across a corpus of real apps. The hypothesis is >60%, but this is unvalidated.
2. **What's the right compilation target?** Directly to scene graph protocol? To an intermediate "compiled fiber" that plugs into the existing reconciler? The former is faster; the latter is more compatible.
3. **How does this interact with React Server Components?** RSC already moves work off the client. Does compiled rendering compose with it, or are they redundant?
4. **Is Hermes bytecode the right level for the compiler output?** Or should the compiler emit JS source that Hermes then compiles? The former avoids a compilation step; the latter is more debuggable.
5. **How does animation interact with compiled rendering?** If compositor-native motion (LLP 0008) is driving an animation on a node, and the app re-renders that node's props, who wins?

## Next steps

1. Build the analysis tool (Phase 1). Run it against Expo's example apps and a few production Expo apps to measure structural staticness.
2. Profile the current rendering pipeline on Expose to establish baseline measurements for the golden interactions (LLP 0010).
3. Prototype compiled rendering for a single simple component (e.g., a static card) and measure the difference.
4. If results are promising, write a detailed spec for the compilation transform.
