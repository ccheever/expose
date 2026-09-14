# Rung 11 "Sound" Phase 1 — ADSP up, ALSA card does NOT enumerate

Status: Open (Phase 44). Image 253: UBSAN abort/ILL gone;
`agm_session_open` now `SIGSEGV` fault `0x111`. `mc=0 cn=0`.
Card-0 `tinyplay` still timeout-kill.
Opened: 2026-08-12
Updated: 2026-08-17 (Phase 44)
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

## Phase 9 (2026-08-16) — BT ASoC unblocks the card

Image `...-211`, boot.img sha256
`8a5c4d9baba1ccf3b40967f055da56c625dc6df08f5e6bc89e1500e5caea7798`.
Run `20260816T200510Z`.

Staged `rfkill` (GKI) + `smem-mailbox` + `cnss_utils` + `slimbus` +
`slim-qcom-ngd-ctrl` + `btpower` + `btfm_slim_codec` + `bt_fm_swr`.
All of those modules loaded. `soc:bt_wcn6750` bound to `bt_power`.
`6c40000.slim` bound to `qcom,slim-ngd-ctrl`.

**The machine card registered.** `/proc/asound/cards` =
`0 [keraqrdsndcard]: kera-qrd-snd-card`. `sun-asoc-snd` bound
`soc:spf_core_platform:sound`. `devices_deferred` empty. `/proc/asound/pcm`
lists the full FE set (CODEC_DMA playback 0–4, dummy 12, BT proxy 30, …).

`/dev/snd` was still absent, so tinyplay reported "No such file or directory"
even though the card existed. That is a stage0 node-creation gap, not a
missing driver.

## Phase 10 (2026-08-16) — nodes created; PCM opens; write is EINVAL

Image `...-212`, boot.img sha256
`8222e6643a2f7b6e60354a60879bc32249ec7a59505932bba3885cc56d26a150`.
New `create-snd-nodes-optional` verb mknods `/dev/snd/*` from
`/sys/class/sound/*/dev`. Created 39 nodes (`controlC0`, `pcmC0D0p`, …).

`tinyplay` on pcm 0,0 / 0,1 / 0,2 / 0,3 / 0,4 / 0,12 now **opens** and
then fails: `cannot read/write stream data: Invalid argument`, killed at
the 20s bound (`status=0 signal=9 timed_out=1`). This is the original
ACDB/graph question: the FE exists, a bare write does not complete.

`tinymix` with no command printed usage (payload argv was `- -`); that is
not a mixer-open failure.

### Phase 11 shape

1. Dump mixer `contents` (`tinymix contents`) and try enabling the
   speaker/AW882xx path before another tinyplay. Also try the exact
   rate/channels the FE advertises if EINVAL is a format mismatch.
2. If the stream still cannot run, the remaining wall is AudioReach
   userspace (AGM/PAL/GSL) + ACDB — the graph is authored from
   userspace. An attended listen is required before claiming rung 11.

## Phase 11 (2026-08-16) — mixer dump + stereo tinyplay; write still EINVAL

Image `...-214`, boot.img sha256
`db1b54879eb330e329e9b5a86f2cea3c4c0f97a5f5e546fba04c7407c89f1da2`
(run `20260816T211558Z`). `tinypcminfo` on d0–d2 succeeded. Mixer has 296
controls and no `AW882*` / `aw_dev_*` names (stock `mixer_paths_kera_qrd.xml`
`speaker-mono` uses `aw_dev_0_prof`/`aw_dev_0_switch`, which are not on this
card). `apply-speaker-mixer` set 6 ENUMs (`RX_MACRO RX0/1 MUX` → `AIF1_PB`,
`RX INT0/1_*` → `RX0`) and 3 BOOLs (`DAC1`/`DAC2`/`AUX_MIXER`). Stereo 48 kHz
tinyplay on pcm 0,0 still
`cannot read/write stream data: Invalid argument` (`status=0 signal=9
timed_out=1`). tinypcminfo already showed the FE accepts 8–384 kHz / 1–384 ch /
S16, so this is not a format mismatch.

Stock `speaker` mixer path is empty; speaker enable lives in PAL/AGM, not
those DAPM widgets.

## Phase 12 (2026-08-16) — smallest stock agmplay; graph control missing

Image `...-215`, boot.img sha256
`303e657b4a41e4ef8975560c86514219b4c6374c60d07f68283ba357c8e19f4c`
(run `20260816T213917Z`). Staged the bootstrap `linker64` (APEX symlink is
unusable) plus `libc`/`libm`/`libdl`/`ld-android`, vendor `agmplay` /
`libagmmixer` / `libtinyalsa` / `libexpat` / `libc++`, and
`/vendor/etc/backend_conf.xml`. New `run-agmplay` verb.

`agmplay /expose-sine.wav -D 0 -d 0 -num_intf 1 -i CODEC_DMA-LPAIF_RXTX-RX-0`
exec'd (`status=0 signal=0 timed_out=0`) after a linkerconfig warning.
It parsed the backend as `48000, 1, 16` and stopped:

`Invalid mixer control: CODEC_DMA-LPAIF_RXTX-RX-0 rate ch fmt`
`Failed to set device media config`

That control is created by `libagm_mixer_plugin.so` (calls
`agm_aif_set_media_config`). The plugin NEEDED `libagmclient` (binder to
`agmservice` / `libagmipcservice`), not in-process `libagm`. The HW mixer
does expose `CODEC_DMA-LPAIF_RXTX-RX-0 Channel Map` (BYTE) but not
`rate ch fmt`. tinyplay comparison play still write-`EINVAL`. Phone returned
to stock `2601281407`. No attended listen.

### Phase 13 shape

1. Do not treat Phase 12 as a write success. Next bounded step is either
   the AGM mixer/PCM plugin plus the binder `agmservice` it talks to, or
   an in-process `libagm`+GSL path that does not need `hwservicemanager`.
2. Do not expand into PAL as a product mixer. First tone only.
3. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 13 (2026-08-16) — virtual card 100 plugin open fails (-12)

Image `...-216`, boot.img sha256
`a8118f50095670daae0fe9db6b35840da46250fd0039b8a4bc71515e70678743`
(run `20260816T220112Z`). Staged `card-defs.xml`, `libagm_mixer_plugin.so`,
`libagm_pcm_plugin.so`, `libsndcardparser.so`, the in-process `libagm` /
GSL / ACDB closure, and installed `libagm.so` as `libagmclient.so` so the
plugin does not need binder `agmservice`. Payload creates dma-heap nodes
and then runs `agmplay -D 100 -d 100`.

dma-heap: created 8 nodes including `/dev/dma_heap/system`. Audio misc
filter created **0** nodes (`skipped=22`) — `/sys/class/misc` had no
`gpr_channel` / `aud_pasthru_adsp` / `msm_audio_ion` on this probe
(stock has `aud_pasthru_adsp` and `msm_audio_ion` after the HAL starts).

`agmplay` exec'd (`status=0 signal=0 timed_out=0`) and got past
card-defs lookup:

`mixer_plugin_open: failed to open plugin, err: -12`
`mixer_plugin_open - agm_mixer_plugin_open`
`Failed to open mixer`

`-12` is `ENOMEM` (or the plugin's stand-in when `agm_get_aif_info_list`
/ GSL init fails). This is **not** the Phase-12 missing
`rate ch fmt` control: the plugin entry point ran. Card-0 tinyplay still
write-`EINVAL`. Phone returned to stock `2601281407`. No attended listen.

### Phase 14 shape

1. Find why `agm_mixer_plugin_open` returns -12 (missing GPR/ion
   char nodes, ACDB init, or a real allocation failure) and create the
   nodes the in-process GSL path actually opens.
2. Still one bounded play+stop. Do not start `hwservicemanager`.
3. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 14 (2026-08-16) — dedicated-class nodes created; plugin still -12

Image `...-217`, boot.img sha256
`06cc745706ea546a1e28567771f02a9469304ebc0c8ba17159bcd1dad2e36174`
(run `20260816T221708Z`). `create-audio-misc-nodes` now walks `/sys/class`
for the dedicated `aud_pasthru_adsp` / `msm_audio_ion` /
`msm_audio_ion_cma` classes (stock does not put these under misc).

Created:

- `/dev/aud_pasthru_adsp` `490:0`
- `/dev/msm_audio_ion` `489:0`
- `/dev/msm_audio_ion_cma` `488:0`
- dma-heap: 8 nodes including `system`

`agmplay -D 100 -d 100` still:

`mixer_plugin_open: failed to open plugin, err: -12`
`mixer_plugin_open - agm_mixer_plugin_open`
`Failed to open mixer`

The Phase-13 "nodes missing because we only scanned misc" wall is
cleared. `-12` remains with the nodes present, so the next wall is
inside plugin/GSL init (ACDB, GPR session, allocation), not mknod.
Card-0 tinyplay still write-`EINVAL`. Phone returned to stock
`2601281407`. No attended listen.

### Phase 15 shape

1. Diagnose `agm_mixer_plugin_open` `-12` with the nodes present
   (GSL/ACDB init, `/dev/aud_pasthru_adsp` open errno, missing
   `qcom,system-uncached` heap).
2. Still one bounded play+stop. Do not start `hwservicemanager`.
3. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 15 (2026-08-16) — card_state already ONLINE; plugin still -12

Image `...-218`, boot.img sha256
`79b744b8c0e65847392d3e9a89efae094beabe961bace8242ca9995de03de3eb`
(run `20260816T222927Z`). libagm's `wait_for_snd_card_to_online` was the
hypothesized cause of plugin `-12`. The probe read
`/sys/kernel/snd_card/card_state` **before** `agmplay`: value `1`.
Writing `1` returned `errno=5` (EIO); the after-read is still `1`.
Passthru/ion nodes were created as in 217.

`agmplay -D 100 -d 100` still:

`mixer_plugin_open: failed to open plugin, err: -12`
`agm_mixer_plugin_open` / `Failed to open mixer`

So `-12` is **not** an offline `card_state`. Remaining in-process suspects:
`agm_init` never called (plugin assumes the AGM service already did),
ACDB/GSL init, or `agm_get_aif_info_list` returning empty/error.
Card-0 tinyplay still write-`EINVAL`. Phone returned to stock
`2601281407`. No attended listen.

### Phase 16 shape

1. Call `agm_init` (or otherwise initialize in-process libagm/GSL/ACDB)
   before `agm_get_aif_info_list`, or capture the plugin's real errno
   from `agm_get_aif_info_list`.
2. Still one bounded play+stop. Do not start `hwservicemanager`.
3. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 16 (2026-08-16) — agm_init preload ran; plugin still -12

Image `...-219`, boot.img sha256
`ef126efa4967cf5ca70583f62e7d256df57037bb71aefbd4fcdde6e056440db1`
(run `20260816T224609Z`). Staged `QRD_kera_acdb_cal.acdb` and
`QRD_kera_workspaceFileXml.qwsp` at `/vendor/etc/acdbdata/` (libagm's
`get_acdb_files_from_directory` path, not only `kera_qrd/`).
`run-agmplay` sets `LD_PRELOAD=/vendor/lib64/libexpose-agm-init.so`, a
libc-free constructor that `DT_NEEDED`s `libagm.so` and calls
`agm_init`.

Evidence that init ran: bionic tzdata warnings, then
`Diag_LSM_Init` (pid 297) and `diag socket` `errno=111`
(`ECONNREFUSED`). `vendor_acdb` listed the top-level `.acdb` and
`.qwsp`. `agmplay -D 100 -d 100` still:

`mixer_plugin_open: failed to open plugin, err: -12`

So `-12` is no longer "init never called" or "no ACDB at the scanned
dir". Remaining: `agm_init`/`gsl_init` returning failure (diag is one
symptom), or `agm_get_aif_info_list` returning empty after a partial
init. Card-0 tinyplay still write-`EINVAL`. Phone returned to stock
`2601281407`. No attended listen.

### Phase 17 shape

1. Get a real `agm_init`/`gsl_init`/`agm_get_aif_info_list` return
   code (log it from the constructor or a tiny wrapper), then fix that
   failure — not another card_state or mknod pass.
2. Still one bounded play+stop. Do not start `hwservicemanager`.
3. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 17 (2026-08-16) — AIF list is 37; agm_init=-131

Image `...-220`, boot.img sha256
`4993aa43664208e5c00d96a0bf9cf048732efd9ac55d6efd67edafe954f5cdae`
(run `20260816T230558Z`). The preload constructor now calls
`agm_init`, then polls `agm_get_aif_info_list(NULL, &n)` and writes
`/tmp/expose-control/agm-init.txt`.

Logged line:

`agm_init=-131 aif_rc=0 aif_n=37 waits=0`

So the empty-AIF / async-init hypothesis is false: the AIF list is
ready on the first poll (37 interfaces). `-131` is
`-ENOTRECOVERABLE` (bionic/Linux). `agmplay` still:

`mixer_plugin_open: failed to open plugin, err: -12`

Stock `agm_mixer_plugin_open` remaps **every** open-path error
(`snd_card_def_get_card`, `agm_get_aif_info_list`, group AIF,
PCM/compr nodes from `card-defs.xml`, calloc) to `-ENOMEM`. With a
working AIF list the remaining plugin-open suspects are card-defs
parse / group AIF / PCM node walk — but the load-bearing failure is
`agm_init=-131` (`gsl_init` / ACDB / graph store). Diag socket
`errno=111` still appears (stderr from the failed init). Card-0
tinyplay still write-`EINVAL`. Phone returned to stock `2601281407`.
No attended listen.

### Phase 18 shape

1. Diagnose `agm_init=-131` (`gsl_init` / ACDB / graph store), not
   another AIF wait. Capture the inner GSL/ACDB errno if it is
   distinct from `-131`.
2. Still one bounded play+stop. Do not start `hwservicemanager`.
3. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 18 (2026-08-16) — ctor SIGSEGV on get_file_path_extn/gpr_init

Image `...-221`, boot.img sha256
`7dd5f03948a2c1bfc4564f6f878dfd62d2faeeb09f4c66a2dc9179ef0b955525`
(run `20260816T232623Z`). The preload constructor now calls
`get_file_path_extn`, hard-links the staged `.acdb`/`.qwsp` onto
that suffix, `gpr_init`, then `agm_init`.

`agmplay` died `status=0 signal=11` (`SIGSEGV`, `SEGV_MAPERR`,
`fault addr 0x38`) before `/tmp/expose-control/agm-init.txt` was
written. That address is a NULL-object field access:
`get_file_path_extn` / `gpr_init` are not safe before
`device_init`/`session_obj_init`. `/data/vendor/audio/acdbdata/delta`
does exist (expose-tool mkdir). Card-0 tinyplay still write-`EINVAL`.
Phone returned to stock `2601281407`. No attended listen.

So `-131` is still unexplained by a missing ACDB suffix — we never
got a new `agm_init` code. Next: do not call those libagm internals
from the ctor; parse the card name in expose-tool (or call
`device_init` first) and populate `/vendor/etc/acdbdata/<extn>`
without crashing, then retry `agm_init`.

### Phase 19 shape

1. Stop calling `get_file_path_extn`/`gpr_init` from the libc-free
   ctor. Derive the ACDB suffix from `/proc/asound/cards`
   (`kera-qrd-snd-card` → `kera_qrd`) in expose-tool, or call
   `device_init` before `get_file_path_extn`. Keep logging
   `agm_init`/`gpr`/`extn`.
2. Still one bounded play+stop. Do not start `hwservicemanager`.
3. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 19 (2026-08-16) — ACDB is on every suffix; agm_init still -131

Image `...-222`, boot.img sha256
`df8b019a2c33119b0c5ac7dcdc9737b5871491ed1d72b1b76ae612cc5e8d376d`
(run `20260816T234152Z`). The preload ctor no longer calls
`get_file_path_extn`/`gpr_init`. `place-acdb-optional` reads
`/proc/asound/cards` and hard-links the staged cal files onto
every derived suffix:

`kera-qrd-snd-card`, `keraqrdsndcard`, `kera-qrd`, `kera_qrd`,
`kera_qrd_snd_card` (`suffixes=5 placed=5 linked=10`).

Ctor ran and logged:

`agm_init=-131 aif_rc=0 aif_n=37 waits=0`

No SIGSEGV. `agmplay` still `mixer_plugin_open err: -12`. Card-0
tinyplay still write-`EINVAL`. So `-131` is **not** a missing ACDB
directory. Remaining: `gsl_init` inner path (`gpr_init`,
`acdb_init` parse, `gsl_spf_ss_state_init` / servreg). Phone
returned to stock `2601281407`. No attended listen.

### Phase 20 shape

1. Capture the inner `gsl_init` failure (`gpr_init` / `acdb_init` /
   servreg) without calling those symbols from the preload ctor
   before `device_init`. Do not start `hwservicemanager`.
2. Still one bounded play+stop.
3. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 20 (2026-08-16) — gpr_init=0; pd-mapper has no firmware dir

Image `...-223`, boot.img sha256
`002aea1e9e3d4f0e745e1d7cf5efd25b385a9efb3f163fbe38c8b9095b0b3e0c`
(run `20260816T235641Z`). Ctor now calls `device_init`, retries
`gpr_init`, then `agm_init`. Logged:

`dev=0 gpr=0 gpr_w=0 agm_init=-131 aif_rc=0 aif_n=37 waits=0`

So `-131` is **not** `gpr_init`. Both pd-mapper launches printed:

`Cannot open firmware path: : No such file or directory`

pd-mapper reads `/sys/class/remoteproc/*/firmware`, takes
`dirname`, and `opendir`s `/lib/firmware/<dirname>` (and the
firmware_class path). That directory is missing, so servreg never
publishes ADSP and `gsl_spf_ss_state_init` can still return
`AR_EFAILED`. Card-0 tinyplay still write-`EINVAL`. `agmplay`
still `mixer_plugin_open err: -12`. Phone returned to stock
`2601281407`. No attended listen.

### Phase 21 shape

1. Create `/lib/firmware/<dirname(remoteproc firmware)>` and put
   the staged `.jsn` files there, then re-run pd-mapper before
   `agmplay`. Keep logging `dev`/`gpr`/`agm_init`.
2. Still one bounded play+stop. Do not start `hwservicemanager`.
3. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 21 (2026-08-16) — pd-mapper silent; agm_init still -131

Image `...-224`, boot.img sha256
`3e665093162c2ff633e648714d937f84cc6f020f23382fee2cf4decbc775b771`
(run `20260817T000945Z`). `/lib/firmware` has 59 files. ADSP
firmware attr is `adsp.mdt` (no subdir). `place-pd-jsn` created
`/lib/firmware/qca6750` for WPSS and linked 3 `.jsn` files.
Both pd-mapper launches now write **0 bytes** (no
`Cannot open firmware path`). Ctor still logs:

`dev=0 gpr=0 gpr_w=0 agm_init=-131 aif_rc=0 aif_n=37 waits=0`

So `-131` is after a successful `gpr_init`, with pd-mapper no
longer dying on the firmware dir. Remaining: `acdb_init` parse or
`gsl_spf_ss_state_init` (servreg query even if pd-mapper is up).
Card-0 tinyplay still write-`EINVAL`. `agmplay` still
`mixer_plugin_open err: -12`. Phone returned to stock
`2601281407`. No attended listen.

### Phase 22 shape

1. Capture `acdb_init` / `gsl_spf_ss_state_init` separately (after
   `device_init`+`gpr_init`). Do not start `hwservicemanager`.
2. Still one bounded play+stop.
3. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 22 (2026-08-17) — acdb_init=0; gsl_spf_ss_state_init=2

Image `...-225`, boot.img sha256
`1401035a04492e0f8366017e3afb12c13ed763ab182d236db51f7ecaf0a83422`
(run `20260817T002550Z`). The preload ctor calls exported
`gsl_spf_ss_state_init` and interposes `acdb_init` (other .so,
GOT) so `gsl_init`'s real call is logged. Logged:

`dev=0 gpr=0 gpr_w=0 spf=2 acdb=0 agm_init=-131 aif_rc=0 aif_n=37 waits=0`

`acdb_init` succeeded. `-131` is **`gsl_spf_ss_state_init` =
`AR_EBADPARAM` (2)** — servreg / `ar_osal` state notifier, not
ACDB parse. Card-0 tinyplay still write-`EINVAL`. `agmplay` still
`mixer_plugin_open err: -12`. Phone returned to stock
`2601281407`. No attended listen.

### Phase 23 shape

1. Fix `gsl_spf_ss_state_init` `AR_EBADPARAM` (servreg domain
   list / `ar_osal` notifier). Do not start `hwservicemanager`.
2. Still one bounded play+stop.
3. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 23 (2026-08-17) — servreg locator works; -131 is later

Image `...-226`, boot.img sha256
`f25af9f1d858809cdd67f06f46370e03781a757c12cfe25372990241bd07e91a`
(run `20260817T004647Z`). Open-source `gsl_spf_ss_state_init`
takes `(master_proc, mask, cb)`. Image 225 called it with no
args after `gpr_init()` left `x0=0` (`AR_SUB_SYS_ID_INVALID`)
and got `AR_EBADPARAM` (2) — that was not the real `gsl_init`
path. 226 interposes `ar_osal_servreg_get_domainlist` (other
.so) and would synthesize `msm/adsp/audio_pd` instance 74 if
the locator failed. Logged:

`dev=0 gpr=0 gpr_w=0 serv_i=0 serv_r=18 serv_n=2 stub=0 acdb=0 agm_init=-131 aif_rc=0 aif_n=37 waits=0`

Real first-call `get_domainlist` returned `AR_ENOMEMORY` (18)
with 2 domains. The stub did not run. linux-msm pd-mapper plus
vendor `libpdmapper` answered `avs/audio`. `gsl_init` therefore
got past `gsl_do_spf_readiness_check` (APM READY) and entered
`gsl_spf_ss_state_init`. `-131` is a later `gsl_init` /
`agm_init` step (register/err_det, satellite info, shmem,
dyn modules, or session/graph after `gsl_init`). Card-0
`tinyplay` still write-`EINVAL` then `signal=9 timed_out=1`.
`agmplay` exited `status=0 signal=0 timed_out=0` but still
`agm_mixer_plugin_open Failed to open mixer`. Phone returned
to stock `2601281407`. No attended listen.

### Phase 24 shape

1. Log the real `gsl_init` return (cross-DSO from libagm) so
   `-131` is attributed to `gsl_init` vs later `agm_init`.
   Do not start `hwservicemanager`.
2. Still one bounded play+stop.
3. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 24 (2026-08-17) — gsl_init returns AR_EFAILED (1)

Image `...-227`, boot.img sha256
`42ebf4ab2282c373192d036f3bd4677ede45939f9da4f65d1b4545c610fb8f66`
(run `20260817T010015Z`). Preload interposes `gsl_init` (libagm
calls it through the GOT). Logged:

`dev=0 gpr=0 gpr_w=0 serv_i=0 serv_r=18 serv_n=2 stub=0 acdb=0 gsl=1 agm_init=-131 aif_rc=0 aif_n=37 waits=0`

`-131` is **`gsl_init` = `AR_EFAILED` (1)** after successful
`acdb_init` and after `gsl_servreg_setup`'s size query (so
`gsl_do_spf_readiness_check` already saw APM READY and
`gsl_spf_ss_state_init` was entered). Remaining candidates
inside `gsl_init`: `gsl_register_err_det_ctxt`,
`gsl_send_spf_satellite_info` (before ss_state on a later
master), `gsl_msg_builder_init`, loaned shmem,
`gsl_dynamic_module_mgr_init`, boot-time dyn module load,
`gsl_rtc_init`. Card-0 `tinyplay` still write-`EINVAL` then
`signal=9 timed_out=1`. `agmplay` still
`agm_mixer_plugin_open Failed to open mixer`. Phone returned
to stock `2601281407`. No attended listen.

### Phase 25 shape

1. Split the post-servreg `gsl_init` failure (err_det / satellite
   / shmem / dyn modules / rtc). Do not start `hwservicemanager`.
2. Still one bounded play+stop.
3. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 25 (2026-08-17) — gsl_init=0 after forcing in-band shmem

Image `...-228`, boot.img sha256
`06b887d410ad36ed000ccd7e86f7fc18ca66e8e2f18380d4a5e4408cf8c2c04c`
(run `20260817T011702Z`). Split logged fill/register/err_det/
shmem, and `__gpr_cmd_is_shared_mem_supported` now reports
unsupported so `gsl_shmem_init` skips APM memmap / loaned pages
(stage0 has no hyp-assign). Logged:

`dev=0 gpr=0 serv_r=18 serv_n=2 stub=0 serv_f=0 reg=1 errd=0 shm=0 sha=-999 smem=1 acdb=0 gsl=0 agm_init=0 aif_n=37`

Real GPR said shared-mem **is** supported (`smem=1`); we forced
it off, so `ar_shmem_alloc` never ran (`sha=-999`). `gsl_init`
and `agm_init` both returned 0. Card-0 `tinyplay` still
write-`EINVAL` then `signal=9 timed_out=1`. `agmplay` still
`mixer_plugin_open err: -12` / `Failed to open mixer` (plugin
open is after init: `snd_card_def_get_card(100)` or
`amp_get_be_info` / PCM-node parse). Phone returned to stock
`2601281407`. No attended listen.

### Phase 26 shape

1. Make `agm_mixer_plugin_open` succeed (card-defs card 100 /
   AIF/PCM node parse), then one bounded play+stop. Do not
   start `hwservicemanager`.
2. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 26 (2026-08-17) — plugin open parses; agmplay SIGSEGV 0x10

Image 229 (`...-229`, sha256
`cc0dadefcec71e8a26a26ce4aa2f548a82738b3bc0a264dad58eaf468642c052`,
run `20260817T013706Z`) interposed `snd_card_def_get_card` via
`RTLD_NEXT` and logged `card=100 node=0`. Vendor tinyalsa
`dlopen`s `libsndcardparser.so` and `dlsym`s the real symbol, so
the plugin's GOT was the only caller of the wrapper; `RTLD_NEXT`
missed the parser. Image 230 (`...-230`, sha256
`ee06118e66ddba48439270183b0547c0ab0f5cbc10813ba88254c0425a9233a7`,
run `20260817T015156Z`) resolved the parser with
`dlopen("libsndcardparser.so")`. Logged:

`dev=0 gpr=0 … acdb=0 gsl=0 agm_init=0 aif_n=37`

`card=100 node=1 aif_rc=0 aif_n=37 grp_rc=0 grp_n=0 grp_stub=0 pcm_n=27 compr_n=2`

Plugin open got past card-defs, AIF, group AIF, and
`get_num_node`. `agmplay` then died
`Fatal signal 11 (SIGSEGV), code 1 (SEGV_MAPERR), fault addr 0x10`
with no tinyalsa "failed to open plugin" and no success printf,
so the fault is still inside `agm_mixer_plugin_open` after
`get_num_node` (child-list walk at node+0x38, or
`agm_session_register_cb`). Card-0 `tinyplay` still
write-`EINVAL` then `signal=9 timed_out=1`. No attended listen.

### Phase 27 shape

1. Stop the 0x10 fault in mixer open (guard parser
   `get_int`/`get_str` child walks; stub session event cbs),
   then one bounded play+stop. Do not start
   `hwservicemanager`.
2. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 27 (2026-08-17) — register_cb stubbed 29 times; still SIGSEGV

Image `...-231`, boot.img sha256
`157c0f7808da1feeef7c081ecb6e9a9615922b3bc0faba6cc5828544ff8c19ad`
(run `20260817T022508Z`). Guarded parser `get_int`/`get_str`
child-list walks and stubbed `agm_session_register_cb`. Plugin
log tail: `reg=29 skip=0` (ACM dropped the first 120-byte
chunk). Mixer open therefore built controls and invoked 29
session-event registrations; none of the PCM/compr nodes were
rejected as unusable. `agmplay` still
`status=0 signal=11 timed_out=0`. The 231 preload also
interposed `eventfd` (tinyalsa writes `plugin->eventfd` after
`ops->open` returns); that interposer is the next suspect.
Card-0 `tinyplay` path unchanged. Phone returned to stock
`2601281407`. No attended listen.

### Phase 27b shape

1. Drop the `eventfd` interposer; keep the register_cb stub.
   Then one bounded play+stop.
2. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 27b (2026-08-17) — 24 playback nodes, 29 stubs; still SIGSEGV

Image `...-232`, boot.img sha256
`cd8bdd44322fd5befc7878acbdeba1276becccfad37a58c582eb70edbcec4243`
(run `20260817T023653Z`). Dropped the `eventfd` interposer.
Logged:

`card=100 node=1 … pcm_n=27 compr_n=2 nodes_rc=0 int_n=145 play_n=24 reg=29`

`agm_init=0 aif_n=37`. Mixer open parsed 24 playback nodes and
stubbed 29 session-event cbs. `agmplay` still died in the
linker/tzdata/`libc:` Fatal-signal path (result line dropped
on ACM; same shape as 230/231 `signal=11`). Next wall is after
`ops->open` returns: tinyalsa `eventfd`/`mutex` on the plugin
object, or mixer control enumeration. Card-0 `tinyplay` path
unchanged. Phone returned to stock `2601281407`. No attended
listen.

### Phase 28 shape

1. Get `agmplay` past mixer_open without SIGSEGV, then one
   bounded play+stop. Do not start `hwservicemanager`.
2. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 28 (2026-08-17) — ops slot already filled; SIGSEGV at 0x0

Image `...-233`, boot.img sha256
`cca0d33ad8608bab9aa6671959596139c2aa283f452a4c1f96eeb44b523694eb`
(run `20260817T025204Z`). Preload would fill `amp_ops` at
plugin+8 if that slot was 0. Logged:

`… play_n=24 reg=29 skip=0 ops=0`

`agm_init=0 aif_n=37`. The ops slot was already non-NULL, so
the 0x10 `read_event` theory did not fire. `agmplay` still
`status=0 signal=11` with
`Fatal signal 11 … fault addr 0x0`. No
`mixer_plugin_open: card =` printf (or ACM dropped it). Next
is a NULL name/value during the first control walk, or a
NULL function call after `ops->open` returns. Card-0
`tinyplay` still `signal=9 timed_out=1`. Phone returned to
stock `2601281407`. No attended listen.

### Phase 28b shape

1. Survive the 0x0 deref (NULL-safe control name copy), then
   one bounded play+stop.
2. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 28b (2026-08-17) — NULL-safe strncpy never fired

Image `...-234`, boot.img sha256
`d8836711289d59dea173d1ea2855e1a7e3927c5e26e7d11d51203ef67c4a100f`
(run `20260817T030334Z`). Interposed `strncpy` /
`__strncpy_chk2` to treat a NULL src as `""`. Logged:

`… play_n=24 reg=29 skip=0 ops=0 nsrc=0`

`nsrc=0` means no control-name copy ran, so the 0x0 fault is
**before** ELEM_LIST (still no `mixer_plugin_open: card =`
printf). Remaining candidates: NULL `eventfd` /
`pthread_mutex_init` / `printf` after `ops->open` returns, or
a NULL indirect call in that window. `agmplay` still
`signal=11` `fault addr 0x0`. Card-0 `tinyplay` still
`signal=9 timed_out=1`. Phone returned to stock `2601281407`.
No attended listen.

### Phase 29 shape

1. Survive the post-open 0x0 (function PLT / eventfd / mutex),
   then one bounded play+stop.
2. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 29 (2026-08-17) — mixer_plugin_open completes; 0x0 is later

Image `...-235`, boot.img sha256
`c5a8942adb3b9c8c81af441d7835d2fcdef261b6182de42959034fca0534428d`
(run `20260817T032028Z`; first boot's ACM missed audio).
Interposed `eventfd` / `pthread_mutex_init` / `printf` with
syscall/no-op fallbacks and a 1-byte step file. Logged:

`… play_n=24 reg=29 skip=0 ops=0 nsrc=0 step=80 mtx=115 evfd=1 pr=7`

`plugin_step=P`. `step=80` is ASCII `P`. Mixer open therefore
ran `eventfd`, the plugin mutex, and the success printf.
`agmplay` still `signal=11` `fault addr 0x0`. The NULL is now
in the control walk after open (ELEM_LIST/INFO value or
get/put). Card-0 `tinyplay` still `signal=9 timed_out=1`.
Phone returned to stock `2601281407`. No attended listen.

### Phase 30 shape

1. Sanitize NULL mixer control name/value pointers, then one
   bounded play+stop.
2. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 30 (2026-08-17) — name/value already set; 0x0 is get/put

Image `...-236`, boot.img sha256
`0a23d19d6f245bec16360d8b6b7cbeb5f7ea748a0067992e08e14e51328ab2c7`
(run `20260817T033118Z`). Sanitized NULL control name/value.
Logged `fix=0` — every name and value was already non-NULL.
`step=P evfd=1`. `agmplay` still `signal=11` `fault addr 0x0`.
Next is a NULL get/put (`ctl+0x20`/`+0x28`) on ELEM_READ.
Card-0 `tinyplay` still `signal=9 timed_out=1`. Phone returned
to stock `2601281407`. No attended listen.

### Phase 30b shape

1. Also fill NULL get/put, then one bounded play+stop.
2. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 30b (2026-08-17) — get/put sanitize shipped; ACM dropped the tail

Image `...-237`, boot.img sha256
`0de5e177…` (run `20260817T034101Z`). Sanitized NULL get/put in
addition to name/value. Audio payload `elapsed=47 status=0`.
`agm_init=0 aif_n=37`. plugin-open first chunk still ended at
`reg=29 s` (120-char ACM cap); no `agmplay_result` / Fatal line
survived in that ACM. Card-0 tinyplay still `EINVAL`. Phone
returned to stock `2601281407`. No attended listen.

### Phase 31 shape

1. Pin the post-open 0x0: vendor ELEM_INFO type==3 loads
   `texts[item]` from `value+8`. Fill a NULL texts pointer (and
   still fill NULL get/put). Put `s=/m=/e=/p=/f=` first in the
   plugin-open log so ACM cannot hide them.
2. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 31 (2026-08-17) — 558 get/put filled; still SIGSEGV 0x0

Image `...-238`, boot.img sha256
`a12cb2864b588e3aeeca5daaf568a8ad6b7d34d5b29c368ca0cd2df42a1cac4d`
(run `20260817T040515Z`). Logged:

`s=80 m=115 e=1 p=7 f=558 en=0 card=100 node=1 … play_n=24 reg=29 skip=0 ops=0 nsrc=0`

`plugin_step=P`. 558 NULL get/put slots were filled (279
controls × 2). Second-pass enum-text sanitize added 0, so ENUM
`texts` pointers were already set. `agmplay` still
`status=0 signal=11 timed_out=0` `fault addr 0x0` after mixer
open returns — next is `pcm_open` / `agm_pcm_plugin_open` (or a
real get/put body we did not replace). Card-0 `tinyplay` still
`signal=9 timed_out=1`. Phone returned to stock `2601281407`.
No attended listen.

### Phase 32 shape

1. Fill vendor tinyalsa `pcm_open` GOT (`hw_ops`/`plug_ops` at
   0xc338/0xc340; packed GLOB_DAT is 0 under the bootstrap
   linker) so `ldr` from 0 cannot happen, then one bounded
   play+stop.
2. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 32 (2026-08-17) — pcm_open never reached

Image `...-239`, boot.img sha256
`017a5b9da6e5b60b73961233d5dc44d948242266938cdda88715d8141df8668a`
(first boot `20260817T042542Z` ACM missed audio; re-run
`20260817T042839Z`). Logged:

`s=80 m=115 e=1 p=7 f=558 en=0 got=0 pcm=0 so=-999`

`plugin_step=P`. GOT fill used `dlsym(pcm_open)` which returned
the preload (got=0). `pcm_open` interposer never ran. The 0x0
is after mixer printf and before `pcm_open` — agmplay's
`set_agm_*` / `agm_mixer_get_miid` walk, or mixer_open's
ELEM_LIST. `agmplay` still `signal=11 fault addr 0x0`. Card-0
`tinyplay` still `signal=9 timed_out=1`. Phone returned to
stock `2601281407`. No attended listen.

### Phase 33 shape

1. Interpose `mixer_open` (O/R), `set_agm_device_media_config`
   (D), `agm_mixer_get_miid` (I). Fill GOT from `hw_ops`
   (not interposed). Then one bounded play+stop.
2. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 33 (2026-08-17) — mixer_open returns; 0x0 is set_agm

Image `...-240`, boot.img sha256
`b83089ee21f01bd86609a01ed20bd3cb46a8c169b3a0af35afd250915134783f`
(run `20260817T044013Z`). Logged:

`s=68 m=115 e=1 p=8 f=558 en=0 got=0 pcm=0 so=-999`

`plugin_step=D` (ASCII 68). `mixer_open` therefore returned
(step O then P then R, overwritten by D). Crash is inside
`set_agm_device_media_config` (first call is
`mixer_get_ctl_by_name`, which walks ELEM_INFO). `pcm_open` and
`agm_session_open` never ran. `agmplay` still `signal=11 fault
addr 0x0`. GOT fill still 0 (`hw_ops` lookup). Card-0 `tinyplay`
still `signal=9 timed_out=1`. Phone returned to stock
`2601281407`. No attended listen.

## Phase 34 (2026-08-17) — set_array entered; vendor TLV put live

Image `...-241`, boot.img sha256
`ba5412ed721dce86f6d4bd8dea5607e4019e8699840138c701dba076368b7f58`
(run `20260817T045503Z`). Logged:

`s=65 m=115 e=1 p=8 f=559 en=0 tv=0 got=0 bn=1 pcm=0 so=-999`

`plugin_step=A`. `mixer_get_ctl_by_name` ran once (`bn=1`);
`mixer_ctl_set_array` was entered. `tv=0` — no BYTES TLV slot
was NULL, so the vendor TLV put ran and still SIGSEGV'd at
`fault addr 0x0`. `pcm_open` not reached. Card-0 `tinyplay`
still `signal=9 timed_out=1`. Phone returned to stock
`2601281407`. No attended listen.

### Phase 35 shape

1. Always replace BYTES TLV get/put with the dummy callback.
   Then one bounded play+stop.
2. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 35 (2026-08-17) — dummy TLV; still 0x0 in set_array

Image `...-242`, boot.img sha256
`833c1423` (run `20260817T050452Z`). Logged `tv=4 en=8 f=588`
`bn=1 pcm=0` still `plugin_step=A` `signal=11 fault addr 0x0`.
Dummy TLV did not move past `mixer_ctl_set_array`. Card-0
`tinyplay` still `signal=9 timed_out=1`. Phone returned to stock
`2601281407`. No attended listen.

### Phase 36 shape

1. Always replace ctl get/put as well as BYTES TLV. Then one
   bounded play+stop.
2. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 36 (2026-08-17) — no SIGSEGV; pcm_open returns -32

Image `...-243`, boot.img sha256
`77a764565383192da735d8182bd962bf0565a5cc981846fa1ee85ac0ff4a313c`
(run `20260817T052128Z`). Logged:

`s=77 m=117 e=1 p=10 f=1126 en=8 tv=4 got=0 bn=9 pcm=1 so=-32`

`agmplay_result status=0 signal=0 timed_out=0` is the
expose-tool wait, not a completed play. stdout:

`Backend CODEC_DMA-LPAIF_RXTX-RX-0 rate ch bit fmt : 48000, 1, 16 -1`
`MFC not present for this graph`
`Unable to open PCM device 100 (... Unknown error -32)`

Dummy get/put unblocked `set_array` by no-op'ing every mixer
write, so `agm_aif_set_media_config` never ran. `pcm_open` was
reached (`pcm=1`); `agm_session_open` returned `-32`. Card-0
`tinyplay` still `signal=9 timed_out=1`. Phone returned to stock
`2601281407`. No attended listen.

### Phase 37 shape

1. Call `agm_aif_set_media_config` (and `agm_session_aif_connect`)
   from the preload; fill mixer-plugin PLT GOT slots. Then one
   bounded play+stop.
2. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 37 (2026-08-17) — media config written; session_open SIGABRT

Image `...-244`, boot.img sha256
`6ac31576436eb549f42dbbe21fcf39e8f5c093fa2492a7fbe0ce31250c080616`
(run `20260817T054629Z`). Logged:

`s=67 m=117 e=1 p=9 f=1126 en=8 tv=4 got=0 bn=9 pcm=1 so=-999 plt=0 mc=0 cn=0 aif=0`

`plugin_step=S`. Direct `agm_aif_set_media_config` and
`agm_session_aif_connect` both returned 0 (`mc=0 cn=0`) for
AIF 0 (`CODEC_DMA-LPAIF_RXTX-RX-0`). Mixer-plugin PLT was
already populated (`plt=0`). `pcm_open` entered; vendor
`agm_session_open` aborted before returning:

`pcm_plug_open: dlopen successful for libagm_pcm_plugin.so`
`ubsan: mul-overflow by 0x0000007f801ee964`
`Fatal signal 6 (SIGABRT) ... pid 298 (agmplay)`

`agmplay_result status=0 signal=6 timed_out=0`. Card-0
`tinyplay` still `signal=9 timed_out=1`. Phone returned to
stock `2601281407`. No attended listen.

### Phase 38 shape

1. Pin/fix the UBSAN mul-overflow in `pcm_plug_open` /
   `agm_session_open` (do not abort). Then one bounded
   play+stop.
2. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 38 (2026-08-17) — UBSAN interpose missed; still SIGABRT

Image `...-245`, boot.img sha256
`14c62e1a473edb98b325737f3e915e70e8070c1e9c5173c5536434132d83882e`
(run `20260817T060545Z`). Logged:

`s=67 ... pcm=1 so=-999 plt=0 mc=0 cn=0 aif=0 ub=0`

`plugin_step=S`. Same as 244: media config and connect
succeed, then `ubsan: mul-overflow` `Fatal signal 6`.
`ub=0` — the overflow handler is an in-DSO `bl`, not a
PLT/`LD_PRELOAD` symbol. Card-0 `tinyplay` still
`signal=9 timed_out=1`. Phone returned to stock
`2601281407`. No attended listen.

### Phase 39 shape

1. Find the mul-overflow site in `libagm_pcm_plugin` /
   `libagm` and clamp or skip it. Then one bounded
   play+stop.
2. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 39–41 (2026-08-17) — abort is not just libagm/pcm

- **247** `4228f28f…`: runtime `mprotect`+RET on 6 prologues
  (`ub=6`) still printed `ubsan: mul-overflow` + `SIGABRT`.
  I-cache / wrong mapping; preload `ub=` counted patches, not
  overflow events.
- **249** `e01a291d…` (run `20260817T070925Z`):
  `__builtin___clear_cache` pulled `__clear_cache`;
  `agmplay` `CANNOT LINK`. Preload never ran.
- **250** `59421940…` (run `20260817T072804Z`): inline
  `dc cvau`/`ic ivau` (no libc). On-disk RET of libagm +
  pcm-plugin mul handlers (initramfs verified `0xd65f03c0`).
  Runtime `ub=0` (already RET). **Still**
  `ubsan: mul-overflow` `signal=6` `plugin_step=S`.
  15 other vendor DSOs still have live
  `__ubsan_handle_*_minimal_abort` (`libar-gsl`,
  `libagm_mixer_plugin`, `libagmmixer`, `libsndcardparser`,
  `libar-acdb`, …).

## Phase 42 (2026-08-17) — 330 lib64 handlers RET; agmplay still aborts

Image `...-251`, boot.img sha256
`cd7eee3069226c40e7eef77166a119cc535636482bd2994486a05bd73ea74d8e`
(run `20260817T074554Z`, real audio ACM, not leftover).
Initramfs verified 330/330 `*_minimal_abort` in `vendor/lib64`
are `RET`. Logged:

`s=67 ... pcm=1 so=-999 plt=0 mc=0 cn=0 aif=0 ub=3`
`plugin_step=S`
`agmplay_result status=0 signal=6 timed_out=0`
`ubsan: mul-overflow by 0x0000007f80bb4964`

`vendor/bin/agmplay` has its own 22 live
`*_minimal_abort` exports (mul abort at `0x4694` still
`paciasp`). The lib64-only patcher missed the executable.
Card-0 `tinyplay` still `signal=9 timed_out=1`. Phone returned
to stock `2601281407`. No attended listen.

### Phase 43 shape

1. RET-patch `vendor/bin/agmplay` abort handlers too. Then
   one bounded play+stop.
2. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 43 (2026-08-17) — agmplay abort patched; SIGILL

Image `...-252`, boot.img sha256
`2144475cc7614688588a3b2d433ae66aa4153b4d0ff762b0b721a89097cc0f9d`
(run `20260817T080409Z`). 352 handlers (lib64+agmplay)
replaced with bare `RET`. No `mul-overflow` print.
`agmplay_result signal=4` `SIGILL ILL_ILLOPC` — PLT `br`
requires a BTI landing. `plugin_step=S` `mc=0 cn=0`.
tinyplay still `signal=9 timed_out=1`. Phone stock
`2601281407`. No attended listen.

### Phase 44 shape

1. Write `BTI C; RET` instead of bare `RET`. Then one
   bounded play+stop.
2. An attended listen is still required before claiming LLP 0157 rung 11.

## Phase 44 (2026-08-17) — BTI stub; SIGSEGV 0x111

Image `...-253`, boot.img sha256
`5bed91ad29b6131d2a1b72fe3f3e3bc7cfddc3aa9e681674763e38d5ce404538`
(run `20260817T081826Z`). Initramfs agmplay/pcm-plugin
stubs verified `bti c; ret`. No UBSAN print, no SIGILL.
`agmplay_result status=0 signal=11 timed_out=0`
`Fatal signal 11 (SIGSEGV) ... fault addr 0x111`
`plugin_step=S` `pcm=1 so=-999` `mc=0 cn=0 aif=0`.
Skipping the overflow check let `agm_session_open`
continue into a NULL-page deref. tinyplay still
`signal=9 timed_out=1`. Phone stock `2601281407`.
No attended listen. Next pin: `0x111` in
`agm_session_open` / pcm plugin (not mixer set_array).

## Reusable artifacts (committed)

- `scripts/build-nothing-phone-exact-rung11-audio-from-acm163.sh`
- `scripts/run-n-silver-rung11-audio-probe-attended.sh`
- `scripts/stage-n-silver-rung11-agm-userspace.sh`
- `src/phase0/nothing-builtin-init/payload/expose-rung11-n-silver-audio-probe-target.rc`
- `expose-tool` verbs `run-tinymix` / `run-tinyplay` / `run-agmplay`
- `snd-agmplay.h` (argv + default virtual card/device 100 + intf
  `CODEC_DMA-LPAIF_RXTX-RX-0`)
- `snd-agm-devnodes.h` (GPR/ion/pasthru misc filter)
- Staging on Builder 3: `/home/ccheever/expose-audio-stage` (modules + adsp-fw),
  `/home/ccheever/tinyalsa-build` (static tinyalsa + sine),
  `/home/ccheever/expose-agm-stage` (bootstrap linker, plugins, libagm alias,
  card-defs, ACDB).
