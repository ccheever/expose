# 20260504T022349Z N-PINK Volatile Evidence Collector

Lane: `N-PINK`
Attention: unattended retained-evidence handling
Status: ready; no volatile drill yet

## Purpose

Add `scripts/collect-n-pink-volatile-keyboard-evidence.sh` for the post-run
evidence step after the attended volatile keyboard-shell drill. The script
finds the latest Windows drill directory for
`n-pink-current-keyboard-shell-volatile-001`, exports a zip with the existing
Pink Windows evidence exporter if needed, can copy the zip back with `scp`, and
can run the local Pink Windows bench reviewer.

The script only reads retained Windows files and runs the existing evidence
exporter. It does not run `adb`, `fastboot`, flash, reboot, or probe the phone.

## Verification

```sh
bash -n scripts/collect-n-pink-volatile-keyboard-evidence.sh
scripts/collect-n-pink-volatile-keyboard-evidence.sh --help
scripts/collect-n-pink-volatile-keyboard-evidence.sh
```

The no-evidence run exited `3`, as expected:

```text
output_dir=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-volatile-evidence/20260504T022445Z
windows_volatile_drill_count=0
windows_volatile_zip_count=0
collector_result=NO_VOLATILE_DRILL_YET
collector_rc=3
```

Windows `scp` copy-back syntax was smoke-tested against an existing Pink zip:

```text
remote_zip=C:\Users\cchee\projects\expose\roms-etc\nothing-windows-evidence-zips\20260504T002522Z-n-pink-current-sgm-force-060c-repeat-camera.zip
copied_sha256=52a8fb3d9017ee054236248be07097cdb08595d778dace308255ba31cd123b92
```

## Use

After the attended run leaves evidence:

```sh
scripts/collect-n-pink-volatile-keyboard-evidence.sh --review
```

If the reviewer passes, use the copied zip and review directory as the evidence
paths in a run-specific manifest based on
`docs/d6-fleet/templates/n-pink-d6-claimed-run.manifest.template`.
