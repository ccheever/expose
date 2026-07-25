# Ubuntu 24.04 Host-Window Qualification — 20260725T051642Z

<!-- @ref LLP 0138#workstream-c-build-a-host-runnable-product-slice — this
packet records the attended named-Linux visible-backend qualification -->

**Status:** PASS

**Source:** `d2d8706331b7f6ee0b01703eaf8580d3a02179ad`

**Host:** `expo-build-450b` (installed hostname
`expose-builder-pixel-a`), Ubuntu 24.04.4 LTS x86_64, Xfce 4.18 on X11,
TigerVNC 1.13.1

This run satisfies the complete pre-registered procedure in
`docs/host-window-linux-validation.md`. It used the preferred Tailscale route
with the builder's installed SSH host key pinned, a loopback-only VNC
listener, and an authenticated local SSH forward. No phone, `adb`, `fastboot`,
boot artifact, or D6 experiment slot was involved.

## Admission and static result

The remote checkout was detached at the exact source commit with an empty
all-files porcelain status. `Cargo.lock` SHA-256 was
`54db9543493fe3fd8777ee588177769a1fc3c5fe092d797c435224f35bacb78e`.
Rust and Cargo were both 1.94.0. The dependency tree admitted minifb 0.28.0
with `x11` only and no minifb default or Wayland feature.

These commands passed:

```sh
cargo fmt --all -- --check
cargo test --workspace --locked
./dev check
```

`./dev check` reported 37 passed, three documented host/bench skips, and zero
failures. A post-gate all-files porcelain readback remained empty, and no
`__pycache__` directory existed. See [host-static.log](./host-static.log),
[git-after-static.txt](./git-after-static.txt), and
[identity-pre.txt](./identity-pre.txt).

## Display and viewer transport

TigerVNC display `:7` listened only on IPv4 and IPv6 loopback
(`127.0.0.1:5907` and `[::1]:5907`). The SSH tunnel exposed it only as this
Mac's `127.0.0.1:15907`. Apple Screen Sharing's first RFB handshake
disconnected before a framebuffer request; its authenticated retry delivered
88 framebuffer updates, 309 rectangles, and 4.17969 Mpixels. The operator
explicitly confirmed the Ubuntu desktop was visible.

The eight-character VNCAuth credential was removed from both machines and
cleared from the clipboard immediately after authentication. See
[vnc-session-proof.txt](./vnc-session-proof.txt),
[local-tunnel-proof.txt](./local-tunnel-proof.txt), and
[tigervnc.log](./tigervnc.log).

## Attended interactive result

The exact launch was:

```sh
env -u WAYLAND_DISPLAY DISPLAY=:7 RUST_BACKTRACE=1 \
  cargo run --locked -p expose-host -- --window
```

The operator first explored the controls directly and confirmed readable
initial content plus working arrow/click input. Because those inputs changed
the state before the retained ordered sequence, Expose exited zero and was
restarted once. The exploration log and window-only frame are retained as
[exploration-expose.log](./exploration-expose.log) and
[operator-exploration.png](./operator-exploration.png); they are not
substituted for the canonical sequence.

The restarted process printed all eight scenario-v2 golden hashes, a complete
`metrics v1` block identifying Linux/x86_64/window/moving-rect-v2, initial
semantic label `OK`, and later semantic label `ACK`. One-second held X11
key/button transitions exercised the sampled native-state path:

| State | SHA-256 |
|---|---|
| [Initial readable `EXPOSE`, orange rectangle, green `OK`](./before.png) | `b6bf149359c87dd381e526c175fd081a0fd8ca9eb09375f0e74c36810cf69ec7` |
| [Left: rectangle moved](./after-left.png) | `842825e49059859338b66f4c8f328940efa8fad48d76ff79b3a0f785509d85dd` |
| [Right: returned to initial position](./after-right.png) | `b6bf149359c87dd381e526c175fd081a0fd8ca9eb09375f0e74c36810cf69ec7` |
| [Main click: rectangle blue](./after-main-click.png) | `64ce5ca8c34b62aeee3a2e6e9bfc399195eefb60643760770332a18569a87885` |
| [Status click + Enter: blue rectangle, yellow `ACK`](./after-ack.png) | `a3f668f9b22e6446ffde940b544d7a1164e8d7b7814418afa8090909f9de15cb` |

The operator confirmed:

- the initial `EXPOSE`, orange block, and green `OK`;
- working arrow-key movement in both directions;
- the blue block;
- visible `ACK`; and
- that the Expose window disappeared after Escape.

The canonical process and the exploratory process both exited with status 0.
The exact conversation transcription is in
[operator-transcription.txt](./operator-transcription.txt). All images are
window-only 640×480 captures containing no unrelated desktop content.

## Teardown

The Screen Sharing client disconnected cleanly before display teardown.
Display `:7`, its X11 socket and lock, both remote VNC listeners, the local SSH
listener, the temporary VNC password, the clipboard value, and all Expose,
Xfce-session, TigerVNC, and reminder processes were absent on readback. The
exact checkout remained clean. The builder's ordinary build/cache/security
services were left untouched.

[SHA256SUMS.txt](./SHA256SUMS.txt) covers every retained evidence artifact
except this explanatory README and the manifest itself.
