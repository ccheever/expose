// Native QRTR/QMI cellular control probe for the N-CLEAR rung-17 lane.
//
// This intentionally speaks the small wire subset needed to establish the
// modem boundary without Android RIL, Binder, or a borrowed telephony stack.
// It first records NAS registration, then asks WDS for its state and starts
// the installed 3GPP profile for IPv4. All output is line oriented so the
// stage-0 evidence wrapper can retain it without a shell or dynamic runtime.
//
// @ref LLP 0157#17-cellular-data — registration and bearer activation must be
// native QMI/QRTR evidence and cannot receive credit through Android services.

#define _GNU_SOURCE
#include <arpa/inet.h>
#include <endian.h>
#include <errno.h>
#include <fcntl.h>
#include <ifaddrs.h>
#include <limits.h>
#include <net/if.h>
#include <net/route.h>
#include <linux/if_addr.h>
#include <linux/if_link.h>
#include <linux/netlink.h>
#include <linux/qrtr.h>
#include <linux/rtc.h>
#include <linux/rtnetlink.h>
#include <poll.h>
#include <signal.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/socket.h>
#include <sys/ioctl.h>
#include <sys/time.h>
#include <sys/prctl.h>
#include <time.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>

#include "expose-qmi-pdc-wire.h"
#include "expose-qmi-imss-wire.h"
#include "expose-qmi-voice-wire.h"
#include "expose-qmi-wds-wire.h"
#include "expose-rung17b-data-wire.h"

#ifdef EXPOSE_RUNG17B_CALL_ENABLED
#include <expose-rung17b-target.generated.h>
#include "expose-rung17b-target-runtime.h"
#endif

#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
#include "expose-rung17b-peer-wire.h"
#endif

#if defined(EXPOSE_RUNG17B_PUBLIC_TEST_DIAL) && \
        !defined(EXPOSE_RUNG17B_CALL_ENABLED) && \
        !defined(EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY)
#error "a public call requires a generated call-ready rung17b target"
#endif
#if defined(EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY) && \
        (!defined(EXPOSE_RUNG17B_PUBLIC_TEST_DIAL) || \
         defined(EXPOSE_RUNG17B_CALL_ENABLED))
#error "the bootstrap-only diagnostic requires a disabled dial literal and forbids call-enabled target admission"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_POST_DFS_SETTINGS) && \
        !defined(EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY)
#error "the post-DFS IMS-owner settings read is diagnostic-only"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_POST_DFS_SETTINGS) && \
        defined(EXPOSE_RUNG17B_DIAGNOSTIC_WDS_POLICY_SETTINGS)
#error "diagnostic Current Settings experiments are mutually exclusive"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED) && \
        (!defined(EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY) || \
         !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_POST_DFS_SETTINGS))
#error "the passive IMS-owner connection experiment requires the no-dial post-DFS control"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS) && \
        (!defined(EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY) || \
         !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_POST_DFS_SETTINGS) || \
         !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED))
#error "the sole post-DFS settings experiment requires the passive no-dial control"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW) && \
        !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS)
#error "the fixed IMSA window requires the sole post-DFS no-dial experiment"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW_QUIET) && \
        !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW)
#error "the quiet IMSA arm requires the common fixed-window implementation"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY) && \
        (!defined(EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY) || \
         !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW) || \
         !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW_QUIET) || \
         !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUIET) || \
         !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS) || \
         !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_RESERVE) || \
         defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_SEND_ONCE))
#error "the WMS transport query requires the quiet, sole-owner, no-dial diagnostic"
#endif
#if defined(EXPOSE_RUNG17B_IMSS_REGISTRATION_ENABLE_EXPERIMENT) && \
        (!defined(EXPOSE_RUNG17B_PUBLIC_TEST_DIAL) || \
         !defined(EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY) || \
         defined(EXPOSE_RUNG17B_CALL_ENABLED) || \
         defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW) || \
         !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS) || \
         defined(EXPOSE_RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY))
#error "the IMSS enable edge requires the positive-admitting sole-owner no-dial path"
#endif
#if (defined(EXPOSE_RUNG17B_IMSS_REGISTRATION_ENABLE_RESERVE) || \
        defined(EXPOSE_RUNG17B_IMSS_REGISTRATION_ENABLE_SEND_ONCE)) && \
        !defined(EXPOSE_RUNG17B_IMSS_REGISTRATION_ENABLE_EXPERIMENT)
#error "an IMSS enable arm requires the common experiment package"
#endif
#if defined(EXPOSE_RUNG17B_IMSS_REGISTRATION_ENABLE_EXPERIMENT) && \
        ((!defined(EXPOSE_RUNG17B_IMSS_REGISTRATION_ENABLE_RESERVE) && \
          !defined(EXPOSE_RUNG17B_IMSS_REGISTRATION_ENABLE_SEND_ONCE)) || \
         (defined(EXPOSE_RUNG17B_IMSS_REGISTRATION_ENABLE_RESERVE) && \
          defined(EXPOSE_RUNG17B_IMSS_REGISTRATION_ENABLE_SEND_ONCE)))
#error "the IMSS enable edge requires exactly one reserve or send arm"
#endif
#if (defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUERY) || \
        defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUIET)) && \
        !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW)
#error "a fixed pre-window strategy requires the no-dial fixed diagnostic"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUERY) && \
        defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUIET)
#error "the pre-window query and quiet strategies are mutually exclusive"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW) && \
        (!defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW_QUIET) || \
         (!defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUERY) && \
          !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUIET)))
#error "v18 requires exactly one pre-window strategy and the quiet final window"
#endif
#if (defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_SEND_ONCE) || \
        defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_OMIT) || \
        defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_POLL24) || \
        defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_RESERVE24)) && \
        !defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE)
#error "a v19-v23 NAS strategy requires the common automatic-registration package"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_SEND_ONCE) && \
        defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_OMIT)
#error "v22 NAS automatic-registration strategies are mutually exclusive"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_POLL24) && \
        defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_RESERVE24)
#error "v23 NAS tail strategies are mutually exclusive"
#endif
#if (defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_POLL24) || \
        defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_RESERVE24)) && \
        (defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_SEND_ONCE) || \
         defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_OMIT))
#error "v23 rejects the v22 send/omit selector domain"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE) && \
        (!defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_SEND_ONCE) && \
         !defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_OMIT) && \
         !defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_POLL24) && \
         !defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_RESERVE24))
#error "the common NAS package requires exactly one v22 or v23 strategy"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE) && \
        (!defined(EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY) || \
         !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW) || \
         !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW_QUIET) || \
         !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUIET) || \
         defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUERY))
#error "v19-v23 require the quiet v18 PRE/final no-dial diagnostic"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_PRE_WINDOW_ENTRY_BLOCKER) && \
        (!defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE) || \
         (!defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_POLL24) && \
          !defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_RESERVE24)) || \
         defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_SEND_ONCE) || \
         defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_OMIT))
#error "v25 PRE-entry blocker projection requires exactly one v23 tail strategy"
#endif
#if (defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_RESERVE_LATE_RS_ONCE) || \
        defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_SEND_LATE_RS_ONCE)) && \
        !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE)
#error "a v26 IMS link-liveness strategy requires the common liveness package"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_RESERVE_LATE_RS_ONCE) && \
        defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_SEND_LATE_RS_ONCE)
#error "v26 IMS link-liveness strategies are mutually exclusive"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE) && \
        ((!defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_RESERVE_LATE_RS_ONCE) && \
          !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_SEND_LATE_RS_ONCE)) || \
         (defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_RESERVE_LATE_RS_ONCE) && \
          defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_SEND_LATE_RS_ONCE)))
#error "the common v26 IMS link-liveness package requires exactly one strategy"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE) && \
        (!defined(EXPOSE_RUNG17B_PUBLIC_TEST_DIAL) || \
         !defined(EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY) || \
         !defined(EXPOSE_RUNG17B_DIAGNOSTIC_PRE_WINDOW_ENTRY_BLOCKER) || \
         !defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE) || \
         !defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_RESERVE24) || \
         defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_POLL24) || \
         defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_SEND_ONCE) || \
         defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_OMIT))
#error "v26 IMS link liveness requires the fixed reserve-tail no-dial v25 package"
#endif
#if (defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF) || \
        defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_RETAIN_THROUGH_CONTINUITY)) && \
        !defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE)
#error "a v29 NAS owner-lifetime strategy requires the common owner package"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF) && \
        defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_RETAIN_THROUGH_CONTINUITY)
#error "v29 NAS owner-lifetime strategies are mutually exclusive"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE) && \
        ((!defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF) && \
          !defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_RETAIN_THROUGH_CONTINUITY)) || \
         (defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF) && \
          defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_RETAIN_THROUGH_CONTINUITY)))
#error "the common v29 NAS owner-lifetime package requires exactly one strategy"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE) && \
        (!defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE) || \
         !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_RESERVE_LATE_RS_ONCE) || \
         defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_SEND_LATE_RS_ONCE) || \
         !defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_RESERVE24) || \
         defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_POLL24))
#error "v29 NAS owner lifetime requires fixed reserve-tail and reserve-late-RS support"
#endif
#if (defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_RESERVE) || \
        defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_SEND_ONCE)) && \
        !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE)
#error "a v36 IMS WDS second-Start strategy requires the common package"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_RESERVE) && \
        defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_SEND_ONCE)
#error "v36 IMS WDS second-Start strategies are mutually exclusive"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE) && \
        ((!defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_RESERVE) && \
          !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_SEND_ONCE)) || \
         (defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_RESERVE) && \
          defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_SEND_ONCE)))
#error "the common v36 IMS WDS second-Start package requires exactly one strategy"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE) && \
        (!defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE) || \
         !defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF) || \
         defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_RETAIN_THROUGH_CONTINUITY) || \
         !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_RESERVE_LATE_RS_ONCE) || \
         !defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_RESERVE24))
#error "v36 requires fixed reserve-tail, reserve-late-RS, and close-at-cutoff support"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE) && \
        (!defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION) || \
         EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION != 1)
#error "the v36 second-Start package requires the closed rejection-class projection"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION) && \
        !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE)
#error "the v36 rejection-class projection requires the second-Start package"
#endif

#ifndef AF_QIPCRTR
#define AF_QIPCRTR 42
#endif
#ifndef QRTR_PORT_CTRL
#define QRTR_PORT_CTRL 0xfffffffeu
#endif
#ifndef QRTR_TYPE_NEW_SERVER
#define QRTR_TYPE_NEW_SERVER 4
#define QRTR_TYPE_NEW_LOOKUP 10
#endif

static int qmi_evidence_fd = -1;

static int qmi_init_evidence(void) {
    const char *fd_text = getenv("EXPOSE_STAGE0_ACM_FD");
    char *end = NULL;
    long fd_value;
    int flags;

    qmi_evidence_fd = -1;
#ifdef EXPOSE_RUNG17B_CALL_ENABLED
    if (fd_text == NULL || strcmp(fd_text, "3") != 0) {
        errno = ENOTCONN;
        return -1;
    }
#else
    if (fd_text == NULL || *fd_text == '\0') return 0;
#endif
    errno = 0;
    fd_value = strtol(fd_text, &end, 10);
    if (errno != 0 || end == fd_text || *end != '\0' || fd_value < 0 ||
            fd_value > INT32_MAX ||
#ifdef EXPOSE_RUNG17B_CALL_ENABLED
            fd_value != 3 ||
#endif
            fcntl((int)fd_value, F_GETFD) < 0 ||
            (flags = fcntl((int)fd_value, F_GETFL)) < 0 ||
            (flags & O_ACCMODE) != O_RDWR) {
        errno = ENOTCONN;
        return -1;
    }
    qmi_evidence_fd = (int)fd_value;
    return 0;
}

static int qmi_printf(const char *format, ...) {
    va_list output_args;
    va_list evidence_args;
    int result;

    va_start(output_args, format);
    va_copy(evidence_args, output_args);
    result = vprintf(format, output_args);
    va_end(output_args);
    (void)fflush(stdout);
    if (qmi_evidence_fd >= 0)
        (void)vdprintf(qmi_evidence_fd, format, evidence_args);
    va_end(evidence_args);
    return result;
}

static int qmi_puts(const char *text) {
    return qmi_printf("%s\n", text);
}

static int qmi_putchar(int character) {
    return qmi_printf("%c", character);
}

#define printf qmi_printf
#define puts qmi_puts
#define putchar qmi_putchar

struct qmi_header {
    uint8_t type;
    uint16_t transaction;
    uint16_t message;
    uint16_t length;
} __attribute__((packed));

struct qmi_client {
    int fd;
    uint32_t service;
    uint32_t node;
    uint32_t port;
    uint16_t transaction;
};

static uint8_t provisioning_slot;
static uint8_t provisioning_aid[32];
static size_t provisioning_aid_length;
static struct qmi_client retained_wds_client = { .fd = -1 };
static uint32_t retained_wds_packet_data_handle;
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
struct wds_continuity_guard {
    int owner_fd;
    uint32_t packet_data_handle;
    struct expose_qmi_wds_continuity wire;
    int armed;
};

static int retained_admin_wds_ipv4_fd = -1;
static int retained_admin_wds_ipv6_fd = -1;
static int retained_ims_wds_ipv4_fd = -1;
static int retained_ims_wds_fd = -1;
struct runtime_wds_profile_resolution {
    uint8_t ims;
    uint8_t admin;
    uint8_t internet;
    unsigned int ready;
};
static struct runtime_wds_profile_resolution runtime_wds_profiles;
static volatile sig_atomic_t qmi_stop_requested;
static struct wds_continuity_guard retained_wds_guard;

static int prove_general_data_phase(const char *phase, int call_id_present,
    uint8_t call_id);

static void qmi_stop_handler(int signal_number) {
    (void)signal_number;
    qmi_stop_requested = 1;
}

static int qmi_install_stop_handlers(void) {
    struct sigaction action;

    memset(&action, 0, sizeof(action));
    action.sa_handler = qmi_stop_handler;
    if (sigemptyset(&action.sa_mask) != 0 ||
            sigaction(SIGTERM, &action, NULL) != 0 ||
            sigaction(SIGINT, &action, NULL) != 0)
        return -1;
    return 0;
}
#endif
static int retained_dpm_fd = -1;
static int retained_wda_fd = -1;
static struct qmi_client ipa_filter_client = { .fd = -1 };

// These are the complete TLV bodies of the three service-49 message 0x0037
// requests observed between stock IPA initialization and its mux-3 IPv4 WDS
// client. They install the Q6-side default and bearer filters that connect the
// AP IPA pipes to the modem data path; Linux rmnet setup alone cannot create
// this state.
// @ref LLP 0157#17-cellular-data — native data must reproduce the stock IPA
// extended-filter handoff without importing IPACM or another Android daemon.
static const char stock_ipa_default_filter_hex[] =
    "10b502040200000002800000010600000000000000000000000000000000000000000000000000000000000000000000"
    "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    "000000000000000000000000000103000000010c00000001ff0000000000000001020000000800000000000000000000"
    "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    "000000000000000000000000000118ffc00000000000000000000000000000fec0000000000000000000000000000000"
    "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000300000001"
    "0c00000001ff000000000000000102000000080000000000000000000000000000000000000000000000000000000000"
    "0000000000000000000000000000000000000000000000000000000000000000000000000000000000000118ffc00000"
    "000000000000000000000000fe8000000000000000000000000000000000000000000000000000000000000000000000"
    "00000000000000000000000000000000000000000000000003000000010c00000001ff00000000000000010200000008"
    "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    "00000000000000000000000000000000000000000000000118ff000000000000000000000000000000ff000000000000"
    "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    "000000000003000000010c00000001ff0000000000000001";

static const char stock_ipa_bearer_filter_hex[] =
    "100f04060100000020000000000000000000000000000000000110ffffffffffffffff00000000000000000000000000"
    "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    "000000000000000000000000000003000000010c00000001ff0000000000000001010000002000000000000000000000"
    "0000000000000110000000f0000000e00000000000000000000000000000000000000000000000000000000000000000"
    "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000300000001"
    "0c00000001ff000000000000000102000000028000000106000000000000000000000000000000000000000000000000"
    "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    "00000000000000000000000000000000000000000000000103000000010c00000001ff00000000000000010200000008"
    "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    "00000000000000000000000000000000000000000000000118ffc00000000000000000000000000000fec00000000000"
    "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    "000000000003000000010c00000001ff0000000000000001020000000800000000000000000000000000000000000000"
    "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    "000000000118ffc00000000000000000000000000000fe80000000000000000000000000000000000000000000000000"
    "0000000000000000000000000000000000000000000000000000000000000000000003000000010c00000001ff000000"
    "000000000102000000080000000000000000000000000000000000000000000000000000000000000000000000000000"
    "0000000000000000000000000000000000000000000000000000000000000000000118ff000000000000000000000000"
    "000000ff0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    "00000000000000000000000000000003000000010c00000001ff0000000000000001";

#define CELLULAR_BASE_INTERFACE "rmnet_ipa0"
#ifdef EXPOSE_RUNG17B_CALL_ENABLED
#define CELLULAR_DATA_INTERFACE EXPOSE_RUNG17B_INTERNET_WDS_INTERFACE
#define CELLULAR_IMS_INTERFACE EXPOSE_RUNG17B_IMS_WDS_INTERFACE
#define EXPOSE_QMI_INTERNET_WDS_BINDING EXPOSE_RUNG17B_INTERNET_WDS_BINDING
#define EXPOSE_QMI_INTERNET_WDS_MUX EXPOSE_RUNG17B_INTERNET_WDS_MUX
#define EXPOSE_QMI_INTERNET_WDS_FAMILY EXPOSE_RUNG17B_INTERNET_WDS_FAMILY
#define EXPOSE_QMI_INTERNET_WDS_PROFILE EXPOSE_RUNG17B_INTERNET_WDS_PROFILE
#define EXPOSE_QMI_INTERNET_WDS_APN EXPOSE_RUNG17B_INTERNET_WDS_APN
#define EXPOSE_QMI_PROVISIONED_BINDING EXPOSE_RUNG17B_QMI_VOICE_BINDING
#if EXPOSE_RUNG17B_QMI_VOICE_BINDING != 1 || \
        EXPOSE_RUNG17B_QMI_NAS_BINDING != 1 || \
        EXPOSE_RUNG17B_QMI_DSD_BINDING != 1 || \
        EXPOSE_RUNG17B_QMI_IMSS_BINDING != 1 || \
        EXPOSE_RUNG17B_QMI_IMSA_BINDING != 1
#error "the current native call topology supports only an explicitly attested binding-1 tuple"
#endif
_Static_assert(EXPOSE_RUNG17B_TARGET_CALL_READY == 1,
    "a call build requires a call-ready target contract");
_Static_assert(EXPOSE_RUNG17B_UIM_PHYSICAL_SLOT == 2,
    "the current UIM parser/activation topology supports physical slot 2 only");
_Static_assert(EXPOSE_RUNG17B_UIM_SESSION_TYPE == 2,
    "the current UIM activation topology supports secondary GW provisioning only");
_Static_assert(EXPOSE_RUNG17B_UIM_APPLICATION_TYPE == 2,
    "the current UIM activation topology supports an attested USIM application only");
_Static_assert(EXPOSE_RUNG17B_IMSA_REGISTRATION == 2 &&
    EXPOSE_RUNG17B_IMSA_REGISTRATION_TECHNOLOGY == 1 &&
    EXPOSE_RUNG17B_IMSA_VOICE_SERVICE == 2 &&
    EXPOSE_RUNG17B_IMSA_VOICE_TECHNOLOGY == 1,
    "the current IMSA readiness parser supports registered/available WWAN only");
_Static_assert(EXPOSE_RUNG17B_ADMIN_WDS_BINDING == 0xff &&
    EXPOSE_RUNG17B_ADMIN_WDS_MUX == 1 &&
    EXPOSE_RUNG17B_ADMIN_WDS_FAMILY == 6 &&
    EXPOSE_RUNG17B_ADMIN_WDS_EXTENDED_TECHNOLOGY == 0x8888 &&
    EXPOSE_RUNG17B_ADMIN_WDS_CALL_TYPE == 1,
    "the current native Verizon administration PDN tuple is fixed by trace evidence");
_Static_assert(EXPOSE_RUNG17B_IMS_WDS_BINDING == 2 &&
    EXPOSE_RUNG17B_IMS_WDS_QOS_BINDING == 2 &&
    EXPOSE_RUNG17B_IMS_WDS_MUX == 2 &&
    EXPOSE_RUNG17B_IMS_WDS_FAMILY == 6 &&
    EXPOSE_RUNG17B_IMS_WDS_PROFILE_3GPP == 1 &&
    EXPOSE_RUNG17B_IMS_WDS_PROFILE_3GPP2 == 0xff &&
    EXPOSE_RUNG17B_IMS_WDS_CALL_TYPE == 1 &&
    EXPOSE_RUNG17B_IMS_WDS_ROUTE == 2,
    "the current native Verizon IMS PDN tuple is fixed by trace evidence");
_Static_assert(EXPOSE_RUNG17B_INTERNET_WDS_BINDING == 2 &&
    EXPOSE_RUNG17B_INTERNET_WDS_MUX == 3 &&
    EXPOSE_RUNG17B_INTERNET_WDS_FAMILY == 4 &&
    EXPOSE_RUNG17B_INTERNET_WDS_PROFILE == 1,
    "the current native Internet PDN tuple is fixed by trace evidence");
#else
#define CELLULAR_DATA_INTERFACE "rmnet_data2"
#define CELLULAR_IMS_INTERFACE "rmnet_data1"
#define EXPOSE_QMI_INTERNET_WDS_BINDING 1u
#define EXPOSE_QMI_INTERNET_WDS_MUX 3u
#define EXPOSE_QMI_INTERNET_WDS_FAMILY 4u
#define EXPOSE_QMI_INTERNET_WDS_PROFILE 1u
#define EXPOSE_QMI_INTERNET_WDS_APN "fast.t-mobile.com"
#define EXPOSE_QMI_PROVISIONED_BINDING 0u
#endif
/* Stage-1 T-Mobile discovery checkpoint: decouple the native VoLTE call from
 * the general internet-data proof. The call rides the IMS bearer (mux 2, IPv6);
 * T-Mobile's general IPv4 data needs 464XLAT/CLAT (a separate rung-17
 * subsystem), so proving throughput is deferred. Active only in the discovery-
 * dial arm; the credited build (no DISCOVERY_DIAL) still requires general data. */
#ifdef EXPOSE_RUNG17B_DISCOVERY_DIAL
#define EXPOSE_RUNG17B_TMOBILE_STAGE1_SKIP_GENERAL_DATA 1
#endif
#define CELLULAR_NETWORK_PATH "/tmp/expose-control/rung17-cellular-network.txt"
#define CELLULAR_UI_PROOF_PATH "/tmp/expose-control/rung17-cellular-fetch-input-proof.txt"

#ifdef EXPOSE_RUNG17B_CALL_ENABLED
static int validate_compiled_call_target(void) {
    int valid =
        strcmp(EXPOSE_RUNG17B_TARGET_PRODUCT, "FroggerPro") == 0 &&
        strcmp(EXPOSE_RUNG17B_TARGET_MODEL, "A069P") == 0 &&
        strcmp(EXPOSE_RUNG17B_CARRIER_PLMN, "311480") == 0 &&
        strcmp(EXPOSE_RUNG17B_CARRIER_LABEL, "Verizon") == 0 &&
        strcmp(EXPOSE_RUNG17B_ADMIN_WDS_APN, "VZWADMIN") == 0 &&
        strcmp(EXPOSE_RUNG17B_IMS_WDS_INTERFACE, "rmnet_data1") == 0 &&
        strcmp(EXPOSE_RUNG17B_IMS_WDS_APN_TLV_POLICY, "absent") == 0 &&
        strcmp(EXPOSE_RUNG17B_IMS_WDS_EXPECTED_APN, "VZWIMS") == 0 &&
        strcmp(EXPOSE_RUNG17B_INTERNET_WDS_INTERFACE, "rmnet_data2") == 0 &&
        strcmp(EXPOSE_RUNG17B_INTERNET_WDS_APN, "VZWINTERNET") == 0;

    printf("rung17b_target component=qmi topology_supported=%d identity_runtime_check=pending\n",
        valid);
    return valid ? 0 : 1;
}
#endif

#define RMNET_IOCTL_EXTENDED 0x000089fdUL
#define RMNET_IOCTL_EXTENDED_V2 0x000089feUL
#define RMNET_IOCTL_GET_SUPPORTED_FEATURES 0x0000U
#define RMNET_IOCTL_SET_MRU 0x0001U
#define RMNET_IOCTL_GET_EPID 0x0003U
#define RMNET_IOCTL_ADD_MUX_CHANNEL 0x0005U
#define RMNET_IOCTL_GET_EP_PAIR 0x0010U
#define RMNET_IOCTL_GET_SG_SUPPORT 0x0017U
#define RMNET_IOCTL_GET_EPID_LL 0x0021U
#define RMNET_IOCTL_GET_EP_PAIR_LL 0x0022U
#define RMNET_IOCTL_SET_EGRESS_DATA_FORMAT_V2 0x0000U
#define RMNET_IOCTL_SET_INGRESS_DATA_FORMAT_V2 0x0001U

#define RMNET_EGRESS_DEFAULT 0U
#define RMNET_EGRESS_LOW_LAT_CTRL 1U
#define RMNET_EGRESS_LOW_LAT_DATA 2U
#define RMNET_INGRESS_COALS 0U
#define RMNET_INGRESS_DEFAULT 1U
#define RMNET_INGRESS_LOW_LAT_CTRL 2U
#define RMNET_INGRESS_LOW_LAT_DATA 3U
#define IPA_PIPE_SETUP_FAILURE 1U

struct rmnet_ioctl_extended {
    uint32_t extended_ioctl;
    union {
        uint32_t data;
        int8_t if_name[IFNAMSIZ];
        struct {
            uint32_t mux_id;
            int8_t vchannel_name[IFNAMSIZ];
        } rmnet_mux_val;
        struct {
            uint32_t consumer_pipe_num;
            uint32_t producer_pipe_num;
        } ipa_ep_pair;
        struct {
            uint32_t reserved;
            uint32_t agg_size;
            uint32_t agg_count;
        } ingress_format;
    } value;
};

struct rmnet_egress_param {
    uint32_t egress_ep_type;
    uint32_t pipe_setup_status;
    uint32_t cs_offload_en;
    uint32_t aggr_en;
    uint32_t ulso_en;
    uint32_t ipid_min_max_idx;
    uint32_t int_modt;
    uint32_t int_modc;
};

struct rmnet_ingress_param {
    uint32_t ingress_ep_type;
    uint32_t pipe_setup_status;
    uint32_t cs_offload_en;
    uint32_t buff_size;
    uint32_t agg_byte_limit;
    uint32_t agg_time_limit;
    uint32_t agg_pkt_limit;
    uint32_t int_modt;
    uint32_t int_modc;
    uint32_t padding;
};

struct rmnet_format_v2 {
    uint64_t param_ptr;
    uint32_t param_size;
    uint32_t number_of_eps;
};

struct rmnet_ioctl_extended_v2 {
    uint64_t ioctl_ptr;
    uint32_t ioctl_data_size;
    uint32_t extended_v2_ioctl_type;
};

struct wds_ipv4_settings {
    uint32_t address;
    uint32_t gateway;
    uint32_t netmask;
    uint32_t dns_primary;
    uint32_t dns_secondary;
    uint32_t mtu;
    unsigned int present;
};

static struct wds_ipv4_settings wds_ipv4;

struct wds_ipv6_settings {
    struct in6_addr address;
    struct in6_addr gateway;
    struct in6_addr dns_primary;
    struct in6_addr dns_secondary;
    uint8_t prefix_length;
    uint8_t gateway_prefix_length;
    uint32_t mtu;
    unsigned int present;
};

#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
static struct wds_ipv6_settings wds_ipv6;
#endif

static uint16_t get_le16(const void *ptr) {
    const uint8_t *p = ptr;
    return (uint16_t)p[0] | ((uint16_t)p[1] << 8);
}

#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
static uint32_t get_le32(const void *ptr) {
    const uint8_t *p = ptr;
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
        ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}
#endif

static void put_le16(void *ptr, uint16_t value) {
    uint8_t *p = ptr;
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
}

static void put_le32(void *ptr, uint32_t value) {
    uint8_t *p = ptr;
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

static void put_le64(void *ptr, uint64_t value) {
    uint8_t *p = ptr;
    unsigned int byte;

    for (byte = 0; byte < 8; byte++)
        p[byte] = (uint8_t)(value >> (byte * 8));
}

static volatile sig_atomic_t syshealth_stop_requested;

static void handle_syshealth_stop(int signal_number) {
    (void)signal_number;
    syshealth_stop_requested = 1;
}

static int run_syshealth_server(void) {
    struct sockaddr_qrtr local;
    struct sockaddr_qrtr control;
    struct qrtr_ctrl_pkt publish;
    socklen_t local_length = sizeof(local);
    struct timeval timeout = { .tv_sec = 30, .tv_usec = 0 };
    uint8_t request[256];
    uint8_t response[14];
    int fd;
    unsigned int handled = 0;
    unsigned int idle = 0;

    fd = socket(AF_QIPCRTR, SOCK_DGRAM | SOCK_CLOEXEC, 0);
    if (fd < 0 || setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &timeout,
            sizeof(timeout)) != 0) {
        printf("syshealth result=socket-failed errno=%d\n", errno);
        if (fd >= 0) close(fd);
        return 1;
    }
    memset(&local, 0, sizeof(local));
    if (getsockname(fd, (struct sockaddr *)&local, &local_length) != 0) {
        printf("syshealth result=getname-failed errno=%d\n", errno);
        close(fd);
        return 1;
    }
    memset(&publish, 0, sizeof(publish));
    publish.cmd = htole32(QRTR_TYPE_NEW_SERVER);
    publish.server.service = htole32(60);
    publish.server.instance = htole32(1);
    memset(&control, 0, sizeof(control));
    control.sq_family = AF_QIPCRTR;
    control.sq_node = local.sq_node;
    control.sq_port = QRTR_PORT_CTRL;
    if (sendto(fd, &publish, sizeof(publish), 0,
            (struct sockaddr *)&control, sizeof(control)) !=
            (ssize_t)sizeof(publish)) {
        printf("syshealth result=publish-failed errno=%d\n", errno);
        close(fd);
        return 1;
    }
    printf("syshealth result=published service=60 version=1 instance=0 node=%u port=%u\n",
        local.sq_node, local.sq_port);

    while (!syshealth_stop_requested && idle < 3 && handled < 8) {
        struct sockaddr_qrtr remote;
        socklen_t remote_length = sizeof(remote);
        ssize_t length;
        uint16_t message;

        memset(&remote, 0, sizeof(remote));
        length = recvfrom(fd, request, sizeof(request), 0,
            (struct sockaddr *)&remote, &remote_length);
        if (length < 0) {
            if (errno == EAGAIN || errno == EWOULDBLOCK) {
                idle++;
                continue;
            }
            if (errno == EINTR) continue;
            printf("syshealth result=receive-failed errno=%d handled=%u\n",
                errno, handled);
            close(fd);
            return 1;
        }
        if ((size_t)length < sizeof(struct qmi_header) || request[0] != 0)
            continue;
        message = get_le16(request + 3);
        memset(response, 0, sizeof(response));
        response[0] = 2;
        memcpy(response + 1, request + 1, 4);
        put_le16(response + 5, 7);
        response[7] = 2;
        put_le16(response + 8, 4);
        put_le16(response + 10, 0);
        put_le16(response + 12, 0);
        if (sendto(fd, response, sizeof(response), 0,
                (struct sockaddr *)&remote, sizeof(remote)) !=
                (ssize_t)sizeof(response)) {
            printf("syshealth message=0x%04x request_bytes=%zd result=reply-failed errno=%d\n",
                message, length, errno);
            continue;
        }
        handled++;
        idle = 0;
        printf("syshealth message=0x%04x request_bytes=%zd result=acknowledged node=%u port=%u handled=%u\n",
            message, length, remote.sq_node, remote.sq_port, handled);
    }
    printf("syshealth result=done handled=%u idle=%u\n", handled, idle);
    close(fd);
    return 0;
}

static int start_syshealth_server(pid_t *pid_out) {
    pid_t pid = fork();

    if (pid_out == NULL) {
        errno = EINVAL;
        return 1;
    }
    *pid_out = -1;

    if (pid < 0) {
        printf("syshealth result=fork-failed errno=%d\n", errno);
        return 1;
    }
    if (pid == 0) {
        struct sigaction action;

        if (prctl(PR_SET_PDEATHSIG, SIGKILL) != 0 || getppid() == 1)
            _exit(126);
        memset(&action, 0, sizeof(action));
        action.sa_handler = handle_syshealth_stop;
        if (sigemptyset(&action.sa_mask) != 0 ||
                sigaction(SIGTERM, &action, NULL) != 0)
            _exit(126);
        syshealth_stop_requested = 0;
        _exit(run_syshealth_server());
    }
    *pid_out = pid;
    printf("syshealth result=launched pid=%d\n", (int)pid);
    return 0;
}

/* The bounded syshealth responder shares this process's output description.
 * Join it before the terminal QMI record so the Stage0 parent can prove that
 * no descendant can mutate the buffered transcript during replay.
 *
 * @ref LLP 0157#17-cellular-data — the native modem-health responder is a
 * bounded bootstrap dependency, not a detached background service. */
static int stop_syshealth_server(pid_t pid) {
    unsigned int waited_ms;
    int status = 0;
    pid_t reaped;

    if (pid <= 1) {
        errno = EINVAL;
        return 1;
    }
    do {
        reaped = waitpid(pid, &status, WNOHANG);
    } while (reaped < 0 && errno == EINTR);
    if (reaped == 0 && kill(pid, SIGTERM) != 0 && errno != ESRCH)
        return 1;
    for (waited_ms = 0; reaped == 0 && waited_ms <= 2000U;
            waited_ms += 50U) {
        do {
            reaped = waitpid(pid, &status, WNOHANG);
        } while (reaped < 0 && errno == EINTR);
        if (reaped != 0 || waited_ms == 2000U)
            break;
        /* Close the condition-check -> recvfrom race in the child: if the
         * first signal arrived just before its blocking call, a later signal
         * must still interrupt that call and expose the already-set flag. */
        if (kill(pid, SIGTERM) != 0 && errno != ESRCH)
            return 1;
        (void)poll(NULL, 0, 50);
    }
    if (reaped == 0) {
        (void)kill(pid, SIGKILL);
        do {
            reaped = waitpid(pid, &status, 0);
        } while (reaped < 0 && errno == EINTR);
        errno = ETIMEDOUT;
        return 1;
    }
    if (reaped != pid || !WIFEXITED(status) || WEXITSTATUS(status) != 0) {
        errno = ECHILD;
        return 1;
    }
    return 0;
}

#ifdef EXPOSE_RUNG17B_IMS_DCM_SERVER
/* IMS DCM (QMI service 770, "IMS Data Connection Manager").
 *
 * The modem-resident IMS/MMTel stack does not own its PDN. It asks an
 * AP-hosted DCM service to activate the IMS PDP and only starts registering
 * after the AP reports the PDN's global IPv6 address back. Stock hosts this
 * service from imsdaemon (lib-imscommon.so, qmi_csi). The 2026-08-22 N-CLEAR
 * full-body oracle observed exactly this exchange: LINK_ADDR (0x0023),
 * SERVICE_ENABLE_STATUS (0x0034), 0x002e, then PDP_ACTIVATE_REQ 0x0020 with
 * APN "vzwims", a 32-byte response carrying a PDP id, and a 79-byte
 * PDP_ACTIVATE_IND 0x0020 carrying the address string, followed 11 ms later
 * by IMSA state 1. Every earlier native image left this service unhosted.
 *
 * This discovery-only responder acknowledges every request and answers
 * PDP_ACTIVATE with the stock-shaped response and indication, using the IMS
 * bearer lease the main process already materializes on the mux-2 link. It
 * never starts or stops a bearer itself.
 * @ref LLP 0157#17b-phone-call — native reimplementation of the observed
 * modem->AP DCM contract; no Android component runs.
 */
#define EXPOSE_QMI_IMS_DCM_SERVICE 770u
#define EXPOSE_QMI_IMS_DCM_INSTANCE 1u
#define EXPOSE_QMI_IMS_DCM_PDP_ACTIVATE 0x0020u
#define EXPOSE_QMI_IMS_DCM_PDP_ID 0x15u
#define EXPOSE_QMI_IMS_DCM_ADDRESS_WAIT_MS 150000
static int append_tlv(uint8_t *message, size_t capacity, size_t *length,
        uint8_t type, const void *value, uint16_t value_length);
static int64_t monotonic_milliseconds(void);
static volatile sig_atomic_t ims_dcm_stop_requested;
static void handle_ims_dcm_stop(int signal_number) {
    (void)signal_number;
    ims_dcm_stop_requested = 1;
}
static int ims_dcm_find_tlv(const uint8_t *packet, size_t length,
        uint8_t wanted, const uint8_t **value, uint16_t *value_length) {
    size_t offset = sizeof(struct qmi_header);
    while (offset + 3 <= length) {
        uint8_t type = packet[offset++];
        uint16_t tlv_length = get_le16(packet + offset);
        offset += 2;
        if (offset + tlv_length > length) return -1;
        if (type == wanted) {
            *value = packet + offset;
            *value_length = tlv_length;
            return 0;
        }
        offset += tlv_length;
    }
    return -1;
}
static int ims_dcm_interface_global_ipv6(char *text, size_t capacity) {
    struct ifaddrs *list = NULL;
    struct ifaddrs *entry;
    int found = -1;
    if (getifaddrs(&list) != 0) return -1;
    for (entry = list; entry != NULL; entry = entry->ifa_next) {
        const struct sockaddr_in6 *address;
        if (entry->ifa_addr == NULL || entry->ifa_name == NULL ||
                entry->ifa_addr->sa_family != AF_INET6 ||
                strcmp(entry->ifa_name, CELLULAR_IMS_INTERFACE) != 0)
            continue;
        address = (const struct sockaddr_in6 *)entry->ifa_addr;
        if (IN6_IS_ADDR_LINKLOCAL(&address->sin6_addr) ||
                IN6_IS_ADDR_UNSPECIFIED(&address->sin6_addr))
            continue;
        if (inet_ntop(AF_INET6, &address->sin6_addr, text,
                (socklen_t)capacity) == NULL)
            continue;
        found = 0;
        break;
    }
    freeifaddrs(list);
    return found;
}
static void ims_dcm_log_packet(const char *phase, const uint8_t *packet,
        size_t length, const struct sockaddr_qrtr *peer) {
    char hex[2 * 96 + 1];
    size_t shown = length < 96 ? length : 96;
    size_t i;
    for (i = 0; i < shown; i++)
        snprintf(hex + 2 * i, sizeof(hex) - 2 * i, "%02x", packet[i]);
    hex[2 * shown] = '\0';
    printf("ims_dcm phase=%s type=%u transaction=%u message=0x%04x bytes=%zu node=%u port=%u hex=%s\n",
        phase, length >= 1 ? packet[0] : 0u,
        length >= 3 ? get_le16(packet + 1) : 0u,
        length >= 5 ? get_le16(packet + 3) : 0u, length,
        peer->sq_node, peer->sq_port, hex);
}
static int run_ims_dcm_server(void) {
    struct sockaddr_qrtr local;
    struct sockaddr_qrtr control;
    struct qrtr_ctrl_pkt publish;
    socklen_t local_length = sizeof(local);
    struct timeval timeout = { .tv_sec = 0, .tv_usec = 200000 };
    uint8_t request[1024];
    uint8_t reply[256];
    struct sockaddr_qrtr pending_peer;
    int pending = 0;
    uint32_t pending_cookie = 0;
    uint32_t pending_instance = 0;
    int64_t pending_deadline_ms = 0;
    uint16_t indication_transaction = 1;
    unsigned int handled = 0;
    unsigned int activations = 0;
    int fd;
    fd = socket(AF_QIPCRTR, SOCK_DGRAM | SOCK_CLOEXEC, 0);
    if (fd < 0 || setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &timeout,
            sizeof(timeout)) != 0) {
        printf("ims_dcm result=socket-failed errno=%d\n", errno);
        if (fd >= 0) close(fd);
        return 1;
    }
    memset(&local, 0, sizeof(local));
    if (getsockname(fd, (struct sockaddr *)&local, &local_length) != 0) {
        printf("ims_dcm result=getname-failed errno=%d\n", errno);
        close(fd);
        return 1;
    }
    memset(&publish, 0, sizeof(publish));
    publish.cmd = htole32(QRTR_TYPE_NEW_SERVER);
    publish.server.service = htole32(EXPOSE_QMI_IMS_DCM_SERVICE);
    publish.server.instance = htole32(EXPOSE_QMI_IMS_DCM_INSTANCE);
    memset(&control, 0, sizeof(control));
    control.sq_family = AF_QIPCRTR;
    control.sq_node = local.sq_node;
    control.sq_port = QRTR_PORT_CTRL;
    if (sendto(fd, &publish, sizeof(publish), 0,
            (struct sockaddr *)&control, sizeof(control)) !=
            (ssize_t)sizeof(publish)) {
        printf("ims_dcm result=publish-failed errno=%d\n", errno);
        close(fd);
        return 1;
    }
    printf("ims_dcm result=published service=%u instance=%u node=%u port=%u interface=%s\n",
        EXPOSE_QMI_IMS_DCM_SERVICE, EXPOSE_QMI_IMS_DCM_INSTANCE,
        local.sq_node, local.sq_port, CELLULAR_IMS_INTERFACE);
    memset(&pending_peer, 0, sizeof(pending_peer));
    while (!ims_dcm_stop_requested) {
        struct sockaddr_qrtr remote;
        socklen_t remote_length = sizeof(remote);
        ssize_t length;
        uint16_t message;
        size_t reply_length;
        if (pending) {
            char address_text[INET6_ADDRSTRLEN];
            int64_t now_ms = monotonic_milliseconds();
            if (ims_dcm_interface_global_ipv6(address_text,
                    sizeof(address_text)) == 0) {
                uint8_t body[128];
                size_t body_length = 0;
                uint8_t pdp_id = EXPOSE_QMI_IMS_DCM_PDP_ID;
                uint8_t result_tlv[4] = { 0, 0, 0, 0 };
                uint8_t cookie_le[4];
                uint8_t instance_le[4];
                uint8_t link[64];
                size_t text_length = strlen(address_text);
                size_t link_length;
                put_le32(cookie_le, pending_cookie);
                put_le32(instance_le, pending_instance);
                put_le32(link, 1u);
                link[4] = (uint8_t)text_length;
                memcpy(link + 5, address_text, text_length);
                link_length = 5 + text_length;
                append_tlv(body, sizeof(body), &body_length, 0x02,
                    result_tlv, sizeof(result_tlv));
                append_tlv(body, sizeof(body), &body_length, 0x01,
                    &pdp_id, sizeof(pdp_id));
                append_tlv(body, sizeof(body), &body_length, 0x10,
                    cookie_le, sizeof(cookie_le));
                append_tlv(body, sizeof(body), &body_length, 0x11,
                    link, (uint16_t)link_length);
                append_tlv(body, sizeof(body), &body_length, 0x12,
                    instance_le, sizeof(instance_le));
                reply[0] = 4;
                put_le16(reply + 1, indication_transaction++);
                put_le16(reply + 3, EXPOSE_QMI_IMS_DCM_PDP_ACTIVATE);
                put_le16(reply + 5, (uint16_t)body_length);
                memcpy(reply + 7, body, body_length);
                reply_length = 7 + body_length;
                if (sendto(fd, reply, reply_length, 0,
                        (struct sockaddr *)&pending_peer,
                        sizeof(pending_peer)) != (ssize_t)reply_length)
                    printf("ims_dcm phase=pdp-activate-ind result=send-failed errno=%d\n",
                        errno);
                else {
                    ims_dcm_log_packet("pdp-activate-ind", reply,
                        reply_length, &pending_peer);
                    printf("ims_dcm phase=pdp-activate-ind result=sent pdp_id=%u cookie=%u instance=%u address_chars=%zu\n",
                        pdp_id, pending_cookie, pending_instance,
                        text_length);
                }
                pending = 0;
            } else if (now_ms < 0 || now_ms >= pending_deadline_ms) {
                printf("ims_dcm phase=pdp-activate-ind result=address-timeout cookie=%u instance=%u\n",
                    pending_cookie, pending_instance);
                pending = 0;
            }
        }
        memset(&remote, 0, sizeof(remote));
        length = recvfrom(fd, request, sizeof(request), 0,
            (struct sockaddr *)&remote, &remote_length);
        if (length < 0) {
            if (errno == EAGAIN || errno == EWOULDBLOCK || errno == EINTR)
                continue;
            printf("ims_dcm result=receive-failed errno=%d handled=%u\n",
                errno, handled);
            close(fd);
            return 1;
        }
        if ((size_t)length < sizeof(struct qmi_header)) continue;
        if (request[0] != 0) {
            ims_dcm_log_packet("non-request", request, (size_t)length,
                &remote);
            continue;
        }
        message = get_le16(request + 3);
        ims_dcm_log_packet("request", request, (size_t)length, &remote);
        reply[0] = 2;
        memcpy(reply + 1, request + 1, 4);
        reply[7] = 2;
        put_le16(reply + 8, 4);
        put_le16(reply + 10, 0);
        put_le16(reply + 12, 0);
        reply_length = 14;
        if (message == EXPOSE_QMI_IMS_DCM_PDP_ACTIVATE) {
            const uint8_t *value = NULL;
            uint16_t value_length = 0;
            uint8_t pdp_id = EXPOSE_QMI_IMS_DCM_PDP_ID;
            uint8_t cookie_le[4];
            uint8_t instance_le[4];
            size_t body_length = 7;
            pending_cookie = 100u;
            pending_instance = 2u;
            if (ims_dcm_find_tlv(request, (size_t)length, 0x10, &value,
                    &value_length) == 0 && value_length == 4)
                pending_cookie = get_le32(value);
            if (ims_dcm_find_tlv(request, (size_t)length, 0x12, &value,
                    &value_length) == 0 && value_length == 4)
                pending_instance = get_le32(value);
            put_le32(cookie_le, pending_cookie);
            put_le32(instance_le, pending_instance);
            append_tlv(reply + 7, sizeof(reply) - 7, &body_length, 0x10,
                &pdp_id, sizeof(pdp_id));
            append_tlv(reply + 7, sizeof(reply) - 7, &body_length, 0x11,
                cookie_le, sizeof(cookie_le));
            append_tlv(reply + 7, sizeof(reply) - 7, &body_length, 0x12,
                instance_le, sizeof(instance_le));
            reply_length = 7 + body_length;
            pending_peer = remote;
            pending = 1;
            pending_deadline_ms = monotonic_milliseconds() +
                EXPOSE_QMI_IMS_DCM_ADDRESS_WAIT_MS;
            activations++;
        }
        put_le16(reply + 5, (uint16_t)(reply_length - 7));
        if (sendto(fd, reply, reply_length, 0, (struct sockaddr *)&remote,
                sizeof(remote)) != (ssize_t)reply_length) {
            printf("ims_dcm message=0x%04x result=reply-failed errno=%d\n",
                message, errno);
            continue;
        }
        handled++;
        ims_dcm_log_packet("response", reply, reply_length, &remote);
        printf("ims_dcm message=0x%04x request_bytes=%zd result=%s node=%u port=%u handled=%u activations=%u\n",
            message, length,
            message == EXPOSE_QMI_IMS_DCM_PDP_ACTIVATE ?
                "pdp-activate-accepted" : "acknowledged",
            remote.sq_node, remote.sq_port, handled, activations);
    }
    printf("ims_dcm result=done handled=%u activations=%u pending=%d\n",
        handled, activations, pending);
    close(fd);
    return 0;
}
static int start_ims_dcm_server(pid_t *pid_out) {
    pid_t pid;
    if (pid_out == NULL) {
        errno = EINVAL;
        return 1;
    }
    *pid_out = -1;
    pid = fork();
    if (pid < 0) {
        printf("ims_dcm result=fork-failed errno=%d\n", errno);
        return 1;
    }
    if (pid == 0) {
        struct sigaction action;
        if (prctl(PR_SET_PDEATHSIG, SIGKILL) != 0 || getppid() == 1)
            _exit(126);
        memset(&action, 0, sizeof(action));
        action.sa_handler = handle_ims_dcm_stop;
        if (sigemptyset(&action.sa_mask) != 0 ||
                sigaction(SIGTERM, &action, NULL) != 0)
            _exit(126);
        ims_dcm_stop_requested = 0;
        _exit(run_ims_dcm_server());
    }
    *pid_out = pid;
    printf("ims_dcm result=launched pid=%d\n", (int)pid);
    return 0;
}
static int stop_ims_dcm_server(pid_t pid) {
    unsigned int waited_ms;
    int status = 0;
    pid_t reaped;
    if (pid <= 0) return 1;
    if (kill(pid, SIGTERM) != 0 && errno != ESRCH) {
        printf("ims_dcm result=stop-failed errno=%d\n", errno);
        return 1;
    }
    for (waited_ms = 0; waited_ms < 5000; waited_ms += 50) {
        reaped = waitpid(pid, &status, WNOHANG);
        if (reaped == pid) {
            printf("ims_dcm result=stopped exit=%d\n",
                WIFEXITED(status) ? WEXITSTATUS(status) : -1);
            return 0;
        }
        if (reaped < 0 && errno != EINTR) return 1;
        usleep(50000);
    }
    kill(pid, SIGKILL);
    waitpid(pid, &status, 0);
    printf("ims_dcm result=killed\n");
    return 1;
}
#endif
static int set_timeout(int fd, int seconds) {
    struct timeval timeout = { .tv_sec = seconds, .tv_usec = 0 };
    return setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &timeout,
        sizeof(timeout));
}

static int lookup_service(uint32_t service, uint32_t *node,
        uint32_t *port) {
    struct qrtr_ctrl_pkt request;
    struct qrtr_ctrl_pkt response;
    struct sockaddr_qrtr local;
    struct sockaddr_qrtr control;
    socklen_t local_len = sizeof(local);
    int fd;
    int count;

    fd = socket(AF_QIPCRTR, SOCK_DGRAM | SOCK_CLOEXEC, 0);
    if (fd < 0 || set_timeout(fd, 3) != 0) {
        if (fd >= 0) close(fd);
        return -1;
    }
    memset(&local, 0, sizeof(local));
    if (getsockname(fd, (struct sockaddr *)&local, &local_len) != 0) {
        close(fd);
        return -1;
    }
    memset(&request, 0, sizeof(request));
    request.cmd = htole32(QRTR_TYPE_NEW_LOOKUP);
    request.server.service = htole32(service);
    memset(&control, 0, sizeof(control));
    control.sq_family = AF_QIPCRTR;
    control.sq_node = local.sq_node;
    control.sq_port = QRTR_PORT_CTRL;
    if (sendto(fd, &request, sizeof(request), 0,
            (struct sockaddr *)&control, sizeof(control)) < 0) {
        close(fd);
        return -1;
    }

    for (count = 0; count < 256; count++) {
        ssize_t length = recv(fd, &response, sizeof(response), 0);
        uint32_t found_service;

        if (length < 0) break;
        if ((size_t)length < sizeof(response) ||
                le32toh(response.cmd) != QRTR_TYPE_NEW_SERVER) continue;
        found_service = le32toh(response.server.service);
        if (found_service == 0) break;
        if (found_service != service) continue;
        *node = le32toh(response.server.node);
        *port = le32toh(response.server.port);
        close(fd);
        return 0;
    }
    close(fd);
    return -1;
}

static int client_open(struct qmi_client *client, uint32_t service) {
    unsigned int attempt;

    memset(client, 0, sizeof(*client));
    client->fd = -1;
    client->service = service;
    // MSS publishes QRTR services asynchronously. Stock qcrild already has a
    // service notifier active when DMS appears; make the standalone client
    // wait at the same boundary so it observes the initial mode-5 transition
    // instead of either failing early or arriving after mode 3 settles.
    // @ref LLP 0157#17-cellular-data — operating-mode setup must begin at the
    // first DMS publication during the bounded native modem bootstrap.
    for (attempt = 0; attempt < 150; attempt++) {
        if (lookup_service(service, &client->node, &client->port) == 0)
            break;
        usleep(100000);
    }
    if (attempt == 150) {
        errno = ETIMEDOUT;
        return -1;
    }
    client->fd = socket(AF_QIPCRTR, SOCK_DGRAM | SOCK_CLOEXEC, 0);
    if (client->fd < 0 || set_timeout(client->fd, 30) != 0) {
        if (client->fd >= 0) close(client->fd);
        client->fd = -1;
        return -1;
    }
    client->transaction = 1;
    printf("qmi_service service=%u node=%u port=%u\n", service,
        client->node, client->port);
    return 0;
}

static int append_tlv(uint8_t *message, size_t capacity, size_t *length,
        uint8_t type, const void *value, uint16_t value_length) {
    if (*length + 3u + value_length > capacity) return -1;
    message[(*length)++] = type;
    put_le16(message + *length, value_length);
    *length += 2;
    memcpy(message + *length, value, value_length);
    *length += value_length;
    return 0;
}

typedef int (*qmi_indication_fn)(uint16_t message_id, const uint8_t *packet,
    size_t packet_length, void *opaque);

static int64_t monotonic_milliseconds(void) {
    struct timespec now;

    if (clock_gettime(CLOCK_MONOTONIC, &now) != 0) return -1;
    return (int64_t)now.tv_sec * 1000 + now.tv_nsec / 1000000;
}

static int qmi_request_observed_until(struct qmi_client *client,
        uint16_t message_id,
        const uint8_t *tlvs, size_t tlv_length, uint8_t *response,
        size_t response_capacity, size_t *response_length,
        int64_t deadline, qmi_indication_fn indication_fn,
        void *indication_opaque) {
    uint8_t request[2048];
    uint8_t packet[8192];
    struct qmi_header *header = (struct qmi_header *)request;
    struct sockaddr_qrtr remote;
    size_t request_length = sizeof(*header) + tlv_length;
    uint16_t transaction;
    int64_t now;
    ssize_t sent;

    now = monotonic_milliseconds();
    if (client == NULL || client->fd < 0 ||
            (tlvs == NULL && tlv_length != 0u) ||
            request_length < sizeof(*header) ||
            request_length > sizeof(request) || response == NULL ||
            response_length == NULL || deadline < 0) {
        errno = EINVAL;
        return -1;
    }
    if (now < 0) return -1;
    if (now >= deadline) {
        errno = ETIMEDOUT;
        return -1;
    }
    memset(header, 0, sizeof(*header));
    header->type = 0;
    transaction = client->transaction++;
    put_le16(&header->transaction, transaction);
    put_le16(&header->message, message_id);
    put_le16(&header->length, (uint16_t)tlv_length);
    if (tlv_length != 0)
        memcpy(request + sizeof(*header), tlvs, tlv_length);
    memset(&remote, 0, sizeof(remote));
    remote.sq_family = AF_QIPCRTR;
    remote.sq_node = client->node;
    remote.sq_port = client->port;
    sent = sendto(client->fd, request, request_length, 0,
        (struct sockaddr *)&remote, sizeof(remote));
    if (sent != (ssize_t)request_length) {
        if (sent >= 0) errno = EIO;
        return -1;
    }
    for (;;) {
        struct pollfd pollfd = { .fd = client->fd, .events = POLLIN };
        struct sockaddr_qrtr sender;
        socklen_t sender_length = sizeof(sender);
        struct qmi_header *reply;
        int64_t now = monotonic_milliseconds();
        int64_t remaining;
        int ready;
        ssize_t length;

        if (now < 0) return -1;
        remaining = deadline - now;
        if (remaining <= 0) {
            errno = ETIMEDOUT;
            return -1;
        }
        ready = poll(&pollfd, 1,
            remaining > INT_MAX ? INT_MAX : (int)remaining);
        if (ready < 0) {
            if (errno == EINTR) {
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
                if (qmi_stop_requested) {
                    errno = ECANCELED;
                    return -1;
                }
#endif
                continue;
            }
            return -1;
        }
        if (ready == 0) {
            errno = ETIMEDOUT;
            return -1;
        }
        if ((pollfd.revents & (POLLERR | POLLHUP | POLLNVAL)) != 0) {
            errno = EIO;
            return -1;
        }
        if ((pollfd.revents & POLLIN) == 0) continue;

        memset(&sender, 0, sizeof(sender));
        length = recvfrom(client->fd, packet, sizeof(packet), MSG_TRUNC,
            (struct sockaddr *)&sender, &sender_length);
        if (length < 0) {
            if (errno == EINTR || errno == EAGAIN || errno == EWOULDBLOCK)
                continue;
            return -1;
        }
        if (sender_length < sizeof(sender) ||
                sender.sq_family != AF_QIPCRTR ||
                sender.sq_node != client->node ||
                sender.sq_port != client->port)
            continue;
        if ((size_t)length > sizeof(packet)) {
            errno = EMSGSIZE;
            return -1;
        }
        if (expose_qmi_wire_validate(packet, (size_t)length) != 0) {
            errno = EPROTO;
            return -1;
        }
        reply = (struct qmi_header *)packet;
        if (reply->type == 4) {
            if (indication_fn != NULL && indication_fn(
                    get_le16(&reply->message), packet, (size_t)length,
                    indication_opaque) != 0) {
                errno = EPROTO;
                return -1;
            }
            continue;
        }
        if (reply->type != 2) continue;
        if (get_le16(&reply->transaction) != transaction) continue;
        if (get_le16(&reply->message) != message_id) {
            errno = EPROTO;
            return -1;
        }
        if ((size_t)length > response_capacity) {
            errno = EMSGSIZE;
            return -1;
        }
        now = monotonic_milliseconds();
        if (now < 0 || now > deadline) {
            errno = ETIMEDOUT;
            return -1;
        }
        memcpy(response, packet, (size_t)length);
        *response_length = (size_t)length;
        return 0;
    }
}

static int qmi_request_observed(struct qmi_client *client,
        uint16_t message_id,
        const uint8_t *tlvs, size_t tlv_length, uint8_t *response,
        size_t response_capacity, size_t *response_length,
        unsigned int timeout_ms, qmi_indication_fn indication_fn,
        void *indication_opaque) {
    int64_t now = monotonic_milliseconds();

    if (now < 0 || timeout_ms == 0u ||
            (uint64_t)timeout_ms > (uint64_t)(INT64_MAX - now)) {
        errno = EINVAL;
        return -1;
    }
    return qmi_request_observed_until(client, message_id, tlvs, tlv_length,
        response, response_capacity, response_length,
        now + (int64_t)timeout_ms, indication_fn, indication_opaque);
}

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
static int final_observation_deadline(int64_t origin_ms, unsigned int slot,
        unsigned int subslot_ms, int64_t *deadline_ms) {
    uint32_t offset_ms;

    if (deadline_ms == NULL || origin_ms < 0 ||
            expose_qmi_wds_final_observation_offset_ms(slot, subslot_ms,
                &offset_ms) != 0 ||
            origin_ms > INT64_MAX - (int64_t)offset_ms) {
        errno = EINVAL;
        return -1;
    }
    *deadline_ms = origin_ms + (int64_t)offset_ms;
    return 0;
}

static int wait_until_final_observation_deadline(int64_t deadline_ms) {
    struct timespec deadline;
    int64_t now;
    int wait_result;

    if (deadline_ms < 0 || deadline_ms > INT64_MAX -
            (int64_t)EXPOSE_QMI_WDS_FINAL_OBSERVATION_MAX_LATE_MS) {
        errno = EINVAL;
        return -1;
    }
    now = monotonic_milliseconds();
    if (now < 0) return -1;
    if (now > deadline_ms +
            (int64_t)EXPOSE_QMI_WDS_FINAL_OBSERVATION_MAX_LATE_MS) {
        errno = ETIMEDOUT;
        return -1;
    }
    deadline.tv_sec = (time_t)(deadline_ms / 1000);
    deadline.tv_nsec = (long)(deadline_ms % 1000) * 1000000L;
    while (now < deadline_ms) {
        wait_result = clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME,
            &deadline, NULL);
        if (wait_result == EINTR) {
            if (qmi_stop_requested) {
                errno = ECANCELED;
                return -1;
            }
            now = monotonic_milliseconds();
            if (now < 0) return -1;
            continue;
        }
        if (wait_result != 0) {
            errno = wait_result;
            return -1;
        }
        now = monotonic_milliseconds();
        if (now < 0) return -1;
    }
    if (now > deadline_ms +
            (int64_t)EXPOSE_QMI_WDS_FINAL_OBSERVATION_MAX_LATE_MS) {
        errno = ETIMEDOUT;
        return -1;
    }
    return 0;
}
#endif

static int qmi_request(struct qmi_client *client, uint16_t message_id,
        const uint8_t *tlvs, size_t tlv_length, uint8_t *response,
        size_t response_capacity, size_t *response_length) {
    return qmi_request_observed(client, message_id, tlvs, tlv_length,
        response, response_capacity, response_length, 30000, NULL, NULL);
}

#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
#ifndef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
static int qmi_send_request_nowait(struct qmi_client *client,
        uint16_t message_id, const uint8_t *tlvs, size_t tlv_length) {
    uint8_t request[2048];
    struct qmi_header *header = (struct qmi_header *)request;
    struct sockaddr_qrtr remote;
    size_t request_length = sizeof(*header) + tlv_length;

    if (request_length > sizeof(request)) {
        errno = EMSGSIZE;
        return -1;
    }
    memset(header, 0, sizeof(*header));
    header->type = 0;
    put_le16(&header->transaction, client->transaction++);
    put_le16(&header->message, message_id);
    put_le16(&header->length, (uint16_t)tlv_length);
    if (tlv_length != 0)
        memcpy(request + sizeof(*header), tlvs, tlv_length);
    memset(&remote, 0, sizeof(remote));
    remote.sq_family = AF_QIPCRTR;
    remote.sq_node = client->node;
    remote.sq_port = client->port;
    {
        ssize_t sent = sendto(client->fd, request, request_length, 0,
            (struct sockaddr *)&remote, sizeof(remote));

        if (sent == (ssize_t)request_length) return 0;
        if (sent >= 0) errno = EIO;
        return -1;
    }
}
#endif
#endif

#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUERY) || \
        defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE)
/* Failed diagnostic datagrams never consume a transaction or acquire request
 * credit.  This keeps both the v17 IMSA delta and every shared-package NAS
 * reservation independently auditable from closed progress counters.
 * @ref LLP 0157#images-155-and-156-results-and-v23-nas-tail-query-discriminator
 * — every reserved transaction is host bookkeeping, never a partial send. */
static int qmi_send_request_hardened_nowait(struct qmi_client *client,
        uint16_t message_id, const uint8_t *tlvs, size_t tlv_length,
        uint16_t *sent_transaction) {
    uint8_t request[2048];
    struct qmi_header *header = (struct qmi_header *)request;
    struct sockaddr_qrtr remote;
    size_t request_length = sizeof(*header) + tlv_length;
    uint16_t transaction;
    ssize_t sent;

    if (client == NULL || client->fd < 0 || sent_transaction == NULL ||
            (tlvs == NULL && tlv_length != 0u) ||
            request_length < sizeof(*header) ||
            request_length > sizeof(request) || client->transaction == 0u) {
        errno = EINVAL;
        return -1;
    }
    transaction = client->transaction;
    memset(header, 0, sizeof(*header));
    header->type = 0;
    put_le16(&header->transaction, transaction);
    put_le16(&header->message, message_id);
    put_le16(&header->length, (uint16_t)tlv_length);
    if (tlv_length != 0u)
        memcpy(request + sizeof(*header), tlvs, tlv_length);
    memset(&remote, 0, sizeof(remote));
    remote.sq_family = AF_QIPCRTR;
    remote.sq_node = client->node;
    remote.sq_port = client->port;
    sent = sendto(client->fd, request, request_length, MSG_DONTWAIT,
        (struct sockaddr *)&remote, sizeof(remote));
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE
    if (!expose_qmi_nas_auto_register_datagram_complete(request_length,
            (ptrdiff_t)sent)) {
#else
    if (!expose_qmi_imsa_pre_window_datagram_complete(request_length,
            (ptrdiff_t)sent)) {
#endif
        if (sent >= 0) errno = EIO;
        return -1;
    }
    client->transaction++;
    *sent_transaction = transaction;
    return 0;
}
#endif

static int qmi_wait_indication(struct qmi_client *client, uint16_t message_id,
        uint8_t *indication, size_t indication_capacity,
        size_t *indication_length) {
    uint8_t packet[8192];
    int64_t deadline = monotonic_milliseconds();

    if (deadline < 0) return -1;
    deadline += 8000;
    for (;;) {
        struct pollfd pollfd = { .fd = client->fd, .events = POLLIN };
        struct sockaddr_qrtr sender;
        socklen_t sender_length = sizeof(sender);
        struct qmi_header *header;
        int64_t now = monotonic_milliseconds();
        int64_t remaining;
        ssize_t length;
        int ready;

        if (now < 0) return -1;
        remaining = deadline - now;
        if (remaining <= 0) break;
        ready = poll(&pollfd, 1,
            remaining > INT_MAX ? INT_MAX : (int)remaining);
        if (ready < 0) {
            if (errno == EINTR) continue;
            return -1;
        }
        if (ready == 0) break;
        if ((pollfd.revents & (POLLERR | POLLHUP | POLLNVAL)) != 0) {
            errno = EIO;
            return -1;
        }
        if ((pollfd.revents & POLLIN) == 0) continue;
        memset(&sender, 0, sizeof(sender));
        length = recvfrom(client->fd, packet, sizeof(packet), MSG_TRUNC,
            (struct sockaddr *)&sender, &sender_length);
        if (length < 0) {
            if (errno == EINTR || errno == EAGAIN || errno == EWOULDBLOCK)
                continue;
            return -1;
        }
        if (sender_length < sizeof(sender) ||
                sender.sq_family != AF_QIPCRTR ||
                sender.sq_node != client->node ||
                sender.sq_port != client->port)
            continue;
        if ((size_t)length > sizeof(packet) ||
                expose_qmi_wire_validate(packet, (size_t)length) != 0) {
            errno = EPROTO;
            return -1;
        }
        header = (struct qmi_header *)packet;
        if (header->type != 4 || get_le16(&header->message) != message_id)
            continue;
        if ((size_t)length > indication_capacity) {
            errno = EMSGSIZE;
            return -1;
        }
        memcpy(indication, packet, (size_t)length);
        *indication_length = (size_t)length;
        return 0;
    }
    errno = ETIMEDOUT;
    return -1;
}

#ifdef EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY
static int qmi_drain_observed_indications_nowait(struct qmi_client *client,
        qmi_indication_fn indication_fn, void *indication_opaque) {
    uint8_t packet[8192];
    unsigned int drained;

    if (client == NULL || client->fd < 0 || indication_fn == NULL) {
        errno = EINVAL;
        return -1;
    }
    drained = 0;
    while (drained < 64u) {
        struct sockaddr_qrtr sender;
        socklen_t sender_length = sizeof(sender);
        struct qmi_header *header;
        ssize_t length;

        memset(&sender, 0, sizeof(sender));
        length = recvfrom(client->fd, packet, sizeof(packet),
            MSG_DONTWAIT | MSG_TRUNC, (struct sockaddr *)&sender,
            &sender_length);
        if (length < 0) {
            if (errno == EAGAIN || errno == EWOULDBLOCK) return 0;
            if (errno == EINTR) {
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
                if (qmi_stop_requested) {
                    errno = ECANCELED;
                    return -1;
                }
#endif
                continue;
            }
            return -1;
        }
        drained++;
        if (sender_length < sizeof(sender) ||
                sender.sq_family != AF_QIPCRTR ||
                sender.sq_node != client->node ||
                sender.sq_port != client->port)
            continue;
        if ((size_t)length > sizeof(packet) ||
                expose_qmi_wire_validate(packet, (size_t)length) != 0) {
            errno = EPROTO;
            return -1;
        }
        header = (struct qmi_header *)packet;
        if (header->type != 4 || indication_fn(
                get_le16(&header->message), packet, (size_t)length,
                indication_opaque) != 0) {
            errno = EPROTO;
            return -1;
        }
    }
    errno = EOVERFLOW;
    return -1;
}
#endif

static int response_result(const uint8_t *response, size_t length,
        uint16_t *error) {
    size_t offset = sizeof(struct qmi_header);
    uint16_t result = 0xffff;
    unsigned int seen = 0;

    *error = 0xffff;
    if (expose_qmi_wire_validate(response, length) != 0) return -1;
    while (offset < length) {
        uint8_t type = response[offset++];
        uint16_t tlv_length = get_le16(response + offset);
        offset += 2;
        if (type == 0x02) {
            if (tlv_length != 4 || seen != 0) return -1;
            result = get_le16(response + offset);
            *error = get_le16(response + offset + 2);
            seen++;
        }
        offset += tlv_length;
    }
    if (seen != 1) return -1;
    if (result == 0 && *error == 0) return 0;
    return result != 0 ? 1 : -1;
}

#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
static int qmi_wds_profile_read_only_request(struct qmi_client *client,
        uint16_t message_id, const uint8_t *request, size_t request_length,
        uint8_t *response, size_t response_capacity,
        size_t *response_length) {
    if (!expose_qmi_wds_profile_request_is_read_only(message_id)) {
        errno = EPERM;
        return -1;
    }
    return qmi_request_observed(client, message_id, request, request_length,
        response, response_capacity, response_length, 5000u, NULL, NULL);
}

static int resolve_runtime_wds_profiles(void) {
    static const char ims_apn[] = "ims";
    static const char admin_apn[] = "linkloca";
    static const char internet_apn[] = "fast.t-mobile.com";
    struct qmi_client client = { .fd = -1 };
    struct expose_qmi_wds_profile_list profiles;
    struct runtime_wds_profile_resolution resolved = { 0 };
    uint8_t request[16];
    uint8_t response[4096];
    size_t request_length = 0u;
    size_t response_length = 0u;
    uint16_t error = 0xffffu;
    unsigned int ims_matches = 0u;
    unsigned int admin_matches = 0u;
    unsigned int internet_matches = 0u;
    size_t entry;
    int result = -1;
    const char *phase = "open";

    memset(&runtime_wds_profiles, 0, sizeof(runtime_wds_profiles));
    if (client_open(&client, 1u) != 0) goto failed;

    phase = "bind-subscription";
    request_length = 0u;
    {
        uint8_t subscription[4];

        put_le32(subscription, 1u);
        if (append_tlv(request, sizeof(request), &request_length, 0x01u,
                subscription, sizeof(subscription)) != 0)
            goto failed;
    }
    if (qmi_request(&client, 0x00afu, request, request_length, response,
            sizeof(response), &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0)
        goto failed;

    phase = "get-profile-list";
    if (expose_qmi_wds_build_get_profile_list_request(request,
            sizeof(request), &request_length) != 0 ||
            qmi_wds_profile_read_only_request(&client,
                EXPOSE_QMI_WDS_GET_PROFILE_LIST, request, request_length,
                response, sizeof(response), &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0 ||
            expose_qmi_wds_parse_profile_list_response(response,
                response_length, &profiles) != 0)
        goto failed;
    printf("wds_profile_table phase=list subscription=1 profile_type=3gpp entries=%zu cap=%u access=read-only\n",
        profiles.count, EXPOSE_QMI_WDS_PROFILE_LIST_MAX);

    for (entry = 0u; entry < profiles.count; entry++) {
        struct expose_qmi_wds_profile_apn apn;
        int apn_result;

        phase = "get-profile-settings";
        response_length = 0u;
        error = 0xffffu;
        if (expose_qmi_wds_build_get_profile_settings_request(
                profiles.indices[entry], request, sizeof(request),
                &request_length) != 0 ||
                qmi_wds_profile_read_only_request(&client,
                    EXPOSE_QMI_WDS_GET_PROFILE_SETTINGS, request,
                    request_length, response, sizeof(response),
                    &response_length) != 0 ||
                (result = response_result(response, response_length,
                    &error)) != 0)
            goto failed;
        apn_result = expose_qmi_wds_parse_profile_apn_response(response,
            response_length, &apn);
        if (apn_result < 0) goto failed;
        if (apn_result == 1)
            printf("wds_profile_table phase=entry subscription=1 ordinal=%zu total=%zu profile_type=3gpp index=%u apn=<absent>\n",
                entry + 1u, profiles.count, profiles.indices[entry]);
        else if (apn.length == 0u)
            printf("wds_profile_table phase=entry subscription=1 ordinal=%zu total=%zu profile_type=3gpp index=%u apn=<empty>\n",
                entry + 1u, profiles.count, profiles.indices[entry]);
        else
            printf("wds_profile_table phase=entry subscription=1 ordinal=%zu total=%zu profile_type=3gpp index=%u apn=%s\n",
                entry + 1u, profiles.count, profiles.indices[entry],
                apn.text);

        if (expose_qmi_wds_profile_apn_equals(&apn, ims_apn)) {
            resolved.ims = profiles.indices[entry];
            ims_matches++;
        }
        if (expose_qmi_wds_profile_apn_equals(&apn, admin_apn)) {
            resolved.admin = profiles.indices[entry];
            admin_matches++;
        }
        if (expose_qmi_wds_profile_apn_equals(&apn, internet_apn)) {
            resolved.internet = profiles.indices[entry];
            internet_matches++;
        }
    }
    if (ims_matches != 1u || admin_matches != 1u ||
            internet_matches != 1u) {
        printf("wds_profile_resolution result=failed reason=expected-apn-cardinality subscription=1 ims_matches=%u admin_matches=%u internet_matches=%u profile_writes=0\n",
            ims_matches, admin_matches, internet_matches);
        errno = ENOENT;
        goto failed;
    }

    resolved.ready = 1u;
    runtime_wds_profiles = resolved;
    printf("wds_profile_selection role=ims subscription=1 apn=ims resolved_index=%u retarget_start_assumed_index=2 legacy_control_assumed_index=1 start_drift=%u control_drift=%u\n",
        resolved.ims, resolved.ims != 2u, resolved.ims != 1u);
    printf("wds_profile_selection role=admin subscription=1 apn=linkloca resolved_index=%u retarget_assumed_index=absent drift=not-comparable\n",
        resolved.admin);
    printf("wds_profile_selection role=internet subscription=1 apn=fast.t-mobile.com resolved_index=%u retarget_assumed_index=1 drift=%u\n",
        resolved.internet, resolved.internet != 1u);
    puts("wds_profile_resolution result=ready subscription=1 profile_type=3gpp access=read-only profile_writes=0");
    close(client.fd);
    return 0;

failed:
    printf("wds_profile_resolution phase=%s result=failed subscription=1 status=%d qmi_error=%u errno=%d access=read-only profile_writes=0\n",
        phase, result, error, errno);
    memset(&runtime_wds_profiles, 0, sizeof(runtime_wds_profiles));
    if (client.fd >= 0) close(client.fd);
    return 1;
}
#endif

static void print_hex(const char *label, const uint8_t *data, size_t length) {
    size_t i;
    printf("%s len=%zu hex=", label, length);
    for (i = 0; i < length && i < 512; i++) printf("%02x", data[i]);
    if (length > 512) printf("...");
    putchar('\n');
}

static int hex_nibble(char digit) {
    if (digit >= '0' && digit <= '9') return digit - '0';
    if (digit >= 'a' && digit <= 'f') return digit - 'a' + 10;
    if (digit >= 'A' && digit <= 'F') return digit - 'A' + 10;
    return -1;
}

static int decode_hex(const char *hex, uint8_t *output, size_t capacity,
        size_t *output_length) {
    size_t length = strlen(hex);
    size_t i;

    if ((length & 1u) != 0 || length / 2 > capacity) return -1;
    for (i = 0; i < length; i += 2) {
        int high = hex_nibble(hex[i]);
        int low = hex_nibble(hex[i + 1]);
        if (high < 0 || low < 0) return -1;
        output[i / 2] = (uint8_t)((high << 4) | low);
    }
    *output_length = length / 2;
    return 0;
}

static int run_ipa_filter_request(const char *phase, const char *hex) {
    uint8_t request[1200];
    uint8_t response[4096];
    size_t request_length = 0;
    size_t response_length = 0;
    uint16_t error = 0xffff;
    int result = -1;

    if (decode_hex(hex, request, sizeof(request), &request_length) != 0) {
        printf("ipa_filter phase=%s decode_failed hex_bytes=%zu\n", phase,
            strlen(hex));
        return 1;
    }
    if (ipa_filter_client.fd < 0 &&
            client_open(&ipa_filter_client, 49) != 0) {
        printf("ipa_filter phase=%s lookup_failed errno=%d\n", phase, errno);
        return 1;
    }
    if (qmi_request(&ipa_filter_client, 0x0037, request, request_length,
            response, sizeof(response), &response_length) == 0)
        result = response_result(response, response_length, &error);
    printf("ipa_filter phase=%s request_bytes=%zu status=%d qmi_error=%u response_bytes=%zu errno=%d\n",
        phase, request_length, result, error, response_length, errno);
    if (response_length != 0)
        print_hex("ipa_filter_response", response, response_length);
    return result;
}

#ifndef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE
static int parse_nas(const uint8_t *response, size_t length) {
    size_t offset = sizeof(struct qmi_header);
    while (offset + 3 <= length) {
        uint8_t type = response[offset++];
        uint16_t tlv_length = get_le16(response + offset);
        const uint8_t *value;
        offset += 2;
        if (offset + tlv_length > length) break;
        value = response + offset;
        if (type == 0x01 && tlv_length >= 5) {
            unsigned int radio_count = value[4];
            unsigned int radio = radio_count != 0 && tlv_length >= 6 ?
                value[5] : 0;
            printf("nas_serving registration=%u cs_attached=%u ps_attached=%u selected_network=%u radio=%u radio_count=%u\n",
                value[0], value[1], value[2], value[3], radio,
                radio_count);
        } else if (type == 0x12 && tlv_length >= 4) {
            uint16_t mcc = get_le16(value);
            uint16_t mnc = get_le16(value + 2);
            char description[96];
            size_t text_offset = 4;
            size_t text_length;
            if (tlv_length > 4 && value[4] <= tlv_length - 5) {
                text_offset = 5;
                text_length = value[4];
            } else {
                text_length = tlv_length - 4;
            }
            if (text_length >= sizeof(description))
                text_length = sizeof(description) - 1;
            memcpy(description, value + text_offset, text_length);
            description[text_length] = '\0';
            printf("nas_plmn mcc=%u mnc=%u description=%s\n", mcc, mnc,
                description);
        }
        offset += tlv_length;
    }
    return expose_qmi_nas_legacy_registration(response, length);
}
#endif

static int parse_dms_mode(const uint8_t *response, size_t response_length,
        unsigned int *mode, unsigned int *offline_reason) {
    size_t offset;

    *mode = 0xff;
    *offline_reason = 0;
    for (offset = sizeof(struct qmi_header); offset + 3 <= response_length;) {
        uint8_t type = response[offset++];
        uint16_t tlv_length = get_le16(response + offset);
        offset += 2;
        if (offset + tlv_length > response_length) return -1;
        if (type == 0x01 && tlv_length >= 1) *mode = response[offset];
        else if (type == 0x10 && tlv_length >= 2)
            *offline_reason = get_le16(response + offset);
        offset += tlv_length;
    }
    return *mode == 0xff ? -1 : 0;
}

static int dms_checked_request(struct qmi_client *client, uint16_t message,
        const uint8_t *request, size_t request_length, const char *phase,
        uint8_t *response, size_t response_capacity,
        size_t *response_length) {
    uint16_t error = 0xffff;
    int result;

    if (qmi_request(client, message, request, request_length, response,
            response_capacity, response_length) != 0) {
        printf("dms_setup phase=%s message=0x%04x transport_failed errno=%d\n",
            phase, message, errno);
        return -1;
    }
    result = response_result(response, *response_length, &error);
    printf("dms_setup phase=%s message=0x%04x status=%d qmi_error=%u bytes=%zu\n",
        phase, message, result, error, *response_length);
    if (message == 0x0020)
        print_hex("dms_capabilities_response", response, *response_length);
    return result;
}

static int run_dms_radio_sequence(int allow_offline_reset) {
    struct qmi_client client;
    struct qmi_client secondary = { .fd = -1 };
    uint8_t response[1024];
    static const uint8_t bind_primary[] = {
        0x01, 0x04, 0x00, 0x01, 0x00, 0x00, 0x00,
    };
    static const uint8_t bind_secondary[] = {
        0x01, 0x04, 0x00, 0x02, 0x00, 0x00, 0x00,
    };
    static const uint8_t event_report[] = {
        0x14, 0x01, 0x00, 0x01,
        0x17, 0x01, 0x00, 0x01,
        0x19, 0x01, 0x00, 0x01,
    };
    static const uint8_t indication_register[] = {
        0x12, 0x01, 0x00, 0x01,
        0x17, 0x01, 0x00, 0x01,
        0x18, 0x01, 0x00, 0x01,
        0x19, 0x01, 0x00, 0x01,
        0x1a, 0x01, 0x00, 0x01,
    };
    static const uint8_t ui_ready[] = {
        0x10, 0x01, 0x00, 0x01,
    };
    static const uint8_t client_version[] = {
        0x11, 0x29, 0x00,
        'E', 'l', 'i', 'z', 'a', '.', 'L', 'A', '.', '2', '.', '0', '.',
        'r', '1', '-', '0', '0', '0', '8', '3', '-', 'S', 'T', 'D', '.',
        'P', 'R', 'O', 'D', '-', '1', '.', '1', '4', '1', '2', '6', '6',
        '.', '1',
    };
    static const uint8_t boot_client_version[] = {
        0x13, 0x04, 0x00, 0x01, 0x00, 0x00, 0x00,
    };
    static const uint8_t low_power[] = {
        0x01, 0x01, 0x00, 0x01,
    };
    static const uint8_t online[] = {
        0x01, 0x01, 0x00, 0x00,
    };
    static const uint8_t reset[] = {
        0x01, 0x01, 0x00, 0x04,
    };
    static const uint8_t transition_begin[] = {
        0x10, 0x01, 0x00, 0x00,
    };
    static const uint8_t transition_done[] = {
        0x10, 0x01, 0x00, 0x01,
    };
    size_t response_length = 0;
    unsigned int mode = 0xff;
    unsigned int offline_reason = 0;
    int result;

    // @ref LLP 0157#17-cellular-data — stock opens a short nicmd DMS client,
    // then fully initializes subscription value 1 and changes operating mode
    // before opening the subscription-value-2 client. Each client gets its own
    // QRTR socket and transaction sequence, matching those observed boundaries.
    if (client_open(&secondary, 2) != 0) {
        printf("dms_result boot-client-lookup-failed errno=%d\n", errno);
        return -1;
    }
    result = dms_checked_request(&secondary, 0x0069, boot_client_version,
        sizeof(boot_client_version), "boot-client-version", response,
        sizeof(response), &response_length);
    close(secondary.fd);
    if (result != 0) return result;

    if (client_open(&client, 2) != 0) {
        printf("dms_result lookup_failed errno=%d\n", errno);
        return -1;
    }
    // @ref LLP 0157#17-cellular-data — N-CLEAR stock performs these DMS
    // registrations on one primary-bound client before changing operating
    // mode. Error 60 is returned when only Bind Subscription is replayed.
    if (dms_checked_request(&client, 0x0054, bind_primary,
                sizeof(bind_primary), "bind-primary", response,
                sizeof(response), &response_length) != 0 ||
            dms_checked_request(&client, 0x0001, event_report,
                sizeof(event_report), "event-report", response,
                sizeof(response), &response_length) != 0 ||
            dms_checked_request(&client, 0x0003, indication_register,
                sizeof(indication_register), "indication-register", response,
                sizeof(response), &response_length) != 0 ||
            dms_checked_request(&client, 0x0020, NULL, 0, "capabilities-before",
                response, sizeof(response), &response_length) != 0 ||
            dms_checked_request(&client, 0x0063, NULL, 0, "prl-info", response,
                sizeof(response), &response_length) != 0 ||
            dms_checked_request(&client, 0x005e, ui_ready, sizeof(ui_ready),
                "ui-ready", response, sizeof(response), &response_length) != 0 ||
            dms_checked_request(&client, 0x0020, NULL, 0, "capabilities-after",
                response, sizeof(response), &response_length) != 0) {
        close(client.fd);
        return 1;
    }
    result = dms_checked_request(&client, 0x002d, NULL, 0, "mode-before",
        response, sizeof(response), &response_length);
    if (result != 0) {
        close(client.fd);
        return result;
    }
    parse_dms_mode(response, response_length, &mode, &offline_reason);
    printf("dms_mode phase=before status=0 mode=%u offline_reason=%u\n",
        mode, offline_reason);
    print_hex("dms_mode_response", response, response_length);

    if (mode == 0) {
        goto secondary_setup;
    }

    // OFFLINE admits neither LOW_POWER nor ONLINE on this firmware. libqmi's
    // own update flow exits OFFLINE through RESET; do that at most once now
    // that the MSS cdev, native RMTFS/PDR/TFTP services, and kernel SSR bridge
    // remain alive across a bounded modem restart. The caller reopens fresh
    // DMS clients after service republish and never loops another reset.
    // @ref LLP 0157#17-cellular-data — the supervised native modem graph may
    // use the standard OFFLINE -> RESET recovery before stock's 5 -> 1 -> 0
    // operating-mode sequence.
    if (mode == 3 && allow_offline_reset) {
        result = dms_checked_request(&client, 0x002e, reset, sizeof(reset),
            "set-reset-from-offline", response, sizeof(response),
            &response_length);
        printf("dms_reset phase=offline result=%d republish_required=%d\n",
            result, result == 0);
        close(client.fd);
        return result == 0 ? 2 : 1;
    }

    // @ref LLP 0157#17-cellular-data — stock stages the modem through low
    // power before ONLINE once it is in the recoverable mode-5 state.

    result = dms_checked_request(&client, 0x002e, low_power,
        sizeof(low_power), "set-low-power", response, sizeof(response),
        &response_length);
    if (result != 0) {
        // A minimal stage0 boot begins in OFFLINE (3), whereas stock's full
        // service graph happens to reach SHUTTING_DOWN (5) before qcrild asks
        // for LOW_POWER. Error 60 means only that 3 -> 1 is not admitted. Try
        // the ordinary 3 -> ONLINE transition directly; registration and WDS
        // remain gated below, so a rejection cannot reach bearer startup.
        // @ref LLP 0157#17-cellular-data — the proof requires an online radio,
        // but does not require reproducing Android's incidental intermediate.
        result = dms_checked_request(&client, 0x002e, online, sizeof(online),
            "set-online-direct", response, sizeof(response),
            &response_length);
        if (result == 0) {
            sleep(3);
            result = dms_checked_request(&client, 0x002d, NULL, 0,
                "mode-online-direct", response, sizeof(response),
                &response_length);
            if (result == 0) {
                parse_dms_mode(response, response_length, &mode,
                    &offline_reason);
                printf("dms_mode phase=online-direct status=0 mode=%u offline_reason=%u\n",
                    mode, offline_reason);
            }
        }
        if (result != 0 || mode != 0) {
            close(client.fd);
            return 1;
        }
        goto secondary_setup;
    }
    if (dms_checked_request(&client, 0x0021, NULL, 0, "manufacturer",
                response, sizeof(response), &response_length) != 0 ||
            dms_checked_request(&client, 0x0069, client_version,
                sizeof(client_version), "client-version", response,
                sizeof(response), &response_length) != 0 ||
            dms_checked_request(&client, 0x002d, NULL, 0, "mode-low-power",
                response, sizeof(response), &response_length) != 0 ||
            dms_checked_request(&client, 0x0064, transition_begin,
                sizeof(transition_begin), "transition-begin", response,
                sizeof(response), &response_length) != 0 ||
            dms_checked_request(&client, 0x002e, online, sizeof(online),
                "set-online", response, sizeof(response),
                &response_length) != 0) {
        close(client.fd);
        return 1;
    }
    sleep(3);
    result = dms_checked_request(&client, 0x002d, NULL, 0, "mode-online",
        response, sizeof(response), &response_length);
    if (result == 0) {
        parse_dms_mode(response, response_length, &mode, &offline_reason);
        printf("dms_mode phase=online status=0 mode=%u offline_reason=%u\n",
            mode, offline_reason);
    }
    if (result == 0)
        result = dms_checked_request(&client, 0x0064, transition_done,
            sizeof(transition_done), "transition-done", response,
            sizeof(response), &response_length);
    if (result != 0 || mode != 0) {
        close(client.fd);
        return 1;
    }

secondary_setup:
    // Stock waits until the value-1 client has made the radio ONLINE before
    // creating the value-2 client. Keep that global-mode boundary exact: an
    // earlier value-2 UI-ready registration can otherwise change admission of
    // the primary client's Set Operating Mode request.
    // @ref LLP 0157#17-cellular-data — preserve N-CLEAR's observed DMS client
    // ordering, including manufacturer before the secondary mode query.
    if (client_open(&secondary, 2) != 0) {
        printf("dms_result secondary-lookup-failed errno=%d\n", errno);
        close(client.fd);
        return -1;
    }
    if (dms_checked_request(&secondary, 0x0054, bind_secondary,
                sizeof(bind_secondary), "secondary-bind", response,
                sizeof(response), &response_length) != 0 ||
            dms_checked_request(&secondary, 0x0001, event_report,
                sizeof(event_report), "secondary-event-report", response,
                sizeof(response), &response_length) != 0 ||
            dms_checked_request(&secondary, 0x0003, indication_register,
                sizeof(indication_register), "secondary-indication-register",
                response, sizeof(response), &response_length) != 0 ||
            dms_checked_request(&secondary, 0x0020, NULL, 0,
                "secondary-capabilities-before", response,
                sizeof(response), &response_length) != 0 ||
            dms_checked_request(&secondary, 0x0063, NULL, 0,
                "secondary-prl-info", response, sizeof(response),
                &response_length) != 0 ||
            dms_checked_request(&secondary, 0x005e, ui_ready,
                sizeof(ui_ready), "secondary-ui-ready", response,
                sizeof(response), &response_length) != 0 ||
            dms_checked_request(&secondary, 0x0020, NULL, 0,
                "secondary-capabilities-after", response,
                sizeof(response), &response_length) != 0 ||
            dms_checked_request(&secondary, 0x0021, NULL, 0,
                "secondary-manufacturer", response, sizeof(response),
                &response_length) != 0 ||
            dms_checked_request(&secondary, 0x002d, NULL, 0,
                "secondary-mode", response, sizeof(response),
                &response_length) != 0) {
        close(client.fd);
        close(secondary.fd);
        return 1;
    }
    parse_dms_mode(response, response_length, &mode, &offline_reason);
    printf("dms_mode phase=secondary status=0 mode=%u offline_reason=%u\n",
        mode, offline_reason);
    result = dms_checked_request(&secondary, 0x0069, client_version,
        sizeof(client_version), "secondary-client-version", response,
        sizeof(response), &response_length);
    close(client.fd);
    close(secondary.fd);
    return result == 0 && mode == 0 ? 0 : 1;
}

static int parse_uim_card_status(const uint8_t *response, size_t length) {
    size_t offset = sizeof(struct qmi_header);

    while (offset + 3 <= length) {
        uint8_t type = response[offset++];
        uint16_t tlv_length = get_le16(response + offset);
        const uint8_t *value;
        size_t pos;
        unsigned int card_count;
        unsigned int card;
        offset += 2;
        if (offset + tlv_length > length) return -1;
        value = response + offset;
        if (type != 0x10 || tlv_length < 9) {
            offset += tlv_length;
            continue;
        }
        card_count = value[8];
        pos = 9;
        printf("uim_cards count=%u gw_primary=0x%04x gw_secondary=0x%04x\n",
            card_count, get_le16(value), get_le16(value + 4));
        for (card = 0; card < card_count && pos + 6 <= tlv_length;
                card++) {
            unsigned int state = value[pos++];
            unsigned int upin = value[pos++];
            unsigned int apps;
            unsigned int app;
            pos += 3;
            apps = value[pos++];
            printf("uim_card index=%u state=%u upin=%u apps=%u\n", card,
                state, upin, apps);
            for (app = 0; app < apps && pos + 7 <= tlv_length; app++) {
                unsigned int app_type = value[pos++];
                unsigned int app_state = value[pos++];
                unsigned int aid_length;
                unsigned int pin1;
                pos += 4;
                aid_length = value[pos++];
                if (pos + aid_length + 7 > tlv_length) return -1;
                pos += aid_length;
                pos++;
                pin1 = value[pos++];
                pos += 5;
                printf("uim_app card=%u index=%u type=%u state=%u pin1=%u aid_bytes=%u\n",
                    card, app, app_type, app_state, pin1, aid_length);
                if (state == 1 &&
#ifdef EXPOSE_RUNG17B_CALL_ENABLED
                        card + 1u == EXPOSE_RUNG17B_UIM_PHYSICAL_SLOT &&
                        app_type == EXPOSE_RUNG17B_UIM_APPLICATION_TYPE &&
#else
                        (app_type == 1 || app_type == 2) &&
#endif
                        app_state == 7 && (pin1 == 2 || pin1 == 3)) {
                    provisioning_slot = (uint8_t)(card + 1);
                    provisioning_aid_length = aid_length;
                    if (provisioning_aid_length > sizeof(provisioning_aid))
                        provisioning_aid_length = sizeof(provisioning_aid);
                    memcpy(provisioning_aid, value + pos - aid_length - 7,
                        provisioning_aid_length);
                    print_hex("uim_selected_aid", provisioning_aid,
                        provisioning_aid_length);
                    return 1;
                }
            }
        }
        return 0;
    }
    return -1;
}

static int activate_uim_provisioning(void) {
    struct qmi_client client;
    uint8_t request[64];
    uint8_t response[1024];
    uint8_t session_change[2] = {
#ifdef EXPOSE_RUNG17B_CALL_ENABLED
        EXPOSE_RUNG17B_UIM_SESSION_TYPE,
#else
        2,
#endif
        1,
    };
    uint8_t application[34];
    size_t request_length = 0;
    size_t response_length = 0;
    uint16_t error = 0xffff;
    int result = -1;

    if (provisioning_slot == 0 || provisioning_aid_length == 0) {
        puts("uim_provisioning result=no_ready_application");
        return 1;
    }
#ifdef EXPOSE_RUNG17B_CALL_ENABLED
    if (provisioning_slot != EXPOSE_RUNG17B_UIM_PHYSICAL_SLOT) {
        puts("uim_provisioning result=target_slot_mismatch");
        return 1;
    }
#endif
    if (client_open(&client, 11) != 0) {
        printf("uim_provisioning lookup_failed errno=%d\n", errno);
        return -1;
    }
    application[0] = provisioning_slot;
    application[1] = (uint8_t)provisioning_aid_length;
    memcpy(application + 2, provisioning_aid, provisioning_aid_length);
    append_tlv(request, sizeof(request), &request_length, 0x01,
        session_change, sizeof(session_change));
    append_tlv(request, sizeof(request), &request_length, 0x10,
        application, (uint16_t)(provisioning_aid_length + 2));
    if (qmi_request(&client, 0x0038, request, request_length, response,
            sizeof(response), &response_length) != 0) {
        printf("uim_provisioning transport_failed errno=%d\n", errno);
        close(client.fd);
        return -1;
    }
    result = response_result(response, response_length, &error);
    printf("uim_provisioning session=secondary-gw slot=%u status=%d qmi_error=%u bytes=%zu\n",
        provisioning_slot, result, error, response_length);
    print_hex("uim_provisioning_response", response, response_length);
    close(client.fd);
    return result;
}

static int bootstrap_checked_request(struct qmi_client *client,
        const char *domain, uint16_t message, const uint8_t *request,
        size_t request_length) {
    uint8_t response[1024];
    size_t response_length = 0;
    uint16_t error = 0xffff;
    int result;

    if (qmi_request(client, message, request, request_length, response,
            sizeof(response), &response_length) != 0) {
        printf("bootstrap domain=%s message=0x%04x transport_failed errno=%d\n",
            domain, message, errno);
        return -1;
    }
    result = response_result(response, response_length, &error);
    printf("bootstrap domain=%s message=0x%04x status=%d qmi_error=%u bytes=%zu\n",
        domain, message, result, error, response_length);
    return result;
}

#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
static int bootstrap_expected_qmi_error(struct qmi_client *client,
        const char *domain, uint16_t message, uint16_t expected_error) {
    uint8_t response[1024];
    size_t response_length = 0;
    uint16_t error = 0xffff;
    int result;

    if (qmi_request(client, message, NULL, 0, response, sizeof(response),
            &response_length) != 0) {
        printf("bootstrap domain=%s message=0x%04x transport_failed errno=%d\n",
            domain, message, errno);
        return 1;
    }
    result = response_result(response, response_length, &error);
    printf("bootstrap domain=%s message=0x%04x status=%s qmi_error=%u bytes=%zu\n",
        domain, message,
        result == 1 && error == expected_error ? "expected-failure" :
            "unexpected-result",
        error, response_length);
    return result == 1 && error == expected_error ? 0 : 1;
}
#endif

static int bootstrap_pdc(struct qmi_client *client, const char *domain) {
    static const uint8_t enable_refresh[] = { 0x11, 0x01, 0x00, 0x01 };

    if (client_open(client, 36) != 0) {
        printf("bootstrap domain=pdc lookup_failed errno=%d\n", errno);
        return -1;
    }
    // Stock's first two PDC clients only register for refresh notification.
    // @ref LLP 0157#17-cellular-data — replay only the non-mutating native
    // registration that precedes stock's radio operating-mode transition.
    return bootstrap_checked_request(client, domain, 0x0020,
        enable_refresh, sizeof(enable_refresh));
}

struct pdc_qms_indication_snapshot {
    uint16_t message_id;
    uint8_t packet[1024];
    size_t packet_length;
    int available;
};

static int observe_pdc_qms_indication(uint16_t message_id,
        const uint8_t *packet, size_t packet_length, void *opaque) {
    struct pdc_qms_indication_snapshot *snapshot = opaque;

    if (snapshot == NULL || message_id != snapshot->message_id) return 0;
    if (snapshot->available || packet_length > sizeof(snapshot->packet))
        return -1;
    memcpy(snapshot->packet, packet, packet_length);
    snapshot->packet_length = packet_length;
    snapshot->available = 1;
    return 0;
}

static int pdc_qms_exchange(struct qmi_client *client, const char *phase,
        uint16_t message, const uint8_t *request, size_t request_length,
        int expect_indication, uint8_t *completion,
        size_t completion_capacity, size_t *completion_length) {
    struct pdc_qms_indication_snapshot observed = {
        .message_id = message,
    };
    struct expose_qmi_pdc_result response_result_fields;
    uint8_t response[1024];
    uint8_t indication[1024];
    size_t response_length = 0;
    size_t indication_length = 0;
    uint16_t indication_result = UINT16_MAX;

    if (expect_indication && (completion == NULL ||
            completion_length == NULL || completion_capacity == 0u)) {
        errno = EINVAL;
        return -1;
    }

    /* PDC QMS may publish the operation indication before its matching
     * response. Observe it while waiting for the transaction-bound response
     * so the shared QRTR socket cannot silently discard the only completion
     * event.
     * @ref LLP 0157#17b-phone-call — the IMS bootstrap preceding a native
     * call must remain ordered and fail closed across interleaved QMI traffic. */
    if (qmi_request_observed(client, message, request, request_length,
            response, sizeof(response), &response_length, 30000,
            expect_indication ? observe_pdc_qms_indication : NULL,
            expect_indication ? &observed : NULL) != 0) {
        printf("pdc_qms phase=%s message=0x%04x transport_failed errno=%d\n",
            phase, message, errno);
        return -1;
    }
    if (expose_qmi_pdc_parse_response_result(response, response_length,
            message, &response_result_fields) != 0) {
        printf("pdc_qms phase=%s message=0x%04x response=malformed bytes=%zu\n",
            phase, message, response_length);
        return -1;
    }
    printf("pdc_qms phase=%s message=0x%04x status=%d qmi_error=%u bytes=%zu\n",
        phase, message, response_result_fields.result == 0u ? 0 : 1,
        response_result_fields.error, response_length);
    if (!expose_qmi_pdc_result_is_success(&response_result_fields)) return 1;
    if (!expect_indication) return 0;
    if (observed.available) {
        memcpy(indication, observed.packet, observed.packet_length);
        indication_length = observed.packet_length;
    } else if (qmi_wait_indication(client, message, indication,
            sizeof(indication), &indication_length) != 0) {
        printf("pdc_qms phase=%s indication=0x%04x wait_failed errno=%d\n",
            phase, message, errno);
        return -1;
    }
    if (expose_qmi_pdc_parse_indication_result(indication,
            indication_length, message, &indication_result) != 0) {
        printf("pdc_qms phase=%s indication=0x%04x status=malformed bytes=%zu\n",
            phase, message, indication_length);
        return -1;
    }
    printf("pdc_qms phase=%s indication=0x%04x result=%u bytes=%zu\n",
        phase, message, indication_result, indication_length);
    if (indication_result != 0u) return 1;
    if (indication_length > completion_capacity) {
        errno = EMSGSIZE;
        return -1;
    }
    memcpy(completion, indication, indication_length);
    *completion_length = indication_length;
    return 0;
}

#ifndef EXPOSE_RUNG17B_PDC_TARGET_SELECTOR
#define EXPOSE_RUNG17B_PDC_TARGET_SELECTOR (-1)
#endif

#if EXPOSE_RUNG17B_PDC_TARGET_SELECTOR < -1 || \
        EXPOSE_RUNG17B_PDC_TARGET_SELECTOR > 2
#error "EXPOSE_RUNG17B_PDC_TARGET_SELECTOR must be -1 or an attested selector 0..2"
#endif
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE) && \
        EXPOSE_RUNG17B_PDC_TARGET_SELECTOR != -1
#error "v29 NAS owner lifetime is targetless and forbids call-target admission"
#endif

static int bootstrap_pdc_qms_selector(uint32_t selector,
        int target_required) {
    struct expose_qmi_pdc_selected_config selected;
    struct qmi_client query = { .fd = -1 };
    uint8_t request[3u + 5u + EXPOSE_QMI_PDC_MAX_CONFIG_ID];
    uint8_t indication[1024];
    size_t request_length = 0;
    size_t indication_length = 0;
    char phase[48];
    int result = 0;

    /* PDC 0x22 has no request token that is echoed by its indication. Use a
     * fresh QRTR client for every selector so a delayed completion from a
     * previous selector can never be admitted as the next selector's result.
     * @ref LLP 0157#17b-phone-call — modem configuration identity must be
     * unambiguous before native IMS call admission. */
    if (client_open(&query, 36) != 0) {
        printf("pdc_qms selector=%u lookup_failed errno=%d admission=%s\n",
            selector, errno, target_required ? "blocked" : "informational");
        return target_required ? 1 : 0;
    }

    if (expose_qmi_pdc_build_get_selected_config(selector, request,
            sizeof(request), &request_length) != 0) {
        errno = EPROTO;
        result = -1;
        goto finish;
    }
    snprintf(phase, sizeof(phase), "selected-selector-%u", selector);
    if (pdc_qms_exchange(&query, phase, EXPOSE_QMI_PDC_GET_SELECTED_CONFIG,
            request, request_length, 1, indication, sizeof(indication),
            &indication_length) != 0) {
        printf("pdc_qms selector=%u result=query_failed admission=%s\n",
            selector, target_required ? "blocked" : "informational");
        result = target_required ? 1 : 0;
        goto finish;
    }
    if (expose_qmi_pdc_parse_selected_indication(indication,
            indication_length, EXPOSE_QMI_PDC_GET_SELECTED_CONFIG,
            &selected) != 0 || selected.indication_result != 0u) {
        printf("pdc_qms selector=%u selected=malformed admission=%s\n",
            selector, target_required ? "blocked" : "informational");
        result = target_required ? 1 : 0;
        goto finish;
    }
    printf("pdc_qms selector=%u active=%d active_id_length=%zu pending=%d pending_id_length=%zu target_required=%d\n",
        selector, selected.active_present, selected.active_id_length,
        selected.pending_present, selected.pending_id_length, target_required);
    if (selected.pending_present) {
        printf("pdc_qms selector=%u result=pending_transition admission=%s\n",
            selector, target_required ? "blocked" : "informational");
        result = target_required ? 1 : 0;
        goto finish;
    }
    if (!selected.active_present) {
        if (target_required)
            printf("pdc_qms selector=%u result=target_active_id_absent\n",
                selector);
        result = target_required ? 1 : 0;
        goto finish;
    }

    if (expose_qmi_pdc_build_get_config_info(selected.active_id,
            selected.active_id_length, request, sizeof(request),
            &request_length) != 0) {
        errno = EPROTO;
        result = -1;
        goto finish;
    }
    snprintf(phase, sizeof(phase), "info-selector-%u", selector);
    if (pdc_qms_exchange(&query, phase, EXPOSE_QMI_PDC_GET_CONFIG_INFO,
            request, request_length, 1, indication, sizeof(indication),
            &indication_length) != 0) {
        printf("pdc_qms selector=%u result=active_info_failed admission=%s\n",
            selector, target_required ? "blocked" : "informational");
        result = target_required ? 1 : 0;
        goto finish;
    }
    printf("pdc_qms selector=%u result=active_info_ok active_id_length=%zu\n",
        selector, selected.active_id_length);
finish:
    close(query.fd);
    return result;
}

static struct expose_qmi_wds_pdc_qms_contract bootstrap_pdc_qms(
        struct qmi_client *control) {
    static const uint8_t register_events[] = {
        0x10, 0x01, 0x00, 0x01,
        0x11, 0x01, 0x00, 0x01,
    };
    uint32_t selector;
    int bootstrap_result = 0;
    int target_selector_result = 1;

    if (client_open(control, 36) != 0) {
        printf("pdc_qms lookup_failed errno=%d\n", errno);
        return expose_qmi_wds_pdc_qms_contract_result(-1,
            EXPOSE_RUNG17B_PDC_TARGET_SELECTOR, target_selector_result);
    }
    // The expanded serial-pinned stock trace places this complete, read-only
    // QMS selected-config discovery before Voice, NAS, and the first DMS
    // capability query. Configuration IDs are read at runtime from 0x22 and
    // passed directly to 0x28; embedding an ID copied from another handset is
    // forbidden even when the carrier is the same.
    // @ref LLP 0157#17-cellular-data — reproduce the retained pre-DMS PDC/QMS
    // contract exactly while keeping installed modem configuration read-only.
    if (pdc_qms_exchange(control, "register-events", 0x0020,
            register_events, sizeof(register_events), 0, NULL, 0, NULL) != 0)
        bootstrap_result = 1;
    for (selector = 0; selector <= 2; selector++) {
        int target_required =
            EXPOSE_RUNG17B_PDC_TARGET_SELECTOR == (int)selector;
        int selector_result;

        selector_result = bootstrap_pdc_qms_selector(selector,
            target_required);
        if (selector_result < 0) bootstrap_result = 1;
        if (target_required) target_selector_result = selector_result;
    }
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    if (EXPOSE_RUNG17B_PDC_TARGET_SELECTOR < 0) {
        puts("pdc_qms result=target_selector_unset call_admission=blocked");
    }
#endif
    return expose_qmi_wds_pdc_qms_contract_result(bootstrap_result,
        EXPOSE_RUNG17B_PDC_TARGET_SELECTOR, target_selector_result);
}

#ifndef EXPOSE_RUNG17B_CALL_ENABLED
#ifndef EXPOSE_QMI_TIME_GENOFF_OFFSET
#define EXPOSE_QMI_TIME_GENOFF_OFFSET UINT64_C(1468905512473)
#endif
#endif

#define EXPOSE_QMI_TIME_EPOCH_DELTA_MS UINT64_C(315964800000)
#define EXPOSE_QMI_TIME_MAX_RTC_SKEW_MS UINT64_C(300000)
#define EXPOSE_QMI_TIME_SECONDARY_PERSISTENCE "/data/vendor/time/ats_2"

#ifdef EXPOSE_RUNG17B_CALL_ENABLED
static int read_time_persistence(const char *path, uint64_t *value) {
    struct stat status;
    uint8_t bytes[8];
    size_t offset = 0;
    int fd;
    int saved_errno;

    if (path == NULL || value == NULL) {
        errno = EINVAL;
        return -1;
    }
    fd = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) return -1;
    if (fstat(fd, &status) != 0) {
        saved_errno = errno;
        close(fd);
        errno = saved_errno;
        return -1;
    }
    if (!S_ISREG(status.st_mode) || status.st_size != (off_t)sizeof(bytes)) {
        saved_errno = EINVAL;
        close(fd);
        errno = saved_errno;
        return -1;
    }
    while (offset < sizeof(bytes)) {
        ssize_t count = read(fd, bytes + offset, sizeof(bytes) - offset);

        if (count < 0 && errno == EINTR) continue;
        if (count <= 0) {
            saved_errno = count == 0 ? EIO : errno;
            close(fd);
            errno = saved_errno;
            return -1;
        }
        offset += (size_t)count;
    }
    if (close(fd) != 0) return -1;
    *value = (uint64_t)get_le32(bytes) |
        ((uint64_t)get_le32(bytes + 4) << 32);
    return 0;
}

static int read_arch_qtimer(uint64_t *counter, uint32_t *frequency) {
#if defined(__aarch64__)
    uint64_t raw_counter;
    uint64_t raw_frequency;

    __asm__ volatile("mrs %0, cntfrq_el0" : "=r"(raw_frequency));
    __asm__ volatile("isb\n\tmrs %0, cntvct_el0" : "=r"(raw_counter));
    if (raw_frequency < UINT64_C(1000000) ||
            raw_frequency > UINT64_C(1000000000) ||
            raw_frequency > UINT32_MAX) {
        errno = ERANGE;
        return -1;
    }
    *counter = raw_counter;
    *frequency = (uint32_t)raw_frequency;
    return 0;
#else
    (void)counter;
    (void)frequency;
    errno = ENOTSUP;
    return -1;
#endif
}

static int qtimer_milliseconds(uint64_t counter, uint32_t frequency,
        uint64_t *milliseconds) {
    uint64_t seconds;
    uint64_t remainder;

    if (frequency == 0 || milliseconds == NULL) {
        errno = EINVAL;
        return -1;
    }
    seconds = counter / frequency;
    remainder = counter % frequency;
    if (seconds > UINT64_MAX / UINT64_C(1000)) {
        errno = EOVERFLOW;
        return -1;
    }
    *milliseconds = seconds * UINT64_C(1000) +
        (remainder * UINT64_C(1000)) / frequency;
    return 0;
}

static int rtc_days_in_month(int year, int month) {
    static const uint8_t days[] = {
        31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31,
    };
    int result;

    if (month < 1 || month > 12) return -1;
    result = days[month - 1];
    if (month == 2 && (year % 4 == 0) &&
            (year % 100 != 0 || year % 400 == 0))
        result++;
    return result;
}

static int rtc_to_unix_milliseconds(const struct rtc_time *rtc,
        uint64_t *milliseconds) {
    int year;
    int month;
    int day;
    int adjusted_year;
    unsigned int era_year;
    unsigned int day_of_year;
    unsigned int day_of_era;
    int64_t era;
    int64_t days;
    uint64_t seconds;

    if (rtc == NULL || milliseconds == NULL) {
        errno = EINVAL;
        return -1;
    }
    year = rtc->tm_year + 1900;
    month = rtc->tm_mon + 1;
    day = rtc->tm_mday;
    if (year < 2020 || year > 2100 || month < 1 || month > 12 ||
            day < 1 || day > rtc_days_in_month(year, month) ||
            rtc->tm_hour < 0 || rtc->tm_hour > 23 || rtc->tm_min < 0 ||
            rtc->tm_min > 59 || rtc->tm_sec < 0 || rtc->tm_sec > 60) {
        errno = ERANGE;
        return -1;
    }

    /* Gregorian civil date to days since 1970-01-01. */
    adjusted_year = year - (month <= 2 ? 1 : 0);
    era = adjusted_year >= 0 ? adjusted_year / 400 :
        (adjusted_year - 399) / 400;
    era_year = (unsigned int)(adjusted_year - (int)(era * 400));
    day_of_year = (153u * (unsigned int)(month + (month > 2 ? -3 : 9)) +
        2u) / 5u + (unsigned int)day - 1u;
    day_of_era = era_year * 365u + era_year / 4u - era_year / 100u +
        day_of_year;
    days = era * 146097 + (int64_t)day_of_era - 719468;
    if (days < 0) {
        errno = ERANGE;
        return -1;
    }
    seconds = (uint64_t)days * UINT64_C(86400) +
        (uint64_t)rtc->tm_hour * UINT64_C(3600) +
        (uint64_t)rtc->tm_min * UINT64_C(60) + (uint64_t)rtc->tm_sec;
    if (seconds > UINT64_MAX / UINT64_C(1000)) {
        errno = EOVERFLOW;
        return -1;
    }
    *milliseconds = seconds * UINT64_C(1000);
    return 0;
}

static int derive_time_wire_offset(uint64_t *wire_offset,
        uint64_t *rtc_skew, uint32_t *timer_frequency) {
    struct rtc_time rtc;
    struct stat secondary_status;
    uint64_t persistent_genoff;
    uint64_t secondary_genoff;
    uint64_t before;
    uint64_t after;
    uint64_t midpoint;
    uint64_t qtimer_ms;
    uint64_t rtc_ms;
    uint64_t reconstructed;
    uint32_t before_frequency;
    uint32_t after_frequency;
    int rtc_fd;
    int saved_errno;

    if (read_time_persistence(EXPOSE_RUNG17B_TIME_PERSISTENCE_PATH,
            &persistent_genoff) != 0)
        return -1;
    if (lstat(EXPOSE_QMI_TIME_SECONDARY_PERSISTENCE, &secondary_status) == 0) {
        if (!S_ISREG(secondary_status.st_mode) ||
                read_time_persistence(EXPOSE_QMI_TIME_SECONDARY_PERSISTENCE,
                    &secondary_genoff) != 0 ||
                secondary_genoff != persistent_genoff) {
            errno = EPROTO;
            return -1;
        }
    } else if (errno != ENOENT) {
        return -1;
    }
    if (wire_offset == NULL || rtc_skew == NULL || timer_frequency == NULL) {
        errno = EINVAL;
        return -1;
    }
    if (persistent_genoff <= EXPOSE_QMI_TIME_EPOCH_DELTA_MS) {
        errno = ERANGE;
        return -1;
    }
    if (read_arch_qtimer(&before, &before_frequency) != 0)
        return -1;

    rtc_fd = open("/dev/rtc0", O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (rtc_fd < 0) return -1;
    if (fstat(rtc_fd, &secondary_status) != 0 ||
            !S_ISCHR(secondary_status.st_mode) ||
            ioctl(rtc_fd, RTC_RD_TIME, &rtc) != 0) {
        saved_errno = errno != 0 ? errno : EINVAL;
        close(rtc_fd);
        errno = saved_errno;
        return -1;
    }
    if (close(rtc_fd) != 0 ||
            read_arch_qtimer(&after, &after_frequency) != 0)
        return -1;
    if (before_frequency != after_frequency || after < before ||
            after - before > before_frequency) {
        errno = EPROTO;
        return -1;
    }
    midpoint = before + (after - before) / 2u;
    if (qtimer_milliseconds(midpoint, before_frequency, &qtimer_ms) != 0 ||
            rtc_to_unix_milliseconds(&rtc, &rtc_ms) != 0)
        return -1;
    if (persistent_genoff > UINT64_MAX - qtimer_ms) {
        errno = EOVERFLOW;
        return -1;
    }
    reconstructed = persistent_genoff + qtimer_ms;
    *rtc_skew = reconstructed > rtc_ms ? reconstructed - rtc_ms :
        rtc_ms - reconstructed;
    if (*rtc_skew > EXPOSE_QMI_TIME_MAX_RTC_SKEW_MS) {
        errno = ERANGE;
        return -1;
    }
    *timer_frequency = before_frequency;
    *wire_offset = persistent_genoff - EXPOSE_QMI_TIME_EPOCH_DELTA_MS;
    return 0;
}
#endif

static int bootstrap_time(struct qmi_client *client) {
    uint64_t device_genoff_offset;
    uint8_t request[18];
    uint8_t base[4];
    uint8_t offset[8];
    size_t request_length = 0;
#ifdef EXPOSE_RUNG17B_CALL_ENABLED
    uint64_t rtc_skew = 0;
    uint32_t timer_frequency = 0;

    if (derive_time_wire_offset(&device_genoff_offset, &rtc_skew,
            &timer_frequency) != 0) {
        printf("time_sync source=persist-read-only result=failed errno=%d\n",
            errno);
        return -1;
    }
#else
    device_genoff_offset = EXPOSE_QMI_TIME_GENOFF_OFFSET;
#endif

    put_le32(base,
#ifdef EXPOSE_RUNG17B_CALL_ENABLED
        EXPOSE_RUNG17B_TIME_BASE
#else
        2u
#endif
    );
    put_le64(offset, device_genoff_offset);
    if (append_tlv(request, sizeof(request), &request_length, 0x01,
            base, sizeof(base)) != 0 ||
            append_tlv(request, sizeof(request), &request_length, 0x02,
            offset, sizeof(offset)) != 0) {
        errno = EMSGSIZE;
        return -1;
    }
    if (client_open(client, 22) != 0) {
        printf("bootstrap domain=time-genoff lookup_failed errno=%d\n", errno);
        return -1;
    }
    // The stock pre-DMS trace identifies service 22/message 0x0020 as the
    // first time-daemon request before qcrild observes DMS mode 5. Independent
    // N-PINK boots proved that ATS_USER is persisted state: one boot's final
    // value was exactly the next boot's initial value. A credited build reads
    // that target-owned file without modifying it, validates the reconstructed
    // wall clock against RTC+architectural qtimer, then converts from the Unix
    // epoch domain to the modem wire domain. Captured numeric offsets are not
    // call-admissible.
    // @ref LLP 0157#17-cellular-data — reproduce the smallest native modem
    // boot contract demonstrated by serial-pinned stock traces.
#ifdef EXPOSE_RUNG17B_CALL_ENABLED
    printf("time_sync source=persist-read-only base=%u qtimer_frequency=%u rtc_skew_ms=%llu\n",
        EXPOSE_RUNG17B_TIME_BASE, timer_frequency,
        (unsigned long long)rtc_skew);
#else
    puts("time_sync source=diagnostic-captured-offset base=2");
#endif
    return bootstrap_checked_request(client, "time-genoff", 0x0020,
        request, request_length);
}

static int bootstrap_voice_global(struct qmi_client *client) {
    static const uint8_t indication_register[] = {
        0x13, 0x01, 0x00, 0x01,
        0x14, 0x01, 0x00, 0x01,
        0x18, 0x01, 0x00, 0x01,
    };

    if (client_open(client, 9) != 0) {
        printf("bootstrap domain=voice-global lookup_failed errno=%d\n", errno);
        return -1;
    }
    if (bootstrap_checked_request(client, "voice-global-query", 0x002f,
            NULL, 0) != 0)
        return 1;
    return bootstrap_checked_request(client, "voice-global-indications",
        0x0003, indication_register, sizeof(indication_register));
}

static int bootstrap_voice(struct qmi_client *client,
        unsigned int subscription, int full_sequence) {
    static const uint8_t bind_primary[] = { 0x01, 0x01, 0x00, 0x00 };
    static const uint8_t bind_secondary[] = { 0x01, 0x01, 0x00, 0x01 };
    static const uint8_t config_selector[] = { 0x01, 0x01, 0x00, 0x05 };
    static const uint8_t query_selector[] = { 0x01, 0x01, 0x00, 0x11 };
    static const uint8_t indication_types[] = {
        0x11, 0x1c, 0x15, 0x14, 0x1b, 0x20, 0x1e, 0x24, 0x23,
        0x27, 0x1f, 0x17, 0x29, 0x2f, 0x30, 0x2d, 0x10, 0x31,
    };
    const uint8_t *bind = subscription == 0 ? bind_primary : bind_secondary;
    int needs_bind = client->fd < 0;
    int result = 0;
    size_t i;

    if (needs_bind && client_open(client, 9) != 0) {
        printf("bootstrap domain=voice lookup_failed errno=%d\n", errno);
        return -1;
    }
    printf("bootstrap_voice subscription=%u full=%d\n", subscription,
        full_sequence);
    if (needs_bind &&
            bootstrap_checked_request(client, "voice-bind", 0x0044, bind,
                sizeof(bind_primary)) != 0)
        result = 1;
    if (!full_sequence) return result;

    // Stock receives QMI error 90 for this selector on both retained clients,
    // then continues with the indication stream. Preserve that observed error
    // as part of the protocol rather than making it a bootstrap failure.
    (void)bootstrap_checked_request(client, "voice-config-selector", 0x004e,
        config_selector, sizeof(config_selector));
    for (i = 0; i < sizeof(indication_types); i++) {
        uint8_t indication[] = { indication_types[i], 0x01, 0x00, 0x01 };

        if (bootstrap_checked_request(client, "voice-indication", 0x0003,
                indication, sizeof(indication)) != 0)
            result = 1;
    }
    if (bootstrap_checked_request(client, "voice-query", 0x001e,
            NULL, 0) != 0)
        result = 1;
    if (bootstrap_checked_request(client, "voice-query-selector", 0x0080,
            query_selector, sizeof(query_selector)) != 0)
        result = 1;
    return result;
}

#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
#if !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW) || \
        !defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW_QUIET)
static int parse_imsa_u32_tlv(const uint8_t *message, size_t length,
        uint8_t wanted_type, uint32_t *value) {
    return expose_qmi_wire_exact_u32_tlv(message, length, wanted_type,
        value);
}
#endif

static int bind_imss(struct qmi_client *client, uint32_t binding,
        const char *domain) {
    uint8_t request[16];
    size_t request_length = 0;

    put_le32(&binding, binding);
    if (append_tlv(request, sizeof(request), &request_length, 0x01,
            &binding, sizeof(binding)) != 0)
        return -1;
    return bootstrap_checked_request(client, domain, 0x0098, request,
        request_length);
}

static int bootstrap_imss(struct qmi_client *client, uint32_t binding) {
    static const uint16_t field_selectors[] = { 0x008f, 0x008f, 0x00a2 };
    static const uint8_t indications[] = {
        0x11, 0x01, 0x00, 0x01,
        0x1f, 0x01, 0x00, 0x01,
        0x2d, 0x01, 0x00, 0x01,
        0x31, 0x01, 0x00, 0x01,
    };
    size_t i;
    int result = 0;

    if (client_open(client, 18) != 0) {
        printf("bootstrap domain=imss lookup_failed binding=%u errno=%d\n",
            binding, errno);
        return -1;
    }
    printf("bootstrap_imss binding=%u\n", binding);
    if (bind_imss(client, binding, "imss-bind") != 0)
        result = 1;
    if (bootstrap_checked_request(client, "imss-supported-messages", 0x001e,
            NULL, 0) != 0)
        result = 1;
    for (i = 0; i < sizeof(field_selectors) /
            sizeof(field_selectors[0]); i++) {
        uint8_t request[8];
        size_t request_length = 0;
        uint16_t selector = field_selectors[i];

        put_le16(&selector, selector);
        if (append_tlv(request, sizeof(request), &request_length, 0x01,
                &selector, sizeof(selector)) != 0 ||
                bootstrap_checked_request(client, "imss-supported-fields",
                    0x001f, request, request_length) != 0)
            result = 1;
    }
    if (bootstrap_checked_request(client, "imss-indications", 0x002a,
            indications, sizeof(indications)) != 0)
        result = 1;
    if (bootstrap_checked_request(client, "imss-services-enabled", 0x0090,
            NULL, 0) != 0)
        result = 1;
    // Stock retains one IMS Settings client per subscription and performs
    // this read-only discovery/indication prefix before creating either IMS
    // WDS context. No service settings or carrier configuration are written.
    // @ref LLP 0157#17b-phone-call — reproduce the native modem-owned IMS
    // control channel without admitting Android or proprietary IMS daemons.
    return result;
}

#ifdef EXPOSE_RUNG17B_IMSS_REGISTRATION_ENABLE_EXPERIMENT
static const char *imss_registration_enable_arm(void) {
#ifdef EXPOSE_RUNG17B_IMSS_REGISTRATION_ENABLE_SEND_ONCE
    return "send";
#else
    return "reserve";
#endif
}

static int wait_imss_registration_enable_readback(void) {
    struct timespec deadline;
    int64_t origin_ms = monotonic_milliseconds();
    int64_t deadline_ms;
    int64_t now_ms;
    int wait_result;

    if (origin_ms < 0 || origin_ms > INT64_MAX - 250) return -1;
    deadline_ms = origin_ms + 250;
    deadline.tv_sec = (time_t)(deadline_ms / 1000);
    deadline.tv_nsec = (long)(deadline_ms % 1000) * 1000000L;
    for (;;) {
        if (qmi_stop_requested) {
            errno = ECANCELED;
            return -1;
        }
        now_ms = monotonic_milliseconds();
        if (now_ms < 0) return -1;
        if (now_ms >= deadline_ms) break;
        wait_result = clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME,
            &deadline, NULL);
        if (wait_result == EINTR) continue;
        if (wait_result != 0) {
            errno = wait_result;
            return -1;
        }
    }
    if (now_ms > deadline_ms + 100) {
        errno = ETIMEDOUT;
        return -1;
    }
    return 0;
}

#ifdef EXPOSE_RUNG17B_IMSS_REGISTRATION_ENABLE_RESERVE
static int reserve_imss_registration_enable_transaction(
        struct qmi_client *client) {
    if (client == NULL || client->fd < 0 || client->transaction == 0u ||
            client->transaction == UINT16_MAX)
        return -1;
    client->transaction++;
    return client->transaction != 0u ? 0 : -1;
}
#endif

static int query_imss_registration_enabled(struct qmi_client *client,
        const char *phase, uint8_t *enabled) {
    uint8_t response[512];
    size_t response_length = 0;
    uint16_t error = 0xffffu;
    int result;

    if (client == NULL || phase == NULL || enabled == NULL) return -1;
    if (qmi_request(client, EXPOSE_QMI_IMSS_GET_SERVICES_ENABLED, NULL, 0,
            response, sizeof(response), &response_length) != 0) {
        printf("imss_registration_enable arm=%s phase=%s message=0x0090 transport_failed errno=%d\n",
            imss_registration_enable_arm(), phase, errno);
        return -1;
    }
    result = response_result(response, response_length, &error);
    if (result != 0 || expose_qmi_imss_parse_registration_enabled(response,
            response_length, enabled) != 0) {
        printf("imss_registration_enable arm=%s phase=%s message=0x0090 status=%d qmi_error=%u result=response-invalid bytes=%zu\n",
            imss_registration_enable_arm(), phase, result, error,
            response_length);
        return 1;
    }
    printf("imss_registration_enable arm=%s phase=%s message=0x0090 status=0 qmi_error=0 present=1 enabled=%u bytes=%zu\n",
        imss_registration_enable_arm(), phase, (unsigned int)*enabled,
        response_length);
    return 0;
}

/*
 * Exercise one typed registration-control edge without changing its stored
 * value. A false baseline is evidence, not permission: both arms stop before
 * any setter request. The send arm reasserts true exactly once; the reserve
 * arm reserves that transaction and performs the same pre/post reads.
 *
 * @ref LLP 0157#imss-registration-enable-edge — stock registered before its
 * captured setter, so this is an idempotent edge-trigger hypothesis rather
 * than a claim that Android provisioned IMS with this message.
 */
static int run_imss_registration_enable_experiment(
        struct qmi_client *client) {
    uint8_t pre_enabled = 0xffu;
    uint8_t post_enabled = 0xffu;
    unsigned int set_requests = 0u;
    int pre_result;
    int post_result;

    pre_result = query_imss_registration_enabled(client, "pre",
        &pre_enabled);
    if (pre_result != 0) {
        printf("imss_registration_enable arm=%s result=invalid-pre set_requests=0\n",
            imss_registration_enable_arm());
        return 1;
    }
    if (pre_enabled != 1u) {
        printf("imss_registration_enable arm=%s result=refused-baseline-disabled pre_enabled=0 set_requests=0\n",
            imss_registration_enable_arm());
        return 2;
    }

#ifdef EXPOSE_RUNG17B_IMSS_REGISTRATION_ENABLE_SEND_ONCE
    {
        uint8_t request[4];
        uint8_t response[64];
        size_t request_length = 0;
        size_t response_length = 0;
        uint16_t error = 0xffffu;
        int result;

        if (expose_qmi_imss_build_registration_enabled(1u, request,
                sizeof(request), &request_length) != 0)
            return 1;
        set_requests = 1u;
        if (qmi_request(client, EXPOSE_QMI_IMSS_SET_SERVICES_ENABLED,
                request, request_length, response, sizeof(response),
                &response_length) != 0) {
            printf("imss_registration_enable arm=send phase=set message=0x008f requested=1 transport_failed errno=%d set_requests=1 transactions_reserved=0\n",
                errno);
            return 1;
        }
        result = response_result(response, response_length, &error);
        if (result != 0 || expose_qmi_imss_set_response_is_success(response,
                response_length) != 0) {
            printf("imss_registration_enable arm=send phase=set message=0x008f requested=1 status=%d qmi_error=%u result=response-invalid bytes=%zu set_requests=1 transactions_reserved=0\n",
                result, error, response_length);
            return 1;
        }
        printf("imss_registration_enable arm=send phase=set message=0x008f requested=1 status=0 qmi_error=0 bytes=%zu set_requests=1 transactions_reserved=0\n",
            response_length);
    }
#else
    if (reserve_imss_registration_enable_transaction(client) != 0) {
        puts("imss_registration_enable arm=reserve phase=set message=0x008f requested=1 result=reservation-invalid set_requests=0 transactions_reserved=0");
        return 1;
    }
    puts("imss_registration_enable arm=reserve phase=set message=0x008f requested=1 result=reserved set_requests=0 transactions_reserved=1");
#endif

    /* Keep the readback boundary common while giving the modem one bounded
     * scheduling interval to emit any edge-triggered state change. */
    if (wait_imss_registration_enable_readback() != 0) {
        printf("imss_registration_enable arm=%s phase=wait result=invalid interval_ms=250 errno=%d\n",
            imss_registration_enable_arm(), errno);
        return 1;
    }
    printf("imss_registration_enable arm=%s phase=wait result=complete interval_ms=250\n",
        imss_registration_enable_arm());
    post_result = query_imss_registration_enabled(client, "post",
        &post_enabled);
    if (post_result != 0 || post_enabled != 1u) {
        printf("imss_registration_enable arm=%s result=invalid-post pre_enabled=1 set_requests=%u\n",
            imss_registration_enable_arm(), set_requests);
        return 1;
    }
    printf("imss_registration_enable arm=%s result=complete pre_enabled=1 post_enabled=1 set_requests=%u transactions_reserved=%u value_delta=0\n",
        imss_registration_enable_arm(), set_requests,
        set_requests == 0u ? 1u : 0u);
    return 0;
}
#endif

static int bootstrap_dfs_policy(struct qmi_client *client) {
    static const uint8_t endpoint_mux[] = {
        0x12, 0x08, 0x00, 0x04, 0x00, 0x00, 0x00,
        0x01, 0x00, 0x00, 0x00,
        0x13, 0x01, 0x00, 0x02,
    };
    static const uint8_t ipv6_subscription[] = {
        0x11, 0x01, 0x00, 0x06,
        0x14, 0x04, 0x00, 0xff, 0x00, 0x00, 0x00,
    };
    static const uint8_t enable_policy[] = { 0x01, 0x01, 0x00, 0x01 };
    static const uint8_t indications[] = { 0x10, 0x01, 0x00, 0x00 };
    int result = 0;

    if (client_open(client, 48) != 0) {
        printf("bootstrap domain=dfs-policy lookup_failed errno=%d\n", errno);
        return -1;
    }
    if (bootstrap_checked_request(client, "dfs-policy-endpoint", 0x0021,
            endpoint_mux, sizeof(endpoint_mux)) != 0)
        result = 1;
    if (bootstrap_checked_request(client, "dfs-policy-ipv6", 0x0021,
            ipv6_subscription, sizeof(ipv6_subscription)) != 0)
        result = 1;
    if (bootstrap_checked_request(client, "dfs-policy-enable", 0x002b,
            enable_policy, sizeof(enable_policy)) != 0)
        result = 1;
    if (bootstrap_checked_request(client, "dfs-policy-indications", 0x0003,
            indications, sizeof(indications)) != 0)
        result = 1;
    if (bootstrap_checked_request(client, "dfs-policy-query", 0x002a,
            NULL, 0) != 0)
        result = 1;
    // Stock's data-policy manager sends this exact, read-only DFS prefix
    // after the IPv6 IMS bearer connects. It is the causal boundary at which
    // IMSA changes from unregistered to registering.
    // @ref LLP 0157#17b-phone-call — reproduce the native modem data-policy
    // contract without running vendor.dpmd or importing a vendor island.
    return result;
}

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY
static int bootstrap_wms_transport_registration(struct qmi_client *client) {
    uint8_t response[64];
    size_t response_length = 0;
    size_t offset;
    uint16_t error = 0xffff;
    int result;
    unsigned int result_seen = 0;
    unsigned int registration_seen = 0;

    if (client_open(client, 5) != 0) {
        printf("bootstrap domain=wms-transport-registration lookup_failed errno=%d\n",
            errno);
        return -1;
    }
    // All three successful stock registrations create one WMS owner and send
    // this empty Get Transport Network Registration Status request after the
    // DFS policy prefix and immediately before IMSA first reports state 1.
    // The documented operation is read-only: this tests client ownership and
    // ordering, not an inferred carrier-provisioning write.
    // @ref LLP 0157#17b-phone-call — test the sole new, untried stock-row
    // omission at the state-0 boundary before declaring an architectural wall.
    if (qmi_request(client, 0x004a, NULL, 0, response, sizeof(response),
            &response_length) != 0) {
        printf("bootstrap domain=wms-transport-registration message=0x004a transport_failed errno=%d\n",
            errno);
        return -1;
    }
    result = response_result(response, response_length, &error);
    if (result != 0) {
        printf("bootstrap domain=wms-transport-registration message=0x004a status=%d qmi_error=%u bytes=%zu\n",
            result, error, response_length);
        return result;
    }
    if (response_length != sizeof(struct qmi_header) + 11u) {
        printf("bootstrap domain=wms-transport-registration message=0x004a result=response-invalid bytes=%zu\n",
            response_length);
        return 1;
    }
    for (offset = sizeof(struct qmi_header); offset < response_length;) {
        uint8_t type;
        uint16_t tlv_length;

        if (response_length - offset < 3u) {
            printf("bootstrap domain=wms-transport-registration message=0x004a result=response-invalid bytes=%zu\n",
                response_length);
            return 1;
        }
        type = response[offset++];
        tlv_length = get_le16(response + offset);

        offset += 2;
        if (tlv_length > response_length - offset) {
            printf("bootstrap domain=wms-transport-registration message=0x004a result=response-invalid bytes=%zu\n",
                response_length);
            return 1;
        }
        if (type == 0x02 && tlv_length == 4 && result_seen++ == 0) {
            /* response_result() already proved both result words are zero. */
        } else if (type == 0x10 && tlv_length == 1 &&
                registration_seen++ == 0) {
            /* Deliberately retain only presence, never the live status value. */
        } else {
            printf("bootstrap domain=wms-transport-registration message=0x004a result=response-invalid bytes=%zu\n",
                response_length);
            return 1;
        }
        offset += tlv_length;
    }
    if (result_seen != 1 || registration_seen != 1) {
        printf("bootstrap domain=wms-transport-registration message=0x004a result=response-invalid bytes=%zu\n",
            response_length);
        return 1;
    }
    printf("bootstrap domain=wms-transport-registration message=0x004a status=0 qmi_error=0 registration_present=1 bytes=%zu\n",
        response_length);
    return 0;
}
#endif

static int prepare_dfs_watch(struct qmi_client *client) {
    static const uint8_t indications[] = {
        0x11, 0x01, 0x00, 0x01,
    };

    if (client_open(client, 48) != 0) {
        printf("bootstrap domain=dfs-watch lookup_failed errno=%d\n", errno);
        return 1;
    }
    // Stock retains this notification-only DFS owner beside the IMSA/IMSS
    // clients well before any PDN exists. It is distinct from the later
    // endpoint-bound reverse-filter query client.
    // @ref LLP 0157#17b-phone-call — preserve the native DFS client topology,
    // not merely the later policy messages sent through another owner.
    return bootstrap_checked_request(client, "dfs-watch-indications", 0x0003,
        indications, sizeof(indications));
}

#ifndef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
static int dfs_query_tag(const uint8_t *indication, size_t length,
        uint8_t tag[2], uint8_t *query_items) {
    size_t offset = sizeof(struct qmi_header);
    int tag_found = 0;
    int items_found = 0;

    while (offset + 3 <= length) {
        uint8_t type = indication[offset++];
        uint16_t tlv_length = get_le16(indication + offset);

        offset += 2;
        if (offset + tlv_length > length)
            return -1;
        if (type == 0x01 && tlv_length >= 1) {
            *query_items = indication[offset];
            items_found = 1;
        } else if (type == 0x10 && tlv_length == 2) {
            memcpy(tag, indication + offset, 2);
            tag_found = 1;
        }
        offset += tlv_length;
    }
    return tag_found && items_found ? 0 : -1;
}

static int prepare_dfs_socket_queries(struct qmi_client *client) {
    static const uint8_t endpoint_mux[] = {
        0x12, 0x08, 0x00, 0x04, 0x00, 0x00, 0x00,
        0x01, 0x00, 0x00, 0x00,
        0x13, 0x01, 0x00, 0x01,
    };
    static const uint8_t indications[] = {
        0x13, 0x01, 0x00, 0x01,
        0x14, 0x04, 0x00, 0x01, 0x00, 0x00, 0x00,
    };
    if (client_open(client, 48) != 0) {
        printf("bootstrap domain=dfs-sockets lookup_failed errno=%d\n", errno);
        return -1;
    }
    if (bootstrap_checked_request(client, "dfs-sockets-endpoint", 0x0021,
            endpoint_mux, sizeof(endpoint_mux)) != 0 ||
            bootstrap_checked_request(client, "dfs-sockets-indications",
                0x0003, indications, sizeof(indications)) != 0)
        return 1;
    puts("dfs_socket_queries result=prepared");
    return 0;
}

static int handle_dfs_socket_queries(struct qmi_client *client) {
    unsigned int query;

    for (query = 0; query < 8; query++) {
        uint8_t indication[2048];
        uint8_t response[16];
        uint8_t empty_matches = 0;
        uint8_t tag[2];
        uint8_t query_items = 0;
        size_t indication_length = 0;
        size_t response_length = 0;

        if (qmi_wait_indication(client, 0x0032, indication,
                sizeof(indication), &indication_length) != 0) {
            if (errno == ETIMEDOUT && query > 0) {
                printf("dfs_socket_queries result=idle-complete batches=%u\n",
                    query);
                return 0;
            }
            printf("dfs_socket_query index=%u result=failed errno=%d\n",
                query, errno);
            return 1;
        }
        print_hex("dfs_socket_query_indication", indication,
            indication_length);
        if (dfs_query_tag(indication, indication_length, tag,
                    &query_items) != 0 ||
                append_tlv(response, sizeof(response), &response_length,
                    0x01, &empty_matches, sizeof(empty_matches)) != 0 ||
                append_tlv(response, sizeof(response), &response_length,
                    0x10, tag, sizeof(tag)) != 0 ||
                qmi_send_request_nowait(client, 0x0033, response,
                    response_length) != 0) {
            printf("dfs_socket_query index=%u result=failed errno=%d\n",
                query, errno);
            return 1;
        }
        printf("dfs_socket_query index=%u modem_items=%u native_matches=0 result=replied\n",
            query, query_items);
    }
    // DFS asks the AP to report live sockets matching modem filter templates.
    // This native image has no Android/vendor telephony sockets, so an empty
    // list is the truthful response; stock handles are deliberately not
    // replayed. The query tag is echoed exactly as required by the wire ABI.
    // @ref LLP 0157#17b-phone-call — satisfy the modem-owned reverse-filter
    // handshake from native userspace without borrowing nicmd state.
    printf("dfs_socket_queries result=max-batches batches=%u\n", query);
    return 0;
}
#endif

static int bootstrap_imsa(struct qmi_client *client) {
    uint8_t request[16];
    size_t request_length = 0;
    uint32_t secondary_subscription = EXPOSE_QMI_PROVISIONED_BINDING;
    static const uint8_t indications[] = {
        0x10, 0x01, 0x00, 0x01,
        0x11, 0x01, 0x00, 0x01,
    };

    if (client_open(client, 33) != 0) {
        printf("bootstrap domain=imsa lookup_failed errno=%d\n", errno);
        return -1;
    }
    put_le32(&secondary_subscription, EXPOSE_QMI_PROVISIONED_BINDING);
    if (append_tlv(request, sizeof(request), &request_length, 0x10,
            &secondary_subscription, sizeof(secondary_subscription)) != 0)
        return -1;
    // Stock binds the provisioned second subscription before registering for
    // IMS registration and service-status changes. These are read-only client
    // controls; the modem retains IMS policy and registration authority.
    // @ref LLP 0157#17b-phone-call — establish a native, subscription-pinned
    // IMS status channel without Android RIL, Binder, or vendor userspace.
    if (bootstrap_checked_request(client, "imsa-bind", 0x0033, request,
            request_length) != 0)
        return 1;
    return bootstrap_checked_request(client, "imsa-indications", 0x0022,
        indications, sizeof(indications));
}

#ifdef EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY
static int validate_ims_wds_continuity_nowait(struct qmi_client *client,
        struct expose_qmi_wds_connected_observation *observation,
        const char *phase, int attempt, const char *boundary);
#endif

#ifndef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
static int query_imsa_voice_ready(struct qmi_client *client,
        struct qmi_client *ims_wds_client,
        struct expose_qmi_wds_connected_observation *ims_wds_observation) {
    uint8_t response[1024];
    size_t response_length;
    uint16_t error;
    int attempt;

#ifndef EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY
    (void)ims_wds_client;
    (void)ims_wds_observation;
#endif

    for (attempt = 0; attempt < 16; attempt++) {
        uint32_t registration = UINT32_MAX;
        uint32_t registration_technology = UINT32_MAX;
        uint32_t voice_service = UINT32_MAX;
        uint32_t voice_technology = UINT32_MAX;
        int registration_result;
        int services_result;

#ifdef EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY
        /* Keep bearer poison distinct from the admitted clean IMSA timeout:
         * 0 is ready, 1 is a complete negative, and 2 is invalid evidence.
         * @ref LLP 0157#17b-phone-call — a continuity loss must fail the
         * producer itself, even though the host reducer also rejects it. */
        if (validate_ims_wds_continuity_nowait(ims_wds_client,
                ims_wds_observation, "final", attempt,
                "before-registration") != 0)
            return 2;
#endif
        response_length = 0;
        error = 0xffff;
        registration_result = qmi_request(client, 0x0020, NULL, 0, response,
            sizeof(response), &response_length);
        if (registration_result == 0)
            registration_result = response_result(response, response_length,
                &error);
        if (registration_result == 0) {
            uint32_t parsed_registration;
            uint32_t parsed_technology;

            if (parse_imsa_u32_tlv(response, response_length, 0x12,
                    &parsed_registration) != 0 ||
                    parse_imsa_u32_tlv(response, response_length, 0x14,
                    &parsed_technology) != 0) {
                registration_result = 1;
            } else {
                registration = parsed_registration;
                registration_technology = parsed_technology;
            }
        }
        printf("imsa_registration attempt=%d status=%d qmi_error=%u registration=%u technology=%u\n",
            attempt, registration_result, error, registration,
            registration_technology);

        response_length = 0;
        error = 0xffff;
        services_result = qmi_request(client, 0x0021, NULL, 0, response,
            sizeof(response), &response_length);
        if (services_result == 0)
            services_result = response_result(response, response_length,
                &error);
        if (services_result == 0) {
            uint32_t parsed_service;
            uint32_t parsed_technology;

            if (parse_imsa_u32_tlv(response, response_length, 0x11,
                    &parsed_service) != 0 ||
                    parse_imsa_u32_tlv(response, response_length, 0x14,
                    &parsed_technology) != 0) {
                services_result = 1;
            } else {
                voice_service = parsed_service;
                voice_technology = parsed_technology;
            }
        }
        printf("imsa_voice attempt=%d status=%d qmi_error=%u service=%u technology=%u\n",
            attempt, services_result, error, voice_service, voice_technology);
#ifdef EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY
        if (validate_ims_wds_continuity_nowait(ims_wds_client,
                ims_wds_observation, "final", attempt,
                "after-voice") != 0)
            return 2;
#endif
        if (registration_result == 0 && services_result == 0 &&
#ifdef EXPOSE_RUNG17B_CALL_ENABLED
                registration == EXPOSE_RUNG17B_IMSA_REGISTRATION &&
                voice_service == EXPOSE_RUNG17B_IMSA_VOICE_SERVICE &&
                registration_technology ==
                    EXPOSE_RUNG17B_IMSA_REGISTRATION_TECHNOLOGY &&
                voice_technology == EXPOSE_RUNG17B_IMSA_VOICE_TECHNOLOGY) {
#else
                registration == 2 && voice_service == 2 &&
                registration_technology == 1 && voice_technology == 1) {
#endif
            puts("imsa_ready registration=registered service=available technology=wwan");
            return 0;
        }
        if (attempt + 1 < 16) sleep(3);
    }
    puts("imsa_ready result=timeout registration_required=2 service_required=2 technology_required=1");
    return 1;
}
#endif

#ifndef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
#ifndef EXPOSE_RUNG17B_IMSA_PRE_SOCKET_ATTEMPTS
#ifdef EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY
#define EXPOSE_RUNG17B_IMSA_PRE_SOCKET_ATTEMPTS 60
#else
#define EXPOSE_RUNG17B_IMSA_PRE_SOCKET_ATTEMPTS 12
#endif
#endif
#ifndef EXPOSE_RUNG17B_IMSA_PRE_SOCKET_INTERVAL_US
#ifdef EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY
#define EXPOSE_RUNG17B_IMSA_PRE_SOCKET_INTERVAL_US 1000000
#else
#define EXPOSE_RUNG17B_IMSA_PRE_SOCKET_INTERVAL_US 100000
#endif
#endif
#if EXPOSE_RUNG17B_IMSA_PRE_SOCKET_ATTEMPTS < 1 || \
        EXPOSE_RUNG17B_IMSA_PRE_SOCKET_ATTEMPTS > 300
#error EXPOSE_RUNG17B_IMSA_PRE_SOCKET_ATTEMPTS is outside 1..300
#endif
#if EXPOSE_RUNG17B_IMSA_PRE_SOCKET_INTERVAL_US < 10000 || \
        EXPOSE_RUNG17B_IMSA_PRE_SOCKET_INTERVAL_US > 5000000
#error EXPOSE_RUNG17B_IMSA_PRE_SOCKET_INTERVAL_US is outside 10000..5000000
#endif

struct imsa_pre_window_stats {
    unsigned int attempts;
    unsigned int query_failures;
    unsigned int registration_present;
    unsigned int registration_nonzero;
};

// @ref LLP 0157#17b-phone-call — TLV presence is independent of every u32 value.
static void record_imsa_pre_window_registration(
        struct imsa_pre_window_stats *stats, int registration_present,
        uint32_t registration) {
    if (stats == NULL || !registration_present) return;
    stats->registration_present++;
    if (registration != 0u) stats->registration_nonzero++;
}

static int wait_imsa_registration_started(struct qmi_client *client,
        struct imsa_pre_window_stats *stats) {
    uint8_t response[1024];
    int attempt;

    if (stats == NULL) return 1;
    memset(stats, 0, sizeof(*stats));
    for (attempt = 0; attempt < EXPOSE_RUNG17B_IMSA_PRE_SOCKET_ATTEMPTS;
            attempt++) {
        size_t response_length = 0;
        uint16_t error = 0xffff;
        uint32_t registration = UINT32_MAX;
        uint32_t technology = UINT32_MAX;
        int registration_present = 0;
        int result;

        stats->attempts++;
        result = qmi_request(client, 0x0020, NULL, 0, response,
            sizeof(response), &response_length);
        if (result == 0)
            result = response_result(response, response_length, &error);
        if (result == 0) {
            uint32_t parsed_registration;
            uint32_t parsed_technology;

            if (parse_imsa_u32_tlv(response, response_length, 0x12,
                    &parsed_registration) != 0 ||
                    parse_imsa_u32_tlv(response, response_length, 0x14,
                    &parsed_technology) != 0) {
                result = 1;
            } else {
                registration = parsed_registration;
                technology = parsed_technology;
                registration_present = 1;
                record_imsa_pre_window_registration(stats,
                    registration_present, registration);
            }
        } else stats->query_failures++;
        printf("imsa_pre_sockets attempt=%d status=%d qmi_error=%u registration=%u technology=%u registration_present=%d\n",
            attempt, result, error, registration, technology,
            registration_present);
        if (result == 0 && registration_present &&
                (registration == 1 || registration == 2)) {
            // Stock opens the mux-1 reverse-filter client about 0.48 seconds
            // after the registering indication. Keep the native client on the
            // same side of that modem transition instead of racing the policy.
            // @ref LLP 0157#17b-phone-call — preserve the observed IMSA/DFS
            // causal boundary while replacing nicmd with native ownership.
            usleep(450000);
            return 0;
        }
        usleep(EXPOSE_RUNG17B_IMSA_PRE_SOCKET_INTERVAL_US);
    }
    puts("imsa_pre_sockets result=timeout registration_required=1-or-2");
    return 1;
}
#endif

#ifndef EXPOSE_RUNG17B_CALL_HOLD_SECONDS
#define EXPOSE_RUNG17B_CALL_HOLD_SECONDS 30
#endif
#if EXPOSE_RUNG17B_CALL_HOLD_SECONDS < 15
#error EXPOSE_RUNG17B_CALL_HOLD_SECONDS must be at least 15
#endif
#ifndef EXPOSE_RUNG17B_INCOMING_WAIT_SECONDS
#define EXPOSE_RUNG17B_INCOMING_WAIT_SECONDS 180
#endif
#if EXPOSE_RUNG17B_INCOMING_WAIT_SECONDS < 30
#error EXPOSE_RUNG17B_INCOMING_WAIT_SECONDS must be at least 30
#endif
#ifndef EXPOSE_RUNG17B_INCOMING_END_WAIT_SECONDS
#define EXPOSE_RUNG17B_INCOMING_END_WAIT_SECONDS 120
#endif
#if EXPOSE_RUNG17B_INCOMING_END_WAIT_SECONDS < 15
#error EXPOSE_RUNG17B_INCOMING_END_WAIT_SECONDS must be at least 15
#endif
#ifndef EXPOSE_RUNG17B_AUDIO_CONFIRM_WAIT_SECONDS
#define EXPOSE_RUNG17B_AUDIO_CONFIRM_WAIT_SECONDS 120
#endif
#if EXPOSE_RUNG17B_AUDIO_CONFIRM_WAIT_SECONDS < 15
#error EXPOSE_RUNG17B_AUDIO_CONFIRM_WAIT_SECONDS must be at least 15
#endif
#ifndef EXPOSE_RUNG17B_DIAL_CONFIRM_WAIT_SECONDS
#define EXPOSE_RUNG17B_DIAL_CONFIRM_WAIT_SECONDS 1500
#endif
#if EXPOSE_RUNG17B_DIAL_CONFIRM_WAIT_SECONDS < 60
#error EXPOSE_RUNG17B_DIAL_CONFIRM_WAIT_SECONDS must be at least 60
#endif

struct voice_indication_snapshot {
    uint8_t packet[2048];
    size_t packet_length;
    uint8_t response[4096];
    size_t response_length;
    int available;
    int rejected;
};

static int observe_voice_call_indication(uint16_t message_id,
        const uint8_t *packet, size_t packet_length, void *opaque) {
    struct voice_indication_snapshot *snapshot = opaque;
    struct expose_qmi_voice_call_record unused;
    size_t call_count = 0;
    int target_found = 0;

    if (message_id != 0x002e) return 0;
    if (snapshot == NULL) return -1;
    if (snapshot->available || packet_length > sizeof(snapshot->packet) ||
            expose_qmi_voice_call_list(packet, packet_length, 0x01, 0,
                0, &call_count, &target_found, &unused) != 0) {
        snapshot->rejected = 1;
        return -1;
    }
    memcpy(snapshot->packet, packet, packet_length);
    snapshot->packet_length = packet_length;
    snapshot->available = 1;
    return 0;
}

static int voice_public_target_valid(const char *number, size_t *length) {
    size_t index;

    *length = strlen(number);
    if (*length < 9 || *length > 16 || number[0] != '+') return 0;
    for (index = 1; index < *length; index++)
        if (number[index] < '0' || number[index] > '9') return 0;
    return 1;
}

static int voice_query_snapshot(struct qmi_client *voice_client,
        struct voice_indication_snapshot *indications, int match_target,
        uint8_t target_call_id, size_t *call_count, int *target_found,
        struct expose_qmi_voice_call_record *target, int *single_found,
        struct expose_qmi_voice_call_record *single) {
    uint8_t response[4096];
    size_t response_length = 0;
    uint16_t error = 0xffff;
    int result;

    if (indications == NULL || call_count == NULL || target_found == NULL ||
            target == NULL || single_found == NULL || single == NULL) {
        errno = EINVAL;
        return -1;
    }
    *single_found = 0;
    indications->available = 0;
    indications->rejected = 0;
    indications->response_length = 0;
    result = qmi_request_observed(voice_client, 0x002f, NULL, 0, response,
        sizeof(response), &response_length, 5000,
        observe_voice_call_indication, indications);
    if (result == 0)
        result = response_result(response, response_length, &error);
    if (result == 0)
        result = expose_qmi_voice_call_list(response, response_length, 0x10,
            target_call_id, match_target, call_count, target_found, target);
    if (result == 0 && *call_count == 1) {
        size_t decoded_count = 0;
        int decoded = expose_qmi_voice_call_at(response, response_length,
            0x10, 0, &decoded_count, single);

        if (decoded != 0 || decoded_count != 1) result = -1;
        else *single_found = 1;
    }
    if (result == 0) {
        memcpy(indications->response, response, response_length);
        indications->response_length = response_length;
    }
    if (result != 0)
        printf("voice_snapshot status=%d qmi_error=%u errno=%d\n", result,
            error, errno);
    return result;
}

static int observe_voice_clean_boundary(uint16_t message_id,
        const uint8_t *packet, size_t packet_length, void *opaque) {
    (void)packet;
    (void)packet_length;
    (void)opaque;
    return message_id == 0x002eu ? -1 : 0;
}

static int voice_require_clean_snapshot(struct qmi_client *voice_client) {
    struct expose_qmi_voice_call_record unused = { 0 };
    uint8_t number[17] = { 0 };
    uint8_t response[4096];
    size_t response_length = 0;
    size_t call_count = 0;
    size_t remote_count = 0;
    size_t number_length = 0;
    size_t end_count = 0;
    uint8_t presentation = UINT8_MAX;
    uint16_t error = 0xffff;
    uint16_t end_reason = UINT16_MAX;
    int target_found = 0;
    int remote_found = 0;
    int end_found = 0;
    int result;

    result = qmi_request_observed(voice_client, 0x002f, NULL, 0, response,
        sizeof(response), &response_length, 5000,
        observe_voice_clean_boundary, NULL);
    if (result == 0)
        result = response_result(response, response_length, &error);
    if (result == 0)
        result = expose_qmi_voice_call_list(response, response_length, 0x10,
            0u, 0, &call_count, &target_found, &unused);
    if (result == 0)
        result = expose_qmi_voice_query_remote_party(response,
            response_length, 0u, &remote_count, &remote_found,
            &presentation, number, sizeof(number), &number_length);
    if (result == 0)
        result = expose_qmi_voice_query_end_reason(response, response_length,
            0u, &end_count, &end_found, &end_reason);
    printf("voice_clean_boundary status=%d qmi_error=%u active_calls=%zu remote_records=%zu end_records=%zu interleaved_indication=%d\n",
        result, error, call_count, remote_count, end_count,
        result != 0 && errno == EPROTO);
    return result == 0 && call_count == 0u && remote_count == 0u &&
        end_count == 0u ? 0 : 1;
}

struct voice_generation_guard {
    const char *expected_peer;
    size_t expected_peer_length;
    uint8_t call_id;
    uint8_t direction;
    uint8_t call_type;
    uint8_t multipart;
    uint8_t als;
    uint8_t last_state;
    uint8_t last_state_rank;
    uint16_t end_reason;
    unsigned int indications_seen;
    int identity_verified;
    int tuple_pinned;
    int lte_seen;
    int conversation_seen;
    int terminating_seen;
    int terminal_seen;
    int exact_end_seen;
    int empty_seen;
    int end_reason_seen;
    int failed;
};

static int voice_guard_fail(struct voice_generation_guard *guard) {
    if (guard != NULL) guard->failed = 1;
    errno = EPROTO;
    return -1;
}

static int voice_generation_guard_init(struct voice_generation_guard *guard,
        uint8_t call_id, uint8_t direction, const char *expected_peer,
        size_t expected_peer_length) {
    size_t checked_length = 0;

    if (guard == NULL || call_id == 0u ||
            (direction != EXPOSE_QMI_VOICE_DIRECTION_MO &&
             direction != EXPOSE_QMI_VOICE_DIRECTION_MT) ||
            !voice_public_target_valid(expected_peer, &checked_length) ||
            checked_length != expected_peer_length) {
        errno = EINVAL;
        return -1;
    }
    memset(guard, 0, sizeof(*guard));
    guard->expected_peer = expected_peer;
    guard->expected_peer_length = expected_peer_length;
    guard->call_id = call_id;
    guard->direction = direction;
    guard->last_state = UINT8_MAX;
    guard->last_state_rank = UINT8_MAX;
    return 0;
}

static int voice_generation_state_rank(uint8_t direction, uint8_t state,
        uint8_t *rank) {
    if (rank == NULL) return -1;
    if (direction == EXPOSE_QMI_VOICE_DIRECTION_MO) {
        switch (state) {
        case EXPOSE_QMI_VOICE_STATE_ORIGINATION: *rank = 0u; return 0;
        case EXPOSE_QMI_VOICE_STATE_CC_IN_PROGRESS: *rank = 1u; return 0;
        case EXPOSE_QMI_VOICE_STATE_ALERTING: *rank = 2u; return 0;
        case EXPOSE_QMI_VOICE_STATE_CONVERSATION:
        case EXPOSE_QMI_VOICE_STATE_HOLD: *rank = 3u; return 0;
        case EXPOSE_QMI_VOICE_STATE_DISCONNECTING: *rank = 4u; return 0;
        case EXPOSE_QMI_VOICE_STATE_END: *rank = 5u; return 0;
        default: return -1;
        }
    }
    if (direction == EXPOSE_QMI_VOICE_DIRECTION_MT) {
        switch (state) {
        case EXPOSE_QMI_VOICE_STATE_SETUP: *rank = 0u; return 0;
        case EXPOSE_QMI_VOICE_STATE_INCOMING:
        case EXPOSE_QMI_VOICE_STATE_WAITING: *rank = 1u; return 0;
        case EXPOSE_QMI_VOICE_STATE_CONVERSATION:
        case EXPOSE_QMI_VOICE_STATE_HOLD: *rank = 2u; return 0;
        case EXPOSE_QMI_VOICE_STATE_DISCONNECTING: *rank = 3u; return 0;
        case EXPOSE_QMI_VOICE_STATE_END: *rank = 4u; return 0;
        default: return -1;
        }
    }
    return -1;
}

/* Bind every post-ID Voice sample to one sticky observed lifecycle. A queued
 * terminal/empty indication makes any later live record with the same 8-bit
 * ID a hard failure. QMI exposes no atomic generation token, so an entirely
 * unobserved same-ID/same-peer reuse remains indistinguishable and all cleanup
 * Ends are non-credit best effort. Query records must carry the exact
 * allowed-presentation E.164 RPN; later indications are checked when present.
 *
 * @ref LLP 0157#17b-phone-call — connected state earns credit only for the
 * exact call generation and attended peer, not for an arbitrary active call.
 */
static int voice_generation_accept_packet(struct voice_generation_guard *guard,
        const uint8_t *packet, size_t packet_length, int indication) {
    struct expose_qmi_voice_call_record target = { 0 };
    uint8_t number[17] = { 0 };
    size_t call_count = 0;
    size_t remote_count = 0;
    size_t number_length = 0;
    size_t end_count = 0;
    uint8_t presentation = UINT8_MAX;
    uint16_t end_reason = 0;
    int target_found = 0;
    int remote_found = 0;
    int end_found = 0;
    int remote_result;
    int end_result;
    uint8_t state_rank = UINT8_MAX;

    if (guard == NULL || guard->failed || packet == NULL ||
            (indication && !expose_qmi_wire_has_envelope(packet,
                packet_length, 0x04u, 0x002eu)) ||
            (!indication &&
             (!expose_qmi_wire_has_envelope(packet, packet_length, 0x02u,
                 0x002fu) ||
              expose_qmi_wire_success_result(packet, packet_length) != 0)) ||
            expose_qmi_voice_call_list(packet, packet_length,
                indication ? 0x01u : 0x10u, guard->call_id, 1,
                &call_count, &target_found, &target) != 0)
        return voice_guard_fail(guard);
    if (indication) guard->indications_seen++;
    if (indication) {
        remote_result = expose_qmi_voice_indication_remote_party(packet,
            packet_length, guard->call_id, &remote_count, &remote_found,
            &presentation, number, sizeof(number), &number_length);
        end_result = expose_qmi_voice_indication_end_reason(packet,
            packet_length, guard->call_id, &end_count, &end_found,
            &end_reason);
    } else {
        remote_result = expose_qmi_voice_query_remote_party(packet,
            packet_length, guard->call_id, &remote_count, &remote_found,
            &presentation, number, sizeof(number), &number_length);
        end_result = expose_qmi_voice_query_end_reason(packet, packet_length,
            guard->call_id, &end_count, &end_found, &end_reason);
    }
    if (remote_result != 0 || end_result != 0)
        return voice_guard_fail(guard);
    if (call_count == 0u) {
        if (remote_count != 0u || end_count != 0u)
            return voice_guard_fail(guard);
        guard->terminal_seen = 1;
        guard->empty_seen = 1;
        guard->last_state = EXPOSE_QMI_VOICE_STATE_END;
        return 0;
    }
    if (call_count != 1u || !target_found ||
            target.direction != guard->direction ||
            (target.call_type != EXPOSE_QMI_VOICE_CALL_TYPE_VOICE &&
             target.call_type != EXPOSE_QMI_VOICE_CALL_TYPE_VOICE_IP))
        return voice_guard_fail(guard);
#ifdef EXPOSE_RUNG17B_DISCOVERY_DIAL
    /* Discovery: the stock oracle shows a pre-origination CC_IN_PROGRESS
     * record with mode 6 / VOICE before the LTE / VOICE_IP origination.
     * Track LTE when seen; never refuse a record on mode alone. */
    if (target.mode == EXPOSE_QMI_VOICE_MODE_LTE) guard->lte_seen = 1;
    printf("voice_generation_record state=%u call_type=%u mode=%u direction=%u indication=%d\n",
        target.state, target.call_type, target.mode, target.direction,
        indication);
#else
    if (target.mode == EXPOSE_QMI_VOICE_MODE_LTE) {
        guard->lte_seen = 1;
    } else if (target.mode != 0u || guard->lte_seen ||
            target.state == EXPOSE_QMI_VOICE_STATE_CONVERSATION ||
            target.state == EXPOSE_QMI_VOICE_STATE_DISCONNECTING ||
            target.state == EXPOSE_QMI_VOICE_STATE_END) {
        return voice_guard_fail(guard);
    }
#endif
    if (guard->empty_seen ||
            voice_generation_state_rank(guard->direction, target.state,
                &state_rank) != 0
#ifndef EXPOSE_RUNG17B_DISCOVERY_DIAL
            || (guard->last_state_rank != UINT8_MAX &&
             state_rank < guard->last_state_rank)
#endif
            )
        return voice_guard_fail(guard);
    if (!guard->tuple_pinned) {
        guard->call_type = target.call_type;
        guard->multipart = target.multipart;
        guard->als = target.als;
        guard->tuple_pinned = 1;
    } else if (target.call_type != guard->call_type ||
            target.multipart != guard->multipart || target.als != guard->als) {
#ifdef EXPOSE_RUNG17B_DISCOVERY_DIAL
        guard->call_type = target.call_type;
        guard->multipart = target.multipart;
        guard->als = target.als;
#else
        return voice_guard_fail(guard);
#endif
    }
    if (guard->terminal_seen && target.state != EXPOSE_QMI_VOICE_STATE_END)
        return voice_guard_fail(guard);

#ifdef EXPOSE_RUNG17B_DISCOVERY_DIAL
    if (remote_count == 1u && remote_found &&
            expose_qmi_voice_remote_party_matches_e164(presentation, number,
                number_length, guard->expected_peer,
                guard->expected_peer_length))
        guard->identity_verified = 1;
    else if (remote_count != 0u)
        printf("voice_generation_identity result=mismatch-or-ambiguous records=%zu found=%d digits=%zu\n",
            remote_count, remote_found, number_length);
#else
    if (target.state != EXPOSE_QMI_VOICE_STATE_END) {
        if (remote_count == 0u) {
            if (!indication)
                return voice_guard_fail(guard);
        } else if (remote_count != 1u || !remote_found ||
                   !expose_qmi_voice_remote_party_matches_e164(presentation,
                       number, number_length, guard->expected_peer,
                       guard->expected_peer_length)) {
            return voice_guard_fail(guard);
        } else {
            guard->identity_verified = 1;
        }
    } else if (remote_count != 0u &&
            (remote_count != 1u || !remote_found ||
             !expose_qmi_voice_remote_party_matches_e164(presentation,
                 number, number_length, guard->expected_peer,
                 guard->expected_peer_length))) {
        return voice_guard_fail(guard);
    } else if (!guard->identity_verified) {
        return voice_guard_fail(guard);
    }
#endif
    if (end_count != 0u) {
        if (target.state != EXPOSE_QMI_VOICE_STATE_END ||
                end_count != 1u || !end_found ||
                (guard->end_reason_seen && guard->end_reason != end_reason))
            return voice_guard_fail(guard);
        guard->end_reason = end_reason;
        guard->end_reason_seen = 1;
#ifdef EXPOSE_RUNG17B_DISCOVERY_DIAL
        printf("voice_end_reason call_id=%u end_reason=%u indication=%d state=%u\n",
            guard->call_id, end_reason, indication, target.state);
#endif
    }

    if (target.state == EXPOSE_QMI_VOICE_STATE_CONVERSATION) {
        if (guard->terminating_seen || guard->terminal_seen)
            return voice_guard_fail(guard);
        guard->conversation_seen = 1;
    } else if (target.state == EXPOSE_QMI_VOICE_STATE_DISCONNECTING) {
        guard->terminating_seen = 1;
    } else if (target.state == EXPOSE_QMI_VOICE_STATE_END) {
        guard->terminating_seen = 1;
        guard->terminal_seen = 1;
#ifdef EXPOSE_RUNG17B_DISCOVERY_DIAL
        printf("voice_terminal call_id=%u end_reason_seen=%d end_reason=%u end_count=%zu\n",
            guard->call_id, guard->end_reason_seen, guard->end_reason,
            end_count);
#endif
        if (end_count == 1u && end_found && guard->end_reason_seen)
            guard->exact_end_seen = 1;
    } else if (guard->conversation_seen || guard->terminating_seen) {
        return voice_guard_fail(guard);
    }
    guard->last_state = target.state;
    guard->last_state_rank = state_rank;
    return 0;
}

static int observe_voice_guarded_indication(uint16_t message_id,
        const uint8_t *packet, size_t packet_length, void *opaque) {
    if (message_id != 0x002eu) return 0;
    return voice_generation_accept_packet(opaque, packet, packet_length, 1);
}

static int voice_query_guarded_snapshot(struct qmi_client *voice_client,
        struct voice_generation_guard *guard, size_t *call_count,
        int *target_found, struct expose_qmi_voice_call_record *target,
        int *single_found, struct expose_qmi_voice_call_record *single) {
    uint8_t response[4096];
    size_t response_length = 0;
    uint16_t error = 0xffff;
    int result;

    if (guard == NULL || call_count == NULL || target_found == NULL ||
            target == NULL || single_found == NULL || single == NULL) {
        errno = EINVAL;
        return -1;
    }
    *single_found = 0;
    result = qmi_request_observed(voice_client, 0x002f, NULL, 0, response,
        sizeof(response), &response_length, 5000,
        observe_voice_guarded_indication, guard);
    if (result == 0)
        result = response_result(response, response_length, &error);
    if (result == 0)
        result = expose_qmi_voice_call_list(response, response_length, 0x10,
            guard->call_id, 1, call_count, target_found, target);
    if (result == 0 && *call_count == 1u) {
        size_t decoded_count = 0;
        int decoded = expose_qmi_voice_call_at(response, response_length,
            0x10, 0, &decoded_count, single);

        if (decoded != 0 || decoded_count != 1u) result = -1;
        else *single_found = 1;
    }
    if (result == 0)
        result = voice_generation_accept_packet(guard, response,
            response_length, 0);
    if (result != 0) {
        guard->failed = 1;
        printf("voice_generation status=%d qmi_error=%u failed=1 indications=%u identity=%d terminal=%d errno=%d\n",
            result, error, guard->indications_seen,
            guard->identity_verified, guard->terminal_seen, errno);
    }
    return result;
}

static uint64_t voice_end_attempts;

static int voice_request_end(struct qmi_client *voice_client,
        struct voice_generation_guard *guard, uint16_t *qmi_error,
        int *response_id_match) {
    uint8_t request[8];
    uint8_t response[1024];
    size_t request_length = 0;
    size_t response_length = 0;
    uint8_t response_call_id = 0;
    int result;

    if (qmi_error == NULL || response_id_match == NULL || guard == NULL ||
            guard->failed || !guard->tuple_pinned ||
            !guard->identity_verified || voice_end_attempts == UINT64_MAX) {
        errno = EINVAL;
        return -1;
    }
    *qmi_error = UINT16_MAX;
    *response_id_match = 0;
    voice_end_attempts++;
    if (append_tlv(request, sizeof(request), &request_length, 0x01,
            &guard->call_id, sizeof(guard->call_id)) != 0)
        return -1;
    result = qmi_request_observed(voice_client, 0x0021, request,
        request_length, response, sizeof(response), &response_length, 30000,
        observe_voice_guarded_indication, guard);
    if (result == 0)
        result = response_result(response, response_length, qmi_error);
    if (result == 0 && expose_qmi_wire_exact_u8_tlv(response,
            response_length, 0x10, &response_call_id) == 0 &&
            response_call_id == guard->call_id)
        *response_id_match = 1;
    else if (result == 0)
        result = -1;
    return result;
}

struct voice_peer_attestation_session {
    uint8_t run_nonce[EXPOSE_RUNG17B_PEER_NONCE_BYTES];
    uint8_t ready_nonce[EXPOSE_RUNG17B_PEER_NONCE_BYTES];
    uint8_t final_nonce[EXPOSE_RUNG17B_PEER_NONCE_BYTES];
    char run_hex[EXPOSE_RUNG17B_PEER_HEX_BYTES + 1u];
    char ready_hex[EXPOSE_RUNG17B_PEER_HEX_BYTES + 1u];
    char final_hex[EXPOSE_RUNG17B_PEER_HEX_BYTES + 1u];
    int armed;
    int ready;
    int final_ready;
};

struct voice_dial_authorization {
    uint8_t nonce[EXPOSE_RUNG17B_PEER_NONCE_BYTES];
    char dial_hex[EXPOSE_RUNG17B_PEER_HEX_BYTES + 1u];
    int ready;
    int accepted;
};

static int voice_peer_random_bytes(uint8_t *output, size_t length) {
    struct stat status;
    size_t offset = 0;
    int fd;
    int saved_errno;

    fd = open("/dev/urandom", O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) return -1;
    if (fstat(fd, &status) != 0 || !S_ISCHR(status.st_mode)) {
        saved_errno = errno != 0 ? errno : EINVAL;
        close(fd);
        errno = saved_errno;
        return -1;
    }
    while (offset < length) {
        ssize_t count = read(fd, output + offset, length - offset);

        if (count < 0 && errno == EINTR) continue;
        if (count <= 0) {
            saved_errno = count == 0 ? EIO : errno;
            close(fd);
            errno = saved_errno;
            return -1;
        }
        offset += (size_t)count;
    }
    return close(fd);
}

static int voice_peer_acm_write_exact(const uint8_t *frame,
        size_t frame_length, unsigned int timeout_ms) {
    size_t offset = 0;
    int64_t deadline;

    if (qmi_evidence_fd < 0 || frame == NULL || frame_length == 0u ||
            frame_length > EXPOSE_RUNG17B_PEER_FRAME_MAX ||
            (fcntl(qmi_evidence_fd, F_GETFL) & O_ACCMODE) != O_RDWR) {
        errno = ENOTCONN;
        return -1;
    }
    deadline = monotonic_milliseconds();
    if (deadline < 0) return -1;
    deadline += timeout_ms;
    while (offset < frame_length) {
        struct pollfd descriptor = {
            .fd = qmi_evidence_fd,
            .events = POLLOUT,
        };
        int64_t now = monotonic_milliseconds();
        int64_t remaining;
        int ready;
        ssize_t count;

        if (now < 0) return -1;
        remaining = deadline - now;
        if (remaining <= 0) {
            errno = ETIMEDOUT;
            return -1;
        }
        ready = poll(&descriptor, 1,
            remaining > INT_MAX ? INT_MAX : (int)remaining);
        if (ready < 0 && errno == EINTR) continue;
        if (ready <= 0 ||
                (descriptor.revents & (POLLERR | POLLHUP | POLLNVAL)) != 0 ||
                (descriptor.revents & POLLOUT) == 0) {
            if (ready == 0) errno = ETIMEDOUT;
            else if (ready > 0) errno = EIO;
            return -1;
        }
        count = write(qmi_evidence_fd, frame + offset,
            frame_length - offset);
        if (count < 0 && (errno == EINTR || errno == EAGAIN ||
                errno == EWOULDBLOCK))
            continue;
        if (count <= 0) {
            if (count == 0) errno = EIO;
            return -1;
        }
        offset += (size_t)count;
    }
    return 0;
}

static int voice_peer_acm_require_no_pending_input(void) {
    struct pollfd descriptor = {
        .fd = qmi_evidence_fd,
        .events = POLLIN,
    };
    uint8_t byte;
    int ready;

    if (qmi_evidence_fd < 0 ||
            (fcntl(qmi_evidence_fd, F_GETFL) & O_ACCMODE) != O_RDWR) {
        errno = ENOTCONN;
        return -1;
    }
    ready = poll(&descriptor, 1, 0);
    if (ready < 0) return -1;
    if (ready == 0) return 0;
    if ((descriptor.revents & (POLLERR | POLLHUP | POLLNVAL)) != 0) {
        errno = EIO;
        return -1;
    }
    if ((descriptor.revents & POLLIN) == 0) return 0;
    if (read(qmi_evidence_fd, &byte, sizeof(byte)) < 0 &&
            (errno == EAGAIN || errno == EWOULDBLOCK))
        return 0;
    errno = EALREADY;
    return -1;
}

static int voice_peer_acm_read_frame(uint8_t *frame, size_t frame_capacity,
        size_t *frame_length, unsigned int timeout_ms) {
    size_t used = 0;
    int64_t deadline;

    if (frame == NULL || frame_length == NULL || frame_capacity == 0u ||
            frame_capacity > EXPOSE_RUNG17B_PEER_FRAME_MAX ||
            qmi_evidence_fd < 0 ||
            (fcntl(qmi_evidence_fd, F_GETFL) & O_ACCMODE) != O_RDWR) {
        errno = EINVAL;
        return -1;
    }
    *frame_length = 0;
    deadline = monotonic_milliseconds();
    if (deadline < 0) return -1;
    deadline += timeout_ms;
    while (used < frame_capacity) {
        struct pollfd descriptor = {
            .fd = qmi_evidence_fd,
            .events = POLLIN,
        };
        int64_t now = monotonic_milliseconds();
        int64_t remaining;
        int ready;
        ssize_t count;
        size_t index;

        if (qmi_stop_requested) {
            errno = ECANCELED;
            return -1;
        }
        if (now < 0) return -1;
        remaining = deadline - now;
        if (remaining <= 0) {
            errno = ETIMEDOUT;
            return -1;
        }
        ready = poll(&descriptor, 1,
            remaining > INT_MAX ? INT_MAX : (int)remaining);
        if (ready < 0 && errno == EINTR) continue;
        if (ready <= 0 ||
                (descriptor.revents & (POLLERR | POLLHUP | POLLNVAL)) != 0 ||
                (descriptor.revents & POLLIN) == 0) {
            if (ready == 0) errno = ETIMEDOUT;
            else if (ready > 0) errno = EIO;
            return -1;
        }
        count = read(qmi_evidence_fd, frame + used, frame_capacity - used);
        if (count < 0 && (errno == EINTR || errno == EAGAIN ||
                errno == EWOULDBLOCK))
            continue;
        if (count <= 0) {
            if (count == 0) errno = EIO;
            return -1;
        }
        for (index = 0; index < (size_t)count; index++) {
            uint8_t value = frame[used + index];

            if (value == 0u || value == (uint8_t)'\r' ||
                    (value == (uint8_t)'\n' &&
                     index + 1u != (size_t)count)) {
                errno = EPROTO;
                return -1;
            }
        }
        used += (size_t)count;
        if (frame[used - 1u] == (uint8_t)'\n') break;
    }
    if (used == 0u || used > frame_capacity ||
            frame[used - 1u] != (uint8_t)'\n') {
        errno = EPROTO;
        return -1;
    }
    {
        struct pollfd descriptor = {
            .fd = qmi_evidence_fd,
            .events = POLLIN,
        };
        int ready = poll(&descriptor, 1, 250);

        if (ready != 0) {
            errno = ready < 0 ? errno : EPROTO;
            return -1;
        }
    }
    *frame_length = used;
    return 0;
}

#ifdef EXPOSE_RUNG17B_DISCOVERY_DIAL
/* Discovery dial: the bench host may have probed the freshly enumerated
 * Stage0 console (ModemManager AT probes) long before this routine runs.
 * Discard whatever is queued, wait for 300 ms of silence, and only then
 * issue the challenge. The credited routine keeps its strict no-pending
 * guard; this drain exists only in the discovery arm. */
static int voice_peer_acm_drain_stale_input(void) {
    uint8_t sink[256];
    size_t drained = 0;
    unsigned int quiet_polls = 0;
    if (qmi_evidence_fd < 0 ||
            (fcntl(qmi_evidence_fd, F_GETFL) & O_ACCMODE) != O_RDWR) {
        errno = ENOTCONN;
        return -1;
    }
    while (quiet_polls < 3u && drained < 65536u) {
        struct pollfd descriptor = { .fd = qmi_evidence_fd, .events = POLLIN };
        int ready = poll(&descriptor, 1, 100);
        if (ready < 0) {
            if (errno == EINTR) continue;
            return -1;
        }
        if (ready == 0 || (descriptor.revents & POLLIN) == 0) {
            quiet_polls++;
            continue;
        }
        {
            ssize_t count = read(qmi_evidence_fd, sink, sizeof(sink));
            if (count < 0) {
                if (errno == EAGAIN || errno == EWOULDBLOCK || errno == EINTR) {
                    quiet_polls++;
                    continue;
                }
                return -1;
            }
            if (count == 0) {
                quiet_polls++;
                continue;
            }
            drained += (size_t)count;
            quiet_polls = 0;
        }
    }
    printf("voice_dial_authorization phase=drain stale_bytes=%zu quiet_polls=%u\n",
        drained, quiet_polls);
    return 0;
}
#endif
static int voice_dial_authorization_receive(
        struct voice_dial_authorization *authorization,
        size_t target_digits) {
    uint8_t challenge[160];
    uint8_t response[EXPOSE_RUNG17B_PEER_FRAME_MAX];
    size_t response_length = 0;
    int challenge_length;

#ifdef EXPOSE_RUNG17B_DISCOVERY_DIAL
    if (voice_peer_acm_drain_stale_input() != 0) return -1;
#endif
    if (authorization == NULL || target_digits < 9u || target_digits > 16u ||
            voice_peer_acm_require_no_pending_input() != 0 ||
            voice_peer_random_bytes(authorization->nonce,
                sizeof(authorization->nonce)) != 0)
        return -1;
    expose_rung17b_peer_encode_hex(authorization->nonce,
        sizeof(authorization->nonce), authorization->dial_hex);
    challenge_length = snprintf((char *)challenge, sizeof(challenge),
        "EXPOSE_RUNG17B_DIAL_READY_V1 dial=%s\n",
        authorization->dial_hex);
    if (challenge_length <= 0 ||
            (size_t)challenge_length >= sizeof(challenge) ||
            voice_peer_acm_write_exact(challenge,
                (size_t)challenge_length, 5000) != 0)
        return -1;
    authorization->ready = 1;
    printf("voice_dial_authorization phase=ready status=challenge-sent dial=%s target=attended-peer digits=%zu\n",
        authorization->dial_hex, target_digits);
    if (voice_peer_acm_read_frame(response, sizeof(response),
            &response_length,
            EXPOSE_RUNG17B_DIAL_CONFIRM_WAIT_SECONDS * 1000u) != 0)
        return -1;
    if (expose_rung17b_peer_parse_dial_go(response, response_length,
            authorization->dial_hex) != 0) {
        errno = EPROTO;
        return -1;
    }
    authorization->accepted = 1;
    printf("voice_dial_authorization phase=go status=accepted dial=%s\n",
        authorization->dial_hex);
    return 0;
}

static int voice_audio_confirmation_receive(const char *phase,
        uint8_t call_id, char nonce_hex[EXPOSE_RUNG17B_PEER_HEX_BYTES + 1u]) {
    uint8_t nonce[EXPOSE_RUNG17B_PEER_NONCE_BYTES];
    uint8_t challenge[256];
    uint8_t confirmation[EXPOSE_RUNG17B_PEER_FRAME_MAX];
    size_t confirmation_length = 0;
    int challenge_length;

    if (!expose_rung17b_peer_phase_valid(phase) || call_id == 0u ||
            nonce_hex == NULL || voice_peer_acm_require_no_pending_input() != 0 ||
            voice_peer_random_bytes(nonce, sizeof(nonce)) != 0)
        return -1;
    expose_rung17b_peer_encode_hex(nonce, sizeof(nonce), nonce_hex);
    challenge_length = snprintf((char *)challenge, sizeof(challenge),
        "EXPOSE_RUNG17B_AUDIO_CHALLENGE_V1 phase=%s call=%02x nonce=%s\n",
        phase, call_id, nonce_hex);
    if (challenge_length <= 0 ||
            (size_t)challenge_length >= sizeof(challenge) ||
            voice_peer_acm_write_exact(challenge,
                (size_t)challenge_length, 5000) != 0)
        return -1;
    printf("voice_audio_confirmation phase=%s status=challenge-sent call_id=%u nonce=%s\n",
        phase, call_id, nonce_hex);
    if (voice_peer_acm_read_frame(confirmation, sizeof(confirmation),
            &confirmation_length,
            EXPOSE_RUNG17B_AUDIO_CONFIRM_WAIT_SECONDS * 1000u) != 0)
        return -1;
    if (expose_rung17b_peer_parse_audio_confirmation(confirmation,
            confirmation_length, phase, call_id, nonce_hex) != 0) {
        errno = EPROTO;
        return -1;
    }
    return 0;
}

static int voice_peer_attestation_arm(
        struct voice_peer_attestation_session *session) {
    uint8_t frame[160];
    int length;

    if (session == NULL || voice_peer_acm_require_no_pending_input() != 0 ||
            voice_peer_random_bytes(session->run_nonce,
                sizeof(session->run_nonce)) != 0)
        return -1;
    expose_rung17b_peer_encode_hex(session->run_nonce,
        sizeof(session->run_nonce), session->run_hex);
    length = snprintf((char *)frame, sizeof(frame),
        "EXPOSE_RUNG17B_PEER_ARM_V1 run=%s\n", session->run_hex);
    if (length <= 0 || (size_t)length >= sizeof(frame) ||
            voice_peer_acm_write_exact(frame, (size_t)length, 5000) != 0)
        return -1;
    session->armed = 1;
    printf("voice_peer_attestation phase=arm status=sent run=%s nonce_bytes=%u\n",
        session->run_hex, EXPOSE_RUNG17B_PEER_NONCE_BYTES);
    return 0;
}

static int voice_peer_callback_go_receive(
        const struct voice_peer_attestation_session *session) {
    uint8_t frame[EXPOSE_RUNG17B_PEER_FRAME_MAX];
    size_t frame_length = 0;

    if (session == NULL || !session->armed) {
        errno = EINVAL;
        return -1;
    }
    if (voice_peer_acm_read_frame(frame, sizeof(frame), &frame_length,
            EXPOSE_RUNG17B_AUDIO_CONFIRM_WAIT_SECONDS * 1000u) != 0)
        return -1;
    if (expose_rung17b_peer_parse_callback_go(frame, frame_length,
            session->run_hex) != 0) {
        errno = EPROTO;
        return -1;
    }
    return 0;
}

static int voice_peer_attestation_ready(
        struct voice_peer_attestation_session *session, uint8_t call_id) {
    uint8_t frame[256];
    int length;

    if (session == NULL || !session->armed || session->ready ||
            voice_peer_random_bytes(session->ready_nonce,
                sizeof(session->ready_nonce)) != 0)
        return -1;
    expose_rung17b_peer_encode_hex(session->ready_nonce,
        sizeof(session->ready_nonce), session->ready_hex);
    length = snprintf((char *)frame, sizeof(frame),
        "EXPOSE_RUNG17B_PEER_HANGUP_READY_V1 run=%s ready=%s call=%02x\n",
        session->run_hex, session->ready_hex, call_id);
    if (length <= 0 || (size_t)length >= sizeof(frame) ||
            voice_peer_acm_write_exact(frame, (size_t)length, 5000) != 0)
        return -1;
    session->ready = 1;
    printf("voice_peer_attestation phase=hangup-ready status=sent run=%s ready=%s call_id=%u\n",
        session->run_hex, session->ready_hex, call_id);
    return 0;
}

static int voice_peer_hangup_go_receive(
        const struct voice_peer_attestation_session *session,
        uint8_t call_id) {
    uint8_t frame[EXPOSE_RUNG17B_PEER_FRAME_MAX];
    size_t frame_length = 0;

    if (session == NULL || !session->armed || !session->ready ||
            call_id == 0u) {
        errno = EINVAL;
        return -1;
    }
    if (voice_peer_acm_read_frame(frame, sizeof(frame), &frame_length,
            EXPOSE_RUNG17B_AUDIO_CONFIRM_WAIT_SECONDS * 1000u) != 0)
        return -1;
    if (expose_rung17b_peer_parse_hangup_go(frame, frame_length,
            session->run_hex, session->ready_hex, call_id) != 0) {
        errno = EPROTO;
        return -1;
    }
    return 0;
}

static int voice_peer_attestation_final_ready(
        struct voice_peer_attestation_session *session, uint8_t call_id) {
    uint8_t frame[320];
    int length;

    if (session == NULL || !session->armed || !session->ready ||
            session->final_ready || call_id == 0u ||
            voice_peer_acm_require_no_pending_input() != 0 ||
            voice_peer_random_bytes(session->final_nonce,
                sizeof(session->final_nonce)) != 0)
        return -1;
    expose_rung17b_peer_encode_hex(session->final_nonce,
        sizeof(session->final_nonce), session->final_hex);
    length = snprintf((char *)frame, sizeof(frame),
        "EXPOSE_RUNG17B_PEER_ATTEST_READY_V1 run=%s ready=%s final=%s call=%02x\n",
        session->run_hex, session->ready_hex, session->final_hex, call_id);
    if (length <= 0 || (size_t)length >= sizeof(frame) ||
            voice_peer_acm_write_exact(frame, (size_t)length, 5000) != 0)
        return -1;
    session->final_ready = 1;
    printf("voice_peer_attestation phase=attest-ready status=sent run=%s ready=%s final=%s call_id=%u\n",
        session->run_hex, session->ready_hex, session->final_hex, call_id);
    return 0;
}

static int voice_peer_attestation_receive(
        const struct voice_peer_attestation_session *session,
        uint8_t call_id, char transcript_sha256[65]) {
    struct expose_rung17b_peer_attestation parsed;
    uint8_t frame[EXPOSE_RUNG17B_PEER_FRAME_MAX];
    size_t used = 0;

    if (session == NULL || !session->armed || !session->ready ||
            !session->final_ready ||
            transcript_sha256 == NULL || qmi_evidence_fd < 0) {
        errno = EINVAL;
        return -1;
    }
    if (voice_peer_acm_read_frame(frame, sizeof(frame), &used,
            EXPOSE_RUNG17B_AUDIO_CONFIRM_WAIT_SECONDS * 1000u) != 0)
        return -1;
    if (expose_rung17b_peer_parse_attestation(frame, used,
            session->run_hex, session->ready_hex, session->final_hex,
            call_id, &parsed) != 0) {
        errno = EPROTO;
        return -1;
    }
    memcpy(transcript_sha256, parsed.transcript_sha256,
        sizeof(parsed.transcript_sha256));
    return 0;
}

static int voice_record_is_dial_candidate(
        const struct expose_qmi_voice_call_record *call) {
    return call->direction == EXPOSE_QMI_VOICE_DIRECTION_MO &&
        (call->call_type == EXPOSE_QMI_VOICE_CALL_TYPE_VOICE ||
         call->call_type == EXPOSE_QMI_VOICE_CALL_TYPE_VOICE_IP);
}

static int voice_record_status(
        const struct expose_qmi_voice_call_record *call,
        const char *phase, unsigned int sample) {
    int eligible = expose_qmi_voice_is_mo_lte_conversation(call);

    printf("voice_target phase=%s sample=%u state=%u call_type=%u direction=%u mode=%u eligible=%d\n",
        phase, sample, call->state, call->call_type, call->direction,
        call->mode, eligible);
    if (!voice_record_is_dial_candidate(call)) return -1;
    if (call->state == EXPOSE_QMI_VOICE_STATE_DISCONNECTING ||
            call->state == EXPOSE_QMI_VOICE_STATE_END)
        return -1;
    if (call->state == EXPOSE_QMI_VOICE_STATE_CONVERSATION && !eligible)
        return -1;
    return eligible ? 1 : 0;
}

static int voice_record_is_incoming_candidate(
        const struct expose_qmi_voice_call_record *call) {
    return call != NULL &&
        call->direction == EXPOSE_QMI_VOICE_DIRECTION_MT &&
        call->mode == EXPOSE_QMI_VOICE_MODE_LTE &&
        (call->call_type == EXPOSE_QMI_VOICE_CALL_TYPE_VOICE ||
         call->call_type == EXPOSE_QMI_VOICE_CALL_TYPE_VOICE_IP) &&
        (call->state == EXPOSE_QMI_VOICE_STATE_SETUP ||
         call->state == EXPOSE_QMI_VOICE_STATE_INCOMING);
}

static int voice_incoming_record_status(
        const struct expose_qmi_voice_call_record *call,
        const char *phase, unsigned int sample) {
    int eligible = expose_qmi_voice_is_mt_lte_conversation(call);

    printf("voice_incoming_target phase=%s sample=%u state=%u call_type=%u direction=%u mode=%u eligible=%d\n",
        phase, sample, call->state, call->call_type, call->direction,
        call->mode, eligible);
    if (call->direction != EXPOSE_QMI_VOICE_DIRECTION_MT ||
            call->mode != EXPOSE_QMI_VOICE_MODE_LTE ||
            (call->call_type != EXPOSE_QMI_VOICE_CALL_TYPE_VOICE &&
             call->call_type != EXPOSE_QMI_VOICE_CALL_TYPE_VOICE_IP))
        return -1;
    if (call->state == EXPOSE_QMI_VOICE_STATE_DISCONNECTING ||
            call->state == EXPOSE_QMI_VOICE_STATE_END)
        return -1;
    if (call->state == EXPOSE_QMI_VOICE_STATE_CONVERSATION && !eligible)
        return -1;
    return eligible ? 1 : 0;
}

#ifdef EXPOSE_RUNG17B_DISCOVERY_DIAL
/* Discovery-only: never leave a dialed call behind when the credited guard
 * refuses to end it. Sends one End Call for the dial response call id and
 * reports the call table until it empties or ten polls elapse. */
static void voice_discovery_force_end(struct qmi_client *voice_client,
        uint8_t call_id) {
    uint8_t request[8];
    uint8_t response[1024];
    size_t request_length = 0;
    size_t response_length = 0;
    uint16_t error = 0xffff;
    unsigned int poll_index;
    int result;
    if (voice_client == NULL || voice_client->fd < 0 || call_id == 0u)
        return;
    if (append_tlv(request, sizeof(request), &request_length, 0x01,
            &call_id, sizeof(call_id)) != 0)
        return;
    result = qmi_request(voice_client, 0x0021, request, request_length,
        response, sizeof(response), &response_length);
    if (result == 0)
        result = response_result(response, response_length, &error);
    printf("voice_discovery_force_end call_id=%u status=%d qmi_error=%u\n",
        call_id, result, error);
    for (poll_index = 0; poll_index < 10u; poll_index++) {
        struct expose_qmi_voice_call_record target = { 0 };
        size_t call_count = 0;
        int target_found = 0;
        usleep(500000);
        response_length = 0;
        if (qmi_request(voice_client, 0x002f, NULL, 0, response,
                sizeof(response), &response_length) != 0 ||
                response_result(response, response_length, &error) != 0 ||
                expose_qmi_voice_call_list(response, response_length, 0x10,
                    call_id, 1, &call_count, &target_found, &target) != 0)
            continue;
        printf("voice_discovery_force_end poll=%u active_calls=%zu target_found=%d state=%u\n",
            poll_index, call_count, target_found,
            target_found ? target.state : 0u);
        if (call_count == 0u ||
                (target_found && target.state == EXPOSE_QMI_VOICE_STATE_END))
            break;
    }
}
#endif

#ifdef EXPOSE_RUNG17B_DISCOVERY_SMS
/* Discovery-only native MO SMS over the modem's default transport.
 *
 * Opens WMS (service 5), takes a fresh nonce-bound human permit over the
 * Stage0 console (identical DIAL_READY/DIAL_GO handshake as the dial arm),
 * then sends one WMS Raw Send (0x0020) carrying a GSM/WCDMA SMS-SUBMIT PDU
 * compiled into the image. The destination number lives only inside the
 * compiled PDU and never crosses the console. Reports the modem's message
 * reference or GSM cause. No audio, no call; this is discovery evidence.
 * @ref LLP 0157#17c-sms — native MO SMS to a reviewed consenting peer.
 */
static int run_discovery_sms(void) {
    static const char pdu_hex[] = EXPOSE_RUNG17B_SMS_PDU_HEX;
    struct qmi_client wms = { .fd = -1 };
    struct voice_dial_authorization authz = { 0 };
    uint8_t pdu[512];
    uint8_t value[540];
    uint8_t request[560];
    uint8_t response[1024];
    size_t pdu_length = 0;
    size_t value_length = 0;
    size_t request_length = 0;
    size_t response_length = 0;
    size_t offset;
    uint16_t error = 0xffff;
    uint16_t message_reference = 0xffff;
    int message_reference_seen = 0;
    int result;
    if (decode_hex(pdu_hex, pdu, sizeof(pdu), &pdu_length) != 0 ||
            pdu_length == 0u || pdu_length > 0xffffu) {
        puts("sms result=bad-compiled-pdu");
        return 1;
    }
    if (client_open(&wms, 5) != 0) {
        printf("sms phase=open result=lookup_failed errno=%d\n", errno);
        return 1;
    }
    /* Replay stock's exact pre-send WMS init on this client before Raw Send.
     * The modem rejects Raw Send with UNKNOWN_ERROR (47) on a fresh client
     * that skips this setup; the bytes are captured verbatim from the stock
     * SMS oracle (20260823T020329Z). Best-effort: log each result, continue. */
    {
        static const struct { uint16_t msg; const char *tlv; }
                expose_wms_init_seq[] = {
            { 0x0032u, "011a0006000000ff020001ff02000200010003ff020004ff020005ff0210010001" },
            { 0x0001u, "100100011101000112010001" },
            { 0x0047u, "10010001110100011301000115010001" },
            { 0x004du, "" },
            { 0x005cu, "" },
            { 0x0048u, "" },
            { 0x004au, "" },
            { 0x004cu, "01010001" },
            { 0x0045u, "01010001" },
            { 0x003du, "010100011034000a0000110211010311031100041104110112111b11011c111e11001f1128110129112b11002c112d11012e112f11003011301101" },
            { 0x003cu, "0102000101" },
        };
        size_t step;
        for (step = 0; step < sizeof(expose_wms_init_seq) /
                sizeof(expose_wms_init_seq[0]); step++) {
            uint8_t initbuf[128];
            uint8_t initresp[1024];
            size_t initlen = 0;
            size_t initresp_len = 0;
            uint16_t initerr = 0xffff;
            int initrc;
            if (expose_wms_init_seq[step].tlv[0] != '\0' &&
                    decode_hex(expose_wms_init_seq[step].tlv, initbuf,
                        sizeof(initbuf), &initlen) != 0) {
                printf("sms_init step=%zu msg=0x%04x result=bad-tlv\n",
                    step, expose_wms_init_seq[step].msg);
                continue;
            }
            initrc = qmi_request(&wms, expose_wms_init_seq[step].msg,
                initlen ? initbuf : NULL, initlen, initresp,
                sizeof(initresp), &initresp_len);
            if (initrc == 0)
                initrc = response_result(initresp, initresp_len, &initerr);
            printf("sms_init step=%zu msg=0x%04x status=%d qmi_error=%u\n",
                step, expose_wms_init_seq[step].msg, initrc, initerr);
        }
    }
    /* Fresh attended permit immediately before the state-changing send. */
    if (voice_dial_authorization_receive(&authz, 12u) != 0 ||
            !authz.ready || !authz.accepted || qmi_stop_requested) {
        printf("sms phase=authz result=refused_or_failed errno=%d\n", errno);
        close(wms.fd);
        return 1;
    }
    /* TLV 0x01 = { format u8 (6 = GSM/WCDMA point-to-point),
     *              u16 raw-length, raw PDU bytes }. */
    value[value_length++] = 6u;
    put_le16(value + value_length, (uint16_t)pdu_length);
    value_length += 2u;
    memcpy(value + value_length, pdu, pdu_length);
    value_length += pdu_length;
    if (append_tlv(request, sizeof(request), &request_length, 0x01,
            value, (uint16_t)value_length) != 0) {
        puts("sms result=request-too-large");
        close(wms.fd);
        return 1;
    }
    /* Verizon carries SMS over IMS on LTE and has no CS transport; ask the
     * modem to route this MO SMS over IMS (WMS TLV 0x13 = true). */
    {
        uint8_t sms_on_ims = 1u;
        if (append_tlv(request, sizeof(request), &request_length, 0x13,
                &sms_on_ims, sizeof(sms_on_ims)) != 0) {
            puts("sms result=request-too-large");
            close(wms.fd);
            return 1;
        }
    }
    result = qmi_request(&wms, 0x0020, request, request_length, response,
        sizeof(response), &response_length);
    if (result == 0)
        result = response_result(response, response_length, &error);
    /* Parse response TLVs: 0x01 = message reference (u16, on success);
     * 0x12 = GSM/UMTS cause info (RP cause u16 + TP cause u8). */
    for (offset = sizeof(struct qmi_header); offset + 3u <= response_length;) {
        uint8_t type = response[offset];
        uint16_t tlv_length = get_le16(response + offset + 1u);
        const uint8_t *v = response + offset + 3u;
        offset += 3u;
        if (offset + tlv_length > response_length) break;
        if (type == 0x01 && tlv_length == 2u) {
            message_reference = get_le16(v);
            message_reference_seen = 1;
        } else if (type == 0x12 && tlv_length >= 3u) {
            printf("sms cause rp_cause=%u tp_cause=%u\n",
                get_le16(v), v[2]);
        }
        offset += tlv_length;
    }
    printf("sms phase=raw-send status=%d qmi_error=%u pdu_bytes=%zu message_reference_seen=%d message_reference=%u\n",
        result, error, pdu_length, message_reference_seen,
        message_reference);
    if (result == 0 && message_reference_seen)
        puts("sms result=submitted");
    else
        puts("sms result=failed");
    close(wms.fd);
    return result == 0 && message_reference_seen ? 0 : 1;
}
#endif
static int run_public_test_call(struct qmi_client *voice_client,
        int *dial_authorization_status) {
    static const char public_test_number[] = EXPOSE_RUNG17B_PUBLIC_TEST_DIAL;
    static const uint8_t call_notifications[] = {
        0x13, 0x01, 0x00, 0x01,
    };
    struct voice_indication_snapshot indications = { 0 };
    struct voice_generation_guard guard = { 0 };
    struct voice_dial_authorization authorization = { 0 };
    struct expose_qmi_voice_call_record target = { 0 };
    struct expose_qmi_voice_call_record single = { 0 };
    char audio_nonce_hex[EXPOSE_RUNG17B_PEER_HEX_BYTES + 1u] = { 0 };
    uint8_t request[96];
    uint8_t response[1024];
    size_t request_length = 0;
    size_t response_length = 0;
    size_t target_length = 0;
    size_t call_count = 0;
    uint16_t error = 0xffff;
    uint8_t call_id = 0;
    int call_id_present = 0;
    int guard_initialized = 0;
    int single_found = 0;
    int target_found = 0;
    int before_data_verified = 0;
    int connected = 0;
    int during_data_verified = 0;
    int hold_verified = 0;
    int cleanup_verified = 0;
    int after_data_verified = 0;
    int result;
    unsigned int sample = 0;
    int64_t connect_deadline;

#if defined(EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY) && \
        !defined(EXPOSE_RUNG17B_DISCOVERY_DIAL)
    /* The diagnostic lane exercises only the pre-call IMS bootstrap.  Its
     * compile-time dial literal is deliberately invalid, and this earlier
     * structural barrier makes the sole Voice Dial request unreachable even
     * if every modem prerequisite unexpectedly becomes ready.
     * @ref LLP 0157#17b-phone-call — native IMS discovery may run unattended,
     * but no diagnostic artifact is authorized to originate a call. */
    (void)voice_client;
    if (dial_authorization_status != NULL)
        *dial_authorization_status = 1;
    puts("voice_dial result=compile-time-disabled diagnostic_bootstrap_only=1");
    return 1;
#endif

    if (dial_authorization_status == NULL) {
        errno = EINVAL;
        return 1;
    }
    *dial_authorization_status = 1;
    if (qmi_stop_requested) {
        puts("voice_dial result=cancelled_before_dial");
        return 1;
    }
    if (!voice_public_target_valid(public_test_number, &target_length)) {
        puts("voice_dial result=invalid_public_test_target");
        return 1;
    }
    // Call notifications must be registered on the same subscription-bound
    // Voice client that originates and observes the call.
    // @ref LLP 0157#17b-phone-call — a connected-call claim is bound to one
    // exact native Voice client and one dial response call ID.
    if (bootstrap_checked_request(voice_client,
            "voice-secondary-call-notifications", 0x0003,
            call_notifications, sizeof(call_notifications)) != 0)
        return 1;
    result = voice_require_clean_snapshot(voice_client);
    printf("voice_preflight status=%d clean=%d\n", result, result == 0);
    if (result != 0) return 1;
    if (prove_general_data_phase("before-outgoing", 0, 0) != 0)
        return 1;
    if (voice_require_clean_snapshot(voice_client) != 0) {
        puts("voice_preflight phase=after-data clean=0");
        return 1;
    }
    before_data_verified = 1;
    puts("voice_preflight phase=after-data clean=1");

    /* This is the sole path to Voice Dial 0x0020.  Keep the fresh attended
     * command inside the call routine and immediately before request
     * construction, so a future caller cannot bypass it and the human-to-dial
     * interval contains no long bootstrap transaction.
     * @ref LLP 0157#17b-phone-call — boot and IMS readiness authorize no call;
     * the exact native run must receive a fresh post-readiness human permit. */
    if (voice_dial_authorization_receive(&authorization, target_length) != 0) {
        printf("voice_dial_authorization phase=go status=failed dial=%s errno=%d\n",
            authorization.dial_hex[0] != '\0' ?
                authorization.dial_hex : "none",
            errno);
        return 1;
    }
    if (!authorization.ready || !authorization.accepted ||
            qmi_stop_requested) {
        puts("voice_dial result=authorization_refused_or_cancelled");
        return 1;
    }
    *dial_authorization_status = 0;

    if (append_tlv(request, sizeof(request), &request_length, 0x01,
            public_test_number, (uint16_t)target_length) != 0)
        return 1;
    // The compile-time target is a reviewed automated test peer. Never print
    // the dial string or raw Voice payload; evidence retains only its label,
    // length, response status, and non-content call-state enums.
    // @ref LLP 0157#17b-phone-call — originate the carrier call directly over
    // the retained native Voice QMI client and prove its exact MO/LTE identity.
    result = qmi_request_observed(voice_client, 0x0020, request,
        request_length, response, sizeof(response), &response_length, 30000,
        observe_voice_call_indication, &indications);
    if (result == 0)
        result = response_result(response, response_length, &error);
    if (result == 0 && expose_qmi_wire_exact_u8_tlv(response,
            response_length, 0x10, &call_id) == 0 && call_id != 0u &&
            voice_generation_guard_init(&guard, call_id,
                EXPOSE_QMI_VOICE_DIRECTION_MO, public_test_number,
                target_length) == 0) {
        call_id_present = 1;
        guard_initialized = 1;
    }
    else if (result == 0)
        result = -1;
    printf("voice_dial target=automated-test-peer digits=%zu status=%d qmi_error=%u call_id_present=%d\n",
        target_length, result, error, call_id_present);

    if (!call_id_present) {
        struct voice_indication_snapshot dial_indications = indications;

        /* Dial may have reached the modem even if its response was lost. The
         * clean preflight allows cleanup only when exactly one new MO voice
         * call can be recovered; an incoming or ambiguous call is untouched. */
        if (dial_indications.rejected) {
            puts("voice_cleanup recovery=multiple-early-indications-refused");
            goto cleanup;
        }
        call_count = 0;
        target_found = 0;
        single_found = 0;
        if (voice_query_snapshot(voice_client, &indications, 0, 0,
                &call_count, &target_found, &target, &single_found,
                &single) == 0) {
            if (call_count == 0) {
                cleanup_verified = 1;
            } else if (call_count == 1 && single_found &&
                    single.call_id != 0u &&
                    voice_record_is_dial_candidate(&single) &&
                    voice_generation_guard_init(&guard, single.call_id,
                        EXPOSE_QMI_VOICE_DIRECTION_MO, public_test_number,
                        target_length) == 0) {
                call_id = single.call_id;
                guard_initialized = 1;
                if (dial_indications.available &&
                        voice_generation_accept_packet(&guard,
                            dial_indications.packet,
                            dial_indications.packet_length, 1) != 0) {
                    puts("voice_cleanup recovery=dial-generation-refused");
                } else if (indications.rejected) {
                    puts("voice_cleanup recovery=query-indications-refused");
                } else if (indications.available &&
                        voice_generation_accept_packet(&guard,
                            indications.packet, indications.packet_length,
                            1) != 0) {
                    puts("voice_cleanup recovery=early-generation-refused");
                } else if (voice_query_guarded_snapshot(voice_client, &guard,
                        &call_count, &target_found, &target, &single_found,
                        &single) == 0 && call_count == 1u && target_found &&
                        guard.identity_verified) {
                    call_id_present = 1;
                    puts("voice_cleanup recovery=single-new-exact-peer-mo-voice-call");
                }
            } else {
                puts("voice_cleanup recovery=ambiguous-refused");
            }
        }
        goto cleanup;
    }

    if (indications.available) {
        if (voice_generation_accept_packet(&guard, indications.packet,
                indications.packet_length, 1) != 0)
            goto cleanup;
        printf("voice_early_indication generation_exact=1 indications=%u identity=%d terminal=%d\n",
            guard.indications_seen, guard.identity_verified,
            guard.terminal_seen);
        if (guard.terminal_seen) goto cleanup;
    }

    connect_deadline = monotonic_milliseconds();
    if (connect_deadline < 0) goto cleanup;
    connect_deadline += 45000;
    while (!qmi_stop_requested &&
            monotonic_milliseconds() < connect_deadline) {
        int status;

        call_count = 0;
        target_found = 0;
        single_found = 0;
        if (voice_query_guarded_snapshot(voice_client, &guard, &call_count,
                &target_found, &target, &single_found, &single) != 0)
            goto cleanup;
        sample++;
        if (!target_found) {
            printf("voice_target phase=connect sample=%u active_calls=%zu found=0\n",
                sample, call_count);
            if (call_count != 0u) goto cleanup;
            usleep(500000);
            continue;
        }
        if (call_count != 1u) goto cleanup;
        status = voice_record_status(&target, "connect", sample);
        if (status < 0) goto cleanup;
        if (status > 0) {
            connected = 1;
            break;
        }
        usleep(500000);
    }
    if (!connected) {
        puts("voice_connected result=timeout");
        goto cleanup;
    }
    printf("voice_data_bracket phase=before-during call_id=%u tuple=mo-lte-voice\n",
        call_id);
    if (prove_general_data_phase("during-outgoing", 1, call_id) != 0)
        goto cleanup;
    call_count = 0;
    target_found = 0;
    single_found = 0;
    if (voice_query_guarded_snapshot(voice_client, &guard, &call_count,
            &target_found, &target, &single_found, &single) != 0 ||
            call_count != 1u || !target_found ||
            voice_record_status(&target, "during-data-post", 0) != 1)
        goto cleanup;
    printf("voice_data_bracket phase=after-during call_id=%u tuple=mo-lte-voice\n",
        call_id);
    during_data_verified = 1;
    printf("voice_conversation_begin tuple=mo-lte-voice hold_seconds=%d\n",
        EXPOSE_RUNG17B_CALL_HOLD_SECONDS);
#ifdef EXPOSE_RUNG17B_DISCOVERY_DIAL
    /* Discovery dial: this image carries no AP-side AudioReach voice graph,
     * so no human audio attestation is requested or recorded. The hold and
     * native hang-up still execute; the result can never be call credit.
     * @ref LLP 0157#17b-phone-call — audio confirmation is an acceptance
     * input, not a discovery input. */
    snprintf(audio_nonce_hex, sizeof(audio_nonce_hex), "%s",
        "skipped-discovery-no-audio-graph");
    printf("voice_audio_confirmation phase=outgoing status=skipped-discovery-no-audio-graph call_id=%u\n",
        call_id);
#else
    if (voice_audio_confirmation_receive("outgoing", call_id,
            audio_nonce_hex) != 0) {
        printf("voice_audio_confirmation phase=outgoing status=failed call_id=%u errno=%d\n",
            call_id, errno);
        goto cleanup;
    }
#endif
    call_count = 0;
    target_found = 0;
    single_found = 0;
    if (voice_query_guarded_snapshot(voice_client, &guard, &call_count,
            &target_found, &target, &single_found, &single) != 0 ||
            call_count != 1u || !target_found ||
            voice_record_status(&target, "audio-confirm", 0) != 1)
        goto cleanup;
    printf("voice_audio_confirmation phase=outgoing status=accepted call_id=%u nonce=%s\n",
        call_id, audio_nonce_hex);
    for (sample = 1; sample <= EXPOSE_RUNG17B_CALL_HOLD_SECONDS; sample++) {
        sleep(1);
        if (qmi_stop_requested) goto cleanup;
        call_count = 0;
        target_found = 0;
        single_found = 0;
        if (voice_query_guarded_snapshot(voice_client, &guard, &call_count,
                &target_found, &target, &single_found, &single) != 0 ||
                call_count != 1u || !target_found ||
                voice_record_status(&target, "hold", sample) != 1)
            goto cleanup;
    }
    hold_verified = 1;
    puts("voice_conversation_verified tuple=mo-lte-voice uninterrupted=true");

cleanup:
    if (call_id_present && guard_initialized && !guard.failed) {
        int end_status;
        int end_response_verified = 0;
        int safe_to_end = 0;
        unsigned int cleanup_sample;

        call_count = 0;
        target_found = 0;
        single_found = 0;
        if (voice_query_guarded_snapshot(voice_client, &guard, &call_count,
                &target_found, &target, &single_found, &single) == 0 &&
                call_count == 1u && target_found &&
                voice_record_is_dial_candidate(&target) &&
                guard.identity_verified && guard.tuple_pinned &&
                target.state != EXPOSE_QMI_VOICE_STATE_DISCONNECTING &&
                target.state != EXPOSE_QMI_VOICE_STATE_END)
            safe_to_end = 1;
        if (!safe_to_end) {
            printf("voice_end result=identity-refused active_calls=%zu target_found=%d state=%u\n",
                call_count, target_found,
                target_found ? target.state : UINT8_MAX);
        } else {
            end_status = voice_request_end(voice_client, &guard, &error,
                &end_response_verified);
            printf("voice_end status=%d qmi_error=%u response_id_verified=%d call_id_match=%d\n",
                end_status, error, end_response_verified,
                end_response_verified);

            for (cleanup_sample = 1; cleanup_sample <= 10;
                    cleanup_sample++) {
                call_count = 0;
                target_found = 0;
                single_found = 0;
                if (voice_query_guarded_snapshot(voice_client, &guard,
                        &call_count, &target_found, &target, &single_found,
                        &single) != 0)
                    break;
                if ((!target_found && call_count == 0u) ||
                        (target_found && call_count == 1u &&
                         target.state == EXPOSE_QMI_VOICE_STATE_END)) {
                    cleanup_verified = end_status == 0 &&
                        end_response_verified && guard.exact_end_seen &&
                        guard.end_reason_seen;
                    break;
                }
                usleep(250000);
            }
        }
    }
#ifdef EXPOSE_RUNG17B_DISCOVERY_DIAL
    if (call_id_present && !cleanup_verified)
        voice_discovery_force_end(voice_client, call_id);
#endif
    if (connected && during_data_verified && hold_verified &&
            cleanup_verified &&
            prove_general_data_phase("after-outgoing", 0, 0) == 0) {
        call_count = 0;
        target_found = 0;
        single_found = 0;
        if (voice_query_guarded_snapshot(voice_client, &guard, &call_count,
                &target_found, &target, &single_found, &single) == 0 &&
                call_count == 0 && guard.terminal_seen)
            after_data_verified = 1;
    }
    printf("voice_call_result before_data_verified=%d connected=%d during_data_verified=%d hold_verified=%d cleanup_verified=%d after_data_verified=%d peer_identity_verified=%d generation_indications=%u generation_failed=%d\n",
        before_data_verified, connected, during_data_verified, hold_verified,
        cleanup_verified, after_data_verified, guard.identity_verified,
        guard.indications_seen, guard.failed);
    return before_data_verified && connected && during_data_verified &&
        hold_verified && cleanup_verified && after_data_verified &&
        guard.identity_verified && guard.indications_seen > 0u &&
        !guard.failed ? 0 : 1;
}

static int run_incoming_test_call(struct qmi_client *voice_client) {
    static const char expected_peer[] = EXPOSE_RUNG17B_PUBLIC_TEST_DIAL;
    struct voice_indication_snapshot indications = { 0 };
    struct voice_generation_guard guard = { 0 };
    struct voice_peer_attestation_session peer_session = { 0 };
    struct expose_qmi_voice_call_record target = { 0 };
    struct expose_qmi_voice_call_record single = { 0 };
    char audio_nonce_hex[EXPOSE_RUNG17B_PEER_HEX_BYTES + 1u] = { 0 };
    char peer_transcript_sha256[65] = { 0 };
    uint8_t request[8];
    uint8_t response[1024];
    size_t request_length = 0;
    size_t response_length = 0;
    size_t call_count = 0;
    size_t expected_peer_length = 0;
    uint64_t end_attempts_at_arm = 0;
    uint16_t error = 0xffff;
    uint8_t call_id = 0;
    uint8_t answer_call_id = 0;
    int single_found = 0;
    int target_found = 0;
    int call_id_present = 0;
    int guard_initialized = 0;
    int before_data_verified = 0;
    int answer_verified = 0;
    int connected = 0;
    int during_data_verified = 0;
    int hold_verified = 0;
    int terminal_observed = 0;
    int peer_attested = 0;
    int after_data_verified = 0;
    int recovery_result = 0;
    int result;
    unsigned int sample = 0;
    int64_t deadline;

    if (qmi_stop_requested) {
        puts("voice_incoming result=cancelled_before_wait");
        return 1;
    }
    if (!voice_public_target_valid(expected_peer, &expected_peer_length)) {
        puts("voice_incoming result=invalid_expected_peer");
        return 1;
    }
    result = voice_require_clean_snapshot(voice_client);
    printf("voice_incoming_preflight status=%d clean=%d\n",
        result, result == 0);
    if (result != 0) return 1;
    if (prove_general_data_phase("before-incoming", 0, 0) != 0)
        return 1;
    if (voice_require_clean_snapshot(voice_client) != 0) {
        puts("voice_incoming_preflight phase=after-data clean=0");
        return 1;
    }
    before_data_verified = 1;
    if (voice_peer_attestation_arm(&peer_session) != 0) {
        printf("voice_peer_attestation phase=arm status=failed errno=%d\n",
            errno);
        return 1;
    }
    end_attempts_at_arm = voice_end_attempts;
    if (voice_peer_callback_go_receive(&peer_session) != 0 ||
            voice_end_attempts != end_attempts_at_arm) {
        printf("voice_peer_attestation phase=callback-go status=failed errno=%d local_end_attempts_unchanged=%d\n",
            errno, voice_end_attempts == end_attempts_at_arm);
        return 1;
    }
    printf("voice_peer_attestation phase=callback-go status=accepted run=%s local_end_attempts_unchanged=true\n",
        peer_session.run_hex);
    printf("voice_incoming_wait result=armed seconds=%d expected=single-mt-lte-voice\n",
        EXPOSE_RUNG17B_INCOMING_WAIT_SECONDS);

    deadline = monotonic_milliseconds();
    if (deadline < 0) return 1;
    deadline += (int64_t)EXPOSE_RUNG17B_INCOMING_WAIT_SECONDS * 1000;
    while (!qmi_stop_requested && monotonic_milliseconds() < deadline) {
        call_count = 0;
        target_found = 0;
        single_found = 0;
        if (guard_initialized) {
            if (voice_query_guarded_snapshot(voice_client, &guard,
                    &call_count, &target_found, &target, &single_found,
                    &single) != 0)
                return 1;
        } else if (voice_query_snapshot(voice_client, &indications, 0, 0,
                &call_count, &target_found, &target, &single_found,
                &single) != 0) {
            return 1;
        }
        sample++;
        if (call_count == 0) {
            if (guard_initialized || indications.available ||
                    indications.rejected) {
                puts("voice_incoming_wait result=transient-generation-refused");
                return 1;
            }
            usleep(500000);
            continue;
        }
        if (call_count != 1 || !single_found ||
                !voice_record_is_incoming_candidate(&single)) {
            printf("voice_incoming_wait sample=%u result=unexpected_call active_calls=%zu\n",
                sample, call_count);
            return 1;
        }
        printf("voice_incoming_wait sample=%u state=%u direction=%u mode=%u\n",
            sample, single.state, single.direction, single.mode);
        if (!guard_initialized) {
            call_id = single.call_id;
            if (call_id == 0u || voice_generation_guard_init(&guard, call_id,
                    EXPOSE_QMI_VOICE_DIRECTION_MT, expected_peer,
                    expected_peer_length) != 0)
                return 1;
            guard_initialized = 1;
            /* SETUP is already part of the target generation. Arm the sticky
             * guard at first sight instead of discarding an interleaved END or
             * empty indication and later accepting a reused 8-bit call ID. A
             * guarded GetAll on the next iteration also requires exact RPN
             * before Answer can become eligible.
             * @ref LLP 0157#17b-phone-call — every observed boundary between
             * clean preflight and Answer belongs to one fail-closed lifecycle. */
            if (indications.available &&
                    voice_generation_accept_packet(&guard,
                        indications.packet, indications.packet_length,
                        1) != 0)
                return 1;
            if (indications.response_length == 0u ||
                    voice_generation_accept_packet(&guard,
                        indications.response, indications.response_length,
                        0) != 0)
                return 1;
            continue;
        }
        if (expose_qmi_voice_is_mt_lte_incoming(&single)) {
            if (call_count != 1u || !target_found ||
                    target.call_id != call_id ||
                    !voice_record_is_incoming_candidate(&target) ||
                    !guard.identity_verified || guard.indications_seen == 0u) {
                puts("voice_incoming_wait result=peer-generation-refused");
                return 1;
            }
            call_id_present = 1;
            break;
        }
        usleep(250000);
    }
    if (!call_id_present) {
        puts("voice_incoming_wait result=timeout");
        return 1;
    }

    if (append_tlv(request, sizeof(request), &request_length, 0x01,
            &call_id, sizeof(call_id)) != 0)
        goto cleanup;
    result = qmi_request_observed(voice_client, 0x0022, request,
        request_length, response, sizeof(response), &response_length, 30000,
        observe_voice_guarded_indication, &guard);
    if (result == 0)
        result = response_result(response, response_length, &error);
    if (result == 0 && expose_qmi_wire_exact_u8_tlv(response,
            response_length, 0x10, &answer_call_id) == 0 &&
            answer_call_id == call_id)
        answer_verified = 1;
    else if (result == 0)
        result = -1;
    printf("voice_answer status=%d qmi_error=%u response_id_verified=%d call_id_match=%d\n",
        result, error, answer_verified,
        answer_verified && answer_call_id == call_id);
    if (!answer_verified) goto cleanup;

    deadline = monotonic_milliseconds();
    if (deadline < 0) goto cleanup;
    deadline += 45000;
    sample = 0;
    while (!qmi_stop_requested && monotonic_milliseconds() < deadline) {
        int status;

        call_count = 0;
        target_found = 0;
        single_found = 0;
        if (voice_query_guarded_snapshot(voice_client, &guard, &call_count,
                &target_found, &target, &single_found, &single) != 0)
            goto cleanup;
        sample++;
        if (!target_found || call_count != 1) {
            printf("voice_incoming_target phase=connect sample=%u active_calls=%zu found=%d\n",
                sample, call_count, target_found);
            goto cleanup;
        }
        status = voice_incoming_record_status(&target, "connect", sample);
        if (status < 0) goto cleanup;
        if (status > 0) {
            connected = 1;
            break;
        }
        usleep(500000);
    }
    if (!connected) {
        puts("voice_incoming_connected result=timeout");
        goto cleanup;
    }

    printf("voice_data_bracket phase=before-during-incoming call_id=%u tuple=mt-lte-voice\n",
        call_id);
    if (prove_general_data_phase("during-incoming", 1, call_id) != 0)
        goto cleanup;
    call_count = 0;
    target_found = 0;
    single_found = 0;
    if (voice_query_guarded_snapshot(voice_client, &guard, &call_count,
            &target_found, &target, &single_found, &single) != 0 ||
            call_count != 1 || !target_found ||
            voice_incoming_record_status(&target, "during-data-post", 0) != 1)
        goto cleanup;
    during_data_verified = 1;
    printf("voice_data_bracket phase=after-during-incoming call_id=%u tuple=mt-lte-voice\n",
        call_id);
    printf("voice_incoming_conversation_begin hold_seconds=%d termination=peer-required\n",
        EXPOSE_RUNG17B_CALL_HOLD_SECONDS);
    if (voice_audio_confirmation_receive("incoming", call_id,
            audio_nonce_hex) != 0) {
        printf("voice_audio_confirmation phase=incoming status=failed call_id=%u errno=%d\n",
            call_id, errno);
        goto cleanup;
    }
    call_count = 0;
    target_found = 0;
    single_found = 0;
    if (voice_query_guarded_snapshot(voice_client, &guard, &call_count,
            &target_found, &target, &single_found, &single) != 0 ||
            call_count != 1u || !target_found ||
            voice_incoming_record_status(&target, "audio-confirm", 0) != 1)
        goto cleanup;
    printf("voice_audio_confirmation phase=incoming status=accepted call_id=%u nonce=%s\n",
        call_id, audio_nonce_hex);
    for (sample = 1; sample <= EXPOSE_RUNG17B_CALL_HOLD_SECONDS; sample++) {
        sleep(1);
        if (qmi_stop_requested) goto cleanup;
        call_count = 0;
        target_found = 0;
        single_found = 0;
        if (voice_query_guarded_snapshot(voice_client, &guard, &call_count,
                &target_found, &target, &single_found, &single) != 0 ||
                call_count != 1 || !target_found ||
                voice_incoming_record_status(&target, "hold", sample) != 1)
            goto cleanup;
    }
    hold_verified = 1;
    puts("voice_incoming_conversation_verified tuple=mt-lte-voice uninterrupted=true");
    if (voice_end_attempts != end_attempts_at_arm) {
        puts("voice_peer_attestation phase=hangup-ready status=local-end-attempt-detected");
        goto cleanup;
    }
    if (voice_peer_attestation_ready(&peer_session, call_id) != 0) {
        printf("voice_peer_attestation phase=hangup-ready status=failed errno=%d\n",
            errno);
        goto cleanup;
    }
    if (voice_peer_hangup_go_receive(&peer_session, call_id) != 0) {
        printf("voice_peer_attestation phase=hangup-go status=failed errno=%d\n",
            errno);
        goto cleanup;
    }
    call_count = 0;
    target_found = 0;
    single_found = 0;
    if (voice_query_guarded_snapshot(voice_client, &guard, &call_count,
            &target_found, &target, &single_found, &single) != 0 ||
            call_count != 1u || !target_found ||
            target.state != EXPOSE_QMI_VOICE_STATE_CONVERSATION ||
            voice_incoming_record_status(&target, "hangup-go", 0) != 1 ||
            voice_end_attempts != end_attempts_at_arm) {
        puts("voice_peer_attestation phase=hangup-go status=call-not-conversation");
        goto cleanup;
    }
    printf("voice_peer_attestation phase=hangup-go status=accepted run=%s ready=%s call_id=%u\n",
        peer_session.run_hex, peer_session.ready_hex, call_id);

    deadline = monotonic_milliseconds();
    if (deadline < 0) goto cleanup;
    deadline += (int64_t)EXPOSE_RUNG17B_INCOMING_END_WAIT_SECONDS * 1000;
    sample = 0;
    while (!qmi_stop_requested && monotonic_milliseconds() < deadline) {
        call_count = 0;
        target_found = 0;
        single_found = 0;
        if (voice_query_guarded_snapshot(voice_client, &guard, &call_count,
                &target_found, &target, &single_found, &single) != 0)
            goto cleanup;
        sample++;
        if (!target_found && call_count == 0) {
            if (guard.exact_end_seen && guard.end_reason_seen &&
                    expose_qmi_voice_end_reason_peer_compatible(
                        guard.end_reason))
                terminal_observed = 1;
            break;
        }
        if (!target_found || call_count != 1 ||
                target.direction != EXPOSE_QMI_VOICE_DIRECTION_MT ||
                target.mode != EXPOSE_QMI_VOICE_MODE_LTE ||
                (target.call_type != EXPOSE_QMI_VOICE_CALL_TYPE_VOICE &&
                 target.call_type != EXPOSE_QMI_VOICE_CALL_TYPE_VOICE_IP))
            goto cleanup;
        printf("voice_incoming_peer_end sample=%u state=%u\n", sample,
            target.state);
        if (target.state == EXPOSE_QMI_VOICE_STATE_END) {
            if (guard.exact_end_seen && guard.end_reason_seen &&
                    expose_qmi_voice_end_reason_peer_compatible(
                        guard.end_reason))
                terminal_observed = 1;
            break;
        }
        if (target.state != EXPOSE_QMI_VOICE_STATE_CONVERSATION &&
                target.state != EXPOSE_QMI_VOICE_STATE_DISCONNECTING)
            goto cleanup;
        usleep(250000);
    }
    if (!terminal_observed) {
        puts("voice_incoming_terminal result=timeout");
        goto cleanup;
    }
    if (voice_end_attempts != end_attempts_at_arm) {
        puts("voice_incoming_terminal result=local-end-attempt-detected");
        terminal_observed = 0;
        goto cleanup;
    }
    /* The native client can prove that it sent no End request and observed the
     * exact call ID become terminal. It cannot, from call state alone,
     * distinguish peer hangup from a network/modem release. Credit for "the
     * other side ended the call" therefore also requires a correlated
     * peer-side transcript in the attended evidence capsule. */
    puts("voice_incoming_terminal result=observed local_end_request=false external_peer_attribution_required=true");

    if (prove_general_data_phase("after-incoming", 0, 0) == 0) {
        call_count = 0;
        target_found = 0;
        single_found = 0;
        if (voice_query_guarded_snapshot(voice_client, &guard, &call_count,
                &target_found, &target, &single_found, &single) == 0 &&
                ((!target_found && call_count == 0) ||
                 (target_found && call_count == 1 &&
                  target.state == EXPOSE_QMI_VOICE_STATE_END)) &&
                guard.exact_end_seen)
            after_data_verified = 1;
    }
    if (terminal_observed && after_data_verified &&
            voice_end_attempts == end_attempts_at_arm &&
            voice_peer_attestation_final_ready(&peer_session, call_id) == 0 &&
            voice_peer_attestation_receive(&peer_session, call_id,
                peer_transcript_sha256) == 0) {
        peer_attested = 1;
        printf("voice_peer_attestation phase=attest status=accepted transcript_sha256=%s local_end_attempts_unchanged=true\n",
            peer_transcript_sha256);
    } else {
        printf("voice_peer_attestation phase=attest status=failed terminal=%d after_data=%d local_end_attempts_unchanged=%d errno=%d\n",
            terminal_observed, after_data_verified,
            voice_end_attempts == end_attempts_at_arm, errno);
    }

cleanup:
    if (call_id_present && guard_initialized && !terminal_observed) {
        /* Voice End carries only an 8-bit call ID. A guarded GetAll followed
         * by End is still racy: the modem may release and reuse that ID before
         * processing the mutator. Incoming failure cleanup is therefore
         * deliberately read-only and delegated to the attended peer; no
         * best-effort mutation may terminate a replacement call.
         * @ref LLP 0157#17b-phone-call — cleanup cannot weaken exact-peer
         * attribution or mutate a generation the native client cannot own. */
        recovery_result = 1;
        puts("voice_recovery_end phase=incoming-failure result=delegated-to-attended-peer local_end_request=false");
    }
    printf("voice_incoming_result before_data_verified=%d answer_verified=%d connected=%d during_data_verified=%d hold_verified=%d terminal_observed=%d exact_end_seen=%d end_reason_present=%d end_reason=%u peer_identity_verified=%d generation_indications=%u generation_failed=%d peer_attested=%d local_end_attempts_at_arm=%llu local_end_attempts_final=%llu peer_end_attributed_by_native=false external_peer_attribution_required=true after_data_verified=%d recovery_result=%d\n",
        before_data_verified, answer_verified, connected,
        during_data_verified, hold_verified, terminal_observed,
        guard.exact_end_seen, guard.end_reason_seen,
        guard.end_reason_seen ? guard.end_reason : UINT16_MAX,
        guard.identity_verified, guard.indications_seen, guard.failed,
        peer_attested, (unsigned long long)end_attempts_at_arm,
        (unsigned long long)voice_end_attempts, after_data_verified,
        recovery_result);
    return before_data_verified && answer_verified && connected &&
        during_data_verified && hold_verified && terminal_observed &&
        peer_attested && after_data_verified && !guard.failed &&
        voice_end_attempts == end_attempts_at_arm ? 0 : 1;
}
#endif

static int bootstrap_nas(struct qmi_client *client, unsigned int subscription,
        int full_sequence) {
    static const uint8_t bind_primary[] = { 0x01, 0x01, 0x00, 0x00 };
    static const uint8_t bind_secondary[] = { 0x01, 0x01, 0x00, 0x01 };
    static const uint8_t configure_signal_info[] = {
        0x11, 0x02, 0x00, 0xff, 0xff,
        0x13, 0x02, 0x00, 0x0a, 0x00,
        0x15, 0x02, 0x00, 0xff, 0xff,
        0x17, 0x02, 0x00, 0x0a, 0x00,
        0x19, 0x02, 0x00, 0x01, 0x00,
        0x1d, 0x02, 0x00, 0xff, 0xff,
        0x1f, 0x02, 0x00, 0xff, 0xff,
        0x21, 0x02, 0x00, 0x0a, 0x00,
        0x23, 0x02, 0x00, 0xff, 0xff,
        0x25, 0x02, 0x00, 0x28, 0x00,
        0x27, 0x02, 0x00, 0x14, 0x00,
        0x29, 0x02, 0x00, 0x3c, 0x00,
        0x2a, 0x02, 0x00, 0x03, 0x05,
        0x2c, 0x02, 0x00, 0x28, 0x00,
        0x2e, 0x04, 0x00, 0x00, 0x00, 0xa0, 0x40,
        0x30, 0x04, 0x00, 0x00, 0x00, 0x80, 0x3f,
        0x32, 0x04, 0x00, 0x00, 0x00, 0x80, 0x3f,
        0x34, 0x02, 0x00, 0x28, 0x00,
        0x36, 0x02, 0x00, 0x3c, 0x00,
        0x37, 0x02, 0x00, 0x03, 0x05,
    };
    static const uint8_t event_report[] = { 0x12, 0x01, 0x00, 0x01 };
    // @ref LLP 0157#17b-phone-call — 0x0070 TLV 0x01 is 8 value bytes, 11 total
    static const uint8_t system_info[] = {
        0x01, 0x08, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x00,
    };
    static const uint8_t indication_register[] = {
        0x10, 0x01, 0x00, 0x01,
        0x13, 0x01, 0x00, 0x00,
        0x14, 0x01, 0x00, 0x01,
        0x15, 0x01, 0x00, 0x01,
        0x17, 0x01, 0x00, 0x01,
        0x18, 0x01, 0x00, 0x01,
        0x19, 0x01, 0x00, 0x01,
        0x1a, 0x01, 0x00, 0x01,
        0x1e, 0x01, 0x00, 0x01,
        0x22, 0x01, 0x00, 0x00,
        0x24, 0x01, 0x00, 0x01,
        0x27, 0x01, 0x00, 0x01,
        0x2c, 0x01, 0x00, 0x01,
        0x30, 0x01, 0x00, 0x01,
        0x38, 0x01, 0x00, 0x01,
        0x4c, 0x01, 0x00, 0x01,
        0x4d, 0x01, 0x00, 0x01,
        0x5e, 0x01, 0x00, 0x01,
    };
    static const uint8_t dual_standby[] = { 0x01, 0x01, 0x00, 0x01 };
    const uint8_t *bind = subscription == 0 ? bind_primary : bind_secondary;
    int result = 0;
    int needs_bind = client->fd < 0;

    if (needs_bind && client_open(client, 3) != 0) {
        printf("bootstrap domain=nas lookup_failed errno=%d\n", errno);
        return -1;
    }
    printf("bootstrap_nas subscription=%u full=%d\n", subscription,
        full_sequence);
    // @ref LLP 0157#17-cellular-data — stock completes this exact request
    // stream on two retained NAS clients before DMS first reports mode 5.
    // Requests which stock itself answers with NOT_SUPPORTED are observational
    // queries and deliberately do not fail the bootstrap.
    if (needs_bind &&
            bootstrap_checked_request(client, "nas-bind", 0x0045, bind,
                sizeof(bind_primary)) != 0)
        result = 1;
    if (!full_sequence) return result;
    if (bootstrap_checked_request(client, "nas-serving", 0x0034,
            NULL, 0) != 0)
        result = 1;
    if (bootstrap_checked_request(client, "nas-signal", 0x006c,
            configure_signal_info, sizeof(configure_signal_info)) != 0)
        result = 1;
    if (bootstrap_checked_request(client, "nas-event", 0x0002,
            event_report, sizeof(event_report)) != 0)
        result = 1;
    if (bootstrap_checked_request(client, "nas-system-info", 0x0070,
            system_info, sizeof(system_info)) != 0)
        result = 1;
    if (bootstrap_checked_request(client, "nas-indications", 0x0003,
            indication_register, sizeof(indication_register)) != 0)
        result = 1;
    if (bootstrap_checked_request(client, "nas-dual-standby", 0x0075,
            dual_standby, sizeof(dual_standby)) != 0)
        result = 1;
    if (bootstrap_checked_request(client, "nas-query-cc", 0x00cc,
            NULL, 0) != 0)
        result = 1;
    if (bootstrap_checked_request(client, "nas-query-4d", 0x004d,
            NULL, 0) != 0)
        result = 1;
    (void)bootstrap_checked_request(client, "nas-query-ac", 0x00ac,
        NULL, 0);
    (void)bootstrap_checked_request(client, "nas-query-31", 0x0031,
        NULL, 0);
    (void)bootstrap_checked_request(client, "nas-query-43a", 0x0043,
        NULL, 0);
    (void)bootstrap_checked_request(client, "nas-query-43b", 0x0043,
        NULL, 0);
    if (bootstrap_checked_request(client, "nas-query-150", 0x0150,
            NULL, 0) != 0)
        result = 1;
    if (bootstrap_checked_request(client, "nas-query-7e", 0x007e,
            NULL, 0) != 0)
        result = 1;
    if (bootstrap_checked_request(client, "nas-query-7c", 0x007c,
            NULL, 0) != 0)
        result = 1;
    return result;
}

static int bootstrap_wds(struct qmi_client *client,
        unsigned int subscription) {
    static const uint8_t bind_primary[] = {
        0x01, 0x04, 0x00, 0x01, 0x00, 0x00, 0x00,
    };
    static const uint8_t bind_secondary[] = {
        0x01, 0x04, 0x00, 0x02, 0x00, 0x00, 0x00,
    };
    const uint8_t *bind = subscription == 0 ? bind_primary : bind_secondary;

    if (client_open(client, 1) != 0) {
        printf("bootstrap domain=wds lookup_failed errno=%d\n", errno);
        return -1;
    }
    printf("bootstrap_wds subscription=%u\n", subscription);
    return bootstrap_checked_request(client, "wds", 0x00af, bind,
        sizeof(bind_primary));
}

static int bootstrap_dsd(struct qmi_client *client,
        unsigned int subscription) {
    static const uint8_t bind_primary[] = {
        0x01, 0x04, 0x00, 0x01, 0x00, 0x00, 0x00,
    };
    static const uint8_t bind_secondary[] = {
        0x01, 0x04, 0x00, 0x02, 0x00, 0x00, 0x00,
    };
    const uint8_t *bind = subscription == 0 ? bind_primary : bind_secondary;

    if (client_open(client, 42) != 0) {
        printf("bootstrap domain=dsd lookup_failed errno=%d\n", errno);
        return -1;
    }
    printf("bootstrap_dsd subscription=%u\n", subscription);
    // Stock retains one DSD client for each subscription before its first DMS
    // online transition.
    // @ref LLP 0157#17-cellular-data — complete the native dual-subscription
    // data-system bootstrap without importing Android's DataModule.
    if (bootstrap_checked_request(client, "dsd-bind", 0x0027, bind,
            sizeof(bind_primary)) != 0)
        return 1;
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    {
        static const uint8_t service_options[] = {
            0x11, 0x04, 0x00, 0x02, 0x00, 0x00, 0x00,
            0x12, 0x04, 0x00, 0x02, 0x00, 0x00, 0x00,
        };
        static const uint8_t indications_78a[] = {
            0x10, 0x01, 0x00, 0x01,
        };
        static const uint8_t indications_38a[] = {
            0x15, 0x01, 0x00, 0x01,
        };
        static const uint8_t indications_25[] = {
            0x13, 0x01, 0x00, 0x01,
        };
        static const uint8_t indications_69[] = {
            0x10, 0x01, 0x00, 0x01,
            0x11, 0x01, 0x00, 0x01,
            0x12, 0x01, 0x00, 0x01,
        };
        static const uint8_t indications_38b[] = {
            0x25, 0x01, 0x00, 0x01,
        };
        static const uint8_t indications_78b[] = {
            0x11, 0x01, 0x00, 0x01,
        };
        static const uint8_t service_ready[] = {
            0x10, 0x04, 0x00, 0x01, 0x00, 0x00, 0x00,
        };
        static const uint8_t ims_selector[] = {
            0x12, 0x04, 0x00, 0x01, 0x00, 0x00, 0x00,
        };
        int result = 0;

        if (bootstrap_checked_request(client, "dsd-service-options", 0x0065,
                service_options, sizeof(service_options)) != 0 ||
                bootstrap_checked_request(client, "dsd-indications-78a",
                    0x0078, indications_78a,
                    sizeof(indications_78a)) != 0 ||
                bootstrap_checked_request(client, "dsd-indications-38a",
                    0x0038, indications_38a,
                    sizeof(indications_38a)) != 0 ||
                bootstrap_checked_request(client, "dsd-query-6d", 0x006d,
                    NULL, 0) != 0)
            result = 1;
        // Stock receives QMI error 74 for this unsupported discovery query and
        // continues on the same DSD owner. Treat any other outcome as a
        // different bootstrap rather than silently accepting it.
        if (bootstrap_expected_qmi_error(client, "dsd-query-47", 0x0047,
                74) != 0)
            result = 1;
        if (bootstrap_checked_request(client, "dsd-indications-25", 0x0025,
                indications_25, sizeof(indications_25)) != 0 ||
                bootstrap_checked_request(client, "dsd-indications-69",
                    0x0069, indications_69,
                    sizeof(indications_69)) != 0 ||
                bootstrap_checked_request(client, "dsd-indications-38b",
                    0x0038, indications_38b,
                    sizeof(indications_38b)) != 0)
            result = 1;
        if (subscription == 1 &&
                bootstrap_checked_request(client, "dsd-query-68a", 0x0068,
                    NULL, 0) != 0)
            result = 1;
        if (bootstrap_checked_request(client, "dsd-indications-78b", 0x0078,
                indications_78b, sizeof(indications_78b)) != 0 ||
                bootstrap_checked_request(client, "dsd-query-68b", 0x0068,
                    NULL, 0) != 0)
            result = 1;
        if (subscription == 0) {
            if (bootstrap_checked_request(client, "dsd-ims-selector",
                    0x0034, ims_selector, sizeof(ims_selector)) != 0 ||
                    bootstrap_checked_request(client, "dsd-service-ready",
                        0x0065, service_ready,
                        sizeof(service_ready)) != 0)
                result = 1;
        } else if (bootstrap_checked_request(client, "dsd-service-ready",
                0x0065, service_ready, sizeof(service_ready)) != 0 ||
                bootstrap_checked_request(client, "dsd-ims-selector",
                    0x0034, ims_selector, sizeof(ims_selector)) != 0) {
            result = 1;
        }
        // These fixed discovery and indication requests are the complete
        // stock prefix on both retained DSD subscription owners. The
        // provisioned secondary owner is initialized first by main().
        // @ref LLP 0157#17b-phone-call — reproduce the native DSD ownership
        // graph that precedes the modem's IMS data-system transition.
        return result;
    }
#else
    return 0;
#endif
}

#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
static int rebind_dsd(struct qmi_client *client, unsigned int subscription,
        const char *phase) {
    uint8_t request[8];
    size_t request_length = 0;
    uint32_t binding = subscription == 0 ? 1 : 2;

    put_le32(&binding, binding);
    append_tlv(request, sizeof(request), &request_length, 0x01, &binding,
        sizeof(binding));
    if (bootstrap_checked_request(client, phase, 0x0027, request,
            request_length) != 0 ||
            bootstrap_checked_request(client, phase, 0x0027, request,
                request_length) != 0)
        return 1;
    return 0;
}

static int prepare_dsd_ims(struct qmi_client *client) {
    uint8_t request[8];
    size_t request_length = 0;
    uint32_t selector = 1;

    put_le32(&selector, 1);
    append_tlv(request, sizeof(request), &request_length, 0x12, &selector,
        sizeof(selector));
    // Stock repeats this fixed DSD query on its retained, subscription-2
    // client immediately before the IMS WDS control prefix. It contains no
    // APN, address, or subscriber payload.
    // @ref LLP 0157#17b-phone-call — preserve the data-system/IMS handoff on
    // the native secondary-subscription owner without importing DataModule.
    return bootstrap_checked_request(client, "dsd-ims", 0x0034, request,
        request_length);
}
#endif

static int bootstrap_uim(struct qmi_client *client) {
    static const uint8_t disable_recovery[] = {
        0x01, 0x01, 0x00, 0x00,
    };
    static const uint8_t event_mask[] = {
        0x01, 0x04, 0x00, 0x97, 0xc8, 0x01, 0x00,
    };
    static const uint8_t get_terminal_capability[] = {
        0x01, 0x01, 0x00, 0x02,
    };
    static const uint8_t refresh_register[] = {
        0x01, 0x02, 0x00, 0x07, 0x00,
        0x02, 0x04, 0x00, 0x01, 0x00, 0x00, 0x00,
    };
    static const uint8_t configuration_mask[] = {
        0x10, 0x04, 0x00, 0x02, 0x00, 0x00, 0x00,
    };
    int result = 0;

    if (client_open(client, 11) != 0) {
        printf("bootstrap domain=uim lookup_failed errno=%d\n", errno);
        return -1;
    }
    // These request bodies are the bounded, non-secret registrations observed
    // before stock's first successful DMS transition. Keep the socket alive so
    // their client-scoped event subscriptions remain active.
    // @ref LLP 0157#17-cellular-data — UIM readiness is established over
    // native QRTR/QMI without Android RIL or Binder.
    if (bootstrap_checked_request(client, "uim-disable-recovery", 0x0076,
            disable_recovery, sizeof(disable_recovery)) != 0)
        result = 1;
    if (bootstrap_checked_request(client, "uim-events", 0x002e,
            event_mask, sizeof(event_mask)) != 0)
        result = 1;
    if (bootstrap_checked_request(client, "uim-slot-status", 0x0047,
            NULL, 0) != 0)
        result = 1;
    if (bootstrap_checked_request(client, "uim-card-status", 0x002f,
            NULL, 0) != 0)
        result = 1;
    if (bootstrap_checked_request(client, "uim-terminal-capability", 0x0041,
            get_terminal_capability, sizeof(get_terminal_capability)) != 0)
        result = 1;
    if (bootstrap_checked_request(client, "uim-refresh", 0x002a,
            refresh_register, sizeof(refresh_register)) != 0)
        result = 1;
    if (bootstrap_checked_request(client, "uim-configuration", 0x003a,
            configuration_mask, sizeof(configuration_mask)) != 0)
        result = 1;
    return result;
}

static int run_dpm_open(void) {
    struct qmi_client client;
    uint8_t response[1024];
    static const uint8_t event_request[] = {
        0x10, 0x01, 0x00, 0x01,
        0x11, 0x11, 0x00, 0x02,
        0x04, 0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00,
        0x04, 0x00, 0x00, 0x00, 0x05, 0x00, 0x00, 0x00,
    };
    static const uint8_t open_request[] = {
        0x11, 0x21, 0x00, 0x02,
        0x04, 0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00,
        0x02, 0x00, 0x00, 0x00, 0x18, 0x00, 0x00, 0x00,
        0x04, 0x00, 0x00, 0x00, 0x05, 0x00, 0x00, 0x00,
        0x0a, 0x00, 0x00, 0x00, 0x21, 0x00, 0x00, 0x00,
    };
    size_t response_length = 0;
    uint16_t error;
    int result;

    if (client_open(&client, 47) != 0) {
        printf("dpm_open lookup_failed errno=%d\n", errno);
        return -1;
    }
    // @ref LLP 0157#17-cellular-data — these two IPA endpoint tuples are the
    // exact successful DPM initialization recorded from N-CLEAR stock.
    if (qmi_request(&client, 0x0001, event_request, sizeof(event_request),
            response, sizeof(response), &response_length) != 0) {
        printf("dpm_event transport_failed errno=%d\n", errno);
        close(client.fd);
        return -1;
    }
    result = response_result(response, response_length, &error);
    printf("dpm_event endpoints=4:1,4:5 status=%d qmi_error=%u bytes=%zu\n",
        result, error, response_length);
    if (result != 0) {
        close(client.fd);
        return result;
    }
    if (qmi_request(&client, 0x0020, open_request, sizeof(open_request), response,
            sizeof(response), &response_length) != 0) {
        printf("dpm_open transport_failed errno=%d\n", errno);
        close(client.fd);
        return -1;
    }
    result = response_result(response, response_length, &error);
    printf("dpm_open endpoints=4:1(rx2,tx24),4:5(rx10,tx33) status=%d qmi_error=%u bytes=%zu\n",
        result, error, response_length);
    print_hex("dpm_open_response", response, response_length);
    if (result == 0) {
        retained_dpm_fd = client.fd;
        printf("dpm_client retained_fd=%d\n", retained_dpm_fd);
    } else {
        close(client.fd);
    }
    return result;
}

static int query_uim(void) {
    struct qmi_client client;
    uint8_t response[4096];
    size_t response_length = 0;
    uint16_t error;
    int ready = 0;
    int attempt;
    int result;

    if (client_open(&client, 11) != 0) {
        printf("uim_result lookup_failed errno=%d\n", errno);
        return -1;
    }
    if (qmi_request(&client, 0x0047, NULL, 0, response, sizeof(response),
            &response_length) == 0) {
        result = response_result(response, response_length, &error);
        printf("uim_slot_status status=%d qmi_error=%u bytes=%zu\n", result,
            error, response_length);
        print_hex("uim_slot_response", response, response_length);
    }
    /* @ref LLP 0157#17-cellular-data — cold native MSS boots can expose the
     * secondary UICC before its applications finish initializing.  Keep the
     * bounded probe alive long enough for that real hardware transition. */
    for (attempt = 0; attempt < 12; attempt++) {
        if (qmi_request(&client, 0x002f, NULL, 0, response,
                sizeof(response), &response_length) != 0) {
            printf("uim_result transport_failed attempt=%d errno=%d\n",
                attempt, errno);
            close(client.fd);
            return -1;
        }
        result = response_result(response, response_length, &error);
        printf("uim_result attempt=%d status=%d qmi_error=%u bytes=%zu\n",
            attempt, result, error, response_length);
        print_hex("uim_response", response, response_length);
        ready = result == 0 ? parse_uim_card_status(response,
            response_length) : 0;
        printf("uim_ready attempt=%d ready=%d\n", attempt, ready);
        if (ready == 1) break;
        sleep(3);
    }
    close(client.fd);
    return result == 0 && ready == 1 ? 0 : 1;
}

static int run_wda_format(void) {
    struct qmi_client client;
    uint8_t response[1024];
    static const uint8_t capability_ipa1[] = {
        0x01, 0x08, 0x00, 0x04, 0x00, 0x00, 0x00,
        0x01, 0x00, 0x00, 0x00,
        0x10, 0x04, 0x00, 0x01, 0x00, 0x00, 0x00,
        0x12, 0x01, 0x00, 0x01,
    };
    static const uint8_t capability_ipa5[] = {
        0x01, 0x08, 0x00, 0x04, 0x00, 0x00, 0x00,
        0x05, 0x00, 0x00, 0x00,
        0x11, 0x01, 0x00, 0x01,
    };
    static const uint8_t format_ipa1[] = {
        0x11, 0x04, 0x00, 0x02, 0x00, 0x00, 0x00,
        0x12, 0x04, 0x00, 0x09, 0x00, 0x00, 0x00,
        0x13, 0x04, 0x00, 0x09, 0x00, 0x00, 0x00,
        0x15, 0x04, 0x00, 0x3f, 0x00, 0x00, 0x00,
        0x16, 0x04, 0x00, 0x4c, 0xfd, 0x00, 0x00,
        0x17, 0x08, 0x00, 0x04, 0x00, 0x00, 0x00,
        0x01, 0x00, 0x00, 0x00,
        0x1a, 0x01, 0x00, 0x01,
        0x1b, 0x04, 0x00, 0x20, 0x00, 0x00, 0x00,
    };
    static const uint8_t format_ipa5[] = {
        0x11, 0x04, 0x00, 0x02, 0x00, 0x00, 0x00,
        0x12, 0x04, 0x00, 0x09, 0x00, 0x00, 0x00,
        0x13, 0x04, 0x00, 0x09, 0x00, 0x00, 0x00,
        0x15, 0x04, 0x00, 0x01, 0x00, 0x00, 0x00,
        0x16, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x17, 0x08, 0x00, 0x04, 0x00, 0x00, 0x00,
        0x05, 0x00, 0x00, 0x00,
        0x1a, 0x01, 0x00, 0x01,
        0x1b, 0x04, 0x00, 0x01, 0x00, 0x00, 0x00,
    };
    static const uint8_t coalescing_ipa1[] = {
        0x11, 0x08, 0x00, 0x04, 0x00, 0x00, 0x00,
        0x01, 0x00, 0x00, 0x00,
        0x12, 0x01, 0x00, 0x01,
    };
    size_t response_length = 0;
    uint16_t error = 0xffff;
    int result = -1;

    if (client_open(&client, 26) != 0) {
        printf("wda_result lookup_failed errno=%d\n", errno);
        return -1;
    }
    // @ref LLP 0157#17-cellular-data — retain stock's successful endpoint
    // capability and raw-IP/QMAP negotiation byte-for-byte.
    if (qmi_request(&client, 0x0030, capability_ipa1,
            sizeof(capability_ipa1), response, sizeof(response),
            &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0) {
        printf("wda_capability endpoint=4:1 status=%d qmi_error=%u errno=%d\n",
            result, error, errno);
        close(client.fd);
        return 1;
    }
    printf("wda_capability endpoint=4:1 status=0 qmi_error=0 bytes=%zu\n",
        response_length);
    if (qmi_request(&client, 0x0030, capability_ipa5,
            sizeof(capability_ipa5), response, sizeof(response),
            &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0) {
        printf("wda_capability endpoint=4:5 status=%d qmi_error=%u errno=%d\n",
            result, error, errno);
        close(client.fd);
        return 1;
    }
    printf("wda_capability endpoint=4:5 status=0 qmi_error=0 bytes=%zu\n",
        response_length);
    if (qmi_request(&client, 0x0020, format_ipa1, sizeof(format_ipa1), response,
            sizeof(response), &response_length) != 0) {
        printf("wda_set_format endpoint=4:1 transport_failed errno=%d\n", errno);
        close(client.fd);
        return -1;
    }
    result = response_result(response, response_length, &error);
    printf("wda_set_format endpoint=4:1 status=%d qmi_error=%u bytes=%zu\n",
        result, error, response_length);
    if (result != 0) {
        close(client.fd);
        return result;
    }
    if (qmi_request(&client, 0x0020, format_ipa5, sizeof(format_ipa5), response,
            sizeof(response), &response_length) != 0) {
        printf("wda_set_format endpoint=4:5 transport_failed errno=%d\n", errno);
        close(client.fd);
        return -1;
    }
    result = response_result(response, response_length, &error);
    printf("wda_set_format endpoint=4:5 status=%d qmi_error=%u bytes=%zu\n",
        result, error, response_length);
    if (result == 0) {
        if (qmi_request(&client, 0x002b, coalescing_ipa1,
                sizeof(coalescing_ipa1), response, sizeof(response),
                &response_length) != 0) {
            printf("wda_coalescing endpoint=4:1 transport_failed errno=%d\n",
                errno);
            close(client.fd);
            return -1;
        }
        result = response_result(response, response_length, &error);
    }
    printf("wda_coalescing endpoint=4:1 status=%d qmi_error=%u bytes=%zu\n",
        result, error, response_length);
    if (result == 0) {
        retained_wda_fd = client.fd;
        printf("wda_client retained_fd=%d\n", retained_wda_fd);
    } else {
        close(client.fd);
    }
    return result;
}

#ifndef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE
static void query_nas_observations(struct qmi_client *client, int attempt) {
    static const struct {
        uint16_t message;
        const char *label;
    } observations[] = {
        { 0x004d, "system-info" },
        { 0x004f, "signal-info" },
        { 0x0031, "rf-band" },
    };
    uint8_t response[4096];
    size_t i;

    for (i = 0; i < sizeof(observations) / sizeof(observations[0]); i++) {
        size_t response_length = 0;
        uint16_t error = 0xffff;
        int result = qmi_request(client, observations[i].message, NULL, 0,
            response, sizeof(response), &response_length);

        if (result != 0) {
            printf("nas_observation attempt=%d kind=%s transport_failed errno=%d\n",
                attempt, observations[i].label, errno);
            continue;
        }
        result = response_result(response, response_length, &error);
        printf("nas_observation attempt=%d kind=%s status=%d qmi_error=%u bytes=%zu\n",
            attempt, observations[i].label, result, error,
            response_length);
        print_hex("nas_observation_response", response, response_length);
    }
}

static int emit_legacy_nas_terminal(
        const struct expose_qmi_nas_terminal_observation *terminal,
        unsigned int *nas_serving_observation,
        unsigned int *nas_legacy_registration_one, int legacy_result) {
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
    const char *phase;
    const char *outcome;
#endif

    if (nas_serving_observation == NULL ||
            nas_legacy_registration_one == NULL ||
            !expose_qmi_nas_terminal_observation_valid(terminal))
        return 1;
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
    phase = expose_qmi_nas_terminal_phase_name(terminal->phase);
    outcome = expose_qmi_nas_terminal_outcome_name(terminal->outcome);
    if (phase == NULL || outcome == NULL) return 1;
#endif
    *nas_serving_observation = terminal->nas_serving_observation;
    *nas_legacy_registration_one =
        terminal->nas_legacy_registration_one;
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
    printf("legacy_nas_terminal phase=%s outcome=%s attempts=%u nas_serving_observation=%u nas_legacy_registration_one=%u\n",
        phase, outcome, terminal->attempts,
        terminal->nas_serving_observation,
        terminal->nas_legacy_registration_one);
#endif
    return legacy_result;
}

static int query_nas(unsigned int *nas_serving_observation,
        unsigned int *nas_legacy_registration_one) {
    struct qmi_client client;
    struct expose_qmi_nas_terminal_observation terminal = {
        .phase = EXPOSE_QMI_NAS_TERMINAL_PHASE_OPEN,
        .outcome = EXPOSE_QMI_NAS_TERMINAL_OUTCOME_LOOKUP_FAILED,
        .attempts = 0u,
        .nas_serving_observation = 1u,
        .nas_legacy_registration_one = 0u,
    };
    uint8_t request[8];
    uint8_t response[4096];
    uint8_t secondary_subscription = 0;
    size_t request_length = 0;
    size_t response_length = 0;
    uint16_t error = 0xffff;
    int registration = -1;
    int attempt;
    int result = -1;
    int bind_transport_failed;

    if (client_open(&client, 3) != 0) {
        printf("nas_result lookup_failed errno=%d\n", errno);
        return emit_legacy_nas_terminal(&terminal,
            nas_serving_observation, nas_legacy_registration_one, -1);
    }
    append_tlv(request, sizeof(request), &request_length, 0x01,
        &secondary_subscription, sizeof(secondary_subscription));
    bind_transport_failed = qmi_request(&client, 0x0045, request,
        request_length, response, sizeof(response), &response_length) != 0;
    if (bind_transport_failed ||
            (result = response_result(response, response_length, &error)) != 0) {
        printf("nas_bind subscription=secondary status=%d qmi_error=%u errno=%d\n",
            result, error, errno);
        close(client.fd);
        terminal.phase = EXPOSE_QMI_NAS_TERMINAL_PHASE_BIND;
        terminal.outcome = bind_transport_failed ?
            EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TRANSPORT_FAILED :
            result == 1 ?
                EXPOSE_QMI_NAS_TERMINAL_OUTCOME_RESPONSE_STATUS_1 :
                EXPOSE_QMI_NAS_TERMINAL_OUTCOME_RESPONSE_STATUS_MINUS_1;
        return emit_legacy_nas_terminal(&terminal,
            nas_serving_observation, nas_legacy_registration_one, 1);
    }
    printf("nas_bind subscription=secondary status=0 qmi_error=0 bytes=%zu\n",
        response_length);
    for (attempt = 0; attempt < 7; attempt++) {
        result = qmi_request(&client, 0x0024, NULL, 0, response,
            sizeof(response), &response_length);
        if (result != 0) {
            printf("nas_result transport_failed attempt=%d errno=%d\n",
                attempt, errno);
            close(client.fd);
            terminal.phase = EXPOSE_QMI_NAS_TERMINAL_PHASE_SERVING;
            terminal.outcome =
                EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TRANSPORT_FAILED;
            terminal.attempts = (unsigned int)attempt + 1u;
            terminal.nas_serving_observation = 1u;
            terminal.nas_legacy_registration_one = 0u;
            return emit_legacy_nas_terminal(&terminal,
                nas_serving_observation, nas_legacy_registration_one, -1);
        }
        result = response_result(response, response_length, &error);
        printf("nas_result attempt=%d status=%d qmi_error=%u bytes=%zu\n",
            attempt, result, error, response_length);
        print_hex("nas_response", response, response_length);
        if (expose_qmi_nas_terminal_from_serving_response(response,
                response_length, result, (unsigned int)attempt + 1u,
                &terminal) != 0) {
            terminal.phase = EXPOSE_QMI_NAS_TERMINAL_PHASE_SERVING;
            terminal.outcome =
                EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_MALFORMED;
            terminal.attempts = (unsigned int)attempt + 1u;
            terminal.nas_serving_observation = 1u;
            terminal.nas_legacy_registration_one = 0u;
        }
        if (result == 0) registration = parse_nas(response, response_length);
        query_nas_observations(&client, attempt);
        if (registration == 1) break;
        if (attempt == 0) {
            uint8_t request[8];
            size_t request_length = 0;
            uint8_t automatic = 1;
            append_tlv(request, sizeof(request), &request_length, 0x01,
                &automatic, sizeof(automatic));
            if (qmi_request(&client, 0x0022, request, request_length,
                    response, sizeof(response), &response_length) == 0) {
                int register_result = response_result(response,
                    response_length, &error);
                printf("nas_register status=%d qmi_error=%u\n",
                    register_result, error);
            } else {
                printf("nas_register transport_failed errno=%d\n", errno);
            }
        }
        sleep(8);
    }
    close(client.fd);
    return emit_legacy_nas_terminal(&terminal, nas_serving_observation,
        nas_legacy_registration_one,
        result == 0 && registration == 1 ? 0 : 1);
}
#endif

static int parse_wds_status(const uint8_t *response, size_t length,
        unsigned int *status) {
    uint8_t wire_status = 0xffu;

    if (status == NULL || expose_qmi_wds_parse_connection_status(response,
            length, &wire_status) != 0)
        return -1;
    *status = wire_status;
    return 0;
}

static void print_ipv4(const char *label, uint32_t address) {
    struct in_addr in = { .s_addr = htonl(address) };
    char text[INET_ADDRSTRLEN];
    if (inet_ntop(AF_INET, &in, text, sizeof(text)) != NULL)
        printf("wds_setting %s=%s raw=0x%08x\n", label, text, address);
}

static int parse_wds_settings(const uint8_t *response, size_t length) {
    struct expose_qmi_wds_ipv4_settings settings;

    if (expose_qmi_wds_parse_ipv4_settings(response, length, &settings) != 0)
        return -1;
    memset(&wds_ipv4, 0, sizeof(wds_ipv4));
    wds_ipv4.address = settings.address;
    wds_ipv4.gateway = settings.gateway;
    wds_ipv4.netmask = settings.netmask;
    wds_ipv4.dns_primary = settings.dns_primary;
    wds_ipv4.dns_secondary = settings.dns_secondary;
    wds_ipv4.mtu = settings.mtu;
    wds_ipv4.present = 0x2fu;
    if (settings.dns_secondary_present) wds_ipv4.present |= 1u << 4;
    print_ipv4("address", wds_ipv4.address);
    print_ipv4("gateway", wds_ipv4.gateway);
    print_ipv4("netmask", wds_ipv4.netmask);
    print_ipv4("dns_primary", wds_ipv4.dns_primary);
    if (settings.dns_secondary_present)
        print_ipv4("dns_secondary", wds_ipv4.dns_secondary);
    printf("wds_setting mtu=%u family=4 strict=1 secondary_dns_present=%d\n",
        wds_ipv4.mtu, settings.dns_secondary_present);
    return 0;
}

#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
static void print_ipv6(const char *label, const struct in6_addr *address,
        uint8_t prefix_length) {
    char text[INET6_ADDRSTRLEN];

    if (inet_ntop(AF_INET6, address, text, sizeof(text)) != NULL)
        printf("ims_wds_setting %s=%s prefix=%u\n", label, text,
            prefix_length);
}

static void parse_wds_ipv6_settings(const uint8_t *response, size_t length) {
    size_t offset = sizeof(struct qmi_header);

    memset(&wds_ipv6, 0, sizeof(wds_ipv6));
    while (offset + 3 <= length) {
        uint8_t type = response[offset++];
        uint16_t tlv_length = get_le16(response + offset);
        const uint8_t *value;

        offset += 2;
        if (offset + tlv_length > length) break;
        value = response + offset;
        if (type == 0x25 && tlv_length == 17) {
            memcpy(&wds_ipv6.address, value, 16);
            wds_ipv6.prefix_length = value[16];
            wds_ipv6.present |= 1U << 0;
            print_ipv6("address", &wds_ipv6.address,
                wds_ipv6.prefix_length);
        } else if (type == 0x26 && tlv_length == 17) {
            memcpy(&wds_ipv6.gateway, value, 16);
            wds_ipv6.gateway_prefix_length = value[16];
            wds_ipv6.present |= 1U << 1;
            print_ipv6("gateway", &wds_ipv6.gateway,
                wds_ipv6.gateway_prefix_length);
        } else if (type == 0x27 && tlv_length == 16) {
            memcpy(&wds_ipv6.dns_primary, value, 16);
            wds_ipv6.present |= 1U << 2;
            print_ipv6("dns_primary", &wds_ipv6.dns_primary, 128);
        } else if (type == 0x28 && tlv_length == 16) {
            memcpy(&wds_ipv6.dns_secondary, value, 16);
            wds_ipv6.present |= 1U << 3;
            print_ipv6("dns_secondary", &wds_ipv6.dns_secondary, 128);
        } else if (type == 0x29 && tlv_length == 4) {
            wds_ipv6.mtu = get_le32(value);
            wds_ipv6.present |= 1U << 4;
            printf("ims_wds_setting mtu=%u\n", wds_ipv6.mtu);
        }
        offset += tlv_length;
    }
}
#endif

static void print_netdev_statistics(const char *phase) {
    FILE *file;
    char line[512];

    file = fopen("/proc/net/dev", "r");
    if (file == NULL) {
        printf("netdev_stats phase=%s result=failed errno=%d\n", phase, errno);
        return;
    }
    while (fgets(line, sizeof(line), file) != NULL) {
        unsigned long long value[16];
        char *colon = strchr(line, ':');
        char *name = line;
        char *cursor;
        unsigned int field;

        if (colon == NULL) continue;
        *colon = '\0';
        while (*name == ' ' || *name == '\t') name++;
        if (strcmp(name, CELLULAR_BASE_INTERFACE) != 0 &&
                strcmp(name, CELLULAR_DATA_INTERFACE) != 0 &&
                strcmp(name, CELLULAR_IMS_INTERFACE) != 0) continue;
        cursor = colon + 1;
        for (field = 0; field < 16; field++) {
            char *end = NULL;
            errno = 0;
            value[field] = strtoull(cursor, &end, 10);
            if (errno != 0 || end == cursor) break;
            cursor = end;
        }
        if (field != 16) {
            printf("netdev_stats phase=%s interface=%s result=parse-failed field=%u\n",
                phase, name, field);
            continue;
        }
        printf("netdev_stats phase=%s interface=%s rx_bytes=%llu rx_packets=%llu rx_errors=%llu rx_dropped=%llu tx_bytes=%llu tx_packets=%llu tx_errors=%llu tx_dropped=%llu\n",
            phase, name, value[0], value[1], value[2], value[3], value[8],
            value[9], value[10], value[11]);
    }
    fclose(file);
}

#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
struct expose_cellular_netdev_statistics {
    uint64_t rx_bytes;
    uint64_t rx_packets;
    uint64_t tx_bytes;
    uint64_t tx_packets;
};

static int read_cellular_netdev_statistics(const char *interface,
        struct expose_cellular_netdev_statistics *statistics) {
    FILE *file;
    char line[512];
    unsigned int matches = 0;

    if (interface == NULL || statistics == NULL) {
        errno = EINVAL;
        return -1;
    }
    memset(statistics, 0, sizeof(*statistics));
    file = fopen("/proc/net/dev", "r");
    if (file == NULL) return -1;
    while (fgets(line, sizeof(line), file) != NULL) {
        unsigned long long value[16];
        char *colon = strchr(line, ':');
        char *name = line;
        char *cursor;
        unsigned int field;

        if (colon == NULL) continue;
        *colon = '\0';
        while (*name == ' ' || *name == '\t') name++;
        if (strcmp(name, interface) != 0) continue;
        if (matches++ != 0u) {
            fclose(file);
            errno = EPROTO;
            return -1;
        }
        cursor = colon + 1;
        for (field = 0; field < 16u; field++) {
            char *end = NULL;

            errno = 0;
            value[field] = strtoull(cursor, &end, 10);
            if (errno != 0 || end == cursor) break;
            cursor = end;
        }
        if (field != 16u) {
            fclose(file);
            errno = EPROTO;
            return -1;
        }
        statistics->rx_bytes = value[0];
        statistics->rx_packets = value[1];
        statistics->tx_bytes = value[8];
        statistics->tx_packets = value[9];
    }
    if (ferror(file)) {
        int saved = errno != 0 ? errno : EIO;
        fclose(file);
        errno = saved;
        return -1;
    }
    fclose(file);
    if (matches != 1u) {
        errno = ENODEV;
        return -1;
    }
    return 0;
}

static int cellular_netdev_statistics_increased(
        const struct expose_cellular_netdev_statistics *before,
        const struct expose_cellular_netdev_statistics *after) {
    return before != NULL && after != NULL &&
        after->rx_bytes > before->rx_bytes &&
        after->rx_packets > before->rx_packets &&
        after->tx_bytes > before->tx_bytes &&
        after->tx_packets > before->tx_packets;
}

static int cellular_interface_matches_lease(unsigned int expected_ifindex) {
    struct ifreq request;
    struct sockaddr_in *address;
    int fd;

    if (expected_ifindex == 0u ||
            if_nametoindex(CELLULAR_DATA_INTERFACE) != expected_ifindex) {
        errno = ENODEV;
        return -1;
    }
    fd = socket(AF_INET, SOCK_DGRAM | SOCK_CLOEXEC, 0);
    if (fd < 0) return -1;
    memset(&request, 0, sizeof(request));
    snprintf(request.ifr_name, sizeof(request.ifr_name), "%s",
        CELLULAR_DATA_INTERFACE);
    if (ioctl(fd, SIOCGIFFLAGS, &request) != 0 ||
            (request.ifr_flags & IFF_UP) == 0)
        goto failed;
    if (ioctl(fd, SIOCGIFADDR, &request) != 0) goto failed;
    address = (struct sockaddr_in *)&request.ifr_addr;
    if (address->sin_family != AF_INET ||
            ntohl(address->sin_addr.s_addr) != wds_ipv4.address) {
        errno = EADDRNOTAVAIL;
        goto failed;
    }
    if (ioctl(fd, SIOCGIFNETMASK, &request) != 0) goto failed;
    address = (struct sockaddr_in *)&request.ifr_netmask;
    if (address->sin_family != AF_INET ||
            ntohl(address->sin_addr.s_addr) != wds_ipv4.netmask) {
        errno = EPROTO;
        goto failed;
    }
    if (ioctl(fd, SIOCGIFMTU, &request) != 0 ||
            request.ifr_mtu != (int)wds_ipv4.mtu) {
        errno = EPROTO;
        goto failed;
    }
    if (if_nametoindex(CELLULAR_DATA_INTERFACE) != expected_ifindex) {
        errno = ENODEV;
        goto failed;
    }
    if (close(fd) != 0) return -1;
    printf("cellular_interface result=lease_match interface=%s ifindex=%u mtu=%u\n",
        CELLULAR_DATA_INTERFACE, expected_ifindex, wds_ipv4.mtu);
    return 0;

failed:
    {
        int saved = errno;
        close(fd);
        errno = saved;
        return -1;
    }
}

static int cellular_route_is_exclusive(void) {
    FILE *file;
    char line[512];
    unsigned int cellular_defaults = 0;
    unsigned int alternate_defaults = 0;

    file = fopen("/proc/net/route", "r");
    if (file == NULL) return -1;
    while (fgets(line, sizeof(line), file) != NULL) {
        char interface[IFNAMSIZ];
        unsigned long destination;
        unsigned long gateway;
        unsigned long mask;
        unsigned int flags;

        if (sscanf(line, "%15s %lx %lx %x %*u %*u %*u %lx", interface,
                &destination, &gateway, &flags, &mask) != 5)
            continue;
        if (destination != 0ul || (flags & RTF_UP) == 0u) continue;
        if (strcmp(interface, CELLULAR_DATA_INTERFACE) == 0 &&
                flags == (RTF_UP | RTF_GATEWAY) &&
                gateway == (unsigned long)htonl(wds_ipv4.gateway) &&
                mask == 0ul)
            cellular_defaults++;
        else
            alternate_defaults++;
    }
    if (ferror(file)) {
        int saved = errno != 0 ? errno : EIO;
        fclose(file);
        errno = saved;
        return -1;
    }
    fclose(file);
    if (cellular_defaults != 1u || alternate_defaults != 0u) {
        printf("cellular_route result=nonexclusive cellular_defaults=%u alternate_defaults=%u\n",
            cellular_defaults, alternate_defaults);
        errno = EHOSTUNREACH;
        return -1;
    }
    printf("cellular_route result=exclusive interface=%s cellular_defaults=%u alternate_defaults=0\n",
        CELLULAR_DATA_INTERFACE, cellular_defaults);
    return 0;
}
#endif

#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
static int observe_wds_continuity_indication(uint16_t message_id,
        const uint8_t *packet, size_t packet_length, void *opaque) {
    struct wds_continuity_guard *guard = opaque;

    if (message_id != EXPOSE_QMI_WDS_GET_PACKET_SERVICE_STATUS) return 0;
    if (guard == NULL || !guard->armed) return 0;
    expose_qmi_wds_continuity_observe(&guard->wire, packet, packet_length);
    return 0;
}

static int prepare_wds_continuity(struct qmi_client *client) {
    if (client == NULL || client->fd < 0) {
        errno = EINVAL;
        return -1;
    }
    memset(&retained_wds_guard, 0, sizeof(retained_wds_guard));
    retained_wds_guard.owner_fd = client->fd;
    retained_wds_guard.armed = 1;
    return 0;
}

static int bind_wds_continuity_handle(struct qmi_client *client,
        uint32_t handle) {
    if (client == NULL || client->fd < 0 || handle == 0u ||
            !retained_wds_guard.armed ||
            retained_wds_guard.owner_fd != client->fd ||
            retained_wds_guard.packet_data_handle != 0u) {
        errno = EINVAL;
        return -1;
    }
    retained_wds_guard.packet_data_handle = handle;
    return 0;
}

static void clear_wds_continuity(void) {
    memset(&retained_wds_guard, 0, sizeof(retained_wds_guard));
    retained_wds_guard.owner_fd = -1;
}
#endif

static int qmi_request_wds_continuity(struct qmi_client *client,
        uint16_t message_id, const uint8_t *tlvs, size_t tlv_length,
        uint8_t *response, size_t response_capacity,
        size_t *response_length) {
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    int result;

    if (retained_wds_guard.armed && client != NULL &&
            client->fd == retained_wds_guard.owner_fd) {
        result = qmi_request_observed(client, message_id, tlvs, tlv_length,
            response, response_capacity, response_length, 30000,
            observe_wds_continuity_indication, &retained_wds_guard);
        if (result != 0) retained_wds_guard.wire.failed = 1;
        return result;
    }
#endif
    return qmi_request(client, message_id, tlvs, tlv_length, response,
        response_capacity, response_length);
}

static int query_wds_statistics(struct qmi_client *client, const char *phase,
        struct expose_qmi_wds_statistics *statistics) {
    uint8_t request[16];
    uint8_t response[1024];
    uint8_t mask[4];
    size_t request_length = 0;
    size_t response_length = 0;
    uint16_t error = 0xffff;
    int result;

    /* Request only the four counters that are independently parsed and
     * credited: TX/RX packets and TX/RX bytes (mask bits 0,1,6,7). */
    put_le32(mask, 0x000000c3u);
    append_tlv(request, sizeof(request), &request_length, 0x01, mask,
        sizeof(mask));
    if (qmi_request_wds_continuity(client, 0x0024, request, request_length,
            response, sizeof(response), &response_length) != 0) {
        printf("wds_stats phase=%s transport_failed errno=%d\n", phase, errno);
        return -1;
    }
    result = response_result(response, response_length, &error);
    printf("wds_stats phase=%s status=%d qmi_error=%u bytes=%zu\n", phase,
        result, error, response_length);
    print_hex("wds_stats_response", response, response_length);
    if (result != 0 || expose_qmi_wds_parse_statistics(response,
            response_length, statistics) != 0) {
        printf("wds_stats phase=%s result=invalid_required_counters\n", phase);
        return 1;
    }
    printf("wds_stats_value phase=%s tx_packets=%u rx_packets=%u tx_bytes=%llu rx_bytes=%llu strict=1\n",
        phase, statistics->tx_packets, statistics->rx_packets,
        (unsigned long long)statistics->tx_bytes,
        (unsigned long long)statistics->rx_bytes);
    return 0;
}

#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
static int query_wds_connected(struct qmi_client *client,
        const char *phase) {
    uint8_t response[1024];
    size_t response_length = 0;
    uint16_t error = 0xffff;
    unsigned int status = UINT_MAX;
    int result;

    result = qmi_request_wds_continuity(client,
        EXPOSE_QMI_WDS_GET_PACKET_SERVICE_STATUS, NULL, 0, response,
        sizeof(response), &response_length);
    if (result == 0)
        result = response_result(response, response_length, &error);
    if (result == 0)
        result = parse_wds_status(response, response_length, &status);
    printf("wds_connected phase=%s status_result=%d qmi_error=%u connection_status=%u\n",
        phase, result, error, status);
    return result == 0 &&
        status == EXPOSE_QMI_WDS_CONNECTION_STATUS_CONNECTED ? 0 : 1;
}

static int query_wds_ipv4_settings(struct qmi_client *client,
        const char *phase, struct expose_qmi_wds_ipv4_settings *settings) {
    uint8_t request[16];
    uint8_t response[1024];
    size_t request_length = 0;
    size_t response_length = 0;
    int result;

    if (expose_qmi_wds_build_current_settings_request(request,
            sizeof(request), &request_length) != 0)
        return -1;
    result = qmi_request_wds_continuity(client,
        EXPOSE_QMI_WDS_GET_CURRENT_SETTINGS, request, request_length,
        response, sizeof(response),
        &response_length);
    if (result == 0)
        result = expose_qmi_wds_parse_ipv4_settings(response,
            response_length, settings);
    printf("wds_settings_phase phase=%s result=%d bytes=%zu strict=1\n",
        phase, result, response_length);
    return result;
}

static int wds_ipv4_settings_equal(
        const struct expose_qmi_wds_ipv4_settings *left,
        const struct expose_qmi_wds_ipv4_settings *right) {
    return left != NULL && right != NULL &&
        left->address == right->address &&
        left->gateway == right->gateway &&
        left->netmask == right->netmask &&
        left->dns_primary == right->dns_primary &&
        left->dns_secondary_present == right->dns_secondary_present &&
        (!left->dns_secondary_present ||
            left->dns_secondary == right->dns_secondary) &&
        left->mtu == right->mtu;
}
#endif

static int netlink_add_attr(struct nlmsghdr *header, size_t capacity,
        uint16_t type, const void *data, size_t length) {
    size_t offset = NLMSG_ALIGN(header->nlmsg_len);
    size_t attribute_length = RTA_LENGTH(length);
    size_t total = offset + RTA_ALIGN(attribute_length);
    struct rtattr *attribute;

    if (total > capacity) {
        errno = ENOSPC;
        return -1;
    }
    attribute = (struct rtattr *)((uint8_t *)header + offset);
    attribute->rta_type = type;
    attribute->rta_len = (uint16_t)attribute_length;
    if (length > 0) memcpy(RTA_DATA(attribute), data, length);
    header->nlmsg_len = (uint32_t)total;
    return 0;
}

static struct rtattr *netlink_nest_start(struct nlmsghdr *header,
        size_t capacity, uint16_t type) {
    size_t offset = NLMSG_ALIGN(header->nlmsg_len);
    struct rtattr *attribute;

    if (netlink_add_attr(header, capacity, type, NULL, 0) != 0) return NULL;
    attribute = (struct rtattr *)((uint8_t *)header + offset);
    attribute->rta_type |= NLA_F_NESTED;
    return attribute;
}

static void netlink_nest_end(struct nlmsghdr *header,
        struct rtattr *attribute) {
    attribute->rta_len = (uint16_t)((uint8_t *)header + header->nlmsg_len -
        (uint8_t *)attribute);
}

static int netlink_exchange(struct nlmsghdr *request) {
    struct sockaddr_nl address = { .nl_family = AF_NETLINK };
    uint8_t response[4096];
    struct timeval timeout = { .tv_sec = 5 };
    int fd;
    ssize_t count;

    fd = socket(AF_NETLINK, SOCK_RAW | SOCK_CLOEXEC, NETLINK_ROUTE);
    if (fd < 0) return -1;
    if (setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &timeout, sizeof(timeout)) != 0 ||
            sendto(fd, request, request->nlmsg_len, 0,
                (struct sockaddr *)&address, sizeof(address)) < 0) {
        int saved = errno;
        close(fd);
        errno = saved;
        return -1;
    }
    count = recv(fd, response, sizeof(response), 0);
    if (count < 0) {
        int saved = errno;
        close(fd);
        errno = saved;
        return -1;
    }
    close(fd);
    for (struct nlmsghdr *message = (struct nlmsghdr *)response;
            NLMSG_OK(message, count); message = NLMSG_NEXT(message, count)) {
        if (message->nlmsg_type == NLMSG_ERROR) {
            const struct nlmsgerr *error = NLMSG_DATA(message);
            if (error->error == 0) return 0;
            errno = -error->error;
            return -1;
        }
    }
    errno = EPROTO;
    return -1;
}

#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
static int cellular_effective_route(uint32_t destination,
        unsigned int expected_ifindex, uint8_t protocol,
        uint16_t source_port, uint16_t destination_port,
        const char *purpose) {
    uint8_t request[128];
    size_t request_length = 0;
    struct expose_rung17b_route_proof proof;
    struct sockaddr_nl local;
    struct sockaddr_nl kernel = { .nl_family = AF_NETLINK };
    struct sockaddr_nl sender;
    uint8_t response[8192];
    uint32_t sequence;
    socklen_t local_length = sizeof(local);
    socklen_t sender_length = sizeof(sender);
    struct pollfd descriptor;
    int64_t now;
    int fd;
    int ready;
    ssize_t sent;
    ssize_t received;

    if (destination == 0u || wds_ipv4.address == 0u ||
            wds_ipv4.gateway == 0u || expected_ifindex == 0u ||
            purpose == NULL || *purpose == '\0') {
        errno = EINVAL;
        return -1;
    }
    fd = socket(AF_NETLINK, SOCK_RAW | SOCK_CLOEXEC, NETLINK_ROUTE);
    if (fd < 0) return -1;
    memset(&local, 0, sizeof(local));
    local.nl_family = AF_NETLINK;
    if (bind(fd, (struct sockaddr *)&local, sizeof(local)) != 0 ||
            getsockname(fd, (struct sockaddr *)&local, &local_length) != 0 ||
            local_length < sizeof(local) || local.nl_family != AF_NETLINK ||
            local.nl_pid == 0u)
        goto failed;
    now = monotonic_milliseconds();
    if (now < 0) goto failed;
    sequence = (uint32_t)now ^ destination ^ local.nl_pid;
    if (sequence == 0u) sequence = 1u;
    if (expose_rung17b_route_build_request(request, sizeof(request),
            &request_length, sequence, local.nl_pid, destination,
            wds_ipv4.address, expected_ifindex, protocol, source_port,
            destination_port) != 0)
        goto failed;
    sent = sendto(fd, request, request_length, 0,
        (struct sockaddr *)&kernel, sizeof(kernel));
    if (sent != (ssize_t)request_length) {
        if (sent >= 0) errno = EIO;
        goto failed;
    }
    descriptor.fd = fd;
    descriptor.events = POLLIN;
    descriptor.revents = 0;
    ready = poll(&descriptor, 1, 5000);
    if (ready != 1 || (descriptor.revents & POLLIN) == 0 ||
            (descriptor.revents & (POLLERR | POLLHUP | POLLNVAL)) != 0) {
        if (ready == 0) errno = ETIMEDOUT;
        else if (ready > 0) errno = EIO;
        goto failed;
    }
    memset(&sender, 0, sizeof(sender));
    received = recvfrom(fd, response, sizeof(response), MSG_TRUNC,
        (struct sockaddr *)&sender, &sender_length);
    if (received < 0 || (size_t)received > sizeof(response) ||
            sender_length < sizeof(sender) || sender.nl_family != AF_NETLINK ||
            sender.nl_pid != 0u || sender.nl_groups != 0u)
        goto failed;
    if (close(fd) != 0) return -1;
    if (expose_rung17b_route_parse_response(response, (size_t)received,
            sequence, local.nl_pid, &proof) != 0 ||
            proof.destination != destination ||
            proof.source != wds_ipv4.address ||
            proof.gateway != wds_ipv4.gateway ||
            proof.output_ifindex != expected_ifindex ||
            proof.table != RT_TABLE_MAIN) {
        errno = EHOSTUNREACH;
        return -1;
    }
    printf("cellular_effective_route purpose=%s result=verified interface=%s ifindex=%u table=%u protocol=%u source_port_pinned=true destination_port=%u\n",
        purpose, CELLULAR_DATA_INTERFACE, expected_ifindex, proof.table,
        protocol, destination_port);
    return 0;

failed:
    {
        int saved = errno != 0 ? errno : EPROTO;
        close(fd);
        errno = saved;
        return -1;
    }
}
#endif

static int create_rmnet_interface(const char *name, uint16_t mux_id) {
    struct {
        struct nlmsghdr header;
        struct ifinfomsg info;
        uint8_t attributes[512];
    } request;
    struct rtattr *link_info;
    struct rtattr *info_data;
    struct ifla_rmnet_flags flags;
    unsigned int parent_index = if_nametoindex(CELLULAR_BASE_INTERFACE);
    static const char kind[] = "rmnet";

    if (parent_index == 0) return -1;
    memset(&request, 0, sizeof(request));
    request.header.nlmsg_len = NLMSG_LENGTH(sizeof(request.info));
    request.header.nlmsg_type = RTM_NEWLINK;
    request.header.nlmsg_flags = NLM_F_REQUEST | NLM_F_ACK | NLM_F_CREATE |
        NLM_F_EXCL;
    request.header.nlmsg_seq = 1;
    request.info.ifi_family = AF_UNSPEC;
    if (netlink_add_attr(&request.header, sizeof(request), IFLA_LINK,
            &parent_index, sizeof(parent_index)) != 0 ||
            netlink_add_attr(&request.header, sizeof(request), IFLA_IFNAME,
                name, strlen(name) + 1) != 0) return -1;
    link_info = netlink_nest_start(&request.header, sizeof(request),
        IFLA_LINKINFO);
    if (link_info == NULL ||
            netlink_add_attr(&request.header, sizeof(request), IFLA_INFO_KIND,
                kind, sizeof(kind)) != 0) return -1;
    info_data = netlink_nest_start(&request.header, sizeof(request),
        IFLA_INFO_DATA);
    if (info_data == NULL ||
            netlink_add_attr(&request.header, sizeof(request),
                IFLA_RMNET_MUX_ID, &mux_id, sizeof(mux_id)) != 0) return -1;
    flags.flags = RMNET_FLAGS_INGRESS_DEAGGREGATION |
        RMNET_FLAGS_INGRESS_MAP_COMMANDS |
        RMNET_FLAGS_INGRESS_MAP_CKSUMV5 |
        RMNET_FLAGS_EGRESS_MAP_CKSUMV5;
    flags.mask = flags.flags;
    if (netlink_add_attr(&request.header, sizeof(request), IFLA_RMNET_FLAGS,
            &flags, sizeof(flags)) != 0) return -1;
    netlink_nest_end(&request.header, info_data);
    netlink_nest_end(&request.header, link_info);
    return netlink_exchange(&request.header);
}

static int set_interface_up(int fd, const char *name) {
    struct ifreq request;

    memset(&request, 0, sizeof(request));
    snprintf(request.ifr_name, sizeof(request.ifr_name), "%s", name);
    if (ioctl(fd, SIOCGIFFLAGS, &request) != 0) return -1;
    request.ifr_flags |= IFF_UP;
    return ioctl(fd, SIOCSIFFLAGS, &request);
}

static int set_interface_ipv4(int fd, const char *name, unsigned long command,
        uint32_t address) {
    struct ifreq request;
    struct sockaddr_in *ipv4;

    memset(&request, 0, sizeof(request));
    snprintf(request.ifr_name, sizeof(request.ifr_name), "%s", name);
    ipv4 = (struct sockaddr_in *)&request.ifr_addr;
    ipv4->sin_family = AF_INET;
    ipv4->sin_addr.s_addr = htonl(address);
    return ioctl(fd, command, &request);
}

#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
static int set_interface_ipv6(const char *name,
        const struct in6_addr *address, uint8_t prefix_length) {
    struct {
        struct nlmsghdr header;
        struct ifaddrmsg info;
        uint8_t attributes[128];
    } request;
    unsigned int index = if_nametoindex(name);

    if (index == 0 || prefix_length > 128) {
        errno = index == 0 ? ENODEV : EINVAL;
        return -1;
    }
    memset(&request, 0, sizeof(request));
    request.header.nlmsg_len = NLMSG_LENGTH(sizeof(request.info));
    request.header.nlmsg_type = RTM_NEWADDR;
    request.header.nlmsg_flags = NLM_F_REQUEST | NLM_F_ACK | NLM_F_CREATE |
        NLM_F_REPLACE;
    request.header.nlmsg_seq = 1;
    request.info.ifa_family = AF_INET6;
    request.info.ifa_prefixlen = prefix_length;
    request.info.ifa_scope = RT_SCOPE_UNIVERSE;
    request.info.ifa_index = index;
    if (netlink_add_attr(&request.header, sizeof(request), IFA_ADDRESS,
            address, sizeof(*address)) != 0 ||
            netlink_add_attr(&request.header, sizeof(request), IFA_LOCAL,
                address, sizeof(*address)) != 0)
        return -1;
    return netlink_exchange(&request.header);
}
#endif

static int add_default_route(int fd, const char *name, uint32_t gateway) {
    struct rtentry route;
    struct sockaddr_in *destination;
    struct sockaddr_in *route_gateway;
    struct sockaddr_in *mask;

    memset(&route, 0, sizeof(route));
    destination = (struct sockaddr_in *)&route.rt_dst;
    route_gateway = (struct sockaddr_in *)&route.rt_gateway;
    mask = (struct sockaddr_in *)&route.rt_genmask;
    destination->sin_family = AF_INET;
    route_gateway->sin_family = AF_INET;
    route_gateway->sin_addr.s_addr = htonl(gateway);
    mask->sin_family = AF_INET;
    route.rt_flags = RTF_UP | RTF_GATEWAY;
    route.rt_dev = (char *)name;
    return ioctl(fd, SIOCADDRT, &route);
}

static int rmnet_ipa_ioctl(int fd, struct rmnet_ioctl_extended *extended) {
    struct ifreq request;

    memset(&request, 0, sizeof(request));
    snprintf(request.ifr_name, sizeof(request.ifr_name), "%s",
        CELLULAR_BASE_INTERFACE);
    request.ifr_data = (char *)extended;
    return ioctl(fd, RMNET_IOCTL_EXTENDED, &request);
}

static int rmnet_ipa_ioctl_v2(int fd,
        struct rmnet_ioctl_extended_v2 *extended) {
    struct ifreq request;

    memset(&request, 0, sizeof(request));
    snprintf(request.ifr_name, sizeof(request.ifr_name), "%s",
        CELLULAR_BASE_INTERFACE);
    request.ifr_data = (char *)extended;
    return ioctl(fd, RMNET_IOCTL_EXTENDED_V2, &request);
}

static int configure_ipa_pipes(int fd) {
    struct rmnet_ioctl_extended extended;
    struct rmnet_ioctl_extended_v2 extended_v2;
    struct rmnet_format_v2 format;
    struct rmnet_egress_param egress[] = {
        { RMNET_EGRESS_DEFAULT, IPA_PIPE_SETUP_FAILURE, 1, 1, 1, 0, 16, 20 },
        { RMNET_EGRESS_LOW_LAT_CTRL, IPA_PIPE_SETUP_FAILURE, 0, 0, 0, 0, 16, 1 },
        { RMNET_EGRESS_LOW_LAT_DATA, IPA_PIPE_SETUP_FAILURE, 1, 0, 0, 0, 16, 20 },
    };
    struct rmnet_ingress_param ingress[] = {
        { RMNET_INGRESS_COALS, IPA_PIPE_SETUP_FAILURE, 1, 16384, 64844, 500, 63, 16, 20, 0 },
        { RMNET_INGRESS_DEFAULT, IPA_PIPE_SETUP_FAILURE, 1, 16384, 64844, 500, 63, 16, 20, 0 },
        { RMNET_INGRESS_LOW_LAT_CTRL, IPA_PIPE_SETUP_FAILURE, 0, 4096, 0, 0, 0, 16, 1, 0 },
        { RMNET_INGRESS_LOW_LAT_DATA, IPA_PIPE_SETUP_FAILURE, 1, 4096, 0, 0, 1, 16, 20, 0 },
    };
    size_t index;

    _Static_assert(sizeof(struct rmnet_egress_param) == 32,
        "rmnet egress V2 ABI changed");
    _Static_assert(sizeof(struct rmnet_ingress_param) == 40,
        "rmnet ingress V2 ABI changed");
    _Static_assert(sizeof(struct rmnet_format_v2) == 16,
        "rmnet format V2 ABI changed");
    _Static_assert(sizeof(struct rmnet_ioctl_extended_v2) == 16,
        "rmnet extended V2 ABI changed");

    // Stock discovers both the default and low-latency IPA endpoint pairs,
    // sets the modem MRU, and checks scatter-gather support before its format
    // calls. Preserve that causal prefix even though the returned endpoints
    // are observational here.
    // @ref LLP 0157#17-cellular-data — use the exact serial-pinned stock rmnet
    // V2 pipe topology and parameters, including its low-latency data path.
    memset(&extended, 0, sizeof(extended));
    extended.extended_ioctl = RMNET_IOCTL_GET_EPID;
    if (rmnet_ipa_ioctl(fd, &extended) != 0) {
        printf("ipa_pipe phase=get-epid result=failed errno=%d\n", errno);
        return -1;
    }
    printf("ipa_pipe phase=get-epid result=ok epid=%u\n",
        extended.value.data);

    memset(&extended, 0, sizeof(extended));
    extended.extended_ioctl = RMNET_IOCTL_GET_EP_PAIR;
    if (rmnet_ipa_ioctl(fd, &extended) != 0) {
        printf("ipa_pipe phase=get-ep-pair result=failed errno=%d\n", errno);
        return -1;
    }
    printf("ipa_pipe phase=get-ep-pair result=ok consumer=%u producer=%u\n",
        extended.value.ipa_ep_pair.consumer_pipe_num,
        extended.value.ipa_ep_pair.producer_pipe_num);

    memset(&extended, 0, sizeof(extended));
    extended.extended_ioctl = RMNET_IOCTL_GET_EPID_LL;
    if (rmnet_ipa_ioctl(fd, &extended) != 0) {
        printf("ipa_pipe phase=get-epid-ll result=failed errno=%d\n", errno);
        return -1;
    }
    printf("ipa_pipe phase=get-epid-ll result=ok epid=%u\n",
        extended.value.data);

    memset(&extended, 0, sizeof(extended));
    extended.extended_ioctl = RMNET_IOCTL_GET_EP_PAIR_LL;
    if (rmnet_ipa_ioctl(fd, &extended) != 0) {
        printf("ipa_pipe phase=get-ep-pair-ll result=failed errno=%d\n", errno);
        return -1;
    }
    printf("ipa_pipe phase=get-ep-pair-ll result=ok consumer=%u producer=%u\n",
        extended.value.ipa_ep_pair.consumer_pipe_num,
        extended.value.ipa_ep_pair.producer_pipe_num);

    memset(&extended, 0, sizeof(extended));
    extended.extended_ioctl = RMNET_IOCTL_SET_MRU;
    extended.value.data = 64844;
    if (rmnet_ipa_ioctl(fd, &extended) != 0) {
        printf("ipa_pipe phase=set-mru result=failed errno=%d\n", errno);
        return -1;
    }
    printf("ipa_pipe phase=set-mru result=ok size=%u\n", extended.value.data);

    memset(&extended, 0, sizeof(extended));
    extended.extended_ioctl = RMNET_IOCTL_GET_SG_SUPPORT;
    if (rmnet_ipa_ioctl(fd, &extended) != 0) {
        printf("ipa_pipe phase=get-sg-support result=failed errno=%d\n", errno);
        return -1;
    }
    printf("ipa_pipe phase=get-sg-support result=ok enabled=%u\n",
        extended.value.data);

    memset(&extended, 0, sizeof(extended));
    extended.extended_ioctl = RMNET_IOCTL_GET_SUPPORTED_FEATURES;
    if (rmnet_ipa_ioctl(fd, &extended) != 0) {
        printf("ipa_pipe phase=features result=failed errno=%d\n", errno);
        return -1;
    }
    printf("ipa_pipe phase=features result=ok mask=0x%x\n",
        extended.value.data);

    memset(&format, 0, sizeof(format));
    format.param_ptr = (uint64_t)(uintptr_t)egress;
    format.param_size = sizeof(egress[0]);
    format.number_of_eps = sizeof(egress) / sizeof(egress[0]);
    memset(&extended_v2, 0, sizeof(extended_v2));
    extended_v2.ioctl_ptr = (uint64_t)(uintptr_t)&format;
    extended_v2.ioctl_data_size = sizeof(format);
    extended_v2.extended_v2_ioctl_type =
        RMNET_IOCTL_SET_EGRESS_DATA_FORMAT_V2;
    if (rmnet_ipa_ioctl_v2(fd, &extended_v2) != 0) {
        printf("ipa_pipe phase=egress-v2 result=failed errno=%d\n", errno);
        return -1;
    }
    for (index = 0; index < sizeof(egress) / sizeof(egress[0]); index++)
        printf("ipa_pipe phase=egress-v2 result=ok ep=%u status=%u\n",
            egress[index].egress_ep_type, egress[index].pipe_setup_status);

    memset(&format, 0, sizeof(format));
    format.param_ptr = (uint64_t)(uintptr_t)ingress;
    format.param_size = sizeof(ingress[0]);
    format.number_of_eps = sizeof(ingress) / sizeof(ingress[0]);
    memset(&extended_v2, 0, sizeof(extended_v2));
    extended_v2.ioctl_ptr = (uint64_t)(uintptr_t)&format;
    extended_v2.ioctl_data_size = sizeof(format);
    extended_v2.extended_v2_ioctl_type =
        RMNET_IOCTL_SET_INGRESS_DATA_FORMAT_V2;
    if (rmnet_ipa_ioctl_v2(fd, &extended_v2) != 0) {
        printf("ipa_pipe phase=ingress-v2 result=failed errno=%d\n", errno);
        return -1;
    }
    for (index = 0; index < sizeof(ingress) / sizeof(ingress[0]); index++)
        printf("ipa_pipe phase=ingress-v2 result=ok ep=%u status=%u\n",
            ingress[index].ingress_ep_type,
            ingress[index].pipe_setup_status);
    return 0;
}

static int register_ipa_mux(int fd, uint32_t mux_id, const char *name) {
    struct rmnet_ioctl_extended extended;

    memset(&extended, 0, sizeof(extended));
    extended.extended_ioctl = RMNET_IOCTL_ADD_MUX_CHANNEL;
    extended.value.rmnet_mux_val.mux_id = mux_id;
    snprintf((char *)extended.value.rmnet_mux_val.vchannel_name,
        sizeof(extended.value.rmnet_mux_val.vchannel_name), "%s",
        name);
    if (rmnet_ipa_ioctl(fd, &extended) != 0) {
        printf("ipa_pipe phase=add-mux result=failed errno=%d mux=%u interface=%s\n",
            errno, mux_id, name);
        return -1;
    }
    printf("ipa_pipe phase=add-mux result=ok mux=%u interface=%s\n",
        mux_id, name);
    return 0;
}

static int prepare_cellular_link(void) {
    int fd;
    int result = 0;

    fd = socket(AF_INET, SOCK_DGRAM | SOCK_CLOEXEC, 0);
    if (fd < 0) return -1;
    // WDA negotiates QMAPv5 with MSS, but the IPA WAN netdev also needs its
    // two local system pipes created through the driver's documented extended
    // rmnet ioctls. Without this, rmnet_ipa0 accepts the skb and drops it with
    // EPIPE before it can reach the modem.
    // @ref LLP 0157#17-cellular-data — the native data plane includes both the
    // modem-side QMI format and the AP-side IPA pipe contract.
    if (configure_ipa_pipes(fd) != 0) {
        close(fd);
        return -1;
    }
    if (create_rmnet_interface(CELLULAR_DATA_INTERFACE, 3) != 0 &&
            errno != EEXIST) {
        printf("cellular_link phase=create-rmnet result=failed errno=%d\n",
            errno);
        close(fd);
        return -1;
    }
    if (create_rmnet_interface(CELLULAR_IMS_INTERFACE, 2) != 0 &&
            errno != EEXIST) {
        printf("cellular_link phase=create-ims-rmnet result=failed errno=%d\n",
            errno);
        close(fd);
        return -1;
    }
    if (set_interface_up(fd, CELLULAR_BASE_INTERFACE) != 0) result = -1;
    if (result == 0 && set_interface_up(fd, CELLULAR_DATA_INTERFACE) != 0)
        result = -1;
    if (result == 0 && set_interface_up(fd, CELLULAR_IMS_INTERFACE) != 0)
        result = -1;
    if (result != 0)
        printf("cellular_link phase=prepare result=failed errno=%d\n", errno);
    else
        printf("cellular_link phase=prepare result=ok base=%s data_interface=%s ims_interface=%s\n",
            CELLULAR_BASE_INTERFACE, CELLULAR_DATA_INTERFACE,
            CELLULAR_IMS_INTERFACE);
    close(fd);
    return result;
}

static int configure_cellular_link(void) {
    struct ifreq request;
    int fd;
    int result = 0;

    if ((wds_ipv4.present & 0x27U) != 0x27U) {
        printf("cellular_link result=missing-settings present=0x%x\n",
            wds_ipv4.present);
        errno = EPROTO;
        return -1;
    }
    fd = socket(AF_INET, SOCK_DGRAM | SOCK_CLOEXEC, 0);
    if (fd < 0) return -1;
    // The Q6 uplink filter that associates mux 3 with this WDS bearer arrives
    // as part of data-call establishment. Register the mux only after WDS has
    // returned its live settings; registering it during pipe preparation can
    // leave the channel cached without an uplink filter.
    // @ref LLP 0157#17-cellular-data — bind the native rmnet mux at the Q6
    // bearer-readiness boundary, after preparing the underlying IPA pipes.
    if (register_ipa_mux(fd, EXPOSE_QMI_INTERNET_WDS_MUX,
            CELLULAR_DATA_INTERFACE) != 0)
        result = -1;
    if (set_interface_up(fd, CELLULAR_BASE_INTERFACE) != 0) result = -1;
    if (result == 0 && set_interface_up(fd, CELLULAR_DATA_INTERFACE) != 0)
        result = -1;
    if (result == 0 && set_interface_ipv4(fd, CELLULAR_DATA_INTERFACE,
            SIOCSIFADDR, wds_ipv4.address) != 0) result = -1;
    if (result == 0 && set_interface_ipv4(fd, CELLULAR_DATA_INTERFACE,
            SIOCSIFNETMASK, wds_ipv4.netmask) != 0) result = -1;
    if (result == 0 && wds_ipv4.mtu != 0) {
        memset(&request, 0, sizeof(request));
        snprintf(request.ifr_name, sizeof(request.ifr_name), "%s",
            CELLULAR_DATA_INTERFACE);
        request.ifr_mtu = (int)wds_ipv4.mtu;
        if (ioctl(fd, SIOCSIFMTU, &request) != 0) result = -1;
    }
    if (result == 0 && add_default_route(fd, CELLULAR_DATA_INTERFACE,
            wds_ipv4.gateway) != 0 && errno != EEXIST) result = -1;
    if (result != 0)
        printf("cellular_link phase=configure result=failed errno=%d\n", errno);
    else
        printf("cellular_link result=ok base=%s interface=%s mux=%u mtu=%u\n",
            CELLULAR_BASE_INTERFACE, CELLULAR_DATA_INTERFACE,
            EXPOSE_QMI_INTERNET_WDS_MUX, wds_ipv4.mtu);
    close(fd);
    return result;
}

#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
static int configure_ims_link(void) {
    struct ifreq request;
    int fd;
    int result = 0;

    if ((wds_ipv6.present & (1U << 0)) == 0) {
        printf("ims_link result=missing-address present=0x%x\n",
            wds_ipv6.present);
        errno = EPROTO;
        return -1;
    }
    fd = socket(AF_INET, SOCK_DGRAM | SOCK_CLOEXEC, 0);
    if (fd < 0) return -1;
    // The dedicated IMS bearer has a distinct mux-2 AP interface on stock.
    // Materialize it only from the live WDS IPv6 lease so the modem's DFS
    // socket/filter handshake refers to a real native data path.
    // @ref LLP 0157#17b-phone-call — the native IMS PDN includes its AP-side
    // rmnet mux and leased address; bearer-connect status alone is not proof.
    if (register_ipa_mux(fd, 2, CELLULAR_IMS_INTERFACE) != 0) result = -1;
    if (set_interface_up(fd, CELLULAR_BASE_INTERFACE) != 0) result = -1;
    if (result == 0 && set_interface_up(fd, CELLULAR_IMS_INTERFACE) != 0)
        result = -1;
    if (result == 0 && wds_ipv6.mtu != 0) {
        memset(&request, 0, sizeof(request));
        snprintf(request.ifr_name, sizeof(request.ifr_name), "%s",
            CELLULAR_IMS_INTERFACE);
        request.ifr_mtu = (int)wds_ipv6.mtu;
        if (ioctl(fd, SIOCSIFMTU, &request) != 0) result = -1;
    }
    close(fd);
    if (result == 0 && set_interface_ipv6(CELLULAR_IMS_INTERFACE,
            &wds_ipv6.address, wds_ipv6.prefix_length) != 0 &&
            errno != EEXIST)
        result = -1;
    if (result != 0)
        printf("ims_link phase=configure result=failed errno=%d present=0x%x\n",
            errno, wds_ipv6.present);
    else
        printf("ims_link result=ok base=%s interface=%s mux=2 prefix=%u mtu=%u\n",
            CELLULAR_BASE_INTERFACE, CELLULAR_IMS_INTERFACE,
            wds_ipv6.prefix_length, wds_ipv6.mtu);
    return result;
}
#endif

static int cellular_random_bytes(void *output, size_t length) {
    uint8_t *bytes = output;
    size_t offset = 0;
    int fd;

    if (output == NULL || length == 0u) {
        errno = EINVAL;
        return -1;
    }
    fd = open("/dev/urandom", O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) return -1;
    while (offset < length) {
        ssize_t count = read(fd, bytes + offset, length - offset);

        if (count < 0) {
            if (errno == EINTR) continue;
            close(fd);
            return -1;
        }
        if (count == 0) {
            close(fd);
            errno = EIO;
            return -1;
        }
        offset += (size_t)count;
    }
    return close(fd);
}

static int cellular_dns_lookup(uint32_t *resolved) {
    static const char hostname[] = "postman-echo.com";
    uint8_t query[256];
    uint8_t response[1024];
    struct sockaddr_in server;
    struct sockaddr_in source;
    struct sockaddr_in local;
    socklen_t source_length = sizeof(source);
    socklen_t local_length = sizeof(local);
    struct pollfd ready;
    size_t query_length = 12;
    size_t label_start = 0;
    int fd;
    ssize_t count;
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    unsigned int proof_ifindex;
#endif

    if ((wds_ipv4.present & (1U << 3)) == 0) {
        errno = EPROTO;
        return -1;
    }
    memset(query, 0, sizeof(query));
    do {
        if (cellular_random_bytes(query, 2u) != 0) return -1;
    } while (query[0] == 0u && query[1] == 0u);
    query[2] = 0x01;
    query[5] = 0x01;
    for (size_t index = 0; index <= strlen(hostname); index++) {
        if (hostname[index] != '.' && hostname[index] != '\0') continue;
        if (index == label_start || index - label_start > 63 ||
                query_length + 1 + index - label_start + 4 >= sizeof(query)) {
            errno = EINVAL;
            return -1;
        }
        query[query_length++] = (uint8_t)(index - label_start);
        memcpy(query + query_length, hostname + label_start,
            index - label_start);
        query_length += index - label_start;
        label_start = index + 1;
    }
    query[query_length++] = 0;
    query[query_length++] = 0;
    query[query_length++] = 1;
    query[query_length++] = 0;
    query[query_length++] = 1;
    fd = socket(AF_INET, SOCK_DGRAM | SOCK_CLOEXEC, 0);
    if (fd < 0) return -1;
    if (setsockopt(fd, SOL_SOCKET, SO_BINDTODEVICE, CELLULAR_DATA_INTERFACE,
            sizeof(CELLULAR_DATA_INTERFACE)) != 0) goto failed;
    memset(&local, 0, sizeof(local));
    local.sin_family = AF_INET;
    local.sin_addr.s_addr = htonl(wds_ipv4.address);
    if (bind(fd, (struct sockaddr *)&local, sizeof(local)) != 0 ||
            getsockname(fd, (struct sockaddr *)&local, &local_length) != 0 ||
            local_length < sizeof(local) || local.sin_family != AF_INET ||
            ntohl(local.sin_addr.s_addr) != wds_ipv4.address ||
            local.sin_port == 0u)
        goto failed;
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    proof_ifindex = if_nametoindex(CELLULAR_DATA_INTERFACE);
    if (proof_ifindex == 0u || cellular_effective_route(
            wds_ipv4.dns_primary, proof_ifindex, IPPROTO_UDP,
            ntohs(local.sin_port), 53u, "dns-before") != 0)
        goto failed;
#endif
    memset(&server, 0, sizeof(server));
    server.sin_family = AF_INET;
    server.sin_port = htons(53);
    server.sin_addr.s_addr = htonl(wds_ipv4.dns_primary);
    if (sendto(fd, query, query_length, 0, (struct sockaddr *)&server,
            sizeof(server)) != (ssize_t)query_length) goto failed;
    ready.fd = fd;
    ready.events = POLLIN;
    ready.revents = 0;
    if (poll(&ready, 1, 10000) != 1 || (ready.revents & POLLIN) == 0) {
        errno = ETIMEDOUT;
        goto failed;
    }
    memset(&source, 0, sizeof(source));
    count = recvfrom(fd, response, sizeof(response), MSG_TRUNC,
        (struct sockaddr *)&source, &source_length);
    if (count < 12 || (size_t)count > sizeof(response) ||
            getsockname(fd, (struct sockaddr *)&local, &local_length) != 0) {
        errno = EPROTO;
        goto failed;
    }
    close(fd);
    if (source_length < sizeof(source) || source.sin_family != AF_INET ||
            source.sin_port != server.sin_port ||
            source.sin_addr.s_addr != server.sin_addr.s_addr ||
            local_length < sizeof(local) || local.sin_family != AF_INET ||
            ntohl(local.sin_addr.s_addr) != wds_ipv4.address ||
            expose_rung17b_dns_parse_a_response(query, query_length,
                response, (size_t)count, resolved) != 0) {
        errno = EPROTO;
        return -1;
    }
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    if (cellular_effective_route(wds_ipv4.dns_primary, proof_ifindex,
            IPPROTO_UDP, ntohs(local.sin_port), 53u, "dns-after") != 0)
        return -1;
#endif
    print_ipv4("resolved_postman_echo", *resolved);
    return 0;

failed:
    {
        int saved = errno;
        close(fd);
        errno = saved;
        return -1;
    }
}

static int cellular_random_nonce(char output[65]);

static int cellular_send_all(int fd, const void *data, size_t length) {
    const uint8_t *bytes = data;
    size_t sent = 0;

    while (sent < length) {
        ssize_t count = send(fd, bytes + sent, length - sent, 0);

        if (count < 0) {
            if (errno == EINTR) continue;
            return -1;
        }
        if (count == 0) {
            errno = EIO;
            return -1;
        }
        sent += (size_t)count;
    }
    return 0;
}

static int cellular_http_probe_phase(const char *phase) {
    char request[1024];
    char nonce[65];
    uint8_t response[4097];
    struct sockaddr_in peer;
    struct sockaddr_in actual_peer;
    struct sockaddr_in local;
    char bound_device[IFNAMSIZ];
    struct timeval timeout = { .tv_sec = 12 };
    socklen_t local_length = sizeof(local);
    socklen_t peer_length = sizeof(actual_peer);
    socklen_t bound_device_length = sizeof(bound_device);
    uint32_t resolved;
    size_t body_offset = 0;
    size_t body_length = 0;
    size_t used = 0;
    size_t phase_index;
    int request_length;
    int response_complete = 0;
    int fd;
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    unsigned int proof_ifindex;
#endif

    if (phase == NULL || *phase == '\0' || strlen(phase) > 48u)
        return -1;
    for (phase_index = 0; phase[phase_index] != '\0'; phase_index++)
        if ((phase[phase_index] < 'a' || phase[phase_index] > 'z') &&
                (phase[phase_index] < '0' || phase[phase_index] > '9') &&
                phase[phase_index] != '-') {
            errno = EINVAL;
            return -1;
        }
    if (cellular_random_nonce(nonce) != 0) return -1;
    request_length = snprintf(request, sizeof(request),
        "GET /get?expose_rung17_phase=%s&expose_rung17_nonce=%s HTTP/1.0\r\n"
        "Host: postman-echo.com\r\n"
        "Connection: close\r\n"
        "User-Agent: expose-rung17b-data/1\r\n\r\n",
        phase, nonce);
    if (request_length < 0 || (size_t)request_length >= sizeof(request)) {
        errno = ENOSPC;
        return -1;
    }
    if (cellular_dns_lookup(&resolved) != 0) {
        printf("cellular_network phase=%s step=dns result=failed errno=%d\n",
            phase, errno);
        return -1;
    }
    fd = socket(AF_INET, SOCK_STREAM | SOCK_CLOEXEC, 0);
    if (fd < 0) return -1;
    if (setsockopt(fd, SOL_SOCKET, SO_BINDTODEVICE, CELLULAR_DATA_INTERFACE,
            sizeof(CELLULAR_DATA_INTERFACE)) != 0 ||
            setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &timeout,
                sizeof(timeout)) != 0 ||
            setsockopt(fd, SOL_SOCKET, SO_SNDTIMEO, &timeout,
                sizeof(timeout)) != 0) goto failed;
    memset(&local, 0, sizeof(local));
    local.sin_family = AF_INET;
    local.sin_addr.s_addr = htonl(wds_ipv4.address);
    if (bind(fd, (struct sockaddr *)&local, sizeof(local)) != 0 ||
            getsockname(fd, (struct sockaddr *)&local, &local_length) != 0 ||
            local_length < sizeof(local) || local.sin_family != AF_INET ||
            ntohl(local.sin_addr.s_addr) != wds_ipv4.address ||
            local.sin_port == 0u)
        goto failed;
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    proof_ifindex = if_nametoindex(CELLULAR_DATA_INTERFACE);
    if (proof_ifindex == 0u || cellular_effective_route(resolved,
            proof_ifindex, IPPROTO_TCP, ntohs(local.sin_port), 80u,
            "http-before") != 0)
        goto failed;
#endif
    memset(&peer, 0, sizeof(peer));
    peer.sin_family = AF_INET;
    peer.sin_port = htons(80);
    peer.sin_addr.s_addr = htonl(resolved);
    if (connect(fd, (struct sockaddr *)&peer, sizeof(peer)) != 0 ||
            cellular_send_all(fd, request, (size_t)request_length) != 0)
        goto failed;
    while (used < sizeof(response) - 1) {
        ssize_t count = recv(fd, response + used, sizeof(response) - 1 - used,
            0);
        if (count < 0) {
            if (errno == EINTR) continue;
            goto failed;
        }
        if (count == 0) {
            response_complete = 1;
            break;
        }
        used += (size_t)count;
    }
    response[used] = '\0';
    memset(&actual_peer, 0, sizeof(actual_peer));
    memset(bound_device, 0, sizeof(bound_device));
    if (getsockname(fd, (struct sockaddr *)&local, &local_length) != 0 ||
            getpeername(fd, (struct sockaddr *)&actual_peer,
                &peer_length) != 0 ||
            getsockopt(fd, SOL_SOCKET, SO_BINDTODEVICE, bound_device,
                &bound_device_length) != 0 ||
            bound_device_length == 0u ||
            strcmp(bound_device, CELLULAR_DATA_INTERFACE) != 0 ||
            ntohl(local.sin_addr.s_addr) != wds_ipv4.address ||
            actual_peer.sin_family != AF_INET ||
            actual_peer.sin_port != htons(80) ||
            actual_peer.sin_addr.s_addr != htonl(resolved) ||
            !response_complete || expose_rung17b_http_parse_response(response,
                used, &body_offset, &body_length) != 0 ||
            body_length == 0u ||
            expose_rung17b_json_exact_args(response + body_offset,
                body_length, phase, nonce) != 0) {
        errno = EPROTO;
        goto failed;
    }
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    if (cellular_effective_route(resolved, proof_ifindex,
            IPPROTO_TCP, ntohs(local.sin_port), 80u, "http-after") != 0)
        goto failed;
#endif
    close(fd);
    printf("cellular_network phase=%s result=ok interface=%s local=", phase,
        CELLULAR_DATA_INTERFACE);
    print_ipv4("socket", ntohl(local.sin_addr.s_addr));
    printf("cellular_http phase=%s status=200 response_bytes=%zu endpoint=postman-echo.com:80 validation=exact-fresh-nonce nonce_bytes=64\n",
        phase, used);
    return 0;

failed:
    {
        int saved = errno;
        close(fd);
        errno = saved;
        printf("cellular_network phase=%s step=http result=failed errno=%d\n",
            phase, errno);
        return -1;
    }
}

static int cellular_http_probe(void) {
    return cellular_http_probe_phase("rung17-initial");
}

#ifndef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
static int cellular_ipv4_text(uint32_t address, char output[INET_ADDRSTRLEN]) {
    struct in_addr in = { .s_addr = htonl(address) };

    return inet_ntop(AF_INET, &in, output, INET_ADDRSTRLEN) != NULL ? 0 : -1;
}
#endif

static int cellular_random_nonce(char output[65]) {
    uint8_t random[32];
    static const char hex[] = "0123456789abcdef";
    size_t offset = 0;

    if (cellular_random_bytes(random, sizeof(random)) != 0) return -1;
    for (offset = 0; offset < sizeof(random); offset++) {
        output[offset * 2] = hex[random[offset] >> 4];
        output[offset * 2 + 1] = hex[random[offset] & 0x0fU];
    }
    output[64] = '\0';
    return 0;
}

#ifndef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
static int publish_cellular_network(void) {
    char address[INET_ADDRSTRLEN];
    char gateway[INET_ADDRSTRLEN];
    char netmask[INET_ADDRSTRLEN];
    char dns_primary[INET_ADDRSTRLEN];
    char dns_secondary[INET_ADDRSTRLEN];
    char server[INET_ADDRSTRLEN];
    char nonce[65];
    char document[1024];
    uint32_t resolved;
    size_t offset = 0;
    int length;
    int fd;

    if ((wds_ipv4.present & 0x3fU) != 0x3fU ||
            cellular_dns_lookup(&resolved) != 0 ||
            cellular_ipv4_text(wds_ipv4.address, address) != 0 ||
            cellular_ipv4_text(wds_ipv4.gateway, gateway) != 0 ||
            cellular_ipv4_text(wds_ipv4.netmask, netmask) != 0 ||
            cellular_ipv4_text(wds_ipv4.dns_primary, dns_primary) != 0 ||
            cellular_ipv4_text(wds_ipv4.dns_secondary, dns_secondary) != 0 ||
            cellular_ipv4_text(resolved, server) != 0 ||
            cellular_random_nonce(nonce) != 0) {
        printf("cellular_network_publish result=failed errno=%d present=0x%x\n",
            errno, wds_ipv4.present);
        return -1;
    }
    length = snprintf(document, sizeof(document),
        "version=1\n"
        "interface=%s\n"
        "transport=cellular\n"
        "operator=Verizon\n"
        "plmn=311480\n"
        "apn=VZWINTERNET\n"
        "server_ipv4=%s\n"
        "server_port=80\n"
        "run_nonce=%s\n"
        "local_ipv4=%s\n"
        "gateway_ipv4=%s\n"
        "netmask_ipv4=%s\n"
        "dns_primary_ipv4=%s\n"
        "dns_secondary_ipv4=%s\n"
        "mtu=%u\n",
        CELLULAR_DATA_INTERFACE, server, nonce, address, gateway, netmask,
        dns_primary, dns_secondary, wds_ipv4.mtu);
    if (length < 0 || (size_t)length >= sizeof(document)) {
        errno = ENOSPC;
        return -1;
    }
    (void)unlink(CELLULAR_NETWORK_PATH);
    fd = open(CELLULAR_NETWORK_PATH,
        O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, 0644);
    if (fd < 0) return -1;
    while (offset < (size_t)length) {
        ssize_t count = write(fd, document + offset, (size_t)length - offset);
        if (count < 0) {
            if (errno == EINTR) continue;
            goto failed;
        }
        if (count == 0) {
            errno = EIO;
            goto failed;
        }
        offset += (size_t)count;
    }
    if (fsync(fd) != 0) goto failed;
    if (close(fd) != 0) goto failed_closed;
    printf("cellular_network_publish result=ok interface=%s operator=Verizon plmn=311480 apn=VZWINTERNET local=%s gateway=%s server=%s:80 mtu=%u nonce=retained-only\n",
        CELLULAR_DATA_INTERFACE, address, gateway, server, wds_ipv4.mtu);
    return 0;

failed:
    {
        int saved = errno;
        close(fd);
        errno = saved;
    }
failed_closed:
    (void)unlink(CELLULAR_NETWORK_PATH);
    return -1;
}

static int wait_cellular_ui_proof(void) {
    unsigned int seconds;

    for (seconds = 0; seconds < 150; seconds++) {
        if (access(CELLULAR_UI_PROOF_PATH, R_OK) == 0) {
            printf("cellular_ui_proof result=observed seconds=%u path=%s\n",
                seconds, CELLULAR_UI_PROOF_PATH);
            sleep(5);
            return 0;
        }
        sleep(1);
    }
    errno = ETIMEDOUT;
    printf("cellular_ui_proof result=timeout seconds=150 path=%s\n",
        CELLULAR_UI_PROOF_PATH);
    return -1;
}
#endif

static int run_wds(void) {
    struct qmi_client client;
    struct expose_qmi_wds_statistics statistics_before;
    struct expose_qmi_wds_statistics statistics_after;
    uint8_t request[64];
    uint8_t response[4096];
    size_t request_length = 0;
    size_t response_length = 0;
    uint16_t error = 0xffff;
    uint32_t packet_data_handle = 0;
    unsigned int status = 0;
    int connected_status_verified = 0;
    int link_result = 1;
    int statistics_before_result = 1;
    int statistics_after_result = 1;
    int result = -1;

    // Stock installs two identical bearer-rule sets immediately before the
    // mux-3 WDS client binds its endpoint. Retain the service-49 client across
    // both transactions so the modem sees the same owner and chronology.
    // @ref LLP 0157#17-cellular-data — the native WDS bearer depends on its
    // preceding Q6 IPA filter rules, not just AP-side rmnet configuration.
    if (run_ipa_filter_request("bearer-0",
            stock_ipa_bearer_filter_hex) != 0 ||
            run_ipa_filter_request("bearer-1",
                stock_ipa_bearer_filter_hex) != 0)
        return 1;
    if (client_open(&client, 1) != 0) {
        printf("wds_result lookup_failed errno=%d\n", errno);
        return -1;
    }
    request_length = 0;
    {
        uint8_t endpoint[8];
        uint8_t mux_id = EXPOSE_QMI_INTERNET_WDS_MUX;
        put_le32(endpoint, 4);
        put_le32(endpoint + 4, 1);
        append_tlv(request, sizeof(request), &request_length, 0x10,
            endpoint, sizeof(endpoint));
        append_tlv(request, sizeof(request), &request_length, 0x11,
            &mux_id, sizeof(mux_id));
    }
    if (qmi_request(&client, 0x00a2, request, request_length, response,
            sizeof(response), &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0) {
        printf("wds_bind_mux endpoint=4:1 mux=%u status=%d qmi_error=%u errno=%d\n",
            EXPOSE_QMI_INTERNET_WDS_MUX, result, error, errno);
        close(client.fd);
        return 1;
    }
    printf("wds_bind_mux endpoint=4:1 mux=%u status=0 qmi_error=0 bytes=%zu\n",
        EXPOSE_QMI_INTERNET_WDS_MUX, response_length);
    request_length = 0;
    {
        uint8_t subscription[4];
        put_le32(subscription, EXPOSE_QMI_INTERNET_WDS_BINDING);
        append_tlv(request, sizeof(request), &request_length, 0x01,
            subscription, sizeof(subscription));
    }
    if (qmi_request(&client, 0x00af, request, request_length, response,
            sizeof(response), &response_length) == 0) {
        result = response_result(response, response_length, &error);
        printf("wds_bind_subscription binding=%u status=%d qmi_error=%u bytes=%zu\n",
            EXPOSE_QMI_INTERNET_WDS_BINDING, result, error, response_length);
        print_hex("wds_bind_subscription_response", response,
            response_length);
    }
    // Stock's mux-3 IPv4 call client fixes its client address family before
    // starting the bearer, queries the resulting data-call capability, and
    // then repeats the subscription-2 bind. A Start Network family TLV alone
    // can still grant a lease while leaving IPA packets unattributed to this
    // WDS bearer.
    // @ref LLP 0157#17-cellular-data — reproduce the serial-pinned stock WDS
    // mux-3 IPv4 pre-start prefix, including the second subscription bind.
    request_length = 0;
    {
        uint8_t family = EXPOSE_QMI_INTERNET_WDS_FAMILY;
        append_tlv(request, sizeof(request), &request_length, 0x01, &family,
            sizeof(family));
    }
    if (qmi_request(&client, 0x004d, request, request_length, response,
            sizeof(response), &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0) {
        printf("wds_set_family family=ipv4 status=%d qmi_error=%u errno=%d\n",
            result, error, errno);
        close(client.fd);
        return 1;
    }
    printf("wds_set_family family=ipv4 status=0 qmi_error=0 bytes=%zu\n",
        response_length);
    if (qmi_request(&client, 0x00b0, NULL, 0, response, sizeof(response),
            &response_length) == 0) {
        result = response_result(response, response_length, &error);
        printf("wds_call_capability status=%d qmi_error=%u bytes=%zu\n",
            result, error, response_length);
        print_hex("wds_call_capability_response", response, response_length);
    }
    request_length = 0;
    {
        uint8_t subscription[4];
        put_le32(subscription, EXPOSE_QMI_INTERNET_WDS_BINDING);
        append_tlv(request, sizeof(request), &request_length, 0x01,
            subscription, sizeof(subscription));
    }
    if (qmi_request(&client, 0x00af, request, request_length, response,
            sizeof(response), &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0) {
        printf("wds_rebind_subscription binding=%u status=%d qmi_error=%u errno=%d\n",
            EXPOSE_QMI_INTERNET_WDS_BINDING, result, error, errno);
        close(client.fd);
        return 1;
    }
    printf("wds_rebind_subscription binding=%u status=0 qmi_error=0 bytes=%zu\n",
        EXPOSE_QMI_INTERNET_WDS_BINDING, response_length);
    if (qmi_request(&client, 0x0022, NULL, 0, response, sizeof(response),
            &response_length) == 0 &&
            response_result(response, response_length, &error) == 0 &&
            parse_wds_status(response, response_length, &status) == 0)
        printf("wds_status phase=before status=%u\n", status);

    request_length = 0;
    {
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
        uint8_t profile;

        if (runtime_wds_profiles.ready != 1u) {
            puts("wds_start result=profile-resolution-missing role=internet");
            close(client.fd);
            return 1;
        }
        profile = runtime_wds_profiles.internet;
#else
        uint8_t profile = EXPOSE_QMI_INTERNET_WDS_PROFILE;
#endif
        uint8_t family = EXPOSE_QMI_INTERNET_WDS_FAMILY;
        const char apn[] = EXPOSE_QMI_INTERNET_WDS_APN;
        append_tlv(request, sizeof(request), &request_length, 0x31,
            &profile, sizeof(profile));
        append_tlv(request, sizeof(request), &request_length, 0x19,
            &family, sizeof(family));
        append_tlv(request, sizeof(request), &request_length, 0x14,
            apn, sizeof(apn) - 1);
    }
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    /* Arm before Start Network is transmitted so an interleaved status
     * indication cannot disappear while the response handle is in flight. */
    if (prepare_wds_continuity(&client) != 0) {
        printf("wds_continuity result=prepare-failed errno=%d\n", errno);
        close(client.fd);
        return 1;
    }
#endif
    result = qmi_request_wds_continuity(&client, 0x0020, request,
        request_length, response, sizeof(response), &response_length);
    if (result != 0) {
        printf("wds_start transport_failed errno=%d\n", errno);
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
        clear_wds_continuity();
#endif
        close(client.fd);
        return -1;
    }
    result = response_result(response, response_length, &error);
    printf("wds_start status=%d qmi_error=%u bytes=%zu\n", result, error,
        response_length);
    print_hex("wds_start_response", response, response_length);
    if (result != 0 || expose_qmi_wds_parse_start_network_response(response,
            response_length, &packet_data_handle) != 0) {
        if (result == 0) result = -1;
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
        clear_wds_continuity();
#endif
        close(client.fd);
        return result;
    }
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    if (bind_wds_continuity_handle(&client, packet_data_handle) != 0) {
        printf("wds_continuity result=handle-bind-failed errno=%d\n", errno);
        clear_wds_continuity();
        close(client.fd);
        return 1;
    }
#endif
    printf("wds_start_handle present=1 nonzero=%d\n",
        packet_data_handle != 0u);

    sleep(2);
    if (qmi_request_wds_continuity(&client, 0x0022, NULL, 0, response,
            sizeof(response), &response_length) == 0 &&
            response_result(response, response_length, &error) == 0 &&
            parse_wds_status(response, response_length, &status) == 0) {
        printf("wds_status phase=after status=%u\n", status);
        connected_status_verified =
            status == EXPOSE_QMI_WDS_CONNECTION_STATUS_CONNECTED;
    }
    if (!connected_status_verified
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
            || retained_wds_guard.wire.failed
#endif
            ) {
        puts("wds_status phase=after result=not_strictly_connected");
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
        clear_wds_continuity();
#endif
        close(client.fd);
        return 1;
    }
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    puts("wds_continuity result=armed status=connected reconfiguration=0");
#endif

    request_length = 0;
    if (expose_qmi_wds_build_current_settings_request(request,
            sizeof(request), &request_length) != 0) {
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
        clear_wds_continuity();
#endif
        close(client.fd);
        return 1;
    }
    if (qmi_request_wds_continuity(&client, 0x002d, request, request_length,
            response, sizeof(response), &response_length) == 0) {
        result = response_result(response, response_length, &error);
        printf("wds_settings status=%d qmi_error=%u bytes=%zu\n", result,
            error, response_length);
        if (result == 0 &&
                parse_wds_settings(response, response_length) == 0) {
            statistics_before_result = query_wds_statistics(&client,
                "before-network-probe", &statistics_before);
            link_result = configure_cellular_link();
            if (link_result == 0) {
                print_netdev_statistics("before-network-probe");
                link_result = cellular_http_probe();
                print_netdev_statistics("after-network-probe");
            }
            statistics_after_result = query_wds_statistics(&client,
                "after-network-probe", &statistics_after);
            if (statistics_before_result != 0 ||
                    statistics_after_result != 0 ||
                    !expose_qmi_wds_statistics_increased(&statistics_before,
                        &statistics_after)) {
                puts("wds_initial_data result=counter_proof_failed");
                link_result = 1;
            }
        }
    }
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    if (retained_wds_guard.wire.failed) {
        puts("wds_continuity result=failed_during_initial_data");
        link_result = 1;
    }
#endif
    // Keep the owning WDS client alive while NAS attachment is observed. QMI
    // tears down a data call when its owning client disappears, so closing it
    // here would erase the attach context this probe is testing.
    // @ref LLP 0157#17-cellular-data — retain the native cellular bearer owner
    // through registration and visible-data proof.
    retained_wds_client = client;
    retained_wds_packet_data_handle = packet_data_handle;
    printf("wds_client retained_fd=%d transaction=%u packet_data_handle_present=%d\n",
        retained_wds_client.fd, retained_wds_client.transaction,
        retained_wds_packet_data_handle != 0u);
    return link_result;
}

#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
static int prove_general_data_phase(const char *phase, int call_id_present,
        uint8_t call_id) {
    static const char *const expected_phases[] = {
        "before-outgoing", "during-outgoing", "after-outgoing",
        "before-incoming", "during-incoming", "after-incoming",
    };
    static const int expected_call_presence[] = { 0, 1, 0, 0, 1, 0 };
    static struct expose_qmi_wds_statistics previous_wds_after;
    static struct expose_cellular_netdev_statistics previous_netdev_after;
    static struct expose_qmi_wds_ipv4_settings pinned_lease;
    static unsigned int pinned_ifindex;
    static size_t next_phase;
    static int previous_valid;
    struct expose_qmi_wds_statistics wds_before;
    struct expose_qmi_wds_statistics wds_after;
    struct expose_qmi_wds_ipv4_settings lease_before;
    struct expose_qmi_wds_ipv4_settings lease_after;
    struct expose_cellular_netdev_statistics netdev_before;
    struct expose_cellular_netdev_statistics netdev_after;
    int result = 0;
    unsigned int current_ifindex;

#ifdef EXPOSE_RUNG17B_TMOBILE_STAGE1_SKIP_GENERAL_DATA
    (void)call_id_present;
    (void)call_id;
    printf("rung17b_general_data phase=%s result=skipped-tmobile-stage1 reason=ipv4-clat-deferred\n",
        phase != NULL ? phase : "invalid");
    return 0;
#endif
    if (phase == NULL || retained_wds_client.fd < 0) {
        printf("rung17b_general_data phase=%s result=owner_absent\n",
            phase != NULL ? phase : "invalid");
        return 1;
    }
    if (next_phase >= sizeof(expected_phases) / sizeof(expected_phases[0]) ||
            strcmp(phase, expected_phases[next_phase]) != 0) {
        printf("rung17b_general_data phase=%s result=unexpected_phase expected=%s index=%zu\n",
            phase, next_phase < sizeof(expected_phases) /
                sizeof(expected_phases[0]) ? expected_phases[next_phase] :
                "none", next_phase);
        return 1;
    }
    if (call_id_present != expected_call_presence[next_phase] ||
            (call_id_present && call_id == 0u)) {
        printf("rung17b_general_data phase=%s result=call_presence_mismatch expected=%d observed=%d\n",
            phase, expected_call_presence[next_phase], call_id_present);
        return 1;
    }
    if (!retained_wds_guard.armed || retained_wds_guard.wire.failed ||
            retained_wds_guard.owner_fd != retained_wds_client.fd ||
            retained_wds_packet_data_handle == 0u ||
            retained_wds_guard.packet_data_handle !=
                retained_wds_packet_data_handle) {
        printf("rung17b_general_data phase=%s result=continuity_guard_invalid armed=%d failed=%d handle_match=%d\n",
            phase, retained_wds_guard.armed,
            retained_wds_guard.wire.failed,
            retained_wds_guard.packet_data_handle != 0u &&
                retained_wds_guard.packet_data_handle ==
                    retained_wds_packet_data_handle);
        return 1;
    }
    current_ifindex = if_nametoindex(CELLULAR_DATA_INTERFACE);
    if (current_ifindex == 0u || (wds_ipv4.present & 0x2fu) != 0x2fu) {
        printf("rung17b_general_data phase=%s result=lease_or_ifindex_absent present=0x%x ifindex=%u\n",
            phase, wds_ipv4.present, current_ifindex);
        return 1;
    }
    if (query_wds_ipv4_settings(&retained_wds_client, phase,
            &lease_before) != 0)
        return 1;
    if (lease_before.address != wds_ipv4.address ||
            lease_before.gateway != wds_ipv4.gateway ||
            lease_before.netmask != wds_ipv4.netmask ||
            lease_before.dns_primary != wds_ipv4.dns_primary ||
            lease_before.mtu != wds_ipv4.mtu ||
            lease_before.dns_secondary_present !=
                ((wds_ipv4.present & (1u << 4)) != 0u) ||
            (lease_before.dns_secondary_present &&
                lease_before.dns_secondary != wds_ipv4.dns_secondary)) {
        printf("rung17b_general_data phase=%s result=initial_lease_changed\n",
            phase);
        return 1;
    }
    if (next_phase == 0u) {
        pinned_ifindex = current_ifindex;
        pinned_lease = lease_before;
    } else if (current_ifindex != pinned_ifindex ||
            !wds_ipv4_settings_equal(&lease_before, &pinned_lease)) {
        printf("rung17b_general_data phase=%s result=lease_identity_changed ifindex=%u pinned_ifindex=%u\n",
            phase, current_ifindex, pinned_ifindex);
        return 1;
    }
    printf("rung17b_general_data phase=%s result=begin call_id_present=%d call_id=%u\n",
        phase, call_id_present, call_id_present ? call_id : 0u);
    if (query_wds_connected(&retained_wds_client, phase) != 0 ||
            query_wds_statistics(&retained_wds_client, phase,
                &wds_before) != 0 ||
            read_cellular_netdev_statistics(CELLULAR_DATA_INTERFACE,
                &netdev_before) != 0 ||
            cellular_interface_matches_lease(pinned_ifindex) != 0 ||
            cellular_route_is_exclusive() != 0 ||
            cellular_http_probe_phase(phase) != 0 ||
            cellular_interface_matches_lease(pinned_ifindex) != 0 ||
            cellular_route_is_exclusive() != 0 ||
            query_wds_statistics(&retained_wds_client, phase,
                &wds_after) != 0 ||
            query_wds_ipv4_settings(&retained_wds_client, phase,
                &lease_after) != 0 ||
            !wds_ipv4_settings_equal(&lease_after, &pinned_lease) ||
            read_cellular_netdev_statistics(CELLULAR_DATA_INTERFACE,
                &netdev_after) != 0 ||
            query_wds_connected(&retained_wds_client, phase) != 0)
        result = 1;
    if (retained_wds_guard.wire.failed) result = 1;
    if (result == 0 && previous_valid &&
            (wds_before.tx_packets < previous_wds_after.tx_packets ||
             wds_before.rx_packets < previous_wds_after.rx_packets ||
             wds_before.tx_bytes < previous_wds_after.tx_bytes ||
             wds_before.rx_bytes < previous_wds_after.rx_bytes ||
             netdev_before.tx_packets < previous_netdev_after.tx_packets ||
             netdev_before.rx_packets < previous_netdev_after.rx_packets ||
             netdev_before.tx_bytes < previous_netdev_after.tx_bytes ||
             netdev_before.rx_bytes < previous_netdev_after.rx_bytes)) {
        printf("rung17b_general_data phase=%s result=cross_phase_counter_reset\n",
            phase);
        result = 1;
    }
    if (result == 0 &&
            !expose_qmi_wds_statistics_increased(&wds_before, &wds_after)) {
        printf("rung17b_general_data phase=%s result=wds_counters_not_increased\n",
            phase);
        result = 1;
    }
    if (result == 0 &&
            !cellular_netdev_statistics_increased(&netdev_before,
                &netdev_after)) {
        printf("rung17b_general_data phase=%s result=netdev_counters_not_increased\n",
            phase);
        result = 1;
    }
    printf("rung17b_general_data phase=%s result=%s call_id_present=%d call_id=%u wds_continuity_indications=%u wds_bearer_id_present=%d wds_delta_tx_packets=%llu wds_delta_rx_packets=%llu wds_delta_tx_bytes=%llu wds_delta_rx_bytes=%llu netdev_delta_tx_packets=%llu netdev_delta_rx_packets=%llu netdev_delta_tx_bytes=%llu netdev_delta_rx_bytes=%llu\n",
        phase, result == 0 ? "verified" : "failed", call_id_present,
        call_id_present ? call_id : 0u,
        retained_wds_guard.wire.indications_seen,
        retained_wds_guard.wire.bearer_id_present,
        result == 0 ? (unsigned long long)(wds_after.tx_packets -
            wds_before.tx_packets) : 0ull,
        result == 0 ? (unsigned long long)(wds_after.rx_packets -
            wds_before.rx_packets) : 0ull,
        result == 0 ? (unsigned long long)(wds_after.tx_bytes -
            wds_before.tx_bytes) : 0ull,
        result == 0 ? (unsigned long long)(wds_after.rx_bytes -
            wds_before.rx_bytes) : 0ull,
        result == 0 ? (unsigned long long)(netdev_after.tx_packets -
            netdev_before.tx_packets) : 0ull,
        result == 0 ? (unsigned long long)(netdev_after.rx_packets -
            netdev_before.rx_packets) : 0ull,
        result == 0 ? (unsigned long long)(netdev_after.tx_bytes -
            netdev_before.tx_bytes) : 0ull,
        result == 0 ? (unsigned long long)(netdev_after.rx_bytes -
            netdev_before.rx_bytes) : 0ull);
    if (result == 0) {
        previous_wds_after = wds_after;
        previous_netdev_after = netdev_after;
        previous_valid = 1;
        next_phase++;
    }
    return result;
}

static int open_bind_wds_context_client(struct qmi_client *client,
        uint8_t mux_id, uint32_t subscription, const char *phase) {
    uint8_t request[64];
    uint8_t response[4096];
    size_t request_length = 0;
    size_t response_length = 0;
    uint16_t error = 0xffff;
    int result = -1;

    if (client_open(client, 1) != 0) {
        printf("%s result=lookup_failed errno=%d\n", phase, errno);
        return 1;
    }
    {
        uint8_t endpoint[8];

        put_le32(endpoint, 4);
        put_le32(endpoint + 4, 1);
        append_tlv(request, sizeof(request), &request_length, 0x10,
            endpoint, sizeof(endpoint));
        append_tlv(request, sizeof(request), &request_length, 0x11,
            &mux_id, sizeof(mux_id));
    }
    if (qmi_request(client, 0x00a2, request, request_length, response,
            sizeof(response), &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0)
        goto failed;

    request_length = 0;
    put_le32(&subscription, subscription);
    append_tlv(request, sizeof(request), &request_length, 0x01,
        &subscription, sizeof(subscription));
    if (qmi_request(client, 0x00af, request, request_length, response,
            sizeof(response), &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0)
        goto failed;

    printf("%s phase=bound mux=%u subscription=%u fd=%d\n", phase, mux_id,
        subscription, client->fd);
    return 0;

failed:
    printf("%s phase=bind result=failed mux=%u subscription=%u status=%d qmi_error=%u errno=%d\n",
        phase, mux_id, subscription, result, error, errno);
    if (client->fd >= 0) {
        close(client->fd);
        client->fd = -1;
    }
    return 1;
}

static int finish_wds_context_client(struct qmi_client *client,
        uint8_t mux_id, uint32_t subscription, uint8_t family,
        const char *phase) {
    uint8_t request[64];
    uint8_t response[4096];
    size_t request_length = 0;
    size_t response_length = 0;
    uint16_t error = 0xffff;
    int result = -1;

    append_tlv(request, sizeof(request), &request_length, 0x01, &family,
        sizeof(family));
    if (qmi_request(client, 0x004d, request, request_length, response,
            sizeof(response), &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0)
        goto failed;
    if (qmi_request(client, 0x00b0, NULL, 0, response, sizeof(response),
            &response_length) == 0) {
        result = response_result(response, response_length, &error);
        printf("%s phase=call-capability status=%d qmi_error=%u bytes=%zu\n",
            phase, result, error, response_length);
    }

    request_length = 0;
    put_le32(&subscription, subscription);
    append_tlv(request, sizeof(request), &request_length, 0x01,
        &subscription, sizeof(subscription));
    if (qmi_request(client, 0x00af, request, request_length, response,
            sizeof(response), &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0)
        goto failed;
    printf("%s result=ready mux=%u subscription=%u family=%u fd=%d\n", phase,
        mux_id, subscription, family, client->fd);
    return 0;

failed:
    printf("%s result=failed mux=%u subscription=%u family=%u status=%d qmi_error=%u errno=%d\n",
        phase, mux_id, subscription, family, result, error, errno);
    if (client->fd >= 0) {
        close(client->fd);
        client->fd = -1;
    }
    return 1;
}

static int setup_wds_context_client(struct qmi_client *client, uint8_t mux_id,
        uint32_t subscription, uint8_t family, const char *phase) {
    if (open_bind_wds_context_client(client, mux_id, subscription, phase) != 0)
        return 1;
    return finish_wds_context_client(client, mux_id, subscription, family,
        phase);
}

static int wait_wds_connected(struct qmi_client *client, const char *phase) {
    uint8_t response[4096];
    size_t response_length;
    uint16_t error;
    unsigned int status;
    int attempt;

    for (attempt = 0; attempt < 20; attempt++) {
        response_length = 0;
        error = 0xffff;
        status = 0;
        if (qmi_request(client, 0x0022, NULL, 0, response,
                sizeof(response), &response_length) == 0 &&
                response_result(response, response_length, &error) == 0 &&
                parse_wds_status(response, response_length, &status) == 0) {
            printf("%s phase=status attempt=%d status=%u\n", phase, attempt,
                status);
            if (status == 2) return 0;
        }
        sleep(1);
    }
    errno = ETIMEDOUT;
    printf("%s result=timeout required_status=2\n", phase);
    return 1;
}

static int prepare_ims_control(struct qmi_client *client) {
    uint8_t request[64];
    uint8_t response[4096];
    size_t request_length = 0;
    size_t response_length = 0;
    uint16_t error = 0xffff;
    unsigned int status = 0;
    const char *phase = "open";
    int result = -1;

    if (runtime_wds_profiles.ready != 1u) {
        puts("ims_control result=profile-resolution-missing role=ims");
        return 1;
    }

    if (client_open(client, 1) != 0) {
        printf("ims_control phase=open result=lookup_failed errno=%d\n",
            errno);
        return 1;
    }

    phase = "bind-subscription";
    {
        uint32_t secondary_subscription = 1;

        put_le32(&secondary_subscription, 1);
        append_tlv(request, sizeof(request), &request_length, 0x01,
            &secondary_subscription, sizeof(secondary_subscription));
    }
    if (qmi_request(client, 0x00af, request, request_length, response,
            sizeof(response), &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0)
        goto failed;

    phase = "private-ipv6";
    request_length = 0;
    {
        uint8_t enabled = 1;
        uint8_t profile_3gpp = runtime_wds_profiles.ims;
        uint8_t profile_3gpp2 = 0xff;
        uint8_t family = 6;
        uint8_t call_type = 1;

        append_tlv(request, sizeof(request), &request_length, 0x01,
            &enabled, sizeof(enabled));
        append_tlv(request, sizeof(request), &request_length, 0x31,
            &profile_3gpp, sizeof(profile_3gpp));
        append_tlv(request, sizeof(request), &request_length, 0x32,
            &profile_3gpp2, sizeof(profile_3gpp2));
        append_tlv(request, sizeof(request), &request_length, 0x19,
            &family, sizeof(family));
        append_tlv(request, sizeof(request), &request_length, 0x35,
            &call_type, sizeof(call_type));
    }
    if (qmi_request(client, 0xfff2, request, request_length, response,
            sizeof(response), &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0)
        goto failed;
    printf("ims_control phase=private-ipv6 status=0 qmi_error=0 bytes=%zu\n",
        response_length);

    phase = "private-ipv4";
    request_length = 0;
    {
        uint8_t enabled = 1;
        uint8_t profile_3gpp = runtime_wds_profiles.ims;
        uint8_t profile_3gpp2 = 0xff;
        uint8_t family = 4;
        uint8_t call_type = 1;

        append_tlv(request, sizeof(request), &request_length, 0x01,
            &enabled, sizeof(enabled));
        append_tlv(request, sizeof(request), &request_length, 0x31,
            &profile_3gpp, sizeof(profile_3gpp));
        append_tlv(request, sizeof(request), &request_length, 0x32,
            &profile_3gpp2, sizeof(profile_3gpp2));
        append_tlv(request, sizeof(request), &request_length, 0x19,
            &family, sizeof(family));
        append_tlv(request, sizeof(request), &request_length, 0x35,
            &call_type, sizeof(call_type));
    }
    if (qmi_request(client, 0xfff2, request, request_length, response,
            sizeof(response), &response_length) != 0)
        goto failed;
    result = response_result(response, response_length, &error);
    /* T-Mobile accepts the IPv4 IMS context (result 0); Verizon rejects it
     * (qmi_error 43). Tolerate both -- the IPv4 companion bearer is unused. */
    if (!(result == 0 || (result == 1 && error == 43))) goto failed;
    printf("ims_control phase=private-ipv4 status=%s qmi_error=%u bytes=%zu\n",
        result == 0 ? "accepted" : "expected-failure", error, response_length);

    phase = "private-route";
    request_length = 0;
    {
        uint32_t route = 2;
        uint8_t family = 6;
        uint8_t endpoint[8];
        uint8_t mux_id = 2;
        uint8_t disabled = 0;

        put_le32(&route, 2);
        put_le32(endpoint, 4);
        put_le32(endpoint + 4, 1);
        append_tlv(request, sizeof(request), &request_length, 0x10,
            &route, sizeof(route));
        append_tlv(request, sizeof(request), &request_length, 0x11,
            &family, sizeof(family));
        append_tlv(request, sizeof(request), &request_length, 0x12,
            endpoint, sizeof(endpoint));
        append_tlv(request, sizeof(request), &request_length, 0x13,
            &mux_id, sizeof(mux_id));
        append_tlv(request, sizeof(request), &request_length, 0x14,
            &disabled, sizeof(disabled));
    }
    if (qmi_request(client, 0x0118, request, request_length, response,
            sizeof(response), &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0)
        goto failed;

    phase = "status-before-family";
    if (qmi_request(client, 0x0022, NULL, 0, response, sizeof(response),
            &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0)
        goto failed;
    if (parse_wds_status(response, response_length, &status) == 0)
        printf("ims_control phase=status-before-family status=%u\n", status);

    phase = "family-ipv4";
    request_length = 0;
    {
        uint8_t family = 4;

        append_tlv(request, sizeof(request), &request_length, 0x01,
            &family, sizeof(family));
    }
    if (qmi_request(client, 0x004d, request, request_length, response,
            sizeof(response), &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0)
        goto failed;

    phase = "status-after-family";
    status = 0;
    if (qmi_request(client, 0x0022, NULL, 0, response, sizeof(response),
            &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0)
        goto failed;
    if (parse_wds_status(response, response_length, &status) == 0)
        printf("ims_control phase=status-after-family status=%u\n", status);

    // Stock's retained radio process sends this otherwise-private WDS prefix
    // immediately before opening the paired mux-2 IMS owners. The requests
    // contain only fixed bearer selectors; response bodies remain unlogged.
    // @ref LLP 0157#17b-phone-call — reproduce the modem-side IMS context
    // handoff natively without admitting the stock telephony process.
    printf("ims_control result=ready subscription=secondary mux=2 family=ipv6 fd=%d\n",
        client->fd);
    return 0;

failed:
    printf("ims_control phase=%s result=failed status=%d qmi_error=%u errno=%d\n",
        phase, result, error, errno);
    if (client->fd >= 0) {
        close(client->fd);
        client->fd = -1;
    }
    return 1;
}

static int prepare_ims_qos(struct qmi_client *client) {
    uint8_t request[32];
    uint8_t response[4096];
    size_t request_length = 0;
    size_t response_length = 0;
    uint16_t error = 0xffff;
    int result = -1;

    if (client_open(client, 4) != 0) {
        printf("ims_qos result=lookup_failed errno=%d\n", errno);
        return 1;
    }
    {
        uint8_t endpoint[8];
        uint8_t mux_id = 2;

        put_le32(endpoint, 4);
        put_le32(endpoint + 4, 1);
        append_tlv(request, sizeof(request), &request_length, 0x10,
            endpoint, sizeof(endpoint));
        append_tlv(request, sizeof(request), &request_length, 0x11,
            &mux_id, sizeof(mux_id));
    }
    if (qmi_request(client, 0x002b, request, request_length, response,
            sizeof(response), &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0)
        goto failed;
    request_length = 0;
    {
        uint32_t secondary_subscription = 1;

        put_le32(&secondary_subscription, 1);
        append_tlv(request, sizeof(request), &request_length, 0x01,
            &secondary_subscription, sizeof(secondary_subscription));
    }
    if (qmi_request(client, 0x002d, request, request_length, response,
            sizeof(response), &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0)
        goto failed;
    // Stock binds a retained QoS owner to the IMS mux and provisioned second
    // subscription between creating its paired WDS owners and starting IMS.
    // @ref LLP 0157#17b-phone-call — keep the native IMS bearer associated
    // with its modem QoS control plane, not just its best-effort rmnet path.
    printf("ims_qos result=ready mux=2 subscription=secondary fd=%d\n",
        client->fd);
    return 0;

failed:
    printf("ims_qos result=failed status=%d qmi_error=%u errno=%d\n",
        result, error, errno);
    if (client->fd >= 0) {
        close(client->fd);
        client->fd = -1;
    }
    return 1;
}

static int prepare_ims_link_observer(struct qmi_client *client) {
    uint8_t request[32];
    uint8_t response[4096];
    size_t request_length = 0;
    size_t response_length = 0;
    uint16_t error = 0xffff;
    const char *phase = "open";
    int result = -1;

    if (client_open(client, 1) != 0) {
        printf("ims_link_observer phase=open result=lookup_failed errno=%d\n",
            errno);
        return 1;
    }
    phase = "bind-mux";
    {
        uint8_t endpoint[8];
        uint8_t mux_id = 2;

        put_le32(endpoint, 4);
        put_le32(endpoint + 4, 1);
        append_tlv(request, sizeof(request), &request_length, 0x10,
            endpoint, sizeof(endpoint));
        append_tlv(request, sizeof(request), &request_length, 0x11,
            &mux_id, sizeof(mux_id));
    }
    if (qmi_request(client, 0x00a2, request, request_length, response,
            sizeof(response), &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0)
        goto failed;

    phase = "family-ipv4";
    request_length = 0;
    {
        uint8_t family = 4;

        append_tlv(request, sizeof(request), &request_length, 0x01,
            &family, sizeof(family));
    }
    if (qmi_request(client, 0x004d, request, request_length, response,
            sizeof(response), &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0)
        goto failed;

    phase = "settings-ipv4";
    request_length = 0;
    {
        uint32_t settings = 0xffffffffu;

        append_tlv(request, sizeof(request), &request_length, 0x10,
            &settings, sizeof(settings));
    }
    if (qmi_request(client, 0x002d, request, request_length, response,
            sizeof(response), &response_length) != 0)
        goto failed;
    result = response_result(response, response_length, &error);
    /* T-Mobile may accept the IPv4 link-settings query (result 0); Verizon
     * rejects it (qmi_error 15). Tolerate both -- this is a read-only probe. */
    if (!(result == 0 || (result == 1 && error == 15))) goto failed;
    printf("ims_link_observer phase=settings-ipv4 status=%s qmi_error=%u bytes=%zu\n",
        result == 0 ? "accepted" : "expected-failure", error, response_length);

    phase = "family-ipv6";
    request_length = 0;
    {
        uint8_t family = 6;

        append_tlv(request, sizeof(request), &request_length, 0x01,
            &family, sizeof(family));
    }
    if (qmi_request(client, 0x004d, request, request_length, response,
            sizeof(response), &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0)
        goto failed;

    phase = "settings-ipv6";
    request_length = 0;
    {
        uint32_t settings = 0xffffffffu;

        append_tlv(request, sizeof(request), &request_length, 0x10,
            &settings, sizeof(settings));
    }
    if (qmi_request(client, 0x002d, request, request_length, response,
            sizeof(response), &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0)
        goto failed;

    // Stock retains this mux-2 observer between the IMS bearer owner and the
    // later dormancy-policy client. Its failed IPv4 read followed by a valid
    // IPv6 read makes the bearer-family handoff explicit to the modem.
    // @ref LLP 0157#17b-phone-call — preserve the native WDS client topology
    // and family transition that immediately precede IMSA registration.
    printf("ims_link_observer result=ready mux=2 family=ipv6 settings_bytes=%zu fd=%d\n",
        response_length, client->fd);
    return 0;

failed:
    printf("ims_link_observer phase=%s result=failed status=%d qmi_error=%u errno=%d\n",
        phase, result, error, errno);
    if (client->fd >= 0) {
        close(client->fd);
        client->fd = -1;
    }
    return 1;
}

static int prepare_wds_policy(struct qmi_client *client) {
    uint8_t request[32];
    uint8_t response[4096];
    size_t request_length = 0;
    size_t response_length = 0;
    uint16_t error = 0xffff;
    int result = -1;

    if (client_open(client, 1) != 0) {
        printf("wds_policy result=lookup_failed errno=%d\n", errno);
        return 1;
    }
    {
        uint8_t endpoint[8];
        uint8_t mux_id = 2;

        put_le32(endpoint, 4);
        put_le32(endpoint + 4, 1);
        append_tlv(request, sizeof(request), &request_length, 0x10,
            endpoint, sizeof(endpoint));
        append_tlv(request, sizeof(request), &request_length, 0x11,
            &mux_id, sizeof(mux_id));
    }
    if (qmi_request(client, 0x00a2, request, request_length, response,
            sizeof(response), &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0)
        goto failed;
    request_length = 0;
    {
        uint8_t family = 6;

        append_tlv(request, sizeof(request), &request_length, 0x01, &family,
            sizeof(family));
    }
    if (qmi_request(client, 0x004d, request, request_length, response,
            sizeof(response), &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0)
        goto failed;
    if (qmi_request(client, 0x0030, NULL, 0, response, sizeof(response),
            &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0)
        goto failed;
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_WDS_POLICY_SETTINGS
    request_length = 0;
    {
        uint32_t settings = 0xffffffffu;

        append_tlv(request, sizeof(request), &request_length, 0x10,
            &settings, sizeof(settings));
    }
    if (qmi_request(client, 0x002d, request, request_length, response,
            sizeof(response), &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0)
        goto failed;
    printf("wds_policy phase=settings-diagnostic status=0 qmi_error=0 bytes=%zu\n",
        response_length);
#endif
    // Stock's data-policy process opens a third mux-2 WDS owner after the IMS
    // bearer connects, fixes IPv6, and reads dormancy immediately before the
    // IPA default-filter and DFS policy transactions. The retained N-CLEAR
    // stock header trace also places one 14-byte Current Settings request at
    // this boundary. Its all-settings selector is still a diagnostic
    // hypothesis, so it remains compile-time isolated until a no-dial run
    // confirms the resulting IMSA transition.
    // @ref LLP 0157#17b-phone-call — materialize the retained WDS policy owner
    // at the observed pre-registration boundary without importing dpmd.
    printf("wds_policy result=ready mux=2 family=ipv6 dormancy_bytes=%zu fd=%d\n",
        response_length, client->fd);
    return 0;

failed:
    printf("wds_policy result=failed status=%d qmi_error=%u errno=%d\n",
        result, error, errno);
    if (client->fd >= 0) {
        close(client->fd);
        client->fd = -1;
    }
    return 1;
}

static int run_wds_admin(void) {
    struct qmi_client ipv4 = { .fd = -1 };
    struct qmi_client ipv6 = { .fd = -1 };
    uint8_t request[64];
    uint8_t response[4096];
    size_t request_length = 0;
    size_t response_length = 0;
    uint16_t error = 0xffff;
    int result;

    if (runtime_wds_profiles.ready != 1u) {
        puts("admin_wds result=profile-resolution-missing role=admin");
        return 1;
    }

    if (setup_wds_context_client(&ipv4, 1, 0xff, 4,
            "admin_wds_ipv4") != 0 ||
            setup_wds_context_client(&ipv6, 1, 0xff, 6,
                "admin_wds_ipv6") != 0)
        goto failed;
    {
        const char apn[] = "linkloca";  /* T-Mobile admin PDN (oracle) */
        uint8_t profile_3gpp = runtime_wds_profiles.admin;
        uint8_t family = 6;
        uint16_t extended_technology = 0x8888;
        uint8_t call_type = 1;

        append_tlv(request, sizeof(request), &request_length, 0x14,
            apn, sizeof(apn) - 1);
        append_tlv(request, sizeof(request), &request_length, 0x31,
            &profile_3gpp, sizeof(profile_3gpp));
        append_tlv(request, sizeof(request), &request_length, 0x19,
            &family, sizeof(family));
        append_tlv(request, sizeof(request), &request_length, 0x34,
            &extended_technology, sizeof(extended_technology));
        append_tlv(request, sizeof(request), &request_length, 0x35,
            &call_type, sizeof(call_type));
    }
    // Stock establishes this modem-administration context on mux 1 before
    // creating the subscription-2 IMS context. The request contains only the
    // reviewed carrier APN, its read-only resolved profile index, and fixed
    // bearer selectors, never credentials.
    // @ref LLP 0157#17b-phone-call — native IMS registration must reproduce
    // its carrier-administration predecessor rather than borrow Android data.
    result = qmi_request(&ipv6, 0x0020, request, request_length, response,
        sizeof(response), &response_length);
    if (result != 0) goto failed;
    result = response_result(response, response_length, &error);
    printf("admin_wds phase=start status=%d qmi_error=%u bytes=%zu\n", result,
        error, response_length);
    if (result != 0 || wait_wds_connected(&ipv6, "admin_wds") != 0)
        goto failed;
    retained_admin_wds_ipv4_fd = ipv4.fd;
    retained_admin_wds_ipv6_fd = ipv6.fd;
    printf("admin_wds result=connected ipv4_fd=%d ipv6_fd=%d mux=1 family=ipv6 subscription=global\n",
        retained_admin_wds_ipv4_fd, retained_admin_wds_ipv6_fd);
    return 0;

failed:
    if (ipv4.fd >= 0) close(ipv4.fd);
    if (ipv6.fd >= 0) close(ipv6.fd);
    return 1;
}

#ifdef EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY
static int observe_ims_wds_connected_indication(uint16_t message_id,
        const uint8_t *packet, size_t packet_length, void *opaque) {
    struct expose_qmi_wds_connected_observation *observation = opaque;
    int64_t observed_ms;

    if (message_id != EXPOSE_QMI_WDS_GET_PACKET_SERVICE_STATUS) return 0;
    observed_ms = monotonic_milliseconds();
    if (observed_ms < 0) return -1;
    return expose_qmi_wds_connected_observe(observation, packet,
        packet_length, 6u, observed_ms);
}

static const char *ims_wds_continuity_status(
        const struct expose_qmi_wds_connected_observation *observation) {
    if (observation == NULL) return "none";
    switch (observation->transition_class) {
    case EXPOSE_QMI_WDS_STATUS_CLASS_UNKNOWN:
        return "unknown";
    case EXPOSE_QMI_WDS_STATUS_CLASS_DISCONNECTED:
        return "disconnected";
    case EXPOSE_QMI_WDS_STATUS_CLASS_SUSPENDED:
        return "suspended";
    case EXPOSE_QMI_WDS_STATUS_CLASS_AUTHENTICATING:
        return "authenticating";
    case EXPOSE_QMI_WDS_STATUS_CLASS_RESERVED:
        return "reserved";
    case EXPOSE_QMI_WDS_STATUS_CLASS_MIXED:
        return "mixed";
    case EXPOSE_QMI_WDS_STATUS_CLASS_NONE:
    default:
        return observation->current_connected ? "connected" : "none";
    }
}

static int report_ims_wds_continuity_invalid(
        const struct expose_qmi_wds_connected_observation *observation,
        const char *phase, int attempt, const char *boundary,
        int drain_result) {
    const char *cause_shape;
    const char *basic_end;
    const char *verbose_type;
    const char *verbose_end;
    const char *age_bucket;
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
    const char *final_age_bucket;
#endif

    if (observation == NULL || phase == NULL || boundary == NULL) return 1;
    cause_shape = expose_qmi_wds_cause_shape_name(
        observation->first_nonconnected_cause_shape);
    basic_end = expose_qmi_wds_basic_end_name(
        observation->first_nonconnected_basic_end);
    verbose_type = expose_qmi_wds_verbose_type_name(
        observation->first_nonconnected_verbose_type);
    verbose_end = expose_qmi_wds_verbose_end_name(
        observation->first_nonconnected_verbose_end);
    age_bucket = expose_qmi_wds_first_nonconnected_age_bucket_name(
        observation);
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
    final_age_bucket = expose_qmi_wds_final_age_3s_bucket_name(observation);
#endif
    if (cause_shape == NULL || basic_end == NULL || verbose_type == NULL ||
            verbose_end == NULL || age_bucket == NULL
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
            || final_age_bucket == NULL
#endif
            )
        return 1;
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
    printf("ims_wds result=connection-continuity-invalid phase=%s attempt=%d boundary=%s status=%s reconfiguration=%u wrong_family=%u recovered=%u current_connected=%u malformed=%u drain=%u cause_shape=%s basic_end=%s verbose_type=%s verbose_end=%s bearer_age_5s_bucket=%s final_age_3s_bucket=%s\n",
        phase, attempt, boundary, ims_wds_continuity_status(observation),
        observation->reconfiguration_seen, observation->wrong_family_seen,
        observation->recovered_after_transition,
        observation->current_connected, observation->malformed_seen,
        drain_result != 0 ? 1u : 0u, cause_shape, basic_end, verbose_type,
        verbose_end, age_bucket, final_age_bucket);
#else
    printf("ims_wds result=connection-continuity-invalid phase=%s attempt=%d boundary=%s status=%s reconfiguration=%u wrong_family=%u recovered=%u current_connected=%u malformed=%u drain=%u cause_shape=%s basic_end=%s verbose_type=%s verbose_end=%s bearer_age_5s_bucket=%s\n",
        phase, attempt, boundary, ims_wds_continuity_status(observation),
        observation->reconfiguration_seen, observation->wrong_family_seen,
        observation->recovered_after_transition,
        observation->current_connected, observation->malformed_seen,
        drain_result != 0 ? 1u : 0u, cause_shape, basic_end, verbose_type,
        verbose_end, age_bucket);
#endif
    return 1;
}

#define EXPOSE_RUNG17B_IMS_WDS_RECOVERY_WINDOW_SECONDS 3u

static int observe_ims_wds_recovery_window(
        struct qmi_client *client,
        struct expose_qmi_wds_connected_observation *observation) {
    /* A continuity transition remains invalid evidence even if the modem
     * reconnects.  Keep the exact owner alive for one fixed, RX-only window
     * so the closed recovery/current-state bits distinguish a transient
     * transition from a persistent disconnect without changing QMI traffic.
     * @ref LLP 0157#17b-phone-call — bearer-loss diagnostics must not turn a
     * failed control into credit or introduce another causal wire action. */
    if (client == NULL || observation == NULL || !observation->failed) {
        errno = EINVAL;
        return -1;
    }
    if (sleep(EXPOSE_RUNG17B_IMS_WDS_RECOVERY_WINDOW_SECONDS) != 0u) {
        errno = EINTR;
        return -1;
    }
    return qmi_drain_observed_indications_nowait(client,
        observe_ims_wds_connected_indication, observation);
}

static int validate_ims_wds_continuity_nowait(struct qmi_client *client,
        struct expose_qmi_wds_connected_observation *observation,
        const char *phase, int attempt, const char *boundary) {
    int drain_result;

    if (client == NULL || observation == NULL || phase == NULL ||
            boundary == NULL)
        return 1;
    drain_result = qmi_drain_observed_indications_nowait(client,
        observe_ims_wds_connected_indication, observation);
    if (drain_result == 0 && !observation->failed) return 0;
    if (drain_result == 0 && observation->failed)
        drain_result = observe_ims_wds_recovery_window(client, observation);
    return report_ims_wds_continuity_invalid(observation, phase, attempt,
        boundary, drain_result);
}

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
enum imsa_pre_receive_result {
    IMSA_PRE_RECEIVE_CONSUMED = 0,
    IMSA_PRE_RECEIVE_EMPTY,
    IMSA_PRE_RECEIVE_INVALID_ARGUMENT,
    IMSA_PRE_RECEIVE_STOPPED,
    IMSA_PRE_RECEIVE_TRANSPORT,
    IMSA_PRE_RECEIVE_PEER_MISMATCH,
    IMSA_PRE_RECEIVE_PACKET_OVERSIZE,
    IMSA_PRE_RECEIVE_WIRE_INVALID,
    IMSA_PRE_RECEIVE_UNEXPECTED_INDICATION,
    IMSA_PRE_RECEIVE_INDICATION_CAP,
    IMSA_PRE_RECEIVE_UNEXPECTED_BOOTSTRAP_BIND_RESPONSE,
    IMSA_PRE_RECEIVE_UNEXPECTED_BOOTSTRAP_INDICATIONS_RESPONSE,
    IMSA_PRE_RECEIVE_UNEXPECTED_OTHER_RESPONSE,
    IMSA_PRE_RECEIVE_UNEXPECTED_PACKET_TYPE,
    IMSA_PRE_RECEIVE_REGISTRATION_RESPONSE,
    IMSA_PRE_RECEIVE_REGISTRATION_MISSING,
    IMSA_PRE_RECEIVE_REGISTRATION_NONZERO,
    IMSA_PRE_RECEIVE_LATE_RESPONSE,
};

static enum imsa_pre_receive_result imsa_pre_receive_failure_result(
        enum expose_qmi_imsa_entry_drain_failure_class failure_class) {
    switch (failure_class) {
    case EXPOSE_QMI_IMSA_ENTRY_DRAIN_RECEIVE_STOPPED:
        return IMSA_PRE_RECEIVE_STOPPED;
    case EXPOSE_QMI_IMSA_ENTRY_DRAIN_RECEIVE_TRANSPORT:
        return IMSA_PRE_RECEIVE_TRANSPORT;
    case EXPOSE_QMI_IMSA_ENTRY_DRAIN_PEER_MISMATCH:
        return IMSA_PRE_RECEIVE_PEER_MISMATCH;
    case EXPOSE_QMI_IMSA_ENTRY_DRAIN_PACKET_OVERSIZE:
        return IMSA_PRE_RECEIVE_PACKET_OVERSIZE;
    case EXPOSE_QMI_IMSA_ENTRY_DRAIN_WIRE_INVALID:
        return IMSA_PRE_RECEIVE_WIRE_INVALID;
    case EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_INDICATION:
        return IMSA_PRE_RECEIVE_UNEXPECTED_INDICATION;
    case EXPOSE_QMI_IMSA_ENTRY_DRAIN_INDICATION_CAP:
        return IMSA_PRE_RECEIVE_INDICATION_CAP;
    case EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_BOOTSTRAP_BIND_RESPONSE:
        return IMSA_PRE_RECEIVE_UNEXPECTED_BOOTSTRAP_BIND_RESPONSE;
    case EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_BOOTSTRAP_INDICATIONS_RESPONSE:
        return IMSA_PRE_RECEIVE_UNEXPECTED_BOOTSTRAP_INDICATIONS_RESPONSE;
    case EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_OTHER_RESPONSE:
        return IMSA_PRE_RECEIVE_UNEXPECTED_OTHER_RESPONSE;
    case EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_PACKET_TYPE:
        return IMSA_PRE_RECEIVE_UNEXPECTED_PACKET_TYPE;
    default:
        return IMSA_PRE_RECEIVE_INVALID_ARGUMENT;
    }
}

static int imsa_pre_entry_drain_failure_class(
        enum imsa_pre_receive_result result,
        enum expose_qmi_imsa_entry_drain_failure_class *failure_class) {
    if (failure_class == NULL) return -1;
    switch (result) {
    case IMSA_PRE_RECEIVE_STOPPED:
        *failure_class = EXPOSE_QMI_IMSA_ENTRY_DRAIN_RECEIVE_STOPPED;
        return 0;
    case IMSA_PRE_RECEIVE_TRANSPORT:
        *failure_class = EXPOSE_QMI_IMSA_ENTRY_DRAIN_RECEIVE_TRANSPORT;
        return 0;
    case IMSA_PRE_RECEIVE_PEER_MISMATCH:
        *failure_class = EXPOSE_QMI_IMSA_ENTRY_DRAIN_PEER_MISMATCH;
        return 0;
    case IMSA_PRE_RECEIVE_PACKET_OVERSIZE:
        *failure_class = EXPOSE_QMI_IMSA_ENTRY_DRAIN_PACKET_OVERSIZE;
        return 0;
    case IMSA_PRE_RECEIVE_WIRE_INVALID:
        *failure_class = EXPOSE_QMI_IMSA_ENTRY_DRAIN_WIRE_INVALID;
        return 0;
    case IMSA_PRE_RECEIVE_UNEXPECTED_INDICATION:
        *failure_class = EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_INDICATION;
        return 0;
    case IMSA_PRE_RECEIVE_INDICATION_CAP:
        *failure_class = EXPOSE_QMI_IMSA_ENTRY_DRAIN_INDICATION_CAP;
        return 0;
    case IMSA_PRE_RECEIVE_UNEXPECTED_BOOTSTRAP_BIND_RESPONSE:
        *failure_class =
            EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_BOOTSTRAP_BIND_RESPONSE;
        return 0;
    case IMSA_PRE_RECEIVE_UNEXPECTED_BOOTSTRAP_INDICATIONS_RESPONSE:
        *failure_class =
            EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_BOOTSTRAP_INDICATIONS_RESPONSE;
        return 0;
    case IMSA_PRE_RECEIVE_UNEXPECTED_OTHER_RESPONSE:
        *failure_class = EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_OTHER_RESPONSE;
        return 0;
    case IMSA_PRE_RECEIVE_UNEXPECTED_PACKET_TYPE:
        *failure_class = EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_PACKET_TYPE;
        return 0;
    default:
        return -1;
    }
}

struct imsa_pre_slot_observation {
    unsigned int indications;
    unsigned int response_seen;
    unsigned int response_success;
    unsigned int registration_present;
    unsigned int registration_zero;
};

static int64_t imsa_pre_deadline(int64_t origin_ms, uint32_t offset_ms) {
    if (origin_ms < 0 ||
            origin_ms > INT64_MAX - (int64_t)offset_ms) {
        errno = EINVAL;
        return -1;
    }
    return origin_ms + (int64_t)offset_ms;
}

static int wait_until_imsa_pre_deadline(int64_t deadline_ms) {
    struct timespec deadline;
    int64_t now;
    int wait_result;

    if (deadline_ms < 0 || deadline_ms > INT64_MAX -
            (int64_t)EXPOSE_QMI_IMSA_PRE_WINDOW_MAX_LATE_MS) {
        errno = EINVAL;
        return -1;
    }
    now = monotonic_milliseconds();
    if (now < 0) return -1;
    if (now > deadline_ms +
            (int64_t)EXPOSE_QMI_IMSA_PRE_WINDOW_MAX_LATE_MS) {
        errno = ETIMEDOUT;
        return -1;
    }
    deadline.tv_sec = (time_t)(deadline_ms / 1000);
    deadline.tv_nsec = (long)(deadline_ms % 1000) * 1000000L;
    while (now < deadline_ms) {
        wait_result = clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME,
            &deadline, NULL);
        if (wait_result == EINTR) {
            if (qmi_stop_requested) {
                errno = ECANCELED;
                return -1;
            }
            now = monotonic_milliseconds();
            if (now < 0) return -1;
            continue;
        }
        if (wait_result != 0) {
            errno = wait_result;
            return -1;
        }
        now = monotonic_milliseconds();
        if (now < 0) return -1;
    }
    if (now > deadline_ms +
            (int64_t)EXPOSE_QMI_IMSA_PRE_WINDOW_MAX_LATE_MS) {
        errno = ETIMEDOUT;
        return -1;
    }
    return 0;
}

static enum imsa_pre_receive_result consume_imsa_pre_packet_nowait(
        struct qmi_client *client,
        enum expose_qmi_imsa_pre_window_strategy strategy,
        uint16_t expected_transaction, int64_t response_deadline_ms,
        struct imsa_pre_slot_observation *slot) {
    uint8_t packet[8192];
    struct sockaddr_qrtr sender;
    socklen_t sender_length = sizeof(sender);
    struct qmi_header *header;
    enum expose_qmi_imsa_pre_window_response_result response_result;
    int64_t observed_ms;
    ssize_t length;

    if (client == NULL || client->fd < 0 || slot == NULL ||
            expose_qmi_imsa_pre_window_strategy_name(strategy) == NULL) {
        errno = EINVAL;
        return IMSA_PRE_RECEIVE_INVALID_ARGUMENT;
    }
    if (slot->indications >
            EXPOSE_QMI_IMSA_PRE_WINDOW_IMSA_INDICATION_CAP) {
        errno = EINVAL;
        return IMSA_PRE_RECEIVE_INVALID_ARGUMENT;
    }
    if (slot->indications ==
            EXPOSE_QMI_IMSA_PRE_WINDOW_IMSA_INDICATION_CAP) {
        errno = EOVERFLOW;
        return IMSA_PRE_RECEIVE_INDICATION_CAP;
    }
    for (;;) {
        enum expose_qmi_imsa_entry_drain_failure_class failure_class;
        enum expose_qmi_imsa_pre_window_receive_errno_result error_result;
        int receive_errno;

        memset(&sender, 0, sizeof(sender));
        sender_length = sizeof(sender);
        length = recvfrom(client->fd, packet, sizeof(packet),
            MSG_DONTWAIT | MSG_TRUNC, (struct sockaddr *)&sender,
            &sender_length);
        if (length >= 0) break;
        receive_errno = errno;
        error_result = expose_qmi_imsa_pre_window_receive_errno(receive_errno,
            qmi_stop_requested ? 1u : 0u);
        if (error_result == EXPOSE_QMI_IMSA_PRE_WINDOW_RECEIVE_RETRY)
            continue;
        if (error_result == EXPOSE_QMI_IMSA_PRE_WINDOW_RECEIVE_EMPTY)
            return IMSA_PRE_RECEIVE_EMPTY;
        if (expose_qmi_imsa_entry_drain_receive_failure_class(receive_errno,
                qmi_stop_requested ? 1u : 0u, &failure_class) != 0) {
            errno = EINVAL;
            return IMSA_PRE_RECEIVE_INVALID_ARGUMENT;
        }
        return imsa_pre_receive_failure_result(failure_class);
    }
    if (sender_length < sizeof(sender) ||
            sender.sq_family != AF_QIPCRTR ||
            sender.sq_node != client->node ||
            sender.sq_port != client->port) {
        errno = EPROTO;
        return IMSA_PRE_RECEIVE_PEER_MISMATCH;
    }
    if ((size_t)length > sizeof(packet)) {
        errno = EMSGSIZE;
        return IMSA_PRE_RECEIVE_PACKET_OVERSIZE;
    }
    if (expose_qmi_wire_validate(packet, (size_t)length) != 0) {
        errno = EPROTO;
        return IMSA_PRE_RECEIVE_WIRE_INVALID;
    }
    header = (struct qmi_header *)packet;
    if (header->type == 4u) {
        uint16_t message_id = get_le16(&header->message);

        if (!expose_qmi_imsa_indication_message_is_expected(message_id)) {
            errno = EPROTO;
            return IMSA_PRE_RECEIVE_UNEXPECTED_INDICATION;
        }
        if (expose_qmi_imsa_pre_window_credit_indication(
                &slot->indications) != 0) {
            errno = EINVAL;
            return IMSA_PRE_RECEIVE_INVALID_ARGUMENT;
        }
        return IMSA_PRE_RECEIVE_CONSUMED;
    }
    if (header->type != 2u) {
        errno = EPROTO;
        return imsa_pre_receive_failure_result(
            expose_qmi_imsa_entry_drain_unexpected_packet_class(
                header->type, get_le16(&header->message)));
    }
    if (strategy != EXPOSE_QMI_IMSA_PRE_WINDOW_QUERY_REGISTRATION ||
            slot->response_seen != 0u ||
            get_le16(&header->transaction) != expected_transaction ||
            get_le16(&header->message) !=
                EXPOSE_QMI_IMSA_REGISTRATION_REQUEST_MESSAGE) {
        errno = EPROTO;
        return imsa_pre_receive_failure_result(
            expose_qmi_imsa_entry_drain_unexpected_packet_class(
                header->type, get_le16(&header->message)));
    }
    slot->response_seen = 1u;
    observed_ms = monotonic_milliseconds();
    if (observed_ms < 0) return IMSA_PRE_RECEIVE_TRANSPORT;
    if (observed_ms > response_deadline_ms)
        return IMSA_PRE_RECEIVE_LATE_RESPONSE;
    response_result = expose_qmi_imsa_pre_window_registration_response(
        packet, (size_t)length, expected_transaction);
    switch (response_result) {
    case EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_ZERO:
        slot->response_success = 1u;
        slot->registration_present = 1u;
        slot->registration_zero = 1u;
        return IMSA_PRE_RECEIVE_CONSUMED;
    case EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_MISSING:
        slot->response_success = 1u;
        return IMSA_PRE_RECEIVE_REGISTRATION_MISSING;
    case EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_NONZERO:
        slot->response_success = 1u;
        slot->registration_present = 1u;
        return IMSA_PRE_RECEIVE_REGISTRATION_NONZERO;
    case EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_STATUS:
    case EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_WIRE:
    default:
        return IMSA_PRE_RECEIVE_REGISTRATION_RESPONSE;
    }
}

static enum imsa_pre_receive_result pump_imsa_pre_until(
        struct qmi_client *client,
        enum expose_qmi_imsa_pre_window_strategy strategy,
        uint16_t expected_transaction, int64_t response_deadline_ms,
        int64_t deadline_ms, struct imsa_pre_slot_observation *slot) {
    for (;;) {
        struct pollfd pollfd = { .fd = client == NULL ? -1 : client->fd,
            .events = POLLIN };
        int64_t now = monotonic_milliseconds();
        int64_t remaining;
        int ready;
        enum imsa_pre_receive_result result;

        if (client == NULL || slot == NULL) {
            errno = EINVAL;
            return IMSA_PRE_RECEIVE_INVALID_ARGUMENT;
        }
        if (now < 0) return IMSA_PRE_RECEIVE_TRANSPORT;
        if (now >= deadline_ms) return now <= deadline_ms +
                (int64_t)EXPOSE_QMI_IMSA_PRE_WINDOW_MAX_LATE_MS ?
            IMSA_PRE_RECEIVE_CONSUMED : IMSA_PRE_RECEIVE_LATE_RESPONSE;
        remaining = deadline_ms - now;
        ready = poll(&pollfd, 1,
            remaining > INT_MAX ? INT_MAX : (int)remaining);
        if (ready < 0) {
            if (errno == EINTR && !qmi_stop_requested) continue;
            return errno == EINTR && qmi_stop_requested ?
                IMSA_PRE_RECEIVE_STOPPED : IMSA_PRE_RECEIVE_TRANSPORT;
        }
        if (ready == 0) continue;
        if ((pollfd.revents & (POLLERR | POLLHUP | POLLNVAL)) != 0 ||
                (pollfd.revents & POLLIN) == 0) {
            errno = EIO;
            return IMSA_PRE_RECEIVE_TRANSPORT;
        }
        result = consume_imsa_pre_packet_nowait(client, strategy,
            expected_transaction, response_deadline_ms, slot);
        if (result == IMSA_PRE_RECEIVE_EMPTY) continue;
        if (result != IMSA_PRE_RECEIVE_CONSUMED) return result;
    }
}

static enum imsa_pre_receive_result drain_imsa_pre_nowait(
        struct qmi_client *client,
        enum expose_qmi_imsa_pre_window_strategy strategy,
        uint16_t expected_transaction, int64_t response_deadline_ms,
        struct imsa_pre_slot_observation *slot) {
    for (;;) {
        enum imsa_pre_receive_result result =
            consume_imsa_pre_packet_nowait(client, strategy,
                expected_transaction, response_deadline_ms, slot);

        if (result == IMSA_PRE_RECEIVE_EMPTY)
            return IMSA_PRE_RECEIVE_CONSUMED;
        if (result != IMSA_PRE_RECEIVE_CONSUMED) return result;
    }
}

/* Entry-drain failures retain one closed diagnostic suffix.  Every other
 * PRE-invalid record remains byte-for-byte on the v17 grammar.
 * @ref LLP 0157#v18-imsa-message-identity-and-entry-drain-classification —
 * close entry receive failures without exposing errno, QMI IDs, or payload. */
static int report_imsa_pre_window_invalid_detail(
        enum expose_qmi_imsa_pre_window_strategy strategy, int slot,
        enum expose_qmi_imsa_pre_window_boundary boundary,
        enum expose_qmi_imsa_pre_window_invalid_reason reason,
        enum expose_qmi_imsa_pre_window_failed_check failed_check,
        const struct expose_qmi_imsa_pre_window_progress *progress,
        unsigned int include_entry_drain_suffix,
        enum expose_qmi_imsa_entry_drain_failure_class failure_class,
        unsigned int indications_consumed) {
    const char *strategy_name =
        expose_qmi_imsa_pre_window_strategy_name(strategy);
    const char *boundary_name =
        expose_qmi_imsa_pre_window_boundary_name(boundary);
    const char *reason_name =
        expose_qmi_imsa_pre_window_invalid_reason_name(reason);
    const char *failed_check_name =
        expose_qmi_imsa_pre_window_failed_check_name(failed_check);
    const char *failure_class_name = NULL;
    const struct expose_qmi_imsa_pre_window_progress zero = { 0 };
    unsigned int status =
        reason == EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_WDS_CONTINUITY ?
        EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_SEMANTIC_CONTINUITY_INVALID :
        EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_INFRASTRUCTURE_INVALID;

    if (include_entry_drain_suffix > 1u) return 1;
    if (include_entry_drain_suffix != 0u) {
        failure_class_name =
            expose_qmi_imsa_entry_drain_failure_class_name(failure_class);
        if (slot != -1 ||
                boundary != EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_ENTRY ||
                reason != EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_IMSA_DRAIN ||
                failed_check !=
                    EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_ENTRY_IMSA_DRAIN ||
                !expose_qmi_imsa_entry_drain_failure_is_valid(failure_class,
                    indications_consumed))
            return 1;
    }
    if (progress == NULL) progress = &zero;
    if (strategy_name == NULL || boundary_name == NULL ||
            reason_name == NULL || failed_check_name == NULL)
        return 1;
    if (include_entry_drain_suffix != 0u)
        printf("imsa_pre_window phase=invalid strategy=%s slot=%d boundary=%s reason=%s failed_check=%s pre_window_status=%u slots_completed=%u imsa_drain_checkpoints=%u ims_wds_drains=%u imsa_registration_requests=%u imsa_response_successes=%u imsa_registration_present=%u imsa_registration_nonzero=%u imsa_next_transaction=%u ims_wds_next_transaction=%u entry_imsa_drain_failure_class=%s entry_imsa_indications_consumed=%u\n",
            strategy_name, slot, boundary_name, reason_name, failed_check_name,
            status, progress->slots_completed,
            progress->imsa_drain_checkpoints, progress->ims_wds_drains,
            progress->imsa_registration_requests,
            progress->imsa_response_successes,
            progress->imsa_registration_present,
            progress->imsa_registration_nonzero,
            progress->imsa_next_transaction,
            progress->ims_wds_next_transaction, failure_class_name,
            indications_consumed);
    else
        printf("imsa_pre_window phase=invalid strategy=%s slot=%d boundary=%s reason=%s failed_check=%s pre_window_status=%u slots_completed=%u imsa_drain_checkpoints=%u ims_wds_drains=%u imsa_registration_requests=%u imsa_response_successes=%u imsa_registration_present=%u imsa_registration_nonzero=%u imsa_next_transaction=%u ims_wds_next_transaction=%u\n",
            strategy_name, slot, boundary_name, reason_name, failed_check_name,
            status, progress->slots_completed,
            progress->imsa_drain_checkpoints, progress->ims_wds_drains,
            progress->imsa_registration_requests,
            progress->imsa_response_successes,
            progress->imsa_registration_present,
            progress->imsa_registration_nonzero,
            progress->imsa_next_transaction,
            progress->ims_wds_next_transaction);
    return (int)status;
}

static int report_imsa_pre_window_invalid(
        enum expose_qmi_imsa_pre_window_strategy strategy, int slot,
        enum expose_qmi_imsa_pre_window_boundary boundary,
        enum expose_qmi_imsa_pre_window_invalid_reason reason,
        enum expose_qmi_imsa_pre_window_failed_check failed_check,
        const struct expose_qmi_imsa_pre_window_progress *progress) {
    return report_imsa_pre_window_invalid_detail(strategy, slot, boundary,
        reason, failed_check, progress, 0u,
        EXPOSE_QMI_IMSA_ENTRY_DRAIN_RECEIVE_STOPPED, 0u);
}

static int report_imsa_pre_entry_drain_invalid(
        enum expose_qmi_imsa_pre_window_strategy strategy,
        enum imsa_pre_receive_result receive_result,
        unsigned int indications_consumed,
        const struct expose_qmi_imsa_pre_window_progress *progress) {
    enum expose_qmi_imsa_entry_drain_failure_class failure_class;

    if (receive_result == IMSA_PRE_RECEIVE_INVALID_ARGUMENT ||
            imsa_pre_entry_drain_failure_class(receive_result,
                &failure_class) != 0)
        return report_imsa_pre_window_invalid(strategy, -1,
            EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_ENTRY,
            EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_INTERNAL_CONTRACT,
            EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_INTERNAL_CONTRACT, progress);
    return report_imsa_pre_window_invalid_detail(strategy, -1,
        EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_ENTRY,
        EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_IMSA_DRAIN,
        EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_ENTRY_IMSA_DRAIN, progress, 1u,
        failure_class, indications_consumed);
}

static void apply_imsa_pre_slot_observation(
        struct expose_qmi_imsa_pre_window_progress *progress,
        enum expose_qmi_imsa_pre_window_strategy strategy,
        const struct imsa_pre_slot_observation *slot,
        unsigned int completed_before) {
    unsigned int successful_before;

    if (progress == NULL || slot == NULL) return;
    successful_before =
        strategy == EXPOSE_QMI_IMSA_PRE_WINDOW_QUERY_REGISTRATION ?
        completed_before : 0u;
    progress->imsa_response_successes =
        successful_before + slot->response_success;
    progress->imsa_registration_present =
        successful_before + slot->registration_present;
    progress->imsa_registration_nonzero =
        slot->registration_present != 0u && slot->registration_zero == 0u ?
        1u : 0u;
}

static int report_imsa_pre_receive_invalid(
        enum expose_qmi_imsa_pre_window_strategy strategy,
        unsigned int slot,
        enum expose_qmi_imsa_pre_window_boundary boundary,
        enum imsa_pre_receive_result receive_result,
        const struct expose_qmi_imsa_pre_window_progress *progress) {
    enum expose_qmi_imsa_pre_window_invalid_reason reason;
    enum expose_qmi_imsa_pre_window_failed_check failed_check;

    switch (receive_result) {
    case IMSA_PRE_RECEIVE_UNEXPECTED_BOOTSTRAP_BIND_RESPONSE:
    case IMSA_PRE_RECEIVE_UNEXPECTED_BOOTSTRAP_INDICATIONS_RESPONSE:
    case IMSA_PRE_RECEIVE_UNEXPECTED_OTHER_RESPONSE:
    case IMSA_PRE_RECEIVE_UNEXPECTED_PACKET_TYPE:
        reason = EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_UNEXPECTED_RESPONSE;
        failed_check = EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_UNEXPECTED_RESPONSE;
        break;
    case IMSA_PRE_RECEIVE_REGISTRATION_RESPONSE:
        reason = EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_REGISTRATION_RESPONSE;
        failed_check = EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REGISTRATION_RESPONSE;
        break;
    case IMSA_PRE_RECEIVE_REGISTRATION_MISSING:
        reason = EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_REGISTRATION_MISSING;
        failed_check = EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REGISTRATION_MISSING;
        break;
    case IMSA_PRE_RECEIVE_REGISTRATION_NONZERO:
        reason = EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_REGISTRATION_NONZERO;
        failed_check = EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REGISTRATION_NONZERO;
        break;
    case IMSA_PRE_RECEIVE_LATE_RESPONSE:
        reason = EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_DEADLINE;
        failed_check = boundary ==
                EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_REQUEST_WINDOW ?
            EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REQUEST_WINDOW_DEADLINE :
            EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_SLOT_END_DEADLINE;
        break;
    case IMSA_PRE_RECEIVE_INVALID_ARGUMENT:
        reason = EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_INTERNAL_CONTRACT;
        failed_check = EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_INTERNAL_CONTRACT;
        break;
    case IMSA_PRE_RECEIVE_STOPPED:
    case IMSA_PRE_RECEIVE_TRANSPORT:
    case IMSA_PRE_RECEIVE_PEER_MISMATCH:
    case IMSA_PRE_RECEIVE_PACKET_OVERSIZE:
    case IMSA_PRE_RECEIVE_WIRE_INVALID:
    case IMSA_PRE_RECEIVE_UNEXPECTED_INDICATION:
    case IMSA_PRE_RECEIVE_INDICATION_CAP:
    case IMSA_PRE_RECEIVE_EMPTY:
    case IMSA_PRE_RECEIVE_CONSUMED:
    default:
        reason = EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_IMSA_DRAIN;
        failed_check = boundary ==
                EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_REQUEST_WINDOW ?
            EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REQUEST_WINDOW_RX :
            EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_SLOT_END_RX;
        break;
    }
    return report_imsa_pre_window_invalid(strategy, (int)slot, boundary,
        reason, failed_check, progress);
}

static int drain_imsa_pre_window_wds(
        struct qmi_client *ims_wds_client,
        struct expose_qmi_wds_connected_observation *observation,
        enum expose_qmi_imsa_pre_window_strategy strategy,
        int attempt, enum expose_qmi_imsa_pre_window_boundary boundary,
        struct expose_qmi_imsa_pre_window_progress *progress) {
    const char *boundary_name =
        expose_qmi_imsa_pre_window_boundary_name(boundary);
    int result;

    if (ims_wds_client == NULL || observation == NULL || progress == NULL ||
            boundary_name == NULL)
        return report_imsa_pre_window_invalid(strategy, attempt, boundary,
            EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_OBSERVER,
            EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_INTERNAL_CONTRACT, progress);
    result = validate_ims_wds_continuity_nowait(ims_wds_client, observation,
        "pre-window", attempt, boundary_name);
    if (result == 0) {
        progress->ims_wds_drains++;
        return 0;
    }
    return report_imsa_pre_window_invalid(strategy, attempt, boundary,
        observation->failed ?
            EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_WDS_CONTINUITY :
            EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_WDS_DRAIN,
        boundary == EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_ENTRY ?
            (observation->failed ?
                EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_ENTRY_WDS_CONTINUITY :
                EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_ENTRY_WDS_DRAIN) :
            (observation->failed ?
                EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_CUTOFF_WDS_CONTINUITY :
                EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_CUTOFF_WDS_DRAIN),
        progress);
}

static enum expose_qmi_imsa_pre_window_strategy
compiled_imsa_pre_window_strategy(void) {
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUERY
    return EXPOSE_QMI_IMSA_PRE_WINDOW_QUERY_REGISTRATION;
#else
    return EXPOSE_QMI_IMSA_PRE_WINDOW_QUIET_RX;
#endif
}

static int run_imsa_pre_window(
        struct qmi_client *imsa_client,
        struct qmi_client *ims_wds_client,
        struct expose_qmi_wds_connected_observation *observation) {
    const enum expose_qmi_imsa_pre_window_strategy strategy =
        compiled_imsa_pre_window_strategy();
    const char *strategy_name =
        expose_qmi_imsa_pre_window_strategy_name(strategy);
    struct expose_qmi_imsa_pre_window_progress progress = { 0 };
    struct imsa_pre_slot_observation entry_observation = { 0 };
    uint16_t initial_imsa_transaction;
    uint16_t initial_wds_transaction;
    int64_t origin_ms;
    unsigned int slot;
    enum imsa_pre_receive_result receive_result;

    progress.imsa_next_transaction = imsa_client == NULL ? 0u :
        imsa_client->transaction;
    progress.ims_wds_next_transaction = ims_wds_client == NULL ? 0u :
        ims_wds_client->transaction;
    if (strategy_name == NULL || imsa_client == NULL ||
            ims_wds_client == NULL || observation == NULL ||
            imsa_client->fd < 0 || ims_wds_client->fd < 0 ||
            imsa_client->transaction !=
                EXPOSE_QMI_IMSA_PRE_WINDOW_INITIAL_TRANSACTION ||
            ims_wds_client->transaction !=
                EXPOSE_QMI_IMSA_PRE_WINDOW_IMS_WDS_TRANSACTION ||
            observation->seen != 1u ||
            observation->current_connected != 1u || observation->failed ||
            observation->transition_seen != 0u)
        return report_imsa_pre_window_invalid(strategy, -1,
            EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_ENTRY,
            EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_INTERNAL_CONTRACT,
            EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_INTERNAL_CONTRACT, &progress);
    initial_imsa_transaction = imsa_client->transaction;
    initial_wds_transaction = ims_wds_client->transaction;

    /* The IMSA queue is closed first.  The WDS entry drain then establishes
     * the untreated bearer baseline, and the very next operation captures t0;
     * logging or a request in that gap would reopen the attribution race.
     * @ref LLP 0157#v17-pre-window-imsa-package-discriminator — bracket the
     * sixty-query treatment with exactly two WDS receive-only observations. */
    receive_result = drain_imsa_pre_nowait(imsa_client,
        EXPOSE_QMI_IMSA_PRE_WINDOW_QUIET_RX, 0u, INT64_MAX,
        &entry_observation);
    if (receive_result != IMSA_PRE_RECEIVE_CONSUMED)
        return report_imsa_pre_entry_drain_invalid(strategy, receive_result,
            entry_observation.indications, &progress);
    progress.imsa_drain_checkpoints = 1u;
    {
        int wds_result = drain_imsa_pre_window_wds(ims_wds_client,
            observation, strategy, -1,
            EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_ENTRY, &progress);

        if (wds_result != 0) return wds_result;
    }
    origin_ms = monotonic_milliseconds();
    if (origin_ms < 0)
        return report_imsa_pre_window_invalid(strategy, -1,
            EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_ENTRY,
            EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_CLOCK,
            EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_ORIGIN_CLOCK, &progress);
    printf("imsa_pre_window phase=entry strategy=%s slots=60 slot_ms=1000 request_deadline_ms=900 max_late_ms=100 window_ms=60000 scheduled_imsa_drain_checkpoints=61 scheduled_ims_wds_drains=2 imsa_drain_checkpoints=1 ims_wds_drains=1 imsa_next_transaction=3 ims_wds_next_transaction=8\n",
        strategy_name);

    for (slot = 0u; slot < EXPOSE_QMI_IMSA_PRE_WINDOW_SLOTS; slot++) {
        struct imsa_pre_slot_observation slot_observation = { 0 };
        uint32_t slot_offset_ms;
        int64_t slot_start_ms;
        int64_t request_deadline_ms;
        int64_t slot_end_ms;
        uint16_t request_transaction = imsa_client->transaction;
        unsigned int completed_before = progress.slots_completed;
        unsigned int request_sent = 0u;

        if (expose_qmi_imsa_pre_window_offset_ms(slot, &slot_offset_ms) != 0 ||
                (slot_start_ms = imsa_pre_deadline(origin_ms,
                    slot_offset_ms)) < 0)
            return report_imsa_pre_window_invalid(strategy, (int)slot,
                EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_SLOT_START,
                EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_CLOCK,
                EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_SLOT_START_CLOCK,
                &progress);
        if (wait_until_imsa_pre_deadline(slot_start_ms) != 0)
            return report_imsa_pre_window_invalid(strategy, (int)slot,
                EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_SLOT_START,
                EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_DEADLINE,
                EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_SLOT_START_DEADLINE,
                &progress);
        if (progress.slots_completed != slot ||
                progress.imsa_drain_checkpoints != slot + 1u ||
                imsa_client->transaction != progress.imsa_next_transaction ||
                ims_wds_client->transaction != initial_wds_transaction)
            return report_imsa_pre_window_invalid(strategy, (int)slot,
                EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_SLOT_START,
                EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_TRANSACTION,
                EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_TRANSACTION, &progress);
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUERY
        if (qmi_send_request_hardened_nowait(imsa_client,
                EXPOSE_QMI_IMSA_REGISTRATION_REQUEST_MESSAGE,
                NULL, 0u, &request_transaction) != 0)
            return report_imsa_pre_window_invalid(strategy, (int)slot,
                EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_SLOT_START,
                EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_REGISTRATION_TRANSPORT,
                EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REGISTRATION_SEND,
                &progress);
        request_sent = 1u;
        progress.imsa_registration_requests++;
        progress.imsa_next_transaction = imsa_client->transaction;
        if (request_transaction != (uint16_t)
                (initial_imsa_transaction + slot) ||
                imsa_client->transaction != (uint16_t)
                    (initial_imsa_transaction + slot + 1u))
            return report_imsa_pre_window_invalid(strategy, (int)slot,
                EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_REQUEST_WINDOW,
                EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_TRANSACTION,
                EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_TRANSACTION, &progress);
#endif
        request_deadline_ms = imsa_pre_deadline(origin_ms,
            slot_offset_ms +
                EXPOSE_QMI_IMSA_PRE_WINDOW_REQUEST_DEADLINE_MS);
        slot_end_ms = imsa_pre_deadline(origin_ms,
            slot_offset_ms + EXPOSE_QMI_IMSA_PRE_WINDOW_SLOT_MS);
        if (request_deadline_ms < 0 || slot_end_ms < 0)
            return report_imsa_pre_window_invalid(strategy, (int)slot,
                EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_REQUEST_WINDOW,
                EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_CLOCK,
                EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_SLOT_START_CLOCK,
                &progress);
        receive_result = pump_imsa_pre_until(imsa_client, strategy,
            request_transaction, request_deadline_ms, request_deadline_ms,
            &slot_observation);
        apply_imsa_pre_slot_observation(&progress, strategy,
            &slot_observation,
            completed_before);
        if (receive_result != IMSA_PRE_RECEIVE_CONSUMED)
            return report_imsa_pre_receive_invalid(strategy, slot,
                EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_REQUEST_WINDOW,
                receive_result, &progress);
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUERY
        if (slot_observation.response_seen != 1u)
            return report_imsa_pre_window_invalid(strategy, (int)slot,
                EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_REQUEST_WINDOW,
                EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_DEADLINE,
                EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REQUEST_WINDOW_DEADLINE,
                &progress);
#endif
        receive_result = pump_imsa_pre_until(imsa_client, strategy,
            request_transaction, request_deadline_ms, slot_end_ms,
            &slot_observation);
        apply_imsa_pre_slot_observation(&progress, strategy,
            &slot_observation,
            completed_before);
        if (receive_result != IMSA_PRE_RECEIVE_CONSUMED)
            return report_imsa_pre_receive_invalid(strategy, slot,
                EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_SLOT_END,
                receive_result, &progress);
        if (wait_until_imsa_pre_deadline(slot_end_ms) != 0)
            return report_imsa_pre_window_invalid(strategy, (int)slot,
                EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_SLOT_END,
                EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_DEADLINE,
                EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_SLOT_END_DEADLINE,
                &progress);
        receive_result = drain_imsa_pre_nowait(imsa_client, strategy,
            request_transaction, request_deadline_ms, &slot_observation);
        apply_imsa_pre_slot_observation(&progress, strategy,
            &slot_observation,
            completed_before);
        if (receive_result != IMSA_PRE_RECEIVE_CONSUMED)
            return report_imsa_pre_receive_invalid(strategy, slot,
                EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_SLOT_END,
                receive_result, &progress);
        /* A full bounded queue can consume the entire +100 ms allowance even
         * though MSG_DONTWAIT itself never blocks.  Re-read the monotonic
         * clock after the drain, before crediting or publishing the slot.
         * @ref LLP 0157#v17-pre-window-imsa-package-discriminator — every
         * boundary includes the work performed by its closing checkpoint. */
        if (wait_until_imsa_pre_deadline(slot_end_ms) != 0)
            return report_imsa_pre_window_invalid(strategy, (int)slot,
                EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_SLOT_END,
                EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_DEADLINE,
                EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_SLOT_END_DEADLINE,
                &progress);
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUERY
        if (slot_observation.response_seen != 1u ||
                slot_observation.response_success != 1u ||
                slot_observation.registration_present != 1u ||
                slot_observation.registration_zero != 1u)
            return report_imsa_pre_window_invalid(strategy, (int)slot,
                EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_SLOT_END,
                EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_INTERNAL_CONTRACT,
                EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_INTERNAL_CONTRACT,
                &progress);
#else
        if (slot_observation.response_seen != 0u)
            return report_imsa_pre_window_invalid(strategy, (int)slot,
                EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_SLOT_END,
                EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_UNEXPECTED_RESPONSE,
                EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_UNEXPECTED_RESPONSE,
                &progress);
#endif
        progress.slots_completed++;
        progress.imsa_drain_checkpoints++;
        if (!expose_qmi_imsa_pre_window_progress_is_exact(strategy, 0u,
                &progress))
            return report_imsa_pre_window_invalid(strategy, (int)slot,
                EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_SLOT_END,
                EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_TRANSACTION,
                EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_TRANSACTION, &progress);
        printf("imsa_pre_window phase=slot strategy=%s slot=%u boundary=slot-end request_sent=%u response_success=%u registration_present=%u registration_zero=%u slots_completed=%u imsa_drain_checkpoints=%u ims_wds_drains=1 imsa_registration_requests=%u imsa_response_successes=%u imsa_registration_present=%u imsa_registration_nonzero=0 imsa_next_transaction=%u ims_wds_next_transaction=8\n",
            strategy_name, slot, request_sent,
            slot_observation.response_success,
            slot_observation.registration_present,
            slot_observation.registration_zero, progress.slots_completed,
            progress.imsa_drain_checkpoints,
            progress.imsa_registration_requests,
            progress.imsa_response_successes,
            progress.imsa_registration_present,
            progress.imsa_next_transaction);
    }

    /* Close every producer-owned progress and transaction invariant while the
     * cutoff is still unobserved.  Once a clean receive-only cutoff advances
     * the WDS count to two, the only externally valid next record is terminal.
     * @ref LLP 0157#v17-pre-window-imsa-package-discriminator — do not relabel
     * post-outcome bookkeeping as a pre-outcome transaction failure. */
    if (!expose_qmi_imsa_pre_window_progress_is_exact(strategy, 0u,
            &progress) ||
            (uint16_t)(imsa_client->transaction -
                initial_imsa_transaction) !=
                progress.imsa_registration_requests ||
            ims_wds_client->transaction != initial_wds_transaction)
        return report_imsa_pre_window_invalid(strategy, 60,
            EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_WINDOW_END,
            EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_TRANSACTION,
            EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_TRANSACTION, &progress);
    {
        int64_t cutoff_ms = imsa_pre_deadline(origin_ms,
            EXPOSE_QMI_IMSA_PRE_WINDOW_WINDOW_MS);
        int wds_result;

        if (cutoff_ms < 0)
            return report_imsa_pre_window_invalid(strategy, 60,
                EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_WINDOW_END,
                EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_CLOCK,
                EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_CUTOFF_CLOCK, &progress);
        if (wait_until_imsa_pre_deadline(cutoff_ms) != 0)
            return report_imsa_pre_window_invalid(strategy, 60,
                EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_WINDOW_END,
                EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_CLOCK,
                EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_CUTOFF_CLOCK, &progress);
        wds_result = drain_imsa_pre_window_wds(ims_wds_client, observation,
            strategy, 60, EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_WINDOW_END,
            &progress);
        if (wds_result != 0) return wds_result;
    }
    printf("imsa_pre_window phase=terminal strategy=%s slot=60 boundary=window-end result=complete pre_window_status=0 slots_completed=60 imsa_drain_checkpoints=61 ims_wds_drains=2 imsa_registration_requests=%u imsa_response_successes=%u imsa_registration_present=%u imsa_registration_nonzero=0 imsa_transaction_delta=%u ims_wds_transaction_delta=0 imsa_next_transaction=%u ims_wds_next_transaction=8\n",
        strategy_name, progress.imsa_registration_requests,
        progress.imsa_response_successes,
        progress.imsa_registration_present,
        progress.imsa_registration_requests,
        progress.imsa_next_transaction);
    {
        int64_t post_delay_ms = imsa_pre_deadline(origin_ms,
            EXPOSE_QMI_IMSA_PRE_WINDOW_POST_DELAY_OFFSET_MS);

        if (post_delay_ms < 0)
            return report_imsa_pre_window_invalid(strategy, 60,
                EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_POST_DELAY,
                EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_CLOCK,
                EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_POST_DELAY_CLOCK,
                &progress);
        if (wait_until_imsa_pre_deadline(post_delay_ms) != 0)
            return report_imsa_pre_window_invalid(strategy, 60,
                EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_POST_DELAY,
                EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_DEADLINE,
                EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_POST_DELAY_DEADLINE,
                &progress);
    }
    printf("imsa_pre_window phase=post-delay strategy=%s delay_ms=8000 result=complete imsa_next_transaction=%u ims_wds_next_transaction=8\n",
        strategy_name, progress.imsa_next_transaction);
    return 0;
}

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE
enum nas_auto_register_receive_result {
    NAS_AUTO_REGISTER_RECEIVE_OK = 0,
    NAS_AUTO_REGISTER_RECEIVE_STOPPED,
    NAS_AUTO_REGISTER_RECEIVE_TRANSPORT,
    NAS_AUTO_REGISTER_RECEIVE_PEER_MISMATCH,
    NAS_AUTO_REGISTER_RECEIVE_PACKET_OVERSIZE,
    NAS_AUTO_REGISTER_RECEIVE_WIRE_INVALID,
    NAS_AUTO_REGISTER_RECEIVE_UNEXPECTED_RESPONSE,
    NAS_AUTO_REGISTER_RECEIVE_UNEXPECTED_PACKET_TYPE,
    NAS_AUTO_REGISTER_RECEIVE_INDICATION_CAP,
    NAS_AUTO_REGISTER_RECEIVE_RESPONSE_STATUS,
    NAS_AUTO_REGISTER_RECEIVE_RESPONSE_SHAPE,
    NAS_AUTO_REGISTER_RECEIVE_SERVING_STATE,
    NAS_AUTO_REGISTER_RECEIVE_DEADLINE,
};

static enum expose_qmi_nas_auto_register_strategy
compiled_nas_auto_register_strategy(void) {
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_SEND_ONCE
    return EXPOSE_QMI_NAS_AUTO_REGISTER_SEND_ONCE;
#elif defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_OMIT)
    return EXPOSE_QMI_NAS_AUTO_REGISTER_OMIT;
#elif defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_POLL24)
    return EXPOSE_QMI_NAS_AUTO_REGISTER_POLL_TAIL_24;
#elif defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_RESERVE24)
    return EXPOSE_QMI_NAS_AUTO_REGISTER_RESERVE_TAIL_24;
#else
#error "the common NAS package has no compiled strategy"
#endif
}

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE
struct ims_link_liveness_runtime {
    int fd;
    unsigned int ifindex;
    struct in6_addr source;
    uint8_t packet[EXPOSE_QMI_IMS_LINK_LIVENESS_PACKET_SIZE];
    size_t packet_length;
    int64_t pulse_ms;
    uint32_t action_origin_offset_ms;
    struct expose_qmi_ims_link_liveness_progress progress;
};

static struct ims_link_liveness_runtime ims_link_liveness_runtime = {
    .fd = -1,
};

static enum expose_qmi_ims_link_liveness_strategy
compiled_ims_link_liveness_strategy(void) {
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_RESERVE_LATE_RS_ONCE
    return EXPOSE_QMI_IMS_LINK_LIVENESS_RESERVE_LATE_RS_ONCE;
#elif defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_SEND_LATE_RS_ONCE)
    return EXPOSE_QMI_IMS_LINK_LIVENESS_SEND_LATE_RS_ONCE;
#else
#error "the common IMS link-liveness package has no compiled strategy"
#endif
}

static void close_ims_link_liveness_socket_quiet(void) {
    if (ims_link_liveness_runtime.fd >= 0) {
        int fd = ims_link_liveness_runtime.fd;

        ims_link_liveness_runtime.fd = -1;
        (void)close(fd);
    }
}
#endif

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE
struct ims_wds_second_start_runtime {
    unsigned int status;
    enum expose_qmi_ims_wds_second_start_rejection_class rejection_class;
    struct expose_qmi_ims_wds_second_start_progress progress;
};

static struct ims_wds_second_start_runtime ims_wds_second_start_runtime = {
    .status = EXPOSE_QMI_IMS_WDS_SECOND_START_NOT_ATTEMPTED,
    .rejection_class =
        EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_NOT_APPLICABLE,
};

static enum expose_qmi_ims_wds_second_start_strategy
compiled_ims_wds_second_start_strategy(void) {
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_RESERVE
    return EXPOSE_QMI_IMS_WDS_SECOND_START_RESERVE;
#elif defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_SEND_ONCE)
    return EXPOSE_QMI_IMS_WDS_SECOND_START_SEND_ONCE;
#else
#error "the common IMS WDS second-Start package has no compiled strategy"
#endif
}
#endif

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE
struct nas_owner_lifetime_runtime {
    struct qmi_client retained_client;
    unsigned int cutoff_terminal;
    unsigned int status;
    enum expose_qmi_nas_auto_register_cellular_done_action_state action_state;
    struct expose_qmi_nas_owner_lifetime_progress progress;
};

static struct nas_owner_lifetime_runtime nas_owner_lifetime_runtime = {
    .retained_client = { .fd = -1 },
    .status = EXPOSE_QMI_NAS_OWNER_LIFETIME_NOT_ATTEMPTED,
    .action_state =
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_BEFORE_PREFIX,
};

static enum expose_qmi_nas_owner_lifetime_strategy
compiled_nas_owner_lifetime_strategy(void) {
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF
    return EXPOSE_QMI_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF;
#elif defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_RETAIN_THROUGH_CONTINUITY)
    return EXPOSE_QMI_NAS_OWNER_LIFETIME_RETAIN_THROUGH_CONTINUITY;
#else
#error "the common NAS owner-lifetime package has no compiled strategy"
#endif
}

/* Linux close(2) must never be retried after an error: the descriptor number
 * may already have been released.  Detach it before the sole call so every
 * success, invalid, and final-cleanup path remains exact-once. */
static int close_nas_owner_fd_once(int *fd) {
    int detached;

    if (fd == NULL || *fd < 0) return -1;
    detached = *fd;
    *fd = -1;
    return close(detached);
}

static void cleanup_nas_owner_lifetime_quiet(struct qmi_client *local_owner) {
    if (local_owner != NULL && local_owner->fd >= 0)
        (void)close_nas_owner_fd_once(&local_owner->fd);
    if (nas_owner_lifetime_runtime.retained_client.fd >= 0)
        (void)close_nas_owner_fd_once(
            &nas_owner_lifetime_runtime.retained_client.fd);
}

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF
static int close_nas_owner_at_cutoff_once(struct qmi_client *client) {
    return client == NULL ? -1 : close_nas_owner_fd_once(&client->fd);
}
#endif

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_RETAIN_THROUGH_CONTINUITY
static int retain_nas_owner_through_continuity(struct qmi_client *client) {
    if (client == NULL || client->fd < 0 || client->transaction !=
            EXPOSE_QMI_NAS_AUTO_REGISTER_FINAL_TRANSACTION ||
            nas_owner_lifetime_runtime.retained_client.fd >= 0)
        return -1;
    nas_owner_lifetime_runtime.retained_client = *client;
    memset(client, 0, sizeof(*client));
    client->fd = -1;
    return 0;
}

static int release_retained_nas_owner_after_continuity_once(void) {
    return close_nas_owner_fd_once(
        &nas_owner_lifetime_runtime.retained_client.fd);
}
#endif

static int report_nas_owner_lifetime_invalid(
        enum expose_qmi_nas_owner_lifetime_boundary boundary,
        enum expose_qmi_nas_owner_lifetime_invalid_reason reason,
        enum expose_qmi_nas_owner_lifetime_failed_check failed_check,
        unsigned int status) {
    const enum expose_qmi_nas_owner_lifetime_strategy strategy =
        compiled_nas_owner_lifetime_strategy();
    const char *strategy_name =
        expose_qmi_nas_owner_lifetime_strategy_name(strategy);
    const char *boundary_name =
        expose_qmi_nas_owner_lifetime_boundary_name(boundary);
    const char *reason_name =
        expose_qmi_nas_owner_lifetime_invalid_reason_name(reason);
    const char *failed_check_name =
        expose_qmi_nas_owner_lifetime_failed_check_name(failed_check);
    int slot = boundary ==
        EXPOSE_QMI_NAS_OWNER_LIFETIME_BOUNDARY_CUTOFF_ACTION ? 7 : -1;

    if (strategy_name == NULL || boundary_name == NULL || reason_name == NULL ||
            failed_check_name == NULL ||
            !expose_qmi_nas_owner_lifetime_invalid_tuple_is_exact(strategy,
                boundary, reason, failed_check, status,
                &nas_owner_lifetime_runtime.progress))
        return EXPOSE_QMI_NAS_OWNER_LIFETIME_INFRASTRUCTURE_INVALID;
    nas_owner_lifetime_runtime.status = status;
    nas_owner_lifetime_runtime.action_state = boundary ==
            EXPOSE_QMI_NAS_OWNER_LIFETIME_BOUNDARY_CUTOFF_ACTION ?
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_OWNER_CUTOFF :
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_OWNER_RELEASE;
    printf("nas_owner_lifetime phase=invalid strategy=%s slot=%d boundary=%s reason=%s failed_check=%s owner_lifetime_status=%u nas_requests_sent=5 nas_responses=5 nas_transactions_reserved=25 nas_slots_completed=7 nas_drain_checkpoints=15 nas_next_transaction=31 ims_wds_next_transaction=%u imsa_next_transaction=3 action_origin_age_ms=63000 action_deadline_ms=100 deadline_met=%u entry_wds_drains=%u owner_closed_at_cutoff=%u owner_retained_at_cutoff=%u owner_released_after_continuity=%u total_close_calls=%u\n",
        strategy_name, slot, boundary_name, reason_name, failed_check_name,
        status, EXPOSE_QMI_IMS_WDS_POST_NAS_ACTION_TRANSACTION,
        nas_owner_lifetime_runtime.progress.deadline_met,
        nas_owner_lifetime_runtime.progress.entry_wds_drains,
        nas_owner_lifetime_runtime.progress.owner_closed_at_cutoff,
        nas_owner_lifetime_runtime.progress.owner_retained_at_cutoff,
        nas_owner_lifetime_runtime.progress.owner_released_after_continuity,
        nas_owner_lifetime_runtime.progress.total_close_calls);
    return (int)status;
}
#endif

/* This formatter is stdout-only.  Its caller passes a projection produced by
 * the pure wire-header classifier; no raw status, identifier, packet, errno,
 * timing, or counter can enter the record.
 *
 * @ref LLP 0157#images-155-and-156-results-and-v23-nas-tail-query-discriminator
 * — retain the historical closed grammar when the v26 guard is absent.
 * @ref LLP 0157#v26-c0-plus110-late-ims-router-solicitation-discriminator
 * — the v26 projection adds only the terminal liveness status.
 * @ref LLP 0157#v29-a0-plus63000-nas-owner-lifetime-discriminator — the
 * outer v29 projection inserts the owner-lifetime status after liveness.
 * @ref LLP 0157#v30-a0-plus46000-accepted-second-same-owner-ims-wds-start-discriminator
 * — the v30 projection adds the accepted second-Start status only.
 */
static void report_nas_auto_register_cellular_done_invalid(
        const struct expose_qmi_nas_auto_register_cellular_done_projection
            *projection) {
    const char *strategy = expose_qmi_nas_auto_register_strategy_name(
        compiled_nas_auto_register_strategy());
    const char *failed_gate =
        expose_qmi_nas_auto_register_cellular_done_gate_name(
            projection->failed_gate);
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_PRE_WINDOW_ENTRY_BLOCKER
    const char *pre_window_entry_blocker =
        expose_qmi_nas_auto_register_pre_window_entry_blocker_name(
            projection->pre_window_entry_blocker);
#endif
    const char *action_state =
        expose_qmi_nas_auto_register_cellular_done_action_state_name(
            projection->action_state);
    const char *continuity_state =
        expose_qmi_nas_auto_register_cellular_done_continuity_state_name(
            projection->continuity_state);
    const char *continuity_result =
        expose_qmi_nas_auto_register_cellular_done_continuity_result_name(
            projection->continuity_result);
    const char *fixed_failure =
        expose_qmi_nas_auto_register_cellular_done_fixed_failure_name(
            projection->cellular_fixed_failure);

    if (strategy == NULL || failed_gate == NULL ||
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_PRE_WINDOW_ENTRY_BLOCKER
            pre_window_entry_blocker == NULL ||
#endif
            action_state == NULL ||
            continuity_state == NULL || continuity_result == NULL ||
            fixed_failure == NULL)
        return;
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE
    printf(EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_MARKER
        " strategy=%s failed_gate=%s pre_window_entry_blocker=%s action_state=%s action_slots_completed=%u continuity_state=%s continuity_result=%s readiness_slots_completed=%u dms_success=%u imsa_pre_window_status=%u post_general_wds_success=%u nas_action_status=%u ims_link_liveness_status=%u nas_owner_lifetime_status=%u ims_wds_second_start_status=%u nas_continuity_status=%u nas_readiness_status=%u nas_serving_observation=%u nas_legacy_registration_one=%u expected_nas_legacy_registration_one=%u cellular_fixed_failure=%s\n",
        strategy, failed_gate, pre_window_entry_blocker, action_state,
        projection->action_slots_completed, continuity_state,
        continuity_result, projection->readiness_slots_completed,
        projection->dms_success, projection->imsa_pre_window_status,
        projection->post_general_wds_success,
        projection->nas_action_status,
        projection->ims_link_liveness_status,
        projection->nas_owner_lifetime_status,
        projection->ims_wds_second_start_status,
        projection->nas_continuity_status,
        projection->nas_readiness_status,
        projection->nas_serving_observation,
        projection->nas_legacy_registration_one,
        projection->expected_nas_legacy_registration_one, fixed_failure);
#elif defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE)
    printf(EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_MARKER
        " strategy=%s failed_gate=%s pre_window_entry_blocker=%s action_state=%s action_slots_completed=%u continuity_state=%s continuity_result=%s readiness_slots_completed=%u dms_success=%u imsa_pre_window_status=%u post_general_wds_success=%u nas_action_status=%u ims_link_liveness_status=%u nas_owner_lifetime_status=%u nas_continuity_status=%u nas_readiness_status=%u nas_serving_observation=%u nas_legacy_registration_one=%u expected_nas_legacy_registration_one=%u cellular_fixed_failure=%s\n",
        strategy, failed_gate, pre_window_entry_blocker, action_state,
        projection->action_slots_completed, continuity_state,
        continuity_result, projection->readiness_slots_completed,
        projection->dms_success, projection->imsa_pre_window_status,
        projection->post_general_wds_success,
        projection->nas_action_status,
        projection->ims_link_liveness_status,
        projection->nas_owner_lifetime_status,
        projection->nas_continuity_status,
        projection->nas_readiness_status,
        projection->nas_serving_observation,
        projection->nas_legacy_registration_one,
        projection->expected_nas_legacy_registration_one, fixed_failure);
#elif defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE)
    printf(EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_MARKER
        " strategy=%s failed_gate=%s pre_window_entry_blocker=%s action_state=%s action_slots_completed=%u continuity_state=%s continuity_result=%s readiness_slots_completed=%u dms_success=%u imsa_pre_window_status=%u post_general_wds_success=%u nas_action_status=%u ims_link_liveness_status=%u nas_continuity_status=%u nas_readiness_status=%u nas_serving_observation=%u nas_legacy_registration_one=%u expected_nas_legacy_registration_one=%u cellular_fixed_failure=%s\n",
        strategy, failed_gate, pre_window_entry_blocker, action_state,
        projection->action_slots_completed, continuity_state,
        continuity_result, projection->readiness_slots_completed,
        projection->dms_success, projection->imsa_pre_window_status,
        projection->post_general_wds_success,
        projection->nas_action_status,
        projection->ims_link_liveness_status,
        projection->nas_continuity_status,
        projection->nas_readiness_status,
        projection->nas_serving_observation,
        projection->nas_legacy_registration_one,
        projection->expected_nas_legacy_registration_one, fixed_failure);
#elif defined(EXPOSE_RUNG17B_DIAGNOSTIC_PRE_WINDOW_ENTRY_BLOCKER)
    printf(EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_MARKER
        " strategy=%s failed_gate=%s pre_window_entry_blocker=%s action_state=%s action_slots_completed=%u continuity_state=%s continuity_result=%s readiness_slots_completed=%u dms_success=%u imsa_pre_window_status=%u post_general_wds_success=%u nas_action_status=%u nas_continuity_status=%u nas_readiness_status=%u nas_serving_observation=%u nas_legacy_registration_one=%u expected_nas_legacy_registration_one=%u cellular_fixed_failure=%s\n",
        strategy, failed_gate, pre_window_entry_blocker, action_state,
        projection->action_slots_completed, continuity_state,
        continuity_result, projection->readiness_slots_completed,
        projection->dms_success, projection->imsa_pre_window_status,
        projection->post_general_wds_success,
        projection->nas_action_status, projection->nas_continuity_status,
        projection->nas_readiness_status,
        projection->nas_serving_observation,
        projection->nas_legacy_registration_one,
        projection->expected_nas_legacy_registration_one, fixed_failure);
#else
    printf(EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_MARKER
        " strategy=%s failed_gate=%s action_state=%s action_slots_completed=%u continuity_state=%s continuity_result=%s readiness_slots_completed=%u dms_success=%u imsa_pre_window_status=%u post_general_wds_success=%u nas_action_status=%u nas_continuity_status=%u nas_readiness_status=%u nas_serving_observation=%u nas_legacy_registration_one=%u expected_nas_legacy_registration_one=%u cellular_fixed_failure=%s\n",
        strategy, failed_gate, action_state,
        projection->action_slots_completed, continuity_state,
        continuity_result, projection->readiness_slots_completed,
        projection->dms_success, projection->imsa_pre_window_status,
        projection->post_general_wds_success,
        projection->nas_action_status, projection->nas_continuity_status,
        projection->nas_readiness_status,
        projection->nas_serving_observation,
        projection->nas_legacy_registration_one,
        projection->expected_nas_legacy_registration_one, fixed_failure);
#endif
}

static int64_t nas_auto_register_deadline(int64_t origin_ms,
        uint32_t offset_ms) {
    if (origin_ms < 0 || origin_ms > INT64_MAX - (int64_t)offset_ms) {
        errno = EINVAL;
        return -1;
    }
    return origin_ms + (int64_t)offset_ms;
}

static int wait_until_nas_auto_register_deadline(int64_t deadline_ms) {
    struct timespec deadline;
    int64_t now;
    int wait_result;

    if (deadline_ms < 0 || deadline_ms > INT64_MAX -
            (int64_t)EXPOSE_QMI_NAS_AUTO_REGISTER_MAX_LATE_MS) {
        errno = EINVAL;
        return -1;
    }
    now = monotonic_milliseconds();
    if (now < 0) return -1;
    if (now > deadline_ms +
            (int64_t)EXPOSE_QMI_NAS_AUTO_REGISTER_MAX_LATE_MS) {
        errno = ETIMEDOUT;
        return -1;
    }
    deadline.tv_sec = (time_t)(deadline_ms / 1000);
    deadline.tv_nsec = (long)(deadline_ms % 1000) * 1000000L;
    while (now < deadline_ms) {
        wait_result = clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME,
            &deadline, NULL);
        if (wait_result == EINTR) {
            if (qmi_stop_requested) {
                errno = ECANCELED;
                return -1;
            }
            now = monotonic_milliseconds();
            if (now < 0) return -1;
            continue;
        }
        if (wait_result != 0) {
            errno = wait_result;
            return -1;
        }
        now = monotonic_milliseconds();
        if (now < 0) return -1;
    }
    if (now > deadline_ms +
            (int64_t)EXPOSE_QMI_NAS_AUTO_REGISTER_MAX_LATE_MS) {
        errno = ETIMEDOUT;
        return -1;
    }
    return 0;
}

static enum nas_auto_register_receive_result consume_nas_auto_register_packet(
        struct qmi_client *client, uint16_t expected_transaction,
        uint16_t expected_message, unsigned int expect_response,
        unsigned int require_serving, unsigned int *response_seen,
        uint8_t *registration_state,
        struct expose_qmi_nas_auto_register_progress *progress) {
    uint8_t packet[8192];
    struct sockaddr_qrtr sender;
    socklen_t sender_length = sizeof(sender);
    struct qmi_header *header;
    ssize_t length;

    if (client == NULL || client->fd < 0 || expect_response > 1u ||
            require_serving > 1u || response_seen == NULL ||
            progress == NULL) {
        errno = EINVAL;
        return NAS_AUTO_REGISTER_RECEIVE_TRANSPORT;
    }
    for (;;) {
        memset(&sender, 0, sizeof(sender));
        sender_length = sizeof(sender);
        length = recvfrom(client->fd, packet, sizeof(packet),
            MSG_DONTWAIT | MSG_TRUNC, (struct sockaddr *)&sender,
            &sender_length);
        if (length >= 0) break;
        if (errno == EINTR && !qmi_stop_requested) continue;
        if (errno == EAGAIN || errno == EWOULDBLOCK)
            return NAS_AUTO_REGISTER_RECEIVE_OK;
        return errno == EINTR && qmi_stop_requested ?
            NAS_AUTO_REGISTER_RECEIVE_STOPPED :
            NAS_AUTO_REGISTER_RECEIVE_TRANSPORT;
    }
    if (sender_length < sizeof(sender) ||
            sender.sq_family != AF_QIPCRTR ||
            sender.sq_node != client->node || sender.sq_port != client->port)
        return NAS_AUTO_REGISTER_RECEIVE_PEER_MISMATCH;
    if ((size_t)length > sizeof(packet))
        return NAS_AUTO_REGISTER_RECEIVE_PACKET_OVERSIZE;
    if (expose_qmi_wire_validate(packet, (size_t)length) != 0)
        return NAS_AUTO_REGISTER_RECEIVE_WIRE_INVALID;
    header = (struct qmi_header *)packet;
    if (header->type == 4u) {
        if (progress->nas_indications_consumed >=
                EXPOSE_QMI_NAS_AUTO_REGISTER_RECEIVE_CAP)
            return NAS_AUTO_REGISTER_RECEIVE_INDICATION_CAP;
        progress->nas_indications_consumed++;
        return NAS_AUTO_REGISTER_RECEIVE_OK;
    }
    if (header->type != 2u)
        return NAS_AUTO_REGISTER_RECEIVE_UNEXPECTED_PACKET_TYPE;
    if (expect_response == 0u || *response_seen != 0u ||
            get_le16(&header->transaction) != expected_transaction ||
            get_le16(&header->message) != expected_message)
        return NAS_AUTO_REGISTER_RECEIVE_UNEXPECTED_RESPONSE;
    switch (expose_qmi_nas_auto_register_response(packet, (size_t)length,
            expected_transaction, expected_message, require_serving,
            registration_state)) {
    case EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_SUCCESS:
        *response_seen = 1u;
        return NAS_AUTO_REGISTER_RECEIVE_OK;
    case EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_STATUS:
        return NAS_AUTO_REGISTER_RECEIVE_RESPONSE_STATUS;
    case EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_SERVING_ENUM:
        return NAS_AUTO_REGISTER_RECEIVE_SERVING_STATE;
    case EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_WIRE:
    case EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_SERVING_MISSING:
    case EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_SERVING_DUPLICATE:
    case EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_SERVING_MALFORMED:
    default:
        return NAS_AUTO_REGISTER_RECEIVE_RESPONSE_SHAPE;
    }
}

static enum nas_auto_register_receive_result pump_nas_auto_register_until(
        struct qmi_client *client, int64_t deadline_ms,
        uint16_t expected_transaction, uint16_t expected_message,
        unsigned int expect_response, unsigned int require_serving,
        unsigned int *response_seen, uint8_t *registration_state,
        struct expose_qmi_nas_auto_register_progress *progress) {
    for (;;) {
        struct pollfd pollfd = { .fd = client == NULL ? -1 : client->fd,
            .events = POLLIN };
        int64_t now = monotonic_milliseconds();
        int64_t remaining;
        int ready;
        enum nas_auto_register_receive_result result;

        if (client == NULL || response_seen == NULL || progress == NULL)
            return NAS_AUTO_REGISTER_RECEIVE_TRANSPORT;
        if (now < 0) return NAS_AUTO_REGISTER_RECEIVE_TRANSPORT;
        if (now >= deadline_ms)
            return now <= deadline_ms +
                    (int64_t)EXPOSE_QMI_NAS_AUTO_REGISTER_MAX_LATE_MS ?
                NAS_AUTO_REGISTER_RECEIVE_OK :
                NAS_AUTO_REGISTER_RECEIVE_DEADLINE;
        remaining = deadline_ms - now;
        ready = poll(&pollfd, 1,
            remaining > INT_MAX ? INT_MAX : (int)remaining);
        if (ready < 0) {
            if (errno == EINTR && !qmi_stop_requested) continue;
            return errno == EINTR && qmi_stop_requested ?
                NAS_AUTO_REGISTER_RECEIVE_STOPPED :
                NAS_AUTO_REGISTER_RECEIVE_TRANSPORT;
        }
        if (ready == 0) continue;
        if ((pollfd.revents & (POLLERR | POLLHUP | POLLNVAL)) != 0 ||
                (pollfd.revents & POLLIN) == 0)
            return NAS_AUTO_REGISTER_RECEIVE_TRANSPORT;
        result = consume_nas_auto_register_packet(client,
            expected_transaction, expected_message, expect_response,
            require_serving, response_seen, registration_state, progress);
        if (result != NAS_AUTO_REGISTER_RECEIVE_OK) return result;
        if (expect_response != 0u && *response_seen != 0u) {
            now = monotonic_milliseconds();
            if (now < 0) return NAS_AUTO_REGISTER_RECEIVE_TRANSPORT;
            return now <= deadline_ms ? result :
                NAS_AUTO_REGISTER_RECEIVE_DEADLINE;
        }
    }
}

static enum nas_auto_register_receive_result drain_nas_auto_register_nowait(
        struct qmi_client *client,
        struct expose_qmi_nas_auto_register_progress *progress) {
    unsigned int response_seen = 0u;

    for (;;) {
        struct pollfd pollfd = { .fd = client == NULL ? -1 : client->fd,
            .events = POLLIN };
        enum nas_auto_register_receive_result result;
        int ready;

        if (client == NULL || progress == NULL)
            return NAS_AUTO_REGISTER_RECEIVE_TRANSPORT;
        ready = poll(&pollfd, 1, 0);
        if (ready < 0) {
            if (errno == EINTR && !qmi_stop_requested) continue;
            return errno == EINTR && qmi_stop_requested ?
                NAS_AUTO_REGISTER_RECEIVE_STOPPED :
                NAS_AUTO_REGISTER_RECEIVE_TRANSPORT;
        }
        if (ready == 0) return NAS_AUTO_REGISTER_RECEIVE_OK;
        if ((pollfd.revents & (POLLERR | POLLHUP | POLLNVAL)) != 0 ||
                (pollfd.revents & POLLIN) == 0)
            return NAS_AUTO_REGISTER_RECEIVE_TRANSPORT;
        result = consume_nas_auto_register_packet(client, 0u, 0u, 0u, 0u,
            &response_seen, NULL, progress);
        if (result != NAS_AUTO_REGISTER_RECEIVE_OK) return result;
    }
}

static void close_nas_auto_register_owner(struct qmi_client *client,
        struct expose_qmi_nas_auto_register_progress *progress) {
    if (client != NULL && client->fd >= 0) {
        close(client->fd);
        client->fd = -1;
        if (progress != NULL) progress->owner_closed = 1u;
    }
}

static int report_nas_auto_register_invalid(
        struct qmi_client *client,
        enum expose_qmi_nas_auto_register_strategy strategy, int slot,
        enum expose_qmi_nas_auto_register_boundary boundary,
        enum expose_qmi_nas_auto_register_invalid_reason reason,
        enum expose_qmi_nas_auto_register_failed_check failed_check,
        struct expose_qmi_nas_auto_register_progress *progress) {
    const char *strategy_name =
        expose_qmi_nas_auto_register_strategy_name(strategy);
    const char *boundary_name =
        expose_qmi_nas_auto_register_boundary_name(boundary);
    const char *reason_name =
        expose_qmi_nas_auto_register_invalid_reason_name(reason);
    const char *failed_check_name =
        expose_qmi_nas_auto_register_failed_check_name(failed_check);
    unsigned int status =
        reason == EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_WDS_CONTINUITY ?
        EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_PRETREATMENT_SEMANTIC_LOSS :
        EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_INFRASTRUCTURE_INVALID;

    if (progress == NULL || strategy_name == NULL || boundary_name == NULL ||
            reason_name == NULL || failed_check_name == NULL)
        return EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_INFRASTRUCTURE_INVALID;
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE
    close_ims_link_liveness_socket_quiet();
#endif
    close_nas_auto_register_owner(client, progress);
    printf("nas_auto_register phase=invalid strategy=%s slot=%d boundary=%s reason=%s failed_check=%s action_window_status=%u nas_requests_sent=%u nas_responses=%u nas_transactions_reserved=%u nas_slots_completed=%u nas_drain_checkpoints=%u nas_indications_consumed=%u nas_legacy_registration_one=%u nas_next_transaction=%u owner_closed=%u ims_wds_drains=%u imsa_drain_checkpoints=%u ims_wds_next_transaction=%u imsa_next_transaction=%u\n",
        strategy_name, slot, boundary_name, reason_name, failed_check_name,
        status, progress->nas_requests_sent, progress->nas_responses,
        progress->nas_transactions_reserved, progress->nas_slots_completed,
        progress->nas_drain_checkpoints, progress->nas_indications_consumed,
        progress->nas_legacy_registration_one,
        progress->nas_next_transaction, progress->owner_closed,
        progress->ims_wds_drains, progress->imsa_drain_checkpoints,
        progress->ims_wds_next_transaction, progress->imsa_next_transaction);
    return (int)status;
}

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE
static int ims_link_liveness_interface_ready(unsigned int expected_ifindex,
        unsigned int *ifindex) {
    struct ifreq request;
    unsigned int current_ifindex;
    int fd;
    int result = -1;

    if (ifindex == NULL) {
        errno = EINVAL;
        return -1;
    }
    current_ifindex = if_nametoindex(CELLULAR_IMS_INTERFACE);
    if (current_ifindex == 0u ||
            (expected_ifindex != 0u && current_ifindex != expected_ifindex)) {
        errno = ENODEV;
        return -1;
    }
    fd = socket(AF_INET6, SOCK_DGRAM | SOCK_CLOEXEC, 0);
    if (fd < 0) return -1;
    memset(&request, 0, sizeof(request));
    snprintf(request.ifr_name, sizeof(request.ifr_name), "%s",
        CELLULAR_IMS_INTERFACE);
    if (ioctl(fd, SIOCGIFFLAGS, &request) == 0 &&
            (request.ifr_flags & IFF_UP) != 0)
        result = 0;
    else if (errno == 0)
        errno = ENETDOWN;
    if (close(fd) != 0 && result == 0) result = -1;
    if (result == 0) *ifindex = current_ifindex;
    return result;
}

static int ims_link_liveness_source_ready(unsigned int ifindex,
        const struct in6_addr *expected_source, struct in6_addr *source) {
    char line[256];
    struct expose_qmi_ims_link_liveness_proc_ipv6_inventory inventory = { 0 };
    FILE *file;
    int fd;
    int result = -1;

    if (ifindex == 0u || source == NULL ||
            (wds_ipv6.present & (1u << 0)) == 0u) {
        errno = EINVAL;
        return -1;
    }
    fd = open("/proc/net/if_inet6", O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) return -1;
    file = fdopen(fd, "r");
    if (file == NULL) {
        int saved = errno;

        close(fd);
        errno = saved;
        return -1;
    }
    while (fgets(line, sizeof(line), file) != NULL) {
        struct expose_qmi_ims_link_liveness_proc_ipv6_entry entry;

        if (expose_qmi_ims_link_liveness_parse_proc_ipv6_line(line,
                &entry) != 0 ||
                expose_qmi_ims_link_liveness_proc_ipv6_inventory_add(&entry,
                    ifindex, CELLULAR_IMS_INTERFACE,
                    wds_ipv6.address.s6_addr, wds_ipv6.prefix_length,
                    &inventory) != 0) {
            errno = EPROTO;
            goto out;
        }
    }
    if (ferror(file) != 0) goto out;
    /* Built Image160 pins net/ipv6/addrconf.c at
     * 07873f2cab9081e0ffe8368367354432d9162e378cbcb5be2037a252f868bb16
     * (if6_seq_show prints ifp->scope) and include/net/ipv6.h at
     * 669cb9519f49760b7f90b27dd18b2e0de00996badeb4f25c0336b83ee96c1737
     * (IPV6_ADDR_LINKLOCAL=0x0020U).  This proc scope is intentionally not an
     * RT_SCOPE_* value.
     * @ref LLP 0157#v26-c0-plus110-late-ims-router-solicitation-discriminator
     * — pin one usable source without retaining or reporting its address. */
    if (!expose_qmi_ims_link_liveness_proc_ipv6_inventory_is_exact(
            &inventory,
            expected_source == NULL ? NULL : expected_source->s6_addr)) {
        errno = EADDRNOTAVAIL;
        goto out;
    }
    memcpy(source->s6_addr, inventory.selected_source,
        sizeof(source->s6_addr));
    result = 0;

out:
    if (fclose(file) != 0 && result == 0) result = -1;
    return result;
}

static int prepare_ims_link_liveness_socket(
        struct ims_link_liveness_runtime *runtime,
        enum expose_qmi_ims_link_liveness_invalid_reason *reason,
        enum expose_qmi_ims_link_liveness_failed_check *failed_check) {
    int multicast_if;
    int multicast_hops = EXPOSE_QMI_IMS_LINK_LIVENESS_MULTICAST_HOPS;
    int multicast_loop = 0;

    if (runtime == NULL || reason == NULL || failed_check == NULL ||
            runtime->fd >= 0) {
        if (reason != NULL)
            *reason = EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_INTERNAL_CONTRACT;
        if (failed_check != NULL)
            *failed_check =
                EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_INTERNAL_CONTRACT;
        errno = EINVAL;
        return -1;
    }
    if (ims_link_liveness_interface_ready(0u, &runtime->ifindex) != 0) {
        *reason = EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_INTERFACE_NOT_READY;
        *failed_check = EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_INTERFACE_READY;
        return -1;
    }
    runtime->progress.interface_ready = 1u;
    if (ims_link_liveness_source_ready(runtime->ifindex, NULL,
            &runtime->source) != 0) {
        *reason = EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_SOURCE_NOT_READY;
        *failed_check = EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_SOURCE_READY;
        return -1;
    }
    runtime->progress.source_ready = 1u;
    runtime->fd = socket(AF_INET6,
        SOCK_RAW | SOCK_CLOEXEC | SOCK_NONBLOCK, IPPROTO_ICMPV6);
    multicast_if = (int)runtime->ifindex;
    if (runtime->fd < 0 ||
            setsockopt(runtime->fd, SOL_SOCKET, SO_BINDTODEVICE,
                CELLULAR_IMS_INTERFACE, sizeof(CELLULAR_IMS_INTERFACE)) != 0 ||
            setsockopt(runtime->fd, IPPROTO_IPV6, IPV6_MULTICAST_IF,
                &multicast_if, sizeof(multicast_if)) != 0 ||
            setsockopt(runtime->fd, IPPROTO_IPV6, IPV6_MULTICAST_HOPS,
                &multicast_hops, sizeof(multicast_hops)) != 0 ||
            setsockopt(runtime->fd, IPPROTO_IPV6, IPV6_MULTICAST_LOOP,
                &multicast_loop, sizeof(multicast_loop)) != 0) {
        *reason = EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_SOCKET_NOT_READY;
        *failed_check = EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_SOCKET_READY;
        return -1;
    }
    runtime->progress.socket_ready = 1u;
    if (expose_qmi_ims_link_liveness_build_router_solicitation(
            runtime->packet, sizeof(runtime->packet),
            &runtime->packet_length) != 0 ||
            runtime->packet_length !=
                EXPOSE_QMI_IMS_LINK_LIVENESS_PACKET_SIZE) {
        *reason = EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_PACKET_NOT_READY;
        *failed_check = EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_PACKET_READY;
        return -1;
    }
    runtime->progress.packet_ready = 1u;
    return 0;
}

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_SEND_LATE_RS_ONCE
static int send_ims_link_liveness_router_solicitation(void *context) {
    const struct ims_link_liveness_runtime *runtime = context;
    static const struct in6_addr all_routers = {
        .s6_addr = { 0xffu, 0x02u, 0u, 0u, 0u, 0u, 0u, 0u,
                     0u, 0u, 0u, 0u, 0u, 0u, 0u, 0x02u },
    };
    struct sockaddr_in6 destination = {
        .sin6_family = AF_INET6,
    };
    struct iovec vector;
    union {
        struct cmsghdr alignment;
        uint8_t bytes[CMSG_SPACE(sizeof(struct in6_pktinfo))];
    } control;
    struct msghdr message;
    struct cmsghdr *control_message;
    struct in6_pktinfo *packet_info;

    if (runtime == NULL || runtime->fd < 0 || runtime->ifindex == 0u ||
            runtime->packet_length !=
                EXPOSE_QMI_IMS_LINK_LIVENESS_PACKET_SIZE) {
        errno = EINVAL;
        return -1;
    }
    destination.sin6_addr = all_routers;
    destination.sin6_scope_id = runtime->ifindex;
    vector.iov_base = (void *)runtime->packet;
    vector.iov_len = runtime->packet_length;
    memset(&control, 0, sizeof(control));
    memset(&message, 0, sizeof(message));
    message.msg_name = &destination;
    message.msg_namelen = sizeof(destination);
    message.msg_iov = &vector;
    message.msg_iovlen = 1u;
    message.msg_control = control.bytes;
    message.msg_controllen = sizeof(control.bytes);
    control_message = CMSG_FIRSTHDR(&message);
    if (control_message == NULL) {
        errno = EINVAL;
        return -1;
    }
    control_message->cmsg_level = IPPROTO_IPV6;
    control_message->cmsg_type = IPV6_PKTINFO;
    control_message->cmsg_len = CMSG_LEN(sizeof(*packet_info));
    packet_info = (struct in6_pktinfo *)CMSG_DATA(control_message);
    memset(packet_info, 0, sizeof(*packet_info));
    packet_info->ipi6_addr = runtime->source;
    packet_info->ipi6_ifindex = runtime->ifindex;

    /* Built Image160's pinned net/ipv6/raw.c
     * f792d79c359210913f36838a84bb36b8067830096d37a8e2bbb29c454e7699ce
     * initializes ICMPv6 raw sockets with checksum offset 2 and writes the
     * IPv6 pseudo-header checksum before ip6_push_pending_frames.  Keep the
     * user packet's checksum bytes zero and make exactly one nonblocking
     * sendmsg call. */
    {
        int64_t now = monotonic_milliseconds();

        if (now < runtime->pulse_ms || now > runtime->pulse_ms +
                (int64_t)EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_DEADLINE_MS) {
            errno = ETIMEDOUT;
            return -2;
        }
    }
    return (int)sendmsg(runtime->fd, &message, MSG_DONTWAIT | MSG_NOSIGNAL);
}
#endif

static int report_ims_link_liveness_invalid(
        struct qmi_client *nas_client,
        struct expose_qmi_nas_auto_register_progress *nas_progress,
        enum expose_qmi_ims_link_liveness_boundary boundary,
        enum expose_qmi_ims_link_liveness_invalid_reason reason,
        enum expose_qmi_ims_link_liveness_failed_check failed_check,
        unsigned int status, unsigned int *liveness_status,
        enum expose_qmi_nas_auto_register_cellular_done_action_state
            action_state,
        enum expose_qmi_nas_auto_register_cellular_done_action_state
            *cellular_action_state) {
    enum expose_qmi_ims_link_liveness_strategy strategy =
        compiled_ims_link_liveness_strategy();
    const char *strategy_name =
        expose_qmi_ims_link_liveness_strategy_name(strategy);
    const char *boundary_name =
        expose_qmi_ims_link_liveness_boundary_name(boundary);
    const char *reason_name =
        expose_qmi_ims_link_liveness_invalid_reason_name(reason);
    const char *failed_check_name =
        expose_qmi_ims_link_liveness_failed_check_name(failed_check);
    int slot = boundary == EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_PREPARE ?
        -1 : boundary == EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_SLOT_IDLE ?
        (int)EXPOSE_QMI_IMS_LINK_LIVENESS_NAS_SLOT : INT_MIN;

    if (nas_progress == NULL || liveness_status == NULL ||
            cellular_action_state == NULL || strategy_name == NULL ||
            boundary_name == NULL || reason_name == NULL ||
            failed_check_name == NULL || slot == INT_MIN ||
            action_state != (boundary ==
                    EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_PREPARE ?
                EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_LIVENESS_PREPARE :
                EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_LIVENESS_SLOT4) ||
            (status != EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID &&
             status !=
                EXPOSE_QMI_IMS_LINK_LIVENESS_PRETREATMENT_SEMANTIC_LOSS))
        return EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_INFRASTRUCTURE_INVALID;
    if (!expose_qmi_ims_link_liveness_nas_progress_is_exact(boundary,
            nas_progress) ||
            !expose_qmi_ims_link_liveness_invalid_tuple_is_exact(strategy,
                boundary, reason, failed_check, status,
                ims_link_liveness_runtime.action_origin_offset_ms,
                &ims_link_liveness_runtime.progress)) {
        close_ims_link_liveness_socket_quiet();
        close_nas_auto_register_owner(nas_client, nas_progress);
        *liveness_status =
            EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID;
        *cellular_action_state = action_state;
        return EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_INFRASTRUCTURE_INVALID;
    }
    close_ims_link_liveness_socket_quiet();
    close_nas_auto_register_owner(nas_client, nas_progress);
    *liveness_status = status;
    *cellular_action_state = action_state;
    printf("ims_link_liveness phase=invalid strategy=%s slot=%d boundary=%s reason=%s failed_check=%s liveness_status=%u nas_requests_sent=%u nas_responses=%u nas_transactions_reserved=%u nas_slots_completed=%u nas_drain_checkpoints=%u nas_next_transaction=%u ims_wds_next_transaction=%u imsa_next_transaction=%u first_connected_age_ms=110000 action_origin_offset_ms=%u action_deadline_ms=100 deadline_met=%u interface_ready=%u source_ready=%u socket_ready=%u packet_ready=%u entry_wds_drains=%u packet_reserved=%u packet_sent=%u send_successes=%u\n",
        strategy_name, slot, boundary_name, reason_name, failed_check_name,
        status,
        nas_progress->nas_requests_sent, nas_progress->nas_responses,
        nas_progress->nas_transactions_reserved,
        nas_progress->nas_slots_completed,
        nas_progress->nas_drain_checkpoints,
        nas_progress->nas_next_transaction,
        nas_progress->ims_wds_next_transaction,
        nas_progress->imsa_next_transaction,
        ims_link_liveness_runtime.action_origin_offset_ms,
        ims_link_liveness_runtime.progress.deadline_met,
        ims_link_liveness_runtime.progress.interface_ready,
        ims_link_liveness_runtime.progress.source_ready,
        ims_link_liveness_runtime.progress.socket_ready,
        ims_link_liveness_runtime.progress.packet_ready,
        ims_link_liveness_runtime.progress.entry_wds_drains,
        ims_link_liveness_runtime.progress.packet_reserved,
        ims_link_liveness_runtime.progress.packet_sent,
        ims_link_liveness_runtime.progress.send_successes);
    return status ==
            EXPOSE_QMI_IMS_LINK_LIVENESS_PRETREATMENT_SEMANTIC_LOSS ?
        EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_PRETREATMENT_SEMANTIC_LOSS :
        EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_INFRASTRUCTURE_INVALID;
}
#endif

static enum expose_qmi_nas_auto_register_invalid_reason
nas_auto_register_receive_invalid_reason(
        enum nas_auto_register_receive_result result) {
    switch (result) {
    case NAS_AUTO_REGISTER_RECEIVE_STOPPED:
    case NAS_AUTO_REGISTER_RECEIVE_TRANSPORT:
        return EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_TRANSPORT;
    case NAS_AUTO_REGISTER_RECEIVE_PEER_MISMATCH:
        return EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_PEER_MISMATCH;
    case NAS_AUTO_REGISTER_RECEIVE_PACKET_OVERSIZE:
        return EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_PACKET_OVERSIZE;
    case NAS_AUTO_REGISTER_RECEIVE_WIRE_INVALID:
        return EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_WIRE;
    case NAS_AUTO_REGISTER_RECEIVE_UNEXPECTED_RESPONSE:
        return EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_UNEXPECTED_RESPONSE;
    case NAS_AUTO_REGISTER_RECEIVE_UNEXPECTED_PACKET_TYPE:
        return EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_UNEXPECTED_PACKET_TYPE;
    case NAS_AUTO_REGISTER_RECEIVE_INDICATION_CAP:
        return EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_INDICATION_CAP;
    case NAS_AUTO_REGISTER_RECEIVE_RESPONSE_STATUS:
        return EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_RESPONSE_STATUS;
    case NAS_AUTO_REGISTER_RECEIVE_SERVING_STATE:
        return EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_SERVING_STATE;
    case NAS_AUTO_REGISTER_RECEIVE_DEADLINE:
        return EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_DEADLINE;
    case NAS_AUTO_REGISTER_RECEIVE_RESPONSE_SHAPE:
    case NAS_AUTO_REGISTER_RECEIVE_OK:
    default:
        return EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_RESPONSE_SHAPE;
    }
}

static int send_and_receive_nas_auto_register_request(
        struct qmi_client *client, uint16_t message, const uint8_t *tlvs,
        size_t tlv_length, unsigned int require_serving,
        int64_t deadline_ms, uint8_t *registration_state,
        struct expose_qmi_nas_auto_register_progress *progress,
        enum nas_auto_register_receive_result *receive_result) {
    uint16_t transaction = 0u;
    unsigned int response_seen = 0u;

    if (receive_result != NULL)
        *receive_result = NAS_AUTO_REGISTER_RECEIVE_TRANSPORT;
    if (client == NULL || progress == NULL || receive_result == NULL ||
            qmi_send_request_hardened_nowait(client, message, tlvs,
                tlv_length, &transaction) != 0)
        return -1;
    progress->nas_requests_sent++;
    progress->nas_next_transaction = client->transaction;
    *receive_result = pump_nas_auto_register_until(client, deadline_ms,
        transaction, message, 1u, require_serving, &response_seen,
        registration_state, progress);
    if (*receive_result != NAS_AUTO_REGISTER_RECEIVE_OK)
        return 1;
    if (response_seen != 1u) {
        *receive_result = NAS_AUTO_REGISTER_RECEIVE_DEADLINE;
        return 1;
    }
    progress->nas_responses++;
    return 0;
}

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE
/* @ref LLP 0157#v26-c0-plus110-late-ims-router-solicitation-discriminator
 * — split only slot 4's idle wait around the immutable connected-age pulse. */
static int run_ims_link_liveness_slot4_action(
        struct qmi_client *nas_client,
        struct expose_qmi_nas_auto_register_progress *nas_progress,
        struct qmi_client *ims_wds_client,
        struct expose_qmi_wds_connected_observation *observation,
        unsigned int *liveness_status,
        enum expose_qmi_nas_auto_register_cellular_done_action_state
            *cellular_action_state) {
    const enum expose_qmi_ims_link_liveness_strategy strategy =
        compiled_ims_link_liveness_strategy();
    const char *strategy_name =
        expose_qmi_ims_link_liveness_strategy_name(strategy);
    struct in6_addr revalidated_source;
    unsigned int revalidated_ifindex = 0u;
    int64_t now;
    int wds_drain;

#define EXPOSE_IMS_LIVENESS_P_INVALID(reason_value, check_value, status_value) \
    report_ims_link_liveness_invalid(nas_client, nas_progress, \
        EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_SLOT_IDLE, (reason_value), \
        (check_value), (status_value), liveness_status, \
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_LIVENESS_SLOT4, \
        cellular_action_state)

    if (strategy_name == NULL || nas_client == NULL || nas_progress == NULL ||
            ims_wds_client == NULL || observation == NULL ||
            liveness_status == NULL || cellular_action_state == NULL ||
            ims_link_liveness_runtime.fd < 0 ||
            !expose_qmi_ims_link_liveness_nas_progress_is_exact(
                EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_SLOT_IDLE,
                nas_progress))
        return EXPOSE_IMS_LIVENESS_P_INVALID(
            EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_INTERNAL_CONTRACT,
            EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_TERMINAL_PROGRESS,
            EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID);
    if (wait_until_nas_auto_register_deadline(
            ims_link_liveness_runtime.pulse_ms) != 0)
        return EXPOSE_IMS_LIVENESS_P_INVALID(
            EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_DEADLINE,
            EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_ACTION_DEADLINE,
            EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID);
    now = monotonic_milliseconds();
    if (now < ims_link_liveness_runtime.pulse_ms || now >
            ims_link_liveness_runtime.pulse_ms +
                (int64_t)EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_DEADLINE_MS)
        return EXPOSE_IMS_LIVENESS_P_INVALID(
            EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_DEADLINE,
            EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_ACTION_DEADLINE,
            EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID);
    if (ims_link_liveness_interface_ready(
            ims_link_liveness_runtime.ifindex,
            &revalidated_ifindex) != 0 || revalidated_ifindex !=
                ims_link_liveness_runtime.ifindex)
        return EXPOSE_IMS_LIVENESS_P_INVALID(
            EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_INTERFACE_NOT_READY,
            EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_INTERFACE_REVALIDATE,
            EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID);
    if (ims_link_liveness_source_ready(revalidated_ifindex,
            &ims_link_liveness_runtime.source,
            &revalidated_source) != 0)
        return EXPOSE_IMS_LIVENESS_P_INVALID(
            EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_SOURCE_NOT_READY,
            EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_SOURCE_REVALIDATE,
            EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID);
    wds_drain = qmi_drain_observed_indications_nowait(ims_wds_client,
        observe_ims_wds_connected_indication, observation);
    if (wds_drain != 0 || observation->failed) {
        unsigned int semantic_loss = wds_drain == 0 &&
            observation->malformed_seen == 0u;

        (void)report_ims_wds_continuity_invalid(observation,
            "nas-auto-register-liveness", 4, "slot-idle", wds_drain);
        return EXPOSE_IMS_LIVENESS_P_INVALID(
            semantic_loss != 0u ?
                EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_WDS_CONTINUITY :
                EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_WDS_DRAIN,
            semantic_loss != 0u ?
                EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_ENTRY_WDS_CONTINUITY :
                EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_ENTRY_WDS_DRAIN,
            semantic_loss != 0u ?
                EXPOSE_QMI_IMS_LINK_LIVENESS_PRETREATMENT_SEMANTIC_LOSS :
                EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID);
    }
    ims_link_liveness_runtime.progress.entry_wds_drains = 1u;
    now = monotonic_milliseconds();
    if (now < ims_link_liveness_runtime.pulse_ms || now >
            ims_link_liveness_runtime.pulse_ms +
                (int64_t)EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_DEADLINE_MS)
        return EXPOSE_IMS_LIVENESS_P_INVALID(
            EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_DEADLINE,
            EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_ACTION_DEADLINE,
            EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID);
    switch (strategy) {
    case EXPOSE_QMI_IMS_LINK_LIVENESS_RESERVE_LATE_RS_ONCE:
        if (expose_qmi_ims_link_liveness_strategy_sends(strategy) != 0 ||
                !expose_qmi_ims_link_liveness_packet_is_exact(
                    ims_link_liveness_runtime.packet,
                    ims_link_liveness_runtime.packet_length))
            return EXPOSE_IMS_LIVENESS_P_INVALID(
                EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_INTERNAL_CONTRACT,
                EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_PACKET_RESERVE,
                EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID);
        ims_link_liveness_runtime.progress.packet_reserved = 1u;
        break;
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_SEND_LATE_RS_ONCE
    case EXPOSE_QMI_IMS_LINK_LIVENESS_SEND_LATE_RS_ONCE: {
        int send_result = expose_qmi_ims_link_liveness_strategy_sends(
                strategy) == 1 ?
            expose_qmi_ims_link_liveness_send_exact_packet_once(
                ims_link_liveness_runtime.packet,
                ims_link_liveness_runtime.packet_length,
                send_ims_link_liveness_router_solicitation,
                &ims_link_liveness_runtime) : -1;

        if (send_result == -2)
            return EXPOSE_IMS_LIVENESS_P_INVALID(
                EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_DEADLINE,
                EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_ACTION_DEADLINE,
                EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID);
        if (send_result != (int)EXPOSE_QMI_IMS_LINK_LIVENESS_PACKET_SIZE)
            return EXPOSE_IMS_LIVENESS_P_INVALID(
                EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_SEND,
                EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_PACKET_SEND,
                EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID);
        ims_link_liveness_runtime.progress.packet_sent = 1u;
        ims_link_liveness_runtime.progress.send_successes = 1u;
        break;
    }
#endif
    default:
        return EXPOSE_IMS_LIVENESS_P_INVALID(
            EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_INTERNAL_CONTRACT,
            EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_TERMINAL_PROGRESS,
            EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID);
    }
    now = monotonic_milliseconds();
    if (now < ims_link_liveness_runtime.pulse_ms || now >
            ims_link_liveness_runtime.pulse_ms +
                (int64_t)EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_DEADLINE_MS)
        return EXPOSE_IMS_LIVENESS_P_INVALID(
            EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_DEADLINE,
            EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_ACTION_DEADLINE,
            EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID);
    ims_link_liveness_runtime.progress.deadline_met = 1u;
    {
        int fd = ims_link_liveness_runtime.fd;

        ims_link_liveness_runtime.fd = -1;
        if (close(fd) != 0)
            return EXPOSE_IMS_LIVENESS_P_INVALID(
                EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_SOCKET_CLOSE,
                EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_SOCKET_CLOSE,
                EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID);
    }
    if (!expose_qmi_ims_link_liveness_progress_is_exact(strategy,
            &ims_link_liveness_runtime.progress))
        return EXPOSE_IMS_LIVENESS_P_INVALID(
            EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_INTERNAL_CONTRACT,
            EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_TERMINAL_PROGRESS,
            EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID);
    *liveness_status = EXPOSE_QMI_IMS_LINK_LIVENESS_COMPLETE;
    printf("ims_link_liveness phase=terminal strategy=%s slot=4 boundary=slot-idle result=complete liveness_status=0 nas_requests_sent=5 nas_responses=5 nas_transactions_reserved=17 nas_slots_completed=4 nas_drain_checkpoints=10 nas_next_transaction=23 ims_wds_next_transaction=8 imsa_next_transaction=3 first_connected_age_ms=110000 action_origin_offset_ms=%u action_deadline_ms=100 deadline_met=1 interface_ready=1 source_ready=1 socket_ready=1 packet_ready=1 entry_wds_drains=1 packet_reserved=%u packet_sent=%u send_successes=%u\n",
        strategy_name, ims_link_liveness_runtime.action_origin_offset_ms,
        ims_link_liveness_runtime.progress.packet_reserved,
        ims_link_liveness_runtime.progress.packet_sent,
        ims_link_liveness_runtime.progress.send_successes);
#undef EXPOSE_IMS_LIVENESS_P_INVALID
    return 0;
}
#endif

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE
enum ims_wds_second_start_receive_result {
    IMS_WDS_SECOND_START_RECEIVE_OK = 0,
    IMS_WDS_SECOND_START_RECEIVE_EMPTY,
    IMS_WDS_SECOND_START_RECEIVE_PUMP_INVALID,
    IMS_WDS_SECOND_START_RECEIVE_CONTINUITY_LOSS,
    IMS_WDS_SECOND_START_RECEIVE_RESPONSE_DEADLINE,
    IMS_WDS_SECOND_START_RECEIVE_RESPONSE_INVALID,
    IMS_WDS_SECOND_START_RECEIVE_RESPONSE_REJECTED,
    IMS_WDS_SECOND_START_RECEIVE_RESPONSE_HANDLE,
};

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_SEND_ONCE
static int build_ims_wds_second_start_request(uint8_t *tlvs,
        size_t capacity, size_t *tlv_length) {
    uint8_t family = 6u;
    uint8_t profile_3gpp = runtime_wds_profiles.ims;
    uint8_t profile_3gpp2 = 0xffu;
    uint8_t call_type = 1u;

    if (tlvs == NULL || tlv_length == NULL || capacity <
            EXPOSE_QMI_IMS_WDS_SECOND_START_REQUEST_SIZE)
        return -1;
    *tlv_length = 0u;
    if (append_tlv(tlvs, capacity, tlv_length, 0x19u, &family,
                sizeof(family)) != 0 ||
            append_tlv(tlvs, capacity, tlv_length, 0x31u, &profile_3gpp,
                sizeof(profile_3gpp)) != 0 ||
            append_tlv(tlvs, capacity, tlv_length, 0x32u, &profile_3gpp2,
                sizeof(profile_3gpp2)) != 0 ||
            append_tlv(tlvs, capacity, tlv_length, 0x35u, &call_type,
                sizeof(call_type)) != 0 ||
            runtime_wds_profiles.ready != 1u ||
            !expose_qmi_ims_wds_second_start_request_is_exact(tlvs,
                *tlv_length, profile_3gpp))
        return -1;
    return 0;
}
#endif

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_RESERVE
static int reserve_ims_wds_second_start_transaction(
        struct qmi_client *client) {
    if (client == NULL || client->fd < 0 || client->transaction !=
            EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION ||
            expose_qmi_ims_wds_second_start_strategy_sends(
                EXPOSE_QMI_IMS_WDS_SECOND_START_RESERVE) != 0 ||
            EXPOSE_QMI_IMS_WDS_SECOND_START_REQUEST_SIZE != 16u)
        return -1;
    client->transaction++;
    return client->transaction ==
        EXPOSE_QMI_IMS_WDS_SECOND_START_TERMINAL_TRANSACTION ? 0 : -1;
}
#endif

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_SEND_ONCE
static int send_ims_wds_second_start_request_once(struct qmi_client *client,
        const uint8_t *tlvs, size_t tlv_length) {
    uint16_t transaction = 0u;
    int result;

    if (client == NULL || client->fd < 0 || client->transaction !=
            EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION ||
            runtime_wds_profiles.ready != 1u ||
            !expose_qmi_ims_wds_second_start_request_is_exact(tlvs,
                tlv_length, runtime_wds_profiles.ims))
        return -2;
    result = qmi_send_request_hardened_nowait(client,
        EXPOSE_QMI_WDS_START_NETWORK, tlvs, tlv_length, &transaction);
    if (result != 0) {
        if (client->transaction ==
                EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION)
            client->transaction++;
        return -1;
    }
    return transaction == EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION &&
        client->transaction ==
            EXPOSE_QMI_IMS_WDS_SECOND_START_TERMINAL_TRANSACTION ? 0 : -2;
}
#endif

static enum ims_wds_second_start_receive_result
consume_ims_wds_second_start_packet_nowait(struct qmi_client *client,
        unsigned int expect_response, unsigned int *response_seen,
        unsigned int *indications_seen,
        struct expose_qmi_wds_connected_observation *observation) {
    uint8_t packet[8192];
    struct sockaddr_qrtr sender;
    socklen_t sender_length = sizeof(sender);
    struct qmi_header *header;
    ssize_t length;

    if (client == NULL || client->fd < 0 || expect_response > 1u ||
            response_seen == NULL || indications_seen == NULL ||
            observation == NULL)
        return IMS_WDS_SECOND_START_RECEIVE_PUMP_INVALID;
    for (;;) {
        memset(&sender, 0, sizeof(sender));
        sender_length = sizeof(sender);
        length = recvfrom(client->fd, packet, sizeof(packet),
            MSG_DONTWAIT | MSG_TRUNC, (struct sockaddr *)&sender,
            &sender_length);
        if (length >= 0) break;
        if (errno == EINTR && !qmi_stop_requested) continue;
        if (errno == EAGAIN || errno == EWOULDBLOCK)
            return IMS_WDS_SECOND_START_RECEIVE_EMPTY;
        return IMS_WDS_SECOND_START_RECEIVE_PUMP_INVALID;
    }
    if (sender_length < sizeof(sender) || sender.sq_family != AF_QIPCRTR ||
            sender.sq_node != client->node || sender.sq_port != client->port ||
            (size_t)length > sizeof(packet) ||
            expose_qmi_wire_validate(packet, (size_t)length) != 0)
        return IMS_WDS_SECOND_START_RECEIVE_PUMP_INVALID;
    header = (struct qmi_header *)packet;
    if (header->type == 4u) {
        if (*indications_seen >=
                EXPOSE_QMI_IMS_WDS_SECOND_START_RECEIVE_CAP ||
                get_le16(&header->message) !=
                    EXPOSE_QMI_WDS_GET_PACKET_SERVICE_STATUS ||
                observe_ims_wds_connected_indication(
                    get_le16(&header->message), packet, (size_t)length,
                    observation) != 0)
            return observation->failed &&
                    observation->malformed_seen == 0u ?
                IMS_WDS_SECOND_START_RECEIVE_CONTINUITY_LOSS :
                IMS_WDS_SECOND_START_RECEIVE_PUMP_INVALID;
        (*indications_seen)++;
        if (observation->failed)
            return observation->malformed_seen == 0u ?
                IMS_WDS_SECOND_START_RECEIVE_CONTINUITY_LOSS :
                IMS_WDS_SECOND_START_RECEIVE_PUMP_INVALID;
        return IMS_WDS_SECOND_START_RECEIVE_OK;
    }
    if (header->type != 2u || expect_response == 0u ||
            *response_seen != 0u || get_le16(&header->transaction) !=
                EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION ||
            get_le16(&header->message) != EXPOSE_QMI_WDS_START_NETWORK)
        return IMS_WDS_SECOND_START_RECEIVE_PUMP_INVALID;
    switch (expose_qmi_ims_wds_second_start_response(packet,
            (size_t)length,
            EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION,
            &ims_wds_second_start_runtime.rejection_class)) {
    case EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_ACCEPTED:
        *response_seen = 1u;
        ims_wds_second_start_runtime.progress.response_successes = 1u;
        ims_wds_second_start_runtime.progress.accepted = 1u;
        return IMS_WDS_SECOND_START_RECEIVE_OK;
    case EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_REJECTED:
        return IMS_WDS_SECOND_START_RECEIVE_RESPONSE_REJECTED;
    case EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_HANDLE:
        return IMS_WDS_SECOND_START_RECEIVE_RESPONSE_HANDLE;
    case EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_WIRE:
    default:
        return IMS_WDS_SECOND_START_RECEIVE_RESPONSE_INVALID;
    }
}

static enum ims_wds_second_start_receive_result
pump_ims_wds_second_start_action_window(struct qmi_client *client,
        unsigned int expect_response, unsigned int *response_seen,
        unsigned int *indications_seen, int64_t deadline_ms,
        struct expose_qmi_wds_connected_observation *observation) {
    for (;;) {
        struct pollfd pollfd = { .fd = client == NULL ? -1 : client->fd,
            .events = POLLIN };
        int64_t now = monotonic_milliseconds();
        int64_t remaining;
        unsigned int response_seen_before;
        int ready;
        int credit_result;
        enum ims_wds_second_start_receive_result result;

        if (client == NULL || response_seen == NULL ||
                indications_seen == NULL || observation == NULL || now < 0)
            return IMS_WDS_SECOND_START_RECEIVE_PUMP_INVALID;
        if (now >= deadline_ms)
            return expect_response != 0u && *response_seen == 0u ?
                IMS_WDS_SECOND_START_RECEIVE_RESPONSE_DEADLINE :
                IMS_WDS_SECOND_START_RECEIVE_OK;
        remaining = deadline_ms - now;
        ready = poll(&pollfd, 1,
            remaining > INT_MAX ? INT_MAX : (int)remaining);
        if (ready < 0) {
            if (errno == EINTR && !qmi_stop_requested) continue;
            return IMS_WDS_SECOND_START_RECEIVE_PUMP_INVALID;
        }
        if (ready == 0) continue;
        if ((pollfd.revents & (POLLERR | POLLHUP | POLLNVAL)) != 0 ||
                (pollfd.revents & POLLIN) == 0)
            return IMS_WDS_SECOND_START_RECEIVE_PUMP_INVALID;
        response_seen_before = *response_seen;
        result = consume_ims_wds_second_start_packet_nowait(client,
            expect_response, response_seen, indications_seen, observation);
        if (result == IMS_WDS_SECOND_START_RECEIVE_EMPTY) continue;
        if (result != IMS_WDS_SECOND_START_RECEIVE_OK) return result;
        if (response_seen_before == 0u && *response_seen == 1u) {
            now = monotonic_milliseconds();
            credit_result =
                expose_qmi_ims_wds_second_start_finalize_response_credit(
                    now, deadline_ms, response_seen,
                    &ims_wds_second_start_runtime.progress);
            if (credit_result < 0)
                return IMS_WDS_SECOND_START_RECEIVE_PUMP_INVALID;
            if (credit_result == 0)
                return IMS_WDS_SECOND_START_RECEIVE_RESPONSE_DEADLINE;
        }
    }
}

static enum ims_wds_second_start_receive_result
drain_ims_wds_second_start_nowait(struct qmi_client *client,
        unsigned int expect_response, unsigned int *response_seen,
        unsigned int *indications_seen,
        struct expose_qmi_wds_connected_observation *observation) {
    for (;;) {
        enum ims_wds_second_start_receive_result result =
            consume_ims_wds_second_start_packet_nowait(client,
                expect_response, response_seen, indications_seen,
                observation);

        if (result == IMS_WDS_SECOND_START_RECEIVE_EMPTY)
            return IMS_WDS_SECOND_START_RECEIVE_OK;
        if (result != IMS_WDS_SECOND_START_RECEIVE_OK) return result;
    }
}

/* @ref LLP 0157#v36-privacy-closed-ims-wds-second-start-rejection-class-projection
 * — every invalid row carries one universal closed class field; only the
 * rejected Start-result site may carry a non-N/A value. */
static int report_ims_wds_second_start_invalid(
        const struct expose_qmi_nas_auto_register_progress *nas_progress,
        enum expose_qmi_ims_wds_second_start_boundary boundary,
        enum expose_qmi_ims_wds_second_start_invalid_reason reason,
        enum expose_qmi_ims_wds_second_start_failed_check failed_check,
        unsigned int status, unsigned int *second_start_status,
        enum expose_qmi_nas_auto_register_cellular_done_action_state
            *cellular_action_state) {
    enum expose_qmi_ims_wds_second_start_strategy strategy =
        compiled_ims_wds_second_start_strategy();
    const char *strategy_name =
        expose_qmi_ims_wds_second_start_strategy_name(strategy);
    const char *boundary_name =
        expose_qmi_ims_wds_second_start_boundary_name(boundary);
    const char *reason_name =
        expose_qmi_ims_wds_second_start_invalid_reason_name(reason);
    const char *failed_check_name =
        expose_qmi_ims_wds_second_start_failed_check_name(failed_check);
    const char *rejection_class_name =
        expose_qmi_ims_wds_second_start_rejection_class_name(
            ims_wds_second_start_runtime.rejection_class);
    uint16_t ims_wds_next_transaction = nas_progress == NULL ? 0u :
        nas_progress->ims_wds_next_transaction;

    if (strategy_name == NULL || boundary_name == NULL ||
            reason_name == NULL || failed_check_name == NULL ||
            rejection_class_name == NULL ||
            !expose_qmi_ims_wds_second_start_nas_progress_is_exact(
                ims_wds_next_transaction, nas_progress) ||
            !expose_qmi_ims_wds_second_start_invalid_tuple_is_exact(strategy,
                boundary, reason, failed_check,
                ims_wds_second_start_runtime.rejection_class, status,
                ims_wds_next_transaction,
                &ims_wds_second_start_runtime.progress))
        return EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID;
    ims_wds_second_start_runtime.status = status;
    if (second_start_status != NULL) *second_start_status = status;
    if (cellular_action_state != NULL)
        *cellular_action_state =
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_IMS_WDS_SECOND_START;
    printf("ims_wds_second_start phase=invalid strategy=%s slot=5 boundary=%s reason=%s failed_check=%s rejection_class=%s second_start_status=%u nas_requests_sent=5 nas_responses=5 nas_transactions_reserved=21 nas_slots_completed=5 nas_drain_checkpoints=12 nas_next_transaction=27 ims_wds_next_transaction=%u imsa_next_transaction=3 action_origin_offset_ms=46000 send_deadline_ms=100 response_window_ms=900 action_deadline_ms=1000 deadline_met=%u wds_drains=%u transactions_reserved=%u requests_sent=%u response_successes=%u accepted=%u\n",
        strategy_name, boundary_name, reason_name, failed_check_name,
        rejection_class_name, status,
        ims_wds_next_transaction,
        ims_wds_second_start_runtime.progress.deadline_met,
        ims_wds_second_start_runtime.progress.wds_drains,
        ims_wds_second_start_runtime.progress.transactions_reserved,
        ims_wds_second_start_runtime.progress.requests_sent,
        ims_wds_second_start_runtime.progress.response_successes,
        ims_wds_second_start_runtime.progress.accepted);
    return (int)status;
}

static int run_ims_wds_second_start_slot5_action(
        struct expose_qmi_nas_auto_register_progress *nas_progress,
        struct qmi_client *ims_wds_client,
        struct expose_qmi_wds_connected_observation *observation,
        int64_t action_origin_ms, unsigned int *second_start_status,
        enum expose_qmi_nas_auto_register_cellular_done_action_state
            *cellular_action_state) {
    const enum expose_qmi_ims_wds_second_start_strategy strategy =
        compiled_ims_wds_second_start_strategy();
    const char *strategy_name =
        expose_qmi_ims_wds_second_start_strategy_name(strategy);
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_SEND_ONCE
    uint8_t tlvs[EXPOSE_QMI_IMS_WDS_SECOND_START_REQUEST_SIZE];
    size_t tlv_length = 0u;
#endif
    unsigned int response_seen = 0u;
    unsigned int indications_seen = 0u;
    int64_t action_ms;
    int64_t response_window_end_ms;
    int64_t now;
    enum ims_wds_second_start_receive_result receive_result;

#define EXPOSE_SECOND_START_INVALID(boundary_value, reason_value, check_value, status_value) \
    report_ims_wds_second_start_invalid(nas_progress, (boundary_value), \
        (reason_value), (check_value), (status_value), second_start_status, \
        cellular_action_state)

    if (strategy_name == NULL || nas_progress == NULL ||
            ims_wds_client == NULL || ims_wds_client->fd < 0 ||
            observation == NULL || second_start_status == NULL ||
            cellular_action_state == NULL ||
            ims_wds_second_start_runtime.status !=
                EXPOSE_QMI_IMS_WDS_SECOND_START_NOT_ATTEMPTED ||
            !expose_qmi_ims_wds_second_start_nas_progress_is_exact(
                EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION, nas_progress) ||
            ims_wds_client->transaction !=
                EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION ||
            !expose_qmi_ims_wds_second_start_progress_matches(
                &ims_wds_second_start_runtime.progress,
                0u, 0u, 0u, 0u, 0u, 0u))
        return EXPOSE_SECOND_START_INVALID(
            EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_ENTRY,
            EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_INTERNAL_CONTRACT,
            EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_ACTION_ENTRY,
            EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID);
    action_ms = nas_auto_register_deadline(action_origin_ms,
        EXPOSE_QMI_IMS_WDS_SECOND_START_ACTION_AGE_MS);
    response_window_end_ms = nas_auto_register_deadline(action_origin_ms,
        EXPOSE_QMI_IMS_WDS_SECOND_START_ACTION_AGE_MS +
            EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_WINDOW_MS);
    if (action_ms < 0 || response_window_end_ms < 0)
        return EXPOSE_SECOND_START_INVALID(
            EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_ENTRY,
            EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_CLOCK,
            EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_ACTION_ORIGIN,
            EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID);
    if (wait_until_nas_auto_register_deadline(action_ms) != 0)
        return EXPOSE_SECOND_START_INVALID(
            EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_ENTRY,
            EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_DEADLINE,
            EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_SEND_DEADLINE,
            EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID);
    receive_result = drain_ims_wds_second_start_nowait(ims_wds_client, 0u,
        &response_seen, &indications_seen, observation);
    if (receive_result != IMS_WDS_SECOND_START_RECEIVE_OK) {
        if (receive_result ==
                IMS_WDS_SECOND_START_RECEIVE_CONTINUITY_LOSS)
            (void)report_ims_wds_continuity_invalid(observation,
                "ims-wds-second-start", 5, "action-entry", 0);
        else
            (void)report_ims_wds_continuity_invalid(observation,
                "ims-wds-second-start", 5, "action-entry", 1);
        if (receive_result ==
                IMS_WDS_SECOND_START_RECEIVE_CONTINUITY_LOSS) {
            ims_wds_second_start_runtime.progress.wds_drains = 1u;
            return EXPOSE_SECOND_START_INVALID(
                EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_ENTRY,
                EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_WDS_CONTINUITY,
                EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_ENTRY_WDS_CONTINUITY,
                EXPOSE_QMI_IMS_WDS_SECOND_START_SEMANTIC_CONTINUITY_LOSS_INVALID);
        }
        return EXPOSE_SECOND_START_INVALID(
            EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_ENTRY,
            EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_WDS_DRAIN,
            EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_ENTRY_WDS_DRAIN,
            EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID);
    }
    ims_wds_second_start_runtime.progress.wds_drains = 1u;
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_RESERVE
    now = monotonic_milliseconds();
    if (now < action_ms || now > action_ms +
            (int64_t)EXPOSE_QMI_IMS_WDS_SECOND_START_SEND_DEADLINE_MS)
        return EXPOSE_SECOND_START_INVALID(
            EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_ENTRY,
            EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_DEADLINE,
            EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_SEND_DEADLINE,
            EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID);
    if (reserve_ims_wds_second_start_transaction(ims_wds_client) != 0)
        return EXPOSE_SECOND_START_INVALID(
            EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_ENTRY,
            EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_INTERNAL_CONTRACT,
            EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_START_RESERVE,
            EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID);
    ims_wds_second_start_runtime.progress.transactions_reserved = 1u;
#else
    {
        int send_result;

        if (build_ims_wds_second_start_request(tlvs, sizeof(tlvs),
                &tlv_length) != 0)
            return EXPOSE_SECOND_START_INVALID(
                EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_ENTRY,
                EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_INTERNAL_CONTRACT,
                EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_START_REQUEST,
                EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID);
        now = monotonic_milliseconds();
        if (now < action_ms || now > action_ms +
                (int64_t)EXPOSE_QMI_IMS_WDS_SECOND_START_SEND_DEADLINE_MS)
            return EXPOSE_SECOND_START_INVALID(
                EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_ENTRY,
                EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_DEADLINE,
                EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_SEND_DEADLINE,
                EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID);
        send_result = send_ims_wds_second_start_request_once(
            ims_wds_client, tlvs, tlv_length);

        if (send_result == -2)
            return EXPOSE_SECOND_START_INVALID(
                EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_ENTRY,
                EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_INTERNAL_CONTRACT,
                EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_START_REQUEST,
                EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID);
        if (send_result != 0) {
            nas_progress->ims_wds_next_transaction =
                ims_wds_client->transaction;
            return EXPOSE_SECOND_START_INVALID(
                EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_ENTRY,
                EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_START_SEND,
                EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_START_SEND,
                EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID);
        }
        ims_wds_second_start_runtime.progress.requests_sent = 1u;
    }
#endif
    nas_progress->ims_wds_next_transaction = ims_wds_client->transaction;
    receive_result = pump_ims_wds_second_start_action_window(ims_wds_client,
        strategy == EXPOSE_QMI_IMS_WDS_SECOND_START_SEND_ONCE ? 1u : 0u,
        &response_seen, &indications_seen, response_window_end_ms,
        observation);
    if (receive_result != IMS_WDS_SECOND_START_RECEIVE_OK) {
        if (receive_result ==
                IMS_WDS_SECOND_START_RECEIVE_CONTINUITY_LOSS) {
            (void)report_ims_wds_continuity_invalid(observation,
                "ims-wds-second-start", 5, "action-window", 0);
            return EXPOSE_SECOND_START_INVALID(
                EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_WINDOW,
                EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_WDS_CONTINUITY,
                EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_ACTION_WINDOW_CONTINUITY,
                EXPOSE_QMI_IMS_WDS_SECOND_START_SEMANTIC_CONTINUITY_LOSS_INVALID);
        }
        if (receive_result ==
                IMS_WDS_SECOND_START_RECEIVE_RESPONSE_DEADLINE)
            return EXPOSE_SECOND_START_INVALID(
                EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_WINDOW,
                EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_DEADLINE,
                EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_START_RESPONSE_DEADLINE,
                EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID);
        if (receive_result ==
                IMS_WDS_SECOND_START_RECEIVE_RESPONSE_REJECTED)
            return EXPOSE_SECOND_START_INVALID(
                EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_WINDOW,
                EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_START_REJECTED,
                EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_START_RESULT,
                EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID);
        if (receive_result ==
                IMS_WDS_SECOND_START_RECEIVE_RESPONSE_HANDLE)
            return EXPOSE_SECOND_START_INVALID(
                EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_WINDOW,
                EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_START_RESPONSE,
                EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_START_HANDLE,
                EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID);
        if (receive_result ==
                IMS_WDS_SECOND_START_RECEIVE_RESPONSE_INVALID)
            return EXPOSE_SECOND_START_INVALID(
                EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_WINDOW,
                EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_START_RESPONSE,
                EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_START_RESPONSE,
                EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID);
        return EXPOSE_SECOND_START_INVALID(
            EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_WINDOW,
            EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_WDS_PUMP,
            EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_ACTION_WINDOW_RX,
            EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID);
    }
    receive_result = drain_ims_wds_second_start_nowait(ims_wds_client,
        strategy == EXPOSE_QMI_IMS_WDS_SECOND_START_SEND_ONCE ? 1u : 0u,
        &response_seen, &indications_seen, observation);
    if (receive_result != IMS_WDS_SECOND_START_RECEIVE_OK) {
        if (receive_result ==
                IMS_WDS_SECOND_START_RECEIVE_CONTINUITY_LOSS) {
            ims_wds_second_start_runtime.progress.wds_drains = 2u;
            (void)report_ims_wds_continuity_invalid(observation,
                "ims-wds-second-start", 5, "action-terminal", 0);
            return EXPOSE_SECOND_START_INVALID(
                EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_TERMINAL,
                EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_WDS_CONTINUITY,
                EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_EXIT_WDS_CONTINUITY,
                EXPOSE_QMI_IMS_WDS_SECOND_START_SEMANTIC_CONTINUITY_LOSS_INVALID);
        } else
            (void)report_ims_wds_continuity_invalid(observation,
                "ims-wds-second-start", 5, "action-terminal", 1);
        return EXPOSE_SECOND_START_INVALID(
            EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_TERMINAL,
            EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_WDS_DRAIN,
            EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_EXIT_WDS_DRAIN,
            EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID);
    }
    ims_wds_second_start_runtime.progress.wds_drains = 2u;
    now = monotonic_milliseconds();
    if (now < action_ms || now > action_ms +
            (int64_t)EXPOSE_QMI_IMS_WDS_SECOND_START_ACTION_DEADLINE_MS)
        return EXPOSE_SECOND_START_INVALID(
            EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_TERMINAL,
            EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_DEADLINE,
            EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_ACTION_DEADLINE,
            EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID);
    ims_wds_second_start_runtime.progress.deadline_met = 1u;
    ims_wds_second_start_runtime.status =
        EXPOSE_QMI_IMS_WDS_SECOND_START_COMPLETE;
    *second_start_status = ims_wds_second_start_runtime.status;
    printf("ims_wds_second_start phase=terminal strategy=%s slot=5 boundary=action-terminal result=complete second_start_status=0 nas_requests_sent=5 nas_responses=5 nas_transactions_reserved=21 nas_slots_completed=5 nas_drain_checkpoints=12 nas_next_transaction=27 ims_wds_next_transaction=9 imsa_next_transaction=3 action_origin_offset_ms=46000 send_deadline_ms=100 response_window_ms=900 action_deadline_ms=1000 deadline_met=1 wds_drains=2 transactions_reserved=%u requests_sent=%u response_successes=%u accepted=%u\n",
        strategy_name,
        ims_wds_second_start_runtime.progress.transactions_reserved,
        ims_wds_second_start_runtime.progress.requests_sent,
        ims_wds_second_start_runtime.progress.response_successes,
        ims_wds_second_start_runtime.progress.accepted);
#undef EXPOSE_SECOND_START_INVALID
    return 0;
}
#endif

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE
static int finish_nas_owner_lifetime_cutoff_invalid(
        struct qmi_client *client,
        enum expose_qmi_nas_owner_lifetime_invalid_reason reason,
        enum expose_qmi_nas_owner_lifetime_failed_check failed_check,
        unsigned int status, unsigned int *owner_lifetime_status,
        enum expose_qmi_nas_auto_register_cellular_done_action_state
            *cellular_action_state) {
    int result = report_nas_owner_lifetime_invalid(
        EXPOSE_QMI_NAS_OWNER_LIFETIME_BOUNDARY_CUTOFF_ACTION,
        reason, failed_check, status);

    if (owner_lifetime_status != NULL)
        *owner_lifetime_status = (unsigned int)result;
    if (cellular_action_state != NULL)
        *cellular_action_state =
            nas_owner_lifetime_runtime.action_state;
    cleanup_nas_owner_lifetime_quiet(client);
    return result;
}

static int run_nas_owner_lifetime_cutoff_action(
        struct qmi_client *client,
        struct expose_qmi_nas_auto_register_progress *nas_progress,
        struct qmi_client *ims_wds_client,
        struct expose_qmi_wds_connected_observation *observation,
        int64_t action_origin_ms, unsigned int *owner_lifetime_status,
        enum expose_qmi_nas_auto_register_cellular_done_action_state
            *cellular_action_state) {
    const enum expose_qmi_nas_owner_lifetime_strategy strategy =
        compiled_nas_owner_lifetime_strategy();
    const char *strategy_name =
        expose_qmi_nas_owner_lifetime_strategy_name(strategy);
    int64_t action_ms;
    int64_t now;
    int wds_drain;

#define EXPOSE_NAS_OWNER_CUTOFF_INVALID(reason_value, check_value, status_value) \
    finish_nas_owner_lifetime_cutoff_invalid(client, (reason_value), \
        (check_value), (status_value), owner_lifetime_status, \
        cellular_action_state)

    if (strategy_name == NULL || client == NULL || client->fd < 0 ||
            client->transaction !=
                EXPOSE_QMI_NAS_AUTO_REGISTER_FINAL_TRANSACTION ||
            nas_progress == NULL || ims_wds_client == NULL ||
            ims_wds_client->fd < 0 || observation == NULL ||
            owner_lifetime_status == NULL || cellular_action_state == NULL ||
            nas_owner_lifetime_runtime.retained_client.fd >= 0 ||
            nas_owner_lifetime_runtime.status !=
                EXPOSE_QMI_NAS_OWNER_LIFETIME_NOT_ATTEMPTED ||
            !expose_qmi_nas_owner_lifetime_progress_matches(
                &nas_owner_lifetime_runtime.progress,
                0u, 0u, 0u, 0u, 0u, 0u))
        return EXPOSE_NAS_OWNER_CUTOFF_INVALID(
            EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_INTERNAL_CONTRACT,
            EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_TERMINAL_PROGRESS,
            EXPOSE_QMI_NAS_OWNER_LIFETIME_INFRASTRUCTURE_INVALID);
    action_ms = nas_auto_register_deadline(action_origin_ms,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_ACTION_AGE_MS);
    if (action_ms < 0)
        return EXPOSE_NAS_OWNER_CUTOFF_INVALID(
            EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_CLOCK,
            EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_ACTION_ORIGIN,
            EXPOSE_QMI_NAS_OWNER_LIFETIME_INFRASTRUCTURE_INVALID);
    if (wait_until_nas_auto_register_deadline(action_ms) != 0)
        return EXPOSE_NAS_OWNER_CUTOFF_INVALID(
            EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_DEADLINE,
            EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_ACTION_DEADLINE,
            EXPOSE_QMI_NAS_OWNER_LIFETIME_INFRASTRUCTURE_INVALID);
    now = monotonic_milliseconds();
    if (now < action_ms || now > action_ms +
            (int64_t)EXPOSE_QMI_NAS_OWNER_LIFETIME_ACTION_DEADLINE_MS)
        return EXPOSE_NAS_OWNER_CUTOFF_INVALID(
            EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_DEADLINE,
            EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_ACTION_DEADLINE,
            EXPOSE_QMI_NAS_OWNER_LIFETIME_INFRASTRUCTURE_INVALID);

    /* The treatment starts only after this common, receive-only queue seal.
     * A well-formed queued loss is pretreatment semantic loss; malformed or
     * failed transport is infrastructure invalid.
     * @ref LLP 0157#v29-a0-plus63000-nas-owner-lifetime-discriminator — do
     * not launder a transition queued before the owner action into its arm. */
    wds_drain = qmi_drain_observed_indications_nowait(ims_wds_client,
        observe_ims_wds_connected_indication, observation);
    if (wds_drain != 0 || observation->malformed_seen != 0u) {
        (void)report_ims_wds_continuity_invalid(observation,
            "nas-owner-lifetime", 7, "cutoff-action", wds_drain);
        return EXPOSE_NAS_OWNER_CUTOFF_INVALID(
            EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_WDS_DRAIN,
            EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_ENTRY_WDS_DRAIN,
            EXPOSE_QMI_NAS_OWNER_LIFETIME_INFRASTRUCTURE_INVALID);
    }
    nas_owner_lifetime_runtime.progress.entry_wds_drains = 1u;
    if (observation->failed) {
        (void)report_ims_wds_continuity_invalid(observation,
            "nas-owner-lifetime", 7, "cutoff-action", 0);
        return EXPOSE_NAS_OWNER_CUTOFF_INVALID(
            EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_WDS_CONTINUITY,
            EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_ENTRY_WDS_CONTINUITY,
            EXPOSE_QMI_NAS_OWNER_LIFETIME_PRETREATMENT_SEMANTIC_LOSS);
    }
    now = monotonic_milliseconds();
    if (now < action_ms || now > action_ms +
            (int64_t)EXPOSE_QMI_NAS_OWNER_LIFETIME_ACTION_DEADLINE_MS)
        return EXPOSE_NAS_OWNER_CUTOFF_INVALID(
            EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_DEADLINE,
            EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_ACTION_DEADLINE,
            EXPOSE_QMI_NAS_OWNER_LIFETIME_INFRASTRUCTURE_INVALID);
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF
    {
        nas_owner_lifetime_runtime.progress.total_close_calls = 1u;
        if (close_nas_owner_at_cutoff_once(client) != 0)
            return EXPOSE_NAS_OWNER_CUTOFF_INVALID(
                EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_OWNER_CLOSE,
                EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_OWNER_ACTION,
                EXPOSE_QMI_NAS_OWNER_LIFETIME_INFRASTRUCTURE_INVALID);
        nas_owner_lifetime_runtime.progress.owner_closed_at_cutoff = 1u;
        nas_progress->owner_closed = 1u;
    }
#else
    {
        if (retain_nas_owner_through_continuity(client) != 0)
            return EXPOSE_NAS_OWNER_CUTOFF_INVALID(
                EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_INTERNAL_CONTRACT,
                EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_OWNER_ACTION,
                EXPOSE_QMI_NAS_OWNER_LIFETIME_INFRASTRUCTURE_INVALID);
        nas_owner_lifetime_runtime.progress.owner_retained_at_cutoff = 1u;
    }
#endif
    /* Completion, not merely submission, is bounded by A0+63100.  The
     * retained arm is cleanup-closed after a late completion and never earns
     * terminal credit. */
    now = monotonic_milliseconds();
    if (now < action_ms || now > action_ms +
            (int64_t)EXPOSE_QMI_NAS_OWNER_LIFETIME_ACTION_DEADLINE_MS)
        return EXPOSE_NAS_OWNER_CUTOFF_INVALID(
            EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_DEADLINE,
            EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_ACTION_DEADLINE,
            EXPOSE_QMI_NAS_OWNER_LIFETIME_INFRASTRUCTURE_INVALID);
    nas_owner_lifetime_runtime.progress.deadline_met = 1u;
    nas_owner_lifetime_runtime.cutoff_terminal = 1u;
    nas_owner_lifetime_runtime.action_state =
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_CUTOFF;
    *owner_lifetime_status = nas_owner_lifetime_runtime.status;
    *cellular_action_state = nas_owner_lifetime_runtime.action_state;
    printf("nas_owner_lifetime phase=cutoff-terminal strategy=%s slot=7 boundary=cutoff-action result=complete cutoff_status=0 nas_requests_sent=5 nas_responses=5 nas_transactions_reserved=25 nas_slots_completed=7 nas_drain_checkpoints=15 nas_next_transaction=31 ims_wds_next_transaction=%u imsa_next_transaction=3 action_origin_age_ms=63000 action_deadline_ms=100 deadline_met=1 entry_wds_drains=1 owner_closed_at_cutoff=%u owner_retained_at_cutoff=%u\n",
        strategy_name, EXPOSE_QMI_IMS_WDS_POST_NAS_ACTION_TRANSACTION,
        nas_owner_lifetime_runtime.progress.owner_closed_at_cutoff,
        nas_owner_lifetime_runtime.progress.owner_retained_at_cutoff);
#undef EXPOSE_NAS_OWNER_CUTOFF_INVALID
    return 0;
}

static int release_nas_owner_after_continuity(
        unsigned int *owner_lifetime_status,
        enum expose_qmi_nas_auto_register_cellular_done_action_state
            *cellular_action_state) {
    const enum expose_qmi_nas_owner_lifetime_strategy strategy =
        compiled_nas_owner_lifetime_strategy();
    const char *strategy_name =
        expose_qmi_nas_owner_lifetime_strategy_name(strategy);
    int result;

    if (owner_lifetime_status == NULL || cellular_action_state == NULL ||
            strategy_name == NULL || nas_owner_lifetime_runtime.status !=
                EXPOSE_QMI_NAS_OWNER_LIFETIME_NOT_ATTEMPTED ||
            nas_owner_lifetime_runtime.cutoff_terminal != 1u ||
            !expose_qmi_nas_owner_lifetime_cutoff_is_exact(strategy,
                &nas_owner_lifetime_runtime.progress) ||
            (strategy == EXPOSE_QMI_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF ?
                nas_owner_lifetime_runtime.retained_client.fd != -1 :
                (nas_owner_lifetime_runtime.retained_client.fd < 0 ||
                 nas_owner_lifetime_runtime.retained_client.transaction !=
                    EXPOSE_QMI_NAS_AUTO_REGISTER_FINAL_TRANSACTION))) {
        result = report_nas_owner_lifetime_invalid(
            EXPOSE_QMI_NAS_OWNER_LIFETIME_BOUNDARY_CONTINUITY_RELEASE,
            EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_INTERNAL_CONTRACT,
            EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_CONTINUITY_RELEASE,
            EXPOSE_QMI_NAS_OWNER_LIFETIME_INFRASTRUCTURE_INVALID);
        cleanup_nas_owner_lifetime_quiet(NULL);
        if (owner_lifetime_status != NULL)
            *owner_lifetime_status = (unsigned int)result;
        if (cellular_action_state != NULL)
            *cellular_action_state =
                nas_owner_lifetime_runtime.action_state;
        return result;
    }
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_RETAIN_THROUGH_CONTINUITY
    {
        nas_owner_lifetime_runtime.progress.total_close_calls = 1u;
        if (release_retained_nas_owner_after_continuity_once() != 0) {
            result = report_nas_owner_lifetime_invalid(
                EXPOSE_QMI_NAS_OWNER_LIFETIME_BOUNDARY_CONTINUITY_RELEASE,
                EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_OWNER_CLOSE,
                EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_CONTINUITY_RELEASE,
                EXPOSE_QMI_NAS_OWNER_LIFETIME_INFRASTRUCTURE_INVALID);
            *owner_lifetime_status = (unsigned int)result;
            *cellular_action_state = nas_owner_lifetime_runtime.action_state;
            return result;
        }
        nas_owner_lifetime_runtime.progress
            .owner_released_after_continuity = 1u;
    }
#endif
    nas_owner_lifetime_runtime.status =
        EXPOSE_QMI_NAS_OWNER_LIFETIME_COMPLETE;
    nas_owner_lifetime_runtime.action_state =
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_OWNER_RELEASE;
    *owner_lifetime_status = nas_owner_lifetime_runtime.status;
    *cellular_action_state = nas_owner_lifetime_runtime.action_state;
    printf("nas_owner_lifetime phase=continuity-release strategy=%s boundary=continuity-release result=complete owner_lifetime_status=0 owner_released_after_continuity=%u total_close_calls=1\n",
        strategy_name,
        nas_owner_lifetime_runtime.progress.owner_released_after_continuity);
    return 0;
}
#endif

static int run_nas_auto_register_package(
        struct qmi_client *imsa_client, struct qmi_client *ims_wds_client,
        struct expose_qmi_wds_connected_observation *observation,
        unsigned int *nas_serving_observation,
        unsigned int *nas_legacy_registration_one
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE
        , unsigned int *ims_link_liveness_status,
        enum expose_qmi_nas_auto_register_cellular_done_action_state
            *cellular_action_state
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE
        , unsigned int *nas_owner_lifetime_status,
        enum expose_qmi_nas_auto_register_cellular_done_action_state
            *nas_owner_lifetime_cellular_action_state
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE
        , unsigned int *ims_wds_second_start_status,
        enum expose_qmi_nas_auto_register_cellular_done_action_state
            *ims_wds_second_start_cellular_action_state
#endif
        ) {
    static const uint8_t secondary_subscription_tlv[] = {
        0x01u, 0x01u, 0x00u, 0x01u,
    };
    static const uint8_t automatic_registration_tlv[] = {
        0x01u, 0x01u, 0x00u, 0x01u,
    };
    const enum expose_qmi_nas_auto_register_strategy strategy =
        compiled_nas_auto_register_strategy();
    const char *strategy_name =
        expose_qmi_nas_auto_register_strategy_name(strategy);
    const int treatment_sends =
        expose_qmi_nas_auto_register_treatment_sends(strategy);
    const int tail_sends =
        expose_qmi_nas_auto_register_tail_sends(strategy);
    struct qmi_client client = { .fd = -1 };
    struct expose_qmi_nas_auto_register_progress progress = {
        .nas_next_transaction = 1u,
        .ims_wds_next_transaction =
            EXPOSE_QMI_IMSA_PRE_WINDOW_IMS_WDS_TRANSACTION,
        .imsa_next_transaction =
            EXPOSE_QMI_IMSA_PRE_WINDOW_INITIAL_TRANSACTION,
    };
    struct imsa_pre_slot_observation imsa_entry = { 0 };
    enum imsa_pre_receive_result imsa_receive_result;
    enum nas_auto_register_receive_result receive_result;
    uint8_t registration_state = UINT8_MAX;
    int64_t prefix_deadline_ms;
    int64_t origin_ms;
    unsigned int prefix_sent_before;
    int prefix_request_result;
    unsigned int slot;

    if (strategy_name == NULL || treatment_sends < 0 || tail_sends < 0 ||
            imsa_client == NULL ||
            ims_wds_client == NULL || observation == NULL ||
            nas_serving_observation == NULL ||
            nas_legacy_registration_one == NULL ||
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE
            ims_link_liveness_status == NULL ||
            cellular_action_state == NULL ||
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE
            nas_owner_lifetime_status == NULL ||
            nas_owner_lifetime_cellular_action_state == NULL ||
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE
            ims_wds_second_start_status == NULL ||
            ims_wds_second_start_cellular_action_state == NULL ||
#endif
            imsa_client->fd < 0 ||
            ims_wds_client->fd < 0 || imsa_client->transaction !=
                EXPOSE_QMI_IMSA_PRE_WINDOW_INITIAL_TRANSACTION ||
            ims_wds_client->transaction !=
                EXPOSE_QMI_IMSA_PRE_WINDOW_IMS_WDS_TRANSACTION ||
            !expose_qmi_nas_auto_register_tlv_is_exact(
                automatic_registration_tlv,
                sizeof(automatic_registration_tlv)))
        return report_nas_auto_register_invalid(&client, strategy, -1,
            EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_OPEN,
            EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_INTERNAL_CONTRACT,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_INTERNAL_CONTRACT, &progress);
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE
    if (ims_link_liveness_runtime.fd >= 0)
        return report_nas_auto_register_invalid(&client, strategy, -1,
            EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_OPEN,
            EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_INTERNAL_CONTRACT,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_INTERNAL_CONTRACT, &progress);
    memset(&ims_link_liveness_runtime, 0,
        sizeof(ims_link_liveness_runtime));
    ims_link_liveness_runtime.fd = -1;
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE
    if (nas_owner_lifetime_runtime.retained_client.fd >= 0)
        return report_nas_auto_register_invalid(&client, strategy, -1,
            EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_OPEN,
            EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_INTERNAL_CONTRACT,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_INTERNAL_CONTRACT, &progress);
    memset(&nas_owner_lifetime_runtime, 0,
        sizeof(nas_owner_lifetime_runtime));
    nas_owner_lifetime_runtime.retained_client.fd = -1;
    nas_owner_lifetime_runtime.status =
        EXPOSE_QMI_NAS_OWNER_LIFETIME_NOT_ATTEMPTED;
    nas_owner_lifetime_runtime.action_state =
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_BEFORE_PREFIX;
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE
    memset(&ims_wds_second_start_runtime, 0,
        sizeof(ims_wds_second_start_runtime));
    ims_wds_second_start_runtime.status =
        EXPOSE_QMI_IMS_WDS_SECOND_START_NOT_ATTEMPTED;
    ims_wds_second_start_runtime.rejection_class =
        EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_NOT_APPLICABLE;
#endif
    if (client_open(&client, 3u) != 0)
        return report_nas_auto_register_invalid(&client, strategy, -1,
            EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_OPEN,
            EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_LOOKUP,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_OPEN, &progress);
    if (client.transaction != 1u)
        return report_nas_auto_register_invalid(&client, strategy, -1,
            EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_OPEN,
            EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_TRANSACTION,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_INTERNAL_CONTRACT, &progress);

    prefix_deadline_ms = monotonic_milliseconds();
    if (prefix_deadline_ms < 0 || prefix_deadline_ms > INT64_MAX - 30000)
        return report_nas_auto_register_invalid(&client, strategy, -1,
            EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_BIND_RESPONSE,
            EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_CLOCK,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_BIND_RESPONSE,
            &progress);
    prefix_deadline_ms += 30000;
    if (send_and_receive_nas_auto_register_request(&client,
            EXPOSE_QMI_NAS_BIND_SUBSCRIPTION, secondary_subscription_tlv,
            sizeof(secondary_subscription_tlv), 0u, prefix_deadline_ms, NULL,
            &progress, &receive_result) != 0)
        return report_nas_auto_register_invalid(&client, strategy, -1,
            EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_BIND_RESPONSE,
            nas_auto_register_receive_invalid_reason(receive_result),
            progress.nas_requests_sent == 0u ?
                EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_BIND_SEND :
                EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_BIND_RESPONSE,
            &progress);

#define EXPOSE_NAS_PREFIX_REQUEST(message_id, boundary_value, send_check, response_check, serving_required) do { \
    prefix_deadline_ms = monotonic_milliseconds(); \
    if (prefix_deadline_ms < 0 || prefix_deadline_ms > INT64_MAX - 30000) \
        return report_nas_auto_register_invalid(&client, strategy, -1, \
            (boundary_value), EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_CLOCK, \
            (response_check), &progress); \
    prefix_deadline_ms += 30000; \
    prefix_sent_before = progress.nas_requests_sent; \
    prefix_request_result = send_and_receive_nas_auto_register_request( \
            &client, (message_id), \
            NULL, 0u, (serving_required), prefix_deadline_ms, \
            (serving_required) != 0u ? &registration_state : NULL, \
            &progress, &receive_result); \
    if (prefix_request_result != 0) \
        return report_nas_auto_register_invalid(&client, strategy, -1, \
            (boundary_value), \
            prefix_request_result < 0 ? \
                EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_TRANSPORT : \
                nas_auto_register_receive_invalid_reason(receive_result), \
            progress.nas_requests_sent == prefix_sent_before ? \
                (send_check) : (response_check), &progress); \
} while (0)

    EXPOSE_NAS_PREFIX_REQUEST(EXPOSE_QMI_NAS_GET_SERVING_SYSTEM,
        EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_SERVING_RESPONSE,
        EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_SERVING_SEND,
        EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_SERVING_RESPONSE, 1u);
    if (registration_state == 1u)
        return report_nas_auto_register_invalid(&client, strategy, -1,
            EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_SERVING_RESPONSE,
            EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_SERVING_STATE,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_SERVING_RESPONSE,
            &progress);
    EXPOSE_NAS_PREFIX_REQUEST(EXPOSE_QMI_NAS_GET_SYSTEM_INFO,
        EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_SYSTEM_RESPONSE,
        EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_SYSTEM_SEND,
        EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_SYSTEM_RESPONSE, 0u);
    EXPOSE_NAS_PREFIX_REQUEST(EXPOSE_QMI_NAS_GET_SIGNAL_INFO,
        EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_SIGNAL_RESPONSE,
        EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_SIGNAL_SEND,
        EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_SIGNAL_RESPONSE, 0u);
    EXPOSE_NAS_PREFIX_REQUEST(EXPOSE_QMI_NAS_GET_RF_BAND_INFO,
        EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_RF_BAND_RESPONSE,
        EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_RF_BAND_SEND,
        EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_RF_BAND_RESPONSE, 0u);
#undef EXPOSE_NAS_PREFIX_REQUEST

    if (progress.nas_requests_sent !=
            EXPOSE_QMI_NAS_AUTO_REGISTER_PREFIX_REQUESTS ||
            progress.nas_responses !=
                EXPOSE_QMI_NAS_AUTO_REGISTER_PREFIX_REQUESTS ||
            client.transaction !=
                EXPOSE_QMI_NAS_AUTO_REGISTER_TREATMENT_TRANSACTION)
        return report_nas_auto_register_invalid(&client, strategy, -1,
            EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_RF_BAND_RESPONSE,
            EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_TRANSACTION,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_TRANSACTION, &progress);
    *nas_serving_observation = 0u;
    *nas_legacy_registration_one = 0u;
    printf("nas_auto_register phase=prefix-terminal strategy=%s result=complete common_prefix_requests=5 common_prefix_responses=5 nas_legacy_registration_one=0 nas_requests_sent=5 nas_responses=5 nas_transactions_reserved=0 nas_indications_consumed=%u nas_next_transaction=6 ims_wds_next_transaction=8 imsa_next_transaction=3\n",
        strategy_name, progress.nas_indications_consumed);

    imsa_receive_result = drain_imsa_pre_nowait(imsa_client,
        EXPOSE_QMI_IMSA_PRE_WINDOW_QUIET_RX, 0u, INT64_MAX, &imsa_entry);
    if (imsa_receive_result != IMSA_PRE_RECEIVE_CONSUMED)
        return report_nas_auto_register_invalid(&client, strategy, -1,
            EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_ENTRY_IMSA_DRAIN,
            EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_IMSA_DRAIN,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_ENTRY_IMSA_DRAIN, &progress);
    progress.imsa_drain_checkpoints = 1u;
    {
        int wds_drain = qmi_drain_observed_indications_nowait(ims_wds_client,
            observe_ims_wds_connected_indication, observation);
        int recovery_result = 0;

        if (wds_drain == 0 && observation->failed)
            recovery_result = observe_ims_wds_recovery_window(ims_wds_client,
                observation);
        if (wds_drain != 0 || observation->failed) {
            (void)report_ims_wds_continuity_invalid(observation,
                "nas-auto-register", -1, "entry",
                wds_drain != 0 ? wds_drain : recovery_result);
            return report_nas_auto_register_invalid(&client, strategy, -1,
                EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_ENTRY_WDS_DRAIN,
                wds_drain == 0 && recovery_result == 0 &&
                    observation->malformed_seen == 0u ?
                    EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_WDS_CONTINUITY :
                    EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_WDS_DRAIN,
                wds_drain == 0 && recovery_result == 0 &&
                    observation->malformed_seen == 0u ?
                    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_ENTRY_WDS_CONTINUITY :
                    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_ENTRY_WDS_DRAIN,
                &progress);
        }
    }
    progress.ims_wds_drains = 1u;
    origin_ms = monotonic_milliseconds();
    if (origin_ms < 0)
        return report_nas_auto_register_invalid(&client, strategy, -1,
            EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_ORIGIN,
            EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_CLOCK,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_ORIGIN_CLOCK, &progress);
    printf("nas_auto_register phase=entry strategy=%s slots=7 slot_ms=9000 request_window_ms=900 rx_cutoff_ms=1000 tail_cutoff_ms=63000 horizon_ms=111000 nas_receive_cap=64 ims_wds_drains=1 imsa_drain_checkpoints=1 nas_requests_sent=5 nas_responses=5 nas_transactions_reserved=0 nas_indications_consumed=%u nas_next_transaction=6 ims_wds_next_transaction=8 imsa_next_transaction=3\n",
        strategy_name, progress.nas_indications_consumed);

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE
    {
        enum expose_qmi_ims_link_liveness_invalid_reason liveness_reason =
            EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_INTERNAL_CONTRACT;
        enum expose_qmi_ims_link_liveness_failed_check liveness_check =
            EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_INTERNAL_CONTRACT;

#define EXPOSE_IMS_LIVENESS_PREP_INVALID(reason_value, check_value) \
    report_ims_link_liveness_invalid(&client, &progress, \
        EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_PREPARE, (reason_value), \
        (check_value), \
        EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID, \
        ims_link_liveness_status, \
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_LIVENESS_PREPARE, \
        cellular_action_state)

        if (observation->first_connected_ms_present != 1u ||
                observation->first_connected_ms < 0 ||
                observation->seen != 1u || observation->failed ||
                observation->current_connected != 1u ||
                expose_qmi_ims_link_liveness_action_origin_offset(
                    observation->first_connected_ms, origin_ms,
                    &ims_link_liveness_runtime.action_origin_offset_ms) != 0)
            return EXPOSE_IMS_LIVENESS_PREP_INVALID(
                EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_CLOCK,
                EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_ACTION_ORIGIN);
        ims_link_liveness_runtime.pulse_ms =
            observation->first_connected_ms +
            (int64_t)EXPOSE_QMI_IMS_LINK_LIVENESS_FIRST_CONNECTED_AGE_MS;
        if (prepare_ims_link_liveness_socket(
                &ims_link_liveness_runtime, &liveness_reason,
                &liveness_check) != 0)
            return EXPOSE_IMS_LIVENESS_PREP_INVALID(liveness_reason,
                liveness_check);
#undef EXPOSE_IMS_LIVENESS_PREP_INVALID
    }
#endif
    /* Each slot has one shared response window and one receive-only boundary
     * closure.  V23 reserves transaction 6 in both arms, then either sends and
     * requires all transactions 7..30 or validates and reserves all 24 without
     * a datagram.  Both arms keep the same pumps and absolute deadlines.
     * @ref LLP 0157#images-155-and-156-results-and-v23-nas-tail-query-discriminator
     * — isolate only the whole late NAS query package. */
    for (slot = 0u; slot < EXPOSE_QMI_NAS_AUTO_REGISTER_SLOTS; slot++) {
        uint32_t slot_offset_ms;
        int64_t slot_start_ms;
        int64_t request_deadline_ms;
        int64_t receive_cutoff_ms;
        int64_t slot_end_ms;
        unsigned int request_sent = 0u;
        unsigned int response_successes = 0u;
        unsigned int transaction_reserved = 0u;
        unsigned int response_seen = 0u;

        if (expose_qmi_nas_auto_register_offset_ms(slot, 0u,
                &slot_offset_ms) != 0 ||
                (slot_start_ms = nas_auto_register_deadline(origin_ms,
                    slot_offset_ms)) < 0 ||
                (request_deadline_ms = nas_auto_register_deadline(origin_ms,
                    slot_offset_ms +
                        EXPOSE_QMI_NAS_AUTO_REGISTER_REQUEST_WINDOW_MS)) < 0 ||
                (receive_cutoff_ms = nas_auto_register_deadline(origin_ms,
                    slot_offset_ms +
                        EXPOSE_QMI_NAS_AUTO_REGISTER_RX_CUTOFF_MS)) < 0 ||
                (slot_end_ms = nas_auto_register_deadline(origin_ms,
                    slot_offset_ms +
                        EXPOSE_QMI_NAS_AUTO_REGISTER_SLOT_MS)) < 0)
            return report_nas_auto_register_invalid(&client, strategy,
                (int)slot,
                EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_SLOT_START,
                EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_CLOCK,
                EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_SLOT_START_CLOCK,
                &progress);
        if (wait_until_nas_auto_register_deadline(slot_start_ms) != 0)
            return report_nas_auto_register_invalid(&client, strategy,
                (int)slot,
                EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_SLOT_START,
                EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_DEADLINE,
                EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_SLOT_START_DEADLINE,
                &progress);
        if (slot == 0u) {
            if (client.transaction !=
                    EXPOSE_QMI_NAS_AUTO_REGISTER_TREATMENT_TRANSACTION)
                return report_nas_auto_register_invalid(&client, strategy,
                    0, EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_SLOT_START,
                    EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_TRANSACTION,
                    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_TRANSACTION,
                    &progress);
            if (treatment_sends != 0) {
                int send_result = send_and_receive_nas_auto_register_request(
                    &client, EXPOSE_QMI_NAS_INITIATE_NETWORK_REGISTER,
                    automatic_registration_tlv,
                    sizeof(automatic_registration_tlv), 0u,
                    request_deadline_ms, NULL, &progress, &receive_result);

                request_sent = 1u;
                if (send_result != 0)
                    return report_nas_auto_register_invalid(&client, strategy,
                        0,
                        EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_REQUEST_WINDOW,
                        send_result < 0 ?
                            EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_TRANSPORT :
                            nas_auto_register_receive_invalid_reason(
                                receive_result),
                        send_result < 0 ?
                            EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_REQUEST_SEND :
                            EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_REQUEST_RESPONSE,
                        &progress);
                response_successes = 1u;
            } else {
                if (client.transaction !=
                        EXPOSE_QMI_NAS_AUTO_REGISTER_TREATMENT_TRANSACTION ||
                        !expose_qmi_nas_auto_register_tlv_is_exact(
                            automatic_registration_tlv,
                            sizeof(automatic_registration_tlv)))
                    return report_nas_auto_register_invalid(&client, strategy,
                        0,
                        EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_REQUEST_WINDOW,
                        EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_TRANSACTION,
                        EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_TREATMENT_RESERVE,
                        &progress);
                client.transaction++;
                progress.nas_next_transaction = client.transaction;
                progress.nas_transactions_reserved = 1u;
                transaction_reserved = 1u;
            }
        } else {
            unsigned int ordinal;

            for (ordinal = 0u; ordinal <
                    EXPOSE_QMI_NAS_AUTO_REGISTER_COMMON_REQUESTS_PER_SLOT;
                    ordinal++) {
                uint16_t expected_transaction;
                uint16_t message;
                uint8_t tail_registration = UINT8_MAX;
                int send_result;

                if (expose_qmi_nas_auto_register_common_request(slot,
                        ordinal, &expected_transaction, &message) != 0 ||
                        client.transaction != expected_transaction)
                    return report_nas_auto_register_invalid(&client, strategy,
                        (int)slot,
                        EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_REQUEST_WINDOW,
                        EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_TRANSACTION,
                        tail_sends != 0 ?
                            EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_TRANSACTION :
                            EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_TREATMENT_RESERVE,
                        &progress);
                if (tail_sends != 0) {
                    send_result = send_and_receive_nas_auto_register_request(
                        &client, message, NULL, 0u, ordinal == 0u,
                        request_deadline_ms,
                        ordinal == 0u ? &tail_registration : NULL,
                        &progress, &receive_result);
                    if (send_result != 0)
                        return report_nas_auto_register_invalid(&client,
                            strategy, (int)slot,
                            EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_REQUEST_WINDOW,
                            send_result < 0 ?
                                EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_TRANSPORT :
                                nas_auto_register_receive_invalid_reason(
                                    receive_result),
                            send_result < 0 ?
                                EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_REQUEST_SEND :
                                EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_REQUEST_RESPONSE,
                            &progress);
                    request_sent++;
                    response_successes++;
                    if (ordinal == 0u && tail_registration == 1u)
                        progress.nas_legacy_registration_one = 1u;
                } else {
                    /* common_request() closed the exact transaction/message
                     * tuple above.  Advancing only this local cursor provides
                     * reservation credit without constructing or sending a
                     * QMI datagram; the receive pumps below reject any type-2.
                     */
                    client.transaction++;
                    progress.nas_next_transaction = client.transaction;
                    progress.nas_transactions_reserved++;
                    transaction_reserved++;
                }
            }
        }
        receive_result = pump_nas_auto_register_until(&client,
            request_deadline_ms, 0u, 0u, 0u, 0u, &response_seen, NULL,
            &progress);
        if (receive_result != NAS_AUTO_REGISTER_RECEIVE_OK)
            return report_nas_auto_register_invalid(&client, strategy,
                (int)slot,
                EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_REQUEST_WINDOW,
                nas_auto_register_receive_invalid_reason(receive_result),
                EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_REQUEST_WINDOW_RX,
                &progress);
        progress.nas_drain_checkpoints++;
        receive_result = pump_nas_auto_register_until(&client,
            receive_cutoff_ms, 0u, 0u, 0u, 0u, &response_seen, NULL,
            &progress);
        if (receive_result != NAS_AUTO_REGISTER_RECEIVE_OK)
            return report_nas_auto_register_invalid(&client, strategy,
                (int)slot, EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_RX_CUTOFF,
                nas_auto_register_receive_invalid_reason(receive_result),
                EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_RX_CUTOFF_RX, &progress);
        progress.nas_drain_checkpoints++;
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE
        /* @ref LLP 0157#v26-c0-plus110-late-ims-router-solicitation-discriminator
         * — act after the existing slot-4 RX cutoff, then resume its deadline. */
        if (slot == EXPOSE_QMI_IMS_LINK_LIVENESS_NAS_SLOT) {
            int liveness_result = run_ims_link_liveness_slot4_action(
                &client, &progress, ims_wds_client, observation,
                ims_link_liveness_status, cellular_action_state);

            if (liveness_result != 0) return liveness_result;
        }
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE
        /* @ref LLP 0157#v30-a0-plus46000-accepted-second-same-owner-ims-wds-start-discriminator
         * — split only slot 5 after its RX cutoff and close the fixed action
         * receive window before resuming the inherited NAS schedule. */
        if (slot == EXPOSE_QMI_IMS_WDS_SECOND_START_NAS_SLOT) {
            int second_start_result;

            if (!expose_qmi_ims_wds_second_start_nas_progress_is_exact(
                    EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION, &progress))
                return report_nas_auto_register_invalid(&client, strategy,
                    (int)slot,
                    EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_RX_CUTOFF,
                    EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_TRANSACTION,
                    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_TRANSACTION,
                    &progress);
            second_start_result = run_ims_wds_second_start_slot5_action(
                &progress, ims_wds_client, observation, origin_ms,
                ims_wds_second_start_status,
                ims_wds_second_start_cellular_action_state);
            if (second_start_result != 0) return second_start_result;
        }
#endif
        if (wait_until_nas_auto_register_deadline(slot_end_ms) != 0)
            return report_nas_auto_register_invalid(&client, strategy,
                (int)slot, EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_SLOT_END,
                EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_DEADLINE,
                EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_SLOT_END_DEADLINE,
                &progress);
        progress.nas_slots_completed++;
        progress.nas_next_transaction = client.transaction;
        if (!expose_qmi_nas_auto_register_progress_is_exact(strategy, 0u,
                &progress))
            return report_nas_auto_register_invalid(&client, strategy,
                (int)slot, EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_SLOT_END,
                EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_TRANSACTION,
                EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_TRANSACTION, &progress);
        *nas_legacy_registration_one =
            progress.nas_legacy_registration_one;
        printf("nas_auto_register phase=slot strategy=%s slot=%u boundary=slot-end request_sent=%u response_successes=%u transaction_reserved=%u nas_legacy_registration_one=%u nas_requests_sent=%u nas_responses=%u nas_transactions_reserved=%u nas_slots_completed=%u nas_drain_checkpoints=%u nas_indications_consumed=%u nas_next_transaction=%u ims_wds_next_transaction=%u imsa_next_transaction=3\n",
            strategy_name, slot, request_sent, response_successes,
            transaction_reserved, progress.nas_legacy_registration_one,
            progress.nas_requests_sent, progress.nas_responses,
            progress.nas_transactions_reserved,
            progress.nas_slots_completed, progress.nas_drain_checkpoints,
            progress.nas_indications_consumed,
            progress.nas_next_transaction,
            progress.ims_wds_next_transaction);
    }
    receive_result = drain_nas_auto_register_nowait(&client, &progress);
    if (receive_result != NAS_AUTO_REGISTER_RECEIVE_OK)
        return report_nas_auto_register_invalid(&client, strategy, 7,
            EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_WINDOW_END,
            nas_auto_register_receive_invalid_reason(receive_result),
            EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_WINDOW_END_RX, &progress);
    progress.nas_drain_checkpoints++;
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE
    {
        int owner_result;

        if (!expose_qmi_nas_owner_lifetime_nas_progress_is_exact(
                compiled_nas_owner_lifetime_strategy(), 0u, 0u, &progress))
            return report_nas_auto_register_invalid(&client, strategy, 7,
                EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_WINDOW_END,
                EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_TRANSACTION,
                EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_TRANSACTION, &progress);
        owner_result = run_nas_owner_lifetime_cutoff_action(&client,
            &progress, ims_wds_client, observation, origin_ms,
            nas_owner_lifetime_status,
            nas_owner_lifetime_cellular_action_state);

        if (owner_result != 0)
            return owner_result;
    }
    printf("nas_auto_register phase=cutoff strategy=%s slot=7 boundary=window-end result=complete action_window_status=0 nas_requests_sent=%u nas_responses=%u nas_transactions_reserved=%u nas_slots_completed=7 nas_drain_checkpoints=15 nas_indications_consumed=%u nas_next_transaction=31 owner_closed=%u ims_wds_next_transaction=%u imsa_next_transaction=3\n",
        strategy_name, progress.nas_requests_sent, progress.nas_responses,
        progress.nas_transactions_reserved, progress.nas_indications_consumed,
        progress.owner_closed, progress.ims_wds_next_transaction);
#else
    close_nas_auto_register_owner(&client, &progress);
    if (!expose_qmi_nas_auto_register_progress_is_exact(strategy, 1u,
            &progress))
        return report_nas_auto_register_invalid(&client, strategy, 7,
            EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_OWNER_CLOSE,
            EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_TRANSACTION,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_OWNER_CLOSE, &progress);
    printf("nas_auto_register phase=cutoff strategy=%s slot=7 boundary=window-end result=complete action_window_status=0 nas_requests_sent=%u nas_responses=%u nas_transactions_reserved=%u nas_slots_completed=7 nas_drain_checkpoints=15 nas_indications_consumed=%u nas_next_transaction=31 owner_closed=1 ims_wds_next_transaction=%u imsa_next_transaction=3\n",
        strategy_name, progress.nas_requests_sent, progress.nas_responses,
        progress.nas_transactions_reserved,
        progress.nas_indications_consumed,
        progress.ims_wds_next_transaction);
#endif
    return EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_COMPLETE;
}
#endif

static int observe_imsa_final_indication(uint16_t message_id,
        const uint8_t *packet, size_t packet_length, void *opaque) {
    (void)packet;
    (void)packet_length;
    (void)opaque;
    return expose_qmi_imsa_indication_message_is_expected(message_id) ?
        0 : -1;
}

static int drain_imsa_final_indications_nowait(struct qmi_client *client) {
    return qmi_drain_observed_indications_nowait(client,
        observe_imsa_final_indication, NULL);
}

static int report_imsa_final_observation_invalid_with_check(
        enum expose_qmi_wds_final_observation_strategy strategy,
        int slot,
        enum expose_qmi_wds_final_observation_boundary boundary,
        enum expose_qmi_wds_final_observation_invalid_reason reason,
        enum expose_qmi_wds_final_observation_failed_check failed_check,
        const struct expose_qmi_wds_connected_observation *observation,
        unsigned int slots_completed, unsigned int wds_drains,
        unsigned int registration_requests, unsigned int voice_requests,
        uint16_t imsa_next_transaction,
        uint16_t ims_wds_next_transaction) {
    const char *strategy_name =
        expose_qmi_wds_final_observation_strategy_name(strategy);
    const char *pre_strategy_name =
        expose_qmi_imsa_pre_window_strategy_name(
            compiled_imsa_pre_window_strategy());
    const char *boundary_name =
        expose_qmi_wds_final_observation_boundary_name(boundary);
    const char *reason_name =
        expose_qmi_wds_final_observation_invalid_name(reason);
    const char *failed_check_name =
        expose_qmi_wds_final_observation_failed_check_name(failed_check);
    const char *final_age =
        expose_qmi_wds_final_age_3s_bucket_name(observation);
    unsigned int final_window_status =
        reason == EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_WDS_CONTINUITY ?
        2u : 1u;

    if (strategy_name == NULL || pre_strategy_name == NULL ||
            boundary_name == NULL ||
            reason_name == NULL || failed_check_name == NULL ||
            final_age == NULL ||
            ((reason == EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_PREREQUISITE) !=
             (failed_check != EXPOSE_QMI_WDS_FINAL_CHECK_NONE)))
        return 2;
    printf("ims_final_observation phase=invalid strategy=%s pre_strategy=%s slot=%d boundary=%s reason=%s failed_check=%s final_window_status=%u slots_completed=%u wds_drains=%u imsa_registration_requests=%u imsa_voice_requests=%u imsa_next_transaction=%u ims_wds_next_transaction=%u final_age_3s_bucket=%s\n",
        strategy_name, pre_strategy_name, slot, boundary_name, reason_name,
        failed_check_name,
        final_window_status, slots_completed, wds_drains,
        registration_requests, voice_requests, imsa_next_transaction,
        ims_wds_next_transaction, final_age);
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE
    {
        /* Reclassify only a well-formed final WDS continuity terminal.  The
         * inherited final-invalid record stays intact, while the shared lane adds the
         * predeclared broad endpoint and normalized boundary progress.
         * @ref LLP 0157#images-155-and-156-results-and-v23-nas-tail-query-discriminator
         * — semantic disconnects are interpretable; receive failures are not. */
        const enum expose_qmi_nas_auto_register_strategy nas_strategy =
            compiled_nas_auto_register_strategy();
        const char *nas_strategy_name =
            expose_qmi_nas_auto_register_strategy_name(nas_strategy);
        const char *nas_boundary_name =
            expose_qmi_nas_auto_register_final_boundary_name(boundary);
        const char *cause_shape = expose_qmi_wds_cause_shape_name(
            observation->first_nonconnected_cause_shape);
        const char *basic_end = expose_qmi_wds_basic_end_name(
            observation->first_nonconnected_basic_end);
        const char *verbose_type = expose_qmi_wds_verbose_type_name(
            observation->first_nonconnected_verbose_type);
        const char *verbose_end = expose_qmi_wds_verbose_end_name(
            observation->first_nonconnected_verbose_end);
        const char *bearer_age =
            expose_qmi_wds_first_nonconnected_age_bucket_name(observation);
        unsigned int continuity_drains;

        switch (boundary) {
        case EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_ENTRY:
            continuity_drains = 0u;
            break;
        case EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_START:
            continuity_drains = slots_completed * 2u;
            break;
        case EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_POST_SUBSLOTS:
            continuity_drains = slots_completed * 2u + 1u;
            break;
        case EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_WINDOW_END:
        default:
            continuity_drains =
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_WDS_DRAINS - 1u;
            break;
        }
        if (nas_strategy_name == NULL || nas_boundary_name == NULL ||
                cause_shape == NULL || basic_end == NULL ||
                verbose_type == NULL || verbose_end == NULL ||
                bearer_age == NULL)
            return 2;
        if (reason ==
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_WDS_CONTINUITY) {
            enum expose_qmi_nas_auto_register_continuity_status status =
                expose_qmi_nas_auto_register_continuity_classify(observation,
                    0u, 0u);
            const char *result =
                expose_qmi_nas_auto_register_continuity_result_name(status);

            if (result == NULL || (status !=
                    EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_TARGET_DISCONNECTED &&
                    status !=
                    EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NON_TARGET))
                return 2;
            printf("nas_auto_register_continuity phase=terminal strategy=%s boundary=%s result=%s continuity_status=%u final_slots_completed=%u final_wds_drains=%u status=%s reconfiguration=%u wrong_family=%u recovered=%u current_connected=%u malformed=0 drain=0 cause_shape=%s basic_end=%s verbose_type=%s verbose_end=%s bearer_age_5s_bucket=%s final_age_3s_bucket=%s nas_next_transaction=31 ims_wds_next_transaction=%u imsa_next_transaction=3\n",
                nas_strategy_name, nas_boundary_name, result, status,
                slots_completed, continuity_drains,
                ims_wds_continuity_status(observation),
                observation->reconfiguration_seen,
                observation->wrong_family_seen,
                observation->recovered_after_transition,
                observation->current_connected, cause_shape, basic_end,
                verbose_type, verbose_end, bearer_age, final_age,
                ims_wds_next_transaction);
            return status ==
                    EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_TARGET_DISCONNECTED ?
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_TARGET_DISCONNECTED_COMPLETE :
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_NON_TARGET_COMPLETE;
        }
        printf("nas_auto_register_continuity phase=invalid strategy=%s boundary=%s result=infrastructure-invalid continuity_status=1 final_slots_completed=%u final_wds_drains=%u status=%s reconfiguration=%u wrong_family=%u recovered=%u current_connected=%u malformed=%u drain=%u cause_shape=%s basic_end=%s verbose_type=%s verbose_end=%s bearer_age_5s_bucket=%s final_age_3s_bucket=%s nas_next_transaction=31 ims_wds_next_transaction=%u imsa_next_transaction=3\n",
            nas_strategy_name, nas_boundary_name, slots_completed,
            continuity_drains, ims_wds_continuity_status(observation),
            observation->reconfiguration_seen,
            observation->wrong_family_seen,
            observation->recovered_after_transition,
            observation->current_connected, observation->malformed_seen,
            reason == EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_WDS_DRAIN,
            cause_shape, basic_end, verbose_type, verbose_end, bearer_age,
            final_age, ims_wds_next_transaction);
    }
#endif
    return 2;
}

static int report_imsa_final_observation_invalid(
        enum expose_qmi_wds_final_observation_strategy strategy,
        int slot,
        enum expose_qmi_wds_final_observation_boundary boundary,
        enum expose_qmi_wds_final_observation_invalid_reason reason,
        const struct expose_qmi_wds_connected_observation *observation,
        unsigned int slots_completed, unsigned int wds_drains,
        unsigned int registration_requests, unsigned int voice_requests,
        uint16_t ims_wds_next_transaction) {
    return report_imsa_final_observation_invalid_with_check(strategy, slot,
        boundary, reason, EXPOSE_QMI_WDS_FINAL_CHECK_NONE, observation,
        slots_completed, wds_drains, registration_requests, voice_requests,
        compiled_imsa_pre_window_strategy() ==
            EXPOSE_QMI_IMSA_PRE_WINDOW_QUERY_REGISTRATION ? 63u : 3u,
        ims_wds_next_transaction);
}

static int drain_final_observation_wds(
        struct qmi_client *ims_wds_client,
        struct expose_qmi_wds_connected_observation *observation,
        enum expose_qmi_wds_final_observation_strategy strategy,
        int slot,
        enum expose_qmi_wds_final_observation_boundary boundary,
        unsigned int slots_completed, unsigned int *wds_drains,
        unsigned int registration_requests, unsigned int voice_requests) {
    const char *boundary_name =
        expose_qmi_wds_final_observation_boundary_name(boundary);
    int drain_result;

    if (ims_wds_client == NULL || observation == NULL ||
            wds_drains == NULL || boundary_name == NULL)
        return report_imsa_final_observation_invalid(strategy, slot,
            boundary, EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_OBSERVER,
            observation, slots_completed,
            wds_drains == NULL ? 0u : *wds_drains,
            registration_requests, voice_requests,
            ims_wds_client == NULL ? 0u : ims_wds_client->transaction);
    drain_result = qmi_drain_observed_indications_nowait(ims_wds_client,
        observe_ims_wds_connected_indication, observation);
    if (drain_result == 0 && !observation->failed) {
        (*wds_drains)++;
        return 0;
    }
    if (observation->failed) {
        int recovery_result = drain_result == 0 ?
            observe_ims_wds_recovery_window(ims_wds_client, observation) :
            0;

        if (drain_result == 0) drain_result = recovery_result;
        (void)report_ims_wds_continuity_invalid(observation,
            "final-observation", slot, boundary_name, drain_result);
        return report_imsa_final_observation_invalid(strategy, slot, boundary,
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE
            drain_result == 0 && observation->malformed_seen == 0u ?
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_WDS_CONTINUITY :
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_WDS_DRAIN,
#else
            EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_WDS_CONTINUITY,
#endif
            observation, slots_completed, *wds_drains,
            registration_requests, voice_requests,
            ims_wds_client->transaction);
    }
    return report_imsa_final_observation_invalid(strategy, slot, boundary,
        EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_WDS_DRAIN, observation,
        slots_completed, *wds_drains, registration_requests, voice_requests,
        ims_wds_client->transaction);
}

static int run_imsa_fixed_final_observation(struct qmi_client *imsa_client,
        struct qmi_client *ims_wds_client,
        struct expose_qmi_wds_connected_observation *observation,
        const struct expose_qmi_wds_final_observation_contract *contract) {
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW_QUIET
    const enum expose_qmi_wds_final_observation_strategy strategy =
        EXPOSE_QMI_WDS_FINAL_OBSERVATION_QUIET_WDS_RX;
    const unsigned int expected_imsa_delta = 0u;
    const int completion_code =
        EXPOSE_QMI_WDS_FINAL_OBSERVATION_QUIET_COMPLETE;
#else
    const enum expose_qmi_wds_final_observation_strategy strategy =
        EXPOSE_QMI_WDS_FINAL_OBSERVATION_PAIRED_IMSA;
    const unsigned int expected_imsa_delta = 32u;
    const int completion_code =
        EXPOSE_QMI_WDS_FINAL_OBSERVATION_POLL_COMPLETE;
#endif
    const char *strategy_name =
        expose_qmi_wds_final_observation_strategy_name(strategy);
    const char *pre_strategy_name =
        expose_qmi_imsa_pre_window_strategy_name(
            compiled_imsa_pre_window_strategy());
    uint16_t initial_imsa_transaction;
    uint16_t initial_wds_transaction;
    unsigned int registration_requests = 0u;
    unsigned int voice_requests = 0u;
    unsigned int ready_samples = 0u;
    unsigned int slots_completed = 0u;
    unsigned int wds_drains = 0u;
    int64_t origin_ms;
    unsigned int slot;
    enum expose_qmi_wds_final_observation_failed_check failed_check;

    if (strategy_name == NULL || pre_strategy_name == NULL ||
            imsa_client == NULL ||
            ims_wds_client == NULL || observation == NULL || contract == NULL)
        return 2;
    failed_check = expose_qmi_wds_final_observation_first_failed_check(
        contract);
    if (failed_check != EXPOSE_QMI_WDS_FINAL_CHECK_NONE)
        return report_imsa_final_observation_invalid_with_check(strategy, -1,
            EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_ENTRY,
            EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_PREREQUISITE,
            failed_check, observation, 0u, 0u, 0u, 0u,
            imsa_client->transaction,
            ims_wds_client == NULL ? 0u : ims_wds_client->transaction);
    initial_imsa_transaction = imsa_client->transaction;
    initial_wds_transaction = ims_wds_client->transaction;

    /* The pre-entry clean drain is also slot zero's +0 checkpoint.  This is
     * the first of exactly 33 WDS drains in either arm; no extra micro-gap
     * receive is admitted between the drain and the monotonic origin.
     * @ref LLP 0157#v17-pre-window-imsa-package-discriminator — both PRE arms
     * retain this same receive-only final bearer-observation schedule. */
    {
        int drain_result = drain_final_observation_wds(ims_wds_client,
            observation, strategy, -1,
            EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_ENTRY, 0u,
            &wds_drains, 0u, 0u);

        if (drain_result != 0) return drain_result;
    }
    origin_ms = monotonic_milliseconds();
    if (origin_ms < 0 || expose_qmi_wds_final_observation_start(observation,
            origin_ms) != 0)
        return report_imsa_final_observation_invalid(strategy, -1,
            EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_ENTRY,
            EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_CLOCK, observation,
            0u, wds_drains, 0u, 0u, ims_wds_client->transaction);
#if defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUERY) || \
        defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUIET)
    printf("ims_final_observation phase=entry strategy=%s pre_strategy=%s slots=16 slot_ms=3000 subslot_ms=1000 request_deadline_ms=900 max_late_ms=100 window_ms=48000 scheduled_wds_drains=33 ims_wds_next_transaction=%u imsa_next_transaction=%u final_age_3s_bucket=absent\n",
        strategy_name, pre_strategy_name, initial_wds_transaction,
        initial_imsa_transaction);
#else
    printf("ims_final_observation phase=entry strategy=%s slots=16 slot_ms=3000 subslot_ms=1000 request_deadline_ms=900 max_late_ms=100 window_ms=48000 scheduled_wds_drains=33 pre_samples=60 ims_wds_next_transaction=%u imsa_next_transaction=%u final_age_3s_bucket=absent\n",
        strategy_name, initial_wds_transaction, initial_imsa_transaction);
#endif

    for (slot = 0u; slot < EXPOSE_QMI_WDS_FINAL_OBSERVATION_SLOTS; slot++) {
#ifndef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW_QUIET
        uint8_t response[1024];
        size_t response_length = 0u;
        uint16_t error = 0xffffu;
        uint32_t registration = UINT32_MAX;
        uint32_t registration_technology = UINT32_MAX;
        uint32_t voice_service = UINT32_MAX;
        uint32_t voice_technology = UINT32_MAX;
        int registration_result = 0;
        int registration_transport_result = 0;
        int voice_result = 0;
        int voice_transport_result = 0;
        int request_error = 0;
        int64_t request_deadline_ms;
#endif
        int64_t boundary_ms;

        if (final_observation_deadline(origin_ms, slot, 0u,
                &boundary_ms) != 0)
            return report_imsa_final_observation_invalid(strategy,
                (int)slot,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_START,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_CLOCK, observation,
                slots_completed, wds_drains, registration_requests,
                voice_requests, ims_wds_client->transaction);
        if (slot != 0u) {
            if (wait_until_final_observation_deadline(boundary_ms) != 0)
                return report_imsa_final_observation_invalid(strategy,
                    (int)slot,
                    EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_START,
                    EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_DEADLINE,
                    observation, slots_completed, wds_drains,
                    registration_requests, voice_requests,
                    ims_wds_client->transaction);
            {
                int drain_result = drain_final_observation_wds(ims_wds_client,
                    observation, strategy, (int)slot,
                    EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_START,
                    slots_completed, &wds_drains, registration_requests,
                    voice_requests);

                if (drain_result != 0) return drain_result;
            }
        }
        if (drain_imsa_final_indications_nowait(imsa_client) != 0)
            return report_imsa_final_observation_invalid(strategy, (int)slot,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_START,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_IMSA_DRAIN,
                observation, slots_completed, wds_drains,
                registration_requests, voice_requests,
                ims_wds_client->transaction);
        if (wait_until_final_observation_deadline(boundary_ms) != 0)
            return report_imsa_final_observation_invalid(strategy, (int)slot,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_START,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_DEADLINE,
                observation, slots_completed, wds_drains,
                registration_requests, voice_requests,
                ims_wds_client->transaction);
        printf("ims_final_observation phase=slot strategy=%s pre_strategy=%s slot=%u boundary=slot-start wds_drains=%u imsa_registration_requests=%u imsa_voice_requests=%u ims_wds_next_transaction=%u\n",
            strategy_name, pre_strategy_name, slot, wds_drains,
            registration_requests,
            voice_requests, ims_wds_client->transaction);

#ifndef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW_QUIET
        if (final_observation_deadline(origin_ms, slot,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_REQUEST_DEADLINE_MS,
                &request_deadline_ms) != 0)
            return report_imsa_final_observation_invalid(strategy, (int)slot,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_START,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_CLOCK, observation,
                slots_completed, wds_drains, registration_requests,
                voice_requests, ims_wds_client->transaction);
        registration_result = qmi_request_observed_until(imsa_client,
            EXPOSE_QMI_IMSA_REGISTRATION_REQUEST_MESSAGE, NULL, 0u, response,
            sizeof(response), &response_length, request_deadline_ms,
            observe_imsa_final_indication, NULL);
        registration_transport_result = registration_result;
        request_error = errno;
        if (registration_result != 0 && imsa_client->transaction ==
                (uint16_t)(initial_imsa_transaction +
                    registration_requests + voice_requests))
            return report_imsa_final_observation_invalid(strategy, (int)slot,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_START,
                request_error == ETIMEDOUT ?
                    EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_DEADLINE :
                    EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_REGISTRATION_QUERY,
                observation, slots_completed, wds_drains,
                registration_requests, voice_requests,
                ims_wds_client->transaction);
        if (imsa_client->transaction !=
                (uint16_t)(initial_imsa_transaction +
                    registration_requests + voice_requests + 1u))
            return report_imsa_final_observation_invalid(strategy, (int)slot,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_START,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_TRANSACTION,
                observation, slots_completed, wds_drains,
                registration_requests, voice_requests,
                ims_wds_client->transaction);
        registration_requests++;
        if (registration_result == 0)
            registration_result = response_result(response, response_length,
                &error);
        if (registration_result == 0) {
            (void)parse_imsa_u32_tlv(response, response_length, 0x12,
                &registration);
            (void)parse_imsa_u32_tlv(response, response_length, 0x14,
                &registration_technology);
        }
        printf("imsa_registration attempt=%u status=%d qmi_error=%u registration=%u technology=%u\n",
            slot, registration_result, error, registration,
            registration_technology);
        if (registration_result != 0)
            return report_imsa_final_observation_invalid(strategy, (int)slot,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_START,
                registration_transport_result != 0 &&
                    request_error == ETIMEDOUT ?
                    EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_DEADLINE :
                    EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_REGISTRATION_QUERY,
                observation, slots_completed, wds_drains,
                registration_requests, voice_requests,
                ims_wds_client->transaction);
#endif

        if (final_observation_deadline(origin_ms, slot,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_SUBSLOT_MS,
                &boundary_ms) != 0 ||
                wait_until_final_observation_deadline(boundary_ms) != 0)
            return report_imsa_final_observation_invalid(strategy, (int)slot,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_START,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_DEADLINE,
                observation, slots_completed, wds_drains,
                registration_requests, voice_requests,
                ims_wds_client->transaction);
        if (drain_imsa_final_indications_nowait(imsa_client) != 0)
            return report_imsa_final_observation_invalid(strategy, (int)slot,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_START,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_IMSA_DRAIN,
                observation, slots_completed, wds_drains,
                registration_requests, voice_requests,
                ims_wds_client->transaction);
        if (wait_until_final_observation_deadline(boundary_ms) != 0)
            return report_imsa_final_observation_invalid(strategy, (int)slot,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_START,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_DEADLINE,
                observation, slots_completed, wds_drains,
                registration_requests, voice_requests,
                ims_wds_client->transaction);

#ifndef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW_QUIET
        response_length = 0u;
        error = 0xffffu;
        if (final_observation_deadline(origin_ms, slot,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_SUBSLOT_MS +
                    EXPOSE_QMI_WDS_FINAL_OBSERVATION_REQUEST_DEADLINE_MS,
                &request_deadline_ms) != 0)
            return report_imsa_final_observation_invalid(strategy, (int)slot,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_START,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_CLOCK, observation,
                slots_completed, wds_drains, registration_requests,
                voice_requests, ims_wds_client->transaction);
        voice_result = qmi_request_observed_until(imsa_client,
            EXPOSE_QMI_IMSA_VOICE_REQUEST_MESSAGE, NULL, 0u, response,
            sizeof(response), &response_length, request_deadline_ms,
            observe_imsa_final_indication, NULL);
        voice_transport_result = voice_result;
        request_error = errno;
        if (voice_result != 0 && imsa_client->transaction ==
                (uint16_t)(initial_imsa_transaction +
                    registration_requests + voice_requests))
            return report_imsa_final_observation_invalid(strategy, (int)slot,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_START,
                request_error == ETIMEDOUT ?
                    EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_DEADLINE :
                    EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_VOICE_QUERY,
                observation, slots_completed, wds_drains,
                registration_requests, voice_requests,
                ims_wds_client->transaction);
        if (imsa_client->transaction !=
                (uint16_t)(initial_imsa_transaction +
                    registration_requests + voice_requests + 1u))
            return report_imsa_final_observation_invalid(strategy, (int)slot,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_START,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_TRANSACTION,
                observation, slots_completed, wds_drains,
                registration_requests, voice_requests,
                ims_wds_client->transaction);
        voice_requests++;
        if (voice_result == 0)
            voice_result = response_result(response, response_length, &error);
        if (voice_result == 0) {
            (void)parse_imsa_u32_tlv(response, response_length, 0x11,
                &voice_service);
            (void)parse_imsa_u32_tlv(response, response_length, 0x14,
                &voice_technology);
        }
        printf("imsa_voice attempt=%u status=%d qmi_error=%u service=%u technology=%u\n",
            slot, voice_result, error, voice_service, voice_technology);
        if (voice_result != 0)
            return report_imsa_final_observation_invalid(strategy, (int)slot,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_START,
                voice_transport_result != 0 && request_error == ETIMEDOUT ?
                    EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_DEADLINE :
                    EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_VOICE_QUERY,
                observation, slots_completed, wds_drains,
                registration_requests, voice_requests,
                ims_wds_client->transaction);
        if (registration == 2u && registration_technology == 1u &&
                voice_service == 2u && voice_technology == 1u)
            ready_samples++;
#endif

        if (final_observation_deadline(origin_ms, slot,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_SUBSLOT_MS * 2u,
                &boundary_ms) != 0 ||
                wait_until_final_observation_deadline(boundary_ms) != 0)
            return report_imsa_final_observation_invalid(strategy, (int)slot,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_POST_SUBSLOTS,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_DEADLINE,
                observation, slots_completed, wds_drains,
                registration_requests, voice_requests,
                ims_wds_client->transaction);
        {
            int drain_result = drain_final_observation_wds(ims_wds_client,
                observation, strategy, (int)slot,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_POST_SUBSLOTS,
                slots_completed, &wds_drains, registration_requests,
                voice_requests);

            if (drain_result != 0) return drain_result;
        }
        if (drain_imsa_final_indications_nowait(imsa_client) != 0)
            return report_imsa_final_observation_invalid(strategy, (int)slot,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_POST_SUBSLOTS,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_IMSA_DRAIN,
                observation, slots_completed, wds_drains,
                registration_requests, voice_requests,
                ims_wds_client->transaction);
        if (wait_until_final_observation_deadline(boundary_ms) != 0)
            return report_imsa_final_observation_invalid(strategy, (int)slot,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_POST_SUBSLOTS,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_DEADLINE,
                observation, slots_completed, wds_drains,
                registration_requests, voice_requests,
                ims_wds_client->transaction);
        slots_completed++;
        printf("ims_final_observation phase=slot strategy=%s pre_strategy=%s slot=%u boundary=slot-post-subslots wds_drains=%u imsa_registration_requests=%u imsa_voice_requests=%u ims_wds_next_transaction=%u\n",
            strategy_name, pre_strategy_name, slot, wds_drains,
            registration_requests,
            voice_requests, ims_wds_client->transaction);
    }

    {
        int64_t cutoff_ms;

        if (final_observation_deadline(origin_ms,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_SLOTS, 0u,
                &cutoff_ms) != 0 ||
                wait_until_final_observation_deadline(cutoff_ms) != 0)
            return report_imsa_final_observation_invalid(strategy, 16,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_WINDOW_END,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_DEADLINE,
                observation, slots_completed, wds_drains,
                registration_requests, voice_requests,
                ims_wds_client->transaction);
    }
    {
        int drain_result = drain_final_observation_wds(ims_wds_client,
            observation, strategy, 16,
            EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_WINDOW_END,
            slots_completed, &wds_drains, registration_requests,
            voice_requests);

        if (drain_result != 0) return drain_result;
    }
    if (drain_imsa_final_indications_nowait(imsa_client) != 0)
        return report_imsa_final_observation_invalid(strategy, 16,
            EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_WINDOW_END,
            EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_IMSA_DRAIN, observation,
            slots_completed, wds_drains, registration_requests,
            voice_requests, ims_wds_client->transaction);
    {
        int64_t cutoff_ms;

        if (final_observation_deadline(origin_ms,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_SLOTS, 0u,
                &cutoff_ms) != 0 ||
                wait_until_final_observation_deadline(cutoff_ms) != 0)
            return report_imsa_final_observation_invalid(strategy, 16,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_WINDOW_END,
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_DEADLINE,
                observation, slots_completed, wds_drains,
                registration_requests, voice_requests,
                ims_wds_client->transaction);
    }
    if (slots_completed != EXPOSE_QMI_WDS_FINAL_OBSERVATION_SLOTS ||
            wds_drains != EXPOSE_QMI_WDS_FINAL_OBSERVATION_WDS_DRAINS ||
            ims_wds_client->transaction != initial_wds_transaction ||
            (uint16_t)(imsa_client->transaction - initial_imsa_transaction) !=
                expected_imsa_delta ||
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW_QUIET
            registration_requests != 0u || voice_requests != 0u ||
#else
            registration_requests != 16u || voice_requests != 16u ||
#endif
            observation->failed || observation->current_connected != 1u)
        return report_imsa_final_observation_invalid(strategy, 16,
            EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_WINDOW_END,
            EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_TRANSACTION, observation,
            slots_completed, wds_drains, registration_requests,
            voice_requests, ims_wds_client->transaction);
    printf("ims_final_observation phase=terminal strategy=%s pre_strategy=%s slot=16 boundary=window-end result=complete final_window_status=0 completion_code=%d slots_completed=16 wds_drains=33 imsa_registration_requests=%u imsa_voice_requests=%u ready_samples=%u ims_wds_next_transaction=%u imsa_next_transaction=%u imsa_transaction_delta=%u final_age_3s_bucket=absent\n",
        strategy_name, pre_strategy_name, completion_code,
        registration_requests, voice_requests, ready_samples,
        initial_wds_transaction,
        imsa_client->transaction, expected_imsa_delta);
    return completion_code;
}

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE
/* The discovery tail has its own strict receive projection so malformed,
 * foreign, duplicate, or over-cap traffic cannot be collapsed into a false
 * readiness boolean.  Packet bytes and peer coordinates remain transient.
 * @ref LLP 0157#images-155-and-156-results-and-v23-nas-tail-query-discriminator
 * — seal continuity before two bounded, privacy-safe IMSA readiness queries. */
enum nas_auto_register_readiness_receive_result {
    NAS_AUTO_REGISTER_READINESS_RECEIVE_OK = 0,
    NAS_AUTO_REGISTER_READINESS_RECEIVE_STOPPED,
    NAS_AUTO_REGISTER_READINESS_RECEIVE_TRANSPORT,
    NAS_AUTO_REGISTER_READINESS_RECEIVE_PEER_MISMATCH,
    NAS_AUTO_REGISTER_READINESS_RECEIVE_PACKET_OVERSIZE,
    NAS_AUTO_REGISTER_READINESS_RECEIVE_WIRE_INVALID,
    NAS_AUTO_REGISTER_READINESS_RECEIVE_UNEXPECTED_RESPONSE,
    NAS_AUTO_REGISTER_READINESS_RECEIVE_UNEXPECTED_PACKET_TYPE,
    NAS_AUTO_REGISTER_READINESS_RECEIVE_UNEXPECTED_INDICATION,
    NAS_AUTO_REGISTER_READINESS_RECEIVE_INDICATION_CAP,
    NAS_AUTO_REGISTER_READINESS_RECEIVE_DEADLINE,
};

static int report_nas_auto_register_readiness_invalid(
        enum expose_qmi_nas_auto_register_strategy strategy, int slot,
        enum expose_qmi_nas_auto_register_readiness_boundary boundary,
        enum expose_qmi_nas_auto_register_readiness_invalid_reason reason,
        enum expose_qmi_nas_auto_register_readiness_failed_check failed_check,
        unsigned int slots_completed, unsigned int registration_requests,
        unsigned int voice_requests, unsigned int response_successes,
        unsigned int registration_ready, unsigned int voice_ready_wwan,
        uint16_t imsa_next_transaction) {
    const char *strategy_name =
        expose_qmi_nas_auto_register_strategy_name(strategy);
    const char *boundary_name =
        expose_qmi_nas_auto_register_readiness_boundary_name(boundary);
    const char *reason_name =
        expose_qmi_nas_auto_register_readiness_invalid_reason_name(reason);
    const char *failed_check_name =
        expose_qmi_nas_auto_register_readiness_failed_check_name(failed_check);

    if (strategy_name == NULL || boundary_name == NULL ||
            reason_name == NULL || failed_check_name == NULL)
        return EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INFRASTRUCTURE_INVALID;
    printf("nas_auto_register_readiness phase=invalid strategy=%s slot=%d boundary=%s reason=%s failed_check=%s readiness_status=1 slots_completed=%u registration_requests=%u voice_requests=%u response_successes=%u registration_ready=%u voice_ready_wwan=%u imsa_next_transaction=%u\n",
        strategy_name, slot, boundary_name, reason_name, failed_check_name,
        slots_completed, registration_requests, voice_requests,
        response_successes, registration_ready, voice_ready_wwan,
        imsa_next_transaction);
    return EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INFRASTRUCTURE_INVALID;
}

static enum nas_auto_register_readiness_receive_result
consume_nas_auto_register_readiness_packet(struct qmi_client *client,
        uint16_t expected_transaction, uint16_t expected_message,
        unsigned int expect_response, unsigned int *response_seen,
        uint8_t *response, size_t response_capacity, size_t *response_length,
        unsigned int *indications_consumed) {
    uint8_t packet[8192];
    struct sockaddr_qrtr sender;
    socklen_t sender_length = sizeof(sender);
    struct qmi_header *header;
    ssize_t length;

    if (client == NULL || client->fd < 0 || expect_response > 1u ||
            response_seen == NULL || indications_consumed == NULL ||
            (expect_response != 0u && (response == NULL ||
             response_length == NULL)))
        return NAS_AUTO_REGISTER_READINESS_RECEIVE_TRANSPORT;
    for (;;) {
        memset(&sender, 0, sizeof(sender));
        sender_length = sizeof(sender);
        length = recvfrom(client->fd, packet, sizeof(packet),
            MSG_DONTWAIT | MSG_TRUNC, (struct sockaddr *)&sender,
            &sender_length);
        if (length >= 0) break;
        if (errno == EINTR && !qmi_stop_requested) continue;
        if (errno == EAGAIN || errno == EWOULDBLOCK)
            return NAS_AUTO_REGISTER_READINESS_RECEIVE_OK;
        return errno == EINTR && qmi_stop_requested ?
            NAS_AUTO_REGISTER_READINESS_RECEIVE_STOPPED :
            NAS_AUTO_REGISTER_READINESS_RECEIVE_TRANSPORT;
    }
    if (sender_length < sizeof(sender) ||
            sender.sq_family != AF_QIPCRTR ||
            sender.sq_node != client->node || sender.sq_port != client->port)
        return NAS_AUTO_REGISTER_READINESS_RECEIVE_PEER_MISMATCH;
    if ((size_t)length > sizeof(packet))
        return NAS_AUTO_REGISTER_READINESS_RECEIVE_PACKET_OVERSIZE;
    if (expose_qmi_wire_validate(packet, (size_t)length) != 0)
        return NAS_AUTO_REGISTER_READINESS_RECEIVE_WIRE_INVALID;
    header = (struct qmi_header *)packet;
    if (header->type == 4u) {
        if (!expose_qmi_imsa_indication_message_is_expected(
                get_le16(&header->message)))
            return NAS_AUTO_REGISTER_READINESS_RECEIVE_UNEXPECTED_INDICATION;
        if (*indications_consumed >=
                EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RECEIVE_CAP)
            return NAS_AUTO_REGISTER_READINESS_RECEIVE_INDICATION_CAP;
        (*indications_consumed)++;
        return NAS_AUTO_REGISTER_READINESS_RECEIVE_OK;
    }
    if (header->type != 2u)
        return NAS_AUTO_REGISTER_READINESS_RECEIVE_UNEXPECTED_PACKET_TYPE;
    if (expect_response == 0u || *response_seen != 0u ||
            get_le16(&header->transaction) != expected_transaction ||
            get_le16(&header->message) != expected_message)
        return NAS_AUTO_REGISTER_READINESS_RECEIVE_UNEXPECTED_RESPONSE;
    if ((size_t)length > response_capacity)
        return NAS_AUTO_REGISTER_READINESS_RECEIVE_PACKET_OVERSIZE;
    memcpy(response, packet, (size_t)length);
    *response_length = (size_t)length;
    *response_seen = 1u;
    return NAS_AUTO_REGISTER_READINESS_RECEIVE_OK;
}

static enum nas_auto_register_readiness_receive_result
pump_nas_auto_register_readiness_until(struct qmi_client *client,
        int64_t deadline_ms, uint16_t expected_transaction,
        uint16_t expected_message, unsigned int *response_seen,
        uint8_t *response, size_t response_capacity, size_t *response_length,
        unsigned int *indications_consumed) {
    for (;;) {
        struct pollfd pollfd = { .fd = client == NULL ? -1 : client->fd,
            .events = POLLIN };
        int64_t now = monotonic_milliseconds();
        int64_t remaining;
        int ready;
        enum nas_auto_register_readiness_receive_result result;

        if (client == NULL || response_seen == NULL || response == NULL ||
                response_length == NULL || indications_consumed == NULL)
            return NAS_AUTO_REGISTER_READINESS_RECEIVE_TRANSPORT;
        if (now < 0) return NAS_AUTO_REGISTER_READINESS_RECEIVE_TRANSPORT;
        if (now >= deadline_ms)
            return *response_seen != 0u ?
                NAS_AUTO_REGISTER_READINESS_RECEIVE_OK :
                NAS_AUTO_REGISTER_READINESS_RECEIVE_DEADLINE;
        remaining = deadline_ms - now;
        ready = poll(&pollfd, 1,
            remaining > INT_MAX ? INT_MAX : (int)remaining);
        if (ready < 0) {
            if (errno == EINTR && !qmi_stop_requested) continue;
            return errno == EINTR && qmi_stop_requested ?
                NAS_AUTO_REGISTER_READINESS_RECEIVE_STOPPED :
                NAS_AUTO_REGISTER_READINESS_RECEIVE_TRANSPORT;
        }
        if (ready == 0) continue;
        if ((pollfd.revents & (POLLERR | POLLHUP | POLLNVAL)) != 0 ||
                (pollfd.revents & POLLIN) == 0)
            return NAS_AUTO_REGISTER_READINESS_RECEIVE_TRANSPORT;
        result = consume_nas_auto_register_readiness_packet(client,
            expected_transaction, expected_message, 1u, response_seen,
            response, response_capacity, response_length,
            indications_consumed);
        if (result != NAS_AUTO_REGISTER_READINESS_RECEIVE_OK) return result;
        if (*response_seen != 0u) {
            now = monotonic_milliseconds();
            if (now < 0)
                return NAS_AUTO_REGISTER_READINESS_RECEIVE_TRANSPORT;
            return now <= deadline_ms ? result :
                NAS_AUTO_REGISTER_READINESS_RECEIVE_DEADLINE;
        }
    }
}

static enum nas_auto_register_readiness_receive_result
drain_nas_auto_register_readiness_nowait(struct qmi_client *client,
        unsigned int *indications_consumed) {
    unsigned int response_seen = 0u;

    for (;;) {
        struct pollfd pollfd = { .fd = client == NULL ? -1 : client->fd,
            .events = POLLIN };
        enum nas_auto_register_readiness_receive_result result;
        int ready;

        if (client == NULL || indications_consumed == NULL)
            return NAS_AUTO_REGISTER_READINESS_RECEIVE_TRANSPORT;
        ready = poll(&pollfd, 1, 0);
        if (ready < 0) {
            if (errno == EINTR && !qmi_stop_requested) continue;
            return errno == EINTR && qmi_stop_requested ?
                NAS_AUTO_REGISTER_READINESS_RECEIVE_STOPPED :
                NAS_AUTO_REGISTER_READINESS_RECEIVE_TRANSPORT;
        }
        if (ready == 0) return NAS_AUTO_REGISTER_READINESS_RECEIVE_OK;
        if ((pollfd.revents & (POLLERR | POLLHUP | POLLNVAL)) != 0 ||
                (pollfd.revents & POLLIN) == 0)
            return NAS_AUTO_REGISTER_READINESS_RECEIVE_TRANSPORT;
        result = consume_nas_auto_register_readiness_packet(client, 0u, 0u,
            0u, &response_seen, NULL, 0u, NULL, indications_consumed);
        if (result != NAS_AUTO_REGISTER_READINESS_RECEIVE_OK) return result;
    }
}

static enum expose_qmi_nas_auto_register_readiness_invalid_reason
nas_auto_register_readiness_receive_invalid_reason(
        enum nas_auto_register_readiness_receive_result result) {
    switch (result) {
    case NAS_AUTO_REGISTER_READINESS_RECEIVE_STOPPED:
    case NAS_AUTO_REGISTER_READINESS_RECEIVE_TRANSPORT:
        return EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_TRANSPORT;
    case NAS_AUTO_REGISTER_READINESS_RECEIVE_PEER_MISMATCH:
        return EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_PEER_MISMATCH;
    case NAS_AUTO_REGISTER_READINESS_RECEIVE_PACKET_OVERSIZE:
        return EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_PACKET_OVERSIZE;
    case NAS_AUTO_REGISTER_READINESS_RECEIVE_WIRE_INVALID:
        return EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_WIRE;
    case NAS_AUTO_REGISTER_READINESS_RECEIVE_UNEXPECTED_RESPONSE:
        return EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_UNEXPECTED_RESPONSE;
    case NAS_AUTO_REGISTER_READINESS_RECEIVE_UNEXPECTED_PACKET_TYPE:
        return EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_UNEXPECTED_PACKET_TYPE;
    case NAS_AUTO_REGISTER_READINESS_RECEIVE_UNEXPECTED_INDICATION:
        return EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_UNEXPECTED_INDICATION;
    case NAS_AUTO_REGISTER_READINESS_RECEIVE_INDICATION_CAP:
        return EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_INDICATION_CAP;
    case NAS_AUTO_REGISTER_READINESS_RECEIVE_DEADLINE:
        return EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_DEADLINE;
    case NAS_AUTO_REGISTER_READINESS_RECEIVE_OK:
    default:
        return EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_WIRE;
    }
}

static int run_nas_auto_register_readiness_tail(struct qmi_client *imsa_client,
        unsigned int *registration_ready_output,
        unsigned int *voice_ready_wwan_output) {
    const enum expose_qmi_nas_auto_register_strategy strategy =
        compiled_nas_auto_register_strategy();
    const char *strategy_name =
        expose_qmi_nas_auto_register_strategy_name(strategy);
    unsigned int registration_ready = 0u;
    unsigned int voice_ready_wwan = 0u;
    unsigned int slots_completed = 0u;
    unsigned int registration_requests = 0u;
    unsigned int voice_requests = 0u;
    unsigned int response_successes = 0u;
    unsigned int indications_consumed = 0u;
    int64_t origin_ms;
    unsigned int slot;

    if (strategy_name == NULL || imsa_client == NULL ||
            registration_ready_output == NULL ||
            voice_ready_wwan_output == NULL || imsa_client->fd < 0 ||
            imsa_client->transaction !=
                EXPOSE_QMI_IMSA_PRE_WINDOW_INITIAL_TRANSACTION)
        return report_nas_auto_register_readiness_invalid(strategy, -1,
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_ENTRY,
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_INTERNAL_CONTRACT,
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_ENTRY_TRANSACTION,
            slots_completed, registration_requests, voice_requests,
            response_successes, registration_ready, voice_ready_wwan,
            imsa_client == NULL ? 0u : imsa_client->transaction);
    origin_ms = monotonic_milliseconds();
    if (origin_ms < 0)
        return report_nas_auto_register_readiness_invalid(strategy, -1,
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_ENTRY,
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_CLOCK,
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_ORIGIN_CLOCK,
            slots_completed, registration_requests, voice_requests,
            response_successes, registration_ready, voice_ready_wwan,
            imsa_client->transaction);

    /* The continuity result is sealed by the caller before this function is
     * entered.  These two queries are absolute-slot discovery only and cannot
     * rehabilitate or alter that result.
     * @ref LLP 0157#images-155-and-156-results-and-v23-nas-tail-query-discriminator
     * — post-outcome IMSA readiness is neither call admission nor rung credit. */
    for (slot = 0u; slot <
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_SLOTS; slot++) {
        uint8_t response[1024];
        size_t response_length = 0u;
        uint16_t transaction = imsa_client->transaction;
        uint16_t sent_transaction = 0u;
        uint16_t message = slot == 0u ?
            EXPOSE_QMI_IMSA_REGISTRATION_REQUEST_MESSAGE :
            EXPOSE_QMI_IMSA_VOICE_REQUEST_MESSAGE;
        uint8_t value_type = slot == 0u ? 0x12u : 0x11u;
        int64_t slot_start_ms = nas_auto_register_deadline(origin_ms,
            slot * EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_SLOT_MS);
        int64_t request_deadline_ms = nas_auto_register_deadline(origin_ms,
            slot * EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_SLOT_MS +
                EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_REQUEST_WINDOW_MS);
        int64_t slot_end_ms = nas_auto_register_deadline(origin_ms,
            (slot + 1u) *
                EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_SLOT_MS);
        unsigned int response_seen = 0u;
        enum nas_auto_register_readiness_receive_result receive_result;
        enum expose_qmi_nas_auto_register_readiness_response_result
            response_result_value;
        unsigned int ready = 0u;

        if (slot_start_ms < 0 || request_deadline_ms < 0 || slot_end_ms < 0)
            return report_nas_auto_register_readiness_invalid(strategy,
                (int)slot,
                slot == 0u ?
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_REGISTRATION_REQUEST :
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_VOICE_REQUEST,
                EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_CLOCK,
                EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_SLOT_START_DEADLINE,
                slots_completed, registration_requests, voice_requests,
                response_successes, registration_ready, voice_ready_wwan,
                imsa_client->transaction);
        if (wait_until_nas_auto_register_deadline(slot_start_ms) != 0)
            return report_nas_auto_register_readiness_invalid(strategy,
                (int)slot,
                slot == 0u ?
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_REGISTRATION_REQUEST :
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_VOICE_REQUEST,
                EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_DEADLINE,
                EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_SLOT_START_DEADLINE,
                slots_completed, registration_requests, voice_requests,
                response_successes, registration_ready, voice_ready_wwan,
                imsa_client->transaction);
        if (qmi_send_request_hardened_nowait(imsa_client, message, NULL, 0u,
                &sent_transaction) != 0 || sent_transaction != transaction)
            return report_nas_auto_register_readiness_invalid(strategy,
                (int)slot,
                slot == 0u ?
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_REGISTRATION_REQUEST :
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_VOICE_REQUEST,
                EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_TRANSPORT,
                EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_REQUEST_SEND,
                slots_completed, registration_requests, voice_requests,
                response_successes, registration_ready, voice_ready_wwan,
                imsa_client->transaction);
        if (slot == 0u) registration_requests++;
        else voice_requests++;
        receive_result = pump_nas_auto_register_readiness_until(imsa_client,
            request_deadline_ms, transaction, message, &response_seen,
            response, sizeof(response), &response_length,
            &indications_consumed);
        if (receive_result != NAS_AUTO_REGISTER_READINESS_RECEIVE_OK ||
                response_seen != 1u)
            return report_nas_auto_register_readiness_invalid(strategy,
                (int)slot,
                slot == 0u ?
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_REGISTRATION_REQUEST :
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_VOICE_REQUEST,
                nas_auto_register_readiness_receive_invalid_reason(
                    receive_result),
                EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_REQUEST_WINDOW_RX,
                slots_completed, registration_requests, voice_requests,
                response_successes, registration_ready, voice_ready_wwan,
                imsa_client->transaction);
        response_result_value =
            expose_qmi_nas_auto_register_readiness_response(response,
                response_length, transaction, message, value_type, &ready);
        if (response_result_value !=
                EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RESPONSE_SUCCESS)
            return report_nas_auto_register_readiness_invalid(strategy,
                (int)slot,
                slot == 0u ?
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_REGISTRATION_REQUEST :
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_VOICE_REQUEST,
                response_result_value ==
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RESPONSE_STATUS ?
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_RESPONSE_STATUS :
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_RESPONSE_SHAPE,
                EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_REQUEST_RESPONSE,
                slots_completed, registration_requests, voice_requests,
                response_successes, registration_ready, voice_ready_wwan,
                imsa_client->transaction);
        response_successes++;
        if (slot == 0u) registration_ready = ready;
        else voice_ready_wwan = ready;
        if (wait_until_nas_auto_register_deadline(slot_end_ms) != 0)
            return report_nas_auto_register_readiness_invalid(strategy,
                (int)slot,
                slot == 0u ?
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_REGISTRATION_SLOT_END :
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_VOICE_SLOT_END,
                EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_DEADLINE,
                EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_SLOT_END_DEADLINE,
                slots_completed, registration_requests, voice_requests,
                response_successes, registration_ready, voice_ready_wwan,
                imsa_client->transaction);
        receive_result = drain_nas_auto_register_readiness_nowait(imsa_client,
            &indications_consumed);
        if (receive_result != NAS_AUTO_REGISTER_READINESS_RECEIVE_OK)
            return report_nas_auto_register_readiness_invalid(strategy,
                (int)slot,
                slot == 0u ?
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_REGISTRATION_SLOT_END :
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_VOICE_SLOT_END,
                nas_auto_register_readiness_receive_invalid_reason(
                    receive_result),
                EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_SLOT_END_RX,
                slots_completed, registration_requests, voice_requests,
                response_successes, registration_ready, voice_ready_wwan,
                imsa_client->transaction);
        slots_completed++;
        printf("nas_auto_register_readiness phase=slot strategy=%s slot=%u boundary=slot-end query=%s response_success=1 registration_ready=%u voice_ready_wwan=%u slots_completed=%u imsa_next_transaction=%u\n",
            strategy_name, slot, slot == 0u ? "registration" : "voice",
            registration_ready, voice_ready_wwan, slots_completed,
            imsa_client->transaction);
    }
    if (slots_completed != EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_SLOTS ||
            registration_requests != 1u || voice_requests != 1u ||
            response_successes != 2u || imsa_client->transaction !=
                EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_FINAL_TRANSACTION)
        return report_nas_auto_register_readiness_invalid(strategy, 2,
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_TERMINAL,
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_TRANSACTION,
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_TERMINAL_TRANSACTION,
            slots_completed, registration_requests, voice_requests,
            response_successes, registration_ready, voice_ready_wwan,
            imsa_client->transaction);
    *registration_ready_output = registration_ready;
    *voice_ready_wwan_output = voice_ready_wwan;
    printf("nas_auto_register_readiness phase=terminal strategy=%s result=complete readiness_status=0 slots_completed=2 registration_requests=1 voice_requests=1 response_successes=2 registration_ready=%u voice_ready_wwan=%u imsa_next_transaction=5\n",
        strategy_name, registration_ready, voice_ready_wwan);
    return EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_COMPLETE;
}
#endif
#endif
#endif

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED
static int report_ims_wds_passive_connect_invalid(
        enum expose_qmi_wds_passive_connect_result result,
        enum expose_qmi_wds_passive_connect_boundary boundary,
        const struct expose_qmi_wds_connected_observation *observation) {
    const char *boundary_name =
        expose_qmi_wds_passive_connect_boundary_name(boundary);
    const char *result_name =
        expose_qmi_wds_passive_connect_result_name(result);
    const char *cause_shape;
    const char *basic_end;
    const char *verbose_type;
    const char *verbose_end;
    const char *age_bucket;

    if (result == EXPOSE_QMI_WDS_PASSIVE_CONNECT_OK ||
            boundary_name == NULL || result_name == NULL ||
            observation == NULL)
        return 1;
    cause_shape = expose_qmi_wds_cause_shape_name(
        observation->first_nonconnected_cause_shape);
    basic_end = expose_qmi_wds_basic_end_name(
        observation->first_nonconnected_basic_end);
    verbose_type = expose_qmi_wds_verbose_type_name(
        observation->first_nonconnected_verbose_type);
    verbose_end = expose_qmi_wds_verbose_end_name(
        observation->first_nonconnected_verbose_end);
    age_bucket = expose_qmi_wds_first_nonconnected_age_bucket_name(
        observation);
    if (cause_shape == NULL || basic_end == NULL || verbose_type == NULL ||
            verbose_end == NULL || age_bucket == NULL)
        return 1;
    printf("ims_wds result=passive-connect-invalid experiment=passive-connected phase=passive-connect boundary=%s reason=%s wait_started=%u status=%s seen=%u reconfiguration=%u wrong_family=%u recovered=%u current_connected=%u malformed=%u cause_shape=%s basic_end=%s verbose_type=%s verbose_end=%s bearer_age_5s_bucket=%s\n",
        boundary_name, result_name,
        expose_qmi_wds_passive_connect_wait_started(boundary),
        ims_wds_continuity_status(observation), observation->seen,
        observation->reconfiguration_seen, observation->wrong_family_seen,
        observation->recovered_after_transition,
        observation->current_connected, observation->malformed_seen,
        cause_shape, basic_end, verbose_type, verbose_end, age_bucket);
    return 1;
}

static enum expose_qmi_wds_passive_connect_result
wait_ims_wds_connected_indication(struct qmi_client *client,
        struct expose_qmi_wds_connected_observation *observation,
        enum expose_qmi_wds_passive_connect_boundary *boundary) {
    uint8_t indication[4096];
    size_t indication_length = 0;
    int wait_error;

    if (boundary == NULL)
        return EXPOSE_QMI_WDS_PASSIVE_CONNECT_OBSERVER_INVARIANT;
    *boundary = EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_START_RESPONSE_OBSERVER;
    if (client == NULL || observation == NULL)
        return EXPOSE_QMI_WDS_PASSIVE_CONNECT_OBSERVER_INVARIANT;
    if (observation->failed)
        return expose_qmi_wds_passive_state_result(observation,
            client->transaction);
    if (observation->seen == 0u) {
        *boundary = EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_POST_START_WAIT;
        if (qmi_wait_indication(client,
                EXPOSE_QMI_WDS_GET_PACKET_SERVICE_STATUS, indication,
                sizeof(indication), &indication_length) != 0) {
            wait_error = errno;
            return expose_qmi_wds_passive_wait_result(wait_error);
        }
        *boundary = EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_POST_OBSERVATION;
        if (observe_ims_wds_connected_indication(
                EXPOSE_QMI_WDS_GET_PACKET_SERVICE_STATUS, indication,
                indication_length, observation) != 0)
            return EXPOSE_QMI_WDS_PASSIVE_CONNECT_OBSERVER_INVARIANT;
    }
    {
        enum expose_qmi_wds_passive_connect_result state_result =
            expose_qmi_wds_passive_state_result(observation,
                client->transaction);

        if (state_result != EXPOSE_QMI_WDS_PASSIVE_CONNECT_OK)
            return state_result;
    }
    // The retained stock trace places a type-4 message on the same
    // task/transaction lineage between Start transaction 6 and Settings
    // transaction 7; it does not retain the body or prove local-socket
    // identity. The diagnostic therefore applies the closed public WDS status
    // grammar on its retained client and keeps only this fixed semantic result.
    // @ref LLP 0157#17b-phone-call — isolate the active-status-query delta
    // without retaining addresses, bearer IDs, or raw modem bytes.
    puts("ims_wds phase=status-indication owner=ims-ipv6 status=2 reconfiguration=0 family=ipv6-or-unspecified next_transaction=7");
    return EXPOSE_QMI_WDS_PASSIVE_CONNECT_OK;
}
#endif

static int run_wds_ims(struct qmi_client *client,
        struct qmi_client *qos_client, int *qos_result,
        struct expose_qmi_wds_connected_observation *connected_observation) {
    struct qmi_client ipv4 = { .fd = -1 };
    uint8_t request[64];
    uint8_t response[4096];
    size_t request_length = 0;
    size_t response_length = 0;
    uint16_t error = 0xffff;
#ifndef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED
    unsigned int status = 0;
    int attempt;
#endif
#ifdef EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY
    uint16_t settings_transaction;
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED
    enum expose_qmi_wds_passive_connect_result passive_connect_result =
        EXPOSE_QMI_WDS_PASSIVE_CONNECT_OWNER_SETUP;
    enum expose_qmi_wds_passive_connect_boundary passive_connect_boundary =
        EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_BEFORE_START;
    int passive_connect_credited = 0;
#endif
    int result = -1;
#ifdef EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY
    if (connected_observation == NULL) return 1;
#else
    (void)connected_observation;
#endif

    if (runtime_wds_profiles.ready != 1u) {
        puts("ims_wds result=profile-resolution-missing role=ims");
        return 1;
    }

    *qos_result = 1;
    // Stock retains paired mux-2 WDS owners. It opens and binds both clients,
    // binds the retained QoS owner, and only then selects each WDS family. The
    // IPv4 owner is configured but does not start a bearer; the IPv6 owner
    // below owns the VZWIMS call.
    // @ref LLP 0157#17b-phone-call — reproduce both native WDS family owners
    // and their observed QoS interleave without conflating the unused IPv4
    // companion with an IPv4 IMS bearer.
    if (open_bind_wds_context_client(&ipv4, 2, 1,
            "ims_wds_ipv4") != 0)
        goto failed;
    if (open_bind_wds_context_client(client, 2, 1, "ims_wds_ipv6") != 0)
        goto failed;
    *qos_result = prepare_ims_qos(qos_client);
    if (*qos_result != 0)
        goto failed;
    if (finish_wds_context_client(&ipv4, 2, 1, 4,
            "ims_wds_ipv4") != 0)
        goto failed;
    if (finish_wds_context_client(client, 2, 1, 6,
            "ims_wds_ipv6") != 0)
        goto failed;

    {
        int ims_start_attempt;
        /* T-Mobile: the IMS PDN Start Network returns qmi_error 14
         * (CALL_FAILED) transiently after repeated cold boots. A production
         * data stack reissues Start Network; retry a few times (resetting the
         * connected observation) before treating it as a hard failure. */
        for (ims_start_attempt = 0; ; ims_start_attempt++) {
            request_length = 0;
            {
                uint8_t family = 6;
                uint8_t profile_3gpp = runtime_wds_profiles.ims;
                uint8_t profile_3gpp2 = 0xff;
                uint8_t call_type = 1;

                append_tlv(request, sizeof(request), &request_length, 0x19,
                    &family, sizeof(family));
                append_tlv(request, sizeof(request), &request_length, 0x31,
                    &profile_3gpp, sizeof(profile_3gpp));
                append_tlv(request, sizeof(request), &request_length, 0x32,
                    &profile_3gpp2, sizeof(profile_3gpp2));
                append_tlv(request, sizeof(request), &request_length, 0x35,
                    &call_type, sizeof(call_type));
            }
#ifdef EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY
            if (connected_observation != NULL)
                memset(connected_observation, 0,
                    sizeof(*connected_observation));
            result = qmi_request_observed(client, 0x0020, request,
                request_length, response, sizeof(response), &response_length,
                30000, observe_ims_wds_connected_indication,
                connected_observation);
#else
            result = qmi_request(client, 0x0020, request, request_length,
                response, sizeof(response), &response_length);
#endif
            if (result != 0) {
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED
                passive_connect_result =
                    EXPOSE_QMI_WDS_PASSIVE_CONNECT_START_TRANSPORT;
                passive_connect_boundary =
                    EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_START_RESPONSE;
#endif
                printf("ims_wds phase=start transport_failed errno=%d\n",
                    errno);
                goto failed;
            }
            result = response_result(response, response_length, &error);
            printf("ims_wds phase=start attempt=%d status=%d qmi_error=%u bytes=%zu\n",
                ims_start_attempt, result, error, response_length);
            print_hex("ims_wds_start_response", response, response_length);
            if (result == 0)
                break;
            if (error == 14u && ims_start_attempt < 7) {
                printf("ims_wds phase=start attempt=%d result=call-failed-retrying\n",
                    ims_start_attempt);
                sleep(4);
                continue;
            }
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED
            passive_connect_result =
                EXPOSE_QMI_WDS_PASSIVE_CONNECT_START_RESULT;
            passive_connect_boundary =
                EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_START_RESPONSE;
#endif
            goto failed;
        }
    }

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED
    passive_connect_result = wait_ims_wds_connected_indication(client,
        connected_observation, &passive_connect_boundary);
    if (passive_connect_result != EXPOSE_QMI_WDS_PASSIVE_CONNECT_OK)
        goto failed;
    passive_connect_credited = 1;
#else
#ifdef EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY
    for (attempt = 0; attempt < 1; attempt++) {
#else
    for (attempt = 0; attempt < 20; attempt++) {
#endif
        response_length = 0;
        error = 0xffff;
#ifdef EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY
        if (qmi_request_observed(client, 0x0022, NULL, 0, response,
                sizeof(response), &response_length, 30000,
                observe_ims_wds_connected_indication,
                connected_observation) == 0 &&
                !connected_observation->failed &&
                response_result(response, response_length, &error) == 0 &&
                parse_wds_status(response, response_length, &status) == 0) {
#else
        if (qmi_request(client, 0x0022, NULL, 0, response,
                sizeof(response), &response_length) == 0 &&
                response_result(response, response_length, &error) == 0 &&
                parse_wds_status(response, response_length, &status) == 0) {
#endif
            printf("ims_wds phase=status attempt=%d status=%u\n", attempt,
                status);
            if (status == 2) break;
        }
        sleep(1);
    }
    if (status != 2) {
        errno = ETIMEDOUT;
        puts("ims_wds result=timeout required_status=2");
        goto failed;
    }
#ifdef EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY
    {
        int64_t connected_ms = monotonic_milliseconds();

        if (connected_ms < 0 || expose_qmi_wds_connected_credit(
                connected_observation, connected_ms) != 0)
            goto failed;
    }
#endif
#endif

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS
    /* Stock's retained owner sends no request between its Start transaction 6
     * and the Current Settings transaction that follows the complete DFS
     * prefix. Keep the owner and CONNECTED credit live, but deliberately
     * defer both the read and AP-side link configuration as one admitted
     * transaction-schedule hypothesis.
     * @ref LLP 0157#17b-phone-call — test the sole same-owner transaction-7
     * settings/link boundary without inserting a replacement wire action. */
    settings_transaction = client->transaction;
    if (settings_transaction != 7u) goto failed;
    puts("ims_wds phase=settings-deferred-diagnostic owner=ims-ipv6 next_transaction=7 status=deferred-until-post-dfs");
#else
    request_length = 0;
    {
        uint32_t settings = 0xffffffffu;

        append_tlv(request, sizeof(request), &request_length, 0x10,
            &settings, sizeof(settings));
    }
#ifdef EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY
    settings_transaction = client->transaction;
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED
    if (settings_transaction != 7u) goto failed;
#else
    if (settings_transaction != 8u) goto failed;
#endif
#endif
#ifdef EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY
    result = qmi_request_observed(client, 0x002d, request, request_length,
            response, sizeof(response), &response_length, 30000,
            observe_ims_wds_connected_indication,
            connected_observation);
    if (result == 0 && connected_observation->failed) {
        int recovery_result = observe_ims_wds_recovery_window(client,
            connected_observation);

        (void)report_ims_wds_continuity_invalid(connected_observation,
            "settings-immediate", -1, "response-observer",
            recovery_result);
        goto failed;
    }
    if (result != 0 ||
            (result = response_result(response, response_length, &error)) != 0) {
#else
    if (qmi_request(client, 0x002d, request, request_length, response,
            sizeof(response), &response_length) != 0 ||
            (result = response_result(response, response_length, &error)) != 0) {
#endif
        printf("ims_wds phase=settings status=%d qmi_error=%u errno=%d\n",
            result, error, errno);
        goto failed;
    }
    printf("ims_wds phase=settings status=0 qmi_error=0 bytes=%zu\n",
        response_length);
    print_hex("ims_wds_settings_response", response, response_length);
    parse_wds_ipv6_settings(response, response_length);
    if (configure_ims_link() != 0) goto failed;
#ifdef EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY
    printf("ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 transaction=%u status=0 qmi_error=0\n",
        settings_transaction);
#endif
    print_netdev_statistics("after-ims-link");
#endif
    retained_ims_wds_ipv4_fd = ipv4.fd;
    retained_ims_wds_fd = client->fd;
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS
    printf("ims_wds result=owner-connected ipv4_fd=%d ipv6_fd=%d mux=2 family=ipv6 subscription=secondary interface=%s link=deferred\n",
        retained_ims_wds_ipv4_fd, retained_ims_wds_fd,
        CELLULAR_IMS_INTERFACE);
#else
    printf("ims_wds result=connected ipv4_fd=%d ipv6_fd=%d mux=2 family=ipv6 subscription=secondary interface=%s\n",
        retained_ims_wds_ipv4_fd, retained_ims_wds_fd,
        CELLULAR_IMS_INTERFACE);
#endif
    return 0;

failed:
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED
    if (!passive_connect_credited)
        (void)report_ims_wds_passive_connect_invalid(passive_connect_result,
            passive_connect_boundary, connected_observation);
#endif
    if (client->fd >= 0) {
        close(client->fd);
        client->fd = -1;
    }
    if (ipv4.fd >= 0) close(ipv4.fd);
    return 1;
}

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_POST_DFS_SETTINGS
static int read_ims_owner_settings_post_dfs(struct qmi_client *client,
        struct expose_qmi_wds_connected_observation *connected_observation) {
    uint8_t request[16];
    uint8_t response[4096];
    size_t request_length = 0;
    size_t response_length = 0;
    uint16_t error = 0xffff;
    uint16_t settings_transaction;
    uint32_t settings = 0xffffffffu;
    int result = -1;

    if (client == NULL || client->fd < 0 || connected_observation == NULL ||
            append_tlv(request, sizeof(request), &request_length, 0x10,
                &settings, sizeof(settings)) != 0)
        return 1;
    settings_transaction = client->transaction;
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS
    if (settings_transaction != 7u) return 1;
#elif defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED)
    if (settings_transaction != 8u) return 1;
#else
    if (settings_transaction != 9u) return 1;
#endif
    if (qmi_request_observed(client, 0x002d, request, request_length,
            response, sizeof(response), &response_length, 30000,
            observe_ims_wds_connected_indication,
            connected_observation) != 0)
        return 1;
    if (connected_observation->failed) {
        int recovery_result = observe_ims_wds_recovery_window(client,
            connected_observation);

        (void)report_ims_wds_continuity_invalid(connected_observation,
            "settings-post-dfs", -1, "response-observer",
            recovery_result);
        return 2;
    }
    if ((result = response_result(response, response_length, &error)) != 0)
        return 1;
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS
    parse_wds_ipv6_settings(response, response_length);
    if (configure_ims_link() != 0) return 1;
#endif
    // The diagnostic retains only the fixed success relation. Response
    // bodies can contain live network configuration and never cross the
    // privacy reducer for this causal experiment.
    // @ref LLP 0157#17b-phone-call — test the retained stock ordering on the
    // same IMS bearer owner without retaining addresses or subscriber data.
    printf("ims_wds phase=settings-post-dfs-diagnostic owner=ims-ipv6 transaction=%u status=0 qmi_error=0\n",
        settings_transaction);
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS
    printf("ims_wds phase=link-configured-post-dfs-diagnostic owner=ims-ipv6 transaction=%u status=0\n",
        settings_transaction);
    print_netdev_statistics("after-ims-link-post-dfs");
#endif
    return 0;
}
#endif
#endif

int main(void) {
    struct qmi_client pdc_primary = { .fd = -1 };
    struct qmi_client pdc_secondary = { .fd = -1 };
    struct qmi_client pdc_qms_control = { .fd = -1 };
    struct qmi_client time_client = { .fd = -1 };
    struct qmi_client voice_global = { .fd = -1 };
    struct qmi_client voice_primary = { .fd = -1 };
    struct qmi_client voice_secondary = { .fd = -1 };
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    struct qmi_client imss_primary = { .fd = -1 };
    struct qmi_client imss_secondary = { .fd = -1 };
    struct qmi_client imsa_secondary = { .fd = -1 };
    struct qmi_client dfs_watch_client = { .fd = -1 };
    struct qmi_client dfs_policy_client = { .fd = -1 };
    struct qmi_client dfs_socket_client = { .fd = -1 };
    struct qmi_client ims_control_client = { .fd = -1 };
    struct qmi_client ims_qos_client = { .fd = -1 };
    struct qmi_client ims_wds_client = { .fd = -1 };
    struct expose_qmi_wds_connected_observation ims_wds_connected = { 0 };
    struct qmi_client ims_link_observer_client = { .fd = -1 };
    struct qmi_client wds_policy_client = { .fd = -1 };
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY
    struct qmi_client wms_transport_client = { .fd = -1 };
#endif
#endif
    struct qmi_client nas_primary = { .fd = -1 };
    struct qmi_client nas_secondary = { .fd = -1 };
    struct qmi_client wds_primary = { .fd = -1 };
    struct qmi_client wds_secondary = { .fd = -1 };
    struct qmi_client dsd_primary = { .fd = -1 };
    struct qmi_client dsd_secondary = { .fd = -1 };
    struct qmi_client uim_primary = { .fd = -1 };
    int pdc_primary_init;
    int pdc_secondary_init;
    struct expose_qmi_wds_pdc_qms_contract pdc_qms_contract;
    int pdc_qms_init;
    int time_sync;
    int voice_global_init;
    int voice_primary_init;
    int voice_secondary_init;
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    int imss_primary_init;
    int imss_secondary_init;
    int imss_rebind;
    int imsa_init;
    int dfs_watch;
    int dsd_secondary_rebind;
    int wds_profile_resolution;
    int admin_wds;
    int dsd_primary_rebind;
    int dsd_ims;
    int ims_control;
    int ims_qos;
    int ims_wds;
    int ims_link_observer;
    int wds_policy;
    int dfs_policy;
#ifdef EXPOSE_RUNG17B_IMSS_REGISTRATION_ENABLE_EXPERIMENT
    int imss_registration_enable_status = 1;
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY
    int wms_transport_query = 1;
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
    int imsa_pre_window_status =
        EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_NOT_ATTEMPTED;
#else
    int imsa_pre_sockets;
#endif
    int dfs_socket_prepare;
    int dfs_sockets;
    int pdc_qms_call_admission;
#ifndef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
    struct imsa_pre_window_stats imsa_pre_stats = { 0 };
    int pre_socket_continuity_result = 1;
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_POST_DFS_SETTINGS
    int post_dfs_settings_result = 1;
#endif
    int voice_prerequisites_ok;
    int imsa_status;
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
    int ims_wds_prefix_result;
    int dfs_policy_prefix_result;
    struct expose_qmi_wds_final_observation_contract
        final_observation_contract;
#endif
    int dial_authorization_status;
    int voice_call;
    int incoming_call;
#endif
    int nas_primary_init;
    int nas_secondary_init;
    int wds_primary_init;
    int wds_secondary_init;
    int dsd_primary_init;
    int dsd_secondary_init;
    int uim_primary_init;
    int dms;
    int uim;
    int provisioning;
    int dpm;
    int wda;
    int ipa;
    int ipa_filter;
    int syshealth;
    pid_t syshealth_pid = -1;
#ifdef EXPOSE_RUNG17B_IMS_DCM_SERVER
    int ims_dcm;
    pid_t ims_dcm_pid = -1;
#endif
    int nas;
    unsigned int nas_serving_observation = 1u;
    unsigned int nas_legacy_registration_one = 0u;
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE
    int nas_action_status =
        EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_NOT_ATTEMPTED;
    int nas_continuity_status =
        EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NOT_ATTEMPTED;
    int nas_readiness_status =
        EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED;
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE
    unsigned int ims_link_liveness_status =
        EXPOSE_QMI_IMS_LINK_LIVENESS_NOT_ATTEMPTED;
    enum expose_qmi_nas_auto_register_cellular_done_action_state
        ims_link_liveness_cellular_action_state =
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_BEFORE_PREFIX;
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE
    unsigned int nas_owner_lifetime_status =
        EXPOSE_QMI_NAS_OWNER_LIFETIME_NOT_ATTEMPTED;
    enum expose_qmi_nas_auto_register_cellular_done_action_state
        nas_owner_lifetime_cellular_action_state =
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_BEFORE_PREFIX;
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE
    unsigned int ims_wds_second_start_status =
        EXPOSE_QMI_IMS_WDS_SECOND_START_NOT_ATTEMPTED;
    enum expose_qmi_nas_auto_register_cellular_done_action_state
        ims_wds_second_start_cellular_action_state =
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_BEFORE_PREFIX;
#endif
    unsigned int nas_registration_ready = 0u;
    unsigned int nas_voice_ready_wwan = 0u;
    struct expose_qmi_nas_auto_register_cellular_done_projection
        cellular_done_projection = { 0 };
    unsigned int cellular_done_projection_present = 0u;
    unsigned int syshealth_stop_attempted = 0u;
#endif
    int wds;
    int ui_config;
    int ui_proof;
    int final_result;
    setvbuf(stdout, NULL, _IOLBF, 0);
    if (qmi_init_evidence() != 0) {
#ifdef EXPOSE_RUNG17B_CALL_ENABLED
        fprintf(stderr,
            "qmi_cellular_begin result=acm_fd3_required errno=%d\n", errno);
        return 1;
#endif
    }
#ifdef EXPOSE_RUNG17B_CALL_ENABLED
    {
        int target_result = expose_rung17b_validate_runtime_target();

        printf("rung17b_target component=qmi runtime_result=%d manifest_exact=%d boot_serial_slot_exact=%d\n",
            target_result,
            target_result != EXPOSE_RUNG17B_TARGET_RUNTIME_MANIFEST,
            target_result == EXPOSE_RUNG17B_TARGET_RUNTIME_OK);
        if (target_result != EXPOSE_RUNG17B_TARGET_RUNTIME_OK)
            return 1;
    }
    printf("rung17b_target component=qmi id=%s schema=%u manifest_sha256=%s\n",
        EXPOSE_RUNG17B_TARGET_ID, EXPOSE_RUNG17B_TARGET_SCHEMA,
        EXPOSE_RUNG17B_TARGET_MANIFEST_SHA256);
    if (validate_compiled_call_target() != 0)
        return 1;
#else
    puts("rung17b_target component=qmi status=diagnostic-default noncredit=1");
#endif
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    if (qmi_install_stop_handlers() != 0) {
        printf("qmi_cellular_begin result=signal_handler_failed errno=%d\n",
            errno);
        return 1;
    }
#endif
    puts("qmi_cellular_begin transport=qrtr android_stack=false");
#ifdef EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY
    puts("qmi_cellular_mode ims_bootstrap_diagnostic=1 call_action=compile-time-disabled target_credit=none");
#endif
    // N-CLEAR stock publishes this host-side service before MSS. The modem
    // registers its subsystem-health deadline with message 0x0020 and stock
    // returns only the standard success result. Reproduce that narrow native
    // contract before waiting for DMS; no Android Binder or vendor code runs.
    // @ref LLP 0157#17-cellular-data — complete the native modem boot graph at
    // the QRTR boundary without admitting a Tier-4 vendor island.
    syshealth = start_syshealth_server(&syshealth_pid);
#ifdef EXPOSE_RUNG17B_IMS_DCM_SERVER
    ims_dcm = start_ims_dcm_server(&ims_dcm_pid);
#endif
    // The stock trace synchronizes modem time, registers two PDC clients, and
    // completes its retained dual-subscription radio/data/UIM bootstrap before
    // the first DMS capability and operating-mode requests. This process is
    // armed before MSS, so preserve that order while the kernel's thermal and
    // IPA clients complete concurrently.
    // @ref LLP 0157#17-cellular-data — native operating-mode setup follows the
    // smallest retained pre-DMS platform bootstrap observed on N-CLEAR.
    time_sync = bootstrap_time(&time_client);
    pdc_primary_init = bootstrap_pdc(&pdc_primary, "pdc-primary");
    pdc_secondary_init = bootstrap_pdc(&pdc_secondary, "pdc-secondary");
    pdc_qms_contract = bootstrap_pdc_qms(&pdc_qms_control);
    pdc_qms_init = pdc_qms_contract.bootstrap_result;
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    pdc_qms_call_admission =
        expose_qmi_wds_pdc_qms_call_admitted(&pdc_qms_contract) ? 0 : 1;
#endif
    // Stock binds subscription 1 before subscription 0 on two retained Voice
    // clients, then initializes both before its secondary NAS bind is accepted.
    // Native 066 proved that reversing those otherwise identical Voice binds
    // makes subscription 1 fail with QMI error 94.
    // @ref LLP 0157#17-cellular-data — reproduce the smallest causal prefix of
    // the serial-pinned stock radio bootstrap before querying DMS mode.
    voice_global_init = bootstrap_voice_global(&voice_global);
    voice_secondary_init = bootstrap_voice(&voice_secondary,
        EXPOSE_QMI_PROVISIONED_BINDING, 0);
    voice_primary_init = bootstrap_voice(&voice_primary, 0, 0);
    if (voice_secondary_init == 0)
        voice_secondary_init = bootstrap_voice(&voice_secondary,
            EXPOSE_QMI_PROVISIONED_BINDING, 1);
    if (voice_primary_init == 0)
        voice_primary_init = bootstrap_voice(&voice_primary, 0, 1);
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    imss_primary_init = bootstrap_imss(&imss_primary, 0);
    imss_secondary_init = bootstrap_imss(&imss_secondary,
        EXPOSE_QMI_PROVISIONED_BINDING);
    imsa_init = bootstrap_imsa(&imsa_secondary);
    dfs_watch = prepare_dfs_watch(&dfs_watch_client);
#endif
    // Stock keeps the two NAS clients concurrent: both subscription binds are
    // accepted before either client reaches the dual-standby registration.
    // Completing the primary stream first makes the modem reject the otherwise
    // byte-identical secondary bind with QMI error 95.
    // @ref LLP 0157#17-cellular-data — preserve the serial-pinned stock NAS
    // client lifetime and ordering, not merely its individual request bytes.
    nas_primary_init = bootstrap_nas(&nas_primary, 0, 0);
    nas_secondary_init = bootstrap_nas(&nas_secondary,
        EXPOSE_QMI_PROVISIONED_BINDING, 0);
    if (nas_primary_init == 0)
        nas_primary_init = bootstrap_nas(&nas_primary, 0, 1);
    if (nas_secondary_init == 0)
        nas_secondary_init = bootstrap_nas(&nas_secondary,
            EXPOSE_QMI_PROVISIONED_BINDING, 1);
    wds_primary_init = bootstrap_wds(&wds_primary, 0);
    wds_secondary_init = bootstrap_wds(&wds_secondary, 1);
    dsd_secondary_init = bootstrap_dsd(&dsd_secondary,
        EXPOSE_QMI_PROVISIONED_BINDING);
    dsd_primary_init = bootstrap_dsd(&dsd_primary, 0);
    dpm = run_dpm_open();
    wda = run_wda_format();
    // Stock makes the AP-side IPA system pipes and mux channel available
    // before asking WDS to start the modem bearer. Creating those pipes only
    // after WDS reports connected leaves rmnet_ipa0 with no valid transmit
    // pipe for the first packet, even though every individual ioctl succeeds.
    // @ref LLP 0157#17-cellular-data — provision the AP and modem halves of
    // the QMAP data path before establishing the native cellular bearer.
    ipa = dpm == 0 && wda == 0 ? prepare_cellular_link() : 1;
    // Stock's first extended-filter transaction installs the persistent
    // default rules after IPA has initialized and before its data client is
    // created. This direct QMI request replaces only that IPACM wire contract.
    // @ref LLP 0157#17-cellular-data — cross the IPA/Q6 ownership boundary
    // natively while keeping Android userspace absent from the proof lane.
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    // The stock IMS boot establishes this retained filter client immediately
    // after the IMS WDS lease, so defer the transaction to that boundary.
    ipa_filter = ipa == 0 ? 0 : 1;
#else
    ipa_filter = ipa == 0 ? run_ipa_filter_request("default",
        stock_ipa_default_filter_hex) : 1;
#endif
    uim_primary_init = bootstrap_uim(&uim_primary);
    // @ref LLP 0157#17-cellular-data — retain stock's early control clients
    // while the native USIM and packet-data sessions are established. Stock
    // has slot 2's USIM ready before its first DMS online transition; preserve
    // that causal boundary so RF comes online with a provisioned subscription.
    uim = query_uim();
    if (uim == 0) {
        provisioning = activate_uim_provisioning();
        dms = provisioning == 0 ? run_dms_radio_sequence(0) : 1;
    } else {
        // Repeated temporary cold boots can leave the modem in low-power mode
        // with the physical card visible but all applications still in the
        // detected state. Bring the radio through the already-proven stock DMS
        // transition, then require the same ready + provisioning boundary
        // before WDS. This recovery remains bounded and never starts a bearer
        // against an unprovisioned subscription.
        // @ref LLP 0157#17-cellular-data — recover cold UIM initialization
        // without weakening the native cellular admission gate.
        puts("uim_recovery phase=dms-online result=begin");
        dms = run_dms_radio_sequence(0);
        if (dms == 0) {
            uim = query_uim();
            provisioning = uim == 0 ? activate_uim_provisioning() : 1;
        } else {
            provisioning = 1;
        }
        printf("uim_recovery phase=post-online uim=%d provisioning=%d\n",
            uim, provisioning);
    }
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    imss_rebind = imss_primary_init == 0 && imss_secondary_init == 0 ? 0 : 1;
    if (imss_rebind == 0 &&
            (bind_imss(&imss_secondary, EXPOSE_QMI_PROVISIONED_BINDING,
                "imss-rebind-secondary") != 0 ||
             bind_imss(&imss_primary, 0, "imss-rebind-primary-a") != 0 ||
             bind_imss(&imss_primary, 0, "imss-rebind-primary-b") != 0))
        imss_rebind = 1;
    dsd_secondary_rebind = dms == 0 && dsd_secondary_init == 0 ?
        rebind_dsd(&dsd_secondary, EXPOSE_QMI_PROVISIONED_BINDING,
            "dsd-rebind-secondary") : 1;
    wds_profile_resolution = dsd_secondary_rebind == 0 && ipa == 0 ?
        resolve_runtime_wds_profiles() : 1;
    /* T-Mobile has an administrative/first PDN too: the oracle shows an
     * admin-style WDS Start (APN "linkloca", ext-tech 0x8888) connecting
     * before the IMS Start. Without it the IMS Start fails qmi_error 14
     * (CALL_FAILED), so keep the gate; the APN is retargeted in run_wds_admin. */
    admin_wds = wds_profile_resolution == 0 ? run_wds_admin() : 1;
    dsd_primary_rebind = admin_wds == 0 && dsd_primary_init == 0 ?
        rebind_dsd(&dsd_primary, 0, "dsd-rebind-primary") : 1;
    dsd_ims = dsd_primary_rebind == 0 ?
        prepare_dsd_ims(&dsd_secondary) : 1;
    ims_control = dsd_ims == 0 ?
        prepare_ims_control(&ims_control_client) : 1;
    ims_qos = 1;
    ims_wds = ims_control == 0 ?
        run_wds_ims(&ims_wds_client, &ims_qos_client, &ims_qos,
            &ims_wds_connected) : 1;
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
    ims_wds_prefix_result = ims_wds;
#endif
    ims_link_observer = ims_wds == 0 ?
        prepare_ims_link_observer(&ims_link_observer_client) : 1;
    wds_policy = ims_link_observer == 0 ?
        prepare_wds_policy(&wds_policy_client) : 1;
    // Stock installs its one persistent service-49 default rule after the IMS
    // bearer connects and immediately before its data-policy DFS prefix.
    // @ref LLP 0157#17b-phone-call — retain the stock causal ordering between
    // the IMS lease, IPA/Q6 default filter, and modem data-policy trigger.
    ipa_filter = wds_policy == 0 ?
        run_ipa_filter_request("ims-default", stock_ipa_default_filter_hex) : 1;
    dfs_policy = ipa_filter == 0 ?
        bootstrap_dfs_policy(&dfs_policy_client) : 1;
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
    dfs_policy_prefix_result = dfs_policy;
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_POST_DFS_SETTINGS
    if (dfs_policy == 0) {
        post_dfs_settings_result = read_ims_owner_settings_post_dfs(
            &ims_wds_client, &ims_wds_connected);

        if (post_dfs_settings_result != 0) {
            dfs_policy = 1;
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS
            ims_wds = 1;
#else
            if (post_dfs_settings_result == 2) ims_wds = 1;
#endif
        }
    }
#endif
#ifdef EXPOSE_RUNG17B_IMSS_REGISTRATION_ENABLE_EXPERIMENT
    if (ims_wds == 0 && dfs_policy == 0 &&
            post_dfs_settings_result == 0) {
        imss_registration_enable_status =
            run_imss_registration_enable_experiment(&imss_secondary);
        if (imss_registration_enable_status != 0) dfs_policy = 1;
    }
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY
    if (ims_wds == 0 && dfs_policy == 0 &&
            post_dfs_settings_result == 0)
        wms_transport_query = bootstrap_wms_transport_registration(
            &wms_transport_client);
#endif
    if (ims_wds == 0 && dfs_policy == 0 &&
            post_dfs_settings_result == 0
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY
            && wms_transport_query == 0
#endif
            ) {
        imsa_pre_window_status = run_imsa_pre_window(&imsa_secondary,
            &ims_wds_client, &ims_wds_connected);
    }
    /* Both v17 arms keep the reverse-filter owner absent.  In particular, the
     * query control's sixty exact zero observations can never branch into the
     * historical state-1/state-2 socket handshake.
     * @ref LLP 0157#v17-pre-window-imsa-package-discriminator — isolate only
     * the pre-window IMSA package. */
    dfs_socket_prepare = 1;
    dfs_sockets = 1;
#else
    imsa_pre_sockets = dfs_policy == 0 ?
        wait_imsa_registration_started(&imsa_secondary, &imsa_pre_stats) : 1;
    if (ims_wds == 0 && dfs_policy == 0) {
        pre_socket_continuity_result = validate_ims_wds_continuity_nowait(
            &ims_wds_client, &ims_wds_connected, "pre-socket", -1,
            "after-pre-loop");
        if (pre_socket_continuity_result != 0) {
            ims_wds = 1;
            dfs_policy = 1;
            imsa_pre_sockets = 1;
        }
    }
    // Stock does not create this mux-1 reverse-filter client until after IMSA
    // reports registering. Opening it before the policy suppresses the first
    // single-filter query and leaves IMSA at state 0.
    // @ref LLP 0157#17b-phone-call — place the native reverse-filter owner at
    // the observed post-registering boundary instead of merely replaying TLVs.
    dfs_socket_prepare = imsa_pre_sockets == 0 ?
        prepare_dfs_socket_queries(&dfs_socket_client) : 1;
    dfs_sockets = dfs_socket_prepare == 0 ?
        handle_dfs_socket_queries(&dfs_socket_client) : 1;
#endif
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
    /* A successful pre-window owns its absolute +68 s post-delay.  When an
     * upstream prerequisite prevents entry, retain the historical common-tail
     * settling interval without fabricating a PRE marker or touching either
     * diagnostic socket.
     * @ref LLP 0157#v17-pre-window-imsa-package-discriminator — not-attempted
     * is distinct from an attempted invalid experiment. */
    if (imsa_pre_window_status ==
            EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_NOT_ATTEMPTED)
        sleep(8);
#else
    sleep(8);
#endif
    // The installed USIM is in physical slot 2, and QMS reports Verizon's
    // selected carrier configuration on subscription 2. Keep the registration
    // and packet-data claims on that same subscription; querying subscription
    // 1 observes the intentionally empty slot and cannot establish data.
    // @ref LLP 0157#17-cellular-data — bind the Rung 17 data plane to the
    // serial-pinned device's provisioned SIM subscription.
    // LTE packet attachment may consume the initial APN/data-call context.
    // Stock creates its subscription-2 WDS clients while registration settles,
    // so do not make WDS circularly depend on an already-registered NAS result.
    // @ref LLP 0157#17-cellular-data — establish and retain the stock-shaped
    // secondary IPv4 bearer while observing network registration.
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    /* Rung 17b requires the general Internet bearer to survive the VoLTE
     * session. Retain its exact WDS owner alongside the separate IMS bearer;
     * the call state machine performs fresh nonce traffic before, during, and
     * after its exact call ID.
     * @ref LLP 0157#17b-phone-call — usable cellular data is an explicit part
     * of phone-call acceptance, not inherited from rung 17. */
    wds = dms == 0 && provisioning == 0 && ipa == 0 && ipa_filter == 0
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE
            && imsa_pre_window_status ==
                EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE
#elif defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW)
            && (imsa_pre_window_status ==
                    EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE ||
                imsa_pre_window_status ==
                    EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_NOT_ATTEMPTED)
#endif
        ?
        run_wds() : 1;
    ui_config = 0;
    printf("rung17b_general_data result=%s general_owner_fd=%d ims_bearer=separate\n",
        wds == 0 ? "connected" : "failed", retained_wds_client.fd);
#else
    wds = dms == 0 && provisioning == 0 && ipa == 0 && ipa_filter == 0 ?
        run_wds() : 1;
    // Publish the verified bearer identity before the longer NAS observation
    // loop. The stage0 parent can start Exact as soon as this file appears,
    // while this process retains every QMI owner and the live WDS data call.
    // @ref LLP 0157#17-cellular-data — the changing Exact values must remain
    // causally bound to this modem-owned rmnet route.
    ui_config = wds == 0 ? publish_cellular_network() : 1;
#endif
    nas = dms == 0
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE
            && wds == 0 && imsa_pre_window_status ==
                EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE
#elif defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW)
            && (imsa_pre_window_status ==
                    EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE ||
                imsa_pre_window_status ==
                    EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_NOT_ATTEMPTED)
#endif
        ?
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE
        (nas_action_status = run_nas_auto_register_package(&imsa_secondary,
            &ims_wds_client, &ims_wds_connected,
            &nas_serving_observation, &nas_legacy_registration_one
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE
            , &ims_link_liveness_status,
            &ims_link_liveness_cellular_action_state
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE
            , &nas_owner_lifetime_status,
            &nas_owner_lifetime_cellular_action_state
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE
            , &ims_wds_second_start_status,
            &ims_wds_second_start_cellular_action_state
#endif
            ))
#else
        query_nas(&nas_serving_observation,
            &nas_legacy_registration_one)
#endif
        : 1;
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
    /* The historical scalar is still computed to preserve query behavior,
     * but only terminal serving health may gate the fixed window.
     * @ref LLP 0157#17b-phone-call — legacy NAS registration is informational
     * in v16 and cannot regain admission authority through the old scalar. */
    (void)nas;
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE
    /* Snapshot the actual no-action branch now, but defer its sole stdout
     * record until every modem owner and syshealth child has been joined.  The
     * snapshot is pure and cannot perturb the remaining lifetime or schedule.
     * @ref LLP 0157#images-155-and-156-results-and-v23-nas-tail-query-discriminator
     * — an earlier causal no-action gate wins over any later teardown failure.
     */
    cellular_done_projection_present =
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE
        expose_qmi_nas_auto_register_cellular_done_second_start_invalid(
            dms, imsa_pre_window_status, wds, nas_action_status,
            (int)ims_link_liveness_status,
            (int)nas_owner_lifetime_status,
            (int)ims_wds_second_start_status,
            nas_continuity_status, nas_readiness_status,
            nas_serving_observation, nas_legacy_registration_one,
            &cellular_done_projection);
    if (cellular_done_projection_present == 0u)
        cellular_done_projection_present =
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE
        expose_qmi_nas_auto_register_cellular_done_owner_lifetime_invalid(
            dms, imsa_pre_window_status, wds, nas_action_status,
            (int)ims_link_liveness_status,
            (int)nas_owner_lifetime_status,
            nas_owner_lifetime_cellular_action_state,
            nas_continuity_status, nas_readiness_status,
            nas_serving_observation, nas_legacy_registration_one,
            &cellular_done_projection);
    if (cellular_done_projection_present == 0u)
        cellular_done_projection_present =
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE
        expose_qmi_nas_auto_register_cellular_done_liveness_invalid(
            dms, imsa_pre_window_status, wds, nas_action_status,
            (int)ims_link_liveness_status,
            ims_link_liveness_cellular_action_state,
            nas_continuity_status, nas_readiness_status,
            nas_serving_observation, nas_legacy_registration_one,
            &cellular_done_projection);
    if (cellular_done_projection_present == 0u)
        cellular_done_projection_present =
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_PRE_WINDOW_ENTRY_BLOCKER
        expose_qmi_nas_auto_register_cellular_done_no_action_with_entry_blocker(
            dms, imsa_pre_window_status, wds, nas_action_status,
            nas_continuity_status, nas_readiness_status,
            nas_serving_observation, nas_legacy_registration_one,
            ims_wds_prefix_result, dfs_policy_prefix_result,
            post_dfs_settings_result, &cellular_done_projection);
#else
        expose_qmi_nas_auto_register_cellular_done_no_action(dms,
            imsa_pre_window_status, wds, nas_action_status,
            nas_continuity_status, nas_readiness_status,
            nas_serving_observation, nas_legacy_registration_one,
            &cellular_done_projection);
#endif
#endif
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    /* Never place a call after a failed bootstrap step. IMSA remains the
     * authoritative readiness query, while the legacy NAS result is excluded
     * because its generation-specific enum can lag an otherwise ready IMS
     * bearer. Every owner and transport that causally precedes IMSA is still
     * required here.
     * @ref LLP 0157#17b-phone-call — an accepted dial request cannot mask a
     * failed native IMS/bootstrap prerequisite. */
    voice_prerequisites_ok =
        syshealth == 0 && time_sync == 0 &&
        pdc_primary_init == 0 && pdc_secondary_init == 0 &&
        pdc_qms_init == 0 &&
#ifndef EXPOSE_RUNG17B_DISCOVERY_DIAL
        pdc_qms_call_admission == 0 &&
#endif
        voice_global_init == 0 &&
        voice_primary_init == 0 && voice_secondary_init == 0 &&
        imss_primary_init == 0 && imss_secondary_init == 0 &&
        imss_rebind == 0 && imsa_init == 0 && dfs_watch == 0 &&
        dsd_secondary_rebind == 0 && wds_profile_resolution == 0 &&
        admin_wds == 0 &&
        dsd_primary_rebind == 0 && dsd_ims == 0 && ims_control == 0 &&
        ims_qos == 0 && ims_wds == 0 && ims_link_observer == 0 &&
        wds_policy == 0 && dfs_policy == 0 &&
#ifdef EXPOSE_RUNG17B_IMSS_REGISTRATION_ENABLE_EXPERIMENT
        imss_registration_enable_status == 0 &&
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY
        wms_transport_query == 0 &&
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
        imsa_pre_window_status ==
            EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE &&
        dfs_socket_prepare == 1 && dfs_sockets == 1 &&
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE
        /* A failed or unattempted late-liveness treatment is itself a failed
         * voice prerequisite.  This makes the intervening gate record agree
         * with the terminal liveness projection before teardown begins.
         * @ref LLP 0157#v26-c0-plus110-late-ims-router-solicitation-discriminator
         * — no liveness failure may remain dial-eligible. */
        expose_qmi_ims_link_liveness_voice_gate_complete(
            nas_action_status, ims_link_liveness_status) &&
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE
        ims_wds_second_start_status ==
            EXPOSE_QMI_IMS_WDS_SECOND_START_COMPLETE &&
        expose_qmi_ims_wds_second_start_progress_is_exact(
            compiled_ims_wds_second_start_strategy(),
            &ims_wds_second_start_runtime.progress) &&
#endif
#else
        imsa_pre_sockets == 0 &&
        dfs_socket_prepare == 0 && dfs_sockets == 0 &&
#endif
        uim_primary_init == 0 && uim == 0 && provisioning == 0 &&
        dms == 0 && dpm == 0 && wda == 0 && ipa == 0 &&
#ifdef EXPOSE_RUNG17B_TMOBILE_STAGE1_SKIP_GENERAL_DATA
        ipa_filter == 0;  /* general data (wds) decoupled for Stage-1 T-Mobile */
#else
        ipa_filter == 0 && wds == 0;
#endif
    printf("voice_dial_gate prerequisites_ok=%d\n",
        voice_prerequisites_ok);
#ifdef EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY
    /* Query the read-only IMS state only while the credited IMS owner and
     * completed WDS/DFS prefix remain live. Other target-credit prerequisites
     * may remain intentionally unresolved; this lane still cannot reach Dial.
     * @ref LLP 0157#17b-phone-call — isolate the registration discriminator
     * from the later call-ready manifest and attended-call acceptance gate. */
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
    /* Snapshot only closed booleans immediately before final entry.  The pure
     * helper reports the earliest causal prerequisite and the producer emits
     * neither a new request nor a new drain while classifying it.  UI network
     * publication is deliberately absent from this diagnostic build and is
     * therefore not represented as proof here.
     * @ref LLP 0157#v17-pre-window-imsa-package-discriminator — join one
     * completed PRE arm to the fixed quiet final entry contract. */
    final_observation_contract =
        (struct expose_qmi_wds_final_observation_contract) {
        .bootstrap_syshealth_ok = syshealth == 0,
        .bootstrap_time_sync_ok = time_sync == 0,
        .bootstrap_pdc_primary_ok = pdc_primary_init == 0,
        .bootstrap_pdc_secondary_ok = pdc_secondary_init == 0,
        .bootstrap_pdc_qms_ok =
            expose_qmi_wds_pdc_qms_bootstrap_ok(&pdc_qms_contract),
        .bootstrap_voice_global_ok = voice_global_init == 0,
        .bootstrap_voice_secondary_ok = voice_secondary_init == 0,
        .bootstrap_voice_primary_ok = voice_primary_init == 0,
        .bootstrap_imss_primary_ok = imss_primary_init == 0,
        .bootstrap_imss_secondary_ok = imss_secondary_init == 0,
        .bootstrap_imsa_ok = imsa_init == 0,
        .bootstrap_dfs_watch_ok = dfs_watch == 0,
        .bootstrap_nas_primary_ok = nas_primary_init == 0,
        .bootstrap_nas_secondary_ok = nas_secondary_init == 0,
        .bootstrap_wds_primary_ok = wds_primary_init == 0,
        .bootstrap_wds_secondary_ok = wds_secondary_init == 0,
        .bootstrap_dsd_secondary_ok = dsd_secondary_init == 0,
        .bootstrap_dsd_primary_ok = dsd_primary_init == 0,
        .data_dpm_ok = dpm == 0,
        .data_wda_ok = wda == 0,
        .data_ipa_ok = ipa == 0,
        .uim_primary_ok = uim_primary_init == 0,
        .uim_query_ok = uim == 0,
        .uim_provisioning_ok = provisioning == 0,
        .data_dms_ok = dms == 0,
        .ims_imss_rebind_ok = imss_rebind == 0,
        .ims_dsd_secondary_rebind_ok = dsd_secondary_rebind == 0,
        .ims_admin_wds_ok = admin_wds == 0,
        .ims_dsd_primary_rebind_ok = dsd_primary_rebind == 0,
        .ims_dsd_ok = dsd_ims == 0,
        .ims_control_ok = ims_control == 0,
        .ims_wds_ok = ims_wds_prefix_result == 0,
        .ims_qos_invariant_ok = ims_qos == 0,
        .ims_link_observer_ok = ims_link_observer == 0,
        .ims_wds_policy_ok = wds_policy == 0,
        .ims_ipa_filter_ok = ipa_filter == 0,
        .ims_dfs_policy_ok = dfs_policy_prefix_result == 0,
        .post_dfs_settings_link_ok = post_dfs_settings_result == 0,
        .pre_window_complete = imsa_pre_window_status ==
            EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE,
        .pre_dfs_socket_prepare_skipped = dfs_socket_prepare == 1,
        .pre_dfs_socket_query_skipped = dfs_sockets == 1,
        .post_general_wds_ok = wds == 0,
        .post_nas_health_ok = nas_serving_observation == 0u
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE
            && nas_action_status ==
                EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_COMPLETE
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE
            && nas_owner_lifetime_runtime.cutoff_terminal == 1u &&
                nas_owner_lifetime_status ==
                    EXPOSE_QMI_NAS_OWNER_LIFETIME_NOT_ATTEMPTED
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE
            && ims_wds_second_start_status ==
                EXPOSE_QMI_IMS_WDS_SECOND_START_COMPLETE &&
                expose_qmi_ims_wds_second_start_progress_is_exact(
                    compiled_ims_wds_second_start_strategy(),
                    &ims_wds_second_start_runtime.progress)
#endif
#endif
            ,
        .entry_imsa_fd_ok = imsa_secondary.fd >= 0,
        .entry_ims_wds_fd_ok = ims_wds_client.fd >= 0,
        .entry_imsa_transaction_exact = imsa_secondary.transaction ==
            (compiled_imsa_pre_window_strategy() ==
                EXPOSE_QMI_IMSA_PRE_WINDOW_QUERY_REGISTRATION ? 63u : 3u),
        .entry_ims_wds_transaction_8 = ims_wds_client.transaction ==
            EXPOSE_QMI_IMS_WDS_POST_NAS_ACTION_TRANSACTION,
        .entry_observer_seen = ims_wds_connected.seen == 1u,
        .entry_observer_no_transition =
            ims_wds_connected.transition_seen == 0u,
        .entry_observer_not_malformed =
            ims_wds_connected.malformed_seen == 0u,
        .entry_observer_no_reconfiguration =
            ims_wds_connected.reconfiguration_seen == 0u,
        .entry_observer_right_family =
            ims_wds_connected.wrong_family_seen == 0u,
        .entry_observer_not_failed = !ims_wds_connected.failed,
        .entry_observer_current =
            ims_wds_connected.current_connected == 1u,
    };
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE
    if (imsa_pre_window_status ==
            EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE) {
#else
    if (imsa_pre_window_status ==
                EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE ||
            imsa_pre_window_status ==
                EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_NOT_ATTEMPTED) {
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE
        if (nas_action_status !=
                EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_COMPLETE) {
            imsa_status = 2;
        } else {
            printf("nas_auto_register_continuity phase=entry strategy=%s boundary=final-entry result=begin nas_next_transaction=31 ims_wds_next_transaction=%u imsa_next_transaction=3\n",
                expose_qmi_nas_auto_register_strategy_name(
                    compiled_nas_auto_register_strategy()),
                EXPOSE_QMI_IMS_WDS_POST_NAS_ACTION_TRANSACTION);
#endif
        imsa_status = run_imsa_fixed_final_observation(&imsa_secondary,
            &ims_wds_client, &ims_wds_connected,
            &final_observation_contract);
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE
            if (imsa_status ==
                    EXPOSE_QMI_WDS_FINAL_OBSERVATION_QUIET_COMPLETE) {
                nas_continuity_status =
                    EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_SURVIVED;
                printf("nas_auto_register_continuity phase=terminal strategy=%s boundary=final-cutoff result=survived continuity_status=0 final_slots_completed=16 final_wds_drains=33 status=connected reconfiguration=0 wrong_family=0 recovered=0 current_connected=1 malformed=0 drain=0 cause_shape=none basic_end=absent verbose_type=absent verbose_end=absent bearer_age_5s_bucket=absent final_age_3s_bucket=absent nas_next_transaction=31 ims_wds_next_transaction=%u imsa_next_transaction=3\n",
                    expose_qmi_nas_auto_register_strategy_name(
                        compiled_nas_auto_register_strategy()),
                    EXPOSE_QMI_IMS_WDS_POST_NAS_ACTION_TRANSACTION);
            } else if (imsa_status ==
                    EXPOSE_QMI_WDS_FINAL_OBSERVATION_TARGET_DISCONNECTED_COMPLETE) {
                nas_continuity_status =
                    EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_TARGET_DISCONNECTED;
            } else if (imsa_status ==
                    EXPOSE_QMI_WDS_FINAL_OBSERVATION_NON_TARGET_COMPLETE) {
                nas_continuity_status =
                    EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NON_TARGET;
            } else {
                nas_continuity_status =
                    EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_INFRASTRUCTURE_INVALID;
            }
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE
            /* The retained arm's sole release is the first producer action
             * after the sealed continuity record and precedes every optional
             * readiness request.
             * @ref LLP 0157#v29-a0-plus63000-nas-owner-lifetime-discriminator
             * — retain only through continuity, never through readiness. */
            if (release_nas_owner_after_continuity(
                    &nas_owner_lifetime_status,
                    &nas_owner_lifetime_cellular_action_state) != 0) {
                if (cellular_done_projection_present == 0u)
                    cellular_done_projection_present =
                        expose_qmi_nas_auto_register_cellular_done_owner_lifetime_invalid(
                            dms, imsa_pre_window_status, wds,
                            nas_action_status,
                            (int)ims_link_liveness_status,
                            (int)nas_owner_lifetime_status,
                            nas_owner_lifetime_cellular_action_state,
                            nas_continuity_status, nas_readiness_status,
                            nas_serving_observation,
                            nas_legacy_registration_one,
                            &cellular_done_projection);
            } else if (imsa_status ==
                    EXPOSE_QMI_WDS_FINAL_OBSERVATION_QUIET_COMPLETE) {
                nas_readiness_status =
                    run_nas_auto_register_readiness_tail(&imsa_secondary,
                        &nas_registration_ready,
                        &nas_voice_ready_wwan);
            }
#else
            if (imsa_status ==
                    EXPOSE_QMI_WDS_FINAL_OBSERVATION_QUIET_COMPLETE)
                nas_readiness_status =
                    run_nas_auto_register_readiness_tail(&imsa_secondary,
                        &nas_registration_ready,
                        &nas_voice_ready_wwan);
#endif
        }
#endif
    } else
        imsa_status = 2;
#else
    imsa_status = imsa_init == 0 && ims_wds == 0 && dfs_policy == 0 &&
            ims_wds_client.fd >= 0 && ims_wds_connected.seen == 1u &&
            ims_wds_connected.current_connected == 1u &&
            !ims_wds_connected.failed ?
        query_imsa_voice_ready(&imsa_secondary, &ims_wds_client,
            &ims_wds_connected) : 2;
#endif
#else
    imsa_status = voice_prerequisites_ok ?
        query_imsa_voice_ready(&imsa_secondary, NULL, NULL) : 1;
#endif
    dial_authorization_status = 1;
#ifdef EXPOSE_RUNG17B_DISCOVERY_SMS
    (void)run_public_test_call;
    voice_call = voice_prerequisites_ok && imsa_status == 0 ?
        run_discovery_sms() : 1;
#else
    voice_call = voice_prerequisites_ok && imsa_status == 0 ?
        run_public_test_call(&voice_secondary,
            &dial_authorization_status) : 1;
#endif
#ifdef EXPOSE_RUNG17B_DISCOVERY_DIAL
    incoming_call = 1;
    (void)run_incoming_test_call;
    printf("voice_incoming result=skipped-discovery-dial outgoing_call=%d pdc_qms_call_admission=%d\n",
        voice_call, pdc_qms_call_admission);
#else
    incoming_call = voice_call == 0 ?
        run_incoming_test_call(&voice_secondary) : 1;
#endif
#endif
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    ui_proof = 0;
#else
    ui_proof = ui_config == 0 ? wait_cellular_ui_proof() : 1;
#endif
    if (retained_wds_client.fd >= 0) {
        close(retained_wds_client.fd);
        memset(&retained_wds_client, 0, sizeof(retained_wds_client));
        retained_wds_client.fd = -1;
        retained_wds_packet_data_handle = 0u;
    }
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    clear_wds_continuity();
    if (retained_ims_wds_fd >= 0) {
        close(retained_ims_wds_fd);
        retained_ims_wds_fd = -1;
    }
    if (retained_ims_wds_ipv4_fd >= 0) {
        close(retained_ims_wds_ipv4_fd);
        retained_ims_wds_ipv4_fd = -1;
    }
    if (retained_admin_wds_ipv6_fd >= 0) {
        close(retained_admin_wds_ipv6_fd);
        retained_admin_wds_ipv6_fd = -1;
    }
    if (retained_admin_wds_ipv4_fd >= 0) {
        close(retained_admin_wds_ipv4_fd);
        retained_admin_wds_ipv4_fd = -1;
    }
#endif
    if (retained_wda_fd >= 0) {
        close(retained_wda_fd);
        retained_wda_fd = -1;
    }
    if (retained_dpm_fd >= 0) {
        close(retained_dpm_fd);
        retained_dpm_fd = -1;
    }
    if (ipa_filter_client.fd >= 0) {
        close(ipa_filter_client.fd);
        ipa_filter_client.fd = -1;
    }
    if (pdc_primary.fd >= 0) close(pdc_primary.fd);
    if (pdc_secondary.fd >= 0) close(pdc_secondary.fd);
    if (pdc_qms_control.fd >= 0) close(pdc_qms_control.fd);
    if (time_client.fd >= 0) close(time_client.fd);
    if (voice_global.fd >= 0) close(voice_global.fd);
    if (voice_primary.fd >= 0) close(voice_primary.fd);
    if (voice_secondary.fd >= 0) close(voice_secondary.fd);
#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    if (imss_primary.fd >= 0) close(imss_primary.fd);
    if (imss_secondary.fd >= 0) close(imss_secondary.fd);
    if (imsa_secondary.fd >= 0) close(imsa_secondary.fd);
    if (dfs_watch_client.fd >= 0) close(dfs_watch_client.fd);
    if (dfs_policy_client.fd >= 0) close(dfs_policy_client.fd);
    if (dfs_socket_client.fd >= 0) close(dfs_socket_client.fd);
    if (ims_control_client.fd >= 0) close(ims_control_client.fd);
    if (ims_qos_client.fd >= 0) close(ims_qos_client.fd);
    if (ims_link_observer_client.fd >= 0)
        close(ims_link_observer_client.fd);
    if (wds_policy_client.fd >= 0) close(wds_policy_client.fd);
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY
    if (wms_transport_client.fd >= 0) close(wms_transport_client.fd);
#endif
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE
    cleanup_nas_owner_lifetime_quiet(NULL);
#endif
    if (nas_primary.fd >= 0) close(nas_primary.fd);
    if (nas_secondary.fd >= 0) close(nas_secondary.fd);
    if (wds_primary.fd >= 0) close(wds_primary.fd);
    if (wds_secondary.fd >= 0) close(wds_secondary.fd);
    if (dsd_primary.fd >= 0) close(dsd_primary.fd);
    if (dsd_secondary.fd >= 0) close(dsd_secondary.fd);
    if (uim_primary.fd >= 0) close(uim_primary.fd);
#ifdef EXPOSE_RUNG17B_IMS_DCM_SERVER
    if (ims_dcm == 0) ims_dcm = stop_ims_dcm_server(ims_dcm_pid);
#endif
    if (syshealth == 0) {
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE
        syshealth_stop_attempted = 1u;
#endif
        syshealth = stop_syshealth_server(syshealth_pid);
    }
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE
    if (cellular_done_projection_present == 0u &&
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_PRE_WINDOW_ENTRY_BLOCKER
            expose_qmi_nas_auto_register_cellular_done_syshealth_with_entry_blocker(
#else
            expose_qmi_nas_auto_register_cellular_done_syshealth(
#endif
                syshealth_stop_attempted, syshealth,
                pdc_primary_init == 0 && pdc_secondary_init == 0 &&
                    pdc_qms_init == 0 && time_sync == 0 &&
                    voice_global_init == 0 && voice_primary_init == 0 &&
                    voice_secondary_init == 0 && nas_primary_init == 0 &&
                    nas_secondary_init == 0 && wds_primary_init == 0 &&
                    wds_secondary_init == 0 && dsd_primary_init == 0 &&
                    dsd_secondary_init == 0 && uim_primary_init == 0 &&
                    uim == 0 && provisioning == 0 && dpm == 0 && wda == 0 &&
                    ipa == 0 && ipa_filter == 0 && dms == 0 && wds == 0 &&
                    ui_config == 0 && ui_proof == 0,
                dms, imsa_pre_window_status, wds, nas_action_status,
                nas_continuity_status, nas_readiness_status,
                nas_serving_observation, nas_legacy_registration_one,
                imsa_status, &cellular_done_projection))
        cellular_done_projection_present = 1u;
    if (cellular_done_projection_present != 0u)
        report_nas_auto_register_cellular_done_invalid(
            &cellular_done_projection);
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE
    printf("qmi_cellular_done pdc_primary=%d pdc_secondary=%d pdc_qms=%d time_sync=%d voice_global=%d voice_primary=%d voice_secondary=%d nas_primary=%d nas_secondary=%d wds_primary=%d wds_secondary=%d dsd_primary=%d dsd_secondary=%d uim_primary=%d uim=%d provisioning=%d dpm=%d wda=%d ipa=%d ipa_filter=%d syshealth=%d dms=%d nas_action_status=%d ims_link_liveness_status=%u nas_owner_lifetime_status=%u ims_wds_second_start_status=%u nas_continuity_status=%d nas_readiness_status=%d nas_serving_observation=%u nas_legacy_registration_one=%u wds=%d ui_config=%d ui_proof=%d\n",
        pdc_primary_init, pdc_secondary_init, pdc_qms_init, time_sync,
        voice_global_init, voice_primary_init, voice_secondary_init,
        nas_primary_init, nas_secondary_init, wds_primary_init,
        wds_secondary_init, dsd_primary_init, dsd_secondary_init,
        uim_primary_init, uim, provisioning, dpm, wda, ipa, ipa_filter,
        syshealth, dms, nas_action_status, ims_link_liveness_status,
        nas_owner_lifetime_status, ims_wds_second_start_status,
        nas_continuity_status, nas_readiness_status,
        nas_serving_observation, nas_legacy_registration_one, wds, ui_config,
        ui_proof);
#elif defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE)
    printf("qmi_cellular_done pdc_primary=%d pdc_secondary=%d pdc_qms=%d time_sync=%d voice_global=%d voice_primary=%d voice_secondary=%d nas_primary=%d nas_secondary=%d wds_primary=%d wds_secondary=%d dsd_primary=%d dsd_secondary=%d uim_primary=%d uim=%d provisioning=%d dpm=%d wda=%d ipa=%d ipa_filter=%d syshealth=%d dms=%d nas_action_status=%d ims_link_liveness_status=%u nas_owner_lifetime_status=%u nas_continuity_status=%d nas_readiness_status=%d nas_serving_observation=%u nas_legacy_registration_one=%u wds=%d ui_config=%d ui_proof=%d\n",
        pdc_primary_init, pdc_secondary_init, pdc_qms_init, time_sync,
        voice_global_init, voice_primary_init, voice_secondary_init,
        nas_primary_init, nas_secondary_init, wds_primary_init,
        wds_secondary_init, dsd_primary_init, dsd_secondary_init,
        uim_primary_init, uim, provisioning, dpm, wda, ipa, ipa_filter,
        syshealth, dms, nas_action_status, ims_link_liveness_status,
        nas_owner_lifetime_status, nas_continuity_status,
        nas_readiness_status, nas_serving_observation,
        nas_legacy_registration_one, wds, ui_config, ui_proof);
#elif defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE)
    printf("qmi_cellular_done pdc_primary=%d pdc_secondary=%d pdc_qms=%d time_sync=%d voice_global=%d voice_primary=%d voice_secondary=%d nas_primary=%d nas_secondary=%d wds_primary=%d wds_secondary=%d dsd_primary=%d dsd_secondary=%d uim_primary=%d uim=%d provisioning=%d dpm=%d wda=%d ipa=%d ipa_filter=%d syshealth=%d dms=%d nas_action_status=%d ims_link_liveness_status=%u nas_continuity_status=%d nas_readiness_status=%d nas_serving_observation=%u nas_legacy_registration_one=%u wds=%d ui_config=%d ui_proof=%d\n",
        pdc_primary_init, pdc_secondary_init, pdc_qms_init, time_sync,
        voice_global_init, voice_primary_init, voice_secondary_init,
        nas_primary_init, nas_secondary_init, wds_primary_init,
        wds_secondary_init, dsd_primary_init, dsd_secondary_init,
        uim_primary_init, uim, provisioning, dpm, wda, ipa, ipa_filter,
        syshealth, dms, nas_action_status, ims_link_liveness_status,
        nas_continuity_status, nas_readiness_status,
        nas_serving_observation, nas_legacy_registration_one, wds, ui_config,
        ui_proof);
#else
    printf("qmi_cellular_done pdc_primary=%d pdc_secondary=%d pdc_qms=%d time_sync=%d voice_global=%d voice_primary=%d voice_secondary=%d nas_primary=%d nas_secondary=%d wds_primary=%d wds_secondary=%d dsd_primary=%d dsd_secondary=%d uim_primary=%d uim=%d provisioning=%d dpm=%d wda=%d ipa=%d ipa_filter=%d syshealth=%d dms=%d nas_action_status=%d nas_continuity_status=%d nas_readiness_status=%d nas_serving_observation=%u nas_legacy_registration_one=%u wds=%d ui_config=%d ui_proof=%d\n",
        pdc_primary_init, pdc_secondary_init, pdc_qms_init, time_sync,
        voice_global_init, voice_primary_init, voice_secondary_init,
        nas_primary_init, nas_secondary_init, wds_primary_init,
        wds_secondary_init, dsd_primary_init, dsd_secondary_init,
        uim_primary_init, uim, provisioning, dpm, wda, ipa, ipa_filter,
        syshealth, dms, nas_action_status, nas_continuity_status,
        nas_readiness_status, nas_serving_observation,
        nas_legacy_registration_one, wds, ui_config, ui_proof);
#endif
#else
    printf("qmi_cellular_done pdc_primary=%d pdc_secondary=%d pdc_qms=%d time_sync=%d voice_global=%d voice_primary=%d voice_secondary=%d nas_primary=%d nas_secondary=%d wds_primary=%d wds_secondary=%d dsd_primary=%d dsd_secondary=%d uim_primary=%d uim=%d provisioning=%d dpm=%d wda=%d ipa=%d ipa_filter=%d syshealth=%d dms=%d nas_serving_observation=%u nas_legacy_registration_one=%u wds=%d ui_config=%d ui_proof=%d\n",
        pdc_primary_init, pdc_secondary_init, pdc_qms_init, time_sync, voice_global_init,
        voice_primary_init, voice_secondary_init, nas_primary_init,
        nas_secondary_init, wds_primary_init, wds_secondary_init,
        dsd_primary_init, dsd_secondary_init,
        uim_primary_init, uim, provisioning, dpm, wda, ipa, ipa_filter,
        syshealth, dms, nas_serving_observation,
        nas_legacy_registration_one, wds, ui_config, ui_proof);
#endif
#else
    printf("qmi_cellular_done pdc_primary=%d pdc_secondary=%d pdc_qms=%d time_sync=%d voice_global=%d voice_primary=%d voice_secondary=%d nas_primary=%d nas_secondary=%d wds_primary=%d wds_secondary=%d dsd_primary=%d dsd_secondary=%d uim_primary=%d uim=%d provisioning=%d dpm=%d wda=%d ipa=%d ipa_filter=%d syshealth=%d dms=%d nas=%d wds=%d ui_config=%d ui_proof=%d\n",
        pdc_primary_init, pdc_secondary_init, pdc_qms_init, time_sync, voice_global_init,
        voice_primary_init, voice_secondary_init, nas_primary_init,
        nas_secondary_init, wds_primary_init, wds_secondary_init,
        dsd_primary_init, dsd_secondary_init,
        uim_primary_init, uim, provisioning, dpm, wda, ipa, ipa_filter,
        syshealth, dms, nas, wds, ui_config, ui_proof);
#endif
#ifndef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL
    final_result = pdc_primary_init == 0 && pdc_secondary_init == 0 &&
        pdc_qms_init == 0 &&
        time_sync == 0 &&
        voice_global_init == 0 && voice_primary_init == 0 &&
        voice_secondary_init == 0 &&
        nas_primary_init == 0 && nas_secondary_init == 0 &&
        wds_primary_init == 0 && wds_secondary_init == 0 &&
        dsd_primary_init == 0 && dsd_secondary_init == 0 &&
        uim_primary_init == 0 && uim == 0 && provisioning == 0 && dpm == 0 &&
        wda == 0 && ipa == 0 && ipa_filter == 0 && syshealth == 0 && dms == 0 &&
        nas == 0 && wds == 0 && ui_config == 0 && ui_proof == 0 ?
        0 : 1;
#else
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE
    printf("qmi_call_done imss_primary=%d imss_secondary=%d imss_rebind=%d imsa_init=%d dfs_watch=%d dsd_secondary_rebind=%d admin_wds=%d dsd_primary_rebind=%d dsd_ims=%d ims_control=%d ims_qos=%d ims_wds=%d ims_link_observer=%d wds_policy=%d dfs_policy=%d imsa_pre_window_status=%d nas_action_status=%d nas_continuity_status=%d nas_readiness_status=%d dfs_socket_prepare=%d dfs_sockets=%d prerequisites_ok=%d imsa_status=%d dial_authorization=%d outgoing_call=%d incoming_call=%d android_stack=false target=diagnostic-none\n",
        imss_primary_init, imss_secondary_init, imss_rebind, imsa_init,
        dfs_watch, dsd_secondary_rebind, admin_wds, dsd_primary_rebind,
        dsd_ims, ims_control, ims_qos, ims_wds, ims_link_observer,
        wds_policy, dfs_policy, imsa_pre_window_status, nas_action_status,
        nas_continuity_status, nas_readiness_status, dfs_socket_prepare,
        dfs_sockets, voice_prerequisites_ok, imsa_status,
        dial_authorization_status, voice_call, incoming_call);
#else
    printf("qmi_call_done imss_primary=%d imss_secondary=%d imss_rebind=%d imsa_init=%d dfs_watch=%d dsd_secondary_rebind=%d admin_wds=%d dsd_primary_rebind=%d dsd_ims=%d ims_control=%d ims_qos=%d ims_wds=%d ims_link_observer=%d wds_policy=%d dfs_policy=%d imsa_pre_window_status=%d dfs_socket_prepare=%d dfs_sockets=%d prerequisites_ok=%d imsa_status=%d dial_authorization=%d outgoing_call=%d incoming_call=%d android_stack=false target=diagnostic-none\n",
        imss_primary_init, imss_secondary_init, imss_rebind, imsa_init,
        dfs_watch, dsd_secondary_rebind, admin_wds, dsd_primary_rebind,
        dsd_ims, ims_control, ims_qos, ims_wds, ims_link_observer,
        wds_policy, dfs_policy, imsa_pre_window_status, dfs_socket_prepare,
        dfs_sockets, voice_prerequisites_ok, imsa_status,
        dial_authorization_status, voice_call, incoming_call);
#endif
#else
#ifdef EXPOSE_RUNG17B_IMSS_REGISTRATION_ENABLE_EXPERIMENT
    printf("qmi_call_done imss_primary=%d imss_secondary=%d imss_rebind=%d imsa_init=%d dfs_watch=%d dsd_secondary_rebind=%d admin_wds=%d dsd_primary_rebind=%d dsd_ims=%d ims_control=%d ims_qos=%d ims_wds=%d ims_link_observer=%d wds_policy=%d dfs_policy=%d imss_registration_enable_status=%d imsa_pre_sockets=%d dfs_socket_prepare=%d dfs_sockets=%d prerequisites_ok=%d imsa_status=%d dial_authorization=%d outgoing_call=%d incoming_call=%d android_stack=false target=diagnostic-none\n",
        imss_primary_init, imss_secondary_init, imss_rebind, imsa_init,
        dfs_watch, dsd_secondary_rebind, admin_wds, dsd_primary_rebind,
        dsd_ims, ims_control, ims_qos, ims_wds, ims_link_observer,
        wds_policy, dfs_policy, imss_registration_enable_status,
        imsa_pre_sockets, dfs_socket_prepare, dfs_sockets,
        voice_prerequisites_ok, imsa_status, dial_authorization_status,
        voice_call, incoming_call);
#else
    printf("qmi_call_done imss_primary=%d imss_secondary=%d imss_rebind=%d imsa_init=%d dfs_watch=%d dsd_secondary_rebind=%d admin_wds=%d dsd_primary_rebind=%d dsd_ims=%d ims_control=%d ims_qos=%d ims_wds=%d ims_link_observer=%d wds_policy=%d dfs_policy=%d imsa_pre_sockets=%d dfs_socket_prepare=%d dfs_sockets=%d prerequisites_ok=%d imsa_status=%d dial_authorization=%d outgoing_call=%d incoming_call=%d android_stack=false target=attended-peer\n",
        imss_primary_init, imss_secondary_init, imss_rebind, imsa_init,
        dfs_watch, dsd_secondary_rebind, admin_wds, dsd_primary_rebind,
        dsd_ims, ims_control, ims_qos, ims_wds, ims_link_observer,
        wds_policy, dfs_policy, imsa_pre_sockets, dfs_socket_prepare,
        dfs_sockets, voice_prerequisites_ok, imsa_status,
        dial_authorization_status, voice_call, incoming_call);
#endif
#endif
#ifdef EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY
    /* A registration discriminator completes successfully whether IMSA is
     * ready or cleanly times out.  Its exit status names execution integrity,
     * not target credit: the host reducer separately validates every bounded
     * observation and the exact terminal/cardinality relation.
     * @ref LLP 0157#17b-phone-call — no-dial discovery must distinguish a
     * completed negative experiment from a broken native bootstrap. */
    final_result = 0;
    if (imss_primary_init != 0 || imss_secondary_init != 0 ||
            imss_rebind != 0 || imsa_init != 0 || dfs_watch != 0 ||
#ifdef EXPOSE_RUNG17B_IMSS_REGISTRATION_ENABLE_EXPERIMENT
            imss_registration_enable_status != 0 ||
#endif
            dsd_secondary_rebind != 0 || admin_wds != 0 ||
            dsd_primary_rebind != 0 || dsd_ims != 0 || ims_control != 0 ||
            ims_qos != 0 || ims_wds != 0 ||
            ims_link_observer != 0 || wds_policy != 0 || dfs_policy != 0 ||
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW
            imsa_pre_window_status !=
                EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE ||
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE
            nas_action_status !=
                EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_COMPLETE ||
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE
            /* The syshealth child is joined after continuity and owner
             * release, so its terminal result is not covered by the earlier
             * final-observation snapshot.  Preserve that late infrastructure
             * failure in the native exit status as well as the cellular
             * marker/QMI record.
             * @ref LLP 0157#v29-a0-plus63000-nas-owner-lifetime-discriminator
             * — teardown integrity remains fail-closed after owner release. */
            syshealth != 0 ||
            nas_owner_lifetime_status !=
                EXPOSE_QMI_NAS_OWNER_LIFETIME_COMPLETE ||
            !expose_qmi_nas_owner_lifetime_release_is_exact(
                compiled_nas_owner_lifetime_strategy(),
                &nas_owner_lifetime_runtime.progress) ||
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE
            ims_wds_second_start_status !=
                EXPOSE_QMI_IMS_WDS_SECOND_START_COMPLETE ||
            !expose_qmi_ims_wds_second_start_progress_is_exact(
                compiled_ims_wds_second_start_strategy(),
                &ims_wds_second_start_runtime.progress) ||
            ims_wds_client.transaction !=
                EXPOSE_QMI_IMS_WDS_SECOND_START_TERMINAL_TRANSACTION ||
#endif
            !((nas_continuity_status ==
                    EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_SURVIVED &&
                nas_readiness_status ==
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_COMPLETE &&
                imsa_status ==
                    EXPOSE_QMI_WDS_FINAL_OBSERVATION_QUIET_COMPLETE) ||
              (nas_continuity_status ==
                    EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_TARGET_DISCONNECTED &&
                nas_readiness_status ==
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED &&
                imsa_status ==
                    EXPOSE_QMI_WDS_FINAL_OBSERVATION_TARGET_DISCONNECTED_COMPLETE) ||
              (nas_continuity_status ==
                    EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NON_TARGET &&
                nas_readiness_status ==
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED &&
                imsa_status ==
                    EXPOSE_QMI_WDS_FINAL_OBSERVATION_NON_TARGET_COMPLETE)) ||
#else
            nas_serving_observation != 0u ||
#endif
            dfs_socket_prepare != 1 ||
            dfs_sockets != 1 ||
#ifndef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE
            imsa_status != EXPOSE_QMI_WDS_FINAL_OBSERVATION_QUIET_COMPLETE ||
#endif
#else
            !((imsa_pre_sockets == 0 && dfs_socket_prepare == 0 &&
               dfs_sockets == 0) ||
              (imsa_pre_sockets == 1 && dfs_socket_prepare == 1 &&
               dfs_sockets == 1)) ||
            (imsa_status != 0 && imsa_status != 1) ||
#endif
            dial_authorization_status != 1 || voice_call != 1 ||
            incoming_call != 1)
        final_result = 1;
#else
    final_result = 0;
    if (imss_primary_init != 0 || imss_secondary_init != 0 ||
            imss_rebind != 0 || imsa_init != 0 || dfs_watch != 0 ||
            dsd_secondary_rebind != 0 || admin_wds != 0 ||
            dsd_primary_rebind != 0 || dsd_ims != 0 || ims_control != 0 ||
            ims_qos != 0 ||
            ims_wds != 0 || ims_link_observer != 0 ||
            wds_policy != 0 ||
            dfs_policy != 0 || imsa_pre_sockets != 0 ||
            dfs_socket_prepare != 0 ||
            dfs_sockets != 0 || !voice_prerequisites_ok ||
            imsa_status != 0 || dial_authorization_status != 0 ||
            voice_call != 0 || incoming_call != 0)
        final_result = 1;
#endif
#endif
    return final_result;
}
