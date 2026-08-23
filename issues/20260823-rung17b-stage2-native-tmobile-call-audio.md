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
- Peer for a live connected call: a consenting T-Mobile fleet phone (N-SILVER
  `+16504446497`), compiled literal, never on the console; arm with
  `DISCOVERY_DIAL_ARMED=1`. Keep every run exact-stock-restored.

## Progress 2026-08-23 (foundational build de-risked)

Both open-source audio binaries now **build cleanly** on Builder-2 (the biggest
unknown — that the fully-open AudioReach build works here — is resolved). Saved
durably at `expo-build-1000:~/expose-build/stage2-audio-binaries/`:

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

### Remaining integration (the multi-cycle build)

1. Re-stage `~/expose-audio-stage` (the ~50 audio `.ko` + `adsp-fw/`) from the
   OTA `vendor-erofs-mount` (the prior rung-11 stage is gone from Builder-2).
2. Build-script surgery on
   `build-nothing-phone-nclear-rung17-cellular-probe-from-acm163.sh`: merge the
   audio module union into the modem image's `expose-modules.load` (SMP2P +
   qcom_q6v5 ordering), and stage `expose-agm-call-audio`, `expose-open-adsprpcd`,
   ACDB/QWSP -> `/expose-acdbdata`, `adspua.jsn`, card-def XMLs.
3. Combined recipe: extend the N-CLEAR discovery-call `.rc` with the audio block
   from `expose-rung17b-n-pink-native-call-target.rc` (create-fastrpc-nodes /
   start-open-fastrpc-audio / create-snd-nodes / dma_heap / msm_audio_ion /
   `start-agm-call-audio`), launched alongside `start-qmi-cellular`.
4. Boot on N-CLEAR (precede with the airplane de-register) during an
   auto-answered call to a commandeered stock peer; iterate until the sound card
   enumerates and `agm_call_audio_ready` binds the live call VSID.
5. **Acoustic two-way test** (per owner's fleet-listener idea): peer on
   speakerphone; RX = peer plays a tone into the call, record near N-CLEAR's
   speaker; TX = play a tone near N-CLEAR's mic, record on the peer. Detect the
   tone in both directions (the rung-11 1 kHz Hann-window detector).
