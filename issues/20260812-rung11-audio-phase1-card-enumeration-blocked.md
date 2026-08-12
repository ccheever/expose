# Rung 11 "Sound" Phase 1 — ADSP up, ALSA card does NOT enumerate (module-symbol closure blocker)

Status: Open
Opened: 2026-08-12
Systems: Audio, Product
Device: N-SILVER (Nothing 4a Pro, SM7750, AudioReach/GPR)
Related: LLP 0157 §11 (Sound), LLP 0026 (audio system + mixing policy)

## What was built and run

- Image: `bootimg-exactphone-n-silver-rung11-audio-from-acm163-201`,
  boot.img sha256 `9fb166b03082a251108fead479388ace9cd648cf34705968d696b3a6bfb6dfa7`
  (built on Builder 3 from the acm-163 baseline; replacement kernel
  `235e675bf1934afecbf3f09a4e0c4e7647f9e969f75f0dcf73b010a9d2ab8349`).
- Ordered vendor closure extended: `smp2p.ko` + `smp2p_sleepstate.ko` inserted
  before `qcom_q6v5.ko`, then 24 AudioReach DLKMs appended (197 rows total),
  4 module-load passes. ADSP firmware (`adsp.mdt` + 58 segments/dtb/jsn) staged
  in `/lib/firmware`. Static-aarch64 tinyalsa (`tinyplay`/`tinymix`/`tinycap`)
  plus a bounded 0.8s 48kHz sine embedded. New `expose-tool` verbs `run-tinymix`
  / `run-tinyplay`.
- Ran unattended on N-SILVER via temporary `fastboot boot`; ACM/stage0 log
  captured; phone returned to `device` (build 2601281407, slot _a).

## Empirical results

1. **ADSP boots.** `remoteproc0` = `3000000.remoteproc-adsp`, state `running`;
   kernel: "Booting fw image adsp.mdt, size 8044" then up. The proven recipe
   (smp2p + qcom_q6v5_pas + staged adsp.mdt) reproduces on N-SILVER.
2. **No ALSA card.** `/proc/asound/cards` = "--- no soundcards ---"; `/dev/snd`
   absent; `/proc/asound/pcm` absent.
3. **tinyplay verdict: no sound was even attemptable.** Every `tinyplay -D0 -d{0,1,2}`
   exited status=1 (could not open a PCM — no card). tinymix dump status=1.
   So the ACDB/graph question is NOT yet reached: the first blocker is card
   registration, not a silent-but-open stream.

## Root cause

`machine_dlkm` (the ASoC machine driver that registers the card) fails to load
with a cascade of `Unknown symbol … (err -2)`. It links against a SUPERSET of
codec/amp drivers. The unresolved symbols map to modules that were either not
staged or themselves failed:

- `wcd939x_*` (`wcd939x_dlkm`) — NOT staged.
- `wsa883x_*` (`wsa883x_dlkm`) — NOT staged.
- `wsa884x_*` (`wsa884x_dlkm`) — NOT staged.
- `wcd9378_*` (`wcd9378_dlkm`) — staged but FAILED to load (28 own unknown symbols).
- `lpass_cdc_*` macro symbols — the four `lpass_cdc_*_macro_dlkm` modules also
  failed (20-24 unknown symbols each) even though `lpass_cdc_dlkm` loaded.

Modules that DID come up after multi-pass loading: gpr_dlkm, spf_core_dlkm,
q6_dlkm, audio_prm_dlkm, snd_event_dlkm, adsp_loader_dlkm, swr_dlkm,
lpass_cdc_dlkm, wcd_core_dlkm, aw882xx_dlkm, stub_dlkm. The multi-pass loader
resolves intra-set ordering but cannot resolve symbols from absent modules.

Since the real device loads `machine_dlkm`, those codec/amp modules exist in
vendor_dlkm; the Phase-1 hand-picked 26-module subset simply omitted them.

Full unique missing-symbol set is in the run's `acm.log`
(`machine_dlkm: Unknown symbol …`).

## Phase 2 shape

1. Stage the COMPLETE vendor_dlkm audio module closure derived from the vendor
   `modules.dep`/`modules.load` (add at minimum `wcd939x_dlkm`, `wsa883x_dlkm`,
   `wsa884x_dlkm`, `wcd9378_slave_dlkm`, and all four `lpass_cdc_*_macro_dlkm`),
   not a hand-picked subset. `finit_module` needs every undefined symbol present,
   so completeness (not just order) is the requirement; keep multi-pass for order.
2. Re-run the same probe. Expect the card to enumerate (`/dev/snd`, one or more
   PCM FEs in `/proc/asound/pcm`), then the ORIGINAL question becomes testable:
   does a bare `tinyplay` to the speaker FE make sound without the AudioReach
   userspace (AGM/PAL/GSL) + ACDB? Prior hypothesis (LLP 0026/0156): card opens
   but is silent because the DSP graph is authored from userspace.
3. Only after that, if silent, Phase 3 is the AudioReach userspace + ACDB blob
   (AGM/PAL/GSL) — a much larger vendor-userspace port.

## Reusable artifacts (committed)

- `scripts/build-nothing-phone-exact-rung11-audio-from-acm163.sh`
- `scripts/run-n-silver-rung11-audio-probe-attended.sh`
- `src/phase0/nothing-builtin-init/payload/expose-rung11-n-silver-audio-probe-target.rc`
- `expose-tool` verbs `run-tinymix` / `run-tinyplay`
- Staging on Builder 3: `/home/ccheever/expose-audio-stage` (modules + adsp-fw),
  `/home/ccheever/tinyalsa-build` (static tinyalsa + sine).
