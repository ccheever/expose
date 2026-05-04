# 20260504T084056Z N-PINK Stock Home After D3 Black

Lane: `N-PINK`
Attention: attended observation / read-only host check
Status: passed stock recovery check

## Summary

After the powered-hub `-sgm-003` run, the operator reported Pink remained
black after unplug/replug on the Windows bench. A serial-pinned Windows ADB
check found Pink in stock Android as `device`; `sys.boot_completed=1`, slot
`_a`, and the stock fingerprint still matched
`Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys`.

ADB `input keyevent 224` woke the phone. Android then reported the built-in
display `ON` with brightness about `0.292`, and the operator confirmed Pink was
showing the Android home screen.

## Interpretation

This does not change the `-sgm-003` result: that candidate still reached only
`EXPOSE D3 DRM` then black during the probe and did not reach `EXPOSE D6
SHELL`. It does confirm the post-run stock state is healthy and the later black
screen was not an unresolved recovery failure.

## Commands

```text
ssh cchee@100.85.26.90 'cd /d C:\Users\cchee\Android\platform-tools && adb.exe -s 003163628001520 get-state'
ssh cchee@100.85.26.90 'cd /d C:\Users\cchee\Android\platform-tools && adb.exe -s 003163628001520 shell input keyevent 224'
ssh cchee@100.85.26.90 'cd /d C:\Users\cchee\Android\platform-tools && adb.exe -s 003163628001520 shell getprop sys.boot_completed'
ssh cchee@100.85.26.90 'cd /d C:\Users\cchee\Android\platform-tools && adb.exe -s 003163628001520 shell dumpsys display'
```

## Next

Keep Pink on stock Android on the Windows bench. The next Pink phone run should
use a new modefix/checkpoint candidate derived from the foreground DRM
keyboard-shell fixes, not the closed `-sgm-003` image.
