# 20260504T002714Z P-MUSTANG USB Evidence Comparator

Lane: `P-MUSTANG`
Attention: unattended
Status: complete
Classification: host-side evidence tooling / no phone run

## Purpose

Add a read-only comparator for future Pixel USB evidence bundles so a
P-GREEN MAX77759 result can be compared against P-MUSTANG 017 before any
Porcelain replication is assigned. This supports the controlled-replication
gate without touching the phone.

## Artifact

- Script: `scripts/compare-pixel-usb-evidence-signals.sh`
- Behavior: accepts two durable bundle roots or `aconfig/` directories,
  auto-detects `*-marker-done.txt` prefixes unless overridden, extracts the
  017 USB signal set, and prints a baseline/candidate diff plus a short
  interpretation.
- Intended baseline:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z`
  with prefix `expose-pixel-d4-017`.
- Intended candidate: a future P-GREEN or board-approved P-MUSTANG
  MAX77759/non-role-ladder evidence bundle.

## Verification

- `bash -n scripts/compare-pixel-usb-evidence-signals.sh`
- `git diff --check -- scripts/compare-pixel-usb-evidence-signals.sh`
- Synthetic fixture test: baseline reproduced the 017 root-hubs/no-downstream
  split; candidate added `[host]`, `[source]`, downstream `1-1`, HID, input,
  and `usb_comm capable true`; the script reported
  `PROOF_D4_KEYBOARD_CANDIDATE` for the candidate and warned not to claim D6
  until shell and persistence are proven.
- Real evidence test on `build-machine`:

```sh
ssh build-machine '
  tmp=$(mktemp /tmp/compare-pixel-usb.XXXXXX.sh)
  cat > "$tmp"
  chmod +x "$tmp"
  "$tmp" \
    --baseline-prefix expose-pixel-d4-017 \
    --candidate-prefix expose-pixel-d4-017 \
    /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z \
    /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z
  rc=$?
  rm -f "$tmp"
  exit $rc
' < scripts/compare-pixel-usb-evidence-signals.sh
```

The real evidence comparison returned the same verdict on both sides:
`SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW`, with no downstream, HID, input, or
`usb_comm_true` signal.

## Result

The comparator makes the future P-GREEN-to-P-MUSTANG handoff review concrete,
but it does not change the lane state. P-MUSTANG remains blocked and stock
until P-GREEN produces a reviewed source-backed result and the board asks
Porcelain to replicate it.
