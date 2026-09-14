// GENERATED FILE — do not edit by hand.
// Emitted by packages/exact-devtools/src/scripts/generate-route-registries.ts
// from src/app/routes/** and src/app/routes.profiles.ts (LLP 0154 P3).
// Regenerate with `bun run generate:routes` at the project root.
import type { RouteManifestOwnerIndexRowV1 } from '@exact/router/route-manifest';

// @system @ref LLP 0444 D0/D2 / RFC 0494 §4.1 — lazy ownership
// projection. Native delivery loads this module off the boot graph.
export const appRouteOwnerIndex =
[
  {
    "pattern": "/",
    "routeId": "app/index.tsx",
    "owner": {
      "kind": "core"
    }
  }
] as const satisfies readonly RouteManifestOwnerIndexRowV1[];

export const routeRegistryGenerationStamp = "sha256:ec345125687eb87592fd5d8cf128caf193484974ab7568d5be0f212476943351";
