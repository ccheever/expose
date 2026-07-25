# Expose Host Window — Ubuntu 24.04 Validation

<!-- @ref LLP 0138#workstream-c-build-a-host-runnable-product-slice — the
visible backend must run in one named supported Linux desktop environment -->

**Status:** run `20260725T044922Z` clean static, viewer transport, and
interactive machine paths passed; operator confirmed the Ubuntu desktop but
did not transcribe the five Expose states; overall PASS not yet claimed

**Evidence:** `docs/host-window-runs/20260725T044922Z-ubuntu-24.04/`

Rejected preflight: `docs/host-window-runs/20260725T041820Z-ubuntu-24.04/`

**Candidate environment to qualify:** Ubuntu 24.04 LTS (`x86_64`), an Xfce
desktop session on X11 provided by TigerVNC, viewed through a loopback-only SSH
tunnel.

This is a host-only product-slice run. It uses no phone, `adb`, `fastboot`,
boot image, kernel module, or D6 experiment slot.

## Admission

All of these must be true before starting:

1. The host-window implementation is committed, and the source commit is
   available to the validation host.
2. The validation checkout is clean and exactly matches that commit.
3. `Cargo.lock` is present and `cargo ... --locked` succeeds.
4. The selected host reports Ubuntu `24.04`; adjacent Ubuntu releases do not
   satisfy this gate.
5. Xfce, TigerVNC, and any missing packages are already provisioned or their
   installation has separate operator approval.
6. The selected VNC display and TCP port are unused.
7. TigerVNC is configured to listen on loopback only; access is through an SSH
   tunnel, never a publicly bound VNC listener.
8. An operator is present to observe the rendered window and input behavior.
9. The X11 runtime resolves `libX11.so.6` and `libXcursor.so.1`; the Rust
   dependency is built with X11 only, so a Wayland session is not substituted.

If any condition is false, record `NOT_RUN` with the missing prerequisite. Do
not weaken or silently substitute the environment.

## Frozen identities

Capture before launching:

```text
source_commit=
git_status_porcelain=
cargo_lock_sha256=
rustc_version_verbose=
cargo_version=
os_release=
uname=
architecture=
desktop=Xfce
session_type=x11
display_server=TigerVNC
display_number=
loopback_listener=
minifb_version=0.28.0
minifb_features=x11
libX11_so6=
libXcursor_so1=
```

`git_status_porcelain` must be empty. Record exact package/runtime versions
from the host rather than predicting them in this document.

## Host/static gate

From the clean checkout:

```sh
cargo fmt --all -- --check
cargo test --workspace --locked
./dev check
```

All mandatory checks must pass. Documented host-inapplicable skips may remain,
but new failures or skips stop the run.

## Interactive proof

Launch inside the Xfce/TigerVNC session:

```sh
env -u WAYLAND_DISPLAY DISPLAY=:<allocated-display> \
  cargo run --locked -p expose-host -- --window
```

Record the eight `moving-rect` scenario-v2 hashes and the complete `metrics v1`
identity block. Retain the initial semantic dump and the updated dump emitted
after `ACK`. Then observe, in order:

1. Literal `EXPOSE` and green `OK` are readable.
2. Left and Right move the orange rectangle.
3. Clicking the main surface changes the rectangle to blue.
4. Clicking the bottom surface and pressing Enter changes `OK` to yellow
   `ACK`.
5. Escape exits the process successfully.

Capture a window-only image before input and after `ACK`, plus an operator
transcription. Avoid whole-desktop captures that could include unrelated
private information.

## Proof and disproof

**PASS** requires the exact admitted environment, clean identities, all
host/static gates, all five attended observations, successful Escape exit, and
complete evidence.

**FAIL** is any incorrect or unreadable pixel state, dropped/misrouted input,
hash disagreement, crash, nonzero exit, public listener, identity drift, or
incomplete evidence.

`PASS` qualifies this exact Linux desktop environment for the LLP 0138 visible
backend requirement. It is still host-only engineering evidence and earns no
phone D3/D6 credit.

## Teardown

Stop the Expose process, Xfce session, and TigerVNC display. Verify that the
allocated VNC listener and related processes are gone. Record teardown output
with the run evidence.
