// @platform-split: native runtime entry uses the native route registry and omits browser history (LLP 0154, LLP 0318)
/**
 * Routed React native entrypoint (LLP 0154).
 *
 * The shared native host resolves /src/main.tsx to this file (mac -> native
 * -> unsuffixed). It mounts the same authored routes through the generated
 * native registry without importing browser history.
 */
import React from 'react';

import {
  RouterProvider,
  createApp,
  createFileRouter,
} from 'exact';

import { appRouteModules } from './app/routes.runtime.native.core.js';
import { appEnvironment } from './app-environment.js';

console.info(`[TypefaceInContext] build environment: ${appEnvironment.name}`);

const app = createApp({
  title: 'Typeface in Context',
  themeColor: '#10131e',
  viewport: {
    initialScale: 1,
    width: 'device-width',
    viewportFit: 'cover',
  },
  capabilities: {
    network: 'optional',
  },
});

async function bootstrap(): Promise<void> {
  const router = createFileRouter({
    modules: appRouteModules,
    appDir: 'app',
    platform: app.platform,
    initialPath: app.initialPath,
    baseUrl: 'https://exact.local',
  });

  await app.mount(<RouterProvider router={router} />);
}

void bootstrap().catch((error) => {
  console.error('[TypefaceInContext] native mount failed', error);
});
