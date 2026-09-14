// GENERATED FILE — do not edit by hand.
// Emitted by packages/exact-devtools/src/scripts/generate-route-registries.ts
// from src/app/routes/** and src/app/routes.profiles.ts (LLP 0154 P3).
// Regenerate with `bun run generate:routes` at the project root.
import type { RouteModuleMap } from '@exact/router/types';
import type { RouteManifestRuntimeRowV1 } from '@exact/router/route-manifest';

import * as indexRoute from './routes/index.js';

export const appRouteModules = {
  'app/index.tsx': indexRoute,
} satisfies RouteModuleMap;

// Runtime projection of __generated/routes/app/route-manifest.generated.json (RFC 0494 R-A).
export const appRouteManifest =
[] as const satisfies readonly RouteManifestRuntimeRowV1[];

export const routeRegistryGenerationStamp = "sha256:ec345125687eb87592fd5d8cf128caf193484974ab7568d5be0f212476943351";
