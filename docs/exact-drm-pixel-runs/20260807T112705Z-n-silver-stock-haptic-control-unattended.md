# N-SILVER stock Android haptic control — unattended

**Run:** 2026-08-07T11:27:05Z

**Device:** N-SILVER, serial `00339362A000940`

**Installed build:** `2601281407`

**Evidence directory:**
`ccheever@100.126.225.7:/home/ccheever/n-silver-rt6010-stock-gain-183/stock-controls/20260807T112705Z`

## Outcome

This follow-up produced useful stock-framework machine evidence but no physical
result. The owner subsequently clarified, “i'm not at the phone right now.”
Nothing in this run is therefore a haptic-positive or haptic-negative control.

Before the commands, `VibratorManagerService` reported vibration enabled, no
DND or battery-saver suppression, normal ringer mode, medium intensities, and
one idle vibrator with `ON_CALLBACK` and `PERFORM_CALLBACK` capabilities. It
listed no supported prebaked effects. Although the service metadata listed a
`CLICK` composition primitive, three correctly formed CLICK commands were each
recorded as `ignored_unsupported`; they did not reach a valid actuation
boundary. An earlier malformed CLICK command failed during shell parsing and
is also excluded.

Three subsequent stock-framework one-shots each requested 50 ms at the default
amplitude, forced past DND, under reason `expose-rt6010-stock-oneshot`.
Android recorded all three as `finished`, with played effect
`Step=50ms(amplitude=1.00)`. Their service-level elapsed durations were 144,
138, and 139 ms. Because nobody was holding or observing the phone, those
markers prove only framework/HAL completion, not mechanical motion or felt
sensation.

## Evidence identity and next action

- `vibrator-manager-after.txt`: SHA-256
  `3a170ff3ab8febcab68ff40e60c5da67ebcc240caf47394a1b71fbc864760ba3`
- `getprop-after.txt`: SHA-256
  `3d808339d0e3d93ba2c8ee839a7e9bda8358dd6990c3d7efec321ec490ef354b`
- `adb-state-after.txt`: SHA-256
  `c98373c1abef78070f6beef6b4ae4fbf3de348dac280195c7f93441920584af9`

Repeat only the bounded 50 ms stock one-shot control when the owner is
physically holding N-SILVER. If it is felt, compare that stock on/off driver
path with Expose's playlist/GO path. If it is not felt, investigate the same-
unit Android settings, HAL, and physical actuator state before building
another Expose image.

The attended retry at `20260807T113852Z` subsequently supplied the missing
physical boundary: the owner felt all three repeated 50 ms one-shots. See
`docs/exact-drm-pixel-runs/20260807T113852Z-n-silver-stock-haptic-control-attended.md`.
