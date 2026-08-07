# N-SILVER genuine multi-tap, haptic, and real-text attended run

**Run:** 2026-08-07T07:13:41Z

**Device:** N-SILVER, serial `00339362A000940`

**Image:** `bootimg-exactphone-n-silver-haptic-text-from-acm163-172`

**Image SHA-256:**
`b1d8aa14a562780fbfc3970158dc127a1147fefd53f98a3e43100520bd87d584`

**Lineage:** known-good `acm-163`, never the failed rung-1 image

**Evidence directory:**
`ccheever@100.126.225.7:/home/ccheever/n-silver-rung1b2/runs/20260807T071341Z`

## Outcome

The real input and real-text rungs passed their attended boundaries. The QPNP
vibrator-LDO shortcut failed its physical boundary.

The host discovered `fts_ts` at `/dev/input/event1`, presented the complete
Exact frame at 3× nearest-neighbor scale with no pre-input hold, and opened a
300-second session. Sixty-three genuine FocalTech `ABS_MT` finger activations
were hit-tested through `product/input`, dispatched to the handler Exact
currently issued, authenticated by separate projection receipts, and
published as Count 1 through Count 63. This was not the prior synthetic
pointer path.

The owner reported:

- “The Exposure Sans looks correct. Everything looks nice.”
- The orange DONE control was visible and acceptably chunky.
- Fast taps did not appear to increment at the same rate.
- “I didn't feel any haptics.”

The physical haptic result is therefore **negative**. The log contains 63
`haptic=pulse-complete` markers, each with a successful brightness write and
zero stop readback, but those markers prove only software interface behavior.
They do not override the owner's direct observation that the actuator never
moved. This result falsifies the generic QPNP vibrator-LDO shortcut on this
device; it does not test the intended ICSense RT6010 path in `hapticdrv.ko`.

## Machine evidence

The retained ACM log records:

| Signal | Result |
| --- | --- |
| `touch=down` | 65 |
| `touch=accepted` | 63 |
| retryable `touch=miss` | 1 |
| `haptic=pulse-complete` | 63 |
| highest committed frame | `frame=count-63 atomic_submit=accepted` |
| text renderer | `exposure-sans` |
| composition | logical 320×240, physical viewport 960×720, scale 3 |
| initial hold | 0 seconds |
| session window | 300 seconds |

The 65th down event was an in-button attempt after Count 63. One initial full
snapshot plus 63 accepted incremental frames exactly fills the adapter's
reviewed 64-frame replay ceiling. The host tried to normalize one more update,
reported `Exact replay history exceeds its reviewed bound`, and the payload
ended failed. This is a host session-termination bug exposed by an unusually
successful stress run, not a failure of the first 63 touch transactions.

The runner honestly recorded
`real_touch_exact_transaction_passed=no` because the complete session did not
teardown cleanly. It did not relabel the 63 individually committed actions as
a whole-run pass.

## Follow-up incorporated

The successor host keeps one persistent `fts_ts` file and queues every usable
pointer-down decoded from each kernel read. The run above reopened the evdev
node after every synchronous Exact/DRM/haptic transaction and retained only
the first pointer-down in a read batch, which explains why rapid taps could be
dropped. There is no intentional debounce.

The successor also detects the reviewed replay ceiling before dispatching an
unrepresentable action and performs an orderly finish at Count 63. Ordinary
off-target taps remain retryable, the five-minute deadline remains, and the
host-owned DONE control remains available before the ceiling.

The successor is frozen as
`bootimg-exactphone-n-silver-haptic-text-from-acm163-173`, 100,663,296 bytes,
SHA-256
`f4a3cf633439b4d9a7c5f8fcac044f6656eae470de6f021a5f1a17a236b8f4af`.
Its static AArch64 Exact host is
`7bb5b4beea9410d6df3d2f178d731afa9a544ef5ab1518832ed0cd232f7ba6db`;
its built-in initramfs manifest is
`392c4764ee6d51ba9694a77a3144ba9f3053f227642139b6ac888f2c4dc7580a`.
The artifact remains explicitly noncredit, mismatch-acknowledged, no-force,
with the same 172-module closure. It is prepared for a future run but has not
itself been attended.

## Recovery

The temporary image was never flashed. After its bounded diagnostic panic,
N-SILVER returned to stock Android. A lock-owned post-run check found:

- ADB state `device`;
- product `FroggerPro`;
- installed incremental `2601281407`;
- slot `_a`; and
- `sys.boot_completed=1`.

The next haptic experiment must use a bounded native RT6010 control path. A
QPNP `pulse-complete` marker must not be reused as evidence for that path.
