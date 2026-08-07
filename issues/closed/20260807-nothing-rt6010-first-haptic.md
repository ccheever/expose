# Nothing RT6010 first perceptible haptic

**Opened:** 2026-08-07

**Status:** Closed

**Closed:** 2026-08-07

**Systems:** Haptics, Nothing Phone stage0

## Problem

The attended N-SILVER image-172 run physically rejected the generic QPNP
vibrator-LDO shortcut. Sixty-three genuine Exact taps each produced a
software-complete 20 ms brightness pulse with zero stop readback, but the owner
felt no haptics.

The selected product actuator is the ICSense RT6010 at I2C address `0x5f`,
bound by exact-build `hapticdrv.ko`. That path exposes vendor sysfs and misc
interfaces, not evdev force feedback, and was not commanded by image 172.

## Scope

- Inventory the exact runtime RT6010 driver binding, sysfs controls, misc
  nodes, firmware requests, and idle state without an actuation write.
- Select one bounded, reviewed command using either an exact stock
  preset/config or a conservative minimal waveform.
- Add the narrow native stage0 control needed to issue one short pulse only
  after a genuine Exact action commits.
- Preserve an explicit stop, bounded duration/amplitude, and owner-attended
  safety/feel check.

Do not use the existing `activate=101` diagnostic: observed driver behavior
indicates an unsuitable five-second activation. Do not expand this ticket into
full stock effect-library reconstruction, tuning policy, or general Richtap
compatibility. A bounded, non-actuating acquisition of the one stock waveform
needed for this acceptance boundary is in scope.

## Acceptance

- The owner physically feels a short click or buzz after an authenticated real
  finger tap.
- Machine evidence binds the command to the RT6010 node and records its
  bounded start and stop.
- A missing interface, firmware, or safe waveform fails closed without
  writing an arbitrary pattern.
- The run derives from known-good `acm-163`, never the initramfs-failing rung-1
  image.

## Evidence

- `docs/exact-drm-pixel-runs/20260807T071341Z-n-silver-multitap-haptic-text.md`
- `docs/exact-drm-pixel-runs/20260807T102535Z-n-silver-rt6010-native-haptic-prep.md`
- `docs/exact-drm-pixel-runs/20260807T104320Z-n-silver-rt6010-native-haptic-attended.md`
- `docs/exact-drm-pixel-runs/20260807T112055Z-n-silver-rt6010-stock-gain-prep.md`
- `docs/exact-drm-pixel-runs/20260807T112308Z-n-silver-rt6010-stock-gain-attended.md`
- `docs/exact-drm-pixel-runs/20260807T112705Z-n-silver-stock-haptic-control-unattended.md`
- `docs/exact-drm-pixel-runs/20260807T113852Z-n-silver-stock-haptic-control-attended.md`
- `docs/exact-drm-pixel-runs/20260807T114936Z-n-silver-stock-haptic-backend-trace.md`
- `docs/exact-drm-pixel-runs/20260807T125228Z-n-silver-rt6010-stock-rtp-stage0-rejection.md`
- `docs/exact-drm-pixel-runs/20260807T130734Z-n-silver-rt6010-stock-rtp-zero-input.md`
- `docs/exact-drm-pixel-runs/20260807T190921Z-n-silver-rt6010-stock-rtp-attended.md`
- `docs/nothing-haptics-glyph-driver-findings.md`
- LLP 0157 §1

## Progress — 2026-08-07

The exact installed-build `haptic_config.bin` was acquired through a bounded
read-only `vendor_a` mount: 357 bytes, SHA-256
`3e36b3f455f0d67135e94312533c4f70685d68d881e89406194b6c82540d815d`.
The native Exact host now binds the config, `2-005f`, `vibrator_nt`, driver
`haptic_rt`, module `hapticdrv`, and `/dev/aw86927_haptic`; checks hardware
info 7 and calibrated F0 range 1600–1800; and prepares stock playlist 1 at
gain 32 with a 20 ms ceiling, explicit STOP ioctl `0x5212`, stopped-state
readback, and unwind stop guard. The misc node is created only from the
kernel-registered major/minor by a fixed-purpose stage0 command.

ACM-163-derived image 182, SHA-256
`30ae8cbc9b6ef69ed69a639e3582215a15a2ed7023a24a7f91be0989c05baa15`,
proved the complete arm path and the corrected five-minute supervisor window.
That run received zero input bytes, so it intentionally issued no pulse. The
first acceptance boundary therefore remained open.

The attended reuse at `20260807T104320Z` supplied the missing physical
discriminator. Ten genuine `fts_ts` taps committed through Exact, advanced the
display to Count 10, and each ran the image-182 RT6010 command sequence. The
host emitted ten `haptic=pulse-complete` markers with `play_readback=0`; the
owner reported, “no haptics, but otherwise seemed ok.” This is a physical
negative for the implemented stock-config/index-1 command. It is not evidence
that the RT6010 actuator itself is absent or defective.

The current telemetry overstates the boundary: `pulse-complete` means the
userspace write/sleep/STOP sequence completed, while `play_readback=0` proves
only the final idle state. Exact-build disassembly now closes the command-
semantics question. `index_store` synchronously installs the six-byte stock
playlist entry, selects play mode 1, and invokes GO; image 182's kernel log
records `play go enter` ten times. `play_store` is a no-op, while `play_show`
calls the hardware-backed play-status operation.

The next ACM-163-derived successor therefore keeps stock index 1 and the 20 ms
explicit STOP. It restores the exact DT-provided boot gain `0x0080` (128)
instead of image 182's conservative 32, verifies that gain through the sysfs
shadow, and fails closed unless `play_show` is nonzero immediately after GO
and zero after STOP. This is a bounded stock-configuration discriminator, not
an arbitrary gain/duration escalation. The issue and rung 1b remain open
pending the attended physical result.

ACM-163-derived image 183 is now built and staged for that discriminator.
Its SHA-256 is
`794315c3f6c8795d696c7509e055ebb0a86bfdb5429b69ae093dd0564186da2c`.
The clean build at Expose commit `f6d464688dcb4d902bc8895e00f96eb055116be7`
passed all pinned integration-input hashes and produced an empty kernel source
diff. The serial-pinned attended runner requires both nonzero start readback
and zero stopped readback.

The attended image-183 run at `20260807T112308Z` accepted 50 genuine Exact
taps. All 50 reported `play=1` immediately after GO at gain 128 and `play=0`
after the 20 ms explicit STOP. The owner reported, “no haptics.” This closes
the remaining command-gain and active-status ambiguities, but the driver's
play bit is not proof of mechanical actuator motion. Do not increase gain,
duration, or invent waveform data. The next discriminator is a same-unit
stock Android haptic-positive control and comparison of its bounded stock
effect/driver transition with the index-1 path. The issue remains open.

An immediate stock Android follow-up remained unattended and therefore cannot
serve as that physical control. The framework rejected three CLICK primitives
as unsupported, then reported three 50 ms default-amplitude one-shots as
`finished`. The owner was not at the phone, so no sensation is claimed. Repeat
only the bounded one-shot control with the owner physically present before
another image build.

The attended retry at `20260807T113852Z` closed that control. Android reported
three 50 ms default-amplitude one-shots as `finished`, and the owner reported,
“yes felt them.” N-SILVER's actuator is therefore mechanically healthy and
perceptible through stock Android. The remaining failure is specific to
Expose's direct index-1 playlist/GO path. Inspect and reproduce the exact
driver operation behind stock Android's bounded timed one-shot—likely the
ordinary duration/activate path, but not yet assumed. Continue to prohibit the
five-second `activate=101` diagnostic. The issue remains open until a genuine
Exact tap uses the proven bounded path and is felt.

The attended backend trace at `20260807T114936Z` removed that final ambiguity.
The owner felt the traced 50 ms stock one-shot. Android selected its AAC/
Richtap path: gain ioctl `0x5205` with 127, stream ioctl `0x520a`, one 108-byte
buffer followed by FINISHED, stream mode `0x02`, GO, IRQ, and BEMF acquisition.
Ordinary `duration`/`activate` cleanup followed only after motion and is a no-op
in the exact driver. The earlier duration/activate hypothesis is rejected.

The exact installed-build AAC library and `/odm/etc/aac_richtap.config` were
then executed against a fake in-memory Richtap node, so acquisition could not
actuate hardware. Its direct 50 ms path produced one 100-byte `0x5209` RTP
payload, SHA-256
`e24178616a35f1a849b52fb513fca01f3e071cf56f5fde0185ed1bdc673deb0b`.
This is stock-generated but is not overclaimed as byte-identical to the live
service/SFDC trace's 108 bytes. Stock SELinux blocked an ordinary shell replay
before opening the real misc node, so no candidate physical verdict exists
yet. The ACM-163-derived successor will issue that fixed payload only after a
genuine Exact commit, at gain 127 with a 20 ms explicit STOP and active/stopped
readbacks. The issue remains open pending that attended tap.

ACM-163-derived image 184 did not reach that boundary: the fixed stage0 tool
rejected the new mode string before launching Exact. Commit `2321564` corrected
the whitelist and image 185 proved the complete arm path. Its first attended
window at `20260807T130734Z` received zero input bytes and therefore issued zero
RTP pulses. A contemporaneous owner report of felt haptics cannot be assigned
to that execution; the machine record contains no genuine tap to which a pulse
could have been gated. Neither run is a physical verdict. The issue remains
open for an image-185 retry in which genuine `fts_ts` taps advance the Exact
counter and produce matching bounded RTP markers. The immediate second window
at `20260807T131419Z` was also node-silent with zero input bytes, accepted
taps, and pulses. Stock was restored after both attempts.

## Resolution — 2026-08-07

The attended image-185 run at `20260807T190921Z` completed every acceptance
boundary in one execution. Fourteen genuine live `fts_ts` taps committed
through Exact and advanced the displayed counter from 0 to 14. Each accepted
action produced one `0x5209` playback-start marker with active readback 1 and
one bounded 20 ms `0x5212` STOP marker with stopped readback 0, using the fixed
stock-AAC-produced 100-byte waveform at gain 127. The owner reported, “i felt
the haptics.”

The successful artifact derives from known-good ACM-163 and has an empty
kernel source diff. It is not based on the rung-1 image that fails while
unpacking its initramfs, and it does not use the earlier synthetic pointer
activation. The temporary image was never flashed; the runner restored stock
build `2601281407`, boot complete, slot `_a`. Acceptance is met and the issue
is closed. General haptic policy and feel tuning are separate future work.
