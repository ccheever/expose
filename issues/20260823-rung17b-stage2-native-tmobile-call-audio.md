# Rung 17b Stage 2 — native T-Mobile call audio (AudioReach/AGM two-way voice)

**Opened:** 2026-08-23
**Status:** open (multi-cycle build; needs attended acoustic verification)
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

- Precede every armed native run with a stock **airplane-mode de-register**
  (`settings put global airplane_mode_on 1` + broadcast, wait ~25 s) so the IMS
  WDS Start does not get qmi_error 14 (stale IMPU binding); clear airplane mode
  after stock restore. Or implement clean native IMS teardown to remove the need.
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

### Remaining integration (the multi-cycle build)

The Image-205 speaker-protection boundary must not be weakened by assumption.
The retained AGM hash has a compiled-in rejection and no runtime override, so
every safe next experiment requires explicit authorization for a new bounded
binary from the already pinned open AudioReach source closure. In preferred
order:

1. **TX-only proof (recommended first):** keep the handset RX graph as the
   unstarted control-plane half, because open AudioReach PAL commit
   `88ad5461a87735124c2daa321a114c5806445e4b` sets the VCPM VSID on the RX
   hostless session before TX channel info and prepare.
   Configure and start the handset-mic TX graph, but do not apply the physical
   receiver controls or start RX. Independently record the result on the peer.
   This does not energize either receiver or protected speaker and proves native
   uplink call audio, but cannot complete the two-way rung.
2. **Receiver RX plus TX:** use the now statically validated handset
   earpiece/receiver graph and the Awinic device-0 `Receiver` profile for a
   bounded native two-way proof. Retain the pre/post runtime tag rejection; any
   SP/VI/CPS tag is still a hard pre-dial failure. This is the preferred path to
   full Stage-2 credit.
3. **Raw Awinic speaker only with explicit owner sign-off:** rung-11 Image 287
   drove the same amp for an approximately six-second bounded tone, but sustained
   unprotected call-level output is a different risk. No such run may occur
   without owner approval of the exact image, duration, level, stop condition,
   and attended recovery plan. Do not disable the guard autonomously; importing
   stock PAL's proprietary calibration/VI/CPS owner is also ineligible.

Offline-only preparation while that owner decision is pending has produced an
unbuilt route-selectable source candidate; it has not produced or booted a new
target binary. Its `handset-tx-only` mode prepares the handset RX control-plane
graph but starts only TX and compiles in only the exact 17-control stock
`handset-mic -> amic_1_3` route. Its `handset-two-way` mode adds only the three
controls in stock `voice-handset-tmus -> handset`: Awinic device 0 uses the
`Receiver` profile and is enabled, while device 1 is disabled. Retained
2601281407 resource-manager configuration independently confirms handset RX as
48 kHz, two-channel, 32-bit on `MI2S-LPAIF-RX-PRIMARY` with
`handset_protection_enabled=0`, and voice handset-mic TX as 48 kHz, two-channel,
16-bit on `CODEC_DMA-LPAIF_RXTX-TX-3`. Both candidate modes omit the
speaker-protection CKV. Both graphs must prepare and pass a second fail-closed
SP/VI/CPS tag inspection before any physical mixer control is changed; TX-only
never starts RX. The legacy speaker diagnostic still cannot pass its guard.

After either safe binary reaches its ready marker unarmed, boot it on N-CLEAR
(precede with the airplane de-register) during an auto-answered call to the
commandeered stock peer and prove live-VSID bind. For the full receiver-route
case, perform the **acoustic two-way test** (per owner's fleet-listener idea):
peer on speakerphone; RX = peer plays a tone into the call, record near N-CLEAR's
earpiece; TX = play a tone near N-CLEAR's mic, record on the peer. Detect the
tone in both directions with the rung-11 1 kHz Hann-window detector.
