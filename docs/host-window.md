# Expose Host Window

<!-- @ref LLP 0138#workstream-c-build-a-host-runnable-product-slice — the
developer-visible backend presents the same scene/input fixture as CI -->

**Status:** implemented and qualified for scenario v2 on the local M5 macOS
display and the supported Ubuntu 24.04 Xfce/X11 desktop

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
Attended run `20260725T051642Z` passed the complete pre-registered gate: clean
static checks, a frame-receiving Screen Sharing viewer, readable
`EXPOSE`/green `OK`, movement in both directions, blue, yellow `ACK`, zero
Escape exit, and complete teardown. This qualifies the named Ubuntu 24.04
Xfce/X11 environment for the LLP 0138 visible-backend requirement. See
`docs/host-window-runs/20260725T051642Z-ubuntu-24.04/`.

The bounded Hermes/Fabric proof in `docs/hermes-fabric-host-gate.md` closed
under LLP 0138's permitted Outcome 2 at 1.44 person-days. Its host/static
checkpoint is retained, the runtime round trip is deferred, and it gates only
future Expo/React Native compatibility claims. Exact commit
`fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` now supplies the public streaming
host-session/action façade. Accepted LLP 0143's credited run stopped before
Cargo at its missing admitted-launcher boundary. Separate Accepted LLP 0147
then built and started the pinned real producer offline on
`expo-build-1000`, but failed closed in automated Session A: the synthetic
Expose allowlist modeled Exact's 29-operation reconnect snapshot while the
initial Ready mount batch is exactly 30 operations. The presenter closure was
not installed and no window or attended prompt started. Its validated terminal
packet is
`docs/exact-developer-pixel-runs/20260726T120228Z-ubuntu-24.04/`.

That result is a reproducible blocker, not successful
`DeveloperPixelProof`, human-readability, native-pointer, or LLP 0143 credited
admission evidence. LLP 0147's execution slot is closed. A fresh attended
Ubuntu Exact window run requires a separately reviewed successor tranche
whose exact producer allowlist distinguishes the 30-operation initial mount
from any separately admitted 29-operation reconnect snapshot.

Accepted LLP 0148 attempted that Ready-only successor but stopped even earlier,
at independent frozen implementation review. Its reviewed table used Exact's
selection-path reference viewport `393 x 852`; the fixed external M2 caller
and candidate use `320 x 240`. No implementation commit, transfer, build,
presenter, window, or attended prompt began. The static terminal packet is
`docs/exact-developer-pixel-runs/20260726T183853Z-ubuntu-24.04/`.

Accepted LLP 0149 reached terminal Outcome 2 before presentation. Its frozen
review, offline build, exact re-attestations, and 27 self-checks passed, but
real Session A exposed a property-order mismatch at operation 12: Rust
`contract-native` emitted the increment button's `testId` first, while the
synthetic Expose fixture used the separate TypeScript encoder order and
expected `accessibilityLabel`. The runner tore down cleanly and finalized
`docs/exact-developer-pixel-runs/20260726T202050Z-ubuntu-24.04/`. No
presenter package, Xfce/TigerVNC display, Session B, tunnel, attended prompt,
native-pointer observation, or pixel claim began. A new window attempt
requires a separately reviewed Ready-only successor.

Accepted LLP 0150 corrected that property order and passed all 33 self-checks
plus fresh real Session A: `Count: 0`, Expose pointer dispatch, authenticated
`Count: 1`, renderer parity, and clean teardown. The exact presenter simulation
then passed, but the real offline install stopped before mutation when `apt`
could not enter UID 42 under the NNP unit. Failure finalization independently
exposed a validator that assumed every offline unit used `ccheever`, including
the deliberately root package-manager unit. The integrity-valid emergency
packet is
`docs/exact-developer-pixel-runs/20260727T000021Z-ubuntu-24.04/`. Package
state and all declared paths are unchanged, `dpkg --audit` is clean, and no
presenter, Session B, tunnel, attended prompt, or pixel observation began.

Active LLP 0151 now governs the bounded host correction and removes any
prospective requirement that Charlie approve machine hashes for routine
continuation. It does not convert Ubuntu host evidence into phone credit. The
schedule-driving physical result remains Exact/Expose pixels through
Expose-controlled Linux DRM/KMS on the Nothing Phone, without Android
userspace producing or compositing the credited pixels.
