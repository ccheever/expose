# Rung 17b Stage 2 — native T-Mobile call audio (AudioReach/AGM two-way voice)

**Opened:** 2026-08-23
**Status:** open and held for IMS throttle expiry (Image 210 graph verified; two Step 2 arms stopped pre-call on repeated IMS WDS QMI error 14; acoustic proof pending)
**Depends on:** Stage 1 (native T-Mobile VoLTE call rings + connects) — DONE, see
`docs/exact-drm-pixel-runs/20260823T0545Z-n-clear-rung17b-native-tmobile-ims-registered.md`
and memory [[rung17b-ims-dcm-discovery]].

## Where Stage 1 left off

The native Expose stack (no Android on N-CLEAR) now places a VoLTE call on
T-Mobile that reaches ORIGINATION -> ALERTING -> CONVERSATION and ends cleanly
(run 20260823T055145Z). The call is **silent**: no audio graph is brought up, so
there is no RX/TX voice path. Source: Builder-2 branch `ims-dcm-call-tmobile-195`.

## The Stage-2 gap (concrete)

1. **The call image starts no audio process.** The discovery-call recipe
   `src/phase0/nothing-builtin-init/payload/expose-rung17b-n-clear-ims-dcm-call-discovery-target.rc`
   brings up only the modem/QMI stack. `expose-agm-call-audio.c` (the native
   AudioReach Graph Manager client — links `agm_api.h` + tinyalsa, no PAL/HAL/
   Binder) is a separate program that is never launched during the call.
2. **No call<->audio coordination.** The AGM graph must start when the QMI Voice
   call is in CONVERSATION(3), using the modem's active-call VSID, and must tear
   down on END(9). Today the two are unaware of each other.
3. **Audio config must be T-Mobile-correct.** `expose-agm-call-audio.c` pulls
   RX/TX sessions, AIFs, VSID, and ACDB/QWSP from the generated target
   (`EXPOSE_RUNG17B_AUDIO_*`) under `EXPOSE_RUNG17B_CALL_ENABLED`, else uses
   diagnostic MMode1 defaults (RX session 106, TX 108, VSID 0x11c05000, MI2S
   speaker route, `QRD_kera_acdb_cal.acdb` / `QRD_kera_workspaceFileXml.qwsp`).
   Confirm the MMode1 tuple + speaker/mic route captured on N-SILVER (rung 11,
   Image 287, acoustically proven) applies to the in-call voice path on N-CLEAR.
4. **ADSP/CDSP + FastRPC + ACDB.** The voice graph runs on the ADSP; verify the
   FastRPC channel, ACDB/QWSP staging (`/expose-acdbdata`), and that the modem
   voice (CDSP) is routed to the AGM RX/TX graph for the active VSID.

## Plan

1. **Stock in-call audio oracle** (discovery-only): capture the AGM/ACDB/voice
   graph setup during a stock T-Mobile call on N-SILVER/N-PINK (the AGM graph +
   VSID + mixer route the stock stack programs when a VoLTE call is active).
   Reuse the rung-11 audio capture tooling + a call.
2. **Integrate the AGM graph into the call image.** Start the call-audio graph
   from the connected-call path (or a coordinated child) with the modem's active
   VSID; hold the call long enough to bring the graph up and log
   `agm_*`/mixer acknowledgements. A call to voicemail stays connected long
   enough for graph-open verification (short of two-way audio).
3. **Two-way voice** (the rung-17b credit gate): route mic->TX and RX->speaker,
   then **attended acoustic verification** with the owner (like rung 11 Image
   287) — this step cannot be done unattended.

## Operational notes (from Stage 1)

- Precede every native run with a stock **airplane-mode de-register** using
  `cmd connectivity airplane-mode enable`; the protected
  `android.intent.action.AIRPLANE_MODE` broadcast is not a valid shell path.
  Require the first two current `telephony.registry` voice records to report
  `mVoiceRegState=3` (`POWER_OFF`), then start a fresh timer and retain at least
  30 seconds of post-POWER_OFF isolation before entering the bootloader. After
  exact-stock restore, use
  `cmd connectivity airplane-mode disable` and wait for both SIMs to return to
  `LOADED,LOADED`.
- General cellular *data* on T-Mobile needs 464XLAT/CLAT for IPv4 (separate);
  Stage-1 decoupled the dial from the general-data proof via
  `EXPOSE_RUNG17B_TMOBILE_STAGE1_SKIP_GENERAL_DATA` (discovery-dial arm only).
- Peer for a live connected call: the consenting T-Mobile fleet phone N-SILVER,
  using its compiled literal (never write it to the console); arm with
  `DISCOVERY_DIAL_ARMED=1`. Keep every run exact-stock-restored.
- Builder-2 is reached only as `ccheever@100.65.137.99`; the Minisforum is
  `ccheever@100.126.225.7`. Do not use the stale `build-machine` or
  `expo-build-1000` aliases. Every N-CLEAR `adb`/`fastboot` command runs on the
  Minisforum and is pinned to serial `00339362A001843`.
- Transfer each completed boot image directly from Builder-2 to the Minisforum
  over Tailscale; never route it through the Mac with `scp -3`:

  ```sh
  ssh ccheever@100.65.137.99 "scp -o StrictHostKeyChecking=accept-new /home/ccheever/expose-build/probes/nothing-4a-pro/<label>/boot.img ccheever@100.126.225.7:/home/ccheever/n-clear-rung17b-dcm-discovery-call/boot-stage2-<N>.img"
  ```

- Serialize physical access with `/home/ccheever/n-clear-phone.lock`. If a
  coordinated peer owns it, wait and retry after that peer restores stock and
  releases the lock. A receiver two-way run additionally requires N-SILVER
  (`00339362A000940`) to be visible on the Minisforum before arming.

## Progress 2026-08-23 (foundational build de-risked)

Both open-source audio binaries now **build cleanly** on Builder-2 (the biggest
unknown — that the fully-open AudioReach build works here — is resolved). Saved
durably on Builder-2 (`ccheever@100.65.137.99`) under
`~/expose-build/stage2-audio-binaries/`:

- **`expose-agm-call-audio`** — AudioReach Graph Manager voice-call client, 1.46 MB
  static aarch64 ELF, sha256 `c8a0f37fc4adaef7ab96bf0eb1e52b74597bdf0099d6b4b3fe27eb7d24a5f4e4`.
  Built via `scripts/build-open-audioreach-call-audio.sh` (diagnostic-unbound:
  MI2S-LPAIF-RX-PRIMARY speaker route, VSID 0x11c05000 / MMode1). Source now
  staged in the Builder-2 lineage `nclear-source-ims-dcm-call-181`
  (expose-agm-call-audio.c + wire headers + expose-ar-log-disabled.c /
  expose-ats-disabled.c / expose-tinyalsa-no-plugins.c / expose-agm-init-ctor.c).
  AudioReach source cache: `/tmp/expose-open-audio-source-cache` (graphmgr pin
  a39867a1, graphservices 4ce3037f, conf a1ad7d6f, tinyalsa 9fab97ca, expat f31adfd5).
- **`expose-open-adsprpcd`** — FastRPC/ADSP listener, 1.06 MB aarch64 ELF, built
  via `scripts/build-open-fastrpc-audio-listener.sh`.

Reusable device assets confirmed present on Builder-2: ACDB/QWSP at
`~/expose-build/firmware/nothing-4a-pro/ota-extract/FroggerPro_B4.1-260323-1635/vendor-erofs-mount/etc/acdbdata/kera_qrd/{QRD_kera_acdb_cal.acdb,QRD_kera_workspaceFileXml.qwsp}`;
the ~50-module audio union + ADSP firmware are extractable from the same OTA
`vendor-erofs-mount` (module list = the rung-11 `AUDIO_DLKM_APPEND` in
`scripts/build-nothing-phone-exact-rung11-audio-from-acm163.sh`, plus SMP2P
inserts before `qcom_q6v5.ko`). N-CLEAR == N-SILVER model+build (FroggerPro
A069P / 2601281407), so the rung-11-proven speaker route + ACDB port directly.

## Progress 2026-08-23 (integrated hardware cycles)

The Stage-2 image builder and runtime integration now exist through commit
`604b4178` on the Builder-2 lineage. The explicit `--stage2-call-audio` arm
hash-gates and stages the retained AGM/FastRPC binaries, full audio-module and
ADSP-firmware closure, exact ACDB/QWSP, Awinic firmware, and the exact stock
`frpc-adsprpc.ko`. The discovery-call recipe jointly supervises the QMI call
owner and AGM graph. The retained AGM binary requires the card-definition XMLs
to be absent, so the earlier plan to stage them was rejected by its own
preflight and is not part of the integrated image.

Physical runs so far:

- Image 200, sha256
  `1a73f54c482fd31e71d41fbded4de4247de97022e58a91c7ca2a1717aebb4a98`,
  stopped before dial because the image lacked the FastRPC kernel transport.
  Evidence: `20260823T073953Z`.
- Image 201, sha256
  `3fd3fc9c65d9369e0201af4ebc11e320e00c390f8c63a7ba7d92d8eaf3505317`,
  staged exact stock `frpc-adsprpc.ko` but still stopped before dial at the
  inherited nonsecure `/sys/class/misc/fastrpc-adsp/dev` gate. Evidence:
  `20260823T080142Z`.
- Image 202, sha256
  `85cb8b70d0e3e0adc991a94897ba383f0610977dd75b60fc6f6bb8912b6ac1f1`,
  re-issued the exact module after ADSP startup. Its unarmed run placed no call
  and reproduced only the same nonsecure-node gate. Evidence:
  `20260823T081646Z`.
- Image 203, sha256
  `8642a5193c7405f8587d34237ab4f976259e714d736747625f0d994c308f5983`,
  passed the corrected secure-ADSP FastRPC gate and stopped before dial because
  `/dev/dma_heap/system` did not yet exist when the listeners started.
  Evidence: `20260823T083825Z`.
- Image 204, sha256
  `3fed66bf68d6c998dbb109e387fe9c6e280563b9be44ce0447ed4a1f1e270e8e`,
  created the DMA heap first. Both open FastRPC listeners became ready, the
  sound card and all expected nodes appeared, and the AGM preflight passed, but
  `agm_init` returned `-131`. The audio-PD listener log identified the concrete
  cause: installed DSP dynamic module `spv5_module.so.1` was absent from the
  initramfs namespace. Evidence: `20260823T084401Z`.
- Image 205, sha256
  `9bb6da7884017ccc91daf3e102b092e93947ce0a2a62cf84555b8f83e5517ec2`,
  mounted the active-slot installed `dsp_a` partition read-only at `/vendor/dsp`.
  The audio listener then opened both `spv5_module.so.1` and
  `SAPlusCmnModule.so.1`; `agm_init` returned 0; RX/TX AIF metadata, pair
  metadata, connects, physical mixer routes, session opens, and session configs
  all returned 0. The run stopped before dial at the retained client's
  fail-closed speaker-protection check: the RX graph contains tag `0xc0000029`
  with the proprietary Awinic module pair `0x10013d01`/`0x10013d02`. Stock PAL
  normally owns this protected path's calibration, VI, and CPS mode; the native
  client deliberately has no such validated owner and provides no runtime
  override. Evidence: `20260823T090413Z`.
- Images 207 through 209 retained the guard and failed closed before touching
  the receiver route. Image 208's GraphServices diagnostics localized
  `tx_prepare=-22` to a zero-channel `CODEC_DMA-LPAIF_RXTX-TX-3` hardware
  endpoint; Image 209 proved that a static mono request did not correct it.
  Together these runs showed that the safe handset input route must establish
  the live TX channel map before TX prepare. Evidence: `20260823T105032Z`,
  `20260823T110914Z`, and `20260823T111729Z`.

A read-only stock N-PINK oracle resolved that gate: this device family
publishes `/sys/class/misc/fastrpc-adsp-secure` and
`/dev/fastrpc-adsp-secure`, but no nonsecure ADSP FastRPC device. The loaded
`frpc_adsprpc` module and its RPMsg driver are healthy. This matches the
working rung-20 sensor-PD recipe. The recipe therefore hard-gates the module,
`qcom,fastrpc` RPMsg driver, secure ADSP misc device, and secure `/dev` node
only. The retained listener selects the secure device first; AGM has no direct
FastRPC device path.

An offline query of the exact retained ACDB/QWSP pair further separated the
unsafe speaker graph from the safe handset graphs without opening AGM or
touching a device route. The reproducible inspector is
`tools/rung17b/query_acdb_graph_tags.c`:

- speaker RX GKV (`DEVICERX=SPEAKER`) contains tag `0xc0000029`, with
  `0x10013d01` at IID `0x49ee` and `0x10013d02` at IID `0x49f0`;
- handset RX GKV (`DEVICERX=HANDSET`) contains seven tags and none of the known
  SP/VI/CPS tags or either Awinic protection module;
- both speaker-mic and handset-mic TX GKVs contain no protected-speaker tag.

The stock handset route is safe for this discriminator but needs precise
wording: it still uses Awinic device 0, with the vendor `Receiver` profile and
device 1 disabled. It is not the protected loudspeaker topology; stock config
sets `handset_protection_enabled=0`. Both handset and speaker RX use
`MI2S-LPAIF-RX-PRIMARY`; safety follows from the handset ACDB graph and
`Receiver` physical profile, not merely from the backend name.

### Step 1 result: safe receiver graph verified unarmed (Image 210)

The owner authorized the safe receiver-earpiece path as primary and TX-only as
fallback; the raw or protected loudspeaker remains excluded. Image 210 built
the `handset-two-way` route from the pinned open AudioReach closure and passed
the unarmed hardware graph gate on N-CLEAR. Immutable identities are:

- output label
  `bootimg-nclear-rung17b-ims-dcm-discovery-call-audio-from-acm163-210`;
- boot image SHA-256
  `fbb335715feda30733369a8d6888432b93e5e2f744f5c759c648fdbd9a50d6be`;
- AGM executable SHA-256
  `6c45e0521c24dfc10efc886a150f1a04de89b829f0f41f34ee076c674072c4da`;
- byte-identical retained FastRPC executable SHA-256
  `9508510da0b026576bee90d00fdc0c41dc1afb3b15ceb3ceee68d50f763c94ea`;
- integration commit `e8657b315f935c37d6abfc410a21710daca68604`;
- runner SHA-256
  `6759bc9efd846e51603b73fa83de5dbd964edaa6e6cea2f0ac7edd0fd5f0f610`;
  and
- evidence directory
  `/home/ccheever/n-clear-rung17b-dcm-discovery-call/runs/20260823T112448Z`.

The runner enabled airplane mode through the connectivity service, observed
exactly two current voice records in `POWER_OFF`, and held 25 seconds of radio
isolation. The image placed no call (`dial_ready=0`, `dial_go_sent=0`,
`voice_connected=0`). Its graph sequence then:

1. fetched and rejected protected tags in both pre-graphs;
2. prepared and prime-started the RX control-plane graph without changing an
   output route;
3. applied only the exact 17-control handset microphone route;
4. read the live TX map as two channels, mask `0x00000006`, updated the TX AIF
   media configuration, and prepared TX successfully;
5. rechecked RX protection, then applied only `aw_dev_0_prof=Receiver`,
   `aw_dev_0_switch=Enable`, and `aw_dev_1_switch=Disable`; and
6. started TX and passed both post-start protection guards.

The independent direction records report RX route `receiver-earpiece`, session
106, three physical controls, and every readiness field true; TX route
`handset-mic`, session 108, 17 physical controls, and every readiness field
true. The terminal records are:

```text
agm_call_audio_ready ... rx_ready=1 tx_ready=1 two_way_ready=1
agm_call_audio_result setup=verified route=handset-two-way rx_ready=1 tx_ready=1 two_way_ready=1 cleanup_failures=0
```

No `Music`, speaker-diagnostic/protected-speaker marker, protection tag
`0xc0000029`, or Awinic protection module `0x10013d01`/`0x10013d02` appeared.
This proves that the intended unprotected receiver graph and native uplink
graph can be established together; it is not yet an acoustic or live-call
proof. The run restored build 2601281407, slot `_a`, airplane mode 0, both SIMs
`LOADED,LOADED`, and exact stock-kernel SHA-256
`5cb318637c95ee126e37a6ea34a8cee68fd9c64845f1ee83985ec45f233ddec9`.

### Remaining attended Step 2

Reuse Image 210 during an auto-answered call to N-SILVER and independently
verify both directions acoustically: play a known tone near N-CLEAR's mic and
detect it on the peer for TX; inject a known tone through the call and detect
it near N-CLEAR's earpiece for RX. The per-direction records make a clean TX
result usable even if RX fails, without a separate TX-only boot.

Do not arm until N-SILVER (`00339362A000940`) is USB-visible on the Minisforum
and the owner confirms that the acoustic fleet-listener is ready. Preserve the
same lock, serial pin, radio `POWER_OFF` plus 30-second post-observation gate,
receiver-only route, active protection guard, and exact-stock restore. The raw
or protected loudspeaker remains outside authorization.

Offline preparation for that handoff is staged but grants no execution
authority. `scripts/run-n-clear-rung17b-stage2-step2.sh` refuses unless it is
given the exact Image 210 hash, a fresh `GO_IMAGE_210_STEP2` owner token, and
one of two explicit acoustic-readiness contracts. It acquires N-CLEAR and
N-SILVER together (plus N-PINK for automated capture), verifies every serial,
stock build/slot/SIM state, peer operator and idle state, passes the inherited
N-CLEAR lock into the serial-pinned runner, auto-answers N-SILVER only after a
real ringing state, verifies its stock UI's speakerphone selection, and runs
the airplane `POWER_OFF` plus 30-second post-observation gate. Its wrapper postflight
also recovers a returned fastboot device if needed and independently requires
the exact stock kernel, airplane mode 0, and both N-CLEAR SIMs loaded.

The automated option uses one bounded stock AAudio recorder on N-SILVER for
the TX listening point and one on N-PINK near N-CLEAR's earpiece for RX. It
defines separate five-second 1 kHz windows after peer connection and pipes
each volatile WAV through `tools/rung17b/detect_pcm_wav_tone.py`; raw PCM is
never retained in host evidence and the phone-side temporary files are
deleted. The detector reuses rung 11's 100 ms Hann-window method, defaults to
the same -30 dBFS threshold, checks stereo channels independently, and emits
only bounded aggregates. The attended mode instead records independent,
nonce-bound TX and RX heard/not-heard results. The automated N-SILVER recorder
still needs its first in-call concurrency check. If stock Android rejects that
concurrent peer recording, the wrapper records only the TX acoustic direction
as `inconclusive` with the recorder status and continues to require the native
TX graph, independent N-PINK RX capture, all safety gates, and exact-stock
restore. It never interprets a missing TX recording as a negative acoustic
result.

N-PINK is shared with the independent rung-20 suspend/wake lane, which may
temp-boot it repeatedly. USB enumeration therefore proves only transport
presence: it is never evidence that the acoustic recorder is positioned or
available. A Step-2 arm requires a new explicit owner relay naming either
`attended-listen` or a coordinated `tone-detect` window; while held, even a
visible N-PINK permits read-only checks only.

### 2026-08-23 tone-detect arm: pre-call IMS result

The owner explicitly selected the coordinated `tone-detect` mode. Transaction
`/home/ccheever/n-clear-rung17b-dcm-discovery-call/step2-transactions/20260823T214121Z`
acquired all three phone locks and ran exact Image 210, producing native
evidence at
`/home/ccheever/n-clear-rung17b-dcm-discovery-call/runs/20260823T214124Z`.
The safety result remained clean: the reducer independently recovered
`rx_ready=1`, `tx_ready=1`, `two_way_ready=1`, receiver profile verified,
three receiver controls, 17 handset-mic controls, six absent protection
checks, zero forbidden markers, and zero cleanup failures.

This boot did not place a call. IMS WDS start returned QMI error 14 on every
attempt and ended `passive-connect-invalid`; the terminal call state was
`prerequisites_ok=0 imsa_status=2`. Consequently `dial_go_sent=0`, N-SILVER
never rang, and the peer monitor correctly reported
`runner_completed_without_ring`. Both acoustic directions are therefore
infrastructure-inconclusive/not attempted; N-SILVER recorder concurrency was
not exercised. No tone window or WAV capture began.

The wrapper restored N-CLEAR to build 2601281407, slot `_a`, exact stock-kernel
SHA-256 `5cb318637c95ee126e37a6ea34a8cee68fd9c64845f1ee83985ec45f233ddec9`,
airplane mode 0, and `LOADED,LOADED`. A lock-coordinated postflight found all
four temporary recorder/WAV paths absent from N-SILVER and N-PINK. Do not
interpret this as an RX or TX acoustic failure, and do not retry without a new
explicit owner relay.

Forensics ruled out a Stage-2 regression in the Stage-1 general-data
decoupling. Image 210's exact built-in `expose-qmi-cellular` binary has SHA-256
`7d0a40eefbffe094bbcdf3d8ae86b037cc163665f3075155119436913d0a7958`
and contains the compiled `skipped-tmobile-stage1` path. The failing
prerequisite was the separate `ims_wds=1`; the adjacent general-data failure
record was noncausal. The current local `main` is not descended from the
Stage-1 decoupling commit even though Image 210's Builder-2 lineage is, so any
future rebuild must explicitly preserve that lineage.

### 2026-08-23 single corrected-isolation retry: repeated IMS throttle result

The host runner now records `poweroff_verified`, starts a fresh timer at that
observation, waits 30 seconds, and separately records `isolation_complete`.
Runner SHA-256
`d4fcced947627f494cd14dcbdad0595e26f820e00df6db83ee9dc113300810fd`
is pinned by wrapper SHA-256
`984b3754a22d69bf9a3b466c505f2691b486514a1b0a7541b9698704eae998ab`;
Image 210 remains unchanged at
`fbb335715feda30733369a8d6888432b93e5e2f744f5c759c648fdbd9a50d6be`.

The one authorized retry is transaction
`/home/ccheever/n-clear-rung17b-dcm-discovery-call/step2-transactions/20260823T215242Z`
with native evidence
`/home/ccheever/n-clear-rung17b-dcm-discovery-call/runs/20260823T215245Z`.
It observed POWER_OFF at `21:52:48Z`, completed isolation at `21:53:18Z`, and
did not begin fastboot boot until `21:53:30Z`. Despite that corrected gate,
all eight IMS WDS Start attempts again returned QMI error 14 and ended
`passive-connect-invalid`, `ims_wds=1`, `prerequisites_ok=0`, and
`imsa_status=2`. No dial authorization was sent, N-SILVER never rang, and no
tone window or WAV recording began. TX and RX acoustic results remain
infrastructure-inconclusive/not attempted.

The independent native graph result again passed `rx_ready=1`, `tx_ready=1`,
`two_way_ready=1`, all six protection-absent checks, zero forbidden markers,
and zero cleanup failures. N-CLEAR returned to exact stock with airplane mode
0 and both SIMs loaded; all four temporary recorder/WAV paths were absent and
all three locks were free. Do not retry again until the IMS throttle expiry
window has been deliberately waited out and the owner issues new authority.

The retained admin-PDN alternative is excluded by an ordered comparison with
successful Stage-1 run `20260823T055145Z`. Both failed runs and Stage 1 bound
admin WDS IPv4/IPv6 on mux 1, returned call-capability success for both,
received `admin_wds phase=start status=0 qmi_error=0`, immediately observed
status 2, and ended `admin_wds result=connected ... family=ipv6
subscription=global`. All three then prepared IMS control on mux 2 and both
IMS-family clients in the same order. Stage 1 next received and acknowledged
the IMS-DCM PDP-activate request and its first IMS WDS Start succeeded; both
failed runs recorded zero DCM activations and every IMS Start returned error
14. The failing state is therefore after the healthy admin PDN, consistent
with network/modem IMS state rather than the old missing-`linkloca` port-plan
bug.

N-CLEAR remains untouched on exact stock. Three read-only samples found both
voice records registered (`mVoiceRegState=0`) and the stock T-Mobile IMS PDN
CONNECTED, with build 2601281407, slot `_a`, airplane mode 0, and both SIMs
loaded. Leave it in this state for approximately 45–60 minutes from the
`21:56:34Z` stock-kernel restoration before even considering another arm; a
new explicit owner relay is still mandatory.
