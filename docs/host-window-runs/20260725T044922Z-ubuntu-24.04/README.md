# Ubuntu 24.04 Host-Window Run — 20260725T044922Z

<!-- @ref LLP 0138#workstream-c-build-a-host-runnable-product-slice — this
packet records the named supported-Linux visible-backend qualification run -->

**Status:** static, viewer transport, and interactive machine path passed;
operator confirmed the Ubuntu desktop was visible but did not transcribe the
five-state Expose sequence; overall PASS is pending

**Source:** `228f4e1c0baa92cfa30239bcb0c8667eed4295d0`

**Host:** Builder 1 (`expose-builder-pixel-a`), Ubuntu 24.04.4 LTS x86_64,
Xfce 4.18 on X11, TigerVNC 1.13.1

This is the admitted rerun after
[`20260725T041820Z`](../20260725T041820Z-ubuntu-24.04/) exposed two
fail-honesty defects. The Stage0 validator first exceeded Linux's per-string
`execve(2)` limit and falsely printed PASS; `4617f82` moved its 398,310-byte
JSON result to stdin and added a 3.24 MB regression. The first machine
preflight then left three untracked Python bytecode-cache directories and its
VNC log proved that the attempted viewer received zero framebuffer updates;
`228f4e1` suppresses bytecode writes and tests that invariant. Neither
preflight is credited as the supported-Linux qualification.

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
failures. A post-gate all-files porcelain readback remained empty, and no
`__pycache__` directory existed. See [host-static.log](./host-static.log),
[git-after-static.txt](./git-after-static.txt), and
[identity-pre.txt](./identity-pre.txt).

## Display and viewer transport

TigerVNC display `:7` listened only on IPv4 and IPv6 loopback
(`127.0.0.1:5907` and `[::1]:5907`). An authenticated SSH tunnel exposed it
only as this Mac's `127.0.0.1:15907`. Apple Screen Sharing connected through
that tunnel, and the operator confirmed seeing the Linux desktop.

The server's transport log independently records 24 framebuffer updates,
96 rectangles, and 2.10067 Mpixels delivered to that viewer. This closes the
zero-frame defect in the rejected preflight. The eight-character VNCAuth
credential was removed from both machines and cleared from the clipboard as
soon as the viewer connected. See
[vnc-session-proof.txt](./vnc-session-proof.txt),
[tigervnc.log](./tigervnc.log), and
[local-teardown.txt](./local-teardown.txt).

## Interactive machine evidence

The exact launch was:

```sh
env -u WAYLAND_DISPLAY DISPLAY=:7 RUST_BACKTRACE=1 \
  cargo run --locked -p expose-host -- --window
```

The process printed all eight scenario-v2 golden hashes, a complete `metrics
v1` block identifying Linux/x86_64/window/moving-rect-v2, initial semantic
label `OK`, and later semantic label `ACK`. One-second held X11 key/button
transitions exercised the sampled native-state path while the viewer was
connected:

| State | SHA-256 |
|---|---|
| [Initial `EXPOSE`, orange rectangle, green `OK`](./before.png) | `b6bf149359c87dd381e526c175fd081a0fd8ca9eb09375f0e74c36810cf69ec7` |
| [Left: rectangle moved](./after-left.png) | `842825e49059859338b66f4c8f328940efa8fad48d76ff79b3a0f785509d85dd` |
| [Right: returned to initial position](./after-right.png) | `b6bf149359c87dd381e526c175fd081a0fd8ca9eb09375f0e74c36810cf69ec7` |
| [Main click: rectangle blue](./after-main-click.png) | `64ce5ca8c34b62aeee3a2e6e9bfc399195eefb60643760770332a18569a87885` |
| [Status click + Enter: blue rectangle, yellow `ACK`](./after-ack.png) | `a3f668f9b22e6446ffde940b544d7a1164e8d7b7814418afa8090909f9de15cb` |

These are window-only 640×480 captures with no unrelated desktop content.
[SHA256SUMS.txt](./SHA256SUMS.txt) covers every retained evidence artifact
except this explanatory README and the manifest itself.

## Remaining attended condition

The operator said, “the screen sharing is now active and i see the linux
desktop (ubuntu i think).” No response arrived to the subsequent request to
confirm readable `EXPOSE`/green `OK`, left movement, right return, blue, and
yellow `ACK`. The viewer and machine evidence are therefore PASS, but this
packet does not invent the missing five-state transcription or claim the
runbook's overall PASS. A fresh attended run with an operator response is the
only remaining qualification step. Under the current runbook, that run repeats
the static gate; no post-hoc carry-forward exception is assumed.

## Teardown

Escape ended Expose with status 0. Display `:7`, its X11 socket and lock, both
remote VNC listeners, the local SSH listener, the temporary VNC password, and
the clipboard value were all removed or cleared. The exact checkout remained
clean. A post-teardown readback found no Expose, Xfce-session, or display-`:7`
TigerVNC process. The builder's ordinary build/cache/security services were
left untouched.
