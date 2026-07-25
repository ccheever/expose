# Expose Host Window

<!-- @ref LLP 0138#workstream-c-build-a-host-runnable-product-slice — the
developer-visible backend presents the same scene/input fixture as CI -->

**Status:** implemented; M5 macOS window creation, readable text, and
native-input observation passed for scenario v2; supported Linux desktop
static/viewer/machine validation passed; Ubuntu five-state operator
transcription pending

**Run:** `cargo run --locked -p expose-host -- --window`

## What it is

The host window presents the shared Rust scene graph as a CPU-rendered RGBA
frame and translates native keyboard/mouse state into `expose-input` events.
It deliberately reuses:

- `expose-scene` for surfaces, layers, and transactions;
- `expose-backend-headless` for deterministic software rasterization;
- `expose-input::InputRouter` for focus and hit testing; and
- `expose-host`'s existing moving-rectangle/status scenario.

The default `expose-host` invocation remains headless and prints the pinned
frame hashes, metrics, and semantic-tree dump used by CI.

The `--window` invocation prints the window backend's own versioned golden
hashes and metrics before entering the interactive loop. Its bounded startup
metric includes native window creation; frame/transaction metrics cover the
same eight-step scenario fixture used by the headless backend.
It also prints the semantic dump derived from the displayed scene and emits a
new dump when the visible `OK`→`ACK` semantic state changes.

## Controls

- Left/Right: move the orange rectangle.
- Click the main surface: recolor the rectangle blue.
- Click the status bar, then press Enter: change `OK` to `ACK`.
- Escape or the window close button: exit.

Text uses an original dependency-free 5×7 bitmap table. Uppercase ASCII,
digits, spaces, and basic punctuation are deterministic; lowercase ASCII folds
to uppercase and unsupported characters render as `?`.

## Run and verify

```sh
cargo test --workspace --locked
cargo run --locked -p expose-host -- --window
```

The first command verifies per-backend goldens, input-driven pixel changes,
`RGBA8` to native `0RGB` conversion, native-key mapping, and the sampled pointer
state machine without opening a window. A synthetic adapter-level causal
fixture also drives a sampled pointer event through the shared router,
application transaction, and software renderer to a changed frame hash; it
does not poll or present a native window. The second command is the attended
native window/input proof.

## Attended M5 observation — scenario v1

At `2026-07-25T02:56:20Z`, the operator observed on the M5 MacBook that:

- Left and Right moved the orange block.
- Clicking the main area changed the orange block to blue.
- Clicking the bottom surface and pressing Enter changed the bottom block
  pattern and color.

Result: **PASS** for local macOS window creation, native keyboard input,
pointer hit testing/focus, input-driven scene transactions, and presentation.

The operator did not see literal `OK` or `ACK` letters. That was expected in
scenario v1: `GlyphBlocks` drew one solid placeholder per non-whitespace
character. The transition therefore rendered as two green blocks (`OK`) to
three yellow blocks (`ACK`). This result is retained as historical v1 evidence.

## Attended M5 observation — scenario v2

Scenario v2 replaces the placeholder rasterization behind the same shared
content contract with fixed 5×7 glyphs, clips text to its layer bounds, and
keeps the semantic status label synchronized with the rendered `OK`/`ACK`
state.

At `2026-07-25T03:37:58Z`, the operator confirmed that literal `ACK` was
visible and that the interactions worked. During the same attended process,
window-only captures and direct inspection established the complete visual
sequence:

- literal `EXPOSE` and green `OK` were readable before input;
- Left/Right moved the rectangle;
- a main-surface click changed the rectangle from orange to blue; and
- a status-surface click followed by Enter changed green `OK` to yellow
  `ACK`.

Escape cleanly ended the first attended process, and a fresh scenario-v2
process reproduced the exact eight golden hashes before the observation was
recorded. Result: **PASS** for the local M5 scenario-v2 readability and native
input gate.

At `2026-07-25T03:45:45Z`, a fresh native-event replay additionally printed
the scene-derived semantic dump first with node 5 labelled `OK`, then with the
same node labelled `ACK` after the visible transition, and exited through
Escape with status 0.

## Evidence boundary

This is observed Expose-controlled pixel and native-input behavior on a host
display. It is not phone D3/D6 evidence: this path does not exercise the N-CLEAR
panel, load stock-KMI modules, or unlock
`brightness-shell-setmaster-015`.

LLP 0138 additionally requires the visible backend to run in one named,
supported Linux desktop environment. The M5 result proves local macOS behavior
only. The pre-registered candidate is Ubuntu 24.04 LTS with Xfce on X11 via a
loopback-only TigerVNC session; see `docs/host-window-linux-validation.md`.
Run `20260725T044922Z` passed its clean static gate, proved a Screen Sharing
viewer received 24 framebuffer updates, produced distinct window-only
movement/blue/ACK frames, and exited zero through Escape. The operator
confirmed seeing the Ubuntu desktop but did not transcribe the five Expose
states before teardown, so the exact Linux requirement is not yet claimed
complete. See
`docs/host-window-runs/20260725T044922Z-ubuntu-24.04/`.

The subsequent five-person-day Hermes/Fabric proof is pre-registered in
`docs/hermes-fabric-host-gate.md`. Its effort ledger already charges the
completed pin/reuse/design/review work, while dependency acquisition and builds
have not started.
