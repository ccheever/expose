# Typeface in Context

An Exact React app for judging the current Exciting Lilt and Exposure Sans
Original builds in familiar phone UI. It includes lock, home, settings, and
messages screens, plus a few small interactions.

The app references the working font outputs directly:

- `fonts/exciting-lilt/ExcitingLilt-Bold.ttf` (build 0.004)
- `fonts/exposure-sans/original-03/ExposureSansOriginal03-{Regular,Medium,Semibold,Bold}.ttf` (build 0.003)

That means rebuilding the app picks up newly generated font files at those
paths without copying assets into the app. The four static sans weights avoid
browser-synthesized weight while Exact's font loader has no variable-range
descriptor API.

## Run

```sh
cd apps/font-feel
bun install
bun run dev
```

Open `http://localhost:8083` on this computer, or use this computer's LAN IP
at port 8083 from a phone on the same trusted network. The development server
is intentionally LAN-visible for that workflow.

## Verify

```sh
bun run typecheck
bun run build
```
