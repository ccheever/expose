# N-SILVER felt stock haptic backend trace

**Run:** 2026-08-07T11:49:36Z

**Device:** N-SILVER, serial `00339362A000940`

**Installed build:** `2601281407`

**Evidence directory:**
`ccheever@100.126.225.7:/home/ccheever/n-silver-rt6010-stock-gain-183/stock-controls/20260807T114936Z`

## Outcome

One serial-pinned stock Android 50 ms one-shot was physically positive. The
owner reported, “yes felt them.” Its trace rules out the ordinary LED-class
`duration`/`activate` route: the felt motion came from AAC/Richtap waveform
streaming at gain 127.

The exact sequence was:

1. `VibratorManagerService` accepted reason
   `expose-rt6010-backend-trace` at 04:49:36.346 local Android time.
2. `NtVibratorManagerImpl` selected `richTapVibratorOn duration : 50` and
   amplitude 255.
3. `libics_haptic` parsed an 18-byte HE v1 transient with intensity 100 and
   frequency 55; AAC reported effect ID 12295 and an 18 ms result.
4. Vendor userspace issued hardware-info `0x5203`, set-frequency `0x5204`,
   gain `0x5205` with argument `0x7f`, then `RICHTAP_STREAM_MODE` `0x520a`.
5. Exact-build `hapticdrv.ko` consumed one 108-byte buffer followed by a
   finished marker, selected stream play mode `0x02`, invoked GO, and wrote all
   108 bytes successfully.
6. The RT6010 IRQ and BEMF acquisition followed. The later open-loop
   `activate=0` cleanup was ignored by this driver's no-op ordinary sysfs
   route; it was not the source of motion.

This corrects the prior “likely duration/activate” hypothesis. Image 183's
RAM/index-1 path can report active playback without moving the actuator, while
the same phone's felt stock path supplies a short waveform through Richtap.

Evidence identities:

- `backend-trace.txt`: SHA-256
  `7d318b3a3ad64403fb56dee09f9404fb33ca87939b89996f1ef2f50e63957d08`
- `command.txt`: SHA-256
  `894112ab69d1bfac7f7cf7072a6796b3a03adc2214fe3e80024c3a1b6b5e4ab4`
- `vibrator-manager-after.txt`: SHA-256
  `1e2fb856b79c9e18559baefb2ab8769b5e7530926d434cea5b56f6019104fab0`
- `getprop-after.txt`: SHA-256
  `42e819e25d01a5959ce2a3a0eb27efaddfc0ecc427b29ecd5c9c2427403a6ba1`
- `adb-state-after.txt`: SHA-256
  `c98373c1abef78070f6beef6b4ae4fbf3de348dac280195c7f93441920584af9`

## Bounded stock waveform acquisition

The installed stock resources were copied read-only to:

`ccheever@100.126.225.7:/home/ccheever/n-silver-rt6010-stock-gain-183/stock-resources`

The decisive identities are:

- `/odm/etc/aac_richtap.config`: 81,940 bytes, SHA-256
  `d74a7626b7a0a38ccc5b80e7ec23433d8ee29f55116e68a604f097212ef4dee2`
- `libaacvibrator.so`: 122,664 bytes, SHA-256
  `cb1fb738b29e99334c2f6fc83899c9ae6102d3aba34026b46462fba480e75987`
- `/vendor/etc/aac/ID07-2_6kHz.txt`: SHA-256
  `8f845285e698860b256916dd93e48f34d1d32c16c24cd70af5db08402679cbbe`
- `/vendor/etc/Hapticsconfig.xml`: SHA-256
  `0a81641aa9ae68a90739d815da381d3a8e11695ad38560c9f14a94199899c5f2`

The checked-in capture harness ran the exact `libaacvibrator.so` and config on
stock Android while an `LD_PRELOAD` shim replaced the Richtap device with a
16 KiB memory mapping. It returned only the exact hardware identity and F0
expected by the library and recorded, rather than executed, its ioctl payload.
No haptic device was opened and no actuation was possible during capture.

The direct AAC 50 ms call selected `RICHTAP_RTP_MODE` `0x5209` and produced
exactly 100 bytes, SHA-256
`e24178616a35f1a849b52fb513fca01f3e071cf56f5fde0185ed1bdc673deb0b`.
This is a stock-library-generated waveform, but it is not represented as
byte-identical to the framework trace's 108-byte AAC/SFDC stream. The service
wrapper and live SFDC step account for that remaining distinction.

Two attempts to replay the captured candidate from an ordinary stock `shell`
process were blocked before actuation: SELinux denied both the idle sysfs read
and the real Richtap-node open despite their Unix modes. The evidence is under
`20260807T120559Z-captured-rtp-candidate` and
`20260807T120644Z-captured-rtp-candidate`. Neither is a physical-negative
result.

## Next action

Build the successor only from known-good ACM-163. After a genuine Exact tap
commits, submit the fixed 100-byte stock AAC buffer through `0x5209` at the
stock-observed gain 127, require active readback, stop after 20 ms with
`0x5212`, and require stopped readback. Preserve repeated taps, immediate
input, the five-minute session, and DONE. The owner's physical verdict remains
the acceptance boundary.
