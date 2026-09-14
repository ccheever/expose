import { defineConfig } from 'vite';
import { contractVitePlugin } from '@exact/contract/vite-plugin';
import { exactVitePlugin } from '@exact/devtools';

export default defineConfig({
  // Public build-time values with this prefix are available through
  // import.meta.env in both web and native bundles.
  envPrefix: ['VITE_'],
  plugins: [
    // Compiles `.contract` modules (enforce: 'pre'). Shared Exact packages
    // (e.g. the router's Contract components) carry `.contract` sources even
    // in a React app, so the plugin belongs in every config — the same
    // posture as the main repo's React configs.
    contractVitePlugin(),
    exactVitePlugin({
      entry: '/src/main.tsx',
    }),
  ],
  resolve: {
    // The @exact packages are source-linked into an Exact checkout; dedupe
    // React so their sources resolve this app's copy instead of the
    // checkout's (two React instances break hooks).
    dedupe: ['react', 'react-dom'],
  },
  build: {
    target: 'es2022',
    sourcemap: true,
  },
  server: {
    // This specimen is meant to be judged on real phones on a trusted LAN.
    host: '0.0.0.0',
    port: 8083,
  },
});
