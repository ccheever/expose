# Rung 11 "Sound" Phase 1 — ADSP up, ALSA card does NOT enumerate

Status: Open (Phase 8). Sound probe runs and `-EPROBE_DEFER`s. Stub,
lpass-cdc, and wcd9378 are already bound on this image. Remaining named
codec is `wsa-codec2`; DT also has `qcom,wcn-bt`.
Opened: 2026-08-12
Updated: 2026-08-16 (Phase 8)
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

## Phase 1b (2026-08-12) — complete module closure; blocker moved to LPASS clocks

Image `...-202`, boot.img sha256
`a7f05621143b1932c8d22eb7f95b54ec5ca4c8b7080a6a6e18e96c663b54311e`. Staged the
COMPLETE vendor `modules.load` audio closure (42 modules incl. `pdr_interface`,
`audpkt_ion`, `pinctrl_lpi`, `mbhc`, `wcd9xxx`, `swr_dmic/haptics`,
`wsa883x/884x`, `wcd938x(+slave)`, `wcd939x(+slave)`, `wcd9378(+slave)`,
`lpass_bt_swr`, `tfa98xx`, all `lpass_cdc_*_macro`, …) in vendor order, 6 passes.
Also fixed the Phase-1a log-capture gap: tinymix/tinyplay stdout+stderr now
stream to the ACM log directly from the verb (`event=payload_tool_output`),
independent of the 2048-byte `read-file-chunks` cap that swallowed them before.

Results:

1. **Module-symbol completeness SOLVED.** All 42 modules load (every `mod_*`
   present, including `machine_dlkm`); the Phase-1a `Unknown symbol` cascade
   resolves across passes. The Awinic `aw882xx` amp even probes on i2c
   (`aw_dev_parse_sound_channel_dt` on 6-0034/6-0035). GPR↔ADSP is up
   (`Adding GPR dev: gprsvc:spf_core:2:3`).
2. **Card still does NOT enumerate.** `/proc/asound/cards` = "no soundcards",
   `/dev/snd` absent. tinyplay `-D0 -d{0,1,2,3}` all exit status=1:
   "cannot open device (N) for card (0): No such file or directory".
3. **Exact blocker (named).** The AudioReach card-registration path advances:
   ALSA core inits, then `spf_core_add_child_devices: enumarate machine driver`
   (on AudioReach the machine platform device is created by `spf_core`, not a
   plain DT match). It then fails on FOUR device links to LPASS audio
   clock-provider supplier devices, so `snd_soc_register_card` is never reached:
     - `spf-core-platform … Failed to create device link with soc:bt_swr_mclk_clk`
     - `… soc:bt_swr_mclk_clk_2x`
     - `… soc:wsa_core_clk`
     - `… soc:wsa_core_tx_clk`
   No `snd_soc`/ASoC/`register_card`/EPROBE_DEFER messages appear at all — the
   machine card probe never completes because these clock supplier devices are
   not registered.

So the blocker has moved one layer down the stack: from "module-symbol
completeness" (solved) to "the LPASS audio clock providers the machine driver's
spf_core enumeration depends on are absent." This is NOT yet the ACDB/graph
question — the card must register first.

### Phase 1c / next

1. Register the four missing clock suppliers `soc:bt_swr_mclk_clk`,
   `soc:bt_swr_mclk_clk_2x`, `soc:wsa_core_clk`, `soc:wsa_core_tx_clk`. These are
   LPASS audio clocks. Determine their provider: likely the Q6 audio clock path
   (`audio_prm`/q6prm registers LPASS core clocks once the ADSP APM is ready —
   note the transient `adsp_loader_dlkm: Unknown symbol spf_core_is_apm_ready`),
   and/or a LPASS/soundwire-mclk clock-controller DT node the acm-163 DTB may
   lack or that has no bound driver. Next probe should dump on-device:
   `/proc/device-tree/soc` audio clock nodes, `/sys/bus/platform/drivers` for the
   LPASS audio clock-controller + its unbound devices, `/sys/kernel/debug/clk`
   for the `*_swr_mclk`/`wsa_core*` clocks, and `/sys/bus/soundwire` enumeration.
2. Once those clocks register and `snd_soc_register_card` fires (card enumerates,
   `/dev/snd` + `/proc/asound/pcm` populate), the ORIGINAL ACDB/graph question
   finally becomes testable via bare `tinyplay` to the speaker FE.

## Phase 1c (2026-08-12) — clock gap root-caused to ADSP APM / audio PD not ready

Image `...-203`, boot.img sha256
`2eb9b043fdcc00dd105b765bc8fa3725b0306630c1a26b4d61db5577d9670169` (same
complete module closure; payload swapped to a clock/APM/PD diagnostic dump).

Dumped evidence:

- **Clock suppliers exist and are bound (cause 2 REFUTED).** All four supplier
  platform devices exist (`/sys/bus/platform/devices/soc:{bt_swr_mclk_clk,
  bt_swr_mclk_clk_2x,wsa_core_clk,wsa_core_tx_clk}`), their DT nodes exist
  (`/proc/device-tree/soc/…`), and they are bound to the `audio-ref-clk` driver.
- **But the clocks are not functionally registered.** `clk_summary` has ZERO
  `wsa`/`swr` clocks (only rate-0 `audio_lpass_mclk*` + `lpass_audio_hw_vote_clk`,
  all "deviceless"). So `audio-ref-clk` bound but never produced the real
  `wsa_core`/`bt_swr_mclk` clocks.
- **Soundwire never came up.** `/sys/bus/soundwire/devices` = 0 entries,
  `/sys/bus/soundwire/masters` absent. The slave DRIVERS are registered
  (wcd9378-slave, wcd938x/939x-slave, wsa883x/884x, swr-dmic) but no bus/master
  and no enumerated devices.
- **GPR to the ADSP audio services is UP:** `Adding GPR dev: gprsvc:q6prm:2:7`,
  `gprsvc:spf_core:2:3`, `gprsvc:audio-pkt:2:17`.
- **ROOT CAUSE — ADSP APM never ready.** `spf-core-platform:
  __spf_core_is_apm_ready: send_command ret` then `__spf_core_is_apm_ready: 90
  callbacks suppressed` — the kernel polls the ADSP Audio Process Manager and it
  never answers ready. `audio_prm`/`adsp_loader` gate on `spf_core_is_apm_ready`;
  `q6_notifier` gates on `audio_pdr_service_register`. There is NO
  service-locator / servreg / PDR / qrtr / pd-mapper activity in the log at all,
  so the ADSP AUDIO PROTECTION DOMAIN is never located/started, APM never comes
  up, and `audio_prm` therefore never registers the LPASS audio reference clocks.
  That cascades: no wsa/bt_swr clocks -> no soundwire masters -> 0 codec devices
  -> spf_core device-link creation fails -> no snd_soc_register_card -> no card.
- Secondary (likely benign) DT note:
  `va-macro@7660000: could not get #gpio-cells for /soc/interrupt-controller@…`.

Card verdict unchanged: `/proc/asound/cards` = "no soundcards", `/dev/snd`
absent, `tinyplay -D0 -d0` status=1. The ACDB/graph question is still one layer
away — the audio PD/APM must come up first.

### NAMED BLOCKER

The ADSP audio Protection Domain (which hosts the AudioReach APM) is never
located or started because nothing provides the protection-domain service
mapping — no `pd-mapper` / service-locator / QRTR path exists in the stage0
image. Without APM ready, `audio_prm` never registers the LPASS audio reference
clocks, so soundwire/codecs/machine-card never come up. (Confirms the prior
research flag that the audio PD / pd-mapper was a secondary bring-up risk, and
the coordinator's cause 1.)

### Phase 2 shape (userspace audio-PD bring-up)

1. Stand up the protection-domain path so the ADSP audio PD/APM is located:
   `qrtr` (kernel IPC-router + `qrtr-ns`), `pd-mapper` (with this SoC's PD-map),
   and likely `rmtfs`. These are small userspace daemons, staged like other
   stage0 tools (static aarch64) and launched from the payload before the audio
   module load settles. Success = `spf_core_is_apm_ready` true.
2. Once APM is ready, `audio_prm` registers `wsa_core_clk`/`bt_swr_mclk_clk`
   (visible in `clk_summary`), soundwire masters enumerate, codecs probe,
   `machine_dlkm` device links succeed, and `snd_soc_register_card` fires ->
   `/dev/snd` + `/proc/asound/pcm` populate.
3. THEN the long-awaited ACDB/graph question becomes testable: does a bare
   `tinyplay` to the speaker FE make sound without AGM/PAL/GSL + ACDB?

## Phase 2 (2026-08-12) — service-locator path stood up; PD/clock/soundwire now WORK

Image `...-204`, boot.img sha256
`29bfdd609acd78880f2312fc548106d7ec1fe2a97f953973f7c12d87955f82e6`.

Discovery that reshaped the fix: the base acm-163 closure ALREADY loads `qrtr.ko`,
`qmi_helpers.ko`, `qcom_glink.ko`, `qcom_smd.ko`, `rproc_qcom_common.ko` as vendor
modules (QRTR works as a module even though `CONFIG_QRTR` is off in-kernel — GKI
KMI), and `pdr_interface`/`q6_pdr` load fine. So NO kernel rebuild was needed. The
only missing kernel piece was **`qrtr-smd.ko`** (the QRTR<->glink transport to the
ADSP; absent from base — the reason Phase 1c had zero qrtr activity), plus the
userspace **pd-mapper**. Also: the ADSP firmware already ships the PD map as
`/lib/firmware/adspua.jsn` (`subdomain: audio_pd`, qmi_instance_id 74), which
pd-mapper reads directly.

Added: `qrtr-smd.ko` to the closure; `pd-mapper` cross-compiled static-aarch64
(linux-msm/qrtr libqrtr + linux-msm/pd-mapper, lzma stubbed since only plain .jsn
is used); a fixed-purpose `run-pd-mapper` daemon-launch verb in expose-tool
(fork+exec, PDEATHSIG-bounded); payload launches pd-mapper then waits and re-probes.

Results — the Phase-1c blocker is RESOLVED:

- **Service locator live.** PDR now performs service lookups (Phase 1c had none):
  e.g. `PDR: service lookup for msm/adsp/charger_pd:tms/servreg` (a non-audio PD).
- **LPASS audio clocks now register WITH consumers** (Phase 1c: zero, deviceless):
  `clk_summary` shows `wsa_core_clk`/`wsa_tx_core_clk` consumed by
  `lpass-cdc-clk-rsc-mngr`, `bt_swr_mclk_clk`(+`_2x`) consumed by
  `soc:spf_core_platform:lpass_bt_swr@6CA0000`, and `lpass_audio_hw_vote`/
  `lpass_core_hw_vote` voted by `va_swr_ctrl`/`rx_swr_ctrl`/`bt_swr_mstr`.
- **Soundwire enumerated** (Phase 1c: 0 devices): `/sys/bus/soundwire/devices` =
  swr1, swr2, swr4 (buses) + `wcd9378-slave.1001170223/…224` — the WCD9378 codec
  came up on soundwire.

Remaining gate (still no card):

- **No `snd_soc_register_card` / ASoC message at all** — the machine card
  enumeration never completes. Two proximate causes:
  1. **APM not confirmed ready.** `spf-core-platform: __spf_core_is_apm_ready:
     send_command ret` keeps polling; no APM-ready/audio_pd-UP success is logged.
     The audio PD is located and clocks came up, but the AudioReach graph service
     (APM) on the ADSP audio PD is not answering ready — the audio user-PD may not
     be started/loaded (adsp_loader / a PD-start trigger), or needs more dwell.
  2. **WSA speaker amps did not enumerate on soundwire.** Only WCD9378 appears;
     no `wsa883x`/`wsa884x` soundwire slaves — the speaker-path codec is absent,
     so the machine card's speaker DAI link can't complete.
- `spf_core` still logs fw_devlink `Failed to create device link (0x180)` to the
  clock devices (bt_swr_mclk, wsa_core, rx/tx/va_core, vote_lpass_*), though the
  clocks themselves now work with real consumers — likely non-fatal INFERRED
  (SYNC_STATE_ONLY) links rather than the true blocker.

Card verdict unchanged: `/proc/asound/cards` = "no soundcards", `/dev/snd` absent,
`tinyplay -D0 -d{0,1,2}` status=1. But the stack advanced an entire layer.

### Phase 3 shape

1. Get APM ready: confirm the ADSP audio user-PD is actually STARTED (not just
   located) — check adsp_loader's audio-image load path and whether a PD-start or
   longer settle is needed; verify pd-mapper answers the audio_pd (not just
   charger_pd) lookup. Bump the payload dwell (25s -> 60s) as a cheap first test.
2. Bring up the WSA soundwire path so wsa883x/wsa884x enumerate (the wsa_swr
   master + its clocks) so the speaker codec is present for the card's DAI links.
3. Once APM is ready and codecs are complete, `snd_soc_register_card` should fire
   -> `/dev/snd` + `/proc/asound/pcm` populate -> the bare-`tinyplay` ACDB verdict
   is finally testable.

## Phase 3 (2026-08-12) — 60s dwell + boot_adsp trigger; APM still not ready

Image `...-205`, boot.img sha256
`ccc2fa5e9f44887d2d10b219e4e5d21d0e371e4ad379d6877f4f53eb15578dc0`. Payload:
launch pd-mapper, exercise the `adsp_loader` `boot_adsp/boot` trigger, wait 60s,
then dump APM/servreg/audio_pd state + re-check the card.

Results:

- **60s dwell does NOT get APM ready.** 30x `spf-core-platform:
  __spf_core_is_apm_ready: send_command ret`, and `prm_gpr_send_pkt: apm ready
  check not done` (alongside a "check done") — the PRM/spf poll APM and it never
  confirms ready. `/sys/kernel/snd_card/card_state` = 0 both before and after.
- **`boot_adsp/boot` write returns EINVAL (errno 22).** The node exists
  (`/sys/kernel/boot_adsp/{boot,ssr}`) but plain "1" is rejected — `adsp_loader`'s
  `adsp_boot_store` wants a specific format ("failed to read boot info from
  string"). adsp_loader strings show it LOADS the ADSP audio image
  ("Load ADSP with fw name %s", "Q6 image loading failed", "rproc set firmware
  failed", "Device tree information missing", "ADSP state = %x").
- **No successful `audio_pd` servreg lookup is logged** — only the benign
  `PDR: service lookup for msm/adsp/charger_pd … failed: -6` (charger_pd isn't in
  the map). Need to confirm pd-mapper actually answers the `audio_pd` (adspua.jsn)
  lookup, not just that PDR sent one.
- No regression: clocks (`clk_wsa` 2 hits, `clk_bt_swr` 6 hits) and soundwire
  (5 devices incl. WCD9378) remain up. Still `no soundcards`, `/dev/snd` absent,
  `tinyplay` status=1, zero `snd_soc_register_card`.

Note on gate 2: N-SILVER's speaker amp is the **Awinic AW882xx on i2c** (probed at
6-0034/6-0035 in Phase 1b), NOT a WSA soundwire amp — so the machine card should
bind AW882xx for the speaker DAI. But that only matters once the card registers;
the current wall is entirely APM readiness (no snd_soc_register_card is reached).

### The wall (precise)

Every layer up to the ADSP audio graph service now works: modules, QRTR service
locator, PDR, LPASS audio clocks (with real consumers), soundwire, and the WCD9378
codec. The one remaining gate is that the **AudioReach APM (the graph manager
service running in the ADSP audio user-PD) never confirms ready**, so spf_core
never enumerates the machine driver and `snd_soc_register_card` is never called.
A longer dwell does not fix it, so APM is genuinely not starting — not just slow.

### Phase 4 shape

1. Start the ADSP audio user-PD / APM. Two concrete threads:
   a. Get the `adsp_loader` `boot_adsp/boot` trigger to fire with the correct
      input format (source-level: what `adsp_boot_store` parses) — it loads the
      ADSP audio image ("Load ADSP with fw name"), which likely starts the
      audio_pd/APM. It currently fails EINVAL on "1".
   b. Confirm pd-mapper answers the `audio_pd` (adspua.jsn) servreg lookup end to
      end (add a qrtr/servreg trace; verify the kernel PDR gets an audio_pd "UP"
      indication), since a located-but-not-started PD would explain a silent APM.
   c. Consider whether the audio_pd needs the vendor ADSP audio image / a
      device-tree audio node the acm-163 DTB may lack (adsp_loader logs
      "Device tree information missing").
2. Once APM confirms ready and the card registers (`/dev/snd` + `/proc/asound/pcm`
   populate), bind the AW882xx i2c speaker codec for the machine card's speaker
   DAI (not a WSA slave), then run the bare-`tinyplay` ACDB verdict.

## Phase 4 (2026-08-12) — boot trigger fires but adsp_load_fw fails (legacy APR path); lead 1 ruled out

Image `...-206`, boot.img sha256
`ee7762331461892a53c8e74b1fd4e832253fedc64af226a7c6c954aa13902dcf`.

Source finding (audio-kernel `dsp/adsp-loader.c`, cloned from
git.codelinaro.org clo/main): the ADSP audio image does NOT auto-load —
`adsp_loader_probe` only `INIT_WORK`s `adsp_load_fw`; writing BOOT_CMD (1) to
`/sys/kernel/boot_adsp/boot` schedules it. The Phase-3 EINVAL was SPURIOUS:
`write_sysfs_line` writes the value then a second `"\n"` write; the first "1"
reaches `adsp_boot_store` (sscanf→1) and triggers the load, the trailing "\n"
fails sscanf → EINVAL. So the trigger DID fire in Phase 3; its result just used
`__func__=adsp_load_fw` and my grep (pattern "adsp_loader") missed it.

Phase-4 captured the actual `adsp_load_fw` result:

    adsp-loader soc:qcom,msm-adsp-loader: adsp_load_fw: ADSP state = 0
    adsp-loader soc:qcom,msm-adsp-loader: adsp_load_fw: failed to read adsp state
    adsp-loader soc:qcom,msm-adsp-loader: adsp_load_fw: Q6 image loading failed

So the trigger fires but the load FAILS: with `qcom,proc-img-to-load` absent it
falls through to the LEGACY APR path (`apr_get_q6_state`), which is unavailable
on this AudioReach/GPR device (`CONFIG_QCOM_APR` unset) → "failed to read adsp
state" → "Q6 image loading failed". **This legacy adsp_loader boot path is the
wrong mechanism for GPR/AudioReach — lead 1 is ruled out.** APM still not ready
(20x `__spf_core_is_apm_ready: send_command ret`, `prm_gpr_send_pkt: apm ready
check not done`), card still absent (`no soundcards`, `/dev/snd` missing,
`tinyplay` status=1), zero `snd_soc_register_card`.

### Where the wall stands after 4 phases

Everything up to the ADSP audio graph service works: 42-module closure, QRTR
service locator (qrtr-smd + pd-mapper), PDR, LPASS audio clocks (with consumers),
soundwire, WCD9378 codec. The remaining gate is unchanged and now sharply scoped:
the AudioReach **APM (graph manager in the ADSP audio user-PD) never confirms
ready**, and it is NOT started by the legacy adsp_loader boot trigger. On
AudioReach/GPR the audio user-PD is expected to be spawned by the ADSP root_pd in
response to the PDR/servreg client locating the `audio_pd` service — so the open
question is whether pd-mapper actually answers the `audio_pd` (adspua.jsn) lookup
end-to-end and whether the kernel PDR then drives the audio_pd UP.

### Phase 5 (2026-08-12) — APM-up was already in Phase 4; wall is unbound sound device

Image `...-207`, boot.img sha256
`10445af2f724a9e3deb5ed553939ba7efe2e9a1aa92b4c5eaaadc0b69f5a71f5`.
Run `20260812T215209Z`.

The Phase-4 write-up was wrong about APM: the same log already had
`spf_core_add_child_devices: apm is up` plus `spf_core_callback: sucess
response received`. Phase 5 reproduced that at ~5.6s. The remaining wall is
the machine card, not APM:

- `soc:spf_core_platform:sound` exists (`of_node`,
  `supplier:platform:soc:vote_lpass_audio_hw`, `waiting_for_supplier=0`).
- `sun-asoc-snd` is registered but its sysfs dir has only `module` + `uevent`
  (no bind attrs, no bound device).
- `drivers_probe` of the sound name returns ENODEV; `bind` is ENOENT.
- Still `--- no soundcards ---`, `/dev/snd` absent, tinyplay status=1.
- AW882xx i2c 6-0034/6-0035 **are** bound to `aw882xx_smartpa`.
- Stock Android binds this same device name to the same `sun-asoc-snd` driver
  and has `controlC0` plus many PCMs.

### Phase 6 (2026-08-12) — match is perfect; probe still never runs

Image `...-208`, boot.img sha256
`44758d311186a194037baca127ce64b41f3aba1d8fda7323c8c9c20958e118e2`.
Run `20260812T222003Z`.

- sound `modalias=of:NsoundT(null)Cqcom,sun-asoc-snd`,
  `OF_COMPATIBLE_0=qcom,sun-asoc-snd` (hex `qcom,sun-asoc-snd\0`). DT
  decompile of vendor_boot DTB agrees: `compatible = "qcom,sun-asoc-snd"`.
- of_node is the full machine node (`asoc-codec`, `asoc-codec-names`,
  `qcom,audio-routing`, `fsa4480-i2c-handle`, `qcom,model`, …).
- `lpass-cdc` **is bound** to `lpass-cdc` (children rx/tx/va-macro,
  `wcd9378-codec`). `lpi_pinctrl` exists (`gpiochip7`). Both
  `vote_lpass_{audio,core}_hw` are bound to `audio-ref-clk`.
- `lpass_audio_hw_vote` is a live clk with consumers (lpass-cdc, lpi_pinctrl,
  bt_swr, macros). The **sound device is not among them** — `clk_get` never
  ran.
- `driver_override=sun-asoc-snd` write succeeded. `drivers_probe` of both
  `soc:spf_core_platform:sound` and `sound` still ENODEV (the
  write-file-line helper also writes a trailing `\n` store, so the errno may
  be from that second write). `uevent add` = EINVAL. After the kicks the
  driver dir is still only `module`+`uevent`; no `snd_soc_register_card`, no
  "failed to get", no "deferred probe pending".
- Card verdict unchanged: no `/dev/snd`, tinyplay cannot open pcm 0,0 / 0,1 /
  0,12.

Stock contrast (same phone, same device name): `sun-asoc-snd` contains
`soc:spf_core_platform:sound`, `lpass-cdc` is bound, `/dev/snd/controlC0` and
playback PCMs exist, and `audioadsprpcd audiopd adsp` + `adsprpcd rootpd adsp`
are running. Those daemons are **not** required for APM-up on this image
(APM already answers), but they may be what makes `sun-asoc-snd` actually
probe on stock.

## Phase 7 (2026-08-16) — probe runs and defers; asoc-codec-names named

Image `...-209`, boot.img sha256
`4a69fd78d546f24ca61d659e06176b589091b4c496f1a9613e1f1317e98dd6bc`.
Run `20260816T192157Z`. Added `btfmcodec.ko` (machine_dlkm softdep),
`write-file-text` (single store), `load-ko-optional` of unused
`qti-fixed-regulator.ko`, and dumps that Phase 6 could not take (quoted
kmsg needles were tokenized as extra args).

Results:

- **`devices_deferred` = `soc:spf_core_platform:sound`.** Kernel also logs
  `platform soc:spf_core_platform:sound: deferred probe pending`. Probe
  *does* run and returns `-EPROBE_DEFER`. This was not an attach/match bug.
- **`write-file-text` to `drivers_probe` of the full name succeeded.**
  After the kick the device is still deferred; no `snd_soc_register_card`,
  no bind. The Phase-6 ENODEV was the trailing-newline second write.
- **`asoc-codec-names`** (NUL-separated): `msm-stub-codec.1`, `lpass-cdc`,
  `wcd9378_codec`, `wsa-codec2`. `qcom,model` = `kera-qrd-snd-card`.
  Three `asoc-codec` phandles (`0x4c7`, `0x4ce`, `0x639`).
- **fsa4480 is bound** (`0-0042` → `fsa4480-driver`). `wcd_usbss_i2c` and
  `btfmcodec` are loaded. `lpass-cdc` is bound. AW882xx still bound.
- Stock contrast (same boot after recovery): `soc:qcom,msm-stub-codec` is
  bound to `msm-stub-codec`; `lpass_cdc_wsa{,2}_macro` drivers have no
  bound device (same as expose); soundwire is still only WCD9378 (no WSA
  slave). So `wsa-codec2` is not a missing WSA amp. The distinctive stock
  device expose has not yet dumped is **`soc:qcom,msm-stub-codec`**.

## Phase 8 (2026-08-16) — stub-codec already bound; deferral is elsewhere

Image `...-210`, boot.img sha256
`1c135f38be51ed9d70f7d71918271cd2f60c0b897b9a2656b9cebc41ab40601f`.
Run `20260816T193738Z`.

The three phandle codecs are **already up** on this image:

- `soc:qcom,msm-stub-codec` is bound to `msm-stub-codec` (same as stock).
- `soc:spf_core_platform:lpass-cdc` is bound to `lpass-cdc`.
- `wcd9378-codec` is bound to `wcd9378_codec`.

`drivers_probe` of stub then sound both succeeded as stores. The sound
device stayed on `devices_deferred`. Zero `register_card` / `phandle` /
`dailink` messages. Still `--- no soundcards ---`.

Stock contrast: `lpass_cdc_wsa{,2}_macro` are also unbound there, and
soundwire still has only WCD9378, yet stock's card binds. So `wsa-codec2`
is not a missing WSA amp device. Stock does have extra BT ASoC drivers
that this image does not: `bt_fm_swr`, `btfm_slim_codec`, `btpower`. The
sound node has `qcom,wcn-bt`, and `machine_dlkm` carries `btfmcodec_dev`
plus `softdep=pre: btfmcodec`. `btfmcodec.ko` is loaded here, but the
BT SWR/slim codec devices that would register the DAI may not be.

### Phase 9 shape

1. Stage `btpower` + `bt_fm_swr` (and `btfm_slim_codec` if `btpower` is
   already in the inherited closure) so the `qcom,wcn-bt` DAI can appear,
   then retry sound.
2. If still deferred, dump every `asoc-codec` phandle target and the
   machine driver's first `-EPROBE_DEFER` with `dev_dbg` / dyndbg on
   `msm_populate_dai_link_component_of_node`.
3. Once `/proc/asound/cards` is non-empty, run the bare-`tinyplay` ACDB
   verdict. An attended listen is required before claiming rung 11.

## Reusable artifacts (committed)

- `scripts/build-nothing-phone-exact-rung11-audio-from-acm163.sh`
- `scripts/run-n-silver-rung11-audio-probe-attended.sh`
- `src/phase0/nothing-builtin-init/payload/expose-rung11-n-silver-audio-probe-target.rc`
- `expose-tool` verbs `run-tinymix` / `run-tinyplay`
- Staging on Builder 3: `/home/ccheever/expose-audio-stage` (modules + adsp-fw),
  `/home/ccheever/tinyalsa-build` (static tinyalsa + sine).
