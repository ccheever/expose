# Typeface in Context

An Exact React app for judging the current Exciting Lilt and Exposure Sans
Original builds in familiar phone UI. It includes lock, home, settings, and
messages screens, plus a few small interactions.

The app references the working font outputs directly:

- `fonts/exciting-lilt/ExcitingLilt-Bold.ttf` (Lilt v8, build 0.008)
- `fonts/exposure-sans/original-08/ExposureSansOriginal08-{Regular,Medium,Semibold,Bold}.ttf` (build 0.008)

That means rebuilding the app picks up newly generated font files at those
paths without copying assets into the app. The four static sans weights avoid
browser-synthesized weight while Exact's font loader has no variable-range
descriptor API.

These are drawing candidates. The preceding Lilt v7 and Sans Originals 06
and 07 remain in `fonts/exciting-lilt/versions/v7/`,
`fonts/exposure-sans/original-06/` and `fonts/exposure-sans/original-07/`. See the
[matched before/after proofs](../../fonts/pairing/README.md) for the two pairs
at the same sizes and with the same text.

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
