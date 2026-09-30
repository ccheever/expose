# Typeface in Context

An Exact React app for judging the current Exciting Lilt and Exposure Sans
Original builds in familiar phone UI. It includes lock, home, settings, and
messages screens, plus a few small interactions.

The app references the working font outputs directly:

- `fonts/exciting-lilt/ExcitingLilt-{Semibold,Bold}.ttf` (Lilt v10, build 0.010; Semibold for the clock and large numerals)
- `fonts/exposure-sans/original-10/ExposureSansOriginal10-{Regular,Medium,Semibold,Bold}.ttf` (build 0.010)

That means rebuilding the app picks up newly generated font files at those
paths without copying assets into the app. The four static sans weights avoid
browser-synthesized weight while Exact's font loader has no variable-range
descriptor API.

These are drawing candidates. The preceding Lilt v9 and Sans Original 09
remain in `fonts/exciting-lilt/versions/v9/` and
`fonts/exposure-sans/original-09/`, with earlier versions beside them. See the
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
