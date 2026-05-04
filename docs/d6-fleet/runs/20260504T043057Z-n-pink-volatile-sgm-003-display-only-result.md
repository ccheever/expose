# 20260504T043057Z N-PINK Volatile SGM 003 Display-Only Result

Lane: `N-PINK`
Attention: attended, no powered keyboard hub available
Status: negative for D6 keyboard gate; stock restore passed

## Summary

The operator reported Pink was on the Windows computer but there was no powered
hub/keyboard at that bench. I ran the staged
`n-pink-current-keyboard-shell-volatile-sgm-003` Windows drill anyway as a
display-only observation. This did not and could not close the D6 keyboard
input gate.

Windows-side evidence is clean for the installed `boot_a` route: the probe
image hash matched, the stock `boot_a` hash matched, the probe reached fastboot,
stock `boot_a` was restored, and stock Android booted again. Visual evidence
did not prove the expected `EXPOSE D6 SHELL` screen: the operator reported
Android during preflight and then a black screen during the probe. No physical
keyboard input was attempted.

## Run

```text
label=n-pink-current-keyboard-shell-volatile-sgm-003
serial=003163628001520
probe_sha256=5ac7c539ab1c1bb5f147db00531d20a5a6430a1adf89f18d53e4f61ceccd1de8
stock_boot_a_sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87
windows_drill_dir=C:\Users\cchee\projects\expose\roms-etc\nothing-persistent-boot-drills\20260504T042533Z-n-pink-current-keyboard-shell-volatile-sgm-003-windows
probe_fastboot_ok=True
restore_boot_ok=True
status=passed
result=persistent boot_a no-handoff bootloader-exit drill completed
```

The first auto-export happened before the restore completed and reviewed as
`needs-attention`. A fresh post-run export reviewed cleanly:

```text
zip_path=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-volatile-evidence/20260504T043015Z/20260504T043015Z-n-pink-current-keyboard-shell-volatile-sgm-003.zip
zip_sha256=2d9bf51351c6ae3886381c5441226608440a04da37ff0cae6c7781f77bdc71f2
review_dir=/Users/ccheever/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260504T043037Z
review_status=passed
gap_count=0
```

## Visual Classification

- Preflight: operator reported Pink was showing stock Android.
- Probe phase: operator reported Pink was black while Windows had no ADB or
  fastboot, then the wrapper observed probe fastboot.
- Positive `EXPOSE D6 SHELL`: not observed.
- `EXPOSE D3 DRM`: not observed on this run.
- Keyboard input: not attempted; no hub/keyboard was present.

## Decision

Do not advance N-PINK to the metadata-rootfs gate from this run. It proves only
that the latest `-sgm-003` installed `boot_a` candidate remains recoverable on
the Windows bench. The next D6-useful Pink action still needs the powered hub
and physical keyboard attached from the start, or a different input topology
that can actually type `STATUS`, `MARK PINKD6`, `READMARK`, and `DONE` on the
visible shell.
