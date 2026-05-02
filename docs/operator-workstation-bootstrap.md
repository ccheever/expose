# Operator Workstation Bootstrap

This is the minimum state a Mac or Linux laptop needs to operate the Expose build fleet and hand artifacts to phone-attached hosts. The goal is to make another laptop usable without copying this Mac's whole home directory.

## Required

1. Clone the private repo and install normal GitHub access.
2. Install or add an SSH key that is authorized on the Hetzner builders and `build-machine`.
   - Do not commit private keys.
   - Prefer adding the new laptop's public key to the builders over copying this Mac's private key.
   - From an already-authorized machine, add a new laptop key to the builders with:

```sh
scripts/cloud-builders/add-operator-public-key.sh /path/to/new-laptop-id_ed25519.pub
```

3. Generate pinned builder host-key files and SSH aliases:

```sh
scripts/cloud-builders/install-operator-ssh-access.sh --all
ssh expose-builder-pixel true
ssh expose-builder-pixel-a true
ssh expose-builder-nothing true
ssh expose-builder-nothing-primary true
ssh expose-builder-nothing-secondary true
```

Use `--host-mode tailscale` after Tailscale is installed and MagicDNS resolves the builders:

```sh
scripts/cloud-builders/install-operator-ssh-access.sh --all --host-mode tailscale
```

The script writes repo-local `.cache/cloud-builders/known_hosts-builderN` files from tracked installed host keys and adds managed `Host` blocks to `~/.ssh/config`. Those `.cache` files are public host-key material, not secrets, but they are generated because `.cache/` is ignored. The default host mode is `public`; `tailscale` switches the managed aliases to the builders' MagicDNS names while keeping public-IP host-key pins available in the generated known-hosts entries.

4. Install Tailscale and log into the Expose tailnet if phone or LAN hosts need tailnet access. The macOS desktop app includes a bundled CLI at `/Applications/Tailscale.app/Contents/MacOS/Tailscale`, and its app menu can install the lowercase `tailscale` command into the shell path. The Hetzner builders are reachable as `expose-builder-pixel.tailb248b0.ts.net`, `expose-builder-pixel-a.tailb248b0.ts.net`, and `expose-builder-nothing.tailb248b0.ts.net`; public-IP SSH remains the documented fallback path.
5. Install Android platform tools for phone-attached work:

```sh
brew install android-platform-tools
```

On Linux, use the distro packages or Android SDK platform-tools.

## Recommended

Install PowerShell on Mac/Linux operator workstations that edit or review
Windows bench scripts:

```sh
brew install powershell
pwsh -NoLogo -NoProfile -Command '$PSVersionTable.PSVersion.ToString()'
```

This is not required for normal Mac/Linux probe operation, but it lets the
operator parse-check checked-in `.ps1` files before pushing changes that must
later run on the Windows bench.

Example parser check:

```sh
pwsh -NoLogo -NoProfile -Command '$tokens=$null; $errors=$null; [System.Management.Automation.Language.Parser]::ParseFile("scripts/capture-nothing-phone-pink-stock-android-usb-state.ps1",[ref]$tokens,[ref]$errors) > $null; if ($errors.Count) { $errors | Format-List *; exit 1 }'
```

## Local-Only State

These are intentionally not committed:

- `~/.ssh/id_ed25519` or any other private key.
- `~/.ssh/config`; regenerate the builder section with `install-operator-ssh-access.sh`.
- `~/.ssh/known_hosts`; regenerate builder pins with `install-operator-ssh-access.sh --known-hosts`.
- Tailscale login/session state.
- `~/expose-build` firmware archives, probe outputs, and phone evidence bundles.
- `roms-etc/` OEM/service firmware archives.
- Hetzner Robot, Tailscale auth keys, and shared sccache Redis/S3 credentials; keep these in the project password manager.

## What Is Unique On This Mac

The useful unique state on this laptop is small:

- The ED25519 private key currently authorized on the builders and `build-machine`.
- Any `~/expose-build` phone artifacts that have not been copied back into docs or onto a builder.
- macOS USB/HID access to whichever phone is physically attached.
- Local Codex/Claude runtime state, which should not be treated as source of truth.

Everything else should be recoverable from the repo, `docs/build-infrastructure.md`, the builder runbooks under `scripts/cloud-builders/`, the Hetzner builders themselves, or the Linux phone host.

## Builder Use

Use the Hetzner builders for compilation:

- `expose-builder-nothing-primary`: Builder 2, Nothing default; same physical host as historical `expose-builder-pixel`.
- `expose-builder-nothing-secondary`: Builder 3, secondary Nothing lane.
- `expose-builder-pixel-a`: Builder 1, Pixel lane or urgent compile spillover.
- `expose-builder-pixel`: Builder 2's installed hostname; keep it for host-key continuity and Pixel smoke-test history.
- `expose-builder-nothing`: Builder 3's installed hostname; keep it for host-key continuity and old run logs.

Use `build-machine` or the relevant Mac/Windows bench for phone-attended `adb`, `fastboot`, HID, EDL, and evidence capture. The cloud builders do not have phones attached.
