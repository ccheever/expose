# 20260504T083100Z N-PINK Volatile SGM 003 Attended Hub Result

Lane: `N-PINK`
Attention: attended
Classification: closed for the current `-sgm-003` D6 keyboard-shell gate
Result: negative for D6 shell/input; stock restore passed

## Summary

The staged `n-pink-current-keyboard-shell-volatile-sgm-003` image was rerun
with the operator moving Pink from the Windows bench cable to the powered
keyboard hub during the Expose probe window. The operator observed
`EXPOSE D3 DRM`, then the screen went black. The expected later
`EXPOSE D6 SHELL` did not appear, so no keyboard command sequence was typed and
no Pink keyboard-shell input was proven.

Windows retained evidence is clean: the probe returned to bootloader fastboot,
stock `boot_a` was restored, and stock Android returned on serial
`003163628001520`.

## Artifact

```text
label=n-pink-current-keyboard-shell-volatile-sgm-003
probe_sha256=5ac7c539ab1c1bb5f147db00531d20a5a6430a1adf89f18d53e4f61ceccd1de8
windows_probe_path=C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-003\boot.img
stock_boot_a_sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87
```

## Commands

The run used the capsule command from
`docs/d6-fleet/runs/20260504T013951Z-n-pink-volatile-keyboard-shell-run-capsule.md`:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\cchee\projects\expose\scripts\run-nothing-phone-persistent-boot-a-handoff-drill.ps1 `
  -Serial 003163628001520 `
  -Label n-pink-current-keyboard-shell-volatile-sgm-003 `
  -ProbeImage C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-003\boot.img `
  -ExpectedProbeSha256 5ac7c539ab1c1bb5f147db00531d20a5a6430a1adf89f18d53e4f61ceccd1de8 `
  -ExpectedProbeResult Fastboot `
  -FastbootWaitSeconds 300 `
  -AdbWaitSeconds 240
```

The successful drill directory was:

```text
C:\Users\cchee\projects\expose\roms-etc\nothing-persistent-boot-drills\20260504T082510Z-n-pink-current-keyboard-shell-volatile-sgm-003-windows
```

## Operator Observation

```text
screen_result=EXPOSE D3 DRM then black
d6_shell_visible=no
keyboard_commands_typed=no
keyboard_input_proven=no
```

An earlier `08:16` drill of the same artifact also restored cleanly but was
operator-confounded: Pink was not actually moved onto the hub during the probe.
That drill is useful only as another installed-boot survivability result.

## Evidence

```text
windows_zip=C:\Users\cchee\projects\expose\roms-etc\nothing-windows-evidence-zips\20260504T083100Z-n-pink-current-keyboard-shell-volatile-sgm-003-attended-hub-d3-black.zip
windows_zip_sha256=b2cf642b45368f54f853a0375a52c25c8a10b08594d488abb6c2d80d0330e9ff
local_zip=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-volatile-evidence/20260504T083100Z-attended-hub-d3-black/20260504T083100Z-n-pink-current-keyboard-shell-volatile-sgm-003-attended-hub-d3-black.zip
review_dir=/Users/ccheever/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260504T083114Z
review_status=passed
review_gap_count=0
probe_fastboot_ok=True
restore_boot_ok=True
post_restore_kernel=kleaf@build-host stock kernel
```

## Interpretation

This closes a key confounder from the no-hub run: attaching the powered hub for
the Expose probe did not make the current `-sgm-003` image reach the later
`EXPOSE D6 SHELL`. The observed state stayed at the D3 primer/wrong-banner path
and then blacked out.

Do not repeat the same Pink `-sgm-003` volatile keyboard-shell run unchanged.
The next Pink phone run needs a different proof/disproof signal, such as a
smaller display-to-shell checkpoint, a retained Expose-side evidence path, or a
different installed-mode shell/display candidate. Pink metadata-rootfs
destructive work remains blocked because the volatile keyboard shell did not
pass.

## Machine Summary

```text
result=closed
lane=N-PINK
serial=003163628001520
host=Windows bench DESKTOP-L4B2E3H
artifact_sha256=5ac7c539ab1c1bb5f147db00531d20a5a6430a1adf89f18d53e4f61ceccd1de8
proof_signal=not_met
disproof_signal=EXPOSE_D3_DRM_THEN_BLACK_NO_D6_SHELL
recovery_result=passed
d6_routing_change=do_not_repeat_sgm_003_unchanged
```
