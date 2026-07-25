# Ubuntu 24.04 Host-Window Rejected Preflight — 20260725T041820Z

<!-- @ref LLP 0138#workstream-c-build-a-host-runnable-product-slice — this
packet records the named supported-Linux visible-backend qualification run -->

**Status:** REJECTED — post-gate checkout was dirty and the attempted viewer
received zero framebuffer updates

**Source:** `4617f828c031f8f604978df6641a7f13cf5f566c`

**Host:** Builder 1 (`expose-builder-pixel-a`), Ubuntu 24.04.4 LTS x86_64,
Xfce 4.18 on X11, TigerVNC 1.13.1

The host-window slice itself landed in `a5cd9e8`. This Ubuntu attempt
exposed a real verification-spine portability defect: the Stage0 validator
placed 398,310 bytes of JSON in one environment value, exceeding Linux's
per-string `execve(2)` limit, and the unchecked launch failure printed a false
PASS. Commit `4617f82` moved that JSON to stdin, made classifier failures
fail the gate, and added a 3.24 MB regression. This packet is from a fresh,
clean checkout of the corrected commit. A later evidence review found two more
fail-honesty defects in this preflight, so it is retained for diagnosis but
earns no supported-Linux qualification credit. The admitted rerun is
[`20260725T044922Z`](../20260725T044922Z-ubuntu-24.04/).

## Admission and static result

The checkout was detached at the exact source commit with an empty porcelain
status. `Cargo.lock` SHA-256 was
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
reported failures, but its Python imports left three untracked `__pycache__`
directories. Commit `228f4e1` suppresses bytecode writes and adds a regression
for this clean-checkout invariant. The complete output is in
[host-static.log](./host-static.log);
[identity-pre.txt](./identity-pre.txt) and
[cargo-features.txt](./cargo-features.txt) carry the frozen identities.

## Display and transport

TigerVNC display `:7` used a temporary VNCAuth credential and listened only on
IPv4 and IPv6 loopback (`127.0.0.1:5907` and `[::1]:5907`). An authenticated
SSH tunnel exposed it only as this Mac's `127.0.0.1:15907`. Apple Screen
Sharing initiated RFB connections through that tunnel, but
[tigervnc.log](./tigervnc.log) records zero framebuffer updates for the only
clean disconnect and an authentication failure for the second attempt. This
preflight therefore does not prove that a viewer displayed the transition
sequence. No VNC listener was publicly bound.

The temporary password was never recorded in this packet. It was removed from
the builder, removed from the Mac, and cleared from the clipboard at teardown.
See [vnc-session-proof.txt](./vnc-session-proof.txt),
[local-tunnel-proof.txt](./local-tunnel-proof.txt), and
[teardown.txt](./teardown.txt).

## Interactive machine evidence

The exact launch was:

```sh
env -u WAYLAND_DISPLAY DISPLAY=:7 RUST_BACKTRACE=1 \
  cargo run --locked -p expose-host -- --window
```

The process printed all eight scenario-v2 golden hashes, a complete `metrics
v1` block identifying Linux/x86_64/window/moving-rect-v2, initial semantic
label `OK`, and later semantic label `ACK`. It exited zero through Escape.
See [expose.log](./expose.log).

Very brief synthetic key/button transitions fell wholly between native-state
samples and correctly produced no change; that no-op frame is retained as
[brief-replay-noop.png](./brief-replay-noop.png). One-second held X11
transitions then proved the sampled path:

| State | SHA-256 |
|---|---|
| [Initial `EXPOSE`, orange rectangle, green `OK`](./before.png) | `b6bf149359c87dd381e526c175fd081a0fd8ca9eb09375f0e74c36810cf69ec7` |
| [Left: rectangle moved](./after-left.png) | `842825e49059859338b66f4c8f328940efa8fad48d76ff79b3a0f785509d85dd` |
| [Right: returned to initial position](./after-right.png) | `b6bf149359c87dd381e526c175fd081a0fd8ca9eb09375f0e74c36810cf69ec7` |
| [Main click: rectangle blue](./after-main-click.png) | `64ce5ca8c34b62aeee3a2e6e9bfc399195eefb60643760770332a18569a87885` |
| [Status click + Enter: blue rectangle, yellow `ACK`](./after-ack.png) | `a3f668f9b22e6446ffde940b544d7a1164e8d7b7814418afa8090909f9de15cb` |

These are window-only 640×480 captures. They contain no unrelated desktop
content. [SHA256SUMS.txt](./SHA256SUMS.txt) covers every retained machine
artifact in this packet.

## Why this preflight is rejected

The X11-local machine captures and semantic transition are useful diagnostic
evidence, but they cannot repair the dirty checkout or the zero-frame viewer
record. A fresh clean run with a proven frame-receiving viewer and operator
transcription was required; it began under
[`20260725T044922Z`](../20260725T044922Z-ubuntu-24.04/).

## Teardown

Escape ended Expose with status 0. Display `:7`, its X11 socket and lock, both
remote VNC listeners, the local SSH listener, the temporary VNC password, and
the clipboard value were all removed or cleared. The builder's ordinary
build/cache/security services were left untouched.
