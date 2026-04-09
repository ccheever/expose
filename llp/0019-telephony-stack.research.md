# LLP 0019: Telephony Stack Options

**Type:** Research
**Status:** Draft
**Systems:** Telephony, Modem, Cellular
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Related:** LLP 0002

## Target Hardware

- **Nothing Phone (4a) Pro:** Qualcomm Snapdragon 7 Gen 4, integrated Qualcomm modem (Snapdragon X35 or similar)
- **Pixel 10 Pro XL:** Google Tensor G5, Samsung Exynos 5400 modem

## 1. Android RIL (Radio Interface Layer)

**Architecture:** Two-layer stack. The `rild` daemon runs as a system process and loads a vendor-supplied shared library (`libril-<vendor>.so`). The vendor library implements the actual modem protocol (QMI for Qualcomm, Samsung IPC for Shannon modems). Above `rild`, Android's Java telephony framework (`com.android.internal.telephony`) dispatches calls, SMS, data sessions, SIM management, and network registration.

**The vendor library is proprietary.** Qualcomm's RIL library speaks QMI to the baseband processor. Samsung's speaks a proprietary IPC protocol to Shannon modems. These libraries are closed-source blobs shipped by the SoC vendor. They handle the real complexity: modem boot sequences, protocol encoding/decoding, carrier-specific quirks.

**Can RIL be used outside Android?** In theory, `rild` is a native Linux daemon. In practice, it depends on the Android telephony framework (Java/Binder IPC), Android's `init` system for startup, and Android system properties. Firefox OS (B2G) successfully bypassed `rild` and spoke RIL protocol directly from JavaScript, proving the wire protocol is usable outside Android's Java stack. However, the vendor RIL libraries themselves depend on Android-specific logging, property system, and often hardware-specific kernel interfaces (Binder, shared memory regions). Extracting them requires significant shim work.

**Verdict:** Using RIL outside Android means either (a) shimming vendor blobs with compatibility libraries (fragile, per-device), or (b) bypassing RIL entirely and speaking the modem's native protocol directly. Option (b) is what ModemManager does.

## 2. ModemManager

**Architecture:** A D-Bus-activated daemon that provides a unified API for controlling modems. It speaks the modem's native protocol directly -- QMI (via libqmi), MBIM (via libmbim), or AT commands -- with no vendor shim layer needed. Applications interact with it over D-Bus.

**Qualcomm modem support is strong.** On modern Snapdragon SoCs (SDM845 and newer), ModemManager communicates via QRTR (Qualcomm IPC Router, mainlined in the Linux kernel) carrying QMI messages. This path supports voice calls, SMS, mobile data, SIM management, and network registration. postmarketOS uses this stack on devices like the OnePlus 6 (SDM845) and PinePhone with good results.

**VoLTE support is in active development.** As of 2025-2026, ModemManager has basic VoLTE support via QMI, with Debian shipping experimental snapshots for testing. This is critical because many carriers are shutting down 2G/3G networks -- without VoLTE, voice calls won't work on modern networks.

**Samsung/Shannon modem support is the problem.** Samsung's Exynos modems (including the Exynos 5400 in Tensor G5) use a proprietary IPC protocol, not standard QMI or MBIM. There is no upstream ModemManager driver for Shannon modems. A WIP open-source project (`shannon-ril` on GitHub) is attempting to reverse-engineer the protocol, but it is incomplete. The Samsung Galaxy S7 modem boot sequence has been documented for mainline Linux, but this is older hardware. For Tensor G5/Pixel 10, no one has demonstrated ModemManager controlling the Exynos 5400 outside of Android.

**Maturity for phone use:** Calls, SMS, and data work reliably on QMI-based Qualcomm modems. Audio routing during calls has been improved via a WirePlumber/ModemManager integration project funded by postmarketOS in 2025. Supplementary services (call waiting, conference calling) remain limited.

## 3. oFono

**Architecture:** Similar to ModemManager -- a D-Bus daemon abstracting modem hardware. Created by Intel and Nokia, maintained by the Linux community. Used by Sailfish OS as its telephony backend.

**QMI support is weaker than ModemManager's.** oFono has a QMI driver, but voice calls over QMI are not supported in upstream oFono. Sailfish OS maintains a fork with patches for QMI voice, but this is not upstreamed. On the PinePhone, oFono required community patches to make calls work at all.

**Sailfish OS experience:** Jolla uses oFono successfully, but on hardware where they control the modem integration (Xperia devices with Qualcomm modems, using Android's RIL blobs underneath via an oFono-rilmodem plugin). This hybrid approach -- oFono on top, Android RIL blobs underneath -- defeats the purpose of avoiding vendor blobs.

**Verdict:** oFono has less active development than ModemManager for the QMI path, and no advantage for our target hardware. ModemManager is the stronger choice for a greenfield project.

## 4. What the Modems Actually Need

### Qualcomm (Snapdragon 7 Gen 4)

Qualcomm modems use **QMI over QRTR**. QRTR is mainlined in Linux. The modem firmware runs on a separate DSP, communicating with the application processor via shared memory. The protocol stack:

```
App -> ModemManager -> libqmi -> QRTR (kernel) -> shared memory -> modem DSP
```

The Snapdragon 7 Gen 4's modem will almost certainly use this same QMI/QRTR path -- Qualcomm has used it consistently across all recent SoCs. The `rmnet` kernel driver handles data plane (IP packets), while QMI handles the control plane (call setup, SMS, registration).

**Key risk:** Modem firmware loading. Qualcomm modems need proprietary firmware blobs loaded at boot. On Android, this is handled by the `pil-loader` and vendor init scripts. On mainline Linux, the `qcom_q6v5_mss` driver handles remoteproc firmware loading, but this requires the correct firmware files extracted from the vendor's Android image.

### Samsung/Google (Exynos 5400 in Tensor G5)

The Exynos 5400 is a **Samsung Shannon modem**. It uses Samsung's proprietary IPC protocol over a shared memory interface (`/dev/umts_ipc0` on older devices). This is **not QMI, not MBIM, not standard AT commands**. The protocol has been partially reverse-engineered (the Replicant project's `libsamsung-ipc` covers older Samsung modems), but the Exynos 5400 variant is undocumented.

**This is the single biggest telephony risk for Expose on Pixel 10.**

## 5. Recommendation for Expose

### Minimum viable telephony stack

```
                   Expose System Services (Rust, D-Bus)
                              |
                        ModemManager
                       /            \
                  libqmi          [Shannon driver - TBD]
                    |                    |
               QRTR (kernel)       Samsung IPC (kernel)
                    |                    |
             Qualcomm modem        Exynos 5400 modem
            (Nothing Phone)        (Pixel 10)
```

### Practical path

1. **Start with the Nothing Phone (Qualcomm).** The QMI/QRTR/ModemManager path is proven on mainline Linux. Voice calls, SMS, and data all work on SDM845-era hardware and newer. This should be the Phase 3 telephony target device.

2. **Pixel 10 telephony is a research problem.** The Samsung Shannon modem has no open-source driver for current-generation hardware. Options:
   - (a) **Use Android's RIL blobs in a compatibility shim** -- similar to what Halium/Ubuntu Touch does. Fast path to working telephony but creates a permanent dependency on extracted proprietary blobs.
   - (b) **Reverse-engineer the Shannon IPC protocol** for the Exynos 5400. Hard, slow, but produces a clean open-source driver. The `shannon-ril` project and Samsung Galaxy S7 modem documentation provide starting points.
   - (c) **Run Android's telephony stack in a containerized Android environment** and bridge it to Expose's native telephony service. This is a possible future consideration that would avoid the driver problem but would mean telephony depends on the container.

3. **Write a Rust telephony service** that wraps ModemManager's D-Bus API and exposes a clean Expose-native API to apps. This isolates apps from ModemManager's interface and allows swapping the backend later.

4. **VoLTE is non-negotiable.** With 2G/3G shutdown progressing globally, voice calls require VoLTE. ModemManager's VoLTE support must be validated on the actual target hardware early in Phase 3.

### Bottom line

For the Nothing Phone (Qualcomm): ModemManager + libqmi + QRTR. This works today on real hardware.

For the Pixel 10 (Samsung modem): No clean solution exists. The pragmatic path is option (a) or (c) -- use Android blobs or the compat layer initially, then invest in option (b) as a long-term effort. This is a known hard problem in the Linux mobile space that no one has fully solved for current-gen Samsung modems.

## Sources

- [Android RIL Architecture](https://source.android.com/docs/core/connect/ril)
- [ModemManager documentation](https://modemmanager.org/)
- [postmarketOS Qualcomm Modem Debugging](https://wiki.postmarketos.org/wiki/Qualcomm_Modem_Debugging)
- [Linaro: Upstreaming Qualcomm PCIe Modems](https://www.linaro.org/blog/upstreaming-support-for-qualcomm-pcie-modems/)
- [Booting Samsung Galaxy S7 modem on mainline Linux](https://eighty-twenty.org/2020/09/10/booting-samsung-galaxy-s7-modem)
- [shannon-ril (WIP Shannon baseband RIL)](https://github.com/cult-of-mari/shannon-ril)
- [ShannonBaseband reverse engineering tools](https://github.com/grant-h/ShannonBaseband)
- [Sailfish OS Telephony documentation](https://docs.sailfishos.org/Reference/Core_Areas_and_APIs/Apps_and_MW/Telephony/)
- [postmarketOS WirePlumber/callaudiod project](https://postmarketos.org/blog/2025/08/17/callaudiod-wireplumber-project/)
- [Samsung Exynos Modem 5400 specs](https://semiconductor.samsung.com/processor/modem/exynos-modem-5400/)
- [Linaro: Modern WWAN Modem Support in Linux](https://static.linaro.org/connect/lvc21/presentations/lvc21-317.pdf)
- [postmarketOS SDM845 wiki](https://wiki.postmarketos.org/wiki/Qualcomm_Snapdragon_845_(SDM845))
