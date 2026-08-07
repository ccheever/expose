# N-SILVER stock Android haptic-positive control

**Run:** 2026-08-07T11:38:52Z

**Device:** N-SILVER, serial `00339362A000940`

**Installed build:** `2601281407`

**Evidence directory:**
`ccheever@100.126.225.7:/home/ccheever/n-silver-rt6010-stock-gain-183/stock-controls/20260807T113852Z`

## Outcome

The same-unit stock Android control is physically positive. Three serial-
pinned `VibratorManagerService` commands each requested one 50 ms one-shot at
the framework's default amplitude, forced past DND, with reason
`expose-rt6010-stock-oneshot-attended-retry`. Android recorded all three as
`finished`, with played effect `Step=50ms(amplitude=1.00)`. The owner was at
N-SILVER and reported, “yes felt them.”

This proves that N-SILVER's physical actuator is present, working, and
perceptible through the installed stock Android path. Combined with image
183's 50 driver-active/stopped-but-unfelt Exact taps, it localizes the Expose
failure to a difference between the stock timed one-shot path and the current
stock-config/index-1 playlist/GO path. It is not a phone-hardware failure and
does not justify higher gain, longer playlist duration, or guessed waveform
bytes.

An earlier attended set at `20260807T113740Z` also completed three machine-
positive 50 ms one-shots, but the owner requested a retry without giving that
set a physical verdict. Only the retry recorded here is used as the positive
control.

## Decisive evidence

The three service-history records began at local Android times 04:38:52.177,
04:38:53.386, and 04:38:54.589. They finished with service-level elapsed
durations 136, 139, and 136 ms respectively. Each has:

- status `finished`;
- usage `COMMUNICATION_REQUEST`;
- flags `11`;
- scale `NONE (adaptive=1.00)`;
- played effect `Step=50ms(amplitude=1.00)`; and
- reason `expose-rt6010-stock-oneshot-attended-retry`.

Evidence identities:

- `vibrator-manager-before.txt`: SHA-256
  `4207f7cededa32a77912f2412894cfb55392be4a0cb28f5033b7a35d817a30b9`
- `vibrator-manager-after.txt`: SHA-256
  `541b9436b9211e74b9b30f43225b7d0028ce686dd26262893b15ee1f041fc5ba`
- `getprop-after.txt`: SHA-256
  `9abaa684f9877da7df27022467b600cf3659829e3c5c323529b1660508c3e9db`
- `adb-state-after.txt`: SHA-256
  `c98373c1abef78070f6beef6b4ae4fbf3de348dac280195c7f93441920584af9`

## Next action

Inspect the installed stock vibrator service and exact-build `hapticdrv.ko`
timed-on handlers to identify the bounded kernel operation used by a 50 ms
framework one-shot. The likely comparison is the driver's ordinary
`duration=50` plus `activate=1` path versus Expose's direct index/GO path, but
that must be established from exact code or traced behavior before another
image. Continue to prohibit the `activate=101` five-second diagnostic.
