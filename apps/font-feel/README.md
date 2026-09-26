# Typeface in Context

An Exact React app for judging the current Exciting Lilt and Exposure Sans
Original builds in familiar phone UI. It includes lock, home, settings, and
messages screens, plus a few small interactions.

The app references the working font outputs directly:

- `fonts/exciting-lilt/ExcitingLilt-Bold.ttf` (Lilt v6, build 0.006)
- `fonts/exposure-sans/original-05/ExposureSansOriginal05-{Regular,Medium,Semibold,Bold}.ttf` (build 0.005)

That means rebuilding the app picks up newly generated font files at those
paths without copying assets into the app. The four static sans weights avoid
browser-synthesized weight while Exact's font loader has no variable-range
descriptor API.

These are drawing candidates. The preceding Lilt v5 and Sans Original 04
remain in `fonts/exciting-lilt/versions/v5/` and
`fonts/exposure-sans/original-04/`. See the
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
