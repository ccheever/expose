# 20260504T084813Z N-PINK Volatile SGM Modefix 004 Build Stage

Lane: `N-PINK`
Attention: unattended build/stage only
Status: passed

## Summary

Built and staged a new Pink volatile SGM keyboard-shell candidate:

```text
artifact_label=bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-modefix-004
windows_label=n-pink-current-keyboard-shell-volatile-sgm-modefix-004
builder_output_dir=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-modefix-004
local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-modefix-004
windows_boot_img=C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-modefix-004\boot.img
boot_img_sha256=67c85a31593a17eddb5e9d8e23a412c6da08c5222cfd5ddc794399127104bc22
```

This is not a repeat of closed `-sgm-003`. It keeps the same volatile Pink RC
and SGM/RM69260 primer shape, but uses the foreground DRM keyboard-shell
modefix/checkpoint changes staged for Clear `007`: null optional outputs in
mode lookup are tolerated, active CRTC mode is preferred before connector mode
lookup, and the shell wrapper has finer checkpoints around the display-to-line
editor transition.

## Build Facts

```text
repo_commit=d1ede7a1538c7ea7f1fdba43b2cc345e0878b609
repo_dirty=yes
stock_input_sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87
replacement_kernel_sha256=a3a15f47355737eb2fddcf72397486aeee76f46147680938f9019369b27c18da
output_boot_image_sha256=67c85a31593a17eddb5e9d8e23a412c6da08c5222cfd5ddc794399127104bc22
manifest_sha256=b362906000f1210976f99d1ab7e0c0bb192c79007b7b2c18461cea787de6caa6
builtin_initramfs_manifest_sha256=15d9acb65c38f0cdc4b19b1944d83564c488fdca7fe62707a4b1da8955782a8e
stage0_payload_manifest_sha256=1b1bec87fc92c47e14c3a5a896ca252992d64a4301a76918395fa3fc12b16ff6
payload_tool_sha256=f4b77b2873b66e2d15e5b368eae4ee03c5b8aae10c42123d5b21bf6eeb36d572
payload_rc_sha256=81bd6cc83f655864d206fc6403429165d005a1e1d96f3dbcf61cb1afae4e3aa8
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-pink-current-rm69260-keyboard-shell-volatile-sgm-modefix-004 panic=30
```

The Windows transfer bundle hash was:

```text
tgz_sha256=23f38d16429ca31189c5b4976e4280b5845c2a92e1fd0decf0fa6677017e304f
```

Windows expansion check:

```text
sha256=67c85a31593a17eddb5e9d8e23a412c6da08c5222cfd5ddc794399127104bc22
bytes=100663296
```

## Status Check

Read-only checker with label/hash overrides passed host readiness and found no
matching phone run evidence yet:

```text
status_file=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-status/n-pink-status-20260504T084813Z.txt
windows_volatile_exists=yes
windows_volatile_sha256=67c85a31593a17eddb5e9d8e23a412c6da08c5222cfd5ddc794399127104bc22
local_poller_count=0
windows_poller_count=0
windows_volatile_drill_count=0
windows_volatile_zip_count=0
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
lane_status=BLOCKED_OPERATOR_ATTENDED_KEYBOARD
```

## Host Script Updates

The Pink host helpers now accept `N_PINK_VOLATILE_LABEL`,
`N_PINK_VOLATILE_SHA256`, and `N_PINK_WINDOWS_VOLATILE_PATH` so watchers,
collectors, and intake can follow this new artifact without another hardcoded
script fork. The collector also exports a fresh Windows evidence zip when the
latest matching zip is older than the latest matching drill, avoiding the stale
zip confusion seen during the `-sgm-003` intake.

## Next Run

Use the same attended installed-boot drill shape as `-sgm-003`, but with the
new artifact label and SHA. Positive evidence is visible `EXPOSE D6 SHELL` plus
typed `STATUS`, `MARK PINKD6`, `READMARK`, and `DONE`. A repeat of `EXPOSE D3
DRM` then black remains a useful negative for the modefix path, but it still
will not prove D6 or persistence.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\cchee\projects\expose\scripts\run-nothing-phone-persistent-boot-a-handoff-drill.ps1 `
  -Serial 003163628001520 `
  -Label n-pink-current-keyboard-shell-volatile-sgm-modefix-004 `
  -ProbeImage C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-modefix-004\boot.img `
  -ExpectedProbeSha256 67c85a31593a17eddb5e9d8e23a412c6da08c5222cfd5ddc794399127104bc22 `
  -ExpectedProbeResult Fastboot `
  -FastbootWaitSeconds 300 `
  -AdbWaitSeconds 240
```
