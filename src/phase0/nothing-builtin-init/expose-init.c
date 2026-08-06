// Expose OS - built-in initramfs native PID 1 probe for Nothing Phone (4a) Pro
// @ref LLP 0114#m7-built-in-initramfs-probe - native PID 1 runs from a source-kernel built-in initramfs and hands off to stock init_boot /init
// @ref LLP 0114#m9-self-contained-temporary-os-session - no-handoff payload exits by bounded self-reboot

#define _GNU_SOURCE

#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/prctl.h>
#include <sys/reboot.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/sysmacros.h>
#include <sys/types.h>
#include <sys/uio.h>
#include <sys/utsname.h>
#include <sys/wait.h>
#include <termios.h>
#include <time.h>
#include <unistd.h>

#ifndef EXPOSE_INIT_TAG
#define EXPOSE_INIT_TAG "builtin-native-initramfs-001"
#endif

#ifndef EXPOSE_STOCK_INIT_PATH
#define EXPOSE_STOCK_INIT_PATH "/init"
#endif

#ifndef EXPOSE_STOCK_INIT_ARG0
#define EXPOSE_STOCK_INIT_ARG0 "/init"
#endif

#ifndef EXPOSE_ENABLE_PRIVATE_OBSERVATION
#define EXPOSE_ENABLE_PRIVATE_OBSERVATION 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_DWELL
#define EXPOSE_ENABLE_STAGE0_DWELL 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_DWELL_HANDOFF
#define EXPOSE_ENABLE_STAGE0_DWELL_HANDOFF 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_POLL_HANDOFF
#define EXPOSE_ENABLE_STAGE0_POLL_HANDOFF 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF
#define EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF_PANIC_EXIT
#define EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF_PANIC_EXIT 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_EXIT_BOOTLOADER
#define EXPOSE_ENABLE_STAGE0_EXIT_BOOTLOADER 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_DURABLE_EVIDENCE
#define EXPOSE_ENABLE_STAGE0_DURABLE_EVIDENCE 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
#define EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_DATA_MARKER
#define EXPOSE_ENABLE_STAGE0_DATA_MARKER 0
#endif

#ifndef EXPOSE_STAGE0_DATA_MARKER_PATH
#define EXPOSE_STAGE0_DATA_MARKER_PATH "/data/local/tmp/expose-stage0-marker.txt"
#endif

#ifndef EXPOSE_STAGE0_RAMDISK_MARKER_PATH
#define EXPOSE_STAGE0_RAMDISK_MARKER_PATH "/debug_ramdisk/expose-stage0-marker.txt"
#endif

#ifndef EXPOSE_STAGE0_DATA_MARKER_ATTEMPTS
#define EXPOSE_STAGE0_DATA_MARKER_ATTEMPTS 90
#endif

#ifndef EXPOSE_STAGE0_DATA_MARKER_INTERVAL_SECONDS
#define EXPOSE_STAGE0_DATA_MARKER_INTERVAL_SECONDS 1
#endif

#ifndef EXPOSE_STAGE0_BOOT_PROP_MARKER_PATH
#define EXPOSE_STAGE0_BOOT_PROP_MARKER_PATH "/system/etc/ramdisk/build.prop"
#endif

#ifndef EXPOSE_STAGE0_BOOT_PROP_MARKER_KEY
#define EXPOSE_STAGE0_BOOT_PROP_MARKER_KEY "ro.bootimage.build.uuid"
#endif

#ifndef EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX
#define EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX "ro.bootimage.expose"
#endif

#ifndef EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
#define EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_EXPLICIT_DEV
#define EXPOSE_ENABLE_STAGE0_EXPLICIT_DEV 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_LOAD_VENDOR_MODULES
#define EXPOSE_ENABLE_STAGE0_LOAD_VENDOR_MODULES 0
#endif

/*
 * @ref LLP 0137#stock-kmi-kernel-module-contract — packaging a manifest is
 * not a load transaction.  A module-loading binary must select exactly one
 * control-flow mode whose entry point actually invokes the fail-closed gate.
 */
#if EXPOSE_ENABLE_STAGE0_LOAD_VENDOR_MODULES && \
        ((EXPOSE_ENABLE_STAGE0_DWELL_HANDOFF + \
          EXPOSE_ENABLE_STAGE0_POLL_HANDOFF + \
          EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF) != 1)
#error "stock-KMI module loading requires exactly one invoking Stage0 mode"
#endif

/*
 * The former streaming/retrying probe is retained only for source archaeology.
 * This value is intentionally not overrideable by a build profile; Tier 3's
 * only compiled module path is the fail-closed transaction below.
 */
#ifdef EXPOSE_ENABLE_STAGE0_LEGACY_UNSAFE_MODULE_LOADER
#if EXPOSE_ENABLE_STAGE0_LEGACY_UNSAFE_MODULE_LOADER
#error "the legacy fail-open Stage0 module loader is permanently forbidden"
#endif
#undef EXPOSE_ENABLE_STAGE0_LEGACY_UNSAFE_MODULE_LOADER
#endif
#define EXPOSE_ENABLE_STAGE0_LEGACY_UNSAFE_MODULE_LOADER 0

#ifndef EXPOSE_STOCK_KMI_MANIFEST_PATH
#define EXPOSE_STOCK_KMI_MANIFEST_PATH "/expose-stock-kmi.manifest"
#endif

#ifndef EXPOSE_STOCK_KMI_MANIFEST_SHA256
#define EXPOSE_STOCK_KMI_MANIFEST_SHA256 "unset"
#endif

#ifndef EXPOSE_STOCK_KMI_EMERGENCY_SINK1_PATH
#define EXPOSE_STOCK_KMI_EMERGENCY_SINK1_PATH ""
#endif

#ifndef EXPOSE_STOCK_KMI_EMERGENCY_SINK1_MAJOR
#define EXPOSE_STOCK_KMI_EMERGENCY_SINK1_MAJOR 0
#endif

#ifndef EXPOSE_STOCK_KMI_EMERGENCY_SINK1_MINOR
#define EXPOSE_STOCK_KMI_EMERGENCY_SINK1_MINOR 0
#endif

#if EXPOSE_ENABLE_STAGE0_LOAD_VENDOR_MODULES
#include "stock-kmi/stock_kmi_linux.h"
#endif

#ifndef EXPOSE_ENABLE_STAGE0_INSPECT_BY_NAME
#define EXPOSE_ENABLE_STAGE0_INSPECT_BY_NAME 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_STORAGE_PROBE
#define EXPOSE_ENABLE_STAGE0_STORAGE_PROBE 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_UFS_DRIVER_DIAG
#define EXPOSE_ENABLE_STAGE0_UFS_DRIVER_DIAG 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_DISPLAY_DRIVER_DIAG
#define EXPOSE_ENABLE_STAGE0_DISPLAY_DRIVER_DIAG 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_DISPLAY_SUPPLIER_BIND_DIAG
#define EXPOSE_ENABLE_STAGE0_DISPLAY_SUPPLIER_BIND_DIAG 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_CONTROL_PLANE
#define EXPOSE_ENABLE_STAGE0_CONTROL_PLANE 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_USB_CONTROL
#define EXPOSE_ENABLE_STAGE0_USB_CONTROL 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND
#define EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_USB_GADGET_NCM
#define EXPOSE_ENABLE_STAGE0_USB_GADGET_NCM 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_USB_GADGET_HID
#define EXPOSE_ENABLE_STAGE0_USB_GADGET_HID 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_USB_ROLE_FORCE
#define EXPOSE_ENABLE_STAGE0_USB_ROLE_FORCE 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_USB_DRIVER_DIAG
#define EXPOSE_ENABLE_STAGE0_USB_DRIVER_DIAG 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_USB_DRIVER_BIND
#define EXPOSE_ENABLE_STAGE0_USB_DRIVER_BIND 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS
#define EXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS 0
#endif

#ifndef EXPOSE_STAGE0_USB_ROLE_FORCE_INTERVAL_TICKS
#define EXPOSE_STAGE0_USB_ROLE_FORCE_INTERVAL_TICKS 5
#endif

#ifndef EXPOSE_ENABLE_STAGE0_PAYLOAD
#define EXPOSE_ENABLE_STAGE0_PAYLOAD 0
#endif

#if EXPOSE_ENABLE_STAGE0_CONTROL_PLANE && !EXPOSE_ENABLE_STAGE0_STORAGE_PROBE
#error EXPOSE_ENABLE_STAGE0_CONTROL_PLANE requires EXPOSE_ENABLE_STAGE0_STORAGE_PROBE
#endif

#if EXPOSE_ENABLE_STAGE0_PAYLOAD && !EXPOSE_ENABLE_STAGE0_CONTROL_PLANE
#error EXPOSE_ENABLE_STAGE0_PAYLOAD requires EXPOSE_ENABLE_STAGE0_CONTROL_PLANE
#endif

#ifndef EXPOSE_STAGE0_PAYLOAD_TOOL
#define EXPOSE_STAGE0_PAYLOAD_TOOL "/expose-tool"
#endif

#ifndef EXPOSE_STAGE0_PAYLOAD_RC
#define EXPOSE_STAGE0_PAYLOAD_RC "/expose-rc"
#endif

#ifndef EXPOSE_MODULE_LOAD_LIST
#define EXPOSE_MODULE_LOAD_LIST "/expose-modules.load"
#endif

#ifndef EXPOSE_MODULE_BASE_DIR
#define EXPOSE_MODULE_BASE_DIR "/lib/modules"
#endif

#ifndef EXPOSE_EXTRA_MODULE_BASE_DIR
#define EXPOSE_EXTRA_MODULE_BASE_DIR ""
#endif

#ifndef EXPOSE_MODULE_LOAD_PASSES
#define EXPOSE_MODULE_LOAD_PASSES 4
#endif

#ifndef EXPOSE_STAGE0_DWELL_SECONDS
#define EXPOSE_STAGE0_DWELL_SECONDS 20
#endif

#ifndef EXPOSE_STAGE0_CONTROL_SECONDS
#define EXPOSE_STAGE0_CONTROL_SECONDS 8
#endif
#ifndef EXPOSE_STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS
#define EXPOSE_STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS 0
#endif

/*
 * @ref LLP 0137#stock-kmi-kernel-module-contract — the dedicated
 * hardening-qualification image intentionally has no payload: its only
 * privileged action is the fail-closed construction transaction.
 */
#if EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF && !EXPOSE_ENABLE_STAGE0_PAYLOAD && \
        !EXPOSE_ENABLE_STAGE0_LOAD_VENDOR_MODULES
#error EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF requires a payload or the stock-KMI gate
#endif

// @ref LLP 0114#m9-self-contained-temporary-os-session - no-handoff runs need post-reboot evidence
#if EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF && !EXPOSE_ENABLE_STAGE0_DURABLE_EVIDENCE
#error EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF requires EXPOSE_ENABLE_STAGE0_DURABLE_EVIDENCE
#endif

#if EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF_PANIC_EXIT && !EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF
#error EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF_PANIC_EXIT requires EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF
#endif

#if EXPOSE_ENABLE_STAGE0_EXIT_BOOTLOADER && !(EXPOSE_ENABLE_STAGE0_DWELL || EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF)
#error EXPOSE_ENABLE_STAGE0_EXIT_BOOTLOADER requires a no-handoff stage0 mode
#endif

#if EXPOSE_ENABLE_STAGE0_USB_CONTROL && !(EXPOSE_ENABLE_STAGE0_POLL_HANDOFF || EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF)
#error EXPOSE_ENABLE_STAGE0_USB_CONTROL requires a poll stage0 mode
#endif

#if EXPOSE_ENABLE_STAGE0_USB_CONTROL && !EXPOSE_ENABLE_STAGE0_EXPLICIT_DEV
#error EXPOSE_ENABLE_STAGE0_USB_CONTROL requires EXPOSE_ENABLE_STAGE0_EXPLICIT_DEV
#endif

#if EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND && !EXPOSE_ENABLE_STAGE0_USB_CONTROL
#error EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND requires EXPOSE_ENABLE_STAGE0_USB_CONTROL
#endif

#if EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND && !EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF
#error EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND is only allowed in no-handoff mode
#endif

#if EXPOSE_ENABLE_STAGE0_USB_GADGET_NCM && !EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND
#error EXPOSE_ENABLE_STAGE0_USB_GADGET_NCM requires EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND
#endif

#if EXPOSE_ENABLE_STAGE0_USB_GADGET_HID && !EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND
#error EXPOSE_ENABLE_STAGE0_USB_GADGET_HID requires EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND
#endif

#if (EXPOSE_ENABLE_STAGE0_USB_GADGET_NCM + EXPOSE_ENABLE_STAGE0_USB_GADGET_HID) > 1
#error stage0 USB gadget function modes are mutually exclusive
#endif

#if EXPOSE_ENABLE_STAGE0_USB_ROLE_FORCE && !EXPOSE_ENABLE_STAGE0_USB_CONTROL
#error EXPOSE_ENABLE_STAGE0_USB_ROLE_FORCE requires EXPOSE_ENABLE_STAGE0_USB_CONTROL
#endif

#if EXPOSE_ENABLE_STAGE0_USB_DRIVER_DIAG && !EXPOSE_ENABLE_STAGE0_USB_ROLE_FORCE
#error EXPOSE_ENABLE_STAGE0_USB_DRIVER_DIAG requires EXPOSE_ENABLE_STAGE0_USB_ROLE_FORCE
#endif

#if EXPOSE_ENABLE_STAGE0_USB_DRIVER_BIND && !EXPOSE_ENABLE_STAGE0_USB_DRIVER_DIAG
#error EXPOSE_ENABLE_STAGE0_USB_DRIVER_BIND requires EXPOSE_ENABLE_STAGE0_USB_DRIVER_DIAG
#endif

#if EXPOSE_ENABLE_STAGE0_DISPLAY_SUPPLIER_BIND_DIAG && !EXPOSE_ENABLE_STAGE0_DISPLAY_DRIVER_DIAG
#error EXPOSE_ENABLE_STAGE0_DISPLAY_SUPPLIER_BIND_DIAG requires EXPOSE_ENABLE_STAGE0_DISPLAY_DRIVER_DIAG
#endif

// @ref LLP 0120#d4-usb-host--hid-keyboard - capture D1b/E1 state before any keyboard-role switch
#if EXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS && !(EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF || EXPOSE_ENABLE_STAGE0_POLL_HANDOFF)
#error EXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS requires a poll stage0 mode
#endif

#if EXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS && !EXPOSE_ENABLE_STAGE0_USB_CONTROL && !EXPOSE_ENABLE_STAGE0_EXPLICIT_DEV
#error EXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS without USB control requires explicit /dev support
#endif

#if EXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS && EXPOSE_ENABLE_STAGE0_USB_CONTROL && !EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND && !EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER && !EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE && !EXPOSE_ENABLE_STAGE0_DATA_MARKER
#error EXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS requires a status marker path when USB control is unbound
#endif

#if EXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS && EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND && EXPOSE_ENABLE_STAGE0_USB_GADGET_NCM
#error EXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS expects ACM or HID command status, not NCM
#endif

#if EXPOSE_ENABLE_STAGE0_USB_ROLE_FORCE && EXPOSE_STAGE0_USB_ROLE_FORCE_INTERVAL_TICKS < 1
#error EXPOSE_STAGE0_USB_ROLE_FORCE_INTERVAL_TICKS must be positive
#endif

#if (EXPOSE_ENABLE_STAGE0_DWELL + EXPOSE_ENABLE_STAGE0_DWELL_HANDOFF + EXPOSE_ENABLE_STAGE0_POLL_HANDOFF + EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF) > 1
#error stage0 execution modes are mutually exclusive
#endif

#define ARRAY_LEN(array) (sizeof(array) / sizeof((array)[0]))

#ifndef LINUX_REBOOT_MAGIC1
#define LINUX_REBOOT_MAGIC1 0xfee1dead
#endif

#ifndef LINUX_REBOOT_MAGIC2
#define LINUX_REBOOT_MAGIC2 672274793
#endif

#ifndef LINUX_REBOOT_CMD_RESTART2
#define LINUX_REBOOT_CMD_RESTART2 0xa1b2c3d4
#endif

extern char **environ;

static int kmsg_fd = -1;

#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
static int stage0_marker_last_sys_block_count = -1;
static int stage0_marker_last_dev_block_count = -1;
static int stage0_marker_last_by_name_count = -1;
static int stage0_marker_by_name_seen = 0;
static int stage0_marker_storage_probe_ran = 0;
static int stage0_marker_control_plane_ran = 0;
static int stage0_marker_control_metadata_mounted = -1;
static int stage0_marker_storage_boot_header = -1;
static int stage0_marker_storage_init_boot_header = -1;
static int stage0_marker_storage_vendor_boot_header = -1;
static int stage0_marker_storage_super_magic = -1;
static int stage0_marker_storage_metadata_mounted = -1;
static int stage0_marker_storage_dsp_mounted = -1;
static int stage0_marker_explicit_nodes = -1;
static int stage0_marker_explicit_by_name = -1;
static int stage0_marker_explicit_failures = -1;
static int stage0_marker_sysfs_partitions = -1;
static int stage0_marker_uevent_partitions = -1;
static int stage0_marker_partnames = -1;
static int stage0_marker_virtual_blocks = -1;
static int stage0_marker_real_blocks = -1;
static int stage0_marker_modules_requested = -1;
static int stage0_marker_modules_loaded = -1;
static int stage0_marker_modules_existed = -1;
static int stage0_marker_modules_failed = -1;
static int stage0_marker_modules_skipped = -1;
static char stage0_marker_modules_failed_sample[128] = "-";
static char stage0_marker_key_module_sample[128] = "-";
static int stage0_marker_keymod_i2c_exynos5 = -99;
static int stage0_marker_keymod_i2c_acpm = -99;
static int stage0_marker_keymod_tcpci_max77759 = -99;
static int stage0_marker_keymod_usb_psy = -99;
static int stage0_marker_keymod_phy_usb = -99;
static int stage0_marker_keymod_dwc3 = -99;
static int stage0_marker_keymod_exynos_drm = -99;
static int stage0_marker_keymod_gs_connector = -99;
static int stage0_marker_keymod_gs_panel = -99;
static int stage0_marker_keymod_panel_staea = -99;
static int stage0_marker_keymod_panel_boe = -99;
static int stage0_marker_ufs_diag_ran = 0;
static int stage0_marker_ufs_device_exists = -1;
static int stage0_marker_ufs_driver_registered = -1;
static int stage0_marker_ufs_driver_bound = -1;
static int stage0_marker_ufs_deferred_device = -1;
static int stage0_marker_ufs_deferred_ufs = -1;
static int stage0_marker_display_diag_ran = 0;
static int stage0_marker_display_card0 = -1;
static int stage0_marker_display_card0_dev = -1;
static int stage0_marker_display_driver_registered = -1;
static int stage0_marker_display_subsystem_exists = -1;
static int stage0_marker_display_subsystem_bound = -1;
static int stage0_marker_display_dsi_exists = -1;
static int stage0_marker_display_dsi_bound = -1;
static int stage0_marker_display_panel_exists = -1;
static int stage0_marker_display_panel_bound = -1;
static int stage0_marker_display_deferred_display = -1;
static int stage0_marker_display_deferred_drm = -1;
static int stage0_marker_display_deferred_dp = -1;
static int stage0_marker_display_deferred_dsi = -1;
static int stage0_marker_display_deferred_panel = -1;
static int stage0_marker_display_deferred_ec = -1;
static int stage0_marker_display_bind_attempted = 0;
static int stage0_marker_display_uevent_attempted = -1;
static int stage0_marker_display_uevent_ok = -1;
static int stage0_marker_display_uevent_failed = -1;
static int stage0_marker_display_reprobe_attempted = -1;
static int stage0_marker_display_reprobe_ok = -1;
static int stage0_marker_display_reprobe_failed = -1;
static int stage0_marker_display_icc_gmc_exists = -1;
static int stage0_marker_display_icc_gmc_bound = -1;
static int stage0_marker_display_icc_gsw_exists = -1;
static int stage0_marker_display_icc_gsw_bound = -1;
static int stage0_marker_display_dc9_exists = -1;
static int stage0_marker_display_dc9_bound = -1;
static int stage0_marker_display_dsi2host_exists = -1;
static int stage0_marker_display_dsi2host_bound = -1;
static int stage0_marker_display_dp_encoder_exists = -1;
static int stage0_marker_display_dp_encoder_bound = -1;
static int stage0_marker_display_mipi_dsi_exists = -1;
static int stage0_marker_display_mipi_dsi_bound = -1;
static int stage0_marker_display_cdphy_bound_count = -1;
static int stage0_marker_display_dpu_block_bound_count = -1;
static int stage0_marker_display_vsdp_driver_exists = -1;
static int stage0_marker_display_dp_bind_result = -2;
static int stage0_marker_display_dp_bind_errno = -1;
static int stage0_marker_display_dptx_exists = -1;
static int stage0_marker_display_dptx_bound = -1;
static int stage0_marker_display_dptx_bind_result = -2;
static int stage0_marker_display_dptx_bind_errno = -1;
static int stage0_marker_display_usb_phy_exists = -1;
static int stage0_marker_display_usb_phy_bound = -1;
static int stage0_marker_display_nvmem_exists = -1;
static int stage0_marker_display_nvmem_bound = -1;
static int stage0_marker_display_dsi0_connector_exists = -1;
static int stage0_marker_display_dsi0_connector_bound = -1;
static int stage0_marker_display_dsi1_connector_exists = -1;
static int stage0_marker_display_dsi1_connector_bound = -1;
static int stage0_marker_display_primary_panel = -1;
static int stage0_marker_display_dsi0_panel = -1;
static int stage0_marker_display_dsi0_bind_result = -2;
static int stage0_marker_display_dsi0_bind_errno = -1;
static int stage0_marker_display_dsi1_bind_result = -2;
static int stage0_marker_display_dsi1_bind_errno = -1;
static int stage0_marker_display_vsdrm_bind_result = -2;
static int stage0_marker_display_vsdrm_bind_errno = -1;
static int stage0_marker_display_mipi_bind_result = -2;
static int stage0_marker_display_mipi_bind_errno = -1;
static int stage0_marker_display_da9188_gpio_exists = -1;
static int stage0_marker_display_da9188_gpio_bound = -1;
static int stage0_marker_display_da9188_gpio_bind_result = -2;
static int stage0_marker_display_da9188_gpio_bind_errno = -1;
static int stage0_marker_display_slg_i2c_exists = -1;
static int stage0_marker_display_slg_i2c_bound = -1;
static int stage0_marker_display_slg_i2c_bind_result = -2;
static int stage0_marker_display_slg_i2c_bind_errno = -1;
static int stage0_marker_display_slg_reg_exists = -1;
static int stage0_marker_display_slg_reg_bound = -1;
static int stage0_marker_display_slg_reg_bind_result = -2;
static int stage0_marker_display_slg_reg_bind_errno = -1;
static int stage0_marker_display_slg_gpio_exists = -1;
static int stage0_marker_display_slg_gpio_bound = -1;
static int stage0_marker_display_slg_gpio_bind_result = -2;
static int stage0_marker_display_slg_gpio_bind_errno = -1;
static int stage0_marker_display_s2dos_exists = -1;
static int stage0_marker_display_s2dos_bound = -1;
static int stage0_marker_display_s2dos_bind_result = -2;
static int stage0_marker_display_s2dos_bind_errno = -1;
static int stage0_marker_stallion_diag_ran = 0;
static int stage0_marker_stallion_hsi2c_exists = -1;
static int stage0_marker_stallion_i2c6_exists = -1;
static int stage0_marker_stallion_tcpc_exists = -1;
static int stage0_marker_stallion_tcpc_bound = -1;
static int stage0_marker_stallion_tcpc_role_exists = -1;
static int stage0_marker_stallion_tcpc_devlink_exists = -1;
static int stage0_marker_stallion_phy_exists = -1;
static int stage0_marker_stallion_phy_bound = -1;
static int stage0_marker_stallion_phy_devlink_exists = -1;
static int stage0_marker_stallion_dwc3_bound = -1;
static int stage0_marker_stallion_usb_bound = -1;
static int stage0_marker_stallion_exynos_drm_bound = -1;
static int stage0_marker_stallion_drmdsim_bound = -1;
static int stage0_marker_stallion_decon_bound_count = -1;
static int stage0_marker_stallion_gs_connector_bound = -1;
static int stage0_marker_stallion_panel_bound = -1;
static int stage0_marker_stallion_card0 = -1;
static int stage0_marker_stallion_card0_dev = -1;
static int stage0_marker_pre_keyboard_captured = -1;
static int stage0_marker_pre_keyboard_tick = -1;
static int stage0_marker_pre_keyboard_drm_count = -1;
static int stage0_marker_pre_keyboard_graphics_count = -1;
static int stage0_marker_pre_keyboard_dri_count = -1;
static int stage0_marker_pre_keyboard_usb_role_count = -1;
static int stage0_marker_pre_keyboard_udc_count = -1;
static int stage0_marker_pre_keyboard_fb0_sysfs = -1;
static int stage0_marker_pre_keyboard_fb0_dev = -1;
static int stage0_marker_pre_keyboard_card0_sysfs = -1;
static int stage0_marker_pre_keyboard_card0_dev = -1;
static int stage0_marker_pre_keyboard_tty0_sysfs = -1;
static int stage0_marker_pre_keyboard_tty0_dev = -1;
static int stage0_marker_pre_keyboard_tty1_sysfs = -1;
static int stage0_marker_pre_keyboard_tty1_dev = -1;
static int stage0_marker_pre_keyboard_ttygs0_sysfs = -1;
static int stage0_marker_pre_keyboard_ttygs0_dev = -1;
static int stage0_marker_pre_keyboard_usb_bound = -1;
static char stage0_marker_partname_samples[96] = "-";
static char stage0_marker_block_samples[96] = "-";
static char stage0_marker_block_parent_samples[96] = "-";
static char stage0_marker_ufs_driver_name[64] = "-";
static char stage0_marker_ufs_deferred_sample[96] = "-";
static char stage0_marker_display_deferred_sample[96] = "-";
static char stage0_marker_display_driver_sample[64] = "-";
static char stage0_marker_display_exact_sample[96] = "-";
static char stage0_marker_display_mipi_dsi_driver_sample[64] = "-";
static char stage0_marker_display_mipi_dsi_modalias_sample[96] = "-";
static char stage0_marker_display_mipi_dsi_compatible_sample[96] = "-";
static char stage0_marker_display_mipi_dsi_name_sample[64] = "-";
static char stage0_marker_display_mipi_dsi_override_sample[64] = "-";
static char stage0_marker_display_slg_i2c_name_sample[64] = "-";
static char stage0_marker_display_slg_i2c_modalias_sample[96] = "-";
static char stage0_marker_display_slg_i2c_compatible_sample[96] = "-";
static char stage0_marker_display_slg_sample[96] = "-";
static char stage0_marker_display_kmsg_sample[128] = "-";
static char stage0_marker_stallion_usb_sample[96] = "-";
static char stage0_marker_stallion_display_sample[96] = "-";
static char stage0_marker_payload_drm_inventory_sample[96] = "-";
static char stage0_marker_payload_drm_target_sample[96] = "-";
static char stage0_marker_pre_keyboard_drm_sample[32] = "-";
static char stage0_marker_pre_keyboard_graphics_sample[24] = "-";
static char stage0_marker_pre_keyboard_dri_sample[24] = "-";
#endif

#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
// @ref LLP 0114#m9-self-contained-temporary-os-session - Android pmsg survives into logcat -L when pstore exposes it
#define ANDROID_LOGGER_MAGIC 'l'
#define ANDROID_LOG_ID_MAIN 0
#define ANDROID_LOG_INFO_PRIORITY 4
#define EXPOSE_PMSG_MAX_TAG_BYTES 64
#define EXPOSE_PMSG_MAX_MESSAGE_BYTES 240

struct android_pmsg_log_header {
    uint8_t magic;
    uint16_t len;
    uint16_t uid;
    uint16_t pid;
} __attribute__((packed));

struct android_log_time {
    uint32_t tv_sec;
    uint32_t tv_nsec;
} __attribute__((packed));

struct android_log_header {
    uint8_t id;
    uint16_t tid;
    struct android_log_time realtime;
} __attribute__((packed));

static int pmsg_fd = -1;

static void reset_pmsg_fd(void) {
    if (pmsg_fd >= 0) {
        (void)close(pmsg_fd);
        pmsg_fd = -1;
    }
}

static void ensure_pmsg(void) {
    if (pmsg_fd >= 0) {
        return;
    }

    pmsg_fd = open("/dev/pmsg0", O_WRONLY | O_CLOEXEC);
}

static void pmsg_write_record(const char *tag, const char *message) {
    struct android_pmsg_log_header pmsg_header;
    struct android_log_header log_header;
    struct timespec now;
    char priority = ANDROID_LOG_INFO_PRIORITY;
    struct iovec vec[5];
    size_t tag_len = strlen(tag) + 1;
    size_t message_len = strlen(message) + 1;
    size_t payload_len = sizeof(priority) + tag_len + message_len;
    ssize_t expected_len;
    ssize_t written_len;

    ensure_pmsg();
    if (pmsg_fd < 0 || tag_len > EXPOSE_PMSG_MAX_TAG_BYTES ||
            message_len > EXPOSE_PMSG_MAX_MESSAGE_BYTES || payload_len > 4000) {
        return;
    }

    if (clock_gettime(CLOCK_REALTIME, &now) != 0) {
        now.tv_sec = 0;
        now.tv_nsec = 0;
    }

    pmsg_header.magic = ANDROID_LOGGER_MAGIC;
    pmsg_header.len = (uint16_t)(sizeof(pmsg_header) + sizeof(log_header) + payload_len);
    pmsg_header.uid = (uint16_t)getuid();
    pmsg_header.pid = (uint16_t)getpid();

    log_header.id = ANDROID_LOG_ID_MAIN;
    log_header.tid = (uint16_t)syscall(SYS_gettid);
    log_header.realtime.tv_sec = (uint32_t)now.tv_sec;
    log_header.realtime.tv_nsec = (uint32_t)now.tv_nsec;

    vec[0].iov_base = &pmsg_header;
    vec[0].iov_len = sizeof(pmsg_header);
    vec[1].iov_base = &log_header;
    vec[1].iov_len = sizeof(log_header);
    vec[2].iov_base = &priority;
    vec[2].iov_len = sizeof(priority);
    vec[3].iov_base = (char *)tag;
    vec[3].iov_len = tag_len;
    vec[4].iov_base = (char *)message;
    vec[4].iov_len = message_len;

    expected_len = (ssize_t)(sizeof(pmsg_header) + sizeof(log_header) + payload_len);
    written_len = writev(pmsg_fd, vec, ARRAY_LEN(vec));
    if (written_len == expected_len) {
        (void)fsync(pmsg_fd);
    }
}

static void pmsg_markerf(const char *format, ...) {
    char buffer[EXPOSE_PMSG_MAX_MESSAGE_BYTES];
    va_list args;
    int written;

    va_start(args, format);
    written = vsnprintf(buffer, sizeof(buffer), format, args);
    va_end(args);
    if (written < 0) {
        return;
    }
    buffer[sizeof(buffer) - 1] = '\0';

    pmsg_write_record("EXPOSE-STAGE0", buffer);
}
#endif

static void ensure_kmsg(void) {
    if (kmsg_fd >= 0) {
        return;
    }

    (void)mkdir("/dev", 0755);
    if (access("/dev/kmsg", F_OK) != 0) {
        (void)mknod("/dev/kmsg", S_IFCHR | 0600, makedev(1, 11));
    }

    kmsg_fd = open("/dev/kmsg", O_WRONLY | O_CLOEXEC);
}

static void kmsgf(const char *format, ...) {
    char buffer[512];
    int offset;
    int written;
    ssize_t ignored;
    va_list args;

    ensure_kmsg();
    if (kmsg_fd < 0) {
        return;
    }

    offset = snprintf(buffer, sizeof(buffer),
        "<6>EXPOSE-BUILTIN-NATIVE-INIT: tag=%s ", EXPOSE_INIT_TAG);
    if (offset < 0 || (size_t)offset >= sizeof(buffer)) {
        return;
    }

    va_start(args, format);
    written = vsnprintf(buffer + offset, sizeof(buffer) - (size_t)offset, format, args);
    va_end(args);
    if (written < 0) {
        return;
    }

    buffer[sizeof(buffer) - 1] = '\0';
    strncat(buffer, "\n", sizeof(buffer) - strlen(buffer) - 1);
    ignored = write(kmsg_fd, buffer, strlen(buffer));
    (void)ignored;
}

static void reset_kmsg_fd(void) {
    if (kmsg_fd >= 0) {
        (void)close(kmsg_fd);
        kmsg_fd = -1;
    }
}

#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
static const char *stage0_marker_mode(void) {
#if EXPOSE_ENABLE_STAGE0_DWELL
    return "dwell";
#elif EXPOSE_ENABLE_STAGE0_DWELL_HANDOFF
    return "dwell_handoff";
#elif EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF
    return "poll_no_handoff";
#elif EXPOSE_ENABLE_STAGE0_POLL_HANDOFF
    return "poll_handoff";
#else
    return "none";
#endif
}
#endif

#if EXPOSE_ENABLE_STAGE0_DATA_MARKER
static int write_stage0_data_marker_file(const char *path, const char *content) {
    int fd;
    const char *cursor = content;
    size_t remaining = strlen(content);

    fd = open(path, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC | O_NOFOLLOW, 0666);
    if (fd < 0) {
        return -1;
    }

    while (remaining > 0) {
        ssize_t written = write(fd, cursor, remaining);

        if (written < 0) {
            int saved_errno = errno;
            (void)close(fd);
            errno = saved_errno;
            return -1;
        }
        if (written == 0) {
            (void)close(fd);
            errno = EIO;
            return -1;
        }
        cursor += written;
        remaining -= (size_t)written;
    }

    (void)fchmod(fd, 0666);
    (void)fsync(fd);
    if (close(fd) != 0) {
        return -1;
    }
    return 0;
}

static void mkdir_stage0_marker_parent(const char *path) {
    char parent[256];
    char *last_slash;

    if (snprintf(parent, sizeof(parent), "%s", path) >= (int)sizeof(parent)) {
        return;
    }

    last_slash = strrchr(parent, '/');
    if (last_slash == 0 || last_slash == parent) {
        return;
    }

    *last_slash = '\0';
    (void)mkdir(parent, 0755);
}

static void format_stage0_data_marker(char *buffer, size_t buffer_size) {
    if (buffer_size == 0) {
        return;
    }

    (void)snprintf(buffer, buffer_size,
        "version=1\n"
        "tag=%s\n"
        "pid=%d\n"
        "ppid=%d\n"
        "mode=%s\n"
        "handoff_target=%s\n"
        "handoff_argv0=%s\n"
        "poll_seconds=%d\n"
        "sys_block_count=%d\n"
        "dev_block_count=%d\n"
        "by_name_count=%d\n"
        "by_name_seen=%d\n"
        "explicit_nodes=%d\n"
        "explicit_by_name=%d\n"
        "explicit_failures=%d\n"
        "sysfs_partitions=%d\n"
        "uevent_partitions=%d\n"
        "partname_count=%d\n"
        "partname_samples=%s\n"
        "virtual_blocks=%d\n"
        "real_blocks=%d\n"
        "block_samples=%s\n"
        "block_parent_samples=%s\n"
        "modules_requested=%d\n"
        "modules_loaded=%d\n"
        "modules_existed=%d\n"
        "modules_failed=%d\n"
        "modules_failed_sample=%s\n"
        "modules_skipped=%d\n"
        "ufs_diag_ran=%d\n"
        "ufs_device_exists=%d\n"
        "ufs_driver_registered=%d\n"
        "ufs_driver_bound=%d\n"
        "ufs_driver_name=%s\n"
        "ufs_deferred_device=%d\n"
        "ufs_deferred_ufs=%d\n"
        "ufs_deferred_sample=%s\n"
        "storage_probe_ran=%d\n"
        "storage_boot_header=%d\n"
        "storage_init_boot_header=%d\n"
        "storage_vendor_boot_header=%d\n"
        "storage_super_magic=%d\n"
        "storage_metadata_mounted=%d\n"
        "storage_dsp_mounted=%d\n"
        "control_plane_ran=%d\n"
        "control_metadata_mounted=%d\n"
        "control_seconds=%d\n"
        "display_card0=%d\n"
        "display_card0_dev=%d\n"
        "display_driver_registered=%d\n"
        "display_driver_sample=%s\n"
        "display_subsystem_exists=%d\n"
        "display_subsystem_bound=%d\n"
        "display_mipi_dsi_exists=%d\n"
        "display_mipi_dsi_bound=%d\n"
        "display_mipi_dsi_driver=%s\n"
        "display_primary_panel=%d\n"
        "display_dsi0_panel=%d\n"
        "display_exact_sample=%s\n"
        "payload_drm_inventory=%s\n"
        "payload_drm_target=%s\n"
        "ramdisk_marker_path=%s\n"
        "marker_path=%s\n",
        EXPOSE_INIT_TAG,
        (int)getpid(),
        (int)getppid(),
        stage0_marker_mode(),
        EXPOSE_STOCK_INIT_PATH,
        EXPOSE_STOCK_INIT_ARG0,
        EXPOSE_STAGE0_DWELL_SECONDS,
        stage0_marker_last_sys_block_count,
        stage0_marker_last_dev_block_count,
        stage0_marker_last_by_name_count,
        stage0_marker_by_name_seen,
        stage0_marker_explicit_nodes,
        stage0_marker_explicit_by_name,
        stage0_marker_explicit_failures,
        stage0_marker_sysfs_partitions,
        stage0_marker_uevent_partitions,
        stage0_marker_partnames,
        stage0_marker_partname_samples,
        stage0_marker_virtual_blocks,
        stage0_marker_real_blocks,
        stage0_marker_block_samples,
        stage0_marker_block_parent_samples,
        stage0_marker_modules_requested,
        stage0_marker_modules_loaded,
        stage0_marker_modules_existed,
        stage0_marker_modules_failed,
        stage0_marker_modules_failed_sample,
        stage0_marker_modules_skipped,
        stage0_marker_ufs_diag_ran,
        stage0_marker_ufs_device_exists,
        stage0_marker_ufs_driver_registered,
        stage0_marker_ufs_driver_bound,
        stage0_marker_ufs_driver_name,
        stage0_marker_ufs_deferred_device,
        stage0_marker_ufs_deferred_ufs,
        stage0_marker_ufs_deferred_sample,
        stage0_marker_storage_probe_ran,
        stage0_marker_storage_boot_header,
        stage0_marker_storage_init_boot_header,
        stage0_marker_storage_vendor_boot_header,
        stage0_marker_storage_super_magic,
        stage0_marker_storage_metadata_mounted,
        stage0_marker_storage_dsp_mounted,
        stage0_marker_control_plane_ran,
        stage0_marker_control_metadata_mounted,
        EXPOSE_STAGE0_CONTROL_SECONDS,
        stage0_marker_display_card0,
        stage0_marker_display_card0_dev,
        stage0_marker_display_driver_registered,
        stage0_marker_display_driver_sample,
        stage0_marker_display_subsystem_exists,
        stage0_marker_display_subsystem_bound,
        stage0_marker_display_mipi_dsi_exists,
        stage0_marker_display_mipi_dsi_bound,
        stage0_marker_display_mipi_dsi_driver_sample,
        stage0_marker_display_primary_panel,
        stage0_marker_display_dsi0_panel,
        stage0_marker_display_exact_sample,
        stage0_marker_payload_drm_inventory_sample,
        stage0_marker_payload_drm_target_sample,
        EXPOSE_STAGE0_RAMDISK_MARKER_PATH,
        EXPOSE_STAGE0_DATA_MARKER_PATH);
    buffer[buffer_size - 1] = '\0';
}

static void publish_stage0_data_marker(void) {
    char marker[8192];
    pid_t pid;

    // @ref LLP 0114#stage0-data-marker-channel - handoff probes need evidence that survives Android log churn
    format_stage0_data_marker(marker, sizeof(marker));
    mkdir_stage0_marker_parent(EXPOSE_STAGE0_RAMDISK_MARKER_PATH);
    if (write_stage0_data_marker_file(EXPOSE_STAGE0_RAMDISK_MARKER_PATH, marker) == 0) {
        kmsgf("event=stage0_ramdisk_marker_written path=%s", EXPOSE_STAGE0_RAMDISK_MARKER_PATH);
    } else {
        kmsgf("event=stage0_ramdisk_marker_failed path=%s errno=%d",
            EXPOSE_STAGE0_RAMDISK_MARKER_PATH, errno);
    }

    pid = fork();
    if (pid < 0) {
        kmsgf("event=stage0_data_marker_fork_failed path=%s errno=%d",
            EXPOSE_STAGE0_DATA_MARKER_PATH, errno);
        return;
    }

    if (pid == 0) {
        int attempt;

        (void)prctl(PR_SET_NAME, "expose-marker", 0, 0, 0);
        reset_kmsg_fd();
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
        reset_pmsg_fd();
#endif
        for (attempt = 0; attempt < EXPOSE_STAGE0_DATA_MARKER_ATTEMPTS; attempt++) {
            mkdir_stage0_marker_parent(EXPOSE_STAGE0_DATA_MARKER_PATH);
            if (write_stage0_data_marker_file(EXPOSE_STAGE0_DATA_MARKER_PATH, marker) == 0) {
                _exit(0);
            }
            sleep(EXPOSE_STAGE0_DATA_MARKER_INTERVAL_SECONDS);
        }
        _exit(2);
    }

    kmsgf("event=stage0_data_marker_spawned pid=%d path=%s attempts=%d interval=%d",
        (int)pid, EXPOSE_STAGE0_DATA_MARKER_PATH,
        EXPOSE_STAGE0_DATA_MARKER_ATTEMPTS,
        EXPOSE_STAGE0_DATA_MARKER_INTERVAL_SECONDS);
}
#endif

#if EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
static int write_stage0_buffer(int fd, const char *content, size_t length) {
    const char *cursor = content;
    size_t remaining = length;

    while (remaining > 0) {
        ssize_t written = write(fd, cursor, remaining);

        if (written < 0) {
            return -1;
        }
        if (written == 0) {
            errno = EIO;
            return -1;
        }
        cursor += written;
        remaining -= (size_t)written;
    }

    return 0;
}

static int read_stage0_boot_prop_file(const char *path, char **content, size_t *length) {
    int fd;
    char *buffer;
    size_t capacity = 16384;
    size_t used = 0;

    fd = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) {
        return -1;
    }

    buffer = malloc(capacity + 1);
    if (buffer == 0) {
        int saved_errno = errno;
        (void)close(fd);
        errno = saved_errno;
        return -1;
    }

    for (;;) {
        ssize_t got;

        if (used == capacity) {
            free(buffer);
            (void)close(fd);
            errno = EFBIG;
            return -1;
        }

        got = read(fd, buffer + used, capacity - used);
        if (got < 0) {
            int saved_errno = errno;
            free(buffer);
            (void)close(fd);
            errno = saved_errno;
            return -1;
        }
        if (got == 0) {
            break;
        }
        used += (size_t)got;
    }

    (void)close(fd);
    buffer[used] = '\0';
    *content = buffer;
    *length = used;
    return 0;
}

static int line_starts_with_property(const char *line, size_t line_length, const char *key) {
    size_t key_length = strlen(key);

    return line_length > key_length &&
        memcmp(line, key, key_length) == 0 &&
        line[key_length] == '=';
}

static int rewrite_stage0_boot_prop_marker_file(
        const char *path,
        const char *key,
        const char *value,
        const char *extra_content) {
    char *input = 0;
    char *output = 0;
    size_t input_length = 0;
    size_t output_capacity;
    size_t output_length = 0;
    size_t key_length = strlen(key);
    size_t value_length = strlen(value);
    size_t extra_length = strlen(extra_content);
    size_t offset = 0;
    int replaced = 0;
    int fd;
    int result = -1;

    if (read_stage0_boot_prop_file(path, &input, &input_length) != 0) {
        return -1;
    }

    output_capacity = input_length + key_length + value_length + extra_length + 8;
    output = malloc(output_capacity + 1);
    if (output == 0) {
        free(input);
        return -1;
    }

    while (offset < input_length) {
        size_t line_start = offset;
        size_t line_end = line_start;
        size_t line_length;

        while (line_end < input_length && input[line_end] != '\n') {
            line_end++;
        }
        line_length = line_end - line_start;

        if (!replaced && line_starts_with_property(input + line_start, line_length, key)) {
            output_length += (size_t)snprintf(output + output_length,
                output_capacity + 1 - output_length, "%s=%s\n", key, value);
            replaced = 1;
        } else {
            memcpy(output + output_length, input + line_start, line_length);
            output_length += line_length;
            if (line_end < input_length) {
                output[output_length++] = '\n';
            }
        }

        offset = line_end < input_length ? line_end + 1 : line_end;
    }

    if (!replaced) {
        output_length += (size_t)snprintf(output + output_length,
            output_capacity + 1 - output_length, "%s=%s\n", key, value);
    }

    memcpy(output + output_length, extra_content, extra_length);
    output_length += extra_length;

    fd = open(path, O_WRONLY | O_TRUNC | O_CLOEXEC | O_NOFOLLOW);
    if (fd >= 0) {
        int saved_errno = 0;

        if (write_stage0_buffer(fd, output, output_length) != 0) {
            saved_errno = errno;
        } else if (fsync(fd) != 0) {
            saved_errno = errno;
        }
        if (close(fd) != 0 && saved_errno == 0) {
            saved_errno = errno;
        }
        if (saved_errno == 0) {
            result = 0;
        } else {
            errno = saved_errno;
        }
    }

    free(output);
    free(input);
    return result;
}

static void format_stage0_boot_prop_marker(char *buffer, size_t buffer_size) {
    if (buffer_size == 0) {
        return;
    }

    (void)snprintf(buffer, buffer_size,
        "\n"
        "# expose stage0 runtime marker\n"
        "%s.stage0=1\n"
        "%s.mode=%s\n"
        "%s.poll=%d\n"
        "%s.sysblk=%d\n"
        "%s.devblk=%d\n"
        "%s.byname=%d\n"
        "%s.bynameseen=%d\n"
        "%s.explnodes=%d\n"
        "%s.explby=%d\n"
        "%s.explfail=%d\n"
        "%s.syspart=%d\n"
        "%s.uevpart=%d\n"
        "%s.partname=%d\n"
        "%s.partnames=%s\n"
        "%s.virtblk=%d\n"
        "%s.realblk=%d\n"
        "%s.blocks=%s\n"
        "%s.blkparents=%s\n"
        "%s.modreq=%d\n"
        "%s.modload=%d\n"
        "%s.modexist=%d\n"
        "%s.modfail=%d\n"
        "%s.modfailsample=%s\n"
        "%s.modskip=%d\n"
        "%s.modkeys=%s\n"
        "%s.ufsdiag=%d\n"
        "%s.ufsdev=%d\n"
        "%s.ufsreg=%d\n"
        "%s.ufsbound=%d\n"
        "%s.ufsdriver=%s\n"
        "%s.ufsdefdev=%d\n"
        "%s.ufsdefufs=%d\n"
        "%s.ufsdefsample=%s\n"
        "%s.dispdiag=%d\n"
        "%s.staldiag=%d\n"
        "%s.stalhsi2c=%d\n"
        "%s.stali2c6=%d\n"
        "%s.staltcpc=%d\n"
        "%s.staltcpcb=%d\n"
        "%s.stalrole=%d\n"
        "%s.staltcpcdl=%d\n"
        "%s.stalph=%d\n"
        "%s.stalphb=%d\n"
        "%s.stalphdl=%d\n"
        "%s.staldwc3b=%d\n"
        "%s.stalusbb=%d\n"
        "%s.stalexdrmb=%d\n"
        "%s.staldsimb=%d\n"
        "%s.staldeconb=%d\n"
        "%s.stalgscb=%d\n"
        "%s.stalpanelb=%d\n"
        "%s.stalcard0=%d\n"
        "%s.stalcard0dev=%d\n"
        "%s.stalusbsample=%s\n"
        "%s.staldispsample=%s\n"
        "%s.dispcard0=%d\n"
        "%s.dispcard0dev=%d\n"
        "%s.dispdrv=%d\n"
        "%s.dispdrvsample=%s\n"
        "%s.dispsub=%d\n"
        "%s.dispsubb=%d\n"
        "%s.dispdsi=%d\n"
        "%s.dispdsib=%d\n"
        "%s.disppanel=%d\n"
        "%s.disppanelb=%d\n"
        "%s.dispdefdisplay=%d\n"
        "%s.dispdefdrm=%d\n"
        "%s.dispdefdp=%d\n"
        "%s.dispdefdsi=%d\n"
        "%s.dispdefpanel=%d\n"
        "%s.dispdefec=%d\n"
        "%s.dispdefsample=%s\n"
        "%s.dispbinda=%d\n"
        "%s.dispuevreq=%d\n"
        "%s.dispuevok=%d\n"
        "%s.dispuevfail=%d\n"
        "%s.disprepreq=%d\n"
        "%s.disprepok=%d\n"
        "%s.disprepfail=%d\n"
        "%s.dispiccgmc=%d\n"
        "%s.dispiccgmcb=%d\n"
        "%s.dispiccgsw=%d\n"
        "%s.dispiccgswb=%d\n"
        "%s.dispdc9=%d\n"
        "%s.dispdc9b=%d\n"
        "%s.dispd2h=%d\n"
        "%s.dispd2hb=%d\n"
        "%s.dispdp=%d\n"
        "%s.dispdpb=%d\n"
        "%s.dispvsdpdrv=%d\n"
        "%s.dispdpbr=%d\n"
        "%s.dispdpbe=%d\n"
        "%s.dispdptx=%d\n"
        "%s.dispdptxb=%d\n"
        "%s.dispdptxbr=%d\n"
        "%s.dispdptxbe=%d\n"
        "%s.dispusbphy=%d\n"
        "%s.dispusbphyb=%d\n"
        "%s.dispnvmem=%d\n"
        "%s.dispnvmemb=%d\n"
        "%s.dispconn0=%d\n"
        "%s.dispconn0b=%d\n"
        "%s.dispconn1=%d\n"
        "%s.dispconn1b=%d\n"
        "%s.dispppanel=%d\n"
        "%s.dispc0panel=%d\n"
        "%s.dispc0br=%d\n"
        "%s.dispc0be=%d\n"
        "%s.dispc1br=%d\n"
        "%s.dispc1be=%d\n"
        "%s.dispvdrmbr=%d\n"
        "%s.dispvdrmbe=%d\n"
        "%s.dispmpbr=%d\n"
        "%s.dispmpbe=%d\n"
        "%s.dispmdsi=%d\n"
        "%s.dispmdsib=%d\n"
        "%s.dispmdsidrv=%s\n"
        "%s.dispmdsialias=%s\n"
        "%s.dispmdsicomp=%s\n"
        "%s.dispmdsiname=%s\n"
        "%s.dispmdsiover=%s\n"
        "%s.dispda9gpio=%d\n"
        "%s.dispda9gpiob=%d\n"
        "%s.dispda9gbr=%d\n"
        "%s.dispda9gbe=%d\n"
        "%s.dispslgi2c=%d\n"
        "%s.dispslgi2cb=%d\n"
        "%s.dispslgbir=%d\n"
        "%s.dispslgbie=%d\n"
        "%s.dispslginame=%s\n"
        "%s.dispslgialias=%s\n"
        "%s.dispslgicomp=%s\n"
        "%s.dispslgreg=%d\n"
        "%s.dispslgregb=%d\n"
        "%s.dispslgrbr=%d\n"
        "%s.dispslgrbe=%d\n"
        "%s.dispslggpio=%d\n"
        "%s.dispslggpiob=%d\n"
        "%s.dispslggbr=%d\n"
        "%s.dispslggbe=%d\n"
        "%s.disps2dos=%d\n"
        "%s.disps2dosb=%d\n"
        "%s.disps2br=%d\n"
        "%s.disps2be=%d\n"
        "%s.dispslgsample=%s\n"
        "%s.dispcdphyb=%d\n"
        "%s.dispdpub=%d\n"
        "%s.dispexact=%s\n"
        "%s.dispkmsg=%s\n"
        "%s.paydrminv=%s\n"
        "%s.paydrmtgt=%s\n"
        "%s.prekbd=%d\n"
        "%s.prekbdtick=%d\n"
        "%s.prekbddrm=%d\n"
        "%s.prekbdgfx=%d\n"
        "%s.prekbddri=%d\n"
        "%s.prekbdrole=%d\n"
        "%s.prekbdudc=%d\n"
        "%s.prekbdfb0s=%d\n"
        "%s.prekbdfb0d=%d\n"
        "%s.prekbdc0s=%d\n"
        "%s.prekbdc0d=%d\n"
        "%s.prekbdtty0s=%d\n"
        "%s.prekbdtty0d=%d\n"
        "%s.prekbdtty1s=%d\n"
        "%s.prekbdtty1d=%d\n"
        "%s.prekbdttygs0s=%d\n"
        "%s.prekbdttygs0d=%d\n"
        "%s.prekbdusbbound=%d\n"
        "%s.prekbddrmsample=%s\n"
        "%s.prekbdgfxsample=%s\n"
        "%s.prekbddrisample=%s\n"
        "%s.storage=%d\n"
        "%s.storageboot=%d\n"
        "%s.storageinitboot=%d\n"
        "%s.storagevendorboot=%d\n"
        "%s.storagesuper=%d\n"
        "%s.storagemetadata=%d\n"
        "%s.storagedsp=%d\n"
        "%s.control=%d\n"
        "%s.metadata=%d\n",
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_mode(),
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, EXPOSE_STAGE0_DWELL_SECONDS,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_last_sys_block_count,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_last_dev_block_count,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_last_by_name_count,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_by_name_seen,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_explicit_nodes,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_explicit_by_name,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_explicit_failures,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_sysfs_partitions,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_uevent_partitions,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_partnames,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_partname_samples,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_virtual_blocks,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_real_blocks,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_block_samples,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_block_parent_samples,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_modules_requested,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_modules_loaded,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_modules_existed,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_modules_failed,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_modules_failed_sample,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_modules_skipped,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_key_module_sample,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_ufs_diag_ran,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_ufs_device_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_ufs_driver_registered,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_ufs_driver_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_ufs_driver_name,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_ufs_deferred_device,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_ufs_deferred_ufs,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_ufs_deferred_sample,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_diag_ran,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_stallion_diag_ran,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_stallion_hsi2c_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_stallion_i2c6_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_stallion_tcpc_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_stallion_tcpc_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_stallion_tcpc_role_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_stallion_tcpc_devlink_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_stallion_phy_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_stallion_phy_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_stallion_phy_devlink_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_stallion_dwc3_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_stallion_usb_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_stallion_exynos_drm_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_stallion_drmdsim_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_stallion_decon_bound_count,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_stallion_gs_connector_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_stallion_panel_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_stallion_card0,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_stallion_card0_dev,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_stallion_usb_sample,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_stallion_display_sample,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_card0,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_card0_dev,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_driver_registered,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_driver_sample,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_subsystem_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_subsystem_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_dsi_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_dsi_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_panel_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_panel_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_deferred_display,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_deferred_drm,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_deferred_dp,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_deferred_dsi,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_deferred_panel,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_deferred_ec,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_deferred_sample,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_bind_attempted,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_uevent_attempted,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_uevent_ok,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_uevent_failed,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_reprobe_attempted,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_reprobe_ok,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_reprobe_failed,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_icc_gmc_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_icc_gmc_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_icc_gsw_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_icc_gsw_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_dc9_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_dc9_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_dsi2host_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_dsi2host_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_dp_encoder_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_dp_encoder_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_vsdp_driver_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_dp_bind_result,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_dp_bind_errno,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_dptx_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_dptx_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_dptx_bind_result,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_dptx_bind_errno,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_usb_phy_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_usb_phy_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_nvmem_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_nvmem_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_dsi0_connector_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_dsi0_connector_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_dsi1_connector_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_dsi1_connector_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_primary_panel,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_dsi0_panel,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_dsi0_bind_result,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_dsi0_bind_errno,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_dsi1_bind_result,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_dsi1_bind_errno,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_vsdrm_bind_result,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_vsdrm_bind_errno,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_mipi_bind_result,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_mipi_bind_errno,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_mipi_dsi_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_mipi_dsi_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_mipi_dsi_driver_sample,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_mipi_dsi_modalias_sample,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_mipi_dsi_compatible_sample,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_mipi_dsi_name_sample,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_mipi_dsi_override_sample,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_da9188_gpio_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_da9188_gpio_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_da9188_gpio_bind_result,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_da9188_gpio_bind_errno,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_slg_i2c_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_slg_i2c_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_slg_i2c_bind_result,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_slg_i2c_bind_errno,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_slg_i2c_name_sample,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_slg_i2c_modalias_sample,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_slg_i2c_compatible_sample,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_slg_reg_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_slg_reg_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_slg_reg_bind_result,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_slg_reg_bind_errno,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_slg_gpio_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_slg_gpio_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_slg_gpio_bind_result,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_slg_gpio_bind_errno,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_s2dos_exists,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_s2dos_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_s2dos_bind_result,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_s2dos_bind_errno,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_slg_sample,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_cdphy_bound_count,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_dpu_block_bound_count,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_exact_sample,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_display_kmsg_sample,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_payload_drm_inventory_sample,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_payload_drm_target_sample,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_pre_keyboard_captured,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_pre_keyboard_tick,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_pre_keyboard_drm_count,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_pre_keyboard_graphics_count,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_pre_keyboard_dri_count,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_pre_keyboard_usb_role_count,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_pre_keyboard_udc_count,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_pre_keyboard_fb0_sysfs,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_pre_keyboard_fb0_dev,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_pre_keyboard_card0_sysfs,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_pre_keyboard_card0_dev,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_pre_keyboard_tty0_sysfs,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_pre_keyboard_tty0_dev,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_pre_keyboard_tty1_sysfs,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_pre_keyboard_tty1_dev,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_pre_keyboard_ttygs0_sysfs,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_pre_keyboard_ttygs0_dev,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_pre_keyboard_usb_bound,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_pre_keyboard_drm_sample,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_pre_keyboard_graphics_sample,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_pre_keyboard_dri_sample,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_storage_probe_ran,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_storage_boot_header,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_storage_init_boot_header,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_storage_vendor_boot_header,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_storage_super_magic,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_storage_metadata_mounted,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_storage_dsp_mounted,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_control_plane_ran,
        EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX, stage0_marker_control_metadata_mounted);
    buffer[buffer_size - 1] = '\0';
}

static void publish_stage0_boot_prop_marker(void) {
    char marker[12288];
    char value[128];

    // @ref LLP 0116#progress-note-pixel-runtime-buildprop-evidence-channel-2026-04-29 - Pixel preserves ramdisk build properties after stock init handoff
    format_stage0_boot_prop_marker(marker, sizeof(marker));
    (void)snprintf(value, sizeof(value), "expose-v5-by%d-pn%d-sp%d-up%d-vb%d-rb%d-ml%d-mf%d-st%d-sm%d-ct%d-md%d",
        stage0_marker_last_by_name_count,
        stage0_marker_partnames,
        stage0_marker_sysfs_partitions,
        stage0_marker_uevent_partitions,
        stage0_marker_virtual_blocks,
        stage0_marker_real_blocks,
        stage0_marker_modules_loaded,
        stage0_marker_modules_failed,
        stage0_marker_storage_probe_ran,
        stage0_marker_storage_metadata_mounted,
        stage0_marker_control_plane_ran,
        stage0_marker_control_metadata_mounted);
    if (EXPOSE_ENABLE_STAGE0_UFS_DRIVER_DIAG) {
        (void)snprintf(value, sizeof(value),
            "expose-v5-by%d-vb%d-rb%d-ml%d-mf%d-ufsd%d-ufsb%d-ufsr%d-st%d-sm%d",
            stage0_marker_last_by_name_count,
            stage0_marker_virtual_blocks,
            stage0_marker_real_blocks,
            stage0_marker_modules_loaded,
            stage0_marker_modules_failed,
            stage0_marker_ufs_device_exists,
            stage0_marker_ufs_driver_bound,
            stage0_marker_ufs_driver_registered,
            stage0_marker_storage_probe_ran,
            stage0_marker_storage_metadata_mounted);
    }
    if (EXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS) {
        (void)snprintf(value, sizeof(value),
            "expose-v6-by%d-vb%d-rb%d-ml%d-mf%d-ufsb%d-pkd%d-pkc%d-pfb%d-pc0%d",
            stage0_marker_last_by_name_count,
            stage0_marker_virtual_blocks,
            stage0_marker_real_blocks,
            stage0_marker_modules_loaded,
            stage0_marker_modules_failed,
            stage0_marker_ufs_driver_bound,
            stage0_marker_pre_keyboard_drm_count,
            stage0_marker_pre_keyboard_card0_sysfs,
            stage0_marker_pre_keyboard_fb0_sysfs,
            stage0_marker_pre_keyboard_card0_dev);
    }
    if (EXPOSE_ENABLE_STAGE0_DISPLAY_DRIVER_DIAG) {
        (void)snprintf(value, sizeof(value),
            "expose-v16-b%d-m%d-f%d-u%d-c%d-p%d-sx%d-st%d-sp%d-sc%d-db%d-nb%d-ie%d-ia%d",
            stage0_marker_last_by_name_count,
            stage0_marker_modules_loaded,
            stage0_marker_modules_failed,
            stage0_marker_ufs_driver_bound,
            stage0_marker_display_card0,
            stage0_marker_display_deferred_dp,
            stage0_marker_stallion_exynos_drm_bound,
            stage0_marker_stallion_tcpc_bound,
            stage0_marker_stallion_panel_bound,
            stage0_marker_stallion_card0,
            stage0_marker_display_dptx_bound,
            stage0_marker_display_nvmem_bound,
            stage0_marker_keymod_i2c_exynos5,
            stage0_marker_keymod_i2c_acpm);
    }
    value[sizeof(value) - 1] = '\0';

    if (rewrite_stage0_boot_prop_marker_file(
            EXPOSE_STAGE0_BOOT_PROP_MARKER_PATH,
            EXPOSE_STAGE0_BOOT_PROP_MARKER_KEY,
            value,
            marker) == 0) {
        kmsgf("event=stage0_boot_prop_marker_written path=%s key=%s value=%s prefix=%s mode=%s by_name=%d storage=%d control=%d metadata=%d",
            EXPOSE_STAGE0_BOOT_PROP_MARKER_PATH,
            EXPOSE_STAGE0_BOOT_PROP_MARKER_KEY,
            value,
            EXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX,
            stage0_marker_mode(),
            stage0_marker_last_by_name_count,
            stage0_marker_storage_probe_ran,
            stage0_marker_control_plane_ran,
            stage0_marker_control_metadata_mounted);
    } else {
        kmsgf("event=stage0_boot_prop_marker_failed path=%s errno=%d",
            EXPOSE_STAGE0_BOOT_PROP_MARKER_PATH, errno);
    }
}
#endif

static void sanitize_text(char *buffer, ssize_t length) {
    ssize_t i;

    for (i = 0; i < length; i++) {
        unsigned char value = (unsigned char)buffer[i];

        if (value == '\0' || value == '\n' || value == '\r' || value == '\t') {
            buffer[i] = ' ';
        } else if (value < 0x20 || value >= 0x7f) {
            buffer[i] = '.';
        }
    }
    buffer[length] = '\0';
}

static void log_file_prefix(const char *label, const char *path, size_t max_bytes) {
    char buffer[257];
    int fd;
    ssize_t read_len;

    if (max_bytes >= sizeof(buffer)) {
        max_bytes = sizeof(buffer) - 1;
    }

    fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        kmsgf("event=file_open_failed label=%s path=%s errno=%d", label, path, errno);
        return;
    }

    read_len = read(fd, buffer, max_bytes);
    if (read_len < 0) {
        kmsgf("event=file_read_failed label=%s path=%s errno=%d", label, path, errno);
        (void)close(fd);
        return;
    }

    (void)close(fd);
    sanitize_text(buffer, read_len);
    kmsgf("event=file label=%s path=%s bytes=%zd data=%s", label, path, read_len, buffer);
}

static void log_path_state(const char *label, const char *path) {
    struct stat st;

    if (stat(path, &st) == 0) {
        kmsgf("event=path label=%s path=%s exists=1 mode=%o", label, path, st.st_mode & 07777);
        return;
    }

    kmsgf("event=path label=%s path=%s exists=0 errno=%d", label, path, errno);
}

#if EXPOSE_ENABLE_STAGE0_UFS_DRIVER_DIAG || \
        EXPOSE_ENABLE_STAGE0_DISPLAY_DRIVER_DIAG || \
        EXPOSE_ENABLE_STAGE0_USB_DRIVER_DIAG || \
        EXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS
static void log_symlink_target(const char *label, const char *path) {
    char target[257];
    ssize_t target_len;

    target_len = readlink(path, target, sizeof(target) - 1);
    if (target_len < 0) {
        kmsgf("event=symlink_read_failed label=%s path=%s errno=%d", label, path, errno);
        return;
    }

    sanitize_text(target, target_len);
    kmsgf("event=symlink label=%s path=%s target=%s", label, path, target);
}
#endif

static int mount_private_fs(const char *type, const char *target) {
    (void)mkdir(target, 0755);
    if (mount(type, target, type, MS_NOSUID | MS_NODEV | MS_NOEXEC, "") != 0) {
        kmsgf("event=mount_failed target=%s type=%s errno=%d", target, type, errno);
        return -1;
    }

    kmsgf("event=mount target=%s type=%s result=ok", target, type);
    return 0;
}

static int mount_real_fs(const char *type, const char *target, unsigned long flags) {
    (void)mkdir(target, 0755);
    if (mount(type, target, type, flags, "") != 0) {
        kmsgf("event=stage0_mount_failed target=%s type=%s errno=%d", target, type, errno);
        return -1;
    }

    if (strcmp(target, "/dev") == 0) {
        reset_kmsg_fd();
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
        reset_pmsg_fd();
#endif
    }

    kmsgf("event=stage0_mount target=%s type=%s result=ok", target, type);
    return 0;
}

static void unmount_private_fs(const char *target) {
    if (umount2(target, MNT_DETACH) == 0) {
        kmsgf("event=umount target=%s result=ok", target);
        return;
    }

    kmsgf("event=umount_failed target=%s errno=%d", target, errno);
}

static void log_dir_entries(const char *label, const char *path, int max_entries) {
    DIR *dir;
    struct dirent *entry;
    int count = 0;

    dir = opendir(path);
    if (dir == 0) {
        kmsgf("event=dir_open_failed label=%s path=%s errno=%d", label, path, errno);
        return;
    }

    while ((entry = readdir(dir)) != 0 && count < max_entries) {
        if (strcmp(entry->d_name, ".") == 0 || strcmp(entry->d_name, "..") == 0) {
            continue;
        }
        kmsgf("event=dir_entry label=%s path=%s name=%s", label, path, entry->d_name);
        count++;
    }

    (void)closedir(dir);
    kmsgf("event=dir_done label=%s path=%s count=%d", label, path, count);
}

static void run_private_observation(void) {
    struct utsname uts;
    int proc_mounted;
    int sys_mounted;

    if (uname(&uts) == 0) {
        kmsgf("event=uname sys=%s release=%s machine=%s", uts.sysname, uts.release, uts.machine);
    } else {
        kmsgf("event=uname_failed errno=%d", errno);
    }

    proc_mounted = mount_private_fs("proc", "/expose-proc") == 0;
    sys_mounted = mount_private_fs("sysfs", "/expose-sys") == 0;

    if (proc_mounted) {
        log_file_prefix("proc_cmdline", "/expose-proc/cmdline", 240);
        log_file_prefix("proc_version", "/expose-proc/version", 240);
        log_file_prefix("proc_mounts_head", "/expose-proc/mounts", 240);
    }

    if (sys_mounted) {
        log_path_state("sys_class_graphics", "/expose-sys/class/graphics");
        log_path_state("sys_class_drm", "/expose-sys/class/drm");
        log_path_state("sys_class_power_supply", "/expose-sys/class/power_supply");
    }

    if (sys_mounted) {
        unmount_private_fs("/expose-sys");
    }
    if (proc_mounted) {
        unmount_private_fs("/expose-proc");
    }
}

#if EXPOSE_ENABLE_STAGE0_DWELL || EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF || EXPOSE_ENABLE_STAGE0_USB_CONTROL
static void write_text_file(const char *path, const char *content) {
    int fd;
    ssize_t ignored;

    fd = open(path, O_WRONLY | O_CLOEXEC);
    if (fd < 0) {
        kmsgf("event=write_open_failed path=%s errno=%d", path, errno);
        return;
    }

    ignored = write(fd, content, strlen(content));
    (void)ignored;
    (void)close(fd);
}
#endif

#if EXPOSE_ENABLE_STAGE0_DWELL || EXPOSE_ENABLE_STAGE0_DWELL_HANDOFF || EXPOSE_ENABLE_STAGE0_POLL_HANDOFF || EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF
struct stage0_mounts {
    int proc;
    int sys;
    int dev;
    int tmp;
};

#if EXPOSE_ENABLE_STAGE0_EXPLICIT_DEV
static void trim_text(char *buffer) {
    size_t length = strlen(buffer);

    while (length > 0 &&
            (buffer[length - 1] == '\n' || buffer[length - 1] == '\r' ||
             buffer[length - 1] == ' ' || buffer[length - 1] == '\t')) {
        buffer[length - 1] = '\0';
        length--;
    }
}

static int read_small_file(const char *path, char *buffer, size_t buffer_size) {
    int fd;
    ssize_t read_len;

    if (buffer_size == 0) {
        return -1;
    }

    fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        return -1;
    }

    read_len = read(fd, buffer, buffer_size - 1);
    (void)close(fd);
    if (read_len < 0) {
        return -1;
    }

    buffer[read_len] = '\0';
    trim_text(buffer);
    return 0;
}

static int parse_major_minor(const char *text, unsigned int *major_out, unsigned int *minor_out) {
    char *end = 0;
    unsigned long major;
    unsigned long minor;

    errno = 0;
    major = strtoul(text, &end, 10);
    if (errno != 0 || end == text || *end != ':') {
        return -1;
    }

    text = end + 1;
    errno = 0;
    minor = strtoul(text, &end, 10);
    if (errno != 0 || end == text) {
        return -1;
    }

    *major_out = (unsigned int)major;
    *minor_out = (unsigned int)minor;
    return 0;
}

static void sanitize_dev_name(char *name) {
    size_t i;

    for (i = 0; name[i] != '\0'; i++) {
        unsigned char value = (unsigned char)name[i];

        if (value <= 0x20 || value >= 0x7f || name[i] == '/') {
            name[i] = '_';
        }
    }
}

static void create_char_node(const char *path, mode_t mode, unsigned int major, unsigned int minor) {
    if (mknod(path, S_IFCHR | mode, makedev(major, minor)) == 0) {
        kmsgf("event=explicit_dev_node type=char path=%s major=%u minor=%u result=ok", path, major, minor);
        return;
    }

    if (errno == EEXIST) {
        kmsgf("event=explicit_dev_node type=char path=%s major=%u minor=%u result=exists", path, major, minor);
        return;
    }

    kmsgf("event=explicit_dev_node_failed type=char path=%s major=%u minor=%u errno=%d",
        path, major, minor, errno);
}

#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
static void create_pmsg_node_from_sysfs(void) {
    char dev_text[64];
    unsigned int major;
    unsigned int minor;

    if (read_small_file("/sys/class/pmsg/pmsg0/dev", dev_text, sizeof(dev_text)) != 0 ||
            parse_major_minor(dev_text, &major, &minor) != 0) {
        kmsgf("event=pmsg_node_probe_failed path=/sys/class/pmsg/pmsg0/dev errno=%d", errno);
        return;
    }

    create_char_node("/dev/pmsg0", 0222, major, minor);
    reset_pmsg_fd();
    pmsg_markerf("event=pmsg_node_ready major=%u minor=%u", major, minor);
    kmsgf("event=pmsg_node_ready path=/dev/pmsg0 major=%u minor=%u", major, minor);
}
#endif

static int create_block_node(const char *path, mode_t mode, unsigned int major, unsigned int minor, int log_detail) {
    if (mknod(path, S_IFBLK | mode, makedev(major, minor)) == 0) {
        if (log_detail) {
            kmsgf("event=explicit_dev_node type=block path=%s major=%u minor=%u result=ok", path, major, minor);
        }
        return 0;
    }

    if (errno == EEXIST) {
        if (log_detail) {
            kmsgf("event=explicit_dev_node type=block path=%s major=%u minor=%u result=exists", path, major, minor);
        }
        return 0;
    }

    kmsgf("event=explicit_dev_node_failed type=block path=%s major=%u minor=%u errno=%d",
        path, major, minor, errno);
    return -1;
}

static int read_block_partname(const char *uevent_path, char *partname, size_t partname_size) {
    char buffer[512];
    char *cursor;
    char *line_end;
    size_t copy_len;

    if (read_small_file(uevent_path, buffer, sizeof(buffer)) != 0) {
        return -1;
    }

    cursor = strstr(buffer, "PARTNAME=");
    if (cursor == 0) {
        return -1;
    }

    cursor += strlen("PARTNAME=");
    line_end = strchr(cursor, '\n');
    if (line_end == 0) {
        line_end = cursor + strlen(cursor);
    }

    copy_len = (size_t)(line_end - cursor);
    if (copy_len >= partname_size) {
        copy_len = partname_size - 1;
    }
    memcpy(partname, cursor, copy_len);
    partname[copy_len] = '\0';
    trim_text(partname);
    sanitize_dev_name(partname);

    return partname[0] != '\0' ? 0 : -1;
}

static int block_uevent_has_value(const char *uevent_path, const char *key, const char *expected) {
    char buffer[512];
    char *cursor;
    size_t key_len = strlen(key);
    size_t expected_len = strlen(expected);

    if (read_small_file(uevent_path, buffer, sizeof(buffer)) != 0) {
        return 0;
    }

    cursor = buffer;
    while (*cursor != '\0') {
        char *line_end = strchr(cursor, '\n');
        size_t line_len;

        if (line_end == 0) {
            line_end = cursor + strlen(cursor);
        }
        line_len = (size_t)(line_end - cursor);

        if (line_len == key_len + 1 + expected_len &&
                memcmp(cursor, key, key_len) == 0 &&
                cursor[key_len] == '=' &&
                memcmp(cursor + key_len + 1, expected, expected_len) == 0) {
            return 1;
        }

        cursor = *line_end == '\n' ? line_end + 1 : line_end;
    }

    return 0;
}

struct explicit_block_scan {
    int nodes;
    int by_name;
    int failures;
    int sysfs_partitions;
    int uevent_partitions;
    int partnames;
    int virtual_blocks;
    int real_blocks;
};

#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
static void reset_stage0_marker_partition_scan(void) {
    stage0_marker_explicit_nodes = 0;
    stage0_marker_explicit_by_name = 0;
    stage0_marker_explicit_failures = 0;
    stage0_marker_sysfs_partitions = 0;
    stage0_marker_uevent_partitions = 0;
    stage0_marker_partnames = 0;
    stage0_marker_virtual_blocks = 0;
    stage0_marker_real_blocks = 0;
    (void)snprintf(stage0_marker_partname_samples,
        sizeof(stage0_marker_partname_samples), "-");
    (void)snprintf(stage0_marker_block_samples,
        sizeof(stage0_marker_block_samples), "-");
    (void)snprintf(stage0_marker_block_parent_samples,
        sizeof(stage0_marker_block_parent_samples), "-");
}

static void set_stage0_marker_dash(char *buffer, size_t buffer_size) {
    if (buffer_size == 0) {
        return;
    }
    (void)snprintf(buffer, buffer_size, "-");
}

static void append_stage0_marker_sample(char *buffer, size_t buffer_size, const char *sample) {
    size_t used;
    size_t available;

    if (buffer_size == 0 || sample[0] == '\0') {
        return;
    }
    if (strcmp(buffer, "-") == 0) {
        buffer[0] = '\0';
    }

    used = strlen(buffer);
    if (used >= buffer_size - 1) {
        return;
    }

    if (used > 0) {
        buffer[used] = ',';
        used++;
        buffer[used] = '\0';
    }

    available = buffer_size - used - 1;
    strncat(buffer, sample, available);
}

static void add_stage0_marker_partname_sample(const char *partname) {
    append_stage0_marker_sample(stage0_marker_partname_samples,
        sizeof(stage0_marker_partname_samples), partname);
}

static void add_stage0_marker_block_sample(const char *block_name) {
    append_stage0_marker_sample(stage0_marker_block_samples,
        sizeof(stage0_marker_block_samples), block_name);
}

static void add_stage0_marker_block_parent_sample(const char *block_name, const char *parent) {
    char sample[128];

    if (snprintf(sample, sizeof(sample), "%s@%s", block_name, parent) >= (int)sizeof(sample)) {
        sample[sizeof(sample) - 1] = '\0';
    }
    append_stage0_marker_sample(stage0_marker_block_parent_samples,
        sizeof(stage0_marker_block_parent_samples), sample);
}

static void extract_block_parent_sample(const char *link_target, char *sample, size_t sample_size) {
    const char *block;
    const char *end;
    const char *start;
    size_t length;

    if (sample_size == 0) {
        return;
    }

    block = strstr(link_target, "/block/");
    if (block == 0) {
        block = strstr(link_target, "block/");
    }
    if (block == 0) {
        set_stage0_marker_dash(sample, sample_size);
        return;
    }

    end = block;
    start = end;
    while (start > link_target && start[-1] != '/') {
        start--;
    }
    if (start == end && start > link_target) {
        end = start - 1;
        while (start > link_target && start[-1] != '/') {
            start--;
        }
    }

    length = (size_t)(end - start);
    if (length == 0) {
        set_stage0_marker_dash(sample, sample_size);
        return;
    }
    if (length >= sample_size) {
        length = sample_size - 1;
    }
    memcpy(sample, start, length);
    sample[length] = '\0';
    sanitize_dev_name(sample);
}

static void update_stage0_marker_partition_scan(struct explicit_block_scan scan) {
    stage0_marker_explicit_nodes = scan.nodes;
    stage0_marker_explicit_by_name = scan.by_name;
    stage0_marker_explicit_failures = scan.failures;
    stage0_marker_sysfs_partitions = scan.sysfs_partitions;
    stage0_marker_uevent_partitions = scan.uevent_partitions;
    stage0_marker_partnames = scan.partnames;
    stage0_marker_virtual_blocks = scan.virtual_blocks;
    stage0_marker_real_blocks = scan.real_blocks;
    if (stage0_marker_partname_samples[0] == '\0') {
        set_stage0_marker_dash(stage0_marker_partname_samples,
            sizeof(stage0_marker_partname_samples));
    }
    if (stage0_marker_block_samples[0] == '\0') {
        set_stage0_marker_dash(stage0_marker_block_samples,
            sizeof(stage0_marker_block_samples));
    }
    if (stage0_marker_block_parent_samples[0] == '\0') {
        set_stage0_marker_dash(stage0_marker_block_parent_samples,
            sizeof(stage0_marker_block_parent_samples));
    }
}
#endif

static struct explicit_block_scan create_block_nodes_from_sysfs(int log_detail_limit) {
    DIR *dir;
    struct dirent *entry;
    struct explicit_block_scan scan;

    scan.nodes = 0;
    scan.by_name = 0;
    scan.failures = 0;
    scan.sysfs_partitions = 0;
    scan.uevent_partitions = 0;
    scan.partnames = 0;
    scan.virtual_blocks = 0;
    scan.real_blocks = 0;

#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
    reset_stage0_marker_partition_scan();
#endif

    (void)mkdir("/dev/block", 0755);
    (void)mkdir("/dev/block/by-name", 0755);

    dir = opendir("/sys/class/block");
    if (dir == 0) {
        kmsgf("event=explicit_dev_block_scan_failed path=/sys/class/block errno=%d", errno);
        scan.failures++;
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
        update_stage0_marker_partition_scan(scan);
#endif
        return scan;
    }

    while ((entry = readdir(dir)) != 0) {
        char dev_path[192];
        char node_path[192];
        char uevent_path[192];
        char partition_path[192];
        char link_path[192];
        char dev_text[64];
        char partname[96];
        char link_target[320];
        char symlink_path[192];
        char symlink_target[128];
        ssize_t link_len;
        unsigned int major;
        unsigned int minor;
        int log_detail = scan.nodes < log_detail_limit;

        if (strcmp(entry->d_name, ".") == 0 || strcmp(entry->d_name, "..") == 0) {
            continue;
        }

        if (snprintf(dev_path, sizeof(dev_path), "/sys/class/block/%s/dev", entry->d_name) >= (int)sizeof(dev_path) ||
                snprintf(node_path, sizeof(node_path), "/dev/block/%s", entry->d_name) >= (int)sizeof(node_path) ||
                snprintf(link_path, sizeof(link_path), "/sys/class/block/%s", entry->d_name) >= (int)sizeof(link_path) ||
                snprintf(partition_path, sizeof(partition_path), "/sys/class/block/%s/partition", entry->d_name) >=
                    (int)sizeof(partition_path)) {
            scan.failures++;
            continue;
        }

        if (read_small_file(dev_path, dev_text, sizeof(dev_text)) != 0 ||
                parse_major_minor(dev_text, &major, &minor) != 0) {
            kmsgf("event=explicit_dev_block_dev_failed name=%s path=%s errno=%d", entry->d_name, dev_path, errno);
            scan.failures++;
            continue;
        }

        if (create_block_node(node_path, 0600, major, minor, log_detail) == 0) {
            scan.nodes++;
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
            if (scan.nodes <= 8) {
                add_stage0_marker_block_sample(entry->d_name);
            }
#endif
        } else {
            scan.failures++;
            continue;
        }

        link_len = readlink(link_path, link_target, sizeof(link_target) - 1);
        if (link_len >= 0) {
            link_target[link_len] = '\0';
            if (strstr(link_target, "/virtual/") != 0 || strstr(link_target, "/devices/virtual/") != 0) {
                scan.virtual_blocks++;
            } else {
                scan.real_blocks++;
            }
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
            char parent_sample[96];

            if (scan.nodes <= 8) {
                extract_block_parent_sample(link_target, parent_sample, sizeof(parent_sample));
                add_stage0_marker_block_parent_sample(entry->d_name, parent_sample);
            }
#endif
        } else {
            scan.failures++;
        }

        if (snprintf(uevent_path, sizeof(uevent_path), "/sys/class/block/%s/uevent", entry->d_name) >=
                (int)sizeof(uevent_path)) {
            continue;
        }
        if (access(partition_path, F_OK) == 0) {
            scan.sysfs_partitions++;
        }
        if (block_uevent_has_value(uevent_path, "DEVTYPE", "partition")) {
            scan.uevent_partitions++;
        }
        if (read_block_partname(uevent_path, partname, sizeof(partname)) != 0) {
            continue;
        }
        scan.partnames++;
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
        if (scan.partnames <= 6) {
            add_stage0_marker_partname_sample(partname);
        }
#endif

        if (snprintf(symlink_path, sizeof(symlink_path), "/dev/block/by-name/%s", partname) >=
                    (int)sizeof(symlink_path) ||
                snprintf(symlink_target, sizeof(symlink_target), "../%s", entry->d_name) >=
                    (int)sizeof(symlink_target)) {
            scan.failures++;
            continue;
        }

        if (symlink(symlink_target, symlink_path) == 0 || errno == EEXIST) {
            if (scan.by_name < log_detail_limit) {
                kmsgf("event=explicit_dev_by_name name=%s target=%s result=ok", partname, symlink_target);
            }
            scan.by_name++;
        } else {
            kmsgf("event=explicit_dev_by_name_failed name=%s target=%s errno=%d",
                partname, symlink_target, errno);
            scan.failures++;
        }
    }

    (void)closedir(dir);
    kmsgf("event=explicit_dev_block_scan_done nodes=%d by_name=%d failures=%d sysfs_partitions=%d uevent_partitions=%d partnames=%d virtual=%d real=%d",
        scan.nodes, scan.by_name, scan.failures,
        scan.sysfs_partitions, scan.uevent_partitions, scan.partnames,
        scan.virtual_blocks, scan.real_blocks);
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
    update_stage0_marker_partition_scan(scan);
#endif
    return scan;
}

static void setup_explicit_dev_nodes(void) {
    (void)mkdir("/dev", 0755);
    (void)mkdir("/dev/pts", 0755);
    (void)mkdir("/dev/socket", 0755);

    create_char_node("/dev/null", 0666, 1, 3);
    create_char_node("/dev/zero", 0666, 1, 5);
    create_char_node("/dev/full", 0666, 1, 7);
    create_char_node("/dev/random", 0666, 1, 8);
    create_char_node("/dev/urandom", 0666, 1, 9);
    create_char_node("/dev/kmsg", 0600, 1, 11);
    create_char_node("/dev/tty", 0666, 5, 0);
    create_char_node("/dev/console", 0600, 5, 1);
    create_char_node("/dev/ptmx", 0666, 5, 2);
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
    create_pmsg_node_from_sysfs();
#endif
#if EXPOSE_ENABLE_STAGE0_LOAD_VENDOR_MODULES
    /*
     * @ref LLP 0137#stock-kmi-kernel-module-contract — /dev is an explicit
     * tmpfs in the only pre-validation module-loading profile.  Recreate the
     * independently reviewed, built-in second-sink device before the
     * transaction; the backend verifies rdev and its pinned sysfs identity
     * before accepting either evidence path.
     */
    create_char_node(EXPOSE_STOCK_KMI_EMERGENCY_SINK1_PATH, 0600,
        EXPOSE_STOCK_KMI_EMERGENCY_SINK1_MAJOR,
        EXPOSE_STOCK_KMI_EMERGENCY_SINK1_MINOR);
#endif

    if (mount("devpts", "/dev/pts", "devpts", MS_NOSUID | MS_NOEXEC, "mode=0620,ptmxmode=0666") == 0) {
        kmsgf("event=stage0_mount target=/dev/pts type=devpts result=ok");
    } else {
        kmsgf("event=stage0_mount_failed target=/dev/pts type=devpts errno=%d", errno);
    }

    (void)create_block_nodes_from_sysfs(24);
}

static int mount_stage0_dev(void) {
    (void)mkdir("/dev", 0755);
    if (mount("tmpfs", "/dev", "tmpfs", MS_NOSUID | MS_NOEXEC, "mode=0755") == 0) {
        reset_kmsg_fd();
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
        reset_pmsg_fd();
#endif
        kmsgf("event=stage0_mount target=/dev type=tmpfs mode=explicit result=ok");
        setup_explicit_dev_nodes();
        return 1;
    }

    kmsgf("event=stage0_mount_failed target=/dev type=tmpfs mode=explicit errno=%d", errno);
    kmsgf("event=explicit_dev_fallback target=/dev backing=rootfs");
    setup_explicit_dev_nodes();
    return 0;
}
#else
static int mount_stage0_dev(void) {
    return mount_real_fs("devtmpfs", "/dev", MS_NOSUID | MS_NOEXEC) == 0;
}
#endif

static struct stage0_mounts mount_stage0_filesystems(void) {
    struct stage0_mounts mounts;

    mounts.proc = mount_real_fs("proc", "/proc", MS_NOSUID | MS_NODEV | MS_NOEXEC) == 0;
    mounts.sys = mount_real_fs("sysfs", "/sys", MS_NOSUID | MS_NODEV | MS_NOEXEC) == 0;
    mounts.dev = mount_stage0_dev();
    mounts.tmp = mount_real_fs("tmpfs", "/tmp", MS_NOSUID | MS_NODEV | MS_NOEXEC) == 0;

    return mounts;
}

static void run_stage0_inventory(void) {
    run_private_observation();

    log_path_state("stage0_dev_block", "/dev/block");
    log_path_state("stage0_dev_block_by_name", "/dev/block/by-name");
    log_path_state("stage0_sys_class_udc", "/sys/class/udc");
    log_path_state("stage0_sys_class_drm", "/sys/class/drm");
    log_path_state("stage0_sys_class_power_supply", "/sys/class/power_supply");

    log_dir_entries("stage0_dev_block", "/dev/block", 12);
    log_dir_entries("stage0_dev_block_by_name", "/dev/block/by-name", 24);
    log_dir_entries("stage0_sys_class_drm", "/sys/class/drm", 12);
    log_dir_entries("stage0_sys_class_power_supply", "/sys/class/power_supply", 12);
    log_dir_entries("stage0_sys_class_udc", "/sys/class/udc", 12);
}

#if EXPOSE_ENABLE_STAGE0_LEGACY_UNSAFE_MODULE_LOADER
static int is_space_char(char value) {
    return value == ' ' || value == '\t' || value == '\n' || value == '\r';
}

static char *trim_line_in_place(char *line) {
    char *start = line;
    char *end;
    char *comment;

    comment = strchr(line, '#');
    if (comment != 0) {
        *comment = '\0';
    }

    while (*start != '\0' && is_space_char(*start)) {
        start++;
    }

    end = start + strlen(start);
    while (end > start && is_space_char(*(end - 1))) {
        end--;
    }
    *end = '\0';

    return start;
}

static int module_entry_is_safe(const char *entry) {
    if (entry[0] == '\0' || entry[0] == '/') {
        return 0;
    }

    if (strstr(entry, "..") != 0) {
        return 0;
    }

    if (strchr(entry, ' ') != 0 || strchr(entry, '\t') != 0) {
        return 0;
    }

    return 1;
}

static void split_module_entry_in_place(char *entry, char **module_name, char **options) {
    char *cursor;

    *module_name = entry;
    *options = (char *)"";

    cursor = entry;
    while (*cursor != '\0' && !is_space_char(*cursor)) {
        cursor++;
    }

    if (*cursor == '\0') {
        return;
    }

    *cursor = '\0';
    cursor++;
    while (*cursor != '\0' && is_space_char(*cursor)) {
        cursor++;
    }
    *options = cursor;
}

static int module_options_are_safe(const char *options) {
    size_t i;

    for (i = 0; options[i] != '\0'; i++) {
        unsigned char value = (unsigned char)options[i];
        if (value < 0x20 || value == 0x7f) {
            return 0;
        }
    }

    return 1;
}

#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
static int stage0_module_sample_char_is_safe(char value) {
    return (value >= 'a' && value <= 'z') ||
        (value >= 'A' && value <= 'Z') ||
        (value >= '0' && value <= '9') ||
        value == '.' ||
        value == '_' ||
        value == '-';
}

static void stage0_append_module_fail_sample(const char *entry, int err) {
    char name[48];
    char item[72];
    const char *base;
    size_t i;
    size_t used;
    size_t item_len;
    int truncated = 0;

    base = strrchr(entry, '/');
    if (base != 0) {
        base++;
    } else {
        base = entry;
    }

    for (i = 0; base[i] != '\0' && i < sizeof(name) - 1; i++) {
        if (base[i] == '.' && base[i + 1] == 'k' && base[i + 2] == 'o' &&
                base[i + 3] == '\0') {
            break;
        }
        name[i] = stage0_module_sample_char_is_safe(base[i]) ? base[i] : '_';
    }
    name[i] = '\0';
    if (name[0] == '\0') {
        (void)snprintf(name, sizeof(name), "module");
    }

    (void)snprintf(item, sizeof(item), "%s:%d", name, err);
    item[sizeof(item) - 1] = '\0';

    if (stage0_marker_modules_failed_sample[0] == '-' &&
            stage0_marker_modules_failed_sample[1] == '\0') {
        stage0_marker_modules_failed_sample[0] = '\0';
    }

    used = strlen(stage0_marker_modules_failed_sample);
    item_len = strlen(item);
    if (used + (used > 0 ? 1 : 0) + item_len >=
            sizeof(stage0_marker_modules_failed_sample)) {
        truncated = 1;
    }

    if (truncated) {
        if (used + 2 < sizeof(stage0_marker_modules_failed_sample) &&
                (used == 0 || stage0_marker_modules_failed_sample[used - 1] != '+')) {
            if (used > 0) {
                (void)strncat(stage0_marker_modules_failed_sample, ",",
                    sizeof(stage0_marker_modules_failed_sample) -
                        strlen(stage0_marker_modules_failed_sample) - 1);
            }
            (void)strncat(stage0_marker_modules_failed_sample, "+",
                sizeof(stage0_marker_modules_failed_sample) -
                    strlen(stage0_marker_modules_failed_sample) - 1);
        }
        return;
    }

    if (used > 0) {
        (void)strncat(stage0_marker_modules_failed_sample, ",",
            sizeof(stage0_marker_modules_failed_sample) -
                strlen(stage0_marker_modules_failed_sample) - 1);
    }
    (void)strncat(stage0_marker_modules_failed_sample, item,
        sizeof(stage0_marker_modules_failed_sample) -
            strlen(stage0_marker_modules_failed_sample) - 1);
}

static void stage0_refresh_key_module_sample(void) {
    (void)snprintf(stage0_marker_key_module_sample,
        sizeof(stage0_marker_key_module_sample),
        "ie=%d,ia=%d,tc=%d,up=%d,ph=%d,dw=%d,xd=%d,gc=%d,gp=%d,ps=%d,pb=%d",
        stage0_marker_keymod_i2c_exynos5,
        stage0_marker_keymod_i2c_acpm,
        stage0_marker_keymod_tcpci_max77759,
        stage0_marker_keymod_usb_psy,
        stage0_marker_keymod_phy_usb,
        stage0_marker_keymod_dwc3,
        stage0_marker_keymod_exynos_drm,
        stage0_marker_keymod_gs_connector,
        stage0_marker_keymod_gs_panel,
        stage0_marker_keymod_panel_staea,
        stage0_marker_keymod_panel_boe);
    stage0_marker_key_module_sample[sizeof(stage0_marker_key_module_sample) - 1] = '\0';
}

static void stage0_set_key_module_status_if_match(
    const char *module_name, const char *key_module_name, int *slot, int status) {
    if (strcmp(module_name, key_module_name) != 0) {
        return;
    }

    if (*slot == 1 && status == 2) {
        return;
    }

    *slot = status;
}

// @ref LLP 0135#stock-exynos-display-and-usb-inventory - Lavender H007 needs exact key-module load status before interpreting missing I2C/DRM binds.
static void stage0_record_key_module_status(const char *module_name, int status) {
    stage0_set_key_module_status_if_match(
        module_name, "i2c-exynos5.ko", &stage0_marker_keymod_i2c_exynos5, status);
    stage0_set_key_module_status_if_match(
        module_name, "i2c-acpm.ko", &stage0_marker_keymod_i2c_acpm, status);
    stage0_set_key_module_status_if_match(module_name, "tcpci_max77759.ko",
        &stage0_marker_keymod_tcpci_max77759, status);
    stage0_set_key_module_status_if_match(
        module_name, "usb_psy.ko", &stage0_marker_keymod_usb_psy, status);
    stage0_set_key_module_status_if_match(module_name, "phy-exynos-usbdrd-eusb-super.ko",
        &stage0_marker_keymod_phy_usb, status);
    stage0_set_key_module_status_if_match(
        module_name, "dwc3-exynos-usb.ko", &stage0_marker_keymod_dwc3, status);
    stage0_set_key_module_status_if_match(
        module_name, "exynos-drm.ko", &stage0_marker_keymod_exynos_drm, status);
    stage0_set_key_module_status_if_match(
        module_name, "gs-drm-connector.ko", &stage0_marker_keymod_gs_connector, status);
    stage0_set_key_module_status_if_match(
        module_name, "gs-panel.ko", &stage0_marker_keymod_gs_panel, status);
    stage0_set_key_module_status_if_match(
        module_name, "panel-gs-staea.ko", &stage0_marker_keymod_panel_staea, status);
    stage0_set_key_module_status_if_match(
        module_name, "panel-boe-nt37290.ko", &stage0_marker_keymod_panel_boe, status);
    stage0_refresh_key_module_sample();
}
#endif

static int load_one_stage0_module(char *entry, int index, int *already_loaded) {
    char path[256];
    char *module_name;
    char *module_options;
    int fd;
    int rc;
    int saved_errno;

    *already_loaded = 0;

    // @ref LLP 0120#d3-display-up-per-lane - msm_drm's DSI panel selector is a module parameter in no-handoff stage0.
    split_module_entry_in_place(entry, &module_name, &module_options);

    if (!module_entry_is_safe(module_name)) {
        kmsgf("event=stage0_module_skip index=%d entry=%s reason=unsafe", index, entry);
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
        stage0_append_module_fail_sample(entry, EINVAL);
        stage0_record_key_module_status(module_name, -EINVAL);
#endif
        return -1;
    }

    if (!module_options_are_safe(module_options)) {
        kmsgf("event=stage0_module_skip index=%d entry=%s reason=unsafe_options", index, module_name);
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
        stage0_append_module_fail_sample(module_name, EINVAL);
        stage0_record_key_module_status(module_name, -EINVAL);
#endif
        return -1;
    }

    if (snprintf(path, sizeof(path), "%s/%s", EXPOSE_MODULE_BASE_DIR, module_name) >=
            (int)sizeof(path)) {
        kmsgf("event=stage0_module_skip index=%d entry=%s reason=path_too_long", index,
            module_name);
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
        stage0_append_module_fail_sample(module_name, ENAMETOOLONG);
        stage0_record_key_module_status(module_name, -ENAMETOOLONG);
#endif
        return -1;
    }

    fd = open(path, O_RDONLY | O_CLOEXEC);
    saved_errno = errno;
    if (fd < 0 && saved_errno == ENOENT && EXPOSE_EXTRA_MODULE_BASE_DIR[0] != '\0') {
        if (snprintf(path, sizeof(path), "%s/%s", EXPOSE_EXTRA_MODULE_BASE_DIR, module_name) >=
                (int)sizeof(path)) {
            kmsgf("event=stage0_module_skip index=%d entry=%s reason=extra_path_too_long",
                index, module_name);
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
            stage0_append_module_fail_sample(module_name, ENAMETOOLONG);
            stage0_record_key_module_status(module_name, -ENAMETOOLONG);
#endif
            return -1;
        }
        fd = open(path, O_RDONLY | O_CLOEXEC);
        saved_errno = errno;
    }
    if (fd < 0) {
        kmsgf("event=stage0_module_open_failed index=%d path=%s errno=%d",
            index, path, saved_errno);
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
        stage0_append_module_fail_sample(module_name, saved_errno);
        stage0_record_key_module_status(module_name, -saved_errno);
#endif
        return -1;
    }

    rc = (int)syscall(SYS_finit_module, fd, module_options, 0);
    saved_errno = errno;
    (void)close(fd);

    if (rc == 0) {
        kmsgf("event=stage0_module_loaded index=%d path=%s result=ok options=%d", index, path,
            module_options[0] != '\0');
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
        stage0_record_key_module_status(module_name, 1);
#endif
        return 0;
    }

    if (saved_errno == EEXIST) {
        *already_loaded = 1;
        kmsgf("event=stage0_module_loaded index=%d path=%s result=exists options=%d", index,
            path, module_options[0] != '\0');
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
        stage0_record_key_module_status(module_name, 2);
#endif
        return 0;
    }

    kmsgf("event=stage0_module_load_failed index=%d path=%s errno=%d", index, path, saved_errno);
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
    stage0_append_module_fail_sample(module_name, saved_errno);
    stage0_record_key_module_status(module_name, -saved_errno);
#endif
    return -1;
}

static void load_stage0_vendor_modules(void) {
    int total_loaded = 0;
    int total_existed = 0;
    int total_failed = 0;
    int total_skipped = 0;
    int requested_per_pass = 0;
    int pass;

    kmsgf("event=stage0_module_load_begin list=%s base=%s passes=%d",
        EXPOSE_MODULE_LOAD_LIST, EXPOSE_MODULE_BASE_DIR, EXPOSE_MODULE_LOAD_PASSES);
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
    stage0_marker_modules_requested = 0;
    stage0_marker_modules_loaded = 0;
    stage0_marker_modules_existed = 0;
    stage0_marker_modules_failed = 0;
    stage0_marker_modules_skipped = 0;
    (void)snprintf(stage0_marker_modules_failed_sample,
        sizeof(stage0_marker_modules_failed_sample), "-");
#endif

    for (pass = 1; pass <= EXPOSE_MODULE_LOAD_PASSES; pass++) {
        FILE *list;
        char line[192];
        int index = 0;
        int pass_loaded = 0;
        int pass_existed = 0;
        int pass_failed = 0;
        int pass_skipped = 0;

        list = fopen(EXPOSE_MODULE_LOAD_LIST, "r");
        if (list == 0) {
            kmsgf("event=stage0_module_list_open_failed path=%s errno=%d pass=%d",
                EXPOSE_MODULE_LOAD_LIST, errno, pass);
            return;
        }

        kmsgf("event=stage0_module_load_pass_begin pass=%d", pass);

        while (fgets(line, sizeof(line), list) != 0) {
            char *entry = trim_line_in_place(line);
            int already_loaded = 0;

            if (entry[0] == '\0') {
                pass_skipped++;
                continue;
            }

            index++;
            if (load_one_stage0_module(entry, index, &already_loaded) == 0) {
                if (already_loaded) {
                    pass_existed++;
                } else {
                    pass_loaded++;
                }
            } else {
                pass_failed++;
            }
        }

        if (ferror(list)) {
            kmsgf("event=stage0_module_list_read_failed path=%s errno=%d pass=%d",
                EXPOSE_MODULE_LOAD_LIST, errno, pass);
        }
        (void)fclose(list);

        if (requested_per_pass == 0) {
            requested_per_pass = index;
        }
        total_loaded += pass_loaded;
        total_existed += pass_existed;
        total_failed += pass_failed;
        total_skipped += pass_skipped;

        kmsgf("event=stage0_module_load_pass_done pass=%d requested=%d loaded=%d existed=%d failed=%d skipped=%d",
            pass, index, pass_loaded, pass_existed, pass_failed, pass_skipped);

        if (pass_failed == 0) {
            break;
        }
    }

    kmsgf("event=stage0_module_load_done requested_per_pass=%d loaded=%d existed=%d failed=%d skipped=%d",
        requested_per_pass, total_loaded, total_existed, total_failed, total_skipped);
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
    stage0_marker_modules_requested = requested_per_pass;
    stage0_marker_modules_loaded = total_loaded;
    stage0_marker_modules_existed = total_existed;
    stage0_marker_modules_failed = total_failed;
    stage0_marker_modules_skipped = total_skipped;
#endif
}
#endif

#if EXPOSE_ENABLE_STAGE0_LOAD_VENDOR_MODULES
static void load_stage0_vendor_modules(void) {
    int result;

    // @ref LLP 0137#stock-kmi-kernel-module-contract — no stage0 work may
    // continue unless the exact union crossed the irreversible credit boundary.
    result = stock_kmi_linux_run(
        EXPOSE_STOCK_KMI_MANIFEST_PATH,
        EXPOSE_STOCK_KMI_MANIFEST_SHA256);
    if (result != 0) {
        stock_kmi_linux_recover("stock-kmi-transaction-returned-failure");
    }
}
#endif
#endif

#if EXPOSE_ENABLE_STAGE0_POLL_HANDOFF || EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF
static int count_dir_entries(const char *label, const char *path, int sample_limit) {
    DIR *dir;
    struct dirent *entry;
    int count = 0;
    int samples = 0;

    dir = opendir(path);
    if (dir == 0) {
        kmsgf("event=poll_dir_open_failed label=%s path=%s errno=%d", label, path, errno);
        return -1;
    }

    while ((entry = readdir(dir)) != 0) {
        if (strcmp(entry->d_name, ".") == 0 || strcmp(entry->d_name, "..") == 0) {
            continue;
        }
        if (samples < sample_limit) {
            kmsgf("event=poll_dir_sample label=%s path=%s name=%s", label, path, entry->d_name);
            samples++;
        }
        count++;
    }

    (void)closedir(dir);
    return count;
}

#if EXPOSE_ENABLE_STAGE0_UFS_DRIVER_DIAG || EXPOSE_ENABLE_STAGE0_DISPLAY_DRIVER_DIAG
static int stage0_ufs_debugfs_mount_attempted = 0;

static int stage0_path_exists(const char *path) {
    struct stat st;

    return stat(path, &st) == 0;
}

static void stage0_copy_basename(const char *path, char *output, size_t output_size) {
    const char *base;
    size_t length;

    if (output_size == 0) {
        return;
    }

    base = strrchr(path, '/');
    base = base == 0 ? path : base + 1;
    length = strlen(base);
    if (length >= output_size) {
        length = output_size - 1;
    }
    memcpy(output, base, length);
    output[length] = '\0';
    sanitize_text(output, (ssize_t)length);
}

static void stage0_log_file_chunks(const char *label, const char *path, size_t max_bytes, size_t chunk_bytes) {
    char buffer[181];
    int fd;
    size_t offset = 0;

    if (chunk_bytes == 0 || chunk_bytes >= sizeof(buffer)) {
        chunk_bytes = sizeof(buffer) - 1;
    }

    fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        kmsgf("event=file_chunk_open_failed label=%s path=%s errno=%d", label, path, errno);
        return;
    }

    while (offset < max_bytes) {
        ssize_t read_len = pread(fd, buffer, chunk_bytes, (off_t)offset);

        if (read_len < 0) {
            kmsgf("event=file_chunk_read_failed label=%s path=%s offset=%zu errno=%d",
                label, path, offset, errno);
            break;
        }
        if (read_len == 0) {
            if (offset == 0) {
                kmsgf("event=file_chunk label=%s path=%s offset=0 bytes=0 data=", label, path);
            }
            break;
        }

        sanitize_text(buffer, read_len);
        kmsgf("event=file_chunk label=%s path=%s offset=%zu bytes=%zd data=%s",
            label, path, offset, read_len, buffer);

        offset += (size_t)read_len;
        if (read_len < (ssize_t)chunk_bytes) {
            break;
        }
    }

    (void)close(fd);
}

static int stage0_file_contains_text(const char *path, const char *needle, size_t max_bytes) {
    char buffer[4097];
    int fd;
    ssize_t read_len;

    fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        return -1;
    }

    if (max_bytes >= sizeof(buffer)) {
        max_bytes = sizeof(buffer) - 1;
    }
    read_len = read(fd, buffer, max_bytes);
    (void)close(fd);
    if (read_len < 0) {
        return -1;
    }

    buffer[read_len] = '\0';
    return strstr(buffer, needle) != 0 ? 1 : 0;
}

static void stage0_sanitize_prop_sample(char *buffer) {
    size_t i;

    for (i = 0; buffer[i] != '\0'; i++) {
        unsigned char value = (unsigned char)buffer[i];

        if (!((value >= 'a' && value <= 'z') ||
                (value >= 'A' && value <= 'Z') ||
                (value >= '0' && value <= '9') ||
                value == '.' || value == '_' || value == '-' || value == ':' || value == '=')) {
            buffer[i] = '_';
        }
    }
}

static void stage0_read_sysfs_prop_sample(const char *path, char *output, size_t output_size) {
    int fd;
    ssize_t read_len;
    size_t length;

    if (output_size == 0) {
        return;
    }
    (void)snprintf(output, output_size, "-");

    fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        (void)snprintf(output, output_size, "open_errno_%d", errno);
        return;
    }

    read_len = read(fd, output, output_size - 1);
    (void)close(fd);
    if (read_len < 0) {
        (void)snprintf(output, output_size, "read_errno_%d", errno);
        return;
    }
    if (read_len == 0) {
        return;
    }

    sanitize_text(output, read_len);
    length = strlen(output);
    while (length > 0 && output[length - 1] == ' ') {
        output[length - 1] = '\0';
        length--;
    }
    stage0_sanitize_prop_sample(output);
}

#if EXPOSE_ENABLE_STAGE0_PAYLOAD && \
        (EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER)
static void stage0_read_key_value_file_prop_sample(
        const char *path,
        const char *key,
        char *output,
        size_t output_size) {
    char buffer[512];
    int fd;
    ssize_t read_len;
    size_t key_len;
    char *cursor;

    if (output_size == 0) {
        return;
    }
    (void)snprintf(output, output_size, "-");

    fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        (void)snprintf(output, output_size, "open_errno_%d", errno);
        return;
    }
    read_len = read(fd, buffer, sizeof(buffer) - 1);
    (void)close(fd);
    if (read_len < 0) {
        (void)snprintf(output, output_size, "read_errno_%d", errno);
        return;
    }
    buffer[read_len] = '\0';
    key_len = strlen(key);

    cursor = buffer;
    while (*cursor != '\0') {
        char *line_end = strchr(cursor, '\n');
        size_t line_len;

        if (line_end == 0) {
            line_end = cursor + strlen(cursor);
        }
        line_len = (size_t)(line_end - cursor);
        if (line_len > key_len && memcmp(cursor, key, key_len) == 0 &&
                cursor[key_len] == '=') {
            size_t value_len = line_len - key_len - 1;

            if (value_len >= output_size) {
                value_len = output_size - 1;
            }
            memcpy(output, cursor + key_len + 1, value_len);
            output[value_len] = '\0';
            sanitize_text(output, (ssize_t)value_len);
            stage0_sanitize_prop_sample(output);
            return;
        }
        cursor = *line_end == '\0' ? line_end : line_end + 1;
    }

    (void)snprintf(output, output_size, "missing_%s", key);
    stage0_sanitize_prop_sample(output);
}

static void stage0_capture_payload_result_markers(void) {
    stage0_read_key_value_file_prop_sample(
        "/tmp/expose-control/drm-inventory.txt",
        "compact",
        stage0_marker_payload_drm_inventory_sample,
        sizeof(stage0_marker_payload_drm_inventory_sample));
    stage0_read_key_value_file_prop_sample(
        "/tmp/expose-control/drm-target.txt",
        "compact",
        stage0_marker_payload_drm_target_sample,
        sizeof(stage0_marker_payload_drm_target_sample));
}
#endif

static void stage0_read_deferred_sample(char *output, size_t output_size) {
    char buffer[1025];
    const char *sample;
    int fd;
    ssize_t read_len;
    size_t length;

    if (output_size == 0) {
        return;
    }
    (void)snprintf(output, output_size, "-");

    fd = open("/sys/kernel/debug/devices_deferred", O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        (void)snprintf(output, output_size, "open_errno_%d", errno);
        return;
    }

    read_len = read(fd, buffer, sizeof(buffer) - 1);
    (void)close(fd);
    if (read_len < 0) {
        (void)snprintf(output, output_size, "read_errno_%d", errno);
        return;
    }
    if (read_len == 0) {
        return;
    }

    buffer[read_len] = '\0';
    sample = strstr(buffer, "3c400000.ufs");
    if (sample == 0) {
        sample = strstr(buffer, "ufs");
    }
    if (sample == 0) {
        sample = buffer;
    }

    length = strcspn(sample, "\n");
    if (length >= output_size) {
        length = output_size - 1;
    }
    memcpy(output, sample, length);
    output[length] = '\0';
    sanitize_text(output, (ssize_t)length);
    stage0_sanitize_prop_sample(output);
}

static void stage0_mount_ufs_debugfs_once(void) {
    if (stage0_ufs_debugfs_mount_attempted) {
        return;
    }
    stage0_ufs_debugfs_mount_attempted = 1;

    (void)mkdir("/sys/kernel/debug", 0755);
    if (mount("debugfs", "/sys/kernel/debug", "debugfs", MS_NOSUID | MS_NODEV | MS_NOEXEC, "") == 0) {
        kmsgf("event=stage0_ufs_debugfs_mount target=/sys/kernel/debug result=ok");
        return;
    }

    if (errno == EBUSY) {
        kmsgf("event=stage0_ufs_debugfs_mount target=/sys/kernel/debug result=busy");
        return;
    }

    kmsgf("event=stage0_ufs_debugfs_mount_failed target=/sys/kernel/debug errno=%d", errno);
}

static int log_platform_driver_matches(const char *phase, const char *needle, int sample_limit) {
    DIR *dir;
    struct dirent *entry;
    int count = 0;
    int samples = 0;

    dir = opendir("/sys/bus/platform/drivers");
    if (dir == 0) {
        kmsgf("event=stage0_ufs_driver_match_open_failed phase=%s path=/sys/bus/platform/drivers errno=%d",
            phase, errno);
        return -1;
    }

    while ((entry = readdir(dir)) != 0) {
        if (strcmp(entry->d_name, ".") == 0 || strcmp(entry->d_name, "..") == 0) {
            continue;
        }
        if (strstr(entry->d_name, needle) == 0) {
            continue;
        }
        if (samples < sample_limit) {
            char label[128];
            char path[256];

            kmsgf("event=stage0_ufs_driver_candidate phase=%s index=%d name=%s",
                phase, samples, entry->d_name);
            if (snprintf(path, sizeof(path), "/sys/bus/platform/drivers/%s", entry->d_name) <
                    (int)sizeof(path)) {
                snprintf(label, sizeof(label), "stage0_ufs_driver_%s_%02d", phase, samples);
                log_path_state(label, path);
            }
            samples++;
        }
        count++;
    }

    (void)closedir(dir);
    kmsgf("event=stage0_ufs_driver_candidates phase=%s needle=%s count=%d samples=%d",
        phase, needle, count, samples);
    return count;
}

static void log_known_ufs_driver_paths(const char *phase) {
    static const char *const candidates[] = {
        "ufs",
        "ufshcd",
        "ufshcd-platform",
        "ufs-exynos",
        "exynos-ufs",
        "google-ufs",
        "ufs-google",
        "samsung-ufs",
    };
    size_t i;

    for (i = 0; i < ARRAY_LEN(candidates); i++) {
        char label[128];
        char path[256];

        if (snprintf(path, sizeof(path), "/sys/bus/platform/drivers/%s", candidates[i]) >=
                (int)sizeof(path)) {
            continue;
        }
        snprintf(label, sizeof(label), "stage0_ufs_known_%s_%02zu", phase, i);
        log_path_state(label, path);
    }
}

// @ref LLP 0116#progress-note-pixel-ufs-platform-device-diagnostic-2026-04-29 - Pixel S0.P UFS bind gate
static void run_stage0_ufs_driver_diag(const char *phase, int tick) {
    const char *device_path = "/sys/bus/platform/devices/3c400000.ufs";
    const char *driver_link = "/sys/bus/platform/devices/3c400000.ufs/driver";
    char label[128];
    char driver_target[257];
    char driver_name[64] = "-";
    ssize_t driver_target_len;
    int device_exists;
    int driver_bound;
    int driver_candidates;
    int driver_registered;
    int deferred_device;
    int deferred_ufs;

    snprintf(label, sizeof(label), "stage0_ufs_%s_device", phase);
    log_path_state(label, device_path);
    snprintf(label, sizeof(label), "stage0_ufs_%s_device_link", phase);
    log_symlink_target(label, device_path);
    snprintf(label, sizeof(label), "stage0_ufs_%s_driver_link", phase);
    log_symlink_target(label, driver_link);
    snprintf(label, sizeof(label), "stage0_ufs_%s_modalias", phase);
    log_file_prefix(label, "/sys/bus/platform/devices/3c400000.ufs/modalias", 128);
    snprintf(label, sizeof(label), "stage0_ufs_%s_compatible", phase);
    log_file_prefix(label, "/sys/bus/platform/devices/3c400000.ufs/of_node/compatible", 192);
    snprintf(label, sizeof(label), "stage0_ufs_%s_status", phase);
    log_file_prefix(label, "/sys/bus/platform/devices/3c400000.ufs/of_node/status", 64);
    snprintf(label, sizeof(label), "stage0_ufs_%s_override", phase);
    log_file_prefix(label, "/sys/bus/platform/devices/3c400000.ufs/driver_override", 64);

    log_path_state("stage0_ufs_platform_drivers", "/sys/bus/platform/drivers");
    log_known_ufs_driver_paths(phase);
    driver_candidates = log_platform_driver_matches(phase, "ufs", 16);

    driver_target_len = readlink(driver_link, driver_target, sizeof(driver_target) - 1);
    driver_bound = driver_target_len >= 0 ? 1 : 0;
    if (driver_bound) {
        driver_target[driver_target_len] = '\0';
        stage0_copy_basename(driver_target, driver_name, sizeof(driver_name));
    }
    device_exists = stage0_path_exists(device_path) ? 1 : 0;
    driver_registered = driver_bound || driver_candidates > 0 ? 1 : 0;

    stage0_mount_ufs_debugfs_once();
    log_path_state("stage0_ufs_debugfs", "/sys/kernel/debug");
    log_file_prefix("stage0_ufs_devices_deferred", "/sys/kernel/debug/devices_deferred", 256);
    stage0_log_file_chunks("stage0_ufs_devices_deferred_chunks",
        "/sys/kernel/debug/devices_deferred", 2048, 180);
    deferred_device = stage0_file_contains_text("/sys/kernel/debug/devices_deferred",
        "3c400000.ufs", 4096);
    deferred_ufs = stage0_file_contains_text("/sys/kernel/debug/devices_deferred", "ufs", 4096);

#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
    stage0_read_deferred_sample(stage0_marker_ufs_deferred_sample,
        sizeof(stage0_marker_ufs_deferred_sample));
    stage0_marker_ufs_diag_ran = 1;
    stage0_marker_ufs_device_exists = device_exists;
    stage0_marker_ufs_driver_registered = driver_registered;
    stage0_marker_ufs_driver_bound = driver_bound;
    stage0_marker_ufs_deferred_device = deferred_device;
    stage0_marker_ufs_deferred_ufs = deferred_ufs;
    (void)snprintf(stage0_marker_ufs_driver_name,
        sizeof(stage0_marker_ufs_driver_name), "%s", driver_name);
#endif

    kmsgf("event=stage0_ufs_driver_diag phase=%s tick=%d device_exists=%d driver_bound=%d driver_name=%s driver_candidates=%d driver_registered=%d deferred_device=%d deferred_ufs=%d",
        phase, tick, device_exists, driver_bound, driver_name, driver_candidates,
        driver_registered, deferred_device, deferred_ufs);
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE && \
        (EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER)
    pmsg_markerf("event=stage0_ufs_driver_diag dev=%d bound=%d reg=%d defdev=%d defufs=%d sample=%s",
        device_exists, driver_bound, driver_registered, deferred_device, deferred_ufs,
        stage0_marker_ufs_deferred_sample);
#endif
}

#if EXPOSE_ENABLE_STAGE0_DISPLAY_DRIVER_DIAG
static int stage0_any_path_exists(const char *const *paths, size_t count) {
    size_t i;

    for (i = 0; i < count; i++) {
        if (stage0_path_exists(paths[i])) {
            return 1;
        }
    }
    return 0;
}

static int stage0_any_driver_bound(
    const char *const *paths,
    size_t count,
    char *driver_name,
    size_t driver_name_size) {
    size_t i;

    if (driver_name_size > 0) {
        (void)snprintf(driver_name, driver_name_size, "-");
    }

    for (i = 0; i < count; i++) {
        char driver_link[320];
        char driver_target[257];
        ssize_t driver_target_len;

        if (snprintf(driver_link, sizeof(driver_link), "%s/driver", paths[i]) >=
                (int)sizeof(driver_link)) {
            continue;
        }
        driver_target_len = readlink(driver_link, driver_target, sizeof(driver_target) - 1);
        if (driver_target_len < 0) {
            continue;
        }
        driver_target[driver_target_len] = '\0';
        stage0_copy_basename(driver_target, driver_name, driver_name_size);
        return 1;
    }
    return 0;
}

static int stage0_driver_bound_at_path(const char *path, char *driver_name, size_t driver_name_size) {
    const char *paths[1];

    paths[0] = path;
    return stage0_any_driver_bound(paths, 1, driver_name, driver_name_size);
}

static int stage0_bound_path_count(const char *const *paths, size_t count) {
    char driver_name[64];
    int total = 0;
    size_t i;

    for (i = 0; i < count; i++) {
        if (stage0_driver_bound_at_path(paths[i], driver_name, sizeof(driver_name))) {
            total++;
        }
    }
    return total;
}

static void log_display_exact_node(const char *phase, const char *tag, const char *path) {
    char label[160];
    char child_path[320];

    snprintf(label, sizeof(label), "stage0_display_%s_%s", phase, tag);
    log_path_state(label, path);

    if (snprintf(child_path, sizeof(child_path), "%s/driver", path) < (int)sizeof(child_path)) {
        snprintf(label, sizeof(label), "stage0_display_%s_%s_driver", phase, tag);
        log_symlink_target(label, child_path);
    }
    if (snprintf(child_path, sizeof(child_path), "%s/modalias", path) < (int)sizeof(child_path)) {
        snprintf(label, sizeof(label), "stage0_display_%s_%s_modalias", phase, tag);
        log_file_prefix(label, child_path, 160);
    }
    if (snprintf(child_path, sizeof(child_path), "%s/driver_override", path) < (int)sizeof(child_path)) {
        snprintf(label, sizeof(label), "stage0_display_%s_%s_override", phase, tag);
        log_file_prefix(label, child_path, 96);
    }
}

#if EXPOSE_ENABLE_STAGE0_DISPLAY_SUPPLIER_BIND_DIAG
static int stage0_display_bind_attempted_once = 0;

static int stage0_write_sysfs_value_capture(const char *path, const char *content, int *errno_out) {
    int fd;
    ssize_t written;
    size_t length = strlen(content);

    if (errno_out != 0) {
        *errno_out = 0;
    }
    fd = open(path, O_WRONLY | O_CLOEXEC);
    if (fd < 0) {
        int saved_errno = errno;
        if (errno_out != 0) {
            *errno_out = saved_errno;
        }
        kmsgf("event=stage0_display_sysfs_write_open_failed path=%s errno=%d",
            path, saved_errno);
        return -1;
    }

    written = write(fd, content, length);
    if (written != (ssize_t)length) {
        int saved_errno = written < 0 ? errno : EIO;
        if (errno_out != 0) {
            *errno_out = saved_errno;
        }
        kmsgf("event=stage0_display_sysfs_write_failed path=%s requested=%zu written=%zd errno=%d",
            path, length, written, saved_errno);
        (void)close(fd);
        return -1;
    }

    (void)close(fd);
    kmsgf("event=stage0_display_sysfs_write path=%s bytes=%zu result=ok", path, length);
    return 0;
}

static int stage0_write_sysfs_value(const char *path, const char *content) {
    return stage0_write_sysfs_value_capture(path, content, 0);
}

static int stage0_try_platform_driver_bind_capture(
    const char *driver,
    const char *device,
    int *errno_out) {
    char path[256];
    char content[128];
    int local_errno = 0;
    int *capture_errno = errno_out != 0 ? errno_out : &local_errno;
    int result;

    *capture_errno = 0;
    if (snprintf(path, sizeof(path), "/sys/bus/platform/drivers/%s/bind", driver) >=
            (int)sizeof(path)) {
        *capture_errno = ENAMETOOLONG;
        kmsgf("event=stage0_display_bind_path_too_long driver=%s device=%s", driver, device);
        return -1;
    }
    if (snprintf(content, sizeof(content), "%s\n", device) >= (int)sizeof(content)) {
        *capture_errno = ENAMETOOLONG;
        kmsgf("event=stage0_display_bind_device_too_long driver=%s device=%s", driver, device);
        return -1;
    }

    result = stage0_write_sysfs_value_capture(path, content, capture_errno);
    kmsgf("event=stage0_display_bind_attempt driver=%s device=%s result=%d errno=%d",
        driver, device, result, *capture_errno);
    return result;
}

static int stage0_try_platform_driver_bind(const char *driver, const char *device) {
    return stage0_try_platform_driver_bind_capture(driver, device, 0);
}

static int stage0_try_mipi_dsi_driver_bind_capture(
    const char *driver,
    const char *device,
    int *errno_out) {
    char path[256];
    char content[128];
    int local_errno = 0;
    int *capture_errno = errno_out != 0 ? errno_out : &local_errno;
    int result;

    *capture_errno = 0;
    if (snprintf(path, sizeof(path), "/sys/bus/mipi-dsi/drivers/%s/bind", driver) >=
            (int)sizeof(path)) {
        *capture_errno = ENAMETOOLONG;
        kmsgf("event=stage0_display_mipi_bind_path_too_long driver=%s device=%s",
            driver, device);
        return -1;
    }
    if (snprintf(content, sizeof(content), "%s\n", device) >= (int)sizeof(content)) {
        *capture_errno = ENAMETOOLONG;
        kmsgf("event=stage0_display_mipi_bind_device_too_long driver=%s device=%s",
            driver, device);
        return -1;
    }

    result = stage0_write_sysfs_value_capture(path, content, capture_errno);
    kmsgf("event=stage0_display_mipi_bind_attempt driver=%s device=%s result=%d errno=%d",
        driver, device, result, *capture_errno);
    return result;
}

static void stage0_try_display_uevent_reprobe(const char *phase, int tick, const char *reason) {
    static const char *const uevent_paths[] = {
        "/sys/bus/platform/devices/icc_gmc/uevent",
        "/sys/bus/platform/devices/icc_gsw/uevent",
        "/sys/bus/platform/devices/3a301000.i2c/uevent",
        "/sys/bus/i2c/devices/7-0075/uevent",
        "/sys/bus/platform/devices/slg51002-regulator/uevent",
        "/sys/bus/platform/devices/slg51002_gpio/uevent",
        "/sys/bus/platform/devices/ee00000.dc9x00/uevent",
        "/sys/bus/platform/devices/efd8000.dsi2host/uevent",
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:display-subsystem/uevent",
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:gs-dsi0-connector/uevent",
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:gs-dsi1-connector/uevent",
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:dp-encoder/uevent",
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:dpu_fe0@0/uevent",
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:dpu_fe1@40000/uevent",
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:dpu_be@80000/uevent",
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:dpu_wb@80000/uevent",
        "/sys/bus/platform/devices/c600000.dwc_dptx/uevent",
        "/sys/bus/platform/devices/c410000.usb_phy/uevent",
        "/sys/bus/platform/devices/53d1000.nvmem/uevent",
        "/sys/bus/platform/devices/efc0000.dw_mipi_cdphy/uevent",
        "/sys/bus/platform/devices/efe0000.dw_mipi_cdphy/uevent",
        "/sys/bus/mipi-dsi/devices/efd8000.dsi2host.0/uevent",
    };
    static const struct {
        const char *path;
        const char *device;
    } reprobes[] = {
        { "/sys/bus/platform/drivers_probe", "icc_gmc" },
        { "/sys/bus/platform/drivers_probe", "icc_gsw" },
        { "/sys/bus/platform/drivers_probe", "3a301000.i2c" },
        { "/sys/bus/i2c/drivers_probe", "7-0075" },
        { "/sys/bus/platform/drivers_probe", "slg51002-regulator" },
        { "/sys/bus/platform/drivers_probe", "slg51002_gpio" },
        { "/sys/bus/platform/drivers_probe", "power_controller" },
        { "/sys/bus/platform/drivers_probe", "ee00000.dc9x00" },
        { "/sys/bus/platform/drivers_probe", "efd8000.dsi2host" },
        { "/sys/bus/platform/drivers_probe", "sswrp_dpu@ec00000:display-subsystem" },
        { "/sys/bus/platform/drivers_probe", "sswrp_dpu@ec00000:gs-dsi0-connector" },
        { "/sys/bus/platform/drivers_probe", "sswrp_dpu@ec00000:gs-dsi1-connector" },
        { "/sys/bus/platform/drivers_probe", "sswrp_dpu@ec00000:dp-encoder" },
        { "/sys/bus/platform/drivers_probe", "sswrp_dpu@ec00000:dpu_fe0@0" },
        { "/sys/bus/platform/drivers_probe", "sswrp_dpu@ec00000:dpu_fe1@40000" },
        { "/sys/bus/platform/drivers_probe", "sswrp_dpu@ec00000:dpu_be@80000" },
        { "/sys/bus/platform/drivers_probe", "sswrp_dpu@ec00000:dpu_wb@80000" },
        { "/sys/bus/platform/drivers_probe", "c600000.dwc_dptx" },
        { "/sys/bus/platform/drivers_probe", "c410000.usb_phy" },
        { "/sys/bus/platform/drivers_probe", "53d1000.nvmem" },
        { "/sys/bus/platform/drivers_probe", "efc0000.dw_mipi_cdphy" },
        { "/sys/bus/platform/drivers_probe", "efe0000.dw_mipi_cdphy" },
        { "/sys/bus/mipi-dsi/drivers_probe", "efd8000.dsi2host.0" },
    };
    static const char *const autoprobe_paths[] = {
        "/sys/bus/platform/drivers_autoprobe",
        "/sys/bus/i2c/drivers_autoprobe",
        "/sys/bus/mipi-dsi/drivers_autoprobe",
    };
    int uevent_attempted = 0;
    int uevent_ok = 0;
    int uevent_failed = 0;
    int reprobe_attempted = 0;
    int reprobe_ok = 0;
    int reprobe_failed = 0;
    size_t i;

    kmsgf("event=stage0_display_uevent_reprobe_begin phase=%s tick=%d reason=%s",
        phase, tick, reason);

    for (i = 0; i < ARRAY_LEN(autoprobe_paths); i++) {
        int write_errno = 0;

        if (!stage0_path_exists(autoprobe_paths[i])) {
            kmsgf("event=stage0_display_autoprobe_skip path=%s reason=absent",
                autoprobe_paths[i]);
            continue;
        }
        if (stage0_write_sysfs_value_capture(autoprobe_paths[i], "1\n", &write_errno) != 0) {
            kmsgf("event=stage0_display_autoprobe_failed path=%s errno=%d",
                autoprobe_paths[i], write_errno);
        }
    }

    for (i = 0; i < ARRAY_LEN(uevent_paths); i++) {
        int write_errno = 0;

        if (!stage0_path_exists(uevent_paths[i])) {
            kmsgf("event=stage0_display_uevent_skip path=%s reason=absent", uevent_paths[i]);
            continue;
        }
        uevent_attempted++;
        if (stage0_write_sysfs_value_capture(uevent_paths[i], "add\n", &write_errno) == 0) {
            uevent_ok++;
        } else {
            uevent_failed++;
            kmsgf("event=stage0_display_uevent_failed path=%s errno=%d",
                uevent_paths[i], write_errno);
        }
    }

    for (i = 0; i < ARRAY_LEN(reprobes); i++) {
        char content[128];
        int write_errno = 0;

        if (!stage0_path_exists(reprobes[i].path)) {
            kmsgf("event=stage0_display_reprobe_skip path=%s device=%s reason=absent",
                reprobes[i].path, reprobes[i].device);
            continue;
        }
        if (snprintf(content, sizeof(content), "%s\n", reprobes[i].device) >=
                (int)sizeof(content)) {
            reprobe_failed++;
            kmsgf("event=stage0_display_reprobe_skip path=%s device=%s reason=too_long",
                reprobes[i].path, reprobes[i].device);
            continue;
        }
        reprobe_attempted++;
        if (stage0_write_sysfs_value_capture(reprobes[i].path, content, &write_errno) == 0) {
            reprobe_ok++;
        } else {
            reprobe_failed++;
            kmsgf("event=stage0_display_reprobe_failed path=%s device=%s errno=%d",
                reprobes[i].path, reprobes[i].device, write_errno);
        }
    }

#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
    if (stage0_marker_display_uevent_attempted < 0) {
        stage0_marker_display_uevent_attempted = 0;
        stage0_marker_display_uevent_ok = 0;
        stage0_marker_display_uevent_failed = 0;
        stage0_marker_display_reprobe_attempted = 0;
        stage0_marker_display_reprobe_ok = 0;
        stage0_marker_display_reprobe_failed = 0;
    }
    stage0_marker_display_uevent_attempted += uevent_attempted;
    stage0_marker_display_uevent_ok += uevent_ok;
    stage0_marker_display_uevent_failed += uevent_failed;
    stage0_marker_display_reprobe_attempted += reprobe_attempted;
    stage0_marker_display_reprobe_ok += reprobe_ok;
    stage0_marker_display_reprobe_failed += reprobe_failed;
#endif

    kmsgf("event=stage0_display_uevent_reprobe_done phase=%s tick=%d reason=%s uevent=%d/%d/%d reprobe=%d/%d/%d",
        phase, tick, reason, uevent_attempted, uevent_ok, uevent_failed,
        reprobe_attempted, reprobe_ok, reprobe_failed);
}

static void stage0_try_display_supplier_bind(const char *phase, int tick) {
    static const struct {
        const char *driver;
        const char *device;
    } attempts[] = {
        { "google-icc", "icc_gmc" },
        { "google-icc", "icc_gsw" },
        { "power-controller", "power_controller" },
        { "google_ccf_devfreq", "dpu_freq" },
        { "kvm-arm-smmu-v3", "ed80000.dpu_smmu" },
        { "irq-gia-google", "ef88000.dpu-level-aggr-20-intr" },
        { "irq-gia-google", "ef8f0dc.dpu-pulse-aggr-13-intr" },
        { "irq-gia-google", "ef8f104.dpu-pulse-aggr-16-intr" },
        { "irq-gia-google", "ef8f118.dpu-pulse-aggr-18-intr" },
        { "i2c_designware", "3a301000.i2c" },
        { "i2c_designware", "3a371000.i2c" },
        { "da9188-regulator", "da9188-regulator" },
        { "slg51002-regulator", "slg51002-regulator" },
        { "slg51002_gpio", "slg51002_gpio" },
        { "rmem", "53d1000.nvmem" },
        { "google-usb-phy", "c410000.usb_phy" },
        { "dw-mipi-cdphy", "efc0000.dw_mipi_cdphy" },
        { "dw-mipi-cdphy", "efe0000.dw_mipi_cdphy" },
        { "vs-dc", "ee00000.dc9x00" },
        { "vs-dc-fe0", "sswrp_dpu@ec00000:dpu_fe0@0" },
        { "vs-dc-fe1", "sswrp_dpu@ec00000:dpu_fe1@40000" },
        { "vs-dc-be", "sswrp_dpu@ec00000:dpu_be@80000" },
        { "vs-dc-wb", "sswrp_dpu@ec00000:dpu_wb@80000" },
        { "dw-mipi-dsi2h-vs", "efd8000.dsi2host" },
        { "gs-drm-connector", "sswrp_dpu@ec00000:gs-dsi0-connector" },
        { "gs-drm-connector", "sswrp_dpu@ec00000:gs-dsi1-connector" },
        { "vs-drm", "sswrp_dpu@ec00000:display-subsystem" },
    };
    int dsi0_bind_errno = 0;
    int dsi0_bind_result;
    int dsi1_bind_errno = 0;
    int dsi1_bind_result;
    int vsdrm_bind_errno = 0;
    int vsdrm_bind_result;
    int dp_bind_errno = 0;
    int dp_bind_result;
    int dptx_bind_errno = 0;
    int dptx_bind_result;
    int mipi_bind_errno = 0;
    int mipi_bind_result;
    int da9188_gpio_bind_errno = 0;
    int da9188_gpio_bind_result = -2;
    int slg_i2c_bind_errno = 0;
    int slg_i2c_bind_result = -2;
    int slg_reg_bind_errno = 0;
    int slg_reg_bind_result = -2;
    int slg_gpio_bind_errno = 0;
    int slg_gpio_bind_result = -2;
    int s2dos_bind_errno = 0;
    int s2dos_bind_result = -2;
    size_t i;

#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
    stage0_marker_display_bind_attempted = 1;
#endif

    kmsgf("event=stage0_display_supplier_bind_begin phase=%s tick=%d attempts=%zu",
        phase, tick, ARRAY_LEN(attempts));
    stage0_try_display_uevent_reprobe(phase, tick, "prebind");
    if (!stage0_display_bind_attempted_once) {
        stage0_display_bind_attempted_once = 1;
        for (i = 0; i < ARRAY_LEN(attempts); i++) {
            (void)stage0_try_platform_driver_bind(attempts[i].driver, attempts[i].device);
        }
        da9188_gpio_bind_result = stage0_try_platform_driver_bind_capture(
            "da9188-gpio", "da9188-gpio", &da9188_gpio_bind_errno);
        (void)stage0_write_sysfs_value(
            "/sys/bus/i2c/devices/7-0075/driver_override", "slg51002\n");
        slg_i2c_bind_result = stage0_write_sysfs_value_capture(
            "/sys/bus/i2c/drivers/slg51002/bind", "7-0075\n", &slg_i2c_bind_errno);
        slg_reg_bind_result = stage0_try_platform_driver_bind_capture(
            "slg51002-regulator", "slg51002-regulator", &slg_reg_bind_errno);
        slg_gpio_bind_result = stage0_try_platform_driver_bind_capture(
            "slg51002_gpio", "slg51002_gpio", &slg_gpio_bind_errno);
        s2dos_bind_result = stage0_write_sysfs_value_capture(
            "/sys/bus/i2c/drivers/s2dos07x02/bind", "14-0060\n", &s2dos_bind_errno);
    } else {
        kmsgf("event=stage0_display_supplier_bind_platform_skipped phase=%s tick=%d",
            phase, tick);
    }
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
    if (da9188_gpio_bind_result != -2) {
        stage0_marker_display_da9188_gpio_bind_result = da9188_gpio_bind_result;
        stage0_marker_display_da9188_gpio_bind_errno = da9188_gpio_bind_errno;
    }
    if (slg_i2c_bind_result != -2) {
        stage0_marker_display_slg_i2c_bind_result = slg_i2c_bind_result;
        stage0_marker_display_slg_i2c_bind_errno = slg_i2c_bind_errno;
        stage0_marker_display_slg_reg_bind_result = slg_reg_bind_result;
        stage0_marker_display_slg_reg_bind_errno = slg_reg_bind_errno;
        stage0_marker_display_slg_gpio_bind_result = slg_gpio_bind_result;
        stage0_marker_display_slg_gpio_bind_errno = slg_gpio_bind_errno;
        stage0_marker_display_s2dos_bind_result = s2dos_bind_result;
        stage0_marker_display_s2dos_bind_errno = s2dos_bind_errno;
    }
#endif
    dsi0_bind_result = stage0_try_platform_driver_bind_capture(
        "gs-drm-connector", "sswrp_dpu@ec00000:gs-dsi0-connector", &dsi0_bind_errno);
    dsi1_bind_result = stage0_try_platform_driver_bind_capture(
        "gs-drm-connector", "sswrp_dpu@ec00000:gs-dsi1-connector", &dsi1_bind_errno);
    vsdrm_bind_result = stage0_try_platform_driver_bind_capture(
        "vs-drm", "sswrp_dpu@ec00000:display-subsystem", &vsdrm_bind_errno);
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
    stage0_marker_display_dsi0_bind_result = dsi0_bind_result;
    stage0_marker_display_dsi0_bind_errno = dsi0_bind_errno;
    stage0_marker_display_dsi1_bind_result = dsi1_bind_result;
    stage0_marker_display_dsi1_bind_errno = dsi1_bind_errno;
    stage0_marker_display_vsdrm_bind_result = vsdrm_bind_result;
    stage0_marker_display_vsdrm_bind_errno = vsdrm_bind_errno;
#endif
    dptx_bind_result = stage0_try_platform_driver_bind_capture(
        "dwc_dptx", "c600000.dwc_dptx", &dptx_bind_errno);
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
    stage0_marker_display_dptx_bind_result = dptx_bind_result;
    stage0_marker_display_dptx_bind_errno = dptx_bind_errno;
#endif
    dp_bind_result = stage0_try_platform_driver_bind_capture(
        "vs_dp", "sswrp_dpu@ec00000:dp-encoder", &dp_bind_errno);
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
    stage0_marker_display_dp_bind_result = dp_bind_result;
    stage0_marker_display_dp_bind_errno = dp_bind_errno;
#endif
    (void)stage0_write_sysfs_value(
        "/sys/bus/mipi-dsi/devices/efd8000.dsi2host.0/driver_override",
        "panel-gs-bmea\n");
    mipi_bind_result = stage0_try_mipi_dsi_driver_bind_capture(
        "panel-gs-bmea", "efd8000.dsi2host.0", &mipi_bind_errno);
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
    stage0_marker_display_mipi_bind_result = mipi_bind_result;
    stage0_marker_display_mipi_bind_errno = mipi_bind_errno;
#endif
    stage0_try_display_uevent_reprobe(phase, tick, "postbind");
    kmsgf("event=stage0_display_supplier_bind_done phase=%s tick=%d", phase, tick);
}
#endif

static void stage0_read_display_deferred_sample(char *output, size_t output_size) {
    static const char *const needles[] = {
        "icc_gmc",
        "icc_gsw",
        "dc9x00",
        "dsi2host",
        "display",
        "drm",
        "dp-encoder",
        "dsi",
        "panel",
        "ec00000",
        "ee00000",
        "11100000.phy",
        "max77759",
        "108d0000.hsi2c",
        "6-0025",
        "exynos",
        "drmdecon",
        "drmdsim",
        "gs-drm",
        "staea",
        "mdss",
        "mdp",
        "msm_drm",
        "qcom,dsi",
        "sde",
        "mipi",
    };
    char buffer[1025];
    const char *sample = 0;
    int fd;
    ssize_t read_len;
    size_t i;
    size_t length;

    if (output_size == 0) {
        return;
    }
    (void)snprintf(output, output_size, "-");

    fd = open("/sys/kernel/debug/devices_deferred", O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        (void)snprintf(output, output_size, "open_errno_%d", errno);
        return;
    }

    read_len = read(fd, buffer, sizeof(buffer) - 1);
    (void)close(fd);
    if (read_len < 0) {
        (void)snprintf(output, output_size, "read_errno_%d", errno);
        return;
    }
    if (read_len == 0) {
        return;
    }

    buffer[read_len] = '\0';
    for (i = 0; i < ARRAY_LEN(needles); i++) {
        sample = strstr(buffer, needles[i]);
        if (sample != 0) {
            break;
        }
    }
    if (sample == 0) {
        sample = buffer;
    }

    length = strcspn(sample, "\n");
    if (length >= output_size) {
        length = output_size - 1;
    }
    memcpy(output, sample, length);
    output[length] = '\0';
    sanitize_text(output, (ssize_t)length);
    stage0_sanitize_prop_sample(output);
}

static void stage0_read_display_kmsg_sample(char *output, size_t output_size) {
    static const char *const needles[] = {
        "dsi2host",
        "panel-gs",
        "panel_gs",
        "panel-gs-staea",
        "panel_gs_staea",
        "staea",
        "exynos",
        "drmdecon",
        "drmdsim",
        "gs-drm",
        "max77759",
        "108d0000.hsi2c",
        "6-0025",
        "s6e3hc4",
        "BMEA",
        "bmea",
        "regulator",
        "GPIO",
        "gpio",
        "defer",
        "msm_drm",
        "mdss",
        "mdp",
        "dsi_display",
        "qcom,dsi",
        "sde",
    };
    char buffer[2048];
    char best[128] = "-";
    int fd;
    int records = 0;

    if (output_size == 0) {
        return;
    }
    (void)snprintf(output, output_size, "-");

    fd = open("/dev/kmsg", O_RDONLY | O_NONBLOCK | O_CLOEXEC);
    if (fd < 0) {
        (void)snprintf(output, output_size, "open_errno_%d", errno);
        return;
    }

    while (records < 256) {
        ssize_t read_len = read(fd, buffer, sizeof(buffer) - 1);
        const char *message;
        size_t i;
        size_t length;
        int matched = 0;

        if (read_len < 0) {
            if (errno == EAGAIN || errno == EWOULDBLOCK) {
                break;
            }
            (void)snprintf(best, sizeof(best), "read_errno_%d", errno);
            break;
        }
        if (read_len == 0) {
            break;
        }
        records++;
        buffer[read_len] = '\0';

        message = strchr(buffer, ';');
        if (message != 0) {
            message++;
        } else {
            message = buffer;
        }

        for (i = 0; i < ARRAY_LEN(needles); i++) {
            if (strstr(message, needles[i]) != 0) {
                matched = 1;
                break;
            }
        }
        if (!matched) {
            continue;
        }

        length = strcspn(message, "\n");
        if (length >= sizeof(best)) {
            length = sizeof(best) - 1;
        }
        memcpy(best, message, length);
        best[length] = '\0';
        sanitize_text(best, (ssize_t)length);
        stage0_sanitize_prop_sample(best);

        if (strstr(best, "dsi2host") != 0 || strstr(best, "panel") != 0) {
            break;
        }
    }

    (void)close(fd);
    (void)snprintf(output, output_size, "%s", best);
}

static void log_known_display_driver_paths(const char *phase) {
    static const char *const candidates[] = {
        "vs-drm",
        "vs-dc",
        "vs-dc-fe0",
        "vs-dc-fe1",
        "vs-dc-be",
        "vs-dc-wb",
        "vs_dp",
        "dw-mipi-dsi2h-vs",
        "dw-mipi-cdphy",
        "exynos-drm",
        "exynos-dsim",
        "exynos-decon",
        "exynos-dpp",
        "exynos-mipi-phy",
        "exynos-writeback",
        "phy_exynos_usbdrd",
        "max77759tcpc",
        "tcpci_max77759",
        "google-icc",
        "vs_drm",
        "verisilicon-drm",
        "gs-panel",
        "panel-gs-s6e3hc4",
        "panel_gs_s6e3hc4",
        "panel-gs-bmea",
        "panel_gs_bmea",
        "panel-gs-staea",
        "panel_gs_staea",
        "panel-boe-nt37290",
        "panel_boe_nt37290",
        "da9188-gpio",
        "da9188_gpio",
        "mipi-dsi2h",
        "mipi-dsi2h-drm",
        "mipi-cdphy",
        "gs-drm-connector",
        "msm_drm",
        "msm-drm",
        "dsi_display",
        "dsi-display",
        "dp_display",
        "sde_wb",
        "sde_cesta",
        "msmdrm_smmu",
        "disp_cc-tuna",
    };
    size_t i;

    for (i = 0; i < ARRAY_LEN(candidates); i++) {
        char label[128];
        char path[256];

        if (snprintf(path, sizeof(path), "/sys/bus/platform/drivers/%s", candidates[i]) >=
                (int)sizeof(path)) {
            continue;
        }
        snprintf(label, sizeof(label), "stage0_display_known_%s_%02zu", phase, i);
        log_path_state(label, path);
    }
}

static void log_known_mipi_dsi_driver_paths(const char *phase) {
    static const char *const candidates[] = {
        "panel-gs-bmea",
        "panel-gs-simple",
        "panel-gs-s6e3hc4",
        "panel-gs-staea",
        "panel-boe-nt37290",
        "panel-gs-cm4",
        "panel-gs-flea",
        "panel-gs-fleb",
        "panel-gs-km4",
        "panel-gs-tg4c",
        "panel-gs-tk4b",
        "panel-gs-tk4c",
    };
    size_t i;

    for (i = 0; i < ARRAY_LEN(candidates); i++) {
        char label[128];
        char path[256];

        if (snprintf(path, sizeof(path), "/sys/bus/mipi-dsi/drivers/%s", candidates[i]) >=
                (int)sizeof(path)) {
            continue;
        }
        snprintf(label, sizeof(label), "stage0_display_mipi_known_%s_%02zu", phase, i);
        log_path_state(label, path);
    }
}

static int stage0_log_display_driver_matches(const char *phase) {
    static const char *const needles[] = {
        "vs",
        "drm",
        "panel",
        "dsi",
        "mipi",
        "display",
        "exynos",
        "drmdecon",
        "drmdsim",
        "staea",
        "max77759",
        "hsi2c",
        "msm",
        "sde",
        "mdss",
        "qcom",
    };
    int total = 0;
    size_t i;

    for (i = 0; i < ARRAY_LEN(needles); i++) {
        int count = log_platform_driver_matches(phase, needles[i], 8);
        if (count > 0) {
            total += count;
        }
    }
    return total;
}

// @ref LLP 0135#stock-exynos-display-and-usb-inventory - Pixel 10a H005 needs read-only stallion I2C/devlink diagnostics
static void run_stage0_stallion_supplier_diag(const char *phase, int tick) {
    static const char *const decon_paths[] = {
        "/sys/bus/platform/devices/19470000.drmdecon",
        "/sys/bus/platform/devices/19471000.drmdecon",
    };
    const char *hsi2c_path = "/sys/bus/platform/devices/108d0000.hsi2c";
    const char *i2c6_path = "/sys/bus/i2c/devices/i2c-6";
    const char *tcpc_path = "/sys/bus/i2c/devices/6-0025";
    const char *tcpc_role_path = "/sys/class/usb_role/max77759tcpc@25-role-switch";
    const char *tcpc_devlink_path =
        "/sys/class/devlink/i2c:i2c-max77759tcpc--usb_role:max77759tcpc@25-role-switch";
    const char *phy_path = "/sys/bus/platform/devices/11100000.phy";
    const char *phy_devlink_path = "/sys/class/devlink/i2c:6-0025--platform:11100000.phy";
    const char *dwc3_path = "/sys/bus/platform/devices/11210000.dwc3";
    const char *usb_path = "/sys/bus/platform/devices/11210000.usb";
    const char *exynos_drm_path = "/sys/bus/platform/devices/exynos-drm";
    const char *drmdsim_path = "/sys/bus/platform/devices/19440000.drmdsim";
    const char *gs_connector_path = "/sys/bus/platform/devices/gs-drm-connector";
    const char *panel_path = "/sys/bus/mipi-dsi/devices/19440000.drmdsim.0";
    char hsi2c_driver_name[64] = "-";
    char tcpc_driver_name[64] = "-";
    char phy_driver_name[64] = "-";
    char dwc3_driver_name[64] = "-";
    char usb_driver_name[64] = "-";
    char exynos_drm_driver_name[64] = "-";
    char drmdsim_driver_name[64] = "-";
    char gs_connector_driver_name[64] = "-";
    char panel_driver_name[64] = "-";
    char panel_name_sample[64] = "-";
    char tcpc_name_sample[64] = "-";
    char usb_sample[96] = "-";
    char display_sample[96] = "-";
    int hsi2c_exists;
    int hsi2c_bound;
    int i2c6_exists;
    int tcpc_exists;
    int tcpc_bound;
    int tcpc_role_exists;
    int tcpc_devlink_exists;
    int phy_exists;
    int phy_bound;
    int phy_devlink_exists;
    int dwc3_bound;
    int usb_bound;
    int exynos_drm_bound;
    int drmdsim_bound;
    int decon_bound_count;
    int gs_connector_bound;
    int panel_bound;
    int card0;
    int card0_dev;

    log_display_exact_node(phase, "stallion_hsi2c_108d", hsi2c_path);
    log_display_exact_node(phase, "stallion_i2c6", i2c6_path);
    log_display_exact_node(phase, "stallion_tcpc_6_0025", tcpc_path);
    log_display_exact_node(phase, "stallion_usb_role_tcpc", tcpc_role_path);
    log_display_exact_node(phase, "stallion_tcpc_role_devlink", tcpc_devlink_path);
    log_display_exact_node(phase, "stallion_phy111", phy_path);
    log_display_exact_node(phase, "stallion_phy_devlink_i2c", phy_devlink_path);
    log_display_exact_node(phase, "stallion_dwc3", dwc3_path);
    log_display_exact_node(phase, "stallion_usb1121", usb_path);
    log_display_exact_node(phase, "stallion_exynos_drm", exynos_drm_path);
    log_display_exact_node(phase, "stallion_drmdsim", drmdsim_path);
    log_display_exact_node(phase, "stallion_decon0", decon_paths[0]);
    log_display_exact_node(phase, "stallion_decon1", decon_paths[1]);
    log_display_exact_node(phase, "stallion_gs_connector", gs_connector_path);
    log_display_exact_node(phase, "stallion_panel_staea", panel_path);

    hsi2c_exists = stage0_path_exists(hsi2c_path) ? 1 : 0;
    hsi2c_bound = stage0_driver_bound_at_path(hsi2c_path, hsi2c_driver_name,
        sizeof(hsi2c_driver_name));
    i2c6_exists = stage0_path_exists(i2c6_path) ? 1 : 0;
    tcpc_exists = stage0_path_exists(tcpc_path) ? 1 : 0;
    tcpc_bound = stage0_driver_bound_at_path(tcpc_path, tcpc_driver_name,
        sizeof(tcpc_driver_name));
    tcpc_role_exists = stage0_path_exists(tcpc_role_path) ? 1 : 0;
    tcpc_devlink_exists = stage0_path_exists(tcpc_devlink_path) ? 1 : 0;
    phy_exists = stage0_path_exists(phy_path) ? 1 : 0;
    phy_bound = stage0_driver_bound_at_path(phy_path, phy_driver_name, sizeof(phy_driver_name));
    phy_devlink_exists = stage0_path_exists(phy_devlink_path) ? 1 : 0;
    dwc3_bound = stage0_driver_bound_at_path(dwc3_path, dwc3_driver_name,
        sizeof(dwc3_driver_name));
    usb_bound = stage0_driver_bound_at_path(usb_path, usb_driver_name, sizeof(usb_driver_name));
    exynos_drm_bound = stage0_driver_bound_at_path(exynos_drm_path, exynos_drm_driver_name,
        sizeof(exynos_drm_driver_name));
    drmdsim_bound = stage0_driver_bound_at_path(drmdsim_path, drmdsim_driver_name,
        sizeof(drmdsim_driver_name));
    decon_bound_count = stage0_bound_path_count(decon_paths, ARRAY_LEN(decon_paths));
    gs_connector_bound = stage0_driver_bound_at_path(gs_connector_path, gs_connector_driver_name,
        sizeof(gs_connector_driver_name));
    panel_bound = stage0_driver_bound_at_path(panel_path, panel_driver_name,
        sizeof(panel_driver_name));
    card0 = stage0_path_exists("/sys/class/drm/card0") ? 1 : 0;
    card0_dev = stage0_path_exists("/dev/dri/card0") ? 1 : 0;

    stage0_read_sysfs_prop_sample("/sys/bus/i2c/devices/6-0025/name",
        tcpc_name_sample, sizeof(tcpc_name_sample));
    stage0_read_sysfs_prop_sample("/sys/bus/mipi-dsi/devices/19440000.drmdsim.0/name",
        panel_name_sample, sizeof(panel_name_sample));
    (void)snprintf(usb_sample, sizeof(usb_sample),
        "h=%s_t=%s_n=%s_r=%d_td=%d_p=%s_pd=%d_d=%s_u=%s",
        hsi2c_driver_name, tcpc_driver_name, tcpc_name_sample, tcpc_role_exists,
        tcpc_devlink_exists, phy_driver_name, phy_devlink_exists,
        dwc3_driver_name, usb_driver_name);
    stage0_sanitize_prop_sample(usb_sample);
    (void)snprintf(display_sample, sizeof(display_sample),
        "x=%s_s=%s_d=%d_g=%s_p=%s_n=%s_c=%d_v=%d",
        exynos_drm_driver_name, drmdsim_driver_name, decon_bound_count,
        gs_connector_driver_name, panel_driver_name, panel_name_sample,
        card0, card0_dev);
    stage0_sanitize_prop_sample(display_sample);

#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
    stage0_marker_stallion_diag_ran = 1;
    stage0_marker_stallion_hsi2c_exists = hsi2c_exists;
    stage0_marker_stallion_i2c6_exists = i2c6_exists;
    stage0_marker_stallion_tcpc_exists = tcpc_exists;
    stage0_marker_stallion_tcpc_bound = tcpc_bound;
    stage0_marker_stallion_tcpc_role_exists = tcpc_role_exists;
    stage0_marker_stallion_tcpc_devlink_exists = tcpc_devlink_exists;
    stage0_marker_stallion_phy_exists = phy_exists;
    stage0_marker_stallion_phy_bound = phy_bound;
    stage0_marker_stallion_phy_devlink_exists = phy_devlink_exists;
    stage0_marker_stallion_dwc3_bound = dwc3_bound;
    stage0_marker_stallion_usb_bound = usb_bound;
    stage0_marker_stallion_exynos_drm_bound = exynos_drm_bound;
    stage0_marker_stallion_drmdsim_bound = drmdsim_bound;
    stage0_marker_stallion_decon_bound_count = decon_bound_count;
    stage0_marker_stallion_gs_connector_bound = gs_connector_bound;
    stage0_marker_stallion_panel_bound = panel_bound;
    stage0_marker_stallion_card0 = card0;
    stage0_marker_stallion_card0_dev = card0_dev;
    (void)snprintf(stage0_marker_stallion_usb_sample,
        sizeof(stage0_marker_stallion_usb_sample), "%s", usb_sample);
    (void)snprintf(stage0_marker_stallion_display_sample,
        sizeof(stage0_marker_stallion_display_sample), "%s", display_sample);
#endif

    kmsgf("event=stage0_stallion_supplier_diag phase=%s tick=%d hsi2c=%d/%d i2c6=%d tcpc=%d/%d role=%d tcpc_devlink=%d phy=%d/%d phy_devlink=%d dwc3=%d usb=%d exynos_drm=%d drmdsim=%d deconb=%d gs=%d panel=%d card0=%d card0_dev=%d usb_sample=%s display_sample=%s",
        phase, tick, hsi2c_exists, hsi2c_bound, i2c6_exists, tcpc_exists, tcpc_bound,
        tcpc_role_exists, tcpc_devlink_exists, phy_exists, phy_bound, phy_devlink_exists,
        dwc3_bound, usb_bound, exynos_drm_bound, drmdsim_bound, decon_bound_count,
        gs_connector_bound, panel_bound, card0, card0_dev, usb_sample, display_sample);
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE && \
        (EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER)
    pmsg_markerf("event=stage0_stallion_supplier_diag tcpc=%d/%d role=%d phy=%d/%d exdrm=%d dsim=%d deconb=%d gs=%d panel=%d c0=%d sample=%s",
        tcpc_exists, tcpc_bound, tcpc_role_exists, phy_exists, phy_bound,
        exynos_drm_bound, drmdsim_bound, decon_bound_count, gs_connector_bound,
        panel_bound, card0, display_sample);
#endif
}

// @ref LLP 0120#d1-display-path-decision-all-active-lanes - Pixel/Nothing D1b need named display bind blockers
static void run_stage0_display_driver_diag(const char *phase, int tick) {
    static const char *const display_subsystem_paths[] = {
        "/sys/bus/platform/devices/ae00000.qcom,mdss_mdp",
        "/sys/bus/platform/devices/ec00000:display-subsystem",
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:display-subsystem",
        "/sys/devices/platform/soc/ae00000.qcom,mdss_mdp",
        "/sys/devices/platform/ec00000:display-subsystem",
        "/sys/devices/platform/sswrp_dpu@ec00000:display-subsystem",
        "/sys/devices/platform/soc/sswrp_dpu@ec00000:display-subsystem",
        "/sys/bus/platform/devices/exynos-drm",
        "/sys/devices/platform/exynos-drm",
    };
    static const char *const dsi_paths[] = {
        "/sys/bus/platform/devices/soc:qcom,dsi-display-primary",
        "/sys/bus/platform/devices/soc:qcom,dsi-display-secondary",
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:dp-encoder",
        "/sys/bus/platform/devices/af54000.qcom,dp_display",
        "/sys/bus/platform/devices/ee00000:dp-encoder",
        "/sys/bus/platform/devices/ec00000:dp-encoder",
        "/sys/bus/platform/devices/ee00000.dc9x00",
        "/sys/bus/platform/devices/efd8000.dsi2host",
        "/sys/bus/platform/devices/dw-mipi-dsi2h",
        "/sys/bus/platform/devices/mipi-dsi2h",
        "/sys/bus/platform/devices/19440000.drmdsim",
        "/sys/bus/platform/devices/dphy_m4s4_dsim0@19460000",
    };
    static const char *const panel_paths[] = {
        "/sys/bus/platform/devices/google-mtea",
        "/sys/bus/platform/devices/gs-mtea",
        "/sys/bus/platform/devices/google,gs-mtea",
        "/sys/bus/platform/devices/panel-gs-s6e3hc4",
        "/sys/bus/platform/devices/panel-gs-bmea",
        "/sys/bus/mipi-dsi/devices/19440000.drmdsim.0",
    };
    static const char *const cdphy_paths[] = {
        "/sys/bus/platform/devices/efc0000.dw_mipi_cdphy",
        "/sys/bus/platform/devices/efe0000.dw_mipi_cdphy",
        "/sys/bus/platform/devices/dphy_m4s4_dsim0@19460000",
    };
    static const char *const dpu_block_paths[] = {
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:dpu_fe0@0",
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:dpu_fe1@40000",
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:dpu_be@80000",
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:dpu_wb@80000",
        "/sys/bus/platform/devices/19470000.drmdecon",
        "/sys/bus/platform/devices/19471000.drmdecon",
    };
    char dsub_driver_name[64] = "-";
    char dsi_driver_name[64] = "-";
    char panel_driver_name[64] = "-";
    char icc_gmc_driver_name[64] = "-";
    char icc_gsw_driver_name[64] = "-";
    char dc9_driver_name[64] = "-";
    char dsi2host_driver_name[64] = "-";
    char dp_driver_name[64] = "-";
    char dptx_driver_name[64] = "-";
    char usb_phy_driver_name[64] = "-";
    char nvmem_driver_name[64] = "-";
    char dsi0_connector_driver_name[64] = "-";
    char dsi1_connector_driver_name[64] = "-";
    char mipi_dsi_driver_name[64] = "-";
    char da9188_gpio_driver_name[64] = "-";
    char slg_i2c_driver_name[64] = "-";
    char slg_reg_driver_name[64] = "-";
    char slg_gpio_driver_name[64] = "-";
    char s2dos_driver_name[64] = "-";
    char mipi_dsi_modalias_sample[96] = "-";
    char mipi_dsi_compatible_sample[96] = "-";
    char mipi_dsi_name_sample[64] = "-";
    char mipi_dsi_override_sample[64] = "-";
    char slg_i2c_name_sample[64] = "-";
    char slg_i2c_modalias_sample[96] = "-";
    char slg_i2c_compatible_sample[96] = "-";
    char driver_name[64] = "-";
    char exact_driver_sample[96] = "-";
    char slg_driver_sample[96] = "-";
    char label[128];
    int driver_matches;
    int display_subsystem_exists;
    int display_subsystem_bound;
    int dsi_exists;
    int dsi_bound;
    int panel_exists;
    int panel_bound;
    int card0;
    int card0_dev;
    int deferred_display;
    int deferred_drm;
    int deferred_dp;
    int deferred_dsi;
    int deferred_panel;
    int deferred_ec;
    int icc_gmc_exists;
    int icc_gmc_bound;
    int icc_gsw_exists;
    int icc_gsw_bound;
    int dc9_exists;
    int dc9_bound;
    int dsi2host_exists;
    int dsi2host_bound;
    int dp_encoder_exists;
    int dp_encoder_bound;
    int mipi_dsi_exists;
    int mipi_dsi_bound;
    int da9188_gpio_exists;
    int da9188_gpio_bound;
    int slg_i2c_exists;
    int slg_i2c_bound;
    int slg_reg_exists;
    int slg_reg_bound;
    int slg_gpio_exists;
    int slg_gpio_bound;
    int s2dos_exists;
    int s2dos_bound;
    int slg_i2c_bind_result_sample = -2;
    int slg_i2c_bind_errno_sample = -1;
    int da9188_gpio_bind_result = -2;
    int da9188_gpio_bind_errno = -1;
    int dp_bind_result = -2;
    int dp_bind_errno = -1;
    int dptx_bind_result = -2;
    int dptx_bind_errno = -1;
    int dsi0_bind_result = -2;
    int dsi0_bind_errno = -1;
    int dsi1_bind_result = -2;
    int dsi1_bind_errno = -1;
    int vsdrm_bind_result = -2;
    int vsdrm_bind_errno = -1;
    int mipi_bind_result = -2;
    int mipi_bind_errno = -1;
    int cdphy_bound_count;
    int dpu_block_bound_count;
    int vsdp_driver_exists;
    int dptx_exists;
    int dptx_bound;
    int usb_phy_exists;
    int usb_phy_bound;
    int nvmem_exists;
    int nvmem_bound;
    int dsi0_connector_exists;
    int dsi0_connector_bound;
    int dsi1_connector_exists;
    int dsi1_connector_bound;
    int primary_panel_exists;
    int dsi0_panel_exists;

    snprintf(label, sizeof(label), "stage0_display_%s_drm_root", phase);
    log_path_state(label, "/sys/class/drm");
    snprintf(label, sizeof(label), "stage0_display_%s_card0", phase);
    log_path_state(label, "/sys/class/drm/card0");
    snprintf(label, sizeof(label), "stage0_display_%s_card0_link", phase);
    log_symlink_target(label, "/sys/class/drm/card0");
    snprintf(label, sizeof(label), "stage0_display_%s_dev_dri", phase);
    log_path_state(label, "/dev/dri");
    snprintf(label, sizeof(label), "stage0_display_%s_dev_card0", phase);
    log_path_state(label, "/dev/dri/card0");

    log_known_display_driver_paths(phase);
    log_known_mipi_dsi_driver_paths(phase);
    driver_matches = stage0_log_display_driver_matches(phase);
    log_display_exact_node(phase, "icc_gmc", "/sys/bus/platform/devices/icc_gmc");
    log_display_exact_node(phase, "icc_gsw", "/sys/bus/platform/devices/icc_gsw");
    log_display_exact_node(phase, "da9188_gpio", "/sys/bus/platform/devices/da9188-gpio");
    log_display_exact_node(phase, "slg_i2c", "/sys/bus/i2c/devices/7-0075");
    log_display_exact_node(phase, "slg_regulator",
        "/sys/bus/platform/devices/slg51002-regulator");
    log_display_exact_node(phase, "slg_gpio", "/sys/bus/platform/devices/slg51002_gpio");
    log_display_exact_node(phase, "s2dos", "/sys/bus/i2c/devices/14-0060");
    log_display_exact_node(phase, "dc9x00", "/sys/bus/platform/devices/ee00000.dc9x00");
    log_display_exact_node(phase, "dsi2host", "/sys/bus/platform/devices/efd8000.dsi2host");
    log_display_exact_node(phase, "dp_encoder",
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:dp-encoder");
    log_display_exact_node(phase, "dsi0_connector",
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:gs-dsi0-connector");
    log_display_exact_node(phase, "dsi1_connector",
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:gs-dsi1-connector");
    log_display_exact_node(phase, "mipi_dsi_child",
        "/sys/bus/mipi-dsi/devices/efd8000.dsi2host.0");
    log_display_exact_node(phase, "cdphy0", "/sys/bus/platform/devices/efc0000.dw_mipi_cdphy");
    log_display_exact_node(phase, "cdphy1", "/sys/bus/platform/devices/efe0000.dw_mipi_cdphy");
    log_display_exact_node(phase, "dpu_fe0",
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:dpu_fe0@0");
    log_display_exact_node(phase, "dpu_fe1",
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:dpu_fe1@40000");
    log_display_exact_node(phase, "dpu_be",
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:dpu_be@80000");
    log_display_exact_node(phase, "dpu_wb",
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:dpu_wb@80000");
    log_display_exact_node(phase, "dptx", "/sys/bus/platform/devices/c600000.dwc_dptx");
    log_display_exact_node(phase, "usb_phy", "/sys/bus/platform/devices/c410000.usb_phy");
    log_display_exact_node(phase, "nvmem", "/sys/bus/platform/devices/53d1000.nvmem");
    log_display_exact_node(phase, "qcom_mdss_mdp",
        "/sys/bus/platform/devices/ae00000.qcom,mdss_mdp");
    log_display_exact_node(phase, "qcom_dsi_primary",
        "/sys/bus/platform/devices/soc:qcom,dsi-display-primary");
    log_display_exact_node(phase, "qcom_dsi_secondary",
        "/sys/bus/platform/devices/soc:qcom,dsi-display-secondary");
    log_display_exact_node(phase, "qcom_smmu_sde_unsec",
        "/sys/bus/platform/devices/soc:qcom,smmu_sde_unsec_cb");
    log_display_exact_node(phase, "qcom_smmu_sde_sec",
        "/sys/bus/platform/devices/soc:qcom,smmu_sde_sec_cb");
    log_display_exact_node(phase, "qcom_wb",
        "/sys/bus/platform/devices/soc:qcom,wb-display@2");
    log_display_exact_node(phase, "qcom_dp_display",
        "/sys/bus/platform/devices/af54000.qcom,dp_display");
    log_display_exact_node(phase, "qcom_sde_cesta",
        "/sys/bus/platform/devices/af20000.qcom,sde_cesta");
    log_display_exact_node(phase, "qcom_disp_cc",
        "/sys/bus/platform/devices/af00000.clock-controller");
    run_stage0_stallion_supplier_diag(phase, tick);

#if EXPOSE_ENABLE_STAGE0_DISPLAY_SUPPLIER_BIND_DIAG
    stage0_try_display_supplier_bind(phase, tick);
#endif

    display_subsystem_exists = stage0_any_path_exists(display_subsystem_paths,
        ARRAY_LEN(display_subsystem_paths));
    display_subsystem_bound = stage0_any_driver_bound(display_subsystem_paths,
        ARRAY_LEN(display_subsystem_paths), dsub_driver_name, sizeof(dsub_driver_name));
    dsi_exists = stage0_any_path_exists(dsi_paths, ARRAY_LEN(dsi_paths));
    dsi_bound = stage0_any_driver_bound(dsi_paths, ARRAY_LEN(dsi_paths),
        dsi_driver_name, sizeof(dsi_driver_name));
    panel_exists = stage0_any_path_exists(panel_paths, ARRAY_LEN(panel_paths));
    panel_bound = stage0_any_driver_bound(panel_paths, ARRAY_LEN(panel_paths),
        panel_driver_name, sizeof(panel_driver_name));
    if (display_subsystem_bound) {
        (void)snprintf(driver_name, sizeof(driver_name), "%s", dsub_driver_name);
    } else if (dsi_bound) {
        (void)snprintf(driver_name, sizeof(driver_name), "%s", dsi_driver_name);
    } else if (panel_bound) {
        (void)snprintf(driver_name, sizeof(driver_name), "%s", panel_driver_name);
    }
    icc_gmc_exists = stage0_path_exists("/sys/bus/platform/devices/icc_gmc") ? 1 : 0;
    icc_gmc_bound = stage0_driver_bound_at_path("/sys/bus/platform/devices/icc_gmc",
        icc_gmc_driver_name, sizeof(icc_gmc_driver_name));
    icc_gsw_exists = stage0_path_exists("/sys/bus/platform/devices/icc_gsw") ? 1 : 0;
    icc_gsw_bound = stage0_driver_bound_at_path("/sys/bus/platform/devices/icc_gsw",
        icc_gsw_driver_name, sizeof(icc_gsw_driver_name));
    dc9_exists = stage0_path_exists("/sys/bus/platform/devices/ee00000.dc9x00") ? 1 : 0;
    dc9_bound = stage0_driver_bound_at_path("/sys/bus/platform/devices/ee00000.dc9x00",
        dc9_driver_name, sizeof(dc9_driver_name));
    dsi2host_exists = stage0_path_exists("/sys/bus/platform/devices/efd8000.dsi2host") ? 1 : 0;
    dsi2host_bound = stage0_driver_bound_at_path("/sys/bus/platform/devices/efd8000.dsi2host",
        dsi2host_driver_name, sizeof(dsi2host_driver_name));
    dp_encoder_exists = stage0_path_exists(
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:dp-encoder") ? 1 : 0;
    dp_encoder_bound = stage0_driver_bound_at_path(
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:dp-encoder",
        dp_driver_name, sizeof(dp_driver_name));
    vsdp_driver_exists = stage0_path_exists("/sys/bus/platform/drivers/vs_dp") ? 1 : 0;
    dptx_exists = stage0_path_exists("/sys/bus/platform/devices/c600000.dwc_dptx") ? 1 : 0;
    dptx_bound = stage0_driver_bound_at_path("/sys/bus/platform/devices/c600000.dwc_dptx",
        dptx_driver_name, sizeof(dptx_driver_name));
    usb_phy_exists = stage0_path_exists("/sys/bus/platform/devices/c410000.usb_phy") ? 1 : 0;
    usb_phy_bound = stage0_driver_bound_at_path("/sys/bus/platform/devices/c410000.usb_phy",
        usb_phy_driver_name, sizeof(usb_phy_driver_name));
    nvmem_exists = stage0_path_exists("/sys/bus/platform/devices/53d1000.nvmem") ? 1 : 0;
    nvmem_bound = stage0_driver_bound_at_path("/sys/bus/platform/devices/53d1000.nvmem",
        nvmem_driver_name, sizeof(nvmem_driver_name));
    dsi0_connector_exists = stage0_path_exists(
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:gs-dsi0-connector") ? 1 : 0;
    dsi0_connector_bound = stage0_driver_bound_at_path(
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:gs-dsi0-connector",
        dsi0_connector_driver_name, sizeof(dsi0_connector_driver_name));
    dsi1_connector_exists = stage0_path_exists(
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:gs-dsi1-connector") ? 1 : 0;
    dsi1_connector_bound = stage0_driver_bound_at_path(
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:gs-dsi1-connector",
        dsi1_connector_driver_name, sizeof(dsi1_connector_driver_name));
    primary_panel_exists = stage0_path_exists(
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:display-subsystem/primary-panel") ? 1 : 0;
    dsi0_panel_exists = stage0_path_exists(
        "/sys/bus/platform/devices/sswrp_dpu@ec00000:gs-dsi0-connector/panel") ? 1 : 0;
    mipi_dsi_exists = stage0_path_exists("/sys/bus/mipi-dsi/devices/efd8000.dsi2host.0") ? 1 : 0;
    mipi_dsi_bound = stage0_driver_bound_at_path(
        "/sys/bus/mipi-dsi/devices/efd8000.dsi2host.0",
        mipi_dsi_driver_name, sizeof(mipi_dsi_driver_name));
    da9188_gpio_exists = stage0_path_exists("/sys/bus/platform/devices/da9188-gpio") ? 1 : 0;
    da9188_gpio_bound = stage0_driver_bound_at_path(
        "/sys/bus/platform/devices/da9188-gpio",
        da9188_gpio_driver_name, sizeof(da9188_gpio_driver_name));
    slg_i2c_exists = stage0_path_exists("/sys/bus/i2c/devices/7-0075") ? 1 : 0;
    slg_i2c_bound = stage0_driver_bound_at_path("/sys/bus/i2c/devices/7-0075",
        slg_i2c_driver_name, sizeof(slg_i2c_driver_name));
    slg_reg_exists = stage0_path_exists(
        "/sys/bus/platform/devices/slg51002-regulator") ? 1 : 0;
    slg_reg_bound = stage0_driver_bound_at_path(
        "/sys/bus/platform/devices/slg51002-regulator",
        slg_reg_driver_name, sizeof(slg_reg_driver_name));
    slg_gpio_exists = stage0_path_exists("/sys/bus/platform/devices/slg51002_gpio") ? 1 : 0;
    slg_gpio_bound = stage0_driver_bound_at_path(
        "/sys/bus/platform/devices/slg51002_gpio",
        slg_gpio_driver_name, sizeof(slg_gpio_driver_name));
    s2dos_exists = stage0_path_exists("/sys/bus/i2c/devices/14-0060") ? 1 : 0;
    s2dos_bound = stage0_driver_bound_at_path("/sys/bus/i2c/devices/14-0060",
        s2dos_driver_name, sizeof(s2dos_driver_name));
    cdphy_bound_count = stage0_bound_path_count(cdphy_paths, ARRAY_LEN(cdphy_paths));
    dpu_block_bound_count = stage0_bound_path_count(dpu_block_paths,
        ARRAY_LEN(dpu_block_paths));
    (void)snprintf(exact_driver_sample, sizeof(exact_driver_sample),
        "g=%s,s=%s,c=%s,h=%s,p=%s,m=%s,x=%d,y=%d",
        icc_gmc_driver_name, icc_gsw_driver_name, dc9_driver_name,
        dsi2host_driver_name, dp_driver_name, mipi_dsi_driver_name,
        cdphy_bound_count, dpu_block_bound_count);
    stage0_sanitize_prop_sample(exact_driver_sample);
    (void)snprintf(slg_driver_sample, sizeof(slg_driver_sample),
        "d=%s,i=%s,r=%s,g=%s,s=%s",
        da9188_gpio_driver_name, slg_i2c_driver_name, slg_reg_driver_name, slg_gpio_driver_name,
        s2dos_driver_name);
    stage0_sanitize_prop_sample(slg_driver_sample);
    stage0_read_sysfs_prop_sample(
        "/sys/bus/mipi-dsi/devices/efd8000.dsi2host.0/modalias",
        mipi_dsi_modalias_sample, sizeof(mipi_dsi_modalias_sample));
    stage0_read_sysfs_prop_sample(
        "/sys/bus/mipi-dsi/devices/efd8000.dsi2host.0/of_node/compatible",
        mipi_dsi_compatible_sample, sizeof(mipi_dsi_compatible_sample));
    stage0_read_sysfs_prop_sample(
        "/sys/bus/mipi-dsi/devices/efd8000.dsi2host.0/name",
        mipi_dsi_name_sample, sizeof(mipi_dsi_name_sample));
    stage0_read_sysfs_prop_sample(
        "/sys/bus/mipi-dsi/devices/efd8000.dsi2host.0/driver_override",
        mipi_dsi_override_sample, sizeof(mipi_dsi_override_sample));
    stage0_read_sysfs_prop_sample("/sys/bus/i2c/devices/7-0075/name",
        slg_i2c_name_sample, sizeof(slg_i2c_name_sample));
    stage0_read_sysfs_prop_sample("/sys/bus/i2c/devices/7-0075/modalias",
        slg_i2c_modalias_sample, sizeof(slg_i2c_modalias_sample));
    stage0_read_sysfs_prop_sample("/sys/bus/i2c/devices/7-0075/of_node/compatible",
        slg_i2c_compatible_sample, sizeof(slg_i2c_compatible_sample));

    stage0_mount_ufs_debugfs_once();
    log_file_prefix("stage0_display_devices_deferred", "/sys/kernel/debug/devices_deferred", 256);
    stage0_log_file_chunks("stage0_display_devices_deferred_chunks",
        "/sys/kernel/debug/devices_deferred", 2048, 180);
    deferred_display = stage0_file_contains_text("/sys/kernel/debug/devices_deferred",
        "display", 4096);
    deferred_drm = stage0_file_contains_text("/sys/kernel/debug/devices_deferred",
        "drm", 4096);
    deferred_dp = stage0_file_contains_text("/sys/kernel/debug/devices_deferred",
        "dp-encoder", 4096);
    deferred_dsi = stage0_file_contains_text("/sys/kernel/debug/devices_deferred",
        "dsi", 4096);
    deferred_panel = stage0_file_contains_text("/sys/kernel/debug/devices_deferred",
        "panel", 4096);
    deferred_ec = stage0_file_contains_text("/sys/kernel/debug/devices_deferred",
        "ec00000", 4096);
    card0 = stage0_path_exists("/sys/class/drm/card0") ? 1 : 0;
    card0_dev = stage0_path_exists("/dev/dri/card0") ? 1 : 0;

#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
    slg_i2c_bind_result_sample = stage0_marker_display_slg_i2c_bind_result;
    slg_i2c_bind_errno_sample = stage0_marker_display_slg_i2c_bind_errno;
    da9188_gpio_bind_result = stage0_marker_display_da9188_gpio_bind_result;
    da9188_gpio_bind_errno = stage0_marker_display_da9188_gpio_bind_errno;
    dp_bind_result = stage0_marker_display_dp_bind_result;
    dp_bind_errno = stage0_marker_display_dp_bind_errno;
    dptx_bind_result = stage0_marker_display_dptx_bind_result;
    dptx_bind_errno = stage0_marker_display_dptx_bind_errno;
    dsi0_bind_result = stage0_marker_display_dsi0_bind_result;
    dsi0_bind_errno = stage0_marker_display_dsi0_bind_errno;
    dsi1_bind_result = stage0_marker_display_dsi1_bind_result;
    dsi1_bind_errno = stage0_marker_display_dsi1_bind_errno;
    vsdrm_bind_result = stage0_marker_display_vsdrm_bind_result;
    vsdrm_bind_errno = stage0_marker_display_vsdrm_bind_errno;
    mipi_bind_result = stage0_marker_display_mipi_bind_result;
    mipi_bind_errno = stage0_marker_display_mipi_bind_errno;
    stage0_marker_display_diag_ran = 1;
    stage0_marker_display_card0 = card0;
    stage0_marker_display_card0_dev = card0_dev;
    stage0_marker_display_driver_registered = driver_matches > 0 ? 1 : 0;
    stage0_marker_display_subsystem_exists = display_subsystem_exists;
    stage0_marker_display_subsystem_bound = display_subsystem_bound;
    stage0_marker_display_dsi_exists = dsi_exists;
    stage0_marker_display_dsi_bound = dsi_bound;
    stage0_marker_display_panel_exists = panel_exists;
    stage0_marker_display_panel_bound = panel_bound;
    stage0_marker_display_deferred_display = deferred_display;
    stage0_marker_display_deferred_drm = deferred_drm;
    stage0_marker_display_deferred_dp = deferred_dp;
    stage0_marker_display_deferred_dsi = deferred_dsi;
    stage0_marker_display_deferred_panel = deferred_panel;
    stage0_marker_display_deferred_ec = deferred_ec;
    stage0_marker_display_icc_gmc_exists = icc_gmc_exists;
    stage0_marker_display_icc_gmc_bound = icc_gmc_bound;
    stage0_marker_display_icc_gsw_exists = icc_gsw_exists;
    stage0_marker_display_icc_gsw_bound = icc_gsw_bound;
    stage0_marker_display_dc9_exists = dc9_exists;
    stage0_marker_display_dc9_bound = dc9_bound;
    stage0_marker_display_dsi2host_exists = dsi2host_exists;
    stage0_marker_display_dsi2host_bound = dsi2host_bound;
    stage0_marker_display_dp_encoder_exists = dp_encoder_exists;
    stage0_marker_display_dp_encoder_bound = dp_encoder_bound;
    stage0_marker_display_vsdp_driver_exists = vsdp_driver_exists;
    stage0_marker_display_dptx_exists = dptx_exists;
    stage0_marker_display_dptx_bound = dptx_bound;
    stage0_marker_display_usb_phy_exists = usb_phy_exists;
    stage0_marker_display_usb_phy_bound = usb_phy_bound;
    stage0_marker_display_nvmem_exists = nvmem_exists;
    stage0_marker_display_nvmem_bound = nvmem_bound;
    stage0_marker_display_dsi0_connector_exists = dsi0_connector_exists;
    stage0_marker_display_dsi0_connector_bound = dsi0_connector_bound;
    stage0_marker_display_dsi1_connector_exists = dsi1_connector_exists;
    stage0_marker_display_dsi1_connector_bound = dsi1_connector_bound;
    stage0_marker_display_primary_panel = primary_panel_exists;
    stage0_marker_display_dsi0_panel = dsi0_panel_exists;
    stage0_marker_display_mipi_dsi_exists = mipi_dsi_exists;
    stage0_marker_display_mipi_dsi_bound = mipi_dsi_bound;
    stage0_marker_display_da9188_gpio_exists = da9188_gpio_exists;
    stage0_marker_display_da9188_gpio_bound = da9188_gpio_bound;
    stage0_marker_display_slg_i2c_exists = slg_i2c_exists;
    stage0_marker_display_slg_i2c_bound = slg_i2c_bound;
    stage0_marker_display_slg_reg_exists = slg_reg_exists;
    stage0_marker_display_slg_reg_bound = slg_reg_bound;
    stage0_marker_display_slg_gpio_exists = slg_gpio_exists;
    stage0_marker_display_slg_gpio_bound = slg_gpio_bound;
    stage0_marker_display_s2dos_exists = s2dos_exists;
    stage0_marker_display_s2dos_bound = s2dos_bound;
    stage0_marker_display_cdphy_bound_count = cdphy_bound_count;
    stage0_marker_display_dpu_block_bound_count = dpu_block_bound_count;
    stage0_read_display_deferred_sample(stage0_marker_display_deferred_sample,
        sizeof(stage0_marker_display_deferred_sample));
    stage0_read_display_kmsg_sample(stage0_marker_display_kmsg_sample,
        sizeof(stage0_marker_display_kmsg_sample));
    (void)snprintf(stage0_marker_display_driver_sample,
        sizeof(stage0_marker_display_driver_sample), "%s", driver_name);
    (void)snprintf(stage0_marker_display_exact_sample,
        sizeof(stage0_marker_display_exact_sample), "%s", exact_driver_sample);
    (void)snprintf(stage0_marker_display_mipi_dsi_driver_sample,
        sizeof(stage0_marker_display_mipi_dsi_driver_sample), "%s", mipi_dsi_driver_name);
    (void)snprintf(stage0_marker_display_mipi_dsi_modalias_sample,
        sizeof(stage0_marker_display_mipi_dsi_modalias_sample), "%s",
        mipi_dsi_modalias_sample);
    (void)snprintf(stage0_marker_display_mipi_dsi_compatible_sample,
        sizeof(stage0_marker_display_mipi_dsi_compatible_sample), "%s",
        mipi_dsi_compatible_sample);
    (void)snprintf(stage0_marker_display_mipi_dsi_name_sample,
        sizeof(stage0_marker_display_mipi_dsi_name_sample), "%s", mipi_dsi_name_sample);
    (void)snprintf(stage0_marker_display_mipi_dsi_override_sample,
        sizeof(stage0_marker_display_mipi_dsi_override_sample), "%s",
        mipi_dsi_override_sample);
    (void)snprintf(stage0_marker_display_slg_i2c_name_sample,
        sizeof(stage0_marker_display_slg_i2c_name_sample), "%s", slg_i2c_name_sample);
    (void)snprintf(stage0_marker_display_slg_i2c_modalias_sample,
        sizeof(stage0_marker_display_slg_i2c_modalias_sample), "%s",
        slg_i2c_modalias_sample);
    (void)snprintf(stage0_marker_display_slg_i2c_compatible_sample,
        sizeof(stage0_marker_display_slg_i2c_compatible_sample), "%s",
        slg_i2c_compatible_sample);
    (void)snprintf(stage0_marker_display_slg_sample,
        sizeof(stage0_marker_display_slg_sample), "%s", slg_driver_sample);
#endif

    kmsgf("event=stage0_display_driver_diag phase=%s tick=%d card0=%d card0_dev=%d driver_matches=%d dsub=%d/%d dsi=%d/%d panel=%d/%d icc_gmc=%d/%d icc_gsw=%d/%d da9gpio=%d/%d da9bind=%d/%d slg=%d/%d slgreg=%d/%d slggpio=%d/%d s2dos=%d/%d dc9=%d/%d dsi2host=%d/%d dpenc=%d/%d vsdp=%d dpbind=%d/%d dptx=%d/%d dptxbind=%d/%d usbphy=%d/%d nvmem=%d/%d conn0=%d/%d conn1=%d/%d ppanel=%d c0panel=%d c0bind=%d/%d c1bind=%d/%d vdrmbind=%d/%d mpbind=%d/%d mdsi=%d/%d mdalias=%s mdcomp=%s mdname=%s mdover=%s slgname=%s slgalias=%s slgcomp=%s slgbind=%d/%d cdphy=%d dpub=%d def_display=%d def_drm=%d def_dp=%d def_dsi=%d def_panel=%d def_ec=%d driver=%s exact=%s slgsample=%s",
        phase, tick, card0, card0_dev, driver_matches, display_subsystem_exists,
        display_subsystem_bound, dsi_exists, dsi_bound, panel_exists, panel_bound,
        icc_gmc_exists, icc_gmc_bound, icc_gsw_exists, icc_gsw_bound,
        da9188_gpio_exists, da9188_gpio_bound, da9188_gpio_bind_result,
        da9188_gpio_bind_errno,
        slg_i2c_exists, slg_i2c_bound, slg_reg_exists, slg_reg_bound,
        slg_gpio_exists, slg_gpio_bound, s2dos_exists, s2dos_bound,
        dc9_exists, dc9_bound, dsi2host_exists, dsi2host_bound,
        dp_encoder_exists, dp_encoder_bound, vsdp_driver_exists, dp_bind_result,
        dp_bind_errno, dptx_exists, dptx_bound, dptx_bind_result,
        dptx_bind_errno, usb_phy_exists, usb_phy_bound,
        nvmem_exists, nvmem_bound,
        dsi0_connector_exists, dsi0_connector_bound,
        dsi1_connector_exists, dsi1_connector_bound,
        primary_panel_exists, dsi0_panel_exists,
        dsi0_bind_result, dsi0_bind_errno,
        dsi1_bind_result, dsi1_bind_errno,
        vsdrm_bind_result, vsdrm_bind_errno,
        mipi_bind_result, mipi_bind_errno,
        mipi_dsi_exists, mipi_dsi_bound,
        mipi_dsi_modalias_sample, mipi_dsi_compatible_sample, mipi_dsi_name_sample,
        mipi_dsi_override_sample,
        slg_i2c_name_sample, slg_i2c_modalias_sample, slg_i2c_compatible_sample,
        slg_i2c_bind_result_sample, slg_i2c_bind_errno_sample,
        cdphy_bound_count, dpu_block_bound_count, deferred_display, deferred_drm,
        deferred_dp, deferred_dsi, deferred_panel, deferred_ec, driver_name,
        exact_driver_sample, slg_driver_sample);
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE && \
        (EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER)
    pmsg_markerf("event=stage0_display_driver_diag card0=%d dev=%d dsub=%d/%d d2h=%d/%d dp=%d/%d vsdp=%d dpbind=%d/%d dptx=%d/%d dptxbind=%d/%d usbphy=%d/%d nvmem=%d/%d c0=%d/%d c1=%d/%d pp=%d c0p=%d mp=%d/%d mdsi=%d/%d cdphy=%d dpub=%d defdp=%d sample=%s",
        card0, card0_dev, display_subsystem_exists, display_subsystem_bound,
        dsi2host_exists, dsi2host_bound,
        dp_encoder_exists, dp_encoder_bound, vsdp_driver_exists,
        stage0_marker_display_dp_bind_result, stage0_marker_display_dp_bind_errno,
        dptx_exists, dptx_bound, stage0_marker_display_dptx_bind_result,
        stage0_marker_display_dptx_bind_errno, usb_phy_exists, usb_phy_bound,
        nvmem_exists, nvmem_bound,
        dsi0_connector_exists, dsi0_connector_bound,
        dsi1_connector_exists, dsi1_connector_bound,
        primary_panel_exists, dsi0_panel_exists,
        stage0_marker_display_mipi_bind_result, stage0_marker_display_mipi_bind_errno,
        mipi_dsi_exists, mipi_dsi_bound,
        cdphy_bound_count, dpu_block_bound_count, deferred_dp,
        stage0_marker_display_deferred_sample);
#endif
}
#endif
#endif

#if EXPOSE_ENABLE_STAGE0_USB_DRIVER_DIAG
static void log_file_chunks(const char *label, const char *path, size_t max_bytes, size_t chunk_bytes) {
    char buffer[181];
    int fd;
    size_t offset = 0;

    if (chunk_bytes == 0 || chunk_bytes >= sizeof(buffer)) {
        chunk_bytes = sizeof(buffer) - 1;
    }

    fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        kmsgf("event=file_chunk_open_failed label=%s path=%s errno=%d", label, path, errno);
        return;
    }

    while (offset < max_bytes) {
        ssize_t read_len = pread(fd, buffer, chunk_bytes, (off_t)offset);

        if (read_len < 0) {
            kmsgf("event=file_chunk_read_failed label=%s path=%s offset=%zu errno=%d",
                label, path, offset, errno);
            break;
        }
        if (read_len == 0) {
            if (offset == 0) {
                kmsgf("event=file_chunk label=%s path=%s offset=0 bytes=0 data=", label, path);
            }
            break;
        }

        sanitize_text(buffer, read_len);
        kmsgf("event=file_chunk label=%s path=%s offset=%zu bytes=%zd data=%s",
            label, path, offset, read_len, buffer);

        offset += (size_t)read_len;
        if (read_len < (ssize_t)chunk_bytes) {
            break;
        }
    }

    (void)close(fd);
}

static void log_device_link_detail(const char *label, const char *path, const char *name, int index) {
    char entry_path[320];
    char child_path[384];
    char detail_label[160];
    int written;

    written = snprintf(entry_path, sizeof(entry_path), "%s/%s", path, name);
    if (written < 0 || written >= (int)sizeof(entry_path)) {
        kmsgf("event=poll_dir_link_sample_skipped label=%s path=%s index=%d name=%s reason=path_too_long",
            label, path, index, name);
        return;
    }

    kmsgf("event=poll_dir_link_sample label=%s path=%s index=%d name=%s",
        label, path, index, name);

    snprintf(detail_label, sizeof(detail_label), "%s_%02d_path", label, index);
    log_path_state(detail_label, entry_path);
    snprintf(detail_label, sizeof(detail_label), "%s_%02d_link", label, index);
    log_symlink_target(detail_label, entry_path);

    written = snprintf(child_path, sizeof(child_path), "%s/driver", entry_path);
    if (written >= 0 && written < (int)sizeof(child_path)) {
        snprintf(detail_label, sizeof(detail_label), "%s_%02d_driver", label, index);
        log_symlink_target(detail_label, child_path);
    }

    written = snprintf(child_path, sizeof(child_path), "%s/modalias", entry_path);
    if (written >= 0 && written < (int)sizeof(child_path)) {
        snprintf(detail_label, sizeof(detail_label), "%s_%02d_modalias", label, index);
        log_file_prefix(detail_label, child_path, 96);
    }

    written = snprintf(child_path, sizeof(child_path), "%s/of_node/compatible", entry_path);
    if (written >= 0 && written < (int)sizeof(child_path)) {
        snprintf(detail_label, sizeof(detail_label), "%s_%02d_compatible", label, index);
        log_file_prefix(detail_label, child_path, 128);
    }

    written = snprintf(child_path, sizeof(child_path), "%s/of_node/status", entry_path);
    if (written >= 0 && written < (int)sizeof(child_path)) {
        snprintf(detail_label, sizeof(detail_label), "%s_%02d_status", label, index);
        log_file_prefix(detail_label, child_path, 64);
    }
}

static int count_dir_entries_with_prefix(const char *label, const char *path, const char *prefix, int sample_limit) {
    DIR *dir;
    struct dirent *entry;
    int count = 0;
    int samples = 0;
    size_t prefix_len = strlen(prefix);

    dir = opendir(path);
    if (dir == 0) {
        kmsgf("event=poll_dir_open_failed label=%s path=%s errno=%d", label, path, errno);
        return -1;
    }

    while ((entry = readdir(dir)) != 0) {
        if (strncmp(entry->d_name, prefix, prefix_len) != 0) {
            continue;
        }
        if (samples < sample_limit) {
            kmsgf("event=poll_dir_sample label=%s path=%s name=%s", label, path, entry->d_name);
            log_device_link_detail(label, path, entry->d_name, samples);
            samples++;
        }
        count++;
    }

    (void)closedir(dir);
    kmsgf("event=poll_dir_prefix_count label=%s path=%s prefix=%s count=%d samples=%d",
        label, path, prefix, count, samples);
    return count;
}

static void log_platform_device_dependency(const char *phase, int index, const char *name) {
    char label[160];
    char path[320];
    int written;

    kmsgf("event=stage0_usb_dependency phase=%s index=%d name=%s", phase, index, name);

    written = snprintf(path, sizeof(path), "/sys/bus/platform/devices/%s", name);
    if (written < 0 || written >= (int)sizeof(path)) {
        kmsgf("event=stage0_usb_dependency_skipped phase=%s index=%d name=%s reason=path_too_long",
            phase, index, name);
        return;
    }

    snprintf(label, sizeof(label), "stage0_usb_dep_%s_%02d_device", phase, index);
    log_path_state(label, path);
    snprintf(label, sizeof(label), "stage0_usb_dep_%s_%02d_link", phase, index);
    log_symlink_target(label, path);

    written = snprintf(path, sizeof(path), "/sys/bus/platform/devices/%s/driver", name);
    if (written >= 0 && written < (int)sizeof(path)) {
        snprintf(label, sizeof(label), "stage0_usb_dep_%s_%02d_driver", phase, index);
        log_symlink_target(label, path);
    }

    written = snprintf(path, sizeof(path), "/sys/bus/platform/devices/%s/modalias", name);
    if (written >= 0 && written < (int)sizeof(path)) {
        snprintf(label, sizeof(label), "stage0_usb_dep_%s_%02d_modalias", phase, index);
        log_file_prefix(label, path, 96);
    }

    written = snprintf(path, sizeof(path), "/sys/bus/platform/devices/%s/of_node/compatible", name);
    if (written >= 0 && written < (int)sizeof(path)) {
        snprintf(label, sizeof(label), "stage0_usb_dep_%s_%02d_compatible", phase, index);
        log_file_prefix(label, path, 128);
    }

    written = snprintf(path, sizeof(path), "/sys/bus/platform/devices/%s/of_node/status", name);
    if (written >= 0 && written < (int)sizeof(path)) {
        snprintf(label, sizeof(label), "stage0_usb_dep_%s_%02d_status", phase, index);
        log_file_prefix(label, path, 64);
    }
}

static void log_usb_platform_dependency_set(const char *phase) {
    static const char *const dependencies[] = {
        "88e0000.qcom,msm-eud",
        "139004.qcom,gdsc",
        "24100000.interconnect",
        "regulator.57",
        "1.gpio-regulator",
        "soc:qcom,pmic_glink",
        "100000.clock-controller",
        "f000000.pinctrl",
        "15000000.apps-smmu",
    };
    size_t i;

    for (i = 0; i < ARRAY_LEN(dependencies); i++) {
        log_platform_device_dependency(phase, (int)i, dependencies[i]);
    }
}
#endif

#if EXPOSE_ENABLE_STAGE0_USB_CONTROL
// @ref LLP 0114#m10-same-boot-usb-control-surface - USB gadget bind is gated behind an explicit no-handoff build flag
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
#define STAGE0_USB_PMSG_MARKER(...) pmsg_markerf(__VA_ARGS__)
#else
#define STAGE0_USB_PMSG_MARKER(...) do { } while (0)
#endif

static int stage0_mkdir_logged(const char *path, mode_t mode) {
    if (mkdir(path, mode) == 0) {
        kmsgf("event=stage0_usb_mkdir path=%s result=ok", path);
        return 0;
    }

    if (errno == EEXIST) {
        kmsgf("event=stage0_usb_mkdir path=%s result=exists", path);
        return 0;
    }

    kmsgf("event=stage0_usb_mkdir_failed path=%s errno=%d", path, errno);
    return -1;
}

static int stage0_first_dir_entry(const char *path, char *name, size_t name_size) {
    DIR *dir;
    struct dirent *entry;

    dir = opendir(path);
    if (dir == 0) {
        kmsgf("event=stage0_usb_first_entry_failed path=%s errno=%d", path, errno);
        return -1;
    }

    while ((entry = readdir(dir)) != 0) {
        size_t length;

        if (strcmp(entry->d_name, ".") == 0 || strcmp(entry->d_name, "..") == 0) {
            continue;
        }

        length = strlen(entry->d_name);
        if (length >= name_size) {
            length = name_size - 1;
        }
        memcpy(name, entry->d_name, length);
        name[length] = '\0';
        (void)closedir(dir);
        return 0;
    }

    (void)closedir(dir);
    return -1;
}

static int stage0_usb_control_bound = 0;
static int stage0_usb_control_attempted = 0;
static int stage0_usb_configfs_mounted = 0;

#if EXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS
struct stage0_pre_keyboard_status {
    int captured;
    int tick;
    int drm_count;
    int graphics_count;
    int dri_count;
    int usb_role_count;
    int udc_count;
    int fb0_sysfs;
    int fb0_dev;
    int drm_card0_sysfs;
    int drm_card0_dev;
    int tty0_sysfs;
    int tty0_dev;
    int tty1_sysfs;
    int tty1_dev;
    int ttygs0_sysfs;
    int ttygs0_dev;
    int ssusb_role_path;
    int ssusb_role_file;
    int dwc3_role_path;
    int dwc3_role_file;
    int usb_control_attempted;
    int usb_control_bound;
    int usb_configfs_mounted;
    char drm_sample[32];
    char graphics_sample[24];
    char dri_sample[24];
};

static struct stage0_pre_keyboard_status stage0_pre_keyboard_status;

static const char *stage0_pre_keyboard_mode(void) {
#if EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF
    return "poll_no_handoff";
#elif EXPOSE_ENABLE_STAGE0_POLL_HANDOFF
    return "poll_handoff";
#elif EXPOSE_ENABLE_STAGE0_DWELL
    return "dwell";
#elif EXPOSE_ENABLE_STAGE0_DWELL_HANDOFF
    return "dwell_handoff";
#else
    return "none";
#endif
}

static int stage0_path_exists_quiet(const char *path) {
    struct stat st;

    return stat(path, &st) == 0 ? 1 : 0;
}

static void stage0_copy_dir_sample(char *buffer, size_t buffer_size, const char *path, int max_entries) {
    DIR *dir;
    struct dirent *entry;
    size_t used = 0;
    int count = 0;

    if (buffer_size == 0) {
        return;
    }
    buffer[0] = '\0';

    dir = opendir(path);
    if (dir == 0) {
        snprintf(buffer, buffer_size, "err%d", errno);
        buffer[buffer_size - 1] = '\0';
        return;
    }

    while ((entry = readdir(dir)) != 0 && count < max_entries) {
        size_t i;

        if (strcmp(entry->d_name, ".") == 0 || strcmp(entry->d_name, "..") == 0) {
            continue;
        }

        if (count > 0 && used + 1 < buffer_size) {
            buffer[used++] = ',';
            buffer[used] = '\0';
        }

        for (i = 0; entry->d_name[i] != '\0' && used + 1 < buffer_size; i++) {
            unsigned char value = (unsigned char)entry->d_name[i];
            if (value < 0x20 || value >= 0x7f || value == ',') {
                value = '.';
            }
            buffer[used++] = (char)value;
            buffer[used] = '\0';
        }
        count++;
    }

    (void)closedir(dir);
    if (count == 0) {
        snprintf(buffer, buffer_size, "-");
    }
    buffer[buffer_size - 1] = '\0';
}

static int stage0_create_probe_char_node_from_sysfs(
    const char *label,
    const char *dev_path,
    const char *node_path,
    mode_t mode) {
    char dev_text[64];
    unsigned int major;
    unsigned int minor;

    if (read_small_file(dev_path, dev_text, sizeof(dev_text)) != 0 ||
            parse_major_minor(dev_text, &major, &minor) != 0) {
        kmsgf("event=stage0_probe_char_dev_failed label=%s path=%s errno=%d",
            label, dev_path, errno);
        return -1;
    }

    if (mknod(node_path, S_IFCHR | mode, makedev(major, minor)) == 0) {
        kmsgf("event=stage0_probe_char_node label=%s path=%s major=%u minor=%u result=ok",
            label, node_path, major, minor);
        return 0;
    }

    if (errno == EEXIST) {
        kmsgf("event=stage0_probe_char_node label=%s path=%s major=%u minor=%u result=exists",
            label, node_path, major, minor);
        return 0;
    }

    kmsgf("event=stage0_probe_char_node_failed label=%s path=%s major=%u minor=%u errno=%d",
        label, node_path, major, minor, errno);
    return -1;
}

static void stage0_log_drm_entry_detail(const char *name, int index) {
    char path[320];
    char label[128];
    int written;

    written = snprintf(path, sizeof(path), "/sys/class/drm/%s", name);
    if (written < 0 || written >= (int)sizeof(path)) {
        kmsgf("event=stage0_pre_keyboard_drm_detail_skipped index=%d name=%s reason=path_too_long",
            index, name);
        return;
    }

    snprintf(label, sizeof(label), "stage0_prekbd_drm_%02d_path", index);
    log_path_state(label, path);
    snprintf(label, sizeof(label), "stage0_prekbd_drm_%02d_link", index);
    log_symlink_target(label, path);

    written = snprintf(path, sizeof(path), "/sys/class/drm/%s/dev", name);
    if (written >= 0 && written < (int)sizeof(path)) {
        snprintf(label, sizeof(label), "stage0_prekbd_drm_%02d_dev", index);
        log_file_prefix(label, path, 64);
    }

    written = snprintf(path, sizeof(path), "/sys/class/drm/%s/status", name);
    if (written >= 0 && written < (int)sizeof(path)) {
        snprintf(label, sizeof(label), "stage0_prekbd_drm_%02d_status", index);
        log_file_prefix(label, path, 64);
    }

    written = snprintf(path, sizeof(path), "/sys/class/drm/%s/enabled", name);
    if (written >= 0 && written < (int)sizeof(path)) {
        snprintf(label, sizeof(label), "stage0_prekbd_drm_%02d_enabled", index);
        log_file_prefix(label, path, 64);
    }

    written = snprintf(path, sizeof(path), "/sys/class/drm/%s/modes", name);
    if (written >= 0 && written < (int)sizeof(path)) {
        snprintf(label, sizeof(label), "stage0_prekbd_drm_%02d_modes", index);
        log_file_prefix(label, path, 192);
    }

    written = snprintf(path, sizeof(path), "/sys/class/drm/%s/device/driver", name);
    if (written >= 0 && written < (int)sizeof(path)) {
        snprintf(label, sizeof(label), "stage0_prekbd_drm_%02d_driver", index);
        log_symlink_target(label, path);
    }
}

static void stage0_log_drm_entry_details(int sample_limit) {
    DIR *dir;
    struct dirent *entry;
    int samples = 0;

    dir = opendir("/sys/class/drm");
    if (dir == 0) {
        kmsgf("event=stage0_pre_keyboard_drm_detail_open_failed path=/sys/class/drm errno=%d",
            errno);
        return;
    }

    while ((entry = readdir(dir)) != 0 && samples < sample_limit) {
        if (strcmp(entry->d_name, ".") == 0 || strcmp(entry->d_name, "..") == 0) {
            continue;
        }
        stage0_log_drm_entry_detail(entry->d_name, samples);
        samples++;
    }

    (void)closedir(dir);
    kmsgf("event=stage0_pre_keyboard_drm_detail_done samples=%d", samples);
}

// @ref LLP 0120#d1-display-path-decision-all-active-lanes - D1b needs phone-side display/tty evidence, not stock inference
static void stage0_capture_pre_keyboard_status(const char *reason, int tick) {
    struct stage0_pre_keyboard_status *status = &stage0_pre_keyboard_status;

    (void)mkdir("/dev/dri", 0755);
    (void)stage0_create_probe_char_node_from_sysfs(
        "fb0", "/sys/class/graphics/fb0/dev", "/dev/fb0", 0600);
    (void)stage0_create_probe_char_node_from_sysfs(
        "drm_card0", "/sys/class/drm/card0/dev", "/dev/dri/card0", 0600);
    (void)stage0_create_probe_char_node_from_sysfs(
        "tty0", "/sys/class/tty/tty0/dev", "/dev/tty0", 0600);
    (void)stage0_create_probe_char_node_from_sysfs(
        "tty1", "/sys/class/tty/tty1/dev", "/dev/tty1", 0600);

    status->captured = 1;
    status->tick = tick;
    status->drm_count = count_dir_entries("stage0_prekbd_drm", "/sys/class/drm", 16);
    status->graphics_count = count_dir_entries("stage0_prekbd_graphics", "/sys/class/graphics", 16);
    status->dri_count = count_dir_entries("stage0_prekbd_dev_dri", "/dev/dri", 8);
    status->usb_role_count = count_dir_entries("stage0_prekbd_usb_role", "/sys/class/usb_role", 8);
    status->udc_count = count_dir_entries("stage0_prekbd_udc", "/sys/class/udc", 8);
    status->fb0_sysfs = stage0_path_exists_quiet("/sys/class/graphics/fb0");
    status->fb0_dev = stage0_path_exists_quiet("/dev/fb0");
    status->drm_card0_sysfs = stage0_path_exists_quiet("/sys/class/drm/card0");
    status->drm_card0_dev = stage0_path_exists_quiet("/dev/dri/card0");
    status->tty0_sysfs = stage0_path_exists_quiet("/sys/class/tty/tty0");
    status->tty0_dev = stage0_path_exists_quiet("/dev/tty0");
    status->tty1_sysfs = stage0_path_exists_quiet("/sys/class/tty/tty1");
    status->tty1_dev = stage0_path_exists_quiet("/dev/tty1");
    status->ttygs0_sysfs = stage0_path_exists_quiet("/sys/class/tty/ttyGS0");
    status->ttygs0_dev = stage0_path_exists_quiet("/dev/ttyGS0");
    status->ssusb_role_path = stage0_path_exists_quiet("/sys/class/usb_role/a600000.ssusb-role-switch");
    status->ssusb_role_file = stage0_path_exists_quiet("/sys/class/usb_role/a600000.ssusb-role-switch/role");
    status->dwc3_role_path = stage0_path_exists_quiet("/sys/class/usb_role/a600000.dwc3-role-switch");
    status->dwc3_role_file = stage0_path_exists_quiet("/sys/class/usb_role/a600000.dwc3-role-switch/role");
    status->usb_control_attempted = stage0_usb_control_attempted;
    status->usb_control_bound = stage0_usb_control_bound;
    status->usb_configfs_mounted = stage0_usb_configfs_mounted;
    stage0_copy_dir_sample(status->drm_sample, sizeof(status->drm_sample), "/sys/class/drm", 3);
    stage0_copy_dir_sample(status->graphics_sample, sizeof(status->graphics_sample), "/sys/class/graphics", 2);
    stage0_copy_dir_sample(status->dri_sample, sizeof(status->dri_sample), "/dev/dri", 3);
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
    stage0_marker_pre_keyboard_captured = status->captured;
    stage0_marker_pre_keyboard_tick = status->tick;
    stage0_marker_pre_keyboard_drm_count = status->drm_count;
    stage0_marker_pre_keyboard_graphics_count = status->graphics_count;
    stage0_marker_pre_keyboard_dri_count = status->dri_count;
    stage0_marker_pre_keyboard_usb_role_count = status->usb_role_count;
    stage0_marker_pre_keyboard_udc_count = status->udc_count;
    stage0_marker_pre_keyboard_fb0_sysfs = status->fb0_sysfs;
    stage0_marker_pre_keyboard_fb0_dev = status->fb0_dev;
    stage0_marker_pre_keyboard_card0_sysfs = status->drm_card0_sysfs;
    stage0_marker_pre_keyboard_card0_dev = status->drm_card0_dev;
    stage0_marker_pre_keyboard_tty0_sysfs = status->tty0_sysfs;
    stage0_marker_pre_keyboard_tty0_dev = status->tty0_dev;
    stage0_marker_pre_keyboard_tty1_sysfs = status->tty1_sysfs;
    stage0_marker_pre_keyboard_tty1_dev = status->tty1_dev;
    stage0_marker_pre_keyboard_ttygs0_sysfs = status->ttygs0_sysfs;
    stage0_marker_pre_keyboard_ttygs0_dev = status->ttygs0_dev;
    stage0_marker_pre_keyboard_usb_bound = status->usb_control_bound;
    (void)snprintf(stage0_marker_pre_keyboard_drm_sample,
        sizeof(stage0_marker_pre_keyboard_drm_sample), "%s", status->drm_sample);
    (void)snprintf(stage0_marker_pre_keyboard_graphics_sample,
        sizeof(stage0_marker_pre_keyboard_graphics_sample), "%s", status->graphics_sample);
    (void)snprintf(stage0_marker_pre_keyboard_dri_sample,
        sizeof(stage0_marker_pre_keyboard_dri_sample), "%s", status->dri_sample);
#endif

    log_path_state("stage0_prekbd_sys_class_drm", "/sys/class/drm");
    log_path_state("stage0_prekbd_sys_class_graphics", "/sys/class/graphics");
    log_path_state("stage0_prekbd_sys_graphics_fb0", "/sys/class/graphics/fb0");
    log_path_state("stage0_prekbd_dev_fb0", "/dev/fb0");
    log_path_state("stage0_prekbd_dev_dri", "/dev/dri");
    log_path_state("stage0_prekbd_dev_dri_card0", "/dev/dri/card0");
    log_path_state("stage0_prekbd_dev_tty0", "/dev/tty0");
    log_path_state("stage0_prekbd_dev_tty1", "/dev/tty1");
    log_path_state("stage0_prekbd_sys_tty_tty0", "/sys/class/tty/tty0");
    log_path_state("stage0_prekbd_sys_tty_tty1", "/sys/class/tty/tty1");
    log_path_state("stage0_prekbd_sys_tty_ttygs0", "/sys/class/tty/ttyGS0");
    log_path_state("stage0_prekbd_usb_role_root", "/sys/class/usb_role");
    log_path_state("stage0_prekbd_ssusb_role_switch", "/sys/class/usb_role/a600000.ssusb-role-switch");
    log_path_state("stage0_prekbd_dwc3_role_switch", "/sys/class/usb_role/a600000.dwc3-role-switch");

    log_file_prefix("stage0_prekbd_proc_fb", "/proc/fb", 192);
    log_file_prefix("stage0_prekbd_fb0_dev", "/sys/class/graphics/fb0/dev", 64);
    log_file_prefix("stage0_prekbd_fb0_name", "/sys/class/graphics/fb0/name", 96);
    log_file_prefix("stage0_prekbd_fb0_modes", "/sys/class/graphics/fb0/modes", 192);
    log_file_prefix("stage0_prekbd_fb0_virtual_size", "/sys/class/graphics/fb0/virtual_size", 64);
    log_file_prefix("stage0_prekbd_fb0_stride", "/sys/class/graphics/fb0/stride", 64);
    log_file_prefix("stage0_prekbd_fb0_bpp", "/sys/class/graphics/fb0/bits_per_pixel", 64);
    log_file_prefix("stage0_prekbd_tty0_dev", "/sys/class/tty/tty0/dev", 64);
    log_file_prefix("stage0_prekbd_tty1_dev", "/sys/class/tty/tty1/dev", 64);
    log_file_prefix("stage0_prekbd_ttygs0_dev", "/sys/class/tty/ttyGS0/dev", 64);
    log_file_prefix("stage0_prekbd_ssusb_role", "/sys/class/usb_role/a600000.ssusb-role-switch/role", 64);
    log_file_prefix("stage0_prekbd_dwc3_role", "/sys/class/usb_role/a600000.dwc3-role-switch/role", 64);
    stage0_log_drm_entry_details(8);

    kmsgf("event=stage0_pre_keyboard_status reason=%s tick=%d mode=%s drm=%d graphics=%d dri=%d fb0_sys=%d fb0_dev=%d card0_sys=%d card0_dev=%d tty0=%d/%d tty1=%d/%d ttyGS0=%d/%d role_count=%d ssusb_role=%d/%d dwc3_role=%d/%d udc=%d usb_attempted=%d usb_bound=%d configfs=%d",
        reason,
        tick,
        stage0_pre_keyboard_mode(),
        status->drm_count,
        status->graphics_count,
        status->dri_count,
        status->fb0_sysfs,
        status->fb0_dev,
        status->drm_card0_sysfs,
        status->drm_card0_dev,
        status->tty0_sysfs,
        status->tty0_dev,
        status->tty1_sysfs,
        status->tty1_dev,
        status->ttygs0_sysfs,
        status->ttygs0_dev,
        status->usb_role_count,
        status->ssusb_role_path,
        status->ssusb_role_file,
        status->dwc3_role_path,
        status->dwc3_role_file,
        status->udc_count,
        status->usb_control_attempted,
        status->usb_control_bound,
        status->usb_configfs_mounted);
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
    pmsg_markerf("event=pre_keyboard_status tick=%d drm=%d graphics=%d fb0=%d/%d tty0=%d/%d tty1=%d/%d role=%d udc=%d bound=%d",
        tick,
        status->drm_count,
        status->graphics_count,
        status->fb0_sysfs,
        status->fb0_dev,
        status->tty0_sysfs,
        status->tty0_dev,
        status->tty1_sysfs,
        status->tty1_dev,
        status->usb_role_count,
        status->udc_count,
        status->usb_control_bound);
    pmsg_markerf("event=pre_keyboard_samples tick=%d drm=%s graphics=%s dri=%s",
        tick,
        status->drm_sample,
        status->graphics_sample,
        status->dri_sample);
#endif
}

#if EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND && !EXPOSE_ENABLE_STAGE0_USB_GADGET_NCM
static void stage0_format_pre_keyboard_status_line(
    char *buffer,
    size_t buffer_size,
    int line,
    const char *transport,
    int compact) {
    const struct stage0_pre_keyboard_status *status = &stage0_pre_keyboard_status;

    if (buffer_size == 0) {
        return;
    }

    switch (line) {
        case 1:
            if (compact) {
                snprintf(buffer, buffer_size, "status_v=1 l=1 t=%d cap=%d mode=noh",
                    status->tick, status->captured);
            } else {
                snprintf(buffer, buffer_size,
                    "EXPOSE status_v=1 transport=%s line=1 tick=%d tag=%s mode=%s captured=%d\n",
                    transport, status->tick, EXPOSE_INIT_TAG,
                    stage0_pre_keyboard_mode(), status->captured);
            }
            return;
        case 2:
            if (compact) {
                snprintf(buffer, buffer_size, "status_v=1 l=2 drm=%d gfx=%d dri=%d fb=%d/%d c0=%d/%d",
                    status->drm_count, status->graphics_count, status->dri_count,
                    status->fb0_sysfs, status->fb0_dev,
                    status->drm_card0_sysfs, status->drm_card0_dev);
            } else {
                snprintf(buffer, buffer_size,
                    "EXPOSE status_v=1 transport=%s line=2 drm=%d graphics=%d dri=%d fb0_sys=%d fb0_dev=%d card0_sys=%d card0_dev=%d\n",
                    transport, status->drm_count, status->graphics_count,
                    status->dri_count, status->fb0_sysfs, status->fb0_dev,
                    status->drm_card0_sysfs, status->drm_card0_dev);
            }
            return;
        case 3:
            if (compact) {
                snprintf(buffer, buffer_size, "status_v=1 l=3 tty0=%d/%d tty1=%d/%d gs0=%d/%d",
                    status->tty0_sysfs, status->tty0_dev, status->tty1_sysfs,
                    status->tty1_dev, status->ttygs0_sysfs, status->ttygs0_dev);
            } else {
                snprintf(buffer, buffer_size,
                    "EXPOSE status_v=1 transport=%s line=3 tty0_sys=%d tty0_dev=%d tty1_sys=%d tty1_dev=%d ttyGS0_sys=%d ttyGS0_dev=%d\n",
                    transport, status->tty0_sysfs, status->tty0_dev,
                    status->tty1_sysfs, status->tty1_dev,
                    status->ttygs0_sysfs, status->ttygs0_dev);
            }
            return;
        case 4:
            if (compact) {
                snprintf(buffer, buffer_size, "status_v=1 l=4 role=%d ss=%d/%d dw=%d/%d udc=%d",
                    status->usb_role_count, status->ssusb_role_path,
                    status->ssusb_role_file, status->dwc3_role_path,
                    status->dwc3_role_file, status->udc_count);
            } else {
                snprintf(buffer, buffer_size,
                    "EXPOSE status_v=1 transport=%s line=4 role_count=%d ssusb_role=%d/%d dwc3_role=%d/%d udc=%d\n",
                    transport, status->usb_role_count, status->ssusb_role_path,
                    status->ssusb_role_file, status->dwc3_role_path,
                    status->dwc3_role_file, status->udc_count);
            }
            return;
        case 5:
            if (compact) {
                snprintf(buffer, buffer_size, "status_v=1 l=5 usb=%d/%d cfg=%d",
                    status->usb_control_attempted, status->usb_control_bound,
                    status->usb_configfs_mounted);
            } else {
                snprintf(buffer, buffer_size,
                    "EXPOSE status_v=1 transport=%s line=5 usb_attempted=%d usb_bound=%d configfs=%d\n",
                    transport, status->usb_control_attempted,
                    status->usb_control_bound, status->usb_configfs_mounted);
            }
            return;
        default:
            if (compact) {
                snprintf(buffer, buffer_size, "status_v=1 l=6 ds=%s gs=%s ri=%s",
                    status->drm_sample, status->graphics_sample, status->dri_sample);
            } else {
                snprintf(buffer, buffer_size,
                    "EXPOSE status_v=1 transport=%s line=6 drm_sample=%s graphics_sample=%s dri_sample=%s\n",
                    transport, status->drm_sample, status->graphics_sample,
                    status->dri_sample);
            }
            return;
    }
}
#endif
#endif

static int stage0_mount_configfs(void) {
    if (stage0_mkdir_logged("/config", 0755) != 0) {
        int saved_errno = errno;
        STAGE0_USB_PMSG_MARKER("event=usb_configfs result=mkdir_fail errno=%d", saved_errno);
        errno = saved_errno;
        return -1;
    }

    if (mount("configfs", "/config", "configfs", MS_NOSUID | MS_NODEV | MS_NOEXEC, "") == 0) {
        stage0_usb_configfs_mounted = 1;
        kmsgf("event=stage0_usb_configfs_mount target=/config result=ok");
        STAGE0_USB_PMSG_MARKER("event=usb_configfs result=ok");
        return 0;
    }

    if (errno == EBUSY) {
        kmsgf("event=stage0_usb_configfs_mount target=/config result=busy");
        STAGE0_USB_PMSG_MARKER("event=usb_configfs result=busy");
        return 0;
    }

    {
        int saved_errno = errno;
        kmsgf("event=stage0_usb_configfs_mount_failed target=/config errno=%d", saved_errno);
        STAGE0_USB_PMSG_MARKER("event=usb_configfs result=fail errno=%d", saved_errno);
        errno = saved_errno;
    }
    return -1;
}

static void stage0_usb_cleanup_configfs(void) {
    if (!stage0_usb_configfs_mounted) {
        return;
    }

    if (stage0_usb_control_bound) {
        kmsgf("event=stage0_usb_configfs_umount_skipped target=/config reason=bound");
        return;
    }

    if (umount2("/config", MNT_DETACH) == 0) {
        stage0_usb_configfs_mounted = 0;
        kmsgf("event=stage0_usb_configfs_umount target=/config result=ok");
        return;
    }

    kmsgf("event=stage0_usb_configfs_umount_failed target=/config errno=%d", errno);
}

#if EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND || EXPOSE_ENABLE_STAGE0_USB_ROLE_FORCE
static int stage0_write_config(const char *path, const char *content) {
    int fd;
    ssize_t written;
    size_t length = strlen(content);

    fd = open(path, O_WRONLY | O_CLOEXEC);
    if (fd < 0) {
        kmsgf("event=stage0_usb_write_open_failed path=%s errno=%d", path, errno);
        return -1;
    }

    written = write(fd, content, length);
    if (written != (ssize_t)length) {
        kmsgf("event=stage0_usb_write_failed path=%s requested=%zu written=%zd errno=%d",
            path, length, written, errno);
        (void)close(fd);
        return -1;
    }

    (void)close(fd);
    kmsgf("event=stage0_usb_write path=%s bytes=%zu result=ok", path, length);
    return 0;
}
#endif

#if EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND
static int stage0_symlink_logged(const char *target, const char *path) {
    if (symlink(target, path) == 0) {
        kmsgf("event=stage0_usb_symlink path=%s target=%s result=ok", path, target);
        return 0;
    }

    if (errno == EEXIST) {
        kmsgf("event=stage0_usb_symlink path=%s target=%s result=exists", path, target);
        return 0;
    }

    kmsgf("event=stage0_usb_symlink_failed path=%s target=%s errno=%d", path, target, errno);
    return -1;
}
#endif

#if EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND && EXPOSE_ENABLE_STAGE0_USB_GADGET_HID
static int stage0_write_config_bytes(const char *path, const unsigned char *content, size_t length) {
    int fd;
    ssize_t written;

    fd = open(path, O_WRONLY | O_CLOEXEC);
    if (fd < 0) {
        kmsgf("event=stage0_usb_write_open_failed path=%s errno=%d", path, errno);
        return -1;
    }

    written = write(fd, content, length);
    if (written != (ssize_t)length) {
        kmsgf("event=stage0_usb_write_failed path=%s requested=%zu written=%zd errno=%d",
            path, length, written, errno);
        (void)close(fd);
        return -1;
    }

    (void)close(fd);
    kmsgf("event=stage0_usb_write path=%s bytes=%zu result=ok", path, length);
    return 0;
}
#endif

static int stage0_create_char_node_from_sysfs(const char *dev_path, const char *node_path) {
    char dev_text[64];
    unsigned int major;
    unsigned int minor;

    if (read_small_file(dev_path, dev_text, sizeof(dev_text)) != 0 ||
            parse_major_minor(dev_text, &major, &minor) != 0) {
        kmsgf("event=stage0_usb_tty_dev_failed path=%s errno=%d", dev_path, errno);
        return -1;
    }

    if (mknod(node_path, S_IFCHR | 0666, makedev(major, minor)) == 0) {
        kmsgf("event=stage0_usb_tty_node path=%s major=%u minor=%u result=ok",
            node_path, major, minor);
        return 0;
    }

    if (errno == EEXIST) {
        kmsgf("event=stage0_usb_tty_node path=%s major=%u minor=%u result=exists",
            node_path, major, minor);
        return 0;
    }

    kmsgf("event=stage0_usb_tty_node_failed path=%s major=%u minor=%u errno=%d",
        node_path, major, minor, errno);
    return -1;
}

#if EXPOSE_ENABLE_STAGE0_USB_ROLE_FORCE
// @ref LLP 0114#m10-same-boot-usb-control-surface - retry/log the role surface because DWC3 appears only after stock userspace
static int stage0_usb_role_force_attempts = 0;
static int stage0_usb_role_force_last_tick = -EXPOSE_STAGE0_USB_ROLE_FORCE_INTERVAL_TICKS;

#if EXPOSE_ENABLE_STAGE0_USB_DRIVER_DIAG
// @ref LLP 0114#m10-same-boot-usb-control-surface - driver diagnostics explain missing UDC before stock userspace
static int stage0_usb_debugfs_mount_attempted = 0;
#if EXPOSE_ENABLE_STAGE0_USB_DRIVER_BIND
static int stage0_usb_driver_bind_attempted = 0;
#endif

static void stage0_mount_usb_debugfs_once(void) {
    if (stage0_usb_debugfs_mount_attempted) {
        return;
    }
    stage0_usb_debugfs_mount_attempted = 1;

    (void)mkdir("/sys/kernel/debug", 0755);
    if (mount("debugfs", "/sys/kernel/debug", "debugfs", MS_NOSUID | MS_NODEV | MS_NOEXEC, "") == 0) {
        kmsgf("event=stage0_usb_debugfs_mount target=/sys/kernel/debug result=ok");
        return;
    }

    if (errno == EBUSY) {
        kmsgf("event=stage0_usb_debugfs_mount target=/sys/kernel/debug result=busy");
        return;
    }

    kmsgf("event=stage0_usb_debugfs_mount_failed target=/sys/kernel/debug errno=%d", errno);
}

static void stage0_log_usb_driver_diagnostics(const char *phase, int tick, int attempt) {
    char label[128];
    int supplier_count;
    int consumer_count;

    stage0_mount_usb_debugfs_once();

    snprintf(label, sizeof(label), "stage0_usb_driver_%s_debugfs", phase);
    log_path_state(label, "/sys/kernel/debug");
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_deferred", phase);
    log_file_prefix(label, "/sys/kernel/debug/devices_deferred", 256);
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_deferred_chunks", phase);
    log_file_chunks(label, "/sys/kernel/debug/devices_deferred", 1024, 180);
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_regulators", phase);
    log_file_prefix(label, "/sys/kernel/debug/regulator/regulator_summary", 256);
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_regulator_chunks", phase);
    log_file_chunks(label, "/sys/kernel/debug/regulator/regulator_summary", 1024, 180);
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_class_regulator", phase);
    (void)count_dir_entries(label, "/sys/class/regulator", 24);

    snprintf(label, sizeof(label), "stage0_usb_driver_%s_platform_drivers", phase);
    log_path_state(label, "/sys/bus/platform/drivers");
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_msm_dwc3", phase);
    log_path_state(label, "/sys/bus/platform/drivers/msm-dwc3");
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_msm_dwc3_bind", phase);
    log_path_state(label, "/sys/bus/platform/drivers/msm-dwc3/bind");
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_dwc3", phase);
    log_path_state(label, "/sys/bus/platform/drivers/dwc3");
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_dwc3_bind", phase);
    log_path_state(label, "/sys/bus/platform/drivers/dwc3/bind");
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_dwc3_google", phase);
    log_path_state(label, "/sys/bus/platform/drivers/dwc3-google");
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_dwc3_google_bind", phase);
    log_path_state(label, "/sys/bus/platform/drivers/dwc3-google/bind");
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_google_usb_phy", phase);
    log_path_state(label, "/sys/bus/platform/drivers/google_usb_phy");
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_google_usb_phy_bind", phase);
    log_path_state(label, "/sys/bus/platform/drivers/google_usb_phy/bind");
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_google_role_sw", phase);
    log_path_state(label, "/sys/bus/platform/drivers/google-usb-role-sw");
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_google_role_sw_bind", phase);
    log_path_state(label, "/sys/bus/platform/drivers/google-usb-role-sw/bind");

    snprintf(label, sizeof(label), "stage0_usb_driver_%s_ssusb_driver_link", phase);
    log_symlink_target(label, "/sys/bus/platform/devices/a600000.ssusb/driver");
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_soc_ssusb_driver_link", phase);
    log_symlink_target(label, "/sys/devices/platform/soc/a600000.ssusb/driver");
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_dwc3_driver_link", phase);
    log_symlink_target(label, "/sys/devices/platform/soc/a600000.ssusb/a600000.dwc3/driver");
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_pixel_usb3_driver_link", phase);
    log_symlink_target(label, "/sys/bus/platform/devices/c450000.usb3/driver");
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_pixel_dwc3_driver_link", phase);
    log_symlink_target(label, "/sys/bus/platform/devices/c400000.dwc3/driver");
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_pixel_phy_driver_link", phase);
    log_symlink_target(label, "/sys/bus/platform/devices/c410000.usb_phy/driver");
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_pixel_role_driver_link", phase);
    log_symlink_target(label, "/sys/bus/platform/devices/goog_usb_role_sw/driver");

    snprintf(label, sizeof(label), "stage0_usb_driver_%s_ssusb_modalias", phase);
    log_file_prefix(label, "/sys/bus/platform/devices/a600000.ssusb/modalias", 128);
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_ssusb_compatible", phase);
    log_file_prefix(label, "/sys/bus/platform/devices/a600000.ssusb/of_node/compatible", 192);
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_ssusb_status", phase);
    log_file_prefix(label, "/sys/bus/platform/devices/a600000.ssusb/of_node/status", 64);
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_ssusb_override", phase);
    log_file_prefix(label, "/sys/bus/platform/devices/a600000.ssusb/driver_override", 64);

    snprintf(label, sizeof(label), "stage0_usb_driver_%s_suppliers", phase);
    supplier_count = count_dir_entries_with_prefix(label, "/sys/bus/platform/devices/a600000.ssusb", "supplier:", 24);
    snprintf(label, sizeof(label), "stage0_usb_driver_%s_consumers", phase);
    consumer_count = count_dir_entries_with_prefix(label, "/sys/bus/platform/devices/a600000.ssusb", "consumer:", 24);
    log_usb_platform_dependency_set(phase);
    kmsgf("event=stage0_usb_driver_diag phase=%s tick=%d attempt=%d suppliers=%d consumers=%d",
        phase, tick, attempt, supplier_count, consumer_count);
}

#if EXPOSE_ENABLE_STAGE0_USB_DRIVER_BIND
static void stage0_try_usb_driver_bind(int tick, int attempt) {
    if (stage0_usb_driver_bind_attempted) {
        return;
    }
    stage0_usb_driver_bind_attempted = 1;

    kmsgf("event=stage0_usb_driver_bind_begin tick=%d attempt=%d", tick, attempt);
    (void)stage0_write_config("/sys/bus/platform/drivers/msm-dwc3/bind", "a600000.ssusb\n");
    (void)stage0_write_config("/sys/bus/platform/drivers/dwc3/bind", "a600000.dwc3\n");
    (void)stage0_write_config("/sys/bus/platform/drivers/dwc3-google/bind", "c450000.usb3\n");
    (void)stage0_write_config("/sys/bus/platform/drivers/dwc3/bind", "c400000.dwc3\n");
    (void)stage0_write_config("/sys/bus/platform/drivers/google_usb_phy/bind", "c410000.usb_phy\n");
    (void)stage0_write_config("/sys/bus/platform/drivers/google-usb-role-sw/bind", "goog_usb_role_sw\n");
    kmsgf("event=stage0_usb_driver_bind_done tick=%d attempt=%d", tick, attempt);
}
#endif
#endif

static void stage0_log_usb_role_surface(const char *phase, int tick, int attempt) {
    char label[96];
    int ssusb_children;
    int role_children;

    snprintf(label, sizeof(label), "stage0_usb_role_%s_ssusb", phase);
    log_path_state(label, "/sys/devices/platform/soc/a600000.ssusb");
    snprintf(label, sizeof(label), "stage0_usb_role_%s_dwc3", phase);
    log_path_state(label, "/sys/devices/platform/soc/a600000.ssusb/a600000.dwc3");
    snprintf(label, sizeof(label), "stage0_usb_role_%s_role_root", phase);
    log_path_state(label, "/sys/class/usb_role");
    snprintf(label, sizeof(label), "stage0_usb_role_%s_platform_ssusb", phase);
    log_path_state(label, "/sys/bus/platform/devices/a600000.ssusb");
    snprintf(label, sizeof(label), "stage0_usb_role_%s_platform_dwc3", phase);
    log_path_state(label, "/sys/bus/platform/devices/a600000.dwc3");
    snprintf(label, sizeof(label), "stage0_usb_role_%s_ssusb_driver", phase);
    log_path_state(label, "/sys/devices/platform/soc/a600000.ssusb/driver");
    snprintf(label, sizeof(label), "stage0_usb_role_%s_dwc3_driver", phase);
    log_path_state(label, "/sys/devices/platform/soc/a600000.ssusb/a600000.dwc3/driver");
    snprintf(label, sizeof(label), "stage0_usb_role_%s_pixel_usb3", phase);
    log_path_state(label, "/sys/devices/platform/simple_usb_bus/c450000.usb3");
    snprintf(label, sizeof(label), "stage0_usb_role_%s_pixel_dwc3", phase);
    log_path_state(label, "/sys/devices/platform/simple_usb_bus/c450000.usb3/c400000.dwc3");
    snprintf(label, sizeof(label), "stage0_usb_role_%s_pixel_udc", phase);
    log_path_state(label, "/sys/devices/platform/simple_usb_bus/c450000.usb3/c400000.dwc3/udc");
    snprintf(label, sizeof(label), "stage0_usb_role_%s_pixel_phy", phase);
    log_path_state(label, "/sys/devices/platform/c410000.usb_phy");
    snprintf(label, sizeof(label), "stage0_usb_role_%s_pixel_role_sw", phase);
    log_path_state(label, "/sys/devices/platform/goog_usb_role_sw");

    snprintf(label, sizeof(label), "stage0_usb_role_%s_ssusb_children", phase);
    ssusb_children = count_dir_entries(label, "/sys/devices/platform/soc/a600000.ssusb", 12);
    snprintf(label, sizeof(label), "stage0_usb_role_%s_role_children", phase);
    role_children = count_dir_entries(label, "/sys/class/usb_role", 12);
    kmsgf("event=stage0_usb_role_surface phase=%s tick=%d attempt=%d ssusb_children=%d role_children=%d",
        phase, tick, attempt, ssusb_children, role_children);

    snprintf(label, sizeof(label), "stage0_usb_role_%s_ssusb_mode", phase);
    log_file_prefix(label, "/sys/devices/platform/soc/a600000.ssusb/mode", 64);
    snprintf(label, sizeof(label), "stage0_usb_role_%s_ssusb_role", phase);
    log_file_prefix(label, "/sys/class/usb_role/a600000.ssusb-role-switch/role", 64);
    snprintf(label, sizeof(label), "stage0_usb_role_%s_dwc3_role", phase);
    log_file_prefix(label, "/sys/class/usb_role/a600000.dwc3-role-switch/role", 64);
    snprintf(label, sizeof(label), "stage0_usb_role_%s_dynamic_disable", phase);
    log_file_prefix(label, "/sys/devices/platform/soc/a600000.ssusb/dynamic_disable", 64);
    snprintf(label, sizeof(label), "stage0_usb_role_%s_bus_vote", phase);
    log_file_prefix(label, "/sys/devices/platform/soc/a600000.ssusb/bus_vote", 64);
    snprintf(label, sizeof(label), "stage0_usb_role_%s_orientation", phase);
    log_file_prefix(label, "/sys/devices/platform/soc/a600000.ssusb/orientation", 64);
    snprintf(label, sizeof(label), "stage0_usb_role_%s_speed", phase);
    log_file_prefix(label, "/sys/devices/platform/soc/a600000.ssusb/speed", 64);
    snprintf(label, sizeof(label), "stage0_usb_role_%s_pixel_usb3_role", phase);
    log_file_prefix(label, "/sys/class/usb_role/c450000.usb3-role-switch/role", 64);
    snprintf(label, sizeof(label), "stage0_usb_role_%s_pixel_dwc3_role", phase);
    log_file_prefix(label, "/sys/class/usb_role/c400000.dwc3-role-switch/role", 64);
    snprintf(label, sizeof(label), "stage0_usb_role_%s_pixel_phy_role", phase);
    log_file_prefix(label, "/sys/class/usb_role/c410000.usb_phy-role-switch/role", 64);
    snprintf(label, sizeof(label), "stage0_usb_role_%s_pixel_tcpc_role", phase);
    log_file_prefix(label, "/sys/class/usb_role/max77759tcpc-spmi@4-role-switch/role", 64);

#if EXPOSE_ENABLE_STAGE0_USB_DRIVER_DIAG
    stage0_log_usb_driver_diagnostics(phase, tick, attempt);
#endif
}

static void stage0_force_usb_device_role(int tick) {
    char phase[32];
    int attempt;

    if (stage0_usb_role_force_attempts > 0 &&
            tick - stage0_usb_role_force_last_tick < EXPOSE_STAGE0_USB_ROLE_FORCE_INTERVAL_TICKS) {
        return;
    }

    stage0_usb_role_force_attempts++;
    stage0_usb_role_force_last_tick = tick;
    attempt = stage0_usb_role_force_attempts;
    kmsgf("event=stage0_usb_role_force_begin tick=%d attempt=%d interval=%d",
        tick, attempt, EXPOSE_STAGE0_USB_ROLE_FORCE_INTERVAL_TICKS);
    STAGE0_USB_PMSG_MARKER("event=usb_role_force tick=%d attempt=%d", tick, attempt);

    snprintf(phase, sizeof(phase), "before_t%d", tick);
    stage0_log_usb_role_surface(phase, tick, attempt);

#if EXPOSE_ENABLE_STAGE0_USB_DRIVER_BIND
    stage0_try_usb_driver_bind(tick, attempt);
#endif

    (void)stage0_write_config("/sys/class/usb_role/a600000.ssusb-role-switch/role", "device\n");
    (void)stage0_write_config("/sys/class/usb_role/a600000.dwc3-role-switch/role", "device\n");
    (void)stage0_write_config("/sys/devices/platform/soc/a600000.ssusb/mode", "peripheral\n");
    (void)stage0_write_config("/sys/devices/platform/soc/a600000.ssusb/dynamic_disable", "0\n");
    (void)stage0_write_config("/sys/devices/platform/soc/a600000.ssusb/bus_vote", "1\n");
    (void)stage0_write_config("/sys/class/usb_role/c450000.usb3-role-switch/role", "device\n");
    (void)stage0_write_config("/sys/class/usb_role/c400000.dwc3-role-switch/role", "device\n");
    (void)stage0_write_config("/sys/class/usb_role/c410000.usb_phy-role-switch/role", "device\n");
    (void)stage0_write_config("/sys/class/usb_role/max77759tcpc-spmi@4-role-switch/role", "device\n");
    (void)stage0_write_config("/sys/class/usb_role/i2c-10-003e-eusb2-repeater-role-switch/role", "device\n");

    snprintf(phase, sizeof(phase), "after_t%d", tick);
    stage0_log_usb_role_surface(phase, tick, attempt);
    kmsgf("event=stage0_usb_role_force_done tick=%d attempt=%d", tick, attempt);
    STAGE0_USB_PMSG_MARKER("event=usb_role_done tick=%d attempt=%d", tick, attempt);
}
#endif

#if EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND
static int stage0_usb_record_setup_result(const char *step, int result) {
    if (result != 0) {
        int saved_errno = errno;
        STAGE0_USB_PMSG_MARKER("event=usb_setup step=%s errno=%d", step, saved_errno);
        errno = saved_errno;
    }
    return result;
}

#define STAGE0_USB_SETUP_STEP(step, expression) \
    (stage0_usb_record_setup_result((step), (expression)) != 0)

static int stage0_bind_control_gadget(const char *udc_name) {
    const char *gadget = "/config/usb_gadget/expose";
#if EXPOSE_ENABLE_STAGE0_USB_GADGET_HID
    static const unsigned char hid_report_desc[] = {
        0x06, 0x00, 0xff,       /* Usage Page (Vendor Defined 0xff00) */
        0x09, 0x01,             /* Usage (1) */
        0xa1, 0x01,             /* Collection (Application) */
        0x15, 0x00,             /* Logical Minimum (0) */
        0x26, 0xff, 0x00,       /* Logical Maximum (255) */
        0x75, 0x08,             /* Report Size (8) */
        0x95, 0x40,             /* Report Count (64) */
        0x09, 0x01,             /* Usage (1) */
        0x81, 0x02,             /* Input (Data, Variable, Absolute) */
        0x95, 0x40,
        0x09, 0x01,
        0x91, 0x02,             /* Output (Data, Variable, Absolute) */
        0x95, 0x40,
        0x09, 0x01,
        0xb1, 0x02,             /* Feature (Data, Variable, Absolute) */
        0xc0                    /* End Collection */
    };
    const char *id_product = "0x0106\n";
    const char *product = "Expose Stage0 HID\n";
    const char *configuration = "Expose Vendor HID\n";
    const char *function_name = "hid.usb0";
    const char *function_dir = "/config/usb_gadget/expose/functions/hid.usb0";
    const char *function_link = "/config/usb_gadget/expose/configs/c.1/hid.usb0";
#elif EXPOSE_ENABLE_STAGE0_USB_GADGET_NCM
    const char *id_product = "0x0105\n";
    const char *product = "Expose Stage0 NCM\n";
    const char *configuration = "Expose CDC NCM\n";
    const char *function_name = "ncm.usb0";
    const char *function_dir = "/config/usb_gadget/expose/functions/ncm.usb0";
    const char *function_link = "/config/usb_gadget/expose/configs/c.1/ncm.usb0";
#else
    const char *id_product = "0x0104\n";
    const char *product = "Expose Stage0 Console\n";
    const char *configuration = "Expose CDC ACM\n";
    const char *function_name = "acm.usb0";
    const char *function_dir = "/config/usb_gadget/expose/functions/acm.usb0";
    const char *function_link = "/config/usb_gadget/expose/configs/c.1/acm.usb0";
#endif
    int failures = 0;

    STAGE0_USB_PMSG_MARKER("event=usb_bind_begin udc=%s function=%s", udc_name, function_name);

    failures += STAGE0_USB_SETUP_STEP("gadget", stage0_mkdir_logged(gadget, 0755));
    failures += STAGE0_USB_SETUP_STEP("vid", stage0_write_config("/config/usb_gadget/expose/idVendor", "0x1d6b\n"));
    failures += STAGE0_USB_SETUP_STEP("pid", stage0_write_config("/config/usb_gadget/expose/idProduct", id_product));
    failures += STAGE0_USB_SETUP_STEP("bcddev", stage0_write_config("/config/usb_gadget/expose/bcdDevice", "0x0001\n"));
    failures += STAGE0_USB_SETUP_STEP("bcdusb", stage0_write_config("/config/usb_gadget/expose/bcdUSB", "0x0200\n"));

    failures += STAGE0_USB_SETUP_STEP("strings", stage0_mkdir_logged("/config/usb_gadget/expose/strings", 0755));
    failures += STAGE0_USB_SETUP_STEP("str409", stage0_mkdir_logged("/config/usb_gadget/expose/strings/0x409", 0755));
    failures += STAGE0_USB_SETUP_STEP("serial", stage0_write_config("/config/usb_gadget/expose/strings/0x409/serialnumber", "expose-stage0-clear\n"));
    failures += STAGE0_USB_SETUP_STEP("mfr", stage0_write_config("/config/usb_gadget/expose/strings/0x409/manufacturer", "Expose OS\n"));
    failures += STAGE0_USB_SETUP_STEP("prod", stage0_write_config("/config/usb_gadget/expose/strings/0x409/product", product));

    failures += STAGE0_USB_SETUP_STEP("configs", stage0_mkdir_logged("/config/usb_gadget/expose/configs", 0755));
    failures += STAGE0_USB_SETUP_STEP("c1", stage0_mkdir_logged("/config/usb_gadget/expose/configs/c.1", 0755));
    failures += STAGE0_USB_SETUP_STEP("c1str", stage0_mkdir_logged("/config/usb_gadget/expose/configs/c.1/strings", 0755));
    failures += STAGE0_USB_SETUP_STEP("c1s409", stage0_mkdir_logged("/config/usb_gadget/expose/configs/c.1/strings/0x409", 0755));
    failures += STAGE0_USB_SETUP_STEP("cfgname", stage0_write_config("/config/usb_gadget/expose/configs/c.1/strings/0x409/configuration",
        configuration));

    failures += STAGE0_USB_SETUP_STEP("funcs", stage0_mkdir_logged("/config/usb_gadget/expose/functions", 0755));
    failures += STAGE0_USB_SETUP_STEP("function", stage0_mkdir_logged(function_dir, 0755));
#if EXPOSE_ENABLE_STAGE0_USB_GADGET_HID
    failures += STAGE0_USB_SETUP_STEP("hid_protocol",
        stage0_write_config("/config/usb_gadget/expose/functions/hid.usb0/protocol", "0\n"));
    failures += STAGE0_USB_SETUP_STEP("hid_subclass",
        stage0_write_config("/config/usb_gadget/expose/functions/hid.usb0/subclass", "0\n"));
    failures += STAGE0_USB_SETUP_STEP("hid_report_length",
        stage0_write_config("/config/usb_gadget/expose/functions/hid.usb0/report_length", "64\n"));
    failures += STAGE0_USB_SETUP_STEP("hid_report_desc",
        stage0_write_config_bytes("/config/usb_gadget/expose/functions/hid.usb0/report_desc",
            hid_report_desc, sizeof(hid_report_desc)));
#elif EXPOSE_ENABLE_STAGE0_USB_GADGET_NCM
    (void)stage0_write_config("/config/usb_gadget/expose/functions/ncm.usb0/dev_addr", "02:45:58:50:00:01\n");
    (void)stage0_write_config("/config/usb_gadget/expose/functions/ncm.usb0/host_addr", "02:45:58:50:00:02\n");
#endif
    failures += STAGE0_USB_SETUP_STEP("link", stage0_symlink_logged(function_dir, function_link));

    if (failures != 0) {
        kmsgf("event=stage0_usb_bind_skipped reason=setup_failures failures=%d", failures);
        STAGE0_USB_PMSG_MARKER("event=usb_bind result=setup_fail failures=%d", failures);
        return -1;
    }

    if (stage0_write_config("/config/usb_gadget/expose/UDC", udc_name) != 0) {
        int saved_errno = errno;
        kmsgf("event=stage0_usb_bind_failed udc=%s errno=%d", udc_name, saved_errno);
        STAGE0_USB_PMSG_MARKER("event=usb_bind result=fail errno=%d udc=%s", saved_errno, udc_name);
        errno = saved_errno;
        return -1;
    }

    kmsgf("event=stage0_usb_bind udc=%s function=%s result=ok", udc_name, function_name);
    STAGE0_USB_PMSG_MARKER("event=usb_bind result=ok udc=%s function=%s", udc_name, function_name);
    stage0_usb_control_bound = 1;
    return 0;
}
#endif

#if EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND && !EXPOSE_ENABLE_STAGE0_USB_GADGET_NCM && \
        !EXPOSE_ENABLE_STAGE0_USB_GADGET_HID
/*
 * @ref LLP 0120#d3-display-up-per-lane — the noncredit PID-1 shim owns ACM
 * before handoff so refusal evidence is observable. Adopt that exact gadget
 * and ttyGS0 rather than disconnecting the operator's continuous capture.
 */
static int stage0_adopt_prebound_acm_gadget(const char *udc_name) {
    char bound_udc[128];

    if (read_small_file("/config/usb_gadget/expose/UDC", bound_udc,
            sizeof(bound_udc)) != 0 || strcmp(bound_udc, udc_name) != 0 ||
            access("/config/usb_gadget/expose/functions/acm.usb0", F_OK) != 0 ||
            access("/config/usb_gadget/expose/configs/c.1/acm.usb0", F_OK) != 0 ||
            access("/sys/class/tty/ttyGS0", F_OK) != 0) {
        return 0;
    }

    stage0_usb_control_attempted = 1;
    stage0_usb_control_bound = 1;
    kmsgf("event=stage0_usb_bind udc=%s function=acm.usb0 result=adopted_prebound",
        udc_name);
    STAGE0_USB_PMSG_MARKER(
        "event=usb_bind result=adopted_prebound udc=%s function=acm.usb0",
        udc_name);
    return 1;
}
#endif

#if EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND && !EXPOSE_ENABLE_STAGE0_USB_GADGET_NCM && \
        !EXPOSE_ENABLE_STAGE0_USB_GADGET_HID
static int stage0_usb_console_fd_cached = -1;

static void stage0_usb_console_configure_fd(int fd, int tick) {
    struct termios options;
    int saved_errno;

    if (tcgetattr(fd, &options) != 0) {
        saved_errno = errno;
        kmsgf("event=stage0_usb_console_termios_get tick=%d result=fail errno=%d",
            tick, saved_errno);
        return;
    }

    cfmakeraw(&options);
    options.c_cc[VMIN] = 0;
    options.c_cc[VTIME] = 0;

    if (tcsetattr(fd, TCSANOW, &options) != 0) {
        saved_errno = errno;
        kmsgf("event=stage0_usb_console_termios_set tick=%d result=fail errno=%d",
            tick, saved_errno);
        return;
    }

    kmsgf("event=stage0_usb_console_termios_set tick=%d result=ok", tick);
}

static int stage0_usb_console_fd(int tick) {
    int fd;
    int saved_errno;

    if (stage0_usb_console_fd_cached >= 0) {
        return stage0_usb_console_fd_cached;
    }

    if (stage0_create_char_node_from_sysfs("/sys/class/tty/ttyGS0/dev", "/dev/ttyGS0") != 0) {
        if (tick == 0 || tick % 5 == 0) {
            STAGE0_USB_PMSG_MARKER("event=usb_tty_node result=fail tick=%d", tick);
        }
        return -1;
    }

    fd = open("/dev/ttyGS0", O_RDWR | O_NONBLOCK | O_NOCTTY | O_CLOEXEC);
    if (fd < 0) {
        saved_errno = errno;
        kmsgf("event=stage0_usb_console_open_failed path=/dev/ttyGS0 errno=%d tick=%d",
            saved_errno, tick);
        if (tick == 0 || tick % 5 == 0) {
            STAGE0_USB_PMSG_MARKER("event=usb_tty_open result=fail tick=%d errno=%d",
                tick, saved_errno);
        }
        errno = saved_errno;
        return -1;
    }

    stage0_usb_console_fd_cached = fd;
    kmsgf("event=stage0_usb_console_open path=/dev/ttyGS0 fd=%d tick=%d result=ok",
        fd, tick);
    STAGE0_USB_PMSG_MARKER("event=usb_tty_open result=ok tick=%d", tick);
    stage0_usb_console_configure_fd(fd, tick);
    return fd;
}

static int stage0_usb_console_write_raw(int fd, const char *content, size_t length) {
    const char *cursor = content;
    int attempts = 0;

    while (length > 0) {
        ssize_t written = write(fd, cursor, length);

        if (written < 0) {
            if ((errno == EINTR || errno == EAGAIN || errno == EWOULDBLOCK) && attempts < 20) {
                attempts++;
                usleep(10000);
                continue;
            }
            return -1;
        }
        if (written == 0) {
            errno = EIO;
            return -1;
        }
        cursor += written;
        length -= (size_t)written;
    }
    return 0;
}

static void stage0_usb_console_markerf(int tick, const char *format, ...) {
    char message[320];
    char line[384];
    va_list args;
    int fd;
    int line_len;
    int saved_errno = 0;

    fd = stage0_usb_console_fd(tick);
    if (fd < 0) {
        return;
    }

    va_start(args, format);
    if (vsnprintf(message, sizeof(message), format, args) < 0) {
        va_end(args);
        return;
    }
    va_end(args);
    message[sizeof(message) - 1] = '\0';

    line_len = snprintf(line, sizeof(line), "EXPOSE stage0 %s\n", message);
    if (line_len <= 0) {
        return;
    }
    if ((size_t)line_len >= sizeof(line)) {
        line[sizeof(line) - 2] = '\n';
        line[sizeof(line) - 1] = '\0';
        line_len = (int)strlen(line);
    }

    if (stage0_usb_console_write_raw(fd, line, (size_t)line_len) != 0) {
        saved_errno = errno;
    }
    kmsgf("event=stage0_usb_console_marker tick=%d result=%d errno=%d",
        tick, saved_errno == 0 ? line_len : -1, saved_errno);
}

static int stage0_usb_console_prepare_payload_fd(int tick) {
    int fd;
    int flags;

    // @ref LLP 0120#d3-display-up-per-lane — live display payload telemetry must reuse PID1's ACM console instead of reopening ttyGS0.
    fd = stage0_usb_console_fd(tick);
    if (fd < 0) {
        return -1;
    }

    flags = fcntl(fd, F_GETFD);
    if (flags >= 0 && (flags & FD_CLOEXEC) != 0) {
        (void)fcntl(fd, F_SETFD, flags & ~FD_CLOEXEC);
    }
    return fd;
}

static void stage0_usb_console_write_ack(int fd, int tick, const char *command) {
    char ack[96];
    ssize_t result;
    int saved_errno;

    snprintf(ack, sizeof(ack), "EXPOSE ack command=%s tick=%d\n", command, tick);
    result = write(fd, ack, strlen(ack));
    saved_errno = result < 0 ? errno : 0;
    kmsgf("event=stage0_usb_console_ack tick=%d command=%s result=%zd errno=%d",
        tick, command, result, saved_errno);
    STAGE0_USB_PMSG_MARKER("event=usb_tty_ack tick=%d command=%s result=%zd errno=%d",
        tick, command, result, saved_errno);
}

#if EXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS
static void stage0_usb_console_write_status(int fd, int tick) {
    int line;

    stage0_capture_pre_keyboard_status("acm_status", tick);
    for (line = 1; line <= 6; line++) {
        char status_line[256];
        ssize_t result;
        int saved_errno;

        stage0_format_pre_keyboard_status_line(
            status_line, sizeof(status_line), line, "acm", 0);
        result = write(fd, status_line, strlen(status_line));
        saved_errno = result < 0 ? errno : 0;
        kmsgf("event=stage0_usb_console_status tick=%d line=%d result=%zd errno=%d",
            tick, line, result, saved_errno);
    }
}
#endif

static int stage0_usb_console_command_separator(char ch) {
    return ch == '\0' || ch == '\n' || ch == '\r' || ch == '\t' || ch == ' ';
}

// @ref LLP 0120#d3-display-up-per-lane - ACM reads can include the stage0 prompt
// that advertises "status|reboot|panic"; only exact command tokens are actionable.
static int stage0_usb_console_has_command(const char *data, const char *command) {
    size_t command_len = strlen(command);
    const char *cursor = data;

    while (*cursor != '\0') {
        const char *token_start;
        size_t token_len;

        while (*cursor != '\0' && stage0_usb_console_command_separator(*cursor)) {
            cursor++;
        }
        token_start = cursor;
        while (*cursor != '\0' && !stage0_usb_console_command_separator(*cursor)) {
            cursor++;
        }

        token_len = (size_t)(cursor - token_start);
        if (token_len == command_len && memcmp(token_start, command, command_len) == 0) {
            return 1;
        }
    }

    return 0;
}

static void stage0_usb_console_handle_command(int fd, int tick, const char *phase, const char *data) {
    if (stage0_usb_console_has_command(data, "status")) {
        kmsgf("event=stage0_usb_console_command tick=%d phase=%s command=status", tick, phase);
        STAGE0_USB_PMSG_MARKER("event=usb_tty_command tick=%d command=status", tick);
#if EXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS
        stage0_usb_console_write_status(fd, tick);
#endif
        stage0_usb_console_write_ack(fd, tick, "status");
    }

    if (stage0_usb_console_has_command(data, "panic")) {
        kmsgf("event=stage0_usb_console_command tick=%d phase=%s command=panic", tick, phase);
        STAGE0_USB_PMSG_MARKER("event=usb_tty_command tick=%d command=panic", tick);
        stage0_usb_console_write_ack(fd, tick, "panic");
        write_text_file("/proc/sys/kernel/sysrq", "1\n");
        write_text_file("/proc/sysrq-trigger", "c\n");
    }

    if (stage0_usb_console_has_command(data, "reboot")) {
        kmsgf("event=stage0_usb_console_command tick=%d phase=%s command=reboot", tick, phase);
        STAGE0_USB_PMSG_MARKER("event=usb_tty_command tick=%d command=reboot", tick);
        stage0_usb_console_write_ack(fd, tick, "reboot");
        sync();
        (void)reboot(RB_AUTOBOOT);
    }
}

static void stage0_usb_console_drain(int fd, int tick, const char *phase) {
    int seq;

    for (seq = 0; seq < 8; seq++) {
        char buffer[128];
        ssize_t result;
        int saved_errno;

        result = read(fd, buffer, sizeof(buffer) - 1);
        saved_errno = result < 0 ? errno : 0;
        if (result > 0) {
            sanitize_text(buffer, result);
            kmsgf("event=stage0_usb_console_read tick=%d phase=%s seq=%d bytes=%zd data=%s",
                tick, phase, seq, result, buffer);
            STAGE0_USB_PMSG_MARKER("event=usb_tty_read tick=%d phase=%s bytes=%zd",
                tick, phase, result);
            stage0_usb_console_handle_command(fd, tick, phase, buffer);
            continue;
        }

        if (seq == 0) {
            kmsgf("event=stage0_usb_console_read tick=%d phase=%s result=%zd errno=%d",
                tick, phase, result, saved_errno);
        }
        break;
    }
}
#endif

#if EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND && EXPOSE_ENABLE_STAGE0_USB_GADGET_HID
static int stage0_usb_hid_fd_cached = -1;

static int stage0_usb_hid_fd(int tick) {
    int fd;
    int saved_errno;

    if (stage0_usb_hid_fd_cached >= 0) {
        return stage0_usb_hid_fd_cached;
    }

    if (stage0_create_char_node_from_sysfs("/sys/class/hidg/hidg0/dev", "/dev/hidg0") != 0) {
        if (tick == 0 || tick % 5 == 0) {
            STAGE0_USB_PMSG_MARKER("event=usb_hid_node result=fail tick=%d", tick);
        }
        return -1;
    }

    fd = open("/dev/hidg0", O_RDWR | O_NONBLOCK | O_CLOEXEC);
    if (fd < 0) {
        saved_errno = errno;
        kmsgf("event=stage0_usb_hid_open_failed path=/dev/hidg0 errno=%d tick=%d",
            saved_errno, tick);
        if (tick == 0 || tick % 5 == 0) {
            STAGE0_USB_PMSG_MARKER("event=usb_hid_open result=fail tick=%d errno=%d",
                tick, saved_errno);
        }
        errno = saved_errno;
        return -1;
    }

    stage0_usb_hid_fd_cached = fd;
    kmsgf("event=stage0_usb_hid_open path=/dev/hidg0 fd=%d tick=%d result=ok",
        fd, tick);
    STAGE0_USB_PMSG_MARKER("event=usb_hid_open result=ok tick=%d", tick);
    return fd;
}

static int stage0_usb_hid_write_report(
    int fd,
    int tick,
    unsigned char seq,
    unsigned char code,
    const char *message) {
    unsigned char report[64];
    ssize_t result = -1;
    int saved_errno = 0;
    int attempt;
    size_t message_length;
    size_t copy_length;
    size_t i;

    memset(report, 0, sizeof(report));
    report[0] = 'E';
    report[1] = 'X';
    report[2] = 'P';
    report[3] = 'O';
    report[4] = seq;
    report[5] = code;
    if (message != 0) {
        message_length = strlen(message);
        copy_length = message_length;
        if (copy_length > sizeof(report) - 7) {
            copy_length = sizeof(report) - 7;
        }
        for (i = 0; i < copy_length; i++) {
            report[6 + i] = (unsigned char)message[i];
        }
    }

    for (attempt = 1; attempt <= 24; attempt++) {
        result = write(fd, report, sizeof(report));
        saved_errno = result < 0 ? errno : 0;
        if (result == (ssize_t)sizeof(report)) {
            break;
        }
        if (result < 0 &&
                (saved_errno == EAGAIN || saved_errno == EWOULDBLOCK || saved_errno == EINTR)) {
            usleep(25000);
            continue;
        }
        break;
    }
    if (attempt > 24) {
        attempt = 24;
    }

    kmsgf("event=stage0_usb_hid_write tick=%d seq=%u code=%u result=%zd errno=%d attempts=%d",
        tick, (unsigned int)seq, (unsigned int)code, result, saved_errno, attempt);
    STAGE0_USB_PMSG_MARKER("event=usb_hid_write tick=%d seq=%u code=%u result=%zd errno=%d attempts=%d",
        tick, (unsigned int)seq, (unsigned int)code, result, saved_errno, attempt);
    return result == (ssize_t)sizeof(report) ? 0 : -1;
}

#if EXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS
static int stage0_usb_hid_status_pending_line = 0;
static unsigned char stage0_usb_hid_status_pending_seq = 0;

static void stage0_usb_hid_queue_status_reports(int tick, unsigned char seq) {
    stage0_capture_pre_keyboard_status("hid_status", tick);
    stage0_usb_hid_status_pending_seq = seq;
    stage0_usb_hid_status_pending_line = 1;
    kmsgf("event=stage0_usb_hid_status_queued tick=%d seq=%u lines=6",
        tick, (unsigned int)seq);
}

static int stage0_usb_hid_write_pending_status_report(int fd, int tick) {
    char status_line[64];
    int result;

    if (stage0_usb_hid_status_pending_line == 0) {
        return 0;
    }

    if (stage0_usb_hid_status_pending_line > 6) {
        result = stage0_usb_hid_write_report(
            fd, tick, stage0_usb_hid_status_pending_seq, 0x81, "ack status");
        if (result == 0) {
            kmsgf("event=stage0_usb_hid_status_done tick=%d seq=%u",
                tick, (unsigned int)stage0_usb_hid_status_pending_seq);
            stage0_usb_hid_status_pending_line = 0;
            return 1;
        }
        return -1;
    }

    stage0_format_pre_keyboard_status_line(
        status_line, sizeof(status_line), stage0_usb_hid_status_pending_line, "hid", 1);
    result = stage0_usb_hid_write_report(
        fd, tick, stage0_usb_hid_status_pending_seq, 0x81, status_line);
    if (result == 0) {
        kmsgf("event=stage0_usb_hid_status_line tick=%d seq=%u line=%d",
            tick,
            (unsigned int)stage0_usb_hid_status_pending_seq,
            stage0_usb_hid_status_pending_line);
        stage0_usb_hid_status_pending_line++;
        return 1;
    }

    return -1;
}
#endif

static int stage0_usb_hid_report_has_magic(const unsigned char *buffer, ssize_t length) {
    return length >= 6 &&
        buffer[0] == 'E' &&
        buffer[1] == 'X' &&
        buffer[2] == 'P' &&
        buffer[3] == 'O';
}

static void stage0_usb_hid_handle_command(
    int fd,
    int tick,
    const unsigned char *buffer,
    ssize_t length) {
    unsigned char seq = 0;
    unsigned char code = 0;
    char command[64];
    const char *command_name = "unknown";
    size_t command_length = 0;

    memset(command, 0, sizeof(command));
    if (stage0_usb_hid_report_has_magic(buffer, length)) {
        seq = buffer[4];
        code = buffer[5];
        if (length > 6) {
            command_length = (size_t)(length - 6);
            if (command_length > sizeof(command) - 1) {
                command_length = sizeof(command) - 1;
            }
            memcpy(command, buffer + 6, command_length);
            sanitize_text(command, (ssize_t)command_length);
        }
    } else {
        command_length = (size_t)length;
        if (command_length > sizeof(command) - 1) {
            command_length = sizeof(command) - 1;
        }
        memcpy(command, buffer, command_length);
        sanitize_text(command, (ssize_t)command_length);
    }

    if (code == 1 || strstr(command, "status") != 0) {
        command_name = "status";
    } else if (code == 2 || strstr(command, "reboot") != 0) {
        command_name = "reboot";
    } else if (code == 3 || strstr(command, "panic") != 0) {
        command_name = "panic";
    }

    kmsgf("event=stage0_usb_hid_command tick=%d seq=%u code=%u command=%s bytes=%zd data=%s",
        tick, (unsigned int)seq, (unsigned int)code, command_name, length, command);
    STAGE0_USB_PMSG_MARKER("event=usb_hid_command tick=%d seq=%u code=%u command=%s bytes=%zd",
        tick, (unsigned int)seq, (unsigned int)code, command_name, length);

    if (strcmp(command_name, "status") == 0) {
#if EXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS
        stage0_usb_hid_queue_status_reports(tick, seq);
#else
        stage0_usb_hid_write_report(fd, tick, seq, 0x81, "ack status");
#endif
        return;
    }

    if (strcmp(command_name, "reboot") == 0) {
        stage0_usb_hid_write_report(fd, tick, seq, 0x82, "ack reboot");
        sync();
        (void)reboot(RB_AUTOBOOT);
        return;
    }

    if (strcmp(command_name, "panic") == 0) {
        stage0_usb_hid_write_report(fd, tick, seq, 0x83, "ack panic");
        write_text_file("/proc/sys/kernel/sysrq", "1\n");
        write_text_file("/proc/sysrq-trigger", "c\n");
        return;
    }

    stage0_usb_hid_write_report(fd, tick, seq, 0x80, "ack unknown");
}

static void stage0_usb_hid_drain(int fd, int tick, const char *phase) {
    int seq;

    for (seq = 0; seq < 8; seq++) {
        unsigned char buffer[64];
        ssize_t result;
        int saved_errno;

        result = read(fd, buffer, sizeof(buffer));
        saved_errno = errno;
        if (result > 0) {
            kmsgf("event=stage0_usb_hid_read tick=%d phase=%s seq=%d bytes=%zd",
                tick, phase, seq, result);
            STAGE0_USB_PMSG_MARKER("event=usb_hid_read tick=%d phase=%s bytes=%zd",
                tick, phase, result);
            stage0_usb_hid_handle_command(fd, tick, buffer, result);
            continue;
        }

        if (seq == 0) {
            kmsgf("event=stage0_usb_hid_read tick=%d phase=%s result=%zd errno=%d",
                tick, phase, result, saved_errno);
        }
        break;
    }
}
#endif

static void stage0_usb_control_tick(int tick) {
#if EXPOSE_ENABLE_STAGE0_USB_GADGET_HID
    int fd;

    if (!stage0_usb_control_bound) {
        return;
    }

    fd = stage0_usb_hid_fd(tick);
    if (fd < 0) {
        return;
    }

    stage0_usb_hid_drain(fd, tick, "before_write");
#if EXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS
    if (stage0_usb_hid_write_pending_status_report(fd, tick) != 0) {
        stage0_usb_hid_drain(fd, tick, "after_write");
        return;
    }
#endif
    if (tick == 0 || tick % 5 == 0) {
        stage0_usb_hid_write_report(fd, tick, (unsigned char)(tick & 0xff), 0x10, "tick");
    }
    stage0_usb_hid_drain(fd, tick, "after_write");
#elif EXPOSE_ENABLE_STAGE0_USB_GADGET_NCM
    int net_count;

    if (!stage0_usb_control_bound) {
        return;
    }

    if (tick != 0 && tick % 5 != 0) {
        return;
    }

    net_count = count_dir_entries("stage0_usb_ncm_net", "/sys/class/net", 12);
    log_file_prefix("stage0_usb_ncm_udc_config", "/config/usb_gadget/expose/UDC", 64);
    log_file_prefix("stage0_usb_ncm_dev_addr", "/config/usb_gadget/expose/functions/ncm.usb0/dev_addr", 64);
    log_file_prefix("stage0_usb_ncm_host_addr", "/config/usb_gadget/expose/functions/ncm.usb0/host_addr", 64);
    kmsgf("event=stage0_usb_ncm_tick tick=%d net=%d", tick, net_count);
    STAGE0_USB_PMSG_MARKER("event=usb_ncm_tick tick=%d net=%d", tick, net_count);
#else
    char message[128];
    ssize_t result;
    int saved_errno;
    int fd;

    if (!stage0_usb_control_bound) {
        return;
    }

    fd = stage0_usb_console_fd(tick);
    if (fd < 0) {
        return;
    }

    stage0_usb_console_drain(fd, tick, "prewrite");

    snprintf(message, sizeof(message), "EXPOSE stage0 tick=%d command=status|reboot|panic\n", tick);
    result = write(fd, message, strlen(message));
    saved_errno = result < 0 ? errno : 0;
    kmsgf("event=stage0_usb_console_write tick=%d result=%zd errno=%d", tick, result, saved_errno);
    if (tick == 0 || tick % 5 == 0) {
        STAGE0_USB_PMSG_MARKER("event=usb_tty_write tick=%d result=%zd errno=%d",
            tick, result, saved_errno);
    }

    stage0_usb_console_drain(fd, tick, "postwrite");
#endif
}

static int run_stage0_usb_control_probe(int tick) {
    char udc_name[128];
    int udc_count;
    int gadget_count;

    kmsgf("event=stage0_usb_control_begin tick=%d bind=%d attempted=%d bound=%d",
        tick, EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND, stage0_usb_control_attempted,
        stage0_usb_control_bound);
    if (tick == 0 || !stage0_usb_control_attempted || stage0_usb_control_bound) {
        STAGE0_USB_PMSG_MARKER("event=usb_begin tick=%d attempted=%d bound=%d",
            tick, stage0_usb_control_attempted, stage0_usb_control_bound);
    }

    log_path_state("stage0_usb_sys_udc", "/sys/class/udc");
    udc_count = count_dir_entries("stage0_usb_sys_udc", "/sys/class/udc", 8);

#if EXPOSE_ENABLE_STAGE0_USB_ROLE_FORCE
    if (udc_count <= 0) {
        stage0_force_usb_device_role(tick);
        udc_count = count_dir_entries("stage0_usb_sys_udc_after_role_force", "/sys/class/udc", 8);
    }
#endif

    if (stage0_mount_configfs() != 0) {
        return 0;
    }

    log_path_state("stage0_usb_configfs", "/config");
    log_path_state("stage0_usb_gadget_root", "/config/usb_gadget");
    gadget_count = count_dir_entries("stage0_usb_gadget_root", "/config/usb_gadget", 8);
    kmsgf("event=stage0_usb_control_snapshot tick=%d udc=%d gadgets=%d",
        tick, udc_count, gadget_count);
    if (tick == 0 || !stage0_usb_control_attempted || stage0_usb_control_bound) {
        STAGE0_USB_PMSG_MARKER("event=usb_snapshot tick=%d udc=%d gadgets=%d",
            tick, udc_count, gadget_count);
    }

    if (udc_count <= 0 || stage0_first_dir_entry("/sys/class/udc", udc_name, sizeof(udc_name)) != 0) {
        kmsgf("event=stage0_usb_control_wait tick=%d reason=no_udc", tick);
        if (tick == 0 || tick == EXPOSE_STAGE0_DWELL_SECONDS || (tick % 5) == 0) {
            STAGE0_USB_PMSG_MARKER("event=usb_wait tick=%d reason=no_udc", tick);
        }
        return 0;
    }

    {
        char udc_state_path[192];

        kmsgf("event=stage0_usb_udc_selected tick=%d name=%s", tick, udc_name);
        STAGE0_USB_PMSG_MARKER("event=usb_udc tick=%d name=%s", tick, udc_name);
        if (snprintf(udc_state_path, sizeof(udc_state_path), "/sys/class/udc/%s/state", udc_name) <
                (int)sizeof(udc_state_path)) {
            log_file_prefix("stage0_usb_udc_state", udc_state_path, 64);
        }
    }

#if EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND
#if !EXPOSE_ENABLE_STAGE0_USB_GADGET_NCM && !EXPOSE_ENABLE_STAGE0_USB_GADGET_HID
    if (!stage0_usb_control_attempted) {
        (void)stage0_adopt_prebound_acm_gadget(udc_name);
    }
#endif
    if (!stage0_usb_control_attempted) {
        stage0_usb_control_attempted = 1;
        (void)stage0_bind_control_gadget(udc_name);
    }
    stage0_usb_control_tick(tick);
#else
    kmsgf("event=stage0_usb_bind_skipped reason=bind_disabled udc=%s", udc_name);
    STAGE0_USB_PMSG_MARKER("event=usb_bind result=disabled udc=%s", udc_name);
    stage0_usb_control_attempted = 1;
#endif

    return stage0_usb_control_attempted || stage0_usb_control_bound;
}
#endif

#if EXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS && !EXPOSE_ENABLE_STAGE0_USB_CONTROL
static const char *stage0_prekbd_poll_mode(void) {
#if EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF
    return "poll_no_handoff";
#elif EXPOSE_ENABLE_STAGE0_POLL_HANDOFF
    return "poll_handoff";
#else
    return "unknown";
#endif
}

static void stage0_copy_prekbd_dir_sample(
    char *buffer,
    size_t buffer_size,
    const char *path,
    int max_entries) {
    DIR *dir;
    struct dirent *entry;
    int count = 0;
    size_t used = 0;

    if (buffer_size == 0) {
        return;
    }
    buffer[0] = '\0';

    dir = opendir(path);
    if (dir == 0) {
        snprintf(buffer, buffer_size, "err%d", errno);
        return;
    }

    while ((entry = readdir(dir)) != 0 && count < max_entries) {
        int written;

        if (strcmp(entry->d_name, ".") == 0 || strcmp(entry->d_name, "..") == 0) {
            continue;
        }
        written = snprintf(buffer + used, buffer_size - used, "%s%s",
            count == 0 ? "" : ",", entry->d_name);
        if (written < 0 || (size_t)written >= buffer_size - used) {
            break;
        }
        used += (size_t)written;
        count++;
    }

    (void)closedir(dir);
    if (count == 0) {
        snprintf(buffer, buffer_size, "-");
    }
    buffer[buffer_size - 1] = '\0';
}

static int stage0_prekbd_path_exists(const char *path) {
    struct stat st;

    return stat(path, &st) == 0;
}

static int stage0_create_prekbd_char_node_from_sysfs(
    const char *label,
    const char *dev_path,
    const char *node_path,
    mode_t mode) {
    char dev_text[64];
    unsigned int major;
    unsigned int minor;

    if (read_small_file(dev_path, dev_text, sizeof(dev_text)) != 0 ||
            parse_major_minor(dev_text, &major, &minor) != 0) {
        kmsgf("event=stage0_probe_char_dev_failed label=%s path=%s errno=%d",
            label, dev_path, errno);
        return -1;
    }

    if (mknod(node_path, S_IFCHR | mode, makedev(major, minor)) == 0) {
        kmsgf("event=stage0_probe_char_node label=%s path=%s major=%u minor=%u result=ok",
            label, node_path, major, minor);
        return 0;
    }

    if (errno == EEXIST) {
        kmsgf("event=stage0_probe_char_node label=%s path=%s major=%u minor=%u result=exists",
            label, node_path, major, minor);
        return 0;
    }

    kmsgf("event=stage0_probe_char_node_failed label=%s path=%s major=%u minor=%u errno=%d",
        label, node_path, major, minor, errno);
    return -1;
}

// @ref LLP 0120#d1-display-path-decision-all-active-lanes - handoff probes still need display char nodes before payload dispatch.
static void stage0_capture_pre_keyboard_status(const char *reason, int tick) {
    int drm_count;
    int graphics_count;
    int dri_count;
    int fb0_sysfs;
    int fb0_dev;
    int card0_sysfs;
    int card0_dev;
    char drm_sample[32];
    char graphics_sample[24];
    char dri_sample[24];

    (void)mkdir("/dev/dri", 0755);
    (void)stage0_create_prekbd_char_node_from_sysfs(
        "fb0", "/sys/class/graphics/fb0/dev", "/dev/fb0", 0600);
    (void)stage0_create_prekbd_char_node_from_sysfs(
        "drm_card0", "/sys/class/drm/card0/dev", "/dev/dri/card0", 0600);
    (void)stage0_create_prekbd_char_node_from_sysfs(
        "tty0", "/sys/class/tty/tty0/dev", "/dev/tty0", 0600);
    (void)stage0_create_prekbd_char_node_from_sysfs(
        "tty1", "/sys/class/tty/tty1/dev", "/dev/tty1", 0600);

    drm_count = count_dir_entries("stage0_prekbd_drm", "/sys/class/drm", 8);
    graphics_count = count_dir_entries("stage0_prekbd_graphics", "/sys/class/graphics", 8);
    dri_count = count_dir_entries("stage0_prekbd_dev_dri", "/dev/dri", 4);
    fb0_sysfs = stage0_prekbd_path_exists("/sys/class/graphics/fb0") ? 1 : 0;
    fb0_dev = stage0_prekbd_path_exists("/dev/fb0") ? 1 : 0;
    card0_sysfs = stage0_prekbd_path_exists("/sys/class/drm/card0") ? 1 : 0;
    card0_dev = stage0_prekbd_path_exists("/dev/dri/card0") ? 1 : 0;
    stage0_copy_prekbd_dir_sample(drm_sample, sizeof(drm_sample), "/sys/class/drm", 3);
    stage0_copy_prekbd_dir_sample(graphics_sample, sizeof(graphics_sample), "/sys/class/graphics", 2);
    stage0_copy_prekbd_dir_sample(dri_sample, sizeof(dri_sample), "/dev/dri", 3);

#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
    stage0_marker_pre_keyboard_captured = 1;
    stage0_marker_pre_keyboard_tick = tick;
    stage0_marker_pre_keyboard_drm_count = drm_count;
    stage0_marker_pre_keyboard_graphics_count = graphics_count;
    stage0_marker_pre_keyboard_dri_count = dri_count;
    stage0_marker_pre_keyboard_fb0_sysfs = fb0_sysfs;
    stage0_marker_pre_keyboard_fb0_dev = fb0_dev;
    stage0_marker_pre_keyboard_card0_sysfs = card0_sysfs;
    stage0_marker_pre_keyboard_card0_dev = card0_dev;
    (void)snprintf(stage0_marker_pre_keyboard_drm_sample,
        sizeof(stage0_marker_pre_keyboard_drm_sample), "%s", drm_sample);
    (void)snprintf(stage0_marker_pre_keyboard_graphics_sample,
        sizeof(stage0_marker_pre_keyboard_graphics_sample), "%s", graphics_sample);
    (void)snprintf(stage0_marker_pre_keyboard_dri_sample,
        sizeof(stage0_marker_pre_keyboard_dri_sample), "%s", dri_sample);
#endif

    log_path_state("stage0_prekbd_sys_class_drm", "/sys/class/drm");
    log_path_state("stage0_prekbd_sys_class_graphics", "/sys/class/graphics");
    log_path_state("stage0_prekbd_dev_dri_card0", "/dev/dri/card0");
    kmsgf("event=stage0_pre_keyboard_status reason=%s tick=%d mode=%s drm=%d graphics=%d dri=%d fb0_sys=%d fb0_dev=%d card0_sys=%d card0_dev=%d",
        reason, tick, stage0_prekbd_poll_mode(), drm_count, graphics_count, dri_count,
        fb0_sysfs, fb0_dev, card0_sysfs, card0_dev);
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
    pmsg_markerf("event=pre_keyboard_status tick=%d drm=%d graphics=%d fb0=%d/%d card0=%d/%d",
        tick, drm_count, graphics_count, fb0_sysfs, fb0_dev, card0_sysfs, card0_dev);
    pmsg_markerf("event=pre_keyboard_samples tick=%d drm=%s graphics=%s dri=%s",
        tick, drm_sample, graphics_sample, dri_sample);
#endif
}
#endif

#if EXPOSE_ENABLE_STAGE0_INSPECT_BY_NAME || EXPOSE_ENABLE_STAGE0_STORAGE_PROBE
static void bytes_to_hex(const unsigned char *bytes, ssize_t byte_count, char *output, size_t output_size) {
    static const char alphabet[] = "0123456789abcdef";
    size_t out = 0;
    ssize_t i;

    if (output_size == 0) {
        return;
    }

    for (i = 0; i < byte_count && out + 2 < output_size; i++) {
        output[out++] = alphabet[(bytes[i] >> 4) & 0x0f];
        output[out++] = alphabet[bytes[i] & 0x0f];
    }
    output[out] = '\0';
}
#endif

#if EXPOSE_ENABLE_STAGE0_INSPECT_BY_NAME
static void inspect_stage0_block_path(const char *label, const char *path) {
    struct stat link_stat;
    struct stat target_stat;
    char link_target[192];
    unsigned char bytes[32];
    char hex[sizeof(bytes) * 2 + 1];
    ssize_t link_len;
    ssize_t read_len;
    int fd;

    if (lstat(path, &link_stat) != 0) {
        kmsgf("event=stage0_by_name_lstat_failed label=%s path=%s errno=%d", label, path, errno);
        return;
    }

    if (S_ISLNK(link_stat.st_mode)) {
        link_len = readlink(path, link_target, sizeof(link_target) - 1);
        if (link_len >= 0) {
            link_target[link_len] = '\0';
        } else {
            snprintf(link_target, sizeof(link_target), "<readlink-failed:%d>", errno);
        }
    } else {
        snprintf(link_target, sizeof(link_target), "<not-symlink>");
    }

    if (stat(path, &target_stat) != 0) {
        kmsgf("event=stage0_by_name_stat_failed label=%s path=%s link=%s errno=%d",
            label, path, link_target, errno);
        return;
    }

    kmsgf("event=stage0_by_name_stat label=%s path=%s link=%s mode=%o is_block=%d major=%u minor=%u",
        label, path, link_target, (unsigned int)(target_stat.st_mode & 07777),
        S_ISBLK(target_stat.st_mode) ? 1 : 0,
        (unsigned int)major(target_stat.st_rdev), (unsigned int)minor(target_stat.st_rdev));

    fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        kmsgf("event=stage0_by_name_open_failed label=%s path=%s link=%s errno=%d",
            label, path, link_target, errno);
        return;
    }

    read_len = read(fd, bytes, sizeof(bytes));
    (void)close(fd);
    if (read_len < 0) {
        kmsgf("event=stage0_by_name_read_failed label=%s path=%s link=%s errno=%d",
            label, path, link_target, errno);
        return;
    }

    bytes_to_hex(bytes, read_len, hex, sizeof(hex));
    kmsgf("event=stage0_by_name_read label=%s path=%s link=%s bytes=%zd hex=%s",
        label, path, link_target, read_len, hex);
}

static void inspect_stage0_by_name_targets(void) {
    static const struct {
        const char *label;
        const char *path;
    } targets[] = {
        { "boot", "/dev/block/by-name/boot" },
        { "init_boot", "/dev/block/by-name/init_boot" },
        { "vendor_boot", "/dev/block/by-name/vendor_boot" },
        { "misc", "/dev/block/by-name/misc" },
        { "metadata", "/dev/block/by-name/metadata" },
        { "super", "/dev/block/by-name/super" },
    };
    size_t i;

    kmsgf("event=stage0_by_name_inspect_begin targets=%zu", ARRAY_LEN(targets));
    for (i = 0; i < ARRAY_LEN(targets); i++) {
        inspect_stage0_block_path(targets[i].label, targets[i].path);
    }
    kmsgf("event=stage0_by_name_inspect_done targets=%zu", ARRAY_LEN(targets));
}
#endif

#if EXPOSE_ENABLE_STAGE0_STORAGE_PROBE
static unsigned int read_le32(const unsigned char *bytes) {
    return (unsigned int)bytes[0] |
        ((unsigned int)bytes[1] << 8) |
        ((unsigned int)bytes[2] << 16) |
        ((unsigned int)bytes[3] << 24);
}

static int read_stage0_file(const char *path, char *buffer, size_t buffer_size) {
    int fd;
    ssize_t read_len;

    if (buffer_size == 0) {
        return -1;
    }

    fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        return -1;
    }

    read_len = read(fd, buffer, buffer_size - 1);
    (void)close(fd);
    if (read_len < 0) {
        return -1;
    }

    buffer[read_len] = '\0';
    return 0;
}

static int parse_slot_suffix_from_text(const char *text, char *slot, size_t slot_size) {
    const char *key = "androidboot.slot_suffix";
    const char *cursor = strstr(text, key);
    size_t copied = 0;

    if (cursor == 0 || slot_size < 3) {
        return -1;
    }

    cursor += strlen(key);
    while (*cursor == ' ' || *cursor == '\t') {
        cursor++;
    }
    if (*cursor != '=') {
        return -1;
    }
    cursor++;
    while (*cursor == ' ' || *cursor == '\t' || *cursor == '"') {
        cursor++;
    }

    while (*cursor != '\0' && *cursor != '"' && *cursor != ' ' &&
            *cursor != '\t' && *cursor != '\n' && copied + 1 < slot_size) {
        slot[copied++] = *cursor++;
    }
    slot[copied] = '\0';

    if (strcmp(slot, "_a") != 0 && strcmp(slot, "_b") != 0) {
        return -1;
    }
    return 0;
}

static void get_stage0_slot_suffix(char *slot, size_t slot_size) {
    char buffer[4096];

    snprintf(slot, slot_size, "_a");
    if (read_stage0_file("/proc/bootconfig", buffer, sizeof(buffer)) == 0 &&
            parse_slot_suffix_from_text(buffer, slot, slot_size) == 0) {
        kmsgf("event=stage0_storage_slot suffix=%s source=/proc/bootconfig", slot);
        return;
    }

    if (read_stage0_file("/proc/cmdline", buffer, sizeof(buffer)) == 0 &&
            parse_slot_suffix_from_text(buffer, slot, slot_size) == 0) {
        kmsgf("event=stage0_storage_slot suffix=%s source=/proc/cmdline", slot);
        return;
    }

    kmsgf("event=stage0_storage_slot suffix=%s source=default", slot);
}

static void log_block_link_state(const char *label, const char *path) {
    struct stat st;
    char target[192];
    ssize_t target_len;

    target_len = readlink(path, target, sizeof(target) - 1);
    if (target_len >= 0) {
        target[target_len] = '\0';
    } else {
        snprintf(target, sizeof(target), "<not-symlink:%d>", errno);
    }

    if (stat(path, &st) != 0) {
        kmsgf("event=stage0_storage_stat_failed label=%s path=%s link=%s errno=%d",
            label, path, target, errno);
        return;
    }

    kmsgf("event=stage0_storage_stat label=%s path=%s link=%s is_block=%d major=%u minor=%u",
        label, path, target, S_ISBLK(st.st_mode) ? 1 : 0,
        (unsigned int)major(st.st_rdev), (unsigned int)minor(st.st_rdev));
}

static int read_block_at(const char *path, off_t offset, unsigned char *buffer, size_t buffer_size, ssize_t *read_len) {
    int fd;

    fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        return -1;
    }

    if (lseek(fd, offset, SEEK_SET) < 0) {
        (void)close(fd);
        return -1;
    }

    *read_len = read(fd, buffer, buffer_size);
    (void)close(fd);
    if (*read_len < 0) {
        return -1;
    }
    return 0;
}

static int parse_boot_like_partition(const char *label, const char *path) {
    unsigned char header[4096];
    char magic_hex[17];
    ssize_t read_len = 0;

    log_block_link_state(label, path);

    if (read_block_at(path, 0, header, sizeof(header), &read_len) != 0) {
        kmsgf("event=stage0_storage_read_failed label=%s path=%s offset=0 errno=%d",
            label, path, errno);
        return -1;
    }

    bytes_to_hex(header, read_len < 8 ? read_len : 8, magic_hex, sizeof(magic_hex));
    if (read_len >= 44 && memcmp(header, "ANDROID!", 8) == 0) {
        kmsgf("event=stage0_storage_boot_header label=%s path=%s magic=ANDROID kernel_size=%u ramdisk_size=%u os_version=0x%x header_size=%u header_version=%u bytes=%zd",
            label, path, read_le32(header + 8), read_le32(header + 12),
            read_le32(header + 16), read_le32(header + 20), read_le32(header + 40), read_len);
        return 1;
    }

    if (read_len >= 32 && memcmp(header, "VNDRBOOT", 8) == 0) {
        kmsgf("event=stage0_storage_vendor_boot_header label=%s path=%s magic=VNDRBOOT header_version=%u page_size=%u vendor_ramdisk_size=%u bytes=%zd",
            label, path, read_le32(header + 8), read_le32(header + 12),
            read_le32(header + 24), read_len);
        return 2;
    }

    kmsgf("event=stage0_storage_unknown_header label=%s path=%s bytes=%zd magic_hex=%s",
        label, path, read_len, magic_hex);
    return 0;
}

static int parse_super_partition(const char *path) {
    unsigned char buffer[64];
    char hex[33];
    ssize_t read_len = 0;

    log_block_link_state("super", path);
    if (read_block_at(path, 4096, buffer, sizeof(buffer), &read_len) != 0) {
        kmsgf("event=stage0_storage_super_read_failed path=%s offset=4096 errno=%d", path, errno);
        return -1;
    }

    bytes_to_hex(buffer, read_len < 16 ? read_len : 16, hex, sizeof(hex));
    kmsgf("event=stage0_storage_super_probe path=%s offset=4096 bytes=%zd magic_le=0x%x first16=%s",
        path, read_len, read_len >= 4 ? read_le32(buffer) : 0, hex);
    return read_len >= 4 ? (int)read_le32(buffer) : 0;
}

static int mount_stage0_metadata_ro(const char *target, int sample_limit);

static void try_mount_stage0_metadata(void) {
    const char *target = "/expose-metadata";
    int mounted;

    mounted = mount_stage0_metadata_ro(target, 16);
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
    stage0_marker_storage_metadata_mounted = mounted;
#endif
    if (mounted) {
        unmount_private_fs(target);
        (void)rmdir(target);
    }
}

static int mount_stage0_metadata_ro(const char *target, int sample_limit) {
    const char *source = "/dev/block/by-name/metadata";
    unsigned long flags = MS_RDONLY | MS_NOSUID | MS_NODEV | MS_NOEXEC;
    int ext4_errno = 0;
    int f2fs_errno = 0;

    log_block_link_state("metadata", source);
    (void)mkdir(target, 0755);

    if (mount(source, target, "ext4", flags, "noload") == 0) {
        kmsgf("event=stage0_storage_mount label=metadata source=%s target=%s type=ext4 flags=ro,noload result=ok",
            source, target);
        if (sample_limit >= 0) {
            log_dir_entries("stage0_metadata_root", target, sample_limit);
        }
        return 1;
    }
    ext4_errno = errno;

    if (mount(source, target, "f2fs", flags, "") == 0) {
        kmsgf("event=stage0_storage_mount label=metadata source=%s target=%s type=f2fs flags=ro result=ok",
            source, target);
        if (sample_limit >= 0) {
            log_dir_entries("stage0_metadata_root", target, sample_limit);
        }
        return 1;
    }
    f2fs_errno = errno;

    kmsgf("event=stage0_storage_mount_failed label=metadata source=%s target=%s ext4_errno=%d f2fs_errno=%d",
        source, target, ext4_errno, f2fs_errno);
    (void)rmdir(target);
    return 0;
}

static int try_mount_stage0_dsp(void) {
    const char *source = "/dev/block/by-name/dsp";
    const char *target = "/expose-dsp";
    unsigned long flags = MS_RDONLY | MS_NOSUID | MS_NODEV | MS_NOEXEC;
    int ext4_errno = 0;

    log_block_link_state("dsp", source);
    (void)mkdir(target, 0755);

    if (mount(source, target, "ext4", flags, "noload") == 0) {
        kmsgf("event=stage0_storage_mount label=dsp source=%s target=%s type=ext4 flags=ro,noload result=ok",
            source, target);
        log_dir_entries("stage0_dsp_root", target, 16);
        unmount_private_fs(target);
        (void)rmdir(target);
        return 1;
    }
    ext4_errno = errno;

    kmsgf("event=stage0_storage_mount_failed label=dsp source=%s target=%s ext4_errno=%d",
        source, target, ext4_errno);
    (void)rmdir(target);
    return 0;
}

static void run_stage0_storage_probe(void) {
    char slot[8];
    char path[128];

    get_stage0_slot_suffix(slot, sizeof(slot));
    kmsgf("event=stage0_storage_probe_begin slot=%s", slot);

    if (snprintf(path, sizeof(path), "/dev/block/by-name/boot%s", slot) < (int)sizeof(path)) {
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
        stage0_marker_storage_boot_header = parse_boot_like_partition("boot_slot", path);
#else
        (void)parse_boot_like_partition("boot_slot", path);
#endif
    }
    if (snprintf(path, sizeof(path), "/dev/block/by-name/init_boot%s", slot) < (int)sizeof(path)) {
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
        stage0_marker_storage_init_boot_header = parse_boot_like_partition("init_boot_slot", path);
#else
        (void)parse_boot_like_partition("init_boot_slot", path);
#endif
    }
    if (snprintf(path, sizeof(path), "/dev/block/by-name/vendor_boot%s", slot) < (int)sizeof(path)) {
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
        stage0_marker_storage_vendor_boot_header = parse_boot_like_partition("vendor_boot_slot", path);
#else
        (void)parse_boot_like_partition("vendor_boot_slot", path);
#endif
    }

#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
    stage0_marker_storage_super_magic = parse_super_partition("/dev/block/by-name/super");
#else
    (void)parse_super_partition("/dev/block/by-name/super");
#endif
    try_mount_stage0_metadata();
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
    stage0_marker_storage_dsp_mounted = try_mount_stage0_dsp();
#else
    (void)try_mount_stage0_dsp();
#endif

    kmsgf("event=stage0_storage_probe_done slot=%s", slot);
}

#if EXPOSE_ENABLE_STAGE0_CONTROL_PLANE
#if EXPOSE_ENABLE_STAGE0_PAYLOAD
static void run_stage0_payload(int metadata_mounted, int trigger_tick) {
    char *payload_argv[] = {
        (char *)EXPOSE_STAGE0_PAYLOAD_TOOL,
        (char *)EXPOSE_STAGE0_PAYLOAD_RC,
        0,
    };
    pid_t pid;
    int status = 0;
    int elapsed;
    int exited = 0;
    int timed_out = 0;

    kmsgf("event=stage0_payload_begin tool=%s rc=%s timeout_seconds=%d metadata_mounted=%d",
        EXPOSE_STAGE0_PAYLOAD_TOOL, EXPOSE_STAGE0_PAYLOAD_RC,
        EXPOSE_STAGE0_CONTROL_SECONDS, metadata_mounted);
#if EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND && !EXPOSE_ENABLE_STAGE0_USB_GADGET_NCM && \
        !EXPOSE_ENABLE_STAGE0_USB_GADGET_HID
    {
        int acm_fd = stage0_usb_console_prepare_payload_fd(trigger_tick);

        if (acm_fd >= 0) {
            char acm_fd_text[32];

            snprintf(acm_fd_text, sizeof(acm_fd_text), "%d", acm_fd);
            (void)setenv("EXPOSE_STAGE0_ACM_FD", acm_fd_text, 1);
            stage0_usb_console_markerf(trigger_tick,
                "event=stage0_payload_begin tool=%s rc=%s timeout=%d metadata=%d acm_fd=%d",
                EXPOSE_STAGE0_PAYLOAD_TOOL, EXPOSE_STAGE0_PAYLOAD_RC,
                EXPOSE_STAGE0_CONTROL_SECONDS, metadata_mounted, acm_fd);
        } else {
            stage0_usb_console_markerf(trigger_tick,
                "event=stage0_payload_begin tool=%s rc=%s timeout=%d metadata=%d acm_fd=-1",
                EXPOSE_STAGE0_PAYLOAD_TOOL, EXPOSE_STAGE0_PAYLOAD_RC,
                EXPOSE_STAGE0_CONTROL_SECONDS, metadata_mounted);
        }
    }
#endif
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
    pmsg_markerf("event=stage0_payload_begin timeout=%d metadata=%d",
        EXPOSE_STAGE0_CONTROL_SECONDS, metadata_mounted);
#endif

    pid = fork();
    if (pid < 0) {
        kmsgf("event=stage0_payload_fork_failed errno=%d", errno);
#if EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND && !EXPOSE_ENABLE_STAGE0_USB_GADGET_NCM && \
        !EXPOSE_ENABLE_STAGE0_USB_GADGET_HID
        stage0_usb_console_markerf(trigger_tick,
            "event=stage0_payload_fork_failed errno=%d", errno);
#endif
        return;
    }

    if (pid == 0) {
        execve(EXPOSE_STAGE0_PAYLOAD_TOOL, payload_argv, environ);
        _exit(127);
    }

    for (elapsed = 0; elapsed < EXPOSE_STAGE0_CONTROL_SECONDS; elapsed++) {
        pid_t result = waitpid(pid, &status, WNOHANG);

        if (result == pid) {
            exited = 1;
            break;
        }
        if (result < 0) {
            kmsgf("event=stage0_payload_wait_failed pid=%d errno=%d", (int)pid, errno);
#if EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND && !EXPOSE_ENABLE_STAGE0_USB_GADGET_NCM && \
        !EXPOSE_ENABLE_STAGE0_USB_GADGET_HID
            stage0_usb_console_markerf(trigger_tick,
                "event=stage0_payload_wait_failed pid=%d errno=%d", (int)pid, errno);
#endif
            return;
        }
        sleep(1);
    }

    if (!exited) {
        pid_t result = waitpid(pid, &status, WNOHANG);

        if (result == pid) {
            exited = 1;
        } else {
            timed_out = 1;
            (void)kill(pid, SIGKILL);
            if (waitpid(pid, &status, 0) == pid) {
                exited = 1;
            }
        }
    }

    if (exited && WIFEXITED(status)) {
        kmsgf("event=stage0_payload_exit pid=%d timed_out=%d status=%d elapsed_seconds=%d",
            (int)pid, timed_out, WEXITSTATUS(status), elapsed);
#if EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND && !EXPOSE_ENABLE_STAGE0_USB_GADGET_NCM && \
        !EXPOSE_ENABLE_STAGE0_USB_GADGET_HID
        stage0_usb_console_markerf(trigger_tick,
            "event=stage0_payload_exit pid=%d timed_out=%d status=%d elapsed=%d",
            (int)pid, timed_out, WEXITSTATUS(status), elapsed);
#endif
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
        pmsg_markerf("event=stage0_payload_exit timed_out=%d status=%d elapsed=%d",
            timed_out, WEXITSTATUS(status), elapsed);
#endif
    } else if (exited && WIFSIGNALED(status)) {
        kmsgf("event=stage0_payload_signal pid=%d timed_out=%d signal=%d elapsed_seconds=%d",
            (int)pid, timed_out, WTERMSIG(status), elapsed);
#if EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND && !EXPOSE_ENABLE_STAGE0_USB_GADGET_NCM && \
        !EXPOSE_ENABLE_STAGE0_USB_GADGET_HID
        stage0_usb_console_markerf(trigger_tick,
            "event=stage0_payload_signal pid=%d timed_out=%d signal=%d elapsed=%d",
            (int)pid, timed_out, WTERMSIG(status), elapsed);
#endif
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
        pmsg_markerf("event=stage0_payload_signal timed_out=%d signal=%d elapsed=%d",
            timed_out, WTERMSIG(status), elapsed);
#endif
    } else {
        kmsgf("event=stage0_payload_exit_unknown pid=%d timed_out=%d elapsed_seconds=%d",
            (int)pid, timed_out, elapsed);
#if EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND && !EXPOSE_ENABLE_STAGE0_USB_GADGET_NCM && \
        !EXPOSE_ENABLE_STAGE0_USB_GADGET_HID
        stage0_usb_console_markerf(trigger_tick,
            "event=stage0_payload_exit_unknown pid=%d timed_out=%d elapsed=%d",
            (int)pid, timed_out, elapsed);
#endif
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
        pmsg_markerf("event=stage0_payload_exit_unknown timed_out=%d elapsed=%d",
            timed_out, elapsed);
#endif
    }
}
#endif

static void run_stage0_payload_dispatch_delay(int trigger_tick) {
    int elapsed;

    if (EXPOSE_STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS <= 0) {
        return;
    }

    kmsgf("event=stage0_payload_dispatch_delay_begin seconds=%d trigger_tick=%d",
        EXPOSE_STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS, trigger_tick);
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
    pmsg_markerf("event=stage0_payload_dispatch_delay_begin seconds=%d tick=%d",
        EXPOSE_STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS, trigger_tick);
#endif
    for (elapsed = 0; elapsed < EXPOSE_STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS; elapsed++) {
#if EXPOSE_ENABLE_STAGE0_USB_CONTROL
        int delay_tick = trigger_tick + elapsed + 1;

        if (stage0_usb_control_bound) {
            stage0_usb_control_tick(delay_tick);
        } else {
            int usb_ready = run_stage0_usb_control_probe(delay_tick);

            if (elapsed == 0 || usb_ready ||
                    elapsed + 1 == EXPOSE_STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS ||
                    ((elapsed + 1) % 5) == 0) {
                kmsgf("event=stage0_payload_dispatch_delay_usb tick=%d elapsed=%d ready=%d bound=%d",
                    delay_tick, elapsed + 1, usb_ready, stage0_usb_control_bound);
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
                pmsg_markerf("event=payload_delay_usb tick=%d elapsed=%d ready=%d bound=%d",
                    delay_tick, elapsed + 1, usb_ready, stage0_usb_control_bound);
#endif
            }
        }
#endif
        if (elapsed == 0 || elapsed + 1 == EXPOSE_STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS ||
                ((elapsed + 1) % 5) == 0) {
            kmsgf("event=stage0_payload_dispatch_delay_tick elapsed=%d seconds=%d",
                elapsed + 1, EXPOSE_STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS);
        }
        sleep(1);
    }
    kmsgf("event=stage0_payload_dispatch_delay_done seconds=%d trigger_tick=%d",
        EXPOSE_STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS, trigger_tick);
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
    pmsg_markerf("event=stage0_payload_dispatch_delay_done seconds=%d tick=%d",
        EXPOSE_STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS, trigger_tick);
#endif
}

static void run_stage0_control_plane(int trigger_tick) {
    const char *metadata_target = "/expose-control-metadata";
    int metadata_mounted;
#if !EXPOSE_ENABLE_STAGE0_PAYLOAD
    int tick;
#endif

    (void)mkdir("/tmp/expose-control", 0755);
    metadata_mounted = mount_stage0_metadata_ro(metadata_target, 8);
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
    stage0_marker_control_metadata_mounted = metadata_mounted;
#endif

    kmsgf("event=stage0_control_begin seconds=%d metadata_mounted=%d tmp=/tmp/expose-control",
        EXPOSE_STAGE0_CONTROL_SECONDS, metadata_mounted);
#if EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND && !EXPOSE_ENABLE_STAGE0_USB_GADGET_NCM && \
        !EXPOSE_ENABLE_STAGE0_USB_GADGET_HID
    stage0_usb_console_markerf(trigger_tick,
        "event=stage0_control_begin trigger_tick=%d seconds=%d metadata=%d",
        trigger_tick, EXPOSE_STAGE0_CONTROL_SECONDS, metadata_mounted);
#endif

#if EXPOSE_ENABLE_STAGE0_PAYLOAD
    {
        int by_name_count;
        int metadata_count = -1;
        int tmp_count;

        run_stage0_payload_dispatch_delay(trigger_tick);
        run_stage0_payload(metadata_mounted, trigger_tick);
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
        stage0_capture_payload_result_markers();
#endif
        log_file_prefix("stage0_control_uptime", "/proc/uptime", 64);
        by_name_count = count_dir_entries("stage0_control_by_name", "/dev/block/by-name", 8);
        if (metadata_mounted) {
            metadata_count = count_dir_entries("stage0_control_metadata", metadata_target, 8);
        }
        tmp_count = count_dir_entries("stage0_control_tmp", "/tmp/expose-control", 16);
        kmsgf("event=stage0_control_payload_snapshot by_name=%d metadata_entries=%d tmp_entries=%d",
            by_name_count, metadata_count, tmp_count);
#if EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND && !EXPOSE_ENABLE_STAGE0_USB_GADGET_NCM && \
        !EXPOSE_ENABLE_STAGE0_USB_GADGET_HID
        stage0_usb_console_markerf(trigger_tick,
            "event=stage0_control_payload_snapshot by_name=%d metadata_entries=%d tmp_entries=%d",
            by_name_count, metadata_count, tmp_count);
#endif
    }
#else
    for (tick = 0; tick <= EXPOSE_STAGE0_CONTROL_SECONDS; tick++) {
        int by_name_count;
        int metadata_count = -1;
        int tmp_count;

        by_name_count = count_dir_entries("stage0_control_by_name", "/dev/block/by-name", tick == 0 ? 8 : 0);
        tmp_count = count_dir_entries("stage0_control_tmp", "/tmp/expose-control", tick == 0 ? 4 : 0);
        if (metadata_mounted) {
            metadata_count = count_dir_entries("stage0_control_metadata", metadata_target, tick == 0 ? 8 : 0);
        }

        if (tick == 0 || tick == EXPOSE_STAGE0_CONTROL_SECONDS) {
            log_file_prefix("stage0_control_uptime", "/proc/uptime", 64);
        }
        kmsgf("event=stage0_control_tick tick=%d by_name=%d metadata_entries=%d tmp_entries=%d",
            tick, by_name_count, metadata_count, tmp_count);

        if (tick < EXPOSE_STAGE0_CONTROL_SECONDS) {
            sleep(1);
        }
    }
#endif

    if (metadata_mounted) {
        unmount_private_fs(metadata_target);
    }
    (void)rmdir(metadata_target);
    (void)rmdir("/tmp/expose-control");

    kmsgf("event=stage0_control_done seconds=%d metadata_mounted=%d",
        EXPOSE_STAGE0_CONTROL_SECONDS, metadata_mounted);
#if EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND && !EXPOSE_ENABLE_STAGE0_USB_GADGET_NCM && \
        !EXPOSE_ENABLE_STAGE0_USB_GADGET_HID
    stage0_usb_console_markerf(trigger_tick,
        "event=stage0_control_done seconds=%d metadata=%d",
        EXPOSE_STAGE0_CONTROL_SECONDS, metadata_mounted);
#endif
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
    pmsg_markerf("event=stage0_control_done seconds=%d metadata=%d",
        EXPOSE_STAGE0_CONTROL_SECONDS, metadata_mounted);
#endif
}
#endif
#endif
#endif

#if EXPOSE_ENABLE_STAGE0_DWELL || EXPOSE_ENABLE_STAGE0_DWELL_HANDOFF
static void run_stage0_dwell_countdown(const char *exit_action) {
    int i;

    for (i = EXPOSE_STAGE0_DWELL_SECONDS; i > 0; i--) {
        if (i == EXPOSE_STAGE0_DWELL_SECONDS || i <= 5 || (i % 5) == 0) {
            kmsgf("event=stage0_dwell remaining=%d exit_action=%s", i, exit_action);
        }
        sleep(1);
    }
}
#endif

#if EXPOSE_ENABLE_STAGE0_EXIT_BOOTLOADER
// @ref LLP 0114#clear-persistent-no-handoff-autonomous-run - persistent no-handoff probes need a fastboot restore window
static int stage0_reboot_bootloader(const char *mode, const char *phase) {
    int rc;
    int saved_errno;

    kmsgf("event=stage0_exit mode=%s action=reboot_bootloader phase=%s", mode, phase);
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
    pmsg_markerf("event=stage0_exit mode=%s action=reboot_bootloader phase=%s", mode, phase);
#endif
    sync();
    rc = (int)syscall(SYS_reboot, LINUX_REBOOT_MAGIC1, LINUX_REBOOT_MAGIC2,
        LINUX_REBOOT_CMD_RESTART2, "bootloader");
    saved_errno = errno;
    if (rc == 0) {
        return 0;
    }

    kmsgf("event=stage0_exit_bootloader_failed mode=%s phase=%s errno=%d",
        mode, phase, saved_errno);
    return -1;
}
#endif

#if EXPOSE_ENABLE_STAGE0_DWELL || EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF_PANIC_EXIT
static void trigger_stage0_exit(const char *mode) {
#if EXPOSE_ENABLE_STAGE0_EXIT_BOOTLOADER
    (void)stage0_reboot_bootloader(mode, "before_cleanup");
#endif

    kmsgf("event=stage0_exit mode=%s action=sysrq_crash", mode);
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
    pmsg_markerf("event=stage0_exit mode=%s action=sysrq_crash", mode);
#endif
    write_text_file("/proc/sys/kernel/sysrq", "1\n");
    write_text_file("/proc/sysrq-trigger", "c\n");

    kmsgf("event=stage0_exit_fallback mode=%s action=reboot_auto", mode);
    sync();
    (void)reboot(RB_AUTOBOOT);

    kmsgf("event=stage0_exit_failed mode=%s errno=%d", mode, errno);
    for (;;) {
        sleep(30);
    }
}
#endif

#if EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF && !EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF_PANIC_EXIT
static void trigger_stage0_exit_after_cleanup(const char *mode) {
    int reboot_errno;

#if EXPOSE_ENABLE_STAGE0_EXIT_BOOTLOADER
    (void)stage0_reboot_bootloader(mode, "after_cleanup");
#endif

    kmsgf("event=stage0_exit mode=%s action=reboot_auto after_cleanup=1", mode);
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
    pmsg_markerf("event=stage0_exit mode=%s action=reboot_auto after_cleanup=1", mode);
#endif
    sync();
    (void)reboot(RB_AUTOBOOT);
    reboot_errno = errno;

    kmsgf("event=stage0_exit_fallback mode=%s action=sysrq_crash after_cleanup=1 reboot_errno=%d",
        mode, reboot_errno);
    (void)mount("proc", "/proc", "proc", MS_NOSUID | MS_NODEV | MS_NOEXEC, "");
    write_text_file("/proc/sys/kernel/sysrq", "1\n");
    write_text_file("/proc/sysrq-trigger", "c\n");

    kmsgf("event=stage0_exit_failed mode=%s errno=%d", mode, errno);
    for (;;) {
        sleep(30);
    }
}
#endif

#if EXPOSE_ENABLE_STAGE0_DWELL
static void run_stage0_dwell(void) {
    kmsgf("event=stage0_enter mode=no_handoff dwell_seconds=%d", EXPOSE_STAGE0_DWELL_SECONDS);

    (void)mount_stage0_filesystems();
    run_stage0_inventory();
    run_stage0_dwell_countdown("sysrq_crash");
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER
    publish_stage0_data_marker();
#endif
#if EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
    publish_stage0_boot_prop_marker();
#endif

    trigger_stage0_exit("no_handoff");
}
#endif

#if EXPOSE_ENABLE_STAGE0_DWELL_HANDOFF || EXPOSE_ENABLE_STAGE0_POLL_HANDOFF || \
        (EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF && !EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF_PANIC_EXIT)
static void unmount_stage0_fs(const char *target, int reset_kmsg_after) {
    if (umount2(target, MNT_DETACH) == 0) {
        kmsgf("event=stage0_umount target=%s result=ok", target);
        if (reset_kmsg_after) {
            reset_kmsg_fd();
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
            reset_pmsg_fd();
#endif
        }
        return;
    }

    kmsgf("event=stage0_umount_failed target=%s errno=%d", target, errno);
}

static void unmount_stage0_filesystems(struct stage0_mounts mounts) {
    if (mounts.tmp) {
        unmount_stage0_fs("/tmp", 0);
    }
    if (mounts.dev) {
        unmount_stage0_fs("/dev", 1);
    }
    if (mounts.sys) {
        unmount_stage0_fs("/sys", 0);
    }
    if (mounts.proc) {
        unmount_stage0_fs("/proc", 0);
    }
}
#endif

#if EXPOSE_ENABLE_STAGE0_DWELL_HANDOFF
static void run_stage0_dwell_handoff(void) {
    struct stage0_mounts mounts;

    kmsgf("event=stage0_enter mode=handoff dwell_seconds=%d", EXPOSE_STAGE0_DWELL_SECONDS);

    mounts = mount_stage0_filesystems();
#if EXPOSE_ENABLE_STAGE0_LOAD_VENDOR_MODULES
    load_stage0_vendor_modules();
#endif
    run_stage0_inventory();
    run_stage0_dwell_countdown("handoff");
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER
    publish_stage0_data_marker();
#endif
#if EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
    publish_stage0_boot_prop_marker();
#endif

    kmsgf("event=stage0_cleanup_begin mode=handoff");
    unmount_stage0_filesystems(mounts);
    kmsgf("event=stage0_cleanup_done mode=handoff");
}
#endif

#if EXPOSE_ENABLE_STAGE0_POLL_HANDOFF || EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF
static void run_stage0_poll(void) {
    struct stage0_mounts mounts;
    int tick;
    const char *mode =
#if EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF
        "poll_no_handoff";
#else
        "poll_handoff";
#endif
#if EXPOSE_ENABLE_STAGE0_INSPECT_BY_NAME
    int inspected_by_name = 0;
#endif
#if EXPOSE_ENABLE_STAGE0_STORAGE_PROBE
    int probed_storage = 0;
#endif
#if EXPOSE_ENABLE_STAGE0_CONTROL_PLANE
    int ran_control_plane = 0;
#endif
#if EXPOSE_ENABLE_STAGE0_USB_CONTROL
    int usb_control_ready = 0;
#endif
#if EXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS
    int pre_keyboard_status_recorded = 0;
#endif

    kmsgf("event=stage0_enter mode=%s poll_seconds=%d", mode, EXPOSE_STAGE0_DWELL_SECONDS);

    mounts = mount_stage0_filesystems();
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
    pmsg_markerf("event=stage0_enter mode=%s poll_seconds=%d tag=%s",
        mode, EXPOSE_STAGE0_DWELL_SECONDS, EXPOSE_INIT_TAG);
#endif
#if EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF && EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF_PANIC_EXIT
    (void)mounts;
#endif
#if EXPOSE_ENABLE_STAGE0_LOAD_VENDOR_MODULES
    load_stage0_vendor_modules();
#endif
    run_stage0_inventory();
#if EXPOSE_ENABLE_STAGE0_UFS_DRIVER_DIAG
    run_stage0_ufs_driver_diag("post_modules", -1);
#endif
#if EXPOSE_ENABLE_STAGE0_DISPLAY_DRIVER_DIAG
    run_stage0_display_driver_diag("post_modules", -1);
#endif

    for (tick = 0; tick <= EXPOSE_STAGE0_DWELL_SECONDS; tick++) {
        int sys_block_count;
        int dev_block_count;
        int by_name_count;
        int udc_count;
        int power_count;
#if EXPOSE_ENABLE_STAGE0_EXPLICIT_DEV
        struct explicit_block_scan scan;

        scan = create_block_nodes_from_sysfs(tick == 0 ? 4 : 0);
#endif
        sys_block_count = count_dir_entries("sys_class_block", "/sys/class/block", tick == 0 ? 8 : 0);
        dev_block_count = count_dir_entries("dev_block", "/dev/block", tick == 0 ? 8 : 0);
        by_name_count = count_dir_entries("dev_block_by_name", "/dev/block/by-name", tick == 0 ? 8 : 0);
        udc_count = count_dir_entries("sys_class_udc", "/sys/class/udc", tick == 0 ? 8 : 0);
        power_count = count_dir_entries("sys_class_power_supply", "/sys/class/power_supply", tick == 0 ? 8 : 0);
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
        stage0_marker_last_sys_block_count = sys_block_count;
        stage0_marker_last_dev_block_count = dev_block_count;
        stage0_marker_last_by_name_count = by_name_count;
        if (by_name_count > 0) {
            stage0_marker_by_name_seen = 1;
        }
#endif

#if EXPOSE_ENABLE_STAGE0_EXPLICIT_DEV
        kmsgf("event=stage0_poll tick=%d sys_block=%d dev_block=%d by_name=%d udc=%d power=%d synthesized=%d synthesized_by_name=%d synth_failures=%d",
            tick, sys_block_count, dev_block_count, by_name_count, udc_count, power_count,
            scan.nodes, scan.by_name, scan.failures);
#else
        kmsgf("event=stage0_poll tick=%d sys_block=%d dev_block=%d by_name=%d udc=%d power=%d",
            tick, sys_block_count, dev_block_count, by_name_count, udc_count, power_count);
#endif
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
        if (tick == 0 || tick == EXPOSE_STAGE0_DWELL_SECONDS) {
            pmsg_markerf("event=stage0_poll tick=%d by_name=%d udc=%d power=%d",
                tick, by_name_count, udc_count, power_count);
        }
#endif

#if EXPOSE_ENABLE_STAGE0_UFS_DRIVER_DIAG
        if (tick == 0 || tick == EXPOSE_STAGE0_DWELL_SECONDS) {
            run_stage0_ufs_driver_diag(tick == 0 ? "poll0" : "poll_final", tick);
        }
#endif
#if EXPOSE_ENABLE_STAGE0_DISPLAY_DRIVER_DIAG
        if (tick == 0 || tick == EXPOSE_STAGE0_DWELL_SECONDS) {
            run_stage0_display_driver_diag(tick == 0 ? "poll0" : "poll_final", tick);
        }
#endif

#if EXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS
        if (!pre_keyboard_status_recorded || tick == EXPOSE_STAGE0_DWELL_SECONDS) {
            stage0_capture_pre_keyboard_status(
                tick == EXPOSE_STAGE0_DWELL_SECONDS ? "poll_pre_handoff_final" : "poll_pre_usb_control",
                tick);
            pre_keyboard_status_recorded = 1;
        }
#endif

#if EXPOSE_ENABLE_STAGE0_INSPECT_BY_NAME
        if (!inspected_by_name && by_name_count > 0) {
            inspect_stage0_by_name_targets();
            inspected_by_name = 1;
        }
#endif

#if EXPOSE_ENABLE_STAGE0_STORAGE_PROBE
        if (!probed_storage && by_name_count > 0) {
            run_stage0_storage_probe();
            probed_storage = 1;
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
            stage0_marker_storage_probe_ran = 1;
#endif
        }
#endif

#if EXPOSE_ENABLE_STAGE0_USB_CONTROL
        if (!usb_control_ready) {
            usb_control_ready = run_stage0_usb_control_probe(tick);
        } else {
            stage0_usb_control_tick(tick);
        }
#endif

#if EXPOSE_ENABLE_STAGE0_CONTROL_PLANE
        // @ref LLP 0120#d3-display-up-per-lane — display payloads must not be skipped just because by-name storage is late.
        if (!ran_control_plane && (
#if EXPOSE_ENABLE_STAGE0_PAYLOAD
                    (by_name_count > 0 || tick >= 2)
#else
                    by_name_count > 0
#endif
                    )) {
#if EXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND && !EXPOSE_ENABLE_STAGE0_USB_GADGET_NCM && \
        !EXPOSE_ENABLE_STAGE0_USB_GADGET_HID
            stage0_usb_console_markerf(tick,
                "event=stage0_control_dispatch tick=%d by_name=%d usb_ready=%d",
                tick, by_name_count,
#if EXPOSE_ENABLE_STAGE0_USB_CONTROL
                usb_control_ready
#else
                -1
#endif
                );
#endif
            run_stage0_control_plane(tick);
            ran_control_plane = 1;
#if EXPOSE_ENABLE_STAGE0_DATA_MARKER || EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
            stage0_marker_control_plane_ran = 1;
#endif
        }
#endif

        if (tick < EXPOSE_STAGE0_DWELL_SECONDS) {
            sleep(1);
        }
    }

#if EXPOSE_ENABLE_STAGE0_INSPECT_BY_NAME
    if (!inspected_by_name) {
        kmsgf("event=stage0_by_name_inspect_skipped reason=no_by_name");
    }
#endif
#if EXPOSE_ENABLE_STAGE0_STORAGE_PROBE
    if (!probed_storage) {
        kmsgf("event=stage0_storage_probe_skipped reason=no_by_name");
    }
#endif
#if EXPOSE_ENABLE_STAGE0_CONTROL_PLANE
    if (!ran_control_plane) {
        kmsgf("event=stage0_control_skipped reason=no_by_name");
    }
#endif

#if EXPOSE_ENABLE_STAGE0_DATA_MARKER
    publish_stage0_data_marker();
#endif
#if EXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER
    publish_stage0_boot_prop_marker();
#endif

#if EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF && EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF_PANIC_EXIT
    kmsgf("event=stage0_no_handoff_exit_begin mode=%s exit_action=sysrq_crash before_cleanup=1", mode);
    trigger_stage0_exit(mode);
#else
    kmsgf("event=stage0_cleanup_begin mode=%s", mode);
#if EXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE
    pmsg_markerf("event=stage0_cleanup_begin mode=%s", mode);
#endif
#if EXPOSE_ENABLE_STAGE0_USB_CONTROL
    stage0_usb_cleanup_configfs();
#endif
    unmount_stage0_filesystems(mounts);
    kmsgf("event=stage0_cleanup_done mode=%s", mode);
#if EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF
    trigger_stage0_exit_after_cleanup(mode);
#endif
#endif
}
#endif

int main(int argc, char **argv) {
    char *stock_argv[64];
    int out_argc = 0;
    int i;

    kmsgf("event=entered native=1 argc=%d argv0=%s", argc,
        argc > 0 && argv[0] != 0 ? argv[0] : "<none>");

#if EXPOSE_ENABLE_PRIVATE_OBSERVATION
    run_private_observation();
#endif

#if EXPOSE_ENABLE_STAGE0_DWELL
    run_stage0_dwell();
#endif

#if EXPOSE_ENABLE_STAGE0_DWELL_HANDOFF
    run_stage0_dwell_handoff();
#endif

#if EXPOSE_ENABLE_STAGE0_POLL_HANDOFF || EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF
    run_stage0_poll();
#endif

    stock_argv[out_argc++] = (char *)EXPOSE_STOCK_INIT_ARG0;
    for (i = 1; i < argc && out_argc < (int)ARRAY_LEN(stock_argv) - 1; i++) {
        stock_argv[out_argc++] = argv[i];
    }
    stock_argv[out_argc] = 0;

    // @ref LLP 0116#progress-note-combined-common-gki--init_boot-wrapper-run-2026-04-29 - Pixel init_boot probes move stock /init aside and hand off to that explicit path.
    kmsgf("event=handoff target=%s argv0=%s argv_count=%d",
        EXPOSE_STOCK_INIT_PATH, EXPOSE_STOCK_INIT_ARG0, out_argc);
    execve(EXPOSE_STOCK_INIT_PATH, stock_argv, environ);

    kmsgf("event=exec_failed target=%s errno=%d", EXPOSE_STOCK_INIT_PATH, errno);
    for (;;) {
        sleep(30);
    }
}
