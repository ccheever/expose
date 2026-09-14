/**
 * Routed React entrypoint (LLP 0154).
 *
 * The app is the route files under src/app/routes/; this file is the thin
 * boot shim: it builds the file router over the GENERATED registry
 * (src/app/routes.runtime.web.ts, emitted by `bun run generate:routes`),
 * attaches browser history, and mounts the router shell.
 */
import React from 'react';

import {
  RouterProvider,
  attachBrowserHistory,
  createApp,
  createFileRouter,
} from 'exact';

import { appRouteModules } from './app/routes.runtime.web.js';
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
  attachBrowserHistory(router);

  await app.mount(<RouterProvider router={router} />);
}

void bootstrap().catch((error) => {
  console.error('[TypefaceInContext] mount failed', error);
});
