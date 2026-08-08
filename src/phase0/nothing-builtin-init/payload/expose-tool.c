// Expose OS - bounded initramfs payload runner for Nothing Phone stage0 probes
// @ref LLP 0114#m8-deterministic-initramfs-userspace-payload - scripted payload runs from tmpfs before stock handoff

#define _GNU_SOURCE

#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <poll.h>
#include <signal.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/mount.h>
#include <sys/prctl.h>
#include <sys/reboot.h>
#include <sys/time.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <sys/xattr.h>
#include <sys/syscall.h>
#include <sys/sysmacros.h>
#include <sys/types.h>
#include <sys/uio.h>
#include <time.h>
#include <unistd.h>
#include <linux/loop.h>
#include <drm/drm.h>
#include <drm/drm_fourcc.h>
#include <drm/drm_mode.h>

#ifndef EXPOSE_TOOL_TAG
#define EXPOSE_TOOL_TAG "builtin-native-initramfs-tool"
#endif

#ifndef EXPOSE_ENABLE_PMSG_EVIDENCE
#define EXPOSE_ENABLE_PMSG_EVIDENCE 0
#endif

// @ref LLP 0138#workstream-b-make-privileged-stage0-execution-fail-safely -
// item 9 runtime manifest verification hook. A packaging build pins the
// expected recipe-and-policy manifest hash here. The default is empty, so the
// check is inert and no current build changes behavior. The SHA-256 compute and
// compare are the documented remaining work (no hash primitive exists in this
// translation unit yet); see tools/stage0-check/REMAINING.md. Until they land,
// pinning a non-empty value fails closed rather than running an unverified
// recipe.
#ifndef EXPOSE_EXPECTED_RECIPE_SHA256
#define EXPOSE_EXPECTED_RECIPE_SHA256 ""
#endif

#define MAX_IO_BYTES 2048
#define MAX_DIR_ENTRIES 512
#define MAX_FIND_HITS 64
#define MAX_FIND_DEPTH 16
#define EXPOSE_KMSG_GREP_OUTPUT_BYTES 16384
#define EXPOSE_KMSG_GREP_MAX_RECORDS 65536
#define EXPOSE_KMSG_GREP_MAX_HITS 256
#define EXPOSE_INPUT_MAX_DEVICES 16
#define EXPOSE_INPUT_SCAN_MAX_INDEX 64
#define EXPOSE_PIXEL_TYPEC_LADDER_STEP_SECONDS 15U
#define EXPOSE_PIXEL_TYPEC_LADDER_LAST_STEP 5U
#define EXPOSE_KEYBOARD_DURABLE_MARKER_INTERVAL_SECONDS 5U
#define EXPOSE_KEYBOARD_DURABLE_MARKER_DIR "/expose-metadata/aconfig/boot"
#define EXPOSE_KEYBOARD_DURABLE_MARKER_PATH "/expose-metadata/aconfig/boot/expose-pixel-d4-typec-ladder-live.txt"
#define EXPOSE_KEYBOARD_HOSTDIAG_DURABLE_MARKER_DIR "/expose-metadata/aconfig"
#define EXPOSE_KEYBOARD_HOSTDIAG_DURABLE_MARKER_PATH "/expose-metadata/aconfig/expose-clear-d4-keyboard-hostdiag-live.txt"
#define EXPOSE_KEYBOARD_DURABLE_MARKER_SELINUX_CONTEXT "u:object_r:aconfig_storage_metadata_file:s0"
#define EXPOSE_D6_ROOTFS_COPY_MAX_BYTES 16777216U
#define EXPOSE_DRM_PANEL_REPORT_MAX_BYTES 262144
#define EXPOSE_DRM_PANEL_REPORT_BLOB_MAX_BYTES 8192U
#define EXPOSE_DRM_PANEL_REPORT_BLOB_CHUNK_BYTES 48U
#define EXPOSE_EV_SYN 0x00
#define EXPOSE_EV_KEY 0x01
#define EXPOSE_EV_LED 0x11
#define EXPOSE_SYN_REPORT 0x00
#define EXPOSE_LED_NUML 0x00
#define EXPOSE_LED_CAPSL 0x01
#define DRM_CONNECTED 1
#ifndef DRM_MODE_ATOMIC_TEST_ONLY
#define DRM_MODE_ATOMIC_TEST_ONLY 0x0100
#endif
#ifndef DRM_MODE_ATOMIC_NONBLOCK
#define DRM_MODE_ATOMIC_NONBLOCK 0x0200
#endif
#define EXPOSE_MSM_IOCTL_REGISTER_EVENT 0x40206481UL
#define EXPOSE_MSM_IOCTL_DEREGISTER_EVENT 0x40206482UL
#define EXPOSE_MSM_IOCTL_DISPLAY_EARLY_WAKEUP 0x40106485UL
#define EXPOSE_MSM_IOCTL_DISPLAY_EARLY_EPT 0x40186486UL
#define EXPOSE_DRM_EVENT_HISTOGRAM 0x80000000U
#define EXPOSE_DRM_EVENT_AD_BACKLIGHT 0x80000001U
#define EXPOSE_DRM_EVENT_CRTC_POWER 0x80000002U
#define EXPOSE_DRM_EVENT_SYS_BACKLIGHT 0x80000003U
#define EXPOSE_DRM_EVENT_SDE_POWER 0x80000004U
#define EXPOSE_DRM_EVENT_IDLE_NOTIFY 0x80000005U
#define EXPOSE_DRM_EVENT_PANEL_DEAD 0x80000006U
#define EXPOSE_DRM_EVENT_HW_RECOVERY 0x80000007U
#define EXPOSE_DRM_EVENT_MMRM 0x8000000bU
#define EXPOSE_DRM_EVENT_BACKLIGHT 0x8000000dU
#define EXPOSE_DRM_EVENT_VM_RELEASE 0x8000000eU
#define EXPOSE_DRM_EVENT_OPR 0x8000000fU
#define EXPOSE_DRM_EVENT_MISR 0x80000010U
#define EXPOSE_DRM_EVENT_FRAME_DONE 0x08000011U
#define EXPOSE_DRM_EVENT_ART_DONE 0x80000012U
#define EXPOSE_DRM_EVENT_COPR_STATUS 0x80000013U
#define EXPOSE_DRM_EVENT_VM_RECLAIM 0x80000014U
#ifndef DRM_FORMAT_ABGR8888
#define DRM_FORMAT_ABGR8888 fourcc_code('A', 'B', '2', '4')
#endif
#ifndef DRM_FORMAT_XBGR8888
#define DRM_FORMAT_XBGR8888 fourcc_code('X', 'B', '2', '4')
#endif
#define EXPOSE_DRM_PLANE_TYPE_OVERLAY 0
#define EXPOSE_DRM_PLANE_TYPE_PRIMARY 1
#define EXPOSE_DRM_PLANE_TYPE_CURSOR 2
#define EXPOSE_DRM_ACTIVE_SMOKE_CONNECTOR_ID 62
#define EXPOSE_DRM_ACTIVE_SMOKE_CRTC_ID 164
#define EXPOSE_DRM_CRTC_BATCH_MAX_PROPS 12
#define EXPOSE_DRM_VBLANK_MAX_DURATION_SECONDS 3600U
#define EXPOSE_DRM_VBLANK_REPORT_BYTES_PER_SAMPLE 256U
#define EXPOSE_PAYLOAD_ACM_DEV "/dev/ttyGS0"
#define EXPOSE_PAYLOAD_ACM_SYSFS_DEV "/sys/class/tty/ttyGS0/dev"
#define EXPOSE_PAYLOAD_HID_DEV "/dev/hidg0"
#define EXPOSE_PAYLOAD_HID_SYSFS_DEV "/sys/class/hidg/hidg0/dev"
#define EXPOSE_DRM_STOCK_FENCE_WAIT_MS 1000
#ifndef DRM_PROP_NAME_LEN
#define DRM_PROP_NAME_LEN 32
#endif

static int kmsg_fd = -1;
static int payload_acm_fd = -2;
static int payload_hid_fd = -2;
static unsigned char payload_hid_seq = 0;
static int g_drm_pmsg_property_markers_enabled = 1;
static int g_drm_pmsg_atomic_detail_markers_enabled = 1;
static int g_stdout_mirror_enabled = -1;
static volatile sig_atomic_t g_read_timeout_fired = 0;

static void drm_log_object_properties(int fd, const char *phase,
        uint32_t obj_id, uint32_t obj_type, uint32_t max_props);
static void drm_log_mode(const char *phase, uint32_t connector_id, uint32_t index,
        const struct drm_mode_modeinfo *mode);
static void drm_format_name(uint32_t format, char out[5]);
static void payload_acm_markerf(const char *format, ...);

struct expose_drm_mode_get_blob {
    uint32_t blob_id;
    uint32_t length;
    uint64_t data;
};

#ifndef DRM_IOCTL_MODE_GETPROPBLOB
#define DRM_IOCTL_MODE_GETPROPBLOB DRM_IOWR(0xAC, struct expose_drm_mode_get_blob)
#endif

struct expose_drm_format_modifier_blob {
    uint32_t version;
    uint32_t flags;
    uint32_t count_formats;
    uint32_t formats_offset;
    uint32_t count_modifiers;
    uint32_t modifiers_offset;
};

struct expose_drm_format_modifier {
    uint64_t formats;
    uint32_t offset;
    uint32_t pad;
    uint64_t modifier;
};

#define EXPOSE_SDE_MAX_ROI_V1 4
struct expose_sde_drm_roi_v1 {
    uint32_t num_rects;
    struct drm_clip_rect roi[EXPOSE_SDE_MAX_ROI_V1];
};

struct text_buffer {
    char *data;
    size_t length;
    size_t capacity;
    int truncated;
};

#if EXPOSE_ENABLE_PMSG_EVIDENCE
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
    written_len = writev(pmsg_fd, vec, sizeof(vec) / sizeof(vec[0]));
    if (written_len == expected_len) {
        (void)fsync(pmsg_fd);
    }
    reset_pmsg_fd();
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

    pmsg_write_record("EXPOSE-STAGE0-PAYLOAD", buffer);
}
#endif

static void ensure_kmsg(void) {
    if (kmsg_fd >= 0) {
        return;
    }

    kmsg_fd = open("/dev/kmsg", O_WRONLY | O_CLOEXEC);
}

static void kmsgf(const char *format, ...) {
    char buffer[768];
    int offset;
    int written;
    ssize_t ignored;
    va_list args;

    offset = snprintf(buffer, sizeof(buffer),
        "<6>EXPOSE-STAGE0-PAYLOAD: tag=%s ", EXPOSE_TOOL_TAG);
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
    ensure_kmsg();
    if (kmsg_fd >= 0) {
        ignored = write(kmsg_fd, buffer, strlen(buffer));
        (void)ignored;
    }
    if (g_stdout_mirror_enabled < 0) {
        const char *enabled = getenv("EXPOSE_PAYLOAD_STDOUT");
        g_stdout_mirror_enabled = enabled != 0 && enabled[0] != '\0' &&
            strcmp(enabled, "0") != 0;
    }
    if (g_stdout_mirror_enabled) {
        ignored = write(STDOUT_FILENO, buffer, strlen(buffer));
        (void)ignored;
    }
}

static void trim_line(char *line) {
    char *cursor = line;
    size_t length;

    while (*cursor == ' ' || *cursor == '\t') {
        cursor++;
    }
    if (cursor != line) {
        memmove(line, cursor, strlen(cursor) + 1);
    }

    length = strlen(line);
    while (length > 0 &&
            (line[length - 1] == '\n' || line[length - 1] == '\r' ||
             line[length - 1] == ' ' || line[length - 1] == '\t')) {
        line[length - 1] = '\0';
        length--;
    }
}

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

static int parse_size(const char *text, size_t *value_out, size_t max_value) {
    char *end = 0;
    unsigned long value;

    errno = 0;
    value = strtoul(text, &end, 0);
    if (errno != 0 || end == text || *end != '\0' || value > max_value) {
        return -1;
    }

    *value_out = (size_t)value;
    return 0;
}

static int parse_u32(const char *text, uint32_t *value_out) {
    char *end = 0;
    unsigned long value;

    errno = 0;
    value = strtoul(text, &end, 0);
    if (errno != 0 || end == text || *end != '\0' || value > UINT32_MAX) {
        return -1;
    }

    *value_out = (uint32_t)value;
    return 0;
}

static int parse_u64(const char *text, uint64_t *value_out) {
    char *end = 0;
    unsigned long long value;

    errno = 0;
    value = strtoull(text, &end, 0);
    if (errno != 0 || end == text || *end != '\0') {
        return -1;
    }

    *value_out = (uint64_t)value;
    return 0;
}

static int parse_offset(const char *text, off_t *value_out) {
    char *end = 0;
    unsigned long long value;

    errno = 0;
    value = strtoull(text, &end, 0);
    if (errno != 0 || end == text || *end != '\0') {
        return -1;
    }

    *value_out = (off_t)value;
    return 0;
}

static void bytes_to_hex(const unsigned char *bytes, size_t count, char *out, size_t out_size) {
    static const char hex[] = "0123456789abcdef";
    size_t i;

    if (out_size == 0) {
        return;
    }

    for (i = 0; i < count && i * 2 + 1 < out_size; i++) {
        out[i * 2] = hex[(bytes[i] >> 4) & 0xf];
        out[i * 2 + 1] = hex[bytes[i] & 0xf];
    }
    out[i * 2 < out_size ? i * 2 : out_size - 1] = '\0';
}

static int write_all(int fd, const void *data, size_t length) {
    const char *cursor = (const char *)data;

    while (length > 0) {
        ssize_t written = write(fd, cursor, length);
        if (written < 0) {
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

// @ref LLP 0138#workstream-b-make-privileged-stage0-execution-fail-safely -
// Destination-prefix allowlist enforced at the lowest-level write primitives
// (not per call site). Targets are resolved symlink-safe (realpath before the
// prefix check) so a substituted path or symlinked directory cannot escape the
// allowlist. Denials fail closed with a distinct kmsg event.
static const char *const g_stage0_write_allowlist[] = {
    "/tmp/",
    "/expose-metadata/",
    "/sys/",
    "/config/",
    "/proc/sys/",
    "/dev/block/",
};

// Resolve path to a canonical form. If the final component does not exist yet
// (common for freshly-created output files) resolve the parent directory and
// re-append the basename, so symlinked directories in the chain are still
// collapsed. Fail closed (-1) on any resolution error.
static int stage0_resolve_write_target(const char *path, char *resolved,
        size_t resolved_size) {
    char parent[PATH_MAX];
    char resolved_parent[PATH_MAX];
    const char *base;
    char *slash;
    int written;

    if (path == 0 || path[0] != '/') {
        errno = EINVAL;
        return -1;
    }
    if (realpath(path, resolved) != 0) {
        return 0;
    }
    if (strlen(path) >= sizeof(parent)) {
        errno = ENAMETOOLONG;
        return -1;
    }
    snprintf(parent, sizeof(parent), "%s", path);
    slash = strrchr(parent, '/');
    if (slash == 0) {
        errno = EINVAL;
        return -1;
    }
    base = slash + 1;
    if (base[0] == '\0') {
        errno = EINVAL;
        return -1;
    }
    if (slash == parent) {
        written = snprintf(resolved, resolved_size, "/%s", base);
    } else {
        *slash = '\0';
        if (realpath(parent, resolved_parent) == 0) {
            return -1;
        }
        written = snprintf(resolved, resolved_size, "%s/%s",
            resolved_parent, base);
    }
    if (written < 0 || (size_t)written >= resolved_size) {
        errno = ENAMETOOLONG;
        return -1;
    }
    return 0;
}

// @ref LLP 0138#workstream-b-make-privileged-stage0-execution-fail-safely -
// Fail-closed destination gate for every path-based write. Returns 1 only when
// the resolved (symlink-collapsed) target sits under an allowlisted prefix.
static int stage0_write_destination_allowed(const char *path) {
    char resolved[PATH_MAX];
    size_t i;

    if (stage0_resolve_write_target(path, resolved, sizeof(resolved)) != 0) {
        int saved_errno = errno;

        kmsgf("event=payload_write_denied reason=unresolvable path=%s errno=%d",
            path != 0 ? path : "(null)", saved_errno);
        errno = EPERM;
        return 0;
    }
    for (i = 0; i < sizeof(g_stage0_write_allowlist) /
            sizeof(g_stage0_write_allowlist[0]); i++) {
        size_t prefix_len = strlen(g_stage0_write_allowlist[i]);

        if (strncmp(resolved, g_stage0_write_allowlist[i], prefix_len) == 0) {
            return 1;
        }
    }
    kmsgf("event=payload_write_denied reason=not_allowlisted path=%s resolved=%s",
        path, resolved);
    errno = EPERM;
    return 0;
}

static int write_file(const char *path, const void *data, size_t length) {
    int fd;
    int result;

    // @ref LLP 0138#workstream-b-make-privileged-stage0-execution-fail-safely
    if (!stage0_write_destination_allowed(path)) {
        return -1;
    }

    fd = open(path, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0600);
    if (fd < 0) {
        return -1;
    }

    result = write_all(fd, data, length);
    if (close(fd) != 0 && result == 0) {
        result = -1;
    }
    return result;
}

static int fsync_parent_dir(const char *path) {
    char parent[PATH_MAX];
    char *slash;
    int fd;
    int result = 0;

    if (strlen(path) >= sizeof(parent)) {
        errno = ENAMETOOLONG;
        return -1;
    }
    snprintf(parent, sizeof(parent), "%s", path);
    slash = strrchr(parent, '/');
    if (slash == 0) {
        snprintf(parent, sizeof(parent), ".");
    } else if (slash == parent) {
        slash[1] = '\0';
    } else {
        *slash = '\0';
    }

    fd = open(parent, O_RDONLY | O_DIRECTORY | O_CLOEXEC);
    if (fd < 0) {
        return -1;
    }
    if (fsync(fd) != 0) {
        result = -1;
    }
    if (close(fd) != 0 && result == 0) {
        result = -1;
    }
    return result;
}

static int write_regular_file_atomic(const char *path, const char *data,
        size_t length, mode_t mode, uid_t uid, gid_t gid,
        const char *selinux_context) {
    char tmp_path[PATH_MAX];
    int fd;
    int result = -1;

    // @ref LLP 0138#workstream-b-make-privileged-stage0-execution-fail-safely
    if (!stage0_write_destination_allowed(path)) {
        return -1;
    }

    if (snprintf(tmp_path, sizeof(tmp_path), "%s.tmp", path) >=
            (int)sizeof(tmp_path)) {
        errno = ENAMETOOLONG;
        return -1;
    }

    fd = open(tmp_path, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, mode);
    if (fd < 0) {
        return -1;
    }
    if (fchmod(fd, mode) != 0) {
        goto out_close;
    }
    if (fchown(fd, uid, gid) != 0) {
        goto out_close;
    }
    if (selinux_context != 0 && selinux_context[0] != '\0' &&
            fsetxattr(fd, "security.selinux", selinux_context,
                strlen(selinux_context) + 1, 0) != 0) {
        goto out_close;
    }
    if (write_all(fd, data, length) != 0) {
        goto out_close;
    }
    if (fsync(fd) != 0) {
        goto out_close;
    }
    if (close(fd) != 0) {
        fd = -1;
        goto out_unlink;
    }
    fd = -1;
    if (rename(tmp_path, path) != 0) {
        goto out_unlink;
    }
    if (fsync_parent_dir(path) != 0) {
        return -1;
    }
    result = 0;

out_unlink:
    if (result != 0) {
        int saved_errno = errno;

        (void)unlink(tmp_path);
        errno = saved_errno;
    }
    return result;

out_close:
    {
        int saved_errno = errno;

        if (fd >= 0) {
            (void)close(fd);
        }
        errno = saved_errno;
        goto out_unlink;
    }
}

static int path_is_metadata_aconfig(const char *path) {
    static const char prefix[] = "/expose-metadata/aconfig/";

    return strncmp(path, prefix, sizeof(prefix) - 1) == 0;
}

static int path_is_metadata_d6_rootfs(const char *path) {
    static const char prefix[] = "/expose-metadata/d6/";

    return strncmp(path, prefix, sizeof(prefix) - 1) == 0;
}

// @ref LLP 0120#required - D6 shell marker writes under /expose-metadata/d6 must be fsync-backed persistence evidence, not volatile /tmp-style output.
static int write_payload_output_file(const char *path, const void *data,
        size_t length) {
    if (path_is_metadata_aconfig(path) || path_is_metadata_d6_rootfs(path)) {
        return write_regular_file_atomic(path, (const char *)data, length,
            0644, 1000, 1000, EXPOSE_KEYBOARD_DURABLE_MARKER_SELINUX_CONTEXT);
    }
    return write_file(path, data, length);
}

static int write_regular_file_truncate_existing(const char *path,
        const char *data, size_t length) {
    int fd;
    int saved_errno;

    // @ref LLP 0138#workstream-b-make-privileged-stage0-execution-fail-safely
    if (!stage0_write_destination_allowed(path)) {
        return -1;
    }

    fd = open(path, O_WRONLY | O_TRUNC | O_CLOEXEC);
    if (fd < 0) {
        return -1;
    }
    if (write_all(fd, data, length) != 0) {
        saved_errno = errno;
        (void)close(fd);
        errno = saved_errno;
        return -1;
    }
    if (close(fd) != 0) {
        return -1;
    }
    return 0;
}

static void append_summaryf(char *buffer, size_t buffer_size, size_t *offset,
        const char *format, ...) {
    va_list args;
    int written;

    if (*offset >= buffer_size) {
        return;
    }

    va_start(args, format);
    written = vsnprintf(buffer + *offset, buffer_size - *offset, format, args);
    va_end(args);
    if (written < 0) {
        return;
    }
    if ((size_t)written >= buffer_size - *offset) {
        *offset = buffer_size;
    } else {
        *offset += (size_t)written;
    }
}

static int text_buffer_init(struct text_buffer *buffer, size_t capacity) {
    buffer->data = calloc(1, capacity);
    buffer->length = 0;
    buffer->capacity = capacity;
    buffer->truncated = 0;
    return buffer->data == 0 ? -1 : 0;
}

static void text_buffer_free(struct text_buffer *buffer) {
    free(buffer->data);
    buffer->data = 0;
    buffer->length = 0;
    buffer->capacity = 0;
    buffer->truncated = 0;
}

static void text_buffer_appendf(struct text_buffer *buffer,
        const char *format, ...) {
    va_list args;
    size_t available;
    int written;

    if (buffer->data == 0 || buffer->capacity == 0 ||
            buffer->length >= buffer->capacity - 1) {
        buffer->truncated = 1;
        return;
    }

    available = buffer->capacity - buffer->length;
    va_start(args, format);
    written = vsnprintf(buffer->data + buffer->length, available, format,
        args);
    va_end(args);
    if (written < 0) {
        return;
    }
    if ((size_t)written >= available) {
        buffer->length = buffer->capacity - 1;
        buffer->data[buffer->length] = '\0';
        buffer->truncated = 1;
        return;
    }
    buffer->length += (size_t)written;
}

static int write_sysfs_value(const char *path, const char *value) {
    int fd;
    int result;

    // @ref LLP 0138#workstream-b-make-privileged-stage0-execution-fail-safely
    if (!stage0_write_destination_allowed(path)) {
        return -1;
    }

    fd = open(path, O_WRONLY | O_CLOEXEC);
    if (fd < 0) {
        return -1;
    }

    result = write_all(fd, value, strlen(value));
    if (close(fd) != 0 && result == 0) {
        result = -1;
    }
    return result;
}

static int write_sysfs_value_errno(const char *path, const char *value) {
    int fd;
    int result_errno = 0;

    // @ref LLP 0138#workstream-b-make-privileged-stage0-execution-fail-safely
    if (!stage0_write_destination_allowed(path)) {
        return errno != 0 ? errno : EPERM;
    }

    fd = open(path, O_WRONLY | O_CLOEXEC);
    if (fd < 0) {
        return errno != 0 ? errno : EIO;
    }

    if (write_all(fd, value, strlen(value)) != 0) {
        result_errno = errno != 0 ? errno : EIO;
    }
    if (close(fd) != 0 && result_errno == 0) {
        result_errno = errno != 0 ? errno : EIO;
    }
    return result_errno;
}

static int write_sysfs_line(const char *path, const char *value, int append) {
    int fd;
    int flags = O_WRONLY | O_CLOEXEC;
    int result;

    // @ref LLP 0138#workstream-b-make-privileged-stage0-execution-fail-safely
    if (!stage0_write_destination_allowed(path)) {
        return -1;
    }

    if (append) {
        flags |= O_APPEND;
    }
    fd = open(path, flags);
    if (fd < 0) {
        return -1;
    }

    result = write_all(fd, value, strlen(value));
    if (result == 0) {
        result = write_all(fd, "\n", 1);
    }
    if (close(fd) != 0 && result == 0) {
        result = -1;
    }
    return result;
}

static int read_trimmed_file(const char *path, char *buffer, size_t buffer_size) {
    int fd;
    ssize_t read_len;

    if (buffer_size == 0) {
        errno = EINVAL;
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
    while (read_len > 0 &&
            (buffer[read_len - 1] == '\n' || buffer[read_len - 1] == '\r' ||
             buffer[read_len - 1] == ' ' || buffer[read_len - 1] == '\t')) {
        buffer[read_len - 1] = '\0';
        read_len--;
    }
    return 0;
}

static int path_exists_quiet(const char *path) {
    struct stat st;

    return stat(path, &st) == 0;
}

// @ref LLP 0157#1-tappable-counter-with-haptic-feedback - hapticdrv registers
// the RichTap misc device, but this minimal initramfs has no device manager to
// materialize its /dev node. Keep that mutation bound to the one reviewed
// RT6010 interface instead of exposing a recipe-level arbitrary mknod.
static int cmd_create_rt6010_richtap_node(int line_number, char **argv) {
    static const char sysfs_path[] =
        "/sys/class/misc/aw86927_haptic/dev";
    static const char node_path[] = "/dev/aw86927_haptic";
    const char *label = argv[0];
    char dev_text[64];
    unsigned int major_number;
    unsigned int minor_number;
    char trailing;
    dev_t expected_dev;
    struct stat st;
    int saved_errno = 0;

    if (read_trimmed_file(sysfs_path, dev_text, sizeof(dev_text)) != 0 ||
            sscanf(dev_text, "%u:%u%c", &major_number, &minor_number,
                &trailing) != 2) {
        saved_errno = errno != 0 ? errno : EINVAL;
        goto failed;
    }
    expected_dev = makedev(major_number, minor_number);
    if (stat(node_path, &st) == 0) {
        if (!S_ISCHR(st.st_mode) || st.st_rdev != expected_dev) {
            saved_errno = EEXIST;
            goto failed;
        }
    } else if (errno != ENOENT) {
        saved_errno = errno;
        goto failed;
    } else if (mknod(node_path, S_IFCHR | 0600, expected_dev) != 0) {
        saved_errno = errno;
        goto failed;
    }
    if (stat(node_path, &st) != 0 || !S_ISCHR(st.st_mode) ||
            st.st_rdev != expected_dev) {
        saved_errno = errno != 0 ? errno : EIO;
        goto failed;
    }

    kmsgf("event=payload_rt6010_richtap_node line=%d label=%s sysfs=%s node=%s dev=%u:%u result=ok",
        line_number, label, sysfs_path, node_path, major_number, minor_number);
    payload_acm_markerf("event=payload_rt6010_richtap_node label=%s node=%s dev=%u:%u result=ok",
        label, node_path, major_number, minor_number);
    return 0;

failed:
    errno = saved_errno;
    kmsgf("event=payload_rt6010_richtap_node line=%d label=%s sysfs=%s node=%s result=failed errno=%d",
        line_number, label, sysfs_path, node_path, saved_errno);
    payload_acm_markerf("event=payload_rt6010_richtap_node label=%s node=%s result=failed errno=%d",
        label, node_path, saved_errno);
    return -1;
}

static int payload_acm_create_node(void) {
    char dev_text[64];
    unsigned int major;
    unsigned int minor;

    if (path_exists_quiet(EXPOSE_PAYLOAD_ACM_DEV)) {
        return 0;
    }
    if (read_trimmed_file(EXPOSE_PAYLOAD_ACM_SYSFS_DEV, dev_text,
                sizeof(dev_text)) != 0 ||
            sscanf(dev_text, "%u:%u", &major, &minor) != 2) {
        return -1;
    }
    if (mknod(EXPOSE_PAYLOAD_ACM_DEV, S_IFCHR | 0600,
                makedev(major, minor)) == 0 ||
            errno == EEXIST) {
        return 0;
    }
    return -1;
}

static int payload_hid_create_node(void) {
    char dev_text[64];
    unsigned int major;
    unsigned int minor;

    if (path_exists_quiet(EXPOSE_PAYLOAD_HID_DEV)) {
        return 0;
    }
    if (read_trimmed_file(EXPOSE_PAYLOAD_HID_SYSFS_DEV, dev_text,
                sizeof(dev_text)) != 0 ||
            sscanf(dev_text, "%u:%u", &major, &minor) != 2) {
        return -1;
    }
    if (mknod(EXPOSE_PAYLOAD_HID_DEV, S_IFCHR | 0600,
                makedev(major, minor)) == 0 ||
            errno == EEXIST) {
        return 0;
    }
    return -1;
}

static int payload_acm_inherited_fd(void) {
    const char *fd_text = getenv("EXPOSE_STAGE0_ACM_FD");
    char *end = 0;
    long fd;

    if (fd_text == 0 || *fd_text == '\0') {
        return -1;
    }

    errno = 0;
    fd = strtol(fd_text, &end, 10);
    if (errno != 0 || end == fd_text || *end != '\0' || fd < 0 || fd > 1024) {
        return -1;
    }

    if (fcntl((int)fd, F_GETFD) < 0) {
        return -1;
    }

    return (int)fd;
}

static int payload_acm_ensure(void) {
    int inherited_fd;

    if (payload_acm_fd >= 0) {
        return 0;
    }

    inherited_fd = payload_acm_inherited_fd();
    if (inherited_fd >= 0) {
        payload_acm_fd = inherited_fd;
        kmsgf("event=payload_acm_inherited fd=%d result=ok", payload_acm_fd);
        return 0;
    }

    (void)payload_acm_create_node();
    payload_acm_fd = open(EXPOSE_PAYLOAD_ACM_DEV,
        O_RDWR | O_NONBLOCK | O_NOCTTY | O_CLOEXEC);
    if (payload_acm_fd < 0) {
        payload_acm_fd = -2;
        return -1;
    }
    kmsgf("event=payload_acm_open path=%s result=ok fd=%d",
        EXPOSE_PAYLOAD_ACM_DEV, payload_acm_fd);
    return 0;
}

static void payload_acm_markerf(const char *format, ...) {
    char message[360];
    char line[416];
    va_list args;
    int line_len;

    if (payload_acm_ensure() != 0) {
        return;
    }

    va_start(args, format);
    if (vsnprintf(message, sizeof(message), format, args) < 0) {
        va_end(args);
        return;
    }
    va_end(args);
    message[sizeof(message) - 1] = '\0';

    line_len = snprintf(line, sizeof(line), "EXPOSE payload %s\n", message);
    if (line_len <= 0) {
        return;
    }
    if ((size_t)line_len >= sizeof(line)) {
        line[sizeof(line) - 2] = '\n';
        line[sizeof(line) - 1] = '\0';
        line_len = (int)strlen(line);
    }
    if (write_all(payload_acm_fd, line, (size_t)line_len) != 0) {
        int saved_errno = errno;

        (void)close(payload_acm_fd);
        payload_acm_fd = -2;
        kmsgf("event=payload_acm_write_failed errno=%d", saved_errno);
    }
}

static int payload_hid_ensure(void) {
    if (payload_hid_fd >= 0) {
        return 0;
    }

    (void)payload_hid_create_node();
    payload_hid_fd = open(EXPOSE_PAYLOAD_HID_DEV, O_RDWR | O_NONBLOCK | O_CLOEXEC);
    if (payload_hid_fd < 0) {
        payload_hid_fd = -2;
        return -1;
    }
    kmsgf("event=payload_hid_open path=%s result=ok fd=%d",
        EXPOSE_PAYLOAD_HID_DEV, payload_hid_fd);
    return 0;
}

static void payload_hid_markerf(const char *format, ...) {
    unsigned char report[64];
    char message[160];
    va_list args;
    size_t message_len;
    size_t copy_len;
    int attempt;
    ssize_t result = -1;
    int saved_errno = 0;

    if (payload_hid_ensure() != 0) {
        return;
    }

    va_start(args, format);
    if (vsnprintf(message, sizeof(message), format, args) < 0) {
        va_end(args);
        return;
    }
    va_end(args);
    message[sizeof(message) - 1] = '\0';

    memset(report, 0, sizeof(report));
    report[0] = 'E';
    report[1] = 'X';
    report[2] = 'P';
    report[3] = 'O';
    report[4] = payload_hid_seq++;
    report[5] = 0x90;
    message_len = strlen(message);
    copy_len = message_len;
    if (copy_len > sizeof(report) - 7) {
        copy_len = sizeof(report) - 7;
    }
    memcpy(report + 6, message, copy_len);

    for (attempt = 1; attempt <= 8; attempt++) {
        result = write(payload_hid_fd, report, sizeof(report));
        saved_errno = result < 0 ? errno : 0;
        if (result == (ssize_t)sizeof(report)) {
            return;
        }
        if (result < 0 &&
                (saved_errno == EAGAIN || saved_errno == EWOULDBLOCK ||
                 saved_errno == EINTR || saved_errno == ENOTCONN)) {
            usleep(25000);
            continue;
        }
        break;
    }

    kmsgf("event=payload_hid_write_failed errno=%d result=%zd message=%s",
        saved_errno, result, message);
    (void)close(payload_hid_fd);
    payload_hid_fd = -2;
}

static void sanitize_token(char *buffer) {
    size_t i;

    for (i = 0; buffer[i] != '\0'; i++) {
        unsigned char value = (unsigned char)buffer[i];

        if (!((value >= 'a' && value <= 'z') ||
                    (value >= 'A' && value <= 'Z') ||
                    (value >= '0' && value <= '9') ||
                    value == '_' || value == '-' || value == '.')) {
            buffer[i] = '_';
        }
    }
}

static int compare_string_ptrs(const void *left, const void *right) {
    const char *const *left_string = (const char *const *)left;
    const char *const *right_string = (const char *const *)right;

    return strcmp(*left_string, *right_string);
}

static int cmd_log(int line_number, char *message) {
    trim_line(message);
    kmsgf("event=payload_log line=%d message=%s", line_number, message);
    return 0;
}

static int cmd_read_file(int line_number, char **argv) {
    const char *label = argv[0];
    const char *path = argv[1];
    const char *out_path = argv[3];
    unsigned char buffer[MAX_IO_BYTES];
    char text[MAX_IO_BYTES + 1];
    size_t max_bytes;
    ssize_t read_len;
    int fd;

    if (parse_size(argv[2], &max_bytes, MAX_IO_BYTES) != 0 || max_bytes == 0) {
        kmsgf("event=payload_arg_failed line=%d command=read-file arg=max_bytes value=%s",
            line_number, argv[2]);
        return -1;
    }

    fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        kmsgf("event=payload_read_file_failed line=%d label=%s path=%s errno=%d",
            line_number, label, path, errno);
        return -1;
    }

    read_len = read(fd, buffer, max_bytes);
    (void)close(fd);
    if (read_len < 0) {
        kmsgf("event=payload_read_file_failed line=%d label=%s path=%s errno=%d",
            line_number, label, path, errno);
        return -1;
    }

    if (write_payload_output_file(out_path, buffer, (size_t)read_len) != 0) {
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, errno);
        return -1;
    }

    memcpy(text, buffer, (size_t)read_len);
    sanitize_text(text, read_len);
    kmsgf("event=payload_read_file line=%d label=%s path=%s bytes=%zd out=%s data=%s",
        line_number, label, path, read_len, out_path, text);
    payload_acm_markerf("event=payload_read_file label=%s bytes=%zd data=%.140s",
        label, read_len, text);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_read_file label=%s bytes=%zd data=%.140s",
        label, read_len, text);
#endif
    return 0;
}

// @ref LLP 0120#d3-display-up-per-lane - preserve bounded SDE debugfs text through pmsg/HID chunks.
static int read_file_chunks_emit(int line_number, const char *label,
        const char *path, size_t max_bytes, size_t chunk_bytes,
        const char *out_path) {
    unsigned char buffer[MAX_IO_BYTES];
    char text[MAX_IO_BYTES + 1];
    ssize_t read_len;
    size_t offset;
    size_t index = 0;
    int fd;

    if (max_bytes == 0 || max_bytes > MAX_IO_BYTES ||
            chunk_bytes == 0 || chunk_bytes > 120) {
        kmsgf("event=payload_arg_failed line=%d command=read-file-chunks",
            line_number);
        payload_acm_markerf("event=payload_read_file_chunks_failed label=%s step=args",
            label);
        payload_hid_markerf("chunks_fail label=%s step=args", label);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_read_file_chunks_failed label=%s step=args",
            label);
#endif
        return -1;
    }

    fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        int saved_errno = errno;

        kmsgf("event=payload_read_file_chunks_failed line=%d label=%s path=%s errno=%d",
            line_number, label, path, saved_errno);
        payload_acm_markerf("event=payload_read_file_chunks_failed label=%s step=open errno=%d path=%s",
            label, saved_errno, path);
        payload_hid_markerf("chunks_fail label=%s step=open errno=%d",
            label, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_read_file_chunks_failed label=%s step=open errno=%d",
            label, saved_errno);
#endif
        return -1;
    }

    read_len = read(fd, buffer, max_bytes);
    (void)close(fd);
    if (read_len < 0) {
        int saved_errno = errno;

        kmsgf("event=payload_read_file_chunks_failed line=%d label=%s path=%s errno=%d",
            line_number, label, path, saved_errno);
        payload_acm_markerf("event=payload_read_file_chunks_failed label=%s step=read errno=%d path=%s",
            label, saved_errno, path);
        payload_hid_markerf("chunks_fail label=%s step=read errno=%d",
            label, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_read_file_chunks_failed label=%s step=read errno=%d",
            label, saved_errno);
#endif
        return -1;
    }

    if (write_payload_output_file(out_path, buffer, (size_t)read_len) != 0) {
        int saved_errno = errno;

        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, saved_errno);
        payload_acm_markerf("event=payload_read_file_chunks_failed label=%s step=write errno=%d out=%s",
            label, saved_errno, out_path);
        payload_hid_markerf("chunks_fail label=%s step=write errno=%d",
            label, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_read_file_chunks_failed label=%s step=write errno=%d",
            label, saved_errno);
#endif
        return -1;
    }

    memcpy(text, buffer, (size_t)read_len);
    sanitize_text(text, read_len);
    if (chunk_bytes > 120) {
        chunk_bytes = 120;
    }

    kmsgf("event=payload_read_file_chunks line=%d label=%s path=%s bytes=%zd chunk=%zu out=%s",
        line_number, label, path, read_len, chunk_bytes, out_path);
    payload_acm_markerf("event=payload_read_file_chunks label=%s bytes=%zd chunk=%zu",
        label, read_len, chunk_bytes);
    payload_hid_markerf("chunks l=%s b=%zd c=%zu",
        label, read_len, chunk_bytes);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_read_file_chunks label=%s bytes=%zd chunk=%zu",
        label, read_len, chunk_bytes);
#endif

    for (offset = 0; offset < (size_t)read_len; offset += chunk_bytes) {
        char chunk[121];
        size_t remaining = (size_t)read_len - offset;
        size_t take = remaining < chunk_bytes ? remaining : chunk_bytes;

        memcpy(chunk, text + offset, take);
        chunk[take] = '\0';
        kmsgf("event=payload_read_file_chunk line=%d label=%s index=%zu offset=%zu bytes=%zu data=%s",
            line_number, label, index, offset, take, chunk);
        payload_acm_markerf("event=payload_read_file_chunk label=%s idx=%zu off=%zu data=%s",
            label, index, offset, chunk);
        payload_hid_markerf("chunk l=%s i=%zu d=%s",
            label, index, chunk);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_read_file_chunk label=%s idx=%zu off=%zu data=%s",
            label, index, offset, chunk);
#endif
        index++;
    }
    return 0;
}

static int cmd_read_file_chunks(int line_number, char **argv) {
    const char *label = argv[0];
    const char *path = argv[1];
    const char *out_path = argv[4];
    size_t max_bytes;
    size_t chunk_bytes;

    if (parse_size(argv[2], &max_bytes, MAX_IO_BYTES) != 0 ||
            parse_size(argv[3], &chunk_bytes, 120) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=read-file-chunks",
            line_number);
        return -1;
    }

    return read_file_chunks_emit(line_number, label, path, max_bytes,
        chunk_bytes, out_path);
}

static int cmd_read_file_chunks_optional(int line_number, char **argv) {
    const char *label = argv[0];
    const char *path = argv[1];
    const char *out_path = argv[4];
    size_t max_bytes;
    size_t chunk_bytes;

    if (parse_size(argv[2], &max_bytes, MAX_IO_BYTES) != 0 ||
            parse_size(argv[3], &chunk_bytes, 120) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=read-file-chunks-optional",
            line_number);
        return -1;
    }
    if (!path_exists_quiet(path)) {
        kmsgf("event=payload_read_file_chunks_optional_missing line=%d label=%s path=%s out=%s",
            line_number, label, path, out_path);
        payload_acm_markerf("event=payload_read_file_chunks_optional_missing label=%s path=%s",
            label, path);
        payload_hid_markerf("chunks_missing label=%s", label);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_read_file_chunks_optional_missing label=%s",
            label);
#endif
        return 0;
    }
    return read_file_chunks_emit(line_number, label, path, max_bytes,
        chunk_bytes, out_path);
}

static void read_timeout_signal_handler(int signo) {
    (void)signo;
    g_read_timeout_fired = 1;
}

static void clear_read_timeout_timer(void) {
    struct itimerval timer;

    memset(&timer, 0, sizeof(timer));
    (void)setitimer(ITIMER_REAL, &timer, 0);
}

// @ref LLP 0120#d3-display-up-per-lane - event sysfs reads may block without retire/vsync.
static int read_file_chunks_timeout_optional_emit(int line_number,
        const char *label, const char *path, size_t max_bytes,
        size_t chunk_bytes, size_t timeout_ms, const char *out_path) {
    unsigned char buffer[MAX_IO_BYTES];
    char text[MAX_IO_BYTES + 1];
    struct sigaction action;
    struct sigaction old_action;
    struct itimerval timer;
    ssize_t read_len = -1;
    size_t offset;
    size_t index = 0;
    int fd = -1;
    int saved_errno = 0;

    if (max_bytes == 0 || max_bytes > MAX_IO_BYTES ||
            chunk_bytes == 0 || chunk_bytes > 120 ||
            timeout_ms == 0 || timeout_ms > 60000) {
        kmsgf("event=payload_arg_failed line=%d command=read-file-chunks-timeout-optional",
            line_number);
        payload_acm_markerf("event=payload_read_file_chunks_timeout_failed label=%s step=args",
            label);
        payload_hid_markerf("chunks_timeout_fail label=%s step=args", label);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_read_file_chunks_timeout_failed label=%s step=args",
            label);
#endif
        return -1;
    }

    memset(&action, 0, sizeof(action));
    action.sa_handler = read_timeout_signal_handler;
    sigemptyset(&action.sa_mask);
    if (sigaction(SIGALRM, &action, &old_action) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_read_file_chunks_timeout_failed line=%d label=%s step=sigaction errno=%d",
            line_number, label, saved_errno);
        payload_acm_markerf("event=payload_read_file_chunks_timeout_failed label=%s step=sigaction errno=%d",
            label, saved_errno);
        payload_hid_markerf("chunks_timeout_fail label=%s step=sigaction errno=%d",
            label, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_read_file_chunks_timeout_failed label=%s step=sigaction errno=%d",
            label, saved_errno);
#endif
        return -1;
    }

    g_read_timeout_fired = 0;
    memset(&timer, 0, sizeof(timer));
    timer.it_value.tv_sec = (time_t)(timeout_ms / 1000);
    timer.it_value.tv_usec = (suseconds_t)((timeout_ms % 1000) * 1000);
    if (setitimer(ITIMER_REAL, &timer, 0) != 0) {
        saved_errno = errno;
        (void)sigaction(SIGALRM, &old_action, 0);
        kmsgf("event=payload_read_file_chunks_timeout_failed line=%d label=%s step=setitimer errno=%d",
            line_number, label, saved_errno);
        payload_acm_markerf("event=payload_read_file_chunks_timeout_failed label=%s step=setitimer errno=%d",
            label, saved_errno);
        payload_hid_markerf("chunks_timeout_fail label=%s step=setitimer errno=%d",
            label, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_read_file_chunks_timeout_failed label=%s step=setitimer errno=%d",
            label, saved_errno);
#endif
        return -1;
    }

    fd = open(path, O_RDONLY | O_NONBLOCK | O_CLOEXEC);
    if (fd >= 0) {
        read_len = read(fd, buffer, max_bytes);
        if (read_len < 0) {
            saved_errno = errno;
        }
    } else {
        saved_errno = errno;
    }

    if (fd >= 0) {
        (void)close(fd);
    }
    clear_read_timeout_timer();
    (void)sigaction(SIGALRM, &old_action, 0);

    if (fd < 0 || read_len < 0) {
        const char *step = fd < 0 ? "open" :
            (g_read_timeout_fired ? "timeout" : "read");

        (void)write_payload_output_file(out_path, "", 0);
        kmsgf("event=payload_read_file_chunks_timeout_result line=%d label=%s path=%s step=%s errno=%d out=%s",
            line_number, label, path, step, saved_errno, out_path);
        payload_acm_markerf("event=payload_read_file_chunks_timeout_result label=%s step=%s errno=%d path=%s",
            label, step, saved_errno, path);
        payload_hid_markerf("chunks_timeout l=%s step=%s errno=%d",
            label, step, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_read_file_chunks_timeout_result label=%s step=%s errno=%d",
            label, step, saved_errno);
#endif
        return 0;
    }

    if (write_payload_output_file(out_path, buffer, (size_t)read_len) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, saved_errno);
        payload_acm_markerf("event=payload_read_file_chunks_timeout_failed label=%s step=write errno=%d out=%s",
            label, saved_errno, out_path);
        payload_hid_markerf("chunks_timeout_fail label=%s step=write errno=%d",
            label, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_read_file_chunks_timeout_failed label=%s step=write errno=%d",
            label, saved_errno);
#endif
        return -1;
    }

    memcpy(text, buffer, (size_t)read_len);
    sanitize_text(text, read_len);

    kmsgf("event=payload_read_file_chunks_timeout line=%d label=%s path=%s bytes=%zd chunk=%zu timeout_ms=%zu out=%s",
        line_number, label, path, read_len, chunk_bytes, timeout_ms, out_path);
    payload_acm_markerf("event=payload_read_file_chunks_timeout label=%s bytes=%zd chunk=%zu timeout_ms=%zu",
        label, read_len, chunk_bytes, timeout_ms);
    payload_hid_markerf("chunks_to l=%s b=%zd c=%zu",
        label, read_len, chunk_bytes);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_read_file_chunks_timeout label=%s bytes=%zd chunk=%zu timeout_ms=%zu",
        label, read_len, chunk_bytes, timeout_ms);
#endif

    for (offset = 0; offset < (size_t)read_len; offset += chunk_bytes) {
        char chunk[121];
        size_t remaining = (size_t)read_len - offset;
        size_t take = remaining < chunk_bytes ? remaining : chunk_bytes;

        memcpy(chunk, text + offset, take);
        chunk[take] = '\0';
        kmsgf("event=payload_read_file_chunk_timeout line=%d label=%s index=%zu offset=%zu bytes=%zu data=%s",
            line_number, label, index, offset, take, chunk);
        payload_acm_markerf("event=payload_read_file_chunk_timeout label=%s idx=%zu off=%zu data=%s",
            label, index, offset, chunk);
        payload_hid_markerf("chunk_to l=%s i=%zu d=%s",
            label, index, chunk);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_read_file_chunk_timeout label=%s idx=%zu off=%zu data=%s",
            label, index, offset, chunk);
#endif
        index++;
    }
    return 0;
}

static int cmd_read_file_chunks_timeout_optional(int line_number, char **argv) {
    const char *label = argv[0];
    const char *path = argv[1];
    const char *out_path = argv[5];
    size_t max_bytes;
    size_t chunk_bytes;
    size_t timeout_ms;

    if (parse_size(argv[2], &max_bytes, MAX_IO_BYTES) != 0 ||
            parse_size(argv[3], &chunk_bytes, 120) != 0 ||
            parse_size(argv[4], &timeout_ms, 60000) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=read-file-chunks-timeout-optional",
            line_number);
        return -1;
    }
    if (!path_exists_quiet(path)) {
        kmsgf("event=payload_read_file_chunks_timeout_optional_missing line=%d label=%s path=%s out=%s",
            line_number, label, path, out_path);
        payload_acm_markerf("event=payload_read_file_chunks_timeout_optional_missing label=%s path=%s",
            label, path);
        payload_hid_markerf("chunks_to_missing label=%s", label);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_read_file_chunks_timeout_optional_missing label=%s",
            label);
#endif
        return 0;
    }
    return read_file_chunks_timeout_optional_emit(line_number, label, path,
        max_bytes, chunk_bytes, timeout_ms, out_path);
}

static int bytes_contain_string_ci(const unsigned char *haystack,
        ssize_t haystack_len, const char *needle, size_t needle_len);
static int ascii_lower(int value);

static void emit_file_grep_hit(const char *label, const char *line,
        size_t hit_index, char *output, size_t *output_len, int *truncated) {
    if (*output_len < MAX_IO_BYTES) {
        int written = snprintf(output + *output_len,
            (MAX_IO_BYTES + 1) - *output_len, "%s\n", line);

        if (written < 0) {
            *truncated = 1;
        } else if ((size_t)written >= (MAX_IO_BYTES + 1) - *output_len) {
            *output_len = MAX_IO_BYTES;
            output[MAX_IO_BYTES] = '\0';
            *truncated = 1;
        } else {
            *output_len += (size_t)written;
        }
    } else {
        *truncated = 1;
    }

    payload_acm_markerf("event=payload_file_grep_hit label=%s idx=%zu data=%.180s",
        label, hit_index, line);
    payload_hid_markerf("fgrep_hit l=%s i=%zu d=%.38s",
        label, hit_index, line);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_file_grep_hit label=%s idx=%zu data=%.120s",
        label, hit_index, line);
#endif
}

// @ref LLP 0120#d3-display-up-per-lane - tracefs buffers can exceed ACM-safe chunk reads; grep the file in place and emit bounded hits.
static int cmd_file_grep(int line_number, char **argv, int optional) {
    const char *label = argv[0];
    const char *path = argv[1];
    const char *needle = argv[2];
    const char *out_path = argv[5];
    unsigned char buffer[1024];
    char line[2048];
    char output[MAX_IO_BYTES + 1];
    size_t max_bytes;
    size_t max_hits;
    size_t scanned = 0;
    size_t hits = 0;
    size_t lines = 0;
    size_t line_len = 0;
    size_t output_len = 0;
    int line_truncated = 0;
    int truncated = 0;
    int fd;

    if (parse_size(argv[3], &max_bytes, 131072) != 0 ||
            parse_size(argv[4], &max_hits, MAX_FIND_HITS) != 0 ||
            max_bytes == 0 || max_hits == 0 || needle[0] == '\0') {
        kmsgf("event=payload_arg_failed line=%d command=file-grep", line_number);
        return optional ? 0 : -1;
    }

    fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        int saved_errno = errno;

        kmsgf("event=payload_file_grep_failed line=%d label=%s path=%s errno=%d",
            line_number, label, path, saved_errno);
        payload_acm_markerf("event=payload_file_grep_failed label=%s errno=%d path=%s",
            label, saved_errno, path);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_file_grep_failed label=%s errno=%d",
            label, saved_errno);
#endif
        return optional ? 0 : -1;
    }

    output[0] = '\0';
    while (scanned < max_bytes && hits < max_hits) {
        size_t remaining = max_bytes - scanned;
        size_t to_read = remaining < sizeof(buffer) ? remaining : sizeof(buffer);
        ssize_t read_len = read(fd, buffer, to_read);
        size_t i;

        if (read_len < 0) {
            int saved_errno = errno;

            kmsgf("event=payload_file_grep_read_failed line=%d label=%s path=%s errno=%d scanned=%zu hits=%zu",
                line_number, label, path, saved_errno, scanned, hits);
            break;
        }
        if (read_len == 0) {
            break;
        }
        scanned += (size_t)read_len;

        for (i = 0; i < (size_t)read_len && hits < max_hits; i++) {
            unsigned char ch = buffer[i];

            if (ch == '\n') {
                line[line_len] = '\0';
                lines++;
                if (bytes_contain_string_ci((const unsigned char *)line,
                            line_len, needle, strlen(needle))) {
                    sanitize_text(line, (ssize_t)line_len);
                    if (line_truncated) {
                        truncated = 1;
                    }
                    emit_file_grep_hit(label, line, hits, output,
                        &output_len, &truncated);
                    hits++;
                }
                line_len = 0;
                line_truncated = 0;
                continue;
            }

            if (line_len + 1 < sizeof(line)) {
                line[line_len++] = (char)ch;
            } else {
                line_truncated = 1;
            }
        }
    }
    (void)close(fd);

    if (line_len > 0 && hits < max_hits) {
        line[line_len] = '\0';
        lines++;
        if (bytes_contain_string_ci((const unsigned char *)line, line_len,
                    needle, strlen(needle))) {
            sanitize_text(line, (ssize_t)line_len);
            if (line_truncated) {
                truncated = 1;
            }
            emit_file_grep_hit(label, line, hits, output, &output_len,
                &truncated);
            hits++;
        }
    }

    if (output_len == 0) {
        output_len = (size_t)snprintf(output, sizeof(output),
            "hits=0 needle=%s scanned=%zu lines=%zu\n", needle, scanned, lines);
        if (output_len >= sizeof(output)) {
            output_len = sizeof(output) - 1;
            truncated = 1;
        }
    }
    if (write_payload_output_file(out_path, output, output_len) != 0) {
        int saved_errno = errno;

        kmsgf("event=payload_file_grep_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, saved_errno);
        payload_acm_markerf("event=payload_file_grep_failed label=%s step=write errno=%d",
            label, saved_errno);
        return optional ? 0 : -1;
    }

    kmsgf("event=payload_file_grep line=%d label=%s path=%s needle=%s scanned=%zu lines=%zu hits=%zu max_hits=%zu truncated=%d out=%s",
        line_number, label, path, needle, scanned, lines, hits, max_hits,
        truncated, out_path);
    payload_acm_markerf("event=payload_file_grep label=%s needle=%s scanned=%zu lines=%zu hits=%zu truncated=%d",
        label, needle, scanned, lines, hits, truncated);
    payload_hid_markerf("fgrep l=%s h=%zu s=%zu t=%d",
        label, hits, scanned, truncated);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_file_grep label=%s needle=%s scanned=%zu lines=%zu hits=%zu truncated=%d",
        label, needle, scanned, lines, hits, truncated);
#endif
    return 0;
}

static int buffer_match_string_ci(const unsigned char *haystack,
        size_t offset, const char *needle, size_t needle_len) {
    size_t j;

    for (j = 0; j < needle_len; j++) {
        if (ascii_lower(haystack[offset + j]) !=
                ascii_lower((unsigned char)needle[j])) {
            return 0;
        }
    }
    return 1;
}

// @ref LLP 0120#d3-display-up-per-lane - vendor SDM binaries are too large for file-grep; scan in place and emit only string-hit offsets.
static int cmd_scan_file_string(int line_number, char **argv, int optional) {
    const char *label = argv[0];
    const char *path = argv[1];
    const char *needle = argv[2];
    const char *out_path = argv[5];
    enum { CHUNK_BYTES = 8192, MAX_NEEDLE_BYTES = 240 };
    unsigned char window[CHUNK_BYTES + MAX_NEEDLE_BYTES];
    char output[MAX_IO_BYTES + 1];
    size_t max_bytes;
    size_t max_hits;
    size_t needle_len = strlen(needle);
    size_t scanned = 0;
    size_t overlap = 0;
    size_t hits = 0;
    size_t output_len = 0;
    int truncated = 0;
    int fd;

    if (parse_size(argv[3], &max_bytes, 134217728) != 0 ||
            parse_size(argv[4], &max_hits, MAX_FIND_HITS) != 0 ||
            max_bytes == 0 || max_hits == 0 || needle_len == 0 ||
            needle_len > MAX_NEEDLE_BYTES) {
        kmsgf("event=payload_arg_failed line=%d command=scan-file-string",
            line_number);
        return optional ? 0 : -1;
    }

    fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        int saved_errno = errno;

        kmsgf("event=payload_scan_file_string_failed line=%d label=%s path=%s errno=%d",
            line_number, label, path, saved_errno);
        payload_acm_markerf("event=payload_scan_file_string_failed label=%s errno=%d path=%s",
            label, saved_errno, path);
        payload_hid_markerf("scan_fail l=%s errno=%d", label, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_scan_file_string_failed label=%s errno=%d",
            label, saved_errno);
#endif
        return optional ? 0 : -1;
    }

    append_summaryf(output, sizeof(output), &output_len,
        "needle=%s path=%s\n", needle, path);
    while (scanned < max_bytes && hits < max_hits) {
        size_t remaining = max_bytes - scanned;
        size_t to_read = remaining < CHUNK_BYTES ? remaining : CHUNK_BYTES;
        size_t read_base = scanned;
        ssize_t read_len = read(fd, window + overlap, to_read);
        size_t window_len;
        size_t base_offset;
        size_t i;

        if (read_len < 0) {
            int saved_errno = errno;

            kmsgf("event=payload_scan_file_string_read_failed line=%d label=%s path=%s errno=%d scanned=%zu hits=%zu",
                line_number, label, path, saved_errno, scanned, hits);
            payload_acm_markerf("event=payload_scan_file_string_failed label=%s step=read errno=%d scanned=%zu hits=%zu",
                label, saved_errno, scanned, hits);
            break;
        }
        if (read_len == 0) {
            break;
        }

        window_len = overlap + (size_t)read_len;
        base_offset = read_base - overlap;
        scanned += (size_t)read_len;
        if (window_len >= needle_len) {
            for (i = 0; i + needle_len <= window_len && hits < max_hits; i++) {
                size_t hit_offset = base_offset + i;

                if (hit_offset + needle_len <= read_base) {
                    continue;
                }
                if (!buffer_match_string_ci(window, i, needle, needle_len)) {
                    continue;
                }

                kmsgf("event=payload_scan_file_string_hit line=%d label=%s path=%s needle=%s idx=%zu offset=%zu",
                    line_number, label, path, needle, hits, hit_offset);
                payload_acm_markerf("event=payload_scan_file_string_hit label=%s needle=%s idx=%zu offset=%zu",
                    label, needle, hits, hit_offset);
                payload_hid_markerf("scan_hit l=%s i=%zu off=%zu",
                    label, hits, hit_offset);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=payload_scan_file_string_hit label=%s needle=%s idx=%zu offset=%zu",
                    label, needle, hits, hit_offset);
#endif
                append_summaryf(output, sizeof(output), &output_len,
                    "hit idx=%zu offset=%zu\n", hits, hit_offset);
                if (output_len >= MAX_IO_BYTES) {
                    truncated = 1;
                }
                hits++;
            }
        }

        overlap = needle_len > 1 ? needle_len - 1 : 0;
        if (overlap > window_len) {
            overlap = window_len;
        }
        if (overlap > 0) {
            memmove(window, window + window_len - overlap, overlap);
        }
    }
    (void)close(fd);

    append_summaryf(output, sizeof(output), &output_len,
        "hits=%zu scanned=%zu max_hits=%zu truncated=%d\n",
        hits, scanned, max_hits, truncated);
    if (output_len > MAX_IO_BYTES) {
        output[MAX_IO_BYTES] = '\0';
        output_len = MAX_IO_BYTES;
        truncated = 1;
    }

    if (write_payload_output_file(out_path, output, output_len) != 0) {
        int saved_errno = errno;

        kmsgf("event=payload_scan_file_string_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, saved_errno);
        payload_acm_markerf("event=payload_scan_file_string_failed label=%s step=write errno=%d",
            label, saved_errno);
        return optional ? 0 : -1;
    }

    kmsgf("event=payload_scan_file_string line=%d label=%s path=%s needle=%s scanned=%zu hits=%zu max_hits=%zu truncated=%d out=%s",
        line_number, label, path, needle, scanned, hits, max_hits, truncated,
        out_path);
    payload_acm_markerf("event=payload_scan_file_string label=%s needle=%s scanned=%zu hits=%zu truncated=%d",
        label, needle, scanned, hits, truncated);
    payload_hid_markerf("scan l=%s h=%zu s=%zu t=%d",
        label, hits, scanned, truncated);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_scan_file_string label=%s needle=%s scanned=%zu hits=%zu truncated=%d",
        label, needle, scanned, hits, truncated);
#endif
    return 0;
}

// @ref LLP 0120#d3-display-up-per-lane - DT panel selectors are binary u32/string properties, so preserve raw hex over ACM.
static int read_file_hex_emit(int line_number, const char *label,
        const char *path, size_t max_bytes, size_t chunk_bytes,
        const char *out_path) {
    unsigned char buffer[MAX_IO_BYTES];
    char hex[MAX_IO_BYTES * 2 + 2];
    char chunk_hex[97];
    char first16[33];
    ssize_t read_len;
    size_t offset;
    size_t index = 0;
    int fd;

    if (max_bytes == 0 || max_bytes > MAX_IO_BYTES ||
            chunk_bytes == 0 || chunk_bytes > 48) {
        kmsgf("event=payload_arg_failed line=%d command=read-file-hex",
            line_number);
        payload_acm_markerf("event=payload_read_file_hex_failed label=%s step=args",
            label);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_read_file_hex_failed label=%s step=args",
            label);
#endif
        return -1;
    }

    fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        int saved_errno = errno;

        kmsgf("event=payload_read_file_hex_failed line=%d label=%s path=%s errno=%d",
            line_number, label, path, saved_errno);
        payload_acm_markerf("event=payload_read_file_hex_failed label=%s step=open errno=%d path=%s",
            label, saved_errno, path);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_read_file_hex_failed label=%s step=open errno=%d",
            label, saved_errno);
#endif
        return -1;
    }

    read_len = read(fd, buffer, max_bytes);
    (void)close(fd);
    if (read_len < 0) {
        int saved_errno = errno;

        kmsgf("event=payload_read_file_hex_failed line=%d label=%s path=%s errno=%d",
            line_number, label, path, saved_errno);
        payload_acm_markerf("event=payload_read_file_hex_failed label=%s step=read errno=%d path=%s",
            label, saved_errno, path);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_read_file_hex_failed label=%s step=read errno=%d",
            label, saved_errno);
#endif
        return -1;
    }

    bytes_to_hex(buffer, (size_t)read_len, hex, sizeof(hex));
    strncat(hex, "\n", sizeof(hex) - strlen(hex) - 1);
    if (write_payload_output_file(out_path, hex, strlen(hex)) != 0) {
        int saved_errno = errno;

        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, saved_errno);
        payload_acm_markerf("event=payload_read_file_hex_failed label=%s step=write errno=%d out=%s",
            label, saved_errno, out_path);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_read_file_hex_failed label=%s step=write errno=%d",
            label, saved_errno);
#endif
        return -1;
    }

    bytes_to_hex(buffer, read_len < 16 ? (size_t)read_len : 16, first16,
        sizeof(first16));
    kmsgf("event=payload_read_file_hex line=%d label=%s path=%s bytes=%zd chunk=%zu out=%s first16=%s",
        line_number, label, path, read_len, chunk_bytes, out_path, first16);
    payload_acm_markerf("event=payload_read_file_hex label=%s bytes=%zd chunk=%zu first16=%s",
        label, read_len, chunk_bytes, first16);
    payload_hid_markerf("hex l=%s b=%zd c=%zu",
        label, read_len, chunk_bytes);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_read_file_hex label=%s bytes=%zd chunk=%zu first16=%s",
        label, read_len, chunk_bytes, first16);
#endif

    for (offset = 0; offset < (size_t)read_len; offset += chunk_bytes) {
        size_t remaining = (size_t)read_len - offset;
        size_t take = remaining < chunk_bytes ? remaining : chunk_bytes;

        bytes_to_hex(buffer + offset, take, chunk_hex, sizeof(chunk_hex));
        kmsgf("event=payload_read_file_hex_chunk line=%d label=%s index=%zu offset=%zu bytes=%zu hex=%s",
            line_number, label, index, offset, take, chunk_hex);
        payload_acm_markerf("event=payload_read_file_hex_chunk label=%s idx=%zu off=%zu hex=%s",
            label, index, offset, chunk_hex);
        payload_hid_markerf("hexch l=%s i=%zu d=%.32s",
            label, index, chunk_hex);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_read_file_hex_chunk label=%s idx=%zu off=%zu hex=%s",
            label, index, offset, chunk_hex);
#endif
        index++;
    }
    return 0;
}

static int cmd_read_file_hex(int line_number, char **argv) {
    const char *label = argv[0];
    const char *path = argv[1];
    const char *out_path = argv[4];
    size_t max_bytes;
    size_t chunk_bytes;

    if (parse_size(argv[2], &max_bytes, MAX_IO_BYTES) != 0 ||
            parse_size(argv[3], &chunk_bytes, 48) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=read-file-hex",
            line_number);
        return -1;
    }

    return read_file_hex_emit(line_number, label, path, max_bytes,
        chunk_bytes, out_path);
}

static int cmd_read_file_hex_optional(int line_number, char **argv) {
    const char *label = argv[0];
    const char *path = argv[1];
    const char *out_path = argv[4];
    size_t max_bytes;
    size_t chunk_bytes;

    if (parse_size(argv[2], &max_bytes, MAX_IO_BYTES) != 0 ||
            parse_size(argv[3], &chunk_bytes, 48) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=read-file-hex-optional",
            line_number);
        return -1;
    }
    if (!path_exists_quiet(path)) {
        kmsgf("event=payload_read_file_hex_optional_missing line=%d label=%s path=%s out=%s",
            line_number, label, path, out_path);
        payload_acm_markerf("event=payload_read_file_hex_optional_missing label=%s path=%s",
            label, path);
        payload_hid_markerf("hex_missing l=%s", label);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_read_file_hex_optional_missing label=%s",
            label);
#endif
        return 0;
    }
    return read_file_hex_emit(line_number, label, path, max_bytes,
        chunk_bytes, out_path);
}

static int cmd_sleep_seconds(int line_number, char **argv) {
    size_t seconds;

    if (parse_size(argv[0], &seconds, 300) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=sleep", line_number);
        return -1;
    }

    kmsgf("event=payload_sleep_begin line=%d seconds=%zu", line_number, seconds);
    payload_acm_markerf("event=payload_sleep_begin seconds=%zu", seconds);
    payload_hid_markerf("sleep_begin seconds=%zu", seconds);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_sleep_begin seconds=%zu", seconds);
#endif
    sleep((unsigned int)seconds);
    kmsgf("event=payload_sleep_done line=%d seconds=%zu", line_number, seconds);
    payload_acm_markerf("event=payload_sleep_done seconds=%zu", seconds);
    payload_hid_markerf("sleep_done seconds=%zu", seconds);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_sleep_done seconds=%zu", seconds);
#endif
    return 0;
}

#define EXPOSE_NONCREDIT_MODULE_LIST "/expose-modules.load"
#define EXPOSE_NONCREDIT_MODULE_ROOT "/lib/modules"
#define EXPOSE_NONCREDIT_MODULE_MAX_ROWS 4096U
#define EXPOSE_NONCREDIT_MODULE_MAX_BYTES (128U * 1024U * 1024U)

static int noncredit_module_token_valid(const char *value, int filename) {
    size_t index;
    size_t length = strlen(value);

    if (length == 0 || length > 127) {
        return 0;
    }
    if (filename && (length < 4 || strcmp(value + length - 3, ".ko") != 0)) {
        return 0;
    }
    for (index = 0; index < length; index++) {
        unsigned char character = (unsigned char)value[index];
        if ((character >= 'a' && character <= 'z') ||
                (character >= 'A' && character <= 'Z') ||
                (character >= '0' && character <= '9') ||
                character == '_' || character == '-' ||
                (filename && (character == '.' || character == '+'))) {
            continue;
        }
        return 0;
    }
    return 1;
}

// The noncredit diagnostic loader is deliberately separate from the LLP 0137
// qualification transaction. Its list and every module byte are immutable,
// hash-declared initramfs inputs. Runtime still fails on the first malformed
// row, missing file, or kernel refusal and always calls finit_module with
// flags=0; vermagic/signature/symbol failures are results, never overrides.
// @ref LLP 0137#stock-kmi-kernel-module-contract — this flags-zero diagnostic
// loader cannot produce or stand in for an item-12 qualification transaction.
static int cmd_load_noncredit_module_list(int line_number, char **argv) {
    const char *label = argv[0];
    const char *list_path = argv[1];
    const char *module_root = argv[2];
    char line[1024];
    unsigned int index = 0;
    struct stat list_status;
    FILE *list = 0;
    int list_fd = -1;
    int result = -1;
    int saved_errno = 0;

    if (strcmp(list_path, EXPOSE_NONCREDIT_MODULE_LIST) != 0 ||
            strcmp(module_root, EXPOSE_NONCREDIT_MODULE_ROOT) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=load-noncredit-module-list list=%s root=%s",
            line_number, list_path, module_root);
        return -1;
    }
    list_fd = open(list_path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (list_fd < 0) {
        saved_errno = errno;
        kmsgf("event=payload_noncredit_module_list_result line=%d label=%s result=failed errno=%d force=0 item_12_qualified=false",
            line_number, label, saved_errno);
        payload_acm_markerf("event=payload_noncredit_module_list_result label=%s result=failed errno=%d force=0 item_12_qualified=false",
            label, saved_errno);
        return -1;
    }
    if (fstat(list_fd, &list_status) != 0) {
        saved_errno = errno;
    } else if (!S_ISREG(list_status.st_mode) || list_status.st_size <= 0 ||
            list_status.st_size > 1024 * 1024) {
        saved_errno = EINVAL;
    }
    if (saved_errno != 0) {
        if (list_fd >= 0) {
            (void)close(list_fd);
        }
        kmsgf("event=payload_noncredit_module_list_result line=%d label=%s result=failed errno=%d force=0 item_12_qualified=false",
            line_number, label, saved_errno);
        payload_acm_markerf("event=payload_noncredit_module_list_result label=%s result=failed errno=%d force=0 item_12_qualified=false",
            label, saved_errno);
        return -1;
    }
    list = fdopen(list_fd, "r");
    if (list == 0) {
        saved_errno = errno;
        (void)close(list_fd);
        return -1;
    }

    kmsgf("event=payload_noncredit_module_list_begin line=%d label=%s list=%s root=%s force=0 item_12_qualified=false",
        line_number, label, list_path, module_root);
    payload_acm_markerf("event=payload_noncredit_module_list_begin label=%s force=0 item_12_qualified=false",
        label);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_noncredit_module_list_begin label=%s force=0 item_12_qualified=false",
        label);
#endif

    while (fgets(line, sizeof(line), list) != 0) {
        char *first_tab;
        char *second_tab;
        char *newline;
        char *filename = line;
        char *module_name;
        char *arguments;
        char module_path[PATH_MAX];
        char sysfs_path[PATH_MAX];
        struct stat module_status;
        int module_fd = -1;
        int load_result;

        index++;
        newline = strchr(line, '\n');
        if (newline == 0 || index > EXPOSE_NONCREDIT_MODULE_MAX_ROWS) {
            saved_errno = EINVAL;
            goto done;
        }
        *newline = '\0';
        first_tab = strchr(line, '\t');
        if (first_tab == 0) {
            saved_errno = EINVAL;
            goto done;
        }
        *first_tab = '\0';
        module_name = first_tab + 1;
        second_tab = strchr(module_name, '\t');
        if (second_tab == 0 || strchr(second_tab + 1, '\t') != 0) {
            saved_errno = EINVAL;
            goto done;
        }
        *second_tab = '\0';
        arguments = second_tab + 1;
        if (!noncredit_module_token_valid(filename, 1) ||
                !noncredit_module_token_valid(module_name, 0)) {
            saved_errno = EINVAL;
            goto done;
        }
        for (newline = arguments; *newline != '\0'; newline++) {
            unsigned char character = (unsigned char)*newline;
            if (character < 0x20 || character > 0x7e) {
                saved_errno = EINVAL;
                goto done;
            }
        }
        if (snprintf(module_path, sizeof(module_path), "%s/%s", module_root,
                    filename) >= (int)sizeof(module_path) ||
                snprintf(sysfs_path, sizeof(sysfs_path), "/sys/module/%s",
                    module_name) >= (int)sizeof(sysfs_path)) {
            saved_errno = ENAMETOOLONG;
            goto done;
        }
        if (path_exists_quiet(sysfs_path)) {
            kmsgf("event=payload_noncredit_module_result line=%d label=%s index=%u module=%s filename=%s result=present errno=0 force=0 item_12_qualified=false",
                line_number, label, index - 1, module_name, filename);
            payload_acm_markerf("event=payload_noncredit_module_result label=%s index=%u module=%s filename=%s result=present errno=0 force=0 item_12_qualified=false",
                label, index - 1, module_name, filename);
            continue;
        }
        module_fd = open(module_path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
        if (module_fd < 0) {
            saved_errno = errno;
        } else if (fstat(module_fd, &module_status) != 0) {
            saved_errno = errno;
        } else if (!S_ISREG(module_status.st_mode) ||
                module_status.st_size <= 0 ||
                (unsigned long long)module_status.st_size >
                    EXPOSE_NONCREDIT_MODULE_MAX_BYTES) {
            saved_errno = EINVAL;
        } else {
            saved_errno = 0;
        }
        if (saved_errno != 0) {
            if (module_fd >= 0) {
                (void)close(module_fd);
            }
            goto module_failed;
        }
        load_result = (int)syscall(SYS_finit_module, module_fd, arguments, 0);
        if (load_result != 0) {
            saved_errno = errno;
        }
        (void)close(module_fd);
        if (load_result != 0 && saved_errno == EEXIST) {
            load_result = 0;
        }
        if (load_result != 0) {
module_failed:
            kmsgf("event=payload_noncredit_module_result line=%d label=%s index=%u module=%s filename=%s result=failed errno=%d force=0 item_12_qualified=false",
                line_number, label, index - 1, module_name, filename,
                saved_errno);
            payload_acm_markerf("event=payload_noncredit_module_result label=%s index=%u module=%s filename=%s result=failed errno=%d force=0 item_12_qualified=false",
                label, index - 1, module_name, filename, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_noncredit_module_result label=%s index=%u module=%s result=failed errno=%d force=0 item_12_qualified=false",
                label, index - 1, module_name, saved_errno);
#endif
            goto done;
        }
        kmsgf("event=payload_noncredit_module_result line=%d label=%s index=%u module=%s filename=%s result=loaded errno=0 force=0 item_12_qualified=false",
            line_number, label, index - 1, module_name, filename);
        payload_acm_markerf("event=payload_noncredit_module_result label=%s index=%u module=%s filename=%s result=loaded errno=0 force=0 item_12_qualified=false",
            label, index - 1, module_name, filename);
    }
    if (ferror(list) || index == 0) {
        saved_errno = ferror(list) && errno != 0 ? errno : EINVAL;
        goto done;
    }
    result = 0;

done:
    (void)fclose(list);
    kmsgf("event=payload_noncredit_module_list_result line=%d label=%s result=%s count=%u errno=%d force=0 item_12_qualified=false",
        line_number, label, result == 0 ? "ok" : "failed", index,
        saved_errno);
    payload_acm_markerf("event=payload_noncredit_module_list_result label=%s result=%s count=%u errno=%d force=0 item_12_qualified=false",
        label, result == 0 ? "ok" : "failed", index, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_noncredit_module_list_result label=%s result=%s count=%u errno=%d force=0 item_12_qualified=false",
        label, result == 0 ? "ok" : "failed", index, saved_errno);
#endif
    return result;
}

// @ref LLP 0120#d3-display-up-per-lane - load the retained, narrowly-scoped
// SGM helper only after the recipe has captured its pre-force rail baseline.
static int cmd_load_sgm_force_module(int line_number, char **argv) {
    static const char expected_path[] =
        "/expose-extra-modules/expose_sgm_force_regulators.ko";
    static const char rails[] =
        "SGM_L4M:SGM_L7M:SGM_L2M:SGM_L3M:SGM_L1M";
    const char *label = argv[0];
    const char *path = argv[1];
    size_t set_voltage;
    size_t load_uA;
    char params[256];
    struct stat st;
    int fd;
    int result;
    int saved_errno = 0;

    if (strcmp(path, expected_path) != 0 ||
            parse_size(argv[2], &set_voltage, 1) != 0 ||
            parse_size(argv[3], &load_uA, 1000000) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=load-sgm-force-module path=%s",
            line_number, path);
        return -1;
    }

    fd = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) {
        saved_errno = errno;
        result = -1;
        goto emit;
    }
    if (fstat(fd, &st) != 0) {
        saved_errno = errno;
        result = -1;
        (void)close(fd);
        goto emit;
    }
    if (!S_ISREG(st.st_mode)) {
        saved_errno = EINVAL;
        result = -1;
        (void)close(fd);
        goto emit;
    }

    (void)snprintf(params, sizeof(params),
        "rails=%s retry_count=50 retry_ms=200 set_voltage=%zu load_uA=%zu",
        rails, set_voltage, load_uA);
    kmsgf("event=payload_sgm_force_module_begin line=%d label=%s path=%s params=%s",
        line_number, label, path, params);
    payload_acm_markerf("event=payload_sgm_force_module_begin label=%s params=%s",
        label, params);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_sgm_force_module_begin label=%s params=%s",
        label, params);
#endif

    result = (int)syscall(SYS_finit_module, fd, params, 0);
    if (result != 0) {
        saved_errno = errno;
        if (saved_errno == EEXIST) {
            result = 0;
        }
    }
    (void)close(fd);

emit:
    kmsgf("event=payload_sgm_force_module_result line=%d label=%s path=%s result=%s errno=%d",
        line_number, label, path,
        result == 0 ? (saved_errno == EEXIST ? "present" : "loaded") :
            "failed",
        saved_errno);
    payload_acm_markerf("event=payload_sgm_force_module_result label=%s result=%s errno=%d",
        label, result == 0 ? (saved_errno == EEXIST ? "present" : "loaded") :
            "failed", saved_errno);
    payload_hid_markerf("sgm_force label=%s result=%s errno=%d", label,
        result == 0 ? "loaded" : "failed", saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_sgm_force_module_result label=%s result=%s errno=%d",
        label, result == 0 ? "loaded" : "failed", saved_errno);
#endif
    return result == 0 ? 0 : -1;
}

// @ref LLP 0157#3-glyph — load only the fixed exact-build AW20144 module;
// whole-bank brightness remains owned by the authenticated Exact-tap child.
static int cmd_load_glyph_led_module(int line_number, char **argv) {
    static const char path[] =
        "/expose-extra-modules/leds-aw20144.ko";
    static const char module_path[] = "/sys/module/leds_aw20144";
    const char *label = argv[0];
    struct stat st;
    int fd;
    int result = -1;
    int saved_errno = 0;

    fd = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) {
        saved_errno = errno;
        goto emit;
    }
    if (fstat(fd, &st) != 0) {
        saved_errno = errno;
        (void)close(fd);
        goto emit;
    }
    if (!S_ISREG(st.st_mode)) {
        saved_errno = EINVAL;
        (void)close(fd);
        goto emit;
    }

    kmsgf("event=payload_glyph_led_module_begin line=%d label=%s path=%s module=leds_aw20144 force=0",
        line_number, label, path);
    payload_acm_markerf("event=payload_glyph_led_module_begin label=%s module=leds_aw20144 force=0",
        label);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_glyph_led_module_begin label=%s module=leds_aw20144 force=0",
        label);
#endif

    result = (int)syscall(SYS_finit_module, fd, "", 0);
    if (result != 0) {
        saved_errno = errno;
        if (saved_errno == EEXIST) {
            result = 0;
        }
    }
    (void)close(fd);
    if (result == 0 && !path_exists_quiet(module_path)) {
        saved_errno = ENODEV;
        result = -1;
    }

emit:
    kmsgf("event=payload_glyph_led_module_result line=%d label=%s path=%s module=leds_aw20144 module_path=%s verified=%d result=%s errno=%d force=0",
        line_number, label, path, module_path,
        path_exists_quiet(module_path),
        result == 0 ? (saved_errno == EEXIST ? "present" : "loaded") :
            "failed",
        saved_errno);
    payload_acm_markerf("event=payload_glyph_led_module_result label=%s module=leds_aw20144 verified=%d result=%s errno=%d force=0",
        label, path_exists_quiet(module_path),
        result == 0 ? (saved_errno == EEXIST ? "present" : "loaded") :
            "failed",
        saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_glyph_led_module_result label=%s module=leds_aw20144 verified=%d result=%s errno=%d force=0",
        label, path_exists_quiet(module_path),
        result == 0 ? (saved_errno == EEXIST ? "present" : "loaded") :
            "failed",
        saved_errno);
#endif
    return result == 0 ? 0 : -1;
}

struct expose_touch_module {
    const char *filename;
    const char *module_name;
    const char *sysfs_path;
};

#define EXPOSE_FOCALTECH_TOUCH_MODULE_COUNT 3

static const struct expose_touch_module g_focaltech_touch_modules[] = {
    {"touchpanel_event_notify.ko", "touchpanel_event_notify",
        "/sys/module/touchpanel_event_notify"},
    {"spi-msm-geni.ko", "spi_msm_geni", "/sys/module/spi_msm_geni"},
    {"ft3683g.ko", "ft3683g", "/sys/module/ft3683g"},
};

_Static_assert(
    sizeof(g_focaltech_touch_modules) /
        sizeof(g_focaltech_touch_modules[0]) ==
        EXPOSE_FOCALTECH_TOUCH_MODULE_COUNT,
    "FocalTech touch-module count must match its fixed load-order capacity");

// @ref LLP 0137#stock-kmi-kernel-module-contract - preparse the complete
// runtime load order before the first module insertion and reject anything
// outside the compiled necessity-audited allowlist.
static int read_focaltech_touch_load_order(
        const struct expose_touch_module **ordered_modules) {
    static const char load_list_path[] =
        "/expose-focaltech-touch-modules.load";
    char contents[1024];
    unsigned char seen[EXPOSE_FOCALTECH_TOUCH_MODULE_COUNT] = {0};
    struct stat st;
    size_t length = 0;
    size_t ordered_count = 0;
    char *cursor;
    int fd;

    fd = open(load_list_path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) {
        return -1;
    }
    if (fstat(fd, &st) != 0) {
        int saved_errno = errno;
        (void)close(fd);
        errno = saved_errno;
        return -1;
    }
    if (!S_ISREG(st.st_mode) || st.st_size <= 0 ||
            st.st_size >= (off_t)sizeof(contents)) {
        (void)close(fd);
        errno = EINVAL;
        return -1;
    }

    while (length < (size_t)st.st_size) {
        ssize_t amount = read(fd, contents + length,
            (size_t)st.st_size - length);
        if (amount < 0 && errno == EINTR) {
            continue;
        }
        if (amount <= 0) {
            int saved_errno = amount == 0 ? EIO : errno;
            (void)close(fd);
            errno = saved_errno;
            return -1;
        }
        length += (size_t)amount;
    }
    (void)close(fd);

    if (contents[length - 1] != '\n' ||
            memchr(contents, '\0', length) != NULL) {
        errno = EINVAL;
        return -1;
    }
    contents[length] = '\0';

    cursor = contents;
    while (*cursor != '\0') {
        char *newline = strchr(cursor, '\n');
        size_t module_index;

        if (newline == NULL || newline == cursor ||
                ordered_count >= EXPOSE_FOCALTECH_TOUCH_MODULE_COUNT) {
            errno = EINVAL;
            return -1;
        }
        *newline = '\0';
        for (module_index = 0;
                module_index < EXPOSE_FOCALTECH_TOUCH_MODULE_COUNT;
                module_index++) {
            if (strcmp(cursor,
                    g_focaltech_touch_modules[module_index].filename) == 0) {
                break;
            }
        }
        if (module_index == EXPOSE_FOCALTECH_TOUCH_MODULE_COUNT ||
                seen[module_index]) {
            errno = EINVAL;
            return -1;
        }
        seen[module_index] = 1;
        ordered_modules[ordered_count++] =
            &g_focaltech_touch_modules[module_index];
        cursor = newline + 1;
    }

    if (ordered_count != EXPOSE_FOCALTECH_TOUCH_MODULE_COUNT) {
        errno = EINVAL;
        return -1;
    }
    return 0;
}

// @ref LLP 0157#1-tappable-counter-with-haptic-feedback - the FocalTech
// module is intentionally the final load, after its direct/transitive
// dependencies and SPI supplier. The recipe must establish msm_drm and the
// concrete panel path before calling this command; the load-list preparse and
// duplicate checks defend that ordering at the mutation boundary itself.
static int cmd_load_focaltech_touch_chain(int line_number, char **argv) {
    static const char module_root[] = "/expose-extra-modules";
    const struct expose_touch_module
        *modules[EXPOSE_FOCALTECH_TOUCH_MODULE_COUNT];
    const char *label = argv[0];
    size_t index;

    if (read_focaltech_touch_load_order(modules) != 0) {
        int saved_errno = errno;
        kmsgf("event=payload_touch_chain_refused line=%d label=%s reason=module_list_invalid errno=%d",
            line_number, label, saved_errno);
        payload_acm_markerf("event=payload_touch_chain_refused label=%s reason=module_list_invalid errno=%d",
            label, saved_errno);
        return -1;
    }

    if (!path_exists_quiet("/sys/module/msm_drm") ||
            !path_exists_quiet("/sys/class/drm/card0-DSI-1")) {
        kmsgf("event=payload_touch_chain_refused line=%d label=%s reason=drm_panel_not_ready msm_drm=%d panel=%d",
            line_number, label, path_exists_quiet("/sys/module/msm_drm"),
            path_exists_quiet("/sys/class/drm/card0-DSI-1"));
        payload_acm_markerf("event=payload_touch_chain_refused label=%s reason=drm_panel_not_ready msm_drm=%d panel=%d",
            label, path_exists_quiet("/sys/module/msm_drm"),
            path_exists_quiet("/sys/class/drm/card0-DSI-1"));
        return -1;
    }

    kmsgf("event=payload_touch_chain_begin line=%d label=%s modules=%zu force=0",
        line_number, label, (size_t)EXPOSE_FOCALTECH_TOUCH_MODULE_COUNT);
    payload_acm_markerf("event=payload_touch_chain_begin label=%s modules=%zu force=0",
        label, (size_t)EXPOSE_FOCALTECH_TOUCH_MODULE_COUNT);

    for (index = 0; index < EXPOSE_FOCALTECH_TOUCH_MODULE_COUNT; index++) {
        char path[256];
        struct stat st;
        int fd;
        int result;
        int saved_errno = 0;

        if (path_exists_quiet(modules[index]->sysfs_path)) {
            kmsgf("event=payload_touch_module_result line=%d label=%s index=%zu module=%s result=present errno=0",
                line_number, label, index, modules[index]->module_name);
            payload_acm_markerf("event=payload_touch_module_result label=%s index=%zu module=%s result=present errno=0",
                label, index, modules[index]->module_name);
            continue;
        }
        if (snprintf(path, sizeof(path), "%s/%s", module_root,
                    modules[index]->filename) >= (int)sizeof(path)) {
            path[sizeof(path) - 1] = '\0';
            saved_errno = ENAMETOOLONG;
            result = -1;
            goto module_result;
        }
        fd = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
        if (fd < 0) {
            saved_errno = errno;
            result = -1;
            goto module_result;
        }
        if (fstat(fd, &st) != 0) {
            saved_errno = errno;
            result = -1;
            (void)close(fd);
            goto module_result;
        }
        if (!S_ISREG(st.st_mode)) {
            saved_errno = EINVAL;
            result = -1;
            (void)close(fd);
            goto module_result;
        }

        // flags=0 is deliberate. A vermagic, signature, or symbol-version
        // refusal is evidence and must never be bypassed with force flags.
        result = (int)syscall(SYS_finit_module, fd, "", 0);
        if (result != 0) {
            saved_errno = errno;
        }
        (void)close(fd);
        if (result != 0 && saved_errno == EEXIST) {
            result = 0;
        }

module_result:
        kmsgf("event=payload_touch_module_result line=%d label=%s index=%zu module=%s path=%s result=%s errno=%d force=0",
            line_number, label, index, modules[index]->module_name,
            path,
            result == 0 ? (saved_errno == EEXIST ? "present" : "loaded") :
                "failed", saved_errno);
        payload_acm_markerf("event=payload_touch_module_result label=%s index=%zu module=%s result=%s errno=%d force=0",
            label, index, modules[index]->module_name,
            result == 0 ? (saved_errno == EEXIST ? "present" : "loaded") :
                "failed", saved_errno);
        if (result != 0) {
            return -1;
        }
    }

    kmsgf("event=payload_touch_chain_done line=%d label=%s result=ok",
        line_number, label);
    payload_acm_markerf("event=payload_touch_chain_done label=%s result=ok",
        label);
    return 0;
}

// @ref LLP 0128#candidate-payload-rule - readiness waits must leave durable progress before any later role write.
static int cmd_wait_path_durable_optional(int line_number, char **argv) {
    const char *label = argv[0];
    const char *path = argv[1];
    const char *out_path = argv[3];
    size_t max_seconds;
    size_t waited_ms = 0;
    size_t last_report_second = (size_t)-1;
    int exists = 0;
    char marker[512];

    if (parse_size(argv[2], &max_seconds, 120) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=wait-path-durable-optional",
            line_number);
        return -1;
    }

    kmsgf("event=payload_wait_path_begin line=%d label=%s path=%s max_seconds=%zu out=%s",
        line_number, label, path, max_seconds, out_path);
    payload_hid_markerf("wait_path_begin label=%s max=%zu", label, max_seconds);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_wait_path_begin label=%s max=%zu",
        label, max_seconds);
#endif

    while (waited_ms <= max_seconds * 1000U) {
        size_t report_second = waited_ms / 1000U;
        int written;

        exists = path_exists_quiet(path);
        if (exists || report_second != last_report_second) {
            written = snprintf(marker, sizeof(marker),
                "label=%s\npath=%s\nphase=%s\nwaited_ms=%zu\nexists=%d\n",
                label, path, exists ? "found" : "waiting", waited_ms, exists);
            if (written > 0) {
                marker[sizeof(marker) - 1] = '\0';
                (void)write_payload_output_file(out_path, marker, strlen(marker));
            }
            payload_hid_markerf("wait_path label=%s ms=%zu exists=%d",
                label, waited_ms, exists);
            last_report_second = report_second;
        }
        if (exists || waited_ms == max_seconds * 1000U) {
            break;
        }
        (void)poll(0, 0, 250);
        waited_ms += 250U;
    }

    kmsgf("event=payload_wait_path_done line=%d label=%s path=%s waited_ms=%zu exists=%d out=%s",
        line_number, label, path, waited_ms, exists, out_path);
    payload_hid_markerf("wait_path_done label=%s ms=%zu exists=%d",
        label, waited_ms, exists);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_wait_path_done label=%s ms=%zu exists=%d",
        label, waited_ms, exists);
#endif
    return 0;
}

// @ref LLP 0128#candidate-payload-rule - HID-only readiness polling avoids repeated metadata fsync while timing UCSI/typec materialization.
static int cmd_wait_path_optional(int line_number, char **argv) {
    const char *label = argv[0];
    const char *path = argv[1];
    size_t max_seconds;
    size_t waited_ms = 0;
    size_t last_report_second = (size_t)-1;
    int exists = 0;

    if (parse_size(argv[2], &max_seconds, 120) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=wait-path-optional",
            line_number);
        return -1;
    }

    kmsgf("event=payload_wait_path_hid_begin line=%d label=%s path=%s max_seconds=%zu",
        line_number, label, path, max_seconds);
    payload_hid_markerf("wait_hid_begin label=%s max=%zu", label, max_seconds);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_wait_path_hid_begin label=%s max=%zu",
        label, max_seconds);
#endif

    while (waited_ms <= max_seconds * 1000U) {
        size_t report_second = waited_ms / 1000U;

        exists = path_exists_quiet(path);
        if (exists || report_second != last_report_second) {
            kmsgf("event=payload_wait_path_hid line=%d label=%s path=%s waited_ms=%zu exists=%d",
                line_number, label, path, waited_ms, exists);
            payload_hid_markerf("wait_hid label=%s ms=%zu exists=%d",
                label, waited_ms, exists);
            last_report_second = report_second;
        }
        if (exists || waited_ms == max_seconds * 1000U) {
            break;
        }
        (void)poll(0, 0, 250);
        waited_ms += 250U;
    }

    kmsgf("event=payload_wait_path_hid_done line=%d label=%s path=%s waited_ms=%zu exists=%d",
        line_number, label, path, waited_ms, exists);
    payload_hid_markerf("wait_hid_done label=%s ms=%zu exists=%d",
        label, waited_ms, exists);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_wait_path_hid_done label=%s ms=%zu exists=%d",
        label, waited_ms, exists);
#endif
    return 0;
}

// Required variant for load-bearing probe ordering. Unlike the historical
// optional wait, a timeout stops the recipe before the dependent mutation.
static int cmd_wait_path_required(int line_number, char **argv) {
    const char *label = argv[0];
    const char *path = argv[1];
    size_t max_seconds;
    size_t waited_ms = 0;
    int exists = 0;

    if (parse_size(argv[2], &max_seconds, 120) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=wait-path-required",
            line_number);
        return -1;
    }
    payload_acm_markerf("event=payload_wait_path_required_begin label=%s path=%s max_seconds=%zu",
        label, path, max_seconds);
    while (waited_ms <= max_seconds * 1000U) {
        exists = path_exists_quiet(path);
        if (exists || waited_ms == max_seconds * 1000U) {
            break;
        }
        (void)poll(0, 0, 250);
        waited_ms += 250U;
    }
    kmsgf("event=payload_wait_path_required_done line=%d label=%s path=%s waited_ms=%zu exists=%d",
        line_number, label, path, waited_ms, exists);
    payload_acm_markerf("event=payload_wait_path_required_done label=%s path=%s waited_ms=%zu exists=%d",
        label, path, waited_ms, exists);
    payload_hid_markerf("wait_required label=%s ms=%zu exists=%d", label,
        waited_ms, exists);
    return exists ? 0 : -1;
}

// @ref LLP 0120#d3-display-up-per-lane - controlled runtime debugfs writes test panel sequencing without installed-mode changes.
static int cmd_write_file_text(int line_number, char **argv) {
    const char *label = argv[0];
    const char *path = argv[1];
    const char *value = argv[2];

    if (write_sysfs_value(path, value) != 0) {
        int saved_errno = errno;

        kmsgf("event=payload_write_file_text_failed line=%d label=%s path=%s errno=%d value=%s",
            line_number, label, path, saved_errno, value);
        payload_acm_markerf("event=payload_write_file_text_failed label=%s errno=%d path=%s value=%s",
            label, saved_errno, path, value);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_write_file_text_failed label=%s errno=%d value=%s",
            label, saved_errno, value);
#endif
        return -1;
    }

    kmsgf("event=payload_write_file_text line=%d label=%s path=%s bytes=%zu value=%s",
        line_number, label, path, strlen(value), value);
    payload_acm_markerf("event=payload_write_file_text label=%s bytes=%zu value=%s",
        label, strlen(value), value);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_write_file_text label=%s bytes=%zu value=%s",
        label, strlen(value), value);
#endif
    return 0;
}

// @ref LLP 0120#d3-display-up-per-lane - ftrace filters need newline-delimited debugfs writes.
static int cmd_write_file_line(int line_number, char **argv, int append,
        int optional) {
    const char *label = argv[0];
    const char *path = argv[1];
    const char *value = argv[2];

    if (write_sysfs_line(path, value, append) != 0) {
        int saved_errno = errno;

        kmsgf("event=payload_write_file_line_failed line=%d label=%s path=%s errno=%d append=%d value=%s",
            line_number, label, path, saved_errno, append, value);
        payload_acm_markerf("event=payload_write_file_line_failed label=%s errno=%d append=%d value=%s",
            label, saved_errno, append, value);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_write_file_line_failed label=%s errno=%d append=%d value=%s",
            label, saved_errno, append, value);
#endif
        return optional ? 0 : -1;
    }

    kmsgf("event=payload_write_file_line line=%d label=%s path=%s bytes=%zu append=%d value=%s",
        line_number, label, path, strlen(value) + 1, append, value);
    payload_acm_markerf("event=payload_write_file_line label=%s bytes=%zu append=%d value=%s",
        label, strlen(value) + 1, append, value);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_write_file_line label=%s bytes=%zu append=%d value=%s",
        label, strlen(value) + 1, append, value);
#endif
    return 0;
}

// @ref LLP 0120#d3-display-up-per-lane - panel_feature/lcm_debug commands use an ASCII command prefix plus space-delimited byte tokens.
static int cmd_write_file_line_rest(int line_number, char **saveptr,
        int optional) {
    char *label;
    char *path;
    char *value;
    char *argv[3];

    label = strtok_r(0, " \t", saveptr);
    path = strtok_r(0, " \t", saveptr);
    if (label == 0 || path == 0 || *saveptr == 0) {
        kmsgf("event=payload_arg_failed line=%d command=write-file-line-rest",
            line_number);
        errno = EINVAL;
        return optional ? 0 : -1;
    }

    value = *saveptr;
    while (*value == ' ' || *value == '\t') {
        value++;
    }
    if (*value == '\0') {
        kmsgf("event=payload_arg_failed line=%d command=write-file-line-rest",
            line_number);
        errno = EINVAL;
        return optional ? 0 : -1;
    }

    argv[0] = label;
    argv[1] = path;
    argv[2] = value;
    return cmd_write_file_line(line_number, argv, 0, optional);
}

static int hex_nibble_value(char c) {
    if (c >= '0' && c <= '9') {
        return c - '0';
    }
    if (c >= 'a' && c <= 'f') {
        return c - 'a' + 10;
    }
    if (c >= 'A' && c <= 'F') {
        return c - 'A' + 10;
    }
    return -1;
}

// @ref LLP 0120#d3-display-up-per-lane - Qualcomm DSI debugfs cmd files parse space-delimited integer byte tokens.
static int cmd_write_file_hexline(int line_number, char **argv, int optional) {
    const char *label = argv[0];
    const char *path = argv[1];
    const char *hex = argv[2];
    char line[256 * 5 + 2];
    size_t hex_len = strlen(hex);
    size_t byte_count;
    size_t i;
    size_t out = 0;

    if (hex_len == 0 || (hex_len % 2) != 0 || hex_len > 512) {
        kmsgf("event=payload_write_file_hexline_failed line=%d label=%s path=%s errno=%d hex=%s",
            line_number, label, path, EINVAL, hex);
        payload_acm_markerf("event=payload_write_file_hexline_failed label=%s errno=%d hex=%s",
            label, EINVAL, hex);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_write_file_hexline_failed label=%s errno=%d hex=%s",
            label, EINVAL, hex);
#endif
        errno = EINVAL;
        return optional ? 0 : -1;
    }

    byte_count = hex_len / 2;
    for (i = 0; i < byte_count; i++) {
        int hi = hex_nibble_value(hex[i * 2]);
        int lo = hex_nibble_value(hex[i * 2 + 1]);

        if (hi < 0 || lo < 0) {
            kmsgf("event=payload_write_file_hexline_failed line=%d label=%s path=%s errno=%d hex=%s",
                line_number, label, path, EINVAL, hex);
            payload_acm_markerf("event=payload_write_file_hexline_failed label=%s errno=%d hex=%s",
                label, EINVAL, hex);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_write_file_hexline_failed label=%s errno=%d hex=%s",
                label, EINVAL, hex);
#endif
            errno = EINVAL;
            return optional ? 0 : -1;
        }

        unsigned int byte = (unsigned int)((hi << 4) | lo);
        int written = snprintf(line + out, sizeof(line) - out,
            "%s0x%02x", i == 0 ? "" : " ", byte);

        if (written < 0 || (size_t)written >= sizeof(line) - out) {
            kmsgf("event=payload_write_file_hexline_failed line=%d label=%s path=%s errno=%d hex=%s",
                line_number, label, path, ENOSPC, hex);
            payload_acm_markerf("event=payload_write_file_hexline_failed label=%s errno=%d hex=%s",
                label, ENOSPC, hex);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_write_file_hexline_failed label=%s errno=%d hex=%s",
                label, ENOSPC, hex);
#endif
            errno = ENOSPC;
            return optional ? 0 : -1;
        }
        out += (size_t)written;
    }
    line[out++] = '\n';
    line[out] = '\0';

    if (write_sysfs_value(path, line) != 0) {
        int saved_errno = errno;

        kmsgf("event=payload_write_file_hexline_failed line=%d label=%s path=%s errno=%d bytes=%zu hex=%s",
            line_number, label, path, saved_errno, byte_count, hex);
        payload_acm_markerf("event=payload_write_file_hexline_failed label=%s errno=%d bytes=%zu hex=%s",
            label, saved_errno, byte_count, hex);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_write_file_hexline_failed label=%s errno=%d bytes=%zu hex=%s",
            label, saved_errno, byte_count, hex);
#endif
        return optional ? 0 : -1;
    }

    kmsgf("event=payload_write_file_hexline line=%d label=%s path=%s bytes=%zu hex=%s",
        line_number, label, path, byte_count, hex);
    payload_acm_markerf("event=payload_write_file_hexline label=%s bytes=%zu hex=%s",
        label, byte_count, hex);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_write_file_hexline label=%s bytes=%zu hex=%s",
        label, byte_count, hex);
#endif
    return 0;
}

static int cmd_read_block(int line_number, char **argv) {
    const char *label = argv[0];
    const char *path = argv[1];
    const char *out_path = argv[4];
    unsigned char buffer[MAX_IO_BYTES];
    char hex[MAX_IO_BYTES * 2 + 2];
    char first16[33];
    size_t max_bytes;
    off_t offset;
    ssize_t read_len;
    int fd;

    if (parse_offset(argv[2], &offset) != 0 ||
            parse_size(argv[3], &max_bytes, MAX_IO_BYTES) != 0 || max_bytes == 0) {
        kmsgf("event=payload_arg_failed line=%d command=read-block", line_number);
        return -1;
    }

    fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        kmsgf("event=payload_read_block_failed line=%d label=%s path=%s errno=%d",
            line_number, label, path, errno);
        return -1;
    }

    if (lseek(fd, offset, SEEK_SET) < 0) {
        kmsgf("event=payload_read_block_seek_failed line=%d label=%s path=%s offset=%lld errno=%d",
            line_number, label, path, (long long)offset, errno);
        (void)close(fd);
        return -1;
    }

    read_len = read(fd, buffer, max_bytes);
    (void)close(fd);
    if (read_len < 0) {
        kmsgf("event=payload_read_block_failed line=%d label=%s path=%s errno=%d",
            line_number, label, path, errno);
        return -1;
    }

    bytes_to_hex(buffer, (size_t)read_len, hex, sizeof(hex));
    strncat(hex, "\n", sizeof(hex) - strlen(hex) - 1);
    if (write_payload_output_file(out_path, hex, strlen(hex)) != 0) {
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, errno);
        return -1;
    }

    bytes_to_hex(buffer, read_len < 16 ? (size_t)read_len : 16, first16, sizeof(first16));
    kmsgf("event=payload_read_block line=%d label=%s path=%s offset=%lld bytes=%zd out=%s first16=%s",
        line_number, label, path, (long long)offset, read_len, out_path, first16);
    return 0;
}

// @ref LLP 0120#evidence-channel - read a file's contents and persist them to a raw block offset; lets stage0 capture sysfs values (role-switch state, typec port state, etc) into the misc partition for post-boot inspection via root in stock Android.
static int cmd_write_block_from_file(int line_number, char **argv, int optional) {
    const char *label = argv[0];
    const char *path = argv[1];
    const char *src_path = argv[3];
    size_t max_bytes;
    off_t offset;
    unsigned char buffer[MAX_IO_BYTES];
    ssize_t read_len;
    ssize_t written;
    int src_fd;
    int dst_fd;
    int saved_errno = 0;

    if (parse_offset(argv[2], &offset) != 0 ||
            parse_size(argv[4], &max_bytes, MAX_IO_BYTES) != 0 || max_bytes == 0) {
        kmsgf("event=payload_arg_failed line=%d command=write-block-from-file", line_number);
        return optional ? 0 : -1;
    }

    src_fd = open(src_path, O_RDONLY | O_CLOEXEC);
    if (src_fd < 0) {
        saved_errno = errno;
        kmsgf("event=payload_write_block_from_file_failed line=%d label=%s src=%s reason=open_src errno=%d optional=%d",
            line_number, label, src_path, saved_errno, optional);
        return optional ? 0 : -1;
    }
    read_len = read(src_fd, buffer, max_bytes);
    (void)close(src_fd);
    if (read_len <= 0) {
        saved_errno = errno;
        kmsgf("event=payload_write_block_from_file_failed line=%d label=%s src=%s reason=read errno=%d read_len=%zd optional=%d",
            line_number, label, src_path, saved_errno, read_len, optional);
        return optional ? 0 : -1;
    }

    // @ref LLP 0138#workstream-b-make-privileged-stage0-execution-fail-safely
    if (!stage0_write_destination_allowed(path)) {
        kmsgf("event=payload_write_block_from_file_failed line=%d label=%s dst=%s reason=dest_denied optional=%d",
            line_number, label, path, optional);
        return optional ? 0 : -1;
    }
    dst_fd = open(path, O_WRONLY | O_CLOEXEC);
    if (dst_fd < 0) {
        saved_errno = errno;
        kmsgf("event=payload_write_block_from_file_failed line=%d label=%s dst=%s reason=open_dst errno=%d optional=%d",
            line_number, label, path, saved_errno, optional);
        return optional ? 0 : -1;
    }
    if (lseek(dst_fd, offset, SEEK_SET) < 0) {
        saved_errno = errno;
        kmsgf("event=payload_write_block_from_file_failed line=%d label=%s dst=%s offset=%lld reason=seek errno=%d optional=%d",
            line_number, label, path, (long long)offset, saved_errno, optional);
        (void)close(dst_fd);
        return optional ? 0 : -1;
    }
    written = write(dst_fd, buffer, (size_t)read_len);
    if (written != read_len) {
        saved_errno = errno;
        kmsgf("event=payload_write_block_from_file_failed line=%d label=%s dst=%s offset=%lld reason=write written=%zd want=%zd errno=%d optional=%d",
            line_number, label, path, (long long)offset, written, read_len, saved_errno, optional);
        (void)close(dst_fd);
        return optional ? 0 : -1;
    }
    (void)fsync(dst_fd);
    (void)close(dst_fd);

    kmsgf("event=payload_write_block_from_file line=%d label=%s src=%s dst=%s offset=%lld bytes=%zd",
        line_number, label, src_path, path, (long long)offset, read_len);
    return 0;
}

// @ref LLP 0120#evidence-channel - raw block write evidence channel for stage0; pmsg/console-ramoops are wiped on pink between reboots, so persist diagnostic markers to a known offset of a partition we can read back via root in stock Android.
static int cmd_write_block(int line_number, char **argv, int optional) {
    const char *label = argv[0];
    const char *path = argv[1];
    const char *value = argv[3];
    off_t offset;
    size_t length;
    ssize_t written;
    int fd;
    int saved_errno = 0;

    if (parse_offset(argv[2], &offset) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=write-block reason=offset", line_number);
        return optional ? 0 : -1;
    }
    length = strlen(value);
    if (length == 0) {
        kmsgf("event=payload_arg_failed line=%d command=write-block reason=empty-value", line_number);
        return optional ? 0 : -1;
    }

    // @ref LLP 0138#workstream-b-make-privileged-stage0-execution-fail-safely
    if (!stage0_write_destination_allowed(path)) {
        kmsgf("event=payload_write_block_failed line=%d label=%s path=%s reason=dest_denied optional=%d",
            line_number, label, path, optional);
        return optional ? 0 : -1;
    }

    fd = open(path, O_WRONLY | O_CLOEXEC);
    if (fd < 0) {
        saved_errno = errno;
        kmsgf("event=payload_write_block_failed line=%d label=%s path=%s offset=%lld errno=%d reason=open optional=%d",
            line_number, label, path, (long long)offset, saved_errno, optional);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_write_block_failed label=%s errno=%d reason=open", label, saved_errno);
#endif
        return optional ? 0 : -1;
    }

    if (lseek(fd, offset, SEEK_SET) < 0) {
        saved_errno = errno;
        kmsgf("event=payload_write_block_failed line=%d label=%s path=%s offset=%lld errno=%d reason=seek optional=%d",
            line_number, label, path, (long long)offset, saved_errno, optional);
        (void)close(fd);
        return optional ? 0 : -1;
    }

    written = write(fd, value, length);
    if (written != (ssize_t)length) {
        saved_errno = errno;
        kmsgf("event=payload_write_block_failed line=%d label=%s path=%s offset=%lld errno=%d reason=write written=%zd want=%zu optional=%d",
            line_number, label, path, (long long)offset, saved_errno, written, length, optional);
        (void)close(fd);
        return optional ? 0 : -1;
    }

    if (fsync(fd) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_write_block_warn line=%d label=%s path=%s reason=fsync errno=%d",
            line_number, label, path, saved_errno);
    }

    (void)close(fd);
    kmsgf("event=payload_write_block line=%d label=%s path=%s offset=%lld bytes=%zu",
        line_number, label, path, (long long)offset, length);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_write_block label=%s offset=%lld bytes=%zu", label, (long long)offset, length);
#endif
    return 0;
}

static int cmd_list_dir(int line_number, int argc, char **argv, int durable) {
    const char *label = argv[0];
    const char *path = argv[1];
    const char *out_path = argv[3];
    DIR *dir;
    struct dirent *entry;
    char output[8192];
    char *names[MAX_DIR_ENTRIES];
    size_t output_len = 0;
    size_t max_entries;
    size_t pmsg_entries = 8;
    size_t observed = 0;
    size_t count = 0;
    size_t i;

    if (parse_size(argv[2], &max_entries, MAX_DIR_ENTRIES) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=list-dir arg=max_entries value=%s",
            line_number, argv[2]);
        payload_acm_markerf("event=payload_list_dir_failed label=%s step=args errno=0",
            label);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_list_dir_failed label=%s step=args errno=0",
            label);
#endif
        return -1;
    }
    if (argc == 5 && parse_size(argv[4], &pmsg_entries, 64) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=list-dir arg=pmsg_entries value=%s",
            line_number, argv[4]);
        payload_acm_markerf("event=payload_list_dir_failed label=%s step=args errno=0",
            label);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_list_dir_failed label=%s step=args errno=0",
            label);
#endif
        return -1;
    }

    dir = opendir(path);
    if (dir == 0) {
        int saved_errno = errno;

        kmsgf("event=payload_list_dir_failed line=%d label=%s path=%s errno=%d",
            line_number, label, path, saved_errno);
        payload_acm_markerf("event=payload_list_dir_failed label=%s step=opendir errno=%d path=%s",
            label, saved_errno, path);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_list_dir_failed label=%s step=opendir errno=%d",
            label, saved_errno);
#endif
        return -1;
    }

    memset(names, 0, sizeof(names));
    while ((entry = readdir(dir)) != 0 && observed < MAX_DIR_ENTRIES) {
        char *name;

        if (strcmp(entry->d_name, ".") == 0 || strcmp(entry->d_name, "..") == 0) {
            continue;
        }

        name = strdup(entry->d_name);
        if (name == 0) {
            int saved_errno = errno;

            kmsgf("event=payload_list_dir_failed line=%d label=%s path=%s errno=%d",
                line_number, label, path, saved_errno);
            payload_acm_markerf("event=payload_list_dir_failed label=%s step=strdup errno=%d path=%s",
                label, saved_errno, path);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_list_dir_failed label=%s step=strdup errno=%d",
                label, saved_errno);
#endif
            (void)closedir(dir);
            for (i = 0; i < observed; i++) {
                free(names[i]);
            }
            return -1;
        }
        names[observed++] = name;
    }
    (void)closedir(dir);

    qsort(names, observed, sizeof(names[0]), compare_string_ptrs);

    for (i = 0; i < observed && count < max_entries; i++) {
        int written;

        written = snprintf(output + output_len, sizeof(output) - output_len,
            "%s\n", names[i]);
        if (written < 0 || (size_t)written >= sizeof(output) - output_len) {
            break;
        }
        output_len += (size_t)written;
        if (count < pmsg_entries) {
            kmsgf("event=payload_list_dir_entry line=%d label=%s path=%s name=%s",
                line_number, label, path, names[i]);
            payload_acm_markerf("event=payload_list_dir_entry label=%s name=%s",
                label, names[i]);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_list_dir_entry label=%s name=%s",
                label, names[i]);
#endif
        }
        count++;
    }

    if (durable ?
            write_regular_file_atomic(out_path, output, output_len, 0644,
                1000, 1000, EXPOSE_KEYBOARD_DURABLE_MARKER_SELINUX_CONTEXT) :
            write_payload_output_file(out_path, output, output_len)) {
        int saved_errno = errno;

        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, saved_errno);
        payload_acm_markerf("event=payload_list_dir_failed label=%s step=write errno=%d out=%s",
            label, saved_errno, out_path);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_list_dir_failed label=%s step=write errno=%d",
            label, saved_errno);
#endif
        for (i = 0; i < observed; i++) {
            free(names[i]);
        }
        return -1;
    }

    kmsgf("event=payload_list_dir line=%d label=%s path=%s entries=%zu observed=%zu durable=%d out=%s",
        line_number, label, path, count, observed, durable, out_path);
    payload_acm_markerf("event=payload_list_dir label=%s entries=%zu observed=%zu durable=%d",
        label, count, observed, durable);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_list_dir label=%s entries=%zu observed=%zu",
        label, count, observed);
#endif
    for (i = 0; i < observed; i++) {
        free(names[i]);
    }
    return 0;
}

static int cmd_list_dir_optional(int line_number, int argc, char **argv,
        int durable) {
    const char *label = argv[0];
    const char *path = argv[1];

    if (!path_exists_quiet(path)) {
        kmsgf("event=payload_list_dir_optional_missing line=%d label=%s path=%s",
            line_number, label, path);
        payload_acm_markerf("event=payload_list_dir_optional_missing label=%s path=%s",
            label, path);
        payload_hid_markerf("list_missing label=%s", label);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_list_dir_optional_missing label=%s",
            label);
#endif
        return 0;
    }
    return cmd_list_dir(line_number, argc, argv, durable);
}

// @ref LLP 0120#d3-display-up-per-lane - framedone debugging needs runtime SDE/DRM debugfs discovery without a crashing commit.
static int cmd_mount_debugfs(int line_number, char **argv) {
    const char *label = argv[0];
    const char *target = argv[1];
    int result = 0;
    int saved_errno = 0;
    const char *status = "ok";

    if (mkdir(target, 0755) != 0 && errno != EEXIST) {
        saved_errno = errno;
        status = "mkdir_failed";
        result = -1;
        goto out;
    }

    if (mount("debugfs", target, "debugfs", MS_NOSUID | MS_NODEV | MS_NOEXEC, "") != 0) {
        saved_errno = errno;
        if (saved_errno == EBUSY) {
            status = "busy";
            result = 0;
        } else {
            status = "mount_failed";
            result = -1;
        }
    }

out:
    kmsgf("event=payload_mount_debugfs line=%d label=%s target=%s result=%s errno=%d",
        line_number, label, target, status, saved_errno);
    payload_acm_markerf("event=payload_mount_debugfs label=%s result=%s errno=%d",
        label, status, saved_errno);
    payload_hid_markerf("mount_debugfs label=%s result=%s errno=%d",
        label, status, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_mount_debugfs label=%s result=%s errno=%d",
        label, status, saved_errno);
#endif
    return result;
}

// @ref LLP 0120#d3-display-up-per-lane - ftrace evidence needs tracefs mounted before the accepted DRM commit.
static int cmd_mount_tracefs(int line_number, char **argv) {
    const char *label = argv[0];
    const char *target = argv[1];
    int result = 0;
    int saved_errno = 0;
    const char *status = "ok";

    if (mkdir(target, 0755) != 0 && errno != EEXIST) {
        saved_errno = errno;
        status = "mkdir_failed";
        result = -1;
        goto out;
    }

    if (mount("tracefs", target, "tracefs", MS_NOSUID | MS_NODEV | MS_NOEXEC, "") != 0) {
        saved_errno = errno;
        if (saved_errno == EBUSY) {
            status = "busy";
            result = 0;
        } else {
            status = "mount_failed";
            result = -1;
        }
    }

out:
    kmsgf("event=payload_mount_tracefs line=%d label=%s target=%s result=%s errno=%d",
        line_number, label, target, status, saved_errno);
    payload_acm_markerf("event=payload_mount_tracefs label=%s result=%s errno=%d",
        label, status, saved_errno);
    payload_hid_markerf("mount_tracefs label=%s result=%s errno=%d",
        label, status, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_mount_tracefs label=%s result=%s errno=%d",
        label, status, saved_errno);
#endif
    return result;
}

// @ref LLP 0120#d3-display-up-per-lane - demura file discovery needs a bounded read-only persist mount from the stage0 payload.
static int cmd_mount_block_ro(int line_number, char **argv, int optional) {
    const char *label = argv[0];
    const char *source = argv[1];
    const char *target = argv[2];
    const char *fstype = argv[3];
    const char *data = strcmp(argv[4], "-") == 0 ? "" : argv[4];
    unsigned long flags = MS_RDONLY | MS_NOSUID | MS_NODEV | MS_NOEXEC;
    int result = 0;
    int saved_errno = 0;
    const char *status = "ok";

    if (mkdir(target, 0755) != 0 && errno != EEXIST) {
        saved_errno = errno;
        status = "mkdir_failed";
        result = -1;
        goto out;
    }

    if (mount(source, target, fstype, flags, data) != 0) {
        saved_errno = errno;
        if (saved_errno == EBUSY) {
            status = "busy";
            result = 0;
        } else {
            status = "mount_failed";
            result = optional ? 0 : -1;
        }
    }

out:
    kmsgf("event=payload_mount_block_ro line=%d label=%s source=%s target=%s fstype=%s result=%s errno=%d optional=%d",
        line_number, label, source, target, fstype, status, saved_errno, optional);
    payload_acm_markerf("event=payload_mount_block_ro label=%s fstype=%s result=%s errno=%d",
        label, fstype, status, saved_errno);
    payload_hid_markerf("mount_ro label=%s fs=%s result=%s errno=%d",
        label, fstype, status, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_mount_block_ro label=%s fs=%s result=%s errno=%d optional=%d",
        label, fstype, status, saved_errno, optional);
#endif
    return result;
}

// Map one reviewed byte range of a physical partition through a read-only,
// autoclearing loop device, then mount that exact range as EROFS. This is for
// observing Android logical partitions before first-stage init has created
// device-mapper nodes; the backing block device is never opened writable.
// @ref LLP 0157#1-tappable-counter-with-haptic-feedback - acquire the exact
// stock RT6010 config without booting stock userspace or writing storage.
static int cmd_mount_block_range_erofs_ro(int line_number, char **argv) {
    const char *label = argv[0];
    const char *source = argv[1];
    const char *loop_path = argv[4];
    const char *target = argv[5];
    struct loop_info64 info;
    struct loop_info64 existing;
    struct stat source_stat;
    struct stat loop_stat;
    off_t offset = 0;
    off_t size = 0;
    int source_fd = -1;
    int loop_fd = -1;
    int loop_attached = 0;
    int loop_status;
    int result = -1;
    int saved_errno = 0;
    const char *status = "invalid";
    size_t loop_prefix_len = strlen("/dev/block/loop");
    size_t index;
    unsigned long flags = MS_RDONLY | MS_NOSUID | MS_NODEV | MS_NOEXEC;

    if (parse_offset(argv[2], &offset) != 0 || offset < 0 ||
            parse_offset(argv[3], &size) != 0 || size <= 0 ||
            (offset % 512) != 0 || (size % 512) != 0 ||
            strncmp(loop_path, "/dev/block/loop", loop_prefix_len) != 0 ||
            loop_path[loop_prefix_len] == '\0') {
        errno = EINVAL;
        saved_errno = errno;
        goto out;
    }
    for (index = loop_prefix_len; loop_path[index] != '\0'; index++) {
        if (loop_path[index] < '0' || loop_path[index] > '9') {
            errno = EINVAL;
            saved_errno = errno;
            goto out;
        }
    }
    if (mkdir(target, 0755) != 0 && errno != EEXIST) {
        saved_errno = errno;
        status = "mkdir_failed";
        goto out;
    }

    source_fd = open(source, O_RDONLY | O_CLOEXEC);
    if (source_fd < 0) {
        saved_errno = errno;
        status = "source_open_failed";
        goto out;
    }
    if (fstat(source_fd, &source_stat) != 0) {
        saved_errno = errno;
        status = "source_stat_failed";
        goto out;
    }
    if (!S_ISBLK(source_stat.st_mode)) {
        saved_errno = ENOTBLK;
        status = "source_not_block";
        goto out;
    }
    loop_fd = open(loop_path, O_RDWR | O_CLOEXEC);
    if (loop_fd < 0) {
        saved_errno = errno;
        status = "loop_open_failed";
        goto out;
    }
    if (fstat(loop_fd, &loop_stat) != 0) {
        saved_errno = errno;
        status = "loop_stat_failed";
        goto out;
    }
    if (!S_ISBLK(loop_stat.st_mode)) {
        saved_errno = ENOTBLK;
        status = "loop_not_block";
        goto out;
    }
    memset(&existing, 0, sizeof(existing));
    errno = 0;
    loop_status = ioctl(loop_fd, LOOP_GET_STATUS64, &existing);
    if (loop_status == 0 || errno != ENXIO) {
        saved_errno = loop_status == 0 ? EBUSY : errno;
        status = "loop_not_free";
        goto out;
    }
    if (ioctl(loop_fd, LOOP_SET_FD, source_fd) != 0) {
        saved_errno = errno;
        status = "loop_set_fd_failed";
        goto out;
    }
    loop_attached = 1;

    memset(&info, 0, sizeof(info));
    info.lo_offset = (uint64_t)offset;
    info.lo_sizelimit = (uint64_t)size;
    info.lo_flags = LO_FLAGS_READ_ONLY | LO_FLAGS_AUTOCLEAR;
    (void)snprintf((char *)info.lo_file_name, LO_NAME_SIZE, "%s", source);
    if (ioctl(loop_fd, LOOP_SET_STATUS64, &info) != 0) {
        saved_errno = errno;
        status = "loop_set_status_failed";
        goto out;
    }
    if (mount(loop_path, target, "erofs", flags, "") != 0) {
        saved_errno = errno;
        status = "mount_failed";
        goto out;
    }
    status = "ok";
    result = 0;

out:
    if (result != 0 && loop_attached && loop_fd >= 0) {
        (void)ioctl(loop_fd, LOOP_CLR_FD, 0);
    }
    if (loop_fd >= 0) {
        (void)close(loop_fd);
    }
    if (source_fd >= 0) {
        (void)close(source_fd);
    }
    kmsgf("event=payload_mount_block_range_erofs_ro line=%d label=%s source=%s offset=%lld size=%lld loop=%s target=%s result=%s errno=%d",
        line_number, label, source, (long long)offset, (long long)size,
        loop_path, target, status, saved_errno);
    payload_acm_markerf("event=payload_mount_block_range_erofs_ro label=%s source=%s offset=%lld size=%lld loop=%s result=%s errno=%d",
        label, source, (long long)offset, (long long)size, loop_path,
        status, saved_errno);
    return result;
}

// @ref LLP 0120#evidence-channel - cmd_write_file_text writes via O_WRONLY|O_TRUNC for sysfs nodes; this variant creates the file with O_CREAT for evidence files on real filesystems.
static int cmd_write_file_create_text(int line_number, char **argv) {
    const char *label = argv[0];
    const char *path = argv[1];
    const char *value = argv[2];
    size_t length = strlen(value);

    if (write_file(path, value, length) != 0) {
        int saved_errno = errno;

        kmsgf("event=payload_write_file_create_text_failed line=%d label=%s path=%s errno=%d value=%s",
            line_number, label, path, saved_errno, value);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_write_file_create_text_failed label=%s errno=%d", label, saved_errno);
#endif
        return -1;
    }

    kmsgf("event=payload_write_file_create_text line=%d label=%s path=%s bytes=%zu",
        line_number, label, path, length);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_write_file_create_text label=%s bytes=%zu", label, length);
#endif
    return 0;
}

// @ref LLP 0128#candidate-payload-rule - Clear USB-host diagnostics need a
// readable metadata marker before long waits that may return through fastboot.
static int cmd_write_file_durable_text(int line_number, char **argv) {
    const char *label = argv[0];
    const char *path = argv[1];
    const char *value = argv[2];
    size_t length = strlen(value);

    if (write_regular_file_atomic(path, value, length, 0644, 1000, 1000,
                EXPOSE_KEYBOARD_DURABLE_MARKER_SELINUX_CONTEXT) != 0) {
        int saved_errno = errno;

        kmsgf("event=payload_write_file_durable_text_failed line=%d label=%s path=%s errno=%d value=%s",
            line_number, label, path, saved_errno, value);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_write_file_durable_text_failed label=%s errno=%d",
            label, saved_errno);
#endif
        return -1;
    }

    kmsgf("event=payload_write_file_durable_text line=%d label=%s path=%s bytes=%zu",
        line_number, label, path, length);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_write_file_durable_text label=%s bytes=%zu",
        label, length);
#endif
    return 0;
}

// Ensure each intermediate directory of `path` exists (mkdir -p semantics).
// Operates only on the parent of `path` — the leaf is the file the caller is
// about to write. EEXIST is silently fine.
static int dump_sysfs_mkdir_parents(const char *path) {
    char buf[PATH_MAX];
    size_t len;
    size_t i;

    len = strlen(path);
    if (len == 0 || len >= sizeof(buf)) {
        errno = ENAMETOOLONG;
        return -1;
    }
    memcpy(buf, path, len + 1);
    // Trim final segment so we mkdir parents only.
    while (len > 0 && buf[len - 1] != '/') {
        len--;
    }
    if (len > 0) {
        buf[len - 1] = '\0';
    } else {
        return 0;
    }

    for (i = 1; buf[i] != '\0'; i++) {
        if (buf[i] == '/') {
            buf[i] = '\0';
            if (mkdir(buf, 0755) != 0 && errno != EEXIST) {
                return -1;
            }
            buf[i] = '/';
        }
    }
    if (mkdir(buf, 0755) != 0 && errno != EEXIST) {
        return -1;
    }
    return 0;
}

// @ref LLP 0130#pixel-d4-displayport-altmode-clear - Pixel stage0 has no shell-readable evidence channel for ad-hoc sysfs values during typec-stock-role runs; this command snapshots a sysfs read into the /metadata/aconfig tree so it survives a stock restore boot.
static int cmd_dump_sysfs_to_durable(int line_number, char **argv,
        int optional) {
    const char *label = argv[0];
    const char *src = argv[1];
    const char *dst = argv[2];
    size_t max_bytes;
    char buffer[4096];
    char failure_marker[256];
    int fd;
    ssize_t read_len;
    int saved_errno;

    if (parse_size(argv[3], &max_bytes, sizeof(buffer) - 1) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=dump-sysfs-to-durable label=%s",
            line_number, label);
        return optional ? 0 : -1;
    }

    if (dump_sysfs_mkdir_parents(dst) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_dump_sysfs_to_durable_mkdir_failed line=%d label=%s dst=%s errno=%d",
            line_number, label, dst, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_dump_sysfs_to_durable_mkdir_failed label=%s errno=%d",
            label, saved_errno);
#endif
        // Continue anyway — the write will fail loudly if dirs really are missing.
    }

    fd = open(src, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        saved_errno = errno;
        size_t mlen = (size_t)snprintf(failure_marker, sizeof(failure_marker),
            "label=%s\nsrc=%s\nopen_errno=%d\n", label, src, saved_errno);
        if (mlen >= sizeof(failure_marker)) {
            mlen = sizeof(failure_marker) - 1;
        }
        (void)write_regular_file_atomic(dst, failure_marker, mlen, 0644,
            1000, 1000, EXPOSE_KEYBOARD_DURABLE_MARKER_SELINUX_CONTEXT);
        kmsgf("event=payload_dump_sysfs_to_durable_open_failed line=%d label=%s src=%s errno=%d",
            line_number, label, src, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_dump_sysfs_to_durable_open_failed label=%s errno=%d",
            label, saved_errno);
#endif
        return optional ? 0 : -1;
    }

    read_len = read(fd, buffer, max_bytes);
    saved_errno = (read_len < 0) ? errno : 0;
    (void)close(fd);
    if (read_len < 0) {
        size_t mlen = (size_t)snprintf(failure_marker, sizeof(failure_marker),
            "label=%s\nsrc=%s\nread_errno=%d\n", label, src, saved_errno);
        if (mlen >= sizeof(failure_marker)) {
            mlen = sizeof(failure_marker) - 1;
        }
        (void)write_regular_file_atomic(dst, failure_marker, mlen, 0644,
            1000, 1000, EXPOSE_KEYBOARD_DURABLE_MARKER_SELINUX_CONTEXT);
        kmsgf("event=payload_dump_sysfs_to_durable_read_failed line=%d label=%s src=%s errno=%d",
            line_number, label, src, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_dump_sysfs_to_durable_read_failed label=%s errno=%d",
            label, saved_errno);
#endif
        return optional ? 0 : -1;
    }

    sanitize_text(buffer, (size_t)read_len);

    if (write_regular_file_atomic(dst, buffer, (size_t)read_len, 0644,
            1000, 1000,
            EXPOSE_KEYBOARD_DURABLE_MARKER_SELINUX_CONTEXT) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_dump_sysfs_to_durable_write_failed line=%d label=%s dst=%s errno=%d bytes=%zd",
            line_number, label, dst, saved_errno, read_len);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_dump_sysfs_to_durable_write_failed label=%s errno=%d",
            label, saved_errno);
#endif
        return optional ? 0 : -1;
    }

    kmsgf("event=payload_dump_sysfs_to_durable line=%d label=%s src=%s dst=%s bytes=%zd",
        line_number, label, src, dst, read_len);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_dump_sysfs_to_durable label=%s bytes=%zd",
        label, read_len);
#endif
    return 0;
}

// @ref LLP 0120#evidence-channel - large diagnostic reports must survive Clear ACM/PMSG loss as shell-readable metadata files.
static int cmd_copy_file_to_durable(int line_number, char **argv,
        int optional) {
    const char *label = argv[0];
    const char *src = argv[1];
    const char *dst = argv[2];
    size_t max_bytes;
    char *buffer = 0;
    char failure_marker[256];
    size_t used = 0;
    int fd = -1;
    int saved_errno = 0;
    int result = optional ? 0 : -1;

    if (parse_size(argv[3], &max_bytes, EXPOSE_DRM_PANEL_REPORT_MAX_BYTES) != 0 ||
            max_bytes == 0) {
        kmsgf("event=payload_arg_failed line=%d command=copy-file-to-durable label=%s",
            line_number, label);
        return optional ? 0 : -1;
    }

    if (dump_sysfs_mkdir_parents(dst) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_copy_file_to_durable_mkdir_failed line=%d label=%s dst=%s errno=%d",
            line_number, label, dst, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_copy_file_to_durable_mkdir_failed label=%s errno=%d",
            label, saved_errno);
#endif
    }

    buffer = (char *)malloc(max_bytes + 1);
    if (buffer == 0) {
        saved_errno = errno;
        kmsgf("event=payload_copy_file_to_durable_alloc_failed line=%d label=%s bytes=%zu errno=%d",
            line_number, label, max_bytes, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_copy_file_to_durable_alloc_failed label=%s errno=%d",
            label, saved_errno);
#endif
        return optional ? 0 : -1;
    }

    fd = open(src, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        saved_errno = errno;
        size_t mlen = (size_t)snprintf(failure_marker, sizeof(failure_marker),
            "label=%s\nsrc=%s\nopen_errno=%d\n", label, src, saved_errno);
        if (mlen >= sizeof(failure_marker)) {
            mlen = sizeof(failure_marker) - 1;
        }
        (void)write_regular_file_atomic(dst, failure_marker, mlen, 0644,
            1000, 1000, EXPOSE_KEYBOARD_DURABLE_MARKER_SELINUX_CONTEXT);
        kmsgf("event=payload_copy_file_to_durable_open_failed line=%d label=%s src=%s errno=%d",
            line_number, label, src, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_copy_file_to_durable_open_failed label=%s errno=%d",
            label, saved_errno);
#endif
        goto out;
    }

    while (used < max_bytes) {
        ssize_t read_len = read(fd, buffer + used, max_bytes - used);

        if (read_len < 0) {
            if (errno == EINTR) {
                continue;
            }
            saved_errno = errno;
            size_t mlen = (size_t)snprintf(failure_marker, sizeof(failure_marker),
                "label=%s\nsrc=%s\nread_errno=%d\nbytes_before_error=%zu\n",
                label, src, saved_errno, used);
            if (mlen >= sizeof(failure_marker)) {
                mlen = sizeof(failure_marker) - 1;
            }
            (void)write_regular_file_atomic(dst, failure_marker, mlen, 0644,
                1000, 1000, EXPOSE_KEYBOARD_DURABLE_MARKER_SELINUX_CONTEXT);
            kmsgf("event=payload_copy_file_to_durable_read_failed line=%d label=%s src=%s errno=%d bytes=%zu",
                line_number, label, src, saved_errno, used);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_copy_file_to_durable_read_failed label=%s errno=%d bytes=%zu",
                label, saved_errno, used);
#endif
            goto out;
        }
        if (read_len == 0) {
            break;
        }
        used += (size_t)read_len;
    }

    buffer[used] = '\0';
    sanitize_text(buffer, (ssize_t)used);
    if (write_regular_file_atomic(dst, buffer, used, 0644, 1000, 1000,
            EXPOSE_KEYBOARD_DURABLE_MARKER_SELINUX_CONTEXT) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_copy_file_to_durable_write_failed line=%d label=%s dst=%s errno=%d bytes=%zu",
            line_number, label, dst, saved_errno, used);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_copy_file_to_durable_write_failed label=%s errno=%d bytes=%zu",
            label, saved_errno, used);
#endif
        goto out;
    }

    result = 0;
    kmsgf("event=payload_copy_file_to_durable line=%d label=%s src=%s dst=%s bytes=%zu truncated=%d",
        line_number, label, src, dst, used, used == max_bytes ? 1 : 0);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_copy_file_to_durable label=%s bytes=%zu truncated=%d",
        label, used, used == max_bytes ? 1 : 0);
#endif

out:
    if (fd >= 0) {
        (void)close(fd);
    }
    free(buffer);
    return result;
}

// @ref LLP 0120#required - D6 metadata rootfs needs a binary-safe BusyBox copy; the text durable-copy helper intentionally sanitizes output for logs.
static int cmd_copy_file_raw_to_durable(int line_number, char **argv,
        int optional) {
    const char *label = argv[0];
    const char *src = argv[1];
    const char *dst = argv[2];
    size_t max_bytes;
    char *buffer = 0;
    size_t used = 0;
    int fd = -1;
    int saved_errno = 0;
    int result = optional ? 0 : -1;

    if (parse_size(argv[3], &max_bytes, EXPOSE_D6_ROOTFS_COPY_MAX_BYTES) != 0 ||
            max_bytes == 0) {
        kmsgf("event=payload_arg_failed line=%d command=copy-file-raw-to-durable label=%s",
            line_number, label);
        return optional ? 0 : -1;
    }

    if (dump_sysfs_mkdir_parents(dst) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_copy_file_raw_to_durable_mkdir_failed line=%d label=%s dst=%s errno=%d",
            line_number, label, dst, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_copy_file_raw_to_durable_mkdir_failed label=%s errno=%d",
            label, saved_errno);
#endif
        return optional ? 0 : -1;
    }

    buffer = (char *)malloc(max_bytes);
    if (buffer == 0) {
        saved_errno = errno;
        kmsgf("event=payload_copy_file_raw_to_durable_alloc_failed line=%d label=%s bytes=%zu errno=%d",
            line_number, label, max_bytes, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_copy_file_raw_to_durable_alloc_failed label=%s errno=%d",
            label, saved_errno);
#endif
        return optional ? 0 : -1;
    }

    fd = open(src, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        saved_errno = errno;
        kmsgf("event=payload_copy_file_raw_to_durable_open_failed line=%d label=%s src=%s errno=%d",
            line_number, label, src, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_copy_file_raw_to_durable_open_failed label=%s errno=%d",
            label, saved_errno);
#endif
        goto out;
    }

    while (used < max_bytes) {
        ssize_t read_len = read(fd, buffer + used, max_bytes - used);

        if (read_len < 0) {
            if (errno == EINTR) {
                continue;
            }
            saved_errno = errno;
            kmsgf("event=payload_copy_file_raw_to_durable_read_failed line=%d label=%s src=%s errno=%d bytes=%zu",
                line_number, label, src, saved_errno, used);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_copy_file_raw_to_durable_read_failed label=%s errno=%d bytes=%zu",
                label, saved_errno, used);
#endif
            goto out;
        }
        if (read_len == 0) {
            break;
        }
        used += (size_t)read_len;
    }

    if (used == max_bytes) {
        char extra;
        ssize_t read_len;

        do {
            read_len = read(fd, &extra, 1);
        } while (read_len < 0 && errno == EINTR);
        if (read_len != 0) {
            saved_errno = read_len < 0 ? errno : ENOSPC;
            kmsgf("event=payload_copy_file_raw_to_durable_oversize line=%d label=%s src=%s errno=%d max=%zu",
                line_number, label, src, saved_errno, max_bytes);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_copy_file_raw_to_durable_oversize label=%s errno=%d max=%zu",
                label, saved_errno, max_bytes);
#endif
            goto out;
        }
    }

    if (write_regular_file_atomic(dst, buffer, used, 0644, 1000, 1000,
            EXPOSE_KEYBOARD_DURABLE_MARKER_SELINUX_CONTEXT) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_copy_file_raw_to_durable_write_failed line=%d label=%s dst=%s errno=%d bytes=%zu",
            line_number, label, dst, saved_errno, used);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_copy_file_raw_to_durable_write_failed label=%s errno=%d bytes=%zu",
            label, saved_errno, used);
#endif
        goto out;
    }

    result = 0;
    kmsgf("event=payload_copy_file_raw_to_durable line=%d label=%s src=%s dst=%s bytes=%zu",
        line_number, label, src, dst, used);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_copy_file_raw_to_durable label=%s bytes=%zu",
        label, used);
#endif

out:
    if (fd >= 0) {
        (void)close(fd);
    }
    free(buffer);
    return result;
}

// @ref LLP 0120#evidence-channel - pink/Windows pmsg/pstore retention is the documented weak spot; mount /metadata r/w from stage0 so the probe can leave a shell-readable evidence file behind.
static int cmd_mount_block_rw(int line_number, char **argv, int optional) {
    const char *label = argv[0];
    const char *source = argv[1];
    const char *target = argv[2];
    const char *fstype = argv[3];
    const char *data = strcmp(argv[4], "-") == 0 ? "" : argv[4];
    unsigned long flags = MS_NOSUID | MS_NODEV | MS_NOEXEC;
    int result = 0;
    int saved_errno = 0;
    const char *status = "ok";

    if (mkdir(target, 0755) != 0 && errno != EEXIST) {
        saved_errno = errno;
        status = "mkdir_failed";
        result = -1;
        goto out;
    }

    if (mount(source, target, fstype, flags, data) != 0) {
        saved_errno = errno;
        if (saved_errno == EBUSY) {
            status = "busy";
            result = 0;
        } else {
            status = "mount_failed";
            result = optional ? 0 : -1;
        }
    }

out:
    kmsgf("event=payload_mount_block_rw line=%d label=%s source=%s target=%s fstype=%s result=%s errno=%d optional=%d",
        line_number, label, source, target, fstype, status, saved_errno, optional);
    payload_acm_markerf("event=payload_mount_block_rw label=%s fstype=%s result=%s errno=%d",
        label, fstype, status, saved_errno);
    payload_hid_markerf("mount_rw label=%s fs=%s result=%s errno=%d",
        label, fstype, status, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_mount_block_rw label=%s fs=%s result=%s errno=%d optional=%d",
        label, fstype, status, saved_errno, optional);
#endif
    return result;
}

// @ref LLP 0162#72-marker-protocol-per-llp-0107-evidence-discipline - dry and
// mark must share the same rw-capable metadata mount path without a second rw mount.
static int cmd_remount_path(int line_number, char **argv, int rw) {
    const char *label = argv[0];
    const char *target = argv[1];
    const char *mode = rw ? "rw" : "ro";
    unsigned long flags = MS_REMOUNT | MS_NOSUID | MS_NODEV | MS_NOEXEC;
    int result = 0;
    int saved_errno = 0;
    const char *status = "ok";

    if (!rw) {
        flags |= MS_RDONLY;
    }

    if (mount(NULL, target, NULL, flags, "") != 0) {
        saved_errno = errno;
        status = "remount_failed";
        result = -1;
    }

    kmsgf("event=payload_remount_path line=%d label=%s target=%s mode=%s result=%s errno=%d",
        line_number, label, target, mode, status, saved_errno);
    payload_acm_markerf("event=payload_remount_path label=%s target=%s mode=%s result=%s errno=%d",
        label, target, mode, status, saved_errno);
    payload_hid_markerf("remount_path label=%s target=%s mode=%s result=%s errno=%d",
        label, target, mode, status, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_remount_path label=%s target=%s mode=%s result=%s errno=%d",
        label, target, mode, status, saved_errno);
#endif
    return result;
}

static int cmd_umount_path(int line_number, char **argv, int optional) {
    const char *label = argv[0];
    const char *target = argv[1];
    int result = 0;
    int saved_errno = 0;
    const char *status = "ok";

    if (umount2(target, 0) != 0) {
        saved_errno = errno;
        status = "umount_failed";
        result = optional ? 0 : -1;
    }

    kmsgf("event=payload_umount line=%d label=%s target=%s result=%s errno=%d optional=%d",
        line_number, label, target, status, saved_errno, optional);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_umount label=%s result=%s errno=%d", label, status, saved_errno);
#endif
    return result;
}

static int cmd_chmod_path(int line_number, char **argv, int optional) {
    const char *label = argv[0];
    const char *path = argv[1];
    const char *mode_str = argv[2];
    char *endptr = NULL;
    long mode = strtol(mode_str, &endptr, 8);
    int result = 0;
    int saved_errno = 0;
    const char *status = "ok";

    if (endptr == mode_str || *endptr != '\0' || mode < 0 || mode > 07777) {
        kmsgf("event=payload_chmod_failed line=%d label=%s path=%s mode=%s reason=parse",
            line_number, label, path, mode_str);
        return optional ? 0 : -1;
    }

    if (chmod(path, (mode_t)mode) != 0) {
        saved_errno = errno;
        status = "chmod_failed";
        result = optional ? 0 : -1;
    }

    kmsgf("event=payload_chmod line=%d label=%s path=%s mode=%lo result=%s errno=%d optional=%d",
        line_number, label, path, mode, status, saved_errno, optional);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_chmod label=%s mode=%lo result=%s errno=%d", label, mode, status, saved_errno);
#endif
    return result;
}

static int cmd_chown_path(int line_number, char **argv, int optional) {
    const char *label = argv[0];
    const char *path = argv[1];
    long uid = strtol(argv[2], NULL, 10);
    long gid = strtol(argv[3], NULL, 10);
    int result = 0;
    int saved_errno = 0;
    const char *status = "ok";

    if (chown(path, (uid_t)uid, (gid_t)gid) != 0) {
        saved_errno = errno;
        status = "chown_failed";
        result = optional ? 0 : -1;
    }

    kmsgf("event=payload_chown line=%d label=%s path=%s uid=%ld gid=%ld result=%s errno=%d optional=%d",
        line_number, label, path, uid, gid, status, saved_errno, optional);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_chown label=%s uid=%ld gid=%ld result=%s errno=%d",
        label, uid, gid, status, saved_errno);
#endif
    return result;
}

static int cmd_stat(int line_number, char **argv) {
    const char *label = argv[0];
    const char *path = argv[1];
    struct stat st;

    if (stat(path, &st) != 0) {
        int saved_errno = errno;

        kmsgf("event=payload_stat_failed line=%d label=%s path=%s errno=%d",
            line_number, label, path, saved_errno);
        payload_acm_markerf("event=payload_stat_failed label=%s errno=%d path=%s",
            label, saved_errno, path);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_stat_failed label=%s errno=%d",
            label, saved_errno);
#endif
        return -1;
    }

    kmsgf("event=payload_stat line=%d label=%s path=%s mode=%o is_dir=%d is_reg=%d is_block=%d major=%u minor=%u size=%lld",
        line_number, label, path, st.st_mode & 0177777,
        S_ISDIR(st.st_mode) ? 1 : 0, S_ISREG(st.st_mode) ? 1 : 0,
        S_ISBLK(st.st_mode) ? 1 : 0,
        (unsigned int)major(st.st_rdev), (unsigned int)minor(st.st_rdev),
        (long long)st.st_size);
    payload_acm_markerf("event=payload_stat label=%s mode=%o dir=%d reg=%d blk=%d size=%lld path=%s",
        label, st.st_mode & 0177777, S_ISDIR(st.st_mode) ? 1 : 0,
        S_ISREG(st.st_mode) ? 1 : 0, S_ISBLK(st.st_mode) ? 1 : 0,
        (long long)st.st_size, path);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_stat label=%s mode=%o dir=%d reg=%d blk=%d sz=%lld",
        label, st.st_mode & 0177777, S_ISDIR(st.st_mode) ? 1 : 0,
        S_ISREG(st.st_mode) ? 1 : 0, S_ISBLK(st.st_mode) ? 1 : 0,
        (long long)st.st_size);
#endif
    return 0;
}

static int cmd_stat_optional(int line_number, char **argv) {
    const char *label = argv[0];
    const char *path = argv[1];

    if (!path_exists_quiet(path)) {
        kmsgf("event=payload_stat_optional_missing line=%d label=%s path=%s",
            line_number, label, path);
        payload_acm_markerf("event=payload_stat_optional_missing label=%s path=%s",
            label, path);
        payload_hid_markerf("stat_missing label=%s", label);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_stat_optional_missing label=%s", label);
#endif
        return 0;
    }
    return cmd_stat(line_number, argv);
}

static int cmd_readlink_path(int line_number, char **argv, int optional) {
    const char *label = argv[0];
    const char *path = argv[1];
    const char *out_path = argv[2];
    size_t max_bytes;
    char target[MAX_IO_BYTES + 1];
    ssize_t target_len;

    if (parse_size(argv[3], &max_bytes, MAX_IO_BYTES) != 0 || max_bytes == 0) {
        kmsgf("event=payload_arg_failed line=%d command=readlink",
            line_number);
        return -1;
    }

    target_len = readlink(path, target, max_bytes);
    if (target_len < 0) {
        int saved_errno = errno;

        if (optional && (saved_errno == ENOENT || saved_errno == ENOTDIR)) {
            kmsgf("event=payload_readlink_optional_missing line=%d label=%s path=%s",
                line_number, label, path);
            payload_acm_markerf("event=payload_readlink_optional_missing label=%s path=%s",
                label, path);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_readlink_optional_missing label=%s",
                label);
#endif
            return 0;
        }
        kmsgf("event=payload_readlink_failed line=%d label=%s path=%s errno=%d",
            line_number, label, path, saved_errno);
        payload_acm_markerf("event=payload_readlink_failed label=%s errno=%d path=%s",
            label, saved_errno, path);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_readlink_failed label=%s errno=%d",
            label, saved_errno);
#endif
        return optional ? 0 : -1;
    }
    target[target_len] = '\0';
    sanitize_text(target, target_len);

    if (write_payload_output_file(out_path, target, (size_t)target_len) != 0) {
        int saved_errno = errno;

        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, saved_errno);
        payload_acm_markerf("event=payload_readlink_failed label=%s step=write errno=%d out=%s",
            label, saved_errno, out_path);
        return -1;
    }

    kmsgf("event=payload_readlink line=%d label=%s path=%s bytes=%zd target=%s out=%s",
        line_number, label, path, target_len, target, out_path);
    payload_acm_markerf("event=payload_readlink label=%s bytes=%zd target=%s path=%s",
        label, target_len, target, path);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_readlink label=%s target=%.160s", label, target);
#endif
    return 0;
}

struct find_file_string_context {
    const char *label;
    const char *needle;
    size_t needle_len;
    size_t max_hits;
    size_t max_depth;
    size_t max_file_bytes;
    size_t hits;
    size_t output_len;
    int truncated;
    char output[MAX_IO_BYTES + 1];
};

struct find_path_name_context {
    const char *label;
    const char *root;
    const char *needle;
    size_t root_len;
    size_t needle_len;
    size_t max_hits;
    size_t max_depth;
    size_t hits;
    size_t dirs;
    size_t nodes;
    size_t output_len;
    int truncated;
    char output[MAX_IO_BYTES + 1];
};

static int bytes_contain_string(const unsigned char *haystack, ssize_t haystack_len,
        const char *needle, size_t needle_len) {
    ssize_t i;

    if (needle_len == 0 || haystack_len < 0 ||
            (size_t)haystack_len < needle_len) {
        return 0;
    }
    for (i = 0; i <= haystack_len - (ssize_t)needle_len; i++) {
        if (memcmp(haystack + i, needle, needle_len) == 0) {
            return 1;
        }
    }
    return 0;
}

static int ascii_lower(int value) {
    if (value >= 'A' && value <= 'Z') {
        return value - 'A' + 'a';
    }
    return value;
}

static int bytes_contain_string_ci(const unsigned char *haystack,
        ssize_t haystack_len, const char *needle, size_t needle_len) {
    ssize_t i;
    size_t j;

    if (needle_len == 0 || haystack_len < 0 ||
            (size_t)haystack_len < needle_len) {
        return 0;
    }
    for (i = 0; i <= haystack_len - (ssize_t)needle_len; i++) {
        for (j = 0; j < needle_len; j++) {
            if (ascii_lower(haystack[i + (ssize_t)j]) !=
                    ascii_lower((unsigned char)needle[j])) {
                break;
            }
        }
        if (j == needle_len) {
            return 1;
        }
    }
    return 0;
}

static const char *find_path_name_relative_path(
        const struct find_path_name_context *ctx, const char *path) {
    if (ctx->root_len > 0 && strncmp(path, ctx->root, ctx->root_len) == 0) {
        if (path[ctx->root_len] == '/') {
            return path + ctx->root_len + 1;
        }
        if (path[ctx->root_len] == '\0') {
            return ".";
        }
    }
    return path;
}

static void find_path_name_append_output(struct find_path_name_context *ctx,
        const char *path, const struct stat *st) {
    const char *relative_path = find_path_name_relative_path(ctx, path);
    char type = '?';
    int written;

    if (S_ISDIR(st->st_mode)) {
        type = 'd';
    } else if (S_ISREG(st->st_mode)) {
        type = 'f';
    } else if (S_ISLNK(st->st_mode)) {
        type = 'l';
    }

    if (ctx->output_len >= MAX_IO_BYTES) {
        ctx->truncated = 1;
        return;
    }
    written = snprintf(ctx->output + ctx->output_len,
        sizeof(ctx->output) - ctx->output_len, "%c\t%s\n", type, path);
    if (written < 0) {
        ctx->truncated = 1;
        return;
    }
    if ((size_t)written >= sizeof(ctx->output) - ctx->output_len) {
        ctx->output_len = MAX_IO_BYTES;
        ctx->output[MAX_IO_BYTES] = '\0';
        ctx->truncated = 1;
        return;
    }
    ctx->output_len += (size_t)written;

    kmsgf("event=payload_find_path_name_hit label=%s idx=%zu type=%c path=%s",
        ctx->label, ctx->hits, type, path);
    payload_acm_markerf("event=payload_find_path_name_hit label=%s idx=%zu type=%c path=%.220s",
        ctx->label, ctx->hits, type, path);
    payload_hid_markerf("ph l=%s i=%zu d=%.38s",
        ctx->label, ctx->hits, relative_path);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_find_path_name_hit label=%s idx=%zu path=%.120s",
        ctx->label, ctx->hits, relative_path);
#endif
}

static void find_path_name_walk(struct find_path_name_context *ctx,
        const char *path, size_t depth) {
    DIR *dir;
    struct dirent *entry;
    struct stat st;
    const char *base;

    if (ctx->hits >= ctx->max_hits ||
            (depth == 0 ? stat(path, &st) : lstat(path, &st)) != 0) {
        return;
    }

    ctx->nodes++;
    base = strrchr(path, '/');
    base = base == 0 ? path : base + 1;
    if (bytes_contain_string_ci((const unsigned char *)base,
                (ssize_t)strlen(base), ctx->needle, ctx->needle_len)) {
        find_path_name_append_output(ctx, path, &st);
        ctx->hits++;
        if (ctx->hits >= ctx->max_hits) {
            return;
        }
    }

    if (!S_ISDIR(st.st_mode) || depth >= ctx->max_depth) {
        return;
    }

    dir = opendir(path);
    if (dir == 0) {
        return;
    }
    ctx->dirs++;
    while ((entry = readdir(dir)) != 0 && ctx->hits < ctx->max_hits) {
        char child[PATH_MAX];

        if (strcmp(entry->d_name, ".") == 0 ||
                strcmp(entry->d_name, "..") == 0) {
            continue;
        }
        if (snprintf(child, sizeof(child), "%s/%s", path, entry->d_name) >=
                (int)sizeof(child)) {
            ctx->truncated = 1;
            continue;
        }
        find_path_name_walk(ctx, child, depth + 1);
    }
    (void)closedir(dir);
}

// @ref LLP 0120#d3-display-up-per-lane - RM69260 refresh-command extraction needs same-boot DT path discovery before trying debugfs tx writes.
static int cmd_find_path_name(int line_number, char **argv, int optional) {
    const char *label = argv[0];
    const char *root = argv[1];
    const char *needle = argv[2];
    const char *out_path = argv[5];
    struct find_path_name_context ctx;
    size_t max_hits;
    size_t max_depth;

    if (parse_size(argv[3], &max_hits, MAX_FIND_HITS) != 0 ||
            parse_size(argv[4], &max_depth, MAX_FIND_DEPTH) != 0 ||
            max_hits == 0 || max_depth == 0 || needle[0] == '\0') {
        kmsgf("event=payload_arg_failed line=%d command=find-path-name",
            line_number);
        return optional ? 0 : -1;
    }
    if (!path_exists_quiet(root)) {
        if (optional) {
            kmsgf("event=payload_find_path_name_optional_missing line=%d label=%s root=%s",
                line_number, label, root);
            payload_acm_markerf("event=payload_find_path_name_optional_missing label=%s root=%s",
                label, root);
            payload_hid_markerf("path_missing l=%s", label);
            return 0;
        }
        kmsgf("event=payload_find_path_name_failed line=%d label=%s root=%s step=root",
            line_number, label, root);
        return -1;
    }

    memset(&ctx, 0, sizeof(ctx));
    ctx.label = label;
    ctx.root = root;
    ctx.root_len = strlen(root);
    ctx.needle = needle;
    ctx.needle_len = strlen(needle);
    ctx.max_hits = max_hits;
    ctx.max_depth = max_depth;
    find_path_name_walk(&ctx, root, 0);
    if (ctx.output_len == 0) {
        ctx.output_len = (size_t)snprintf(ctx.output, sizeof(ctx.output),
            "hits=0 needle=%s root=%s nodes=%zu dirs=%zu\n",
            needle, root, ctx.nodes, ctx.dirs);
        if (ctx.output_len >= sizeof(ctx.output)) {
            ctx.output_len = sizeof(ctx.output) - 1;
            ctx.truncated = 1;
        }
    }

    if (write_payload_output_file(out_path, ctx.output, ctx.output_len) != 0) {
        int saved_errno = errno;

        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, saved_errno);
        payload_acm_markerf("event=payload_find_path_name_failed label=%s step=write errno=%d out=%s",
            label, saved_errno, out_path);
        return optional ? 0 : -1;
    }

    kmsgf("event=payload_find_path_name line=%d label=%s root=%s needle=%s hits=%zu nodes=%zu dirs=%zu max_hits=%zu max_depth=%zu truncated=%d out=%s",
        line_number, label, root, needle, ctx.hits, ctx.nodes, ctx.dirs,
        max_hits, max_depth, ctx.truncated, out_path);
    payload_acm_markerf("event=payload_find_path_name label=%s root=%s needle=%s hits=%zu nodes=%zu dirs=%zu truncated=%d",
        label, root, needle, ctx.hits, ctx.nodes, ctx.dirs, ctx.truncated);
    payload_hid_markerf("path l=%s h=%zu n=%zu t=%d",
        label, ctx.hits, ctx.nodes, ctx.truncated);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_find_path_name label=%s hits=%zu nodes=%zu truncated=%d",
        label, ctx.hits, ctx.nodes, ctx.truncated);
#endif
    return 0;
}

static void find_file_string_append_output(struct find_file_string_context *ctx,
        const char *path, const char *data) {
    int written;

    if (ctx->output_len >= MAX_IO_BYTES) {
        ctx->truncated = 1;
        return;
    }
    written = snprintf(ctx->output + ctx->output_len,
        sizeof(ctx->output) - ctx->output_len, "%s\t%s\n", path, data);
    if (written < 0) {
        ctx->truncated = 1;
        return;
    }
    if ((size_t)written >= sizeof(ctx->output) - ctx->output_len) {
        ctx->output_len = MAX_IO_BYTES;
        ctx->output[MAX_IO_BYTES] = '\0';
        ctx->truncated = 1;
        return;
    }
    ctx->output_len += (size_t)written;
}

static void find_file_string_visit_file(struct find_file_string_context *ctx,
        const char *path) {
    unsigned char buffer[MAX_IO_BYTES];
    char text[MAX_IO_BYTES + 1];
    ssize_t read_len;
    int fd;

    if (ctx->hits >= ctx->max_hits) {
        return;
    }

    fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        return;
    }
    read_len = read(fd, buffer, ctx->max_file_bytes);
    (void)close(fd);
    if (read_len <= 0 ||
            !bytes_contain_string(buffer, read_len, ctx->needle, ctx->needle_len)) {
        return;
    }

    memcpy(text, buffer, (size_t)read_len);
    sanitize_text(text, read_len);
    find_file_string_append_output(ctx, path, text);
    kmsgf("event=payload_find_file_string_hit label=%s idx=%zu path=%s data=%s",
        ctx->label, ctx->hits, path, text);
    payload_acm_markerf("event=payload_find_file_string_hit label=%s idx=%zu path=%.220s data=%.120s",
        ctx->label, ctx->hits, path, text);
    payload_hid_markerf("fh l=%s i=%zu d=%.38s",
        ctx->label, ctx->hits, text);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_find_file_string_hit label=%s idx=%zu path=%.120s",
        ctx->label, ctx->hits, path);
#endif
    ctx->hits++;
}

static void find_file_string_walk(struct find_file_string_context *ctx,
        const char *path, size_t depth) {
    DIR *dir;
    struct dirent *entry;
    struct stat st;

    if (ctx->hits >= ctx->max_hits ||
            (depth == 0 ? stat(path, &st) : lstat(path, &st)) != 0) {
        return;
    }

    if (S_ISREG(st.st_mode)) {
        find_file_string_visit_file(ctx, path);
        return;
    }
    if (!S_ISDIR(st.st_mode) || depth >= ctx->max_depth) {
        return;
    }

    dir = opendir(path);
    if (dir == 0) {
        return;
    }
    while ((entry = readdir(dir)) != 0 && ctx->hits < ctx->max_hits) {
        char child[PATH_MAX];

        if (strcmp(entry->d_name, ".") == 0 ||
                strcmp(entry->d_name, "..") == 0) {
            continue;
        }
        if (snprintf(child, sizeof(child), "%s/%s", path, entry->d_name) >=
                (int)sizeof(child)) {
            ctx->truncated = 1;
            continue;
        }
        find_file_string_walk(ctx, child, depth + 1);
    }
    (void)closedir(dir);
}

static int cmd_find_file_string(int line_number, char **argv, int optional) {
    const char *label = argv[0];
    const char *root = argv[1];
    const char *needle = argv[2];
    const char *out_path = argv[6];
    struct find_file_string_context ctx;
    size_t max_hits;
    size_t max_depth;
    size_t max_file_bytes;

    if (parse_size(argv[3], &max_hits, MAX_FIND_HITS) != 0 ||
            parse_size(argv[4], &max_depth, MAX_FIND_DEPTH) != 0 ||
            parse_size(argv[5], &max_file_bytes, MAX_IO_BYTES) != 0 ||
            max_hits == 0 || max_depth == 0 || max_file_bytes == 0) {
        kmsgf("event=payload_arg_failed line=%d command=find-file-string",
            line_number);
        return -1;
    }
    if (!path_exists_quiet(root)) {
        if (optional) {
            kmsgf("event=payload_find_file_string_optional_missing line=%d label=%s root=%s",
                line_number, label, root);
            payload_acm_markerf("event=payload_find_file_string_optional_missing label=%s root=%s",
                label, root);
            return 0;
        }
        kmsgf("event=payload_find_file_string_failed line=%d label=%s root=%s step=root",
            line_number, label, root);
        return -1;
    }

    memset(&ctx, 0, sizeof(ctx));
    ctx.label = label;
    ctx.needle = needle;
    ctx.needle_len = strlen(needle);
    ctx.max_hits = max_hits;
    ctx.max_depth = max_depth;
    ctx.max_file_bytes = max_file_bytes;
    find_file_string_walk(&ctx, root, 0);
    if (ctx.output_len == 0) {
        ctx.output_len = (size_t)snprintf(ctx.output, sizeof(ctx.output),
            "hits=0 needle=%s root=%s\n", needle, root);
        if (ctx.output_len >= sizeof(ctx.output)) {
            ctx.output_len = sizeof(ctx.output) - 1;
            ctx.truncated = 1;
        }
    }

    if (write_payload_output_file(out_path, ctx.output, ctx.output_len) != 0) {
        int saved_errno = errno;

        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, saved_errno);
        payload_acm_markerf("event=payload_find_file_string_failed label=%s step=write errno=%d out=%s",
            label, saved_errno, out_path);
        return -1;
    }

    kmsgf("event=payload_find_file_string line=%d label=%s root=%s needle=%s hits=%zu max_hits=%zu max_depth=%zu truncated=%d out=%s",
        line_number, label, root, needle, ctx.hits, max_hits, max_depth,
        ctx.truncated, out_path);
    payload_acm_markerf("event=payload_find_file_string label=%s root=%s needle=%s hits=%zu truncated=%d",
        label, root, needle, ctx.hits, ctx.truncated);
    payload_hid_markerf("find l=%s h=%zu t=%d",
        label, ctx.hits, ctx.truncated);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_find_file_string label=%s hits=%zu truncated=%d",
        label, ctx.hits, ctx.truncated);
#endif
    return 0;
}

// @ref LLP 0120#d3-display-up-per-lane - failed Qualcomm panel helper binds need same-boot kernel probe logs.
static int cmd_kmsg_grep(int line_number, char **argv, int optional,
        int durable, int quiet) {
    const char *label = argv[0];
    const char *needle = argv[1];
    const char *out_path = argv[4];
    char output[EXPOSE_KMSG_GREP_OUTPUT_BYTES + 1];
    char record[8192];
    size_t max_records;
    size_t max_hits;
    size_t records = 0;
    size_t hits = 0;
    size_t output_len = 0;
    int truncated = 0;
    int fd;

    if (parse_size(argv[2], &max_records,
                EXPOSE_KMSG_GREP_MAX_RECORDS) != 0 ||
            parse_size(argv[3], &max_hits,
                EXPOSE_KMSG_GREP_MAX_HITS) != 0 ||
            max_records == 0 || max_hits == 0 || needle[0] == '\0') {
        kmsgf("event=payload_arg_failed line=%d command=kmsg-grep",
            line_number);
        return optional ? 0 : -1;
    }

    fd = open("/dev/kmsg", O_RDONLY | O_NONBLOCK | O_CLOEXEC);
    if (fd < 0) {
        int saved_errno = errno;

        kmsgf("event=payload_kmsg_grep_failed line=%d label=%s errno=%d",
            line_number, label, saved_errno);
        payload_acm_markerf("event=payload_kmsg_grep_failed label=%s errno=%d",
            label, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_kmsg_grep_failed label=%s errno=%d",
            label, saved_errno);
#endif
        return optional ? 0 : -1;
    }

    output[0] = '\0';
    while (records < max_records && hits < max_hits) {
        ssize_t read_len = read(fd, record, sizeof(record) - 1);

        if (read_len < 0) {
            if (errno == EAGAIN || errno == EWOULDBLOCK) {
                break;
            }
            if (errno == EPIPE) {
                continue;
            }
            kmsgf("event=payload_kmsg_grep_read_failed line=%d label=%s errno=%d records=%zu hits=%zu",
                line_number, label, errno, records, hits);
            break;
        }
        if (read_len == 0) {
            break;
        }
        records++;
        if (!bytes_contain_string_ci((const unsigned char *)record, read_len,
                    needle, strlen(needle))) {
            continue;
        }

        record[read_len] = '\0';
        sanitize_text(record, read_len);
        if (output_len < EXPOSE_KMSG_GREP_OUTPUT_BYTES) {
            int written = snprintf(output + output_len,
                sizeof(output) - output_len, "%s\n", record);

            if (written < 0) {
                truncated = 1;
            } else if ((size_t)written >= sizeof(output) - output_len) {
                output_len = EXPOSE_KMSG_GREP_OUTPUT_BYTES;
                output[EXPOSE_KMSG_GREP_OUTPUT_BYTES] = '\0';
                truncated = 1;
            } else {
                output_len += (size_t)written;
            }
        } else {
            truncated = 1;
        }
        // @ref LLP 0128#candidate-payload-rule - UCSI traces can be useful
        // as durable files while per-hit USB reports perturb the host probe.
        if (!quiet) {
            payload_acm_markerf("event=payload_kmsg_grep_hit label=%s idx=%zu data=%.180s",
                label, hits, record);
            payload_hid_markerf("kh l=%s i=%zu d=%.38s",
                label, hits, record);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_kmsg_grep_hit label=%s idx=%zu data=%.120s",
                label, hits, record);
#endif
        }
        hits++;
    }
    (void)close(fd);

    if (output_len == 0) {
        output_len = (size_t)snprintf(output, sizeof(output),
            "hits=0 needle=%s records=%zu\n", needle, records);
        if (output_len >= sizeof(output)) {
            output_len = sizeof(output) - 1;
            truncated = 1;
        }
    }
    if (durable ?
            write_regular_file_atomic(out_path, output, output_len, 0644,
                1000, 1000, EXPOSE_KEYBOARD_DURABLE_MARKER_SELINUX_CONTEXT) :
            write_payload_output_file(out_path, output, output_len)) {
        int saved_errno = errno;

        kmsgf("event=payload_kmsg_grep_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, saved_errno);
        payload_acm_markerf("event=payload_kmsg_grep_failed label=%s step=write errno=%d",
            label, saved_errno);
        return optional ? 0 : -1;
    }

    kmsgf("event=payload_kmsg_grep line=%d label=%s needle=%s records=%zu hits=%zu max_records=%zu max_hits=%zu truncated=%d durable=%d quiet=%d out=%s",
        line_number, label, needle, records, hits, max_records, max_hits,
        truncated, durable, quiet, out_path);
    payload_acm_markerf("event=payload_kmsg_grep label=%s needle=%s records=%zu hits=%zu truncated=%d durable=%d quiet=%d",
        label, needle, records, hits, truncated, durable, quiet);
    payload_hid_markerf("%s l=%s h=%zu r=%zu t=%d",
        quiet ? "kgq" : "kg", label, hits, records, truncated);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_kmsg_grep label=%s needle=%s records=%zu hits=%zu truncated=%d quiet=%d",
        label, needle, records, hits, truncated, quiet);
#endif
    return 0;
}

static const uint8_t *glyph5x7(char ch) {
    static const uint8_t blank[7] = {0, 0, 0, 0, 0, 0, 0};
    static const uint8_t dash[7] = {0, 0, 0, 0x1f, 0, 0, 0};
    static const uint8_t colon[7] = {0, 0x04, 0x04, 0, 0x04, 0x04, 0};
    static const uint8_t slash[7] = {0x01, 0x02, 0x04, 0x04, 0x08, 0x10, 0x10};
    static const uint8_t zero[7] = {0x0e, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0e};
    static const uint8_t one[7] = {0x04, 0x0c, 0x04, 0x04, 0x04, 0x04, 0x0e};
    static const uint8_t two[7] = {0x0e, 0x11, 0x01, 0x02, 0x04, 0x08, 0x1f};
    static const uint8_t three[7] = {0x1e, 0x01, 0x01, 0x0e, 0x01, 0x01, 0x1e};
    static const uint8_t four[7] = {0x02, 0x06, 0x0a, 0x12, 0x1f, 0x02, 0x02};
    static const uint8_t five[7] = {0x1f, 0x10, 0x1e, 0x01, 0x01, 0x11, 0x0e};
    static const uint8_t six[7] = {0x06, 0x08, 0x10, 0x1e, 0x11, 0x11, 0x0e};
    static const uint8_t seven[7] = {0x1f, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08};
    static const uint8_t eight[7] = {0x0e, 0x11, 0x11, 0x0e, 0x11, 0x11, 0x0e};
    static const uint8_t nine[7] = {0x0e, 0x11, 0x11, 0x0f, 0x01, 0x02, 0x0c};
    static const uint8_t a[7] = {0x0e, 0x11, 0x11, 0x1f, 0x11, 0x11, 0x11};
    static const uint8_t b[7] = {0x1e, 0x11, 0x11, 0x1e, 0x11, 0x11, 0x1e};
    static const uint8_t c[7] = {0x0e, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0e};
    static const uint8_t d[7] = {0x1e, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1e};
    static const uint8_t e[7] = {0x1f, 0x10, 0x10, 0x1e, 0x10, 0x10, 0x1f};
    static const uint8_t f[7] = {0x1f, 0x10, 0x10, 0x1e, 0x10, 0x10, 0x10};
    static const uint8_t g[7] = {0x0e, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0f};
    static const uint8_t h[7] = {0x11, 0x11, 0x11, 0x1f, 0x11, 0x11, 0x11};
    static const uint8_t i[7] = {0x0e, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0e};
    static const uint8_t j[7] = {0x01, 0x01, 0x01, 0x01, 0x11, 0x11, 0x0e};
    static const uint8_t k[7] = {0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11};
    static const uint8_t l[7] = {0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1f};
    static const uint8_t m[7] = {0x11, 0x1b, 0x15, 0x15, 0x11, 0x11, 0x11};
    static const uint8_t n[7] = {0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11};
    static const uint8_t o[7] = {0x0e, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0e};
    static const uint8_t p[7] = {0x1e, 0x11, 0x11, 0x1e, 0x10, 0x10, 0x10};
    static const uint8_t q[7] = {0x0e, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0d};
    static const uint8_t r[7] = {0x1e, 0x11, 0x11, 0x1e, 0x14, 0x12, 0x11};
    static const uint8_t s[7] = {0x0f, 0x10, 0x10, 0x0e, 0x01, 0x01, 0x1e};
    static const uint8_t t[7] = {0x1f, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04};
    static const uint8_t u[7] = {0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0e};
    static const uint8_t v[7] = {0x11, 0x11, 0x11, 0x11, 0x11, 0x0a, 0x04};
    static const uint8_t w[7] = {0x11, 0x11, 0x11, 0x15, 0x15, 0x15, 0x0a};
    static const uint8_t x[7] = {0x11, 0x11, 0x0a, 0x04, 0x0a, 0x11, 0x11};
    static const uint8_t y[7] = {0x11, 0x11, 0x0a, 0x04, 0x04, 0x04, 0x04};
    static const uint8_t z[7] = {0x1f, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1f};

    switch (ch) {
        case '-': return dash;
        case ':': return colon;
        case '/': return slash;
        case '0': return zero;
        case '1': return one;
        case '2': return two;
        case '3': return three;
        case '4': return four;
        case '5': return five;
        case '6': return six;
        case '7': return seven;
        case '8': return eight;
        case '9': return nine;
        case 'A': return a;
        case 'B': return b;
        case 'C': return c;
        case 'D': return d;
        case 'E': return e;
        case 'F': return f;
        case 'G': return g;
        case 'H': return h;
        case 'I': return i;
        case 'J': return j;
        case 'K': return k;
        case 'L': return l;
        case 'M': return m;
        case 'N': return n;
        case 'O': return o;
        case 'P': return p;
        case 'Q': return q;
        case 'R': return r;
        case 'S': return s;
        case 'T': return t;
        case 'U': return u;
        case 'V': return v;
        case 'W': return w;
        case 'X': return x;
        case 'Y': return y;
        case 'Z': return z;
        default: return blank;
    }
}

static void drm_put_pixel(uint32_t *pixels, uint32_t pitch, uint32_t width, uint32_t height,
        uint32_t x, uint32_t y, uint32_t color) {
    if (x >= width || y >= height) {
        return;
    }
    pixels[(y * pitch / 4) + x] = color;
}

static void drm_fill_rect(uint32_t *pixels, uint32_t pitch, uint32_t width, uint32_t height,
        uint32_t x, uint32_t y, uint32_t w, uint32_t h, uint32_t color) {
    uint32_t yy;
    uint32_t xx;

    for (yy = y; yy < y + h && yy < height; yy++) {
        for (xx = x; xx < x + w && xx < width; xx++) {
            drm_put_pixel(pixels, pitch, width, height, xx, yy, color);
        }
    }
}

static void drm_draw_text(uint32_t *pixels, uint32_t pitch, uint32_t width, uint32_t height,
        uint32_t x, uint32_t y, unsigned int scale, const char *text, uint32_t color) {
    size_t i;

    for (i = 0; text[i] != '\0'; i++) {
        const uint8_t *glyph = glyph5x7(text[i]);
        int row;
        int col;

        for (row = 0; row < 7; row++) {
            for (col = 0; col < 5; col++) {
                if (glyph[row] & (1U << (4 - col))) {
                    drm_fill_rect(pixels, pitch, width, height,
                        x + (uint32_t)((i * 6 + (size_t)col) * scale),
                        y + (uint32_t)(row * (int)scale),
                        scale, scale, color);
                }
            }
        }
    }
}

static void drm_draw_smoke_pattern(uint32_t *pixels, uint32_t pitch,
        uint32_t width, uint32_t height, const char *label) {
    uint32_t y;
    unsigned int scale = width >= 1000 ? 10 : 6;
    uint32_t margin = width / 20;
    uint32_t band_h = height / 5;

    for (y = 0; y < height; y++) {
        uint32_t shade = 0x20 + (y * 0x40 / (height ? height : 1));
        uint32_t color = 0xff000000 | (shade << 16) | (shade << 8) | shade;
        drm_fill_rect(pixels, pitch, width, height, 0, y, width, 1, color);
    }
    drm_fill_rect(pixels, pitch, width, height, 0, 0, width, band_h, 0xff1b5e20);
    drm_fill_rect(pixels, pitch, width, height, 0, band_h, width, band_h, 0xff0d47a1);
    drm_fill_rect(pixels, pitch, width, height, 0, band_h * 2, width, band_h, 0xff4a148c);
    drm_fill_rect(pixels, pitch, width, height, 0, band_h * 3, width, band_h, 0xffe65100);
    drm_fill_rect(pixels, pitch, width, height, 0, band_h * 4, width, height - band_h * 4, 0xff263238);
    drm_draw_text(pixels, pitch, width, height, margin, height / 3, scale, "EXPOSE D3 DRM", 0xffffffff);
    drm_draw_text(pixels, pitch, width, height, margin, height / 3 + scale * 10, scale / 2 + 1,
        "CARD0 KMS SMOKE", 0xfff5f5f5);
    drm_draw_text(pixels, pitch, width, height, margin, height / 3 + scale * 16, scale / 2 + 1,
        label, 0xfff5f5f5);
}

static void drm_draw_animated_pattern(uint32_t *pixels, uint32_t pitch,
        uint32_t width, uint32_t height, unsigned int tick,
        const char *label) {
    static const uint32_t colors[] = {
        0xffd50000,
        0xffff6d00,
        0xffffd600,
        0xff00c853,
        0xff00b0ff,
        0xff304ffe,
        0xffaa00ff,
        0xffffffff,
    };
    unsigned int scale = width >= 1000 ? 10 : 6;
    uint32_t margin = width / 20;
    uint32_t stripe_count = (uint32_t)(sizeof(colors) / sizeof(colors[0]));
    uint32_t stripe_w = width / stripe_count;
    uint32_t i;
    char tick_text[32];

    if (stripe_w == 0) {
        stripe_w = 1;
    }
    for (i = 0; i < stripe_count; i++) {
        uint32_t x = i * stripe_w;
        uint32_t w = i == stripe_count - 1 ? width - x : stripe_w;
        uint32_t color = colors[(i + tick) % stripe_count];
        drm_fill_rect(pixels, pitch, width, height, x, 0, w, height, color);
    }
    drm_fill_rect(pixels, pitch, width, height,
        (tick * 37U) % (width ? width : 1), height / 8,
        width / 8 + 1, height / 12 + 1, 0xff000000);
    drm_fill_rect(pixels, pitch, width, height,
        (tick * 53U) % (width ? width : 1), height * 3 / 4,
        width / 7 + 1, height / 14 + 1, 0xffffffff);
    drm_fill_rect(pixels, pitch, width, height, 0, height / 3,
        width, scale * 26, 0xcc000000);
    drm_draw_text(pixels, pitch, width, height, margin, height / 3 + scale * 2,
        scale, "EXPOSE D3 DRM", 0xffffffff);
    (void)snprintf(tick_text, sizeof(tick_text), "ANIMATE %03u", tick);
    drm_draw_text(pixels, pitch, width, height, margin,
        height / 3 + scale * 12, scale / 2 + 1, tick_text, 0xfff5f5f5);
    drm_draw_text(pixels, pitch, width, height, margin,
        height / 3 + scale * 18, scale / 2 + 1, label, 0xfff5f5f5);
}

static void drm_frame_pump_sleep(uint32_t *pixels, uint32_t pitch,
        uint32_t width, uint32_t height, size_t buffer_size,
        const char *label, const char *phase, unsigned int seconds,
        unsigned int *tick_io) {
    const unsigned int period_ms = 500;
    unsigned int steps = (seconds * 1000U) / period_ms;
    unsigned int i;

    if (steps == 0 && seconds > 0) {
        steps = 1;
    }
    kmsgf("event=payload_drm_frame_pump_begin phase=%s seconds=%u tick=%u",
        phase, seconds, *tick_io);
    payload_acm_markerf("event=payload_drm_frame_pump_begin phase=%s seconds=%u tick=%u",
        phase, seconds, *tick_io);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_frame_pump_begin phase=%s seconds=%u tick=%u",
        phase, seconds, *tick_io);
#endif
    for (i = 0; i < steps; i++) {
        unsigned int tick = *tick_io;
        int sync_ret;
        int sync_errno;

        drm_draw_animated_pattern(pixels, pitch, width, height, tick, label);
        sync_ret = msync(pixels, buffer_size, MS_SYNC);
        sync_errno = sync_ret == 0 ? 0 : errno;
        if (tick < 8 || (tick % 10U) == 0U || i + 1 == steps) {
            kmsgf("event=payload_drm_frame_pump phase=%s tick=%u sync_ret=%d errno=%d",
                phase, tick, sync_ret, sync_errno);
            payload_acm_markerf("event=payload_drm_frame_pump phase=%s tick=%u sync_ret=%d errno=%d",
                phase, tick, sync_ret, sync_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_drm_frame_pump phase=%s tick=%u sync_ret=%d errno=%d",
                phase, tick, sync_ret, sync_errno);
#endif
        }
        *tick_io = tick + 1;
        usleep(period_ms * 1000U);
    }
    kmsgf("event=payload_drm_frame_pump_done phase=%s seconds=%u tick=%u",
        phase, seconds, *tick_io);
    payload_acm_markerf("event=payload_drm_frame_pump_done phase=%s seconds=%u tick=%u",
        phase, seconds, *tick_io);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_frame_pump_done phase=%s seconds=%u tick=%u",
        phase, seconds, *tick_io);
#endif
}

static int drm_refresh_animated_buffer(void *map,
        const struct drm_mode_create_dumb *dumb, const char *label,
        unsigned int tick, const char *phase) {
    int sync_ret;
    int saved_errno;

    drm_draw_animated_pattern((uint32_t *)map, dumb->pitch, dumb->width,
        dumb->height, tick, label);
    sync_ret = msync(map, (size_t)dumb->size, MS_SYNC);
    saved_errno = sync_ret == 0 ? 0 : errno;
    kmsgf("event=payload_drm_buffer_refresh phase=%s tick=%u sync_ret=%d errno=%d",
        phase, tick, sync_ret, saved_errno);
    payload_acm_markerf("event=payload_drm_buffer_refresh phase=%s tick=%u sync_ret=%d errno=%d",
        phase, tick, sync_ret, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_buffer_refresh phase=%s tick=%u sync_ret=%d errno=%d",
        phase, tick, sync_ret, saved_errno);
#endif
    if (sync_ret != 0) {
        errno = saved_errno;
        return -1;
    }
    return 0;
}

struct expose_input_event {
    struct timeval time;
    unsigned short type;
    unsigned short code;
    int value;
};

struct expose_input_device {
    int fd;
    char path[64];
};

struct expose_usb_host_snapshot {
    unsigned int role_writes;
    unsigned int host_write_sequence;
    unsigned int host_write_attempts;
    unsigned int host_write_successes;
    unsigned int usb_entries;
    unsigned int usb_devices;
    unsigned int usb_nonroot_devices;
    unsigned int typec_entries;
    unsigned int udc_entries;
    unsigned int hidraw_entries;
    unsigned int input_sys_entries;
    unsigned int input_dev_entries;
    int ssusb_exists;
    int ssusb_driver;
    int dwc3_exists;
    int dwc3_driver;
    int xhci_driver;
    int pmic_glink_device;
    int ucsi_connector_device;
    int pmic_glink_bus_device;
    int pmic_glink_soc_device;
    int pmic_glink_log_device;
    int ucsi_device;
    int ucsi_typec_port;
    int ucsi_power_supply;
    int altmode_device;
    int battery_charger_device;
    int battery_debug_device;
    int charger_ulog_device;
    int glink_adc_device;
    int pmic_glink_debug_device;
    int pmic_glink_driver;
    int ucsi_glink_driver;
    int battery_charger_driver;
    int altmode_glink_driver;
    int pmic_glink_deferred;
    int ucsi_deferred;
    int ssusb_deferred;
    int mod_qti_pmic_glink;
    int mod_ucsi_qti_glink;
    int mod_fsa4480_i2c;
    int mod_wcd_usbss_i2c;
    int mod_qti_battery_charger;
    int mod_qti_battery_debug;
    int mod_charger_ulog_glink;
    int mod_altmode_glink;
    int mod_qti_glink_adc;
    int mod_pmic_glink_debug;
    int mod_dwc3_msm;
    int mod_repeater;
    int mod_repeater_qti_pmic_eusb2;
    int mod_phy_msm_snps_eusb2;
    int mod_phy_msm_m31_eusb2;
    int mod_phy_msm_ssusb_qmp;
    int mod_xhci_sideband;
    int mod_qcom_ipc_logging;
    int mod_qmi_helpers;
    int mod_qcom_glink;
    int mod_qcom_glink_smem;
    int mod_rproc_qcom_common;
    int mod_pdr_interface;
    int mod_glink_probe;
    int mod_qcom_smd;
    int mod_smem;
    int mod_qcom_ipcc;
    int mod_qcom_glink_spss;
    int mod_qrtr;
    int pixel_usb3_exists;
    int pixel_usb3_driver;
    int pixel_dwc3_exists;
    int pixel_dwc3_driver;
    int pixel_phy_exists;
    int pixel_phy_driver;
    int pixel_role_sw_driver;
    int pixel_xhci_exists;
    int pixel_xhci_driver;
    char ssusb_role[20];
    char dwc3_role[20];
    char repeater_role[20];
    char pixel_usb3_role[20];
    char pixel_dwc3_role[20];
    char pixel_phy_role[20];
    char pixel_tcpc_role[20];
    char typec_data_role[32];
    char typec_power_role[32];
    char typec_port_type[32];
    char typec_preferred_role[32];
    char mode[20];
    char dynamic_disable[20];
    char bus_vote[20];
    char orientation[20];
    char speed[20];
    char gadget_udc[32];
    int gadget_udc_bound;
    char usb_online[8];
    char usb_present[8];
    char usb_type[20];
    char usb_mv[24];
    char usb_ma[24];
    char tcpm_online[8];
    char tcpm_type[20];
    char tcpm_mv[24];
    char tcpm_ma[24];
    char gcpm_online[8];
    char main_charger_online[8];
    char battery_status[20];
    char host_write_errno[96];
};

enum expose_keyboard_host_action {
    EXPOSE_KEYBOARD_HOST_ACTION_ALL = 0,
    EXPOSE_KEYBOARD_HOST_ACTION_PIXEL_TYPEC_STOCK = 1,
    EXPOSE_KEYBOARD_HOST_ACTION_PIXEL_TYPEC_LADDER = 2,
    EXPOSE_KEYBOARD_HOST_ACTION_OBSERVE_ONLY = 3,
    EXPOSE_KEYBOARD_HOST_ACTION_NOTHING_SSUSB = 4,
    // @ref LLP 0130#progress-note-2026-05-02t1308z-pixel-d4-direct-role-switch-write-probe-010-breakthrough
    // probe 010 proved direct role-switch writes (c450 + repeater +
    // desired_role) bring up xhci-hcd + root hubs without needing a
    // PD-capable partner. Use this when the typec-port0 path can't
    // negotiate (Linux/Windows host or no hub).
    EXPOSE_KEYBOARD_HOST_ACTION_PIXEL_DIRECT_ROLE_HOST = 5,
};

static const char *pixel_typec_ladder_step_name(unsigned int step) {
    switch (step) {
        case 0: return "GADGET-OFF";
        case 1: return "PORT0";
        case 2: return "TCPC";
        case 3: return "C450";
        case 4: return "C400";
        case 5: return "C410";
        default: return "DONE";
    }
}

static unsigned int pixel_typec_ladder_step(size_t elapsed,
        unsigned int host_force_delay_seconds) {
    size_t since_delay;
    unsigned int step;

    if (elapsed < (size_t)host_force_delay_seconds) {
        return 0;
    }
    since_delay = elapsed - (size_t)host_force_delay_seconds;
    step = (unsigned int)(since_delay / EXPOSE_PIXEL_TYPEC_LADDER_STEP_SECONDS);
    if (step > EXPOSE_PIXEL_TYPEC_LADDER_LAST_STEP) {
        step = EXPOSE_PIXEL_TYPEC_LADDER_LAST_STEP;
    }
    return step;
}

static int drm_atomic_repaint_apply(int fd, uint32_t crtc_id,
        uint32_t plane_id, uint32_t fb_id,
        const struct drm_mode_modeinfo *mode, int test_only, int nonblock,
        uint32_t request_index, const char *phase, int log_detail);

static const char *input_key_name(unsigned short code) {
    switch (code) {
        case 1: return "ESC";
        case 2: return "1";
        case 3: return "2";
        case 4: return "3";
        case 5: return "4";
        case 6: return "5";
        case 7: return "6";
        case 8: return "7";
        case 9: return "8";
        case 10: return "9";
        case 11: return "0";
        case 14: return "BKSP";
        case 15: return "TAB";
        case 16: return "Q";
        case 17: return "W";
        case 18: return "E";
        case 19: return "R";
        case 20: return "T";
        case 21: return "Y";
        case 22: return "U";
        case 23: return "I";
        case 24: return "O";
        case 25: return "P";
        case 28: return "ENTER";
        case 30: return "A";
        case 31: return "S";
        case 32: return "D";
        case 33: return "F";
        case 34: return "G";
        case 35: return "H";
        case 36: return "J";
        case 37: return "K";
        case 38: return "L";
        case 44: return "Z";
        case 45: return "X";
        case 46: return "C";
        case 47: return "V";
        case 48: return "B";
        case 49: return "N";
        case 50: return "M";
        case 57: return "SPACE";
        case 58: return "CAPS";
        case 103: return "UP";
        case 105: return "LEFT";
        case 106: return "RIGHT";
        case 108: return "DOWN";
        default: return "KEY";
    }
}

static int input_key_ascii(unsigned short code, char *out) {
    switch (code) {
        case 2: *out = '1'; return 1;
        case 3: *out = '2'; return 1;
        case 4: *out = '3'; return 1;
        case 5: *out = '4'; return 1;
        case 6: *out = '5'; return 1;
        case 7: *out = '6'; return 1;
        case 8: *out = '7'; return 1;
        case 9: *out = '8'; return 1;
        case 10: *out = '9'; return 1;
        case 11: *out = '0'; return 1;
        case 16: *out = 'Q'; return 1;
        case 17: *out = 'W'; return 1;
        case 18: *out = 'E'; return 1;
        case 19: *out = 'R'; return 1;
        case 20: *out = 'T'; return 1;
        case 21: *out = 'Y'; return 1;
        case 22: *out = 'U'; return 1;
        case 23: *out = 'I'; return 1;
        case 24: *out = 'O'; return 1;
        case 25: *out = 'P'; return 1;
        case 30: *out = 'A'; return 1;
        case 31: *out = 'S'; return 1;
        case 32: *out = 'D'; return 1;
        case 33: *out = 'F'; return 1;
        case 34: *out = 'G'; return 1;
        case 35: *out = 'H'; return 1;
        case 36: *out = 'J'; return 1;
        case 37: *out = 'K'; return 1;
        case 38: *out = 'L'; return 1;
        case 44: *out = 'Z'; return 1;
        case 45: *out = 'X'; return 1;
        case 46: *out = 'C'; return 1;
        case 47: *out = 'V'; return 1;
        case 48: *out = 'B'; return 1;
        case 49: *out = 'N'; return 1;
        case 50: *out = 'M'; return 1;
        case 57: *out = ' '; return 1;
        default: return 0;
    }
}

static int input_create_event_node_from_sysfs(const char *event_name) {
    char sysfs_path[128];
    char node_path[128];
    char dev_text[64];
    unsigned int major;
    unsigned int minor;
    int written;

    written = snprintf(node_path, sizeof(node_path), "/dev/input/%s", event_name);
    if (written < 0 || written >= (int)sizeof(node_path)) {
        errno = ENAMETOOLONG;
        return -1;
    }
    if (path_exists_quiet(node_path)) {
        return 0;
    }

    written = snprintf(sysfs_path, sizeof(sysfs_path), "/sys/class/input/%s/dev", event_name);
    if (written < 0 || written >= (int)sizeof(sysfs_path)) {
        errno = ENAMETOOLONG;
        return -1;
    }
    if (read_trimmed_file(sysfs_path, dev_text, sizeof(dev_text)) != 0 ||
            sscanf(dev_text, "%u:%u", &major, &minor) != 2) {
        return -1;
    }

    (void)mkdir("/dev/input", 0755);
    if (mknod(node_path, S_IFCHR | 0600, makedev(major, minor)) == 0 ||
            errno == EEXIST) {
        return 0;
    }
    return -1;
}

static int input_ensure_event_nodes(void) {
    DIR *dir;
    struct dirent *entry;
    int count = 0;

    dir = opendir("/sys/class/input");
    if (dir == 0) {
        return 0;
    }
    while ((entry = readdir(dir)) != 0) {
        if (strncmp(entry->d_name, "event", 5) != 0) {
            continue;
        }
        if (input_create_event_node_from_sysfs(entry->d_name) == 0) {
            count++;
        }
    }
    (void)closedir(dir);
    return count;
}

struct expose_child_outcome {
    int status;
    int signal_number;
    int timed_out;
};

static int run_bounded_stage0_program(const char *program, char *const argv[],
        const char *stdout_path, const char *stderr_path,
        unsigned int timeout_seconds, const char *touch_name,
        const char *touch_wait_seconds, const char *text_rasterizer,
        const char *haptic_mode, const char *glyph_mode,
        const char *run_target, const char *marker_mode,
        struct expose_child_outcome *outcome) {
    pid_t pid;
    int stdout_fd = -1;
    int stderr_fd = -1;
    int status = 0;
    unsigned int waited_ms = 0;

    memset(outcome, 0, sizeof(*outcome));
    if (write_payload_output_file(stdout_path, "", 0) != 0 ||
            write_payload_output_file(stderr_path, "", 0) != 0) {
        return -1;
    }
    stdout_fd = open(stdout_path, O_WRONLY | O_APPEND | O_CLOEXEC);
    if (stdout_fd < 0) {
        return -1;
    }
    if (strcmp(stdout_path, stderr_path) == 0) {
        stderr_fd = dup(stdout_fd);
    } else {
        stderr_fd = open(stderr_path, O_WRONLY | O_APPEND | O_CLOEXEC);
    }
    if (stderr_fd < 0) {
        (void)close(stdout_fd);
        return -1;
    }

    pid = fork();
    if (pid < 0) {
        int saved_errno = errno;

        (void)close(stdout_fd);
        (void)close(stderr_fd);
        errno = saved_errno;
        return -1;
    }
    if (pid == 0) {
        char acm_fd_text[32];

        // PID 1 bounds the payload tool separately. Make that outer kill
        // cascade to the probe/Exact child instead of leaving an orphaned
        // device-mutating process until reboot.
        if (prctl(PR_SET_PDEATHSIG, SIGKILL) != 0 || getppid() == 1) {
            _exit(126);
        }
        (void)setpgid(0, 0);
        if (dup2(stdout_fd, STDOUT_FILENO) < 0 ||
                dup2(stderr_fd, STDERR_FILENO) < 0) {
            _exit(126);
        }
        (void)close(stdout_fd);
        (void)close(stderr_fd);

        if (touch_name != 0) {
            (void)unsetenv("EXPOSE_TOUCH_EVDEV");
            if (setenv("EXPOSE_TOUCH_EVDEV_NAME", touch_name, 1) != 0 ||
                    setenv("EXPOSE_TOUCH_WAIT_SECONDS", touch_wait_seconds,
                        1) != 0) {
                dprintf(STDERR_FILENO,
                    "stage0 exact touch environment failed errno=%d\n", errno);
                _exit(126);
            }
            if (payload_acm_fd >= 0) {
                if (payload_acm_fd != 3 && dup2(payload_acm_fd, 3) < 0) {
                    dprintf(STDERR_FILENO,
                        "stage0 exact ACM fd duplication failed errno=%d\n",
                        errno);
                    _exit(126);
                }
                (void)fcntl(3, F_SETFD, 0);
                (void)snprintf(acm_fd_text, sizeof(acm_fd_text), "%d", 3);
                if (setenv("EXPOSE_STAGE0_ACM_FD", acm_fd_text, 1) != 0) {
                    _exit(126);
                }
            }
            (void)unsetenv("EXPOSE_TEXT_RASTERIZER");
            if (text_rasterizer != 0 &&
                    setenv("EXPOSE_TEXT_RASTERIZER", text_rasterizer, 1) != 0) {
                dprintf(STDERR_FILENO,
                    "stage0 Exact text-rasterizer environment failed errno=%d\n",
                    errno);
                _exit(126);
            }
            (void)unsetenv("EXPOSE_HAPTIC_MODE");
            if (haptic_mode != 0 && strcmp(haptic_mode, "off") != 0 &&
                    setenv("EXPOSE_HAPTIC_MODE", haptic_mode, 1) != 0) {
                dprintf(STDERR_FILENO,
                    "stage0 Exact haptic environment failed errno=%d\n",
                    errno);
                _exit(126);
            }
            (void)unsetenv("EXPOSE_GLYPH_MODE");
            if (glyph_mode != 0 && strcmp(glyph_mode, "off") != 0 &&
                    setenv("EXPOSE_GLYPH_MODE", glyph_mode, 1) != 0) {
                dprintf(STDERR_FILENO,
                    "stage0 Exact glyph environment failed errno=%d\n",
                    errno);
                _exit(126);
            }
            (void)unsetenv("EXPOSE_RUN_TARGET");
            if (run_target != 0 && strcmp(run_target, "counter") != 0 &&
                    setenv("EXPOSE_RUN_TARGET", run_target, 1) != 0) {
                dprintf(STDERR_FILENO,
                    "stage0 Exact run-target environment failed errno=%d\n",
                    errno);
                _exit(126);
            }
            (void)unsetenv("EXPOSE_MARKER_MODE");
            if (marker_mode != 0 && strcmp(marker_mode, "off") != 0 &&
                    setenv("EXPOSE_MARKER_MODE", marker_mode, 1) != 0) {
                dprintf(STDERR_FILENO,
                    "stage0 Exact marker environment failed errno=%d\n",
                    errno);
                _exit(126);
            }
        }
        execv(program, argv);
        dprintf(STDERR_FILENO, "stage0 exec failed program=%s errno=%d\n",
            program, errno);
        _exit(127);
    }

    (void)close(stdout_fd);
    (void)close(stderr_fd);
    (void)setpgid(pid, pid);
    while (waited_ms <= timeout_seconds * 1000U) {
        pid_t waited = waitpid(pid, &status, WNOHANG);

        if (waited == pid) {
            if (WIFEXITED(status)) {
                outcome->status = WEXITSTATUS(status);
            } else if (WIFSIGNALED(status)) {
                outcome->signal_number = WTERMSIG(status);
            }
            if (outcome->status != 0 || outcome->signal_number != 0) {
                errno = 0;
            }
            return outcome->status == 0 && outcome->signal_number == 0 ? 0 : -1;
        }
        if (waited < 0 && errno != EINTR) {
            return -1;
        }
        if (waited_ms == timeout_seconds * 1000U) {
            break;
        }
        (void)poll(0, 0, 100);
        waited_ms += 100U;
    }

    outcome->timed_out = 1;
    (void)kill(-pid, SIGKILL);
    (void)kill(pid, SIGKILL);
    while (waitpid(pid, &status, 0) < 0 && errno == EINTR) {
    }
    if (WIFSIGNALED(status)) {
        outcome->signal_number = WTERMSIG(status);
    }
    errno = ETIMEDOUT;
    return -1;
}

// Fixed-purpose runner for the attended rung. It generates the live DRM
// profile first, then runs the strict Exact DRM path with name-based evdev
// discovery. The program paths, DRM node, profile path, output paths, and
// hold are fixed so a recipe cannot turn this into a general exec primitive.
// @ref LLP 0151#routine-successor-transaction-binding - the runtime markers
// retain the stage0/noncredit claim boundary of the D3 predecessor.
static int cmd_run_exact_drm_touch(int line_number, int argc, char **argv) {
    static const char drm_probe[] = "/expose-drm-probe";
    static const char exact_host[] = "/expose-exact-native-host-gate";
    static const char drm_node[] = "/dev/dri/card0";
    static const char profile_path[] = "/tmp/expose-control/drm-profile.txt";
    static const char probe_stderr[] =
        "/tmp/expose-control/drm-probe-stderr.txt";
    static const char exact_output[] =
        "/tmp/expose-control/exact-touch-output.txt";
    const char *label = argv[0];
    const char *touch_name = argv[1];
    const char *text_rasterizer = argc >= 4 ? argv[3] : 0;
    const char *haptic_mode = argc >= 5 ? argv[4] : 0;
    const char *glyph_mode = argc >= 6 ? argv[5] : 0;
    const char *run_target = argc >= 7 ? argv[6] : 0;
    const char *marker_mode = argc >= 8 ? argv[7] : 0;
    size_t touch_wait;
    char touch_wait_text[32];
    char *probe_argv[] = {(char *)drm_probe, (char *)drm_node, 0};
    char *exact_argv[] = {
        (char *)exact_host,
        (char *)"--drm-stage0",
        (char *)drm_node,
        (char *)"--profile",
        (char *)profile_path,
        (char *)"--hold-seconds",
        (char *)"0",
        0,
    };
    struct expose_child_outcome probe_outcome;
    struct expose_child_outcome exact_outcome;
    struct stat profile_stat;
    size_t index;

    if (parse_size(argv[2], &touch_wait, 300) != 0 || touch_wait == 0 ||
            touch_name[0] == '\0' || strlen(touch_name) > 64) {
        kmsgf("event=payload_arg_failed line=%d command=run-exact-drm-touch",
            line_number);
        return -1;
    }
    for (index = 0; touch_name[index] != '\0'; index++) {
        unsigned char ch = (unsigned char)touch_name[index];

        if (!(ch == '_' || ch == '-' || (ch >= '0' && ch <= '9') ||
                    (ch >= 'A' && ch <= 'Z') ||
                    (ch >= 'a' && ch <= 'z'))) {
            kmsgf("event=payload_arg_failed line=%d command=run-exact-drm-touch reason=touch_name",
                line_number);
            return -1;
        }
    }
    (void)snprintf(touch_wait_text, sizeof(touch_wait_text), "%zu",
        touch_wait);
    (void)input_ensure_event_nodes();
    (void)payload_acm_ensure();

    if (text_rasterizer != 0 &&
            strcmp(text_rasterizer, "fixture-5x7") != 0 &&
            strcmp(text_rasterizer, "exposure-sans") != 0) {
        kmsgf("event=payload_arg_failed line=%d command=run-exact-drm-touch reason=text_rasterizer",
            line_number);
        return -1;
    }
    // @ref LLP 0157#1-tappable-counter-with-haptic-feedback — the bounded
    // stock-generated RTP backend is a distinct attended discriminator.
    if (haptic_mode != 0 &&
            strcmp(haptic_mode, "off") != 0 &&
            strcmp(haptic_mode, "qpnp-vibrator-ldo") != 0 &&
            strcmp(haptic_mode, "rt6010-stock-config") != 0 &&
            strcmp(haptic_mode, "rt6010-stock-rtp") != 0) {
        kmsgf("event=payload_arg_failed line=%d command=run-exact-drm-touch reason=haptic_mode",
            line_number);
        return -1;
    }
    // @ref LLP 0157#3-glyph — the fixed AW20144 selector is the only Glyph
    // capability admitted through the stage0 recipe language.
    if (glyph_mode != 0 && strcmp(glyph_mode, "off") != 0 &&
            strcmp(glyph_mode, "glyph-aw20144") != 0) {
        kmsgf("event=payload_arg_failed line=%d command=run-exact-drm-touch reason=glyph_mode",
            line_number);
        return -1;
    }
    // @ref LLP 0162#72-marker-protocol-per-llp-0107-evidence-discipline — the
    // optional fixed marker selector at argv[7] is the only route from an
    // authenticated Exact tap to the stage 7a persistence code. run_target
    // (argv[6], the scene selector) and marker_mode occupy distinct positions.
    if (marker_mode != 0 && strcmp(marker_mode, "off") != 0 &&
            strcmp(marker_mode, "s1b-dry") != 0 &&
            strcmp(marker_mode, "s1b-mark") != 0 &&
            strcmp(marker_mode, "s1b-readmark") != 0) {
        kmsgf("event=payload_arg_failed line=%d command=run-exact-drm-touch reason=marker_mode",
            line_number);
        return -1;
    }
    // @ref LLP 0157#5-direct-manipulation-scroll — direct-scroll is a
    // scene-only target: no haptic, glyph, or marker actuation rides on it.
    // 'counter' (or an absent run_target) is the default scene and the only
    // scene the marker path may run on.
    if (run_target != 0 && strcmp(run_target, "counter") != 0) {
        if (strcmp(run_target, "direct-scroll") != 0 ||
                (haptic_mode != 0 && strcmp(haptic_mode, "off") != 0) ||
                (glyph_mode != 0 && strcmp(glyph_mode, "off") != 0) ||
                (marker_mode != 0 && strcmp(marker_mode, "off") != 0)) {
            kmsgf("event=payload_arg_failed line=%d command=run-exact-drm-touch reason=run_target_combination",
                line_number);
            return -1;
        }
        haptic_mode = 0;
        glyph_mode = 0;
        marker_mode = 0;
    }
    if (marker_mode == 0 || strcmp(marker_mode, "off") == 0) {
        kmsgf("event=payload_exact_touch_begin line=%d label=%s touch_name=%s touch_wait=%zu hold=0 force=0 text_rasterizer=%s haptic_mode=%s glyph_mode=%s run_target=%s",
            line_number, label, touch_name, touch_wait,
            text_rasterizer != 0 ? text_rasterizer : "default",
            haptic_mode != 0 ? haptic_mode : "off",
            glyph_mode != 0 ? glyph_mode : "off",
            run_target != 0 ? run_target : "counter");
        payload_acm_markerf("event=payload_exact_touch_begin label=%s touch_name=%s touch_wait=%zu hold=0 force=0 text_rasterizer=%s haptic_mode=%s glyph_mode=%s run_target=%s",
            label, touch_name, touch_wait,
            text_rasterizer != 0 ? text_rasterizer : "default",
            haptic_mode != 0 ? haptic_mode : "off",
            glyph_mode != 0 ? glyph_mode : "off",
            run_target != 0 ? run_target : "counter");
    } else {
        kmsgf("event=payload_exact_touch_begin line=%d label=%s touch_name=%s touch_wait=%zu hold=0 force=0 text_rasterizer=%s haptic_mode=%s glyph_mode=%s run_target=%s marker_mode=%s",
            line_number, label, touch_name, touch_wait,
            text_rasterizer != 0 ? text_rasterizer : "default",
            haptic_mode != 0 ? haptic_mode : "off",
            glyph_mode != 0 ? glyph_mode : "off",
            run_target != 0 ? run_target : "counter", marker_mode);
        payload_acm_markerf("event=payload_exact_touch_begin label=%s touch_name=%s touch_wait=%zu hold=0 force=0 text_rasterizer=%s haptic_mode=%s glyph_mode=%s run_target=%s marker_mode=%s",
            label, touch_name, touch_wait,
            text_rasterizer != 0 ? text_rasterizer : "default",
            haptic_mode != 0 ? haptic_mode : "off",
            glyph_mode != 0 ? glyph_mode : "off",
            run_target != 0 ? run_target : "counter", marker_mode);
    }

    if (run_bounded_stage0_program(drm_probe, probe_argv, profile_path,
                probe_stderr, 20, 0, 0, 0, 0, 0, 0, 0, &probe_outcome) != 0 ||
            stat(profile_path, &profile_stat) != 0 ||
            !S_ISREG(profile_stat.st_mode) || profile_stat.st_size == 0) {
        kmsgf("event=payload_drm_probe_done line=%d label=%s result=failed timed_out=%d status=%d signal=%d errno=%d",
            line_number, label, probe_outcome.timed_out,
            probe_outcome.status, probe_outcome.signal_number, errno);
        payload_acm_markerf("event=payload_drm_probe_done label=%s result=failed timed_out=%d status=%d signal=%d errno=%d",
            label, probe_outcome.timed_out, probe_outcome.status,
            probe_outcome.signal_number, errno);
        return -1;
    }
    payload_acm_markerf("event=payload_drm_probe_done label=%s result=ok profile=%s bytes=%lld",
        label, profile_path, (long long)profile_stat.st_size);

    (void)input_ensure_event_nodes();
    if (run_bounded_stage0_program(exact_host, exact_argv, exact_output,
                exact_output, (unsigned int)(touch_wait + 150), touch_name,
                touch_wait_text, text_rasterizer, haptic_mode, glyph_mode,
                run_target, marker_mode, &exact_outcome) != 0) {
        kmsgf("event=payload_exact_drm_done line=%d label=%s result=failed timed_out=%d status=%d signal=%d errno=%d",
            line_number, label, exact_outcome.timed_out,
            exact_outcome.status, exact_outcome.signal_number, errno);
        payload_acm_markerf("event=payload_exact_drm_done label=%s result=failed timed_out=%d status=%d signal=%d errno=%d",
            label, exact_outcome.timed_out, exact_outcome.status,
            exact_outcome.signal_number, errno);
        return -1;
    }

    kmsgf("event=payload_exact_drm_done line=%d label=%s result=ok timed_out=0 status=0 signal=0",
        line_number, label);
    payload_acm_markerf("event=payload_exact_drm_done label=%s result=ok timed_out=0 status=0 signal=0",
        label);
    return 0;
}

static unsigned int count_dir_entries_quiet(const char *path,
        const char *prefix, int no_colon) {
    DIR *dir;
    struct dirent *entry;
    unsigned int count = 0;
    size_t prefix_len = prefix == 0 ? 0 : strlen(prefix);

    dir = opendir(path);
    if (dir == 0) {
        return 0;
    }
    while ((entry = readdir(dir)) != 0) {
        if (strcmp(entry->d_name, ".") == 0 ||
                strcmp(entry->d_name, "..") == 0) {
            continue;
        }
        if (prefix_len > 0 &&
                strncmp(entry->d_name, prefix, prefix_len) != 0) {
            continue;
        }
        if (no_colon && strchr(entry->d_name, ':') != 0) {
            continue;
        }
        count++;
    }
    (void)closedir(dir);
    return count;
}

static unsigned int count_usb_nonroot_devices(void) {
    DIR *dir;
    struct dirent *entry;
    unsigned int count = 0;

    dir = opendir("/sys/bus/usb/devices");
    if (dir == 0) {
        return 0;
    }
    while ((entry = readdir(dir)) != 0) {
        if (strcmp(entry->d_name, ".") == 0 ||
                strcmp(entry->d_name, "..") == 0 ||
                strchr(entry->d_name, ':') != 0 ||
                strncmp(entry->d_name, "usb", 3) == 0) {
            continue;
        }
        count++;
    }
    (void)closedir(dir);
    return count;
}

static int kernel_module_loaded_quiet(const char *name) {
    FILE *file;
    char line[256];
    size_t name_len = strlen(name);
    int loaded = 0;

    file = fopen("/proc/modules", "r");
    if (file == 0) {
        return 0;
    }
    while (fgets(line, sizeof(line), file) != 0) {
        if (strncmp(line, name, name_len) == 0 && line[name_len] == ' ') {
            loaded = 1;
            break;
        }
    }
    (void)fclose(file);
    return loaded;
}

static int file_contains_quiet(const char *path, const char *needle) {
    FILE *file;
    char line[512];
    int found = 0;

    file = fopen(path, "r");
    if (file == 0) {
        return 0;
    }
    while (fgets(line, sizeof(line), file) != 0) {
        if (strstr(line, needle) != 0) {
            found = 1;
            break;
        }
    }
    (void)fclose(file);
    return found;
}

#define EXPOSE_HOST_ROLE_WRITE_MAX 15

struct expose_host_role_write_diag {
    unsigned int sequence;
    unsigned int attempts;
    unsigned int successes;
    int errnos[EXPOSE_HOST_ROLE_WRITE_MAX];
};

static struct expose_host_role_write_diag host_role_write_diag;

static void host_role_write_diag_begin(void) {
    static unsigned int next_sequence;

    memset(&host_role_write_diag, 0, sizeof(host_role_write_diag));
    host_role_write_diag.sequence = ++next_sequence;
}

static int host_role_write_diag_try(const char *path, const char *value) {
    int result_errno;

    result_errno = write_sysfs_value_errno(path, value);
    if (host_role_write_diag.attempts < EXPOSE_HOST_ROLE_WRITE_MAX) {
        host_role_write_diag.errnos[host_role_write_diag.attempts] =
            result_errno;
    }
    host_role_write_diag.attempts++;
    if (result_errno == 0) {
        host_role_write_diag.successes++;
    }
    return result_errno;
}

static void host_role_write_diag_format(char *buffer, size_t buffer_size) {
    size_t offset = 0;
    unsigned int i;

    if (buffer_size == 0) {
        return;
    }
    buffer[0] = '\0';
    for (i = 0; i < host_role_write_diag.attempts &&
            i < EXPOSE_HOST_ROLE_WRITE_MAX; i++) {
        append_summaryf(buffer, buffer_size, &offset, "%s%d",
            i == 0 ? "" : "/", host_role_write_diag.errnos[i]);
    }
    if (offset == 0) {
        snprintf(buffer, buffer_size, "-");
    }
}

static void usb_snapshot_read_value(const char *path, char *buffer,
        size_t buffer_size) {
    size_t i;

    if (buffer_size == 0) {
        return;
    }
    if (read_trimmed_file(path, buffer, buffer_size) != 0) {
        snprintf(buffer, buffer_size, "-");
        return;
    }
    if (buffer[0] == '\0') {
        snprintf(buffer, buffer_size, "empty");
        return;
    }
    for (i = 0; buffer[i] != '\0'; i++) {
        if (buffer[i] == ' ' || buffer[i] == '\t' ||
                buffer[i] == '\r' || buffer[i] == '\n') {
            buffer[i] = '_';
        }
    }
}

static void usb_snapshot_read_milli_value(const char *path, char *buffer,
        size_t buffer_size) {
    char raw[32];
    long value;
    char *endp;

    if (buffer_size == 0) {
        return;
    }
    if (read_trimmed_file(path, raw, sizeof(raw)) != 0) {
        snprintf(buffer, buffer_size, "-");
        return;
    }
    value = strtol(raw, &endp, 10);
    if (endp == raw) {
        snprintf(buffer, buffer_size, "-");
        return;
    }
    snprintf(buffer, buffer_size, "%ld", value / 1000L);
}

static void usb_host_snapshot_capture(struct expose_usb_host_snapshot *snapshot,
        unsigned int role_writes) {
    memset(snapshot, 0, sizeof(*snapshot));
    snapshot->role_writes = role_writes;
    snapshot->host_write_sequence = host_role_write_diag.sequence;
    snapshot->host_write_attempts = host_role_write_diag.attempts;
    snapshot->host_write_successes = host_role_write_diag.successes;
    host_role_write_diag_format(snapshot->host_write_errno,
        sizeof(snapshot->host_write_errno));
    snapshot->usb_entries = count_dir_entries_quiet("/sys/bus/usb/devices",
        0, 0);
    snapshot->usb_devices = count_dir_entries_quiet("/sys/bus/usb/devices",
        0, 1);
    snapshot->usb_nonroot_devices = count_usb_nonroot_devices();
    snapshot->typec_entries = count_dir_entries_quiet("/sys/class/typec",
        0, 0);
    snapshot->udc_entries = count_dir_entries_quiet("/sys/class/udc",
        0, 0);
    snapshot->hidraw_entries = count_dir_entries_quiet("/sys/class/hidraw",
        0, 0);
    snapshot->input_sys_entries = count_dir_entries_quiet("/sys/class/input",
        "event", 0);
    snapshot->input_dev_entries = count_dir_entries_quiet("/dev/input",
        "event", 0);
    snapshot->ssusb_exists = path_exists_quiet(
        "/sys/devices/platform/soc/a600000.ssusb") ? 1 : 0;
    snapshot->ssusb_driver = path_exists_quiet(
        "/sys/devices/platform/soc/a600000.ssusb/driver") ? 1 : 0;
    snapshot->dwc3_exists = path_exists_quiet(
        "/sys/devices/platform/soc/a600000.ssusb/a600000.dwc3") ? 1 : 0;
    snapshot->dwc3_driver = path_exists_quiet(
        "/sys/devices/platform/soc/a600000.ssusb/a600000.dwc3/driver") ? 1 : 0;
    snapshot->xhci_driver = path_exists_quiet(
        "/sys/bus/platform/drivers/xhci-hcd") ? 1 : 0;
    snapshot->pmic_glink_device =
        path_exists_quiet("/sys/bus/platform/devices/soc:qcom,pmic_glink") ||
        path_exists_quiet("/sys/devices/platform/soc:qcom,pmic_glink") ||
        path_exists_quiet("/sys/devices/platform/soc/soc:qcom,pmic_glink") ||
        path_exists_quiet("/sys/devices/platform/soc/qcom,pmic_glink") ? 1 : 0;
    snapshot->ucsi_connector_device =
        path_exists_quiet(
            "/sys/devices/platform/soc:qcom,pmic_glink/qcom,ucsi/connector") ||
        path_exists_quiet(
            "/sys/devices/platform/soc/qcom,pmic_glink/qcom,ucsi/connector") ||
        path_exists_quiet(
            "/sys/devices/platform/soc/soc:qcom,pmic_glink/soc:qcom,pmic_glink:qcom,ucsi/typec/port0")
        ? 1 : 0;
    snapshot->pmic_glink_bus_device = path_exists_quiet(
        "/sys/bus/platform/devices/soc:qcom,pmic_glink") ? 1 : 0;
    snapshot->pmic_glink_soc_device = path_exists_quiet(
        "/sys/devices/platform/soc/soc:qcom,pmic_glink") ? 1 : 0;
    snapshot->pmic_glink_log_device = path_exists_quiet(
        "/sys/devices/platform/soc/soc:qcom,pmic_glink_log") ? 1 : 0;
    snapshot->ucsi_device = path_exists_quiet(
        "/sys/devices/platform/soc/soc:qcom,pmic_glink/soc:qcom,pmic_glink:qcom,ucsi") ? 1 : 0;
    snapshot->ucsi_typec_port = path_exists_quiet(
        "/sys/devices/platform/soc/soc:qcom,pmic_glink/soc:qcom,pmic_glink:qcom,ucsi/typec/port0") ? 1 : 0;
    snapshot->ucsi_power_supply = path_exists_quiet(
        "/sys/devices/platform/soc/soc:qcom,pmic_glink/soc:qcom,pmic_glink:qcom,ucsi/power_supply") ||
        path_exists_quiet(
            "/sys/class/power_supply/ucsi-source-psy-soc:qcom,pmic_glink:qcom,ucsi1") ? 1 : 0;
    snapshot->altmode_device = path_exists_quiet(
        "/sys/devices/platform/soc/soc:qcom,pmic_glink/soc:qcom,pmic_glink:qcom,altmode") ? 1 : 0;
    snapshot->battery_charger_device = path_exists_quiet(
        "/sys/devices/platform/soc/soc:qcom,pmic_glink/soc:qcom,pmic_glink:qcom,battery_charger") ? 1 : 0;
    snapshot->battery_debug_device = path_exists_quiet(
        "/sys/devices/platform/soc/soc:qcom,pmic_glink_log/soc:qcom,pmic_glink_log:qcom,battery_debug") ? 1 : 0;
    snapshot->charger_ulog_device = path_exists_quiet(
        "/sys/devices/platform/soc/soc:qcom,pmic_glink_log/soc:qcom,pmic_glink_log:qcom,charger_ulog_glink") ? 1 : 0;
    snapshot->glink_adc_device = path_exists_quiet(
        "/sys/devices/platform/soc/soc:qcom,pmic_glink_log/soc:qcom,pmic_glink_log:qcom,glink-adc") ? 1 : 0;
    snapshot->pmic_glink_debug_device = path_exists_quiet(
        "/sys/devices/platform/soc/soc:qcom,pmic_glink_log/soc:qcom,pmic_glink_log:qcom,pmic_glink_debug") ? 1 : 0;
    snapshot->pmic_glink_driver =
        path_exists_quiet("/sys/bus/platform/drivers/qti_pmic_glink") ||
        path_exists_quiet("/sys/bus/platform/drivers/pmic_glink") ? 1 : 0;
    snapshot->ucsi_glink_driver =
        path_exists_quiet("/sys/bus/platform/drivers/ucsi_qti_glink") ||
        path_exists_quiet("/sys/bus/platform/drivers/ucsi_glink") ||
        path_exists_quiet("/sys/bus/platform/drivers/ucsi-qti-glink") ? 1 : 0;
    snapshot->battery_charger_driver =
        path_exists_quiet("/sys/bus/platform/drivers/qti_battery_charger") ||
        path_exists_quiet("/sys/bus/platform/drivers/qcom,battery_charger") ? 1 : 0;
    snapshot->altmode_glink_driver =
        path_exists_quiet("/sys/bus/platform/drivers/altmode_glink") ? 1 : 0;
    snapshot->pmic_glink_deferred =
        file_contains_quiet("/sys/kernel/debug/devices_deferred",
            "pmic_glink");
    snapshot->ucsi_deferred =
        file_contains_quiet("/sys/kernel/debug/devices_deferred", "ucsi");
    snapshot->ssusb_deferred =
        file_contains_quiet("/sys/kernel/debug/devices_deferred", "ssusb") ||
        file_contains_quiet("/sys/kernel/debug/devices_deferred", "a600000");
    snapshot->mod_qti_pmic_glink =
        kernel_module_loaded_quiet("qti_pmic_glink");
    snapshot->mod_ucsi_qti_glink =
        kernel_module_loaded_quiet("ucsi_qti_glink");
    snapshot->mod_fsa4480_i2c =
        kernel_module_loaded_quiet("fsa4480_i2c");
    snapshot->mod_wcd_usbss_i2c =
        kernel_module_loaded_quiet("wcd_usbss_i2c");
    snapshot->mod_qti_battery_charger =
        kernel_module_loaded_quiet("qti_battery_charger");
    snapshot->mod_qti_battery_debug =
        kernel_module_loaded_quiet("qti_battery_debug");
    snapshot->mod_charger_ulog_glink =
        kernel_module_loaded_quiet("charger_ulog_glink");
    snapshot->mod_altmode_glink =
        kernel_module_loaded_quiet("altmode_glink");
    snapshot->mod_qti_glink_adc =
        kernel_module_loaded_quiet("qti_glink_adc");
    snapshot->mod_pmic_glink_debug =
        kernel_module_loaded_quiet("pmic_glink_debug");
    snapshot->mod_dwc3_msm =
        kernel_module_loaded_quiet("dwc3_msm");
    snapshot->mod_repeater =
        kernel_module_loaded_quiet("repeater");
    snapshot->mod_repeater_qti_pmic_eusb2 =
        kernel_module_loaded_quiet("repeater_qti_pmic_eusb2");
    snapshot->mod_phy_msm_snps_eusb2 =
        kernel_module_loaded_quiet("phy_msm_snps_eusb2");
    snapshot->mod_phy_msm_m31_eusb2 =
        kernel_module_loaded_quiet("phy_msm_m31_eusb2");
    snapshot->mod_phy_msm_ssusb_qmp =
        kernel_module_loaded_quiet("phy_msm_ssusb_qmp");
    snapshot->mod_xhci_sideband =
        kernel_module_loaded_quiet("xhci_sideband");
    snapshot->mod_qcom_ipc_logging =
        kernel_module_loaded_quiet("qcom_ipc_logging");
    snapshot->mod_qmi_helpers =
        kernel_module_loaded_quiet("qmi_helpers");
    snapshot->mod_qcom_glink =
        kernel_module_loaded_quiet("qcom_glink");
    snapshot->mod_qcom_glink_smem =
        kernel_module_loaded_quiet("qcom_glink_smem");
    snapshot->mod_rproc_qcom_common =
        kernel_module_loaded_quiet("rproc_qcom_common");
    snapshot->mod_pdr_interface =
        kernel_module_loaded_quiet("pdr_interface");
    snapshot->mod_glink_probe =
        kernel_module_loaded_quiet("glink_probe");
    snapshot->mod_qcom_smd =
        kernel_module_loaded_quiet("qcom_smd");
    snapshot->mod_smem =
        kernel_module_loaded_quiet("smem");
    snapshot->mod_qcom_ipcc =
        kernel_module_loaded_quiet("qcom_ipcc");
    snapshot->mod_qcom_glink_spss =
        kernel_module_loaded_quiet("qcom_glink_spss");
    snapshot->mod_qrtr =
        kernel_module_loaded_quiet("qrtr");
    snapshot->pixel_usb3_exists = path_exists_quiet(
        "/sys/bus/platform/devices/c450000.usb3") ? 1 : 0;
    snapshot->pixel_usb3_driver = path_exists_quiet(
        "/sys/bus/platform/devices/c450000.usb3/driver") ? 1 : 0;
    snapshot->pixel_dwc3_exists = path_exists_quiet(
        "/sys/bus/platform/devices/c400000.dwc3") ? 1 : 0;
    snapshot->pixel_dwc3_driver = path_exists_quiet(
        "/sys/bus/platform/devices/c400000.dwc3/driver") ? 1 : 0;
    snapshot->pixel_phy_exists = path_exists_quiet(
        "/sys/bus/platform/devices/c410000.usb_phy") ? 1 : 0;
    snapshot->pixel_phy_driver = path_exists_quiet(
        "/sys/bus/platform/devices/c410000.usb_phy/driver") ? 1 : 0;
    snapshot->pixel_role_sw_driver = path_exists_quiet(
        "/sys/bus/platform/drivers/google-usb-role-sw") ? 1 : 0;
    snapshot->pixel_xhci_exists = path_exists_quiet(
        "/sys/devices/platform/simple_usb_bus/c450000.usb3/c400000.dwc3/xhci-hcd.6.auto") ||
        path_exists_quiet("/sys/bus/platform/devices/xhci-hcd.6.auto") ? 1 : 0;
    snapshot->pixel_xhci_driver = path_exists_quiet(
        "/sys/devices/platform/simple_usb_bus/c450000.usb3/c400000.dwc3/xhci-hcd.6.auto/driver") ||
        path_exists_quiet("/sys/bus/platform/devices/xhci-hcd.6.auto/driver") ? 1 : 0;
    usb_snapshot_read_value(
        "/sys/class/usb_role/a600000.ssusb-role-switch/role",
        snapshot->ssusb_role, sizeof(snapshot->ssusb_role));
    usb_snapshot_read_value(
        "/sys/class/usb_role/a600000.dwc3-role-switch/role",
        snapshot->dwc3_role, sizeof(snapshot->dwc3_role));
    usb_snapshot_read_value(
        "/sys/class/usb_role/i2c-10-003e-eusb2-repeater-role-switch/role",
        snapshot->repeater_role, sizeof(snapshot->repeater_role));
    usb_snapshot_read_value(
        "/sys/class/usb_role/c450000.usb3-role-switch/role",
        snapshot->pixel_usb3_role, sizeof(snapshot->pixel_usb3_role));
    usb_snapshot_read_value(
        "/sys/class/usb_role/c400000.dwc3-role-switch/role",
        snapshot->pixel_dwc3_role, sizeof(snapshot->pixel_dwc3_role));
    usb_snapshot_read_value(
        "/sys/class/usb_role/c410000.usb_phy-role-switch/role",
        snapshot->pixel_phy_role, sizeof(snapshot->pixel_phy_role));
    usb_snapshot_read_value(
        "/sys/class/usb_role/max77759tcpc-spmi@4-role-switch/role",
        snapshot->pixel_tcpc_role, sizeof(snapshot->pixel_tcpc_role));
    usb_snapshot_read_value("/sys/class/typec/port0/data_role",
        snapshot->typec_data_role, sizeof(snapshot->typec_data_role));
    if (strcmp(snapshot->typec_data_role, "-") == 0) {
        usb_snapshot_read_value(
            "/sys/devices/platform/soc/soc:qcom,pmic_glink/soc:qcom,pmic_glink:qcom,ucsi/typec/port0/data_role",
            snapshot->typec_data_role, sizeof(snapshot->typec_data_role));
    }
    usb_snapshot_read_value("/sys/class/typec/port0/power_role",
        snapshot->typec_power_role, sizeof(snapshot->typec_power_role));
    if (strcmp(snapshot->typec_power_role, "-") == 0) {
        usb_snapshot_read_value(
            "/sys/devices/platform/soc/soc:qcom,pmic_glink/soc:qcom,pmic_glink:qcom,ucsi/typec/port0/power_role",
            snapshot->typec_power_role, sizeof(snapshot->typec_power_role));
    }
    usb_snapshot_read_value("/sys/class/typec/port0/port_type",
        snapshot->typec_port_type, sizeof(snapshot->typec_port_type));
    usb_snapshot_read_value("/sys/class/typec/port0/preferred_role",
        snapshot->typec_preferred_role, sizeof(snapshot->typec_preferred_role));
    if (strcmp(snapshot->typec_preferred_role, "-") == 0) {
        usb_snapshot_read_value(
            "/sys/devices/platform/soc/soc:qcom,pmic_glink/soc:qcom,pmic_glink:qcom,ucsi/typec/port0/preferred_role",
            snapshot->typec_preferred_role,
            sizeof(snapshot->typec_preferred_role));
    }
    usb_snapshot_read_value("/sys/devices/platform/soc/a600000.ssusb/mode",
        snapshot->mode, sizeof(snapshot->mode));
    usb_snapshot_read_value(
        "/sys/devices/platform/soc/a600000.ssusb/dynamic_disable",
        snapshot->dynamic_disable, sizeof(snapshot->dynamic_disable));
    usb_snapshot_read_value("/sys/devices/platform/soc/a600000.ssusb/bus_vote",
        snapshot->bus_vote, sizeof(snapshot->bus_vote));
    usb_snapshot_read_value("/sys/devices/platform/soc/a600000.ssusb/orientation",
        snapshot->orientation, sizeof(snapshot->orientation));
    usb_snapshot_read_value("/sys/devices/platform/soc/a600000.ssusb/speed",
        snapshot->speed, sizeof(snapshot->speed));
    usb_snapshot_read_value("/config/usb_gadget/expose/UDC",
        snapshot->gadget_udc, sizeof(snapshot->gadget_udc));
    snapshot->gadget_udc_bound =
        (strcmp(snapshot->gadget_udc, "-") != 0 &&
         strcmp(snapshot->gadget_udc, "empty") != 0) ? 1 : 0;
    usb_snapshot_read_value("/sys/class/power_supply/usb/online",
        snapshot->usb_online, sizeof(snapshot->usb_online));
    usb_snapshot_read_value("/sys/class/power_supply/usb/present",
        snapshot->usb_present, sizeof(snapshot->usb_present));
    usb_snapshot_read_value("/sys/class/power_supply/usb/usb_type",
        snapshot->usb_type, sizeof(snapshot->usb_type));
    usb_snapshot_read_milli_value("/sys/class/power_supply/usb/voltage_now",
        snapshot->usb_mv, sizeof(snapshot->usb_mv));
    usb_snapshot_read_milli_value("/sys/class/power_supply/usb/current_now",
        snapshot->usb_ma, sizeof(snapshot->usb_ma));
    usb_snapshot_read_value(
        "/sys/class/power_supply/tcpm-source-psy-spmi-max77759tcpc/online",
        snapshot->tcpm_online, sizeof(snapshot->tcpm_online));
    usb_snapshot_read_value(
        "/sys/class/power_supply/tcpm-source-psy-spmi-max77759tcpc/usb_type",
        snapshot->tcpm_type, sizeof(snapshot->tcpm_type));
    usb_snapshot_read_milli_value(
        "/sys/class/power_supply/tcpm-source-psy-spmi-max77759tcpc/voltage_now",
        snapshot->tcpm_mv, sizeof(snapshot->tcpm_mv));
    usb_snapshot_read_milli_value(
        "/sys/class/power_supply/tcpm-source-psy-spmi-max77759tcpc/current_now",
        snapshot->tcpm_ma, sizeof(snapshot->tcpm_ma));
    usb_snapshot_read_value("/sys/class/power_supply/gcpm/online",
        snapshot->gcpm_online, sizeof(snapshot->gcpm_online));
    usb_snapshot_read_value("/sys/class/power_supply/main-charger/online",
        snapshot->main_charger_online, sizeof(snapshot->main_charger_online));
    usb_snapshot_read_value("/sys/class/power_supply/battery/status",
        snapshot->battery_status, sizeof(snapshot->battery_status));
}

static int input_device_known(const struct expose_input_device *devices,
        size_t device_count, const char *path) {
    size_t i;

    for (i = 0; i < device_count; i++) {
        if (devices[i].fd >= 0 && strcmp(devices[i].path, path) == 0) {
            return 1;
        }
    }
    return 0;
}

static size_t input_open_devices(struct expose_input_device *devices,
        size_t device_count, size_t max_devices) {
    unsigned int index;

    (void)input_ensure_event_nodes();
    for (index = 0; index < EXPOSE_INPUT_SCAN_MAX_INDEX && device_count < max_devices; index++) {
        char path[64];
        int fd;

        snprintf(path, sizeof(path), "/dev/input/event%u", index);
        if (input_device_known(devices, device_count, path)) {
            continue;
        }
        fd = open(path, O_RDWR | O_NONBLOCK | O_CLOEXEC);
        if (fd < 0) {
            fd = open(path, O_RDONLY | O_NONBLOCK | O_CLOEXEC);
        }
        if (fd < 0) {
            continue;
        }
        devices[device_count].fd = fd;
        snprintf(devices[device_count].path, sizeof(devices[device_count].path),
            "%s", path);
        device_count++;
    }
    return device_count;
}

static int input_emit_event(int fd, unsigned short type, unsigned short code,
        int value) {
    struct expose_input_event ev;

    memset(&ev, 0, sizeof(ev));
    (void)gettimeofday(&ev.time, 0);
    ev.type = type;
    ev.code = code;
    ev.value = value;
    return write_all(fd, &ev, sizeof(ev));
}

static unsigned int input_set_feedback_leds(
        const struct expose_input_device *devices, size_t device_count,
        int value) {
    unsigned int ok = 0;
    size_t i;

    for (i = 0; i < device_count; i++) {
        if (devices[i].fd < 0) {
            continue;
        }
        if (input_emit_event(devices[i].fd, EXPOSE_EV_LED,
                    EXPOSE_LED_CAPSL, value) == 0 &&
                input_emit_event(devices[i].fd, EXPOSE_EV_LED,
                    EXPOSE_LED_NUML, value ? 0 : 1) == 0 &&
                input_emit_event(devices[i].fd, EXPOSE_EV_SYN,
                    EXPOSE_SYN_REPORT, 0) == 0) {
            ok++;
        }
    }
    return ok;
}

static unsigned int input_disconnect_usb_gadget(void) {
    unsigned int ok = 0;

    if (write_sysfs_value("/config/usb_gadget/expose/UDC", "\n") == 0) {
        ok++;
    }
    {
        DIR *dir = opendir("/sys/class/udc");
        struct dirent *entry;

        if (dir != 0) {
            while ((entry = readdir(dir)) != 0) {
                char path[160];

                if (strcmp(entry->d_name, ".") == 0 ||
                        strcmp(entry->d_name, "..") == 0) {
                    continue;
                }
                if (snprintf(path, sizeof(path),
                            "/sys/class/udc/%s/soft_connect",
                            entry->d_name) >= (int)sizeof(path)) {
                    continue;
                }
                if (write_sysfs_value(path, "0\n") == 0) {
                    ok++;
                }
            }
            (void)closedir(dir);
        }
    }
    return ok;
}

static int cmd_disconnect_usb_gadget(int line_number, char **argv) {
    const char *label = argv[0];
    const char *out_path = argv[1];
    unsigned int ok;
    char summary[160];

    ok = input_disconnect_usb_gadget();
    kmsgf("event=payload_disconnect_usb_gadget line=%d label=%s ok=%u",
        line_number, label, ok);
    payload_acm_markerf("event=payload_disconnect_usb_gadget label=%s ok=%u",
        label, ok);
    payload_hid_markerf("disc_gadget label=%s ok=%u", label, ok);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_disconnect_usb_gadget label=%s ok=%u",
        label, ok);
#endif

    snprintf(summary, sizeof(summary), "label=%s\nok=%u\n", label, ok);
    if (write_payload_output_file(out_path, summary, strlen(summary)) != 0) {
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, errno);
        return -1;
    }
    return 0;
}

static unsigned int input_force_pixel_typec_stock_roles(void) {
    // @ref LLP 0116#progress-note-pixel-d4-keyboard-observe-payload-and-topology-miss - mirror only the stock Android port0 role state before broader USB role writes.
    static const struct {
        const char *path;
        const char *value;
    } stock_role_writes[] = {
        { "/sys/class/typec/port0/power_role", "source\n" },
        { "/sys/class/typec/port0/data_role", "host\n" },
    };
    unsigned int ok;
    size_t i;

    ok = input_disconnect_usb_gadget();
    for (i = 0; i < sizeof(stock_role_writes) / sizeof(stock_role_writes[0]); i++) {
        int fd = open(stock_role_writes[i].path, O_WRONLY | O_CLOEXEC);
        if (fd < 0) {
            continue;
        }
        if (write_all(fd, stock_role_writes[i].value,
                    strlen(stock_role_writes[i].value)) == 0) {
            ok++;
        }
        (void)close(fd);
    }
    return ok;
}

// @ref LLP 0130#progress-note-2026-05-02t1308z-pixel-d4-direct-role-switch-write-probe-010-breakthrough
// Direct role-switch writes that bypass typec-port0 partner-PD negotiation.
// Probe 010 proved this brings up xhci-hcd + root hubs even on direct cable
// to a non-PD Linux host.
//
// HOWEVER: probe 011 v1/v2/v3 (which call this function from inside the
// keyboard observer's loop AT elapsed=host_force_delay_seconds) failed to
// reproduce probe 010's host-mode result — the c450 role-switch reverted
// from "host" to "device" within 2 seconds of the write. Probe 010's
// .rc-driven writes at the very start of stage0 (before drm-target-smoke
// or any other init) DID stick. So this function may not be useful inside
// the observer's host-action dispatch yet; prefer pure-.rc payloads for
// now (see expose-pixel-direct-role-write-010.rc /
// expose-pixel-direct-role-keyboard-watch-012.rc).
static unsigned int input_force_pixel_direct_role_host(void) {
    static const struct {
        const char *path;
        const char *value;
    } direct_writes[] = {
        { "/sys/class/usb_role/c450000.usb3-role-switch/role", "host\n" },
        { "/sys/class/usb_role/i2c-10-003e-eusb2-repeater-role-switch/role", "host\n" },
        { "/sys/devices/platform/simple_usb_bus/c450000.usb3/desired_role", "host\n" },
    };
    unsigned int ok = 0;
    size_t i;

    for (i = 0; i < sizeof(direct_writes) / sizeof(direct_writes[0]); i++) {
        int fd = open(direct_writes[i].path, O_WRONLY | O_CLOEXEC);
        if (fd < 0) {
            continue;
        }
        if (write_all(fd, direct_writes[i].value,
                    strlen(direct_writes[i].value)) == 0) {
            ok++;
        }
        (void)close(fd);
    }
    return ok;
}

static unsigned int input_force_pixel_typec_ladder(unsigned int step) {
    unsigned int ok;

    ok = input_disconnect_usb_gadget();
    if (step >= 1) {
        if (write_sysfs_value("/sys/class/typec/port0/power_role",
                    "source\n") == 0) {
            ok++;
        }
        if (write_sysfs_value("/sys/class/typec/port0/data_role",
                    "host\n") == 0) {
            ok++;
        }
    }
    if (step >= 2 &&
            write_sysfs_value(
                "/sys/class/usb_role/max77759tcpc-spmi@4-role-switch/role",
                "host\n") == 0) {
        ok++;
    }
    if (step >= 3 &&
            write_sysfs_value(
                "/sys/class/usb_role/c450000.usb3-role-switch/role",
                "host\n") == 0) {
        ok++;
    }
    if (step >= 4 &&
            write_sysfs_value(
                "/sys/class/usb_role/c400000.dwc3-role-switch/role",
                "host\n") == 0) {
        ok++;
    }
    if (step >= 5 &&
            write_sysfs_value(
                "/sys/class/usb_role/c410000.usb_phy-role-switch/role",
                "host\n") == 0) {
        ok++;
    }
    return ok;
}

static unsigned int input_force_nothing_ssusb_host(void) {
    unsigned int ok;

    ok = input_disconnect_usb_gadget();
    host_role_write_diag_begin();
    /* @ref LLP 0128#progress-note-2026-05-01t2055z-clear-fixed-closure-role-split - Clear's authoritative host trigger is the ssusb role switch; UCSI data_role writes remain diagnostic only. */
    if (host_role_write_diag_try(
                "/sys/class/usb_role/a600000.ssusb-role-switch/role",
                "host\n") == 0) {
        ok++;
    }
    return ok;
}

static unsigned int input_force_host_roles(void) {
    static const char *const role_paths[] = {
        "/sys/class/typec/port0/power_role",
        "/sys/class/typec/port0/data_role",
        "/sys/devices/platform/soc/soc:qcom,pmic_glink/soc:qcom,pmic_glink:qcom,ucsi/typec/port0/power_role",
        "/sys/devices/platform/soc/soc:qcom,pmic_glink/soc:qcom,pmic_glink:qcom,ucsi/typec/port0/data_role",
        "/sys/class/usb_role/a600000.ssusb-role-switch/role",
        "/sys/class/usb_role/a600000.dwc3-role-switch/role",
        "/sys/class/usb_role/i2c-10-003e-eusb2-repeater-role-switch/role",
        "/sys/class/usb_role/c450000.usb3-role-switch/role",
        "/sys/class/usb_role/c400000.dwc3-role-switch/role",
        "/sys/class/usb_role/c410000.usb_phy-role-switch/role",
        "/sys/class/usb_role/max77759tcpc-spmi@4-role-switch/role",
    };
    static const char *const host_mode_paths[] = {
        "/sys/devices/platform/soc/a600000.ssusb/mode",
    };
    static const struct {
        const char *path;
        const char *value;
    } host_enable_writes[] = {
        { "/sys/devices/platform/soc/soc:qcom,pmic_glink/soc:qcom,pmic_glink:qcom,ucsi/typec/port0/preferred_role", "source\n" },
        { "/sys/devices/platform/soc/a600000.ssusb/dynamic_disable", "0\n" },
        { "/sys/devices/platform/soc/a600000.ssusb/bus_vote", "1\n" },
    };
    unsigned int ok;
    size_t i;

    ok = input_disconnect_usb_gadget();
    host_role_write_diag_begin();
    for (i = 0; i < sizeof(role_paths) / sizeof(role_paths[0]); i++) {
        const char *value = strstr(role_paths[i], "power_role") != 0 ?
            "source\n" : "host\n";
        if (host_role_write_diag_try(role_paths[i], value) == 0) {
            ok++;
        }
    }
    for (i = 0; i < sizeof(host_mode_paths) / sizeof(host_mode_paths[0]); i++) {
        if (host_role_write_diag_try(host_mode_paths[i], "host\n") == 0) {
            ok++;
        }
    }
    for (i = 0; i < sizeof(host_enable_writes) / sizeof(host_enable_writes[0]); i++) {
        if (host_role_write_diag_try(host_enable_writes[i].path,
                    host_enable_writes[i].value) == 0) {
            ok++;
        }
    }
    return ok;
}

static void input_close_devices(struct expose_input_device *devices,
        size_t device_count) {
    size_t i;

    for (i = 0; i < device_count; i++) {
        if (devices[i].fd >= 0) {
            (void)close(devices[i].fd);
            devices[i].fd = -1;
        }
    }
}

static void drm_draw_keyboard_observe_screen(uint32_t *pixels, uint32_t pitch,
        uint32_t width, uint32_t height, const char *label, size_t elapsed,
        size_t hold_seconds, unsigned int host_delay_remaining,
        unsigned int role_writes,
        unsigned int sys_events, size_t device_count, size_t key_events,
        unsigned int last_code, int last_value, const char *last_name) {
    unsigned int scale = width >= 1000 ? 9 : 5;
    uint32_t margin = width / 20;
    uint32_t line_y = height / 4;
    char line[96];

    drm_fill_rect(pixels, pitch, width, height, 0, 0, width, height, 0xff101418);
    drm_fill_rect(pixels, pitch, width, height, 0, 0, width, height / 8, 0xff1b5e20);
    drm_fill_rect(pixels, pitch, width, height, 0, height / 8, width, height / 8, 0xff0d47a1);
    drm_fill_rect(pixels, pitch, width, height, 0, height / 4, width, height / 16, 0xff4a148c);
    drm_draw_text(pixels, pitch, width, height, margin, line_y, scale,
        "EXPOSE D4 KBD", 0xffffffff);
    snprintf(line, sizeof(line), "EVDEV USB HOST");
    drm_draw_text(pixels, pitch, width, height, margin, line_y + scale * 10,
        scale / 2 + 1, line, 0xfff5f5f5);
    snprintf(line, sizeof(line), "TIME %zu OF %zu", elapsed, hold_seconds);
    drm_draw_text(pixels, pitch, width, height, margin, line_y + scale * 16,
        scale / 2 + 1, line, 0xfff5f5f5);
    if (host_delay_remaining > 0) {
        snprintf(line, sizeof(line), "HOST WAIT %u SYS %u OPEN %zu",
            host_delay_remaining, sys_events, device_count);
    } else {
        snprintf(line, sizeof(line), "ROLE %u SYS %u OPEN %zu",
            role_writes, sys_events, device_count);
    }
    drm_draw_text(pixels, pitch, width, height, margin, line_y + scale * 22,
        scale / 2 + 1, line, 0xfff5f5f5);
    snprintf(line, sizeof(line), "EVENTS %zu LAST %u %d %s",
        key_events, last_code, last_value, last_name);
    drm_draw_text(pixels, pitch, width, height, margin, line_y + scale * 28,
        scale / 2 + 1, line, 0xffffffff);
    drm_draw_text(pixels, pitch, width, height, margin, line_y + scale * 34,
        scale / 2 + 1, label, 0xfff5f5f5);
}

static void drm_draw_keyboard_usb_diag_screen(uint32_t *pixels, uint32_t pitch,
        uint32_t width, uint32_t height, const char *label, size_t elapsed,
        size_t hold_seconds, unsigned int host_delay_remaining,
        const struct expose_usb_host_snapshot *snapshot,
        unsigned int sys_events, size_t device_count, size_t key_events,
        unsigned int last_code, int last_value, const char *last_name) {
    unsigned int title_scale = width >= 1000 ? 9 : 5;
    unsigned int scale = title_scale / 2 + 1;
    uint32_t margin = width / 20;
    uint32_t line_y = height / 5;
    uint32_t step = scale * 7;
    char line[128];

    drm_fill_rect(pixels, pitch, width, height, 0, 0, width, height,
        0xff101418);
    drm_fill_rect(pixels, pitch, width, height, 0, 0, width, height / 8,
        0xff004d40);
    drm_fill_rect(pixels, pitch, width, height, 0, height / 8, width,
        height / 8, 0xffbf360c);
    drm_fill_rect(pixels, pitch, width, height, 0, height / 4, width,
        height / 16, 0xff4a148c);
    drm_draw_text(pixels, pitch, width, height, margin, line_y, title_scale,
        "EXPOSE D4 USB", 0xffffffff);
    if (host_delay_remaining > 0) {
        snprintf(line, sizeof(line), "HOST WAIT %u", host_delay_remaining);
    } else {
        snprintf(line, sizeof(line), "USB HOST DIAG");
    }
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10, scale, line, 0xfff5f5f5);
    snprintf(line, sizeof(line), "TIME %zu OF %zu", elapsed, hold_seconds);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step, scale, line, 0xfff5f5f5);
    snprintf(line, sizeof(line), "P R %s/%s/%s/%s W %u",
        snapshot->pixel_usb3_role, snapshot->pixel_dwc3_role,
        snapshot->pixel_phy_role, snapshot->pixel_tcpc_role,
        snapshot->role_writes);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 2, scale, line, 0xffffffff);
    snprintf(line, sizeof(line), "P D %d/%d %d/%d %d/%d GRS %d",
        snapshot->pixel_usb3_exists, snapshot->pixel_usb3_driver,
        snapshot->pixel_dwc3_exists, snapshot->pixel_dwc3_driver,
        snapshot->pixel_phy_exists, snapshot->pixel_phy_driver,
        snapshot->pixel_role_sw_driver);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 3, scale, line, 0xfff5f5f5);
    snprintf(line, sizeof(line), "N R %s/%s/%s",
        snapshot->ssusb_role, snapshot->dwc3_role,
        snapshot->repeater_role);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 4, scale, line, 0xfff5f5f5);
    snprintf(line, sizeof(line), "N D %d/%d %d/%d X %d U %u G %d",
        snapshot->ssusb_exists, snapshot->ssusb_driver,
        snapshot->dwc3_exists, snapshot->dwc3_driver,
        snapshot->xhci_driver, snapshot->udc_entries,
        snapshot->gadget_udc_bound);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 5, scale, line, 0xfff5f5f5);
    snprintf(line, sizeof(line), "USB %u/%u/%u HID %u TC %u",
        snapshot->usb_entries, snapshot->usb_devices,
        snapshot->usb_nonroot_devices, snapshot->hidraw_entries,
        snapshot->typec_entries);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 6, scale, line, 0xffffffff);
    snprintf(line, sizeof(line), "IN %u/%u OPEN %zu EV %zu",
        sys_events, snapshot->input_dev_entries, device_count, key_events);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 7, scale, line, 0xffffffff);
    snprintf(line, sizeof(line), "MODE %s DD %s BV %s",
        snapshot->mode, snapshot->dynamic_disable, snapshot->bus_vote);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 8, scale, line, 0xfff5f5f5);
    snprintf(line, sizeof(line), "LAST %u %d %s",
        last_code, last_value, last_name);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 9, scale, line, 0xffffffff);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 10, scale, label, 0xfff5f5f5);
}

static void drm_draw_typec_power_diag_screen(uint32_t *pixels, uint32_t pitch,
        uint32_t width, uint32_t height, const char *label, size_t elapsed,
        size_t hold_seconds, unsigned int host_delay_remaining,
        const struct expose_usb_host_snapshot *snapshot,
        unsigned int sys_events, size_t device_count, size_t key_events,
        int host_action, unsigned int host_action_step) {
    unsigned int title_scale = width >= 1000 ? 10 : 6;
    unsigned int scale = width >= 1000 ? 6 : 5;
    uint32_t margin = width / 18;
    uint32_t line_y = height / 5;
    uint32_t step = scale * 8;
    char line[128];

    drm_fill_rect(pixels, pitch, width, height, 0, 0, width, height,
        0xff101418);
    drm_fill_rect(pixels, pitch, width, height, 0, 0, width, height / 8,
        0xff00695c);
    drm_fill_rect(pixels, pitch, width, height, 0, height / 8, width,
        height / 8, 0xffe65100);
    drm_fill_rect(pixels, pitch, width, height, 0, height / 4, width,
        height / 16, 0xff283593);
    drm_draw_text(pixels, pitch, width, height, margin, line_y, title_scale,
        "EXPOSE D4 PWR", 0xffffffff);
    if (host_delay_remaining > 0) {
        snprintf(line, sizeof(line), "WAIT %u T %zu/%zu",
            host_delay_remaining, elapsed, hold_seconds);
    } else if (host_action == EXPOSE_KEYBOARD_HOST_ACTION_PIXEL_TYPEC_LADDER) {
        snprintf(line, sizeof(line), "L%u %s T %zu W %u",
            host_action_step, pixel_typec_ladder_step_name(host_action_step),
            elapsed, snapshot->role_writes);
    } else {
        snprintf(line, sizeof(line), "HOST T %zu/%zu W %u",
            elapsed, hold_seconds, snapshot->role_writes);
    }
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10, scale, line, 0xffffffff);
    snprintf(line, sizeof(line), "R C450 %s C400 %s",
        snapshot->pixel_usb3_role, snapshot->pixel_dwc3_role);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step, scale, line, 0xfff5f5f5);
    snprintf(line, sizeof(line), "R C410 %s TCPC %s",
        snapshot->pixel_phy_role, snapshot->pixel_tcpc_role);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 2, scale, line, 0xfff5f5f5);
    snprintf(line, sizeof(line), "D %d/%d %d/%d %d/%d GRS %d",
        snapshot->pixel_usb3_exists, snapshot->pixel_usb3_driver,
        snapshot->pixel_dwc3_exists, snapshot->pixel_dwc3_driver,
        snapshot->pixel_phy_exists, snapshot->pixel_phy_driver,
        snapshot->pixel_role_sw_driver);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 3, scale, line, 0xffffffff);
    snprintf(line, sizeof(line), "TC DR %s PR %s",
        snapshot->typec_data_role, snapshot->typec_power_role);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 4, scale, line, 0xffffffff);
    snprintf(line, sizeof(line), "TC PT %s PF %s XHCI %d/%d",
        snapshot->typec_port_type, snapshot->typec_preferred_role,
        snapshot->pixel_xhci_exists, snapshot->pixel_xhci_driver);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 5, scale, line, 0xffffffff);
    snprintf(line, sizeof(line), "USB O/P %s/%s %s",
        snapshot->usb_online, snapshot->usb_present, snapshot->usb_type);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 6, scale, line, 0xffffffff);
    snprintf(line, sizeof(line), "USB MV/MA %s/%s",
        snapshot->usb_mv, snapshot->usb_ma);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 7, scale, line, 0xfff5f5f5);
    snprintf(line, sizeof(line), "TC O %s %s %s/%s",
        snapshot->tcpm_online, snapshot->tcpm_type,
        snapshot->tcpm_mv, snapshot->tcpm_ma);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 8, scale, line, 0xfff5f5f5);
    snprintf(line, sizeof(line), "U %u/%u/%u H %u TC %u",
        snapshot->usb_entries, snapshot->usb_devices,
        snapshot->usb_nonroot_devices, snapshot->hidraw_entries,
        snapshot->typec_entries);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 9, scale, line, 0xffffffff);
    snprintf(line, sizeof(line), "EV %u/%u O %zu K %zu BAT %s",
        sys_events, snapshot->input_dev_entries, device_count, key_events,
        snapshot->battery_status);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 10, scale, line, 0xffffffff);
    snprintf(line, sizeof(line), "GCPM %s MAIN %s %s",
        snapshot->gcpm_online, snapshot->main_charger_online, label);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 11, scale, line, 0xfff5f5f5);
}

// @ref LLP 0116#progress-note-pixel-type-c-ladder-durable-stage0-sink-2026-05-01 - Pixel D4 no-handoff runs need recoverable per-step counters after stock restore.
// @ref LLP 0120#evidence-channel - Clear D4 host handoff drops same-boot USB control, so hostdiag snapshots need /metadata.
static int keyboard_write_durable_marker_file(const char *dir,
        const char *path, const char *kind, int *marker_initialized,
        const char *label, size_t elapsed, size_t hold_seconds,
        unsigned int host_delay_remaining,
        const struct expose_usb_host_snapshot *snapshot,
        unsigned int sys_events, size_t device_count, size_t key_events,
        unsigned int last_code, int last_value, const char *last_name,
        int host_action, unsigned int host_action_step,
        unsigned int led_ok) {
    char marker[4096];
    int written;

    if (!path_exists_quiet(dir)) {
        return 0;
    }

    written = snprintf(marker, sizeof(marker),
        "version=3\n"
        "kind=%s\n"
        "label=%s\n"
        "elapsed=%zu\n"
        "hold=%zu\n"
        "host_delay_remaining=%u\n"
        "host_action=%d\n"
        "ladder_step=%u\n"
        "ladder_name=%s\n"
        "role_writes=%u\n"
        "host_write_seq=%u\n"
        "host_write_counts=%u/%u\n"
        "host_write_order=class_pr/class_dr/glink_pr/glink_dr/ssusb/dwc3/repeater/c450/c400/c410/tcpc/mode/glink_pref/dd/bv\n"
        "host_write_errno=%s\n"
        "sys_events=%u\n"
        "input_sys_entries=%u\n"
        "input_dev_entries=%u\n"
        "open_devices=%zu\n"
        "key_events=%zu\n"
        "last_code=%u\n"
        "last_value=%d\n"
        "last_name=%s\n"
        "led_ok=%u\n"
        "native_roles=%s/%s/%s/%s\n"
        "native_drivers=%d/%d/%d/%d/%d\n"
        "pmic_paths=%d/%d\n"
        "pmic_children=bus/soc/log/ucsi/typec/psy/alt/bchg/bdebug/ulog/adc/dbg\n"
        "pmic_child_flags=%d/%d/%d/%d/%d/%d/%d/%d/%d/%d/%d/%d\n"
        "pmic_driver_flags=%d/%d/%d/%d\n"
        "deferred_flags=pmic/ucsi/ssusb:%d/%d/%d\n"
        "module_names=qpg/ucsi/fsa/wcd/qbc/qbd/ulog/alt/adc/dbg/dwc3/rep/reppm/snps/m31/qmp/xside\n"
        "module_flags=%d/%d/%d/%d/%d/%d/%d/%d/%d/%d/%d/%d/%d/%d/%d/%d/%d\n"
        "dep_module_names=ipc/qmi/glink/glink_smem/rproc/pdr/glink_probe/smd/smem/ipcc/spss/qrtr\n"
        "dep_module_flags=%d/%d/%d/%d/%d/%d/%d/%d/%d/%d/%d/%d\n"
        "native_usb=%s/%s/%s/%s\n"
        "gadget=%s/%d\n"
        "udc_entries=%u\n"
        "pixel_roles=%s/%s/%s/%s\n"
        "pixel_drivers=%d/%d/%d/%d/%d/%d/%d\n"
        "typec=%s/%s/%s/%s\n"
        "typec_entries=%u\n"
        "xhci=%d/%d\n"
        "usb_counts=%u/%u/%u\n"
        "hidraw_entries=%u\n"
        "usb_power=%s/%s/%s/%s/%s\n"
        "tcpm_power=%s/%s/%s/%s\n"
        "charger=%s/%s\n"
        "battery_status=%s\n",
        kind, label, elapsed, hold_seconds, host_delay_remaining, host_action,
        host_action_step, pixel_typec_ladder_step_name(host_action_step),
        snapshot->role_writes, snapshot->host_write_sequence,
        snapshot->host_write_attempts, snapshot->host_write_successes,
        snapshot->host_write_errno, sys_events, snapshot->input_sys_entries,
        snapshot->input_dev_entries, device_count, key_events, last_code,
        last_value, last_name, led_ok, snapshot->ssusb_role,
        snapshot->dwc3_role, snapshot->repeater_role, snapshot->mode,
        snapshot->ssusb_exists, snapshot->ssusb_driver,
        snapshot->dwc3_exists, snapshot->dwc3_driver,
        snapshot->xhci_driver, snapshot->pmic_glink_device,
        snapshot->ucsi_connector_device, snapshot->pmic_glink_bus_device,
        snapshot->pmic_glink_soc_device, snapshot->pmic_glink_log_device,
        snapshot->ucsi_device, snapshot->ucsi_typec_port,
        snapshot->ucsi_power_supply, snapshot->altmode_device,
        snapshot->battery_charger_device, snapshot->battery_debug_device,
        snapshot->charger_ulog_device, snapshot->glink_adc_device,
        snapshot->pmic_glink_debug_device, snapshot->pmic_glink_driver,
        snapshot->ucsi_glink_driver, snapshot->battery_charger_driver,
        snapshot->altmode_glink_driver, snapshot->pmic_glink_deferred,
        snapshot->ucsi_deferred, snapshot->ssusb_deferred,
        snapshot->mod_qti_pmic_glink,
        snapshot->mod_ucsi_qti_glink, snapshot->mod_fsa4480_i2c,
        snapshot->mod_wcd_usbss_i2c, snapshot->mod_qti_battery_charger,
        snapshot->mod_qti_battery_debug, snapshot->mod_charger_ulog_glink,
        snapshot->mod_altmode_glink, snapshot->mod_qti_glink_adc,
        snapshot->mod_pmic_glink_debug, snapshot->mod_dwc3_msm,
        snapshot->mod_repeater, snapshot->mod_repeater_qti_pmic_eusb2,
        snapshot->mod_phy_msm_snps_eusb2, snapshot->mod_phy_msm_m31_eusb2,
        snapshot->mod_phy_msm_ssusb_qmp, snapshot->mod_xhci_sideband,
        snapshot->mod_qcom_ipc_logging, snapshot->mod_qmi_helpers,
        snapshot->mod_qcom_glink, snapshot->mod_qcom_glink_smem,
        snapshot->mod_rproc_qcom_common, snapshot->mod_pdr_interface,
        snapshot->mod_glink_probe, snapshot->mod_qcom_smd,
        snapshot->mod_smem, snapshot->mod_qcom_ipcc,
        snapshot->mod_qcom_glink_spss, snapshot->mod_qrtr,
        snapshot->dynamic_disable,
        snapshot->bus_vote, snapshot->speed, snapshot->orientation,
        snapshot->gadget_udc, snapshot->gadget_udc_bound,
        snapshot->udc_entries,
        snapshot->pixel_usb3_role, snapshot->pixel_dwc3_role,
        snapshot->pixel_phy_role, snapshot->pixel_tcpc_role,
        snapshot->pixel_usb3_exists, snapshot->pixel_usb3_driver,
        snapshot->pixel_dwc3_exists, snapshot->pixel_dwc3_driver,
        snapshot->pixel_phy_exists, snapshot->pixel_phy_driver,
        snapshot->pixel_role_sw_driver, snapshot->typec_data_role,
        snapshot->typec_power_role, snapshot->typec_port_type,
        snapshot->typec_preferred_role, snapshot->typec_entries,
        snapshot->pixel_xhci_exists, snapshot->pixel_xhci_driver,
        snapshot->usb_entries,
        snapshot->usb_devices, snapshot->usb_nonroot_devices,
        snapshot->hidraw_entries, snapshot->usb_online, snapshot->usb_present,
        snapshot->usb_type, snapshot->usb_mv, snapshot->usb_ma,
        snapshot->tcpm_online, snapshot->tcpm_type, snapshot->tcpm_mv,
        snapshot->tcpm_ma, snapshot->gcpm_online,
        snapshot->main_charger_online, snapshot->battery_status);
    if (written < 0 || written >= (int)sizeof(marker)) {
        errno = ENOSPC;
        return -1;
    }

    if (!*marker_initialized) {
        int result = write_regular_file_atomic(
            path, marker, (size_t)written,
            0644, 1000, 1000,
            EXPOSE_KEYBOARD_DURABLE_MARKER_SELINUX_CONTEXT);

        if (result == 0) {
            *marker_initialized = 1;
        }
        return result;
    }

    return write_regular_file_truncate_existing(path, marker, (size_t)written);
}

static int keyboard_write_durable_typec_ladder_marker(const char *label,
        size_t elapsed, size_t hold_seconds, unsigned int host_delay_remaining,
        const struct expose_usb_host_snapshot *snapshot,
        unsigned int sys_events, size_t device_count, size_t key_events,
        unsigned int last_code, int last_value, const char *last_name,
        unsigned int host_action_step, unsigned int led_ok) {
    static int durable_marker_initialized = 0;

    return keyboard_write_durable_marker_file(EXPOSE_KEYBOARD_DURABLE_MARKER_DIR,
        EXPOSE_KEYBOARD_DURABLE_MARKER_PATH, "pixel-d4-typec-ladder",
        &durable_marker_initialized, label, elapsed, hold_seconds,
        host_delay_remaining, snapshot, sys_events, device_count, key_events,
        last_code, last_value, last_name,
        EXPOSE_KEYBOARD_HOST_ACTION_PIXEL_TYPEC_LADDER, host_action_step,
        led_ok);
}

static int keyboard_write_durable_hostdiag_marker(const char *label,
        size_t elapsed, size_t hold_seconds, unsigned int host_delay_remaining,
        const struct expose_usb_host_snapshot *snapshot,
        unsigned int sys_events, size_t device_count, size_t key_events,
        unsigned int last_code, int last_value, const char *last_name,
        int host_action, unsigned int host_action_step, unsigned int led_ok) {
    static int durable_marker_initialized = 0;

    return keyboard_write_durable_marker_file(
        EXPOSE_KEYBOARD_HOSTDIAG_DURABLE_MARKER_DIR,
        EXPOSE_KEYBOARD_HOSTDIAG_DURABLE_MARKER_PATH,
        "clear-d4-keyboard-hostdiag", &durable_marker_initialized, label,
        elapsed, hold_seconds, host_delay_remaining, snapshot, sys_events,
        device_count, key_events, last_code, last_value, last_name,
        host_action, host_action_step, led_ok);
}

static void drm_keyboard_observe_loop(int fd, uint32_t crtc_id,
        uint32_t plane_id, const struct drm_mode_modeinfo *mode,
        uint32_t fb_id, uint32_t *pixels, uint32_t pitch,
        uint32_t width, uint32_t height, size_t map_size, const char *label,
        size_t hold_seconds, unsigned int host_force_delay_seconds,
        int usb_diag, int repaint, int host_action, int durable_markers) {
    struct expose_input_device devices[EXPOSE_INPUT_MAX_DEVICES];
    size_t device_count = 0;
    size_t key_events = 0;
    size_t elapsed;
    unsigned int last_code = 0;
    int last_value = 0;
    const char *last_name = "NONE";
    unsigned int role_writes = 0;
    int led_state = 0;
    unsigned int led_ok = 0;
    int durable_marker_failed = 0;
    struct expose_usb_host_snapshot usb_snapshot;
    size_t i;

    memset(&usb_snapshot, 0, sizeof(usb_snapshot));
    for (i = 0; i < EXPOSE_INPUT_MAX_DEVICES; i++) {
        devices[i].fd = -1;
        devices[i].path[0] = '\0';
    }

    kmsgf("event=payload_keyboard_observe_begin label=%s hold=%zu host_force_delay=%u usb_diag=%d repaint=%d host_action=%d durable_markers=%d",
        label, hold_seconds, host_force_delay_seconds, usb_diag, repaint,
        host_action, durable_markers);
    payload_acm_markerf("event=payload_keyboard_observe_begin label=%s hold=%zu host_force_delay=%u usb_diag=%d repaint=%d host_action=%d durable_markers=%d",
        label, hold_seconds, host_force_delay_seconds, usb_diag, repaint,
        host_action, durable_markers);
    payload_hid_markerf("kbd_begin hold=%zu delay=%u usb=%d repaint=%d ha=%d dm=%d",
        hold_seconds, host_force_delay_seconds, usb_diag, repaint, host_action,
        durable_markers);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_keyboard_observe_begin hold=%zu host_force_delay=%u usb_diag=%d repaint=%d host_action=%d durable_markers=%d",
        hold_seconds, host_force_delay_seconds, usb_diag, repaint, host_action,
        durable_markers);
#endif
    for (elapsed = 0; elapsed <= hold_seconds; elapsed++) {
        unsigned int sys_events;
        unsigned int host_delay_remaining = 0;
        unsigned int host_action_step = 0;
        struct pollfd pfds[EXPOSE_INPUT_MAX_DEVICES];
        int poll_count = 0;
        int poll_result;
        size_t redraw = 0;
        int idx;

        if (elapsed < host_force_delay_seconds) {
            host_delay_remaining = host_force_delay_seconds - (unsigned int)elapsed;
        } else if (host_action == EXPOSE_KEYBOARD_HOST_ACTION_PIXEL_TYPEC_LADDER) {
            host_action_step = pixel_typec_ladder_step(elapsed,
                host_force_delay_seconds);
            role_writes = input_force_pixel_typec_ladder(host_action_step);
        } else if (host_action == EXPOSE_KEYBOARD_HOST_ACTION_PIXEL_TYPEC_STOCK) {
            role_writes = input_force_pixel_typec_stock_roles();
        } else if (host_action == EXPOSE_KEYBOARD_HOST_ACTION_PIXEL_DIRECT_ROLE_HOST) {
            role_writes = input_force_pixel_direct_role_host();
        } else if (host_action == EXPOSE_KEYBOARD_HOST_ACTION_OBSERVE_ONLY) {
            role_writes = 0;
        } else if (host_action == EXPOSE_KEYBOARD_HOST_ACTION_NOTHING_SSUSB) {
            role_writes = input_force_nothing_ssusb_host();
        } else {
            role_writes = input_force_host_roles();
        }
        sys_events = (unsigned int)input_ensure_event_nodes();
        device_count = input_open_devices(devices, device_count,
            EXPOSE_INPUT_MAX_DEVICES);
        if (device_count > 0 && host_delay_remaining == 0) {
            led_state = !led_state;
            led_ok = input_set_feedback_leds(devices, device_count, led_state);
            if (elapsed < 5 || (elapsed % 5) == 0 || led_ok > 0) {
                kmsgf("event=payload_keyboard_led elapsed=%zu value=%d ok=%u open=%zu",
                    elapsed, led_state, led_ok, device_count);
                payload_hid_markerf("kbd_led t=%zu val=%d ok=%u open=%zu",
                    elapsed, led_state, led_ok, device_count);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=payload_keyboard_led t=%zu value=%d ok=%u open=%zu",
                    elapsed, led_state, led_ok, device_count);
#endif
            }
        }
        if (usb_diag) {
            usb_host_snapshot_capture(&usb_snapshot, role_writes);
            if (elapsed < 5 || (elapsed % 10) == 0) {
                kmsgf("event=payload_keyboard_host_action elapsed=%zu action=%d step=%u name=%s role_writes=%u",
                    elapsed, host_action, host_action_step,
                    pixel_typec_ladder_step_name(host_action_step),
                    usb_snapshot.role_writes);
                payload_hid_markerf("kbd_ha t=%zu a=%d s=%u n=%s rw=%u",
                    elapsed, host_action, host_action_step,
                    pixel_typec_ladder_step_name(host_action_step),
                    usb_snapshot.role_writes);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=keyboard_host_action t=%zu action=%d step=%u name=%s role=%u",
                    elapsed, host_action, host_action_step,
                    pixel_typec_ladder_step_name(host_action_step),
                    usb_snapshot.role_writes);
#endif
                kmsgf("event=payload_keyboard_usb_diag elapsed=%zu role_writes=%u pixel_role=%s/%s/%s/%s pixel_drivers=%d/%d/%d/%d/%d/%d/%d role=%s/%s/%s mode=%s dynamic_disable=%s bus_vote=%s speed=%s orientation=%s gadget=%s/%d udc=%u usb=%u/%u/%u typec=%u hidraw=%u input=%u/%u open=%zu events=%zu drivers=%d/%d/%d/%d xhci=%d power_usb=%s/%s/%s/%s/%s tcpm=%s/%s/%s/%s",
                    elapsed, usb_snapshot.role_writes,
                    usb_snapshot.pixel_usb3_role,
                    usb_snapshot.pixel_dwc3_role,
                    usb_snapshot.pixel_phy_role,
                    usb_snapshot.pixel_tcpc_role,
                    usb_snapshot.pixel_usb3_exists,
                    usb_snapshot.pixel_usb3_driver,
                    usb_snapshot.pixel_dwc3_exists,
                    usb_snapshot.pixel_dwc3_driver,
                    usb_snapshot.pixel_phy_exists,
                    usb_snapshot.pixel_phy_driver,
                    usb_snapshot.pixel_role_sw_driver,
                    usb_snapshot.ssusb_role, usb_snapshot.dwc3_role,
                    usb_snapshot.repeater_role, usb_snapshot.mode,
                    usb_snapshot.dynamic_disable, usb_snapshot.bus_vote,
                    usb_snapshot.speed, usb_snapshot.orientation,
                    usb_snapshot.gadget_udc,
                    usb_snapshot.gadget_udc_bound,
                    usb_snapshot.udc_entries,
                    usb_snapshot.usb_entries, usb_snapshot.usb_devices,
                    usb_snapshot.usb_nonroot_devices,
                    usb_snapshot.typec_entries, usb_snapshot.hidraw_entries,
                    sys_events, usb_snapshot.input_dev_entries, device_count,
                    key_events, usb_snapshot.ssusb_exists,
                    usb_snapshot.ssusb_driver, usb_snapshot.dwc3_exists,
                    usb_snapshot.dwc3_driver, usb_snapshot.xhci_driver,
                    usb_snapshot.usb_online, usb_snapshot.usb_present,
                    usb_snapshot.usb_type, usb_snapshot.usb_mv,
                    usb_snapshot.usb_ma, usb_snapshot.tcpm_online,
                    usb_snapshot.tcpm_type, usb_snapshot.tcpm_mv,
                    usb_snapshot.tcpm_ma);
                payload_hid_markerf("kbd_usb t=%zu rw=%u usb=%u/%u/%u hid=%u input=%u/%u open=%zu ev=%zu",
                    elapsed, usb_snapshot.role_writes,
                    usb_snapshot.usb_entries, usb_snapshot.usb_devices,
                    usb_snapshot.usb_nonroot_devices,
                    usb_snapshot.hidraw_entries, sys_events,
                    usb_snapshot.input_dev_entries, device_count, key_events);
                payload_hid_markerf("kbd_role t=%zu ss=%s dw=%s mode=%s",
                    elapsed, usb_snapshot.ssusb_role,
                    usb_snapshot.dwc3_role, usb_snapshot.mode);
                payload_hid_markerf("kbd_drv t=%zu s=%d/%d d=%d/%d x=%d u=%u g=%d",
                    elapsed, usb_snapshot.ssusb_exists,
                    usb_snapshot.ssusb_driver, usb_snapshot.dwc3_exists,
                    usb_snapshot.dwc3_driver, usb_snapshot.xhci_driver,
                    usb_snapshot.udc_entries, usb_snapshot.gadget_udc_bound);
                payload_hid_markerf("kbd_tc t=%zu dr=%s pr=%s pt=%s pf=%s px=%d/%d",
                    elapsed, usb_snapshot.typec_data_role,
                    usb_snapshot.typec_power_role,
                    usb_snapshot.typec_port_type,
                    usb_snapshot.typec_preferred_role,
                    usb_snapshot.pixel_xhci_exists,
                    usb_snapshot.pixel_xhci_driver);
                payload_hid_markerf("kbd_pwr t=%zu u=%s/%s tc=%s/%s",
                    elapsed, usb_snapshot.usb_online,
                    usb_snapshot.usb_present, usb_snapshot.tcpm_online,
                    usb_snapshot.tcpm_type);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=keyboard_usb_diag t=%zu role=%u pr=%s/%s/%s/%s pd=%d/%d/%d/%d/%d/%d/%d r=%s/%s/%s mode=%s udc=%u g=%s/%d usb=%u/%u/%u hid=%u in=%u/%u open=%zu ev=%zu drv=%d/%d/%d/%d xhci=%d pwr=%s/%s/%s/%s",
                    elapsed, usb_snapshot.role_writes,
                    usb_snapshot.pixel_usb3_role,
                    usb_snapshot.pixel_dwc3_role,
                    usb_snapshot.pixel_phy_role,
                    usb_snapshot.pixel_tcpc_role,
                    usb_snapshot.pixel_usb3_exists,
                    usb_snapshot.pixel_usb3_driver,
                    usb_snapshot.pixel_dwc3_exists,
                    usb_snapshot.pixel_dwc3_driver,
                    usb_snapshot.pixel_phy_exists,
                    usb_snapshot.pixel_phy_driver,
                    usb_snapshot.pixel_role_sw_driver,
                    usb_snapshot.ssusb_role, usb_snapshot.dwc3_role,
                    usb_snapshot.repeater_role, usb_snapshot.mode,
                    usb_snapshot.udc_entries, usb_snapshot.gadget_udc,
                    usb_snapshot.gadget_udc_bound,
                    usb_snapshot.usb_entries, usb_snapshot.usb_devices,
                    usb_snapshot.usb_nonroot_devices,
                    usb_snapshot.hidraw_entries, sys_events,
                    usb_snapshot.input_dev_entries, device_count, key_events,
                    usb_snapshot.ssusb_exists, usb_snapshot.ssusb_driver,
                    usb_snapshot.dwc3_exists, usb_snapshot.dwc3_driver,
                    usb_snapshot.xhci_driver, usb_snapshot.usb_online,
                    usb_snapshot.usb_present, usb_snapshot.tcpm_online,
                    usb_snapshot.tcpm_type);
#endif
            }
        }
        if (durable_markers &&
                (host_action == EXPOSE_KEYBOARD_HOST_ACTION_ALL ||
                 host_action == EXPOSE_KEYBOARD_HOST_ACTION_OBSERVE_ONLY) &&
                usb_diag != 0 &&
                (elapsed < 5 ||
                 (elapsed % EXPOSE_KEYBOARD_DURABLE_MARKER_INTERVAL_SECONDS) == 0)) {
            if (keyboard_write_durable_hostdiag_marker(label, elapsed,
                        hold_seconds, host_delay_remaining, &usb_snapshot,
                        sys_events, device_count, key_events, last_code,
                        last_value, last_name, host_action, host_action_step,
                        led_ok) != 0 && !durable_marker_failed) {
                int saved_errno = errno;

                durable_marker_failed = 1;
                kmsgf("event=payload_keyboard_durable_marker_failed elapsed=%zu errno=%d path=%s",
                    elapsed, saved_errno,
                    EXPOSE_KEYBOARD_HOSTDIAG_DURABLE_MARKER_PATH);
                payload_hid_markerf("kbd_durable_fail t=%zu errno=%d",
                    elapsed, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=keyboard_durable_marker_failed t=%zu errno=%d",
                    elapsed, saved_errno);
#endif
            }
        }
        if (durable_markers &&
                host_action == EXPOSE_KEYBOARD_HOST_ACTION_PIXEL_TYPEC_LADDER &&
                usb_diag == 2 &&
                (elapsed < 5 ||
                 (elapsed % EXPOSE_KEYBOARD_DURABLE_MARKER_INTERVAL_SECONDS) == 0)) {
            if (keyboard_write_durable_typec_ladder_marker(label, elapsed,
                        hold_seconds, host_delay_remaining, &usb_snapshot,
                        sys_events, device_count, key_events, last_code,
                        last_value, last_name, host_action_step, led_ok) != 0 &&
                    !durable_marker_failed) {
                int saved_errno = errno;

                durable_marker_failed = 1;
                kmsgf("event=payload_keyboard_durable_marker_failed elapsed=%zu errno=%d path=%s",
                    elapsed, saved_errno, EXPOSE_KEYBOARD_DURABLE_MARKER_PATH);
                payload_hid_markerf("kbd_durable_fail t=%zu errno=%d",
                    elapsed, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=keyboard_durable_marker_failed t=%zu errno=%d",
                    elapsed, saved_errno);
#endif
            }
        }
        for (i = 0; i < device_count; i++) {
            if (devices[i].fd >= 0) {
                pfds[poll_count].fd = devices[i].fd;
                pfds[poll_count].events = POLLIN;
                pfds[poll_count].revents = 0;
                poll_count++;
            }
        }

        if (pixels != 0 && map_size > 0 && width > 0 && height > 0) {
            if (usb_diag == 2) {
                drm_draw_typec_power_diag_screen(pixels, pitch, width, height,
                    label, elapsed, hold_seconds, host_delay_remaining,
                    &usb_snapshot, sys_events, device_count, key_events,
                    host_action, host_action_step);
            } else if (usb_diag) {
                drm_draw_keyboard_usb_diag_screen(pixels, pitch, width, height,
                    label, elapsed, hold_seconds, host_delay_remaining,
                    &usb_snapshot, sys_events, device_count, key_events,
                    last_code, last_value, last_name);
            } else {
                drm_draw_keyboard_observe_screen(pixels, pitch, width, height,
                    label, elapsed, hold_seconds, host_delay_remaining,
                    role_writes, sys_events, device_count, key_events,
                    last_code, last_value, last_name);
            }
            (void)msync(pixels, map_size, MS_SYNC);
        }
        if (repaint && pixels != 0 && map_size > 0) {
            (void)drm_atomic_repaint_apply(fd, crtc_id, plane_id, fb_id, mode,
                1, 0, 900000U + (uint32_t)(elapsed * 2U),
                "keyboard-observe-refresh",
                elapsed < 3 || (elapsed % 10) == 0);
            (void)drm_atomic_repaint_apply(fd, crtc_id, plane_id, fb_id, mode,
                0, 1, 900001U + (uint32_t)(elapsed * 2U),
                "keyboard-observe-refresh",
                elapsed < 3 || (elapsed % 10) == 0);
        }

        for (idx = 0; idx < 10; idx++) {
            poll_result = poll(pfds, (nfds_t)poll_count, 100);
            if (poll_result <= 0) {
                continue;
            }
            for (i = 0; i < (size_t)poll_count; i++) {
                if ((pfds[i].revents & (POLLIN | POLLERR | POLLHUP)) == 0) {
                    continue;
                }
                for (;;) {
                    struct expose_input_event ev;
                    ssize_t got = read(pfds[i].fd, &ev, sizeof(ev));
                    if (got == (ssize_t)sizeof(ev)) {
                        if (ev.type == EXPOSE_EV_KEY) {
                            key_events++;
                            last_code = ev.code;
                            last_value = ev.value;
                            last_name = input_key_name(ev.code);
                            redraw = 1;
                            led_state = !led_state;
                            led_ok = input_set_feedback_leds(devices,
                                device_count, led_state);
                            kmsgf("event=payload_keyboard_observe_key idx=%zu code=%u value=%d name=%s count=%zu",
                                i, last_code, last_value, last_name,
                                key_events);
                            kmsgf("event=payload_keyboard_led_key value=%d ok=%u open=%zu",
                                led_state, led_ok, device_count);
                            payload_acm_markerf("event=payload_keyboard_observe_key idx=%zu code=%u value=%d name=%s count=%zu",
                                i, last_code, last_value, last_name,
                                key_events);
                            payload_hid_markerf("kbd_key code=%u val=%d count=%zu led=%d ok=%u",
                                last_code, last_value, key_events,
                                led_state, led_ok);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                            pmsg_markerf("event=payload_keyboard_observe_key code=%u value=%d name=%s count=%zu",
                                last_code, last_value, last_name, key_events);
                            pmsg_markerf("event=payload_keyboard_led_key value=%d ok=%u open=%zu",
                                led_state, led_ok, device_count);
#endif
                            if (durable_markers &&
                                    host_action == EXPOSE_KEYBOARD_HOST_ACTION_ALL &&
                                    usb_diag != 0) {
                                usb_host_snapshot_capture(&usb_snapshot,
                                    role_writes);
                                if (keyboard_write_durable_hostdiag_marker(
                                            label, elapsed, hold_seconds,
                                            host_delay_remaining,
                                            &usb_snapshot, sys_events,
                                            device_count, key_events,
                                            last_code, last_value, last_name,
                                            host_action, host_action_step,
                                            led_ok) != 0 &&
                                        !durable_marker_failed) {
                                    int saved_errno = errno;

                                    durable_marker_failed = 1;
                                    kmsgf("event=payload_keyboard_durable_marker_failed elapsed=%zu errno=%d path=%s",
                                        elapsed, saved_errno,
                                        EXPOSE_KEYBOARD_HOSTDIAG_DURABLE_MARKER_PATH);
                                    payload_hid_markerf(
                                        "kbd_durable_fail t=%zu errno=%d",
                                        elapsed, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                                    pmsg_markerf(
                                        "event=keyboard_durable_marker_failed t=%zu errno=%d",
                                        elapsed, saved_errno);
#endif
                                }
                            }
                            if (durable_markers &&
                                    host_action == EXPOSE_KEYBOARD_HOST_ACTION_PIXEL_TYPEC_LADDER &&
                                    usb_diag == 2) {
                                usb_host_snapshot_capture(&usb_snapshot,
                                    role_writes);
                                if (keyboard_write_durable_typec_ladder_marker(
                                            label, elapsed, hold_seconds,
                                            host_delay_remaining,
                                            &usb_snapshot, sys_events,
                                            device_count, key_events,
                                            last_code, last_value, last_name,
                                            host_action_step, led_ok) != 0 &&
                                        !durable_marker_failed) {
                                    int saved_errno = errno;

                                    durable_marker_failed = 1;
                                    kmsgf("event=payload_keyboard_durable_marker_failed elapsed=%zu errno=%d path=%s",
                                        elapsed, saved_errno,
                                        EXPOSE_KEYBOARD_DURABLE_MARKER_PATH);
                                    payload_hid_markerf(
                                        "kbd_durable_fail t=%zu errno=%d",
                                        elapsed, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                                    pmsg_markerf(
                                        "event=keyboard_durable_marker_failed t=%zu errno=%d",
                                        elapsed, saved_errno);
#endif
                                }
                            }
                        }
                        continue;
                    }
                    if (got < 0 && (errno == EAGAIN || errno == EWOULDBLOCK ||
                                errno == EINTR)) {
                        break;
                    }
                    break;
                }
            }
            if (redraw) {
                if (pixels != 0 && map_size > 0 && width > 0 && height > 0 &&
                        usb_diag) {
                    usb_host_snapshot_capture(&usb_snapshot, role_writes);
                    if (usb_diag == 2) {
                        drm_draw_typec_power_diag_screen(pixels, pitch, width,
                            height, label, elapsed, hold_seconds,
                            host_delay_remaining, &usb_snapshot, sys_events,
                            device_count, key_events, host_action,
                            host_action_step);
                    } else {
                        drm_draw_keyboard_usb_diag_screen(pixels, pitch, width,
                            height, label, elapsed, hold_seconds,
                            host_delay_remaining, &usb_snapshot, sys_events,
                            device_count, key_events, last_code, last_value,
                            last_name);
                    }
                } else if (pixels != 0 && map_size > 0 && width > 0 &&
                        height > 0) {
                    drm_draw_keyboard_observe_screen(pixels, pitch, width,
                        height, label, elapsed, hold_seconds,
                        host_delay_remaining, role_writes, sys_events,
                        device_count, key_events, last_code, last_value,
                        last_name);
                }
                if (pixels != 0 && map_size > 0) {
                    (void)msync(pixels, map_size, MS_SYNC);
                }
                if (repaint && pixels != 0 && map_size > 0) {
                    (void)drm_atomic_repaint_apply(fd, crtc_id, plane_id,
                        fb_id, mode, 1, 0,
                        910000U + (uint32_t)key_events,
                        "keyboard-observe-key-refresh", 1);
                    (void)drm_atomic_repaint_apply(fd, crtc_id, plane_id,
                        fb_id, mode, 0, 1,
                        920000U + (uint32_t)key_events,
                        "keyboard-observe-key-refresh", 1);
                }
                redraw = 0;
            }
        }
    }

    input_close_devices(devices, device_count);
    kmsgf("event=payload_keyboard_observe_done label=%s devices=%zu events=%zu last_code=%u last_value=%d last_name=%s",
        label, device_count, key_events, last_code, last_value, last_name);
    payload_acm_markerf("event=payload_keyboard_observe_done label=%s devices=%zu events=%zu last_code=%u last_value=%d last_name=%s",
        label, device_count, key_events, last_code, last_value, last_name);
    payload_hid_markerf("kbd_done open=%zu ev=%zu code=%u val=%d",
        device_count, key_events, last_code, last_value);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_keyboard_observe_done devices=%zu events=%zu last_code=%u last_value=%d last_name=%s",
        device_count, key_events, last_code, last_value, last_name);
#endif
}

static void keyboard_read_command_context(char *proc_version,
        size_t proc_version_size, char *proc_cmdline,
        size_t proc_cmdline_size) {
    if (read_trimmed_file("/proc/version", proc_version,
                proc_version_size) != 0) {
        snprintf(proc_version, proc_version_size, "-");
    }
    if (read_trimmed_file("/proc/cmdline", proc_cmdline,
                proc_cmdline_size) != 0) {
        snprintf(proc_cmdline, proc_cmdline_size, "-");
    }
}

// @ref LLP 0128#candidate-payload-rule - key-triggered control proof must survive stock Android restore in /metadata.
static int keyboard_write_command_action_file(const char *path,
        const char *label, int triggered, size_t trigger_elapsed,
        size_t trigger_key_events, unsigned int sys_events,
        size_t device_count, size_t key_events, unsigned int last_code,
        int last_value, const char *last_name, unsigned int sequence_progress,
        const struct expose_usb_host_snapshot *snapshot) {
    char output[4096];
    char proc_version[256];
    char proc_cmdline[512];
    size_t offset = 0;

    keyboard_read_command_context(proc_version, sizeof(proc_version),
        proc_cmdline, sizeof(proc_cmdline));
    append_summaryf(output, sizeof(output), &offset,
        "version=1\n"
        "label=%s\n"
        "action=stage0-key-sequence-control\n"
        "result=%s\n"
        "triggered=%d\n"
        "sequence=A,S,D,ENTER\n"
        "trigger_elapsed=%zu\n"
        "trigger_key_events=%zu\n"
        "key_events=%zu\n"
        "sequence_progress=%u\n"
        "last_code=%u\n"
        "last_value=%d\n"
        "last_name=%s\n"
        "sys_events=%u\n"
        "input_sys_entries=%u\n"
        "input_dev_entries=%u\n"
        "open_devices=%zu\n"
        "role_writes=%u\n"
        "host_write_seq=%u\n"
        "host_write_counts=%u/%u\n"
        "host_write_errno=%s\n"
        "native_roles=%s/%s/%s/%s\n"
        "typec=%s/%s/%s/%s\n"
        "usb_counts=%u/%u/%u\n"
        "hidraw_entries=%u\n"
        "proc_version=%s\n"
        "proc_cmdline=%s\n",
        label, triggered ? "triggered" : "not_triggered", triggered,
        trigger_elapsed, trigger_key_events, key_events, sequence_progress,
        last_code, last_value, last_name, sys_events,
        snapshot->input_sys_entries, snapshot->input_dev_entries,
        device_count, snapshot->role_writes, snapshot->host_write_sequence,
        snapshot->host_write_attempts, snapshot->host_write_successes,
        snapshot->host_write_errno, snapshot->ssusb_role,
        snapshot->dwc3_role, snapshot->repeater_role, snapshot->mode,
        snapshot->typec_data_role, snapshot->typec_power_role,
        snapshot->typec_port_type, snapshot->typec_preferred_role,
        snapshot->usb_entries, snapshot->usb_devices,
        snapshot->usb_nonroot_devices, snapshot->hidraw_entries,
        proc_version, proc_cmdline);
    return write_payload_output_file(path, output, strlen(output));
}

static int keyboard_write_command_summary_file(const char *path,
        const char *label, size_t hold_seconds, size_t delay_seconds,
        int usb_diag, int triggered, size_t trigger_elapsed,
        size_t trigger_key_events, unsigned int sys_events,
        size_t device_count, size_t key_events, unsigned int last_code,
        int last_value, const char *last_name, unsigned int sequence_progress,
        const struct expose_usb_host_snapshot *snapshot) {
    char output[2048];
    size_t offset = 0;

    append_summaryf(output, sizeof(output), &offset,
        "version=1\n"
        "label=%s\n"
        "result=ok\n"
        "hold=%zu\n"
        "delay=%zu\n"
        "usb_diag=%d\n"
        "triggered=%d\n"
        "sequence=A,S,D,ENTER\n"
        "trigger_elapsed=%zu\n"
        "trigger_key_events=%zu\n"
        "key_events=%zu\n"
        "sequence_progress=%u\n"
        "last_code=%u\n"
        "last_value=%d\n"
        "last_name=%s\n"
        "sys_events=%u\n"
        "input_sys_entries=%u\n"
        "input_dev_entries=%u\n"
        "open_devices=%zu\n"
        "role_writes=%u\n"
        "host_write_seq=%u\n"
        "host_write_counts=%u/%u\n"
        "host_write_errno=%s\n"
        "native_roles=%s/%s/%s/%s\n"
        "typec=%s/%s/%s/%s\n"
        "usb_counts=%u/%u/%u\n"
        "hidraw_entries=%u\n",
        label, hold_seconds, delay_seconds, usb_diag, triggered,
        trigger_elapsed, trigger_key_events, key_events, sequence_progress,
        last_code, last_value, last_name, sys_events,
        snapshot->input_sys_entries, snapshot->input_dev_entries,
        device_count, snapshot->role_writes, snapshot->host_write_sequence,
        snapshot->host_write_attempts, snapshot->host_write_successes,
        snapshot->host_write_errno, snapshot->ssusb_role,
        snapshot->dwc3_role, snapshot->repeater_role, snapshot->mode,
        snapshot->typec_data_role, snapshot->typec_power_role,
        snapshot->typec_port_type, snapshot->typec_preferred_role,
        snapshot->usb_entries, snapshot->usb_devices,
        snapshot->usb_nonroot_devices, snapshot->hidraw_entries);
    return write_payload_output_file(path, output, strlen(output));
}

struct keyboard_command_display_context {
    int fd;
    uint32_t crtc_id;
    uint32_t plane_id;
    uint32_t fb_id;
    const struct drm_mode_modeinfo *mode;
    uint32_t *pixels;
    uint32_t pitch;
    uint32_t width;
    uint32_t height;
    size_t map_size;
    int repaint;
    unsigned int draw_count;
    int draw_failed;
    int last_errno;
};

static struct keyboard_command_display_context *g_keyboard_command_display = 0;

static void drm_draw_keyboard_command_screen(uint32_t *pixels, uint32_t pitch,
        uint32_t width, uint32_t height, const char *label, size_t elapsed,
        size_t hold_seconds, unsigned int host_delay_remaining,
        const struct expose_usb_host_snapshot *snapshot,
        unsigned int sys_events, size_t device_count, size_t key_events,
        unsigned int last_code, int last_value, const char *last_name,
        unsigned int sequence_progress, int triggered) {
    unsigned int title_scale = width >= 1000 ? 9 : 5;
    unsigned int scale = title_scale / 2 + 1;
    uint32_t margin = width / 20;
    uint32_t line_y = height / 5;
    uint32_t step = scale * 8;
    char line[128];

    drm_fill_rect(pixels, pitch, width, height, 0, 0, width, height,
        triggered ? 0xff1b5e20 : 0xff101418);
    drm_fill_rect(pixels, pitch, width, height, 0, 0, width, height / 8,
        triggered ? 0xff2e7d32 : 0xff0d47a1);
    drm_fill_rect(pixels, pitch, width, height, 0, height / 8, width,
        height / 8, triggered ? 0xff558b2f : 0xffbf360c);
    drm_fill_rect(pixels, pitch, width, height, 0, height / 4, width,
        height / 16, 0xff4a148c);
    drm_draw_text(pixels, pitch, width, height, margin, line_y, title_scale,
        triggered ? "EXPOSE CMD OK" : "EXPOSE D4 CMD", 0xffffffff);
    if (triggered) {
        snprintf(line, sizeof(line), "TRIGGERED A S D ENTER");
    } else if (host_delay_remaining > 0) {
        snprintf(line, sizeof(line), "SWITCH HUB THEN A S D ENTER");
    } else {
        snprintf(line, sizeof(line), "TYPE A S D ENTER");
    }
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10, scale, line, 0xffffffff);
    snprintf(line, sizeof(line), "TIME %zu/%zu WAIT %u SEQ %u/4",
        elapsed, hold_seconds, host_delay_remaining, sequence_progress);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step, scale, line, 0xfff5f5f5);
    snprintf(line, sizeof(line), "USB %u/%u/%u HID %u",
        snapshot->usb_entries, snapshot->usb_devices,
        snapshot->usb_nonroot_devices, snapshot->hidraw_entries);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 2, scale, line, 0xffffffff);
    snprintf(line, sizeof(line), "INPUT %u/%u OPEN %zu EV %zu",
        sys_events, snapshot->input_dev_entries, device_count, key_events);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 3, scale, line, 0xffffffff);
    snprintf(line, sizeof(line), "ROLE %s/%s MODE %s",
        snapshot->ssusb_role, snapshot->dwc3_role, snapshot->mode);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 4, scale, line, 0xfff5f5f5);
    snprintf(line, sizeof(line), "TYPEC %s %s",
        snapshot->typec_data_role, snapshot->typec_power_role);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 5, scale, line, 0xfff5f5f5);
    snprintf(line, sizeof(line), "LAST %u %d %s",
        last_code, last_value, last_name);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 6, scale, line, 0xffffffff);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 7, scale, label, 0xfff5f5f5);
}

static void keyboard_command_display_update(const char *label,
        size_t elapsed, size_t hold_seconds,
        unsigned int host_delay_remaining,
        const struct expose_usb_host_snapshot *snapshot,
        unsigned int sys_events, size_t device_count, size_t key_events,
        unsigned int last_code, int last_value, const char *last_name,
        unsigned int sequence_progress, int triggered, int force_log) {
    struct keyboard_command_display_context *ctx = g_keyboard_command_display;

    if (ctx == 0 || ctx->pixels == 0 || ctx->map_size == 0 ||
            ctx->width == 0 || ctx->height == 0) {
        return;
    }
    drm_draw_keyboard_command_screen(ctx->pixels, ctx->pitch, ctx->width,
        ctx->height, label, elapsed, hold_seconds, host_delay_remaining,
        snapshot, sys_events, device_count, key_events, last_code, last_value,
        last_name, sequence_progress, triggered);
    if (msync(ctx->pixels, ctx->map_size, MS_SYNC) != 0) {
        ctx->draw_failed = 1;
        ctx->last_errno = errno;
    } else {
        ctx->draw_count++;
    }
    if (ctx->repaint) {
        if (drm_atomic_repaint_apply(ctx->fd, ctx->crtc_id, ctx->plane_id,
                    ctx->fb_id, ctx->mode, 0, 1,
                    970000U + ctx->draw_count, "keyboard-command-display",
                    force_log) != 0) {
            ctx->draw_failed = 1;
            ctx->last_errno = errno;
        }
    }
}

static void drm_draw_keyboard_shell_screen(uint32_t *pixels, uint32_t pitch,
        uint32_t width, uint32_t height, const char *label, size_t elapsed,
        size_t hold_seconds, unsigned int host_delay_remaining,
        const struct expose_usb_host_snapshot *snapshot,
        unsigned int sys_events, size_t device_count, size_t key_events,
        unsigned int last_code, int last_value, const char *last_name,
        const char *current_line, const char *last_line,
        unsigned int command_count, unsigned int command_successes,
        int done_requested, const char *last_result) {
    unsigned int title_scale = width >= 1000 ? 9 : 5;
    unsigned int scale = title_scale / 2 + 1;
    uint32_t margin = width / 20;
    uint32_t line_y = height / 6;
    uint32_t step = scale * 8;
    char line[128];
    const char *pending_title = label != 0 && strstr(label, "d6") != 0 ?
        "EXPOSE D6 SHELL" : "EXPOSE D4 SHELL";
    const char *done_title = label != 0 && strstr(label, "d6") != 0 ?
        "EXPOSE D6 OK" : "EXPOSE SHELL OK";

    drm_fill_rect(pixels, pitch, width, height, 0, 0, width, height,
        done_requested ? 0xff1b5e20 : 0xff101418);
    drm_fill_rect(pixels, pitch, width, height, 0, 0, width, height / 8,
        done_requested ? 0xff2e7d32 : 0xff0d47a1);
    drm_fill_rect(pixels, pitch, width, height, 0, height / 8, width,
        height / 8, 0xff4a148c);
    drm_fill_rect(pixels, pitch, width, height, 0, height / 4, width,
        height / 16, 0xffbf360c);
    drm_draw_text(pixels, pitch, width, height, margin, line_y, title_scale,
        done_requested ? done_title : pending_title, 0xffffffff);
    if (host_delay_remaining > 0) {
        snprintf(line, sizeof(line), "WAIT %u THEN TYPE COMMANDS",
            host_delay_remaining);
    } else {
        snprintf(line, sizeof(line), "TYPE STATUS MARK READMARK DONE");
    }
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10, scale, line, 0xffffffff);
    snprintf(line, sizeof(line), "expose:/ # %s",
        current_line != 0 && current_line[0] != '\0' ? current_line : "-");
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step, scale, line, 0xfff5f5f5);
    snprintf(line, sizeof(line), "LAST CMD %s",
        last_line != 0 && last_line[0] != '\0' ? last_line : "-");
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 2, scale, line, 0xfff5f5f5);
    snprintf(line, sizeof(line), "RESULT %s",
        last_result != 0 && last_result[0] != '\0' ? last_result : "-");
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 3, scale, line, 0xffffffff);
    snprintf(line, sizeof(line), "CMD %u OK %u TIME %zu/%zu",
        command_count, command_successes, elapsed, hold_seconds);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 4, scale, line, 0xffffffff);
    snprintf(line, sizeof(line), "USB %u/%u/%u HID %u",
        snapshot->usb_entries, snapshot->usb_devices,
        snapshot->usb_nonroot_devices, snapshot->hidraw_entries);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 5, scale, line, 0xffffffff);
    snprintf(line, sizeof(line), "INPUT %u/%u OPEN %zu EV %zu",
        sys_events, snapshot->input_dev_entries, device_count, key_events);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 6, scale, line, 0xffffffff);
    snprintf(line, sizeof(line), "ROLE %s/%s MODE %s",
        snapshot->ssusb_role, snapshot->dwc3_role, snapshot->mode);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 7, scale, line, 0xfff5f5f5);
    snprintf(line, sizeof(line), "TYPEC %s %s",
        snapshot->typec_data_role, snapshot->typec_power_role);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 8, scale, line, 0xfff5f5f5);
    snprintf(line, sizeof(line), "KEY %u %d %s",
        last_code, last_value, last_name);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 9, scale, line, 0xffffffff);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 10, scale, label, 0xfff5f5f5);
}

static void keyboard_shell_display_update(const char *label,
        size_t elapsed, size_t hold_seconds,
        unsigned int host_delay_remaining,
        const struct expose_usb_host_snapshot *snapshot,
        unsigned int sys_events, size_t device_count, size_t key_events,
        unsigned int last_code, int last_value, const char *last_name,
        const char *current_line, const char *last_line,
        unsigned int command_count, unsigned int command_successes,
        int done_requested, const char *last_result, int force_log) {
    struct keyboard_command_display_context *ctx = g_keyboard_command_display;

    if (ctx == 0 || ctx->pixels == 0 || ctx->map_size == 0 ||
            ctx->width == 0 || ctx->height == 0) {
        return;
    }
    drm_draw_keyboard_shell_screen(ctx->pixels, ctx->pitch, ctx->width,
        ctx->height, label, elapsed, hold_seconds, host_delay_remaining,
        snapshot, sys_events, device_count, key_events, last_code, last_value,
        last_name, current_line, last_line, command_count, command_successes,
        done_requested, last_result);
    if (msync(ctx->pixels, ctx->map_size, MS_SYNC) != 0) {
        ctx->draw_failed = 1;
        ctx->last_errno = errno;
    } else {
        ctx->draw_count++;
    }
    if (ctx->repaint) {
        if (drm_atomic_repaint_apply(ctx->fd, ctx->crtc_id, ctx->plane_id,
                    ctx->fb_id, ctx->mode, 0, 1,
                    980000U + ctx->draw_count, "keyboard-shell-display",
                    force_log) != 0) {
            ctx->draw_failed = 1;
            ctx->last_errno = errno;
        }
    }
}

static void drm_draw_keyboard_shell_static_screen(uint32_t *pixels,
        uint32_t pitch, uint32_t width, uint32_t height, const char *label,
        size_t elapsed, size_t hold_seconds) {
    unsigned int title_scale = width >= 1000 ? 9 : 5;
    unsigned int scale = title_scale / 2 + 1;
    uint32_t margin = width / 20;
    uint32_t line_y = height / 5;
    uint32_t step = scale * 9;
    char line[128];

    drm_fill_rect(pixels, pitch, width, height, 0, 0, width, height,
        0xff101418);
    drm_fill_rect(pixels, pitch, width, height, 0, 0, width, height / 8,
        0xff0d47a1);
    drm_fill_rect(pixels, pitch, width, height, 0, height / 8, width,
        height / 8, 0xff4a148c);
    drm_fill_rect(pixels, pitch, width, height, 0, height / 4, width,
        height / 16, 0xffbf360c);
    drm_draw_text(pixels, pitch, width, height, margin, line_y, title_scale,
        "EXPOSE D6 SHELL", 0xffffffff);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10, scale + 1, "PINK DISPLAY", 0xffffffff);
    snprintf(line, sizeof(line), "STATIC 012 TIME %zu/%zu",
        elapsed, hold_seconds);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step, scale, line, 0xfff5f5f5);
    drm_draw_text(pixels, pitch, width, height, margin,
        line_y + title_scale * 10 + step * 2, scale, label, 0xfff5f5f5);
}

static void keyboard_shell_static_display_update(
        struct keyboard_command_display_context *ctx, const char *label,
        size_t elapsed, size_t hold_seconds, int force_log) {
    if (ctx == 0 || ctx->pixels == 0 || ctx->map_size == 0 ||
            ctx->width == 0 || ctx->height == 0) {
        return;
    }
    drm_draw_keyboard_shell_static_screen(ctx->pixels, ctx->pitch, ctx->width,
        ctx->height, label, elapsed, hold_seconds);
    if (msync(ctx->pixels, ctx->map_size, MS_SYNC) != 0) {
        ctx->draw_failed = 1;
        ctx->last_errno = errno;
    } else {
        ctx->draw_count++;
    }
    if (ctx->repaint) {
        if (drm_atomic_repaint_apply(ctx->fd, ctx->crtc_id, ctx->plane_id,
                    ctx->fb_id, ctx->mode, 0, 1,
                    990000U + ctx->draw_count, "keyboard-shell-static-display",
                    force_log) != 0) {
            ctx->draw_failed = 1;
            ctx->last_errno = errno;
        }
    }
}

static int cmd_keyboard_command_nothing_ssusb_loop(int line_number,
        char **argv) {
    static const unsigned short sequence[] = { 30, 31, 32, 28 };
    const char *label = argv[0];
    const char *summary_path = argv[4];
    const char *action_path = argv[5];
    struct expose_input_device devices[EXPOSE_INPUT_MAX_DEVICES];
    struct expose_usb_host_snapshot usb_snapshot;
    size_t hold_seconds;
    size_t delay_seconds;
    size_t usb_diag_size;
    size_t device_count = 0;
    size_t key_events = 0;
    size_t elapsed;
    size_t trigger_elapsed = 0;
    size_t trigger_key_events = 0;
    unsigned int last_code = 0;
    unsigned int sequence_progress = 0;
    unsigned int sys_events = 0;
    unsigned int role_writes = 0;
    unsigned int led_ok = 0;
    int last_value = 0;
    int usb_diag;
    int triggered = 0;
    int action_written = 0;
    int action_write_errno = 0;
    int led_state = 0;
    size_t i;

    if (parse_size(argv[1], &hold_seconds, 7200) != 0 ||
            parse_size(argv[2], &delay_seconds, 600) != 0 ||
            parse_size(argv[3], &usb_diag_size, 2) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=keyboard-command-nothing-ssusb-loop label=%s hold_arg=%s delay_arg=%s usb_arg=%s",
            line_number, label, argv[1], argv[2], argv[3]);
        payload_acm_markerf("event=payload_arg_failed line=%d command=keyboard-command-nothing-ssusb-loop label=%s",
            line_number, label);
        payload_hid_markerf("kbd_cmd_argfail line=%d label=%s",
            line_number, label);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_arg_failed line=%d command=keyboard-command-nothing-ssusb-loop label=%s",
            line_number, label);
#endif
        return -1;
    }

    usb_diag = (int)usb_diag_size;
    memset(&usb_snapshot, 0, sizeof(usb_snapshot));
    for (i = 0; i < EXPOSE_INPUT_MAX_DEVICES; i++) {
        devices[i].fd = -1;
        devices[i].path[0] = '\0';
    }

    kmsgf("event=payload_keyboard_command_begin line=%d label=%s hold=%zu delay=%zu usb_diag=%d sequence=A,S,D,ENTER",
        line_number, label, hold_seconds, delay_seconds, usb_diag);
    payload_acm_markerf("event=payload_keyboard_command_begin label=%s hold=%zu delay=%zu usb_diag=%d sequence=A,S,D,ENTER",
        label, hold_seconds, delay_seconds, usb_diag);
    payload_hid_markerf("kbd_cmd_begin hold=%zu delay=%zu usb=%d",
        hold_seconds, delay_seconds, usb_diag);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_keyboard_command_begin hold=%zu delay=%zu usb_diag=%d",
        hold_seconds, delay_seconds, usb_diag);
#endif

    for (elapsed = 0; elapsed <= hold_seconds && !triggered; elapsed++) {
        unsigned int host_delay_remaining = 0;
        struct pollfd pfds[EXPOSE_INPUT_MAX_DEVICES];
        int poll_count = 0;
        int idx;

        if (elapsed < delay_seconds) {
            host_delay_remaining = (unsigned int)(delay_seconds - elapsed);
            role_writes = 0;
        } else {
            role_writes = input_force_nothing_ssusb_host();
        }
        sys_events = (unsigned int)input_ensure_event_nodes();
        device_count = input_open_devices(devices, device_count,
            EXPOSE_INPUT_MAX_DEVICES);
        if (device_count > 0 && host_delay_remaining == 0) {
            led_state = !led_state;
            led_ok = input_set_feedback_leds(devices, device_count, led_state);
            if (elapsed < 5 || (elapsed % 5) == 0 || led_ok > 0) {
                kmsgf("event=payload_keyboard_command_led elapsed=%zu value=%d ok=%u open=%zu",
                    elapsed, led_state, led_ok, device_count);
                payload_hid_markerf("kbd_cmd_led t=%zu val=%d ok=%u open=%zu",
                    elapsed, led_state, led_ok, device_count);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=payload_keyboard_command_led t=%zu value=%d ok=%u open=%zu",
                    elapsed, led_state, led_ok, device_count);
#endif
            }
        }
        if (usb_diag) {
            usb_host_snapshot_capture(&usb_snapshot, role_writes);
            if (elapsed < 5 || (elapsed % 10) == 0) {
                kmsgf("event=payload_keyboard_usb_diag elapsed=%zu role_writes=%u role=%s/%s/%s mode=%s typec=%s/%s/%s/%s usb=%u/%u/%u hidraw=%u input=%u/%u open=%zu events=%zu seq=%u triggered=%d",
                    elapsed, usb_snapshot.role_writes,
                    usb_snapshot.ssusb_role, usb_snapshot.dwc3_role,
                    usb_snapshot.repeater_role, usb_snapshot.mode,
                    usb_snapshot.typec_data_role,
                    usb_snapshot.typec_power_role,
                    usb_snapshot.typec_port_type,
                    usb_snapshot.typec_preferred_role,
                    usb_snapshot.usb_entries, usb_snapshot.usb_devices,
                    usb_snapshot.usb_nonroot_devices,
                    usb_snapshot.hidraw_entries, sys_events,
                    usb_snapshot.input_dev_entries, device_count, key_events,
                    sequence_progress, triggered);
                payload_hid_markerf("kbd_cmd_usb t=%zu rw=%u usb=%u/%u/%u hid=%u input=%u/%u open=%zu ev=%zu seq=%u",
                    elapsed, usb_snapshot.role_writes,
                    usb_snapshot.usb_entries, usb_snapshot.usb_devices,
                    usb_snapshot.usb_nonroot_devices,
                    usb_snapshot.hidraw_entries, sys_events,
                    usb_snapshot.input_dev_entries, device_count, key_events,
                    sequence_progress);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=keyboard_command_usb_diag t=%zu rw=%u usb=%u/%u/%u hid=%u input=%u/%u open=%zu ev=%zu seq=%u triggered=%d",
                    elapsed, usb_snapshot.role_writes,
                    usb_snapshot.usb_entries, usb_snapshot.usb_devices,
                    usb_snapshot.usb_nonroot_devices,
                    usb_snapshot.hidraw_entries, sys_events,
                    usb_snapshot.input_dev_entries, device_count, key_events,
                    sequence_progress, triggered);
#endif
            }
        }
        if (!usb_diag) {
            usb_host_snapshot_capture(&usb_snapshot, role_writes);
        }
        keyboard_command_display_update(label, elapsed, hold_seconds,
            host_delay_remaining, &usb_snapshot, sys_events, device_count,
            key_events, last_code, last_value,
            input_key_name((unsigned short)last_code), sequence_progress,
            triggered, elapsed < 5 || (elapsed % 10) == 0);

        for (i = 0; i < device_count; i++) {
            if (devices[i].fd >= 0) {
                pfds[poll_count].fd = devices[i].fd;
                pfds[poll_count].events = POLLIN;
                pfds[poll_count].revents = 0;
                poll_count++;
            }
        }
        for (idx = 0; idx < 10 && !triggered; idx++) {
            int poll_result = poll(pfds, (nfds_t)poll_count, 100);

            if (poll_result <= 0) {
                continue;
            }
            for (i = 0; i < (size_t)poll_count && !triggered; i++) {
                if ((pfds[i].revents & (POLLIN | POLLERR | POLLHUP)) == 0) {
                    continue;
                }
                for (;;) {
                    struct expose_input_event ev;
                    ssize_t got = read(pfds[i].fd, &ev, sizeof(ev));

                    if (got == (ssize_t)sizeof(ev)) {
                        if (ev.type == EXPOSE_EV_KEY) {
                            const char *last_name;

                            key_events++;
                            last_code = ev.code;
                            last_value = ev.value;
                            last_name = input_key_name(ev.code);
                            kmsgf("event=payload_keyboard_command_key idx=%zu code=%u value=%d name=%s count=%zu seq=%u triggered=%d",
                                i, last_code, last_value, last_name,
                                key_events, sequence_progress, triggered);
                            payload_acm_markerf("event=payload_keyboard_command_key idx=%zu code=%u value=%d name=%s count=%zu seq=%u triggered=%d",
                                i, last_code, last_value, last_name,
                                key_events, sequence_progress, triggered);
                            payload_hid_markerf("kbd_cmd_key code=%u val=%d count=%zu seq=%u",
                                last_code, last_value, key_events,
                                sequence_progress);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                            pmsg_markerf("event=payload_keyboard_command_key code=%u value=%d name=%s count=%zu seq=%u triggered=%d",
                                last_code, last_value, last_name, key_events,
                                sequence_progress, triggered);
#endif
                            if (ev.value == 1) {
                                if (ev.code == sequence[sequence_progress]) {
                                    sequence_progress++;
                                } else if (ev.code == sequence[0]) {
                                    sequence_progress = 1;
                                } else {
                                    sequence_progress = 0;
                                }
                                if (sequence_progress ==
                                        sizeof(sequence) /
                                        sizeof(sequence[0])) {
                                    triggered = 1;
                                    trigger_elapsed = elapsed;
                                    trigger_key_events = key_events;
                                    usb_host_snapshot_capture(&usb_snapshot,
                                        role_writes);
                                    kmsgf("event=payload_keyboard_command_triggered label=%s sequence=A,S,D,ENTER elapsed=%zu count=%zu devices=%zu role=%s/%s typec=%s/%s",
                                        label, trigger_elapsed,
                                        trigger_key_events, device_count,
                                        usb_snapshot.ssusb_role,
                                        usb_snapshot.dwc3_role,
                                        usb_snapshot.typec_data_role,
                                        usb_snapshot.typec_power_role);
                                    payload_acm_markerf("event=payload_keyboard_command_triggered label=%s sequence=A,S,D,ENTER elapsed=%zu count=%zu devices=%zu",
                                        label, trigger_elapsed,
                                        trigger_key_events, device_count);
                                    payload_hid_markerf("kbd_cmd_trigger t=%zu count=%zu open=%zu",
                                        trigger_elapsed, trigger_key_events,
                                        device_count);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                                    pmsg_markerf("event=payload_keyboard_command_triggered elapsed=%zu count=%zu devices=%zu",
                                        trigger_elapsed, trigger_key_events,
                                        device_count);
#endif
                                    if (keyboard_write_command_action_file(
                                                action_path, label, 1,
                                                trigger_elapsed,
                                                trigger_key_events,
                                                sys_events, device_count,
                                                key_events, last_code,
                                                last_value, last_name,
                                                sequence_progress,
                                                &usb_snapshot) == 0) {
                                        action_written = 1;
                                    } else {
                                        action_write_errno = errno;
                                        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
                                            line_number, label, action_path,
                                            action_write_errno);
                                    }
                                    keyboard_command_display_update(label,
                                        elapsed, hold_seconds,
                                        host_delay_remaining, &usb_snapshot,
                                        sys_events, device_count, key_events,
                                        last_code, last_value, last_name,
                                        sequence_progress, triggered, 1);
                                    break;
                                }
                            }
                            if (g_keyboard_command_display != 0) {
                                usb_host_snapshot_capture(&usb_snapshot,
                                    role_writes);
                                keyboard_command_display_update(label,
                                    elapsed, hold_seconds,
                                    host_delay_remaining, &usb_snapshot,
                                    sys_events, device_count, key_events,
                                    last_code, last_value, last_name,
                                    sequence_progress, triggered, 0);
                            }
                        }
                        continue;
                    }
                    if (got < 0 && (errno == EAGAIN ||
                                errno == EWOULDBLOCK || errno == EINTR)) {
                        break;
                    }
                    break;
                }
            }
        }
    }

    usb_host_snapshot_capture(&usb_snapshot, role_writes);
    keyboard_command_display_update(label,
        triggered ? trigger_elapsed : hold_seconds, hold_seconds, 0,
        &usb_snapshot, sys_events, device_count, key_events, last_code,
        last_value, input_key_name((unsigned short)last_code),
        sequence_progress, triggered, 1);
    input_close_devices(devices, device_count);
    if (!action_written) {
        if (keyboard_write_command_action_file(action_path, label, triggered,
                    trigger_elapsed, trigger_key_events, sys_events,
                    device_count, key_events, last_code, last_value,
                    input_key_name((unsigned short)last_code),
                    sequence_progress, &usb_snapshot) != 0) {
            action_write_errno = errno;
            kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
                line_number, label, action_path, action_write_errno);
        }
    }
    if (keyboard_write_command_summary_file(summary_path, label, hold_seconds,
                delay_seconds, usb_diag, triggered, trigger_elapsed,
                trigger_key_events, sys_events, device_count, key_events,
                last_code, last_value, input_key_name((unsigned short)last_code),
                sequence_progress, &usb_snapshot) != 0) {
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, summary_path, errno);
        return -1;
    }
    kmsgf("event=payload_keyboard_command_done line=%d label=%s triggered=%d devices=%zu events=%zu sequence_progress=%u last_code=%u last_value=%d last_name=%s action_errno=%d",
        line_number, label, triggered, device_count, key_events,
        sequence_progress, last_code, last_value,
        input_key_name((unsigned short)last_code), action_write_errno);
    payload_acm_markerf("event=payload_keyboard_command_done label=%s triggered=%d devices=%zu events=%zu sequence_progress=%u last_code=%u last_value=%d last_name=%s",
        label, triggered, device_count, key_events, sequence_progress,
        last_code, last_value, input_key_name((unsigned short)last_code));
    payload_hid_markerf("kbd_cmd_done trig=%d open=%zu ev=%zu seq=%u code=%u",
        triggered, device_count, key_events, sequence_progress, last_code);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_keyboard_command_done triggered=%d devices=%zu events=%zu sequence_progress=%u last_code=%u last_value=%d last_name=%s",
        triggered, device_count, key_events, sequence_progress, last_code,
        last_value, input_key_name((unsigned short)last_code));
#endif
    return 0;
}

#define EXPOSE_KEYBOARD_SHELL_LINE_MAX 96
#define EXPOSE_KEYBOARD_SHELL_MAX_COMMANDS 8
#define EXPOSE_KEYBOARD_SHELL_HOST_TRACE_CAPACITY 262144U

static const char *keyboard_shell_trim_line(const char *line,
        char *trimmed, size_t trimmed_size) {
    size_t start = 0;
    size_t end;
    size_t length;

    if (trimmed_size == 0) {
        return "";
    }
    while (line[start] == ' ' || line[start] == '\t') {
        start++;
    }
    end = strlen(line);
    while (end > start && (line[end - 1] == ' ' || line[end - 1] == '\t')) {
        end--;
    }
    length = end - start;
    if (length >= trimmed_size) {
        length = trimmed_size - 1;
    }
    memcpy(trimmed, line + start, length);
    trimmed[length] = '\0';
    return trimmed;
}

static int keyboard_shell_index_path(const char *path, unsigned int index,
        char *out, size_t out_size) {
    const char *dot;
    size_t prefix_len;

    if (out_size == 0) {
        errno = ENOSPC;
        return -1;
    }
    dot = strrchr(path, '.');
    if (dot == 0 || strchr(dot, '/') != 0) {
        if (snprintf(out, out_size, "%s-%02u", path, index) >=
                (int)out_size) {
            errno = ENAMETOOLONG;
            return -1;
        }
        return 0;
    }
    prefix_len = (size_t)(dot - path);
    if (prefix_len + 4 + strlen(dot) + 1 > out_size) {
        errno = ENAMETOOLONG;
        return -1;
    }
    memcpy(out, path, prefix_len);
    snprintf(out + prefix_len, out_size - prefix_len, "-%02u%s", index, dot);
    return 0;
}

static int keyboard_shell_write_line_file(const char *path, const char *label,
        const char *line, const char *trimmed_line, size_t elapsed,
        size_t key_events, unsigned int sys_events, size_t device_count,
        const struct expose_usb_host_snapshot *snapshot) {
    char output[2048];
    size_t offset = 0;

    append_summaryf(output, sizeof(output), &offset,
        "version=1\n"
        "label=%s\n"
        "action=stage0-keyboard-shell-line\n"
        "line=%s\n"
        "trimmed_line=%s\n"
        "elapsed=%zu\n"
        "key_events=%zu\n"
        "sys_events=%u\n"
        "input_sys_entries=%u\n"
        "input_dev_entries=%u\n"
        "open_devices=%zu\n"
        "native_roles=%s/%s/%s/%s\n"
        "typec=%s/%s/%s/%s\n"
        "usb_counts=%u/%u/%u\n"
        "hidraw_entries=%u\n",
        label, line, trimmed_line, elapsed, key_events, sys_events,
        snapshot->input_sys_entries, snapshot->input_dev_entries,
        device_count, snapshot->ssusb_role, snapshot->dwc3_role,
        snapshot->repeater_role, snapshot->mode, snapshot->typec_data_role,
        snapshot->typec_power_role, snapshot->typec_port_type,
        snapshot->typec_preferred_role, snapshot->usb_entries,
        snapshot->usb_devices, snapshot->usb_nonroot_devices,
        snapshot->hidraw_entries);
    return write_payload_output_file(path, output, strlen(output));
}

static int keyboard_shell_write_marker_file(const char *path, const char *label,
        const char *value, const char *line, size_t elapsed, size_t key_events,
        unsigned int sys_events, size_t device_count,
        const struct expose_usb_host_snapshot *snapshot) {
    char output[2048];
    size_t offset = 0;

    if (path == 0 || path[0] == '\0') {
        errno = EINVAL;
        return -1;
    }
    append_summaryf(output, sizeof(output), &offset,
        "version=1\n"
        "label=%s\n"
        "action=stage0-keyboard-shell-marker\n"
        "value=%s\n"
        "line=%s\n"
        "elapsed=%zu\n"
        "key_events=%zu\n"
        "sys_events=%u\n"
        "open_devices=%zu\n"
        "native_roles=%s/%s/%s/%s\n"
        "typec=%s/%s/%s/%s\n"
        "usb_counts=%u/%u/%u\n"
        "hidraw_entries=%u\n",
        label, value, line, elapsed, key_events, sys_events, device_count,
        snapshot->ssusb_role, snapshot->dwc3_role, snapshot->repeater_role,
        snapshot->mode, snapshot->typec_data_role, snapshot->typec_power_role,
        snapshot->typec_port_type, snapshot->typec_preferred_role,
        snapshot->usb_entries, snapshot->usb_devices,
        snapshot->usb_nonroot_devices, snapshot->hidraw_entries);
    return write_payload_output_file(path, output, strlen(output));
}

static int keyboard_shell_read_marker_value(const char *path, char *value,
        size_t value_size) {
    char buffer[1024];
    const char *cursor;

    if (path == 0 || path[0] == '\0' || value_size == 0) {
        errno = EINVAL;
        return -1;
    }
    if (read_trimmed_file(path, buffer, sizeof(buffer)) != 0) {
        return -1;
    }
    cursor = buffer;
    while (cursor[0] != '\0') {
        const char *line_end = strchr(cursor, '\n');
        size_t line_len = line_end != 0 ? (size_t)(line_end - cursor) :
            strlen(cursor);

        if (line_len >= 6 && strncmp(cursor, "value=", 6) == 0) {
            size_t copy_len = line_len - 6;

            if (copy_len >= value_size) {
                copy_len = value_size - 1;
            }
            memcpy(value, cursor + 6, copy_len);
            value[copy_len] = '\0';
            return 0;
        }
        if (line_end == 0) {
            break;
        }
        cursor = line_end + 1;
    }
    if (strchr(buffer, '\n') == 0 && strchr(buffer, '=') == 0) {
        size_t copy_len = strlen(buffer);

        if (copy_len >= value_size) {
            copy_len = value_size - 1;
        }
        memcpy(value, buffer, copy_len);
        value[copy_len] = '\0';
        return 0;
    }
    errno = ENOENT;
    return -1;
}

static int keyboard_shell_write_result_file(const char *path,
        const char *label, const char *line, const char *trimmed_line,
        const char *command, unsigned int command_index, const char *result,
        const char *message, const char *marker_path,
        const char *marker_result, int marker_errno,
        const char *marker_value, size_t elapsed, size_t key_events,
        unsigned int sys_events, size_t device_count,
        const struct expose_usb_host_snapshot *snapshot) {
    char output[4096];
    char proc_version[256];
    char proc_cmdline[512];
    size_t offset = 0;

    keyboard_read_command_context(proc_version, sizeof(proc_version),
        proc_cmdline, sizeof(proc_cmdline));
    append_summaryf(output, sizeof(output), &offset,
        "version=1\n"
        "label=%s\n"
        "action=stage0-keyboard-shell-command\n"
        "result=%s\n"
        "line=%s\n"
        "trimmed_line=%s\n"
        "command=%s\n"
        "command_index=%u\n"
        "message=%s\n"
        "marker_path=%s\n"
        "marker_result=%s\n"
        "marker_errno=%d\n"
        "marker_value=%s\n"
        "elapsed=%zu\n"
        "key_events=%zu\n"
        "sys_events=%u\n"
        "input_sys_entries=%u\n"
        "input_dev_entries=%u\n"
        "open_devices=%zu\n"
        "role_writes=%u\n"
        "host_write_seq=%u\n"
        "host_write_counts=%u/%u\n"
        "host_write_errno=%s\n"
        "native_roles=%s/%s/%s/%s\n"
        "typec=%s/%s/%s/%s\n"
        "usb_counts=%u/%u/%u\n"
        "hidraw_entries=%u\n"
        "pmic_ucsi=%d/%d/%d/%d\n"
        "modules=%d/%d/%d/%d/%d\n"
        "proc_version=%s\n"
        "proc_cmdline=%s\n",
        label, result, line, trimmed_line, command, command_index, message,
        marker_path, marker_result, marker_errno, marker_value, elapsed,
        key_events, sys_events, snapshot->input_sys_entries,
        snapshot->input_dev_entries, device_count, snapshot->role_writes,
        snapshot->host_write_sequence, snapshot->host_write_attempts,
        snapshot->host_write_successes, snapshot->host_write_errno,
        snapshot->ssusb_role, snapshot->dwc3_role, snapshot->repeater_role,
        snapshot->mode, snapshot->typec_data_role, snapshot->typec_power_role,
        snapshot->typec_port_type, snapshot->typec_preferred_role,
        snapshot->usb_entries, snapshot->usb_devices,
        snapshot->usb_nonroot_devices, snapshot->hidraw_entries,
        snapshot->pmic_glink_device, snapshot->ucsi_device,
        snapshot->ucsi_typec_port, snapshot->ucsi_power_supply,
        snapshot->mod_qti_pmic_glink, snapshot->mod_ucsi_qti_glink,
        snapshot->mod_dwc3_msm, snapshot->mod_phy_msm_snps_eusb2,
        snapshot->mod_phy_msm_ssusb_qmp, proc_version, proc_cmdline);
    return write_payload_output_file(path, output, strlen(output));
}

static int keyboard_shell_execute_line(const char *label, const char *line,
        const char *line_path, const char *result_path,
        const char *marker_path, unsigned int command_index, size_t elapsed,
        size_t key_events, unsigned int sys_events, size_t device_count,
        const struct expose_usb_host_snapshot *snapshot, int *done_requested,
        char *display_result, size_t display_result_size) {
    char trimmed[EXPOSE_KEYBOARD_SHELL_LINE_MAX + 1];
    char indexed_line_path[256];
    char indexed_result_path[256];
    char marker_value[128];
    const char *command;
    const char *result = "unknown_command";
    const char *message = "supported_commands_STATUS_HELP_ECHO_MARK_READMARK_DONE";
    const char *result_command = "UNKNOWN";
    const char *marker_result = "-";
    int marker_errno = 0;
    int recognized = 0;

    *done_requested = 0;
    marker_value[0] = '\0';
    indexed_line_path[0] = '\0';
    indexed_result_path[0] = '\0';
    command = keyboard_shell_trim_line(line, trimmed, sizeof(trimmed));
    if (keyboard_shell_write_line_file(line_path, label, line, command,
                elapsed, key_events, sys_events, device_count, snapshot) != 0) {
        kmsgf("event=payload_write_failed label=%s path=%s errno=%d",
            label, line_path, errno);
    }
    if (keyboard_shell_index_path(line_path, command_index, indexed_line_path,
                sizeof(indexed_line_path)) == 0) {
        if (keyboard_shell_write_line_file(indexed_line_path, label, line,
                    command, elapsed, key_events, sys_events, device_count,
                    snapshot) != 0) {
            kmsgf("event=payload_write_failed label=%s path=%s errno=%d",
                label, indexed_line_path, errno);
        }
    }
    if (strcmp(command, "STATUS") == 0 || strcmp(command, "S") == 0) {
        result = "ok";
        message = "status_snapshot_captured";
        result_command = "STATUS";
        recognized = 1;
    } else if (strcmp(command, "HELP") == 0 || strcmp(command, "H") == 0) {
        result = "ok";
        message = "commands_STATUS_HELP_ECHO_MARK_READMARK_DONE";
        result_command = "HELP";
        recognized = 1;
    } else if (strncmp(command, "ECHO ", 5) == 0) {
        result = "ok";
        message = command + 5;
        result_command = "ECHO";
        recognized = 1;
    } else if (strcmp(command, "MARK") == 0 ||
            strncmp(command, "MARK ", 5) == 0) {
        const char *value = command[4] == '\0' ? "D6MARK" : command + 5;

        snprintf(marker_value, sizeof(marker_value), "%s", value);
        if (keyboard_shell_write_marker_file(marker_path, label, marker_value,
                    line, elapsed, key_events, sys_events, device_count,
                    snapshot) == 0) {
            result = "ok";
            message = "marker_written";
            marker_result = "write_ok";
        } else {
            marker_errno = errno;
            result = "marker_write_failed";
            message = "marker_write_failed";
            marker_result = "write_failed";
        }
        result_command = "MARK";
        recognized = 1;
    } else if (strcmp(command, "READMARK") == 0 ||
            strcmp(command, "READ") == 0) {
        if (marker_path != 0 && marker_path[0] != '\0' &&
                keyboard_shell_read_marker_value(marker_path, marker_value,
                    sizeof(marker_value)) == 0) {
            sanitize_token(marker_value);
            result = "ok";
            message = "marker_read";
            marker_result = "read_ok";
        } else {
            marker_errno = errno;
            result = "marker_read_failed";
            message = "marker_read_failed";
            marker_result = "read_failed";
            marker_value[0] = '\0';
        }
        result_command = "READMARK";
        recognized = 1;
    } else if (strcmp(command, "DONE") == 0 || strcmp(command, "EXIT") == 0 ||
            strcmp(command, "QUIT") == 0) {
        result = "ok";
        message = "done_requested";
        result_command = "DONE";
        *done_requested = 1;
        recognized = 1;
    }
    if (keyboard_shell_write_result_file(result_path, label, line, command,
                result_command, command_index, result, message,
                marker_path != 0 ? marker_path : "", marker_result,
                marker_errno, marker_value, elapsed, key_events, sys_events,
                device_count, snapshot) != 0) {
        kmsgf("event=payload_write_failed label=%s path=%s errno=%d",
            label, result_path, errno);
    }
    if (keyboard_shell_index_path(result_path, command_index,
                indexed_result_path, sizeof(indexed_result_path)) == 0) {
        if (keyboard_shell_write_result_file(indexed_result_path, label, line,
                    command, result_command, command_index, result, message,
                    marker_path != 0 ? marker_path : "", marker_result,
                    marker_errno, marker_value, elapsed, key_events,
                    sys_events, device_count, snapshot) != 0) {
            kmsgf("event=payload_write_failed label=%s path=%s errno=%d",
                label, indexed_result_path, errno);
        }
    }
    if (display_result != 0 && display_result_size > 0) {
        if (marker_value[0] != '\0') {
            snprintf(display_result, display_result_size, "%.16s %.32s %.64s",
                result_command, result, marker_value);
        } else {
            snprintf(display_result, display_result_size, "%.16s %.64s",
                result_command, result);
        }
        display_result[display_result_size - 1] = '\0';
    }
    kmsgf("event=payload_keyboard_shell_execute label=%s idx=%u line=%s command=%s result=%s marker=%s elapsed=%zu events=%zu open=%zu usb=%u/%u/%u",
        label, command_index, line, result_command, result, marker_result,
        elapsed, key_events, device_count, snapshot->usb_entries,
        snapshot->usb_devices, snapshot->usb_nonroot_devices);
    payload_acm_markerf("event=payload_keyboard_shell_execute label=%s idx=%u command=%s result=%s elapsed=%zu events=%zu",
        label, command_index, result_command, result, elapsed, key_events);
    payload_hid_markerf("kbd_shell_exec cmd=%s result=%s t=%zu ev=%zu",
        result_command, result, elapsed, key_events);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_keyboard_shell_execute idx=%u command=%s result=%s elapsed=%zu events=%zu",
        command_index, result_command, result, elapsed, key_events);
#endif
    return recognized ? 0 : 1;
}

static int keyboard_shell_write_summary_file(const char *path,
        const char *label, size_t hold_seconds, size_t delay_seconds,
        int usb_diag, int session_mode, int command_executed,
        int command_attempted, unsigned int command_count,
        unsigned int command_successes, unsigned int unknown_commands,
        int done_requested, const char *last_line,
        size_t command_elapsed, size_t key_events, unsigned int sys_events,
        size_t device_count, unsigned int last_code, int last_value,
        const char *last_name, const struct expose_usb_host_snapshot *snapshot) {
    char output[2048];
    size_t offset = 0;

    append_summaryf(output, sizeof(output), &offset,
        "version=1\n"
        "label=%s\n"
        "result=ok\n"
        "hold=%zu\n"
        "delay=%zu\n"
        "usb_diag=%d\n"
        "session_mode=%d\n"
        "command_executed=%d\n"
        "command_attempted=%d\n"
        "command_count=%u\n"
        "command_successes=%u\n"
        "unknown_commands=%u\n"
        "done_requested=%d\n"
        "max_commands=%u\n"
        "last_line=%s\n"
        "command_elapsed=%zu\n"
        "key_events=%zu\n"
        "sys_events=%u\n"
        "input_sys_entries=%u\n"
        "input_dev_entries=%u\n"
        "open_devices=%zu\n"
        "last_code=%u\n"
        "last_value=%d\n"
        "last_name=%s\n"
        "role_writes=%u\n"
        "host_write_seq=%u\n"
        "host_write_counts=%u/%u\n"
        "host_write_errno=%s\n"
        "native_roles=%s/%s/%s/%s\n"
        "typec=%s/%s/%s/%s\n"
        "usb_counts=%u/%u/%u\n"
        "hidraw_entries=%u\n",
        label, hold_seconds, delay_seconds, usb_diag, session_mode,
        command_executed, command_attempted, command_count, command_successes,
        unknown_commands, done_requested, EXPOSE_KEYBOARD_SHELL_MAX_COMMANDS,
        last_line, command_elapsed, key_events, sys_events,
        snapshot->input_sys_entries, snapshot->input_dev_entries,
        device_count, last_code, last_value, last_name, snapshot->role_writes,
        snapshot->host_write_sequence, snapshot->host_write_attempts,
        snapshot->host_write_successes, snapshot->host_write_errno,
        snapshot->ssusb_role, snapshot->dwc3_role, snapshot->repeater_role,
        snapshot->mode, snapshot->typec_data_role, snapshot->typec_power_role,
        snapshot->typec_port_type, snapshot->typec_preferred_role,
        snapshot->usb_entries, snapshot->usb_devices,
        snapshot->usb_nonroot_devices, snapshot->hidraw_entries);
    return write_payload_output_file(path, output, strlen(output));
}

static int keyboard_shell_peer_path(const char *summary_path,
        const char *peer_name, char *out, size_t out_size) {
    const char *slash;
    size_t dir_len;

    if (summary_path == 0 || summary_path[0] == '\0' ||
            peer_name == 0 || peer_name[0] == '\0' ||
            out == 0 || out_size == 0) {
        errno = EINVAL;
        return -1;
    }
    slash = strrchr(summary_path, '/');
    dir_len = slash != 0 ? (size_t)(slash - summary_path + 1) : 0;
    if (dir_len + strlen(peer_name) + 1 > out_size) {
        errno = ENAMETOOLONG;
        return -1;
    }
    if (dir_len > 0) {
        memcpy(out, summary_path, dir_len);
    }
    snprintf(out + dir_len, out_size - dir_len, "%s", peer_name);
    return 0;
}

static void keyboard_shell_append_host_trace_line(char *trace,
        size_t trace_size, size_t *trace_offset, int *trace_truncated,
        const char *label, size_t elapsed, size_t hold_seconds,
        unsigned int host_delay_remaining,
        const struct expose_usb_host_snapshot *snapshot,
        unsigned int sys_events, size_t device_count, size_t key_events,
        unsigned int last_code, int last_value, const char *last_name,
        unsigned int led_ok, unsigned int command_count,
        unsigned int command_successes, int done_requested) {
    size_t before;

    if (trace == 0 || trace_size == 0 || trace_offset == 0 ||
            *trace_offset >= trace_size) {
        if (trace_truncated != 0) {
            *trace_truncated = 1;
        }
        return;
    }
    before = *trace_offset;
    append_summaryf(trace, trace_size, trace_offset,
        "t=%zu hold=%zu wait=%u label=%s role_writes=%u host_write=%u/%u/%u err=%s roles=%s/%s/%s/%s typec=%s/%s/%s/%s native=%d/%d/%d/%d/%d xhci=%d usb=%u/%u/%u hid=%u input=%u/%u open=%zu keys=%zu last=%u/%d/%s led=%u cmd=%u ok=%u done=%d\n",
        elapsed, hold_seconds, host_delay_remaining, label,
        snapshot->role_writes, snapshot->host_write_sequence,
        snapshot->host_write_attempts, snapshot->host_write_successes,
        snapshot->host_write_errno, snapshot->ssusb_role,
        snapshot->dwc3_role, snapshot->repeater_role, snapshot->mode,
        snapshot->typec_data_role, snapshot->typec_power_role,
        snapshot->typec_port_type, snapshot->typec_preferred_role,
        snapshot->ssusb_exists, snapshot->ssusb_driver,
        snapshot->dwc3_exists, snapshot->dwc3_driver,
        snapshot->xhci_driver, snapshot->xhci_driver,
        snapshot->usb_entries, snapshot->usb_devices,
        snapshot->usb_nonroot_devices, snapshot->hidraw_entries,
        sys_events, snapshot->input_dev_entries, device_count, key_events,
        last_code, last_value, last_name, led_ok, command_count,
        command_successes, done_requested);
    if (*trace_offset >= trace_size || *trace_offset == before) {
        if (trace_truncated != 0) {
            *trace_truncated = 1;
        }
        if (trace_size > 0) {
            trace[trace_size - 1] = '\0';
        }
    }
}

static int keyboard_shell_write_host_current_file(const char *path,
        const char *label, size_t elapsed, size_t hold_seconds,
        unsigned int host_delay_remaining,
        const struct expose_usb_host_snapshot *snapshot,
        unsigned int sys_events, size_t device_count, size_t key_events,
        unsigned int last_code, int last_value, const char *last_name,
        unsigned int led_ok, unsigned int command_count,
        unsigned int command_successes, int done_requested,
        const char *current_line, const char *last_line,
        const char *last_result, int trace_truncated) {
    char output[4096];
    size_t offset = 0;

    if (path == 0 || path[0] == '\0') {
        return 0;
    }
    append_summaryf(output, sizeof(output), &offset,
        "version=1\n"
        "label=%s\n"
        "action=stage0-keyboard-shell-host-current\n"
        "elapsed=%zu\n"
        "hold=%zu\n"
        "host_delay_remaining=%u\n"
        "role_writes=%u\n"
        "host_write_seq=%u\n"
        "host_write_counts=%u/%u\n"
        "host_write_errno=%s\n"
        "native_roles=%s/%s/%s/%s\n"
        "native_drivers=%d/%d/%d/%d/%d\n"
        "typec=%s/%s/%s/%s\n"
        "typec_entries=%u\n"
        "xhci=%d\n"
        "usb_counts=%u/%u/%u\n"
        "hidraw_entries=%u\n"
        "sys_events=%u\n"
        "input_sys_entries=%u\n"
        "input_dev_entries=%u\n"
        "open_devices=%zu\n"
        "key_events=%zu\n"
        "last_code=%u\n"
        "last_value=%d\n"
        "last_name=%s\n"
        "led_ok=%u\n"
        "command_count=%u\n"
        "command_successes=%u\n"
        "done_requested=%d\n"
        "current_line=%s\n"
        "last_line=%s\n"
        "last_result=%s\n"
        "trace_truncated=%d\n",
        label, elapsed, hold_seconds, host_delay_remaining,
        snapshot->role_writes, snapshot->host_write_sequence,
        snapshot->host_write_attempts, snapshot->host_write_successes,
        snapshot->host_write_errno, snapshot->ssusb_role,
        snapshot->dwc3_role, snapshot->repeater_role, snapshot->mode,
        snapshot->ssusb_exists, snapshot->ssusb_driver,
        snapshot->dwc3_exists, snapshot->dwc3_driver,
        snapshot->xhci_driver, snapshot->typec_data_role,
        snapshot->typec_power_role, snapshot->typec_port_type,
        snapshot->typec_preferred_role, snapshot->typec_entries,
        snapshot->xhci_driver, snapshot->usb_entries,
        snapshot->usb_devices, snapshot->usb_nonroot_devices,
        snapshot->hidraw_entries, sys_events, snapshot->input_sys_entries,
        snapshot->input_dev_entries, device_count, key_events, last_code,
        last_value, last_name, led_ok, command_count, command_successes,
        done_requested, current_line, last_line, last_result, trace_truncated);
    return write_payload_output_file(path, output, strlen(output));
}

// @ref LLP 0128#progress-note-2026-05-02t1025z-clear-run-197-keeps-keyboard-control-but-card0-is-still-absent - build on the proven keyboard path by accepting a typed command line instead of a fixed key chord.
static int cmd_keyboard_shell_host_action_loop(int line_number,
        int argc, char **argv, int session_mode, int host_action,
        const char *command_name) {
    const char *label = argv[0];
    const char *summary_path = argv[4];
    const char *line_path = argv[5];
    const char *result_path = argv[6];
    const char *transcript_path = argv[7];
    const char *marker_path = argc >= 9 ? argv[8] : "";
    struct expose_input_device devices[EXPOSE_INPUT_MAX_DEVICES];
    struct expose_usb_host_snapshot usb_snapshot;
    char current_line[EXPOSE_KEYBOARD_SHELL_LINE_MAX + 1];
    char last_line[EXPOSE_KEYBOARD_SHELL_LINE_MAX + 1];
    char last_result[128];
    char trace_path[256];
    char current_path[256];
    char transcript[4096];
    char *host_trace = 0;
    size_t host_trace_capacity = EXPOSE_KEYBOARD_SHELL_HOST_TRACE_CAPACITY;
    size_t transcript_offset = 0;
    size_t host_trace_offset = 0;
    size_t line_len = 0;
    size_t hold_seconds;
    size_t delay_seconds;
    size_t usb_diag_size;
    size_t device_count = 0;
    size_t key_events = 0;
    size_t elapsed;
    size_t command_elapsed = 0;
    unsigned int last_code = 0;
    unsigned int sys_events = 0;
    unsigned int role_writes = 0;
    unsigned int led_ok = 0;
    unsigned int command_count = 0;
    unsigned int command_successes = 0;
    unsigned int unknown_commands = 0;
    int last_value = 0;
    int usb_diag;
    int host_trace_truncated = 0;
    int host_trace_write_failed = 0;
    int current_write_failed = 0;
    int command_executed = 0;
    int command_attempted = 0;
    int done_requested = 0;
    int led_state = 0;
    size_t i;

    if (parse_size(argv[1], &hold_seconds, 7200) != 0 ||
            parse_size(argv[2], &delay_seconds, 600) != 0 ||
            parse_size(argv[3], &usb_diag_size, 2) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=%s label=%s",
            line_number, command_name, label);
        return -1;
    }

    usb_diag = (int)usb_diag_size;
    current_line[0] = '\0';
    last_line[0] = '\0';
    last_result[0] = '\0';
    trace_path[0] = '\0';
    current_path[0] = '\0';
    transcript[0] = '\0';
    if (keyboard_shell_peer_path(summary_path, "shell-host-trace.txt",
                trace_path, sizeof(trace_path)) != 0) {
        trace_path[0] = '\0';
    }
    if (keyboard_shell_peer_path(summary_path, "shell-host-current.txt",
                current_path, sizeof(current_path)) != 0) {
        current_path[0] = '\0';
    }
    host_trace = (char *)calloc(1, host_trace_capacity);
    if (host_trace != 0) {
        append_summaryf(host_trace, host_trace_capacity, &host_trace_offset,
            "version=1\nlabel=%s\naction=stage0-keyboard-shell-host-trace\ncolumns=t hold wait label role_writes host_write err roles typec native xhci usb hid input open keys last led cmd ok done\n",
            label);
    }
    append_summaryf(transcript, sizeof(transcript), &transcript_offset,
        "version=1\nlabel=%s\naction=stage0-keyboard-shell-transcript\nphase=entered_loop\nsession_mode=%d\nmax_commands=%u\n",
        label, session_mode, EXPOSE_KEYBOARD_SHELL_MAX_COMMANDS);
    (void)write_payload_output_file(transcript_path, transcript,
        strlen(transcript));
    memset(&usb_snapshot, 0, sizeof(usb_snapshot));
    for (i = 0; i < EXPOSE_INPUT_MAX_DEVICES; i++) {
        devices[i].fd = -1;
        devices[i].path[0] = '\0';
    }

    kmsgf("event=payload_keyboard_shell_begin line=%d label=%s hold=%zu delay=%zu usb_diag=%d session=%d host_action=%d marker=%s commands=STATUS,HELP,ECHO,MARK,READMARK,DONE",
        line_number, label, hold_seconds, delay_seconds, usb_diag,
        session_mode, host_action, marker_path);
    payload_acm_markerf("event=payload_keyboard_shell_begin label=%s hold=%zu delay=%zu usb_diag=%d session=%d",
        label, hold_seconds, delay_seconds, usb_diag, session_mode);
    payload_hid_markerf("kbd_shell_begin hold=%zu delay=%zu usb=%d sess=%d",
        hold_seconds, delay_seconds, usb_diag, session_mode);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_keyboard_shell_begin hold=%zu delay=%zu usb_diag=%d session=%d",
        hold_seconds, delay_seconds, usb_diag, session_mode);
#endif

    for (elapsed = 0; elapsed <= hold_seconds && !done_requested &&
            (session_mode || !command_executed) &&
            command_count < EXPOSE_KEYBOARD_SHELL_MAX_COMMANDS; elapsed++) {
        unsigned int host_delay_remaining = 0;
        unsigned int host_action_step = 0;
        struct pollfd pfds[EXPOSE_INPUT_MAX_DEVICES];
        int poll_count = 0;
        int idx;

        if (elapsed < delay_seconds) {
            host_delay_remaining = (unsigned int)(delay_seconds - elapsed);
            role_writes = 0;
        } else if (host_action == EXPOSE_KEYBOARD_HOST_ACTION_PIXEL_TYPEC_LADDER) {
            host_action_step = pixel_typec_ladder_step(elapsed,
                (unsigned int)delay_seconds);
            role_writes = input_force_pixel_typec_ladder(host_action_step);
        } else if (host_action == EXPOSE_KEYBOARD_HOST_ACTION_PIXEL_TYPEC_STOCK) {
            role_writes = input_force_pixel_typec_stock_roles();
        } else if (host_action == EXPOSE_KEYBOARD_HOST_ACTION_PIXEL_DIRECT_ROLE_HOST) {
            role_writes = input_force_pixel_direct_role_host();
        } else if (host_action == EXPOSE_KEYBOARD_HOST_ACTION_OBSERVE_ONLY) {
            role_writes = 0;
        } else if (host_action == EXPOSE_KEYBOARD_HOST_ACTION_NOTHING_SSUSB) {
            role_writes = input_force_nothing_ssusb_host();
        } else {
            role_writes = input_force_host_roles();
        }
        sys_events = (unsigned int)input_ensure_event_nodes();
        device_count = input_open_devices(devices, device_count,
            EXPOSE_INPUT_MAX_DEVICES);
        if (device_count > 0 && host_delay_remaining == 0) {
            led_state = !led_state;
            led_ok = input_set_feedback_leds(devices, device_count, led_state);
            if (elapsed < 5 || (elapsed % 5) == 0 || led_ok > 0) {
                kmsgf("event=payload_keyboard_shell_led elapsed=%zu value=%d ok=%u open=%zu",
                    elapsed, led_state, led_ok, device_count);
                payload_hid_markerf("kbd_shell_led t=%zu val=%d ok=%u open=%zu",
                    elapsed, led_state, led_ok, device_count);
            }
        }
        usb_host_snapshot_capture(&usb_snapshot, role_writes);
        keyboard_shell_display_update(label, elapsed, hold_seconds,
            host_delay_remaining, &usb_snapshot, sys_events, device_count,
            key_events, last_code, last_value,
            input_key_name((unsigned short)last_code), current_line, last_line,
            command_count, command_successes, done_requested, last_result,
            elapsed < 5 || (elapsed % 10) == 0);
        keyboard_shell_append_host_trace_line(host_trace, host_trace_capacity,
            &host_trace_offset, &host_trace_truncated, label, elapsed,
            hold_seconds, host_delay_remaining, &usb_snapshot, sys_events,
            device_count, key_events, last_code, last_value,
            input_key_name((unsigned short)last_code), led_ok,
            command_count, command_successes, done_requested);
        if (host_trace != 0 && trace_path[0] != '\0' &&
                (elapsed < 5 || (elapsed % 5) == 0) &&
                write_payload_output_file(trace_path, host_trace,
                    strlen(host_trace)) != 0 && !host_trace_write_failed) {
            host_trace_write_failed = 1;
            kmsgf("event=payload_keyboard_shell_trace_write_failed label=%s path=%s errno=%d",
                label, trace_path, errno);
        }
        if (keyboard_shell_write_host_current_file(current_path, label, elapsed,
                    hold_seconds, host_delay_remaining, &usb_snapshot,
                    sys_events, device_count, key_events, last_code,
                    last_value, input_key_name((unsigned short)last_code),
                    led_ok, command_count, command_successes, done_requested,
                    current_line, last_line, last_result,
                    host_trace_truncated) != 0 && !current_write_failed) {
            current_write_failed = 1;
            kmsgf("event=payload_keyboard_shell_current_write_failed label=%s path=%s errno=%d",
                label, current_path, errno);
        }
        if (usb_diag && (elapsed < 5 || (elapsed % 10) == 0)) {
            kmsgf("event=payload_keyboard_shell_usb_diag elapsed=%zu host_action=%d step=%u step_name=%s role_writes=%u role=%s/%s/%s mode=%s typec=%s/%s/%s/%s usb=%u/%u/%u hidraw=%u input=%u/%u open=%zu events=%zu line=%s executed=%d commands=%u done=%d",
                elapsed, host_action, host_action_step,
                pixel_typec_ladder_step_name(host_action_step),
                usb_snapshot.role_writes, usb_snapshot.ssusb_role,
                usb_snapshot.dwc3_role, usb_snapshot.repeater_role,
                usb_snapshot.mode, usb_snapshot.typec_data_role,
                usb_snapshot.typec_power_role, usb_snapshot.typec_port_type,
                usb_snapshot.typec_preferred_role, usb_snapshot.usb_entries,
                usb_snapshot.usb_devices, usb_snapshot.usb_nonroot_devices,
                usb_snapshot.hidraw_entries, sys_events,
                usb_snapshot.input_dev_entries, device_count, key_events,
                current_line, command_executed, command_count,
                done_requested);
            payload_hid_markerf("kbd_shell_usb t=%zu usb=%u/%u/%u hid=%u input=%u/%u open=%zu ev=%zu",
                elapsed, usb_snapshot.usb_entries, usb_snapshot.usb_devices,
                usb_snapshot.usb_nonroot_devices, usb_snapshot.hidraw_entries,
                sys_events, usb_snapshot.input_dev_entries, device_count,
                key_events);
        }

        for (i = 0; i < device_count; i++) {
            if (devices[i].fd >= 0) {
                pfds[poll_count].fd = devices[i].fd;
                pfds[poll_count].events = POLLIN;
                pfds[poll_count].revents = 0;
                poll_count++;
            }
        }
        for (idx = 0; idx < 10 && !done_requested &&
                (session_mode || !command_executed) &&
                command_count < EXPOSE_KEYBOARD_SHELL_MAX_COMMANDS; idx++) {
            int poll_result = poll(pfds, (nfds_t)poll_count, 100);

            if (poll_result <= 0) {
                continue;
            }
            for (i = 0; i < (size_t)poll_count && !done_requested &&
                    (session_mode || !command_executed) &&
                    command_count < EXPOSE_KEYBOARD_SHELL_MAX_COMMANDS; i++) {
                if ((pfds[i].revents & (POLLIN | POLLERR | POLLHUP)) == 0) {
                    continue;
                }
                for (;;) {
                    struct expose_input_event ev;
                    ssize_t got = read(pfds[i].fd, &ev, sizeof(ev));

                    if (got == (ssize_t)sizeof(ev)) {
                        if (ev.type == EXPOSE_EV_KEY) {
                            const char *last_name;
                            char ch = '\0';

                            key_events++;
                            last_code = ev.code;
                            last_value = ev.value;
                            last_name = input_key_name(ev.code);
                            if (ev.value == 1) {
                                if (ev.code == 28) {
                                    char trimmed_line[
                                        EXPOSE_KEYBOARD_SHELL_LINE_MAX + 1];
                                    const char *submitted_line;

                                    snprintf(last_line, sizeof(last_line), "%s",
                                        current_line);
                                    submitted_line = keyboard_shell_trim_line(
                                        last_line, trimmed_line,
                                        sizeof(trimmed_line));
                                    if (submitted_line[0] == '\0') {
                                        line_len = 0;
                                        current_line[0] = '\0';
                                        continue;
                                    }
                                    command_count++;
                                    command_attempted = command_count > 0;
                                    command_elapsed = elapsed;
                                    usb_host_snapshot_capture(&usb_snapshot,
                                        role_writes);
                                    append_summaryf(transcript,
                                        sizeof(transcript), &transcript_offset,
                                        "line%u_elapsed=%zu\nline%u=%s\nline%u_trimmed=%s\n",
                                        command_count, elapsed, command_count,
                                        last_line, command_count,
                                        submitted_line);
                                    if (keyboard_shell_execute_line(label,
                                                current_line, line_path,
                                                result_path, marker_path,
                                                command_count, elapsed,
                                                key_events, sys_events,
                                                device_count, &usb_snapshot,
                                                &done_requested, last_result,
                                                sizeof(last_result)) == 0) {
                                        command_successes++;
                                        command_executed = 1;
                                    } else {
                                        unknown_commands++;
                                    }
                                    line_len = 0;
                                    current_line[0] = '\0';
                                } else if (ev.code == 14) {
                                    if (line_len > 0) {
                                        line_len--;
                                        current_line[line_len] = '\0';
                                    }
                                } else if (input_key_ascii(ev.code, &ch)) {
                                    if (line_len + 1 <
                                            sizeof(current_line)) {
                                        current_line[line_len++] = ch;
                                        current_line[line_len] = '\0';
                                    }
                                }
                                usb_host_snapshot_capture(&usb_snapshot,
                                    role_writes);
                                keyboard_shell_display_update(label, elapsed,
                                    hold_seconds, host_delay_remaining,
                                    &usb_snapshot, sys_events, device_count,
                                    key_events, last_code, last_value,
                                    last_name, current_line, last_line,
                                    command_count, command_successes,
                                    done_requested, last_result, 1);
                            }
                            append_summaryf(transcript, sizeof(transcript),
                                &transcript_offset,
                                "key%zu_elapsed=%zu code=%u value=%d name=%s line=%s\n",
                                key_events, elapsed, last_code, last_value,
                                last_name, current_line);
                            (void)write_payload_output_file(transcript_path,
                                transcript, strlen(transcript));
                            kmsgf("event=payload_keyboard_shell_key idx=%zu code=%u value=%d name=%s count=%zu line=%s executed=%d",
                                i, last_code, last_value, last_name,
                                key_events, current_line, command_executed);
                            payload_acm_markerf("event=payload_keyboard_shell_key idx=%zu code=%u value=%d name=%s count=%zu line=%s",
                                i, last_code, last_value, last_name,
                                key_events, current_line);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                            pmsg_markerf("event=payload_keyboard_shell_key code=%u value=%d name=%s count=%zu line=%s executed=%d",
                                last_code, last_value, last_name, key_events,
                                current_line, command_executed);
#endif
                        }
                        continue;
                    }
                    if (got < 0 && (errno == EAGAIN ||
                                errno == EWOULDBLOCK || errno == EINTR)) {
                        break;
                    }
                    break;
                }
            }
        }
    }

    usb_host_snapshot_capture(&usb_snapshot, role_writes);
    keyboard_shell_display_update(label, command_elapsed, hold_seconds, 0,
        &usb_snapshot, sys_events, device_count, key_events, last_code,
        last_value, input_key_name((unsigned short)last_code),
        current_line, last_line, command_count, command_successes,
        done_requested, last_result, 1);
    input_close_devices(devices, device_count);
    if (host_trace != 0 && trace_path[0] != '\0' &&
            write_payload_output_file(trace_path, host_trace,
                strlen(host_trace)) != 0 && !host_trace_write_failed) {
        kmsgf("event=payload_keyboard_shell_trace_write_failed label=%s path=%s errno=%d",
            label, trace_path, errno);
    }
    if (keyboard_shell_write_host_current_file(current_path, label,
                command_elapsed, hold_seconds, 0, &usb_snapshot, sys_events,
                device_count, key_events, last_code, last_value,
                input_key_name((unsigned short)last_code), led_ok,
                command_count, command_successes, done_requested,
                current_line, last_line, last_result,
                host_trace_truncated) != 0 && !current_write_failed) {
        kmsgf("event=payload_keyboard_shell_current_write_failed label=%s path=%s errno=%d",
            label, current_path, errno);
    }
    free(host_trace);
    if (keyboard_shell_write_summary_file(summary_path, label, hold_seconds,
                delay_seconds, usb_diag, session_mode, command_executed,
                command_attempted, command_count, command_successes,
                unknown_commands, done_requested,
                last_line[0] != '\0' ? last_line : current_line,
                command_elapsed, key_events, sys_events, device_count,
                last_code, last_value,
                input_key_name((unsigned short)last_code),
                &usb_snapshot) != 0) {
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, summary_path, errno);
        return -1;
    }
    if (write_payload_output_file(transcript_path, transcript,
                strlen(transcript)) != 0) {
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, transcript_path, errno);
    }
    kmsgf("event=payload_keyboard_shell_done line=%d label=%s session=%d executed=%d attempted=%d commands=%u successes=%u unknown=%u done=%d devices=%zu events=%zu last_line=%s",
        line_number, label, session_mode, command_executed,
        command_attempted, command_count, command_successes,
        unknown_commands, done_requested, device_count, key_events,
        last_line[0] != '\0' ? last_line : current_line);
    payload_acm_markerf("event=payload_keyboard_shell_done label=%s session=%d executed=%d attempted=%d commands=%u successes=%u events=%zu",
        label, session_mode, command_executed, command_attempted,
        command_count, command_successes, key_events);
    payload_hid_markerf("kbd_shell_done sess=%d exec=%d count=%u ok=%u ev=%zu",
        session_mode, command_executed, command_count, command_successes,
        key_events);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_keyboard_shell_done session=%d executed=%d attempted=%d commands=%u successes=%u events=%zu",
        session_mode, command_executed, command_attempted, command_count,
        command_successes, key_events);
#endif
    return 0;
}

static int cmd_keyboard_shell_nothing_ssusb_loop(int line_number,
        int argc, char **argv, int session_mode) {
    return cmd_keyboard_shell_host_action_loop(line_number, argc, argv,
        session_mode, EXPOSE_KEYBOARD_HOST_ACTION_NOTHING_SSUSB,
        "keyboard-shell-nothing-ssusb-loop");
}

static int cmd_keyboard_shell_pixel_direct_role_host_loop(int line_number,
        int argc, char **argv, int session_mode) {
    return cmd_keyboard_shell_host_action_loop(line_number, argc, argv,
        session_mode, EXPOSE_KEYBOARD_HOST_ACTION_PIXEL_DIRECT_ROLE_HOST,
        "keyboard-shell-pixel-direct-role-host-loop");
}

static int cmd_keyboard_hostdiag_loop_with_action(int line_number, char **argv,
        int host_action) {
    const char *label = argv[0];
    const char *out_path = argv[4];
    struct drm_mode_modeinfo dummy_mode;
    size_t hold_seconds;
    size_t delay_seconds;
    size_t usb_diag_size;
    int usb_diag;
    char summary[512];

    if (parse_size(argv[1], &hold_seconds, 7200) != 0 ||
            parse_size(argv[2], &delay_seconds, 600) != 0 ||
            parse_size(argv[3], &usb_diag_size, 2) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=keyboard-hostdiag-loop label=%s hold_arg=%s delay_arg=%s usb_arg=%s",
            line_number, label, argv[1], argv[2], argv[3]);
        payload_acm_markerf("event=payload_arg_failed line=%d command=keyboard-hostdiag-loop label=%s",
            line_number, label);
        payload_hid_markerf("kbd_argfail line=%d label=%s", line_number, label);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_arg_failed line=%d command=keyboard-hostdiag-loop label=%s",
            line_number, label);
#endif
        return -1;
    }

    memset(&dummy_mode, 0, sizeof(dummy_mode));
    usb_diag = (int)usb_diag_size;
    kmsgf("event=payload_keyboard_hostdiag_loop_begin line=%d label=%s hold=%zu delay=%zu usb_diag=%d",
        line_number, label, hold_seconds, delay_seconds, usb_diag);
    payload_acm_markerf("event=payload_keyboard_hostdiag_loop_begin label=%s hold=%zu delay=%zu usb_diag=%d",
        label, hold_seconds, delay_seconds, usb_diag);
    payload_hid_markerf("kbd_standalone label=%s hold=%zu delay=%zu usb=%d",
        label, hold_seconds, delay_seconds, usb_diag);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_keyboard_hostdiag_loop_begin hold=%zu delay=%zu usb_diag=%d",
        hold_seconds, delay_seconds, usb_diag);
#endif

    drm_keyboard_observe_loop(-1, 0, 0, &dummy_mode, 0, 0, 0, 0, 0, 0,
        label, hold_seconds, (unsigned int)delay_seconds, usb_diag, 0,
        host_action, 1);

    snprintf(summary, sizeof(summary),
        "label=%s\nresult=ok\nhold=%zu\ndelay=%zu\nusb_diag=%d\n",
        label, hold_seconds, delay_seconds, usb_diag);
    if (write_payload_output_file(out_path, summary, strlen(summary)) != 0) {
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, errno);
        return -1;
    }
    kmsgf("event=payload_keyboard_hostdiag_loop_done line=%d label=%s hold=%zu",
        line_number, label, hold_seconds);
    payload_acm_markerf("event=payload_keyboard_hostdiag_loop_done label=%s",
        label);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_keyboard_hostdiag_loop_done hold=%zu",
        hold_seconds);
#endif
    return 0;
}

static int cmd_keyboard_hostdiag_loop(int line_number, char **argv) {
    return cmd_keyboard_hostdiag_loop_with_action(line_number, argv,
        EXPOSE_KEYBOARD_HOST_ACTION_ALL);
}

static int cmd_keyboard_hostdiag_observe_loop(int line_number, char **argv) {
    return cmd_keyboard_hostdiag_loop_with_action(line_number, argv,
        EXPOSE_KEYBOARD_HOST_ACTION_OBSERVE_ONLY);
}

static int cmd_keyboard_hostdiag_nothing_ssusb_loop(int line_number, char **argv) {
    return cmd_keyboard_hostdiag_loop_with_action(line_number, argv,
        EXPOSE_KEYBOARD_HOST_ACTION_NOTHING_SSUSB);
}

static int cmd_reboot_auto(int line_number) {
    kmsgf("event=payload_reboot_auto line=%d", line_number);
    payload_acm_markerf("event=payload_reboot_auto line=%d", line_number);
    payload_hid_markerf("reboot_auto line=%d", line_number);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_reboot_auto line=%d", line_number);
#endif
    sync();
    (void)reboot(RB_AUTOBOOT);
    kmsgf("event=payload_reboot_auto_failed line=%d errno=%d",
        line_number, errno);
    return -1;
}

static int drm_get_resources(int fd, struct drm_mode_card_res *res,
        uint32_t **connectors_out, uint32_t **crtcs_out) {
    uint32_t *fbs = 0;
    uint32_t *connectors = 0;
    uint32_t *encoders = 0;
    uint32_t *crtcs = 0;

    memset(res, 0, sizeof(*res));
    if (ioctl(fd, DRM_IOCTL_MODE_GETRESOURCES, res) != 0) {
        return -1;
    }
    fbs = calloc(res->count_fbs ? res->count_fbs : 1, sizeof(*fbs));
    connectors = calloc(res->count_connectors ? res->count_connectors : 1, sizeof(*connectors));
    encoders = calloc(res->count_encoders ? res->count_encoders : 1, sizeof(*encoders));
    crtcs = calloc(res->count_crtcs ? res->count_crtcs : 1, sizeof(*crtcs));
    if (fbs == 0 || connectors == 0 || encoders == 0 || crtcs == 0) {
        free(fbs);
        free(connectors);
        free(encoders);
        free(crtcs);
        errno = ENOMEM;
        return -1;
    }

    res->fb_id_ptr = (uint64_t)(uintptr_t)fbs;
    res->connector_id_ptr = (uint64_t)(uintptr_t)connectors;
    res->encoder_id_ptr = (uint64_t)(uintptr_t)encoders;
    res->crtc_id_ptr = (uint64_t)(uintptr_t)crtcs;
    if (ioctl(fd, DRM_IOCTL_MODE_GETRESOURCES, res) != 0) {
        free(fbs);
        free(connectors);
        free(encoders);
        free(crtcs);
        return -1;
    }
    free(fbs);
    free(encoders);
    *connectors_out = connectors;
    *crtcs_out = crtcs;
    return 0;
}

static int drm_get_resources_with_encoders(int fd, struct drm_mode_card_res *res,
        uint32_t **connectors_out, uint32_t **encoders_out, uint32_t **crtcs_out) {
    uint32_t *fbs = 0;
    uint32_t *connectors = 0;
    uint32_t *encoders = 0;
    uint32_t *crtcs = 0;

    memset(res, 0, sizeof(*res));
    if (ioctl(fd, DRM_IOCTL_MODE_GETRESOURCES, res) != 0) {
        return -1;
    }
    fbs = calloc(res->count_fbs ? res->count_fbs : 1, sizeof(*fbs));
    connectors = calloc(res->count_connectors ? res->count_connectors : 1, sizeof(*connectors));
    encoders = calloc(res->count_encoders ? res->count_encoders : 1, sizeof(*encoders));
    crtcs = calloc(res->count_crtcs ? res->count_crtcs : 1, sizeof(*crtcs));
    if (fbs == 0 || connectors == 0 || encoders == 0 || crtcs == 0) {
        free(fbs);
        free(connectors);
        free(encoders);
        free(crtcs);
        errno = ENOMEM;
        return -1;
    }

    res->fb_id_ptr = (uint64_t)(uintptr_t)fbs;
    res->connector_id_ptr = (uint64_t)(uintptr_t)connectors;
    res->encoder_id_ptr = (uint64_t)(uintptr_t)encoders;
    res->crtc_id_ptr = (uint64_t)(uintptr_t)crtcs;
    if (ioctl(fd, DRM_IOCTL_MODE_GETRESOURCES, res) != 0) {
        free(fbs);
        free(connectors);
        free(encoders);
        free(crtcs);
        return -1;
    }
    free(fbs);
    *connectors_out = connectors;
    *encoders_out = encoders;
    *crtcs_out = crtcs;
    return 0;
}

static int drm_load_connector(int fd, uint32_t connector_id,
        struct drm_mode_get_connector *conn,
        struct drm_mode_modeinfo **modes_out,
        uint32_t **encoders_out) {
    struct drm_mode_modeinfo *modes = 0;
    uint32_t *encoders = 0;
    uint32_t *props = 0;
    uint64_t *prop_values = 0;

    memset(conn, 0, sizeof(*conn));
    conn->connector_id = connector_id;
    if (ioctl(fd, DRM_IOCTL_MODE_GETCONNECTOR, conn) != 0) {
        return -1;
    }

    modes = calloc(conn->count_modes ? conn->count_modes : 1, sizeof(*modes));
    encoders = calloc(conn->count_encoders ? conn->count_encoders : 1, sizeof(*encoders));
    props = calloc(conn->count_props ? conn->count_props : 1, sizeof(*props));
    prop_values = calloc(conn->count_props ? conn->count_props : 1, sizeof(*prop_values));
    if (modes == 0 || encoders == 0 || props == 0 || prop_values == 0) {
        free(modes);
        free(encoders);
        free(props);
        free(prop_values);
        errno = ENOMEM;
        return -1;
    }

    conn->modes_ptr = (uint64_t)(uintptr_t)modes;
    conn->encoders_ptr = (uint64_t)(uintptr_t)encoders;
    conn->props_ptr = (uint64_t)(uintptr_t)props;
    conn->prop_values_ptr = (uint64_t)(uintptr_t)prop_values;
    if (ioctl(fd, DRM_IOCTL_MODE_GETCONNECTOR, conn) != 0) {
        free(modes);
        free(encoders);
        free(props);
        free(prop_values);
        return -1;
    }
    free(props);
    free(prop_values);
    *modes_out = modes;
    *encoders_out = encoders;
    return 0;
}

static int drm_add_fb_format(int fd, struct drm_mode_create_dumb *dumb,
        uint32_t format, uint32_t *fb_id_out, char method_out[16]) {
    struct drm_mode_fb_cmd fb;
    struct drm_mode_fb_cmd2 fb2;
    char format_name[5];

    drm_format_name(format, format_name);

    memset(&fb2, 0, sizeof(fb2));
    fb2.width = dumb->width;
    fb2.height = dumb->height;
    fb2.pixel_format = format;
    fb2.handles[0] = dumb->handle;
    fb2.pitches[0] = dumb->pitch;
    if (ioctl(fd, DRM_IOCTL_MODE_ADDFB2, &fb2) == 0) {
        *fb_id_out = fb2.fb_id;
        if (method_out != 0) {
            snprintf(method_out, 16, "addfb2-%s", format_name);
        }
        return 0;
    }

    if (format != DRM_FORMAT_XRGB8888) {
        return -1;
    }

    memset(&fb, 0, sizeof(fb));
    fb.width = dumb->width;
    fb.height = dumb->height;
    fb.pitch = dumb->pitch;
    fb.bpp = 32;
    fb.depth = 24;
    fb.handle = dumb->handle;
    if (ioctl(fd, DRM_IOCTL_MODE_ADDFB, &fb) == 0) {
        *fb_id_out = fb.fb_id;
        if (method_out != 0) {
            snprintf(method_out, 16, "addfb-XR24");
        }
        return 0;
    }

    return -1;
}

static int drm_set_client_cap(int fd, uint64_t capability, uint64_t value) {
    struct drm_set_client_cap cap;

    memset(&cap, 0, sizeof(cap));
    cap.capability = capability;
    cap.value = value;
    return ioctl(fd, DRM_IOCTL_SET_CLIENT_CAP, &cap);
}

static int drm_find_property(int fd, uint32_t obj_id, uint32_t obj_type,
        const char *name, uint32_t *prop_id_out, uint64_t *value_out) {
    struct drm_mode_obj_get_properties obj_props;
    uint32_t *props = 0;
    uint64_t *values = 0;
    uint32_t i;

    memset(&obj_props, 0, sizeof(obj_props));
    obj_props.obj_id = obj_id;
    obj_props.obj_type = obj_type;
    if (ioctl(fd, DRM_IOCTL_MODE_OBJ_GETPROPERTIES, &obj_props) != 0) {
        return -1;
    }

    props = calloc(obj_props.count_props ? obj_props.count_props : 1, sizeof(*props));
    values = calloc(obj_props.count_props ? obj_props.count_props : 1, sizeof(*values));
    if (props == 0 || values == 0) {
        free(props);
        free(values);
        errno = ENOMEM;
        return -1;
    }

    obj_props.props_ptr = (uint64_t)(uintptr_t)props;
    obj_props.prop_values_ptr = (uint64_t)(uintptr_t)values;
    if (ioctl(fd, DRM_IOCTL_MODE_OBJ_GETPROPERTIES, &obj_props) != 0) {
        free(props);
        free(values);
        return -1;
    }

    for (i = 0; i < obj_props.count_props; i++) {
        struct drm_mode_get_property prop;

        memset(&prop, 0, sizeof(prop));
        prop.prop_id = props[i];
        if (ioctl(fd, DRM_IOCTL_MODE_GETPROPERTY, &prop) != 0) {
            continue;
        }
        if (strncmp(prop.name, name, sizeof(prop.name)) == 0) {
            *prop_id_out = props[i];
            if (value_out != 0) {
                *value_out = values[i];
            }
            free(props);
            free(values);
            return 0;
        }
    }

    free(props);
    free(values);
    errno = ENOENT;
    return -1;
}

static const char *drm_object_type_name(uint32_t obj_type) {
    switch (obj_type) {
        case DRM_MODE_OBJECT_CONNECTOR:
            return "connector";
        case DRM_MODE_OBJECT_CRTC:
            return "crtc";
        case DRM_MODE_OBJECT_PLANE:
            return "plane";
        default:
            return "object";
    }
}

static const char *drm_plane_type_name(uint64_t plane_type) {
    switch (plane_type) {
        case EXPOSE_DRM_PLANE_TYPE_OVERLAY:
            return "overlay";
        case EXPOSE_DRM_PLANE_TYPE_PRIMARY:
            return "primary";
        case EXPOSE_DRM_PLANE_TYPE_CURSOR:
            return "cursor";
        default:
            return "unknown";
    }
}

static int drm_is_atomic_smoke_property(uint32_t obj_type, const char *name) {
    if (obj_type == DRM_MODE_OBJECT_CONNECTOR) {
        return strcmp(name, "CRTC_ID") == 0;
    }
    if (obj_type == DRM_MODE_OBJECT_CRTC) {
        return strcmp(name, "MODE_ID") == 0 || strcmp(name, "ACTIVE") == 0;
    }
    if (obj_type == DRM_MODE_OBJECT_PLANE) {
        return strcmp(name, "type") == 0 ||
            strcmp(name, "FB_ID") == 0 ||
            strcmp(name, "CRTC_ID") == 0 ||
            strcmp(name, "SRC_X") == 0 ||
            strcmp(name, "SRC_Y") == 0 ||
            strcmp(name, "SRC_W") == 0 ||
            strcmp(name, "SRC_H") == 0 ||
            strcmp(name, "CRTC_X") == 0 ||
            strcmp(name, "CRTC_Y") == 0 ||
            strcmp(name, "CRTC_W") == 0 ||
            strcmp(name, "CRTC_H") == 0 ||
            strcmp(name, "IN_FORMATS") == 0;
    }
    return 0;
}

static int drm_is_hid_diag_property(uint32_t obj_type, const char *name) {
    if (obj_type == DRM_MODE_OBJECT_CONNECTOR) {
        return strcmp(name, "CRTC_ID") == 0 ||
            strcmp(name, "DPMS") == 0 ||
            strcmp(name, "brightness") == 0 ||
            strcmp(name, "bl_scale") == 0 ||
            strcmp(name, "sv_bl_scale") == 0 ||
            strcmp(name, "LP") == 0 ||
            strcmp(name, "power_mode") == 0 ||
            strcmp(name, "topology_name") == 0 ||
            strcmp(name, "topology_control") == 0 ||
            strcmp(name, "dsc_mode") == 0 ||
            strcmp(name, "frame_trigger_mode") == 0 ||
            strcmp(name, "panel_mode") == 0 ||
            strcmp(name, "qsync_mode") == 0 ||
            strcmp(name, "autorefresh") == 0 ||
            strcmp(name, "transfer_time") == 0 ||
            strcmp(name, "dyn_transfer_time") == 0 ||
            strcmp(name, "dyn_bit_clk") == 0 ||
            strcmp(name, "dyn_bitclk") == 0 ||
            strcmp(name, "cache_state") == 0 ||
            strcmp(name, "early_fence_line") == 0 ||
            strcmp(name, "early_ept_timeout") == 0 ||
            strcmp(name, "EPT") == 0 ||
            strcmp(name, "ept") == 0 ||
            strcmp(name, "ePT") == 0 ||
            strcmp(name, "sde_drm_roi_v1") == 0 ||
            strcmp(name, "avr_step_state") == 0 ||
            strcmp(name, "compression_mode") == 0 ||
            strcmp(name, "bpp_mode") == 0 ||
            strcmp(name, "usecase_idx") == 0;
    }
    if (obj_type == DRM_MODE_OBJECT_CRTC) {
        return strcmp(name, "ACTIVE") == 0 ||
            strcmp(name, "MODE_ID") == 0 ||
            strcmp(name, "idle_pc_state") == 0 ||
            strcmp(name, "vm_request_state") == 0 ||
            strcmp(name, "vm_req_state") == 0 ||
            strcmp(name, "core_clk") == 0 ||
            strcmp(name, "core_ab") == 0 ||
            strcmp(name, "core_ib") == 0 ||
            strcmp(name, "llcc_ab") == 0 ||
            strcmp(name, "dram_ab") == 0 ||
            strcmp(name, "dest_scaler") == 0 ||
            strcmp(name, "dim_layer_v1") == 0 ||
            strcmp(name, "sde_drm_roi_v1") == 0 ||
            strcmp(name, "frame_data") == 0;
    }
    if (obj_type == DRM_MODE_OBJECT_PLANE) {
        return strcmp(name, "type") == 0 ||
            strcmp(name, "FB_ID") == 0 ||
            strcmp(name, "CRTC_ID") == 0 ||
            strcmp(name, "CRTC_W") == 0 ||
            strcmp(name, "CRTC_H") == 0 ||
            strcmp(name, "SRC_W") == 0 ||
            strcmp(name, "SRC_H") == 0 ||
            strcmp(name, "IN_FORMATS") == 0 ||
            strcmp(name, "zpos") == 0 ||
            strcmp(name, "alpha") == 0 ||
            strcmp(name, "bg_alpha") == 0 ||
            strcmp(name, "input_fence") == 0 ||
            strcmp(name, "scaler_v2") == 0 ||
            strcmp(name, "csc_v1") == 0 ||
            strcmp(name, "excl_rect_v1") == 0 ||
            strcmp(name, "rotation") == 0 ||
            strcmp(name, "blend_op") == 0 ||
            strcmp(name, "src_config") == 0 ||
            strcmp(name, "color_mask_override") == 0 ||
            strcmp(name, "color_fill") == 0 ||
            strcmp(name, "prefill_size") == 0 ||
            strcmp(name, "prefill_time") == 0 ||
            strcmp(name, "capabilities") == 0 ||
            strcmp(name, "inverse_pma") == 0 ||
            strcmp(name, "fb_translation_mode") == 0 ||
            strcmp(name, "ubwc_stats_roi") == 0;
    }
    return 0;
}

static int drm_is_private_kickoff_property(uint32_t obj_type, const char *name) {
    if (obj_type == DRM_MODE_OBJECT_CONNECTOR) {
        return strcmp(name, "dimming_bl_lut") == 0 ||
            strcmp(name, "dimming_dyn_ctrl") == 0 ||
            strcmp(name, "dimming_min_bl") == 0 ||
            strcmp(name, "DEMURA_PANEL_ID") == 0 ||
            strcmp(name, "dspp_caps") == 0 ||
            strcmp(name, "SDE_DSPP_RC_MASK_V1") == 0 ||
            strcmp(name, "SDE_SPR_INIT_CFG_V1") == 0 ||
            strcmp(name, "SDE_SPR_INIT_CFG_V2") == 0 ||
            strcmp(name, "SDE_SPR_UDC_CFG_V2") == 0 ||
            strcmp(name, "SDE_DEMURA_INIT_CFG_V1") == 0 ||
            strcmp(name, "SDE_DEMURA_INIT_CFG_V3") == 0 ||
            strcmp(name, "SDE_DEMURA_BACKLIGHT_V1") == 0 ||
            strcmp(name, "SDE_DEMURA_BOOT_PLANE_V1") == 0 ||
            strcmp(name, "SDE_DEMURA_CFG0_PARAM2") == 0 ||
            strcmp(name, "SDE_DSPP_AIQE_SSRC_CONFIG_V1") == 0 ||
            strcmp(name, "SDE_DSPP_AIQE_SSRC_DATA_V1") == 0 ||
            strcmp(name, "SDE_DSPP_AIQE_AI_SCALER_V1") == 0 ||
            strcmp(name, "SDE_DSPP_AIQE_MDNIE_V1") == 0 ||
            strcmp(name, "SDE_DSPP_AIQE_MDNIE_ART_V1") == 0 ||
            strcmp(name, "SDE_DSPP_AIQE_MDNIE_IPC_V1") == 0 ||
            strcmp(name, "SDE_DSPP_AIQE_COPR_V1") == 0 ||
            strcmp(name, "SDE_DSPP_AIQE_ABC_V1") == 0 ||
            strcmp(name, "panel_mode") == 0 ||
            strcmp(name, "frame_trigger_mode") == 0 ||
            strcmp(name, "bl_scale") == 0 ||
            strcmp(name, "sv_bl_scale") == 0 ||
            strcmp(name, "dyn_bit_clk") == 0 ||
            strcmp(name, "dyn_transfer_time") == 0 ||
            strcmp(name, "transfer_time") == 0 ||
            strcmp(name, "qsync_mode") == 0 ||
            strcmp(name, "autorefresh") == 0 ||
            strcmp(name, "avr_step_state") == 0 ||
            strcmp(name, "EPT") == 0 ||
            strcmp(name, "ept") == 0 ||
            strcmp(name, "ePT") == 0 ||
            strcmp(name, "sde_drm_roi_v1") == 0 ||
            strcmp(name, "topology_control") == 0 ||
            strcmp(name, "topology_name") == 0 ||
            strcmp(name, "dsc_mode") == 0 ||
            strcmp(name, "bpp_mode") == 0 ||
            strcmp(name, "LP") == 0 ||
            strcmp(name, "power_mode") == 0 ||
            strcmp(name, "brightness") == 0;
    }
    if (obj_type == DRM_MODE_OBJECT_CRTC) {
        return strcmp(name, "sde_drm_roi_v1") == 0 ||
            strcmp(name, "frame_data") == 0 ||
            strcmp(name, "idle_pc_state") == 0 ||
            strcmp(name, "vm_request_state") == 0 ||
            strcmp(name, "vm_req_state") == 0 ||
            strcmp(name, "dspp_caps") == 0 ||
            strcmp(name, "SDE_DSPP_RC_MASK_V1") == 0 ||
            strcmp(name, "SDE_SPR_INIT_CFG_V1") == 0 ||
            strcmp(name, "SDE_SPR_INIT_CFG_V2") == 0 ||
            strcmp(name, "SDE_SPR_UDC_CFG_V2") == 0 ||
            strcmp(name, "SDE_DEMURA_INIT_CFG_V1") == 0 ||
            strcmp(name, "SDE_DEMURA_INIT_CFG_V3") == 0 ||
            strcmp(name, "SDE_DEMURA_BACKLIGHT_V1") == 0 ||
            strcmp(name, "SDE_DEMURA_BOOT_PLANE_V1") == 0 ||
            strcmp(name, "SDE_DEMURA_CFG0_PARAM2") == 0 ||
            strcmp(name, "SDE_DSPP_AIQE_SSRC_CONFIG_V1") == 0 ||
            strcmp(name, "SDE_DSPP_AIQE_SSRC_DATA_V1") == 0 ||
            strcmp(name, "SDE_DSPP_AIQE_AI_SCALER_V1") == 0 ||
            strcmp(name, "SDE_DSPP_AIQE_MDNIE_V1") == 0 ||
            strcmp(name, "SDE_DSPP_AIQE_MDNIE_ART_V1") == 0 ||
            strcmp(name, "SDE_DSPP_AIQE_MDNIE_IPC_V1") == 0 ||
            strcmp(name, "SDE_DSPP_AIQE_COPR_V1") == 0 ||
            strcmp(name, "SDE_DSPP_AIQE_ABC_V1") == 0 ||
            strcmp(name, "core_clk") == 0 ||
            strcmp(name, "core_ab") == 0 ||
            strcmp(name, "core_ib") == 0 ||
            strcmp(name, "llcc_ab") == 0 ||
            strcmp(name, "dram_ab") == 0 ||
            strcmp(name, "dim_layer_v1") == 0;
    }
    if (obj_type == DRM_MODE_OBJECT_PLANE) {
        return strcmp(name, "IN_FORMATS") == 0 ||
            strcmp(name, "src_config") == 0 ||
            strcmp(name, "scaler_v2") == 0 ||
            strcmp(name, "excl_rect_v1") == 0 ||
            strcmp(name, "ubwc_stats_roi") == 0;
    }
    return 0;
}

static int drm_is_panel_feature_blob_property(const char *name) {
    return strcmp(name, "DEMURA_PANEL_ID") == 0 ||
        strcmp(name, "dspp_caps") == 0 ||
        strcmp(name, "SDE_DSPP_RC_MASK_V1") == 0 ||
        strcmp(name, "SDE_SPR_INIT_CFG_V1") == 0 ||
        strcmp(name, "SDE_SPR_INIT_CFG_V2") == 0 ||
        strcmp(name, "SDE_SPR_UDC_CFG_V2") == 0 ||
        strcmp(name, "SDE_DEMURA_INIT_CFG_V1") == 0 ||
        strcmp(name, "SDE_DEMURA_INIT_CFG_V3") == 0 ||
        strcmp(name, "SDE_DEMURA_BACKLIGHT_V1") == 0 ||
        strcmp(name, "SDE_DEMURA_BOOT_PLANE_V1") == 0 ||
        strcmp(name, "SDE_DEMURA_CFG0_PARAM2") == 0 ||
        strcmp(name, "SDE_DSPP_AIQE_SSRC_CONFIG_V1") == 0 ||
        strcmp(name, "SDE_DSPP_AIQE_SSRC_DATA_V1") == 0 ||
        strcmp(name, "SDE_DSPP_AIQE_AI_SCALER_V1") == 0 ||
        strcmp(name, "SDE_DSPP_AIQE_MDNIE_V1") == 0 ||
        strcmp(name, "SDE_DSPP_AIQE_MDNIE_ART_V1") == 0 ||
        strcmp(name, "SDE_DSPP_AIQE_MDNIE_IPC_V1") == 0 ||
        strcmp(name, "SDE_DSPP_AIQE_COPR_V1") == 0 ||
        strcmp(name, "SDE_DSPP_AIQE_ABC_V1") == 0 ||
        strcmp(name, "dimming_bl_lut") == 0 ||
        strcmp(name, "dimming_dyn_ctrl") == 0 ||
        strcmp(name, "dimming_min_bl") == 0 ||
        strcmp(name, "hdr_properties") == 0 ||
        strcmp(name, "hdr_metadata") == 0 ||
        strcmp(name, "SDE_PP_DITHER_V2") == 0;
}

static int ascii_tolower_int(int c) {
    if (c >= 'A' && c <= 'Z') {
        return c + ('a' - 'A');
    }
    return c;
}

static int ascii_contains_casefold(const char *text, const char *needle) {
    size_t text_len;
    size_t needle_len;
    size_t i;
    size_t j;

    if (text == 0 || needle == 0) {
        return 0;
    }
    text_len = strlen(text);
    needle_len = strlen(needle);
    if (needle_len == 0 || needle_len > text_len) {
        return 0;
    }
    for (i = 0; i + needle_len <= text_len; i++) {
        for (j = 0; j < needle_len; j++) {
            if (ascii_tolower_int((unsigned char)text[i + j]) !=
                    ascii_tolower_int((unsigned char)needle[j])) {
                break;
            }
        }
        if (j == needle_len) {
            return 1;
        }
    }
    return 0;
}

static int drm_is_target_scan_property(uint32_t obj_type, const char *name) {
    return drm_is_private_kickoff_property(obj_type, name) ||
        drm_is_panel_feature_blob_property(name) ||
        ascii_contains_casefold(name, "demura") ||
        ascii_contains_casefold(name, "spr") ||
        ascii_contains_casefold(name, "aiqe") ||
        ascii_contains_casefold(name, "dspp");
}

static int drm_is_demura_spr_property(const char *name) {
    return strcmp(name, "DEMURA_PANEL_ID") == 0 ||
        ascii_contains_casefold(name, "demura") ||
        ascii_contains_casefold(name, "spr");
}

static const char *drm_property_type_name(uint32_t flags) {
#ifdef DRM_MODE_PROP_EXTENDED_TYPE
#ifdef DRM_MODE_PROP_OBJECT
    if ((flags & DRM_MODE_PROP_EXTENDED_TYPE) == DRM_MODE_PROP_OBJECT) {
        return "object";
    }
#endif
#ifdef DRM_MODE_PROP_SIGNED_RANGE
    if ((flags & DRM_MODE_PROP_EXTENDED_TYPE) == DRM_MODE_PROP_SIGNED_RANGE) {
        return "signed-range";
    }
#endif
#endif
    if ((flags & DRM_MODE_PROP_RANGE) != 0) {
        return "range";
    }
    if ((flags & DRM_MODE_PROP_ENUM) != 0) {
        return "enum";
    }
    if ((flags & DRM_MODE_PROP_BLOB) != 0) {
        return "blob";
    }
    if ((flags & DRM_MODE_PROP_BITMASK) != 0) {
        return "bitmask";
    }
    return "unknown";
}

static void drm_log_property_metadata(int fd, const char *phase,
        uint32_t obj_id, uint32_t obj_type, uint32_t prop_id,
        uint64_t current_value, const struct drm_mode_get_property *seed) {
    struct drm_mode_get_property prop;
    uint64_t *meta_values = 0;
    struct drm_mode_property_enum *enum_values = 0;
    uint32_t i;
    const char *obj_name = drm_object_type_name(obj_type);
    const char *type_name = drm_property_type_name(seed->flags);
    char prop_name[DRM_PROP_NAME_LEN];

    snprintf(prop_name, sizeof(prop_name), "%s", seed->name);
    sanitize_token(prop_name);

    kmsgf("event=payload_drm_prop_meta phase=%s obj=%s id=%u prop=%u name=%s type=%s flags=0x%x current=%llu values=%u enums=%u",
        phase, obj_name, obj_id, prop_id, prop_name, type_name, seed->flags,
        (unsigned long long)current_value, seed->count_values,
        seed->count_enum_blobs);
    payload_acm_markerf("event=payload_drm_prop_meta phase=%s obj=%s id=%u prop=%u name=%s type=%s flags=0x%x current=%llu values=%u enums=%u",
        phase, obj_name, obj_id, prop_id, prop_name, type_name, seed->flags,
        (unsigned long long)current_value, seed->count_values,
        seed->count_enum_blobs);
    payload_hid_markerf("meta %s.%s type=%s cur=%llu vals=%u enums=%u",
        obj_name, prop_name, type_name, (unsigned long long)current_value,
        seed->count_values, seed->count_enum_blobs);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    if (g_drm_pmsg_property_markers_enabled) {
        pmsg_markerf("event=payload_drm_prop_meta phase=%s obj=%s id=%u prop=%u name=%s type=%s flags=0x%x current=%llu values=%u enums=%u",
            phase, obj_name, obj_id, prop_id, prop_name, type_name,
            seed->flags, (unsigned long long)current_value,
            seed->count_values, seed->count_enum_blobs);
    }
#endif

    if (seed->count_values != 0) {
        meta_values = calloc(seed->count_values, sizeof(*meta_values));
        if (meta_values == 0) {
            kmsgf("event=payload_drm_prop_meta_alloc_failed phase=%s obj=%s id=%u prop=%u name=%s errno=%d",
                phase, obj_name, obj_id, prop_id, prop_name, ENOMEM);
            return;
        }
    }
    if (seed->count_enum_blobs != 0) {
        enum_values = calloc(seed->count_enum_blobs, sizeof(*enum_values));
        if (enum_values == 0) {
            free(meta_values);
            kmsgf("event=payload_drm_prop_meta_alloc_failed phase=%s obj=%s id=%u prop=%u name=%s errno=%d",
                phase, obj_name, obj_id, prop_id, prop_name, ENOMEM);
            return;
        }
    }

    memset(&prop, 0, sizeof(prop));
    prop.prop_id = prop_id;
    prop.count_values = seed->count_values;
    prop.count_enum_blobs = seed->count_enum_blobs;
    prop.values_ptr = (uint64_t)(uintptr_t)meta_values;
    prop.enum_blob_ptr = (uint64_t)(uintptr_t)enum_values;
    if (ioctl(fd, DRM_IOCTL_MODE_GETPROPERTY, &prop) != 0) {
        kmsgf("event=payload_drm_prop_meta_values_failed phase=%s obj=%s id=%u prop=%u name=%s errno=%d",
            phase, obj_name, obj_id, prop_id, prop_name, errno);
        free(meta_values);
        free(enum_values);
        return;
    }

    for (i = 0; i < prop.count_values && i < 8; i++) {
        kmsgf("event=payload_drm_prop_meta_value phase=%s obj=%s id=%u prop=%u name=%s index=%u value=%llu",
            phase, obj_name, obj_id, prop_id, prop_name, i,
            (unsigned long long)meta_values[i]);
        payload_acm_markerf("event=payload_drm_prop_meta_value obj=%s id=%u name=%s index=%u value=%llu",
            obj_name, obj_id, prop_name, i,
            (unsigned long long)meta_values[i]);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        if (g_drm_pmsg_property_markers_enabled && i < 4) {
            pmsg_markerf("event=payload_drm_prop_meta_value obj=%s id=%u name=%s index=%u value=%llu",
                obj_name, obj_id, prop_name, i,
                (unsigned long long)meta_values[i]);
        }
#endif
    }
    if (prop.count_values == 2 &&
            (strcmp(type_name, "range") == 0 ||
             strcmp(type_name, "signed-range") == 0)) {
        payload_hid_markerf("range %s.%s min=%llu max=%llu",
            obj_name, prop_name, (unsigned long long)meta_values[0],
            (unsigned long long)meta_values[1]);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        if (g_drm_pmsg_property_markers_enabled) {
            pmsg_markerf("event=payload_drm_prop_meta_range obj=%s id=%u name=%s min=%llu max=%llu",
                obj_name, obj_id, prop_name,
                (unsigned long long)meta_values[0],
                (unsigned long long)meta_values[1]);
        }
#endif
    }

    for (i = 0; i < prop.count_enum_blobs && i < 8; i++) {
        char enum_name[DRM_PROP_NAME_LEN];

        snprintf(enum_name, sizeof(enum_name), "%s", enum_values[i].name);
        sanitize_token(enum_name);
        kmsgf("event=payload_drm_prop_meta_enum phase=%s obj=%s id=%u prop=%u name=%s index=%u value=%llu enum=%s",
            phase, obj_name, obj_id, prop_id, prop_name, i,
            (unsigned long long)enum_values[i].value, enum_name);
        payload_acm_markerf("event=payload_drm_prop_meta_enum obj=%s id=%u name=%s index=%u value=%llu enum=%s",
            obj_name, obj_id, prop_name, i,
            (unsigned long long)enum_values[i].value, enum_name);
        payload_hid_markerf("enum %s.%s[%u]=%llu/%s",
            obj_name, prop_name, i,
            (unsigned long long)enum_values[i].value, enum_name);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        if (g_drm_pmsg_property_markers_enabled && i < 4) {
            pmsg_markerf("event=payload_drm_prop_meta_enum obj=%s id=%u name=%s index=%u value=%llu enum=%s",
                obj_name, obj_id, prop_name, i,
                (unsigned long long)enum_values[i].value, enum_name);
        }
#endif
    }

    free(meta_values);
    free(enum_values);
}

static void drm_log_blob_hex(int fd, const char *phase, uint32_t obj_id,
        uint32_t obj_type, const char *prop_name, uint64_t blob_value,
        uint32_t max_bytes, uint32_t chunk_bytes) {
    struct expose_drm_mode_get_blob blob;
    unsigned char *data = 0;
    uint32_t length;
    uint32_t emitted;
    uint32_t offset;
    uint32_t chunk;
    char safe_name[DRM_PROP_NAME_LEN];
    const char *obj_name = drm_object_type_name(obj_type);

    snprintf(safe_name, sizeof(safe_name), "%s", prop_name);
    sanitize_token(safe_name);

    if (blob_value == 0 || blob_value > UINT32_MAX) {
        kmsgf("event=payload_drm_blob_hex_missing phase=%s obj=%s id=%u name=%s blob=%llu",
            phase, obj_name, obj_id, safe_name,
            (unsigned long long)blob_value);
        payload_acm_markerf("event=payload_drm_blob_hex_missing obj=%s id=%u name=%s blob=%llu",
            obj_name, obj_id, safe_name, (unsigned long long)blob_value);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        if (g_drm_pmsg_property_markers_enabled) {
            pmsg_markerf("event=payload_drm_blob_hex_missing obj=%s id=%u name=%s blob=%llu",
                obj_name, obj_id, safe_name, (unsigned long long)blob_value);
        }
#endif
        return;
    }

    memset(&blob, 0, sizeof(blob));
    blob.blob_id = (uint32_t)blob_value;
    if (ioctl(fd, DRM_IOCTL_MODE_GETPROPBLOB, &blob) != 0 ||
            blob.length == 0 || blob.length > 65536) {
        kmsgf("event=payload_drm_blob_hex_failed phase=%s obj=%s id=%u name=%s blob=%u errno=%d len=%u",
            phase, obj_name, obj_id, safe_name, (uint32_t)blob_value,
            errno, blob.length);
        payload_acm_markerf("event=payload_drm_blob_hex_failed obj=%s id=%u name=%s blob=%u errno=%d len=%u",
            obj_name, obj_id, safe_name, (uint32_t)blob_value, errno,
            blob.length);
        return;
    }

    length = blob.length;
    data = calloc(1, length);
    if (data == 0) {
        return;
    }
    blob.data = (uint64_t)(uintptr_t)data;
    if (ioctl(fd, DRM_IOCTL_MODE_GETPROPBLOB, &blob) != 0) {
        kmsgf("event=payload_drm_blob_hex_failed phase=%s obj=%s id=%u name=%s blob=%u errno=%d len=%u",
            phase, obj_name, obj_id, safe_name, (uint32_t)blob_value,
            errno, length);
        payload_acm_markerf("event=payload_drm_blob_hex_failed obj=%s id=%u name=%s blob=%u errno=%d len=%u",
            obj_name, obj_id, safe_name, (uint32_t)blob_value, errno,
            length);
        free(data);
        return;
    }

    emitted = length;
    if (emitted > max_bytes) {
        emitted = max_bytes;
    }
    if (chunk_bytes == 0 || chunk_bytes > 32) {
        chunk_bytes = 24;
    }
    kmsgf("event=payload_drm_blob_hex phase=%s obj=%s id=%u name=%s blob=%u len=%u emitted=%u",
        phase, obj_name, obj_id, safe_name, (uint32_t)blob_value, length,
        emitted);
    payload_acm_markerf("event=payload_drm_blob_hex obj=%s id=%u name=%s blob=%u len=%u emitted=%u",
        obj_name, obj_id, safe_name, (uint32_t)blob_value, length, emitted);
    payload_hid_markerf("blobhex %s.%s id=%u len=%u",
        obj_name, safe_name, (uint32_t)blob_value, length);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    if (g_drm_pmsg_property_markers_enabled) {
        pmsg_markerf("event=payload_drm_blob_hex obj=%s id=%u name=%s blob=%u len=%u emitted=%u",
            obj_name, obj_id, safe_name, (uint32_t)blob_value, length,
            emitted);
    }
#endif

    offset = 0;
    chunk = 0;
    while (offset < emitted && chunk < 24) {
        uint32_t take = emitted - offset;
        uint32_t i;
        char hex[65];

        if (take > chunk_bytes) {
            take = chunk_bytes;
        }
        for (i = 0; i < take; i++) {
            static const char nybble[] = "0123456789abcdef";
            unsigned char c = data[offset + i];
            hex[i * 2] = nybble[c >> 4];
            hex[i * 2 + 1] = nybble[c & 0xf];
        }
        hex[take * 2] = '\0';
        kmsgf("event=payload_drm_blob_hex_chunk phase=%s obj=%s id=%u name=%s blob=%u idx=%u off=%u data=%s",
            phase, obj_name, obj_id, safe_name, (uint32_t)blob_value,
            chunk, offset, hex);
        payload_acm_markerf("event=payload_drm_blob_hex_chunk obj=%s id=%u name=%s blob=%u idx=%u off=%u data=%s",
            obj_name, obj_id, safe_name, (uint32_t)blob_value, chunk,
            offset, hex);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        if (g_drm_pmsg_property_markers_enabled && chunk < 8) {
            pmsg_markerf("event=payload_drm_blob_hex_chunk obj=%s id=%u name=%s idx=%u off=%u data=%s",
                obj_name, obj_id, safe_name, chunk, offset, hex);
        }
#endif
        offset += take;
        chunk++;
    }

    free(data);
}

static void drm_append_property_metadata_report(int fd,
        struct text_buffer *report, const char *phase, uint32_t obj_id,
        uint32_t obj_type, uint32_t prop_id, uint64_t current_value,
        const struct drm_mode_get_property *seed) {
    struct drm_mode_get_property prop;
    uint64_t *meta_values = 0;
    struct drm_mode_property_enum *enum_values = 0;
    uint32_t i;
    const char *obj_name = drm_object_type_name(obj_type);
    const char *type_name = drm_property_type_name(seed->flags);
    char prop_name[DRM_PROP_NAME_LEN];

    snprintf(prop_name, sizeof(prop_name), "%s", seed->name);
    sanitize_token(prop_name);
    text_buffer_appendf(report,
        "prop_meta phase=%s obj=%s id=%u prop=%u name=%s type=%s flags=0x%x current=%llu values=%u enums=%u\n",
        phase, obj_name, obj_id, prop_id, prop_name, type_name, seed->flags,
        (unsigned long long)current_value, seed->count_values,
        seed->count_enum_blobs);

    if (seed->count_values != 0) {
        meta_values = calloc(seed->count_values, sizeof(*meta_values));
        if (meta_values == 0) {
            text_buffer_appendf(report,
                "prop_meta_error phase=%s obj=%s id=%u prop=%u name=%s step=alloc_values errno=%d\n",
                phase, obj_name, obj_id, prop_id, prop_name, ENOMEM);
            return;
        }
    }
    if (seed->count_enum_blobs != 0) {
        enum_values = calloc(seed->count_enum_blobs, sizeof(*enum_values));
        if (enum_values == 0) {
            free(meta_values);
            text_buffer_appendf(report,
                "prop_meta_error phase=%s obj=%s id=%u prop=%u name=%s step=alloc_enums errno=%d\n",
                phase, obj_name, obj_id, prop_id, prop_name, ENOMEM);
            return;
        }
    }

    memset(&prop, 0, sizeof(prop));
    prop.prop_id = prop_id;
    prop.count_values = seed->count_values;
    prop.count_enum_blobs = seed->count_enum_blobs;
    prop.values_ptr = (uint64_t)(uintptr_t)meta_values;
    prop.enum_blob_ptr = (uint64_t)(uintptr_t)enum_values;
    if (ioctl(fd, DRM_IOCTL_MODE_GETPROPERTY, &prop) != 0) {
        text_buffer_appendf(report,
            "prop_meta_error phase=%s obj=%s id=%u prop=%u name=%s step=get errno=%d\n",
            phase, obj_name, obj_id, prop_id, prop_name, errno);
        free(meta_values);
        free(enum_values);
        return;
    }

    for (i = 0; i < prop.count_values; i++) {
        text_buffer_appendf(report,
            "prop_meta_value phase=%s obj=%s id=%u prop=%u name=%s index=%u value=%llu\n",
            phase, obj_name, obj_id, prop_id, prop_name, i,
            (unsigned long long)meta_values[i]);
    }
    for (i = 0; i < prop.count_enum_blobs; i++) {
        char enum_name[DRM_PROP_NAME_LEN];

        snprintf(enum_name, sizeof(enum_name), "%s", enum_values[i].name);
        sanitize_token(enum_name);
        text_buffer_appendf(report,
            "prop_meta_enum phase=%s obj=%s id=%u prop=%u name=%s index=%u value=%llu enum=%s\n",
            phase, obj_name, obj_id, prop_id, prop_name, i,
            (unsigned long long)enum_values[i].value, enum_name);
    }

    free(meta_values);
    free(enum_values);
}

static void drm_append_blob_hex_report(int fd, struct text_buffer *report,
        const char *phase, uint32_t obj_id, uint32_t obj_type,
        const char *prop_name, uint64_t blob_value, uint32_t max_bytes,
        uint32_t chunk_bytes) {
    struct expose_drm_mode_get_blob blob;
    unsigned char *data = 0;
    uint32_t length;
    uint32_t emitted;
    uint32_t offset;
    uint32_t chunk;
    char safe_name[DRM_PROP_NAME_LEN];
    const char *obj_name = drm_object_type_name(obj_type);

    snprintf(safe_name, sizeof(safe_name), "%s", prop_name);
    sanitize_token(safe_name);

    if (blob_value == 0 || blob_value > UINT32_MAX) {
        text_buffer_appendf(report,
            "blob_missing phase=%s obj=%s id=%u name=%s blob=%llu\n",
            phase, obj_name, obj_id, safe_name,
            (unsigned long long)blob_value);
        return;
    }

    memset(&blob, 0, sizeof(blob));
    blob.blob_id = (uint32_t)blob_value;
    if (ioctl(fd, DRM_IOCTL_MODE_GETPROPBLOB, &blob) != 0 ||
            blob.length == 0 || blob.length > 65536) {
        text_buffer_appendf(report,
            "blob_error phase=%s obj=%s id=%u name=%s blob=%u step=get_len errno=%d len=%u\n",
            phase, obj_name, obj_id, safe_name, (uint32_t)blob_value,
            errno, blob.length);
        return;
    }

    length = blob.length;
    data = calloc(1, length);
    if (data == 0) {
        text_buffer_appendf(report,
            "blob_error phase=%s obj=%s id=%u name=%s blob=%u step=alloc errno=%d len=%u\n",
            phase, obj_name, obj_id, safe_name, (uint32_t)blob_value,
            ENOMEM, length);
        return;
    }
    blob.data = (uint64_t)(uintptr_t)data;
    if (ioctl(fd, DRM_IOCTL_MODE_GETPROPBLOB, &blob) != 0) {
        text_buffer_appendf(report,
            "blob_error phase=%s obj=%s id=%u name=%s blob=%u step=read errno=%d len=%u\n",
            phase, obj_name, obj_id, safe_name, (uint32_t)blob_value,
            errno, length);
        free(data);
        return;
    }

    emitted = length;
    if (emitted > max_bytes) {
        emitted = max_bytes;
    }
    if (chunk_bytes == 0 || chunk_bytes > 48) {
        chunk_bytes = EXPOSE_DRM_PANEL_REPORT_BLOB_CHUNK_BYTES;
    }
    text_buffer_appendf(report,
        "blob phase=%s obj=%s id=%u name=%s blob=%u len=%u emitted=%u max=%u\n",
        phase, obj_name, obj_id, safe_name, (uint32_t)blob_value, length,
        emitted, max_bytes);
    kmsgf("event=payload_drm_blob_report phase=%s obj=%s id=%u name=%s blob=%u len=%u emitted=%u",
        phase, obj_name, obj_id, safe_name, (uint32_t)blob_value, length,
        emitted);
    payload_acm_markerf("event=payload_drm_blob_report obj=%s id=%u name=%s blob=%u len=%u emitted=%u",
        obj_name, obj_id, safe_name, (uint32_t)blob_value, length, emitted);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    if (g_drm_pmsg_property_markers_enabled) {
        pmsg_markerf("event=payload_drm_blob_report obj=%s name=%s blob=%u len=%u emitted=%u",
            obj_name, safe_name, (uint32_t)blob_value, length, emitted);
    }
#endif

    offset = 0;
    chunk = 0;
    while (offset < emitted) {
        uint32_t take = emitted - offset;
        char hex[97];

        if (take > chunk_bytes) {
            take = chunk_bytes;
        }
        bytes_to_hex(data + offset, take, hex, sizeof(hex));
        text_buffer_appendf(report,
            "blob_chunk phase=%s obj=%s id=%u name=%s blob=%u idx=%u off=%u data=%s\n",
            phase, obj_name, obj_id, safe_name, (uint32_t)blob_value,
            chunk, offset, hex);
        kmsgf("event=payload_drm_blob_report_chunk phase=%s obj=%s id=%u name=%s blob=%u idx=%u off=%u data=%s",
            phase, obj_name, obj_id, safe_name, (uint32_t)blob_value,
            chunk, offset, hex);
        payload_acm_markerf("event=payload_drm_blob_report_chunk obj=%s id=%u name=%s idx=%u off=%u data=%s",
            obj_name, obj_id, safe_name, chunk, offset, hex);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        if (g_drm_pmsg_property_markers_enabled) {
            pmsg_markerf("event=payload_drm_blob_report_chunk obj=%s name=%s idx=%u off=%u data=%s",
                obj_name, safe_name, chunk, offset, hex);
        }
#endif
        offset += take;
        chunk++;
    }
    if (emitted < length) {
        text_buffer_appendf(report,
            "blob_truncated phase=%s obj=%s id=%u name=%s blob=%u len=%u emitted=%u\n",
            phase, obj_name, obj_id, safe_name, (uint32_t)blob_value,
            length, emitted);
    }

    free(data);
}

static void drm_append_object_property_report(int fd,
        struct text_buffer *report, const char *phase, uint32_t obj_id,
        uint32_t obj_type, uint32_t max_props) {
    struct drm_mode_obj_get_properties obj_props;
    uint32_t *props = 0;
    uint64_t *values = 0;
    uint32_t i;
    int saved_errno;
    const char *obj_name = drm_object_type_name(obj_type);

    memset(&obj_props, 0, sizeof(obj_props));
    obj_props.obj_id = obj_id;
    obj_props.obj_type = obj_type;
    if (ioctl(fd, DRM_IOCTL_MODE_OBJ_GETPROPERTIES, &obj_props) != 0) {
        saved_errno = errno;
        text_buffer_appendf(report,
            "object_error phase=%s obj=%s id=%u step=count errno=%d\n",
            phase, obj_name, obj_id, saved_errno);
        return;
    }

    props = calloc(obj_props.count_props ? obj_props.count_props : 1,
        sizeof(*props));
    values = calloc(obj_props.count_props ? obj_props.count_props : 1,
        sizeof(*values));
    if (props == 0 || values == 0) {
        text_buffer_appendf(report,
            "object_error phase=%s obj=%s id=%u step=alloc errno=%d count=%u\n",
            phase, obj_name, obj_id, ENOMEM, obj_props.count_props);
        free(props);
        free(values);
        return;
    }

    obj_props.props_ptr = (uint64_t)(uintptr_t)props;
    obj_props.prop_values_ptr = (uint64_t)(uintptr_t)values;
    if (ioctl(fd, DRM_IOCTL_MODE_OBJ_GETPROPERTIES, &obj_props) != 0) {
        saved_errno = errno;
        text_buffer_appendf(report,
            "object_error phase=%s obj=%s id=%u step=get errno=%d\n",
            phase, obj_name, obj_id, saved_errno);
        free(props);
        free(values);
        return;
    }

    text_buffer_appendf(report,
        "object phase=%s obj=%s id=%u count=%u max_props=%u\n",
        phase, obj_name, obj_id, obj_props.count_props, max_props);
    for (i = 0; i < obj_props.count_props && i < max_props; i++) {
        struct drm_mode_get_property prop;
        char safe_name[DRM_PROP_NAME_LEN];
        int target_match;
        int panel_blob;

        memset(&prop, 0, sizeof(prop));
        prop.prop_id = props[i];
        if (ioctl(fd, DRM_IOCTL_MODE_GETPROPERTY, &prop) != 0) {
            text_buffer_appendf(report,
                "prop_error phase=%s obj=%s obj_id=%u prop=%u index=%u errno=%d\n",
                phase, obj_name, obj_id, props[i], i, errno);
            continue;
        }
        prop.name[sizeof(prop.name) - 1] = '\0';
        snprintf(safe_name, sizeof(safe_name), "%s", prop.name);
        sanitize_token(safe_name);
        target_match = drm_is_target_scan_property(obj_type, prop.name);
        panel_blob = (prop.flags & DRM_MODE_PROP_BLOB) != 0 &&
            drm_is_panel_feature_blob_property(prop.name);
        text_buffer_appendf(report,
            "prop phase=%s obj=%s obj_id=%u prop=%u index=%u name=%s flags=0x%x value=%llu values=%u enums=%u target=%d panel_blob=%d\n",
            phase, obj_name, obj_id, props[i], i, safe_name, prop.flags,
            (unsigned long long)values[i], prop.count_values,
            prop.count_enum_blobs, target_match, panel_blob);
        if (target_match) {
            kmsgf("event=payload_drm_prop_report phase=%s obj=%s id=%u prop=%u index=%u name=%s value=%llu flags=0x%x panel_blob=%d",
                phase, obj_name, obj_id, props[i], i, safe_name,
                (unsigned long long)values[i], prop.flags, panel_blob);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            if (g_drm_pmsg_property_markers_enabled) {
                pmsg_markerf("event=payload_drm_prop_report obj=%s name=%s value=%llu flags=0x%x blob=%d",
                    obj_name, safe_name, (unsigned long long)values[i],
                    prop.flags, panel_blob);
            }
#endif
        }
        if (target_match || panel_blob) {
            drm_append_property_metadata_report(fd, report, phase, obj_id,
                obj_type, props[i], values[i], &prop);
        }
        if (panel_blob) {
            drm_append_blob_hex_report(fd, report, phase, obj_id, obj_type,
                prop.name, values[i], EXPOSE_DRM_PANEL_REPORT_BLOB_MAX_BYTES,
                EXPOSE_DRM_PANEL_REPORT_BLOB_CHUNK_BYTES);
        }
    }
    if (i < obj_props.count_props) {
        text_buffer_appendf(report,
            "object_truncated phase=%s obj=%s id=%u count=%u emitted=%u\n",
            phase, obj_name, obj_id, obj_props.count_props, i);
    }

    free(props);
    free(values);
}

static int drm_clone_current_blob_property(int fd, const char *phase,
        uint32_t obj_id, uint32_t obj_type, const char *prop_name,
        uint32_t *prop_id_out, uint32_t *source_blob_out,
        uint32_t *clone_blob_out, uint32_t *length_out) {
    struct expose_drm_mode_get_blob blob;
    struct drm_mode_create_blob create_blob;
    unsigned char *data = 0;
    uint64_t value = 0;
    uint32_t prop_id = 0;
    uint32_t length;
    int saved_errno;
    const char *obj_name = drm_object_type_name(obj_type);

    *prop_id_out = 0;
    *source_blob_out = 0;
    *clone_blob_out = 0;
    *length_out = 0;

    if (drm_find_property(fd, obj_id, obj_type, prop_name, &prop_id,
                &value) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_clone_blob_prop_failed phase=%s obj=%s id=%u name=%s errno=%d",
            phase, obj_name, obj_id, prop_name, saved_errno);
        payload_acm_markerf("event=payload_drm_clone_blob_prop_failed phase=%s obj=%s id=%u name=%s errno=%d",
            phase, obj_name, obj_id, prop_name, saved_errno);
        errno = saved_errno;
        return -1;
    }
    if (value == 0 || value > UINT32_MAX) {
        kmsgf("event=payload_drm_clone_blob_missing phase=%s obj=%s id=%u name=%s prop=%u value=%llu",
            phase, obj_name, obj_id, prop_name, prop_id,
            (unsigned long long)value);
        payload_acm_markerf("event=payload_drm_clone_blob_missing phase=%s obj=%s id=%u name=%s prop=%u value=%llu",
            phase, obj_name, obj_id, prop_name, prop_id,
            (unsigned long long)value);
        errno = ENODATA;
        return -1;
    }

    memset(&blob, 0, sizeof(blob));
    blob.blob_id = (uint32_t)value;
    if (ioctl(fd, DRM_IOCTL_MODE_GETPROPBLOB, &blob) != 0 ||
            blob.length == 0 || blob.length > 65536) {
        saved_errno = errno;
        kmsgf("event=payload_drm_clone_blob_get_failed phase=%s obj=%s id=%u name=%s prop=%u blob=%u errno=%d len=%u",
            phase, obj_name, obj_id, prop_name, prop_id, (uint32_t)value,
            saved_errno, blob.length);
        payload_acm_markerf("event=payload_drm_clone_blob_get_failed phase=%s obj=%s id=%u name=%s prop=%u blob=%u errno=%d len=%u",
            phase, obj_name, obj_id, prop_name, prop_id, (uint32_t)value,
            saved_errno, blob.length);
        errno = saved_errno;
        return -1;
    }

    length = blob.length;
    data = calloc(1, length);
    if (data == 0) {
        errno = ENOMEM;
        return -1;
    }
    blob.data = (uint64_t)(uintptr_t)data;
    if (ioctl(fd, DRM_IOCTL_MODE_GETPROPBLOB, &blob) != 0) {
        saved_errno = errno;
        free(data);
        kmsgf("event=payload_drm_clone_blob_read_failed phase=%s obj=%s id=%u name=%s prop=%u blob=%u errno=%d len=%u",
            phase, obj_name, obj_id, prop_name, prop_id, (uint32_t)value,
            saved_errno, length);
        payload_acm_markerf("event=payload_drm_clone_blob_read_failed phase=%s obj=%s id=%u name=%s prop=%u blob=%u errno=%d len=%u",
            phase, obj_name, obj_id, prop_name, prop_id, (uint32_t)value,
            saved_errno, length);
        errno = saved_errno;
        return -1;
    }

    memset(&create_blob, 0, sizeof(create_blob));
    create_blob.data = (uint64_t)(uintptr_t)data;
    create_blob.length = length;
    if (ioctl(fd, DRM_IOCTL_MODE_CREATEPROPBLOB, &create_blob) != 0) {
        saved_errno = errno;
        free(data);
        kmsgf("event=payload_drm_clone_blob_create_failed phase=%s obj=%s id=%u name=%s prop=%u source=%u errno=%d len=%u",
            phase, obj_name, obj_id, prop_name, prop_id, (uint32_t)value,
            saved_errno, length);
        payload_acm_markerf("event=payload_drm_clone_blob_create_failed phase=%s obj=%s id=%u name=%s prop=%u source=%u errno=%d len=%u",
            phase, obj_name, obj_id, prop_name, prop_id, (uint32_t)value,
            saved_errno, length);
        errno = saved_errno;
        return -1;
    }
    free(data);

    *prop_id_out = prop_id;
    *source_blob_out = (uint32_t)value;
    *clone_blob_out = create_blob.blob_id;
    *length_out = length;
    kmsgf("event=payload_drm_clone_blob phase=%s obj=%s id=%u name=%s prop=%u source=%u clone=%u len=%u",
        phase, obj_name, obj_id, prop_name, prop_id, (uint32_t)value,
        create_blob.blob_id, length);
    payload_acm_markerf("event=payload_drm_clone_blob phase=%s obj=%s id=%u name=%s prop=%u source=%u clone=%u len=%u",
        phase, obj_name, obj_id, prop_name, prop_id, (uint32_t)value,
        create_blob.blob_id, length);
    payload_hid_markerf("clone_blob %s prop=%u src=%u clone=%u len=%u",
        prop_name, prop_id, (uint32_t)value, create_blob.blob_id, length);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_clone_blob phase=%s obj=%s id=%u name=%s prop=%u source=%u clone=%u len=%u",
        phase, obj_name, obj_id, prop_name, prop_id, (uint32_t)value,
        create_blob.blob_id, length);
#endif
    return 0;
}

static void drm_log_object_properties(int fd, const char *phase,
        uint32_t obj_id, uint32_t obj_type, uint32_t max_props) {
    struct drm_mode_obj_get_properties obj_props;
    uint32_t *props = 0;
    uint64_t *values = 0;
    uint32_t i;
    int saved_errno;
    const char *obj_name = drm_object_type_name(obj_type);

    memset(&obj_props, 0, sizeof(obj_props));
    obj_props.obj_id = obj_id;
    obj_props.obj_type = obj_type;
    if (ioctl(fd, DRM_IOCTL_MODE_OBJ_GETPROPERTIES, &obj_props) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_props_failed phase=%s obj=%s id=%u errno=%d",
            phase, obj_name, obj_id, saved_errno);
        payload_acm_markerf("event=payload_drm_props_failed phase=%s obj=%s id=%u errno=%d",
            phase, obj_name, obj_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_props_failed phase=%s obj=%s id=%u errno=%d",
            phase, obj_name, obj_id, saved_errno);
#endif
        return;
    }

    props = calloc(obj_props.count_props ? obj_props.count_props : 1, sizeof(*props));
    values = calloc(obj_props.count_props ? obj_props.count_props : 1, sizeof(*values));
    if (props == 0 || values == 0) {
        free(props);
        free(values);
        kmsgf("event=payload_drm_props_failed phase=%s obj=%s id=%u errno=%d",
            phase, obj_name, obj_id, ENOMEM);
        return;
    }

    obj_props.props_ptr = (uint64_t)(uintptr_t)props;
    obj_props.prop_values_ptr = (uint64_t)(uintptr_t)values;
    if (ioctl(fd, DRM_IOCTL_MODE_OBJ_GETPROPERTIES, &obj_props) != 0) {
        saved_errno = errno;
        free(props);
        free(values);
        kmsgf("event=payload_drm_props_failed phase=%s obj=%s id=%u errno=%d",
            phase, obj_name, obj_id, saved_errno);
        return;
    }

    kmsgf("event=payload_drm_props phase=%s obj=%s id=%u count=%u",
        phase, obj_name, obj_id, obj_props.count_props);
    payload_acm_markerf("event=payload_drm_props phase=%s obj=%s id=%u count=%u",
        phase, obj_name, obj_id, obj_props.count_props);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    if (g_drm_pmsg_property_markers_enabled) {
        pmsg_markerf("event=payload_drm_props phase=%s obj=%s id=%u count=%u",
            phase, obj_name, obj_id, obj_props.count_props);
    }
#endif

    for (i = 0; i < obj_props.count_props && i < max_props; i++) {
        struct drm_mode_get_property prop;

        memset(&prop, 0, sizeof(prop));
        prop.prop_id = props[i];
        if (ioctl(fd, DRM_IOCTL_MODE_GETPROPERTY, &prop) != 0) {
            continue;
        }
        prop.name[sizeof(prop.name) - 1] = '\0';
        kmsgf("event=payload_drm_prop phase=%s obj=%s obj_id=%u prop=%u name=%s flags=0x%x value=%llu values=%u enums=%u",
            phase, obj_name, obj_id, props[i], prop.name, prop.flags,
            (unsigned long long)values[i], prop.count_values, prop.count_enum_blobs);
        if (drm_is_private_kickoff_property(obj_type, prop.name)) {
            drm_log_property_metadata(fd, phase, obj_id, obj_type, props[i],
                values[i], &prop);
        }
        if ((prop.flags & DRM_MODE_PROP_BLOB) != 0 &&
                drm_is_panel_feature_blob_property(prop.name)) {
            drm_log_blob_hex(fd, phase, obj_id, obj_type, prop.name,
                values[i], 512, 24);
        }
        if (drm_is_atomic_smoke_property(obj_type, prop.name) ||
                strcmp(prop.name, "frame_trigger_mode") == 0 ||
                strcmp(prop.name, "dsc_mode") == 0 ||
                strcmp(prop.name, "topology_control") == 0 ||
                strcmp(prop.name, "panel_mode") == 0 ||
                strcmp(prop.name, "DPMS") == 0 ||
                strcmp(prop.name, "brightness") == 0 ||
                strcmp(prop.name, "bl_scale") == 0 ||
                strcmp(prop.name, "sv_bl_scale") == 0 ||
                strcmp(prop.name, "LP") == 0) {
            payload_acm_markerf("event=payload_drm_prop phase=%s obj=%s id=%u prop=%u name=%s value=%llu flags=0x%x",
                phase, obj_name, obj_id, props[i], prop.name,
                (unsigned long long)values[i], prop.flags);
        }
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        if (g_drm_pmsg_property_markers_enabled &&
                drm_is_target_scan_property(obj_type, prop.name)) {
            pmsg_markerf("event=payload_drm_prop obj=%s id=%u prop=%u name=%s value=%llu flags=0x%x",
                obj_name, obj_id, props[i], prop.name,
                (unsigned long long)values[i], prop.flags);
        }
#endif
    }

    free(props);
    free(values);
}

static void drm_format_name(uint32_t format, char out[5]) {
    out[0] = (char)(format & 0xff);
    out[1] = (char)((format >> 8) & 0xff);
    out[2] = (char)((format >> 16) & 0xff);
    out[3] = (char)((format >> 24) & 0xff);
    out[4] = '\0';
    if ((unsigned char)out[0] < 0x20 || (unsigned char)out[0] >= 0x7f) {
        out[0] = '.';
    }
    if ((unsigned char)out[1] < 0x20 || (unsigned char)out[1] >= 0x7f) {
        out[1] = '.';
    }
    if ((unsigned char)out[2] < 0x20 || (unsigned char)out[2] >= 0x7f) {
        out[2] = '.';
    }
    if ((unsigned char)out[3] < 0x20 || (unsigned char)out[3] >= 0x7f) {
        out[3] = '.';
    }
}

static void read_child_value(const char *dir_path, const char *name,
        char *buffer, size_t buffer_size) {
    char path[256];

    if (snprintf(path, sizeof(path), "%s/%s", dir_path, name) >= (int)sizeof(path) ||
            read_trimmed_file(path, buffer, buffer_size) != 0) {
        snprintf(buffer, buffer_size, "-");
        return;
    }
    sanitize_token(buffer);
}

static void display_log_backlights(int allow_unblank) {
    DIR *dir;
    struct dirent *entry;
    uint32_t count = 0;
    int open_errno = 0;

    dir = opendir("/sys/class/backlight");
    if (dir == 0) {
        open_errno = errno;
        kmsgf("event=payload_display_backlight entries=0 errno=%d", open_errno);
        payload_acm_markerf("event=payload_display_backlight entries=0 errno=%d",
            open_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_display_backlight entries=0 errno=%d", open_errno);
#endif
        return;
    }

    while ((entry = readdir(dir)) != 0 && count < 4) {
        char name[80];
        char base[256];
        char brightness[64];
        char actual[64];
        char max_brightness[64];
        char bl_power[64];
        char after_brightness[64];
        char after_actual[64];
        char after_power[64];
        char write_value[80];
        char write_path[280];
        char *end = 0;
        unsigned long max_value;
        int set_attempted = 0;
        int set_errno = 0;

        if (strcmp(entry->d_name, ".") == 0 || strcmp(entry->d_name, "..") == 0) {
            continue;
        }
        strncpy(name, entry->d_name, sizeof(name) - 1);
        name[sizeof(name) - 1] = '\0';
        sanitize_token(name);
        if (snprintf(base, sizeof(base), "/sys/class/backlight/%s", entry->d_name) >=
                (int)sizeof(base)) {
            continue;
        }

        read_child_value(base, "brightness", brightness, sizeof(brightness));
        read_child_value(base, "actual_brightness", actual, sizeof(actual));
        read_child_value(base, "max_brightness", max_brightness, sizeof(max_brightness));
        read_child_value(base, "bl_power", bl_power, sizeof(bl_power));
        snprintf(after_brightness, sizeof(after_brightness), "%s", brightness);
        snprintf(after_actual, sizeof(after_actual), "%s", actual);
        snprintf(after_power, sizeof(after_power), "%s", bl_power);

        errno = 0;
        max_value = strtoul(max_brightness, &end, 10);
        if (allow_unblank && errno == 0 && end != max_brightness && max_value > 0) {
            set_attempted = 1;
            if (snprintf(write_path, sizeof(write_path), "%s/bl_power", base) <
                    (int)sizeof(write_path) &&
                    write_sysfs_value(write_path, "0\n") != 0) {
                set_errno = errno;
            }
            if (snprintf(write_path, sizeof(write_path), "%s/brightness", base) <
                    (int)sizeof(write_path)) {
                snprintf(write_value, sizeof(write_value), "%lu\n", max_value);
                if (write_sysfs_value(write_path, write_value) != 0 && set_errno == 0) {
                    set_errno = errno;
                }
            }
            read_child_value(base, "brightness", after_brightness, sizeof(after_brightness));
            read_child_value(base, "actual_brightness", after_actual, sizeof(after_actual));
            read_child_value(base, "bl_power", after_power, sizeof(after_power));
        }

        kmsgf("event=payload_display_backlight name=%s brightness=%s actual=%s max=%s bl_power=%s set=%d set_errno=%d after_brightness=%s after_actual=%s after_power=%s",
            name, brightness, actual, max_brightness, bl_power, set_attempted,
            set_errno, after_brightness, after_actual, after_power);
        payload_acm_markerf("event=payload_display_backlight name=%s b=%s a=%s max=%s p=%s set=%d err=%d after=%s/%s/%s",
            name, brightness, actual, max_brightness, bl_power, set_attempted,
            set_errno, after_brightness, after_actual, after_power);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_display_backlight name=%s b=%s a=%s max=%s p=%s set=%d err=%d after=%s/%s/%s",
            name, brightness, actual, max_brightness, bl_power, set_attempted,
            set_errno, after_brightness, after_actual, after_power);
#endif
        count++;
    }
    (void)closedir(dir);

    if (count == 0) {
        kmsgf("event=payload_display_backlight entries=0 errno=0");
        payload_acm_markerf("event=payload_display_backlight entries=0 errno=0");
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_display_backlight entries=0 errno=0");
#endif
    }
}

static void display_log_drm_sysfs(void) {
    DIR *dir;
    struct dirent *entry;
    char line[192];
    size_t line_len = 0;
    uint32_t count = 0;
    int open_errno = 0;

    dir = opendir("/sys/class/drm");
    if (dir == 0) {
        open_errno = errno;
        kmsgf("event=payload_display_drm_sysfs entries=0 errno=%d", open_errno);
        payload_acm_markerf("event=payload_display_drm_sysfs entries=0 errno=%d",
            open_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_display_drm_sysfs entries=0 errno=%d", open_errno);
#endif
        return;
    }

    line[0] = '\0';
    while ((entry = readdir(dir)) != 0 && count < 8) {
        char name[80];
        char base[256];
        char status[32];
        char enabled[32];
        char dpms[32];
        char mode[64];
        char token[128];
        int written;

        if (strncmp(entry->d_name, "card0", 5) != 0) {
            continue;
        }
        strncpy(name, entry->d_name, sizeof(name) - 1);
        name[sizeof(name) - 1] = '\0';
        sanitize_token(name);
        if (snprintf(base, sizeof(base), "/sys/class/drm/%s", entry->d_name) >=
                (int)sizeof(base)) {
            continue;
        }
        read_child_value(base, "status", status, sizeof(status));
        read_child_value(base, "enabled", enabled, sizeof(enabled));
        read_child_value(base, "dpms", dpms, sizeof(dpms));
        read_child_value(base, "mode", mode, sizeof(mode));

        kmsgf("event=payload_display_drm_sysfs name=%s status=%s enabled=%s dpms=%s mode=%s",
            name, status, enabled, dpms, mode);

        written = snprintf(token, sizeof(token), "%s:%s/%s/%s/%s",
            name, status, enabled, dpms, mode);
        if (written > 0) {
            if (line_len != 0 && line_len + 1 < sizeof(line)) {
                line[line_len++] = ',';
                line[line_len] = '\0';
            }
            if (line_len + (size_t)written < sizeof(line)) {
                memcpy(line + line_len, token, (size_t)written + 1);
                line_len += (size_t)written;
            }
        }
        count++;
    }
    (void)closedir(dir);

#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_display_drm_sysfs entries=%u data=%s",
        count, line_len == 0 ? "-" : line);
#endif
    payload_acm_markerf("event=payload_display_drm_sysfs entries=%u data=%s",
        count, line_len == 0 ? "-" : line);
}

static void display_log_backlight_minimal(const char *phase, int allow_unblank) {
    DIR *dir;
    struct dirent *entry;
    char name[80] = "-";
    char base[256];
    char brightness[64];
    char actual[64];
    char max_brightness[64];
    char bl_power[64];
    char after_brightness[64];
    char after_actual[64];
    char after_power[64];
    char write_value[80];
    char write_path[280];
    char *end = 0;
    unsigned long max_value;
    int found = 0;
    int set_attempted = 0;
    int set_errno = 0;
    int open_errno = 0;

    dir = opendir("/sys/class/backlight");
    if (dir == 0) {
        open_errno = errno;
        kmsgf("event=payload_display_backlight_min phase=%s entries=0 errno=%d",
            phase, open_errno);
        payload_acm_markerf("event=payload_display_backlight_min phase=%s entries=0 errno=%d",
            phase, open_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_display_backlight_min phase=%s entries=0 errno=%d",
            phase, open_errno);
#endif
        return;
    }

    while ((entry = readdir(dir)) != 0) {
        if (strcmp(entry->d_name, ".") == 0 || strcmp(entry->d_name, "..") == 0) {
            continue;
        }
        if (snprintf(base, sizeof(base), "/sys/class/backlight/%s",
                    entry->d_name) >= (int)sizeof(base)) {
            continue;
        }
        strncpy(name, entry->d_name, sizeof(name) - 1);
        name[sizeof(name) - 1] = '\0';
        sanitize_token(name);
        found = 1;
        break;
    }
    (void)closedir(dir);

    if (!found) {
        kmsgf("event=payload_display_backlight_min phase=%s entries=0 errno=0",
            phase);
        payload_acm_markerf("event=payload_display_backlight_min phase=%s entries=0 errno=0",
            phase);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_display_backlight_min phase=%s entries=0 errno=0",
            phase);
#endif
        return;
    }

    read_child_value(base, "brightness", brightness, sizeof(brightness));
    read_child_value(base, "actual_brightness", actual, sizeof(actual));
    read_child_value(base, "max_brightness", max_brightness,
        sizeof(max_brightness));
    read_child_value(base, "bl_power", bl_power, sizeof(bl_power));
    snprintf(after_brightness, sizeof(after_brightness), "%s", brightness);
    snprintf(after_actual, sizeof(after_actual), "%s", actual);
    snprintf(after_power, sizeof(after_power), "%s", bl_power);

    errno = 0;
    max_value = strtoul(max_brightness, &end, 10);
    if (allow_unblank && errno == 0 && end != max_brightness && max_value > 0) {
        set_attempted = 1;
        if (snprintf(write_path, sizeof(write_path), "%s/bl_power", base) <
                (int)sizeof(write_path) &&
                write_sysfs_value(write_path, "0\n") != 0) {
            set_errno = errno;
        }
        if (snprintf(write_path, sizeof(write_path), "%s/brightness", base) <
                (int)sizeof(write_path)) {
            snprintf(write_value, sizeof(write_value), "%lu\n", max_value);
            if (write_sysfs_value(write_path, write_value) != 0 && set_errno == 0) {
                set_errno = errno;
            }
        }
        read_child_value(base, "brightness", after_brightness,
            sizeof(after_brightness));
        read_child_value(base, "actual_brightness", after_actual,
            sizeof(after_actual));
        read_child_value(base, "bl_power", after_power, sizeof(after_power));
    }

    kmsgf("event=payload_display_backlight_min phase=%s name=%s b=%s a=%s max=%s p=%s set=%d err=%d after=%s/%s/%s",
        phase, name, brightness, actual, max_brightness, bl_power,
        set_attempted, set_errno, after_brightness, after_actual, after_power);
    payload_acm_markerf("event=payload_display_backlight_min phase=%s name=%s b=%s a=%s max=%s p=%s set=%d err=%d after=%s/%s/%s",
        phase, name, brightness, actual, max_brightness, bl_power,
        set_attempted, set_errno, after_brightness, after_actual, after_power);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_display_backlight_min phase=%s name=%s b=%s a=%s max=%s p=%s set=%d err=%d after=%s/%s/%s",
        phase, name, brightness, actual, max_brightness, bl_power,
        set_attempted, set_errno, after_brightness, after_actual, after_power);
#endif
}

static void display_log_dsi_minimal(const char *phase) {
    const char *base = "/sys/class/drm/card0-DSI-1";
    char status[32];
    char enabled[32];
    char dpms[32];
    char mode[64];

    read_child_value(base, "status", status, sizeof(status));
    read_child_value(base, "enabled", enabled, sizeof(enabled));
    read_child_value(base, "dpms", dpms, sizeof(dpms));
    read_child_value(base, "mode", mode, sizeof(mode));

    kmsgf("event=payload_display_dsi_min phase=%s status=%s enabled=%s dpms=%s mode=%s",
        phase, status, enabled, dpms, mode);
    payload_acm_markerf("event=payload_display_dsi_min phase=%s status=%s enabled=%s dpms=%s mode=%s",
        phase, status, enabled, dpms, mode);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_display_dsi_min phase=%s status=%s enabled=%s dpms=%s mode=%s",
        phase, status, enabled, dpms, mode);
#endif
}

// @ref LLP 0120#d3-display-up-per-lane - Silver 102 held a valid framebuffer while actual_brightness stayed zero; send DCS brightness while that fd is still alive.
static void display_send_foreground_dcs_brightness(int line_number,
        const char *phase, int raw_payload) {
    char label_packet[] = "foreground_dcs_brightness_3fff";
    char label_raw[] = "foreground_raw_dcs_brightness_3fff";
    char path[] = "/sys/kernel/debug/dri/0/DSI-1/tx_cmd";
    char hex_packet[] = "39010000140003513fff";
    char hex_raw[] = "513fff";
    char *argv[3] = {
        raw_payload ? label_raw : label_packet,
        path,
        raw_payload ? hex_raw : hex_packet
    };
    int enable_ret;
    int enable_errno = 0;

    enable_ret = write_sysfs_value(
        "/sys/kernel/debug/qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe/dsi-ctrl-0/enable_cmd_dma_stats",
        "Y\n");
    if (enable_ret != 0) {
        enable_errno = errno;
    }

    kmsgf("event=payload_display_dcs_foreground_begin phase=%s raw=%d enable_cmd_dma_ret=%d errno=%d hex=%s",
        phase, raw_payload, enable_ret, enable_ret == 0 ? 0 : enable_errno,
        argv[2]);
    payload_acm_markerf("event=payload_display_dcs_foreground_begin phase=%s raw=%d enable_ret=%d errno=%d hex=%s",
        phase, raw_payload, enable_ret, enable_ret == 0 ? 0 : enable_errno,
        argv[2]);
    payload_hid_markerf("fg_dcs_begin phase=%s enable=%d/%d", phase,
        enable_ret, enable_ret == 0 ? 0 : enable_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_display_dcs_foreground_begin phase=%s raw=%d enable_ret=%d errno=%d hex=%s",
        phase, raw_payload, enable_ret, enable_ret == 0 ? 0 : enable_errno,
        argv[2]);
#endif

    (void)cmd_write_file_hexline(line_number, argv, 1);

    (void)read_file_chunks_timeout_optional_emit(line_number,
        "fg_dcs_tx_status",
        "/sys/kernel/debug/dri/0/DSI-1/tx_cmd",
        160, 80, 500,
        "/tmp/expose-control/fg-dcs-tx-status.txt");
    (void)read_file_chunks_timeout_optional_emit(line_number,
        "fg_dcs_num_bl_frames",
        "/sys/kernel/debug/dri/0/DSI-1/num_bl_frames",
        80, 40, 500,
        "/tmp/expose-control/fg-dcs-num-bl-frames.txt");
    (void)read_file_chunks_timeout_optional_emit(line_number,
        "fg_dcs_cmd_dma",
        "/sys/kernel/debug/qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe/dsi-ctrl-0/cmd_dma_stats",
        192, 80, 500,
        "/tmp/expose-control/fg-dcs-cmd-dma-stats.txt");
    (void)read_file_chunks_timeout_optional_emit(line_number,
        "fg_dcs_rm_state",
        "/sys/kernel/debug/qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe/dsi-ctrl-0/state_info",
        192, 80, 500,
        "/tmp/expose-control/fg-dcs-rm-state.txt");

    display_log_dsi_minimal(phase);
    display_log_backlight_minimal(phase, 0);

    kmsgf("event=payload_display_dcs_foreground_done phase=%s", phase);
    payload_acm_markerf("event=payload_display_dcs_foreground_done phase=%s",
        phase);
    payload_hid_markerf("fg_dcs_done phase=%s", phase);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_display_dcs_foreground_done phase=%s", phase);
#endif
}

// @ref LLP 0120#d3-display-up-per-lane - Clear 128 proved RC-level refresh runs after the foreground fd closes; send the stock refresh command while that fd is still live.
static void display_send_foreground_refresh120(int line_number,
        const char *phase) {
    char label[] = "foreground_refresh120";
    char path[] = "/sys/kernel/debug/dri/0/DSI-1/tx_cmd";
    char hex[] = "15010040000002fe00150100000000023701";
    char *argv[3] = {
        label,
        path,
        hex
    };
    int enable_ret;
    int enable_errno = 0;

    enable_ret = write_sysfs_value(
        "/sys/kernel/debug/qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe/dsi-ctrl-0/enable_cmd_dma_stats",
        "Y\n");
    if (enable_ret != 0) {
        enable_errno = errno;
    }

    kmsgf("event=payload_display_refresh120_foreground_begin phase=%s enable_cmd_dma_ret=%d errno=%d hex=%s",
        phase, enable_ret, enable_ret == 0 ? 0 : enable_errno, hex);
    payload_acm_markerf("event=payload_display_refresh120_foreground_begin phase=%s enable_ret=%d errno=%d hex=%s",
        phase, enable_ret, enable_ret == 0 ? 0 : enable_errno, hex);
    payload_hid_markerf("fg_refresh120_begin phase=%s enable=%d/%d",
        phase, enable_ret, enable_ret == 0 ? 0 : enable_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_display_refresh120_foreground_begin phase=%s enable_ret=%d errno=%d hex=%s",
        phase, enable_ret, enable_ret == 0 ? 0 : enable_errno, hex);
#endif

    (void)cmd_write_file_hexline(line_number, argv, 1);

    (void)read_file_chunks_timeout_optional_emit(line_number,
        "fg_refresh120_tx_status",
        "/sys/kernel/debug/dri/0/DSI-1/tx_cmd",
        160, 80, 500,
        "/tmp/expose-control/fg-refresh120-tx-status.txt");
    (void)read_file_chunks_timeout_optional_emit(line_number,
        "fg_refresh120_num_bl_frames",
        "/sys/kernel/debug/dri/0/DSI-1/num_bl_frames",
        80, 40, 500,
        "/tmp/expose-control/fg-refresh120-num-bl-frames.txt");
    (void)read_file_chunks_timeout_optional_emit(line_number,
        "fg_refresh120_cmd_dma",
        "/sys/kernel/debug/qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe/dsi-ctrl-0/cmd_dma_stats",
        192, 80, 500,
        "/tmp/expose-control/fg-refresh120-cmd-dma-stats.txt");
    (void)read_file_chunks_timeout_optional_emit(line_number,
        "fg_refresh120_rm_state",
        "/sys/kernel/debug/qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe/dsi-ctrl-0/state_info",
        192, 80, 500,
        "/tmp/expose-control/fg-refresh120-rm-state.txt");
    (void)read_file_chunks_timeout_optional_emit(line_number,
        "fg_refresh120_c0_vsync",
        "/sys/class/drm/card0-sde-crtc-0/vsync_event",
        128, 64, 500,
        "/tmp/expose-control/fg-refresh120-c0-vsync.txt");
    (void)read_file_chunks_timeout_optional_emit(line_number,
        "fg_refresh120_c0_retire",
        "/sys/class/drm/card0-sde-crtc-0/retire_frame_event",
        128, 64, 500,
        "/tmp/expose-control/fg-refresh120-c0-retire.txt");
    (void)read_file_chunks_timeout_optional_emit(line_number,
        "fg_refresh120_c0_fps",
        "/sys/class/drm/card0-sde-crtc-0/measured_fps",
        128, 64, 500,
        "/tmp/expose-control/fg-refresh120-c0-fps.txt");

    display_log_dsi_minimal(phase);
    display_log_backlight_minimal(phase, 0);

    kmsgf("event=payload_display_refresh120_foreground_done phase=%s", phase);
    payload_acm_markerf("event=payload_display_refresh120_foreground_done phase=%s",
        phase);
    payload_hid_markerf("fg_refresh120_done phase=%s", phase);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_display_refresh120_foreground_done phase=%s",
        phase);
#endif
}

struct rm69260_vidon_packet {
    const char *label;
    const char *hex;
};

// @ref LLP 0120#d3-display-up-per-lane - Clear 131 proved the 120 Hz foreground commit reaches DSI/vblank paths; replay the DT vid-on sequence before the foreground fd closes.
static void display_send_foreground_vidon_sequence(int line_number,
        const char *phase) {
    static const struct rm69260_vidon_packet packets[] = {
        { "cmd_00", "15010000000002fea0" },
        { "cmd_01", "150100000000020676" },
        { "cmd_02", "150100000000027c1f" },
        { "cmd_03", "15010000000002fe42" },
        { "cmd_04", "150100000000027815" },
        { "cmd_05", "15010000000002fed4" },
        { "cmd_06", "150100000000024003" },
        { "cmd_07", "150100000000024200" },
        { "cmd_08", "15010000000002fef7" },
        { "cmd_09", "150100000000028006" },
        { "cmd_10", "150100000000028300" },
        { "cmd_11", "15010000000002fea1" },
        { "cmd_12", "150100000000027472" },
        { "cmd_13", "15010000000002c383" },
        { "cmd_14", "15010000000002c4ff" },
        { "cmd_15", "15010000000002c53f" },
        { "cmd_16", "15010000000002fe67" },
        { "cmd_17", "15010000000002d000" },
        { "cmd_18", "15010000000002fea4" },
        { "cmd_19", "150100000000020100" },
        { "cmd_20", "15010000000002fe9c" },
        { "cmd_21", "150100000000021255" },
        { "cmd_22", "15010000000002bdbb" },
        { "cmd_23", "15010000000002bbbb" },
        { "cmd_24", "15010000000002bcbb" },
        { "cmd_25", "150100000000022300" },
        { "cmd_26", "15010000000002fe9a" },
        { "cmd_27", "1501000000000264e0" },
        { "cmd_28", "15010000000002bf0e" },
        { "cmd_29", "15010000000002c001" },
        { "cmd_30", "15010000000002c200" },
        { "cmd_31", "15010000000002c303" },
        { "cmd_32", "15010000000002fe9b" },
        { "cmd_33", "150100000000025227" },
        { "cmd_34", "150100000000021432" },
        { "cmd_35", "15010000000002fe46" },
        { "cmd_36", "150100000000026006" },
        { "cmd_37", "15010000000002fe40" },
        { "cmd_38", "150100000000023a0c" },
        { "cmd_39", "150100000000023b30" },
        { "cmd_40", "15010000000002fe00" },
        { "cmd_41", "150100000000023701" },
        { "cmd_42", "15010000000002fa01" },
        { "cmd_43", "15010000000002c103" },
        { "cmd_44", "15010000000002c203" },
        { "cmd_45", "150100000000023500" },
        { "sleep_out", "0501000069000111" },
        { "display_on", "050100000a000129" }
    };
    char path[] = "/sys/kernel/debug/dri/0/DSI-1/tx_cmd";
    int enable_ret;
    int enable_errno = 0;
    size_t i;
    int write_failures = 0;

    enable_ret = write_sysfs_value(
        "/sys/kernel/debug/qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe/dsi-ctrl-0/enable_cmd_dma_stats",
        "Y\n");
    if (enable_ret != 0) {
        enable_errno = errno;
    }

    kmsgf("event=payload_display_vidon_foreground_begin phase=%s enable_cmd_dma_ret=%d errno=%d packets=%zu",
        phase, enable_ret, enable_ret == 0 ? 0 : enable_errno,
        sizeof(packets) / sizeof(packets[0]));
    payload_acm_markerf("event=payload_display_vidon_foreground_begin phase=%s enable_ret=%d errno=%d packets=%zu",
        phase, enable_ret, enable_ret == 0 ? 0 : enable_errno,
        sizeof(packets) / sizeof(packets[0]));
    payload_hid_markerf("fg_vidon_begin phase=%s packets=%zu enable=%d/%d",
        phase, sizeof(packets) / sizeof(packets[0]), enable_ret,
        enable_ret == 0 ? 0 : enable_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_display_vidon_foreground_begin phase=%s enable_ret=%d errno=%d packets=%zu",
        phase, enable_ret, enable_ret == 0 ? 0 : enable_errno,
        sizeof(packets) / sizeof(packets[0]));
#endif

    for (i = 0; i < sizeof(packets) / sizeof(packets[0]); i++) {
        char label[64];
        char hex[64];
        char *argv[3];

        (void)snprintf(label, sizeof(label), "foreground_vidon_%02zu_%s",
            i, packets[i].label);
        (void)snprintf(hex, sizeof(hex), "%s", packets[i].hex);
        argv[0] = label;
        argv[1] = path;
        argv[2] = hex;
        if (cmd_write_file_hexline(line_number, argv, 1) != 0) {
            write_failures++;
        }
    }

    (void)read_file_chunks_timeout_optional_emit(line_number,
        "fg_vidon_tx_status",
        "/sys/kernel/debug/dri/0/DSI-1/tx_cmd",
        160, 80, 500,
        "/tmp/expose-control/fg-vidon-tx-status.txt");
    (void)read_file_chunks_timeout_optional_emit(line_number,
        "fg_vidon_num_bl_frames",
        "/sys/kernel/debug/dri/0/DSI-1/num_bl_frames",
        80, 40, 500,
        "/tmp/expose-control/fg-vidon-num-bl-frames.txt");
    (void)read_file_chunks_timeout_optional_emit(line_number,
        "fg_vidon_cmd_dma",
        "/sys/kernel/debug/qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe/dsi-ctrl-0/cmd_dma_stats",
        192, 80, 500,
        "/tmp/expose-control/fg-vidon-cmd-dma-stats.txt");
    (void)read_file_chunks_timeout_optional_emit(line_number,
        "fg_vidon_rm_state",
        "/sys/kernel/debug/qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe/dsi-ctrl-0/state_info",
        192, 80, 500,
        "/tmp/expose-control/fg-vidon-rm-state.txt");
    (void)read_file_chunks_timeout_optional_emit(line_number,
        "fg_vidon_c0_vsync",
        "/sys/class/drm/card0-sde-crtc-0/vsync_event",
        128, 64, 500,
        "/tmp/expose-control/fg-vidon-c0-vsync.txt");
    (void)read_file_chunks_timeout_optional_emit(line_number,
        "fg_vidon_c0_retire",
        "/sys/class/drm/card0-sde-crtc-0/retire_frame_event",
        128, 64, 500,
        "/tmp/expose-control/fg-vidon-c0-retire.txt");
    (void)read_file_chunks_timeout_optional_emit(line_number,
        "fg_vidon_c0_fps",
        "/sys/class/drm/card0-sde-crtc-0/measured_fps",
        128, 64, 500,
        "/tmp/expose-control/fg-vidon-c0-fps.txt");
    (void)read_file_chunks_timeout_optional_emit(line_number,
        "fg_vidon_cesta_status",
        "/sys/kernel/debug/sde_cesta_0/status",
        384, 96, 500,
        "/tmp/expose-control/fg-vidon-cesta-status.txt");

    display_log_dsi_minimal(phase);
    display_log_backlight_minimal(phase, 0);

    kmsgf("event=payload_display_vidon_foreground_done phase=%s write_failures=%d",
        phase, write_failures);
    payload_acm_markerf("event=payload_display_vidon_foreground_done phase=%s write_failures=%d",
        phase, write_failures);
    payload_hid_markerf("fg_vidon_done phase=%s fails=%d", phase,
        write_failures);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_display_vidon_foreground_done phase=%s write_failures=%d",
        phase, write_failures);
#endif
}

static void drm_log_in_formats_blob(int fd, uint32_t plane_id, uint64_t blob_value) {
    struct expose_drm_mode_get_blob blob;
    unsigned char *data = 0;
    uint32_t length;
    uint32_t i;
    struct expose_drm_format_modifier_blob header;
    uint64_t formats_end;
    uint64_t modifiers_end;
    char format_line[160];
    size_t format_line_len = 0;
    int has_xr24 = 0;
    int has_ar24 = 0;

    if (blob_value == 0 || blob_value > UINT32_MAX) {
        kmsgf("event=payload_drm_in_formats plane=%u blob=%llu result=missing",
            plane_id, (unsigned long long)blob_value);
        payload_acm_markerf("event=payload_drm_in_formats plane=%u blob=%llu result=missing",
            plane_id, (unsigned long long)blob_value);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_in_formats plane=%u blob=%llu result=missing",
            plane_id, (unsigned long long)blob_value);
#endif
        return;
    }

    memset(&blob, 0, sizeof(blob));
    blob.blob_id = (uint32_t)blob_value;
    if (ioctl(fd, DRM_IOCTL_MODE_GETPROPBLOB, &blob) != 0 ||
            blob.length < sizeof(header) || blob.length > 65536) {
        kmsgf("event=payload_drm_in_formats_failed plane=%u blob=%u errno=%d len=%u",
            plane_id, (uint32_t)blob_value, errno, blob.length);
        payload_acm_markerf("event=payload_drm_in_formats_failed plane=%u blob=%u errno=%d len=%u",
            plane_id, (uint32_t)blob_value, errno, blob.length);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_in_formats_failed plane=%u blob=%u errno=%d len=%u",
            plane_id, (uint32_t)blob_value, errno, blob.length);
#endif
        return;
    }

    length = blob.length;
    data = calloc(1, length);
    if (data == 0) {
        return;
    }
    blob.data = (uint64_t)(uintptr_t)data;
    if (ioctl(fd, DRM_IOCTL_MODE_GETPROPBLOB, &blob) != 0) {
        kmsgf("event=payload_drm_in_formats_failed plane=%u blob=%u errno=%d len=%u",
            plane_id, (uint32_t)blob_value, errno, length);
        free(data);
        return;
    }

    memcpy(&header, data, sizeof(header));
    formats_end = (uint64_t)header.formats_offset +
        (uint64_t)header.count_formats * sizeof(uint32_t);
    modifiers_end = (uint64_t)header.modifiers_offset +
        (uint64_t)header.count_modifiers * sizeof(struct expose_drm_format_modifier);
    if (formats_end > length || modifiers_end > length) {
        kmsgf("event=payload_drm_in_formats_failed plane=%u blob=%u errno=%d len=%u reason=bounds",
            plane_id, (uint32_t)blob_value, EINVAL, length);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_in_formats_failed plane=%u blob=%u errno=%d len=%u",
            plane_id, (uint32_t)blob_value, EINVAL, length);
#endif
        free(data);
        return;
    }

    kmsgf("event=payload_drm_in_formats plane=%u blob=%u len=%u version=%u flags=0x%x formats=%u modifiers=%u",
        plane_id, (uint32_t)blob_value, length, header.version, header.flags,
        header.count_formats, header.count_modifiers);
    payload_acm_markerf("event=payload_drm_in_formats plane=%u blob=%u len=%u ver=%u formats=%u mods=%u",
        plane_id, (uint32_t)blob_value, length, header.version,
        header.count_formats, header.count_modifiers);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_in_formats plane=%u blob=%u len=%u ver=%u formats=%u mods=%u",
        plane_id, (uint32_t)blob_value, length, header.version,
        header.count_formats, header.count_modifiers);
#endif

    for (i = 0; i < header.count_formats; i++) {
        uint32_t format;

        memcpy(&format, data + header.formats_offset + i * sizeof(format),
            sizeof(format));
        if (format == DRM_FORMAT_XRGB8888) {
            has_xr24 = 1;
        } else if (format == DRM_FORMAT_ARGB8888) {
            has_ar24 = 1;
        }
    }
    payload_hid_markerf("in_formats p=%u f=%u m=%u xr=%d ar=%d",
        plane_id, header.count_formats, header.count_modifiers,
        has_xr24, has_ar24);

    format_line[0] = '\0';
    for (i = 0; i < header.count_formats && i < 12; i++) {
        uint32_t format;
        char name[5];
        char token[16];
        int written;

        memcpy(&format, data + header.formats_offset + i * sizeof(format),
            sizeof(format));
        drm_format_name(format, name);
        kmsgf("event=payload_drm_in_format plane=%u index=%u fourcc=%s value=0x%x",
            plane_id, i, name, format);
        written = snprintf(token, sizeof(token), "%s", name);
        if (written > 0) {
            if (format_line_len != 0 && format_line_len + 1 < sizeof(format_line)) {
                format_line[format_line_len++] = ',';
                format_line[format_line_len] = '\0';
            }
            if (format_line_len + (size_t)written < sizeof(format_line)) {
                memcpy(format_line + format_line_len, token, (size_t)written + 1);
                format_line_len += (size_t)written;
            }
        }
    }
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_in_formats_list plane=%u data=%s",
        plane_id, format_line_len == 0 ? "-" : format_line);
#endif
    payload_acm_markerf("event=payload_drm_in_formats_list plane=%u data=%s",
        plane_id, format_line_len == 0 ? "-" : format_line);

    for (i = 0; i < header.count_modifiers && i < 6; i++) {
        struct expose_drm_format_modifier modifier;

        memcpy(&modifier,
            data + header.modifiers_offset + i * sizeof(modifier),
            sizeof(modifier));
        kmsgf("event=payload_drm_in_modifier plane=%u index=%u modifier=0x%llx offset=%u formats=0x%llx",
            plane_id, i, (unsigned long long)modifier.modifier,
            modifier.offset, (unsigned long long)modifier.formats);
        payload_acm_markerf("event=payload_drm_in_modifier plane=%u idx=%u mod=0x%llx off=%u mask=0x%llx",
            plane_id, i, (unsigned long long)modifier.modifier,
            modifier.offset, (unsigned long long)modifier.formats);
        payload_hid_markerf("in_mod p=%u i=%u mod=0x%llx off=%u mask=0x%llx",
            plane_id, i, (unsigned long long)modifier.modifier,
            modifier.offset, (unsigned long long)modifier.formats);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_in_modifier plane=%u idx=%u mod=0x%llx off=%u mask=0x%llx",
            plane_id, i, (unsigned long long)modifier.modifier,
            modifier.offset, (unsigned long long)modifier.formats);
#endif
    }
    free(data);
}

static void drm_log_text_blob(int fd, const char *phase, uint32_t obj_id,
        uint32_t obj_type, const char *prop_name, uint64_t blob_value) {
    struct expose_drm_mode_get_blob blob;
    unsigned char *data = 0;
    uint32_t length;
    uint32_t offset = 0;
    uint32_t chunk = 0;
    const char *obj_name = drm_object_type_name(obj_type);

    if (blob_value == 0 || blob_value > UINT32_MAX) {
        return;
    }

    memset(&blob, 0, sizeof(blob));
    blob.blob_id = (uint32_t)blob_value;
    if (ioctl(fd, DRM_IOCTL_MODE_GETPROPBLOB, &blob) != 0) {
        kmsgf("event=payload_drm_text_blob_failed phase=%s obj=%s id=%u name=%s blob=%u errno=%d",
            phase, obj_name, obj_id, prop_name, (uint32_t)blob_value, errno);
        payload_acm_markerf("event=payload_drm_text_blob_failed obj=%s id=%u name=%s blob=%u errno=%d",
            obj_name, obj_id, prop_name, (uint32_t)blob_value, errno);
        return;
    }
    if (blob.length == 0 || blob.length > 8192) {
        kmsgf("event=payload_drm_text_blob_skipped phase=%s obj=%s id=%u name=%s blob=%u len=%u",
            phase, obj_name, obj_id, prop_name, (uint32_t)blob_value,
            blob.length);
        payload_acm_markerf("event=payload_drm_text_blob_skipped obj=%s id=%u name=%s blob=%u len=%u",
            obj_name, obj_id, prop_name, (uint32_t)blob_value, blob.length);
        return;
    }

    length = blob.length;
    data = calloc(1, length);
    if (data == 0) {
        return;
    }
    blob.data = (uint64_t)(uintptr_t)data;
    if (ioctl(fd, DRM_IOCTL_MODE_GETPROPBLOB, &blob) != 0) {
        kmsgf("event=payload_drm_text_blob_failed phase=%s obj=%s id=%u name=%s blob=%u errno=%d len=%u",
            phase, obj_name, obj_id, prop_name, (uint32_t)blob_value, errno,
            length);
        payload_acm_markerf("event=payload_drm_text_blob_failed obj=%s id=%u name=%s blob=%u errno=%d len=%u",
            obj_name, obj_id, prop_name, (uint32_t)blob_value, errno, length);
        free(data);
        return;
    }

    kmsgf("event=payload_drm_text_blob phase=%s obj=%s id=%u name=%s blob=%u len=%u",
        phase, obj_name, obj_id, prop_name, (uint32_t)blob_value, length);
    payload_acm_markerf("event=payload_drm_text_blob obj=%s id=%u name=%s blob=%u len=%u",
        obj_name, obj_id, prop_name, (uint32_t)blob_value, length);
    payload_hid_markerf("blob %s.%s id=%u len=%u",
        obj_name, prop_name, (uint32_t)blob_value, length);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    if (g_drm_pmsg_property_markers_enabled) {
        pmsg_markerf("event=payload_drm_text_blob obj=%s id=%u name=%s blob=%u len=%u",
            obj_name, obj_id, prop_name, (uint32_t)blob_value, length);
    }
#endif

    while (offset < length && chunk < 32) {
        char text[121];
        uint32_t i;
        uint32_t n = length - offset;

        if (n >= sizeof(text)) {
            n = sizeof(text) - 1;
        }
        for (i = 0; i < n; i++) {
            unsigned char c = data[offset + i];

            if (c == '\n' || c == '\r' || c == '\t' || c == '\0') {
                text[i] = ' ';
            } else if (c >= 32 && c <= 126) {
                text[i] = (char)c;
            } else {
                text[i] = '.';
            }
        }
        text[n] = '\0';
        kmsgf("event=payload_drm_text_blob_chunk phase=%s obj=%s id=%u name=%s blob=%u idx=%u off=%u data=%s",
            phase, obj_name, obj_id, prop_name, (uint32_t)blob_value, chunk,
            offset, text);
        payload_acm_markerf("event=payload_drm_text_blob_chunk obj=%s id=%u name=%s blob=%u idx=%u off=%u data=%s",
            obj_name, obj_id, prop_name, (uint32_t)blob_value, chunk, offset,
            text);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        if (g_drm_pmsg_property_markers_enabled && chunk < 8) {
            pmsg_markerf("event=payload_drm_text_blob_chunk obj=%s id=%u name=%s idx=%u off=%u data=%s",
                obj_name, obj_id, prop_name, chunk, offset, text);
        }
#endif
        offset += n;
        chunk++;
    }

    free(data);
}

static void drm_log_compact_properties(int fd, const char *phase,
        uint32_t obj_id, uint32_t obj_type, uint32_t max_props) {
    struct drm_mode_obj_get_properties obj_props;
    uint32_t *props = 0;
    uint64_t *values = 0;
    uint32_t i;
    uint64_t in_formats_blob = 0;
    uint64_t connector_capabilities_blob = 0;
    uint64_t connector_mode_properties_blob = 0;
    char line[180];
    size_t line_len = 0;
    uint32_t line_start = 0;
    uint32_t listed_props = 0;
    uint32_t scan_matches = 0;
    uint32_t watch_matches = 0;
    const char *obj_name = drm_object_type_name(obj_type);

    memset(&obj_props, 0, sizeof(obj_props));
    obj_props.obj_id = obj_id;
    obj_props.obj_type = obj_type;
    if (ioctl(fd, DRM_IOCTL_MODE_OBJ_GETPROPERTIES, &obj_props) != 0) {
        kmsgf("event=payload_drm_prop_compact_failed phase=%s obj=%s id=%u errno=%d",
            phase, obj_name, obj_id, errno);
        payload_acm_markerf("event=payload_drm_prop_compact_failed obj=%s id=%u errno=%d",
            obj_name, obj_id, errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_prop_compact_failed obj=%s id=%u errno=%d",
            obj_name, obj_id, errno);
#endif
        return;
    }

    props = calloc(obj_props.count_props ? obj_props.count_props : 1, sizeof(*props));
    values = calloc(obj_props.count_props ? obj_props.count_props : 1, sizeof(*values));
    if (props == 0 || values == 0) {
        free(props);
        free(values);
        return;
    }

    obj_props.props_ptr = (uint64_t)(uintptr_t)props;
    obj_props.prop_values_ptr = (uint64_t)(uintptr_t)values;
    if (ioctl(fd, DRM_IOCTL_MODE_OBJ_GETPROPERTIES, &obj_props) != 0) {
        free(props);
        free(values);
        return;
    }

    kmsgf("event=payload_drm_prop_compact phase=%s obj=%s id=%u count=%u",
        phase, obj_name, obj_id, obj_props.count_props);
    payload_acm_markerf("event=payload_drm_prop_compact obj=%s id=%u count=%u",
        obj_name, obj_id, obj_props.count_props);
    payload_hid_markerf("props obj=%s id=%u count=%u",
        obj_name, obj_id, obj_props.count_props);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    if (g_drm_pmsg_property_markers_enabled) {
        pmsg_markerf("event=payload_drm_prop_compact obj=%s id=%u count=%u",
            obj_name, obj_id, obj_props.count_props);
    }
#endif

    line[0] = '\0';
    for (i = 0; i < obj_props.count_props; i++) {
        struct drm_mode_get_property prop;
        char name[DRM_PROP_NAME_LEN];
        char token[72];
        int target_match;
        int watch_match;
        int listed;
        int written;

        memset(&prop, 0, sizeof(prop));
        prop.prop_id = props[i];
        if (ioctl(fd, DRM_IOCTL_MODE_GETPROPERTY, &prop) != 0) {
            continue;
        }
        prop.name[sizeof(prop.name) - 1] = '\0';
        if (strncmp(prop.name, "IN_FORMATS", sizeof(prop.name)) == 0) {
            in_formats_blob = values[i];
        } else if (obj_type == DRM_MODE_OBJECT_CONNECTOR &&
                strncmp(prop.name, "capabilities", sizeof(prop.name)) == 0) {
            connector_capabilities_blob = values[i];
        } else if (obj_type == DRM_MODE_OBJECT_CONNECTOR &&
                strncmp(prop.name, "mode_properties", sizeof(prop.name)) == 0) {
            connector_mode_properties_blob = values[i];
        }
        snprintf(name, sizeof(name), "%s", prop.name);
        sanitize_token(name);
        target_match = drm_is_target_scan_property(obj_type, prop.name);
        watch_match = drm_is_demura_spr_property(prop.name);
        listed = i < max_props;
        if (target_match) {
            scan_matches++;
        }
        if (watch_match) {
            watch_matches++;
        }
        if (listed || target_match) {
            kmsgf("event=payload_drm_prop_compact_item phase=%s obj=%s id=%u prop=%u index=%u listed=%d target=%d name=%s value=%llu flags=0x%x",
                phase, obj_name, obj_id, props[i], i, listed,
                target_match, name, (unsigned long long)values[i],
                prop.flags);
        }
        if (watch_match || (!listed && target_match)) {
            payload_hid_markerf("scan_match %s.%s idx=%u val=%llu",
                obj_name, name, i, (unsigned long long)values[i]);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            if (g_drm_pmsg_property_markers_enabled) {
                pmsg_markerf("event=payload_drm_prop_scan_match obj=%s id=%u index=%u name=%s value=%llu",
                    obj_name, obj_id, i, name,
                    (unsigned long long)values[i]);
            }
#endif
        }
        if (drm_is_private_kickoff_property(obj_type, prop.name)) {
            drm_log_property_metadata(fd, phase, obj_id, obj_type, props[i],
                values[i], &prop);
        }
        if ((prop.flags & DRM_MODE_PROP_BLOB) != 0 &&
                drm_is_panel_feature_blob_property(prop.name)) {
            drm_log_blob_hex(fd, phase, obj_id, obj_type, prop.name,
                values[i], 512, 24);
        }
        if (drm_is_hid_diag_property(obj_type, prop.name)) {
            payload_hid_markerf("prop %s=%llu obj=%s id=%u",
                name, (unsigned long long)values[i], obj_name, obj_id);
        }
        if (!listed) {
            continue;
        }
        listed_props++;

        written = snprintf(token, sizeof(token), "%s=%llu",
            name, (unsigned long long)values[i]);
        if (written <= 0) {
            continue;
        }
        if (line_len != 0 && line_len + (size_t)written + 2 >= sizeof(line)) {
            payload_acm_markerf("event=payload_drm_prop_list obj=%s id=%u start=%u data=%s",
                obj_name, obj_id, line_start, line);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            if (g_drm_pmsg_property_markers_enabled) {
                pmsg_markerf("event=payload_drm_prop_list obj=%s id=%u start=%u data=%s",
                    obj_name, obj_id, line_start, line);
            }
#endif
            line_len = 0;
            line[0] = '\0';
            line_start = i;
        }
        if (line_len != 0 && line_len + 1 < sizeof(line)) {
            line[line_len++] = ',';
            line[line_len] = '\0';
        }
        if (line_len + (size_t)written < sizeof(line)) {
            memcpy(line + line_len, token, (size_t)written + 1);
            line_len += (size_t)written;
        }
    }
    kmsgf("event=payload_drm_prop_target_scan phase=%s obj=%s id=%u scanned=%u listed=%u matches=%u watch=%u max_list=%u",
        phase, obj_name, obj_id, obj_props.count_props, listed_props,
        scan_matches, watch_matches, max_props);
    payload_acm_markerf("event=payload_drm_prop_target_scan obj=%s id=%u scanned=%u listed=%u matches=%u watch=%u",
        obj_name, obj_id, obj_props.count_props, listed_props, scan_matches,
        watch_matches);
    payload_hid_markerf("scan obj=%s id=%u s=%u l=%u m=%u w=%u",
        obj_name, obj_id, obj_props.count_props, listed_props, scan_matches,
        watch_matches);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    if (g_drm_pmsg_property_markers_enabled) {
        pmsg_markerf("event=payload_drm_prop_target_scan obj=%s id=%u scanned=%u listed=%u matches=%u watch=%u max_list=%u",
            obj_name, obj_id, obj_props.count_props, listed_props,
            scan_matches, watch_matches, max_props);
    }
#endif
    if (line_len != 0) {
        payload_acm_markerf("event=payload_drm_prop_list obj=%s id=%u start=%u data=%s",
            obj_name, obj_id, line_start, line);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        if (g_drm_pmsg_property_markers_enabled) {
            pmsg_markerf("event=payload_drm_prop_list obj=%s id=%u start=%u data=%s",
                obj_name, obj_id, line_start, line);
        }
#endif
    }

    if (obj_type == DRM_MODE_OBJECT_PLANE) {
        drm_log_in_formats_blob(fd, obj_id, in_formats_blob);
    } else if (obj_type == DRM_MODE_OBJECT_CONNECTOR) {
        drm_log_text_blob(fd, phase, obj_id, obj_type, "capabilities",
            connector_capabilities_blob);
        drm_log_text_blob(fd, phase, obj_id, obj_type, "mode_properties",
            connector_mode_properties_blob);
    }

    free(props);
    free(values);
}

static uint64_t drm_read_property_value_or_max_with_trace(int fd,
        uint32_t obj_id, uint32_t obj_type, const char *obj_name,
        const char *phase, const char *name, int trace_reads) {
    uint32_t prop_id = 0;
    uint64_t value = UINT64_MAX;
    int ret;
    int saved_errno;

    if (trace_reads) {
        kmsgf("event=payload_drm_core_state_read_begin phase=%s obj=%s id=%u prop=%s",
            phase, obj_name, obj_id, name);
        payload_acm_markerf("event=payload_drm_core_state_read_begin phase=%s obj=%s id=%u prop=%s",
            phase, obj_name, obj_id, name);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_core_state_read_begin phase=%s obj=%s id=%u prop=%s",
            phase, obj_name, obj_id, name);
#endif
    }

    ret = drm_find_property(fd, obj_id, obj_type, name, &prop_id, &value);
    saved_errno = ret == 0 ? 0 : errno;

    if (trace_reads) {
        kmsgf("event=payload_drm_core_state_read_result phase=%s obj=%s id=%u prop=%s ret=%d errno=%d value=%llu",
            phase, obj_name, obj_id, name, ret, saved_errno,
            (unsigned long long)value);
        payload_acm_markerf("event=payload_drm_core_state_read_result phase=%s obj=%s prop=%s ret=%d errno=%d value=%llu",
            phase, obj_name, name, ret, saved_errno,
            (unsigned long long)value);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_core_state_read_result phase=%s obj=%s prop=%s ret=%d errno=%d value=%llu",
            phase, obj_name, name, ret, saved_errno,
            (unsigned long long)value);
#endif
    }

    if (ret != 0) {
        return UINT64_MAX;
    }
    return value;
}

static void drm_log_core_state_with_trace(int fd, const char *phase,
        uint32_t connector_id, uint32_t crtc_id, uint32_t plane_id,
        int trace_reads) {
    uint64_t conn_crtc;
    uint64_t crtc_active;
    uint64_t crtc_mode;
    uint64_t plane_fb;
    uint64_t plane_crtc;
    uint64_t plane_x;
    uint64_t plane_y;
    uint64_t plane_w;
    uint64_t plane_h;
    uint64_t src_x;
    uint64_t src_y;
    uint64_t src_w;
    uint64_t src_h;
    uint64_t zpos;
    uint64_t alpha;

    conn_crtc = drm_read_property_value_or_max_with_trace(fd, connector_id,
        DRM_MODE_OBJECT_CONNECTOR, "connector", phase, "CRTC_ID", trace_reads);
    crtc_active = drm_read_property_value_or_max_with_trace(fd, crtc_id,
        DRM_MODE_OBJECT_CRTC, "crtc", phase, "ACTIVE", trace_reads);
    crtc_mode = drm_read_property_value_or_max_with_trace(fd, crtc_id,
        DRM_MODE_OBJECT_CRTC, "crtc", phase, "MODE_ID", trace_reads);
    plane_fb = drm_read_property_value_or_max_with_trace(fd, plane_id,
        DRM_MODE_OBJECT_PLANE, "plane", phase, "FB_ID", trace_reads);
    plane_crtc = drm_read_property_value_or_max_with_trace(fd, plane_id,
        DRM_MODE_OBJECT_PLANE, "plane", phase, "CRTC_ID", trace_reads);
    plane_x = drm_read_property_value_or_max_with_trace(fd, plane_id,
        DRM_MODE_OBJECT_PLANE, "plane", phase, "CRTC_X", trace_reads);
    plane_y = drm_read_property_value_or_max_with_trace(fd, plane_id,
        DRM_MODE_OBJECT_PLANE, "plane", phase, "CRTC_Y", trace_reads);
    plane_w = drm_read_property_value_or_max_with_trace(fd, plane_id,
        DRM_MODE_OBJECT_PLANE, "plane", phase, "CRTC_W", trace_reads);
    plane_h = drm_read_property_value_or_max_with_trace(fd, plane_id,
        DRM_MODE_OBJECT_PLANE, "plane", phase, "CRTC_H", trace_reads);
    src_x = drm_read_property_value_or_max_with_trace(fd, plane_id,
        DRM_MODE_OBJECT_PLANE, "plane", phase, "SRC_X", trace_reads);
    src_y = drm_read_property_value_or_max_with_trace(fd, plane_id,
        DRM_MODE_OBJECT_PLANE, "plane", phase, "SRC_Y", trace_reads);
    src_w = drm_read_property_value_or_max_with_trace(fd, plane_id,
        DRM_MODE_OBJECT_PLANE, "plane", phase, "SRC_W", trace_reads);
    src_h = drm_read_property_value_or_max_with_trace(fd, plane_id,
        DRM_MODE_OBJECT_PLANE, "plane", phase, "SRC_H", trace_reads);
    zpos = drm_read_property_value_or_max_with_trace(fd, plane_id,
        DRM_MODE_OBJECT_PLANE, "plane", phase, "zpos", trace_reads);
    alpha = drm_read_property_value_or_max_with_trace(fd, plane_id,
        DRM_MODE_OBJECT_PLANE, "plane", phase, "alpha", trace_reads);

    kmsgf("event=payload_drm_core_state phase=%s conn=%u conn_crtc=%llu crtc=%u active=%llu mode=%llu plane=%u fb=%llu plane_crtc=%llu zpos=%llu alpha=%llu",
        phase, connector_id, (unsigned long long)conn_crtc, crtc_id,
        (unsigned long long)crtc_active, (unsigned long long)crtc_mode,
        plane_id, (unsigned long long)plane_fb,
        (unsigned long long)plane_crtc, (unsigned long long)zpos,
        (unsigned long long)alpha);
    payload_acm_markerf("event=payload_drm_core_state phase=%s conn=%u conn_crtc=%llu crtc=%u active=%llu mode=%llu plane=%u fb=%llu plane_crtc=%llu z=%llu alpha=%llu",
        phase, connector_id, (unsigned long long)conn_crtc, crtc_id,
        (unsigned long long)crtc_active, (unsigned long long)crtc_mode,
        plane_id, (unsigned long long)plane_fb,
        (unsigned long long)plane_crtc, (unsigned long long)zpos,
        (unsigned long long)alpha);
    payload_hid_markerf("core phase=%s cc=%llu act=%llu fb=%llu pc=%llu",
        phase, (unsigned long long)conn_crtc,
        (unsigned long long)crtc_active, (unsigned long long)plane_fb,
        (unsigned long long)plane_crtc);
    kmsgf("event=payload_drm_core_state_box phase=%s plane=%u box=%llu,%llu,%llu,%llu src=%llu,%llu,%llu,%llu",
        phase, plane_id, (unsigned long long)plane_x,
        (unsigned long long)plane_y, (unsigned long long)plane_w,
        (unsigned long long)plane_h, (unsigned long long)src_x,
        (unsigned long long)src_y, (unsigned long long)src_w,
        (unsigned long long)src_h);
    payload_acm_markerf("event=payload_drm_core_state_box phase=%s plane=%u box=%llu,%llu,%llu,%llu src=%llu,%llu,%llu,%llu",
        phase, plane_id, (unsigned long long)plane_x,
        (unsigned long long)plane_y, (unsigned long long)plane_w,
        (unsigned long long)plane_h, (unsigned long long)src_x,
        (unsigned long long)src_y, (unsigned long long)src_w,
        (unsigned long long)src_h);
    payload_hid_markerf("core_box phase=%s box=%llu,%llu,%llu,%llu",
        phase, (unsigned long long)plane_x, (unsigned long long)plane_y,
        (unsigned long long)plane_w, (unsigned long long)plane_h);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_core_state phase=%s conn_crtc=%llu active=%llu mode=%llu fb=%llu plane_crtc=%llu z=%llu alpha=%llu",
        phase, (unsigned long long)conn_crtc,
        (unsigned long long)crtc_active, (unsigned long long)crtc_mode,
        (unsigned long long)plane_fb, (unsigned long long)plane_crtc,
        (unsigned long long)zpos, (unsigned long long)alpha);
    pmsg_markerf("event=payload_drm_core_state_box phase=%s box=%llu,%llu,%llu,%llu src=%llu,%llu,%llu,%llu",
        phase, (unsigned long long)plane_x, (unsigned long long)plane_y,
        (unsigned long long)plane_w, (unsigned long long)plane_h,
        (unsigned long long)src_x, (unsigned long long)src_y,
        (unsigned long long)src_w, (unsigned long long)src_h);
#endif
}

static void drm_log_core_state(int fd, const char *phase,
        uint32_t connector_id, uint32_t crtc_id, uint32_t plane_id) {
    drm_log_core_state_with_trace(fd, phase, connector_id, crtc_id, plane_id,
        0);
}

static void drm_log_core_state_traced(int fd, const char *phase,
        uint32_t connector_id, uint32_t crtc_id, uint32_t plane_id) {
    drm_log_core_state_with_trace(fd, phase, connector_id, crtc_id, plane_id,
        1);
}

static void drm_log_post_minimal(int fd, const char *phase,
        uint32_t connector_id, uint32_t crtc_id, uint32_t plane_id) {
    uint64_t conn_crtc;
    uint64_t crtc_active;
    uint64_t crtc_mode;
    uint64_t plane_fb;
    uint64_t plane_crtc;
    uint64_t plane_x;
    uint64_t plane_y;
    uint64_t plane_w;
    uint64_t plane_h;
    uint64_t src_x;
    uint64_t src_y;
    uint64_t src_w;
    uint64_t src_h;

    conn_crtc = drm_read_property_value_or_max_with_trace(fd, connector_id,
        DRM_MODE_OBJECT_CONNECTOR, "connector", phase, "CRTC_ID", 0);
    crtc_active = drm_read_property_value_or_max_with_trace(fd, crtc_id,
        DRM_MODE_OBJECT_CRTC, "crtc", phase, "ACTIVE", 0);
    crtc_mode = drm_read_property_value_or_max_with_trace(fd, crtc_id,
        DRM_MODE_OBJECT_CRTC, "crtc", phase, "MODE_ID", 0);
    plane_fb = drm_read_property_value_or_max_with_trace(fd, plane_id,
        DRM_MODE_OBJECT_PLANE, "plane", phase, "FB_ID", 0);
    plane_crtc = drm_read_property_value_or_max_with_trace(fd, plane_id,
        DRM_MODE_OBJECT_PLANE, "plane", phase, "CRTC_ID", 0);
    plane_x = drm_read_property_value_or_max_with_trace(fd, plane_id,
        DRM_MODE_OBJECT_PLANE, "plane", phase, "CRTC_X", 0);
    plane_y = drm_read_property_value_or_max_with_trace(fd, plane_id,
        DRM_MODE_OBJECT_PLANE, "plane", phase, "CRTC_Y", 0);
    plane_w = drm_read_property_value_or_max_with_trace(fd, plane_id,
        DRM_MODE_OBJECT_PLANE, "plane", phase, "CRTC_W", 0);
    plane_h = drm_read_property_value_or_max_with_trace(fd, plane_id,
        DRM_MODE_OBJECT_PLANE, "plane", phase, "CRTC_H", 0);
    src_x = drm_read_property_value_or_max_with_trace(fd, plane_id,
        DRM_MODE_OBJECT_PLANE, "plane", phase, "SRC_X", 0);
    src_y = drm_read_property_value_or_max_with_trace(fd, plane_id,
        DRM_MODE_OBJECT_PLANE, "plane", phase, "SRC_Y", 0);
    src_w = drm_read_property_value_or_max_with_trace(fd, plane_id,
        DRM_MODE_OBJECT_PLANE, "plane", phase, "SRC_W", 0);
    src_h = drm_read_property_value_or_max_with_trace(fd, plane_id,
        DRM_MODE_OBJECT_PLANE, "plane", phase, "SRC_H", 0);

    kmsgf("event=payload_drm_post_min_latch phase=%s conn_crtc=%llu active=%llu mode=%llu fb=%llu plane_crtc=%llu",
        phase, (unsigned long long)conn_crtc,
        (unsigned long long)crtc_active, (unsigned long long)crtc_mode,
        (unsigned long long)plane_fb, (unsigned long long)plane_crtc);
    kmsgf("event=payload_drm_post_min_box phase=%s box=%llu,%llu,%llu,%llu src=%llu,%llu,%llu,%llu",
        phase, (unsigned long long)plane_x, (unsigned long long)plane_y,
        (unsigned long long)plane_w, (unsigned long long)plane_h,
        (unsigned long long)src_x, (unsigned long long)src_y,
        (unsigned long long)src_w, (unsigned long long)src_h);
    payload_acm_markerf("event=payload_drm_post_min_latch phase=%s conn_crtc=%llu active=%llu mode=%llu fb=%llu plane_crtc=%llu",
        phase, (unsigned long long)conn_crtc,
        (unsigned long long)crtc_active, (unsigned long long)crtc_mode,
        (unsigned long long)plane_fb, (unsigned long long)plane_crtc);
    payload_acm_markerf("event=payload_drm_post_min_box phase=%s box=%llu,%llu,%llu,%llu src=%llu,%llu,%llu,%llu",
        phase, (unsigned long long)plane_x, (unsigned long long)plane_y,
        (unsigned long long)plane_w, (unsigned long long)plane_h,
        (unsigned long long)src_x, (unsigned long long)src_y,
        (unsigned long long)src_w, (unsigned long long)src_h);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_post_min_latch phase=%s conn_crtc=%llu active=%llu mode=%llu fb=%llu plane_crtc=%llu",
        phase, (unsigned long long)conn_crtc,
        (unsigned long long)crtc_active, (unsigned long long)crtc_mode,
        (unsigned long long)plane_fb, (unsigned long long)plane_crtc);
    pmsg_markerf("event=payload_drm_post_min_box phase=%s box=%llu,%llu,%llu,%llu src=%llu,%llu,%llu,%llu",
        phase, (unsigned long long)plane_x, (unsigned long long)plane_y,
        (unsigned long long)plane_w, (unsigned long long)plane_h,
        (unsigned long long)src_x, (unsigned long long)src_y,
        (unsigned long long)src_w, (unsigned long long)src_h);
#endif
}

// @ref LLP 0120#d3-display-up-per-lane - framedone triage needs the smallest SDE debugfs snapshot immediately after the accepted commit.
static void drm_log_post_debugfs_selected(int line_number, const char *phase) {
    static const struct {
        const char *label;
        const char *path;
        size_t max_bytes;
    } files[] = {
        { "evtlog_dump", "/sys/kernel/debug/dri/0/debug/evtlog_dump", 80 },
        { "rm_status", "/sys/kernel/debug/dri/0/debug/rm_status", 384 },
        { "hw_fence_status", "/sys/kernel/debug/dri/0/debug/hw_fence_status", 80 },
        { "dsi0_ctrl_reg", "/sys/kernel/debug/dri/0/debug/dsi0_ctrl_reg", 384 },
        { "disp_cc_reg", "/sys/kernel/debug/dri/0/debug/disp_cc_reg", 384 },
        { "dsi1_num_bl_frames", "/sys/kernel/debug/dri/0/DSI-1/num_bl_frames", 80 },
        { "panel_ulps_status", "/sys/kernel/debug/qcom,mdss_dsi_vtdr6130_fhd_plus_cmd/ulps_status", 80 },
        { "panel_clk_gating_config", "/sys/kernel/debug/qcom,mdss_dsi_vtdr6130_fhd_plus_cmd/clk_gating_config", 128 },
        { "panel_cmd_sched_params", "/sys/kernel/debug/qcom,mdss_dsi_vtdr6130_fhd_plus_cmd/cmd_sched_params", 192 },
        { "panel_dump_info", "/sys/kernel/debug/qcom,mdss_dsi_vtdr6130_fhd_plus_cmd/dump_info", 384 },
        { "panel_phy_power_off", "/sys/kernel/debug/qcom,mdss_dsi_vtdr6130_fhd_plus_cmd/dsi-phy-0_allow_phy_power_off", 80 },
        { "panel_phy_min_datarate", "/sys/kernel/debug/qcom,mdss_dsi_vtdr6130_fhd_plus_cmd/dsi-phy-0_regulator_min_datarate_bps", 80 },
        { "sde_cesta_debug_mode", "/sys/kernel/debug/sde_cesta_0/debug_mode", 80 },
        { "sde_cesta_status", "/sys/kernel/debug/sde_cesta_0/status", 384 },
    };
    size_t i;

    kmsgf("event=payload_drm_post_debugfs_begin phase=%s files=%zu",
        phase, sizeof(files) / sizeof(files[0]));
    payload_acm_markerf("event=payload_drm_post_debugfs_begin phase=%s files=%zu",
        phase, sizeof(files) / sizeof(files[0]));
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_post_debugfs_begin phase=%s files=%zu",
        phase, sizeof(files) / sizeof(files[0]));
#endif

    for (i = 0; i < sizeof(files) / sizeof(files[0]); i++) {
        char label[80];
        char out_path[160];
        int ret;

        snprintf(label, sizeof(label), "%s_%s", phase, files[i].label);
        snprintf(out_path, sizeof(out_path), "/tmp/expose-control/%s-%s.txt",
            phase, files[i].label);
        ret = read_file_chunks_emit(line_number, label, files[i].path,
            files[i].max_bytes, 80, out_path);
        if (ret != 0) {
            kmsgf("event=payload_drm_post_debugfs_file_failed phase=%s label=%s path=%s",
                phase, files[i].label, files[i].path);
            payload_acm_markerf("event=payload_drm_post_debugfs_file_failed phase=%s label=%s",
                phase, files[i].label);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_drm_post_debugfs_file_failed phase=%s label=%s",
                phase, files[i].label);
#endif
        }
    }

    kmsgf("event=payload_drm_post_debugfs_done phase=%s", phase);
    payload_acm_markerf("event=payload_drm_post_debugfs_done phase=%s", phase);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_post_debugfs_done phase=%s", phase);
#endif
}

// @ref LLP 0120#d3-display-up-per-lane - command-DMA counters show whether the accepted commit kicks DSI.
static void drm_log_post_debugfs_cmd_dma(int line_number, const char *phase) {
    static const struct {
        const char *label;
        const char *out_label;
        const char *path;
        size_t max_bytes;
    } files[] = {
        { "pcmd", "dsi_ctrl0_cmd_dma_stats", "/sys/kernel/debug/qcom,mdss_dsi_vtdr6130_fhd_plus_cmd/dsi-ctrl-0/cmd_dma_stats", 192 },
        { "pst", "dsi_ctrl0_state_info", "/sys/kernel/debug/qcom,mdss_dsi_vtdr6130_fhd_plus_cmd/dsi-ctrl-0/state_info", 192 },
        { "pbl", "dsi1_num_bl_frames", "/sys/kernel/debug/dri/0/DSI-1/num_bl_frames", 80 },
        { "pces", "sde_cesta_status", "/sys/kernel/debug/sde_cesta_0/status", 224 },
        { "rcmd", "rm69260_ctrl0_cmd_dma_stats", "/sys/kernel/debug/qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe/dsi-ctrl-0/cmd_dma_stats", 384 },
        { "rst", "rm69260_ctrl0_state_info", "/sys/kernel/debug/qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe/dsi-ctrl-0/state_info", 256 },
        { "rbl", "rm69260_dsi1_num_bl_frames", "/sys/kernel/debug/dri/0/DSI-1/num_bl_frames", 80 },
    };
    size_t i;

    kmsgf("event=payload_drm_post_debugfs_cmd_dma_begin phase=%s files=%zu",
        phase, sizeof(files) / sizeof(files[0]));
    payload_acm_markerf("event=payload_drm_post_debugfs_cmd_dma_begin phase=%s files=%zu",
        phase, sizeof(files) / sizeof(files[0]));
    payload_hid_markerf("post_cmd_dma_begin phase=%s files=%zu",
        phase, sizeof(files) / sizeof(files[0]));
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_post_debugfs_cmd_dma_begin phase=%s files=%zu",
        phase, sizeof(files) / sizeof(files[0]));
#endif

    for (i = 0; i < sizeof(files) / sizeof(files[0]); i++) {
        char out_path[176];
        int ret;

        snprintf(out_path, sizeof(out_path), "/tmp/expose-control/%s-%s.txt",
            phase, files[i].out_label);
        ret = read_file_chunks_emit(line_number, files[i].label, files[i].path,
            files[i].max_bytes, 39, out_path);
        if (ret != 0) {
            kmsgf("event=payload_drm_post_debugfs_cmd_dma_file_failed phase=%s label=%s path=%s",
                phase, files[i].label, files[i].path);
            payload_acm_markerf("event=payload_drm_post_debugfs_cmd_dma_file_failed phase=%s label=%s",
                phase, files[i].label);
            payload_hid_markerf("post_cmd_dma_fail phase=%s label=%s",
                phase, files[i].label);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_drm_post_debugfs_cmd_dma_file_failed phase=%s label=%s",
                phase, files[i].label);
#endif
        }
    }

    kmsgf("event=payload_drm_post_debugfs_cmd_dma_done phase=%s", phase);
    payload_acm_markerf("event=payload_drm_post_debugfs_cmd_dma_done phase=%s", phase);
    payload_hid_markerf("post_cmd_dma_done phase=%s", phase);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_post_debugfs_cmd_dma_done phase=%s", phase);
#endif
}

// @ref LLP 0120#d3-display-up-per-lane - Silver's foreground fd can hold the DRM latch while post-close samples fall back to black; sample RM/video counters before closing it.
static void rm69260_log_live_counters(int line_number, const char *phase) {
    static const struct {
        const char *suffix;
        const char *path;
        size_t max_bytes;
        size_t chunk_bytes;
        size_t timeout_ms;
    } files[] = {
        { "blf", "/sys/kernel/debug/dri/0/DSI-1/num_bl_frames", 80, 40, 250 },
        { "rm-state", "/sys/kernel/debug/qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe/dsi-ctrl-0/state_info", 256, 64, 250 },
        { "cmd-dma", "/sys/kernel/debug/qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe/dsi-ctrl-0/cmd_dma_stats", 384, 80, 250 },
        { "cesta-debug", "/sys/kernel/debug/sde_cesta_0/debug_mode", 80, 40, 250 },
        { "cesta-status", "/sys/kernel/debug/sde_cesta_0/status", 640, 80, 250 },
        { "regulators", "/sys/kernel/debug/regulator/regulator_summary", 2048, 128, 500 },
        { "c0-vsync", "/sys/class/drm/card0-sde-crtc-0/vsync_event", 96, 48, 250 },
        { "c0-retire", "/sys/class/drm/card0-sde-crtc-0/retire_frame_event", 96, 48, 250 },
        { "c0-fps", "/sys/class/drm/card0-sde-crtc-0/measured_fps", 96, 48, 250 },
    };
    size_t i;

    kmsgf("event=payload_rm69260_live_counters_begin phase=%s files=%zu",
        phase, sizeof(files) / sizeof(files[0]));
    payload_acm_markerf("event=payload_rm69260_live_counters_begin phase=%s files=%zu",
        phase, sizeof(files) / sizeof(files[0]));
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_rm69260_live_counters_begin phase=%s files=%zu",
        phase, sizeof(files) / sizeof(files[0]));
#endif

    for (i = 0; i < sizeof(files) / sizeof(files[0]); i++) {
        char label[96];
        char out_path[192];

        snprintf(label, sizeof(label), "%s_%s", phase, files[i].suffix);
        snprintf(out_path, sizeof(out_path),
            "/tmp/expose-control/%s-%s.txt", phase, files[i].suffix);
        (void)read_file_chunks_timeout_optional_emit(line_number, label,
            files[i].path, files[i].max_bytes, files[i].chunk_bytes,
            files[i].timeout_ms, out_path);
    }

    kmsgf("event=payload_rm69260_live_counters_done phase=%s", phase);
    payload_acm_markerf("event=payload_rm69260_live_counters_done phase=%s",
        phase);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_rm69260_live_counters_done phase=%s", phase);
#endif
}

static void drm_log_sgm_force_hold_telemetry(int line_number, int fd,
        const char *phase, uint32_t connector_id, uint32_t crtc_id,
        uint32_t plane_id) {
    display_log_dsi_minimal(phase);
    display_log_backlight_minimal(phase, 0);
    drm_log_post_minimal(fd, phase, connector_id, crtc_id, plane_id);
    drm_log_core_state(fd, phase, connector_id, crtc_id, plane_id);
    rm69260_log_live_counters(line_number, phase);
}

// @ref LLP 0120#d3-display-up-per-lane - the first postdebugfs run lost pmsg after setup, so retry with one tiny SDE read.
static void drm_log_post_debugfs_mini(int line_number, const char *phase) {
    const char *label = "target-child-post_dsi0_ctrl_reg";
    const char *path = "/sys/kernel/debug/dri/0/debug/dsi0_ctrl_reg";
    const char *out_path = "/tmp/expose-control/target-child-post-dsi0-ctrl-reg.txt";
    int ret;

    kmsgf("event=payload_drm_post_debugfs_mini_begin phase=%s label=%s path=%s",
        phase, label, path);
    payload_acm_markerf("event=payload_drm_post_debugfs_mini_begin phase=%s label=%s",
        phase, label);
    payload_hid_markerf("postdebugfs_mini_begin phase=%s label=dsi0", phase);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_post_debugfs_mini_begin phase=%s label=dsi0_ctrl_reg",
        phase);
#endif

    ret = read_file_chunks_emit(line_number, label, path, 192, 40, out_path);
    if (ret != 0) {
        kmsgf("event=payload_drm_post_debugfs_mini_failed phase=%s label=%s path=%s",
            phase, label, path);
        payload_acm_markerf("event=payload_drm_post_debugfs_mini_failed phase=%s label=%s",
            phase, label);
        payload_hid_markerf("postdebugfs_mini_fail phase=%s label=dsi0", phase);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_post_debugfs_mini_failed phase=%s label=dsi0_ctrl_reg",
            phase);
#endif
        return;
    }

    kmsgf("event=payload_drm_post_debugfs_mini_done phase=%s label=%s",
        phase, label);
    payload_acm_markerf("event=payload_drm_post_debugfs_mini_done phase=%s label=%s",
        phase, label);
    payload_hid_markerf("postdebugfs_mini_done phase=%s label=dsi0", phase);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_post_debugfs_mini_done phase=%s label=dsi0_ctrl_reg",
        phase);
#endif
}

static void drm_log_legacy_snapshot(int fd, const char *phase,
        uint32_t crtc_id, uint32_t plane_id) {
    struct drm_mode_crtc crtc;
    struct drm_mode_get_plane plane;
    int ret;
    int saved_errno;

    kmsgf("event=payload_drm_legacy_snapshot_begin phase=%s crtc=%u plane=%u",
        phase, crtc_id, plane_id);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_legacy_snapshot_begin phase=%s crtc=%u plane=%u",
        phase, crtc_id, plane_id);
    pmsg_markerf("event=payload_drm_legacy_snapshot_step phase=%s step=getcrtc_begin crtc=%u",
        phase, crtc_id);
#endif

    memset(&crtc, 0, sizeof(crtc));
    crtc.crtc_id = crtc_id;
    ret = ioctl(fd, DRM_IOCTL_MODE_GETCRTC, &crtc);
    saved_errno = ret == 0 ? 0 : errno;
    kmsgf("event=payload_drm_legacy_crtc phase=%s ret=%d errno=%d crtc=%u fb=%u valid=%u mode=%ux%u",
        phase, ret, saved_errno, crtc.crtc_id, crtc.fb_id, crtc.mode_valid,
        crtc.mode.hdisplay, crtc.mode.vdisplay);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_legacy_crtc phase=%s ret=%d errno=%d fb=%u valid=%u mode=%ux%u",
        phase, ret, saved_errno, crtc.fb_id, crtc.mode_valid,
        crtc.mode.hdisplay, crtc.mode.vdisplay);
    pmsg_markerf("event=payload_drm_legacy_snapshot_step phase=%s step=getplane_begin plane=%u",
        phase, plane_id);
#endif

    memset(&plane, 0, sizeof(plane));
    plane.plane_id = plane_id;
    ret = ioctl(fd, DRM_IOCTL_MODE_GETPLANE, &plane);
    saved_errno = ret == 0 ? 0 : errno;
    kmsgf("event=payload_drm_legacy_plane phase=%s ret=%d errno=%d plane=%u crtc=%u fb=%u possible=0x%x formats=%u",
        phase, ret, saved_errno, plane.plane_id, plane.crtc_id, plane.fb_id,
        plane.possible_crtcs, plane.count_format_types);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_legacy_plane phase=%s ret=%d errno=%d crtc=%u fb=%u possible=0x%x formats=%u",
        phase, ret, saved_errno, plane.crtc_id, plane.fb_id,
        plane.possible_crtcs, plane.count_format_types);
    pmsg_markerf("event=payload_drm_legacy_snapshot_done phase=%s",
        phase);
#endif
}

static void drm_log_mode(const char *phase, uint32_t connector_id, uint32_t index,
        const struct drm_mode_modeinfo *mode) {
    kmsgf("event=payload_drm_mode phase=%s connector=%u index=%u name=%s clock=%u h=%u/%u/%u/%u v=%u/%u/%u/%u flags=0x%x type=0x%x vrefresh=%u",
        phase, connector_id, index, mode->name, mode->clock,
        mode->hdisplay, mode->hsync_start, mode->hsync_end, mode->htotal,
        mode->vdisplay, mode->vsync_start, mode->vsync_end, mode->vtotal,
        mode->flags, mode->type, mode->vrefresh);
    payload_acm_markerf("event=payload_drm_mode phase=%s conn=%u idx=%u name=%s mode=%ux%u clock=%u flags=0x%x type=0x%x refresh=%u",
        phase, connector_id, index, mode->name, mode->hdisplay,
        mode->vdisplay, mode->clock, mode->flags, mode->type,
        mode->vrefresh);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_mode phase=%s conn=%u idx=%u name=%s mode=%ux%u flags=0x%x type=0x%x refresh=%u",
        phase, connector_id, index, mode->name, mode->hdisplay, mode->vdisplay,
        mode->flags, mode->type, mode->vrefresh);
#endif
}

static void drm_log_crtcs(int fd, const uint32_t *crtc_ids, uint32_t crtc_count) {
    uint32_t i;

    for (i = 0; i < crtc_count; i++) {
        struct drm_mode_crtc crtc;

        memset(&crtc, 0, sizeof(crtc));
        crtc.crtc_id = crtc_ids[i];
        if (ioctl(fd, DRM_IOCTL_MODE_GETCRTC, &crtc) != 0) {
            kmsgf("event=payload_drm_crtc_failed id=%u errno=%d", crtc_ids[i], errno);
            continue;
        }
        kmsgf("event=payload_drm_crtc id=%u fb=%u x=%u y=%u gamma=%u mode_valid=%u mode=%ux%u name=%s",
            crtc.crtc_id, crtc.fb_id, crtc.x, crtc.y, crtc.gamma_size,
            crtc.mode_valid, crtc.mode.hdisplay, crtc.mode.vdisplay, crtc.mode.name);
        payload_acm_markerf("event=payload_drm_crtc id=%u fb=%u valid=%u mode=%ux%u name=%s",
            crtc.crtc_id, crtc.fb_id, crtc.mode_valid,
            crtc.mode.hdisplay, crtc.mode.vdisplay, crtc.mode.name);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_crtc id=%u fb=%u valid=%u mode=%ux%u",
            crtc.crtc_id, crtc.fb_id, crtc.mode_valid,
            crtc.mode.hdisplay, crtc.mode.vdisplay);
#endif
        drm_log_object_properties(fd, "crtc-scan", crtc.crtc_id,
            DRM_MODE_OBJECT_CRTC, 24);
    }
}

static void drm_log_plane_formats(uint32_t plane_id, const uint32_t *formats,
        uint32_t format_count, uint32_t max_formats) {
    uint32_t i;

    for (i = 0; i < format_count && i < max_formats; i++) {
        char name[5];

        drm_format_name(formats[i], name);
        kmsgf("event=payload_drm_plane_format plane=%u index=%u fourcc=%s value=0x%x",
            plane_id, i, name, formats[i]);
        payload_acm_markerf("event=payload_drm_plane_format plane=%u idx=%u fourcc=%s value=0x%x",
            plane_id, i, name, formats[i]);
    }
}

static int drm_load_plane(int fd, uint32_t plane_id, struct drm_mode_get_plane *plane,
        uint32_t **formats_out) {
    uint32_t *formats = 0;

    memset(plane, 0, sizeof(*plane));
    plane->plane_id = plane_id;
    if (ioctl(fd, DRM_IOCTL_MODE_GETPLANE, plane) != 0) {
        return -1;
    }

    formats = calloc(plane->count_format_types ? plane->count_format_types : 1, sizeof(*formats));
    if (formats == 0) {
        errno = ENOMEM;
        return -1;
    }

    plane->format_type_ptr = (uint64_t)(uintptr_t)formats;
    if (ioctl(fd, DRM_IOCTL_MODE_GETPLANE, plane) != 0) {
        free(formats);
        return -1;
    }

    *formats_out = formats;
    return 0;
}

static int drm_plane_supports_format(const uint32_t *formats, uint32_t format_count,
        uint32_t format) {
    uint32_t i;

    for (i = 0; i < format_count; i++) {
        if (formats[i] == format) {
            return 1;
        }
    }
    return 0;
}

static int drm_choose_primary_plane_for_format(int fd, uint32_t crtc_id,
        const uint32_t *crtc_ids, uint32_t crtc_count, uint32_t format,
        uint32_t *plane_id_out) {
    struct drm_mode_get_plane_res plane_res;
    uint32_t *planes = 0;
    uint32_t crtc_index = 0;
    uint32_t i;
    char format_name[5];

    drm_format_name(format, format_name);
    for (i = 0; i < crtc_count; i++) {
        if (crtc_ids[i] == crtc_id) {
            crtc_index = i;
            break;
        }
    }
    if (i == crtc_count) {
        errno = ENODEV;
        return -1;
    }

    memset(&plane_res, 0, sizeof(plane_res));
    if (ioctl(fd, DRM_IOCTL_MODE_GETPLANERESOURCES, &plane_res) != 0) {
        return -1;
    }
    planes = calloc(plane_res.count_planes ? plane_res.count_planes : 1, sizeof(*planes));
    if (planes == 0) {
        errno = ENOMEM;
        return -1;
    }
    plane_res.plane_id_ptr = (uint64_t)(uintptr_t)planes;
    if (ioctl(fd, DRM_IOCTL_MODE_GETPLANERESOURCES, &plane_res) != 0) {
        free(planes);
        return -1;
    }

    for (i = 0; i < plane_res.count_planes; i++) {
        struct drm_mode_get_plane plane;
        uint32_t *formats = 0;
        uint32_t type_prop = 0;
        uint64_t type_value = 0;
        int supports;

        if (drm_load_plane(fd, planes[i], &plane, &formats) != 0) {
            continue;
        }
        supports = drm_plane_supports_format(formats, plane.count_format_types, format);
        if (drm_find_property(fd, plane.plane_id, DRM_MODE_OBJECT_PLANE,
                    "type", &type_prop, &type_value) != 0) {
            type_value = 0xffffffffU;
        }
        kmsgf("event=payload_drm_plane_candidate plane=%u type=%s type_value=%llu type_prop=%u possible=0x%x target_crtc_index=%u format=%s supports=%d current_crtc=%u current_fb=%u",
            plane.plane_id, drm_plane_type_name(type_value),
            (unsigned long long)type_value, type_prop, plane.possible_crtcs,
            crtc_index, format_name, supports, plane.crtc_id, plane.fb_id);
        drm_log_plane_formats(plane.plane_id, formats, plane.count_format_types, 16);
        if ((plane.possible_crtcs & (1U << crtc_index)) != 0 &&
                type_value == EXPOSE_DRM_PLANE_TYPE_PRIMARY && supports) {
            *plane_id_out = plane.plane_id;
            free(formats);
            free(planes);
            return 0;
        }
        free(formats);
    }

    free(planes);
    errno = ENODEV;
    return -1;
}

static int drm_find_crtc_index_by_id(int fd, uint32_t crtc_id,
        uint32_t *crtc_index_out) {
    struct drm_mode_card_res res;
    uint32_t *connectors = 0;
    uint32_t *crtcs = 0;
    uint32_t i;

    if (drm_get_resources(fd, &res, &connectors, &crtcs) != 0) {
        return -1;
    }
    for (i = 0; i < res.count_crtcs; i++) {
        if (crtcs[i] == crtc_id) {
            *crtc_index_out = i;
            free(connectors);
            free(crtcs);
            return 0;
        }
    }
    free(connectors);
    free(crtcs);
    errno = ENODEV;
    return -1;
}

struct drm_atomic_target_options {
    int set_mode_vrefresh;
    uint32_t mode_vrefresh;
    int set_pre_null_mode_vrefresh;
    uint32_t pre_null_mode_vrefresh;
    int set_frame_trigger_mode;
    uint64_t frame_trigger_mode;
    int set_dsc_mode;
    uint64_t dsc_mode;
    int set_topology_control;
    uint64_t topology_control;
    int set_power_mode;
    uint64_t power_mode;
    int set_dpms;
    uint64_t dpms;
    int set_lp;
    uint64_t lp;
    int set_autorefresh;
    uint64_t autorefresh;
    int set_avr_step_state;
    uint64_t avr_step_state;
    int set_dyn_transfer_time;
    uint64_t dyn_transfer_time;
    int set_bpp_mode;
    uint64_t bpp_mode;
    int set_bl_scale;
    uint64_t bl_scale;
    int set_sv_bl_scale;
    uint64_t sv_bl_scale;
    int set_dimming_dyn_ctrl;
    uint64_t dimming_dyn_ctrl;
    int set_msm_early_ept_hint;
    uint64_t msm_early_ept_offset_ms;
    int set_msm_expected_present_hint;
    uint64_t msm_expected_present_offset_ms;
    uint64_t msm_expected_present_frame_interval_ns;
    int set_msm_display_early_wakeup;
    int set_connector_roi_full;
    int set_crtc_roi_full;
    int set_crtc_dim_layer_clear;
    int set_crtc_idle_pc_state;
    uint64_t crtc_idle_pc_state;
    int set_crtc_vm_request_state;
    uint64_t crtc_vm_request_state;
    int set_crtc_vm_request_state_on_target;
    uint64_t crtc_vm_request_state_target;
    int set_crtc_frame_data_fb;
    int set_brightness;
    uint64_t brightness;
    int set_plane_src_config;
    uint64_t plane_src_config;
    int set_plane_input_fence;
    uint64_t plane_input_fence;
    int set_demura_panel_id_clone;
    int set_crtc_panel_feature_reset;
    uint32_t crtc_panel_feature_reset_mask;
    int no_allow_modeset;
    int pre_disable;
    int pre_null_commit;
    int pre_null_test_only;
    int pre_null_event_read;
    int pre_null_unset_all_planes;
    int main_test_only_only;
    int set_stock_poweron_fences;
    int set_stock_poweron_fence_offsets;
    int register_msm_events;
    int register_stock_hw_events;
    int register_sdm_display_events;
    int queue_wait_vblank_events;
};

// @ref LLP 0120#d3-display-up-per-lane — vendor _sde_crtc_set_frame_data_buffers copies a 16-byte {count, fb_ids[3]} user struct.
struct expose_sde_frame_data_buffers {
    uint32_t count;
    uint32_t fb_ids[3];
};

// @ref LLP 0120#d3-display-up-per-lane - stock SDM PowerOn passes a 136-byte SyncPoints payload through CRTC output_fence_offset.
struct expose_sde_sync_point {
    uint32_t flags;
    uint32_t reserved0;
    uint64_t reserved1;
    uint64_t reserved2;
    uint64_t reserved3;
};

struct expose_sde_sync_points {
    uint32_t count;
    uint32_t reserved0;
    struct expose_sde_sync_point points[4];
};

_Static_assert(sizeof(struct expose_sde_sync_points) == 136,
    "stock SyncPoints payload size changed");

static uint64_t drm_prepare_stock_poweron_sync_points(
        struct expose_sde_sync_points *sync_points) {
    memset(sync_points, 0, sizeof(*sync_points));
    sync_points->count = 1;
    sync_points->points[0].flags = 3;
    return (uint64_t)(uintptr_t)sync_points;
}

struct expose_msm_early_ept_hint {
    uint64_t ept_ns;
    uint64_t reserved0;
    uint32_t connector_id;
    uint32_t reserved1;
};

struct expose_msm_expected_present_hint {
    uint64_t expected_present_time_ns;
    uint64_t frame_interval_ns;
    uint32_t display_id;
    uint32_t type;
};

_Static_assert(sizeof(struct expose_msm_expected_present_hint) == 24,
    "stock NotifyExpectedPresent ioctl payload size changed");

struct expose_msm_display_early_wakeup_item {
    uint32_t enable;
    uint32_t display_id;
};

struct expose_msm_display_early_wakeup_req {
    uint64_t items_ptr;
    uint32_t count;
    uint32_t reserved0;
};

_Static_assert(sizeof(struct expose_msm_display_early_wakeup_req) == 16,
    "stock display early wakeup ioctl payload size changed");

// @ref LLP 0120#d3-display-up-per-lane - downstream msm_drm exposes custom CRTC/panel event registration through vendor ioctls 0x41/0x42.
struct expose_msm_event_req {
    uint32_t object_id;
    uint32_t object_type;
    uint32_t event;
    uint32_t reserved0;
    uint64_t client_context;
    uint32_t index;
    uint32_t reserved1;
};

struct expose_msm_event_candidate {
    uint32_t object_id;
    uint32_t object_type;
    uint32_t event;
    const char *name;
};

static const char *drm_msm_event_name(uint32_t event) {
    switch (event) {
        case EXPOSE_DRM_EVENT_HISTOGRAM:
            return "histogram";
        case EXPOSE_DRM_EVENT_AD_BACKLIGHT:
            return "ad_backlight";
        case EXPOSE_DRM_EVENT_CRTC_POWER:
            return "crtc_power";
        case EXPOSE_DRM_EVENT_SYS_BACKLIGHT:
            return "sys_backlight";
        case EXPOSE_DRM_EVENT_SDE_POWER:
            return "sde_power";
        case EXPOSE_DRM_EVENT_IDLE_NOTIFY:
            return "idle_notify";
        case EXPOSE_DRM_EVENT_PANEL_DEAD:
            return "panel_dead";
        case EXPOSE_DRM_EVENT_HW_RECOVERY:
            return "hw_recovery";
        case EXPOSE_DRM_EVENT_MMRM:
            return "mmrm";
        case EXPOSE_DRM_EVENT_BACKLIGHT:
            return "backlight";
        case EXPOSE_DRM_EVENT_VM_RELEASE:
            return "vm_release";
        case EXPOSE_DRM_EVENT_OPR:
            return "opr";
        case EXPOSE_DRM_EVENT_MISR:
            return "misr";
        case EXPOSE_DRM_EVENT_FRAME_DONE:
            return "frame_done";
        case EXPOSE_DRM_EVENT_ART_DONE:
            return "art_done";
        case EXPOSE_DRM_EVENT_COPR_STATUS:
            return "copr_status";
        case EXPOSE_DRM_EVENT_VM_RECLAIM:
            return "vm_reclaim";
        default:
            return "unknown";
    }
}

static int drm_msm_event_ioctl(int fd, unsigned long request,
        const char *phase, const char *action, uint32_t object_id,
        uint32_t object_type, uint32_t event, const char *name,
        uint64_t client_context) {
    struct expose_msm_event_req req;
    int ret;
    int saved_errno;

    memset(&req, 0, sizeof(req));
    req.object_id = object_id;
    req.object_type = object_type;
    req.event = event;
    req.client_context = client_context;

    ret = ioctl(fd, request, &req);
    saved_errno = ret == 0 ? 0 : errno;
    kmsgf("event=payload_msm_event_%s phase=%s obj=%s id=%u event=0x%x name=%s ctx=%llu ret=%d errno=%d index=%u",
        action, phase, drm_object_type_name(object_type), object_id, event,
        name, (unsigned long long)client_context, ret, saved_errno,
        req.index);
    payload_acm_markerf("event=payload_msm_event_%s phase=%s obj=%s id=%u ev=0x%x name=%s ret=%d errno=%d index=%u",
        action, phase, drm_object_type_name(object_type), object_id, event,
        name, ret, saved_errno, req.index);
    payload_hid_markerf("msm_evt_%s %s id=%u ev=%s ret=%d err=%d",
        action, drm_object_type_name(object_type), object_id, name, ret,
        saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_msm_event_%s phase=%s obj=%s id=%u ev=0x%x name=%s ret=%d errno=%d index=%u",
        action, phase, drm_object_type_name(object_type), object_id, event,
        name, ret, saved_errno, req.index);
#endif
    if (ret != 0) {
        errno = saved_errno;
        return -1;
    }
    return 0;
}

static void drm_msm_register_event_candidates(int fd, const char *phase,
        const struct expose_msm_event_candidate *candidates,
        size_t count, uint32_t connector_id, uint32_t crtc_id) {
    size_t i;
    uint32_t ok = 0;

    for (i = 0; i < count; i++) {
        uint64_t context = 0x4558544500000000ULL | (uint64_t)(i + 1U);

        if (drm_msm_event_ioctl(fd, EXPOSE_MSM_IOCTL_REGISTER_EVENT,
                    phase, "register", candidates[i].object_id,
                    candidates[i].object_type, candidates[i].event,
                    candidates[i].name, context) == 0) {
            ok++;
        }
    }
    kmsgf("event=payload_msm_event_register_summary phase=%s attempted=%zu ok=%u conn=%u crtc=%u",
        phase, count, ok, connector_id, crtc_id);
    payload_acm_markerf("event=payload_msm_event_register_summary phase=%s attempted=%zu ok=%u conn=%u crtc=%u",
        phase, count, ok, connector_id, crtc_id);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_msm_event_register_summary phase=%s attempted=%zu ok=%u",
        phase, count, ok);
#endif
}

static void drm_msm_register_target_events(int fd, const char *phase,
        uint32_t connector_id, uint32_t crtc_id, int stock_hw_events,
        int sdm_display_events) {
    const struct expose_msm_event_candidate candidates[] = {
        { crtc_id, DRM_MODE_OBJECT_CRTC, EXPOSE_DRM_EVENT_CRTC_POWER, "crtc_power" },
        { crtc_id, DRM_MODE_OBJECT_CRTC, EXPOSE_DRM_EVENT_SDE_POWER, "sde_power" },
        { crtc_id, DRM_MODE_OBJECT_CRTC, EXPOSE_DRM_EVENT_IDLE_NOTIFY, "idle_notify" },
        { crtc_id, DRM_MODE_OBJECT_CRTC, EXPOSE_DRM_EVENT_HISTOGRAM, "histogram" },
        { connector_id, DRM_MODE_OBJECT_CONNECTOR, EXPOSE_DRM_EVENT_PANEL_DEAD, "panel_dead" },
        { connector_id, DRM_MODE_OBJECT_CONNECTOR, EXPOSE_DRM_EVENT_AD_BACKLIGHT, "ad_backlight" },
        { connector_id, DRM_MODE_OBJECT_CONNECTOR, EXPOSE_DRM_EVENT_SYS_BACKLIGHT, "sys_backlight" },
    };
    const struct expose_msm_event_candidate stock_candidates[] = {
        { connector_id, DRM_MODE_OBJECT_CONNECTOR, EXPOSE_DRM_EVENT_HW_RECOVERY, "hw_recovery" },
        { crtc_id, DRM_MODE_OBJECT_CRTC, EXPOSE_DRM_EVENT_MMRM, "mmrm" },
        { crtc_id, DRM_MODE_OBJECT_CRTC, EXPOSE_DRM_EVENT_VM_RELEASE, "vm_release" },
        { crtc_id, DRM_MODE_OBJECT_CRTC, EXPOSE_DRM_EVENT_VM_RECLAIM, "vm_reclaim" },
        { crtc_id, DRM_MODE_OBJECT_CRTC, EXPOSE_DRM_EVENT_COPR_STATUS, "copr_status" },
    };
    const struct expose_msm_event_candidate sdm_display_candidates[] = {
        { crtc_id, DRM_MODE_OBJECT_CRTC, EXPOSE_DRM_EVENT_OPR, "opr" },
        { connector_id, DRM_MODE_OBJECT_CONNECTOR, EXPOSE_DRM_EVENT_MISR, "misr" },
        { connector_id, DRM_MODE_OBJECT_CONNECTOR, EXPOSE_DRM_EVENT_BACKLIGHT, "backlight" },
        { crtc_id, DRM_MODE_OBJECT_CRTC, EXPOSE_DRM_EVENT_FRAME_DONE, "frame_done" },
        { crtc_id, DRM_MODE_OBJECT_CRTC, EXPOSE_DRM_EVENT_ART_DONE, "art_done" },
        { crtc_id, DRM_MODE_OBJECT_CRTC, EXPOSE_DRM_EVENT_COPR_STATUS, "copr_status" },
    };

    drm_msm_register_event_candidates(fd, phase, candidates,
        sizeof(candidates) / sizeof(candidates[0]), connector_id, crtc_id);
    if (stock_hw_events) {
        // @ref LLP 0120#d3-display-up-per-lane - stock HWEventsDRM registers hw_recovery/MMRM/VM events beyond the minimal downstream event set.
        drm_msm_register_event_candidates(fd, "target-stock-hwevents",
            stock_candidates,
            sizeof(stock_candidates) / sizeof(stock_candidates[0]),
            connector_id, crtc_id);
    }
    if (sdm_display_events) {
        // @ref LLP 0120#d3-display-up-per-lane - stock DisplayEventIntfImpl::EnablePPEvent maps SDM display events to downstream msm event IDs before SetPPConfig.
        drm_msm_register_event_candidates(fd, "target-sdm-display-events",
            sdm_display_candidates,
            sizeof(sdm_display_candidates) /
                sizeof(sdm_display_candidates[0]),
            connector_id, crtc_id);
    }
}

// @ref LLP 0120#d3-display-up-per-lane - stock HWEventsDRM::RegisterVSync queues DRM_IOCTL_WAIT_VBLANK with EVENT and the CRTC index bits set.
static int drm_queue_wait_vblank_event(int fd, const char *phase,
        uint32_t crtc_id) {
    union drm_wait_vblank vblank;
    uint32_t crtc_index = 0;
    uint32_t req_type;
    unsigned long signal;
    int ret;
    int saved_errno;

    if (drm_find_crtc_index_by_id(fd, crtc_id, &crtc_index) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_wait_vblank_index_failed phase=%s crtc=%u errno=%d",
            phase, crtc_id, saved_errno);
        payload_acm_markerf("event=payload_drm_wait_vblank_index_failed phase=%s crtc=%u errno=%d",
            phase, crtc_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_wait_vblank_index_failed phase=%s crtc=%u errno=%d",
            phase, crtc_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }

    memset(&vblank, 0, sizeof(vblank));
    req_type = _DRM_VBLANK_RELATIVE | _DRM_VBLANK_EVENT |
        (crtc_index << _DRM_VBLANK_HIGH_CRTC_SHIFT);
    signal = (unsigned long)(0x4558545600000000ULL |
        ((uint64_t)crtc_index << 32) | (uint64_t)crtc_id);
    vblank.request.type = req_type;
    vblank.request.sequence = 1;
    vblank.request.signal = signal;

    ret = ioctl(fd, DRM_IOCTL_WAIT_VBLANK, &vblank);
    saved_errno = ret == 0 ? 0 : errno;
    kmsgf("event=payload_drm_wait_vblank phase=%s crtc=%u crtc_index=%u req_type=0x%x req_sequence=1 signal=%llu ret=%d errno=%d reply_type=0x%x reply_sequence=%u reply_sec=%ld reply_usec=%ld",
        phase, crtc_id, crtc_index, req_type, (unsigned long long)signal,
        ret, saved_errno, vblank.reply.type, vblank.reply.sequence,
        (long)vblank.reply.tval_sec, (long)vblank.reply.tval_usec);
    payload_acm_markerf("event=payload_drm_wait_vblank phase=%s crtc=%u idx=%u type=0x%x ret=%d errno=%d reply_seq=%u",
        phase, crtc_id, crtc_index, req_type, ret, saved_errno,
        vblank.reply.sequence);
    payload_hid_markerf("wait_vblank %s crtc=%u idx=%u ret=%d err=%d",
        phase, crtc_id, crtc_index, ret, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_wait_vblank phase=%s crtc=%u idx=%u type=0x%x ret=%d errno=%d reply_seq=%u",
        phase, crtc_id, crtc_index, req_type, ret, saved_errno,
        vblank.reply.sequence);
#endif
    if (ret != 0) {
        errno = saved_errno;
        return -1;
    }
    return 0;
}

struct drm_vblank_sequence_sample {
    uint32_t sequence;
    long timestamp_sec;
    long timestamp_usec;
};

static int drm_vblank_request_type_for_pipe(uint32_t pipe,
        uint32_t *request_type_out) {
    uint32_t max_high_crtc =
        _DRM_VBLANK_HIGH_CRTC_MASK >> _DRM_VBLANK_HIGH_CRTC_SHIFT;
    uint32_t request_type = _DRM_VBLANK_RELATIVE;

    if (pipe > max_high_crtc) {
        errno = ERANGE;
        return -1;
    }
    if (pipe == 1) {
        request_type |= _DRM_VBLANK_SECONDARY;
    } else if (pipe > 1) {
        request_type |=
            (pipe << _DRM_VBLANK_HIGH_CRTC_SHIFT) &
            _DRM_VBLANK_HIGH_CRTC_MASK;
    }
    *request_type_out = request_type;
    return 0;
}

static int drm_query_vblank_sequence(int fd, uint32_t request_type,
        struct drm_vblank_sequence_sample *sample_out) {
    union drm_wait_vblank vblank;
    int saved_errno;

    memset(&vblank, 0, sizeof(vblank));
    vblank.request.type = request_type;
    vblank.request.sequence = 0;
    if (ioctl(fd, DRM_IOCTL_WAIT_VBLANK, &vblank) != 0) {
        saved_errno = errno;
        memset(sample_out, 0, sizeof(*sample_out));
        errno = saved_errno;
        return -1;
    }

    sample_out->sequence = vblank.reply.sequence;
    sample_out->timestamp_sec = (long)vblank.reply.tval_sec;
    sample_out->timestamp_usec = (long)vblank.reply.tval_usec;
    return 0;
}

static void drm_msm_drain_events(int fd, const char *phase, int timeout_ms,
        int max_events) {
    struct pollfd pfd;
    unsigned char buffer[512];
    int old_flags;
    int restore_flags = 0;
    int events = 0;
    int polls = 0;
    int done = 0;

    old_flags = fcntl(fd, F_GETFL, 0);
    if (old_flags >= 0 && (old_flags & O_NONBLOCK) == 0 &&
            fcntl(fd, F_SETFL, old_flags | O_NONBLOCK) == 0) {
        restore_flags = 1;
    }

    while (!done && events < max_events) {
        int ret;
        int wait_ms = events == 0 ? timeout_ms : 0;

        memset(&pfd, 0, sizeof(pfd));
        pfd.fd = fd;
        pfd.events = POLLIN;
        ret = poll(&pfd, 1, wait_ms);
        polls++;
        if (ret < 0) {
            int saved_errno = errno;

            if (saved_errno == EINTR) {
                continue;
            }
            kmsgf("event=payload_msm_event_poll_failed phase=%s errno=%d events=%d",
                phase, saved_errno, events);
            payload_acm_markerf("event=payload_msm_event_poll_failed phase=%s errno=%d events=%d",
                phase, saved_errno, events);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_msm_event_poll_failed phase=%s errno=%d events=%d",
                phase, saved_errno, events);
#endif
            done = 1;
        } else if (ret == 0) {
            done = 1;
        } else if ((pfd.revents & (POLLERR | POLLHUP | POLLNVAL)) != 0) {
            kmsgf("event=payload_msm_event_poll_status phase=%s revents=0x%x events=%d",
                phase, pfd.revents, events);
            payload_acm_markerf("event=payload_msm_event_poll_status phase=%s revents=0x%x events=%d",
                phase, pfd.revents, events);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_msm_event_poll_status phase=%s revents=0x%x events=%d",
                phase, pfd.revents, events);
#endif
            if ((pfd.revents & POLLIN) == 0) {
                done = 1;
            }
        }

        while (!done && (pfd.revents & POLLIN) != 0 && events < max_events) {
            ssize_t read_len;
            size_t offset = 0;

            read_len = read(fd, buffer, sizeof(buffer));
            if (read_len < 0) {
                int saved_errno = errno;

                if (saved_errno != EAGAIN && saved_errno != EWOULDBLOCK &&
                        saved_errno != EINTR) {
                    kmsgf("event=payload_msm_event_read_failed phase=%s errno=%d events=%d",
                        phase, saved_errno, events);
                    payload_acm_markerf("event=payload_msm_event_read_failed phase=%s errno=%d events=%d",
                        phase, saved_errno, events);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                    pmsg_markerf("event=payload_msm_event_read_failed phase=%s errno=%d events=%d",
                        phase, saved_errno, events);
#endif
                }
                done = 1;
                break;
            }
            if (read_len == 0) {
                done = 1;
                break;
            }

            while (offset + sizeof(struct drm_event) <= (size_t)read_len &&
                    events < max_events) {
                struct drm_event base;
                struct expose_msm_event_req info;
                char first_hex[65];
                uint32_t data_len = 0;
                uint32_t length;
                size_t take;

                memcpy(&base, buffer + offset, sizeof(base));
                length = base.length;
                if (length < sizeof(base) ||
                        offset + (size_t)length > (size_t)read_len) {
                    take = (size_t)read_len - offset;
                    if (take > 32) {
                        take = 32;
                    }
                    bytes_to_hex(buffer + offset, take, first_hex,
                        sizeof(first_hex));
                    kmsgf("event=payload_msm_event_bad_record phase=%s offset=%zu read=%zd type=0x%x len=%u first=%s",
                        phase, offset, read_len, base.type, length, first_hex);
                    payload_acm_markerf("event=payload_msm_event_bad_record phase=%s off=%zu read=%zd type=0x%x len=%u first=%s",
                        phase, offset, read_len, base.type, length, first_hex);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                    pmsg_markerf("event=payload_msm_event_bad_record phase=%s off=%zu type=0x%x len=%u first=%s",
                        phase, offset, base.type, length, first_hex);
#endif
                    done = 1;
                    break;
                }

                memset(&info, 0, sizeof(info));
                if (length >= sizeof(base) + sizeof(info)) {
                    memcpy(&info, buffer + offset + sizeof(base),
                        sizeof(info));
                    data_len = length - (uint32_t)(sizeof(base) + sizeof(info));
                } else if (length > sizeof(base)) {
                    data_len = length - (uint32_t)sizeof(base);
                }
                take = length;
                if (take > 32) {
                    take = 32;
                }
                bytes_to_hex(buffer + offset, take, first_hex,
                    sizeof(first_hex));
                if (base.type == DRM_EVENT_VBLANK &&
                        length >= sizeof(struct drm_event_vblank)) {
                    struct drm_event_vblank event_vblank;

                    memcpy(&event_vblank, buffer + offset,
                        sizeof(event_vblank));
                    kmsgf("event=payload_drm_wait_vblank_read phase=%s idx=%d type=0x%x len=%u user=%llu sequence=%u crtc=%u tv=%u.%06u first=%s",
                        phase, events, base.type, length,
                        (unsigned long long)event_vblank.user_data,
                        event_vblank.sequence, event_vblank.crtc_id,
                        event_vblank.tv_sec, event_vblank.tv_usec,
                        first_hex);
                    payload_acm_markerf("event=payload_drm_wait_vblank_read phase=%s idx=%d len=%u user=%llu seq=%u crtc=%u",
                        phase, events, length,
                        (unsigned long long)event_vblank.user_data,
                        event_vblank.sequence, event_vblank.crtc_id);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                    pmsg_markerf("event=payload_drm_wait_vblank_read phase=%s idx=%d len=%u user=%llu seq=%u crtc=%u",
                        phase, events, length,
                        (unsigned long long)event_vblank.user_data,
                        event_vblank.sequence, event_vblank.crtc_id);
#endif
                }
                kmsgf("event=payload_msm_event_read phase=%s idx=%d type=0x%x len=%u info_obj=%u info_type=%s info_event=0x%x info_name=%s ctx=%llu index=%u data_len=%u first=%s",
                    phase, events, base.type, length, info.object_id,
                    drm_object_type_name(info.object_type), info.event,
                    drm_msm_event_name(info.event),
                    (unsigned long long)info.client_context, info.index,
                    data_len, first_hex);
                payload_acm_markerf("event=payload_msm_event_read phase=%s idx=%d type=0x%x len=%u obj=%u objtype=%s ev=0x%x name=%s ctx=%llu index=%u data=%u first=%s",
                    phase, events, base.type, length, info.object_id,
                    drm_object_type_name(info.object_type), info.event,
                    drm_msm_event_name(info.event),
                    (unsigned long long)info.client_context, info.index,
                    data_len, first_hex);
                payload_hid_markerf("msm_evt_read %s idx=%d t=0x%x ev=%s",
                    phase, events, base.type, drm_msm_event_name(info.event));
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=payload_msm_event_read phase=%s idx=%d type=0x%x len=%u obj=%u ev=0x%x name=%s ctx=%llu data=%u first=%s",
                    phase, events, base.type, length, info.object_id,
                    info.event, drm_msm_event_name(info.event),
                    (unsigned long long)info.client_context, data_len,
                    first_hex);
#endif
                offset += length;
                events++;
            }
            if (offset + sizeof(struct drm_event) > (size_t)read_len) {
                break;
            }
        }
    }

    kmsgf("event=payload_msm_event_drain phase=%s timeout_ms=%d max=%d polls=%d events=%d",
        phase, timeout_ms, max_events, polls, events);
    payload_acm_markerf("event=payload_msm_event_drain phase=%s timeout_ms=%d max=%d polls=%d events=%d",
        phase, timeout_ms, max_events, polls, events);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_msm_event_drain phase=%s timeout_ms=%d max=%d polls=%d events=%d",
        phase, timeout_ms, max_events, polls, events);
#endif

    if (restore_flags) {
        (void)fcntl(fd, F_SETFL, old_flags);
    }
}

// @ref LLP 0120#d3-display-up-per-lane - MSM_EARLY_EPT takes a future monotonic EPT timestamp immediately before the real RM commit.
static int drm_msm_early_ept_hint(int fd, uint32_t connector_id,
        uint64_t offset_ms, const char *phase) {
    struct expose_msm_early_ept_hint hint;
    struct timespec now;
    uint64_t now_ns;
    uint64_t offset_ns;
    int ret;
    int saved_errno;

    memset(&hint, 0, sizeof(hint));
    if (clock_gettime(CLOCK_MONOTONIC, &now) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_msm_early_ept_clock_failed phase=%s errno=%d",
            phase, saved_errno);
        payload_acm_markerf("event=payload_msm_early_ept_clock_failed phase=%s errno=%d",
            phase, saved_errno);
        payload_hid_markerf("early_ept_clock_fail errno=%d", saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_msm_early_ept_clock_failed phase=%s errno=%d",
            phase, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }

    now_ns = (uint64_t)now.tv_sec * 1000000000ULL + (uint64_t)now.tv_nsec;
    offset_ns = offset_ms * 1000000ULL;
    hint.ept_ns = now_ns + offset_ns;
    hint.connector_id = connector_id;

    ret = ioctl(fd, EXPOSE_MSM_IOCTL_DISPLAY_EARLY_EPT, &hint);
    saved_errno = errno;
    kmsgf("event=payload_msm_early_ept_hint phase=%s conn=%u offset_ms=%llu now_ns=%llu ept_ns=%llu ret=%d errno=%d",
        phase, connector_id, (unsigned long long)offset_ms,
        (unsigned long long)now_ns, (unsigned long long)hint.ept_ns, ret,
        ret == 0 ? 0 : saved_errno);
    payload_acm_markerf("event=payload_msm_early_ept_hint phase=%s conn=%u offset_ms=%llu ept_ns=%llu ret=%d errno=%d",
        phase, connector_id, (unsigned long long)offset_ms,
        (unsigned long long)hint.ept_ns, ret, ret == 0 ? 0 : saved_errno);
    payload_hid_markerf("early_ept phase=%s conn=%u off=%llu ret=%d err=%d",
        phase, connector_id, (unsigned long long)offset_ms, ret,
        ret == 0 ? 0 : saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_msm_early_ept_hint phase=%s conn=%u offset_ms=%llu ret=%d errno=%d",
        phase, connector_id, (unsigned long long)offset_ms, ret,
        ret == 0 ? 0 : saved_errno);
#endif
    if (ret != 0) {
        errno = saved_errno;
        return -1;
    }
    return 0;
}

// @ref LLP 0120#d3-display-up-per-lane - stock HWDeviceDRM::NotifyExpectedPresent sends msm_drm ioctl 0x40186486 with display id, frame interval, and type 70.
static int drm_msm_expected_present_hint(int fd, uint32_t display_id,
        uint64_t offset_ms, uint64_t frame_interval_ns,
        const char *phase) {
    struct expose_msm_expected_present_hint hint;
    struct timespec now;
    uint64_t now_ns;
    uint64_t offset_ns;
    int ret;
    int saved_errno;

    memset(&hint, 0, sizeof(hint));
    if (clock_gettime(CLOCK_MONOTONIC, &now) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_msm_expected_present_clock_failed phase=%s errno=%d",
            phase, saved_errno);
        payload_acm_markerf("event=payload_msm_expected_present_clock_failed phase=%s errno=%d",
            phase, saved_errno);
        payload_hid_markerf("expected_present_clock_fail errno=%d",
            saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_msm_expected_present_clock_failed phase=%s errno=%d",
            phase, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }

    now_ns = (uint64_t)now.tv_sec * 1000000000ULL + (uint64_t)now.tv_nsec;
    offset_ns = offset_ms * 1000000ULL;
    hint.expected_present_time_ns = now_ns + offset_ns;
    hint.frame_interval_ns = frame_interval_ns;
    hint.display_id = display_id;
    hint.type = 70;

    ret = ioctl(fd, EXPOSE_MSM_IOCTL_DISPLAY_EARLY_EPT, &hint);
    saved_errno = ret == 0 ? 0 : errno;
    kmsgf("event=payload_msm_expected_present_hint phase=%s display=%u offset_ms=%llu now_ns=%llu ept_ns=%llu interval_ns=%llu type=%u req=0x%lx ret=%d errno=%d",
        phase, display_id, (unsigned long long)offset_ms,
        (unsigned long long)now_ns,
        (unsigned long long)hint.expected_present_time_ns,
        (unsigned long long)hint.frame_interval_ns, hint.type,
        (unsigned long)EXPOSE_MSM_IOCTL_DISPLAY_EARLY_EPT, ret,
        saved_errno);
    payload_acm_markerf("event=payload_msm_expected_present_hint phase=%s display=%u offset_ms=%llu ept_ns=%llu interval_ns=%llu type=%u ret=%d errno=%d",
        phase, display_id, (unsigned long long)offset_ms,
        (unsigned long long)hint.expected_present_time_ns,
        (unsigned long long)hint.frame_interval_ns, hint.type, ret,
        saved_errno);
    payload_hid_markerf("expected_present phase=%s display=%u off=%llu int=%llu ret=%d err=%d",
        phase, display_id, (unsigned long long)offset_ms,
        (unsigned long long)frame_interval_ns, ret, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_msm_expected_present_hint phase=%s display=%u offset_ms=%llu interval_ns=%llu type=%u ret=%d errno=%d",
        phase, display_id, (unsigned long long)offset_ms,
        (unsigned long long)frame_interval_ns, hint.type, ret,
        saved_errno);
#endif
    if (ret != 0) {
        errno = saved_errno;
        return -1;
    }
    return 0;
}

// @ref LLP 0120#d3-display-up-per-lane - stock HWDeviceDRM::DisplayEarlyWakeUp issues private msm_drm ioctl 0x40106485 with a single CRTC display id.
static int drm_msm_display_early_wakeup(int fd, uint32_t display_id,
        const char *phase) {
    struct expose_msm_display_early_wakeup_item item;
    struct expose_msm_display_early_wakeup_req req;
    int ret;
    int saved_errno;

    memset(&item, 0, sizeof(item));
    memset(&req, 0, sizeof(req));
    item.enable = 1;
    item.display_id = display_id;
    req.items_ptr = (uint64_t)(uintptr_t)&item;
    req.count = 1;

    ret = ioctl(fd, EXPOSE_MSM_IOCTL_DISPLAY_EARLY_WAKEUP, &req);
    saved_errno = ret == 0 ? 0 : errno;
    kmsgf("event=payload_msm_display_early_wakeup phase=%s display=%u enable=%u count=%u req=0x%lx ret=%d errno=%d",
        phase, display_id, item.enable, req.count,
        (unsigned long)EXPOSE_MSM_IOCTL_DISPLAY_EARLY_WAKEUP, ret,
        saved_errno);
    payload_acm_markerf("event=payload_msm_display_early_wakeup phase=%s display=%u enable=%u count=%u ret=%d errno=%d",
        phase, display_id, item.enable, req.count, ret, saved_errno);
    payload_hid_markerf("early_wakeup phase=%s display=%u ret=%d err=%d",
        phase, display_id, ret, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_msm_display_early_wakeup phase=%s display=%u ret=%d errno=%d",
        phase, display_id, ret, saved_errno);
#endif
    if (ret != 0) {
        errno = saved_errno;
        return -1;
    }
    return 0;
}

// @ref LLP 0120#d3-display-up-per-lane - SDM PowerOn requests CRTC/connector fences around NullCommit and waits for the cached retire path.
static void drm_wait_and_close_stock_fence(const char *phase,
        const char *name, uint32_t request_index, int64_t fence_fd) {
    struct pollfd pfd;
    int ret;
    int saved_errno;

    if (fence_fd < 0 || fence_fd > INT_MAX) {
        kmsgf("event=payload_drm_stock_poweron_fence_wait phase=%s name=%s request=%u fd=%lld result=no_fd",
            phase, name, request_index, (long long)fence_fd);
        payload_acm_markerf("event=payload_drm_stock_poweron_fence_wait phase=%s name=%s req=%u fd=%lld result=no_fd",
            phase, name, request_index, (long long)fence_fd);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_stock_poweron_fence_wait phase=%s name=%s req=%u fd=%lld result=no_fd",
            phase, name, request_index, (long long)fence_fd);
#endif
        return;
    }

    memset(&pfd, 0, sizeof(pfd));
    pfd.fd = (int)fence_fd;
    pfd.events = POLLIN;
    ret = poll(&pfd, 1, EXPOSE_DRM_STOCK_FENCE_WAIT_MS);
    saved_errno = ret < 0 ? errno : 0;
    kmsgf("event=payload_drm_stock_poweron_fence_wait phase=%s name=%s request=%u fd=%lld timeout_ms=%d ret=%d errno=%d revents=0x%x",
        phase, name, request_index, (long long)fence_fd,
        EXPOSE_DRM_STOCK_FENCE_WAIT_MS, ret, saved_errno, pfd.revents);
    payload_acm_markerf("event=payload_drm_stock_poweron_fence_wait phase=%s name=%s req=%u fd=%lld ret=%d errno=%d revents=0x%x",
        phase, name, request_index, (long long)fence_fd, ret, saved_errno,
        pfd.revents);
    payload_hid_markerf("stock_fence phase=%s name=%s ret=%d err=%d",
        phase, name, ret, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_stock_poweron_fence_wait phase=%s name=%s req=%u fd=%lld ret=%d errno=%d revents=0x%x",
        phase, name, request_index, (long long)fence_fd, ret, saved_errno,
        pfd.revents);
#endif
    (void)close((int)fence_fd);
}

// @ref LLP 0120#d3-display-up-per-lane - corrected RM starts from a partially attached CRTC/plane state, so test a clean off/on KMS sequence.
static int drm_atomic_disable_target(int fd, uint32_t connector_id,
        uint32_t crtc_id, uint32_t plane_id, uint32_t request_index) {
    struct drm_mode_atomic atomic;
    uint32_t conn_crtc_id = 0;
    uint32_t crtc_mode_id = 0;
    uint32_t crtc_active = 0;
    uint32_t plane_fb_id = 0;
    uint32_t plane_crtc_id = 0;
    uint32_t plane_src_x = 0;
    uint32_t plane_src_y = 0;
    uint32_t plane_src_w = 0;
    uint32_t plane_src_h = 0;
    uint32_t plane_crtc_x = 0;
    uint32_t plane_crtc_y = 0;
    uint32_t plane_crtc_w = 0;
    uint32_t plane_crtc_h = 0;
    uint32_t objs[3];
    uint32_t counts[3];
    uint32_t props[16];
    uint64_t values[16];
    uint32_t crtc_prop_offset;
    uint32_t plane_prop_offset;
    int ret;
    int saved_errno;

    kmsgf("event=payload_drm_predisable_begin request=%u connector=%u crtc=%u plane=%u",
        request_index, connector_id, crtc_id, plane_id);
    payload_acm_markerf("event=payload_drm_predisable_begin req=%u conn=%u crtc=%u plane=%u",
        request_index, connector_id, crtc_id, plane_id);
    payload_hid_markerf("predisable_begin req=%u conn=%u crtc=%u plane=%u",
        request_index, connector_id, crtc_id, plane_id);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_predisable_begin req=%u conn=%u crtc=%u plane=%u",
        request_index, connector_id, crtc_id, plane_id);
#endif

    if (drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                "CRTC_ID", &conn_crtc_id, 0) != 0 ||
            drm_find_property(fd, crtc_id, DRM_MODE_OBJECT_CRTC,
                "MODE_ID", &crtc_mode_id, 0) != 0 ||
            drm_find_property(fd, crtc_id, DRM_MODE_OBJECT_CRTC,
                "ACTIVE", &crtc_active, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "FB_ID", &plane_fb_id, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "CRTC_ID", &plane_crtc_id, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "SRC_X", &plane_src_x, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "SRC_Y", &plane_src_y, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "SRC_W", &plane_src_w, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "SRC_H", &plane_src_h, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "CRTC_X", &plane_crtc_x, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "CRTC_Y", &plane_crtc_y, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "CRTC_W", &plane_crtc_w, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "CRTC_H", &plane_crtc_h, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_predisable_props_failed conn=%u crtc=%u plane=%u errno=%d",
            connector_id, crtc_id, plane_id, saved_errno);
        payload_acm_markerf("event=payload_drm_predisable_props_failed conn=%u crtc=%u plane=%u errno=%d",
            connector_id, crtc_id, plane_id, saved_errno);
        payload_hid_markerf("predisable_props_fail errno=%d", saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_predisable_props_failed errno=%d", saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }

    objs[0] = connector_id;
    counts[0] = 1;
    props[0] = conn_crtc_id;
    values[0] = 0;

    crtc_prop_offset = counts[0];
    objs[1] = crtc_id;
    counts[1] = 2;
    props[crtc_prop_offset] = crtc_mode_id;
    values[crtc_prop_offset] = 0;
    props[crtc_prop_offset + 1] = crtc_active;
    values[crtc_prop_offset + 1] = 0;

    plane_prop_offset = crtc_prop_offset + counts[1];
    objs[2] = plane_id;
    counts[2] = 10;
    props[plane_prop_offset] = plane_fb_id;
    values[plane_prop_offset] = 0;
    props[plane_prop_offset + 1] = plane_crtc_id;
    values[plane_prop_offset + 1] = 0;
    props[plane_prop_offset + 2] = plane_src_x;
    values[plane_prop_offset + 2] = 0;
    props[plane_prop_offset + 3] = plane_src_y;
    values[plane_prop_offset + 3] = 0;
    props[plane_prop_offset + 4] = plane_src_w;
    values[plane_prop_offset + 4] = 0;
    props[plane_prop_offset + 5] = plane_src_h;
    values[plane_prop_offset + 5] = 0;
    props[plane_prop_offset + 6] = plane_crtc_x;
    values[plane_prop_offset + 6] = 0;
    props[plane_prop_offset + 7] = plane_crtc_y;
    values[plane_prop_offset + 7] = 0;
    props[plane_prop_offset + 8] = plane_crtc_w;
    values[plane_prop_offset + 8] = 0;
    props[plane_prop_offset + 9] = plane_crtc_h;
    values[plane_prop_offset + 9] = 0;

    memset(&atomic, 0, sizeof(atomic));
    atomic.flags = DRM_MODE_ATOMIC_ALLOW_MODESET;
    atomic.count_objs = 3;
    atomic.objs_ptr = (uint64_t)(uintptr_t)objs;
    atomic.count_props_ptr = (uint64_t)(uintptr_t)counts;
    atomic.props_ptr = (uint64_t)(uintptr_t)props;
    atomic.prop_values_ptr = (uint64_t)(uintptr_t)values;

    ret = ioctl(fd, DRM_IOCTL_MODE_ATOMIC, &atomic);
    saved_errno = errno;
    kmsgf("event=payload_drm_predisable_result request=%u flags=0x%x ret=%d errno=%d connector=%u crtc=%u plane=%u",
        request_index, atomic.flags, ret, ret == 0 ? 0 : saved_errno,
        connector_id, crtc_id, plane_id);
    payload_acm_markerf("event=payload_drm_predisable_result req=%u flags=0x%x ret=%d errno=%d conn=%u crtc=%u plane=%u",
        request_index, atomic.flags, ret, ret == 0 ? 0 : saved_errno,
        connector_id, crtc_id, plane_id);
    payload_hid_markerf("predisable_result req=%u ret=%d errno=%d",
        request_index, ret, ret == 0 ? 0 : saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_predisable_result req=%u ret=%d errno=%d",
        request_index, ret, ret == 0 ? 0 : saved_errno);
#endif
    if (ret != 0) {
        errno = saved_errno;
        return -1;
    }
    return 0;
}

#define EXPOSE_DRM_NULL_ATOMIC_MAX_OBJECTS 64
#define EXPOSE_DRM_NULL_ATOMIC_MAX_PROPS 768

static const char *const expose_rm69260_panel_feature_reset_crtc_props[] = {
    "SDE_SPR_INIT_CFG_V2",
    "SDE_DEMURA_INIT_CFG_V3",
    "SDE_DEMURA_CFG0_PARAM2",
    "SDE_DSPP_RC_MASK_V1",
    "SDE_DEMURA_BOOT_PLANE_V1",
    "SDE_SPR_UDC_CFG_V2",
    "SDE_DEMURA_BACKLIGHT_V1",
};

#define EXPOSE_RM69260_PANEL_FEATURE_RESET_CRTC_PROP_COUNT \
    ((uint32_t)(sizeof(expose_rm69260_panel_feature_reset_crtc_props) / \
        sizeof(expose_rm69260_panel_feature_reset_crtc_props[0])))

#define EXPOSE_RM69260_PANEL_FEATURE_RESET_ALL_MASK \
    ((1U << EXPOSE_RM69260_PANEL_FEATURE_RESET_CRTC_PROP_COUNT) - 1U)

static int drm_atomic_append_plane_clear(int fd, uint32_t plane_id,
        uint32_t *objs, uint32_t *counts, uint32_t *props, uint64_t *values,
        uint32_t *object_count, uint32_t *prop_count, uint32_t max_objects,
        uint32_t max_props) {
    static const char *prop_names[] = {
        "FB_ID",
        "CRTC_ID",
        "SRC_X",
        "SRC_Y",
        "SRC_W",
        "SRC_H",
        "CRTC_X",
        "CRTC_Y",
        "CRTC_W",
        "CRTC_H",
    };
    uint32_t plane_props[sizeof(prop_names) / sizeof(prop_names[0])];
    uint32_t i;

    if (*object_count >= max_objects ||
            *prop_count + (uint32_t)(sizeof(prop_names) / sizeof(prop_names[0])) >
                max_props) {
        errno = ENOSPC;
        return -1;
    }

    for (i = 0; i < sizeof(prop_names) / sizeof(prop_names[0]); i++) {
        if (drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                    prop_names[i], &plane_props[i], 0) != 0) {
            return -1;
        }
    }

    objs[*object_count] = plane_id;
    counts[*object_count] = (uint32_t)(sizeof(prop_names) / sizeof(prop_names[0]));
    for (i = 0; i < sizeof(prop_names) / sizeof(prop_names[0]); i++) {
        props[*prop_count + i] = plane_props[i];
        values[*prop_count + i] = 0;
    }
    *prop_count += counts[*object_count];
    *object_count += 1;
    return 0;
}

// @ref LLP 0120#d3-display-up-per-lane - stock SDM wakes RM69260 with a CRTC null commit before layer composition.
static int drm_atomic_null_modeset(int fd, uint32_t connector_id,
        uint32_t crtc_id, uint32_t plane_id,
        const struct drm_mode_modeinfo *mode, int test_only,
        uint32_t request_index,
        const struct drm_atomic_target_options *target_options) {
    struct drm_mode_create_blob blob;
    struct drm_mode_destroy_blob destroy_blob;
    struct drm_mode_atomic atomic;
    uint32_t conn_crtc_id = 0;
    uint32_t conn_retire_fence = 0;
    uint32_t conn_lp = 0;
    uint32_t conn_brightness = 0;
    uint32_t conn_bpp_mode = 0;
    uint32_t crtc_mode_id = 0;
    uint32_t crtc_active = 0;
    uint32_t crtc_idle_pc_state = 0;
    uint32_t crtc_vm_request_state = 0;
    uint32_t crtc_out_fence_ptr = 0;
    uint32_t crtc_output_fence_offset = 0;
    uint32_t conn_retire_fence_offset = 0;
    uint64_t crtc_output_fence_offset_current = 0;
    uint64_t conn_retire_fence_offset_current = 0;
    uint32_t crtc_panel_feature_reset_props[
        EXPOSE_RM69260_PANEL_FEATURE_RESET_CRTC_PROP_COUNT];
    uint64_t crtc_panel_feature_reset_current[
        EXPOSE_RM69260_PANEL_FEATURE_RESET_CRTC_PROP_COUNT];
    uint32_t objs[EXPOSE_DRM_NULL_ATOMIC_MAX_OBJECTS];
    uint32_t counts[EXPOSE_DRM_NULL_ATOMIC_MAX_OBJECTS];
    uint32_t props[EXPOSE_DRM_NULL_ATOMIC_MAX_PROPS];
    uint64_t values[EXPOSE_DRM_NULL_ATOMIC_MAX_PROPS];
    uint32_t object_count = 0;
    uint32_t prop_count = 0;
    uint32_t conn_demura_panel_id = 0;
    uint32_t demura_source_blob = 0;
    uint32_t demura_clone_blob = 0;
    uint32_t demura_blob_length = 0;
    int add_stock_poweron_fences = target_options != 0 &&
        target_options->set_stock_poweron_fences && !test_only;
    int add_stock_poweron_fence_offsets = target_options != 0 &&
        target_options->set_stock_poweron_fence_offsets && !test_only;
    int add_crtc_panel_feature_reset = target_options != 0 &&
        target_options->set_crtc_panel_feature_reset;
    uint32_t crtc_panel_feature_reset_mask = add_crtc_panel_feature_reset ?
        target_options->crtc_panel_feature_reset_mask : 0;
    uint32_t crtc_panel_feature_reset_count = 0;
    int have_conn_retire_fence = 0;
    int have_crtc_out_fence_ptr = 0;
    int have_crtc_output_fence_offset = 0;
    int have_conn_retire_fence_offset = 0;
    int have_conn_lp = 0;
    int have_conn_brightness = 0;
    int have_conn_bpp_mode = 0;
    int64_t conn_retire_fence_fd = -1;
    int crtc_out_fence_fd = -1;
    struct expose_sde_sync_points stock_sync_points;
    uint64_t conn_retire_fence_value =
        (uint64_t)(uintptr_t)&conn_retire_fence_fd;
    uint64_t crtc_out_fence_value =
        (uint64_t)(uintptr_t)&crtc_out_fence_fd;
    uint64_t crtc_output_fence_offset_value = 0;
    int ret = -1;
    int saved_errno;
    uint32_t i;

    kmsgf("event=payload_drm_null_modeset_begin request=%u test_only=%d connector=%u crtc=%u plane=%u mode=%ux%u",
        request_index, test_only, connector_id, crtc_id, plane_id,
        mode->hdisplay, mode->vdisplay);
    payload_acm_markerf("event=payload_drm_null_modeset_begin req=%u test=%d conn=%u crtc=%u plane=%u mode=%ux%u",
        request_index, test_only, connector_id, crtc_id, plane_id,
        mode->hdisplay, mode->vdisplay);
    payload_hid_markerf("null_modeset_begin req=%u test=%d conn=%u crtc=%u",
        request_index, test_only, connector_id, crtc_id);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_null_modeset_begin req=%u test=%d conn=%u crtc=%u plane=%u mode=%ux%u",
        request_index, test_only, connector_id, crtc_id, plane_id,
        mode->hdisplay, mode->vdisplay);
#endif

    if (drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                "CRTC_ID", &conn_crtc_id, 0) != 0 ||
            drm_find_property(fd, crtc_id, DRM_MODE_OBJECT_CRTC,
                "MODE_ID", &crtc_mode_id, 0) != 0 ||
            drm_find_property(fd, crtc_id, DRM_MODE_OBJECT_CRTC,
                "ACTIVE", &crtc_active, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_null_modeset_props_failed conn=%u crtc=%u plane=%u errno=%d",
            connector_id, crtc_id, plane_id, saved_errno);
        payload_acm_markerf("event=payload_drm_null_modeset_props_failed conn=%u crtc=%u plane=%u errno=%d",
            connector_id, crtc_id, plane_id, saved_errno);
        payload_hid_markerf("null_modeset_props_fail errno=%d", saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_null_modeset_props_failed errno=%d", saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (add_stock_poweron_fences) {
        if (drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                    "RETIRE_FENCE", &conn_retire_fence, 0) == 0) {
            have_conn_retire_fence = 1;
            saved_errno = 0;
        } else {
            saved_errno = errno;
        }
        kmsgf("event=payload_drm_stock_poweron_fence_prop phase=null_modeset request=%u obj=connector id=%u name=RETIRE_FENCE present=%d prop=%u errno=%d ptr=%llu",
            request_index, connector_id, have_conn_retire_fence,
            conn_retire_fence, saved_errno,
            (unsigned long long)conn_retire_fence_value);
        payload_acm_markerf("event=payload_drm_stock_poweron_fence_prop phase=null_modeset obj=connector id=%u name=RETIRE_FENCE present=%d prop=%u errno=%d",
            connector_id, have_conn_retire_fence, conn_retire_fence,
            saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_stock_poweron_fence_prop phase=null_modeset obj=connector name=RETIRE_FENCE present=%d prop=%u errno=%d",
            have_conn_retire_fence, conn_retire_fence, saved_errno);
#endif
        if (drm_find_property(fd, crtc_id, DRM_MODE_OBJECT_CRTC,
                    "OUT_FENCE_PTR", &crtc_out_fence_ptr, 0) == 0) {
            have_crtc_out_fence_ptr = 1;
            saved_errno = 0;
        } else {
            saved_errno = errno;
        }
        kmsgf("event=payload_drm_stock_poweron_fence_prop phase=null_modeset request=%u obj=crtc id=%u name=OUT_FENCE_PTR present=%d prop=%u errno=%d ptr=%llu",
            request_index, crtc_id, have_crtc_out_fence_ptr,
            crtc_out_fence_ptr, saved_errno,
            (unsigned long long)crtc_out_fence_value);
        payload_acm_markerf("event=payload_drm_stock_poweron_fence_prop phase=null_modeset obj=crtc id=%u name=OUT_FENCE_PTR present=%d prop=%u errno=%d",
            crtc_id, have_crtc_out_fence_ptr, crtc_out_fence_ptr,
            saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_stock_poweron_fence_prop phase=null_modeset obj=crtc name=OUT_FENCE_PTR present=%d prop=%u errno=%d",
            have_crtc_out_fence_ptr, crtc_out_fence_ptr, saved_errno);
#endif
    }
    if (add_stock_poweron_fence_offsets) {
        crtc_output_fence_offset_value =
            drm_prepare_stock_poweron_sync_points(&stock_sync_points);
        if (drm_find_property(fd, crtc_id, DRM_MODE_OBJECT_CRTC,
                    "output_fence_offset", &crtc_output_fence_offset,
                    &crtc_output_fence_offset_current) == 0) {
            have_crtc_output_fence_offset = 1;
            saved_errno = 0;
        } else {
            saved_errno = errno;
        }
        kmsgf("event=payload_drm_stock_poweron_fence_offset_prop phase=null_modeset request=%u obj=crtc id=%u name=output_fence_offset present=%d prop=%u current=%llu errno=%d ptr=%llu count=%u flags=0x%x size=%zu",
            request_index, crtc_id, have_crtc_output_fence_offset,
            crtc_output_fence_offset,
            (unsigned long long)crtc_output_fence_offset_current,
            saved_errno,
            (unsigned long long)crtc_output_fence_offset_value,
            stock_sync_points.count, stock_sync_points.points[0].flags,
            sizeof(stock_sync_points));
        payload_acm_markerf("event=payload_drm_stock_poweron_fence_offset_prop phase=null_modeset obj=crtc id=%u name=output_fence_offset present=%d prop=%u current=%llu errno=%d",
            crtc_id, have_crtc_output_fence_offset,
            crtc_output_fence_offset,
            (unsigned long long)crtc_output_fence_offset_current,
            saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_stock_poweron_fence_offset_prop phase=null_modeset obj=crtc present=%d prop=%u current=%llu errno=%d",
            have_crtc_output_fence_offset, crtc_output_fence_offset,
            (unsigned long long)crtc_output_fence_offset_current,
            saved_errno);
#endif
        if (drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                    "RETIRE_FENCE_OFFSET", &conn_retire_fence_offset,
                    &conn_retire_fence_offset_current) == 0) {
            have_conn_retire_fence_offset = 1;
            saved_errno = 0;
        } else {
            saved_errno = errno;
        }
        kmsgf("event=payload_drm_stock_poweron_fence_offset_prop phase=null_modeset request=%u obj=connector id=%u name=RETIRE_FENCE_OFFSET present=%d prop=%u current=%llu errno=%d action=log_only",
            request_index, connector_id, have_conn_retire_fence_offset,
            conn_retire_fence_offset,
            (unsigned long long)conn_retire_fence_offset_current,
            saved_errno);
        payload_acm_markerf("event=payload_drm_stock_poweron_fence_offset_prop phase=null_modeset obj=connector id=%u name=RETIRE_FENCE_OFFSET present=%d prop=%u current=%llu errno=%d action=log_only",
            connector_id, have_conn_retire_fence_offset,
            conn_retire_fence_offset,
            (unsigned long long)conn_retire_fence_offset_current,
            saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_stock_poweron_fence_offset_prop phase=null_modeset obj=connector present=%d prop=%u current=%llu errno=%d action=log_only",
            have_conn_retire_fence_offset, conn_retire_fence_offset,
            (unsigned long long)conn_retire_fence_offset_current,
            saved_errno);
#endif
    }
    if (target_options != 0 && target_options->set_lp) {
        if (drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                    "LP", &conn_lp, 0) != 0) {
            saved_errno = errno;
            kmsgf("event=payload_drm_null_modeset_lp_prop_failed conn=%u errno=%d",
                connector_id, saved_errno);
            payload_acm_markerf("event=payload_drm_null_modeset_lp_prop_failed conn=%u errno=%d",
                connector_id, saved_errno);
            payload_hid_markerf("null_lp_prop_fail conn=%u errno=%d",
                connector_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_drm_null_modeset_lp_prop_failed conn=%u errno=%d",
                connector_id, saved_errno);
#endif
            errno = saved_errno;
            return -1;
        }
        have_conn_lp = 1;
        kmsgf("event=payload_drm_null_modeset_lp_prop id=%u value=%llu",
            conn_lp, (unsigned long long)target_options->lp);
        payload_acm_markerf("event=payload_drm_null_modeset_lp_prop id=%u value=%llu",
            conn_lp, (unsigned long long)target_options->lp);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_null_modeset_lp_prop id=%u value=%llu",
            conn_lp, (unsigned long long)target_options->lp);
#endif
    }
    if (target_options != 0 && target_options->set_brightness) {
        if (drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                    "brightness", &conn_brightness, 0) != 0) {
            saved_errno = errno;
            kmsgf("event=payload_drm_null_modeset_brightness_prop_failed conn=%u errno=%d",
                connector_id, saved_errno);
            payload_acm_markerf("event=payload_drm_null_modeset_brightness_prop_failed conn=%u errno=%d",
                connector_id, saved_errno);
            payload_hid_markerf("null_bright_prop_fail conn=%u errno=%d",
                connector_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_drm_null_modeset_brightness_prop_failed conn=%u errno=%d",
                connector_id, saved_errno);
#endif
            errno = saved_errno;
            return -1;
        }
        have_conn_brightness = 1;
        kmsgf("event=payload_drm_null_modeset_brightness_prop id=%u value=%llu",
            conn_brightness, (unsigned long long)target_options->brightness);
        payload_acm_markerf("event=payload_drm_null_modeset_brightness_prop id=%u value=%llu",
            conn_brightness, (unsigned long long)target_options->brightness);
        payload_hid_markerf("null_bright prop=%u val=%llu",
            conn_brightness, (unsigned long long)target_options->brightness);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_null_modeset_brightness_prop id=%u value=%llu",
            conn_brightness, (unsigned long long)target_options->brightness);
#endif
    }
    if (target_options != 0 && target_options->set_bpp_mode) {
        if (drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                    "bpp_mode", &conn_bpp_mode, 0) != 0) {
            saved_errno = errno;
            kmsgf("event=payload_drm_null_modeset_bpp_mode_prop_failed conn=%u errno=%d",
                connector_id, saved_errno);
            payload_acm_markerf("event=payload_drm_null_modeset_bpp_mode_prop_failed conn=%u errno=%d",
                connector_id, saved_errno);
            payload_hid_markerf("null_bpp_prop_fail conn=%u errno=%d",
                connector_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_drm_null_modeset_bpp_mode_prop_failed conn=%u errno=%d",
                connector_id, saved_errno);
#endif
            errno = saved_errno;
            return -1;
        }
        have_conn_bpp_mode = 1;
        kmsgf("event=payload_drm_null_modeset_bpp_mode_prop id=%u value=%llu",
            conn_bpp_mode, (unsigned long long)target_options->bpp_mode);
        payload_acm_markerf("event=payload_drm_null_modeset_bpp_mode_prop id=%u value=%llu",
            conn_bpp_mode, (unsigned long long)target_options->bpp_mode);
        payload_hid_markerf("null_bpp prop=%u val=%llu",
            conn_bpp_mode, (unsigned long long)target_options->bpp_mode);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_null_modeset_bpp_mode_prop id=%u value=%llu",
            conn_bpp_mode, (unsigned long long)target_options->bpp_mode);
#endif
    }
    if (target_options != 0 && target_options->set_crtc_idle_pc_state) {
        if (drm_find_property(fd, crtc_id, DRM_MODE_OBJECT_CRTC,
                    "idle_pc_state", &crtc_idle_pc_state, 0) != 0) {
            saved_errno = errno;
            kmsgf("event=payload_drm_null_modeset_idle_pc_state_prop_failed crtc=%u errno=%d",
                crtc_id, saved_errno);
            payload_acm_markerf("event=payload_drm_null_modeset_idle_pc_state_prop_failed crtc=%u errno=%d",
                crtc_id, saved_errno);
            payload_hid_markerf("null_idle_pc_prop_fail crtc=%u errno=%d",
                crtc_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_drm_null_modeset_idle_pc_state_prop_failed crtc=%u errno=%d",
                crtc_id, saved_errno);
#endif
            errno = saved_errno;
            return -1;
        }
        kmsgf("event=payload_drm_null_modeset_idle_pc_state_prop id=%u value=%llu",
            crtc_idle_pc_state,
            (unsigned long long)target_options->crtc_idle_pc_state);
        payload_acm_markerf("event=payload_drm_null_modeset_idle_pc_state_prop id=%u value=%llu",
            crtc_idle_pc_state,
            (unsigned long long)target_options->crtc_idle_pc_state);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_null_modeset_idle_pc_state_prop id=%u value=%llu",
            crtc_idle_pc_state,
            (unsigned long long)target_options->crtc_idle_pc_state);
#endif
    }
    if (target_options != 0 && target_options->set_crtc_vm_request_state) {
        if (drm_find_property(fd, crtc_id, DRM_MODE_OBJECT_CRTC,
                    "vm_request_state", &crtc_vm_request_state, 0) != 0) {
            saved_errno = errno;
            kmsgf("event=payload_drm_null_modeset_vm_request_state_prop_failed crtc=%u errno=%d",
                crtc_id, saved_errno);
            payload_acm_markerf("event=payload_drm_null_modeset_vm_request_state_prop_failed crtc=%u errno=%d",
                crtc_id, saved_errno);
            payload_hid_markerf("null_vmreq_prop_fail crtc=%u errno=%d",
                crtc_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_drm_null_modeset_vm_request_state_prop_failed crtc=%u errno=%d",
                crtc_id, saved_errno);
#endif
            errno = saved_errno;
            return -1;
        }
        kmsgf("event=payload_drm_null_modeset_vm_request_state_prop id=%u value=%llu",
            crtc_vm_request_state,
            (unsigned long long)target_options->crtc_vm_request_state);
        payload_acm_markerf("event=payload_drm_null_modeset_vm_request_state_prop id=%u value=%llu",
            crtc_vm_request_state,
            (unsigned long long)target_options->crtc_vm_request_state);
        payload_hid_markerf("null_vmreq prop=%u val=%llu",
            crtc_vm_request_state,
            (unsigned long long)target_options->crtc_vm_request_state);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_null_modeset_vm_request_state_prop id=%u value=%llu",
            crtc_vm_request_state,
            (unsigned long long)target_options->crtc_vm_request_state);
#endif
    }
    if (add_crtc_panel_feature_reset) {
        if (crtc_panel_feature_reset_mask == 0) {
            crtc_panel_feature_reset_mask =
                EXPOSE_RM69260_PANEL_FEATURE_RESET_ALL_MASK;
        }
        for (i = 0; i < EXPOSE_RM69260_PANEL_FEATURE_RESET_CRTC_PROP_COUNT;
                i++) {
            if ((crtc_panel_feature_reset_mask & (1U << i)) == 0) {
                continue;
            }
            if (drm_find_property(fd, crtc_id, DRM_MODE_OBJECT_CRTC,
                        expose_rm69260_panel_feature_reset_crtc_props[i],
                        &crtc_panel_feature_reset_props[i],
                        &crtc_panel_feature_reset_current[i]) != 0) {
                saved_errno = errno;
                kmsgf("event=payload_drm_null_modeset_panel_feature_reset_prop_failed crtc=%u idx=%u name=%s errno=%d",
                    crtc_id, i,
                    expose_rm69260_panel_feature_reset_crtc_props[i],
                    saved_errno);
                payload_acm_markerf("event=payload_drm_null_modeset_panel_feature_reset_prop_failed crtc=%u idx=%u errno=%d",
                    crtc_id, i, saved_errno);
                payload_hid_markerf("null_pf_reset_prop_fail idx=%u errno=%d",
                    i, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=payload_drm_null_modeset_panel_feature_reset_prop_failed idx=%u errno=%d",
                    i, saved_errno);
#endif
                errno = saved_errno;
                return -1;
            }
            kmsgf("event=payload_drm_null_modeset_panel_feature_reset_prop request=%u crtc=%u idx=%u name=%s prop=%u current=%llu value=0",
                request_index, crtc_id, i,
                expose_rm69260_panel_feature_reset_crtc_props[i],
                crtc_panel_feature_reset_props[i],
                (unsigned long long)crtc_panel_feature_reset_current[i]);
            crtc_panel_feature_reset_count++;
        }
        payload_acm_markerf("event=payload_drm_null_modeset_panel_feature_reset_props request=%u crtc=%u mask=0x%x count=%u",
            request_index, crtc_id, crtc_panel_feature_reset_mask,
            crtc_panel_feature_reset_count);
        payload_hid_markerf("null_pf_reset_props mask=0x%x count=%u",
            crtc_panel_feature_reset_mask, crtc_panel_feature_reset_count);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_null_modeset_panel_feature_reset_props req=%u mask=0x%x count=%u",
            request_index, crtc_panel_feature_reset_mask,
            crtc_panel_feature_reset_count);
#endif
    }
    if (target_options != 0 && target_options->set_demura_panel_id_clone) {
        if (drm_clone_current_blob_property(fd, "null_modeset", connector_id,
                    DRM_MODE_OBJECT_CONNECTOR, "DEMURA_PANEL_ID",
                    &conn_demura_panel_id, &demura_source_blob,
                    &demura_clone_blob, &demura_blob_length) != 0) {
            saved_errno = errno;
            kmsgf("event=payload_drm_null_modeset_demura_clone_failed request=%u errno=%d",
                request_index, saved_errno);
            payload_acm_markerf("event=payload_drm_null_modeset_demura_clone_failed req=%u errno=%d",
                request_index, saved_errno);
            errno = saved_errno;
            return -1;
        }
        kmsgf("event=payload_drm_null_modeset_demura_clone request=%u prop=%u source=%u clone=%u len=%u",
            request_index, conn_demura_panel_id, demura_source_blob,
            demura_clone_blob, demura_blob_length);
        payload_acm_markerf("event=payload_drm_null_modeset_demura_clone req=%u prop=%u source=%u clone=%u len=%u",
            request_index, conn_demura_panel_id, demura_source_blob,
            demura_clone_blob, demura_blob_length);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_null_modeset_demura_clone req=%u prop=%u source=%u clone=%u len=%u",
            request_index, conn_demura_panel_id, demura_source_blob,
            demura_clone_blob, demura_blob_length);
#endif
    }

    memset(&blob, 0, sizeof(blob));
    blob.data = (uint64_t)(uintptr_t)mode;
    blob.length = sizeof(*mode);
    if (ioctl(fd, DRM_IOCTL_MODE_CREATEPROPBLOB, &blob) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_null_modeset_blob_failed errno=%d",
            saved_errno);
        payload_acm_markerf("event=payload_drm_null_modeset_blob_failed errno=%d",
            saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_null_modeset_blob_failed errno=%d",
            saved_errno);
#endif
        if (demura_clone_blob != 0) {
            memset(&destroy_blob, 0, sizeof(destroy_blob));
            destroy_blob.blob_id = demura_clone_blob;
            (void)ioctl(fd, DRM_IOCTL_MODE_DESTROYPROPBLOB, &destroy_blob);
        }
        errno = saved_errno;
        return -1;
    }

    objs[object_count] = connector_id;
    counts[object_count] = 0;
    props[prop_count] = conn_crtc_id;
    values[prop_count] = crtc_id;
    prop_count++;
    counts[object_count]++;
    if (demura_clone_blob != 0) {
        props[prop_count] = conn_demura_panel_id;
        values[prop_count] = demura_clone_blob;
        prop_count++;
        counts[object_count]++;
    }
    if (have_conn_lp) {
        props[prop_count] = conn_lp;
        values[prop_count] = target_options->lp;
        prop_count++;
        counts[object_count]++;
    }
    if (have_conn_brightness) {
        props[prop_count] = conn_brightness;
        values[prop_count] = target_options->brightness;
        prop_count++;
        counts[object_count]++;
    }
    if (have_conn_bpp_mode) {
        props[prop_count] = conn_bpp_mode;
        values[prop_count] = target_options->bpp_mode;
        prop_count++;
        counts[object_count]++;
    }
    if (have_conn_retire_fence) {
        props[prop_count] = conn_retire_fence;
        values[prop_count] = conn_retire_fence_value;
        prop_count++;
        counts[object_count]++;
    }
    object_count++;

    objs[object_count] = crtc_id;
    counts[object_count] = 0;
    props[prop_count] = crtc_mode_id;
    values[prop_count] = blob.blob_id;
    prop_count++;
    counts[object_count]++;
    props[prop_count] = crtc_active;
    values[prop_count] = 1;
    prop_count++;
    counts[object_count]++;
    if (target_options != 0 && target_options->set_crtc_idle_pc_state) {
        props[prop_count] = crtc_idle_pc_state;
        values[prop_count] = target_options->crtc_idle_pc_state;
        prop_count++;
        counts[object_count]++;
    }
    if (target_options != 0 && target_options->set_crtc_vm_request_state) {
        props[prop_count] = crtc_vm_request_state;
        values[prop_count] = target_options->crtc_vm_request_state;
        prop_count++;
        counts[object_count]++;
    }
    if (add_crtc_panel_feature_reset) {
        if (prop_count + crtc_panel_feature_reset_count >
                EXPOSE_DRM_NULL_ATOMIC_MAX_PROPS) {
            saved_errno = ENOSPC;
            errno = saved_errno;
            goto out_destroy_blobs;
        }
        for (i = 0; i < EXPOSE_RM69260_PANEL_FEATURE_RESET_CRTC_PROP_COUNT;
                i++) {
            if ((crtc_panel_feature_reset_mask & (1U << i)) == 0) {
                continue;
            }
            props[prop_count] = crtc_panel_feature_reset_props[i];
            values[prop_count] = 0;
            prop_count++;
            counts[object_count]++;
        }
    }
    if (have_crtc_out_fence_ptr) {
        props[prop_count] = crtc_out_fence_ptr;
        values[prop_count] = crtc_out_fence_value;
        prop_count++;
        counts[object_count]++;
    }
    if (have_crtc_output_fence_offset) {
        props[prop_count] = crtc_output_fence_offset;
        values[prop_count] = crtc_output_fence_offset_value;
        prop_count++;
        counts[object_count]++;
    }
    object_count++;

    if (target_options != 0 && target_options->pre_null_unset_all_planes) {
        struct drm_mode_get_plane_res plane_res;
        uint32_t *planes = 0;
        uint32_t crtc_index = 0;
        uint32_t i;
        uint32_t unset_count = 0;
        uint32_t considered_count = 0;
        int target_included = 0;

        if (drm_find_crtc_index_by_id(fd, crtc_id, &crtc_index) != 0) {
            saved_errno = errno;
            kmsgf("event=payload_drm_null_modeset_allplanes_crtc_index_failed crtc=%u errno=%d",
                crtc_id, saved_errno);
            payload_acm_markerf("event=payload_drm_null_modeset_allplanes_crtc_index_failed crtc=%u errno=%d",
                crtc_id, saved_errno);
            payload_hid_markerf("null_allplanes_crtc_fail crtc=%u errno=%d",
                crtc_id, saved_errno);
            errno = saved_errno;
            goto out_destroy_blobs;
        }

        memset(&plane_res, 0, sizeof(plane_res));
        if (ioctl(fd, DRM_IOCTL_MODE_GETPLANERESOURCES, &plane_res) != 0) {
            saved_errno = errno;
            kmsgf("event=payload_drm_null_modeset_allplanes_res_failed errno=%d",
                saved_errno);
            payload_acm_markerf("event=payload_drm_null_modeset_allplanes_res_failed errno=%d",
                saved_errno);
            payload_hid_markerf("null_allplanes_res_fail errno=%d",
                saved_errno);
            errno = saved_errno;
            goto out_destroy_blobs;
        }
        planes = calloc(plane_res.count_planes ? plane_res.count_planes : 1,
            sizeof(*planes));
        if (planes == 0) {
            saved_errno = ENOMEM;
            errno = saved_errno;
            goto out_destroy_blobs;
        }
        plane_res.plane_id_ptr = (uint64_t)(uintptr_t)planes;
        if (ioctl(fd, DRM_IOCTL_MODE_GETPLANERESOURCES, &plane_res) != 0) {
            saved_errno = errno;
            free(planes);
            kmsgf("event=payload_drm_null_modeset_allplanes_res2_failed errno=%d",
                saved_errno);
            payload_acm_markerf("event=payload_drm_null_modeset_allplanes_res2_failed errno=%d",
                saved_errno);
            payload_hid_markerf("null_allplanes_res2_fail errno=%d",
                saved_errno);
            errno = saved_errno;
            goto out_destroy_blobs;
        }

        for (i = 0; i < plane_res.count_planes; i++) {
            struct drm_mode_get_plane plane;
            uint32_t *formats = 0;
            int matches_target_crtc;

            if (drm_load_plane(fd, planes[i], &plane, &formats) != 0) {
                saved_errno = errno;
                kmsgf("event=payload_drm_null_modeset_allplanes_plane_load_failed plane=%u errno=%d",
                    planes[i], saved_errno);
                free(planes);
                errno = saved_errno;
                goto out_destroy_blobs;
            }
            matches_target_crtc =
                ((plane.possible_crtcs & (1U << crtc_index)) != 0) ||
                plane.crtc_id == crtc_id;
            if (matches_target_crtc) {
                considered_count++;
                if (drm_atomic_append_plane_clear(fd, plane.plane_id,
                            objs, counts, props, values, &object_count,
                            &prop_count, EXPOSE_DRM_NULL_ATOMIC_MAX_OBJECTS,
                            EXPOSE_DRM_NULL_ATOMIC_MAX_PROPS) != 0) {
                    saved_errno = errno;
                    kmsgf("event=payload_drm_null_modeset_allplanes_append_failed plane=%u errno=%d",
                        plane.plane_id, saved_errno);
                    free(formats);
                    free(planes);
                    errno = saved_errno;
                    goto out_destroy_blobs;
                }
                unset_count++;
                if (plane.plane_id == plane_id) {
                    target_included = 1;
                }
            }
            free(formats);
        }
        free(planes);

        if (!target_included) {
            if (drm_atomic_append_plane_clear(fd, plane_id, objs, counts,
                        props, values, &object_count, &prop_count,
                        EXPOSE_DRM_NULL_ATOMIC_MAX_OBJECTS,
                        EXPOSE_DRM_NULL_ATOMIC_MAX_PROPS) != 0) {
                saved_errno = errno;
                kmsgf("event=payload_drm_null_modeset_allplanes_target_append_failed plane=%u errno=%d",
                    plane_id, saved_errno);
                errno = saved_errno;
                goto out_destroy_blobs;
            }
            unset_count++;
        }

        kmsgf("event=payload_drm_null_modeset_allplanes_summary request=%u crtc=%u crtc_index=%u total=%u considered=%u unset=%u target_included=%d objects=%u props=%u",
            request_index, crtc_id, crtc_index, plane_res.count_planes,
            considered_count, unset_count, target_included, object_count,
            prop_count);
        payload_acm_markerf("event=payload_drm_null_modeset_allplanes_summary req=%u crtc=%u idx=%u total=%u considered=%u unset=%u target=%d objects=%u props=%u",
            request_index, crtc_id, crtc_index, plane_res.count_planes,
            considered_count, unset_count, target_included, object_count,
            prop_count);
        payload_hid_markerf("null_allplanes req=%u total=%u unset=%u target=%d",
            request_index, plane_res.count_planes, unset_count,
            target_included);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_null_modeset_allplanes_summary req=%u total=%u unset=%u target=%d",
            request_index, plane_res.count_planes, unset_count,
            target_included);
#endif
    } else if (drm_atomic_append_plane_clear(fd, plane_id, objs, counts,
                props, values, &object_count, &prop_count,
                EXPOSE_DRM_NULL_ATOMIC_MAX_OBJECTS,
                EXPOSE_DRM_NULL_ATOMIC_MAX_PROPS) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_null_modeset_plane_append_failed plane=%u errno=%d",
            plane_id, saved_errno);
        payload_acm_markerf("event=payload_drm_null_modeset_plane_append_failed plane=%u errno=%d",
            plane_id, saved_errno);
        payload_hid_markerf("null_plane_append_fail plane=%u errno=%d",
            plane_id, saved_errno);
        errno = saved_errno;
        goto out_destroy_blobs;
    }

    memset(&atomic, 0, sizeof(atomic));
    atomic.flags = DRM_MODE_ATOMIC_ALLOW_MODESET;
    if (test_only) {
        atomic.flags |= DRM_MODE_ATOMIC_TEST_ONLY;
    }
    atomic.count_objs = object_count;
    atomic.objs_ptr = (uint64_t)(uintptr_t)objs;
    atomic.count_props_ptr = (uint64_t)(uintptr_t)counts;
    atomic.props_ptr = (uint64_t)(uintptr_t)props;
    atomic.prop_values_ptr = (uint64_t)(uintptr_t)values;

    if (add_stock_poweron_fences || add_stock_poweron_fence_offsets) {
        kmsgf("event=payload_drm_stock_poweron_fence_request phase=null_modeset request=%u conn_prop=%u conn_ptr=%llu crtc_prop=%u crtc_ptr=%llu crtc_offset_prop=%u crtc_offset_ptr=%llu crtc_offset_count=%u crtc_offset_flags=0x%x conn_offset_prop=%u count0=%u count1=%u",
            request_index, have_conn_retire_fence ? conn_retire_fence : 0,
            (unsigned long long)conn_retire_fence_value,
            have_crtc_out_fence_ptr ? crtc_out_fence_ptr : 0,
            (unsigned long long)crtc_out_fence_value,
            have_crtc_output_fence_offset ? crtc_output_fence_offset : 0,
            (unsigned long long)crtc_output_fence_offset_value,
            add_stock_poweron_fence_offsets ? stock_sync_points.count : 0,
            add_stock_poweron_fence_offsets ? stock_sync_points.points[0].flags : 0,
            have_conn_retire_fence_offset ? conn_retire_fence_offset : 0,
            counts[0], counts[1]);
        payload_acm_markerf("event=payload_drm_stock_poweron_fence_request phase=null_modeset req=%u conn_prop=%u crtc_prop=%u crtc_offset_prop=%u conn_offset_prop=%u count=%u/%u",
            request_index, have_conn_retire_fence ? conn_retire_fence : 0,
            have_crtc_out_fence_ptr ? crtc_out_fence_ptr : 0,
            have_crtc_output_fence_offset ? crtc_output_fence_offset : 0,
            have_conn_retire_fence_offset ? conn_retire_fence_offset : 0,
            counts[0], counts[1]);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_stock_poweron_fence_request phase=null_modeset req=%u conn_prop=%u crtc_prop=%u crtc_offset_prop=%u",
            request_index, have_conn_retire_fence ? conn_retire_fence : 0,
            have_crtc_out_fence_ptr ? crtc_out_fence_ptr : 0,
            have_crtc_output_fence_offset ? crtc_output_fence_offset : 0);
#endif
    }

    ret = ioctl(fd, DRM_IOCTL_MODE_ATOMIC, &atomic);
    saved_errno = errno;
    kmsgf("event=payload_drm_null_modeset_result request=%u test_only=%d flags=0x%x ret=%d errno=%d connector=%u crtc=%u plane=%u mode_blob=%u",
        request_index, test_only, atomic.flags, ret,
        ret == 0 ? 0 : saved_errno, connector_id, crtc_id, plane_id,
        blob.blob_id);
    payload_acm_markerf("event=payload_drm_null_modeset_result req=%u test=%d flags=0x%x ret=%d errno=%d conn=%u crtc=%u plane=%u mode_blob=%u",
        request_index, test_only, atomic.flags, ret,
        ret == 0 ? 0 : saved_errno, connector_id, crtc_id, plane_id,
        blob.blob_id);
    payload_hid_markerf("null_modeset_result req=%u test=%d ret=%d errno=%d",
        request_index, test_only, ret, ret == 0 ? 0 : saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_null_modeset_result req=%u test=%d ret=%d errno=%d",
        request_index, test_only, ret, ret == 0 ? 0 : saved_errno);
#endif
    if (add_stock_poweron_fences) {
        kmsgf("event=payload_drm_stock_poweron_fence_result phase=null_modeset request=%u ret=%d errno=%d conn_retire_fd=%lld crtc_out_fd=%lld",
            request_index, ret, ret == 0 ? 0 : saved_errno,
            (long long)conn_retire_fence_fd,
            (long long)crtc_out_fence_fd);
        payload_acm_markerf("event=payload_drm_stock_poweron_fence_result phase=null_modeset req=%u ret=%d errno=%d conn_fd=%lld crtc_fd=%lld",
            request_index, ret, ret == 0 ? 0 : saved_errno,
            (long long)conn_retire_fence_fd,
            (long long)crtc_out_fence_fd);
        payload_hid_markerf("stock_fence_result phase=null ret=%d err=%d cf=%lld of=%lld",
            ret, ret == 0 ? 0 : saved_errno,
            (long long)conn_retire_fence_fd,
            (long long)crtc_out_fence_fd);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_stock_poweron_fence_result phase=null_modeset req=%u ret=%d errno=%d conn_fd=%lld crtc_fd=%lld",
            request_index, ret, ret == 0 ? 0 : saved_errno,
            (long long)conn_retire_fence_fd,
            (long long)crtc_out_fence_fd);
#endif
        drm_wait_and_close_stock_fence("null_modeset", "connector_retire",
            request_index, conn_retire_fence_fd);
        drm_wait_and_close_stock_fence("null_modeset", "crtc_out",
            request_index, crtc_out_fence_fd);
    }

out_destroy_blobs:
    memset(&destroy_blob, 0, sizeof(destroy_blob));
    destroy_blob.blob_id = blob.blob_id;
    (void)ioctl(fd, DRM_IOCTL_MODE_DESTROYPROPBLOB, &destroy_blob);
    if (demura_clone_blob != 0) {
        memset(&destroy_blob, 0, sizeof(destroy_blob));
        destroy_blob.blob_id = demura_clone_blob;
        (void)ioctl(fd, DRM_IOCTL_MODE_DESTROYPROPBLOB, &destroy_blob);
    }

    if (ret != 0) {
        errno = saved_errno;
        return -1;
    }
    return 0;
}

// @ref LLP 0120#d3-display-up-per-lane - command-mode framedone probes may need SDE connector-private trigger policy.
static int drm_atomic_smoke_apply(int fd, uint32_t connector_id, uint32_t crtc_id,
        uint32_t plane_id, uint32_t fb_id, const struct drm_mode_modeinfo *mode,
        int test_only, int nonblock, uint32_t request_index,
        const struct drm_atomic_target_options *target_options) {
    struct drm_mode_create_blob blob;
    struct drm_mode_destroy_blob destroy_blob;
    struct drm_mode_atomic atomic;
    uint32_t conn_crtc_id = 0;
    uint32_t conn_frame_trigger_mode = 0;
    uint32_t conn_dsc_mode = 0;
    uint32_t conn_topology_control = 0;
    uint32_t conn_power_mode = 0;
    uint32_t conn_dpms = 0;
    uint32_t conn_lp = 0;
    uint32_t conn_autorefresh = 0;
    uint32_t conn_avr_step_state = 0;
    uint32_t conn_dyn_transfer_time = 0;
    uint32_t conn_bpp_mode = 0;
    uint32_t conn_bl_scale = 0;
    uint32_t conn_sv_bl_scale = 0;
    uint32_t conn_dimming_dyn_ctrl = 0;
    uint32_t conn_roi_v1 = 0;
    uint32_t conn_brightness = 0;
    uint32_t conn_demura_panel_id = 0;
    uint32_t conn_retire_fence = 0;
    uint32_t crtc_mode_id = 0;
    uint32_t crtc_active = 0;
    uint32_t crtc_roi_v1 = 0;
    uint32_t crtc_dim_layer_v1 = 0;
    uint32_t crtc_idle_pc_state = 0;
    uint32_t crtc_vm_request_state = 0;
    uint32_t crtc_frame_data = 0;
    uint32_t crtc_out_fence_ptr = 0;
    uint32_t crtc_output_fence_offset = 0;
    uint32_t conn_retire_fence_offset = 0;
    uint64_t crtc_output_fence_offset_current = 0;
    uint64_t conn_retire_fence_offset_current = 0;
    uint32_t plane_fb_id = 0;
    uint32_t plane_crtc_id = 0;
    uint32_t plane_src_x = 0;
    uint32_t plane_src_y = 0;
    uint32_t plane_src_w = 0;
    uint32_t plane_src_h = 0;
    uint32_t plane_crtc_x = 0;
    uint32_t plane_crtc_y = 0;
    uint32_t plane_crtc_w = 0;
    uint32_t plane_crtc_h = 0;
    uint32_t plane_src_config = 0;
    uint32_t plane_input_fence = 0;
    uint32_t objs[3];
    uint32_t counts[3];
    uint32_t props[48];
    uint64_t values[48];
    uint32_t crtc_prop_offset;
    uint32_t plane_prop_offset;
    struct expose_sde_drm_roi_v1 conn_roi;
    struct expose_sde_drm_roi_v1 crtc_roi;
    struct expose_sde_frame_data_buffers frame_data;
    uint64_t conn_roi_value = 0;
    uint64_t crtc_roi_value = 0;
    uint64_t crtc_frame_data_value = 0;
    uint32_t demura_source_blob = 0;
    uint32_t demura_clone_blob = 0;
    uint32_t demura_blob_length = 0;
    int add_stock_poweron_fences = target_options != 0 &&
        target_options->set_stock_poweron_fences && !test_only;
    int add_stock_poweron_fence_offsets = target_options != 0 &&
        target_options->set_stock_poweron_fence_offsets && !test_only;
    int have_conn_retire_fence = 0;
    int have_crtc_out_fence_ptr = 0;
    int have_crtc_output_fence_offset = 0;
    int have_conn_retire_fence_offset = 0;
    int64_t conn_retire_fence_fd = -1;
    int crtc_out_fence_fd = -1;
    struct expose_sde_sync_points stock_sync_points;
    uint64_t conn_retire_fence_value =
        (uint64_t)(uintptr_t)&conn_retire_fence_fd;
    uint64_t crtc_out_fence_value =
        (uint64_t)(uintptr_t)&crtc_out_fence_fd;
    uint64_t crtc_output_fence_offset_value = 0;
    int ret;
    int saved_errno;

    kmsgf("event=payload_drm_atomic_begin request=%u test_only=%d nonblock=%d connector=%u crtc=%u plane=%u fb=%u mode=%ux%u",
        request_index, test_only, nonblock, connector_id, crtc_id, plane_id,
        fb_id, mode->hdisplay, mode->vdisplay);
    payload_acm_markerf("event=payload_drm_atomic_begin req=%u test=%d nb=%d conn=%u crtc=%u plane=%u fb=%u mode=%ux%u",
        request_index, test_only, nonblock, connector_id, crtc_id, plane_id,
        fb_id, mode->hdisplay, mode->vdisplay);
    payload_hid_markerf("atomic_begin req=%u test=%d conn=%u crtc=%u plane=%u",
        request_index, test_only, connector_id, crtc_id, plane_id);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_atomic_begin req=%u test=%d nb=%d conn=%u crtc=%u plane=%u mode=%ux%u",
        request_index, test_only, nonblock, connector_id, crtc_id, plane_id,
        mode->hdisplay, mode->vdisplay);
#endif
    drm_log_object_properties(fd, "atomic-selected", connector_id,
        DRM_MODE_OBJECT_CONNECTOR, 32);
    drm_log_object_properties(fd, "atomic-selected", crtc_id,
        DRM_MODE_OBJECT_CRTC, 32);
    drm_log_object_properties(fd, "atomic-selected", plane_id,
        DRM_MODE_OBJECT_PLANE, 32);

    if (drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                "CRTC_ID", &conn_crtc_id, 0) != 0 ||
            drm_find_property(fd, crtc_id, DRM_MODE_OBJECT_CRTC,
                "MODE_ID", &crtc_mode_id, 0) != 0 ||
            drm_find_property(fd, crtc_id, DRM_MODE_OBJECT_CRTC,
                "ACTIVE", &crtc_active, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "FB_ID", &plane_fb_id, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "CRTC_ID", &plane_crtc_id, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "SRC_X", &plane_src_x, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "SRC_Y", &plane_src_y, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "SRC_W", &plane_src_w, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "SRC_H", &plane_src_h, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "CRTC_X", &plane_crtc_x, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "CRTC_Y", &plane_crtc_y, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "CRTC_W", &plane_crtc_w, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "CRTC_H", &plane_crtc_h, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_props_failed connector=%u crtc=%u plane=%u errno=%d",
            connector_id, crtc_id, plane_id, saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_props_failed conn=%u crtc=%u plane=%u errno=%d",
            connector_id, crtc_id, plane_id, saved_errno);
        payload_hid_markerf("atomic_props_fail conn=%u crtc=%u plane=%u errno=%d",
            connector_id, crtc_id, plane_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_props_failed conn=%u crtc=%u plane=%u errno=%d",
            connector_id, crtc_id, plane_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (target_options != 0 && target_options->set_frame_trigger_mode &&
            drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                "frame_trigger_mode", &conn_frame_trigger_mode, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_frame_trigger_prop_failed connector=%u errno=%d",
            connector_id, saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_frame_trigger_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
        payload_hid_markerf("atomic_ft_prop_fail conn=%u errno=%d",
            connector_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_frame_trigger_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (target_options != 0 && target_options->set_dsc_mode &&
            drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                "dsc_mode", &conn_dsc_mode, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_dsc_prop_failed connector=%u errno=%d",
            connector_id, saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_dsc_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
        payload_hid_markerf("atomic_dsc_prop_fail conn=%u errno=%d",
            connector_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_dsc_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (target_options != 0 && target_options->set_topology_control &&
            drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                "topology_control", &conn_topology_control, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_topology_prop_failed connector=%u errno=%d",
            connector_id, saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_topology_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
        payload_hid_markerf("atomic_top_prop_fail conn=%u errno=%d",
            connector_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_topology_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (target_options != 0 && target_options->set_power_mode &&
            drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                "power_mode", &conn_power_mode, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_power_mode_prop_failed connector=%u errno=%d",
            connector_id, saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_power_mode_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
        payload_hid_markerf("atomic_power_prop_fail conn=%u errno=%d",
            connector_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_power_mode_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (target_options != 0 && target_options->set_dpms &&
            drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                "DPMS", &conn_dpms, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_dpms_prop_failed connector=%u errno=%d",
            connector_id, saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_dpms_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
        payload_hid_markerf("atomic_dpms_prop_fail conn=%u errno=%d",
            connector_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_dpms_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (target_options != 0 && target_options->set_lp &&
            drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                "LP", &conn_lp, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_lp_prop_failed connector=%u errno=%d",
            connector_id, saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_lp_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
        payload_hid_markerf("atomic_lp_prop_fail conn=%u errno=%d",
            connector_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_lp_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (target_options != 0 && target_options->set_autorefresh &&
            drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                "autorefresh", &conn_autorefresh, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_autorefresh_prop_failed connector=%u errno=%d",
            connector_id, saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_autorefresh_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
        payload_hid_markerf("atomic_ar_prop_fail conn=%u errno=%d",
            connector_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_autorefresh_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (target_options != 0 && target_options->set_avr_step_state &&
            drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                "avr_step_state", &conn_avr_step_state, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_avr_step_state_prop_failed connector=%u errno=%d",
            connector_id, saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_avr_step_state_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
        payload_hid_markerf("atomic_avr_prop_fail conn=%u errno=%d",
            connector_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_avr_step_state_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (target_options != 0 && target_options->set_dyn_transfer_time &&
            drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                "dyn_transfer_time", &conn_dyn_transfer_time, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_dyn_transfer_prop_failed connector=%u errno=%d",
            connector_id, saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_dyn_transfer_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
        payload_hid_markerf("atomic_dyn_prop_fail conn=%u errno=%d",
            connector_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_dyn_transfer_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (target_options != 0 && target_options->set_bpp_mode &&
            drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                "bpp_mode", &conn_bpp_mode, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_bpp_mode_prop_failed connector=%u errno=%d",
            connector_id, saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_bpp_mode_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
        payload_hid_markerf("atomic_bpp_prop_fail conn=%u errno=%d",
            connector_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_bpp_mode_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (target_options != 0 && target_options->set_bl_scale &&
            drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                "bl_scale", &conn_bl_scale, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_bl_scale_prop_failed connector=%u errno=%d",
            connector_id, saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_bl_scale_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
        payload_hid_markerf("atomic_bl_scale_prop_fail conn=%u errno=%d",
            connector_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_bl_scale_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (target_options != 0 && target_options->set_sv_bl_scale &&
            drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                "sv_bl_scale", &conn_sv_bl_scale, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_sv_bl_scale_prop_failed connector=%u errno=%d",
            connector_id, saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_sv_bl_scale_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
        payload_hid_markerf("atomic_sv_bl_scale_prop_fail conn=%u errno=%d",
            connector_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_sv_bl_scale_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (target_options != 0 && target_options->set_dimming_dyn_ctrl &&
            drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                "dimming_dyn_ctrl", &conn_dimming_dyn_ctrl, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_dimming_dyn_ctrl_prop_failed connector=%u errno=%d",
            connector_id, saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_dimming_dyn_ctrl_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
        payload_hid_markerf("atomic_dim_dyn_prop_fail conn=%u errno=%d",
            connector_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_dimming_dyn_ctrl_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (target_options != 0 && target_options->set_plane_src_config &&
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "src_config", &plane_src_config, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_plane_src_config_prop_failed plane=%u errno=%d",
            plane_id, saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_plane_src_config_prop_failed plane=%u errno=%d",
            plane_id, saved_errno);
        payload_hid_markerf("atomic_plane_src_config_prop_fail plane=%u errno=%d",
            plane_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_plane_src_config_prop_failed plane=%u errno=%d",
            plane_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (target_options != 0 && target_options->set_plane_input_fence &&
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "input_fence", &plane_input_fence, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_plane_input_fence_prop_failed plane=%u errno=%d",
            plane_id, saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_plane_input_fence_prop_failed plane=%u errno=%d",
            plane_id, saved_errno);
        payload_hid_markerf("atomic_plane_input_fence_prop_fail plane=%u errno=%d",
            plane_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_plane_input_fence_prop_failed plane=%u errno=%d",
            plane_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (target_options != 0 && target_options->set_connector_roi_full &&
            drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                "sde_drm_roi_v1", &conn_roi_v1, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_conn_roi_prop_failed connector=%u errno=%d",
            connector_id, saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_conn_roi_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
        payload_hid_markerf("atomic_conn_roi_prop_fail conn=%u errno=%d",
            connector_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_conn_roi_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (target_options != 0 && target_options->set_crtc_roi_full &&
            drm_find_property(fd, crtc_id, DRM_MODE_OBJECT_CRTC,
                "sde_drm_roi_v1", &crtc_roi_v1, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_crtc_roi_prop_failed crtc=%u errno=%d",
            crtc_id, saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_crtc_roi_prop_failed crtc=%u errno=%d",
            crtc_id, saved_errno);
        payload_hid_markerf("atomic_crtc_roi_prop_fail crtc=%u errno=%d",
            crtc_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_crtc_roi_prop_failed crtc=%u errno=%d",
            crtc_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (target_options != 0 && target_options->set_crtc_dim_layer_clear &&
            drm_find_property(fd, crtc_id, DRM_MODE_OBJECT_CRTC,
                "dim_layer_v1", &crtc_dim_layer_v1, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_dim_layer_prop_failed crtc=%u errno=%d",
            crtc_id, saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_dim_layer_prop_failed crtc=%u errno=%d",
            crtc_id, saved_errno);
        payload_hid_markerf("atomic_dim_layer_prop_fail crtc=%u errno=%d",
            crtc_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_dim_layer_prop_failed crtc=%u errno=%d",
            crtc_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (target_options != 0 && target_options->set_crtc_idle_pc_state &&
            drm_find_property(fd, crtc_id, DRM_MODE_OBJECT_CRTC,
                "idle_pc_state", &crtc_idle_pc_state, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_idle_pc_state_prop_failed crtc=%u errno=%d",
            crtc_id, saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_idle_pc_state_prop_failed crtc=%u errno=%d",
            crtc_id, saved_errno);
        payload_hid_markerf("atomic_idle_pc_prop_fail crtc=%u errno=%d",
            crtc_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_idle_pc_state_prop_failed crtc=%u errno=%d",
            crtc_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (target_options != 0 &&
            target_options->set_crtc_vm_request_state_on_target &&
            drm_find_property(fd, crtc_id, DRM_MODE_OBJECT_CRTC,
                "vm_request_state", &crtc_vm_request_state, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_vm_request_state_prop_failed crtc=%u errno=%d",
            crtc_id, saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_vm_request_state_prop_failed crtc=%u errno=%d",
            crtc_id, saved_errno);
        payload_hid_markerf("atomic_vmreq_prop_fail crtc=%u errno=%d",
            crtc_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_vm_request_state_prop_failed crtc=%u errno=%d",
            crtc_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (target_options != 0 && target_options->set_crtc_frame_data_fb &&
            drm_find_property(fd, crtc_id, DRM_MODE_OBJECT_CRTC,
                "frame_data", &crtc_frame_data, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_frame_data_prop_failed crtc=%u errno=%d",
            crtc_id, saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_frame_data_prop_failed crtc=%u errno=%d",
            crtc_id, saved_errno);
        payload_hid_markerf("atomic_frame_data_prop_fail crtc=%u errno=%d",
            crtc_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_frame_data_prop_failed crtc=%u errno=%d",
            crtc_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (target_options != 0 && target_options->set_brightness &&
            drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                "brightness", &conn_brightness, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_brightness_prop_failed connector=%u errno=%d",
            connector_id, saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_brightness_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
        payload_hid_markerf("atomic_bright_prop_fail conn=%u errno=%d",
            connector_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_brightness_prop_failed conn=%u errno=%d",
            connector_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (target_options != 0 && target_options->set_demura_panel_id_clone) {
        if (drm_clone_current_blob_property(fd, "atomic", connector_id,
                    DRM_MODE_OBJECT_CONNECTOR, "DEMURA_PANEL_ID",
                    &conn_demura_panel_id, &demura_source_blob,
                    &demura_clone_blob, &demura_blob_length) != 0) {
            saved_errno = errno;
            kmsgf("event=payload_drm_atomic_demura_clone_failed request=%u connector=%u errno=%d",
                request_index, connector_id, saved_errno);
            payload_acm_markerf("event=payload_drm_atomic_demura_clone_failed req=%u conn=%u errno=%d",
                request_index, connector_id, saved_errno);
            payload_hid_markerf("atomic_demura_clone_fail req=%u errno=%d",
                request_index, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_drm_atomic_demura_clone_failed req=%u errno=%d",
                request_index, saved_errno);
#endif
            errno = saved_errno;
            return -1;
        }
        kmsgf("event=payload_drm_atomic_demura_clone request=%u prop=%u source=%u clone=%u len=%u",
            request_index, conn_demura_panel_id, demura_source_blob,
            demura_clone_blob, demura_blob_length);
        payload_acm_markerf("event=payload_drm_atomic_demura_clone req=%u prop=%u source=%u clone=%u len=%u",
            request_index, conn_demura_panel_id, demura_source_blob,
            demura_clone_blob, demura_blob_length);
        payload_hid_markerf("atomic_demura prop=%u src=%u clone=%u len=%u",
            conn_demura_panel_id, demura_source_blob, demura_clone_blob,
            demura_blob_length);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_demura_clone req=%u prop=%u source=%u clone=%u len=%u",
            request_index, conn_demura_panel_id, demura_source_blob,
            demura_clone_blob, demura_blob_length);
#endif
    }
    if (add_stock_poweron_fences) {
        if (drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                    "RETIRE_FENCE", &conn_retire_fence, 0) == 0) {
            have_conn_retire_fence = 1;
            saved_errno = 0;
        } else {
            saved_errno = errno;
        }
        kmsgf("event=payload_drm_stock_poweron_fence_prop phase=atomic request=%u obj=connector id=%u name=RETIRE_FENCE present=%d prop=%u errno=%d ptr=%llu",
            request_index, connector_id, have_conn_retire_fence,
            conn_retire_fence, saved_errno,
            (unsigned long long)conn_retire_fence_value);
        payload_acm_markerf("event=payload_drm_stock_poweron_fence_prop phase=atomic obj=connector id=%u name=RETIRE_FENCE present=%d prop=%u errno=%d",
            connector_id, have_conn_retire_fence, conn_retire_fence,
            saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_stock_poweron_fence_prop phase=atomic obj=connector name=RETIRE_FENCE present=%d prop=%u errno=%d",
            have_conn_retire_fence, conn_retire_fence, saved_errno);
#endif
        if (drm_find_property(fd, crtc_id, DRM_MODE_OBJECT_CRTC,
                    "OUT_FENCE_PTR", &crtc_out_fence_ptr, 0) == 0) {
            have_crtc_out_fence_ptr = 1;
            saved_errno = 0;
        } else {
            saved_errno = errno;
        }
        kmsgf("event=payload_drm_stock_poweron_fence_prop phase=atomic request=%u obj=crtc id=%u name=OUT_FENCE_PTR present=%d prop=%u errno=%d ptr=%llu",
            request_index, crtc_id, have_crtc_out_fence_ptr,
            crtc_out_fence_ptr, saved_errno,
            (unsigned long long)crtc_out_fence_value);
        payload_acm_markerf("event=payload_drm_stock_poweron_fence_prop phase=atomic obj=crtc id=%u name=OUT_FENCE_PTR present=%d prop=%u errno=%d",
            crtc_id, have_crtc_out_fence_ptr, crtc_out_fence_ptr,
            saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_stock_poweron_fence_prop phase=atomic obj=crtc name=OUT_FENCE_PTR present=%d prop=%u errno=%d",
            have_crtc_out_fence_ptr, crtc_out_fence_ptr, saved_errno);
#endif
    }
    if (add_stock_poweron_fence_offsets) {
        crtc_output_fence_offset_value =
            drm_prepare_stock_poweron_sync_points(&stock_sync_points);
        if (drm_find_property(fd, crtc_id, DRM_MODE_OBJECT_CRTC,
                    "output_fence_offset", &crtc_output_fence_offset,
                    &crtc_output_fence_offset_current) == 0) {
            have_crtc_output_fence_offset = 1;
            saved_errno = 0;
        } else {
            saved_errno = errno;
        }
        kmsgf("event=payload_drm_stock_poweron_fence_offset_prop phase=atomic request=%u obj=crtc id=%u name=output_fence_offset present=%d prop=%u current=%llu errno=%d ptr=%llu count=%u flags=0x%x size=%zu",
            request_index, crtc_id, have_crtc_output_fence_offset,
            crtc_output_fence_offset,
            (unsigned long long)crtc_output_fence_offset_current,
            saved_errno,
            (unsigned long long)crtc_output_fence_offset_value,
            stock_sync_points.count, stock_sync_points.points[0].flags,
            sizeof(stock_sync_points));
        payload_acm_markerf("event=payload_drm_stock_poweron_fence_offset_prop phase=atomic obj=crtc id=%u name=output_fence_offset present=%d prop=%u current=%llu errno=%d",
            crtc_id, have_crtc_output_fence_offset,
            crtc_output_fence_offset,
            (unsigned long long)crtc_output_fence_offset_current,
            saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_stock_poweron_fence_offset_prop phase=atomic obj=crtc present=%d prop=%u current=%llu errno=%d",
            have_crtc_output_fence_offset, crtc_output_fence_offset,
            (unsigned long long)crtc_output_fence_offset_current,
            saved_errno);
#endif
        if (drm_find_property(fd, connector_id, DRM_MODE_OBJECT_CONNECTOR,
                    "RETIRE_FENCE_OFFSET", &conn_retire_fence_offset,
                    &conn_retire_fence_offset_current) == 0) {
            have_conn_retire_fence_offset = 1;
            saved_errno = 0;
        } else {
            saved_errno = errno;
        }
        kmsgf("event=payload_drm_stock_poweron_fence_offset_prop phase=atomic request=%u obj=connector id=%u name=RETIRE_FENCE_OFFSET present=%d prop=%u current=%llu errno=%d action=log_only",
            request_index, connector_id, have_conn_retire_fence_offset,
            conn_retire_fence_offset,
            (unsigned long long)conn_retire_fence_offset_current,
            saved_errno);
        payload_acm_markerf("event=payload_drm_stock_poweron_fence_offset_prop phase=atomic obj=connector id=%u name=RETIRE_FENCE_OFFSET present=%d prop=%u current=%llu errno=%d action=log_only",
            connector_id, have_conn_retire_fence_offset,
            conn_retire_fence_offset,
            (unsigned long long)conn_retire_fence_offset_current,
            saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_stock_poweron_fence_offset_prop phase=atomic obj=connector present=%d prop=%u current=%llu errno=%d action=log_only",
            have_conn_retire_fence_offset, conn_retire_fence_offset,
            (unsigned long long)conn_retire_fence_offset_current,
            saved_errno);
#endif
    }
    kmsgf("event=payload_drm_atomic_prop_ids conn_crtc=%u crtc_mode=%u crtc_active=%u plane_fb=%u plane_crtc=%u src=%u/%u/%u/%u crtc_box=%u/%u/%u/%u",
        conn_crtc_id, crtc_mode_id, crtc_active, plane_fb_id, plane_crtc_id,
        plane_src_x, plane_src_y, plane_src_w, plane_src_h,
        plane_crtc_x, plane_crtc_y, plane_crtc_w, plane_crtc_h);
    payload_acm_markerf("event=payload_drm_atomic_prop_ids conn=%u mode=%u active=%u fb=%u plane_crtc=%u src=%u/%u/%u/%u crtc=%u/%u/%u/%u",
        conn_crtc_id, crtc_mode_id, crtc_active, plane_fb_id, plane_crtc_id,
        plane_src_x, plane_src_y, plane_src_w, plane_src_h,
        plane_crtc_x, plane_crtc_y, plane_crtc_w, plane_crtc_h);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    if (g_drm_pmsg_atomic_detail_markers_enabled) {
        pmsg_markerf("event=payload_drm_atomic_prop_ids conn=%u mode=%u active=%u fb=%u plane_crtc=%u",
            conn_crtc_id, crtc_mode_id, crtc_active, plane_fb_id, plane_crtc_id);
        pmsg_markerf("event=payload_drm_atomic_prop_ids src=%u/%u/%u/%u crtc=%u/%u/%u/%u",
            plane_src_x, plane_src_y, plane_src_w, plane_src_h,
            plane_crtc_x, plane_crtc_y, plane_crtc_w, plane_crtc_h);
    }
#endif
    if (target_options != 0 && target_options->set_frame_trigger_mode) {
        kmsgf("event=payload_drm_atomic_frame_trigger_prop id=%u value=%llu",
            conn_frame_trigger_mode,
            (unsigned long long)target_options->frame_trigger_mode);
        payload_acm_markerf("event=payload_drm_atomic_frame_trigger_prop id=%u value=%llu",
            conn_frame_trigger_mode,
            (unsigned long long)target_options->frame_trigger_mode);
        payload_hid_markerf("atomic_ft prop=%u val=%llu",
            conn_frame_trigger_mode,
            (unsigned long long)target_options->frame_trigger_mode);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_frame_trigger_prop id=%u value=%llu",
            conn_frame_trigger_mode,
            (unsigned long long)target_options->frame_trigger_mode);
#endif
    }
    if (target_options != 0 && target_options->set_dsc_mode) {
        kmsgf("event=payload_drm_atomic_dsc_prop id=%u value=%llu",
            conn_dsc_mode, (unsigned long long)target_options->dsc_mode);
        payload_acm_markerf("event=payload_drm_atomic_dsc_prop id=%u value=%llu",
            conn_dsc_mode, (unsigned long long)target_options->dsc_mode);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_dsc_prop id=%u value=%llu",
            conn_dsc_mode, (unsigned long long)target_options->dsc_mode);
#endif
    }
    if (target_options != 0 && target_options->set_topology_control) {
        kmsgf("event=payload_drm_atomic_topology_prop id=%u value=%llu",
            conn_topology_control,
            (unsigned long long)target_options->topology_control);
        payload_acm_markerf("event=payload_drm_atomic_topology_prop id=%u value=%llu",
            conn_topology_control,
            (unsigned long long)target_options->topology_control);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_topology_prop id=%u value=%llu",
            conn_topology_control,
            (unsigned long long)target_options->topology_control);
#endif
    }
    if (target_options != 0 && target_options->set_power_mode) {
        kmsgf("event=payload_drm_atomic_power_mode_prop id=%u value=%llu",
            conn_power_mode,
            (unsigned long long)target_options->power_mode);
        payload_acm_markerf("event=payload_drm_atomic_power_mode_prop id=%u value=%llu",
            conn_power_mode,
            (unsigned long long)target_options->power_mode);
        payload_hid_markerf("atomic_power prop=%u val=%llu",
            conn_power_mode,
            (unsigned long long)target_options->power_mode);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_power_mode_prop id=%u value=%llu",
            conn_power_mode,
            (unsigned long long)target_options->power_mode);
#endif
    }
    if (target_options != 0 && target_options->set_dpms) {
        kmsgf("event=payload_drm_atomic_dpms_prop id=%u value=%llu",
            conn_dpms,
            (unsigned long long)target_options->dpms);
        payload_acm_markerf("event=payload_drm_atomic_dpms_prop id=%u value=%llu",
            conn_dpms,
            (unsigned long long)target_options->dpms);
        payload_hid_markerf("atomic_dpms prop=%u val=%llu",
            conn_dpms,
            (unsigned long long)target_options->dpms);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_dpms_prop id=%u value=%llu",
            conn_dpms,
            (unsigned long long)target_options->dpms);
#endif
    }
    if (target_options != 0 && target_options->set_lp) {
        kmsgf("event=payload_drm_atomic_lp_prop id=%u value=%llu",
            conn_lp,
            (unsigned long long)target_options->lp);
        payload_acm_markerf("event=payload_drm_atomic_lp_prop id=%u value=%llu",
            conn_lp,
            (unsigned long long)target_options->lp);
        payload_hid_markerf("atomic_lp prop=%u val=%llu",
            conn_lp,
            (unsigned long long)target_options->lp);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_lp_prop id=%u value=%llu",
            conn_lp,
            (unsigned long long)target_options->lp);
#endif
    }
    if (target_options != 0 && target_options->set_autorefresh) {
        kmsgf("event=payload_drm_atomic_autorefresh_prop id=%u value=%llu",
            conn_autorefresh,
            (unsigned long long)target_options->autorefresh);
        payload_acm_markerf("event=payload_drm_atomic_autorefresh_prop id=%u value=%llu",
            conn_autorefresh,
            (unsigned long long)target_options->autorefresh);
        payload_hid_markerf("atomic_ar prop=%u val=%llu",
            conn_autorefresh,
            (unsigned long long)target_options->autorefresh);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_autorefresh_prop id=%u value=%llu",
            conn_autorefresh,
            (unsigned long long)target_options->autorefresh);
#endif
    }
    if (target_options != 0 && target_options->set_avr_step_state) {
        kmsgf("event=payload_drm_atomic_avr_step_state_prop id=%u value=%llu",
            conn_avr_step_state,
            (unsigned long long)target_options->avr_step_state);
        payload_acm_markerf("event=payload_drm_atomic_avr_step_state_prop id=%u value=%llu",
            conn_avr_step_state,
            (unsigned long long)target_options->avr_step_state);
        payload_hid_markerf("atomic_avr prop=%u val=%llu",
            conn_avr_step_state,
            (unsigned long long)target_options->avr_step_state);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_avr_step_state_prop id=%u value=%llu",
            conn_avr_step_state,
            (unsigned long long)target_options->avr_step_state);
#endif
    }
    if (target_options != 0 && target_options->set_dyn_transfer_time) {
        kmsgf("event=payload_drm_atomic_dyn_transfer_prop id=%u value=%llu",
            conn_dyn_transfer_time,
            (unsigned long long)target_options->dyn_transfer_time);
        payload_acm_markerf("event=payload_drm_atomic_dyn_transfer_prop id=%u value=%llu",
            conn_dyn_transfer_time,
            (unsigned long long)target_options->dyn_transfer_time);
        payload_hid_markerf("atomic_dyn prop=%u val=%llu",
            conn_dyn_transfer_time,
            (unsigned long long)target_options->dyn_transfer_time);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_dyn_transfer_prop id=%u value=%llu",
            conn_dyn_transfer_time,
            (unsigned long long)target_options->dyn_transfer_time);
#endif
    }
    if (target_options != 0 && target_options->set_bpp_mode) {
        kmsgf("event=payload_drm_atomic_bpp_mode_prop id=%u value=%llu",
            conn_bpp_mode, (unsigned long long)target_options->bpp_mode);
        payload_acm_markerf("event=payload_drm_atomic_bpp_mode_prop id=%u value=%llu",
            conn_bpp_mode, (unsigned long long)target_options->bpp_mode);
        payload_hid_markerf("atomic_bpp prop=%u val=%llu",
            conn_bpp_mode, (unsigned long long)target_options->bpp_mode);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_bpp_mode_prop id=%u value=%llu",
            conn_bpp_mode, (unsigned long long)target_options->bpp_mode);
#endif
    }
    if (target_options != 0 && target_options->set_bl_scale) {
        kmsgf("event=payload_drm_atomic_bl_scale_prop id=%u value=%llu",
            conn_bl_scale, (unsigned long long)target_options->bl_scale);
        payload_acm_markerf("event=payload_drm_atomic_bl_scale_prop id=%u value=%llu",
            conn_bl_scale, (unsigned long long)target_options->bl_scale);
        payload_hid_markerf("atomic_bl_scale prop=%u val=%llu",
            conn_bl_scale, (unsigned long long)target_options->bl_scale);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_bl_scale_prop id=%u value=%llu",
            conn_bl_scale, (unsigned long long)target_options->bl_scale);
#endif
    }
    if (target_options != 0 && target_options->set_sv_bl_scale) {
        kmsgf("event=payload_drm_atomic_sv_bl_scale_prop id=%u value=%llu",
            conn_sv_bl_scale,
            (unsigned long long)target_options->sv_bl_scale);
        payload_acm_markerf("event=payload_drm_atomic_sv_bl_scale_prop id=%u value=%llu",
            conn_sv_bl_scale,
            (unsigned long long)target_options->sv_bl_scale);
        payload_hid_markerf("atomic_sv_bl_scale prop=%u val=%llu",
            conn_sv_bl_scale,
            (unsigned long long)target_options->sv_bl_scale);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_sv_bl_scale_prop id=%u value=%llu",
            conn_sv_bl_scale,
            (unsigned long long)target_options->sv_bl_scale);
#endif
    }
    if (target_options != 0 && target_options->set_dimming_dyn_ctrl) {
        kmsgf("event=payload_drm_atomic_dimming_dyn_ctrl_prop id=%u value=%llu",
            conn_dimming_dyn_ctrl,
            (unsigned long long)target_options->dimming_dyn_ctrl);
        payload_acm_markerf("event=payload_drm_atomic_dimming_dyn_ctrl_prop id=%u value=%llu",
            conn_dimming_dyn_ctrl,
            (unsigned long long)target_options->dimming_dyn_ctrl);
        payload_hid_markerf("atomic_dim_dyn prop=%u val=%llu",
            conn_dimming_dyn_ctrl,
            (unsigned long long)target_options->dimming_dyn_ctrl);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_dimming_dyn_ctrl_prop id=%u value=%llu",
            conn_dimming_dyn_ctrl,
            (unsigned long long)target_options->dimming_dyn_ctrl);
#endif
    }
    if (target_options != 0 && target_options->set_plane_src_config) {
        kmsgf("event=payload_drm_atomic_plane_src_config_prop id=%u value=%llu",
            plane_src_config,
            (unsigned long long)target_options->plane_src_config);
        payload_acm_markerf("event=payload_drm_atomic_plane_src_config_prop id=%u value=%llu",
            plane_src_config,
            (unsigned long long)target_options->plane_src_config);
        payload_hid_markerf("atomic_plane_src_config prop=%u val=%llu",
            plane_src_config,
            (unsigned long long)target_options->plane_src_config);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_plane_src_config_prop id=%u value=%llu",
            plane_src_config,
            (unsigned long long)target_options->plane_src_config);
#endif
    }
    if (target_options != 0 && target_options->set_plane_input_fence) {
        kmsgf("event=payload_drm_atomic_plane_input_fence_prop id=%u value=%llu",
            plane_input_fence,
            (unsigned long long)target_options->plane_input_fence);
        payload_acm_markerf("event=payload_drm_atomic_plane_input_fence_prop id=%u value=%llu",
            plane_input_fence,
            (unsigned long long)target_options->plane_input_fence);
        payload_hid_markerf("atomic_plane_input_fence prop=%u val=%llu",
            plane_input_fence,
            (unsigned long long)target_options->plane_input_fence);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_plane_input_fence_prop id=%u value=%llu",
            plane_input_fence,
            (unsigned long long)target_options->plane_input_fence);
#endif
    }
    if (target_options != 0 && target_options->set_brightness) {
        kmsgf("event=payload_drm_atomic_brightness_prop id=%u value=%llu",
            conn_brightness,
            (unsigned long long)target_options->brightness);
        payload_acm_markerf("event=payload_drm_atomic_brightness_prop id=%u value=%llu",
            conn_brightness,
            (unsigned long long)target_options->brightness);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_brightness_prop id=%u value=%llu",
            conn_brightness,
            (unsigned long long)target_options->brightness);
#endif
    }
    if (demura_clone_blob != 0) {
        kmsgf("event=payload_drm_atomic_demura_prop id=%u source=%u value=%u len=%u",
            conn_demura_panel_id, demura_source_blob, demura_clone_blob,
            demura_blob_length);
        payload_acm_markerf("event=payload_drm_atomic_demura_prop id=%u source=%u value=%u len=%u",
            conn_demura_panel_id, demura_source_blob, demura_clone_blob,
            demura_blob_length);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_demura_prop id=%u source=%u value=%u len=%u",
            conn_demura_panel_id, demura_source_blob, demura_clone_blob,
            demura_blob_length);
#endif
    }

    if (target_options != 0 && target_options->set_connector_roi_full) {
        memset(&conn_roi, 0, sizeof(conn_roi));
        conn_roi.num_rects = 1;
        conn_roi.roi[0].x1 = 0;
        conn_roi.roi[0].y1 = 0;
        conn_roi.roi[0].x2 = mode->hdisplay;
        conn_roi.roi[0].y2 = mode->vdisplay;
        conn_roi_value = (uint64_t)(uintptr_t)&conn_roi;
        kmsgf("event=payload_drm_atomic_conn_roi_prop id=%u value=%llu rect=0,0,%u,%u",
            conn_roi_v1, (unsigned long long)conn_roi_value, mode->hdisplay,
            mode->vdisplay);
        payload_acm_markerf("event=payload_drm_atomic_conn_roi_prop id=%u value=%llu rect=0,0,%u,%u",
            conn_roi_v1, (unsigned long long)conn_roi_value, mode->hdisplay,
            mode->vdisplay);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_conn_roi_prop id=%u value=%llu rect=0,0,%u,%u",
            conn_roi_v1, (unsigned long long)conn_roi_value, mode->hdisplay,
            mode->vdisplay);
#endif
    }
    if (target_options != 0 && target_options->set_crtc_roi_full) {
        memset(&crtc_roi, 0, sizeof(crtc_roi));
        crtc_roi.num_rects = 1;
        crtc_roi.roi[0].x1 = 0;
        crtc_roi.roi[0].y1 = 0;
        crtc_roi.roi[0].x2 = mode->hdisplay;
        crtc_roi.roi[0].y2 = mode->vdisplay;
        crtc_roi_value = (uint64_t)(uintptr_t)&crtc_roi;
        kmsgf("event=payload_drm_atomic_crtc_roi_prop id=%u value=%llu rect=0,0,%u,%u",
            crtc_roi_v1, (unsigned long long)crtc_roi_value, mode->hdisplay,
            mode->vdisplay);
        payload_acm_markerf("event=payload_drm_atomic_crtc_roi_prop id=%u value=%llu rect=0,0,%u,%u",
            crtc_roi_v1, (unsigned long long)crtc_roi_value, mode->hdisplay,
            mode->vdisplay);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_crtc_roi_prop id=%u value=%llu rect=0,0,%u,%u",
            crtc_roi_v1, (unsigned long long)crtc_roi_value, mode->hdisplay,
            mode->vdisplay);
#endif
    }
    if (target_options != 0 && target_options->set_crtc_dim_layer_clear) {
        kmsgf("event=payload_drm_atomic_dim_layer_clear_prop id=%u value=0",
            crtc_dim_layer_v1);
        payload_acm_markerf("event=payload_drm_atomic_dim_layer_clear_prop id=%u value=0",
            crtc_dim_layer_v1);
        payload_hid_markerf("atomic_dim_layer_clear prop=%u val=0",
            crtc_dim_layer_v1);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_dim_layer_clear_prop id=%u value=0",
            crtc_dim_layer_v1);
#endif
    }
    if (target_options != 0 && target_options->set_crtc_idle_pc_state) {
        kmsgf("event=payload_drm_atomic_idle_pc_state_prop id=%u value=%llu",
            crtc_idle_pc_state,
            (unsigned long long)target_options->crtc_idle_pc_state);
        payload_acm_markerf("event=payload_drm_atomic_idle_pc_state_prop id=%u value=%llu",
            crtc_idle_pc_state,
            (unsigned long long)target_options->crtc_idle_pc_state);
        payload_hid_markerf("atomic_idle_pc prop=%u val=%llu",
            crtc_idle_pc_state,
            (unsigned long long)target_options->crtc_idle_pc_state);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_idle_pc_state_prop id=%u value=%llu",
            crtc_idle_pc_state,
            (unsigned long long)target_options->crtc_idle_pc_state);
#endif
    }
    if (target_options != 0 &&
            target_options->set_crtc_vm_request_state_on_target) {
        kmsgf("event=payload_drm_atomic_vm_request_state_prop id=%u value=%llu",
            crtc_vm_request_state,
            (unsigned long long)target_options->crtc_vm_request_state_target);
        payload_acm_markerf("event=payload_drm_atomic_vm_request_state_prop id=%u value=%llu",
            crtc_vm_request_state,
            (unsigned long long)target_options->crtc_vm_request_state_target);
        payload_hid_markerf("atomic_vmreq prop=%u val=%llu",
            crtc_vm_request_state,
            (unsigned long long)target_options->crtc_vm_request_state_target);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_vm_request_state_prop id=%u value=%llu",
            crtc_vm_request_state,
            (unsigned long long)target_options->crtc_vm_request_state_target);
#endif
    }
    if (target_options != 0 && target_options->set_crtc_frame_data_fb) {
        memset(&frame_data, 0, sizeof(frame_data));
        frame_data.count = 1;
        frame_data.fb_ids[0] = fb_id;
        crtc_frame_data_value = (uint64_t)(uintptr_t)&frame_data;
        kmsgf("event=payload_drm_atomic_frame_data_prop id=%u value=%llu count=%u fb0=%u",
            crtc_frame_data, (unsigned long long)crtc_frame_data_value,
            frame_data.count, frame_data.fb_ids[0]);
        payload_acm_markerf("event=payload_drm_atomic_frame_data_prop id=%u value=%llu count=%u fb0=%u",
            crtc_frame_data, (unsigned long long)crtc_frame_data_value,
            frame_data.count, frame_data.fb_ids[0]);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_frame_data_prop id=%u count=%u fb0=%u",
            crtc_frame_data, frame_data.count, frame_data.fb_ids[0]);
#endif
    }

    memset(&blob, 0, sizeof(blob));
    blob.data = (uint64_t)(uintptr_t)mode;
    blob.length = sizeof(*mode);
    if (ioctl(fd, DRM_IOCTL_MODE_CREATEPROPBLOB, &blob) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_blob_failed errno=%d", saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_blob_failed errno=%d",
            saved_errno);
        payload_hid_markerf("atomic_blob_fail errno=%d", saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_blob_failed errno=%d", saved_errno);
#endif
        if (demura_clone_blob != 0) {
            memset(&destroy_blob, 0, sizeof(destroy_blob));
            destroy_blob.blob_id = demura_clone_blob;
            (void)ioctl(fd, DRM_IOCTL_MODE_DESTROYPROPBLOB, &destroy_blob);
        }
        errno = saved_errno;
        return -1;
    }

    objs[0] = connector_id;
    counts[0] = 0;
    props[counts[0]] = conn_crtc_id;
    values[counts[0]] = crtc_id;
    counts[0]++;
    if (target_options != 0 && target_options->set_frame_trigger_mode) {
        props[counts[0]] = conn_frame_trigger_mode;
        values[counts[0]] = target_options->frame_trigger_mode;
        counts[0]++;
    }
    if (target_options != 0 && target_options->set_dsc_mode) {
        props[counts[0]] = conn_dsc_mode;
        values[counts[0]] = target_options->dsc_mode;
        counts[0]++;
    }
    if (target_options != 0 && target_options->set_topology_control) {
        props[counts[0]] = conn_topology_control;
        values[counts[0]] = target_options->topology_control;
        counts[0]++;
    }
    if (target_options != 0 && target_options->set_power_mode) {
        props[counts[0]] = conn_power_mode;
        values[counts[0]] = target_options->power_mode;
        counts[0]++;
    }
    if (target_options != 0 && target_options->set_dpms) {
        props[counts[0]] = conn_dpms;
        values[counts[0]] = target_options->dpms;
        counts[0]++;
    }
    if (target_options != 0 && target_options->set_lp) {
        props[counts[0]] = conn_lp;
        values[counts[0]] = target_options->lp;
        counts[0]++;
    }
    if (target_options != 0 && target_options->set_autorefresh) {
        props[counts[0]] = conn_autorefresh;
        values[counts[0]] = target_options->autorefresh;
        counts[0]++;
    }
    if (target_options != 0 && target_options->set_avr_step_state) {
        props[counts[0]] = conn_avr_step_state;
        values[counts[0]] = target_options->avr_step_state;
        counts[0]++;
    }
    if (target_options != 0 && target_options->set_dyn_transfer_time) {
        props[counts[0]] = conn_dyn_transfer_time;
        values[counts[0]] = target_options->dyn_transfer_time;
        counts[0]++;
    }
    if (target_options != 0 && target_options->set_bpp_mode) {
        props[counts[0]] = conn_bpp_mode;
        values[counts[0]] = target_options->bpp_mode;
        counts[0]++;
    }
    if (target_options != 0 && target_options->set_bl_scale) {
        props[counts[0]] = conn_bl_scale;
        values[counts[0]] = target_options->bl_scale;
        counts[0]++;
    }
    if (target_options != 0 && target_options->set_sv_bl_scale) {
        props[counts[0]] = conn_sv_bl_scale;
        values[counts[0]] = target_options->sv_bl_scale;
        counts[0]++;
    }
    if (target_options != 0 && target_options->set_dimming_dyn_ctrl) {
        props[counts[0]] = conn_dimming_dyn_ctrl;
        values[counts[0]] = target_options->dimming_dyn_ctrl;
        counts[0]++;
    }
    if (target_options != 0 && target_options->set_connector_roi_full) {
        props[counts[0]] = conn_roi_v1;
        values[counts[0]] = conn_roi_value;
        counts[0]++;
    }
    if (target_options != 0 && target_options->set_brightness) {
        props[counts[0]] = conn_brightness;
        values[counts[0]] = target_options->brightness;
        counts[0]++;
    }
    if (demura_clone_blob != 0) {
        props[counts[0]] = conn_demura_panel_id;
        values[counts[0]] = demura_clone_blob;
        counts[0]++;
    }
    if (have_conn_retire_fence) {
        props[counts[0]] = conn_retire_fence;
        values[counts[0]] = conn_retire_fence_value;
        counts[0]++;
    }

    crtc_prop_offset = counts[0];
    objs[1] = crtc_id;
    counts[1] = 2;
    props[crtc_prop_offset] = crtc_mode_id;
    values[crtc_prop_offset] = blob.blob_id;
    props[crtc_prop_offset + 1] = crtc_active;
    values[crtc_prop_offset + 1] = 1;
    if (target_options != 0 && target_options->set_crtc_roi_full) {
        props[crtc_prop_offset + counts[1]] = crtc_roi_v1;
        values[crtc_prop_offset + counts[1]] = crtc_roi_value;
        counts[1]++;
    }
    if (target_options != 0 && target_options->set_crtc_dim_layer_clear) {
        props[crtc_prop_offset + counts[1]] = crtc_dim_layer_v1;
        values[crtc_prop_offset + counts[1]] = 0;
        counts[1]++;
    }
    if (target_options != 0 && target_options->set_crtc_idle_pc_state) {
        props[crtc_prop_offset + counts[1]] = crtc_idle_pc_state;
        values[crtc_prop_offset + counts[1]] =
            target_options->crtc_idle_pc_state;
        counts[1]++;
    }
    if (target_options != 0 &&
            target_options->set_crtc_vm_request_state_on_target) {
        props[crtc_prop_offset + counts[1]] = crtc_vm_request_state;
        values[crtc_prop_offset + counts[1]] =
            target_options->crtc_vm_request_state_target;
        counts[1]++;
    }
    if (target_options != 0 && target_options->set_crtc_frame_data_fb) {
        props[crtc_prop_offset + counts[1]] = crtc_frame_data;
        values[crtc_prop_offset + counts[1]] = crtc_frame_data_value;
        counts[1]++;
    }
    if (have_crtc_out_fence_ptr) {
        props[crtc_prop_offset + counts[1]] = crtc_out_fence_ptr;
        values[crtc_prop_offset + counts[1]] = crtc_out_fence_value;
        counts[1]++;
    }
    if (have_crtc_output_fence_offset) {
        props[crtc_prop_offset + counts[1]] = crtc_output_fence_offset;
        values[crtc_prop_offset + counts[1]] =
            crtc_output_fence_offset_value;
        counts[1]++;
    }

    plane_prop_offset = crtc_prop_offset + counts[1];
    objs[2] = plane_id;
    counts[2] = 10;
    props[plane_prop_offset] = plane_fb_id;
    values[plane_prop_offset] = fb_id;
    props[plane_prop_offset + 1] = plane_crtc_id;
    values[plane_prop_offset + 1] = crtc_id;
    props[plane_prop_offset + 2] = plane_src_x;
    values[plane_prop_offset + 2] = 0;
    props[plane_prop_offset + 3] = plane_src_y;
    values[plane_prop_offset + 3] = 0;
    props[plane_prop_offset + 4] = plane_src_w;
    values[plane_prop_offset + 4] = (uint64_t)mode->hdisplay << 16;
    props[plane_prop_offset + 5] = plane_src_h;
    values[plane_prop_offset + 5] = (uint64_t)mode->vdisplay << 16;
    props[plane_prop_offset + 6] = plane_crtc_x;
    values[plane_prop_offset + 6] = 0;
    props[plane_prop_offset + 7] = plane_crtc_y;
    values[plane_prop_offset + 7] = 0;
    props[plane_prop_offset + 8] = plane_crtc_w;
    values[plane_prop_offset + 8] = mode->hdisplay;
    props[plane_prop_offset + 9] = plane_crtc_h;
    values[plane_prop_offset + 9] = mode->vdisplay;
    if (target_options != 0 && target_options->set_plane_src_config) {
        props[plane_prop_offset + counts[2]] = plane_src_config;
        values[plane_prop_offset + counts[2]] =
            target_options->plane_src_config;
        counts[2]++;
    }
    if (target_options != 0 && target_options->set_plane_input_fence) {
        props[plane_prop_offset + counts[2]] = plane_input_fence;
        values[plane_prop_offset + counts[2]] =
            target_options->plane_input_fence;
        counts[2]++;
    }

    kmsgf("event=payload_drm_atomic_request obj0=%u count0=%u prop0=%u value0=%llu frame_trigger_prop=%u frame_trigger_value=%llu dsc_prop=%u dsc_value=%llu topology_prop=%u topology_value=%llu power_prop=%u power_value=%llu dpms_prop=%u dpms_value=%llu lp_prop=%u lp_value=%llu autorefresh_prop=%u autorefresh_value=%llu avr_step_state_prop=%u avr_step_state_value=%llu bl_scale_prop=%u bl_scale_value=%llu sv_bl_scale_prop=%u sv_bl_scale_value=%llu brightness_prop=%u brightness_value=%llu dim_layer_prop=%u dim_layer_value=%llu idle_pc_state_prop=%u idle_pc_state_value=%llu vm_request_state_prop=%u vm_request_state_value=%llu plane_src_config_prop=%u plane_src_config_value=%llu plane_input_fence_prop=%u plane_input_fence_value=%llu obj1=%u count1=%u prop1=%u value1=%llu prop2=%u value2=%llu",
        objs[0], counts[0], props[0], (unsigned long long)values[0],
        target_options != 0 && target_options->set_frame_trigger_mode ?
            conn_frame_trigger_mode : 0,
        target_options != 0 && target_options->set_frame_trigger_mode ?
            (unsigned long long)target_options->frame_trigger_mode : 0ULL,
        target_options != 0 && target_options->set_dsc_mode ?
            conn_dsc_mode : 0,
        target_options != 0 && target_options->set_dsc_mode ?
            (unsigned long long)target_options->dsc_mode : 0ULL,
        target_options != 0 && target_options->set_topology_control ?
            conn_topology_control : 0,
        target_options != 0 && target_options->set_topology_control ?
            (unsigned long long)target_options->topology_control : 0ULL,
        target_options != 0 && target_options->set_power_mode ?
            conn_power_mode : 0,
        target_options != 0 && target_options->set_power_mode ?
            (unsigned long long)target_options->power_mode : 0ULL,
        target_options != 0 && target_options->set_dpms ?
            conn_dpms : 0,
        target_options != 0 && target_options->set_dpms ?
            (unsigned long long)target_options->dpms : 0ULL,
        target_options != 0 && target_options->set_lp ?
            conn_lp : 0,
        target_options != 0 && target_options->set_lp ?
            (unsigned long long)target_options->lp : 0ULL,
        target_options != 0 && target_options->set_autorefresh ?
            conn_autorefresh : 0,
        target_options != 0 && target_options->set_autorefresh ?
            (unsigned long long)target_options->autorefresh : 0ULL,
        target_options != 0 && target_options->set_avr_step_state ?
            conn_avr_step_state : 0,
        target_options != 0 && target_options->set_avr_step_state ?
            (unsigned long long)target_options->avr_step_state : 0ULL,
        target_options != 0 && target_options->set_bl_scale ?
            conn_bl_scale : 0,
        target_options != 0 && target_options->set_bl_scale ?
            (unsigned long long)target_options->bl_scale : 0ULL,
        target_options != 0 && target_options->set_sv_bl_scale ?
            conn_sv_bl_scale : 0,
        target_options != 0 && target_options->set_sv_bl_scale ?
            (unsigned long long)target_options->sv_bl_scale : 0ULL,
        target_options != 0 && target_options->set_brightness ?
            conn_brightness : 0,
        target_options != 0 && target_options->set_brightness ?
            (unsigned long long)target_options->brightness : 0ULL,
        target_options != 0 && target_options->set_crtc_dim_layer_clear ?
            crtc_dim_layer_v1 : 0,
        target_options != 0 && target_options->set_crtc_dim_layer_clear ?
            0ULL : 0ULL,
        target_options != 0 && target_options->set_crtc_idle_pc_state ?
            crtc_idle_pc_state : 0,
        target_options != 0 && target_options->set_crtc_idle_pc_state ?
            (unsigned long long)target_options->crtc_idle_pc_state : 0ULL,
        target_options != 0 &&
                target_options->set_crtc_vm_request_state_on_target ?
            crtc_vm_request_state : 0,
        target_options != 0 &&
                target_options->set_crtc_vm_request_state_on_target ?
            (unsigned long long)target_options->crtc_vm_request_state_target : 0ULL,
        target_options != 0 && target_options->set_plane_src_config ?
            plane_src_config : 0,
        target_options != 0 && target_options->set_plane_src_config ?
            (unsigned long long)target_options->plane_src_config : 0ULL,
        target_options != 0 && target_options->set_plane_input_fence ?
            plane_input_fence : 0,
        target_options != 0 && target_options->set_plane_input_fence ?
            (unsigned long long)target_options->plane_input_fence : 0ULL,
        objs[1], counts[1], props[crtc_prop_offset],
        (unsigned long long)values[crtc_prop_offset],
        props[crtc_prop_offset + 1],
        (unsigned long long)values[crtc_prop_offset + 1]);
    payload_acm_markerf("event=payload_drm_atomic_request conn=%u/%llu ft=%u/%llu dsc=%u/%llu top=%u/%llu power=%u/%llu dpms=%u/%llu lp=%u/%llu ar=%u/%llu avr=%u/%llu bl=%u/%llu sv_bl=%u/%llu bright=%u/%llu idle_pc=%u/%llu vmreq=%u/%llu crtc=%u mode=%u/%llu active=%u/%llu",
        objs[0], (unsigned long long)values[0],
        target_options != 0 && target_options->set_frame_trigger_mode ?
            conn_frame_trigger_mode : 0,
        target_options != 0 && target_options->set_frame_trigger_mode ?
            (unsigned long long)target_options->frame_trigger_mode : 0ULL,
        target_options != 0 && target_options->set_dsc_mode ?
            conn_dsc_mode : 0,
        target_options != 0 && target_options->set_dsc_mode ?
            (unsigned long long)target_options->dsc_mode : 0ULL,
        target_options != 0 && target_options->set_topology_control ?
            conn_topology_control : 0,
        target_options != 0 && target_options->set_topology_control ?
            (unsigned long long)target_options->topology_control : 0ULL,
        target_options != 0 && target_options->set_power_mode ?
            conn_power_mode : 0,
        target_options != 0 && target_options->set_power_mode ?
            (unsigned long long)target_options->power_mode : 0ULL,
        target_options != 0 && target_options->set_dpms ?
            conn_dpms : 0,
        target_options != 0 && target_options->set_dpms ?
            (unsigned long long)target_options->dpms : 0ULL,
        target_options != 0 && target_options->set_lp ?
            conn_lp : 0,
        target_options != 0 && target_options->set_lp ?
            (unsigned long long)target_options->lp : 0ULL,
        target_options != 0 && target_options->set_autorefresh ?
            conn_autorefresh : 0,
        target_options != 0 && target_options->set_autorefresh ?
            (unsigned long long)target_options->autorefresh : 0ULL,
        target_options != 0 && target_options->set_avr_step_state ?
            conn_avr_step_state : 0,
        target_options != 0 && target_options->set_avr_step_state ?
            (unsigned long long)target_options->avr_step_state : 0ULL,
        target_options != 0 && target_options->set_bl_scale ?
            conn_bl_scale : 0,
        target_options != 0 && target_options->set_bl_scale ?
            (unsigned long long)target_options->bl_scale : 0ULL,
        target_options != 0 && target_options->set_sv_bl_scale ?
            conn_sv_bl_scale : 0,
        target_options != 0 && target_options->set_sv_bl_scale ?
            (unsigned long long)target_options->sv_bl_scale : 0ULL,
        target_options != 0 && target_options->set_brightness ?
            conn_brightness : 0,
        target_options != 0 && target_options->set_brightness ?
            (unsigned long long)target_options->brightness : 0ULL,
        target_options != 0 && target_options->set_crtc_idle_pc_state ?
            crtc_idle_pc_state : 0,
        target_options != 0 && target_options->set_crtc_idle_pc_state ?
            (unsigned long long)target_options->crtc_idle_pc_state : 0ULL,
        target_options != 0 &&
                target_options->set_crtc_vm_request_state_on_target ?
            crtc_vm_request_state : 0,
        target_options != 0 &&
                target_options->set_crtc_vm_request_state_on_target ?
            (unsigned long long)target_options->crtc_vm_request_state_target : 0ULL,
        objs[1], props[crtc_prop_offset],
        (unsigned long long)values[crtc_prop_offset],
        props[crtc_prop_offset + 1],
        (unsigned long long)values[crtc_prop_offset + 1]);
    kmsgf("event=payload_drm_atomic_request obj2=%u count2=%u fb=%u/%llu crtc=%u/%llu src=%u,%u,%u,%u values=%llu,%llu,%llu,%llu crtc_box=%u,%u,%u,%u values=%llu,%llu,%llu,%llu",
        objs[2], counts[2],
        props[plane_prop_offset],
        (unsigned long long)values[plane_prop_offset],
        props[plane_prop_offset + 1],
        (unsigned long long)values[plane_prop_offset + 1],
        props[plane_prop_offset + 2], props[plane_prop_offset + 3],
        props[plane_prop_offset + 4], props[plane_prop_offset + 5],
        (unsigned long long)values[plane_prop_offset + 2],
        (unsigned long long)values[plane_prop_offset + 3],
        (unsigned long long)values[plane_prop_offset + 4],
        (unsigned long long)values[plane_prop_offset + 5],
        props[plane_prop_offset + 6], props[plane_prop_offset + 7],
        props[plane_prop_offset + 8], props[plane_prop_offset + 9],
        (unsigned long long)values[plane_prop_offset + 6],
        (unsigned long long)values[plane_prop_offset + 7],
        (unsigned long long)values[plane_prop_offset + 8],
        (unsigned long long)values[plane_prop_offset + 9]);
    payload_acm_markerf("event=payload_drm_atomic_request plane=%u fb=%u/%llu crtc=%u/%llu src=%llu,%llu,%llu,%llu box=%llu,%llu,%llu,%llu",
        objs[2], props[plane_prop_offset],
        (unsigned long long)values[plane_prop_offset],
        props[plane_prop_offset + 1],
        (unsigned long long)values[plane_prop_offset + 1],
        (unsigned long long)values[plane_prop_offset + 2],
        (unsigned long long)values[plane_prop_offset + 3],
        (unsigned long long)values[plane_prop_offset + 4],
        (unsigned long long)values[plane_prop_offset + 5],
        (unsigned long long)values[plane_prop_offset + 6],
        (unsigned long long)values[plane_prop_offset + 7],
        (unsigned long long)values[plane_prop_offset + 8],
        (unsigned long long)values[plane_prop_offset + 9]);
    payload_hid_markerf("atomic_request req=%u fb=%u mode_blob=%llu box=%ux%u",
        request_index, fb_id, (unsigned long long)blob.blob_id,
        mode->hdisplay, mode->vdisplay);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    if (g_drm_pmsg_atomic_detail_markers_enabled) {
        pmsg_markerf("event=payload_drm_atomic_request c=%u/%u mode=%u/%llu active=%u/%llu",
            objs[0], (unsigned int)values[0], props[crtc_prop_offset],
            (unsigned long long)values[crtc_prop_offset],
            props[crtc_prop_offset + 1],
            (unsigned long long)values[crtc_prop_offset + 1]);
        pmsg_markerf("event=payload_drm_atomic_request plane=%u fb=%u/%llu crtc=%u/%llu",
            objs[2], props[plane_prop_offset],
            (unsigned long long)values[plane_prop_offset],
            props[plane_prop_offset + 1],
            (unsigned long long)values[plane_prop_offset + 1]);
        pmsg_markerf("event=payload_drm_atomic_request src=%llu,%llu,%llu,%llu box=%llu,%llu,%llu,%llu",
            (unsigned long long)values[plane_prop_offset + 2],
            (unsigned long long)values[plane_prop_offset + 3],
            (unsigned long long)values[plane_prop_offset + 4],
            (unsigned long long)values[plane_prop_offset + 5],
            (unsigned long long)values[plane_prop_offset + 6],
            (unsigned long long)values[plane_prop_offset + 7],
            (unsigned long long)values[plane_prop_offset + 8],
            (unsigned long long)values[plane_prop_offset + 9]);
    }
#endif

    memset(&atomic, 0, sizeof(atomic));
    atomic.flags = target_options != 0 && target_options->no_allow_modeset ?
        0 : DRM_MODE_ATOMIC_ALLOW_MODESET;
    if (test_only) {
        atomic.flags |= DRM_MODE_ATOMIC_TEST_ONLY;
    }
    if (nonblock) {
        atomic.flags |= DRM_MODE_ATOMIC_NONBLOCK;
    }
    atomic.count_objs = 3;
    atomic.objs_ptr = (uint64_t)(uintptr_t)objs;
    atomic.count_props_ptr = (uint64_t)(uintptr_t)counts;
    atomic.props_ptr = (uint64_t)(uintptr_t)props;
    atomic.prop_values_ptr = (uint64_t)(uintptr_t)values;
    if (!test_only && target_options != 0 &&
            target_options->set_msm_display_early_wakeup) {
        (void)drm_msm_display_early_wakeup(fd, crtc_id,
            "pre-real-atomic");
    }
    if (!test_only && target_options != 0 &&
            target_options->set_msm_early_ept_hint) {
        (void)drm_msm_early_ept_hint(fd, connector_id,
            target_options->msm_early_ept_offset_ms, "pre-real-atomic");
    }
    if (!test_only && target_options != 0 &&
            target_options->set_msm_expected_present_hint) {
        (void)drm_msm_expected_present_hint(fd, crtc_id,
            target_options->msm_expected_present_offset_ms,
            target_options->msm_expected_present_frame_interval_ns,
            "pre-real-atomic");
    }
    if (add_stock_poweron_fences || add_stock_poweron_fence_offsets) {
        kmsgf("event=payload_drm_stock_poweron_fence_request phase=atomic request=%u conn_prop=%u conn_ptr=%llu crtc_prop=%u crtc_ptr=%llu crtc_offset_prop=%u crtc_offset_ptr=%llu crtc_offset_count=%u crtc_offset_flags=0x%x conn_offset_prop=%u count0=%u count1=%u",
            request_index, have_conn_retire_fence ? conn_retire_fence : 0,
            (unsigned long long)conn_retire_fence_value,
            have_crtc_out_fence_ptr ? crtc_out_fence_ptr : 0,
            (unsigned long long)crtc_out_fence_value,
            have_crtc_output_fence_offset ? crtc_output_fence_offset : 0,
            (unsigned long long)crtc_output_fence_offset_value,
            add_stock_poweron_fence_offsets ? stock_sync_points.count : 0,
            add_stock_poweron_fence_offsets ? stock_sync_points.points[0].flags : 0,
            have_conn_retire_fence_offset ? conn_retire_fence_offset : 0,
            counts[0], counts[1]);
        payload_acm_markerf("event=payload_drm_stock_poweron_fence_request phase=atomic req=%u conn_prop=%u crtc_prop=%u crtc_offset_prop=%u conn_offset_prop=%u count=%u/%u",
            request_index, have_conn_retire_fence ? conn_retire_fence : 0,
            have_crtc_out_fence_ptr ? crtc_out_fence_ptr : 0,
            have_crtc_output_fence_offset ? crtc_output_fence_offset : 0,
            have_conn_retire_fence_offset ? conn_retire_fence_offset : 0,
            counts[0], counts[1]);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_stock_poweron_fence_request phase=atomic req=%u conn_prop=%u crtc_prop=%u crtc_offset_prop=%u",
            request_index, have_conn_retire_fence ? conn_retire_fence : 0,
            have_crtc_out_fence_ptr ? crtc_out_fence_ptr : 0,
            have_crtc_output_fence_offset ? crtc_output_fence_offset : 0);
#endif
    }
    ret = ioctl(fd, DRM_IOCTL_MODE_ATOMIC, &atomic);
    saved_errno = errno;
    kmsgf("event=payload_drm_atomic_result request=%u test_only=%d nonblock=%d flags=0x%x ret=%d errno=%d connector=%u crtc=%u plane=%u fb=%u",
        request_index, test_only, nonblock, atomic.flags, ret,
        ret == 0 ? 0 : saved_errno,
        connector_id, crtc_id, plane_id, fb_id);
    payload_acm_markerf("event=payload_drm_atomic_result req=%u test=%d nb=%d flags=0x%x ret=%d errno=%d conn=%u crtc=%u plane=%u fb=%u",
        request_index, test_only, nonblock, atomic.flags, ret,
        ret == 0 ? 0 : saved_errno,
        connector_id, crtc_id, plane_id, fb_id);
    payload_hid_markerf("atomic_result req=%u test=%d ret=%d errno=%d",
        request_index, test_only, ret, ret == 0 ? 0 : saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_atomic_result req=%u test=%d nb=%d ret=%d errno=%d",
        request_index, test_only, nonblock, ret,
        ret == 0 ? 0 : saved_errno);
#endif
    if (add_stock_poweron_fences) {
        kmsgf("event=payload_drm_stock_poweron_fence_result phase=atomic request=%u ret=%d errno=%d conn_retire_fd=%lld crtc_out_fd=%lld",
            request_index, ret, ret == 0 ? 0 : saved_errno,
            (long long)conn_retire_fence_fd,
            (long long)crtc_out_fence_fd);
        payload_acm_markerf("event=payload_drm_stock_poweron_fence_result phase=atomic req=%u ret=%d errno=%d conn_fd=%lld crtc_fd=%lld",
            request_index, ret, ret == 0 ? 0 : saved_errno,
            (long long)conn_retire_fence_fd,
            (long long)crtc_out_fence_fd);
        payload_hid_markerf("stock_fence_result phase=atomic ret=%d err=%d cf=%lld of=%lld",
            ret, ret == 0 ? 0 : saved_errno,
            (long long)conn_retire_fence_fd,
            (long long)crtc_out_fence_fd);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_stock_poweron_fence_result phase=atomic req=%u ret=%d errno=%d conn_fd=%lld crtc_fd=%lld",
            request_index, ret, ret == 0 ? 0 : saved_errno,
            (long long)conn_retire_fence_fd,
            (long long)crtc_out_fence_fd);
#endif
        drm_wait_and_close_stock_fence("atomic", "connector_retire",
            request_index, conn_retire_fence_fd);
        drm_wait_and_close_stock_fence("atomic", "crtc_out",
            request_index, crtc_out_fence_fd);
    }

    memset(&destroy_blob, 0, sizeof(destroy_blob));
    destroy_blob.blob_id = blob.blob_id;
    (void)ioctl(fd, DRM_IOCTL_MODE_DESTROYPROPBLOB, &destroy_blob);
    if (demura_clone_blob != 0) {
        memset(&destroy_blob, 0, sizeof(destroy_blob));
        destroy_blob.blob_id = demura_clone_blob;
        (void)ioctl(fd, DRM_IOCTL_MODE_DESTROYPROPBLOB, &destroy_blob);
    }

    if (ret != 0) {
        kmsgf("event=payload_drm_atomic_commit_failed connector=%u crtc=%u plane=%u fb=%u errno=%d",
            connector_id, crtc_id, plane_id, fb_id, saved_errno);
        payload_acm_markerf("event=payload_drm_atomic_commit_failed conn=%u crtc=%u plane=%u fb=%u errno=%d",
            connector_id, crtc_id, plane_id, fb_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_commit_failed plane=%u errno=%d",
            plane_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    kmsgf("event=payload_drm_atomic_done connector=%u crtc=%u plane=%u fb=%u nonblock=%d result=ok",
        connector_id, crtc_id, plane_id, fb_id, nonblock);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_atomic_done plane=%u nb=%d result=ok",
        plane_id, nonblock);
#endif
    return 0;
}

static int drm_atomic_plane_only_apply(int fd, uint32_t crtc_id, uint32_t plane_id,
        uint32_t fb_id, const struct drm_mode_modeinfo *mode, int test_only,
        uint32_t request_index) {
    struct drm_mode_atomic atomic;
    uint32_t plane_fb_id = 0;
    uint32_t plane_crtc_id = 0;
    uint32_t plane_src_x = 0;
    uint32_t plane_src_y = 0;
    uint32_t plane_src_w = 0;
    uint32_t plane_src_h = 0;
    uint32_t plane_crtc_x = 0;
    uint32_t plane_crtc_y = 0;
    uint32_t plane_crtc_w = 0;
    uint32_t plane_crtc_h = 0;
    uint32_t objs[1];
    uint32_t counts[1];
    uint32_t props[10];
    uint64_t values[10];
    int ret;
    int saved_errno;

    kmsgf("event=payload_drm_plane_only_begin request=%u test_only=%d crtc=%u plane=%u fb=%u mode=%ux%u",
        request_index, test_only, crtc_id, plane_id, fb_id,
        mode->hdisplay, mode->vdisplay);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_plane_only_begin req=%u test=%d crtc=%u plane=%u",
        request_index, test_only, crtc_id, plane_id);
#endif

    if (drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "FB_ID", &plane_fb_id, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "CRTC_ID", &plane_crtc_id, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "SRC_X", &plane_src_x, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "SRC_Y", &plane_src_y, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "SRC_W", &plane_src_w, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "SRC_H", &plane_src_h, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "CRTC_X", &plane_crtc_x, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "CRTC_Y", &plane_crtc_y, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "CRTC_W", &plane_crtc_w, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "CRTC_H", &plane_crtc_h, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_plane_only_props_failed crtc=%u plane=%u errno=%d",
            crtc_id, plane_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_plane_only_props_failed crtc=%u plane=%u errno=%d",
            crtc_id, plane_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }

    objs[0] = plane_id;
    counts[0] = 10;
    props[0] = plane_fb_id;
    values[0] = fb_id;
    props[1] = plane_crtc_id;
    values[1] = crtc_id;
    props[2] = plane_src_x;
    values[2] = 0;
    props[3] = plane_src_y;
    values[3] = 0;
    props[4] = plane_src_w;
    values[4] = (uint64_t)mode->hdisplay << 16;
    props[5] = plane_src_h;
    values[5] = (uint64_t)mode->vdisplay << 16;
    props[6] = plane_crtc_x;
    values[6] = 0;
    props[7] = plane_crtc_y;
    values[7] = 0;
    props[8] = plane_crtc_w;
    values[8] = mode->hdisplay;
    props[9] = plane_crtc_h;
    values[9] = mode->vdisplay;

    kmsgf("event=payload_drm_plane_only_request plane=%u fb=%u/%llu crtc=%u/%llu src=%llu,%llu,%llu,%llu box=%llu,%llu,%llu,%llu",
        objs[0], props[0], (unsigned long long)values[0],
        props[1], (unsigned long long)values[1],
        (unsigned long long)values[2], (unsigned long long)values[3],
        (unsigned long long)values[4], (unsigned long long)values[5],
        (unsigned long long)values[6], (unsigned long long)values[7],
        (unsigned long long)values[8], (unsigned long long)values[9]);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_plane_only_request plane=%u fb=%u/%llu crtc=%u/%llu",
        objs[0], props[0], (unsigned long long)values[0],
        props[1], (unsigned long long)values[1]);
#endif

    memset(&atomic, 0, sizeof(atomic));
    atomic.flags = 0;
    if (test_only) {
        atomic.flags |= DRM_MODE_ATOMIC_TEST_ONLY;
    }
    atomic.count_objs = 1;
    atomic.objs_ptr = (uint64_t)(uintptr_t)objs;
    atomic.count_props_ptr = (uint64_t)(uintptr_t)counts;
    atomic.props_ptr = (uint64_t)(uintptr_t)props;
    atomic.prop_values_ptr = (uint64_t)(uintptr_t)values;
    ret = ioctl(fd, DRM_IOCTL_MODE_ATOMIC, &atomic);
    saved_errno = errno;
    kmsgf("event=payload_drm_plane_only_result request=%u test_only=%d flags=0x%x ret=%d errno=%d crtc=%u plane=%u fb=%u",
        request_index, test_only, atomic.flags, ret,
        ret == 0 ? 0 : saved_errno, crtc_id, plane_id, fb_id);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_plane_only_result req=%u test=%d ret=%d errno=%d",
        request_index, test_only, ret,
        ret == 0 ? 0 : saved_errno);
#endif
    if (ret != 0) {
        errno = saved_errno;
        return -1;
    }
    return 0;
}

static int drm_atomic_repaint_apply(int fd, uint32_t crtc_id,
        uint32_t plane_id, uint32_t fb_id,
        const struct drm_mode_modeinfo *mode, int test_only, int nonblock,
        uint32_t request_index, const char *phase, int log_detail) {
    struct drm_mode_atomic atomic;
    uint32_t plane_fb_id = 0;
    uint32_t plane_crtc_id = 0;
    uint32_t plane_src_x = 0;
    uint32_t plane_src_y = 0;
    uint32_t plane_src_w = 0;
    uint32_t plane_src_h = 0;
    uint32_t plane_crtc_x = 0;
    uint32_t plane_crtc_y = 0;
    uint32_t plane_crtc_w = 0;
    uint32_t plane_crtc_h = 0;
    uint32_t objs[1];
    uint32_t counts[1];
    uint32_t props[10];
    uint64_t values[10];
    int ret;
    int saved_errno;

    if (drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "FB_ID", &plane_fb_id, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "CRTC_ID", &plane_crtc_id, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "SRC_X", &plane_src_x, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "SRC_Y", &plane_src_y, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "SRC_W", &plane_src_w, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "SRC_H", &plane_src_h, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "CRTC_X", &plane_crtc_x, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "CRTC_Y", &plane_crtc_y, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "CRTC_W", &plane_crtc_w, 0) != 0 ||
            drm_find_property(fd, plane_id, DRM_MODE_OBJECT_PLANE,
                "CRTC_H", &plane_crtc_h, 0) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_repaint_props_failed phase=%s req=%u crtc=%u plane=%u errno=%d",
            phase, request_index, crtc_id, plane_id, saved_errno);
        payload_acm_markerf("event=payload_drm_repaint_props_failed phase=%s req=%u plane=%u errno=%d",
            phase, request_index, plane_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_repaint_props_failed phase=%s req=%u plane=%u errno=%d",
            phase, request_index, plane_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }

    objs[0] = plane_id;
    counts[0] = 10;
    props[0] = plane_fb_id;
    values[0] = fb_id;
    props[1] = plane_crtc_id;
    values[1] = crtc_id;
    props[2] = plane_src_x;
    values[2] = 0;
    props[3] = plane_src_y;
    values[3] = 0;
    props[4] = plane_src_w;
    values[4] = (uint64_t)mode->hdisplay << 16;
    props[5] = plane_src_h;
    values[5] = (uint64_t)mode->vdisplay << 16;
    props[6] = plane_crtc_x;
    values[6] = 0;
    props[7] = plane_crtc_y;
    values[7] = 0;
    props[8] = plane_crtc_w;
    values[8] = mode->hdisplay;
    props[9] = plane_crtc_h;
    values[9] = mode->vdisplay;

    memset(&atomic, 0, sizeof(atomic));
    atomic.flags = 0;
    if (test_only) {
        atomic.flags |= DRM_MODE_ATOMIC_TEST_ONLY;
    } else if (nonblock) {
        atomic.flags |= DRM_MODE_ATOMIC_NONBLOCK;
    }
    atomic.count_objs = 1;
    atomic.objs_ptr = (uint64_t)(uintptr_t)objs;
    atomic.count_props_ptr = (uint64_t)(uintptr_t)counts;
    atomic.props_ptr = (uint64_t)(uintptr_t)props;
    atomic.prop_values_ptr = (uint64_t)(uintptr_t)values;

    ret = ioctl(fd, DRM_IOCTL_MODE_ATOMIC, &atomic);
    saved_errno = ret == 0 ? 0 : errno;
    if (log_detail || ret != 0) {
        kmsgf("event=payload_drm_atomic_repaint_result phase=%s req=%u test_only=%d nonblock=%d flags=0x%x ret=%d errno=%d plane=%u fb=%u props=%u/%u/%u/%u/%u/%u/%u/%u/%u/%u values=%llu/%llu/%llu/%llu/%llu/%llu/%llu/%llu/%llu/%llu",
            phase, request_index, test_only, nonblock, atomic.flags, ret,
            saved_errno, plane_id, fb_id,
            props[0], props[1], props[2], props[3], props[4], props[5],
            props[6], props[7], props[8], props[9],
            (unsigned long long)values[0],
            (unsigned long long)values[1],
            (unsigned long long)values[2],
            (unsigned long long)values[3],
            (unsigned long long)values[4],
            (unsigned long long)values[5],
            (unsigned long long)values[6],
            (unsigned long long)values[7],
            (unsigned long long)values[8],
            (unsigned long long)values[9]);
        payload_acm_markerf("event=payload_drm_atomic_repaint_result phase=%s req=%u test=%d nb=%d ret=%d errno=%d plane=%u fb=%u",
            phase, request_index, test_only, nonblock, ret, saved_errno,
            plane_id, fb_id);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_repaint_result phase=%s req=%u test=%d nb=%d ret=%d errno=%d fb=%u",
            phase, request_index, test_only, nonblock, ret, saved_errno,
            fb_id);
#endif
    }
    if (ret != 0) {
        errno = saved_errno;
        return -1;
    }
    return 0;
}

static int drm_atomic_repaint_pump_sleep(int fd, uint32_t crtc_id,
        uint32_t plane_id, const struct drm_mode_modeinfo *mode,
        uint32_t fb0, void *map0, const struct drm_mode_create_dumb *dumb0,
        uint32_t fb1, void *map1, const struct drm_mode_create_dumb *dumb1,
        const char *label, const char *phase, unsigned int seconds,
        unsigned int *tick_io, int line_number, int pulse_dcs_brightness,
        int raw_dcs_brightness) {
    const unsigned int period_ms = 500;
    unsigned int steps = (seconds * 1000U) / period_ms;
    unsigned int i;
    unsigned int ok = 0;
    unsigned int failed = 0;
    int first_errno = 0;

    if (steps == 0 && seconds > 0) {
        steps = 1;
    }
    kmsgf("event=payload_drm_atomic_repaint_begin phase=%s seconds=%u tick=%u fb0=%u fb1=%u",
        phase, seconds, *tick_io, fb0, fb1);
    payload_acm_markerf("event=payload_drm_atomic_repaint_begin phase=%s seconds=%u tick=%u fb0=%u fb1=%u",
        phase, seconds, *tick_io, fb0, fb1);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_atomic_repaint_begin phase=%s seconds=%u tick=%u fb0=%u fb1=%u",
        phase, seconds, *tick_io, fb0, fb1);
#endif

    for (i = 0; i < steps; i++) {
        unsigned int tick = *tick_io;
        int use_fb1 = (tick & 1U) != 0;
        uint32_t fb = use_fb1 ? fb1 : fb0;
        void *map = use_fb1 ? map1 : map0;
        const struct drm_mode_create_dumb *dumb = use_fb1 ? dumb1 : dumb0;
        uint32_t request_index = 1000U + tick * 2U;
        int log_detail = tick < 8 || (tick % 10U) == 0U || i + 1 == steps;
        int sync_ret;
        int sync_errno = 0;
        int test_ret = -1;
        int test_errno = 0;
        int commit_ret = -1;
        int commit_errno = 0;

        drm_draw_animated_pattern((uint32_t *)map, dumb->pitch, dumb->width,
            dumb->height, tick, label);
        sync_ret = msync(map, (size_t)dumb->size, MS_SYNC);
        sync_errno = sync_ret == 0 ? 0 : errno;
        if (sync_ret == 0) {
            test_ret = drm_atomic_repaint_apply(fd, crtc_id, plane_id, fb,
                mode, 1, 0, request_index, phase, log_detail);
            test_errno = test_ret == 0 ? 0 : errno;
        } else {
            test_errno = sync_errno;
        }
        if (test_ret == 0) {
            commit_ret = drm_atomic_repaint_apply(fd, crtc_id, plane_id, fb,
                mode, 0, 1, request_index + 1U, phase, log_detail);
            commit_errno = commit_ret == 0 ? 0 : errno;
        } else {
            commit_errno = test_errno;
        }

        if (test_ret == 0 && commit_ret == 0) {
            ok++;
        } else {
            failed++;
            if (first_errno == 0) {
                first_errno = commit_errno != 0 ? commit_errno : test_errno;
            }
        }

        if (log_detail || test_ret != 0 || commit_ret != 0) {
            kmsgf("event=payload_drm_atomic_repaint_tick phase=%s tick=%u fb=%u sync_ret=%d sync_errno=%d test_ret=%d test_errno=%d commit_ret=%d commit_errno=%d ok=%u failed=%u",
                phase, tick, fb, sync_ret, sync_errno, test_ret, test_errno,
                commit_ret, commit_errno, ok, failed);
            payload_acm_markerf("event=payload_drm_atomic_repaint_tick phase=%s tick=%u fb=%u test=%d/%d commit=%d/%d ok=%u failed=%u",
                phase, tick, fb, test_ret, test_errno, commit_ret,
                commit_errno, ok, failed);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_drm_atomic_repaint_tick phase=%s tick=%u fb=%u test=%d/%d commit=%d/%d ok=%u failed=%u",
                phase, tick, fb, test_ret, test_errno, commit_ret,
                commit_errno, ok, failed);
#endif
        }
        if (tick != 0 && (tick % 120U) == 0U) {
            char sample_phase[96];

            snprintf(sample_phase, sizeof(sample_phase), "%s-t%u", phase,
                tick);
            display_log_dsi_minimal(sample_phase);
            display_log_backlight_minimal(sample_phase, 0);
            if (pulse_dcs_brightness) {
                display_send_foreground_dcs_brightness(line_number,
                    sample_phase, raw_dcs_brightness);
            }
            rm69260_log_live_counters(line_number, sample_phase);
        }

        *tick_io = tick + 1U;
        if (test_ret != 0 || commit_ret != 0) {
            break;
        }
        usleep(period_ms * 1000U);
    }

    kmsgf("event=payload_drm_atomic_repaint_done phase=%s seconds=%u tick=%u ok=%u failed=%u errno=%d",
        phase, seconds, *tick_io, ok, failed, first_errno);
    payload_acm_markerf("event=payload_drm_atomic_repaint_done phase=%s seconds=%u tick=%u ok=%u failed=%u errno=%d",
        phase, seconds, *tick_io, ok, failed, first_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_atomic_repaint_done phase=%s seconds=%u tick=%u ok=%u failed=%u errno=%d",
        phase, seconds, *tick_io, ok, failed, first_errno);
#endif
    if (failed != 0) {
        errno = first_errno != 0 ? first_errno : EIO;
        return -1;
    }
    return 0;
}

static int drm_setplane_smoke_apply(int fd, uint32_t crtc_id, uint32_t plane_id,
        uint32_t fb_id, const struct drm_mode_modeinfo *mode, uint32_t request_index) {
    struct drm_mode_set_plane set_plane;
    int ret;
    int saved_errno;

    memset(&set_plane, 0, sizeof(set_plane));
    set_plane.plane_id = plane_id;
    set_plane.crtc_id = crtc_id;
    set_plane.fb_id = fb_id;
    set_plane.crtc_x = 0;
    set_plane.crtc_y = 0;
    set_plane.crtc_w = mode->hdisplay;
    set_plane.crtc_h = mode->vdisplay;
    set_plane.src_x = 0;
    set_plane.src_y = 0;
    set_plane.src_w = (uint32_t)mode->hdisplay << 16;
    set_plane.src_h = (uint32_t)mode->vdisplay << 16;

    kmsgf("event=payload_drm_setplane_begin request=%u crtc=%u plane=%u fb=%u mode=%ux%u",
        request_index, crtc_id, plane_id, fb_id, mode->hdisplay, mode->vdisplay);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_setplane_begin req=%u crtc=%u plane=%u mode=%ux%u",
        request_index, crtc_id, plane_id, mode->hdisplay, mode->vdisplay);
#endif
    ret = ioctl(fd, DRM_IOCTL_MODE_SETPLANE, &set_plane);
    saved_errno = errno;
    kmsgf("event=payload_drm_setplane_result request=%u ret=%d errno=%d crtc=%u plane=%u fb=%u",
        request_index, ret, ret == 0 ? 0 : saved_errno, crtc_id, plane_id, fb_id);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_setplane_result req=%u ret=%d errno=%d",
        request_index, ret, ret == 0 ? 0 : saved_errno);
#endif
    if (ret != 0) {
        errno = saved_errno;
        return -1;
    }
    return 0;
}

static int drm_try_create_card_node(const char *card_path) {
    const char *name;
    char sysfs_dev[128];
    char dev_text[64];
    char *colon;
    char *end;
    unsigned long major_number;
    unsigned long minor_number;
    struct stat st;
    int saved_errno;

    if (strncmp(card_path, "/dev/dri/", 9) != 0) {
        return 0;
    }

    name = strrchr(card_path, '/');
    if (name == 0 || name[1] == '\0') {
        return 0;
    }
    name++;

    if (stat(card_path, &st) == 0) {
        return S_ISCHR(st.st_mode) ? 1 : 0;
    }

    if (snprintf(sysfs_dev, sizeof(sysfs_dev), "/sys/class/drm/%s/dev", name) >= (int)sizeof(sysfs_dev)) {
        errno = ENAMETOOLONG;
        return 0;
    }
    if (read_trimmed_file(sysfs_dev, dev_text, sizeof(dev_text)) != 0) {
        return 0;
    }

    errno = 0;
    major_number = strtoul(dev_text, &colon, 10);
    if (errno != 0 || colon == dev_text || *colon != ':') {
        errno = EINVAL;
        return 0;
    }
    errno = 0;
    minor_number = strtoul(colon + 1, &end, 10);
    if (errno != 0 || end == colon + 1 || *end != '\0') {
        errno = EINVAL;
        return 0;
    }

    (void)mkdir("/dev", 0755);
    (void)mkdir("/dev/dri", 0755);
    if (mknod(card_path, S_IFCHR | 0600, makedev(major_number, minor_number)) != 0) {
        saved_errno = errno;
        if (saved_errno != EEXIST) {
            kmsgf("event=payload_drm_node_failed path=%s sysfs=%s dev=%s errno=%d",
                card_path, sysfs_dev, dev_text, saved_errno);
            errno = saved_errno;
            return 0;
        }
    }

    kmsgf("event=payload_drm_node path=%s sysfs=%s dev=%s result=ok",
        card_path, sysfs_dev, dev_text);
    return 1;
}

static void drm_destroy_smoke_buffer(int fd, struct drm_mode_create_dumb *dumb,
        void **map, uint32_t *fb_id) {
    struct drm_mode_destroy_dumb destroy_req;

    if (*map != MAP_FAILED) {
        (void)munmap(*map, dumb->size);
        *map = MAP_FAILED;
    }
    if (*fb_id != 0) {
        uint32_t rmfb = *fb_id;
        (void)ioctl(fd, DRM_IOCTL_MODE_RMFB, &rmfb);
        *fb_id = 0;
    }
    if (dumb->handle != 0) {
        memset(&destroy_req, 0, sizeof(destroy_req));
        destroy_req.handle = dumb->handle;
        (void)ioctl(fd, DRM_IOCTL_MODE_DESTROY_DUMB, &destroy_req);
        memset(dumb, 0, sizeof(*dumb));
    }
}

static int drm_create_smoke_buffer(int fd, const struct drm_mode_modeinfo *mode,
        uint32_t format, const char *label, struct drm_mode_create_dumb *dumb,
        void **map_out, uint32_t *fb_id_out, char method_out[16]) {
    struct drm_mode_map_dumb map_req;
    int saved_errno;

    memset(dumb, 0, sizeof(*dumb));
    *map_out = MAP_FAILED;
    *fb_id_out = 0;
    method_out[0] = '\0';

    dumb->width = mode->hdisplay;
    dumb->height = mode->vdisplay;
    dumb->bpp = 32;
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_buffer_step step=create_begin label=%s size=%ux%u format=0x%08x",
        label, dumb->width, dumb->height, format);
#endif
    kmsgf("event=payload_drm_buffer_step step=create_begin label=%s size=%ux%u format=0x%08x",
        label, dumb->width, dumb->height, format);
    if (ioctl(fd, DRM_IOCTL_MODE_CREATE_DUMB, dumb) != 0) {
        saved_errno = errno;
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_buffer_step step=create_failed errno=%d", saved_errno);
#endif
        kmsgf("event=payload_drm_buffer_step step=create_failed errno=%d", saved_errno);
        errno = saved_errno;
        return -1;
    }
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_buffer_step step=create_done handle=%u pitch=%u dumb_size=%llu",
        dumb->handle, dumb->pitch, (unsigned long long)dumb->size);
#endif
    kmsgf("event=payload_drm_buffer_step step=create_done handle=%u pitch=%u dumb_size=%llu",
        dumb->handle, dumb->pitch, (unsigned long long)dumb->size);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_buffer_step step=addfb_begin handle=%u format=0x%08x",
        dumb->handle, format);
#endif
    kmsgf("event=payload_drm_buffer_step step=addfb_begin handle=%u format=0x%08x",
        dumb->handle, format);
    if (drm_add_fb_format(fd, dumb, format, fb_id_out, method_out) != 0) {
        saved_errno = errno;
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_buffer_step step=addfb_failed errno=%d", saved_errno);
#endif
        kmsgf("event=payload_drm_buffer_step step=addfb_failed errno=%d", saved_errno);
        drm_destroy_smoke_buffer(fd, dumb, map_out, fb_id_out);
        errno = saved_errno;
        return -1;
    }
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_buffer_step step=addfb_done fb=%u method=%s",
        *fb_id_out, method_out);
#endif
    kmsgf("event=payload_drm_buffer_step step=addfb_done fb=%u method=%s",
        *fb_id_out, method_out);

    memset(&map_req, 0, sizeof(map_req));
    map_req.handle = dumb->handle;
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_buffer_step step=map_begin handle=%u", dumb->handle);
#endif
    kmsgf("event=payload_drm_buffer_step step=map_begin handle=%u", dumb->handle);
    if (ioctl(fd, DRM_IOCTL_MODE_MAP_DUMB, &map_req) != 0) {
        saved_errno = errno;
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_buffer_step step=map_failed errno=%d", saved_errno);
#endif
        kmsgf("event=payload_drm_buffer_step step=map_failed errno=%d", saved_errno);
        drm_destroy_smoke_buffer(fd, dumb, map_out, fb_id_out);
        errno = saved_errno;
        return -1;
    }
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_buffer_step step=map_done offset=%llu",
        (unsigned long long)map_req.offset);
#endif
    kmsgf("event=payload_drm_buffer_step step=map_done offset=%llu",
        (unsigned long long)map_req.offset);

#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_buffer_step step=mmap_begin dumb_size=%llu",
        (unsigned long long)dumb->size);
#endif
    kmsgf("event=payload_drm_buffer_step step=mmap_begin dumb_size=%llu",
        (unsigned long long)dumb->size);
    *map_out = mmap(0, dumb->size, PROT_READ | PROT_WRITE,
        MAP_SHARED, fd, (off_t)map_req.offset);
    if (*map_out == MAP_FAILED) {
        saved_errno = errno;
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_buffer_step step=mmap_failed errno=%d", saved_errno);
#endif
        kmsgf("event=payload_drm_buffer_step step=mmap_failed errno=%d", saved_errno);
        drm_destroy_smoke_buffer(fd, dumb, map_out, fb_id_out);
        errno = saved_errno;
        return -1;
    }
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_buffer_step step=mmap_done");
#endif
    kmsgf("event=payload_drm_buffer_step step=mmap_done");

#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_buffer_step step=draw_begin");
#endif
    kmsgf("event=payload_drm_buffer_step step=draw_begin");
    drm_draw_smoke_pattern((uint32_t *)*map_out, dumb->pitch,
        dumb->width, dumb->height, label);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_buffer_step step=draw_done");
#endif
    kmsgf("event=payload_drm_buffer_step step=draw_done");
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_buffer_step step=msync_begin dumb_size=%llu",
        (unsigned long long)dumb->size);
#endif
    kmsgf("event=payload_drm_buffer_step step=msync_begin dumb_size=%llu",
        (unsigned long long)dumb->size);
    if (msync(*map_out, dumb->size, MS_SYNC) != 0) {
        saved_errno = errno;
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_buffer_step step=msync_failed errno=%d", saved_errno);
#endif
        kmsgf("event=payload_drm_buffer_step step=msync_failed errno=%d", saved_errno);
    } else {
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_buffer_step step=msync_done");
#endif
        kmsgf("event=payload_drm_buffer_step step=msync_done");
    }
    return 0;
}

// @ref LLP 0120#d3-display-up-per-lane - generic vblank sequence is the non-vendor scanout counter.
static int cmd_drm_vblank_sequence(int line_number, char **argv,
        int sampling) {
    const char *label = argv[0];
    const char *card_path = argv[1];
    const char *out_path = sampling ? argv[4] : argv[3];
    const char *step = "start";
    struct text_buffer report;
    size_t duration_seconds = 0;
    size_t report_capacity;
    size_t sample_index;
    size_t successful_samples = 0;
    size_t failed_samples = 0;
    size_t first_success_index = 0;
    size_t last_success_index = 0;
    uint32_t crtc_id;
    uint32_t pipe = 0;
    uint32_t request_type = 0;
    uint32_t previous_sequence = 0;
    uint32_t first_sequence = 0;
    uint32_t last_sequence = 0;
    int previous_valid = 0;
    int first_success_valid = 0;
    int fd = -1;
    int result = -1;
    int saved_errno = 0;

    memset(&report, 0, sizeof(report));
    if (parse_u32(argv[2], &crtc_id) != 0 ||
            (sampling &&
             (parse_size(argv[3], &duration_seconds,
                  EXPOSE_DRM_VBLANK_MAX_DURATION_SECONDS) != 0 ||
              duration_seconds == 0))) {
        kmsgf("event=payload_arg_failed line=%d command=%s crtc_arg=%s duration_arg=%s",
            line_number,
            sampling ? "drm-vblank-sequence-sample" : "drm-vblank-sequence",
            argv[2], sampling ? argv[3] : "one-shot");
        payload_acm_markerf("event=payload_arg_failed line=%d command=%s",
            line_number,
            sampling ? "drm-vblank-sequence-sample" : "drm-vblank-sequence");
        return -1;
    }

    report_capacity = 2048 + (duration_seconds + 1) *
        EXPOSE_DRM_VBLANK_REPORT_BYTES_PER_SAMPLE;
    if (text_buffer_init(&report, report_capacity) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_vblank_sequence_failed line=%d label=%s step=report_alloc errno=%d",
            line_number, label, saved_errno);
        errno = saved_errno;
        return -1;
    }

    kmsgf("event=payload_drm_vblank_sequence_begin line=%d label=%s mode=%s card=%s crtc=%u duration_seconds=%zu",
        line_number, label, sampling ? "sample" : "one_shot", card_path,
        crtc_id, duration_seconds);
    payload_acm_markerf("event=payload_drm_vblank_sequence_begin label=%s mode=%s card=%s crtc=%u duration_seconds=%zu",
        label, sampling ? "sample" : "one_shot", card_path, crtc_id,
        duration_seconds);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_vblank_sequence_begin label=%s mode=%s crtc=%u duration_seconds=%zu",
        label, sampling ? "sample" : "one_shot", crtc_id,
        duration_seconds);
#endif
    text_buffer_appendf(&report,
        "label=%s\nmode=%s\ncard=%s\ncrtc=%u\nduration_seconds=%zu\n",
        label, sampling ? "sample" : "one_shot", card_path, crtc_id,
        duration_seconds);

    step = "open";
    fd = open(card_path, O_RDWR | O_CLOEXEC);
    if (fd < 0) {
        saved_errno = errno;
        goto out;
    }

    step = "resolve_pipe";
    if (drm_find_crtc_index_by_id(fd, crtc_id, &pipe) != 0) {
        saved_errno = errno;
        goto out;
    }

    step = "encode_pipe";
    if (drm_vblank_request_type_for_pipe(pipe, &request_type) != 0) {
        saved_errno = errno;
        goto out;
    }
    kmsgf("event=payload_drm_vblank_sequence_resolved label=%s crtc=%u pipe=%u mapping=resources_crtc_position request_type=0x%x",
        label, crtc_id, pipe, request_type);
    payload_acm_markerf("event=payload_drm_vblank_sequence_resolved label=%s crtc=%u pipe=%u mapping=resources_crtc_position request_type=0x%x",
        label, crtc_id, pipe, request_type);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_vblank_sequence_resolved label=%s crtc=%u pipe=%u request_type=0x%x",
        label, crtc_id, pipe, request_type);
#endif
    text_buffer_appendf(&report,
        "pipe=%u\npipe_mapping=resources_crtc_position\nrequest_type=0x%x\n",
        pipe, request_type);

    step = "query";
    for (sample_index = 0; sample_index <= duration_seconds; sample_index++) {
        struct drm_vblank_sequence_sample sample;
        uint32_t delta = 0;
        int delta_valid;

        if (sample_index > 0) {
            sleep(1);
        }
        if (drm_query_vblank_sequence(fd, request_type, &sample) != 0) {
            const char *hint;

            saved_errno = errno;
            failed_samples++;
            previous_valid = 0;
            hint = saved_errno == EINVAL ?
                "pipe_index_wrong_or_vblank_disabled" : "none";
            kmsgf("event=payload_drm_vblank_sequence_sample label=%s sample=%zu elapsed_seconds=%zu crtc=%u pipe=%u result=ioctl_failed sequence=unavailable delta=unavailable errno=%d hint=%s",
                label, sample_index, sample_index, crtc_id, pipe,
                saved_errno, hint);
            payload_acm_markerf("event=payload_drm_vblank_sequence_sample label=%s sample=%zu elapsed_seconds=%zu crtc=%u pipe=%u result=ioctl_failed sequence=unavailable delta=unavailable errno=%d hint=%s",
                label, sample_index, sample_index, crtc_id, pipe,
                saved_errno, hint);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_drm_vblank_sequence_sample label=%s sample=%zu crtc=%u pipe=%u result=ioctl_failed errno=%d hint=%s",
                label, sample_index, crtc_id, pipe, saved_errno, hint);
#endif
            text_buffer_appendf(&report,
                "sample=%zu elapsed_seconds=%zu crtc=%u pipe=%u result=ioctl_failed sequence=unavailable delta=unavailable errno=%d hint=%s\n",
                sample_index, sample_index, crtc_id, pipe, saved_errno,
                hint);
            continue;
        }

        delta_valid = previous_valid;
        if (delta_valid) {
            delta = sample.sequence - previous_sequence;
        }
        if (!first_success_valid) {
            first_success_valid = 1;
            first_success_index = sample_index;
            first_sequence = sample.sequence;
        }
        last_success_index = sample_index;
        last_sequence = sample.sequence;
        successful_samples++;
        if (delta_valid) {
            kmsgf("event=payload_drm_vblank_sequence_sample label=%s sample=%zu elapsed_seconds=%zu crtc=%u pipe=%u result=ok sequence=%u delta=%u timestamp_sec=%ld timestamp_usec=%ld errno=0",
                label, sample_index, sample_index, crtc_id, pipe,
                sample.sequence, delta, sample.timestamp_sec,
                sample.timestamp_usec);
            payload_acm_markerf("event=payload_drm_vblank_sequence_sample label=%s sample=%zu elapsed_seconds=%zu crtc=%u pipe=%u result=ok sequence=%u delta=%u timestamp_sec=%ld timestamp_usec=%ld errno=0",
                label, sample_index, sample_index, crtc_id, pipe,
                sample.sequence, delta, sample.timestamp_sec,
                sample.timestamp_usec);
            text_buffer_appendf(&report,
                "sample=%zu elapsed_seconds=%zu crtc=%u pipe=%u result=ok sequence=%u delta=%u timestamp_sec=%ld timestamp_usec=%ld errno=0\n",
                sample_index, sample_index, crtc_id, pipe, sample.sequence,
                delta, sample.timestamp_sec, sample.timestamp_usec);
        } else {
            kmsgf("event=payload_drm_vblank_sequence_sample label=%s sample=%zu elapsed_seconds=%zu crtc=%u pipe=%u result=ok sequence=%u delta=unavailable timestamp_sec=%ld timestamp_usec=%ld errno=0",
                label, sample_index, sample_index, crtc_id, pipe,
                sample.sequence, sample.timestamp_sec, sample.timestamp_usec);
            payload_acm_markerf("event=payload_drm_vblank_sequence_sample label=%s sample=%zu elapsed_seconds=%zu crtc=%u pipe=%u result=ok sequence=%u delta=unavailable timestamp_sec=%ld timestamp_usec=%ld errno=0",
                label, sample_index, sample_index, crtc_id, pipe,
                sample.sequence, sample.timestamp_sec, sample.timestamp_usec);
            text_buffer_appendf(&report,
                "sample=%zu elapsed_seconds=%zu crtc=%u pipe=%u result=ok sequence=%u delta=unavailable timestamp_sec=%ld timestamp_usec=%ld errno=0\n",
                sample_index, sample_index, crtc_id, pipe, sample.sequence,
                sample.timestamp_sec, sample.timestamp_usec);
        }
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_vblank_sequence_sample label=%s sample=%zu crtc=%u pipe=%u result=ok sequence=%u delta_valid=%d delta=%u",
            label, sample_index, crtc_id, pipe, sample.sequence,
            delta_valid, delta);
#endif
        previous_sequence = sample.sequence;
        previous_valid = 1;
    }
    result = 0;

out:
    if (result != 0) {
        kmsgf("event=payload_drm_vblank_sequence_failed line=%d label=%s step=%s crtc=%u errno=%d",
            line_number, label, step, crtc_id, saved_errno);
        payload_acm_markerf("event=payload_drm_vblank_sequence_failed label=%s step=%s crtc=%u errno=%d",
            label, step, crtc_id, saved_errno);
        text_buffer_appendf(&report,
            "summary result=failed step=%s crtc=%u pipe=unresolved advanced=unknown total_delta=unavailable successful_samples=%zu failed_samples=%zu errno=%d\n",
            step, crtc_id, successful_samples, failed_samples, saved_errno);
    } else if (sampling && successful_samples >= 2) {
        uint32_t total_delta = last_sequence - first_sequence;
        const char *advanced = total_delta != 0 ? "yes" : "no";
        const char *window_complete =
            failed_samples == 0 && first_success_index == 0 &&
            last_success_index == duration_seconds ?
            "yes" : "no";

        kmsgf("event=payload_drm_vblank_sequence_summary label=%s crtc=%u pipe=%u duration_seconds=%zu successful_samples=%zu failed_samples=%zu first_sample=%zu last_sample=%zu window_complete=%s advanced=%s total_delta=%u",
            label, crtc_id, pipe, duration_seconds, successful_samples,
            failed_samples, first_success_index, last_success_index,
            window_complete, advanced, total_delta);
        payload_acm_markerf("event=payload_drm_vblank_sequence_summary label=%s crtc=%u pipe=%u duration_seconds=%zu successful_samples=%zu failed_samples=%zu window_complete=%s advanced=%s total_delta=%u",
            label, crtc_id, pipe, duration_seconds, successful_samples,
            failed_samples, window_complete, advanced, total_delta);
        payload_hid_markerf("vblank crtc=%u pipe=%u advanced=%s delta=%u",
            crtc_id, pipe, advanced, total_delta);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_vblank_sequence_summary label=%s crtc=%u pipe=%u duration_seconds=%zu ok=%zu failed=%zu complete=%s advanced=%s total_delta=%u",
            label, crtc_id, pipe, duration_seconds, successful_samples,
            failed_samples, window_complete, advanced, total_delta);
#endif
        text_buffer_appendf(&report,
            "summary result=%s crtc=%u pipe=%u duration_seconds=%zu successful_samples=%zu failed_samples=%zu first_sample=%zu last_sample=%zu window_complete=%s advanced=%s total_delta=%u errno=%d\n",
            failed_samples == 0 ? "ok" : "partial", crtc_id, pipe,
            duration_seconds, successful_samples, failed_samples,
            first_success_index, last_success_index, window_complete,
            advanced, total_delta, failed_samples == 0 ? 0 : saved_errno);
    } else if (sampling) {
        kmsgf("event=payload_drm_vblank_sequence_summary label=%s crtc=%u pipe=%u duration_seconds=%zu successful_samples=%zu failed_samples=%zu window_complete=no advanced=unknown total_delta=unavailable errno=%d",
            label, crtc_id, pipe, duration_seconds, successful_samples,
            failed_samples, saved_errno);
        payload_acm_markerf("event=payload_drm_vblank_sequence_summary label=%s crtc=%u pipe=%u duration_seconds=%zu successful_samples=%zu failed_samples=%zu advanced=unknown total_delta=unavailable errno=%d",
            label, crtc_id, pipe, duration_seconds, successful_samples,
            failed_samples, saved_errno);
        payload_hid_markerf("vblank crtc=%u pipe=%u advanced=unknown err=%d",
            crtc_id, pipe, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_vblank_sequence_summary label=%s crtc=%u pipe=%u duration_seconds=%zu ok=%zu failed=%zu advanced=unknown errno=%d",
            label, crtc_id, pipe, duration_seconds, successful_samples,
            failed_samples, saved_errno);
#endif
        text_buffer_appendf(&report,
            "summary result=insufficient_samples crtc=%u pipe=%u duration_seconds=%zu successful_samples=%zu failed_samples=%zu window_complete=no advanced=unknown total_delta=unavailable errno=%d\n",
            crtc_id, pipe, duration_seconds, successful_samples,
            failed_samples, saved_errno);
    } else if (successful_samples == 1) {
        kmsgf("event=payload_drm_vblank_sequence_summary label=%s mode=one_shot crtc=%u pipe=%u result=ok sequence=%u advanced=not_sampled errno=0",
            label, crtc_id, pipe, last_sequence);
        payload_acm_markerf("event=payload_drm_vblank_sequence_summary label=%s mode=one_shot crtc=%u pipe=%u result=ok sequence=%u errno=0",
            label, crtc_id, pipe, last_sequence);
        payload_hid_markerf("vblank_one crtc=%u pipe=%u seq=%u",
            crtc_id, pipe, last_sequence);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_vblank_sequence_summary label=%s mode=one_shot crtc=%u pipe=%u result=ok sequence=%u errno=0",
            label, crtc_id, pipe, last_sequence);
#endif
        text_buffer_appendf(&report,
            "summary result=ok mode=one_shot crtc=%u pipe=%u sequence=%u advanced=not_sampled errno=0\n",
            crtc_id, pipe, last_sequence);
    } else {
        kmsgf("event=payload_drm_vblank_sequence_summary label=%s mode=one_shot crtc=%u pipe=%u result=query_failed sequence=unavailable errno=%d",
            label, crtc_id, pipe, saved_errno);
        payload_acm_markerf("event=payload_drm_vblank_sequence_summary label=%s mode=one_shot crtc=%u pipe=%u result=query_failed sequence=unavailable errno=%d",
            label, crtc_id, pipe, saved_errno);
        payload_hid_markerf("vblank_one crtc=%u pipe=%u fail=%d",
            crtc_id, pipe, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_vblank_sequence_summary label=%s mode=one_shot crtc=%u pipe=%u result=query_failed errno=%d",
            label, crtc_id, pipe, saved_errno);
#endif
        text_buffer_appendf(&report,
            "summary result=query_failed mode=one_shot crtc=%u pipe=%u sequence=unavailable errno=%d\n",
            crtc_id, pipe, saved_errno);
    }

    if (report.truncated) {
        kmsgf("event=payload_drm_vblank_sequence_report_truncated label=%s capacity=%zu",
            label, report.capacity);
    }
    if (write_payload_output_file(out_path, report.data, report.length) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, saved_errno);
        result = -1;
    }
    if (fd >= 0) {
        (void)close(fd);
    }
    text_buffer_free(&report);
    if (result != 0) {
        errno = saved_errno;
    }
    return result;
}

struct drm_vblank_hold_sampler {
    int enabled;
    int started;
    int resolved;
    int summary_emitted;
    uint32_t crtc_id;
    uint32_t pipe;
    uint32_t request_type;
    size_t elapsed_seconds;
    size_t scheduled_samples;
    size_t successful_samples;
    size_t failed_samples;
    size_t first_success_index;
    size_t last_success_index;
    uint32_t previous_sequence;
    uint32_t first_sequence;
    uint32_t last_sequence;
    int previous_valid;
    int first_success_valid;
    int resolution_errno;
    int last_failure_errno;
};

static void drm_vblank_hold_sample(int fd, const char *label,
        struct drm_vblank_hold_sampler *sampler) {
    struct drm_vblank_sequence_sample sample;
    size_t sample_index = sampler->scheduled_samples;
    uint32_t delta = 0;
    int delta_valid;
    int saved_errno;
    int caller_errno = errno;

    sampler->scheduled_samples++;
    if (!sampler->resolved) {
        saved_errno = sampler->resolution_errno != 0 ?
            sampler->resolution_errno : ENODEV;
        sampler->failed_samples++;
        sampler->previous_valid = 0;
        sampler->last_failure_errno = saved_errno;
        kmsgf("event=payload_drm_target_vblank_sample label=%s sample=%zu elapsed_seconds=%zu crtc=%u pipe=unavailable result=resolve_failed sequence=unavailable delta=unavailable errno=%d",
            label, sample_index, sampler->elapsed_seconds,
            sampler->crtc_id, saved_errno);
        payload_acm_markerf("event=payload_drm_target_vblank_sample label=%s sample=%zu elapsed_seconds=%zu crtc=%u pipe=unavailable result=resolve_failed sequence=unavailable delta=unavailable errno=%d",
            label, sample_index, sampler->elapsed_seconds,
            sampler->crtc_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_target_vblank_sample label=%s sample=%zu elapsed_seconds=%zu crtc=%u pipe=unavailable result=resolve_failed errno=%d",
            label, sample_index, sampler->elapsed_seconds,
            sampler->crtc_id, saved_errno);
#endif
        errno = caller_errno;
        return;
    }

    if (drm_query_vblank_sequence(fd, sampler->request_type, &sample) != 0) {
        const char *hint;

        saved_errno = errno;
        sampler->failed_samples++;
        sampler->previous_valid = 0;
        sampler->last_failure_errno = saved_errno;
        hint = saved_errno == EINVAL ?
            "generic_vblank_not_wired_or_disabled" : "none";
        kmsgf("event=payload_drm_target_vblank_sample label=%s sample=%zu elapsed_seconds=%zu crtc=%u pipe=%u result=ioctl_failed sequence=unavailable delta=unavailable errno=%d hint=%s",
            label, sample_index, sampler->elapsed_seconds,
            sampler->crtc_id, sampler->pipe, saved_errno, hint);
        payload_acm_markerf("event=payload_drm_target_vblank_sample label=%s sample=%zu elapsed_seconds=%zu crtc=%u pipe=%u result=ioctl_failed sequence=unavailable delta=unavailable errno=%d hint=%s",
            label, sample_index, sampler->elapsed_seconds,
            sampler->crtc_id, sampler->pipe, saved_errno, hint);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_target_vblank_sample label=%s sample=%zu elapsed_seconds=%zu crtc=%u pipe=%u result=ioctl_failed errno=%d hint=%s",
            label, sample_index, sampler->elapsed_seconds,
            sampler->crtc_id, sampler->pipe, saved_errno, hint);
#endif
        errno = caller_errno;
        return;
    }

    delta_valid = sampler->previous_valid;
    if (delta_valid) {
        delta = sample.sequence - sampler->previous_sequence;
    }
    if (!sampler->first_success_valid) {
        sampler->first_success_valid = 1;
        sampler->first_success_index = sample_index;
        sampler->first_sequence = sample.sequence;
    }
    sampler->last_success_index = sample_index;
    sampler->last_sequence = sample.sequence;
    sampler->successful_samples++;
    if (delta_valid) {
        kmsgf("event=payload_drm_target_vblank_sample label=%s sample=%zu elapsed_seconds=%zu crtc=%u pipe=%u result=ok sequence=%u delta=%u timestamp_sec=%ld timestamp_usec=%ld errno=0",
            label, sample_index, sampler->elapsed_seconds,
            sampler->crtc_id, sampler->pipe, sample.sequence, delta,
            sample.timestamp_sec, sample.timestamp_usec);
        payload_acm_markerf("event=payload_drm_target_vblank_sample label=%s sample=%zu elapsed_seconds=%zu crtc=%u pipe=%u result=ok sequence=%u delta=%u timestamp_sec=%ld timestamp_usec=%ld errno=0",
            label, sample_index, sampler->elapsed_seconds,
            sampler->crtc_id, sampler->pipe, sample.sequence, delta,
            sample.timestamp_sec, sample.timestamp_usec);
    } else {
        kmsgf("event=payload_drm_target_vblank_sample label=%s sample=%zu elapsed_seconds=%zu crtc=%u pipe=%u result=ok sequence=%u delta=unavailable timestamp_sec=%ld timestamp_usec=%ld errno=0",
            label, sample_index, sampler->elapsed_seconds,
            sampler->crtc_id, sampler->pipe, sample.sequence,
            sample.timestamp_sec, sample.timestamp_usec);
        payload_acm_markerf("event=payload_drm_target_vblank_sample label=%s sample=%zu elapsed_seconds=%zu crtc=%u pipe=%u result=ok sequence=%u delta=unavailable timestamp_sec=%ld timestamp_usec=%ld errno=0",
            label, sample_index, sampler->elapsed_seconds,
            sampler->crtc_id, sampler->pipe, sample.sequence,
            sample.timestamp_sec, sample.timestamp_usec);
    }
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_target_vblank_sample label=%s sample=%zu elapsed_seconds=%zu crtc=%u pipe=%u result=ok sequence=%u delta_valid=%d delta=%u errno=0",
        label, sample_index, sampler->elapsed_seconds, sampler->crtc_id,
        sampler->pipe, sample.sequence, delta_valid, delta);
#endif
    sampler->previous_sequence = sample.sequence;
    sampler->previous_valid = 1;
    errno = caller_errno;
}

// @ref LLP 0120#d3-display-up-per-lane - sample generic vblank before the foreground DRM fd releases the accepted RM69260 commit.
static void drm_vblank_hold_start(int fd, uint32_t crtc_id,
        const char *label, struct drm_vblank_hold_sampler *sampler) {
    const char *step = "resolve_pipe";
    int saved_errno = 0;
    int caller_errno = errno;

    sampler->started = 1;
    sampler->crtc_id = crtc_id;
    if (drm_find_crtc_index_by_id(fd, crtc_id, &sampler->pipe) != 0) {
        saved_errno = errno;
    } else {
        step = "encode_pipe";
        if (drm_vblank_request_type_for_pipe(sampler->pipe,
                    &sampler->request_type) != 0) {
            saved_errno = errno;
        } else {
            sampler->resolved = 1;
        }
    }

    if (sampler->resolved) {
        kmsgf("event=payload_drm_target_vblank_resolved label=%s crtc=%u pipe=%u mapping=resources_crtc_position request_type=0x%x result=ok errno=0",
            label, crtc_id, sampler->pipe, sampler->request_type);
        payload_acm_markerf("event=payload_drm_target_vblank_resolved label=%s crtc=%u pipe=%u mapping=resources_crtc_position request_type=0x%x result=ok errno=0",
            label, crtc_id, sampler->pipe, sampler->request_type);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_target_vblank_resolved label=%s crtc=%u pipe=%u request_type=0x%x result=ok errno=0",
            label, crtc_id, sampler->pipe, sampler->request_type);
#endif
    } else {
        sampler->resolution_errno = saved_errno;
        sampler->last_failure_errno = saved_errno;
        kmsgf("event=payload_drm_target_vblank_resolved label=%s crtc=%u pipe=unavailable mapping=resources_crtc_position request_type=unavailable result=failed step=%s errno=%d",
            label, crtc_id, step, saved_errno);
        payload_acm_markerf("event=payload_drm_target_vblank_resolved label=%s crtc=%u pipe=unavailable result=failed step=%s errno=%d",
            label, crtc_id, step, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_target_vblank_resolved label=%s crtc=%u pipe=unavailable result=failed step=%s errno=%d",
            label, crtc_id, step, saved_errno);
#endif
    }
    drm_vblank_hold_sample(fd, label, sampler);
    errno = caller_errno;
}

static void drm_vblank_hold_sleep(int fd, const char *label,
        struct drm_vblank_hold_sampler *sampler, unsigned int seconds) {
    unsigned int i;

    if (!sampler->enabled) {
        sleep(seconds);
        return;
    }
    for (i = 0; i < seconds; i++) {
        sleep(1);
        sampler->elapsed_seconds++;
        drm_vblank_hold_sample(fd, label, sampler);
    }
}

static void drm_vblank_hold_finish(const char *label,
        struct drm_vblank_hold_sampler *sampler) {
    int caller_errno = errno;

    if (!sampler->started || sampler->summary_emitted) {
        return;
    }
    sampler->summary_emitted = 1;
    if (sampler->successful_samples >= 2) {
        uint32_t total_delta =
            sampler->last_sequence - sampler->first_sequence;
        const char *advanced = total_delta != 0 ? "yes" : "no";
        const char *result = sampler->failed_samples == 0 ? "ok" : "partial";

        kmsgf("event=payload_drm_target_vblank_summary label=%s result=%s crtc=%u pipe=%u elapsed_seconds=%zu scheduled_samples=%zu successful_samples=%zu failed_samples=%zu first_sample=%zu last_sample=%zu first_sequence=%u last_sequence=%u advanced=%s total_delta=%u resolution_errno=%d last_failure_errno=%d",
            label, result, sampler->crtc_id, sampler->pipe,
            sampler->elapsed_seconds, sampler->scheduled_samples,
            sampler->successful_samples, sampler->failed_samples,
            sampler->first_success_index, sampler->last_success_index,
            sampler->first_sequence, sampler->last_sequence, advanced,
            total_delta, sampler->resolution_errno,
            sampler->last_failure_errno);
        payload_acm_markerf("event=payload_drm_target_vblank_summary label=%s result=%s crtc=%u pipe=%u elapsed_seconds=%zu successful_samples=%zu failed_samples=%zu advanced=%s total_delta=%u resolution_errno=%d last_failure_errno=%d",
            label, result, sampler->crtc_id, sampler->pipe,
            sampler->elapsed_seconds, sampler->successful_samples,
            sampler->failed_samples, advanced, total_delta,
            sampler->resolution_errno, sampler->last_failure_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_target_vblank_summary label=%s result=%s crtc=%u pipe=%u elapsed_seconds=%zu ok=%zu failed=%zu advanced=%s total_delta=%u resolution_errno=%d last_failure_errno=%d",
            label, result, sampler->crtc_id, sampler->pipe,
            sampler->elapsed_seconds, sampler->successful_samples,
            sampler->failed_samples, advanced, total_delta,
            sampler->resolution_errno, sampler->last_failure_errno);
#endif
    } else {
        kmsgf("event=payload_drm_target_vblank_summary label=%s result=insufficient_samples crtc=%u pipe=%s elapsed_seconds=%zu scheduled_samples=%zu successful_samples=%zu failed_samples=%zu advanced=unknown total_delta=unavailable resolution_errno=%d last_failure_errno=%d",
            label, sampler->crtc_id,
            sampler->resolved ? "resolved" : "unavailable",
            sampler->elapsed_seconds, sampler->scheduled_samples,
            sampler->successful_samples, sampler->failed_samples,
            sampler->resolution_errno, sampler->last_failure_errno);
        payload_acm_markerf("event=payload_drm_target_vblank_summary label=%s result=insufficient_samples crtc=%u pipe=%s elapsed_seconds=%zu successful_samples=%zu failed_samples=%zu advanced=unknown total_delta=unavailable resolution_errno=%d last_failure_errno=%d",
            label, sampler->crtc_id,
            sampler->resolved ? "resolved" : "unavailable",
            sampler->elapsed_seconds, sampler->successful_samples,
            sampler->failed_samples, sampler->resolution_errno,
            sampler->last_failure_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_target_vblank_summary label=%s result=insufficient_samples crtc=%u elapsed_seconds=%zu ok=%zu failed=%zu advanced=unknown total_delta=unavailable resolution_errno=%d last_failure_errno=%d",
            label, sampler->crtc_id, sampler->elapsed_seconds,
            sampler->successful_samples, sampler->failed_samples,
            sampler->resolution_errno, sampler->last_failure_errno);
#endif
    }
    errno = caller_errno;
}

// @ref LLP 0120#d3-display-up-per-lane - raw KMS smoke gates D4 keyboard work
static int cmd_drm_smoke(int line_number, int argc, char **argv) {
    const char *label = argv[0];
    const char *card_path = argv[1];
    const char *out_path = argv[4];
    const char *step = "start";
    const char *method = "none";
    size_t wait_seconds;
    size_t hold_seconds;
    int fd = -1;
    int result = -1;
    int saved_errno = 0;
    int legacy_errno = 0;
    int test_errno = 0;
    int commit_errno = 0;
    uint32_t *connectors = 0;
    uint32_t *crtcs = 0;
    uint32_t connector_id = 0;
    uint32_t crtc_id = 0;
    uint32_t active_crtc_id = EXPOSE_DRM_ACTIVE_SMOKE_CRTC_ID;
    uint32_t encoder_id = 0;
    uint32_t fb_id = 0;
    uint32_t plane_id = 0;
    uint32_t fb_format = DRM_FORMAT_XRGB8888;
    uint32_t test_count = 0;
    struct drm_mode_card_res res;
    struct drm_mode_modeinfo mode;
    struct drm_mode_create_dumb dumb;
    void *map = MAP_FAILED;
    char fb_method[16];
    char fb_format_name[5];
    char summary[2048];
    size_t waited;

    memset(&res, 0, sizeof(res));
    memset(&mode, 0, sizeof(mode));
    memset(&dumb, 0, sizeof(dumb));
    fb_method[0] = '\0';
    drm_format_name(fb_format, fb_format_name);

    if (parse_size(argv[2], &wait_seconds, 120) != 0 ||
            parse_size(argv[3], &hold_seconds, 60) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=drm-smoke", line_number);
        payload_acm_markerf("event=payload_arg_failed line=%d command=drm-smoke",
            line_number);
        payload_hid_markerf("cmd_fail line=%d cmd=drm-smoke args", line_number);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_arg_failed line=%d command=drm-smoke", line_number);
#endif
        return -1;
    }
    if (argc == 6 && parse_u32(argv[5], &active_crtc_id) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=drm-smoke active_crtc=%s",
            line_number, argv[5]);
        payload_acm_markerf("event=payload_arg_failed line=%d command=drm-smoke active_crtc=%s",
            line_number, argv[5]);
        payload_hid_markerf("cmd_fail line=%d cmd=drm-smoke acrtc", line_number);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_arg_failed line=%d command=drm-smoke active_crtc=%.32s",
            line_number, argv[5]);
#endif
        return -1;
    }

    kmsgf("event=payload_drm_smoke_begin line=%d label=%s card=%s wait=%zu hold=%zu active_crtc=%u",
        line_number, label, card_path, wait_seconds, hold_seconds,
        active_crtc_id);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_smoke_begin wait=%zu hold=%zu active_crtc=%u",
        wait_seconds, hold_seconds, active_crtc_id);
#endif
    payload_acm_markerf("event=payload_drm_smoke_begin label=%s wait=%zu hold=%zu active_crtc=%u",
        label, wait_seconds, hold_seconds, active_crtc_id);
    payload_hid_markerf("drm_smoke_begin acrtc=%u wait=%zu hold=%zu",
        active_crtc_id, wait_seconds, hold_seconds);

    step = "open";
    for (waited = 0; waited <= wait_seconds; waited++) {
        struct drm_mode_card_res res;
        uint32_t *connectors = 0;
        uint32_t *crtcs = 0;

        (void)drm_try_create_card_node(card_path);
        fd = open(card_path, O_RDWR | O_CLOEXEC);
        if (fd >= 0) {
            if (drm_get_resources(fd, &res, &connectors, &crtcs) == 0 &&
                    res.count_connectors > 0 && res.count_crtcs > 0) {
                free(connectors);
                free(crtcs);
                break;
            }
            free(connectors);
            free(crtcs);
            (void)close(fd);
            fd = -1;
        }
        if (waited < wait_seconds) {
            sleep(1);
        }
    }
    if (fd < 0) {
        saved_errno = errno;
        snprintf(summary, sizeof(summary),
            "label=%s\nresult=open_failed\ncard=%s\nerrno=%d\nwaited=%zu\n",
            label, card_path, saved_errno, waited);
        (void)write_payload_output_file(out_path, summary, strlen(summary));
        kmsgf("event=payload_drm_smoke_failed line=%d label=%s step=open errno=%d waited=%zu",
            line_number, label, saved_errno, waited);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_smoke_done result=open_failed errno=%d waited=%zu",
            saved_errno, waited);
#endif
        return -1;
    }

    step = "resources";
    if (drm_get_resources(fd, &res, &connectors, &crtcs) != 0) {
        saved_errno = errno;
        goto out;
    }
    kmsgf("event=payload_drm_resources fbs=%u connectors=%u encoders=%u crtcs=%u min=%ux%u max=%ux%u",
        res.count_fbs, res.count_connectors, res.count_encoders, res.count_crtcs,
        res.min_width, res.min_height, res.max_width, res.max_height);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_resources connectors=%u encoders=%u crtcs=%u max=%ux%u",
        res.count_connectors, res.count_encoders, res.count_crtcs,
        res.max_width, res.max_height);
#endif
    step = "atomic_cap";
    if (drm_set_client_cap(fd, DRM_CLIENT_CAP_ATOMIC, 1) != 0) {
        saved_errno = errno;
        goto out;
    }
    if (drm_set_client_cap(fd, DRM_CLIENT_CAP_UNIVERSAL_PLANES, 1) != 0) {
        saved_errno = errno;
        goto out;
    }

    step = "plane_only_getcrtc";
    {
        struct drm_mode_crtc active_crtc;
        uint32_t i;
        int saw_preferred_crtc = 0;

        for (i = 0; i < res.count_crtcs; i++) {
            if (crtcs[i] != active_crtc_id) {
                continue;
            }
            saw_preferred_crtc = 1;
            memset(&active_crtc, 0, sizeof(active_crtc));
            active_crtc.crtc_id = crtcs[i];
            if (ioctl(fd, DRM_IOCTL_MODE_GETCRTC, &active_crtc) != 0) {
                saved_errno = errno;
                test_errno = saved_errno;
                kmsgf("event=payload_drm_active_failed crtc=%u errno=%d",
                    crtcs[i], saved_errno);
                break;
            }
            kmsgf("event=payload_drm_active crtc=%u fb=%u valid=%u mode=%ux%u name=%s",
                active_crtc.crtc_id, active_crtc.fb_id, active_crtc.mode_valid,
                active_crtc.mode.hdisplay, active_crtc.mode.vdisplay,
                active_crtc.mode.name);
            if (!active_crtc.mode_valid || active_crtc.mode.hdisplay == 0 ||
                    active_crtc.mode.vdisplay == 0) {
                saved_errno = EINVAL;
                test_errno = saved_errno;
                kmsgf("event=payload_drm_active_invalid crtc=%u valid=%u mode=%ux%u",
                    active_crtc.crtc_id, active_crtc.mode_valid,
                    active_crtc.mode.hdisplay, active_crtc.mode.vdisplay);
                break;
            }
            crtc_id = active_crtc.crtc_id;
            mode = active_crtc.mode;
            break;
        }
        if (crtc_id == 0) {
            saved_errno = saved_errno != 0 ? saved_errno :
                (saw_preferred_crtc ? EINVAL : ENODEV);
            goto out;
        }
    }
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_active crtc=%u mode=%ux%u",
        crtc_id, mode.hdisplay, mode.vdisplay);
#endif
    payload_acm_markerf("event=payload_drm_active crtc=%u mode=%ux%u name=%s",
        crtc_id, mode.hdisplay, mode.vdisplay, mode.name);
    payload_hid_markerf("drm_active crtc=%u mode=%ux%u",
        crtc_id, mode.hdisplay, mode.vdisplay);

    // @ref LLP 0120#d3-display-up-per-lane — active-CRTC plane-only smoke avoids connector/CRTC modeset props while probing SDE constraints.
    step = "plane_only";
    {
        static const uint32_t formats[] = { DRM_FORMAT_XRGB8888, DRM_FORMAT_ARGB8888 };
        uint32_t format_index;

        for (format_index = 0;
                format_index < (uint32_t)(sizeof(formats) / sizeof(formats[0])) &&
                    result != 0;
                format_index++) {
            struct drm_mode_create_dumb candidate_dumb;
            void *candidate_map = MAP_FAILED;
            uint32_t candidate_fb = 0;
            uint32_t candidate_plane = 0;
            char candidate_method[16];
            char candidate_format_name[5];
            int candidate_legacy_errno = 0;
            int candidate_test_errno = 0;
            int candidate_commit_errno = 0;

            memset(&candidate_dumb, 0, sizeof(candidate_dumb));
            candidate_method[0] = '\0';
            fb_format = formats[format_index];
            drm_format_name(fb_format, candidate_format_name);
            drm_format_name(fb_format, fb_format_name);

            if (drm_choose_primary_plane_for_format(fd, crtc_id, crtcs,
                        res.count_crtcs, fb_format, &candidate_plane) != 0) {
                test_errno = errno;
                saved_errno = test_errno;
                kmsgf("event=payload_drm_plane_only_skip reason=no_primary_plane crtc=%u mode=%ux%u fmt=%s errno=%d",
                    crtc_id, mode.hdisplay, mode.vdisplay,
                    candidate_format_name, test_errno);
                payload_hid_markerf("plane_skip no_primary fmt=%s errno=%d",
                    candidate_format_name, test_errno);
                continue;
            }
            if (drm_create_smoke_buffer(fd, &mode, fb_format, label,
                        &candidate_dumb, &candidate_map, &candidate_fb,
                        candidate_method) != 0) {
                test_errno = errno;
                saved_errno = test_errno;
                kmsgf("event=payload_drm_plane_only_skip reason=buffer crtc=%u plane=%u mode=%ux%u fmt=%s errno=%d",
                    crtc_id, candidate_plane, mode.hdisplay, mode.vdisplay,
                    candidate_format_name, test_errno);
                payload_hid_markerf("plane_skip buffer fmt=%s errno=%d",
                    candidate_format_name, test_errno);
                continue;
            }

            test_count++;
            kmsgf("event=payload_drm_plane_only_candidate test=%u crtc=%u plane=%u fb=%u mode=%ux%u fmt=%s fb_method=%s",
                test_count, crtc_id, candidate_plane, candidate_fb,
                mode.hdisplay, mode.vdisplay, candidate_format_name,
                candidate_method);

            if (drm_setplane_smoke_apply(fd, crtc_id, candidate_plane,
                        candidate_fb, &mode, test_count) == 0) {
                method = "setplane-legacy";
                step = "setplane";
                result = 0;
                saved_errno = 0;
            } else {
                candidate_legacy_errno = errno;
                legacy_errno = candidate_legacy_errno;
                saved_errno = candidate_legacy_errno;
            }

            if (result != 0 &&
                    drm_atomic_plane_only_apply(fd, crtc_id, candidate_plane,
                        candidate_fb, &mode, 1, test_count) == 0) {
                if (drm_atomic_plane_only_apply(fd, crtc_id, candidate_plane,
                            candidate_fb, &mode, 0, test_count) == 0) {
                    method = "atomic-plane-current";
                    step = "atomic_commit";
                    result = 0;
                    saved_errno = 0;
                } else {
                    candidate_commit_errno = errno;
                    commit_errno = candidate_commit_errno;
                    saved_errno = candidate_commit_errno;
                }
            } else if (result != 0) {
                candidate_test_errno = errno;
                test_errno = candidate_test_errno;
                saved_errno = candidate_test_errno;
            }

#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_drm_plane_only_candidate test=%u fmt=%s plane=%u legacy=%d atest=%d acommit=%d",
                test_count, candidate_format_name, candidate_plane,
                candidate_legacy_errno, candidate_test_errno,
                candidate_commit_errno);
#endif
            payload_hid_markerf("plane_try t=%u fmt=%s plane=%u l=%d at=%d ac=%d",
                test_count, candidate_format_name, candidate_plane,
                candidate_legacy_errno, candidate_test_errno,
                candidate_commit_errno);

            if (result == 0) {
                plane_id = candidate_plane;
                fb_id = candidate_fb;
                strncpy(fb_method, candidate_method, sizeof(fb_method) - 1);
                fb_method[sizeof(fb_method) - 1] = '\0';
                dumb = candidate_dumb;
                map = candidate_map;
            } else {
                drm_destroy_smoke_buffer(fd, &candidate_dumb,
                    &candidate_map, &candidate_fb);
            }
        }
    }
    if (result != 0) {
        saved_errno = saved_errno != 0 ? saved_errno :
            (commit_errno != 0 ? commit_errno :
                (test_errno != 0 ? test_errno :
                    (legacy_errno != 0 ? legacy_errno : ENODEV)));
        goto out;
    }
    goto plane_only_success;

plane_only_success:
    result = 0;
    saved_errno = 0;
    drm_format_name(fb_format, fb_format_name);
    kmsgf("event=payload_drm_smoke_plane_only line=%d label=%s method=%s crtc=%u plane=%u fb=%u fb_format=%s fb_method=%s mode=%ux%u name=%s hold=%zu legacy_errno=%d atomic_test_errno=%d atomic_commit_errno=%d",
        line_number, label, method, crtc_id, plane_id, fb_id,
        fb_format_name, fb_method, mode.hdisplay, mode.vdisplay, mode.name,
        hold_seconds, legacy_errno, test_errno, commit_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_smoke_plane_only method=%s crtc=%u plane=%u fmt=%s mode=%ux%u",
        method, crtc_id, plane_id, fb_format_name,
        mode.hdisplay, mode.vdisplay);
#endif
    if (hold_seconds > 0) {
        sleep((unsigned int)hold_seconds);
    }

out:
    if (result != 0 && saved_errno == 0) {
        saved_errno = errno;
    }
    snprintf(summary, sizeof(summary),
        "label=%s\nresult=%s\nstep=%s\nmethod=%s\ncard=%s\nerrno=%d\nlegacy_errno=%d\natomic_test_errno=%d\natomic_commit_errno=%d\ntest_count=%u\nwaited=%zu\nconnectors=%u\nencoders=%u\ncrtcs=%u\nrequested_active_crtc=%u\nconnector=%u\nencoder=%u\ncrtc=%u\nplane=%u\nfb=%u\nfb_format=%s\nfb_method=%s\nmode=%ux%u\nmode_name=%s\npitch=%u\nsize=%llu\nhold=%zu\n",
        label, result == 0 ? "ok" : "failed", step, method, card_path,
        saved_errno, legacy_errno, test_errno, commit_errno, test_count, waited,
        res.count_connectors, res.count_encoders, res.count_crtcs,
        active_crtc_id, connector_id, encoder_id, crtc_id,
        plane_id, fb_id, fb_format_name, fb_method, mode.hdisplay, mode.vdisplay, mode.name, dumb.pitch,
        (unsigned long long)dumb.size, hold_seconds);
    if (write_payload_output_file(out_path, summary, strlen(summary)) != 0) {
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, errno);
        payload_acm_markerf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, errno);
        payload_hid_markerf("drm_smoke_write_fail errno=%d", errno);
    }

    if (fd >= 0) {
        drm_destroy_smoke_buffer(fd, &dumb, &map, &fb_id);
    }
    free(connectors);
    free(crtcs);
    if (fd >= 0) {
        (void)close(fd);
    }

    kmsgf("event=payload_drm_smoke_done line=%d label=%s result=%s step=%s errno=%d out=%s",
        line_number, label, result == 0 ? "ok" : "failed", step, saved_errno, out_path);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_smoke_done result=%s step=%s method=%s errno=%d mode=%ux%u",
        result == 0 ? "ok" : "failed", step, method, saved_errno, mode.hdisplay, mode.vdisplay);
#endif
    payload_acm_markerf("event=payload_drm_smoke_done result=%s step=%s method=%s errno=%d tests=%u crtc=%u plane=%u fb=%u",
        result == 0 ? "ok" : "failed", step, method, saved_errno,
        test_count, crtc_id, plane_id, fb_id);
    payload_hid_markerf("drm_smoke_done r=%s step=%s err=%d tests=%u",
        result == 0 ? "ok" : "fail", step, saved_errno, test_count);
    return result;
}

static int drm_find_target_mode(int fd, uint32_t connector_id,
        uint32_t width, uint32_t height, uint32_t target_vrefresh,
        struct drm_mode_modeinfo *mode_out, uint32_t *mode_index_out,
        uint32_t *encoder_id_out) {
    struct drm_mode_get_connector conn;
    struct drm_mode_modeinfo *modes = 0;
    uint32_t *encoders = 0;
    uint32_t selected_index;
    uint32_t selected_encoder;
    int selected = -1;
    uint32_t i;

    if (drm_load_connector(fd, connector_id, &conn, &modes, &encoders) != 0) {
        return -1;
    }

    kmsgf("event=payload_drm_target_connector id=%u type=%u connection=%u modes=%u encoders=%u current_encoder=%u target=%ux%u refresh=%u",
        conn.connector_id, conn.connector_type, conn.connection,
        conn.count_modes, conn.count_encoders, conn.encoder_id, width, height,
        target_vrefresh);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_target_connector id=%u connection=%u modes=%u target=%ux%u refresh=%u",
        conn.connector_id, conn.connection, conn.count_modes, width, height,
        target_vrefresh);
#endif
    drm_log_object_properties(fd, "target-connector", connector_id,
        DRM_MODE_OBJECT_CONNECTOR, 24);

    for (i = 0; i < conn.count_modes; i++) {
        int preferred = (modes[i].type & DRM_MODE_TYPE_PREFERRED) != 0;

        drm_log_mode("target", connector_id, i, &modes[i]);
        if (modes[i].hdisplay == width && modes[i].vdisplay == height &&
                (target_vrefresh == 0 || modes[i].vrefresh == target_vrefresh) &&
                (selected < 0 || preferred)) {
            selected = (int)i;
            if (target_vrefresh != 0 || preferred) {
                break;
            }
        }
    }

    if (selected < 0) {
        free(modes);
        free(encoders);
        errno = ENOENT;
        return -1;
    }

    selected_index = (uint32_t)selected;
    selected_encoder = conn.encoder_id;
    if (selected_encoder == 0 && conn.count_encoders > 0) {
        selected_encoder = encoders[0];
    }
    *mode_out = modes[selected];
    if (mode_index_out != 0) {
        *mode_index_out = selected_index;
    }
    if (encoder_id_out != 0) {
        *encoder_id_out = selected_encoder;
    }
    kmsgf("event=payload_drm_target_mode_selected conn=%u index=%u encoder=%u mode=%ux%u name=%s flags=0x%x type=0x%x refresh=%u target_refresh=%u",
        connector_id, selected_index, selected_encoder, mode_out->hdisplay,
        mode_out->vdisplay, mode_out->name, mode_out->flags, mode_out->type,
        mode_out->vrefresh, target_vrefresh);
    payload_acm_markerf("event=payload_drm_target_mode_selected conn=%u idx=%u enc=%u mode=%ux%u refresh=%u target_refresh=%u name=%s",
        connector_id, selected_index, selected_encoder, mode_out->hdisplay,
        mode_out->vdisplay, mode_out->vrefresh, target_vrefresh,
        mode_out->name);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_target_mode_selected conn=%u idx=%u enc=%u mode=%ux%u refresh=%u name=%s",
        connector_id, selected_index, selected_encoder, mode_out->hdisplay,
        mode_out->vdisplay, mode_out->vrefresh, mode_out->name);
#endif

    free(modes);
    free(encoders);
    return 0;
}

// @ref LLP 0120#interactive-text-input-contract - the D6 shell only needs the live display mode; avoid connector mode lookup when the kernel already exposes an active CRTC.
static int drm_get_active_crtc_mode_for_target(int fd, uint32_t crtc_id,
        uint32_t width, uint32_t height,
        struct drm_mode_modeinfo *mode_out) {
    struct drm_mode_crtc crtc;

    memset(&crtc, 0, sizeof(crtc));
    crtc.crtc_id = crtc_id;
    if (ioctl(fd, DRM_IOCTL_MODE_GETCRTC, &crtc) != 0) {
        kmsgf("event=payload_drm_active_mode_failed crtc=%u errno=%d",
            crtc_id, errno);
        return -1;
    }

    kmsgf("event=payload_drm_active_mode crtc=%u fb=%u valid=%u mode=%ux%u target=%ux%u name=%s",
        crtc.crtc_id, crtc.fb_id, crtc.mode_valid, crtc.mode.hdisplay,
        crtc.mode.vdisplay, width, height, crtc.mode.name);
    payload_acm_markerf("event=payload_drm_active_mode crtc=%u valid=%u mode=%ux%u target=%ux%u name=%s",
        crtc.crtc_id, crtc.mode_valid, crtc.mode.hdisplay,
        crtc.mode.vdisplay, width, height, crtc.mode.name);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_active_mode crtc=%u valid=%u mode=%ux%u target=%ux%u",
        crtc.crtc_id, crtc.mode_valid, crtc.mode.hdisplay,
        crtc.mode.vdisplay, width, height);
#endif

    if (!crtc.mode_valid || crtc.mode.hdisplay == 0 ||
            crtc.mode.vdisplay == 0) {
        errno = EINVAL;
        return -1;
    }
    if (crtc.mode.hdisplay != width || crtc.mode.vdisplay != height) {
        kmsgf("event=payload_drm_active_mode_target_mismatch crtc=%u mode=%ux%u target=%ux%u",
            crtc.crtc_id, crtc.mode.hdisplay, crtc.mode.vdisplay,
            width, height);
    }
    *mode_out = crtc.mode;
    return 0;
}

static int parse_mode_refresh_brightness_option(const char *option,
        uint32_t *refresh_out) {
    unsigned int refresh = 0;
    int parsed = 0;

    if (sscanf(option, "mode%u-brightness-16383-postmin%n",
                &refresh, &parsed) == 1 && option[parsed] == '\0' &&
            refresh > 0 && refresh <= 1000) {
        *refresh_out = (uint32_t)refresh;
        return 0;
    }
    parsed = 0;
    refresh = 0;
    if (sscanf(option, "refresh%u-brightness-16383-postmin%n",
                &refresh, &parsed) == 1 && option[parsed] == '\0' &&
            refresh > 0 && refresh <= 1000) {
        *refresh_out = (uint32_t)refresh;
        return 0;
    }
    return -1;
}

static int parse_dyn_transfer_brightness_option(const char *option,
        uint64_t *transfer_time_out) {
    unsigned long long transfer_time = 0;
    int parsed = 0;

    if (sscanf(option, "dyn-transfer-%llu-brightness-16383-postmin%n",
                &transfer_time, &parsed) == 1 && option[parsed] == '\0' &&
            transfer_time <= 1000000ULL) {
        *transfer_time_out = (uint64_t)transfer_time;
        return 0;
    }
    parsed = 0;
    transfer_time = 0;
    if (sscanf(option, "dyn-transfer-time-%llu-brightness-16383-postmin%n",
                &transfer_time, &parsed) == 1 && option[parsed] == '\0' &&
            transfer_time <= 1000000ULL) {
        *transfer_time_out = (uint64_t)transfer_time;
        return 0;
    }
    parsed = 0;
    transfer_time = 0;
    if (sscanf(option, "mdp-transfer-%llu-brightness-16383-postmin%n",
                &transfer_time, &parsed) == 1 && option[parsed] == '\0' &&
            transfer_time <= 1000000ULL) {
        *transfer_time_out = (uint64_t)transfer_time;
        return 0;
    }
    return -1;
}

// @ref LLP 0120#d3-display-up-per-lane - close driver-accepted mode/format candidates with TEST_ONLY before another real RM commit.
static int cmd_drm_target_test_sweep(int line_number, int argc, char **argv) {
    static const uint32_t candidate_formats[] = {
        DRM_FORMAT_XRGB8888,
        DRM_FORMAT_ARGB8888,
        DRM_FORMAT_ABGR8888,
        DRM_FORMAT_XBGR8888,
    };
    const char *label = argv[0];
    const char *card_path = argv[1];
    const char *out_path = argv[3];
    const char *option = argc == 10 ? argv[9] : "brightness-16383";
    size_t wait_seconds;
    size_t waited;
    uint32_t connector_id;
    uint32_t crtc_id;
    uint32_t plane_id;
    uint32_t width;
    uint32_t height;
    uint32_t *connectors = 0;
    uint32_t *crtcs = 0;
    uint32_t *encoders = 0;
    uint32_t *plane_formats = 0;
    uint32_t mode_index;
    uint32_t first_mode_index = 0;
    uint32_t mode_match_count = 0;
    uint32_t format_index;
    uint32_t test_count = 0;
    uint32_t pass_count = 0;
    uint32_t skip_count = 0;
    int fd = -1;
    int result = -1;
    int saved_errno = 0;
    int previous_pmsg_property_markers = g_drm_pmsg_property_markers_enabled;
    int previous_pmsg_atomic_detail_markers = g_drm_pmsg_atomic_detail_markers_enabled;
    struct drm_atomic_target_options target_options;
    struct drm_mode_card_res res;
    struct drm_mode_get_connector conn;
    struct drm_mode_get_plane plane;
    struct drm_mode_modeinfo *modes = 0;
    char summary[8192];
    size_t summary_offset = 0;

    memset(&target_options, 0, sizeof(target_options));
    memset(&res, 0, sizeof(res));
    memset(&conn, 0, sizeof(conn));
    memset(&plane, 0, sizeof(plane));
    summary[0] = '\0';

    if (parse_size(argv[2], &wait_seconds, 120) != 0 ||
            parse_u32(argv[4], &connector_id) != 0 ||
            parse_u32(argv[5], &crtc_id) != 0 ||
            parse_u32(argv[6], &plane_id) != 0 ||
            parse_u32(argv[7], &width) != 0 ||
            parse_u32(argv[8], &height) != 0 ||
            width == 0 || height == 0) {
        kmsgf("event=payload_arg_failed line=%d command=drm-target-test-sweep",
            line_number);
        return -1;
    }
    if (strcmp(option, "none") == 0 ||
            strcmp(option, "base") == 0 ||
            strcmp(option, "no-brightness") == 0) {
        /* no connector extras */
    } else if (strcmp(option, "brightness-16383") == 0 ||
            strcmp(option, "bright") == 0) {
        target_options.set_brightness = 1;
        target_options.brightness = 16383;
    } else if (strcmp(option, "lp-brightness-16383") == 0 ||
            strcmp(option, "lp0-brightness-16383") == 0) {
        target_options.set_lp = 1;
        target_options.lp = 0;
        target_options.set_brightness = 1;
        target_options.brightness = 16383;
    } else if (strcmp(option, "autorefresh-brightness-16383") == 0 ||
            strcmp(option, "autorefresh1-brightness-16383") == 0) {
        target_options.set_autorefresh = 1;
        target_options.autorefresh = 1;
        target_options.set_brightness = 1;
        target_options.brightness = 16383;
    } else if (strcmp(option, "avr-step-brightness-16383") == 0 ||
            strcmp(option, "avr-step1-brightness-16383") == 0 ||
            strcmp(option, "avr1-brightness-16383") == 0) {
        target_options.set_avr_step_state = 1;
        target_options.avr_step_state = 1;
        target_options.set_brightness = 1;
        target_options.brightness = 16383;
    } else {
        kmsgf("event=payload_arg_failed line=%d command=drm-target-test-sweep optional=%s",
            line_number, option);
        payload_acm_markerf("event=payload_arg_failed line=%d command=drm-target-test-sweep optional=%s",
            line_number, option);
        return -1;
    }

    kmsgf("event=payload_drm_test_sweep_begin line=%d label=%s card=%s wait=%zu conn=%u crtc=%u plane=%u target=%ux%u option=%s bright=%d/%llu lp=%d/%llu ar=%d/%llu avr=%d/%llu",
        line_number, label, card_path, wait_seconds, connector_id, crtc_id,
        plane_id, width, height, option, target_options.set_brightness,
        (unsigned long long)target_options.brightness, target_options.set_lp,
        (unsigned long long)target_options.lp, target_options.set_autorefresh,
        (unsigned long long)target_options.autorefresh,
        target_options.set_avr_step_state,
        (unsigned long long)target_options.avr_step_state);
    payload_acm_markerf("event=payload_drm_test_sweep_begin label=%s wait=%zu conn=%u crtc=%u plane=%u target=%ux%u option=%s",
        label, wait_seconds, connector_id, crtc_id, plane_id, width, height,
        option);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_test_sweep_begin conn=%u crtc=%u plane=%u target=%ux%u option=%s",
        connector_id, crtc_id, plane_id, width, height, option);
#endif

    append_summaryf(summary, sizeof(summary), &summary_offset,
        "label=%s\nresult=failed\ncard=%s\noption=%s\nconnector=%u\ncrtc=%u\nplane=%u\ntarget=%ux%u\n",
        label, card_path, option, connector_id, crtc_id, plane_id, width,
        height);

    g_drm_pmsg_property_markers_enabled = 0;
    g_drm_pmsg_atomic_detail_markers_enabled = 0;

    for (waited = 0; waited <= wait_seconds; waited++) {
        (void)drm_try_create_card_node(card_path);
        fd = open(card_path, O_RDWR | O_CLOEXEC);
        if (fd >= 0) {
            break;
        }
        if (waited < wait_seconds) {
            sleep(1);
        }
    }
    if (fd < 0) {
        saved_errno = errno;
        goto out;
    }
    if (drm_get_resources(fd, &res, &connectors, &crtcs) != 0) {
        saved_errno = errno;
        goto out;
    }
    if (drm_set_client_cap(fd, DRM_CLIENT_CAP_ATOMIC, 1) != 0 ||
            drm_set_client_cap(fd, DRM_CLIENT_CAP_UNIVERSAL_PLANES, 1) != 0) {
        saved_errno = errno;
        goto out;
    }

    if (drm_load_connector(fd, connector_id, &conn, &modes, &encoders) != 0) {
        saved_errno = errno;
        goto out;
    }
    kmsgf("event=payload_drm_test_sweep_connector id=%u connection=%u modes=%u encoders=%u current_encoder=%u",
        conn.connector_id, conn.connection, conn.count_modes,
        conn.count_encoders, conn.encoder_id);
    payload_acm_markerf("event=payload_drm_test_sweep_connector id=%u connection=%u modes=%u encoders=%u current_encoder=%u",
        conn.connector_id, conn.connection, conn.count_modes,
        conn.count_encoders, conn.encoder_id);

    if (drm_load_plane(fd, plane_id, &plane, &plane_formats) != 0) {
        saved_errno = errno;
        goto out;
    }
    kmsgf("event=payload_drm_test_sweep_plane id=%u possible=0x%x current_crtc=%u current_fb=%u formats=%u",
        plane.plane_id, plane.possible_crtcs, plane.crtc_id, plane.fb_id,
        plane.count_format_types);
    payload_acm_markerf("event=payload_drm_test_sweep_plane id=%u possible=0x%x current_crtc=%u current_fb=%u formats=%u",
        plane.plane_id, plane.possible_crtcs, plane.crtc_id, plane.fb_id,
        plane.count_format_types);
    drm_log_plane_formats(plane_id, plane_formats, plane.count_format_types,
        24);

    for (mode_index = 0; mode_index < conn.count_modes; mode_index++) {
        drm_log_mode("test-sweep", connector_id, mode_index,
            &modes[mode_index]);
        if (modes[mode_index].hdisplay == width &&
                modes[mode_index].vdisplay == height) {
            if (mode_match_count == 0) {
                first_mode_index = mode_index;
            }
            mode_match_count++;
        }
    }
    append_summaryf(summary, sizeof(summary), &summary_offset,
        "waited=%zu\nmodes=%u\nmatching_modes=%u\nformats=%u\n",
        waited, conn.count_modes, mode_match_count, plane.count_format_types);
    if (mode_match_count == 0) {
        saved_errno = ENOENT;
        errno = saved_errno;
        goto out;
    }

    for (format_index = 0;
            format_index < (uint32_t)(sizeof(candidate_formats) /
                sizeof(candidate_formats[0]));
            format_index++) {
        uint32_t format = candidate_formats[format_index];
        char format_name[5];
        struct drm_mode_create_dumb dumb;
        void *map = MAP_FAILED;
        uint32_t fb_id = 0;
        char fb_method[16];
        int supports;

        memset(&dumb, 0, sizeof(dumb));
        fb_method[0] = '\0';
        drm_format_name(format, format_name);
        supports = drm_plane_supports_format(plane_formats,
            plane.count_format_types, format);
        if (!supports) {
            skip_count++;
            kmsgf("event=payload_drm_test_sweep_format_skip fmt=%s value=0x%x reason=unsupported",
                format_name, format);
            payload_acm_markerf("event=payload_drm_test_sweep_format_skip fmt=%s value=0x%x reason=unsupported",
                format_name, format);
            append_summaryf(summary, sizeof(summary), &summary_offset,
                "format_skip=%s unsupported\n", format_name);
            continue;
        }
        if (drm_create_smoke_buffer(fd, &modes[first_mode_index], format,
                    label, &dumb, &map, &fb_id, fb_method) != 0) {
            saved_errno = errno;
            skip_count++;
            kmsgf("event=payload_drm_test_sweep_format_skip fmt=%s value=0x%x reason=buffer errno=%d",
                format_name, format, saved_errno);
            payload_acm_markerf("event=payload_drm_test_sweep_format_skip fmt=%s value=0x%x reason=buffer errno=%d",
                format_name, format, saved_errno);
            append_summaryf(summary, sizeof(summary), &summary_offset,
                "format_skip=%s buffer errno=%d\n", format_name,
                saved_errno);
            continue;
        }

        for (mode_index = 0; mode_index < conn.count_modes; mode_index++) {
            int ret;
            int test_errno;

            if (modes[mode_index].hdisplay != width ||
                    modes[mode_index].vdisplay != height) {
                continue;
            }
            test_count++;
            kmsgf("event=payload_drm_test_sweep_try test=%u conn=%u crtc=%u plane=%u fb=%u fmt=%s mode_index=%u mode=%s refresh=%u option=%s",
                test_count, connector_id, crtc_id, plane_id, fb_id,
                format_name, mode_index, modes[mode_index].name,
                modes[mode_index].vrefresh, option);
            payload_acm_markerf("event=payload_drm_test_sweep_try test=%u fmt=%s mode_idx=%u mode=%s refresh=%u fb=%u",
                test_count, format_name, mode_index, modes[mode_index].name,
                modes[mode_index].vrefresh, fb_id);
            ret = drm_atomic_smoke_apply(fd, connector_id, crtc_id, plane_id,
                fb_id, &modes[mode_index], 1, 0, test_count,
                &target_options);
            test_errno = ret == 0 ? 0 : errno;
            if (ret == 0) {
                pass_count++;
            }
            kmsgf("event=payload_drm_test_sweep_result test=%u result=%s errno=%d fmt=%s mode_index=%u mode=%s refresh=%u",
                test_count, ret == 0 ? "ok" : "failed", test_errno,
                format_name, mode_index, modes[mode_index].name,
                modes[mode_index].vrefresh);
            payload_acm_markerf("event=payload_drm_test_sweep_result test=%u result=%s errno=%d fmt=%s mode_idx=%u mode=%s refresh=%u",
                test_count, ret == 0 ? "ok" : "failed", test_errno,
                format_name, mode_index, modes[mode_index].name,
                modes[mode_index].vrefresh);
            append_summaryf(summary, sizeof(summary), &summary_offset,
                "test=%u result=%s errno=%d fmt=%s mode_index=%u mode=%s refresh=%u fb=%u method=%s\n",
                test_count, ret == 0 ? "ok" : "failed", test_errno,
                format_name, mode_index, modes[mode_index].name,
                modes[mode_index].vrefresh, fb_id, fb_method);
        }

        drm_destroy_smoke_buffer(fd, &dumb, &map, &fb_id);
    }

    result = pass_count > 0 ? 0 : -1;
    saved_errno = result == 0 ? 0 : EINVAL;
    if (result != 0) {
        errno = saved_errno;
    }

out:
    if (result != 0 && saved_errno == 0) {
        saved_errno = errno;
    }
    append_summaryf(summary, sizeof(summary), &summary_offset,
        "result=%s\nerrno=%d\ntests=%u\npasses=%u\nskips=%u\n",
        result == 0 ? "ok" : "failed", saved_errno, test_count, pass_count,
        skip_count);
    if (write_payload_output_file(out_path, summary, strlen(summary)) != 0) {
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, errno);
    }
    free(modes);
    free(encoders);
    free(plane_formats);
    free(connectors);
    free(crtcs);
    if (fd >= 0) {
        (void)close(fd);
    }
    kmsgf("event=payload_drm_test_sweep_done line=%d label=%s result=%s errno=%d tests=%u passes=%u skips=%u out=%s",
        line_number, label, result == 0 ? "ok" : "failed", saved_errno,
        test_count, pass_count, skip_count, out_path);
    payload_acm_markerf("event=payload_drm_test_sweep_done label=%s result=%s errno=%d tests=%u passes=%u skips=%u",
        label, result == 0 ? "ok" : "failed", saved_errno, test_count,
        pass_count, skip_count);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_test_sweep_done result=%s errno=%d tests=%u passes=%u skips=%u",
        result == 0 ? "ok" : "failed", saved_errno, test_count, pass_count,
        skip_count);
#endif
    g_drm_pmsg_property_markers_enabled = previous_pmsg_property_markers;
    g_drm_pmsg_atomic_detail_markers_enabled =
        previous_pmsg_atomic_detail_markers;
    return result;
}

// @ref LLP 0120#d3-display-up-per-lane - Silver panel bring-up needs live DRM topology over ACM before another commit.
static int cmd_drm_inventory(int line_number, int argc, char **argv) {
    const char *label = argv[0];
    const char *card_path = argv[1];
    const char *out_path = argv[3];
    const char *step = "start";
    size_t wait_seconds;
    size_t max_modes;
    size_t max_props;
    size_t waited;
    int fd = -1;
    int result = -1;
    int saved_errno = 0;
    uint32_t *connectors = 0;
    uint32_t *encoders = 0;
    uint32_t *crtcs = 0;
    struct drm_mode_card_res res;
    struct drm_mode_get_plane_res plane_res;
    uint32_t *planes = 0;
    uint32_t selected_connector = 0;
    uint32_t selected_conn_type = 0;
    uint32_t selected_conn_state = 0;
    uint32_t selected_encoder = 0;
    uint32_t selected_crtc = 0;
    uint32_t selected_plane = 0;
    uint32_t selected_width = 0;
    uint32_t selected_height = 0;
    char selected_mode_name[32] = "-";
    char selected_format_name[5] = "XR24";
    char summary[1024];
    uint32_t i;

    memset(&res, 0, sizeof(res));
    memset(&plane_res, 0, sizeof(plane_res));

    if ((argc != 5 && argc != 6) ||
            parse_size(argv[2], &wait_seconds, 120) != 0 ||
            parse_size(argv[4], &max_modes, 32) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=drm-inventory", line_number);
        return -1;
    }
    if (argc == 6) {
        if (parse_size(argv[5], &max_props, 96) != 0) {
            kmsgf("event=payload_arg_failed line=%d command=drm-inventory arg=max_props value=%s",
                line_number, argv[5]);
            return -1;
        }
    } else {
        max_props = 48;
    }

    kmsgf("event=payload_drm_inventory_begin line=%d label=%s card=%s wait=%zu max_modes=%zu max_props=%zu",
        line_number, label, card_path, wait_seconds, max_modes, max_props);
    payload_acm_markerf("event=payload_drm_inventory_begin label=%s card=%s wait=%zu max_modes=%zu max_props=%zu",
        label, card_path, wait_seconds, max_modes, max_props);
    payload_hid_markerf("drm_inv_begin label=%s", label);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_inventory_begin label=%s wait=%zu",
        label, wait_seconds);
#endif

    step = "open";
    for (waited = 0; waited <= wait_seconds; waited++) {
        (void)drm_try_create_card_node(card_path);
        fd = open(card_path, O_RDWR | O_CLOEXEC);
        if (fd >= 0) {
            break;
        }
        if (waited < wait_seconds) {
            sleep(1);
        }
    }
    if (fd < 0) {
        saved_errno = errno;
        goto out;
    }

    step = "caps";
    if (drm_set_client_cap(fd, DRM_CLIENT_CAP_ATOMIC, 1) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_inventory_cap_failed cap=atomic errno=%d",
            saved_errno);
        payload_acm_markerf("event=payload_drm_inventory_cap_failed cap=atomic errno=%d",
            saved_errno);
    }
    if (drm_set_client_cap(fd, DRM_CLIENT_CAP_UNIVERSAL_PLANES, 1) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_inventory_cap_failed cap=universal_planes errno=%d",
            saved_errno);
        payload_acm_markerf("event=payload_drm_inventory_cap_failed cap=universal_planes errno=%d",
            saved_errno);
    }

    step = "resources";
    if (drm_get_resources_with_encoders(fd, &res, &connectors, &encoders,
                &crtcs) != 0) {
        saved_errno = errno;
        goto out;
    }
    kmsgf("event=payload_drm_inventory_resources fbs=%u connectors=%u encoders=%u crtcs=%u min=%ux%u max=%ux%u",
        res.count_fbs, res.count_connectors, res.count_encoders,
        res.count_crtcs, res.min_width, res.min_height, res.max_width,
        res.max_height);
    payload_acm_markerf("event=payload_drm_inventory_resources fbs=%u connectors=%u encoders=%u crtcs=%u min=%ux%u max=%ux%u",
        res.count_fbs, res.count_connectors, res.count_encoders,
        res.count_crtcs, res.min_width, res.min_height, res.max_width,
        res.max_height);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_inventory_resources connectors=%u encoders=%u crtcs=%u",
        res.count_connectors, res.count_encoders, res.count_crtcs);
#endif

    step = "connectors";
    for (i = 0; i < res.count_connectors; i++) {
        struct drm_mode_get_connector conn;
        struct drm_mode_modeinfo *modes = 0;
        uint32_t *conn_encoders = 0;
        uint32_t j;

        if (drm_load_connector(fd, connectors[i], &conn, &modes,
                    &conn_encoders) != 0) {
            saved_errno = errno;
            kmsgf("event=payload_drm_inventory_connector_failed id=%u errno=%d",
                connectors[i], saved_errno);
            payload_acm_markerf("event=payload_drm_inventory_connector_failed id=%u errno=%d",
                connectors[i], saved_errno);
            continue;
        }
        kmsgf("event=payload_drm_inventory_connector id=%u type=%u type_id=%u connection=%u encoder=%u modes=%u encoders=%u mm=%ux%u subpixel=%u",
            conn.connector_id, conn.connector_type, conn.connector_type_id,
            conn.connection, conn.encoder_id, conn.count_modes,
            conn.count_encoders, conn.mm_width, conn.mm_height,
            conn.subpixel);
        payload_acm_markerf("event=payload_drm_inventory_connector id=%u type=%u type_id=%u connection=%u encoder=%u modes=%u encoders=%u mm=%ux%u",
            conn.connector_id, conn.connector_type, conn.connector_type_id,
            conn.connection, conn.encoder_id, conn.count_modes,
            conn.count_encoders, conn.mm_width, conn.mm_height);
        for (j = 0; j < conn.count_encoders; j++) {
            payload_acm_markerf("event=payload_drm_inventory_connector_encoder conn=%u idx=%u encoder=%u",
                conn.connector_id, j, conn_encoders[j]);
        }
        for (j = 0; j < conn.count_modes && j < max_modes; j++) {
            drm_log_mode("inventory", conn.connector_id, j, &modes[j]);
        }
        if (selected_connector == 0 && conn.count_modes > 0 &&
                (conn.connection == DRM_CONNECTED || conn.connector_id == connectors[0])) {
            uint32_t selected_mode_index = 0;

            selected_connector = conn.connector_id;
            selected_conn_type = conn.connector_type;
            selected_conn_state = conn.connection;
            selected_encoder = conn.encoder_id;
            if (selected_encoder == 0 && conn.count_encoders > 0) {
                selected_encoder = conn_encoders[0];
            }
            for (j = 0; j < conn.count_modes; j++) {
                if ((modes[j].type & DRM_MODE_TYPE_PREFERRED) != 0) {
                    selected_mode_index = j;
                    break;
                }
            }
            selected_width = modes[selected_mode_index].hdisplay;
            selected_height = modes[selected_mode_index].vdisplay;
            snprintf(selected_mode_name, sizeof(selected_mode_name), "%s",
                modes[selected_mode_index].name);
            if (selected_encoder != 0) {
                struct drm_mode_get_encoder encoder;
                uint32_t crtc_index;

                memset(&encoder, 0, sizeof(encoder));
                encoder.encoder_id = selected_encoder;
                if (ioctl(fd, DRM_IOCTL_MODE_GETENCODER, &encoder) == 0) {
                    selected_crtc = encoder.crtc_id;
                    if (selected_crtc == 0) {
                        for (crtc_index = 0; crtc_index < res.count_crtcs; crtc_index++) {
                            if ((encoder.possible_crtcs & (1U << crtc_index)) != 0) {
                                selected_crtc = crtcs[crtc_index];
                                break;
                            }
                        }
                    }
                }
            }
        }
        drm_log_compact_properties(fd, "inventory-connector", conn.connector_id,
            DRM_MODE_OBJECT_CONNECTOR, (uint32_t)max_props);
        free(modes);
        free(conn_encoders);
    }

    step = "encoders";
    for (i = 0; i < res.count_encoders; i++) {
        struct drm_mode_get_encoder encoder;

        memset(&encoder, 0, sizeof(encoder));
        encoder.encoder_id = encoders[i];
        if (ioctl(fd, DRM_IOCTL_MODE_GETENCODER, &encoder) != 0) {
            saved_errno = errno;
            kmsgf("event=payload_drm_inventory_encoder_failed id=%u errno=%d",
                encoders[i], saved_errno);
            payload_acm_markerf("event=payload_drm_inventory_encoder_failed id=%u errno=%d",
                encoders[i], saved_errno);
            continue;
        }
        kmsgf("event=payload_drm_inventory_encoder id=%u type=%u crtc=%u possible_crtcs=0x%x possible_clones=0x%x",
            encoder.encoder_id, encoder.encoder_type, encoder.crtc_id,
            encoder.possible_crtcs, encoder.possible_clones);
        payload_acm_markerf("event=payload_drm_inventory_encoder id=%u type=%u crtc=%u possible_crtcs=0x%x possible_clones=0x%x",
            encoder.encoder_id, encoder.encoder_type, encoder.crtc_id,
            encoder.possible_crtcs, encoder.possible_clones);
    }

    step = "crtcs";
    for (i = 0; i < res.count_crtcs; i++) {
        struct drm_mode_crtc crtc;

        memset(&crtc, 0, sizeof(crtc));
        crtc.crtc_id = crtcs[i];
        if (ioctl(fd, DRM_IOCTL_MODE_GETCRTC, &crtc) != 0) {
            saved_errno = errno;
            kmsgf("event=payload_drm_inventory_crtc_failed id=%u errno=%d",
                crtcs[i], saved_errno);
            payload_acm_markerf("event=payload_drm_inventory_crtc_failed id=%u errno=%d",
                crtcs[i], saved_errno);
            continue;
        }
        kmsgf("event=payload_drm_inventory_crtc id=%u fb=%u x=%u y=%u gamma=%u mode_valid=%u mode=%ux%u name=%s",
            crtc.crtc_id, crtc.fb_id, crtc.x, crtc.y, crtc.gamma_size,
            crtc.mode_valid, crtc.mode.hdisplay, crtc.mode.vdisplay,
            crtc.mode.name);
        payload_acm_markerf("event=payload_drm_inventory_crtc id=%u fb=%u valid=%u mode=%ux%u name=%s",
            crtc.crtc_id, crtc.fb_id, crtc.mode_valid, crtc.mode.hdisplay,
            crtc.mode.vdisplay, crtc.mode.name);
        drm_log_compact_properties(fd, "inventory-crtc", crtc.crtc_id,
            DRM_MODE_OBJECT_CRTC, (uint32_t)max_props);
    }

    step = "planes";
    if (ioctl(fd, DRM_IOCTL_MODE_GETPLANERESOURCES, &plane_res) != 0) {
        saved_errno = errno;
        goto out;
    }
    planes = calloc(plane_res.count_planes ? plane_res.count_planes : 1,
        sizeof(*planes));
    if (planes == 0) {
        saved_errno = ENOMEM;
        goto out;
    }
    plane_res.plane_id_ptr = (uint64_t)(uintptr_t)planes;
    if (ioctl(fd, DRM_IOCTL_MODE_GETPLANERESOURCES, &plane_res) != 0) {
        saved_errno = errno;
        goto out;
    }
    kmsgf("event=payload_drm_inventory_planes count=%u", plane_res.count_planes);
    payload_acm_markerf("event=payload_drm_inventory_planes count=%u",
        plane_res.count_planes);
    for (i = 0; i < plane_res.count_planes; i++) {
        struct drm_mode_get_plane plane;
        uint32_t *formats = 0;
        uint32_t type_prop = 0;
        uint64_t type_value = UINT64_MAX;

        if (drm_load_plane(fd, planes[i], &plane, &formats) != 0) {
            saved_errno = errno;
            kmsgf("event=payload_drm_inventory_plane_failed id=%u errno=%d",
                planes[i], saved_errno);
            payload_acm_markerf("event=payload_drm_inventory_plane_failed id=%u errno=%d",
                planes[i], saved_errno);
            continue;
        }
        if (drm_find_property(fd, plane.plane_id, DRM_MODE_OBJECT_PLANE,
                    "type", &type_prop, &type_value) != 0) {
            type_prop = 0;
            type_value = UINT64_MAX;
        }
        kmsgf("event=payload_drm_inventory_plane id=%u crtc=%u fb=%u possible=0x%x gamma=%u formats=%u type_prop=%u type_value=%llu type=%s",
            plane.plane_id, plane.crtc_id, plane.fb_id, plane.possible_crtcs,
            plane.gamma_size, plane.count_format_types, type_prop,
            (unsigned long long)type_value, drm_plane_type_name(type_value));
        payload_acm_markerf("event=payload_drm_inventory_plane id=%u crtc=%u fb=%u possible=0x%x formats=%u type=%s type_value=%llu",
            plane.plane_id, plane.crtc_id, plane.fb_id, plane.possible_crtcs,
            plane.count_format_types, drm_plane_type_name(type_value),
            (unsigned long long)type_value);
        drm_log_plane_formats(plane.plane_id, formats,
            plane.count_format_types, 24);
        drm_log_compact_properties(fd, "inventory-plane", plane.plane_id,
            DRM_MODE_OBJECT_PLANE, (uint32_t)max_props);
        free(formats);
    }
    if (selected_crtc != 0) {
        if (drm_choose_primary_plane_for_format(fd, selected_crtc, crtcs,
                    res.count_crtcs, DRM_FORMAT_XRGB8888, &selected_plane) != 0) {
            selected_plane = 0;
        }
    }

    result = 0;
    saved_errno = 0;

out:
    if (result != 0 && saved_errno == 0) {
        saved_errno = errno;
    }
    snprintf(summary, sizeof(summary),
        "compact=r=%s,st=%s,c=%u,e=%u,k=%u,p=%u,t=%u:%u:%u:%u:%ux%u:%s\n"
        "label=%s\nresult=%s\nstep=%s\ncard=%s\nerrno=%d\nwaited=%zu\n"
        "connectors=%u\nencoders=%u\ncrtcs=%u\nplanes=%u\n"
        "selected_connector=%u\nselected_conn_type=%u\nselected_conn_state=%u\n"
        "selected_encoder=%u\nselected_crtc=%u\nselected_plane=%u\n"
        "selected_mode=%ux%u\nselected_mode_name=%s\nselected_format=%s\n",
        result == 0 ? "ok" : "failed", step, res.count_connectors,
        res.count_encoders, res.count_crtcs, plane_res.count_planes,
        selected_connector, selected_encoder, selected_crtc, selected_plane,
        selected_width, selected_height, selected_format_name,
        label, result == 0 ? "ok" : "failed", step, card_path,
        saved_errno, waited, res.count_connectors, res.count_encoders,
        res.count_crtcs, plane_res.count_planes, selected_connector,
        selected_conn_type, selected_conn_state, selected_encoder,
        selected_crtc, selected_plane, selected_width, selected_height,
        selected_mode_name, selected_format_name);
    if (write_payload_output_file(out_path, summary, strlen(summary)) != 0) {
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, errno);
    }
    free(planes);
    free(connectors);
    free(encoders);
    free(crtcs);
    if (fd >= 0) {
        (void)close(fd);
    }
    kmsgf("event=payload_drm_inventory_done line=%d label=%s result=%s step=%s errno=%d out=%s",
        line_number, label, result == 0 ? "ok" : "failed", step,
        saved_errno, out_path);
    payload_acm_markerf("event=payload_drm_inventory_done label=%s result=%s step=%s errno=%d",
        label, result == 0 ? "ok" : "failed", step, saved_errno);
    payload_hid_markerf("drm_inv_done result=%s step=%s",
        result == 0 ? "ok" : "failed", step);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_inventory_done result=%s step=%s errno=%d",
        result == 0 ? "ok" : "failed", step, saved_errno);
#endif
    return result;
}

// @ref LLP 0120#d3-display-up-per-lane - source-informed NullCommit work now depends on the live RM69260 panel-feature property inventory.
static int cmd_drm_panel_feature_inventory(int line_number, char **argv) {
    const char *label = argv[0];
    const char *card_path = argv[1];
    const char *out_path = argv[3];
    const char *step = "start";
    size_t wait_seconds;
    size_t waited = 0;
    uint32_t connector_id;
    uint32_t crtc_id;
    uint32_t connector_props = 0;
    uint32_t crtc_props = 0;
    int fd = -1;
    int result = -1;
    int saved_errno = 0;
    int previous_pmsg_property_markers = g_drm_pmsg_property_markers_enabled;
    int report_ready = 0;
    struct text_buffer report;
    char summary[1024];

    memset(&report, 0, sizeof(report));
    if (parse_size(argv[2], &wait_seconds, 120) != 0 ||
            parse_u32(argv[4], &connector_id) != 0 ||
            parse_u32(argv[5], &crtc_id) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=drm-panel-feature-inventory",
            line_number);
        return -1;
    }

    kmsgf("event=payload_drm_panel_feature_inventory_begin line=%d label=%s card=%s wait=%zu connector=%u crtc=%u",
        line_number, label, card_path, wait_seconds, connector_id, crtc_id);
    payload_acm_markerf("event=payload_drm_panel_feature_inventory_begin label=%s card=%s wait=%zu connector=%u crtc=%u",
        label, card_path, wait_seconds, connector_id, crtc_id);
    payload_hid_markerf("pf_inv_begin label=%s", label);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_panel_feature_inventory_begin label=%s wait=%zu connector=%u crtc=%u",
        label, wait_seconds, connector_id, crtc_id);
#endif
    g_drm_pmsg_property_markers_enabled = 1;
    if (text_buffer_init(&report, EXPOSE_DRM_PANEL_REPORT_MAX_BYTES) == 0) {
        report_ready = 1;
        text_buffer_appendf(&report,
            "format=drm_panel_feature_report_v1\nlabel=%s\ncard=%s\nwait=%zu\nconnector=%u\ncrtc=%u\n",
            label, card_path, wait_seconds, connector_id, crtc_id);
    }

    step = "open";
    for (waited = 0; waited <= wait_seconds; waited++) {
        (void)drm_try_create_card_node(card_path);
        fd = open(card_path, O_RDWR | O_CLOEXEC);
        if (fd >= 0) {
            break;
        }
        if (waited < wait_seconds) {
            sleep(1);
        }
    }
    if (fd < 0) {
        saved_errno = errno;
        goto out;
    }

    step = "caps";
    if (drm_set_client_cap(fd, DRM_CLIENT_CAP_ATOMIC, 1) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_panel_feature_inventory_cap_failed cap=atomic errno=%d",
            saved_errno);
        payload_acm_markerf("event=payload_drm_panel_feature_inventory_cap_failed cap=atomic errno=%d",
            saved_errno);
    }
    if (drm_set_client_cap(fd, DRM_CLIENT_CAP_UNIVERSAL_PLANES, 1) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_panel_feature_inventory_cap_failed cap=universal_planes errno=%d",
            saved_errno);
        payload_acm_markerf("event=payload_drm_panel_feature_inventory_cap_failed cap=universal_planes errno=%d",
            saved_errno);
    }

    step = "connector";
    {
        struct drm_mode_obj_get_properties obj_props;

        memset(&obj_props, 0, sizeof(obj_props));
        obj_props.obj_id = connector_id;
        obj_props.obj_type = DRM_MODE_OBJECT_CONNECTOR;
        if (ioctl(fd, DRM_IOCTL_MODE_OBJ_GETPROPERTIES, &obj_props) != 0) {
            saved_errno = errno;
            kmsgf("event=payload_drm_panel_feature_inventory_object_failed obj=connector id=%u errno=%d",
                connector_id, saved_errno);
        } else {
            connector_props = obj_props.count_props;
        }
    }
    drm_log_compact_properties(fd, "panel-feature-connector-compact",
        connector_id, DRM_MODE_OBJECT_CONNECTOR, 96);
    drm_log_object_properties(fd, "panel-feature-connector", connector_id,
        DRM_MODE_OBJECT_CONNECTOR, 256);
    if (report_ready) {
        drm_append_object_property_report(fd, &report,
            "panel-feature-connector-report", connector_id,
            DRM_MODE_OBJECT_CONNECTOR, 512);
    }

    step = "crtc";
    {
        struct drm_mode_obj_get_properties obj_props;

        memset(&obj_props, 0, sizeof(obj_props));
        obj_props.obj_id = crtc_id;
        obj_props.obj_type = DRM_MODE_OBJECT_CRTC;
        if (ioctl(fd, DRM_IOCTL_MODE_OBJ_GETPROPERTIES, &obj_props) != 0) {
            saved_errno = errno;
            kmsgf("event=payload_drm_panel_feature_inventory_object_failed obj=crtc id=%u errno=%d",
                crtc_id, saved_errno);
        } else {
            crtc_props = obj_props.count_props;
        }
    }
    drm_log_compact_properties(fd, "panel-feature-crtc-compact", crtc_id,
        DRM_MODE_OBJECT_CRTC, 96);
    drm_log_object_properties(fd, "panel-feature-crtc", crtc_id,
        DRM_MODE_OBJECT_CRTC, 256);
    if (report_ready) {
        drm_append_object_property_report(fd, &report,
            "panel-feature-crtc-report", crtc_id, DRM_MODE_OBJECT_CRTC,
            512);
    }

    result = (connector_props != 0 || crtc_props != 0) ? 0 : -1;
    if (result == 0) {
        saved_errno = 0;
        step = "done";
    } else if (saved_errno == 0) {
        saved_errno = ENODATA;
    }

out:
    if (result != 0 && saved_errno == 0) {
        saved_errno = errno;
    }
    g_drm_pmsg_property_markers_enabled = previous_pmsg_property_markers;
    snprintf(summary, sizeof(summary),
        "label=%s\nresult=%s\nstep=%s\ncard=%s\nerrno=%d\nwaited=%zu\nconnector=%u\nconnector_props=%u\ncrtc=%u\ncrtc_props=%u\nreport_ready=%d\nreport_bytes=%zu\nreport_truncated=%d\n",
        label, result == 0 ? "ok" : "failed", step, card_path,
        saved_errno, waited, connector_id, connector_props, crtc_id,
        crtc_props, report_ready, report.length, report.truncated);
    if (report_ready) {
        size_t summary_len = strlen(summary);
        size_t detail_len = report.length;
        char *output = calloc(1, summary_len + detail_len + 2);

        if (output != 0) {
            memcpy(output, summary, summary_len);
            output[summary_len] = '\n';
            memcpy(output + summary_len + 1, report.data, detail_len);
            if (write_payload_output_file(out_path, output,
                        summary_len + 1 + detail_len) != 0) {
                kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
                    line_number, label, out_path, errno);
            }
            free(output);
        } else if (write_payload_output_file(out_path, summary,
                    strlen(summary)) != 0) {
            kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
                line_number, label, out_path, errno);
        }
    } else if (write_payload_output_file(out_path, summary,
                strlen(summary)) != 0) {
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, errno);
    }
    if (report_ready) {
        text_buffer_free(&report);
    }
    if (fd >= 0) {
        (void)close(fd);
    }
    kmsgf("event=payload_drm_panel_feature_inventory_done line=%d label=%s result=%s step=%s errno=%d connector_props=%u crtc_props=%u out=%s",
        line_number, label, result == 0 ? "ok" : "failed", step,
        saved_errno, connector_props, crtc_props, out_path);
    payload_acm_markerf("event=payload_drm_panel_feature_inventory_done label=%s result=%s step=%s errno=%d connector_props=%u crtc_props=%u",
        label, result == 0 ? "ok" : "failed", step, saved_errno,
        connector_props, crtc_props);
    payload_hid_markerf("pf_inv_done result=%s step=%s cp=%u kp=%u",
        result == 0 ? "ok" : "failed", step, connector_props, crtc_props);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_panel_feature_inventory_done label=%s result=%s step=%s errno=%d connector_props=%u crtc_props=%u",
        label, result == 0 ? "ok" : "failed", step, saved_errno,
        connector_props, crtc_props);
#endif
    return result;
}

// @ref LLP 0120#d3-display-up-per-lane - test live RM69260 CRTC panel-feature writes without changing connector CRTC_ID or CRTC MODE_ID/ACTIVE.
static int cmd_drm_crtc_property_atomic(int line_number, char **argv) {
    const char *label = argv[0];
    const char *card_path = argv[1];
    const char *out_path = argv[3];
    const char *prop_name = argv[5];
    const char *mode = argv[7];
    const char *step = "start";
    size_t wait_seconds;
    size_t waited = 0;
    uint32_t crtc_id;
    uint64_t target_value;
    uint32_t prop_id = 0;
    uint64_t current_value = 0;
    uint32_t objs[1];
    uint32_t counts[1];
    uint32_t props[1];
    uint64_t values[1];
    struct drm_mode_atomic atomic;
    int fd = -1;
    int do_real = 0;
    int test_ret = -1;
    int test_errno = 0;
    int real_ret = -1;
    int real_errno = 0;
    int saved_errno = 0;
    const char *result = "failed";
    char summary[1536];

    if (parse_size(argv[2], &wait_seconds, 120) != 0 ||
            parse_u32(argv[4], &crtc_id) != 0 ||
            parse_u64(argv[6], &target_value) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=drm-crtc-property-atomic",
            line_number);
        return -1;
    }
    if (strcmp(mode, "test") == 0 || strcmp(mode, "test-only") == 0) {
        do_real = 0;
    } else if (strcmp(mode, "test-real") == 0) {
        do_real = 1;
    } else {
        kmsgf("event=payload_arg_failed line=%d command=drm-crtc-property-atomic mode=%s",
            line_number, mode);
        return -1;
    }

    kmsgf("event=payload_drm_crtc_property_atomic_begin line=%d label=%s card=%s wait=%zu crtc=%u prop=%s value=%llu mode=%s",
        line_number, label, card_path, wait_seconds, crtc_id, prop_name,
        (unsigned long long)target_value, mode);
    payload_acm_markerf("event=payload_drm_crtc_property_atomic_begin label=%s crtc=%u prop=%s value=%llu mode=%s",
        label, crtc_id, prop_name, (unsigned long long)target_value, mode);
    payload_hid_markerf("crtc_prop_begin crtc=%u prop=%s", crtc_id, prop_name);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_crtc_property_atomic_begin crtc=%u value=%llu mode=%s",
        crtc_id, (unsigned long long)target_value, mode);
#endif

    step = "open";
    for (waited = 0; waited <= wait_seconds; waited++) {
        (void)drm_try_create_card_node(card_path);
        fd = open(card_path, O_RDWR | O_CLOEXEC);
        if (fd >= 0) {
            break;
        }
        if (waited < wait_seconds) {
            sleep(1);
        }
    }
    if (fd < 0) {
        saved_errno = errno;
        goto out;
    }

    step = "caps";
    if (drm_set_client_cap(fd, DRM_CLIENT_CAP_ATOMIC, 1) != 0 ||
            drm_set_client_cap(fd, DRM_CLIENT_CAP_UNIVERSAL_PLANES, 1) != 0) {
        saved_errno = errno;
        goto out;
    }

    step = "find_property";
    if (drm_find_property(fd, crtc_id, DRM_MODE_OBJECT_CRTC, prop_name,
                &prop_id, &current_value) != 0) {
        saved_errno = errno;
        result = "missing";
        goto out;
    }

    objs[0] = crtc_id;
    counts[0] = 1;
    props[0] = prop_id;
    values[0] = target_value;

    step = "test";
    memset(&atomic, 0, sizeof(atomic));
    atomic.flags = DRM_MODE_ATOMIC_TEST_ONLY;
    atomic.count_objs = 1;
    atomic.objs_ptr = (uint64_t)(uintptr_t)objs;
    atomic.count_props_ptr = (uint64_t)(uintptr_t)counts;
    atomic.props_ptr = (uint64_t)(uintptr_t)props;
    atomic.prop_values_ptr = (uint64_t)(uintptr_t)values;
    test_ret = ioctl(fd, DRM_IOCTL_MODE_ATOMIC, &atomic);
    test_errno = test_ret == 0 ? 0 : errno;
    kmsgf("event=payload_drm_crtc_property_atomic_result label=%s step=test crtc=%u prop=%s prop_id=%u current=%llu value=%llu flags=0x%x ret=%d errno=%d",
        label, crtc_id, prop_name, prop_id,
        (unsigned long long)current_value, (unsigned long long)target_value,
        atomic.flags, test_ret, test_errno);
    payload_acm_markerf("event=payload_drm_crtc_property_atomic_result label=%s step=test ret=%d errno=%d prop_id=%u",
        label, test_ret, test_errno, prop_id);
    payload_hid_markerf("crtc_prop_test ret=%d errno=%d", test_ret, test_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_crtc_property_atomic_test ret=%d errno=%d",
        test_ret, test_errno);
#endif
    if (test_ret != 0) {
        saved_errno = test_errno;
        result = "test-failed";
        goto out;
    }

    if (do_real) {
        step = "real";
        memset(&atomic, 0, sizeof(atomic));
        atomic.flags = 0;
        atomic.count_objs = 1;
        atomic.objs_ptr = (uint64_t)(uintptr_t)objs;
        atomic.count_props_ptr = (uint64_t)(uintptr_t)counts;
        atomic.props_ptr = (uint64_t)(uintptr_t)props;
        atomic.prop_values_ptr = (uint64_t)(uintptr_t)values;
        real_ret = ioctl(fd, DRM_IOCTL_MODE_ATOMIC, &atomic);
        real_errno = real_ret == 0 ? 0 : errno;
        kmsgf("event=payload_drm_crtc_property_atomic_result label=%s step=real crtc=%u prop=%s prop_id=%u current=%llu value=%llu flags=0x%x ret=%d errno=%d",
            label, crtc_id, prop_name, prop_id,
            (unsigned long long)current_value, (unsigned long long)target_value,
            atomic.flags, real_ret, real_errno);
        payload_acm_markerf("event=payload_drm_crtc_property_atomic_result label=%s step=real ret=%d errno=%d prop_id=%u",
            label, real_ret, real_errno, prop_id);
        payload_hid_markerf("crtc_prop_real ret=%d errno=%d", real_ret, real_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_crtc_property_atomic_real ret=%d errno=%d",
            real_ret, real_errno);
#endif
        if (real_ret != 0) {
            saved_errno = real_errno;
            result = "real-failed";
            goto out;
        }
    }

    step = "done";
    saved_errno = 0;
    result = "ok";

out:
    snprintf(summary, sizeof(summary),
        "label=%s\nresult=%s\nstep=%s\ncard=%s\nerrno=%d\nwaited=%zu\ncrtc=%u\nproperty=%s\nproperty_id=%u\ncurrent=%llu\nvalue=%llu\nmode=%s\ntest_ret=%d\ntest_errno=%d\nreal_ret=%d\nreal_errno=%d\n",
        label, result, step, card_path, saved_errno, waited, crtc_id,
        prop_name, prop_id, (unsigned long long)current_value,
        (unsigned long long)target_value, mode, test_ret, test_errno,
        real_ret, real_errno);
    if (write_payload_output_file(out_path, summary, strlen(summary)) != 0) {
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, errno);
    }
    if (fd >= 0) {
        (void)close(fd);
    }
    kmsgf("event=payload_drm_crtc_property_atomic_done line=%d label=%s result=%s step=%s errno=%d test_ret=%d test_errno=%d real_ret=%d real_errno=%d out=%s",
        line_number, label, result, step, saved_errno, test_ret,
        test_errno, real_ret, real_errno, out_path);
    payload_acm_markerf("event=payload_drm_crtc_property_atomic_done label=%s result=%s step=%s errno=%d",
        label, result, step, saved_errno);
    payload_hid_markerf("crtc_prop_done result=%s step=%s", result, step);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_crtc_property_atomic_done result=%s step=%s errno=%d",
        result, step, saved_errno);
#endif
    return 0;
}

// @ref LLP 0120#d3-display-up-per-lane - match stock panel-feature reset shape by testing several CRTC-only properties in one atomic request.
static int cmd_drm_crtc_properties_atomic(int line_number, int argc, char **argv) {
    const char *label = argv[0];
    const char *card_path = argv[1];
    const char *out_path = argv[3];
    const char *mode = argv[5];
    const char *step = "start";
    size_t wait_seconds;
    size_t waited = 0;
    uint32_t crtc_id;
    size_t prop_count;
    uint32_t objs[1];
    uint32_t counts[1];
    uint32_t props[EXPOSE_DRM_CRTC_BATCH_MAX_PROPS];
    uint64_t values[EXPOSE_DRM_CRTC_BATCH_MAX_PROPS];
    uint64_t current_values[EXPOSE_DRM_CRTC_BATCH_MAX_PROPS];
    const char *names[EXPOSE_DRM_CRTC_BATCH_MAX_PROPS];
    struct drm_mode_atomic atomic;
    int fd = -1;
    int do_real = 0;
    int test_ret = -1;
    int test_errno = 0;
    int real_ret = -1;
    int real_errno = 0;
    int saved_errno = 0;
    const char *result = "failed";
    char summary[2048];
    size_t summary_offset = 0;
    size_t i;

    if (parse_size(argv[2], &wait_seconds, 120) != 0 ||
            parse_u32(argv[4], &crtc_id) != 0 ||
            argc < 8 || ((argc - 6) % 2) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=drm-crtc-properties-atomic",
            line_number);
        return -1;
    }
    prop_count = (size_t)(argc - 6) / 2;
    if (prop_count == 0 || prop_count > EXPOSE_DRM_CRTC_BATCH_MAX_PROPS) {
        kmsgf("event=payload_arg_failed line=%d command=drm-crtc-properties-atomic count=%zu",
            line_number, prop_count);
        return -1;
    }
    if (strcmp(mode, "test") == 0 || strcmp(mode, "test-only") == 0) {
        do_real = 0;
    } else if (strcmp(mode, "test-real") == 0) {
        do_real = 1;
    } else {
        kmsgf("event=payload_arg_failed line=%d command=drm-crtc-properties-atomic mode=%s",
            line_number, mode);
        return -1;
    }
    for (i = 0; i < prop_count; i++) {
        names[i] = argv[6 + i * 2];
        props[i] = 0;
        current_values[i] = 0;
        if (parse_u64(argv[6 + i * 2 + 1], &values[i]) != 0) {
            kmsgf("event=payload_arg_failed line=%d command=drm-crtc-properties-atomic idx=%zu value=%s",
                line_number, i, argv[6 + i * 2 + 1]);
            return -1;
        }
    }

    kmsgf("event=payload_drm_crtc_properties_atomic_begin line=%d label=%s card=%s wait=%zu crtc=%u count=%zu mode=%s",
        line_number, label, card_path, wait_seconds, crtc_id, prop_count, mode);
    payload_acm_markerf("event=payload_drm_crtc_properties_atomic_begin label=%s crtc=%u count=%zu mode=%s",
        label, crtc_id, prop_count, mode);
    payload_hid_markerf("crtc_props_begin crtc=%u count=%zu", crtc_id, prop_count);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_crtc_properties_atomic_begin crtc=%u count=%zu mode=%s",
        crtc_id, prop_count, mode);
#endif

    step = "open";
    for (waited = 0; waited <= wait_seconds; waited++) {
        (void)drm_try_create_card_node(card_path);
        fd = open(card_path, O_RDWR | O_CLOEXEC);
        if (fd >= 0) {
            break;
        }
        if (waited < wait_seconds) {
            sleep(1);
        }
    }
    if (fd < 0) {
        saved_errno = errno;
        goto out;
    }

    step = "caps";
    if (drm_set_client_cap(fd, DRM_CLIENT_CAP_ATOMIC, 1) != 0 ||
            drm_set_client_cap(fd, DRM_CLIENT_CAP_UNIVERSAL_PLANES, 1) != 0) {
        saved_errno = errno;
        goto out;
    }

    step = "find_property";
    for (i = 0; i < prop_count; i++) {
        if (drm_find_property(fd, crtc_id, DRM_MODE_OBJECT_CRTC, names[i],
                    &props[i], &current_values[i]) != 0) {
            saved_errno = errno;
            result = "missing";
            kmsgf("event=payload_drm_crtc_properties_atomic_missing label=%s idx=%zu prop=%s errno=%d",
                label, i, names[i], saved_errno);
            payload_hid_markerf("crtc_props_missing idx=%zu", i);
            goto out;
        }
        kmsgf("event=payload_drm_crtc_properties_atomic_prop label=%s idx=%zu prop=%s prop_id=%u current=%llu value=%llu",
            label, i, names[i], props[i],
            (unsigned long long)current_values[i],
            (unsigned long long)values[i]);
    }

    objs[0] = crtc_id;
    counts[0] = (uint32_t)prop_count;

    step = "test";
    memset(&atomic, 0, sizeof(atomic));
    atomic.flags = DRM_MODE_ATOMIC_TEST_ONLY;
    atomic.count_objs = 1;
    atomic.objs_ptr = (uint64_t)(uintptr_t)objs;
    atomic.count_props_ptr = (uint64_t)(uintptr_t)counts;
    atomic.props_ptr = (uint64_t)(uintptr_t)props;
    atomic.prop_values_ptr = (uint64_t)(uintptr_t)values;
    test_ret = ioctl(fd, DRM_IOCTL_MODE_ATOMIC, &atomic);
    test_errno = test_ret == 0 ? 0 : errno;
    kmsgf("event=payload_drm_crtc_properties_atomic_result label=%s step=test crtc=%u count=%zu flags=0x%x ret=%d errno=%d",
        label, crtc_id, prop_count, atomic.flags, test_ret, test_errno);
    payload_acm_markerf("event=payload_drm_crtc_properties_atomic_result label=%s step=test ret=%d errno=%d count=%zu",
        label, test_ret, test_errno, prop_count);
    payload_hid_markerf("crtc_props_test ret=%d errno=%d", test_ret, test_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_crtc_properties_atomic_test ret=%d errno=%d count=%zu",
        test_ret, test_errno, prop_count);
#endif
    if (test_ret != 0) {
        saved_errno = test_errno;
        result = "test-failed";
        goto out;
    }

    if (do_real) {
        step = "real";
        memset(&atomic, 0, sizeof(atomic));
        atomic.flags = 0;
        atomic.count_objs = 1;
        atomic.objs_ptr = (uint64_t)(uintptr_t)objs;
        atomic.count_props_ptr = (uint64_t)(uintptr_t)counts;
        atomic.props_ptr = (uint64_t)(uintptr_t)props;
        atomic.prop_values_ptr = (uint64_t)(uintptr_t)values;
        real_ret = ioctl(fd, DRM_IOCTL_MODE_ATOMIC, &atomic);
        real_errno = real_ret == 0 ? 0 : errno;
        kmsgf("event=payload_drm_crtc_properties_atomic_result label=%s step=real crtc=%u count=%zu flags=0x%x ret=%d errno=%d",
            label, crtc_id, prop_count, atomic.flags, real_ret, real_errno);
        payload_acm_markerf("event=payload_drm_crtc_properties_atomic_result label=%s step=real ret=%d errno=%d count=%zu",
            label, real_ret, real_errno, prop_count);
        payload_hid_markerf("crtc_props_real ret=%d errno=%d", real_ret, real_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_crtc_properties_atomic_real ret=%d errno=%d count=%zu",
            real_ret, real_errno, prop_count);
#endif
        if (real_ret != 0) {
            saved_errno = real_errno;
            result = "real-failed";
            goto out;
        }
    }

    step = "done";
    saved_errno = 0;
    result = "ok";

out:
    append_summaryf(summary, sizeof(summary), &summary_offset,
        "label=%s\nresult=%s\nstep=%s\ncard=%s\nerrno=%d\nwaited=%zu\ncrtc=%u\nmode=%s\ncount=%zu\ntest_ret=%d\ntest_errno=%d\nreal_ret=%d\nreal_errno=%d\n",
        label, result, step, card_path, saved_errno, waited, crtc_id, mode,
        prop_count, test_ret, test_errno, real_ret, real_errno);
    for (i = 0; i < prop_count; i++) {
        append_summaryf(summary, sizeof(summary), &summary_offset,
            "prop%zu_name=%s\nprop%zu_id=%u\nprop%zu_current=%llu\nprop%zu_value=%llu\n",
            i, names[i], i, props[i], i,
            (unsigned long long)current_values[i], i,
            (unsigned long long)values[i]);
    }
    if (write_payload_output_file(out_path, summary, strlen(summary)) != 0) {
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, errno);
    }
    if (fd >= 0) {
        (void)close(fd);
    }
    kmsgf("event=payload_drm_crtc_properties_atomic_done line=%d label=%s result=%s step=%s errno=%d test_ret=%d test_errno=%d real_ret=%d real_errno=%d out=%s",
        line_number, label, result, step, saved_errno, test_ret,
        test_errno, real_ret, real_errno, out_path);
    payload_acm_markerf("event=payload_drm_crtc_properties_atomic_done label=%s result=%s step=%s errno=%d",
        label, result, step, saved_errno);
    payload_hid_markerf("crtc_props_done result=%s step=%s", result, step);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_crtc_properties_atomic_done result=%s step=%s errno=%d",
        result, step, saved_errno);
#endif
    return 0;
}

// @ref LLP 0120#d3-display-up-per-lane - after KMS commit succeeds but remains black, gather bounded panel/backlight/SDE state.
static int cmd_drm_visibility_diag(int line_number, char **argv) {
    const char *label = argv[0];
    const char *card_path = argv[1];
    const char *out_path = argv[3];
    size_t wait_seconds;
    size_t waited;
    uint32_t connector_id;
    uint32_t crtc_id;
    uint32_t plane_id;
    uint32_t unblank;
    int fd = -1;
    int result = -1;
    int saved_errno = 0;
    char summary[768];

    if (parse_size(argv[2], &wait_seconds, 120) != 0 ||
            parse_u32(argv[4], &connector_id) != 0 ||
            parse_u32(argv[5], &crtc_id) != 0 ||
            parse_u32(argv[6], &plane_id) != 0 ||
            parse_u32(argv[7], &unblank) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=drm-visibility-diag",
            line_number);
        return -1;
    }

    kmsgf("event=payload_drm_visibility_begin line=%d label=%s card=%s wait=%zu conn=%u crtc=%u plane=%u unblank=%u",
        line_number, label, card_path, wait_seconds, connector_id, crtc_id,
        plane_id, unblank);
    payload_acm_markerf("event=payload_drm_visibility_begin label=%s wait=%zu conn=%u crtc=%u plane=%u unblank=%u",
        label, wait_seconds, connector_id, crtc_id, plane_id, unblank);
    payload_hid_markerf("vis_begin conn=%u crtc=%u plane=%u unblank=%u",
        connector_id, crtc_id, plane_id, unblank);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_visibility_begin label=%s wait=%zu conn=%u crtc=%u plane=%u unblank=%u",
        label, wait_seconds, connector_id, crtc_id, plane_id, unblank);
#endif

    display_log_backlights(unblank != 0);
    display_log_drm_sysfs();

    for (waited = 0; waited <= wait_seconds; waited++) {
        struct drm_mode_card_res res;
        uint32_t *connectors = 0;
        uint32_t *crtcs = 0;

        (void)drm_try_create_card_node(card_path);
        fd = open(card_path, O_RDWR | O_CLOEXEC);
        if (fd >= 0) {
            if (drm_get_resources(fd, &res, &connectors, &crtcs) == 0 &&
                    res.count_connectors > 0 && res.count_crtcs > 0) {
                free(connectors);
                free(crtcs);
                break;
            }
            free(connectors);
            free(crtcs);
            (void)close(fd);
            fd = -1;
        }
        if (waited < wait_seconds) {
            sleep(1);
        }
    }
    if (fd < 0) {
        saved_errno = errno;
        goto out;
    }

    if (drm_set_client_cap(fd, DRM_CLIENT_CAP_ATOMIC, 1) != 0 ||
            drm_set_client_cap(fd, DRM_CLIENT_CAP_UNIVERSAL_PLANES, 1) != 0) {
        saved_errno = errno;
        goto out;
    }

    {
        struct drm_mode_get_plane plane;
        uint32_t *formats = 0;
        uint32_t i;
        int has_xr24 = 0;
        int has_ar24 = 0;

        if (drm_load_plane(fd, plane_id, &plane, &formats) == 0) {
            for (i = 0; i < plane.count_format_types; i++) {
                if (formats[i] == DRM_FORMAT_XRGB8888) {
                    has_xr24 = 1;
                } else if (formats[i] == DRM_FORMAT_ARGB8888) {
                    has_ar24 = 1;
                }
            }
            payload_hid_markerf("pl_info id=%u c=%u fb=%u poss=0x%x n=%u xr=%d ar=%d",
                plane.plane_id, plane.crtc_id, plane.fb_id,
                plane.possible_crtcs, plane.count_format_types,
                has_xr24, has_ar24);
            free(formats);
        } else {
            payload_hid_markerf("plane_info_fail id=%u errno=%d",
                plane_id, errno);
        }
    }

    drm_log_compact_properties(fd, "visibility-connector", connector_id,
        DRM_MODE_OBJECT_CONNECTOR, 32);
    drm_log_compact_properties(fd, "visibility-crtc", crtc_id,
        DRM_MODE_OBJECT_CRTC, 32);
    drm_log_compact_properties(fd, "visibility-plane", plane_id,
        DRM_MODE_OBJECT_PLANE, 64);

    result = 0;
    saved_errno = 0;

out:
    snprintf(summary, sizeof(summary),
        "label=%s\nresult=%s\ncard=%s\nerrno=%d\nwaited=%zu\nconnector=%u\ncrtc=%u\nplane=%u\nunblank=%u\n",
        label, result == 0 ? "ok" : "failed", card_path, saved_errno,
        waited, connector_id, crtc_id, plane_id, unblank);
    if (write_payload_output_file(out_path, summary, strlen(summary)) != 0) {
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, errno);
    }

    if (fd >= 0) {
        (void)close(fd);
    }

    kmsgf("event=payload_drm_visibility_done line=%d label=%s result=%s errno=%d out=%s",
        line_number, label, result == 0 ? "ok" : "failed", saved_errno,
        out_path);
    payload_acm_markerf("event=payload_drm_visibility_done label=%s result=%s errno=%d waited=%zu",
        label, result == 0 ? "ok" : "failed", saved_errno, waited);
    payload_hid_markerf("vis_done r=%s err=%d waited=%zu",
        result == 0 ? "ok" : "fail", saved_errno, waited);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_visibility_done result=%s errno=%d waited=%zu",
        result == 0 ? "ok" : "failed", saved_errno, waited);
#endif
    return result;
}

// @ref LLP 0120#d3-display-up-per-lane - keep HID-safe plane format/private-property evidence small enough to complete before the payload timeout.
static int cmd_drm_plane_props_diag(int line_number, char **argv) {
    const char *label = argv[0];
    const char *card_path = argv[1];
    const char *out_path = argv[3];
    size_t wait_seconds;
    size_t waited;
    uint32_t plane_id;
    int fd = -1;
    int result = -1;
    int saved_errno = 0;
    char summary[512];

    if (parse_size(argv[2], &wait_seconds, 120) != 0 ||
            parse_u32(argv[4], &plane_id) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=drm-plane-props-diag",
            line_number);
        return -1;
    }

    kmsgf("event=payload_drm_plane_props_begin line=%d label=%s card=%s wait=%zu plane=%u",
        line_number, label, card_path, wait_seconds, plane_id);
    payload_acm_markerf("event=payload_drm_plane_props_begin label=%s wait=%zu plane=%u",
        label, wait_seconds, plane_id);
    payload_hid_markerf("plane_props_begin p=%u wait=%zu",
        plane_id, wait_seconds);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_plane_props_begin label=%s wait=%zu plane=%u",
        label, wait_seconds, plane_id);
#endif

    for (waited = 0; waited <= wait_seconds; waited++) {
        struct drm_mode_get_plane plane;
        uint32_t *formats = 0;

        (void)drm_try_create_card_node(card_path);
        fd = open(card_path, O_RDWR | O_CLOEXEC);
        if (fd >= 0) {
            if (drm_set_client_cap(fd, DRM_CLIENT_CAP_ATOMIC, 1) == 0 &&
                    drm_set_client_cap(fd, DRM_CLIENT_CAP_UNIVERSAL_PLANES, 1) == 0 &&
                    drm_load_plane(fd, plane_id, &plane, &formats) == 0) {
                free(formats);
                break;
            }
            saved_errno = errno;
            free(formats);
            (void)close(fd);
            fd = -1;
        } else {
            saved_errno = errno;
        }
        if (waited < wait_seconds) {
            sleep(1);
        }
    }
    if (fd < 0) {
        goto out;
    }

    {
        struct drm_mode_get_plane plane;
        uint32_t *formats = 0;
        uint32_t i;
        int has_xr24 = 0;
        int has_ar24 = 0;

        if (drm_load_plane(fd, plane_id, &plane, &formats) == 0) {
            for (i = 0; i < plane.count_format_types; i++) {
                if (formats[i] == DRM_FORMAT_XRGB8888) {
                    has_xr24 = 1;
                } else if (formats[i] == DRM_FORMAT_ARGB8888) {
                    has_ar24 = 1;
                }
            }
            kmsgf("event=payload_drm_plane_props_info line=%d label=%s plane=%u crtc=%u fb=%u possible=0x%x formats=%u xr24=%d ar24=%d",
                line_number, label, plane.plane_id, plane.crtc_id,
                plane.fb_id, plane.possible_crtcs, plane.count_format_types,
                has_xr24, has_ar24);
            payload_acm_markerf("event=payload_drm_plane_props_info label=%s plane=%u crtc=%u fb=%u poss=0x%x formats=%u xr24=%d ar24=%d",
                label, plane.plane_id, plane.crtc_id, plane.fb_id,
                plane.possible_crtcs, plane.count_format_types, has_xr24,
                has_ar24);
            payload_hid_markerf("pl_info id=%u c=%u fb=%u poss=0x%x n=%u xr=%d ar=%d",
                plane.plane_id, plane.crtc_id, plane.fb_id,
                plane.possible_crtcs, plane.count_format_types, has_xr24,
                has_ar24);
            drm_log_plane_formats(plane_id, formats, plane.count_format_types, 16);
            free(formats);
        } else {
            saved_errno = errno;
            payload_hid_markerf("plane_info_fail id=%u errno=%d",
                plane_id, saved_errno);
            goto out;
        }
    }

    drm_log_compact_properties(fd, "plane-props", plane_id,
        DRM_MODE_OBJECT_PLANE, 96);
    result = 0;
    saved_errno = 0;

out:
    snprintf(summary, sizeof(summary),
        "label=%s\nresult=%s\ncard=%s\nerrno=%d\nwaited=%zu\nplane=%u\n",
        label, result == 0 ? "ok" : "failed", card_path, saved_errno,
        waited, plane_id);
    if (write_payload_output_file(out_path, summary, strlen(summary)) != 0) {
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, errno);
    }
    if (fd >= 0) {
        (void)close(fd);
    }

    kmsgf("event=payload_drm_plane_props_done line=%d label=%s result=%s errno=%d out=%s",
        line_number, label, result == 0 ? "ok" : "failed", saved_errno,
        out_path);
    payload_acm_markerf("event=payload_drm_plane_props_done label=%s result=%s errno=%d waited=%zu",
        label, result == 0 ? "ok" : "failed", saved_errno, waited);
    payload_hid_markerf("plane_props_done r=%s err=%d waited=%zu",
        result == 0 ? "ok" : "fail", saved_errno, waited);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_plane_props_done label=%s result=%s errno=%d waited=%zu",
        label, result == 0 ? "ok" : "failed", saved_errno, waited);
#endif
    return result;
}

// @ref LLP 0120#d3-display-up-per-lane - compact latch check for the known connector/CRTC/plane tuple.
static int cmd_drm_core_state(int line_number, char **argv) {
    const char *label = argv[0];
    const char *card_path = argv[1];
    const char *out_path = argv[3];
    size_t wait_seconds;
    size_t waited;
    uint32_t connector_id;
    uint32_t crtc_id;
    uint32_t plane_id;
    int fd = -1;
    int result = -1;
    int saved_errno = 0;
    char summary[512];

    if (parse_size(argv[2], &wait_seconds, 120) != 0 ||
            parse_u32(argv[4], &connector_id) != 0 ||
            parse_u32(argv[5], &crtc_id) != 0 ||
            parse_u32(argv[6], &plane_id) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=drm-core-state",
            line_number);
        return -1;
    }

    kmsgf("event=payload_drm_core_state_begin line=%d label=%s card=%s wait=%zu conn=%u crtc=%u plane=%u",
        line_number, label, card_path, wait_seconds, connector_id, crtc_id,
        plane_id);
    payload_acm_markerf("event=payload_drm_core_state_begin label=%s wait=%zu conn=%u crtc=%u plane=%u",
        label, wait_seconds, connector_id, crtc_id, plane_id);
    payload_hid_markerf("core_begin label=%s conn=%u crtc=%u plane=%u",
        label, connector_id, crtc_id, plane_id);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_core_state_begin label=%s wait=%zu conn=%u crtc=%u plane=%u",
        label, wait_seconds, connector_id, crtc_id, plane_id);
#endif

    for (waited = 0; waited <= wait_seconds; waited++) {
        struct drm_mode_card_res res;
        uint32_t *connectors = 0;
        uint32_t *crtcs = 0;

        (void)drm_try_create_card_node(card_path);
        fd = open(card_path, O_RDWR | O_CLOEXEC);
        if (fd >= 0) {
            if (drm_get_resources(fd, &res, &connectors, &crtcs) == 0 &&
                    res.count_connectors > 0 && res.count_crtcs > 0) {
                free(connectors);
                free(crtcs);
                break;
            }
            free(connectors);
            free(crtcs);
            (void)close(fd);
            fd = -1;
        }
        if (waited < wait_seconds) {
            sleep(1);
        }
    }
    if (fd < 0) {
        saved_errno = errno;
        goto out;
    }

#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_core_state_step label=%s step=open waited=%zu",
        label, waited);
#endif
    sleep(1);

    if (drm_set_client_cap(fd, DRM_CLIENT_CAP_ATOMIC, 1) != 0 ||
            drm_set_client_cap(fd, DRM_CLIENT_CAP_UNIVERSAL_PLANES, 1) != 0) {
        saved_errno = errno;
        goto out;
    }

#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_core_state_step label=%s step=read",
        label);
#endif
    drm_log_core_state(fd, label, connector_id, crtc_id, plane_id);
    result = 0;
    saved_errno = 0;

out:
    snprintf(summary, sizeof(summary),
        "label=%s\nresult=%s\ncard=%s\nerrno=%d\nwaited=%zu\nconnector=%u\ncrtc=%u\nplane=%u\n",
        label, result == 0 ? "ok" : "failed", card_path, saved_errno,
        waited, connector_id, crtc_id, plane_id);
    if (write_payload_output_file(out_path, summary, strlen(summary)) != 0) {
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, errno);
    }

    if (fd >= 0) {
        (void)close(fd);
    }
    kmsgf("event=payload_drm_core_state_done line=%d label=%s result=%s errno=%d out=%s",
        line_number, label, result == 0 ? "ok" : "failed", saved_errno,
        out_path);
    payload_acm_markerf("event=payload_drm_core_state_done label=%s result=%s errno=%d waited=%zu",
        label, result == 0 ? "ok" : "failed", saved_errno, waited);
    payload_hid_markerf("core_done label=%s result=%s errno=%d",
        label, result == 0 ? "ok" : "failed", saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_core_state_done label=%s result=%s errno=%d",
        label, result == 0 ? "ok" : "failed", saved_errno);
#endif
    return result;
}

// @ref LLP 0120#d3-display-up-per-lane - targeted nonblocking KMS commit after connector 62 validation
static int cmd_drm_target_smoke(int line_number, int argc, char **argv) {
    const char *label = argv[0];
    const char *card_path = argv[1];
    const char *out_path = argv[4];
    const char *step = "start";
    const char *method = "none";
    size_t wait_seconds;
    size_t hold_seconds;
    size_t waited;
    uint32_t connector_id;
    uint32_t crtc_id;
    uint32_t plane_id;
    uint32_t width;
    uint32_t height;
    uint32_t mode_index = 0;
    uint32_t encoder_id = 0;
    uint32_t pre_null_mode_index = 0;
    uint32_t pre_null_encoder_id = 0;
    uint32_t fb_id = 0;
    uint32_t *connectors = 0;
    uint32_t *crtcs = 0;
    int fd = -1;
    int result = -1;
    int saved_errno = 0;
    int skip_buffer_destroy = 0;
    int child_pending = 0;
    int post_diag = 0;
    int post_min = 0;
    int post_debugfs = 0;
    int post_debugfs_mini = 0;
    int post_debugfs_cmd_dma = 0;
    int child_core_observe = 0;
    int foreground_commit = 0;
    int foreground_dcs_brightness = 0;
    int foreground_raw_dcs_brightness = 0;
    int foreground_refresh120 = 0;
    int foreground_vidon_sequence = 0;
    int foreground_vblank_sampling = 0;
    int foreground_rail_telemetry = 0;
    int animate_framebuffer = 0;
    int atomic_repaint_pump = 0;
    int keyboard_observe = 0;
    int keyboard_usb_diag = 0;
    int keyboard_observe_early = 0;
    int keyboard_observe_precommit = 0;
    int keyboard_observe_repaint = 1;
    int keyboard_durable_markers = 1;
    unsigned int keyboard_host_force_delay_seconds = 0;
    int keyboard_host_action = EXPOSE_KEYBOARD_HOST_ACTION_ALL;
    int real_nonblock = 1;
    int keep_pmsg_detail = 0;
    uint32_t fb_format = DRM_FORMAT_XRGB8888;
    const char *target_option = "none";
    int previous_pmsg_property_markers = g_drm_pmsg_property_markers_enabled;
    int previous_pmsg_atomic_detail_markers = g_drm_pmsg_atomic_detail_markers_enabled;
    struct drm_atomic_target_options target_options;
    struct drm_mode_card_res res;
    struct drm_mode_modeinfo mode;
    struct drm_mode_modeinfo pre_null_mode;
    struct drm_mode_create_dumb dumb;
    struct drm_mode_create_dumb repaint_dumb;
    struct drm_vblank_hold_sampler vblank_sampler;
    void *map = MAP_FAILED;
    void *repaint_map = MAP_FAILED;
    uint32_t repaint_fb_id = 0;
    char fb_method[16];
    char repaint_fb_method[16];
    char fb_format_name[5];
    char summary[4096];
    unsigned int animate_tick = 0;

    memset(&res, 0, sizeof(res));
    memset(&mode, 0, sizeof(mode));
    memset(&pre_null_mode, 0, sizeof(pre_null_mode));
    memset(&dumb, 0, sizeof(dumb));
    memset(&repaint_dumb, 0, sizeof(repaint_dumb));
    memset(&target_options, 0, sizeof(target_options));
    memset(&vblank_sampler, 0, sizeof(vblank_sampler));
    fb_method[0] = '\0';
    repaint_fb_method[0] = '\0';
    drm_format_name(DRM_FORMAT_XRGB8888, fb_format_name);

    if (parse_size(argv[2], &wait_seconds, 120) != 0 ||
            parse_size(argv[3], &hold_seconds, 7200) != 0 ||
            parse_u32(argv[5], &connector_id) != 0 ||
            parse_u32(argv[6], &crtc_id) != 0 ||
            parse_u32(argv[7], &plane_id) != 0 ||
            parse_u32(argv[8], &width) != 0 ||
            parse_u32(argv[9], &height) != 0 ||
            width == 0 || height == 0) {
        kmsgf("event=payload_arg_failed line=%d command=drm-target-smoke", line_number);
        return -1;
    }
    if (argc == 11) {
        target_option = argv[10];
        if (strcmp(argv[10], "postdiag") == 0) {
            post_diag = 1;
        } else if (strcmp(argv[10], "postmin") == 0 ||
                strcmp(argv[10], "minpost") == 0) {
            post_min = 1;
        } else if (strcmp(argv[10], "postdebugfs") == 0 ||
                strcmp(argv[10], "postsde") == 0 ||
                strcmp(argv[10], "postmin-debugfs") == 0) {
            post_min = 1;
            post_debugfs = 1;
        } else if (strcmp(argv[10], "postdebugfs-mini") == 0 ||
                strcmp(argv[10], "postsde-mini") == 0 ||
                strcmp(argv[10], "postdsi0") == 0) {
            post_debugfs = 1;
            post_debugfs_mini = 1;
        } else if (strcmp(argv[10], "postdebugfs-cmd-dma") == 0 ||
                strcmp(argv[10], "postcmdma") == 0) {
            post_min = 1;
            post_debugfs_cmd_dma = 1;
        } else if (strcmp(argv[10], "ft-posted-cmd-dma") == 0 ||
                strcmp(argv[10], "frame-trigger-posted-start-cmd-dma") == 0) {
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            target_options.set_frame_trigger_mode = 1;
            target_options.frame_trigger_mode = 2;
        } else if (strcmp(argv[10], "ft-serialize-cmd-dma") == 0 ||
                strcmp(argv[10], "frame-trigger-serialize-cmd-dma") == 0) {
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            target_options.set_frame_trigger_mode = 1;
            target_options.frame_trigger_mode = 1;
        } else if (strcmp(argv[10], "ft-posted") == 0 ||
                strcmp(argv[10], "frame-trigger-posted-start") == 0) {
            target_options.set_frame_trigger_mode = 1;
            target_options.frame_trigger_mode = 2;
        } else if (strcmp(argv[10], "ft-serialize") == 0 ||
                strcmp(argv[10], "frame-trigger-serialize") == 0) {
            target_options.set_frame_trigger_mode = 1;
            target_options.frame_trigger_mode = 1;
        } else if (strcmp(argv[10], "dsc-enabled-cmd-dma") == 0 ||
                strcmp(argv[10], "dsc-on-cmd-dma") == 0) {
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            target_options.set_dsc_mode = 1;
            target_options.dsc_mode = 1;
        } else if (strcmp(argv[10], "dsc-disabled-cmd-dma") == 0 ||
                strcmp(argv[10], "dsc-off-cmd-dma") == 0) {
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            target_options.set_dsc_mode = 1;
            target_options.dsc_mode = 2;
        } else if (strcmp(argv[10], "dsc-enabled-ft-posted-cmd-dma") == 0) {
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            target_options.set_dsc_mode = 1;
            target_options.dsc_mode = 1;
            target_options.set_frame_trigger_mode = 1;
            target_options.frame_trigger_mode = 2;
        } else if (strcmp(argv[10], "dsc-enabled-ft-serialize-cmd-dma") == 0) {
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            target_options.set_dsc_mode = 1;
            target_options.dsc_mode = 1;
            target_options.set_frame_trigger_mode = 1;
            target_options.frame_trigger_mode = 1;
        } else if (strcmp(argv[10], "topology-reserve-lock-cmd-dma") == 0 ||
                strcmp(argv[10], "top-reserve-lock-cmd-dma") == 0) {
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            target_options.set_topology_control = 1;
            target_options.topology_control = 1;
        } else if (strcmp(argv[10], "topology-reserve-clear-cmd-dma") == 0 ||
                strcmp(argv[10], "top-reserve-clear-cmd-dma") == 0) {
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            target_options.set_topology_control = 1;
            target_options.topology_control = 2;
        } else if (strcmp(argv[10], "no-modeset-current-cmd-dma") == 0 ||
                strcmp(argv[10], "current-no-modeset-cmd-dma") == 0 ||
                strcmp(argv[10], "no-allow-modeset-cmd-dma") == 0) {
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            target_options.no_allow_modeset = 1;
        } else if (strcmp(argv[10], "pre-null-commit-cmd-dma") == 0 ||
                strcmp(argv[10], "sdm-null-commit-cmd-dma") == 0 ||
                strcmp(argv[10], "stock-null-commit-cmd-dma") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - stock SDM logs HWDeviceDRM::NullCommit before powering the RM panel on.
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            target_options.pre_null_commit = 1;
        } else if (strcmp(argv[10], "pre-null-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "sdm-null-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "stock-null-brightness-16383-postmin") == 0) {
            post_min = 1;
            target_options.pre_null_commit = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "pre-null-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "sdm-null-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "stock-null-brightness-16383-cmd-dma") == 0) {
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            target_options.pre_null_commit = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "pre-null-wait-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "sdm-null-wait-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "stock-null-wait-brightness-16383-cmd-dma") == 0) {
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            target_options.pre_null_commit = 1;
            target_options.pre_null_event_read = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "stock-poweron-fences-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "sdm-poweron-fences-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "pre-null-fences-brightness-16383-cmd-dma") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - stock SDM PowerOn attaches OUT_FENCE_PTR/RETIRE_FENCE around NullCommit before layer composition.
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            target_options.pre_null_commit = 1;
            target_options.pre_null_event_read = 1;
            target_options.set_stock_poweron_fences = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "pre-null-demura-clone-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "stock-demura-clone-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "sdm-demura-clone-brightness-16383-cmd-dma") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - DEMURA_PANEL_ID clone is a retained negative control for immutable panel-feature writes.
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            target_options.pre_null_commit = 1;
            target_options.pre_null_event_read = 1;
            target_options.set_stock_poweron_fences = 1;
            target_options.set_demura_panel_id_clone = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "demura-clone-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "panel-demura-clone-brightness-16383-postmin") == 0) {
            post_min = 1;
            target_options.set_demura_panel_id_clone = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "pre-null-ab24-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "sdm-null-ab24-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "stock-null-ab24-brightness-16383-cmd-dma") == 0) {
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.pre_null_commit = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "pre-null-wait-ab24-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "sdm-null-wait-ab24-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "stock-null-wait-ab24-brightness-16383-cmd-dma") == 0) {
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.pre_null_commit = 1;
            target_options.pre_null_event_read = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "pre-null-wait-ab24-autorefresh1-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "sdm-null-wait-ab24-autorefresh1-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "stock-null-wait-ab24-autorefresh1-brightness-16383-cmd-dma") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - vendor SDE strings name cmd_self_refresh/autorefresh, so test it only in the stock-like AB24/null path.
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.pre_null_commit = 1;
            target_options.pre_null_event_read = 1;
            target_options.set_autorefresh = 1;
            target_options.autorefresh = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "pre-null-wait-ab24-idlepc-disable-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "sdm-null-wait-ab24-idlepc-disable-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "stock-null-wait-ab24-idlepc-disable-brightness-16383-cmd-dma") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - stock SDM exposes CRTC idle_pc_state, so test disable on the same stock-like AB24/null path.
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.pre_null_commit = 1;
            target_options.pre_null_event_read = 1;
            target_options.set_crtc_idle_pc_state = 1;
            target_options.crtc_idle_pc_state = 2;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "pre-null-wait-ab24-idlepc-disable-child-core-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "sdm-null-wait-ab24-idlepc-disable-child-core-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "stock-null-wait-ab24-idlepc-disable-child-core-brightness-16383-cmd-dma") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - same-fd child samples distinguish real RM idle from foreground reader artifacts.
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            child_core_observe = 1;
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.pre_null_commit = 1;
            target_options.pre_null_event_read = 1;
            target_options.set_crtc_idle_pc_state = 1;
            target_options.crtc_idle_pc_state = 2;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "pre-null-allplanes-wait-ab24-idlepc-disable-lp-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "sdm-null-allplanes-wait-ab24-idlepc-disable-lp-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "stock-null-allplanes-wait-ab24-idlepc-disable-lp-brightness-16383-cmd-dma") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - libsdedrm validates/commits after UnsetUnusedResources, so mirror that all-plane null prune.
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            child_core_observe = 1;
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.pre_null_commit = 1;
            target_options.pre_null_event_read = 1;
            target_options.pre_null_unset_all_planes = 1;
            target_options.set_stock_poweron_fences = 1;
            target_options.set_lp = 1;
            target_options.lp = 0;
            target_options.set_crtc_idle_pc_state = 1;
            target_options.crtc_idle_pc_state = 2;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "pre-null-allplanes-foreground-ab24-idlepc-disable-lp-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "sdm-null-allplanes-foreground-ab24-idlepc-disable-lp-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "stock-null-allplanes-foreground-ab24-idlepc-disable-lp-brightness-16383-cmd-dma") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - keep the committing DRM fd open while sampling the all-plane null-prune target.
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            foreground_commit = 1;
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.pre_null_commit = 1;
            target_options.pre_null_event_read = 1;
            target_options.pre_null_unset_all_planes = 1;
            target_options.set_stock_poweron_fences = 1;
            target_options.set_lp = 1;
            target_options.lp = 0;
            target_options.set_crtc_idle_pc_state = 1;
            target_options.crtc_idle_pc_state = 2;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "pre-null-allplanes-foreground-animate-ab24-idlepc-disable-lp-msm-events-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "sdm-null-allplanes-foreground-animate-ab24-idlepc-disable-lp-msm-events-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "stock-null-allplanes-foreground-animate-ab24-idlepc-disable-lp-msm-events-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "silver-rainbow-animate-msm-events") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - Silver's transient rainbow sighting needs same-fd moving scanout proof, not another static KMS tuple.
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            foreground_commit = 1;
            animate_framebuffer = 1;
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.pre_null_commit = 1;
            target_options.pre_null_event_read = 1;
            target_options.pre_null_unset_all_planes = 1;
            target_options.set_stock_poweron_fences = 1;
            target_options.set_lp = 1;
            target_options.lp = 0;
            target_options.set_crtc_idle_pc_state = 1;
            target_options.crtc_idle_pc_state = 2;
            target_options.register_msm_events = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "pre-null-allplanes-foreground-atomic-repaint-ab24-idlepc-disable-lp-msm-events-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "sdm-null-allplanes-foreground-atomic-repaint-ab24-idlepc-disable-lp-msm-events-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "stock-null-allplanes-foreground-atomic-repaint-ab24-idlepc-disable-lp-msm-events-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "silver-rainbow-atomic-repaint") == 0 ||
                strcmp(argv[10], "silver-rainbow-atomic-repaint-dcs-brightness") == 0 ||
                strcmp(argv[10], "silver-rainbow-atomic-repaint-dcs") == 0 ||
                strcmp(argv[10], "silver-rainbow-atomic-repaint-raw-dcs") == 0 ||
                strcmp(argv[10], "silver-rainbow-keyboard-observe") == 0 ||
                strcmp(argv[10], "silver-rainbow-keyboard-usbdiag") == 0 ||
                strcmp(argv[10], "silver-rainbow-keyboard-usbdiag-display-first") == 0 ||
                strcmp(argv[10], "silver-rainbow-keyboard-usbdiag-early-loop") == 0 ||
                strcmp(argv[10], "silver-rainbow-keyboard-hostdiag-early-loop") == 0 ||
                strcmp(argv[10], "silver-rainbow-keyboard-hostdiag-precommit-loop") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - transient rainbow now needs real FB_ID flips, not mmap-only redraws.
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            foreground_commit = 1;
            animate_framebuffer = 1;
            atomic_repaint_pump = 1;
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.pre_null_commit = 1;
            target_options.pre_null_event_read = 1;
            target_options.pre_null_unset_all_planes = 1;
            target_options.set_stock_poweron_fences = 1;
            target_options.set_lp = 1;
            target_options.lp = 0;
            target_options.set_crtc_idle_pc_state = 1;
            target_options.crtc_idle_pc_state = 2;
            target_options.register_msm_events = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
            if (strcmp(argv[10], "silver-rainbow-atomic-repaint-dcs-brightness") == 0 ||
                    strcmp(argv[10], "silver-rainbow-atomic-repaint-dcs") == 0) {
                foreground_dcs_brightness = 1;
            }
            if (strcmp(argv[10], "silver-rainbow-atomic-repaint-raw-dcs") == 0) {
                foreground_dcs_brightness = 1;
                foreground_raw_dcs_brightness = 1;
            }
            if (strcmp(argv[10], "silver-rainbow-keyboard-observe") == 0) {
                keyboard_observe = 1;
            }
            if (strcmp(argv[10], "silver-rainbow-keyboard-usbdiag") == 0 ||
                    strcmp(argv[10], "silver-rainbow-keyboard-usbdiag-display-first") == 0 ||
                    strcmp(argv[10], "silver-rainbow-keyboard-usbdiag-early-loop") == 0 ||
                    strcmp(argv[10], "silver-rainbow-keyboard-hostdiag-early-loop") == 0 ||
                    strcmp(argv[10], "silver-rainbow-keyboard-hostdiag-precommit-loop") == 0) {
                keyboard_observe = 1;
                keyboard_usb_diag = 1;
            }
            if (strcmp(argv[10], "silver-rainbow-keyboard-usbdiag-display-first") == 0 ||
                    strcmp(argv[10], "silver-rainbow-keyboard-usbdiag-early-loop") == 0) {
                keyboard_host_force_delay_seconds = 30;
            }
            if (strcmp(argv[10], "silver-rainbow-keyboard-hostdiag-early-loop") == 0) {
                keyboard_host_force_delay_seconds = 10;
            }
            if (strcmp(argv[10], "silver-rainbow-keyboard-hostdiag-precommit-loop") == 0) {
                keyboard_host_force_delay_seconds = 10;
                keyboard_observe_precommit = 1;
                keyboard_observe_repaint = 0;
                atomic_repaint_pump = 0;
            }
            if (strcmp(argv[10], "silver-rainbow-keyboard-usbdiag-early-loop") == 0 ||
                    strcmp(argv[10], "silver-rainbow-keyboard-hostdiag-early-loop") == 0) {
                keyboard_observe_early = 1;
            }
        } else if (strcmp(argv[10], "panel-feature-diagnostic-real") == 0 ||
                strcmp(argv[10], "stock-panel-feature-diagnostic-real") == 0 ||
                strcmp(argv[10], "pre-null-allplanes-real-ab24-idlepc-disable-lp-brightness-16383-cmd-dma") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - 085 proved this source-shaped panel path under TEST_ONLY; now commit the same property set.
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            keep_pmsg_detail = 1;
            foreground_commit = 1;
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.pre_null_commit = 1;
            target_options.pre_null_unset_all_planes = 1;
            target_options.set_lp = 1;
            target_options.lp = 0;
            target_options.set_crtc_idle_pc_state = 1;
            target_options.crtc_idle_pc_state = 2;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "panel-feature-real-compact") == 0 ||
                strcmp(argv[10], "stock-panel-feature-real-compact") == 0 ||
                strcmp(argv[10], "pre-null-allplanes-real-compact-ab24-idlepc-disable-lp-brightness-16383") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - repeat the source-shaped real commit with bounded pmsg after 086 overflowed or lost pmsg.
            post_min = 1;
            foreground_commit = 1;
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.pre_null_commit = 1;
            target_options.pre_null_unset_all_planes = 1;
            target_options.set_lp = 1;
            target_options.lp = 0;
            target_options.set_crtc_idle_pc_state = 1;
            target_options.crtc_idle_pc_state = 2;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "panel-feature-real-compact-idlepc-enable") == 0 ||
                strcmp(argv[10], "stock-panel-feature-real-compact-idlepc-enable") == 0 ||
                strcmp(argv[10], "pre-null-allplanes-real-compact-ab24-idlepc-enable-lp-brightness-16383") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - stock HWPeripheralDRM::PowerOn writes idle_pc_state=1 before base PowerOn; test that enum on the compact foreground anchor.
            post_min = 1;
            foreground_commit = 1;
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.pre_null_commit = 1;
            target_options.pre_null_unset_all_planes = 1;
            target_options.set_lp = 1;
            target_options.lp = 0;
            target_options.set_crtc_idle_pc_state = 1;
            target_options.crtc_idle_pc_state = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "pre-null-mode144-target-mode120-stock-poweron-real-compact-ab24-lp-brightness-16383") == 0 ||
                strcmp(argv[10], "stock-mode144-to-120-real-compact") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - stock boot drives RM69260 through 144 Hz then 120 Hz dsi_display_set_mode/refreshrate commands.
            post_min = 1;
            foreground_commit = 1;
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.set_pre_null_mode_vrefresh = 1;
            target_options.pre_null_mode_vrefresh = 144;
            target_options.set_mode_vrefresh = 1;
            target_options.mode_vrefresh = 120;
            target_options.pre_null_commit = 1;
            target_options.pre_null_unset_all_planes = 1;
            target_options.set_lp = 1;
            target_options.lp = 0;
            target_options.set_crtc_idle_pc_state = 1;
            target_options.crtc_idle_pc_state = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "target-mode144-stock-poweron-real-compact-ab24-lp-brightness-16383") == 0 ||
                strcmp(argv[10], "stock-mode144-firstframe-real-compact") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - Silver 108 isolated a 144-to-120 DFPS failure; test 144 Hz as the first real framebuffer mode.
            post_min = 1;
            foreground_commit = 1;
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.set_mode_vrefresh = 1;
            target_options.mode_vrefresh = 144;
            target_options.set_lp = 1;
            target_options.lp = 0;
            target_options.set_crtc_idle_pc_state = 1;
            target_options.crtc_idle_pc_state = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "target-mode120-stock-poweron-real-compact-ab24-lp-brightness-16383") == 0 ||
                strcmp(argv[10], "stock-mode120-firstframe-real-compact") == 0 ||
                strcmp(argv[10], "stock-mode120-firstframe-refresh120-real-compact") == 0 ||
                strcmp(argv[10], "stock-mode120-firstframe-early-wakeup-real-compact") == 0 ||
                strcmp(argv[10], "stock-mode120-firstframe-fence-offsets-real-compact") == 0 ||
                strcmp(argv[10], "stock-mode120-firstframe-syncpoints-real-compact") == 0 ||
                strcmp(argv[10], "stock-mode120-firstframe-hwevents-real-compact") == 0 ||
                strcmp(argv[10], "stock-mode120-firstframe-sdm-events-real-compact") == 0 ||
                strcmp(argv[10], "stock-mode120-firstframe-expected-present-real-compact") == 0 ||
                strcmp(argv[10], "stock-mode120-firstframe-expected-present-early-wakeup-real-compact") == 0 ||
                strcmp(argv[10], "stock-mode120-firstframe-expected-present-early-wakeup-atomic-repaint-real-compact") == 0 ||
                strcmp(argv[10], "stock-mode120-firstframe-bpp24-real-compact") == 0 ||
                strcmp(argv[10], "stock-mode120-firstframe-bpp24-reconfigure-real-compact") == 0 ||
                strcmp(argv[10], "stock-mode120-firstframe-blscale-real-compact") == 0 ||
                strcmp(argv[10], "stock-mode120-firstframe-sv-bl-scale-real-compact") == 0 ||
                strcmp(argv[10], "stock-mode120-firstframe-dimming-enable-real-compact") == 0 ||
                strcmp(argv[10], "stock-mode120-firstframe-dimlayer-clear-real-compact") == 0 ||
                strcmp(argv[10], "stock-mode120-firstframe-plane-meta-real-compact") == 0 ||
                strcmp(argv[10], "stock-mode120-firstframe-vblank-sample-real-compact") == 0 ||
                strcmp(argv[10], "stock-mode120-firstframe-vidon-real-compact") == 0 ||
                strcmp(argv[10], "stock-mode120-firstframe-vidon-brightness-real-compact") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - Silver 109 proved 144 Hz first-frame trips the RM DMS guard; compare the stock default 120 Hz first.
            post_min = 1;
            foreground_commit = 1;
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.set_mode_vrefresh = 1;
            target_options.mode_vrefresh = 120;
            target_options.set_lp = 1;
            target_options.lp = 0;
            target_options.set_crtc_idle_pc_state = 1;
            target_options.crtc_idle_pc_state = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
            if (strcmp(argv[10], "stock-mode120-firstframe-refresh120-real-compact") == 0) {
                // @ref LLP 0120#d3-display-up-per-lane - Clear 128 showed the RC-level DCS refresh write happens after foreground KMS release; keep the write inside the live foreground window.
                foreground_refresh120 = 1;
            }
            if (strcmp(argv[10], "stock-mode120-firstframe-early-wakeup-real-compact") == 0) {
                // @ref LLP 0120#d3-display-up-per-lane - stock HWDeviceDRM::DisplayEarlyWakeUp hits msm_drm ioctl 0x40106485 immediately before the real display wake path.
                target_options.set_msm_display_early_wakeup = 1;
            }
            if (strcmp(argv[10], "stock-mode120-firstframe-expected-present-real-compact") == 0 ||
                    strcmp(argv[10], "stock-mode120-firstframe-expected-present-early-wakeup-real-compact") == 0 ||
                    strcmp(argv[10], "stock-mode120-firstframe-expected-present-early-wakeup-atomic-repaint-real-compact") == 0) {
                // @ref LLP 0120#d3-display-up-per-lane - stock NotifyExpectedPresent uses display/CRTC id plus type 70, not the older connector-only early-EPT probe shape.
                target_options.set_msm_expected_present_hint = 1;
                target_options.msm_expected_present_offset_ms = 80;
                target_options.msm_expected_present_frame_interval_ns = 8333333;
            }
            if (strcmp(argv[10], "stock-mode120-firstframe-expected-present-early-wakeup-real-compact") == 0 ||
                    strcmp(argv[10], "stock-mode120-firstframe-expected-present-early-wakeup-atomic-repaint-real-compact") == 0) {
                target_options.set_msm_display_early_wakeup = 1;
            }
            if (strcmp(argv[10], "stock-mode120-firstframe-expected-present-early-wakeup-atomic-repaint-real-compact") == 0) {
                // @ref LLP 0120#d3-display-up-per-lane - Clear 144 reached one transient frame_count under expected-present plus early wakeup; keep that tuple and add real FB_ID flips during the foreground hold.
                animate_framebuffer = 1;
                atomic_repaint_pump = 1;
                post_debugfs_cmd_dma = 1;
            }
            if (strcmp(argv[10], "stock-mode120-firstframe-bpp24-real-compact") == 0) {
                // @ref LLP 0120#d3-display-up-per-lane - isolate stock bpp_mode=24bpp from the pre-disable/reconfigure approximation after Clear 145 left RM engines off.
                target_options.set_bpp_mode = 1;
                target_options.bpp_mode = 1;
                target_options.set_msm_expected_present_hint = 1;
                target_options.msm_expected_present_offset_ms = 80;
                target_options.msm_expected_present_frame_interval_ns = 8333333;
                target_options.set_msm_display_early_wakeup = 1;
            }
            if (strcmp(argv[10], "stock-mode120-firstframe-bpp24-reconfigure-real-compact") == 0) {
                // @ref LLP 0120#d3-display-up-per-lane - stock DisplayBuiltIn::SetBppMode reaches DRMConnector::SetBppMode, then reconfigures and cycles display state.
                target_options.pre_disable = 1;
                target_options.set_bpp_mode = 1;
                target_options.bpp_mode = 1;
                target_options.set_msm_expected_present_hint = 1;
                target_options.msm_expected_present_offset_ms = 80;
                target_options.msm_expected_present_frame_interval_ns = 8333333;
                target_options.set_msm_display_early_wakeup = 1;
            }
            if (strcmp(argv[10], "stock-mode120-firstframe-blscale-real-compact") == 0) {
                // @ref LLP 0120#d3-display-up-per-lane - historical sibling-property probe; stock SetBLScale op 0x4b / DPPS feature 0xb maps to sv_bl_scale, not bl_scale.
                target_options.set_bl_scale = 1;
                target_options.bl_scale = 1024;
            }
            if (strcmp(argv[10], "stock-mode120-firstframe-sv-bl-scale-real-compact") == 0) {
                // @ref LLP 0120#d3-display-up-per-lane - stock HWPeripheralDRM::SetBLScale uses DRM op 0x4b / DPPS feature 0xb, which maps to connector sv_bl_scale.
                target_options.set_sv_bl_scale = 1;
                target_options.sv_bl_scale = 65535;
            }
            if (strcmp(argv[10], "stock-mode120-firstframe-dimming-enable-real-compact") == 0) {
                // @ref LLP 0120#d3-display-up-per-lane - stock DisplayBase::SetDimmingEnable(1) reaches connector dimming_dyn_ctrl through DRM op 0x49 / PP feature 0x15.
                target_options.set_dimming_dyn_ctrl = 1;
                target_options.dimming_dyn_ctrl = 1;
            }
            if (strcmp(argv[10], "stock-mode120-firstframe-dimlayer-clear-real-compact") == 0) {
                // @ref LLP 0120#d3-display-up-per-lane - stock HWDeviceDRM::AddDimLayerIfNeeded clears CRTC dim_layer_v1 when no dim stage is active.
                target_options.set_crtc_dim_layer_clear = 1;
            }
            if (strcmp(argv[10], "stock-mode120-firstframe-plane-meta-real-compact") == 0) {
                // @ref LLP 0120#d3-display-up-per-lane - stock HWDeviceDRM::SetupAtomic writes neutral plane src_config=0 and input_fence=-1 before optional scaler_v2 blobs.
                target_options.set_plane_src_config = 1;
                target_options.plane_src_config = 0;
                target_options.set_plane_input_fence = 1;
                target_options.plane_input_fence = UINT64_MAX;
            }
            if (strcmp(argv[10], "stock-mode120-firstframe-fence-offsets-real-compact") == 0 ||
                    strcmp(argv[10], "stock-mode120-firstframe-syncpoints-real-compact") == 0) {
                // @ref LLP 0120#d3-display-up-per-lane - stock PowerOn sends SyncPoints through CRTC output_fence_offset before waiting for completion.
                target_options.set_stock_poweron_fences = 1;
                target_options.set_stock_poweron_fence_offsets = 1;
            }
            if (strcmp(argv[10], "stock-mode120-firstframe-hwevents-real-compact") == 0) {
                // @ref LLP 0120#d3-display-up-per-lane - stock SDM HWEventsDRM registers extra CRTC/connector event IDs and queues DRM_WAIT_VBLANK for VSYNC.
                target_options.register_msm_events = 1;
                target_options.register_stock_hw_events = 1;
                target_options.queue_wait_vblank_events = 1;
            }
            if (strcmp(argv[10], "stock-mode120-firstframe-vblank-sample-real-compact") == 0) {
                // @ref LLP 0120#d3-display-up-per-lane - compare the generic sequence with vendor RM/SDE counters while the accepted foreground fd remains live.
                foreground_vblank_sampling = 1;
                vblank_sampler.enabled = 1;
            }
            if (strcmp(argv[10], "stock-mode120-firstframe-sdm-events-real-compact") == 0) {
                // @ref LLP 0120#d3-display-up-per-lane - stock DisplayEventIntfImpl::EnablePPEvent includes the 0x08000011 FrameDone event, which is separate from HWEventsDRM's generic vblank path.
                target_options.register_msm_events = 1;
                target_options.register_sdm_display_events = 1;
                target_options.queue_wait_vblank_events = 1;
            }
            if (strcmp(argv[10], "stock-mode120-firstframe-vidon-real-compact") == 0) {
                // @ref LLP 0120#d3-display-up-per-lane - replay the DT vid-on packets during the same live foreground hold as the 120 Hz first-frame commit.
                foreground_vidon_sequence = 1;
            }
            if (strcmp(argv[10], "stock-mode120-firstframe-vidon-brightness-real-compact") == 0) {
                // @ref LLP 0120#d3-display-up-per-lane - Clear 132 enabled DSI but kept actual_brightness at zero; send brightness after vid-on while the foreground fd is still live.
                foreground_vidon_sequence = 1;
                foreground_dcs_brightness = 1;
            }
        } else if (strcmp(argv[10], "panel-feature-real-compact-dcs-brightness") == 0 ||
                strcmp(argv[10], "stock-panel-feature-real-compact-dcs-brightness") == 0 ||
                strcmp(argv[10], "pre-null-allplanes-real-compact-dcs-brightness-ab24-idlepc-disable-lp-brightness-16383") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - after Silver 102 latched AB24 but kept actual_brightness at zero, issue DCS brightness while the foreground fd is still open.
            post_min = 1;
            foreground_commit = 1;
            foreground_dcs_brightness = 1;
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.pre_null_commit = 1;
            target_options.pre_null_unset_all_planes = 1;
            target_options.set_lp = 1;
            target_options.lp = 0;
            target_options.set_crtc_idle_pc_state = 1;
            target_options.crtc_idle_pc_state = 2;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "panel-feature-reset-in-null-real") == 0 ||
                strcmp(argv[10], "stock-panel-feature-reset-in-null-real") == 0 ||
                strcmp(argv[10], "pre-null-allplanes-panel-reset-real-ab24-idlepc-disable-lp-brightness-16383-cmd-dma") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - place the RM69260 panel-feature resets in the same atomic null commit as MODE_ID/ACTIVE, matching stock SDM more closely than a standalone CRTC commit.
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            keep_pmsg_detail = 1;
            foreground_commit = 1;
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.pre_null_commit = 1;
            target_options.pre_null_unset_all_planes = 1;
            target_options.set_lp = 1;
            target_options.lp = 0;
            target_options.set_crtc_idle_pc_state = 1;
            target_options.crtc_idle_pc_state = 2;
            target_options.set_crtc_panel_feature_reset = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "panel-feature-reset-in-null-real-no-boot-plane") == 0 ||
                strcmp(argv[10], "stock-panel-feature-reset-in-null-real-no-boot-plane") == 0 ||
                strcmp(argv[10], "pre-null-allplanes-panel-reset-no-boot-plane-real-ab24-idlepc-disable-lp-brightness-16383-cmd-dma") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - subset sweep 112 found SDE_DEMURA_BOOT_PLANE_V1 poisons TEST_ONLY; keep the rest of the reset family in the stock-shaped null commit.
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            keep_pmsg_detail = 1;
            foreground_commit = 1;
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.pre_null_commit = 1;
            target_options.pre_null_unset_all_planes = 1;
            target_options.set_lp = 1;
            target_options.lp = 0;
            target_options.set_crtc_idle_pc_state = 1;
            target_options.crtc_idle_pc_state = 2;
            target_options.set_crtc_panel_feature_reset = 1;
            target_options.crtc_panel_feature_reset_mask =
                EXPOSE_RM69260_PANEL_FEATURE_RESET_ALL_MASK & ~(1U << 4);
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "panel-feature-reset-in-null-real-stock-min-fences") == 0 ||
                strcmp(argv[10], "stock-panel-feature-reset-in-null-real-stock-min-fences") == 0 ||
                strcmp(argv[10], "pre-null-allplanes-panel-reset-stock-min-fences-real-ab24-idlepc-disable-lp-brightness-16383-cmd-dma") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - libsdedrm InitObjectProps maps ResetPanelFeatures feature IDs 5 and 8 to SPR_INIT_CFG_V2 and DEMURA_INIT_CFG_V3 on this panel; keep only that pair and restore stock fence waits.
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            keep_pmsg_detail = 1;
            foreground_commit = 1;
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.pre_null_commit = 1;
            target_options.pre_null_event_read = 1;
            target_options.pre_null_unset_all_planes = 1;
            target_options.set_stock_poweron_fences = 1;
            target_options.set_lp = 1;
            target_options.lp = 0;
            target_options.set_crtc_idle_pc_state = 1;
            target_options.crtc_idle_pc_state = 2;
            target_options.set_crtc_panel_feature_reset = 1;
            target_options.crtc_panel_feature_reset_mask = (1U << 0) | (1U << 1);
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "vm-request-state-stock-poweron-real") == 0 ||
                strcmp(argv[10], "stock-vm-request-state-real") == 0 ||
                strcmp(argv[10], "pre-null-allplanes-vmreq1-panel-reset-stock-min-fences-real-ab24-idlepc-disable-lp-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "vm-request-state-nullonly-stock-poweron-real") == 0 ||
                strcmp(argv[10], "vm-request-state-nullonly-stock-poweron-compact") == 0 ||
                strcmp(argv[10], "stock-vm-request-state-nullonly-real") == 0 ||
                strcmp(argv[10], "pre-null-allplanes-vmreq1-nullonly-panel-reset-stock-min-fences-real-ab24-idlepc-disable-lp-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "vm-request-state-target-none-stock-poweron-real") == 0 ||
                strcmp(argv[10], "stock-vm-request-state-target-none-real") == 0 ||
                strcmp(argv[10], "pre-null-allplanes-vmreq1-target-vmreq0-panel-reset-stock-min-fences-real-ab24-idlepc-disable-lp-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "vm-request-state-acquire-nullonly-stock-poweron-real") == 0 ||
                strcmp(argv[10], "vm-request-state-acquire-nullonly-stock-poweron-compact") == 0 ||
                strcmp(argv[10], "stock-vm-request-state-acquire-nullonly-real") == 0 ||
                strcmp(argv[10], "pre-null-allplanes-vmreq2-nullonly-panel-reset-stock-min-fences-real-ab24-idlepc-disable-lp-brightness-16383-cmd-dma") == 0) {
            int set_vm_request_state_on_target =
                strcmp(argv[10], "vm-request-state-nullonly-stock-poweron-real") != 0 &&
                strcmp(argv[10], "vm-request-state-nullonly-stock-poweron-compact") != 0 &&
                strcmp(argv[10], "stock-vm-request-state-nullonly-real") != 0 &&
                strcmp(argv[10], "pre-null-allplanes-vmreq1-nullonly-panel-reset-stock-min-fences-real-ab24-idlepc-disable-lp-brightness-16383-cmd-dma") != 0 &&
                strcmp(argv[10], "vm-request-state-acquire-nullonly-stock-poweron-real") != 0 &&
                strcmp(argv[10], "vm-request-state-acquire-nullonly-stock-poweron-compact") != 0 &&
                strcmp(argv[10], "stock-vm-request-state-acquire-nullonly-real") != 0 &&
                strcmp(argv[10], "pre-null-allplanes-vmreq2-nullonly-panel-reset-stock-min-fences-real-ab24-idlepc-disable-lp-brightness-16383-cmd-dma") != 0;
            uint64_t vm_request_state =
                (strcmp(argv[10], "vm-request-state-acquire-nullonly-stock-poweron-real") == 0 ||
                 strcmp(argv[10], "vm-request-state-acquire-nullonly-stock-poweron-compact") == 0 ||
                 strcmp(argv[10], "stock-vm-request-state-acquire-nullonly-real") == 0 ||
                 strcmp(argv[10], "pre-null-allplanes-vmreq2-nullonly-panel-reset-stock-min-fences-real-ab24-idlepc-disable-lp-brightness-16383-cmd-dma") == 0) ? 2 : 1;
            uint64_t vm_request_state_target =
                (strcmp(argv[10], "vm-request-state-target-none-stock-poweron-real") == 0 ||
                 strcmp(argv[10], "stock-vm-request-state-target-none-real") == 0 ||
                 strcmp(argv[10], "pre-null-allplanes-vmreq1-target-vmreq0-panel-reset-stock-min-fences-real-ab24-idlepc-disable-lp-brightness-16383-cmd-dma") == 0) ? 0 : 1;
            int compact_vm_request_state =
                strcmp(argv[10], "vm-request-state-nullonly-stock-poweron-compact") == 0 ||
                strcmp(argv[10], "vm-request-state-acquire-nullonly-stock-poweron-compact") == 0;
            // @ref LLP 0120#d3-display-up-per-lane - VM-request probes set the named CRTC property; later static decode corrected op 0x3b to idle_pc_state and vm_request_state to op 0x3d.
            post_min = 1;
            post_debugfs_cmd_dma = compact_vm_request_state ? 0 : 1;
            keep_pmsg_detail = compact_vm_request_state ? 0 : 1;
            foreground_commit = 1;
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.pre_null_commit = 1;
            target_options.pre_null_event_read = 1;
            target_options.pre_null_unset_all_planes = 1;
            target_options.set_stock_poweron_fences = 1;
            target_options.set_lp = 1;
            target_options.lp = 0;
            target_options.set_crtc_idle_pc_state = 1;
            target_options.crtc_idle_pc_state = 2;
            target_options.set_crtc_vm_request_state = 1;
            target_options.crtc_vm_request_state = vm_request_state;
            target_options.set_crtc_vm_request_state_on_target =
                set_vm_request_state_on_target;
            target_options.crtc_vm_request_state_target =
                vm_request_state_target;
            target_options.set_crtc_panel_feature_reset = 1;
            target_options.crtc_panel_feature_reset_mask = (1U << 0) | (1U << 1);
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strncmp(argv[10], "panel-feature-reset-in-null-",
                    strlen("panel-feature-reset-in-null-")) == 0 &&
                strstr(argv[10], "-testonly") != 0) {
            const char *suffix = argv[10] +
                strlen("panel-feature-reset-in-null-");
            uint32_t reset_mask = 0;

            if (strcmp(suffix, "spr-init-testonly") == 0) {
                reset_mask = 1U << 0;
            } else if (strcmp(suffix, "demura-init-testonly") == 0) {
                reset_mask = 1U << 1;
            } else if (strcmp(suffix, "demura-cfg0-testonly") == 0) {
                reset_mask = 1U << 2;
            } else if (strcmp(suffix, "rc-mask-testonly") == 0) {
                reset_mask = 1U << 3;
            } else if (strcmp(suffix, "demura-boot-plane-testonly") == 0) {
                reset_mask = 1U << 4;
            } else if (strcmp(suffix, "spr-udc-testonly") == 0) {
                reset_mask = 1U << 5;
            } else if (strcmp(suffix, "demura-backlight-testonly") == 0) {
                reset_mask = 1U << 6;
            } else {
                kmsgf("event=payload_arg_failed line=%d command=drm-target-smoke option=%s",
                    line_number, argv[10]);
                errno = EINVAL;
                return -1;
            }

            // @ref LLP 0120#d3-display-up-per-lane - isolate which panel-feature reset property poisons the stock-shaped null TEST_ONLY request.
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.pre_null_commit = 1;
            target_options.pre_null_test_only = 1;
            target_options.pre_null_unset_all_planes = 1;
            target_options.main_test_only_only = 1;
            target_options.set_lp = 1;
            target_options.lp = 0;
            target_options.set_crtc_idle_pc_state = 1;
            target_options.crtc_idle_pc_state = 2;
            target_options.set_crtc_panel_feature_reset = 1;
            target_options.crtc_panel_feature_reset_mask = reset_mask;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "panel-feature-diagnostic-testonly") == 0 ||
                strcmp(argv[10], "stock-panel-feature-diagnostic-testonly") == 0 ||
                strcmp(argv[10], "pre-null-allplanes-testonly-ab24-idlepc-disable-lp-brightness-16383-cmd-dma") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - keep this source-shaped panel-feature diagnostic non-persistent: TEST_ONLY requests only.
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            keep_pmsg_detail = 1;
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.pre_null_commit = 1;
            target_options.pre_null_test_only = 1;
            target_options.pre_null_unset_all_planes = 1;
            target_options.main_test_only_only = 1;
            target_options.set_lp = 1;
            target_options.lp = 0;
            target_options.set_crtc_idle_pc_state = 1;
            target_options.crtc_idle_pc_state = 2;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "pre-null-wait-ab24-idlepc-disable-child-core-msm-events-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "sdm-null-wait-ab24-idlepc-disable-child-core-msm-events-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "stock-null-wait-ab24-idlepc-disable-child-core-msm-events-brightness-16383-cmd-dma") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - keep vendor MSM event registrations alive on the committing DRM fd to test the retire/vsync notification bridge.
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            child_core_observe = 1;
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.pre_null_commit = 1;
            target_options.pre_null_event_read = 1;
            target_options.set_crtc_idle_pc_state = 1;
            target_options.crtc_idle_pc_state = 2;
            target_options.register_msm_events = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "pre-null-wait-ab24-idlepc-disable-msm-events-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "sdm-null-wait-ab24-idlepc-disable-msm-events-brightness-16383-cmd-dma") == 0 ||
                strcmp(argv[10], "stock-null-wait-ab24-idlepc-disable-msm-events-brightness-16383-cmd-dma") == 0) {
            post_min = 1;
            post_debugfs_cmd_dma = 1;
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.pre_null_commit = 1;
            target_options.pre_null_event_read = 1;
            target_options.set_crtc_idle_pc_state = 1;
            target_options.crtc_idle_pc_state = 2;
            target_options.register_msm_events = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10],
                    "sgm-force-vblank-rail-telemetry-real-compact") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - preserve the Pink-visible
            // commit while the foreground fd keeps it alive for rail samples.
            post_min = 1;
            foreground_commit = 1;
            foreground_rail_telemetry = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "rm-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "connector-brightness-16383-postmin") == 0) {
            post_min = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (parse_mode_refresh_brightness_option(argv[10],
                    &target_options.mode_vrefresh) == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - stock Android/HWC selected the 60 Hz RM config while stage0 had been taking the first 120 Hz mode.
            post_min = 1;
            target_options.set_mode_vrefresh = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "power-on-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "power-mode-on-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "power0-brightness-16383-postmin") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - preserve the closed power_mode probe option for evidence replay.
            post_min = 1;
            target_options.set_power_mode = 1;
            target_options.power_mode = 0;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "dpms-on-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "dpms0-brightness-16383-postmin") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - preserve the rejected DPMS probe option for evidence replay.
            post_min = 1;
            target_options.set_dpms = 1;
            target_options.dpms = 0;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "lp-on-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "lp0-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "sdm-lp-on-brightness-16383-postmin") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - Qualcomm SDM maps connector power-on to LP=0.
            post_min = 1;
            target_options.set_lp = 1;
            target_options.lp = 0;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "autorefresh-1-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "autorefresh-on-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "autorefresh1-brightness-16383-postmin") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - SDM exposes SetAutoRefresh and RM connector 62 has autorefresh.
            post_min = 1;
            target_options.set_autorefresh = 1;
            target_options.autorefresh = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "avr-step-1-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "avr-step-on-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "avr1-brightness-16383-postmin") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - SDM exposes SetAVRStepState and RM connector 62 has avr_step_state.
            post_min = 1;
            target_options.set_avr_step_state = 1;
            target_options.avr_step_state = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (parse_dyn_transfer_brightness_option(argv[10],
                    &target_options.dyn_transfer_time) == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - Silver 064 showed dyn_transfer_time accepts 0..1000000; prefer the per-mode mode_properties value before writing it.
            post_min = 1;
            target_options.set_dyn_transfer_time = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "roi-full-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "full-roi-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "sde-roi-full-brightness-16383-postmin") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - Qualcomm SDE requires connector and CRTC ROI_V1 to be updated together.
            post_min = 1;
            target_options.set_connector_roi_full = 1;
            target_options.set_crtc_roi_full = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "roi-full-dyn0-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "full-roi-dyn0-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "sde-roi-full-dyn0-brightness-16383-postmin") == 0) {
            post_min = 1;
            target_options.set_connector_roi_full = 1;
            target_options.set_crtc_roi_full = 1;
            target_options.set_dyn_transfer_time = 1;
            target_options.dyn_transfer_time = 0;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "roi-full-avr-step-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "full-roi-avr-step-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "sde-roi-full-avr1-brightness-16383-postmin") == 0) {
            post_min = 1;
            target_options.set_connector_roi_full = 1;
            target_options.set_crtc_roi_full = 1;
            target_options.set_avr_step_state = 1;
            target_options.avr_step_state = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "early-ept80-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "msm-early-ept80-brightness-16383-postmin") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - recovered MSM_EARLY_EPT is a pre-real-commit timing hint, not a KMS property.
            post_min = 1;
            target_options.set_msm_early_ept_hint = 1;
            target_options.msm_early_ept_offset_ms = 80;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "frame-data-fb-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "frame-data-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "sde-frame-data-fb-brightness-16383-postmin") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane — source-backed frame_data struct mirrors downstream SDE's copied fb-id array.
            post_min = 1;
            target_options.set_crtc_frame_data_fb = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "idlepc-disable-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "idle-pc-disable-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "crtc-idle-pc-disable-brightness-16383-postmin") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - CRTC idle_pc_state enum exposes disable=2 on corrected RM CRTC 164.
            post_min = 1;
            target_options.set_crtc_idle_pc_state = 1;
            target_options.crtc_idle_pc_state = 2;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "ab24-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "abgr8888-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "stock-ab24-brightness-16383-postmin") == 0) {
            // @ref LLP 0120#d3-display-up-per-lane - stock SurfaceFlinger reports AB24 for the framebuffer surface.
            post_min = 1;
            fb_format = DRM_FORMAT_ABGR8888;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "xb24-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "xbgr8888-brightness-16383-postmin") == 0) {
            post_min = 1;
            fb_format = DRM_FORMAT_XBGR8888;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "ar24-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "argb8888-brightness-16383-postmin") == 0) {
            post_min = 1;
            fb_format = DRM_FORMAT_ARGB8888;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "predisable-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "pre-disable-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "offon-brightness-16383-postmin") == 0) {
            post_min = 1;
            target_options.pre_disable = 1;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "blocking-real-postmin") == 0 ||
                strcmp(argv[10], "real-blocking-postmin") == 0) {
            post_min = 1;
            real_nonblock = 0;
        } else if (strcmp(argv[10], "blocking-real-brightness-16383-postmin") == 0 ||
                strcmp(argv[10], "real-blocking-brightness-16383-postmin") == 0) {
            post_min = 1;
            real_nonblock = 0;
            target_options.set_brightness = 1;
            target_options.brightness = 16383;
        } else if (strcmp(argv[10], "keyboard-observe") == 0 ||
                strcmp(argv[10], "kbd-observe") == 0 ||
                strcmp(argv[10], "evdev-keyboard-observe") == 0) {
            keyboard_observe = 1;
            post_min = 1;
        } else if (strcmp(argv[10], "keyboard-usbdiag") == 0 ||
                strcmp(argv[10], "kbd-usbdiag") == 0 ||
                strcmp(argv[10], "evdev-keyboard-usbdiag") == 0) {
            keyboard_observe = 1;
            keyboard_usb_diag = 1;
            post_min = 1;
        } else if (strcmp(argv[10], "keyboard-observe-display-first") == 0 ||
                strcmp(argv[10], "kbd-observe-display-first") == 0 ||
                strcmp(argv[10], "evdev-keyboard-observe-display-first") == 0) {
            keyboard_observe = 1;
            keyboard_host_force_delay_seconds = 8;
            post_min = 1;
        } else if (strcmp(argv[10], "keyboard-usbdiag-display-first") == 0 ||
                strcmp(argv[10], "kbd-usbdiag-display-first") == 0 ||
                strcmp(argv[10], "evdev-keyboard-usbdiag-display-first") == 0 ||
                strcmp(argv[10], "keyboard-usbdiag-early-loop") == 0 ||
                strcmp(argv[10], "kbd-usbdiag-early-loop") == 0 ||
                strcmp(argv[10], "evdev-keyboard-usbdiag-early-loop") == 0 ||
                strcmp(argv[10], "keyboard-hostdiag-early-loop") == 0 ||
                strcmp(argv[10], "kbd-hostdiag-early-loop") == 0 ||
                strcmp(argv[10], "evdev-keyboard-hostdiag-early-loop") == 0 ||
                strcmp(argv[10], "keyboard-hostdiag-precommit-loop") == 0 ||
                strcmp(argv[10], "kbd-hostdiag-precommit-loop") == 0 ||
                strcmp(argv[10], "evdev-keyboard-hostdiag-precommit-loop") == 0 ||
                strcmp(argv[10], "nothing-ssusb-hostdiag-display-first") == 0 ||
                strcmp(argv[10], "keyboard-nothing-ssusb-hostdiag-display-first") == 0 ||
                strcmp(argv[10], "d4-nothing-ssusb-hostdiag-display-first") == 0) {
            keyboard_observe = 1;
            keyboard_usb_diag = 1;
            if (strcmp(argv[10], "nothing-ssusb-hostdiag-display-first") == 0 ||
                    strcmp(argv[10], "keyboard-nothing-ssusb-hostdiag-display-first") == 0 ||
                    strcmp(argv[10], "d4-nothing-ssusb-hostdiag-display-first") == 0) {
                keyboard_host_force_delay_seconds = 10;
                keyboard_host_action = EXPOSE_KEYBOARD_HOST_ACTION_NOTHING_SSUSB;
            } else if (strcmp(argv[10], "keyboard-hostdiag-early-loop") == 0 ||
                    strcmp(argv[10], "kbd-hostdiag-early-loop") == 0 ||
                    strcmp(argv[10], "evdev-keyboard-hostdiag-early-loop") == 0 ||
                    strcmp(argv[10], "keyboard-hostdiag-precommit-loop") == 0 ||
                    strcmp(argv[10], "kbd-hostdiag-precommit-loop") == 0 ||
                    strcmp(argv[10], "evdev-keyboard-hostdiag-precommit-loop") == 0) {
                keyboard_host_force_delay_seconds = 10;
            } else {
                keyboard_host_force_delay_seconds = 30;
            }
            if (strcmp(argv[10], "keyboard-usbdiag-early-loop") == 0 ||
                    strcmp(argv[10], "kbd-usbdiag-early-loop") == 0 ||
                    strcmp(argv[10], "evdev-keyboard-usbdiag-early-loop") == 0 ||
                    strcmp(argv[10], "keyboard-hostdiag-early-loop") == 0 ||
                    strcmp(argv[10], "kbd-hostdiag-early-loop") == 0 ||
                    strcmp(argv[10], "evdev-keyboard-hostdiag-early-loop") == 0) {
                keyboard_observe_early = 1;
            }
            if (strcmp(argv[10], "keyboard-hostdiag-precommit-loop") == 0 ||
                    strcmp(argv[10], "kbd-hostdiag-precommit-loop") == 0 ||
                    strcmp(argv[10], "evdev-keyboard-hostdiag-precommit-loop") == 0) {
                keyboard_observe_precommit = 1;
                keyboard_observe_repaint = 0;
            }
            post_min = 1;
        } else if (strcmp(argv[10], "typec-power-display-first") == 0 ||
                strcmp(argv[10], "keyboard-typec-power-display-first") == 0 ||
                strcmp(argv[10], "pixel-typec-power-display-first") == 0 ||
                strcmp(argv[10], "d4-power-display-first") == 0) {
            keyboard_observe = 1;
            keyboard_usb_diag = 2;
            keyboard_host_force_delay_seconds = 30;
            post_min = 1;
        } else if (strcmp(argv[10], "typec-stock-role-display-first") == 0 ||
                strcmp(argv[10], "keyboard-typec-stock-role-display-first") == 0 ||
                strcmp(argv[10], "pixel-typec-stock-role-display-first") == 0 ||
                strcmp(argv[10], "d4-stock-role-display-first") == 0) {
            keyboard_observe = 1;
            keyboard_usb_diag = 2;
            keyboard_host_force_delay_seconds = 45;
            keyboard_host_action = EXPOSE_KEYBOARD_HOST_ACTION_PIXEL_TYPEC_STOCK;
            post_min = 1;
        } else if (strcmp(argv[10], "direct-role-host-display-first") == 0 ||
                strcmp(argv[10], "keyboard-direct-role-host-display-first") == 0 ||
                strcmp(argv[10], "pixel-direct-role-host-display-first") == 0 ||
                strcmp(argv[10], "d4-direct-role-host-display-first") == 0) {
            // @ref LLP 0130#progress-note-2026-05-02t1308z-pixel-d4-direct-role-switch-write-probe-010-breakthrough
            keyboard_observe = 1;
            keyboard_usb_diag = 2;
            keyboard_host_force_delay_seconds = 30;
            keyboard_host_action = EXPOSE_KEYBOARD_HOST_ACTION_PIXEL_DIRECT_ROLE_HOST;
            post_min = 1;
        } else if (strcmp(argv[10], "typec-ladder-display-first") == 0 ||
                strcmp(argv[10], "keyboard-typec-ladder-display-first") == 0 ||
                strcmp(argv[10], "pixel-typec-ladder-display-first") == 0 ||
                strcmp(argv[10], "d4-typec-ladder-display-first") == 0) {
            keyboard_observe = 1;
            keyboard_usb_diag = 2;
            keyboard_host_force_delay_seconds = 45;
            keyboard_host_action = EXPOSE_KEYBOARD_HOST_ACTION_PIXEL_TYPEC_LADDER;
            post_min = 1;
        } else if (strcmp(argv[10], "typec-ladder-screenonly-display-first") == 0 ||
                strcmp(argv[10], "typec-ladder-no-live-marker-display-first") == 0 ||
                strcmp(argv[10], "keyboard-typec-ladder-screenonly-display-first") == 0 ||
                strcmp(argv[10], "pixel-typec-ladder-screenonly-display-first") == 0 ||
                strcmp(argv[10], "d4-typec-ladder-screenonly-display-first") == 0) {
            // @ref LLP 0116#progress-note-pixel-type-c-ladder-durable-stage0-sink-2026-05-01 - isolate D4 loop progress from live /metadata marker writes.
            keyboard_observe = 1;
            keyboard_usb_diag = 2;
            keyboard_host_force_delay_seconds = 45;
            keyboard_host_action = EXPOSE_KEYBOARD_HOST_ACTION_PIXEL_TYPEC_LADDER;
            keyboard_durable_markers = 0;
            post_min = 1;
        } else if (strcmp(argv[10], "typec-power-observe-display-first") == 0 ||
                strcmp(argv[10], "keyboard-typec-power-observe-display-first") == 0 ||
                strcmp(argv[10], "pixel-typec-power-observe-display-first") == 0 ||
                strcmp(argv[10], "d4-power-observe-display-first") == 0) {
            keyboard_observe = 1;
            keyboard_usb_diag = 2;
            keyboard_host_force_delay_seconds =
                hold_seconds >= (size_t)UINT_MAX ? UINT_MAX :
                (unsigned int)hold_seconds + 1U;
            post_min = 1;
        } else {
            kmsgf("event=payload_arg_failed line=%d command=drm-target-smoke optional=%s",
                line_number, argv[10]);
            return -1;
        }
    }
    drm_format_name(fb_format, fb_format_name);

    kmsgf("event=payload_drm_target_begin line=%d label=%s card=%s wait=%zu hold=%zu conn=%u crtc=%u plane=%u mode=%ux%u mode_refresh_set=%d mode_refresh=%u pre_null_mode_refresh_set=%d pre_null_mode_refresh=%u fmt=%s option=%s post_diag=%d post_min=%d post_debugfs=%d post_debugfs_mini=%d post_debugfs_cmd_dma=%d keyboard_observe=%d keyboard_early=%d keyboard_host_force_delay=%u keyboard_host_action=%d keyboard_durable_markers=%d real_nonblock=%d foreground_dcs=%d frame_pump=%d atomic_repaint=%d keep_pmsg_detail=%d pre_disable=%d pre_null=%d pre_null_test_only=%d main_test_only=%d stock_fences=%d stock_fence_offsets=%d frame_trigger_set=%d frame_trigger_mode=%llu dsc_set=%d dsc_mode=%llu topology_set=%d topology_control=%llu power_set=%d power_mode=%llu dpms_set=%d dpms=%llu lp_set=%d lp=%llu autorefresh_set=%d autorefresh=%llu avr_step_state_set=%d avr_step_state=%llu bl_scale_set=%d bl_scale=%llu sv_bl_scale_set=%d sv_bl_scale=%llu dim_layer_clear=%d idle_pc_state_set=%d idle_pc_state=%llu vm_request_state_set=%d vm_request_state=%llu display_early_wakeup=%d frame_data_set=%d brightness_set=%d brightness=%llu",
        line_number, label, card_path, wait_seconds, hold_seconds,
        connector_id, crtc_id, plane_id, width, height,
        target_options.set_mode_vrefresh, target_options.mode_vrefresh,
        target_options.set_pre_null_mode_vrefresh,
        target_options.pre_null_mode_vrefresh,
        fb_format_name,
        target_option,
        post_diag, post_min, post_debugfs, post_debugfs_mini,
        post_debugfs_cmd_dma, keyboard_observe, keyboard_observe_early,
        keyboard_host_force_delay_seconds, keyboard_host_action,
        keyboard_durable_markers, real_nonblock,
        foreground_dcs_brightness,
        animate_framebuffer,
        atomic_repaint_pump,
        keep_pmsg_detail,
        target_options.pre_disable, target_options.pre_null_commit,
        target_options.pre_null_test_only, target_options.main_test_only_only,
        target_options.set_stock_poweron_fences,
        target_options.set_stock_poweron_fence_offsets,
        target_options.set_frame_trigger_mode,
        (unsigned long long)target_options.frame_trigger_mode,
        target_options.set_dsc_mode,
        (unsigned long long)target_options.dsc_mode,
        target_options.set_topology_control,
        (unsigned long long)target_options.topology_control,
        target_options.set_power_mode,
        (unsigned long long)target_options.power_mode,
        target_options.set_dpms,
        (unsigned long long)target_options.dpms,
        target_options.set_lp,
        (unsigned long long)target_options.lp,
        target_options.set_autorefresh,
        (unsigned long long)target_options.autorefresh,
        target_options.set_avr_step_state,
        (unsigned long long)target_options.avr_step_state,
        target_options.set_bl_scale,
        (unsigned long long)target_options.bl_scale,
        target_options.set_sv_bl_scale,
        (unsigned long long)target_options.sv_bl_scale,
        target_options.set_crtc_dim_layer_clear,
        target_options.set_crtc_idle_pc_state,
        (unsigned long long)target_options.crtc_idle_pc_state,
        target_options.set_crtc_vm_request_state,
        (unsigned long long)target_options.crtc_vm_request_state,
        target_options.set_msm_display_early_wakeup,
        target_options.set_crtc_frame_data_fb,
        target_options.set_brightness,
        (unsigned long long)target_options.brightness);
    if (post_debugfs_mini) {
        payload_hid_markerf("target_begin conn=%u crtc=%u plane=%u mode=%ux%u",
            connector_id, crtc_id, plane_id, width, height);
    }
    if (target_options.set_msm_expected_present_hint) {
        kmsgf("event=payload_drm_target_expected_present_enabled label=%s option=%s offset_ms=%llu interval_ns=%llu",
            label, target_option,
            (unsigned long long)target_options.msm_expected_present_offset_ms,
            (unsigned long long)target_options.msm_expected_present_frame_interval_ns);
        payload_acm_markerf("event=payload_drm_target_expected_present_enabled label=%s offset_ms=%llu interval_ns=%llu",
            label,
            (unsigned long long)target_options.msm_expected_present_offset_ms,
            (unsigned long long)target_options.msm_expected_present_frame_interval_ns);
        payload_hid_markerf("target_expected_present off=%llu int=%llu",
            (unsigned long long)target_options.msm_expected_present_offset_ms,
            (unsigned long long)target_options.msm_expected_present_frame_interval_ns);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_target_expected_present_enabled offset_ms=%llu interval_ns=%llu",
            (unsigned long long)target_options.msm_expected_present_offset_ms,
            (unsigned long long)target_options.msm_expected_present_frame_interval_ns);
#endif
    }
    if (target_options.set_dimming_dyn_ctrl) {
        kmsgf("event=payload_drm_target_dimming_dyn_ctrl_enabled label=%s option=%s value=%llu",
            label, target_option,
            (unsigned long long)target_options.dimming_dyn_ctrl);
        payload_acm_markerf("event=payload_drm_target_dimming_dyn_ctrl_enabled label=%s value=%llu",
            label, (unsigned long long)target_options.dimming_dyn_ctrl);
        payload_hid_markerf("target_dim_dyn val=%llu",
            (unsigned long long)target_options.dimming_dyn_ctrl);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_target_dimming_dyn_ctrl_enabled value=%llu",
            (unsigned long long)target_options.dimming_dyn_ctrl);
#endif
    }
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_target_begin conn=%u crtc=%u plane=%u mode=%ux%u refresh=%d/%u pre_refresh=%d/%u hold=%zu post_diag=%d post_min=%d post_debugfs=%d mini=%d cmd_dma=%d kbd=%d kbd_early=%d kbd_delay=%u kbd_durable=%d real_nb=%d fg_dcs=%d frame_pump=%d atomic_repaint=%d keep_pmsg=%d pre_disable=%d pre_null=%d pre_null_test_only=%d main_test_only=%d stock_fences=%d stock_fence_offsets=%d ft=%d/%llu dsc=%d/%llu top=%d/%llu power=%d/%llu dpms=%d/%llu lp=%d/%llu ar=%d/%llu avr=%d/%llu bl=%d/%llu sv_bl=%d/%llu dim_layer_clear=%d idle_pc=%d/%llu vmreq=%d/%llu early_wakeup=%d frame_data=%d bright=%d/%llu",
        connector_id, crtc_id, plane_id, width, height,
        target_options.set_mode_vrefresh, target_options.mode_vrefresh,
        target_options.set_pre_null_mode_vrefresh,
        target_options.pre_null_mode_vrefresh,
        hold_seconds,
        post_diag, post_min, post_debugfs, post_debugfs_mini,
        post_debugfs_cmd_dma, keyboard_observe, keyboard_observe_early,
        keyboard_host_force_delay_seconds, keyboard_durable_markers,
        real_nonblock,
        foreground_dcs_brightness,
        animate_framebuffer,
        atomic_repaint_pump,
        keep_pmsg_detail,
        target_options.pre_disable, target_options.pre_null_commit,
        target_options.pre_null_test_only, target_options.main_test_only_only,
        target_options.set_stock_poweron_fences,
        target_options.set_stock_poweron_fence_offsets,
        target_options.set_frame_trigger_mode,
        (unsigned long long)target_options.frame_trigger_mode,
        target_options.set_dsc_mode,
        (unsigned long long)target_options.dsc_mode,
        target_options.set_topology_control,
        (unsigned long long)target_options.topology_control,
        target_options.set_power_mode,
        (unsigned long long)target_options.power_mode,
        target_options.set_dpms,
        (unsigned long long)target_options.dpms,
        target_options.set_lp,
        (unsigned long long)target_options.lp,
        target_options.set_autorefresh,
        (unsigned long long)target_options.autorefresh,
        target_options.set_avr_step_state,
        (unsigned long long)target_options.avr_step_state,
        target_options.set_bl_scale,
        (unsigned long long)target_options.bl_scale,
        target_options.set_sv_bl_scale,
        (unsigned long long)target_options.sv_bl_scale,
        target_options.set_crtc_dim_layer_clear,
        target_options.set_crtc_idle_pc_state,
        (unsigned long long)target_options.crtc_idle_pc_state,
        target_options.set_crtc_vm_request_state,
        (unsigned long long)target_options.crtc_vm_request_state,
        target_options.set_msm_display_early_wakeup,
        target_options.set_crtc_frame_data_fb,
        target_options.set_brightness,
        (unsigned long long)target_options.brightness);
#endif
    if (target_options.set_demura_panel_id_clone) {
        kmsgf("event=payload_drm_target_demura_clone_enabled label=%s option=%s",
            label, target_option);
        payload_acm_markerf("event=payload_drm_target_demura_clone_enabled label=%s option=%s",
            label, target_option);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_target_demura_clone_enabled option=%s",
            target_option);
#endif
    }
    if (!keep_pmsg_detail) {
        g_drm_pmsg_property_markers_enabled = 0;
        g_drm_pmsg_atomic_detail_markers_enabled = 0;
    }

    step = "open";
    for (waited = 0; waited <= wait_seconds; waited++) {
        (void)drm_try_create_card_node(card_path);
        fd = open(card_path, O_RDWR | O_CLOEXEC);
        if (fd >= 0) {
            break;
        }
        if (waited < wait_seconds) {
            sleep(1);
        }
    }
    if (fd < 0) {
        saved_errno = errno;
        goto out;
    }

    step = "resources";
    if (drm_get_resources(fd, &res, &connectors, &crtcs) != 0) {
        saved_errno = errno;
        goto out;
    }
    kmsgf("event=payload_drm_target_resources connectors=%u encoders=%u crtcs=%u max=%ux%u",
        res.count_connectors, res.count_encoders, res.count_crtcs,
        res.max_width, res.max_height);
    if (post_debugfs_mini) {
        payload_hid_markerf("target_resources conn=%u crtc_count=%u",
            res.count_connectors, res.count_crtcs);
    }
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    if (post_debugfs_mini) {
        pmsg_markerf("event=payload_drm_target_step step=resources_done connectors=%u crtcs=%u",
            res.count_connectors, res.count_crtcs);
    } else {
        pmsg_markerf("event=payload_drm_target_resources connectors=%u encoders=%u crtcs=%u",
            res.count_connectors, res.count_encoders, res.count_crtcs);
    }
#endif
    if (!post_debugfs_mini) {
        drm_log_crtcs(fd, crtcs, res.count_crtcs);
    }

    step = "atomic_cap";
    if (drm_set_client_cap(fd, DRM_CLIENT_CAP_ATOMIC, 1) != 0 ||
            drm_set_client_cap(fd, DRM_CLIENT_CAP_UNIVERSAL_PLANES, 1) != 0) {
        saved_errno = errno;
        goto out;
    }

    step = "mode";
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_target_step step=mode conn=%u target=%ux%u",
        connector_id, width, height);
#endif
    if (drm_find_target_mode(fd, connector_id, width, height,
                target_options.set_mode_vrefresh ?
                    target_options.mode_vrefresh : 0,
                &mode, &mode_index, &encoder_id) != 0) {
        saved_errno = errno;
        goto out;
    }
    pre_null_mode = mode;
    pre_null_mode_index = mode_index;
    pre_null_encoder_id = encoder_id;
    if (target_options.set_pre_null_mode_vrefresh) {
        step = "pre_null_mode";
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_target_step step=pre_null_mode refresh=%u",
            target_options.pre_null_mode_vrefresh);
#endif
        if (drm_find_target_mode(fd, connector_id, width, height,
                    target_options.pre_null_mode_vrefresh,
                    &pre_null_mode, &pre_null_mode_index,
                    &pre_null_encoder_id) != 0) {
            saved_errno = errno;
            goto out;
        }
        kmsgf("event=payload_drm_pre_null_mode_selected conn=%u index=%u encoder=%u mode=%ux%u name=%s refresh=%u target_refresh=%u target_index=%u target_encoder=%u target_name=%s target_refresh_actual=%u",
            connector_id, pre_null_mode_index, pre_null_encoder_id,
            pre_null_mode.hdisplay, pre_null_mode.vdisplay,
            pre_null_mode.name, pre_null_mode.vrefresh,
            target_options.pre_null_mode_vrefresh, mode_index, encoder_id,
            mode.name, mode.vrefresh);
        payload_acm_markerf("event=payload_drm_pre_null_mode_selected conn=%u idx=%u enc=%u mode=%ux%u refresh=%u target_idx=%u target_refresh=%u",
            connector_id, pre_null_mode_index, pre_null_encoder_id,
            pre_null_mode.hdisplay, pre_null_mode.vdisplay,
            pre_null_mode.vrefresh, mode_index, mode.vrefresh);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_pre_null_mode_selected idx=%u refresh=%u target_idx=%u target_refresh=%u",
            pre_null_mode_index, pre_null_mode.vrefresh, mode_index,
            mode.vrefresh);
#endif
    }

    if (target_options.register_msm_events) {
        step = "msm_event_register";
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_target_step step=msm_event_register");
#endif
        drm_msm_register_target_events(fd, "target-pre-null", connector_id,
            crtc_id, target_options.register_stock_hw_events,
            target_options.register_sdm_display_events);
        drm_msm_drain_events(fd, "target-pre-null", 20, 4);
        if (target_options.queue_wait_vblank_events) {
            (void)drm_queue_wait_vblank_event(fd, "target-pre-test",
                crtc_id);
            drm_msm_drain_events(fd, "target-pre-test-vblank", 50, 8);
        }
    }

    if (target_options.pre_null_commit) {
        step = "pre_null_test";
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_target_step step=pre_null_test");
#endif
        if (drm_atomic_null_modeset(fd, connector_id, crtc_id, plane_id,
                    &pre_null_mode, 1, 0, &target_options) != 0) {
            saved_errno = errno;
            goto out;
        }
        if (target_options.pre_null_test_only) {
            step = "pre_null_test_only_done";
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_drm_target_step step=pre_null_test_only_done");
#endif
        } else {
            step = "pre_null_commit";
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_drm_target_step step=pre_null_commit");
#endif
            if (drm_atomic_null_modeset(fd, connector_id, crtc_id, plane_id,
                        &pre_null_mode, 0, 0, &target_options) != 0) {
                saved_errno = errno;
                goto out;
            }
        }
        if (post_min) {
            display_log_dsi_minimal("target-pre-null");
            display_log_backlight_minimal("target-pre-null", 1);
            drm_log_post_minimal(fd, "target-pre-null", connector_id,
                crtc_id, plane_id);
        }
        if (target_options.pre_null_event_read) {
            // @ref LLP 0120#d3-display-up-per-lane - CRTC 164 maps to sde-crtc-0 in current RM69260 evidence; stock SDM waits on cached retire after NullCommit.
            (void)read_file_chunks_timeout_optional_emit(line_number,
                "pre_null_c0_retire",
                "/sys/class/drm/card0-sde-crtc-0/retire_frame_event",
                256, 64, 500,
                "/tmp/expose-control/pre-null-c0-retire.txt");
            (void)read_file_chunks_timeout_optional_emit(line_number,
                "pre_null_c0_vsync",
                "/sys/class/drm/card0-sde-crtc-0/vsync_event",
                256, 64, 500,
                "/tmp/expose-control/pre-null-c0-vsync.txt");
            (void)read_file_chunks_timeout_optional_emit(line_number,
                "pre_null_c0_fps",
                "/sys/class/drm/card0-sde-crtc-0/measured_fps",
                256, 64, 500,
                "/tmp/expose-control/pre-null-c0-fps.txt");
        }
        if (target_options.register_msm_events) {
            drm_msm_drain_events(fd, "target-post-null", 250, 8);
        }
        usleep(250000);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_target_step step=pre_null_done");
#endif
    }

    step = "plane_format";
    {
        struct drm_mode_get_plane selected_plane;
        uint32_t *plane_formats = 0;
        int plane_supports_format;

        if (drm_load_plane(fd, plane_id, &selected_plane, &plane_formats) != 0) {
            saved_errno = errno;
            goto out;
        }
        plane_supports_format = drm_plane_supports_format(plane_formats,
            selected_plane.count_format_types, fb_format);
        kmsgf("event=payload_drm_target_plane_format plane=%u fb_format=%s supported=%d possible=0x%x current_crtc=%u current_fb=%u format_count=%u",
            plane_id, fb_format_name, plane_supports_format,
            selected_plane.possible_crtcs, selected_plane.crtc_id,
            selected_plane.fb_id, selected_plane.count_format_types);
        payload_acm_markerf("event=payload_drm_target_plane_format plane=%u fmt=%s supported=%d possible=0x%x current_crtc=%u current_fb=%u formats=%u",
            plane_id, fb_format_name, plane_supports_format,
            selected_plane.possible_crtcs, selected_plane.crtc_id,
            selected_plane.fb_id, selected_plane.count_format_types);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_target_plane_format plane=%u fmt=%s supported=%d possible=0x%x",
            plane_id, fb_format_name, plane_supports_format,
            selected_plane.possible_crtcs);
#endif
        drm_log_plane_formats(plane_id, plane_formats,
            selected_plane.count_format_types, 16);
        free(plane_formats);
        if (!plane_supports_format) {
            saved_errno = EINVAL;
            errno = saved_errno;
            goto out;
        }
    }

    step = "buffer";
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_target_step step=buffer mode=%ux%u",
        mode.hdisplay, mode.vdisplay);
#endif
    if (drm_create_smoke_buffer(fd, &mode, fb_format, label,
                &dumb, &map, &fb_id, fb_method) != 0) {
        saved_errno = errno;
        goto out;
    }
    if (atomic_repaint_pump) {
        if (drm_refresh_animated_buffer(map, &dumb, label, 0,
                    "target-initial-fb0") != 0) {
            saved_errno = errno;
            goto out;
        }
        if (drm_create_smoke_buffer(fd, &mode, fb_format, label,
                    &repaint_dumb, &repaint_map, &repaint_fb_id,
                    repaint_fb_method) != 0) {
            saved_errno = errno;
            goto out;
        }
        if (drm_refresh_animated_buffer(repaint_map, &repaint_dumb, label, 1,
                    "target-initial-fb1") != 0) {
            saved_errno = errno;
            goto out;
        }
        animate_tick = 1;
        kmsgf("event=payload_drm_atomic_repaint_buffers fb0=%u method0=%s fb1=%u method1=%s tick=%u",
            fb_id, fb_method, repaint_fb_id, repaint_fb_method, animate_tick);
        payload_acm_markerf("event=payload_drm_atomic_repaint_buffers fb0=%u method0=%s fb1=%u method1=%s tick=%u",
            fb_id, fb_method, repaint_fb_id, repaint_fb_method, animate_tick);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_repaint_buffers fb0=%u fb1=%u tick=%u",
            fb_id, repaint_fb_id, animate_tick);
#endif
    }
    if (post_debugfs_mini) {
        payload_hid_markerf("target_buffer fb=%u method=%s", fb_id, fb_method);
    }
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_target_step step=buffer_done fb=%u method=%s",
        fb_id, fb_method);
#endif

    if (target_options.pre_disable) {
        step = "predisable";
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_target_step step=predisable_begin");
#endif
        if (drm_atomic_disable_target(fd, connector_id, crtc_id, plane_id,
                    0) != 0) {
            saved_errno = errno;
            goto out;
        }
        if (post_min) {
            display_log_dsi_minimal("target-predisable");
            display_log_backlight_minimal("target-predisable", 1);
            drm_log_post_minimal(fd, "target-predisable", connector_id,
                crtc_id, plane_id);
        }
        usleep(250000);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_target_step step=predisable_done");
#endif
    }

    step = "atomic_test";
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_target_step step=atomic_test fb=%u",
        fb_id);
#endif
    if (post_min) {
        display_log_dsi_minimal("target-pre");
        display_log_backlight_minimal("target-pre", 1);
    }
    if (drm_atomic_smoke_apply(fd, connector_id, crtc_id, plane_id,
                fb_id, &mode, 1, 0, 1, &target_options) != 0) {
        saved_errno = errno;
        goto out;
    }
    if (post_min) {
        drm_log_post_minimal(fd, "target-pre", connector_id, crtc_id,
            plane_id);
    }
    if (target_options.register_msm_events) {
        drm_msm_drain_events(fd, "target-post-test", 50, 8);
    }
    if (keyboard_observe_precommit) {
        step = "keyboard_precommit";
        method = "target-keyboard-precommit";
        result = 0;
        saved_errno = 0;
        kmsgf("event=payload_keyboard_observe_precommit_entry label=%s hold=%zu host_force_delay=%u usb_diag=%d repaint=%d",
            label, hold_seconds, keyboard_host_force_delay_seconds,
            keyboard_usb_diag, keyboard_observe_repaint);
        payload_acm_markerf("event=payload_keyboard_observe_precommit_entry label=%s hold=%zu host_force_delay=%u usb_diag=%d repaint=%d",
            label, hold_seconds, keyboard_host_force_delay_seconds,
            keyboard_usb_diag, keyboard_observe_repaint);
        payload_hid_markerf("kbd_precommit hold=%zu delay=%u usb=%d repaint=%d",
            hold_seconds, keyboard_host_force_delay_seconds,
            keyboard_usb_diag, keyboard_observe_repaint);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_keyboard_observe_precommit_entry hold=%zu host_force_delay=%u usb_diag=%d repaint=%d",
            hold_seconds, keyboard_host_force_delay_seconds,
            keyboard_usb_diag, keyboard_observe_repaint);
#endif
        drm_keyboard_observe_loop(fd, crtc_id, plane_id, &mode, fb_id,
            (uint32_t *)map, dumb.pitch, dumb.width, dumb.height,
            (size_t)dumb.size, label, hold_seconds,
            keyboard_host_force_delay_seconds, keyboard_usb_diag,
            keyboard_observe_repaint, keyboard_host_action,
            keyboard_durable_markers);
        goto out;
    }
    if (target_options.main_test_only_only) {
        step = "atomic_test_only_done";
        method = "target-atomic-test-only";
        result = 0;
        saved_errno = 0;
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_target_step step=atomic_test_only_done fb=%u",
            fb_id);
#endif
        goto out;
    }

    if (foreground_commit) {
        step = "atomic_foreground";
        method = real_nonblock ? "target-atomic-foreground-nonblock" :
            "target-atomic-foreground-blocking";
        result = drm_atomic_smoke_apply(fd, connector_id, crtc_id, plane_id,
            fb_id, &mode, 0, real_nonblock, 2, &target_options);
        saved_errno = result == 0 ? 0 : errno;
        if (result == 0 && target_options.queue_wait_vblank_events) {
            (void)drm_queue_wait_vblank_event(fd, "target-foreground-post",
                crtc_id);
            drm_msm_drain_events(fd, "target-foreground-vblank-post",
                1000, 16);
        }
        if (result == 0 && keyboard_observe_early) {
            kmsgf("event=payload_keyboard_observe_early_entry label=%s hold=%zu host_force_delay=%u usb_diag=%d",
                label, hold_seconds, keyboard_host_force_delay_seconds,
                keyboard_usb_diag);
            payload_acm_markerf("event=payload_keyboard_observe_early_entry label=%s hold=%zu host_force_delay=%u usb_diag=%d",
                label, hold_seconds, keyboard_host_force_delay_seconds,
                keyboard_usb_diag);
            payload_hid_markerf("kbd_early hold=%zu delay=%u usb=%d",
                hold_seconds, keyboard_host_force_delay_seconds,
                keyboard_usb_diag);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_keyboard_observe_early_entry hold=%zu host_force_delay=%u usb_diag=%d",
                hold_seconds, keyboard_host_force_delay_seconds,
                keyboard_usb_diag);
#endif
            drm_keyboard_observe_loop(fd, crtc_id, plane_id, &mode,
                fb_id, (uint32_t *)map, dumb.pitch, dumb.width,
                dumb.height, (size_t)dumb.size, label, hold_seconds,
                keyboard_host_force_delay_seconds, keyboard_usb_diag,
                keyboard_observe_repaint, keyboard_host_action,
                keyboard_durable_markers);
        } else if (result == 0 && post_min) {
            if (foreground_vblank_sampling) {
                drm_vblank_hold_start(fd, crtc_id, label,
                    &vblank_sampler);
            }
            display_log_dsi_minimal("target-foreground-post");
            display_log_backlight_minimal("target-foreground-post", 0);
            drm_log_post_minimal(fd, "target-foreground-post",
                connector_id, crtc_id, plane_id);
            if (post_debugfs_cmd_dma) {
                drm_log_post_debugfs_cmd_dma(line_number,
                    "target-foreground-post");
            }
            drm_log_core_state(fd, "target-foreground-core0", connector_id,
                crtc_id, plane_id);
            rm69260_log_live_counters(line_number, "target-foreground-post");
            if (foreground_refresh120) {
                display_send_foreground_refresh120(line_number,
                    "target-foreground-refresh120");
                drm_log_post_minimal(fd, "target-foreground-refresh120",
                    connector_id, crtc_id, plane_id);
                drm_log_core_state(fd, "target-foreground-refresh120-core",
                    connector_id, crtc_id, plane_id);
                rm69260_log_live_counters(line_number,
                    "target-foreground-refresh120");
            }
            if (foreground_vidon_sequence) {
                display_send_foreground_vidon_sequence(line_number,
                    "target-foreground-vidon");
                drm_log_post_minimal(fd, "target-foreground-vidon",
                    connector_id, crtc_id, plane_id);
                drm_log_core_state(fd, "target-foreground-vidon-core",
                    connector_id, crtc_id, plane_id);
                rm69260_log_live_counters(line_number,
                    "target-foreground-vidon");
            }
            if (foreground_dcs_brightness) {
                display_send_foreground_dcs_brightness(line_number,
                    "target-foreground-dcs", foreground_raw_dcs_brightness);
                drm_log_post_minimal(fd, "target-foreground-dcs",
                    connector_id, crtc_id, plane_id);
                drm_log_core_state(fd, "target-foreground-dcs-core",
                    connector_id, crtc_id, plane_id);
                rm69260_log_live_counters(line_number,
                    "target-foreground-dcs");
            }
            if (target_options.register_msm_events) {
                drm_msm_drain_events(fd, "target-foreground-post", 250, 16);
            }
            if (atomic_repaint_pump) {
                (void)drm_atomic_repaint_pump_sleep(fd, crtc_id, plane_id,
                    &mode, fb_id, map, &dumb, repaint_fb_id, repaint_map,
                    &repaint_dumb, label, "target-foreground-p0-p3", 3,
                    &animate_tick, line_number, foreground_dcs_brightness,
                    foreground_raw_dcs_brightness);
            } else if (animate_framebuffer) {
                drm_frame_pump_sleep((uint32_t *)map, dumb.pitch, dumb.width,
                    dumb.height, (size_t)dumb.size, label,
                    "target-foreground-p0-p3", 3, &animate_tick);
            } else {
                drm_vblank_hold_sleep(fd, label, &vblank_sampler, 3);
            }
            display_log_dsi_minimal("target-foreground-post3");
            display_log_backlight_minimal("target-foreground-post3", 0);
            drm_log_post_minimal(fd, "target-foreground-post3",
                connector_id, crtc_id, plane_id);
            if (post_debugfs_cmd_dma) {
                drm_log_post_debugfs_cmd_dma(line_number,
                    "target-foreground-post3");
            }
            drm_log_core_state(fd, "target-foreground-core3", connector_id,
                crtc_id, plane_id);
            rm69260_log_live_counters(line_number, "target-foreground-post3");
            if (target_options.queue_wait_vblank_events) {
                (void)drm_queue_wait_vblank_event(fd,
                    "target-foreground-post3", crtc_id);
            }
            if (target_options.register_msm_events) {
                drm_msm_drain_events(fd, "target-foreground-post3", 250, 16);
            }
            if (atomic_repaint_pump) {
                (void)drm_atomic_repaint_pump_sleep(fd, crtc_id, plane_id,
                    &mode, fb_id, map, &dumb, repaint_fb_id, repaint_map,
                    &repaint_dumb, label, "target-foreground-p3-p15", 12,
                    &animate_tick, line_number, foreground_dcs_brightness,
                    foreground_raw_dcs_brightness);
            } else if (animate_framebuffer) {
                drm_frame_pump_sleep((uint32_t *)map, dumb.pitch, dumb.width,
                    dumb.height, (size_t)dumb.size, label,
                    "target-foreground-p3-p15", 12, &animate_tick);
            } else {
                drm_vblank_hold_sleep(fd, label, &vblank_sampler, 12);
            }
            display_log_dsi_minimal("target-foreground-post15");
            display_log_backlight_minimal("target-foreground-post15", 0);
            drm_log_post_minimal(fd, "target-foreground-post15",
                connector_id, crtc_id, plane_id);
            if (post_debugfs_cmd_dma) {
                drm_log_post_debugfs_cmd_dma(line_number,
                    "target-foreground-post15");
            }
            drm_log_core_state(fd, "target-foreground-core15", connector_id,
                crtc_id, plane_id);
            rm69260_log_live_counters(line_number, "target-foreground-post15");
            if (target_options.queue_wait_vblank_events) {
                (void)drm_queue_wait_vblank_event(fd,
                    "target-foreground-post15", crtc_id);
            }
            if (target_options.register_msm_events) {
                drm_msm_drain_events(fd, "target-foreground-post15", 250, 16);
            }
            if (keyboard_observe) {
                drm_keyboard_observe_loop(fd, crtc_id, plane_id, &mode,
                    fb_id, (uint32_t *)map, dumb.pitch, dumb.width,
                    dumb.height, (size_t)dumb.size, label, hold_seconds,
                    keyboard_host_force_delay_seconds, keyboard_usb_diag,
                    keyboard_observe_repaint, keyboard_host_action,
                    keyboard_durable_markers);
                display_log_dsi_minimal("target-foreground-keyboard-post");
                display_log_backlight_minimal("target-foreground-keyboard-post",
                    0);
                drm_log_post_minimal(fd, "target-foreground-keyboard-post",
                    connector_id, crtc_id, plane_id);
                drm_log_core_state(fd, "target-foreground-corekeyboard",
                    connector_id, crtc_id, plane_id);
            } else if (hold_seconds > 15) {
                if (atomic_repaint_pump) {
                    (void)drm_atomic_repaint_pump_sleep(fd, crtc_id, plane_id,
                        &mode, fb_id, map, &dumb, repaint_fb_id, repaint_map,
                        &repaint_dumb, label, "target-foreground-hold",
                        (unsigned int)(hold_seconds - 15), &animate_tick,
                        line_number, foreground_dcs_brightness,
                        foreground_raw_dcs_brightness);
                } else if (animate_framebuffer) {
                    drm_frame_pump_sleep((uint32_t *)map, dumb.pitch,
                        dumb.width, dumb.height, (size_t)dumb.size, label,
                        "target-foreground-hold", (unsigned int)(hold_seconds - 15),
                        &animate_tick);
                } else if (foreground_rail_telemetry) {
                    size_t sampled_elapsed = 15;
                    size_t remaining = hold_seconds - sampled_elapsed;

                    while (remaining > 15) {
                        char phase[96];

                        drm_vblank_hold_sleep(fd, label, &vblank_sampler, 15);
                        sampled_elapsed += 15;
                        remaining -= 15;
                        (void)snprintf(phase, sizeof(phase),
                            "target-foreground-post%zu", sampled_elapsed);
                        drm_log_sgm_force_hold_telemetry(line_number, fd,
                            phase, connector_id, crtc_id, plane_id);
                    }
                    drm_vblank_hold_sleep(fd, label, &vblank_sampler,
                        (unsigned int)remaining);
                } else {
                    drm_vblank_hold_sleep(fd, label, &vblank_sampler,
                        (unsigned int)(hold_seconds - 15));
                }
                display_log_dsi_minimal("target-foreground-posthold");
                display_log_backlight_minimal("target-foreground-posthold", 0);
                drm_log_post_minimal(fd, "target-foreground-posthold",
                    connector_id, crtc_id, plane_id);
                if (post_debugfs_cmd_dma) {
                    drm_log_post_debugfs_cmd_dma(line_number,
                        "target-foreground-posthold");
                }
                drm_log_core_state(fd, "target-foreground-corehold",
                    connector_id, crtc_id, plane_id);
                rm69260_log_live_counters(line_number,
                    "target-foreground-posthold");
                if (target_options.queue_wait_vblank_events) {
                    (void)drm_queue_wait_vblank_event(fd,
                        "target-foreground-posthold", crtc_id);
                }
                if (target_options.register_msm_events) {
                    drm_msm_drain_events(fd, "target-foreground-posthold",
                        250, 16);
                }
            }
            if (foreground_vblank_sampling) {
                drm_vblank_hold_finish(label, &vblank_sampler);
            }
        }
    } else {
        int pipe_fds[2];
        pid_t child_pid;
        int child_result = -1;
        int child_errno = 0;
        int child_status = 0;
        int flags;
        char child_line[64];
        int child_read_error = 0;
        ssize_t read_len = -1;
        size_t child_wait;

        step = "atomic_child";
        method = real_nonblock ? "target-atomic-child-nonblock" :
            "target-atomic-child-blocking";
        pipe_fds[0] = -1;
        pipe_fds[1] = -1;
        if (pipe(pipe_fds) != 0) {
            saved_errno = errno;
            goto out;
        }

        child_pid = fork();
        if (child_pid < 0) {
            saved_errno = errno;
            (void)close(pipe_fds[0]);
            (void)close(pipe_fds[1]);
            goto out;
        }

        if (child_pid == 0) {
            char child_summary[64];
            int child_summary_len;

            (void)close(pipe_fds[0]);
            kmsgf("event=payload_drm_target_child_begin label=%s method=%s conn=%u crtc=%u plane=%u fb=%u mode=%ux%u",
                label, method, connector_id, crtc_id, plane_id, fb_id,
                mode.hdisplay, mode.vdisplay);
            if (post_debugfs_mini) {
                payload_hid_markerf("child_begin fb=%u mode=%ux%u",
                    fb_id, mode.hdisplay, mode.vdisplay);
            }
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_drm_target_child_begin method=%s conn=%u crtc=%u plane=%u mode=%ux%u",
                method, connector_id, crtc_id, plane_id,
                mode.hdisplay, mode.vdisplay);
#endif
            g_drm_pmsg_property_markers_enabled = 0;
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_drm_target_child_commit_begin");
#endif
            if (post_debugfs_mini) {
                payload_hid_markerf("child_commit_begin fb=%u", fb_id);
            }
            if (target_options.register_msm_events) {
                drm_msm_drain_events(fd, "target-child-pre-commit", 20, 4);
            }
            child_result = drm_atomic_smoke_apply(fd, connector_id, crtc_id,
                plane_id, fb_id, &mode, 0, real_nonblock, 2,
                &target_options);
            child_errno = child_result == 0 ? 0 : errno;
            if (post_debugfs_mini) {
                payload_hid_markerf("child_commit_result ret=%d errno=%d",
                    child_result, child_errno);
            }
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_drm_target_child_commit_result ret=%d errno=%d",
                child_result, child_errno);
#endif
            if (child_result == 0 && target_options.register_msm_events) {
                drm_msm_drain_events(fd, "target-child-post-commit", 1000,
                    16);
            }
            if (child_result == 0 && post_debugfs_mini) {
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=payload_drm_target_child_post_debugfs_mini_begin");
#endif
                payload_hid_markerf("child_postdebugfs_mini_begin");
                drm_log_post_debugfs_mini(line_number, "target-child-post");
                payload_hid_markerf("child_postdebugfs_mini_done");
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=payload_drm_target_child_post_debugfs_mini_done");
#endif
            }
            if (child_result == 0 && post_min) {
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=payload_drm_target_child_post_min_begin");
#endif
                display_log_dsi_minimal("target-child-post");
                display_log_backlight_minimal("target-child-post", 0);
                drm_log_post_minimal(fd, "target-child-post",
                    connector_id, crtc_id, plane_id);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=payload_drm_target_child_post_min_done");
#endif
                if (post_debugfs) {
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                    pmsg_markerf("event=payload_drm_target_child_post_debugfs_begin");
#endif
                    drm_log_post_debugfs_selected(line_number,
                        "target-child-post");
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                    pmsg_markerf("event=payload_drm_target_child_post_debugfs_done");
#endif
                }
                if (post_debugfs_cmd_dma) {
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                    pmsg_markerf("event=payload_drm_target_child_post_cmd_dma_begin");
#endif
                    drm_log_post_debugfs_cmd_dma(line_number,
                        "target-child-post");
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                    pmsg_markerf("event=payload_drm_target_child_post_cmd_dma_done");
#endif
                }
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=payload_drm_target_child_post_min_sleep_begin seconds=1");
#endif
                sleep(1);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=payload_drm_target_child_post_min_sleep_done");
#endif
                display_log_dsi_minimal("target-child-post1");
                display_log_backlight_minimal("target-child-post1", 0);
                drm_log_post_minimal(fd, "target-child-post1",
                    connector_id, crtc_id, plane_id);
                if (target_options.register_msm_events) {
                    drm_msm_drain_events(fd, "target-child-post1", 250, 16);
                }
                if (post_debugfs_cmd_dma) {
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                    pmsg_markerf("event=payload_drm_target_child_post_cmd_dma_after1_begin");
#endif
                    drm_log_post_debugfs_cmd_dma(line_number,
                        "target-child-post1");
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                    pmsg_markerf("event=payload_drm_target_child_post_cmd_dma_after1_done");
                    pmsg_markerf("event=payload_drm_target_child_post_cmd_dma_after5_sleep_begin seconds=4");
#endif
                    sleep(4);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                    pmsg_markerf("event=payload_drm_target_child_post_cmd_dma_after5_sleep_done");
                    pmsg_markerf("event=payload_drm_target_child_post_cmd_dma_after5_begin");
#endif
                    drm_log_post_debugfs_cmd_dma(line_number,
                        "target-child-post5");
                    if (target_options.register_msm_events) {
                        drm_msm_drain_events(fd, "target-child-post5", 250,
                            16);
                    }
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                    pmsg_markerf("event=payload_drm_target_child_post_cmd_dma_after5_done");
#endif
                }
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=payload_drm_target_child_post_min_after1_done");
#endif
            }
            child_summary_len = snprintf(child_summary, sizeof(child_summary),
                "%d %d\n", child_result, child_errno);
            if (child_summary_len > 0) {
                (void)write_all(pipe_fds[1], child_summary,
                    (size_t)child_summary_len);
            }
            kmsgf("event=payload_drm_target_child_result label=%s ret=%d errno=%d hold=%zu post_diag=%d post_min=%d post_debugfs=%d post_debugfs_mini=%d post_debugfs_cmd_dma=%d keyboard_observe=%d real_nonblock=%d pre_disable=%d pre_null=%d stock_fences=%d stock_fence_offsets=%d frame_trigger_set=%d frame_trigger_mode=%llu dsc_set=%d dsc_mode=%llu topology_set=%d topology_control=%llu power_set=%d power_mode=%llu dpms_set=%d dpms=%llu lp_set=%d lp=%llu autorefresh_set=%d autorefresh=%llu avr_step_state_set=%d avr_step_state=%llu dim_layer_clear=%d idle_pc_state_set=%d idle_pc_state=%llu vm_request_state_set=%d vm_request_state=%llu frame_data_set=%d brightness_set=%d brightness=%llu",
                label, child_result, child_errno, hold_seconds, post_diag,
                post_min, post_debugfs, post_debugfs_mini,
                post_debugfs_cmd_dma, keyboard_observe, real_nonblock,
                target_options.pre_disable, target_options.pre_null_commit,
                target_options.set_stock_poweron_fences,
                target_options.set_stock_poweron_fence_offsets,
                target_options.set_frame_trigger_mode,
                (unsigned long long)target_options.frame_trigger_mode,
                target_options.set_dsc_mode,
                (unsigned long long)target_options.dsc_mode,
                target_options.set_topology_control,
                (unsigned long long)target_options.topology_control,
                target_options.set_power_mode,
                (unsigned long long)target_options.power_mode,
                target_options.set_dpms,
                (unsigned long long)target_options.dpms,
                target_options.set_lp,
                (unsigned long long)target_options.lp,
                target_options.set_autorefresh,
                (unsigned long long)target_options.autorefresh,
                target_options.set_avr_step_state,
                (unsigned long long)target_options.avr_step_state,
                target_options.set_crtc_dim_layer_clear,
                target_options.set_crtc_idle_pc_state,
                (unsigned long long)target_options.crtc_idle_pc_state,
                target_options.set_crtc_vm_request_state,
                (unsigned long long)target_options.crtc_vm_request_state,
                target_options.set_crtc_frame_data_fb,
                target_options.set_brightness,
                (unsigned long long)target_options.brightness);
            if (post_debugfs_mini) {
                payload_hid_markerf("child_result ret=%d errno=%d hold=%zu",
                    child_result, child_errno, hold_seconds);
            }
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_drm_target_child_result ret=%d errno=%d hold=%zu post_diag=%d post_min=%d post_debugfs=%d mini=%d cmd_dma=%d kbd=%d real_nb=%d pre_disable=%d pre_null=%d stock_fences=%d stock_fence_offsets=%d ft=%d/%llu dsc=%d/%llu top=%d/%llu power=%d/%llu dpms=%d/%llu lp=%d/%llu ar=%d/%llu avr=%d/%llu dim_layer_clear=%d idle_pc=%d/%llu vmreq=%d/%llu frame_data=%d bright=%d/%llu",
                child_result, child_errno, hold_seconds, post_diag, post_min,
                post_debugfs, post_debugfs_mini, post_debugfs_cmd_dma,
                keyboard_observe, real_nonblock, target_options.pre_disable,
                target_options.pre_null_commit,
                target_options.set_stock_poweron_fences,
                target_options.set_stock_poweron_fence_offsets,
                target_options.set_frame_trigger_mode,
                (unsigned long long)target_options.frame_trigger_mode,
                target_options.set_dsc_mode,
                (unsigned long long)target_options.dsc_mode,
                target_options.set_topology_control,
                (unsigned long long)target_options.topology_control,
                target_options.set_power_mode,
                (unsigned long long)target_options.power_mode,
                target_options.set_dpms,
                (unsigned long long)target_options.dpms,
                target_options.set_lp,
                (unsigned long long)target_options.lp,
                target_options.set_autorefresh,
                (unsigned long long)target_options.autorefresh,
                target_options.set_avr_step_state,
                (unsigned long long)target_options.avr_step_state,
                target_options.set_crtc_dim_layer_clear,
                target_options.set_crtc_idle_pc_state,
                (unsigned long long)target_options.crtc_idle_pc_state,
                target_options.set_crtc_vm_request_state,
                (unsigned long long)target_options.crtc_vm_request_state,
                target_options.set_crtc_frame_data_fb,
                target_options.set_brightness,
                (unsigned long long)target_options.brightness);
#endif
            if (child_result == 0 && child_core_observe) {
                payload_hid_markerf("child_core begin");
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=payload_drm_target_child_core_observe_begin");
#endif
                drm_log_core_state(fd, "target-child-core0", connector_id,
                    crtc_id, plane_id);
                sleep(3);
                drm_log_core_state(fd, "target-child-core3", connector_id,
                    crtc_id, plane_id);
                sleep(7);
                drm_log_core_state(fd, "target-child-core10", connector_id,
                    crtc_id, plane_id);
                if (target_options.register_msm_events) {
                    drm_msm_drain_events(fd, "target-child-core10", 250, 16);
                }
                payload_hid_markerf("child_core done");
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=payload_drm_target_child_core_observe_done");
#endif
            }
            if (child_result == 0 && post_diag) {
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=payload_drm_target_child_post_step step=sleep_begin seconds=1");
#endif
                sleep(1);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=payload_drm_target_child_post_step step=sleep_done");
#endif
                display_log_backlights(1);
                display_log_drm_sysfs();
                drm_log_legacy_snapshot(fd, "target-child-post", crtc_id,
                    plane_id);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=payload_drm_target_child_post_step step=core_state_begin");
#endif
                drm_log_core_state_traced(fd, "target-child-post",
                    connector_id, crtc_id, plane_id);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=payload_drm_target_child_post_step step=core_state_done");
#endif
                drm_log_compact_properties(fd, "target-child-post-connector",
                    connector_id, DRM_MODE_OBJECT_CONNECTOR, 32);
                drm_log_compact_properties(fd, "target-child-post-crtc",
                    crtc_id, DRM_MODE_OBJECT_CRTC, 32);
                drm_log_compact_properties(fd, "target-child-post-plane",
                    plane_id, DRM_MODE_OBJECT_PLANE, 64);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=payload_drm_target_child_post_step step=props_done");
#endif
            }
            if (child_result == 0 && keyboard_observe) {
                drm_keyboard_observe_loop(fd, crtc_id, plane_id, &mode,
                    fb_id, (uint32_t *)map, dumb.pitch, dumb.width,
                    dumb.height, (size_t)dumb.size, label, hold_seconds,
                    keyboard_host_force_delay_seconds, keyboard_usb_diag,
                    keyboard_observe_repaint, keyboard_host_action,
                    keyboard_durable_markers);
            } else if (child_result == 0 && hold_seconds > 0) {
                sleep((unsigned int)hold_seconds);
            }
            drm_destroy_smoke_buffer(fd, &dumb, &map, &fb_id);
            free(connectors);
            free(crtcs);
            if (fd >= 0) {
                (void)close(fd);
            }
            (void)close(pipe_fds[1]);
            _exit(child_result == 0 ? 0 : 1);
        }

        (void)close(pipe_fds[1]);
        skip_buffer_destroy = 1;
        flags = fcntl(pipe_fds[0], F_GETFL, 0);
        if (flags >= 0) {
            (void)fcntl(pipe_fds[0], F_SETFL, flags | O_NONBLOCK);
        }
        for (child_wait = 0; child_wait < 8; child_wait++) {
            read_len = read(pipe_fds[0], child_line, sizeof(child_line) - 1);
            if (read_len > 0) {
                break;
            }
            if (read_len == 0) {
                child_read_error = EPIPE;
                break;
            }
            if (errno != EAGAIN && errno != EWOULDBLOCK && errno != EINTR) {
                child_read_error = errno;
                break;
            }
            sleep(1);
        }
        if (read_len > 0) {
            child_line[read_len] = '\0';
            if (sscanf(child_line, "%d %d", &child_result, &child_errno) != 2) {
                child_result = -1;
                child_errno = EPROTO;
            }
            if (child_result == 0) {
                result = 0;
                saved_errno = 0;
            } else {
                result = -1;
                saved_errno = child_errno != 0 ? child_errno : EIO;
            }
            (void)waitpid(child_pid, &child_status, WNOHANG);
        } else if (child_read_error != 0) {
            result = -1;
            saved_errno = child_read_error;
            step = "atomic_child_read";
            (void)waitpid(child_pid, &child_status, WNOHANG);
        } else {
            child_pending = 1;
            result = 0;
            saved_errno = 0;
            step = "atomic_child_pending";
            (void)waitpid(child_pid, &child_status, WNOHANG);
        }
        (void)close(pipe_fds[0]);
    }

    kmsgf("event=payload_drm_target_commit label=%s method=%s result=%s pending=%d conn=%u crtc=%u plane=%u fb=%u repaint_fb=%u fmt=%s fb_method=%s repaint_method=%s mode=%ux%u name=%s hold=%zu frame_pump=%d atomic_repaint=%d errno=%d",
        label, method, result == 0 ? "ok" : "failed", child_pending,
        connector_id, crtc_id, plane_id, fb_id, repaint_fb_id, fb_format_name,
        fb_method, repaint_fb_method, mode.hdisplay, mode.vdisplay, mode.name,
        hold_seconds, animate_framebuffer, atomic_repaint_pump, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_target_commit method=%s result=%s pending=%d conn=%u crtc=%u plane=%u mode=%ux%u atomic_repaint=%d",
        method, result == 0 ? "ok" : "failed", child_pending,
        connector_id, crtc_id, plane_id, mode.hdisplay, mode.vdisplay,
        atomic_repaint_pump);
#endif
    if (result != 0) {
        goto out;
    }

out:
    if (result != 0 && saved_errno == 0) {
        saved_errno = errno;
    }
    snprintf(summary, sizeof(summary),
        "compact=r=%s,st=%s,m=%s,t=%u:%u:%u:%ux%u:%s:%u:e%d\n"
        "label=%s\nresult=%s\nstep=%s\nmethod=%s\ncard=%s\nerrno=%d\nchild_pending=%d\npost_diag=%d\npost_min=%d\npost_debugfs=%d\npost_debugfs_mini=%d\npost_debugfs_cmd_dma=%d\nkeyboard_observe=%d\nkeyboard_observe_early=%d\nkeyboard_observe_precommit=%d\nkeyboard_observe_repaint=%d\nkeyboard_host_force_delay_seconds=%u\nkeyboard_host_action=%d\nkeyboard_durable_markers=%d\nreal_nonblock=%d\nframe_pump=%d\natomic_repaint=%d\nkeep_pmsg_detail=%d\npre_disable=%d\npre_null_commit=%d\npre_null_test_only=%d\npre_null_event_read=%d\nmain_test_only=%d\nstock_poweron_fences=%d\nstock_poweron_fence_offsets=%d\nstock_hw_events=%d\nsdm_display_events=%d\nwait_vblank_events=%d\ntarget_option=%s\nframe_trigger_set=%d\nframe_trigger_mode=%llu\ndsc_set=%d\ndsc_mode=%llu\ntopology_set=%d\ntopology_control=%llu\npower_set=%d\npower_mode=%llu\ndpms_set=%d\ndpms=%llu\nlp_set=%d\nlp=%llu\nautorefresh_set=%d\nautorefresh=%llu\navr_step_state_set=%d\navr_step_state=%llu\ndyn_transfer_time_set=%d\ndyn_transfer_time=%llu\nbpp_mode_set=%d\nbpp_mode=%llu\nbl_scale_set=%d\nbl_scale=%llu\nsv_bl_scale_set=%d\nsv_bl_scale=%llu\ndimming_dyn_ctrl_set=%d\ndimming_dyn_ctrl=%llu\nconnector_roi_full_set=%d\ncrtc_roi_full_set=%d\ncrtc_dim_layer_clear_set=%d\ncrtc_idle_pc_state_set=%d\ncrtc_idle_pc_state=%llu\ncrtc_vm_request_state_set=%d\ncrtc_vm_request_state=%llu\ndisplay_early_wakeup=%d\nexpected_present_set=%d\nexpected_present_offset_ms=%llu\nexpected_present_frame_interval_ns=%llu\nframe_data_fb_set=%d\ndemura_panel_id_clone_set=%d\nbrightness_set=%d\nbrightness=%llu\nwaited=%zu\nconnectors=%u\nencoders=%u\ncrtcs=%u\nconnector=%u\nencoder=%u\ncrtc=%u\nplane=%u\nfb=%u\nrepaint_fb=%u\nfb_format=%s\nfb_method=%s\nrepaint_fb_method=%s\nmode_index=%u\nmode=%ux%u\nmode_name=%s\npitch=%u\nsize=%llu\nhold=%zu\n",
        result == 0 ? "ok" : "failed", step, method, connector_id,
        crtc_id, plane_id, mode.hdisplay, mode.vdisplay, fb_format_name,
        fb_id, saved_errno,
        label, result == 0 ? "ok" : "failed", step, method, card_path,
        saved_errno, child_pending, post_diag, post_min, post_debugfs,
        post_debugfs_mini, post_debugfs_cmd_dma, keyboard_observe,
        keyboard_observe_early, keyboard_observe_precommit,
        keyboard_observe_repaint,
        keyboard_host_force_delay_seconds, keyboard_host_action,
        keyboard_durable_markers, real_nonblock, animate_framebuffer,
        atomic_repaint_pump,
        keep_pmsg_detail,
        target_options.pre_disable,
        target_options.pre_null_commit, target_options.pre_null_test_only,
        target_options.pre_null_event_read,
        target_options.main_test_only_only,
        target_options.set_stock_poweron_fences,
        target_options.set_stock_poweron_fence_offsets,
        target_options.register_stock_hw_events,
        target_options.register_sdm_display_events,
        target_options.queue_wait_vblank_events, target_option,
        target_options.set_frame_trigger_mode,
        (unsigned long long)target_options.frame_trigger_mode,
        target_options.set_dsc_mode,
        (unsigned long long)target_options.dsc_mode,
        target_options.set_topology_control,
        (unsigned long long)target_options.topology_control,
        target_options.set_power_mode,
        (unsigned long long)target_options.power_mode,
        target_options.set_dpms,
        (unsigned long long)target_options.dpms,
        target_options.set_lp,
        (unsigned long long)target_options.lp,
        target_options.set_autorefresh,
        (unsigned long long)target_options.autorefresh,
        target_options.set_avr_step_state,
        (unsigned long long)target_options.avr_step_state,
        target_options.set_dyn_transfer_time,
        (unsigned long long)target_options.dyn_transfer_time,
        target_options.set_bpp_mode,
        (unsigned long long)target_options.bpp_mode,
        target_options.set_bl_scale,
        (unsigned long long)target_options.bl_scale,
        target_options.set_sv_bl_scale,
        (unsigned long long)target_options.sv_bl_scale,
        target_options.set_dimming_dyn_ctrl,
        (unsigned long long)target_options.dimming_dyn_ctrl,
        target_options.set_connector_roi_full,
        target_options.set_crtc_roi_full,
        target_options.set_crtc_dim_layer_clear,
        target_options.set_crtc_idle_pc_state,
        (unsigned long long)target_options.crtc_idle_pc_state,
        target_options.set_crtc_vm_request_state,
        (unsigned long long)target_options.crtc_vm_request_state,
        target_options.set_msm_display_early_wakeup,
        target_options.set_msm_expected_present_hint,
        (unsigned long long)target_options.msm_expected_present_offset_ms,
        (unsigned long long)target_options.msm_expected_present_frame_interval_ns,
        target_options.set_crtc_frame_data_fb,
        target_options.set_demura_panel_id_clone,
        target_options.set_brightness,
        (unsigned long long)target_options.brightness, waited,
        res.count_connectors, res.count_encoders, res.count_crtcs,
        connector_id, encoder_id, crtc_id, plane_id, fb_id, repaint_fb_id,
        fb_format_name, fb_method, repaint_fb_method, mode_index,
        mode.hdisplay, mode.vdisplay, mode.name, dumb.pitch,
        (unsigned long long)dumb.size, hold_seconds);
    if (foreground_vblank_sampling) {
        size_t summary_length = strlen(summary);
        size_t summary_remaining = summary_length < sizeof(summary) ?
            sizeof(summary) - summary_length : 0;

        if (summary_remaining > 0 &&
                vblank_sampler.successful_samples >= 2) {
            uint32_t total_delta = vblank_sampler.last_sequence -
                vblank_sampler.first_sequence;

            (void)snprintf(summary + summary_length, summary_remaining,
                "vblank_sampling=1\nvblank_started=%d\nvblank_resolved=%d\nvblank_pipe=%u\nvblank_request_type=0x%x\nvblank_elapsed_seconds=%zu\nvblank_scheduled_samples=%zu\nvblank_successful_samples=%zu\nvblank_failed_samples=%zu\nvblank_first_sequence=%u\nvblank_last_sequence=%u\nvblank_advanced=%s\nvblank_total_delta=%u\nvblank_resolution_errno=%d\nvblank_last_failure_errno=%d\n",
                vblank_sampler.started, vblank_sampler.resolved,
                vblank_sampler.pipe, vblank_sampler.request_type,
                vblank_sampler.elapsed_seconds,
                vblank_sampler.scheduled_samples,
                vblank_sampler.successful_samples,
                vblank_sampler.failed_samples,
                vblank_sampler.first_sequence,
                vblank_sampler.last_sequence,
                total_delta != 0 ? "yes" : "no", total_delta,
                vblank_sampler.resolution_errno,
                vblank_sampler.last_failure_errno);
        } else if (summary_remaining > 0) {
            (void)snprintf(summary + summary_length, summary_remaining,
                "vblank_sampling=1\nvblank_started=%d\nvblank_resolved=%d\nvblank_elapsed_seconds=%zu\nvblank_scheduled_samples=%zu\nvblank_successful_samples=%zu\nvblank_failed_samples=%zu\nvblank_advanced=unknown\nvblank_total_delta=unavailable\nvblank_resolution_errno=%d\nvblank_last_failure_errno=%d\n",
                vblank_sampler.started, vblank_sampler.resolved,
                vblank_sampler.elapsed_seconds,
                vblank_sampler.scheduled_samples,
                vblank_sampler.successful_samples,
                vblank_sampler.failed_samples,
                vblank_sampler.resolution_errno,
                vblank_sampler.last_failure_errno);
        }
    }
    if (write_payload_output_file(out_path, summary, strlen(summary)) != 0) {
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, errno);
    }

    if (fd >= 0 && skip_buffer_destroy) {
        if (repaint_map != MAP_FAILED) {
            (void)munmap(repaint_map, repaint_dumb.size);
            repaint_map = MAP_FAILED;
        }
        if (map != MAP_FAILED) {
            (void)munmap(map, dumb.size);
            map = MAP_FAILED;
        }
    } else if (fd >= 0) {
        drm_destroy_smoke_buffer(fd, &repaint_dumb, &repaint_map,
            &repaint_fb_id);
        drm_destroy_smoke_buffer(fd, &dumb, &map, &fb_id);
    }
    free(connectors);
    free(crtcs);
    if (fd >= 0) {
        (void)close(fd);
    }

    kmsgf("event=payload_drm_target_done line=%d label=%s result=%s step=%s method=%s pending=%d errno=%d out=%s",
        line_number, label, result == 0 ? "ok" : "failed", step, method,
        child_pending, saved_errno, out_path);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_target_done result=%s step=%s method=%s pending=%d errno=%d mini=%d cmd_dma=%d kbd=%d frame_pump=%d atomic_repaint=%d pre_disable=%d pre_null=%d pre_null_test_only=%d main_test_only=%d stock_fences=%d stock_fence_offsets=%d ft=%d/%llu dsc=%d/%llu top=%d/%llu power=%d/%llu dpms=%d/%llu lp=%d/%llu ar=%d/%llu avr=%d/%llu bl=%d/%llu sv_bl=%d/%llu idle_pc=%d/%llu vmreq=%d/%llu early_wakeup=%d frame_data=%d bright=%d/%llu mode=%ux%u",
        result == 0 ? "ok" : "failed", step, method, child_pending,
        saved_errno, post_debugfs_mini, post_debugfs_cmd_dma, keyboard_observe,
        animate_framebuffer,
        atomic_repaint_pump,
        target_options.pre_disable, target_options.pre_null_commit,
        target_options.pre_null_test_only, target_options.main_test_only_only,
        target_options.set_stock_poweron_fences,
        target_options.set_stock_poweron_fence_offsets,
        target_options.set_frame_trigger_mode,
        (unsigned long long)target_options.frame_trigger_mode,
        target_options.set_dsc_mode,
        (unsigned long long)target_options.dsc_mode,
        target_options.set_topology_control,
        (unsigned long long)target_options.topology_control,
        target_options.set_power_mode,
        (unsigned long long)target_options.power_mode,
        target_options.set_dpms,
        (unsigned long long)target_options.dpms,
        target_options.set_lp,
        (unsigned long long)target_options.lp,
        target_options.set_autorefresh,
        (unsigned long long)target_options.autorefresh,
        target_options.set_avr_step_state,
        (unsigned long long)target_options.avr_step_state,
        target_options.set_bl_scale,
        (unsigned long long)target_options.bl_scale,
        target_options.set_sv_bl_scale,
        (unsigned long long)target_options.sv_bl_scale,
        target_options.set_crtc_idle_pc_state,
        (unsigned long long)target_options.crtc_idle_pc_state,
        target_options.set_crtc_vm_request_state,
        (unsigned long long)target_options.crtc_vm_request_state,
        target_options.set_msm_display_early_wakeup,
        target_options.set_crtc_frame_data_fb,
        target_options.set_brightness,
        (unsigned long long)target_options.brightness,
        mode.hdisplay, mode.vdisplay);
#endif
    g_drm_pmsg_property_markers_enabled = previous_pmsg_property_markers;
    g_drm_pmsg_atomic_detail_markers_enabled = previous_pmsg_atomic_detail_markers;
    return result;
}

static int drm_keyboard_command_write_display_summary(const char *path,
        const char *label, const char *card_path, const char *result,
        const char *step, int saved_errno, size_t waited,
        uint32_t connector_id, uint32_t crtc_id, uint32_t plane_id,
        uint32_t width, uint32_t height, uint32_t fb_id,
        const char *fb_format_name, const char *fb_method,
        int command_ret, int command_errno, int post_resources_ok,
        const struct keyboard_command_display_context *display_ctx) {
    char summary[1536];
    int written;

    written = snprintf(summary, sizeof(summary),
        "version=1\n"
        "label=%s\n"
        "result=%s\n"
        "card=%s\n"
        "step=%s\n"
        "errno=%d\n"
        "waited=%zu\n"
        "connector=%u\n"
        "crtc=%u\n"
        "plane=%u\n"
        "target_mode=%ux%u\n"
        "fb=%u\n"
        "fb_format=%s\n"
        "fb_method=%s\n"
        "command_ret=%d\n"
        "command_errno=%d\n"
        "post_resources_ok=%d\n"
        "draw_count=%u\n"
        "draw_failed=%d\n"
        "draw_errno=%d\n",
        label, result, card_path, step, saved_errno, waited, connector_id,
        crtc_id, plane_id, width, height, fb_id, fb_format_name, fb_method,
        command_ret, command_errno, post_resources_ok,
        display_ctx != 0 ? display_ctx->draw_count : 0,
        display_ctx != 0 ? display_ctx->draw_failed : 0,
        display_ctx != 0 ? display_ctx->last_errno : 0);
    if (written < 0 || written >= (int)sizeof(summary)) {
        errno = ENOSPC;
        return -1;
    }
    return write_payload_output_file(path, summary, strlen(summary));
}

static void drm_keyboard_shell_write_checkpoint(const char *path,
        const char *label, const char *card_path, const char *checkpoint,
        const char *step, int saved_errno, size_t waited,
        uint32_t connector_id, uint32_t crtc_id, uint32_t plane_id,
        uint32_t width, uint32_t height, uint32_t fb_id,
        const char *fb_format_name, const char *fb_method,
        const struct keyboard_command_display_context *display_ctx) {
    char summary[1536];
    int written;

    if (path == 0 || path[0] == '\0') {
        return;
    }
    written = snprintf(summary, sizeof(summary),
        "version=1\n"
        "label=%s\n"
        "result=checkpoint\n"
        "checkpoint=%s\n"
        "card=%s\n"
        "step=%s\n"
        "errno=%d\n"
        "waited=%zu\n"
        "connector=%u\n"
        "crtc=%u\n"
        "plane=%u\n"
        "target_mode=%ux%u\n"
        "fb=%u\n"
        "fb_format=%s\n"
        "fb_method=%s\n"
        "draw_count=%u\n"
        "draw_failed=%d\n"
        "draw_errno=%d\n",
        label, checkpoint, card_path, step, saved_errno, waited,
        connector_id, crtc_id, plane_id, width, height, fb_id,
        fb_format_name != 0 ? fb_format_name : "-",
        fb_method != 0 && fb_method[0] != '\0' ? fb_method : "-",
        display_ctx != 0 ? display_ctx->draw_count : 0,
        display_ctx != 0 ? display_ctx->draw_failed : 0,
        display_ctx != 0 ? display_ctx->last_errno : 0);
    if (written < 0 || written >= (int)sizeof(summary)) {
        kmsgf("event=payload_drm_keyboard_shell_checkpoint_format_failed label=%s checkpoint=%s",
            label, checkpoint);
        return;
    }
    if (write_payload_output_file(path, summary, strlen(summary)) != 0) {
        kmsgf("event=payload_drm_keyboard_shell_checkpoint_write_failed label=%s checkpoint=%s path=%s errno=%d",
            label, checkpoint, path, errno);
        return;
    }
    kmsgf("event=payload_drm_keyboard_shell_checkpoint label=%s checkpoint=%s step=%s fb=%u draw=%u",
        label, checkpoint, step, fb_id,
        display_ctx != 0 ? display_ctx->draw_count : 0);
}

// @ref LLP 0128#progress-note-2026-05-02t1025z-clear-run-197-keeps-keyboard-control-but-card0-is-still-absent - pre-open the DRM node before entering the proven keyboard-command loop.
static int cmd_drm_keyboard_command_nothing_ssusb_loop(int line_number,
        char **argv) {
    const char *label = argv[0];
    const char *card_path = argv[1];
    const char *summary_path = argv[6];
    const char *action_path = argv[7];
    const char *display_summary_path = argv[8];
    const char *step = "start";
    const char *result_name = "display_failed";
    size_t wait_seconds;
    size_t waited = 0;
    size_t hold_seconds;
    size_t delay_seconds;
    uint32_t connector_id;
    uint32_t crtc_id;
    uint32_t plane_id;
    uint32_t width;
    uint32_t height;
    uint32_t fb_format = DRM_FORMAT_XRGB8888;
    uint32_t fb_id = 0;
    uint32_t *connectors = 0;
    uint32_t *crtcs = 0;
    int fd = -1;
    int saved_errno = 0;
    int command_ret = -1;
    int command_errno = 0;
    int post_resources_ok = 0;
    struct drm_mode_card_res res;
    struct drm_mode_modeinfo mode;
    struct drm_mode_create_dumb dumb;
    void *map = MAP_FAILED;
    char fb_method[16];
    char fb_format_name[5];
    struct keyboard_command_display_context display_ctx;
    struct keyboard_command_display_context *previous_display_ctx;
    char *command_argv[6];

    memset(&res, 0, sizeof(res));
    memset(&mode, 0, sizeof(mode));
    memset(&dumb, 0, sizeof(dumb));
    memset(&display_ctx, 0, sizeof(display_ctx));
    fb_method[0] = '\0';
    drm_format_name(fb_format, fb_format_name);

    if (parse_size(argv[2], &wait_seconds, 120) != 0 ||
            parse_size(argv[3], &hold_seconds, 7200) != 0 ||
            parse_size(argv[4], &delay_seconds, 600) != 0 ||
            parse_u32(argv[9], &connector_id) != 0 ||
            parse_u32(argv[10], &crtc_id) != 0 ||
            parse_u32(argv[11], &plane_id) != 0 ||
            parse_u32(argv[12], &width) != 0 ||
            parse_u32(argv[13], &height) != 0 ||
            width == 0 || height == 0) {
        kmsgf("event=payload_arg_failed line=%d command=drm-keyboard-command-nothing-ssusb-loop label=%s",
            line_number, label);
        return -1;
    }

    kmsgf("event=payload_drm_keyboard_command_begin line=%d label=%s card=%s wait=%zu hold=%s delay=%s usb=%s conn=%u crtc=%u plane=%u mode=%ux%u",
        line_number, label, card_path, wait_seconds, argv[3], argv[4],
        argv[5], connector_id, crtc_id, plane_id, width, height);
    payload_acm_markerf("event=payload_drm_keyboard_command_begin label=%s wait=%zu hold=%s delay=%s usb=%s",
        label, wait_seconds, argv[3], argv[4], argv[5]);
    payload_hid_markerf("drm_kbdcmd_begin wait=%zu hold=%s delay=%s",
        wait_seconds, argv[3], argv[4]);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_keyboard_command_begin wait=%zu hold=%s delay=%s",
        wait_seconds, argv[3], argv[4]);
#endif

    step = "open";
    for (waited = 0; waited <= wait_seconds; waited++) {
        (void)drm_try_create_card_node(card_path);
        fd = open(card_path, O_RDWR | O_CLOEXEC);
        if (fd >= 0) {
            break;
        }
        saved_errno = errno;
        if (waited < wait_seconds) {
            sleep(1);
        }
    }
    if (fd < 0) {
        goto command_only;
    }

    step = "resources";
    if (drm_get_resources(fd, &res, &connectors, &crtcs) != 0) {
        saved_errno = errno;
        goto command_only;
    }
    free(connectors);
    free(crtcs);
    connectors = 0;
    crtcs = 0;

    step = "atomic_cap";
    if (drm_set_client_cap(fd, DRM_CLIENT_CAP_ATOMIC, 1) != 0 ||
            drm_set_client_cap(fd, DRM_CLIENT_CAP_UNIVERSAL_PLANES, 1) != 0) {
        saved_errno = errno;
        goto command_only;
    }

    step = "mode";
    if (drm_find_target_mode(fd, connector_id, width, height, 0,
                &mode, 0, 0) != 0) {
        saved_errno = errno;
        goto command_only;
    }

    step = "plane_format";
    {
        struct drm_mode_get_plane selected_plane;
        uint32_t *plane_formats = 0;
        int supports_ab24;
        int supports_xr24;

        if (drm_load_plane(fd, plane_id, &selected_plane,
                    &plane_formats) != 0) {
            saved_errno = errno;
            goto command_only;
        }
        supports_ab24 = drm_plane_supports_format(plane_formats,
            selected_plane.count_format_types, DRM_FORMAT_ABGR8888);
        supports_xr24 = drm_plane_supports_format(plane_formats,
            selected_plane.count_format_types, DRM_FORMAT_XRGB8888);
        free(plane_formats);
        if (!supports_ab24 && supports_xr24) {
            fb_format = DRM_FORMAT_XRGB8888;
            drm_format_name(fb_format, fb_format_name);
        } else if (!supports_ab24) {
            saved_errno = EINVAL;
            goto command_only;
        }
    }

    step = "buffer";
    if (drm_create_smoke_buffer(fd, &mode, fb_format, label, &dumb, &map,
                &fb_id, fb_method) != 0) {
        saved_errno = errno;
        goto command_only;
    }

    display_ctx.fd = fd;
    display_ctx.crtc_id = crtc_id;
    display_ctx.plane_id = plane_id;
    display_ctx.fb_id = fb_id;
    display_ctx.mode = &mode;
    display_ctx.pixels = (uint32_t *)map;
    display_ctx.pitch = dumb.pitch;
    display_ctx.width = dumb.width;
    display_ctx.height = dumb.height;
    display_ctx.map_size = (size_t)dumb.size;
    display_ctx.repaint = 0;
    {
        struct expose_usb_host_snapshot initial_snapshot;

        usb_host_snapshot_capture(&initial_snapshot, 0);
        previous_display_ctx = g_keyboard_command_display;
        g_keyboard_command_display = &display_ctx;
        keyboard_command_display_update(label, 0, hold_seconds,
            (unsigned int)delay_seconds, &initial_snapshot, 0, 0, 0, 0, 0,
            "KEY", 0, 0, 1);
        g_keyboard_command_display = previous_display_ctx;
    }

    step = "atomic_test";
    if (drm_atomic_smoke_apply(fd, connector_id, crtc_id, plane_id, fb_id,
                &mode, 1, 0, 197001, 0) != 0) {
        saved_errno = errno;
        goto command_only;
    }
    step = "atomic_commit";
    if (drm_atomic_smoke_apply(fd, connector_id, crtc_id, plane_id, fb_id,
                &mode, 0, 1, 197002, 0) != 0) {
        saved_errno = errno;
        goto command_only;
    }
    display_ctx.repaint = 1;
    result_name = "display_open";

command_only:
    if (connectors != 0) {
        free(connectors);
    }
    if (crtcs != 0) {
        free(crtcs);
    }
    command_argv[0] = (char *)label;
    command_argv[1] = argv[3];
    command_argv[2] = argv[4];
    command_argv[3] = argv[5];
    command_argv[4] = (char *)summary_path;
    command_argv[5] = (char *)action_path;
    previous_display_ctx = g_keyboard_command_display;
    if (strcmp(result_name, "display_open") == 0) {
        g_keyboard_command_display = &display_ctx;
    }
    errno = 0;
    command_ret = cmd_keyboard_command_nothing_ssusb_loop(line_number,
        command_argv);
    command_errno = command_ret == 0 ? 0 : errno;
    g_keyboard_command_display = previous_display_ctx;

    if (fd >= 0) {
        struct drm_mode_card_res post_res;
        uint32_t *post_connectors = 0;
        uint32_t *post_crtcs = 0;

        memset(&post_res, 0, sizeof(post_res));
        if (drm_get_resources(fd, &post_res, &post_connectors,
                    &post_crtcs) == 0) {
            post_resources_ok = 1;
        }
        free(post_connectors);
        free(post_crtcs);
    }

    if (drm_keyboard_command_write_display_summary(display_summary_path,
                label, card_path, result_name, step, saved_errno, waited,
                connector_id, crtc_id, plane_id, width, height, fb_id,
                fb_format_name, fb_method, command_ret, command_errno,
                post_resources_ok, &display_ctx) != 0) {
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, display_summary_path, errno);
    }
    if (fd >= 0) {
        drm_destroy_smoke_buffer(fd, &dumb, &map, &fb_id);
        (void)close(fd);
    }

    kmsgf("event=payload_drm_keyboard_command_done line=%d label=%s result=%s step=%s errno=%d command_ret=%d command_errno=%d post_resources=%d draw_count=%u draw_failed=%d",
        line_number, label, result_name, step, saved_errno, command_ret,
        command_errno, post_resources_ok, display_ctx.draw_count,
        display_ctx.draw_failed);
    payload_acm_markerf("event=payload_drm_keyboard_command_done label=%s result=%s command_ret=%d draw=%u failed=%d",
        label, result_name, command_ret, display_ctx.draw_count,
        display_ctx.draw_failed);
    payload_hid_markerf("drm_kbdcmd_done r=%s cmd=%d draw=%u",
        result_name, command_ret, display_ctx.draw_count);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_keyboard_command_done result=%s command_ret=%d draw=%u failed=%d",
        result_name, command_ret, display_ctx.draw_count,
        display_ctx.draw_failed);
#endif
    return command_ret;
}

// @ref LLP 0120#interactive-text-input-contract - combine visible built-in display text with the stage0 keyboard shell loop so a D6-facing run can prove typed commands on-screen.
static int cmd_drm_keyboard_shell_host_action_loop(int line_number,
        char **argv, int host_action, const char *command_name,
        int static_display_only) {
    const char *label = argv[0];
    const char *card_path = argv[1];
    const char *summary_path = argv[6];
    const char *line_path = argv[7];
    const char *result_path = argv[8];
    const char *transcript_path = argv[9];
    const char *marker_path = argv[10];
    const char *display_summary_path = argv[11];
    const char *step = "start";
    const char *result_name = "display_failed";
    size_t wait_seconds;
    size_t waited = 0;
    size_t hold_seconds;
    size_t delay_seconds;
    uint32_t connector_id;
    uint32_t crtc_id;
    uint32_t plane_id;
    uint32_t width;
    uint32_t height;
    uint32_t fb_format = DRM_FORMAT_XRGB8888;
    uint32_t fb_id = 0;
    uint32_t *connectors = 0;
    uint32_t *crtcs = 0;
    int fd = -1;
    int saved_errno = 0;
    int shell_ret = -1;
    int shell_errno = 0;
    int post_resources_ok = 0;
    struct drm_mode_card_res res;
    struct drm_mode_modeinfo mode;
    struct drm_mode_create_dumb dumb;
    struct drm_atomic_target_options target_options;
    void *map = MAP_FAILED;
    char fb_method[16];
    char fb_format_name[5];
    struct keyboard_command_display_context display_ctx;
    struct keyboard_command_display_context *previous_display_ctx;
    char *shell_argv[9];

    memset(&res, 0, sizeof(res));
    memset(&mode, 0, sizeof(mode));
    memset(&dumb, 0, sizeof(dumb));
    memset(&target_options, 0, sizeof(target_options));
    memset(&display_ctx, 0, sizeof(display_ctx));
    // @ref LLP 0120#interactive-text-input-contract - the SGM primer's visible D3 path commits XR24 with RM connector brightness; reuse that target request for the D6 shell before falling back.
    target_options.set_brightness = 1;
    target_options.brightness = 16383;
    fb_method[0] = '\0';
    drm_format_name(fb_format, fb_format_name);

    if (parse_size(argv[2], &wait_seconds, 120) != 0 ||
            parse_size(argv[3], &hold_seconds, 7200) != 0 ||
            parse_size(argv[4], &delay_seconds, 600) != 0 ||
            parse_u32(argv[12], &connector_id) != 0 ||
            parse_u32(argv[13], &crtc_id) != 0 ||
            parse_u32(argv[14], &plane_id) != 0 ||
            parse_u32(argv[15], &width) != 0 ||
            parse_u32(argv[16], &height) != 0 ||
            width == 0 || height == 0) {
        kmsgf("event=payload_arg_failed line=%d command=%s label=%s",
            line_number, command_name, label);
        return -1;
    }
    drm_keyboard_shell_write_checkpoint(display_summary_path, label, card_path,
        "parsed", step, saved_errno, waited, connector_id, crtc_id, plane_id,
        width, height, fb_id, fb_format_name, fb_method, &display_ctx);

    kmsgf("event=payload_drm_keyboard_shell_begin line=%d label=%s card=%s wait=%zu hold=%s delay=%s usb=%s host_action=%d static_display_only=%d conn=%u crtc=%u plane=%u mode=%ux%u",
        line_number, label, card_path, wait_seconds, argv[3], argv[4],
        argv[5], host_action, static_display_only, connector_id, crtc_id,
        plane_id, width, height);
    payload_acm_markerf("event=payload_drm_keyboard_shell_begin label=%s wait=%zu hold=%s delay=%s usb=%s static=%d",
        label, wait_seconds, argv[3], argv[4], argv[5],
        static_display_only);
    payload_hid_markerf("drm_kbdshell_begin wait=%zu hold=%s delay=%s",
        wait_seconds, argv[3], argv[4]);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_keyboard_shell_begin wait=%zu hold=%s delay=%s",
        wait_seconds, argv[3], argv[4]);
#endif

    step = "open";
    drm_keyboard_shell_write_checkpoint(display_summary_path, label, card_path,
        "before_open", step, saved_errno, waited, connector_id, crtc_id,
        plane_id, width, height, fb_id, fb_format_name, fb_method,
        &display_ctx);
    for (waited = 0; waited <= wait_seconds; waited++) {
        (void)drm_try_create_card_node(card_path);
        fd = open(card_path, O_RDWR | O_CLOEXEC);
        if (fd >= 0) {
            break;
        }
        saved_errno = errno;
        if (waited < wait_seconds) {
            sleep(1);
        }
    }
    if (fd < 0) {
        drm_keyboard_shell_write_checkpoint(display_summary_path, label,
            card_path, "open_failed_shell_fallback", step, saved_errno, waited,
            connector_id, crtc_id, plane_id, width, height, fb_id,
            fb_format_name, fb_method, &display_ctx);
        goto shell_only;
    }
    drm_keyboard_shell_write_checkpoint(display_summary_path, label, card_path,
        "after_open", step, saved_errno, waited, connector_id, crtc_id,
        plane_id, width, height, fb_id, fb_format_name, fb_method,
        &display_ctx);

    step = "set_master";
    {
        /* @ref LLP 0138#workstream-a-close-or-pivot-d6 — errno=13 root cause:
         * the primer's atomic child keeps the first (implicitly master) DRM
         * fd open through its hold window, so this second fd starts
         * non-master and every master-required ioctl fails EACCES. Acquire
         * master with a bounded retry sized to outlast the primer hold; on
         * failure continue rather than abort so downstream errno evidence
         * still separates master-never-acquired from
         * master-acquired-but-still-failing. */
        int sm_ret = -1;
        int sm_errno = 0;
        int sm_attempt = 0;
        while (sm_attempt < 30) {
            sm_attempt++;
            sm_ret = ioctl(fd, DRM_IOCTL_SET_MASTER, 0);
            if (sm_ret == 0) {
                break;
            }
            sm_errno = errno;
            sleep(1);
        }
        saved_errno = sm_ret == 0 ? 0 : sm_errno;
        kmsgf("event=payload_drm_keyboard_shell_set_master label=%s attempts=%d result=%s errno=%d",
            label, sm_attempt, sm_ret == 0 ? "ok" : "failed", saved_errno);
        drm_keyboard_shell_write_checkpoint(display_summary_path, label,
            card_path,
            sm_ret == 0 ? "after_set_master" : "set_master_failed_continue",
            step, saved_errno, waited, connector_id, crtc_id, plane_id, width,
            height, fb_id, fb_format_name, fb_method, &display_ctx);
    }

    step = "resources";
    drm_keyboard_shell_write_checkpoint(display_summary_path, label, card_path,
        "before_resources", step, saved_errno, waited, connector_id, crtc_id,
        plane_id, width, height, fb_id, fb_format_name, fb_method,
        &display_ctx);
    if (drm_get_resources(fd, &res, &connectors, &crtcs) != 0) {
        saved_errno = errno;
        drm_keyboard_shell_write_checkpoint(display_summary_path, label,
            card_path, "resources_failed_shell_fallback", step, saved_errno,
            waited, connector_id, crtc_id, plane_id, width, height, fb_id,
            fb_format_name, fb_method, &display_ctx);
        goto shell_only;
    }
    free(connectors);
    free(crtcs);
    connectors = 0;
    crtcs = 0;
    drm_keyboard_shell_write_checkpoint(display_summary_path, label, card_path,
        "after_resources", step, saved_errno, waited, connector_id, crtc_id,
        plane_id, width, height, fb_id, fb_format_name, fb_method,
        &display_ctx);

    step = "atomic_cap";
    drm_keyboard_shell_write_checkpoint(display_summary_path, label, card_path,
        "before_atomic_cap", step, saved_errno, waited, connector_id, crtc_id,
        plane_id, width, height, fb_id, fb_format_name, fb_method,
        &display_ctx);
    if (drm_set_client_cap(fd, DRM_CLIENT_CAP_ATOMIC, 1) != 0 ||
            drm_set_client_cap(fd, DRM_CLIENT_CAP_UNIVERSAL_PLANES, 1) != 0) {
        saved_errno = errno;
        drm_keyboard_shell_write_checkpoint(display_summary_path, label,
            card_path, "atomic_cap_failed_shell_fallback", step, saved_errno,
            waited, connector_id, crtc_id, plane_id, width, height, fb_id,
            fb_format_name, fb_method, &display_ctx);
        goto shell_only;
    }
    drm_keyboard_shell_write_checkpoint(display_summary_path, label, card_path,
        "after_atomic_cap", step, saved_errno, waited, connector_id, crtc_id,
        plane_id, width, height, fb_id, fb_format_name, fb_method,
        &display_ctx);

    step = "active_mode";
    drm_keyboard_shell_write_checkpoint(display_summary_path, label, card_path,
        "before_active_mode", step, saved_errno, waited, connector_id, crtc_id,
        plane_id, width, height, fb_id, fb_format_name, fb_method,
        &display_ctx);
    if (drm_get_active_crtc_mode_for_target(fd, crtc_id, width, height,
                &mode) != 0) {
        saved_errno = errno;
        drm_keyboard_shell_write_checkpoint(display_summary_path, label,
            card_path, "active_mode_failed_connector_lookup", step,
            saved_errno, waited, connector_id, crtc_id, plane_id, width,
            height, fb_id, fb_format_name, fb_method, &display_ctx);
        step = "mode";
        drm_keyboard_shell_write_checkpoint(display_summary_path, label,
            card_path, "before_mode", step, saved_errno, waited, connector_id,
            crtc_id, plane_id, width, height, fb_id, fb_format_name,
            fb_method, &display_ctx);
        if (drm_find_target_mode(fd, connector_id, width, height, 0,
                    &mode, 0, 0) != 0) {
            saved_errno = errno;
            drm_keyboard_shell_write_checkpoint(display_summary_path, label,
                card_path, "mode_failed_shell_fallback", step, saved_errno,
                waited, connector_id, crtc_id, plane_id, width, height,
                fb_id, fb_format_name, fb_method, &display_ctx);
            goto shell_only;
        }
        drm_keyboard_shell_write_checkpoint(display_summary_path, label,
            card_path, "after_mode", step, saved_errno, waited, connector_id,
            crtc_id, plane_id, width, height, fb_id, fb_format_name,
            fb_method, &display_ctx);
    } else {
        drm_keyboard_shell_write_checkpoint(display_summary_path, label,
            card_path, "after_active_mode", step, saved_errno, waited,
            connector_id, crtc_id, plane_id, width, height, fb_id,
            fb_format_name, fb_method, &display_ctx);
    }

    step = "plane_format";
    drm_keyboard_shell_write_checkpoint(display_summary_path, label, card_path,
        "before_plane_format", step, saved_errno, waited, connector_id,
        crtc_id, plane_id, width, height, fb_id, fb_format_name, fb_method,
        &display_ctx);
    {
        struct drm_mode_get_plane selected_plane;
        uint32_t *plane_formats = 0;
        int supports_ab24;
        int supports_xr24;

        if (drm_load_plane(fd, plane_id, &selected_plane,
                    &plane_formats) != 0) {
            saved_errno = errno;
            drm_keyboard_shell_write_checkpoint(display_summary_path, label,
                card_path, "plane_format_failed_shell_fallback", step,
                saved_errno, waited, connector_id, crtc_id, plane_id, width,
                height, fb_id, fb_format_name, fb_method, &display_ctx);
            goto shell_only;
        }
        supports_ab24 = drm_plane_supports_format(plane_formats,
            selected_plane.count_format_types, DRM_FORMAT_ABGR8888);
        supports_xr24 = drm_plane_supports_format(plane_formats,
            selected_plane.count_format_types, DRM_FORMAT_XRGB8888);
        free(plane_formats);
        // @ref LLP 0120#interactive-text-input-contract - the RM69260 primer path that produces visible D3 text uses XR24 on this plane; prefer it for the D6 shell and fall back only if the plane lacks XR24.
        if (!supports_xr24 && supports_ab24) {
            fb_format = DRM_FORMAT_ABGR8888;
            drm_format_name(fb_format, fb_format_name);
        } else if (!supports_xr24) {
            saved_errno = EINVAL;
            drm_keyboard_shell_write_checkpoint(display_summary_path, label,
                card_path, "plane_format_unsupported_shell_fallback", step,
                saved_errno, waited, connector_id, crtc_id, plane_id, width,
                height, fb_id, fb_format_name, fb_method, &display_ctx);
            goto shell_only;
        }
    }
    drm_keyboard_shell_write_checkpoint(display_summary_path, label, card_path,
        "after_plane_format", step, saved_errno, waited, connector_id,
        crtc_id, plane_id, width, height, fb_id, fb_format_name, fb_method,
        &display_ctx);

    step = "buffer";
    drm_keyboard_shell_write_checkpoint(display_summary_path, label, card_path,
        "before_buffer", step, saved_errno, waited, connector_id, crtc_id,
        plane_id, width, height, fb_id, fb_format_name, fb_method,
        &display_ctx);
    if (drm_create_smoke_buffer(fd, &mode, fb_format, label, &dumb, &map,
                &fb_id, fb_method) != 0) {
        saved_errno = errno;
        drm_keyboard_shell_write_checkpoint(display_summary_path, label,
            card_path, "buffer_failed_shell_fallback", step, saved_errno,
            waited, connector_id, crtc_id, plane_id, width, height, fb_id,
            fb_format_name, fb_method, &display_ctx);
        goto shell_only;
    }

    display_ctx.fd = fd;
    display_ctx.crtc_id = crtc_id;
    display_ctx.plane_id = plane_id;
    display_ctx.fb_id = fb_id;
    display_ctx.mode = &mode;
    display_ctx.pixels = (uint32_t *)map;
    display_ctx.pitch = dumb.pitch;
    display_ctx.width = dumb.width;
    display_ctx.height = dumb.height;
    display_ctx.map_size = (size_t)dumb.size;
    display_ctx.repaint = 0;
    drm_keyboard_shell_write_checkpoint(display_summary_path, label, card_path,
        "after_buffer", step, saved_errno, waited, connector_id, crtc_id,
        plane_id, width, height, fb_id, fb_format_name, fb_method,
        &display_ctx);
    {
        struct expose_usb_host_snapshot initial_snapshot;

        drm_keyboard_shell_write_checkpoint(display_summary_path, label,
            card_path, "before_initial_draw", step, saved_errno, waited,
            connector_id, crtc_id, plane_id, width, height, fb_id,
            fb_format_name, fb_method, &display_ctx);
        usb_host_snapshot_capture(&initial_snapshot, 0);
        previous_display_ctx = g_keyboard_command_display;
        g_keyboard_command_display = &display_ctx;
        if (static_display_only) {
            keyboard_shell_static_display_update(&display_ctx, label, 0,
                hold_seconds, 1);
        } else {
            keyboard_shell_display_update(label, 0, hold_seconds,
                (unsigned int)delay_seconds, &initial_snapshot, 0, 0, 0, 0, 0,
                "KEY", "", "", 0, 0, 0, "-", 1);
        }
        g_keyboard_command_display = previous_display_ctx;
        drm_keyboard_shell_write_checkpoint(display_summary_path, label,
            card_path, "after_initial_draw", step, saved_errno, waited,
            connector_id, crtc_id, plane_id, width, height, fb_id,
            fb_format_name, fb_method, &display_ctx);
    }

    step = "atomic_test";
    drm_keyboard_shell_write_checkpoint(display_summary_path, label, card_path,
        "before_atomic_test", step, saved_errno, waited, connector_id, crtc_id,
        plane_id, width, height, fb_id, fb_format_name, fb_method,
        &display_ctx);
    if (drm_atomic_smoke_apply(fd, connector_id, crtc_id, plane_id, fb_id,
                &mode, 1, 0, 199001, &target_options) != 0) {
        saved_errno = errno;
        drm_keyboard_shell_write_checkpoint(display_summary_path, label,
            card_path, "atomic_test_failed_plane_only_try", step, saved_errno,
            waited, connector_id, crtc_id, plane_id, width, height, fb_id,
            fb_format_name, fb_method, &display_ctx);
        step = "plane_only_test";
        drm_keyboard_shell_write_checkpoint(display_summary_path, label,
            card_path, "before_plane_only_test", step, saved_errno, waited,
            connector_id, crtc_id, plane_id, width, height, fb_id,
            fb_format_name, fb_method, &display_ctx);
        if (drm_atomic_plane_only_apply(fd, crtc_id, plane_id, fb_id, &mode,
                    1, 199101) == 0) {
            drm_keyboard_shell_write_checkpoint(display_summary_path, label,
                card_path, "after_plane_only_test", step, 0, waited,
                connector_id, crtc_id, plane_id, width, height, fb_id,
                fb_format_name, fb_method, &display_ctx);
            step = "plane_only_commit";
            drm_keyboard_shell_write_checkpoint(display_summary_path, label,
                card_path, "before_plane_only_commit", step, 0, waited,
                connector_id, crtc_id, plane_id, width, height, fb_id,
                fb_format_name, fb_method, &display_ctx);
            if (drm_atomic_plane_only_apply(fd, crtc_id, plane_id, fb_id,
                        &mode, 0, 199102) == 0) {
                saved_errno = 0;
                display_ctx.repaint = 1;
                result_name = "display_open_plane_only";
                drm_keyboard_shell_write_checkpoint(display_summary_path,
                    label, card_path, "after_plane_only_commit", step,
                    saved_errno, waited, connector_id, crtc_id, plane_id,
                    width, height, fb_id, fb_format_name, fb_method,
                    &display_ctx);
                goto shell_only;
            }
            saved_errno = errno;
            drm_keyboard_shell_write_checkpoint(display_summary_path, label,
                card_path, "plane_only_commit_failed_setplane_try", step,
                saved_errno, waited, connector_id, crtc_id, plane_id, width,
                height, fb_id, fb_format_name, fb_method, &display_ctx);
        } else {
            saved_errno = errno;
            drm_keyboard_shell_write_checkpoint(display_summary_path, label,
                card_path, "plane_only_test_failed_setplane_try", step,
                saved_errno, waited, connector_id, crtc_id, plane_id, width,
                height, fb_id, fb_format_name, fb_method, &display_ctx);
        }
        step = "setplane_commit";
        drm_keyboard_shell_write_checkpoint(display_summary_path, label,
            card_path, "before_setplane_commit", step, saved_errno, waited,
            connector_id, crtc_id, plane_id, width, height, fb_id,
            fb_format_name, fb_method, &display_ctx);
        if (drm_setplane_smoke_apply(fd, crtc_id, plane_id, fb_id, &mode,
                    199103) == 0) {
            saved_errno = 0;
            display_ctx.repaint = 1;
            result_name = "display_open_setplane";
            drm_keyboard_shell_write_checkpoint(display_summary_path, label,
                card_path, "after_setplane_commit", step, saved_errno, waited,
                connector_id, crtc_id, plane_id, width, height, fb_id,
                fb_format_name, fb_method, &display_ctx);
            goto shell_only;
        }
        saved_errno = errno;
        drm_keyboard_shell_write_checkpoint(display_summary_path, label,
            card_path, "setplane_commit_failed_shell_fallback", step,
            saved_errno, waited, connector_id, crtc_id, plane_id, width,
            height, fb_id, fb_format_name, fb_method, &display_ctx);
        goto shell_only;
    }
    drm_keyboard_shell_write_checkpoint(display_summary_path, label, card_path,
        "after_atomic_test", step, saved_errno, waited, connector_id, crtc_id,
        plane_id, width, height, fb_id, fb_format_name, fb_method,
        &display_ctx);
    step = "atomic_commit";
    drm_keyboard_shell_write_checkpoint(display_summary_path, label, card_path,
        "before_atomic_commit", step, saved_errno, waited, connector_id,
        crtc_id, plane_id, width, height, fb_id, fb_format_name, fb_method,
        &display_ctx);
    if (drm_atomic_smoke_apply(fd, connector_id, crtc_id, plane_id, fb_id,
                &mode, 0, 1, 199002, &target_options) != 0) {
        saved_errno = errno;
        drm_keyboard_shell_write_checkpoint(display_summary_path, label,
            card_path, "atomic_commit_failed_shell_fallback", step,
            saved_errno, waited, connector_id, crtc_id, plane_id, width,
            height, fb_id, fb_format_name, fb_method, &display_ctx);
        goto shell_only;
    }
    display_ctx.repaint = 1;
    result_name = "display_open";
    drm_keyboard_shell_write_checkpoint(display_summary_path, label, card_path,
        "after_atomic_commit", step, saved_errno, waited, connector_id,
        crtc_id, plane_id, width, height, fb_id, fb_format_name, fb_method,
        &display_ctx);

shell_only:
    if (connectors != 0) {
        free(connectors);
    }
    if (crtcs != 0) {
        free(crtcs);
    }
    if (static_display_only) {
        if (strncmp(result_name, "display_open", 12) == 0) {
            size_t static_elapsed;

            step = "static_hold";
            for (static_elapsed = 0; static_elapsed <= hold_seconds;
                    static_elapsed++) {
                int force_log = static_elapsed == 0 ||
                    static_elapsed == hold_seconds ||
                    (static_elapsed % 10) == 0;

                keyboard_shell_static_display_update(&display_ctx, label,
                    static_elapsed, hold_seconds, force_log);
                if (force_log) {
                    kmsgf("event=payload_drm_keyboard_shell_static_hold label=%s elapsed=%zu hold=%zu draw_count=%u draw_failed=%d",
                        label, static_elapsed, hold_seconds,
                        display_ctx.draw_count, display_ctx.draw_failed);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                    pmsg_markerf("event=payload_drm_keyboard_shell_static_hold elapsed=%zu hold=%zu draw=%u failed=%d",
                        static_elapsed, hold_seconds, display_ctx.draw_count,
                        display_ctx.draw_failed);
#endif
                }
                if (static_elapsed < hold_seconds) {
                    sleep(1);
                }
            }
            shell_ret = display_ctx.draw_failed ? -1 : 0;
            shell_errno = display_ctx.draw_failed ? display_ctx.last_errno : 0;
        } else {
            shell_ret = -1;
            shell_errno = saved_errno;
        }
        goto finish;
    }
    shell_argv[0] = (char *)label;
    shell_argv[1] = argv[3];
    shell_argv[2] = argv[4];
    shell_argv[3] = argv[5];
    shell_argv[4] = (char *)summary_path;
    shell_argv[5] = (char *)line_path;
    shell_argv[6] = (char *)result_path;
    shell_argv[7] = (char *)transcript_path;
    shell_argv[8] = (char *)marker_path;
    previous_display_ctx = g_keyboard_command_display;
    if (strncmp(result_name, "display_open", 12) == 0) {
        g_keyboard_command_display = &display_ctx;
    }
    drm_keyboard_shell_write_checkpoint(display_summary_path, label, card_path,
        "before_line_editor_loop", step, saved_errno, waited, connector_id,
        crtc_id, plane_id, width, height, fb_id, fb_format_name, fb_method,
        &display_ctx);
    errno = 0;
    shell_ret = cmd_keyboard_shell_host_action_loop(line_number, 9,
        shell_argv, 1, host_action, command_name);
    shell_errno = shell_ret == 0 ? 0 : errno;
    g_keyboard_command_display = previous_display_ctx;
    drm_keyboard_shell_write_checkpoint(display_summary_path, label, card_path,
        "after_line_editor_loop", step, saved_errno, waited, connector_id,
        crtc_id, plane_id, width, height, fb_id, fb_format_name, fb_method,
        &display_ctx);

finish:
    if (fd >= 0) {
        struct drm_mode_card_res post_res;
        uint32_t *post_connectors = 0;
        uint32_t *post_crtcs = 0;

        memset(&post_res, 0, sizeof(post_res));
        if (drm_get_resources(fd, &post_res, &post_connectors,
                    &post_crtcs) == 0) {
            post_resources_ok = 1;
        }
        free(post_connectors);
        free(post_crtcs);
    }

    if (drm_keyboard_command_write_display_summary(display_summary_path,
                label, card_path, result_name, step, saved_errno, waited,
                connector_id, crtc_id, plane_id, width, height, fb_id,
                fb_format_name, fb_method, shell_ret, shell_errno,
                post_resources_ok, &display_ctx) != 0) {
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, display_summary_path, errno);
    }
    if (fd >= 0) {
        drm_destroy_smoke_buffer(fd, &dumb, &map, &fb_id);
        (void)close(fd);
    }

    kmsgf("event=payload_drm_keyboard_shell_done line=%d label=%s result=%s step=%s errno=%d shell_ret=%d shell_errno=%d post_resources=%d draw_count=%u draw_failed=%d static_display_only=%d",
        line_number, label, result_name, step, saved_errno, shell_ret,
        shell_errno, post_resources_ok, display_ctx.draw_count,
        display_ctx.draw_failed, static_display_only);
    payload_acm_markerf("event=payload_drm_keyboard_shell_done label=%s result=%s shell_ret=%d draw=%u failed=%d static=%d",
        label, result_name, shell_ret, display_ctx.draw_count,
        display_ctx.draw_failed, static_display_only);
    payload_hid_markerf("drm_kbdshell_done r=%s shell=%d draw=%u static=%d",
        result_name, shell_ret, display_ctx.draw_count, static_display_only);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_keyboard_shell_done result=%s shell_ret=%d draw=%u failed=%d static=%d",
        result_name, shell_ret, display_ctx.draw_count,
        display_ctx.draw_failed, static_display_only);
#endif
    return shell_ret;
}

static int cmd_drm_keyboard_shell_nothing_ssusb_loop(int line_number,
        char **argv) {
    return cmd_drm_keyboard_shell_host_action_loop(line_number, argv,
        EXPOSE_KEYBOARD_HOST_ACTION_NOTHING_SSUSB,
        "drm-keyboard-shell-session-nothing-ssusb-loop", 0);
}

static int cmd_drm_keyboard_shell_pixel_direct_role_host_loop(int line_number,
        char **argv) {
    return cmd_drm_keyboard_shell_host_action_loop(line_number, argv,
        EXPOSE_KEYBOARD_HOST_ACTION_PIXEL_DIRECT_ROLE_HOST,
        "drm-keyboard-shell-session-pixel-direct-role-host-loop", 0);
}

static int cmd_drm_keyboard_shell_static_display(int line_number,
        char **argv) {
    char *shell_argv[17];

    shell_argv[0] = argv[0];
    shell_argv[1] = argv[1];
    shell_argv[2] = argv[2];
    shell_argv[3] = argv[3];
    shell_argv[4] = (char *)"0";
    shell_argv[5] = (char *)"0";
    shell_argv[6] = argv[4];
    shell_argv[7] = (char *)"/tmp/expose-control/static-shell-line.txt";
    shell_argv[8] = (char *)"/tmp/expose-control/static-shell-result.txt";
    shell_argv[9] = (char *)"/tmp/expose-control/static-shell-transcript.txt";
    shell_argv[10] = (char *)"/tmp/expose-control/static-shell-marker.txt";
    shell_argv[11] = argv[4];
    shell_argv[12] = argv[5];
    shell_argv[13] = argv[6];
    shell_argv[14] = argv[7];
    shell_argv[15] = argv[8];
    shell_argv[16] = argv[9];
    // @ref LLP 0134#n-pink — Pink 012 isolates D6 banner rendering before reintroducing SSUSB host or line-editor behavior.
    return cmd_drm_keyboard_shell_host_action_loop(line_number, shell_argv,
        EXPOSE_KEYBOARD_HOST_ACTION_OBSERVE_ONLY,
        "drm-keyboard-shell-static-display", 1);
}

static int run_command(int line_number, char *line) {
    char *command;
    char *argv[32];
    char *saveptr = 0;
    int argc = 0;

    command = strtok_r(line, " \t", &saveptr);
    if (command == 0) {
        return 0;
    }

    if (strcmp(command, "log") == 0) {
        return cmd_log(line_number, saveptr != 0 ? saveptr : (char *)"");
    }

    if (strcmp(command, "write-file-line-rest") == 0) {
        return cmd_write_file_line_rest(line_number, &saveptr, 0);
    }
    if (strcmp(command, "write-file-line-rest-optional") == 0) {
        return cmd_write_file_line_rest(line_number, &saveptr, 1);
    }

    while (argc < (int)(sizeof(argv) / sizeof(argv[0])) &&
            (argv[argc] = strtok_r(0, " \t", &saveptr)) != 0) {
        argc++;
    }

    // @ref LLP 0138#workstream-b-make-privileged-stage0-execution-fail-safely -
    // Reject argument overflow instead of silently truncating at the argv[]
    // limit. If another token remains after the array is full, the recipe line
    // has more arguments than any command accepts; fail closed rather than
    // dispatch a command with a quietly-dropped tail.
    if (argc == (int)(sizeof(argv) / sizeof(argv[0])) &&
            strtok_r(0, " \t", &saveptr) != 0) {
        kmsgf("event=payload_arg_overflow line=%d command=%s argc_limit=%d",
            line_number, command, argc);
        payload_acm_markerf("event=payload_arg_overflow line=%d command=%s",
            line_number, command);
        return -1;
    }

    if (strcmp(command, "read-file") == 0 && argc == 4) {
        return cmd_read_file(line_number, argv);
    }
    if (strcmp(command, "read-file-chunks") == 0 && argc == 5) {
        return cmd_read_file_chunks(line_number, argv);
    }
    if (strcmp(command, "read-file-chunks-optional") == 0 && argc == 5) {
        return cmd_read_file_chunks_optional(line_number, argv);
    }
    if (strcmp(command, "read-file-chunks-timeout-optional") == 0 &&
            argc == 6) {
        return cmd_read_file_chunks_timeout_optional(line_number, argv);
    }
    if (strcmp(command, "file-grep") == 0 && argc == 6) {
        return cmd_file_grep(line_number, argv, 0);
    }
    if (strcmp(command, "file-grep-optional") == 0 && argc == 6) {
        return cmd_file_grep(line_number, argv, 1);
    }
    if (strcmp(command, "scan-file-string") == 0 && argc == 6) {
        return cmd_scan_file_string(line_number, argv, 0);
    }
    if (strcmp(command, "scan-file-string-optional") == 0 && argc == 6) {
        return cmd_scan_file_string(line_number, argv, 1);
    }
    if (strcmp(command, "read-file-hex") == 0 && argc == 5) {
        return cmd_read_file_hex(line_number, argv);
    }
    if (strcmp(command, "read-file-hex-optional") == 0 && argc == 5) {
        return cmd_read_file_hex_optional(line_number, argv);
    }
    if (strcmp(command, "sleep") == 0 && argc == 1) {
        return cmd_sleep_seconds(line_number, argv);
    }
    if (strcmp(command, "load-noncredit-module-list") == 0 && argc == 3) {
        return cmd_load_noncredit_module_list(line_number, argv);
    }
    if (strcmp(command, "load-sgm-force-module") == 0 && argc == 4) {
        return cmd_load_sgm_force_module(line_number, argv);
    }
    if (strcmp(command, "load-glyph-led-module") == 0 && argc == 1) {
        return cmd_load_glyph_led_module(line_number, argv);
    }
    if (strcmp(command, "load-focaltech-touch-chain") == 0 && argc == 1) {
        return cmd_load_focaltech_touch_chain(line_number, argv);
    }
    if (strcmp(command, "wait-path-durable-optional") == 0 && argc == 4) {
        return cmd_wait_path_durable_optional(line_number, argv);
    }
    if (strcmp(command, "wait-path-optional") == 0 && argc == 3) {
        return cmd_wait_path_optional(line_number, argv);
    }
    if (strcmp(command, "wait-path-required") == 0 && argc == 3) {
        return cmd_wait_path_required(line_number, argv);
    }
    if (strcmp(command, "run-exact-drm-touch") == 0 &&
            (argc == 3 || argc == 4 || argc == 5 || argc == 6 || argc == 7 ||
                    argc == 8)) {
        return cmd_run_exact_drm_touch(line_number, argc, argv);
    }
    if (strcmp(command, "create-rt6010-richtap-node") == 0 && argc == 1) {
        return cmd_create_rt6010_richtap_node(line_number, argv);
    }
    if (strcmp(command, "write-file-text") == 0 && argc == 3) {
        return cmd_write_file_text(line_number, argv);
    }
    if (strcmp(command, "write-file-line") == 0 && argc == 3) {
        return cmd_write_file_line(line_number, argv, 0, 0);
    }
    if (strcmp(command, "append-file-line") == 0 && argc == 3) {
        return cmd_write_file_line(line_number, argv, 1, 0);
    }
    if (strcmp(command, "write-file-line-optional") == 0 && argc == 3) {
        return cmd_write_file_line(line_number, argv, 0, 1);
    }
    if (strcmp(command, "append-file-line-optional") == 0 && argc == 3) {
        return cmd_write_file_line(line_number, argv, 1, 1);
    }
    if (strcmp(command, "write-file-hexline") == 0 && argc == 3) {
        return cmd_write_file_hexline(line_number, argv, 0);
    }
    if (strcmp(command, "write-file-hexline-optional") == 0 && argc == 3) {
        return cmd_write_file_hexline(line_number, argv, 1);
    }
    if (strcmp(command, "disconnect-usb-gadget") == 0 && argc == 2) {
        return cmd_disconnect_usb_gadget(line_number, argv);
    }
    if (strcmp(command, "read-block") == 0 && argc == 5) {
        return cmd_read_block(line_number, argv);
    }
    if (strcmp(command, "list-dir") == 0 && (argc == 4 || argc == 5)) {
        return cmd_list_dir(line_number, argc, argv, 0);
    }
    if (strcmp(command, "list-dir-optional") == 0 && (argc == 4 || argc == 5)) {
        return cmd_list_dir_optional(line_number, argc, argv, 0);
    }
    if (strcmp(command, "list-dir-durable") == 0 && (argc == 4 || argc == 5)) {
        return cmd_list_dir(line_number, argc, argv, 1);
    }
    if (strcmp(command, "list-dir-durable-optional") == 0 &&
            (argc == 4 || argc == 5)) {
        return cmd_list_dir_optional(line_number, argc, argv, 1);
    }
    if (strcmp(command, "mount-debugfs") == 0 && argc == 2) {
        return cmd_mount_debugfs(line_number, argv);
    }
    if (strcmp(command, "mount-tracefs") == 0 && argc == 2) {
        return cmd_mount_tracefs(line_number, argv);
    }
    if (strcmp(command, "mount-block-ro") == 0 && argc == 5) {
        return cmd_mount_block_ro(line_number, argv, 0);
    }
    if (strcmp(command, "mount-block-ro-optional") == 0 && argc == 5) {
        return cmd_mount_block_ro(line_number, argv, 1);
    }
    if (strcmp(command, "mount-block-range-erofs-ro") == 0 && argc == 6) {
        return cmd_mount_block_range_erofs_ro(line_number, argv);
    }
    if (strcmp(command, "mount-block-rw") == 0 && argc == 5) {
        return cmd_mount_block_rw(line_number, argv, 0);
    }
    if (strcmp(command, "mount-block-rw-optional") == 0 && argc == 5) {
        return cmd_mount_block_rw(line_number, argv, 1);
    }
    if (strcmp(command, "remount-path-rw") == 0 && argc == 2) {
        return cmd_remount_path(line_number, argv, 1);
    }
    if (strcmp(command, "remount-path-ro") == 0 && argc == 2) {
        return cmd_remount_path(line_number, argv, 0);
    }
    if (strcmp(command, "write-file-create-text") == 0 && argc == 3) {
        return cmd_write_file_create_text(line_number, argv);
    }
    if (strcmp(command, "write-file-durable-text") == 0 && argc == 3) {
        return cmd_write_file_durable_text(line_number, argv);
    }
    if (strcmp(command, "dump-sysfs-to-durable") == 0 && argc == 4) {
        return cmd_dump_sysfs_to_durable(line_number, argv, 0);
    }
    if (strcmp(command, "dump-sysfs-to-durable-optional") == 0 && argc == 4) {
        return cmd_dump_sysfs_to_durable(line_number, argv, 1);
    }
    if (strcmp(command, "copy-file-to-durable") == 0 && argc == 4) {
        return cmd_copy_file_to_durable(line_number, argv, 0);
    }
    if (strcmp(command, "copy-file-to-durable-optional") == 0 && argc == 4) {
        return cmd_copy_file_to_durable(line_number, argv, 1);
    }
    if (strcmp(command, "copy-file-raw-to-durable") == 0 && argc == 4) {
        return cmd_copy_file_raw_to_durable(line_number, argv, 0);
    }
    if (strcmp(command, "copy-file-raw-to-durable-optional") == 0 &&
            argc == 4) {
        return cmd_copy_file_raw_to_durable(line_number, argv, 1);
    }
    if (strcmp(command, "write-block") == 0 && argc == 4) {
        return cmd_write_block(line_number, argv, 0);
    }
    if (strcmp(command, "write-block-optional") == 0 && argc == 4) {
        return cmd_write_block(line_number, argv, 1);
    }
    if (strcmp(command, "write-block-from-file") == 0 && argc == 5) {
        return cmd_write_block_from_file(line_number, argv, 0);
    }
    if (strcmp(command, "write-block-from-file-optional") == 0 && argc == 5) {
        return cmd_write_block_from_file(line_number, argv, 1);
    }
    if (strcmp(command, "umount-path") == 0 && argc == 2) {
        return cmd_umount_path(line_number, argv, 0);
    }
    if (strcmp(command, "umount-path-optional") == 0 && argc == 2) {
        return cmd_umount_path(line_number, argv, 1);
    }
    if (strcmp(command, "chmod-path") == 0 && argc == 3) {
        return cmd_chmod_path(line_number, argv, 0);
    }
    if (strcmp(command, "chmod-path-optional") == 0 && argc == 3) {
        return cmd_chmod_path(line_number, argv, 1);
    }
    if (strcmp(command, "chown-path") == 0 && argc == 4) {
        return cmd_chown_path(line_number, argv, 0);
    }
    if (strcmp(command, "chown-path-optional") == 0 && argc == 4) {
        return cmd_chown_path(line_number, argv, 1);
    }
    if (strcmp(command, "stat") == 0 && argc == 2) {
        return cmd_stat(line_number, argv);
    }
    if (strcmp(command, "stat-optional") == 0 && argc == 2) {
        return cmd_stat_optional(line_number, argv);
    }
    if (strcmp(command, "readlink") == 0 && argc == 4) {
        return cmd_readlink_path(line_number, argv, 0);
    }
    if (strcmp(command, "readlink-optional") == 0 && argc == 4) {
        return cmd_readlink_path(line_number, argv, 1);
    }
    if (strcmp(command, "find-file-string") == 0 && argc == 7) {
        return cmd_find_file_string(line_number, argv, 0);
    }
    if (strcmp(command, "find-file-string-optional") == 0 && argc == 7) {
        return cmd_find_file_string(line_number, argv, 1);
    }
    if (strcmp(command, "find-path-name") == 0 && argc == 6) {
        return cmd_find_path_name(line_number, argv, 0);
    }
    if (strcmp(command, "find-path-name-optional") == 0 && argc == 6) {
        return cmd_find_path_name(line_number, argv, 1);
    }
    if (strcmp(command, "kmsg-grep") == 0 && argc == 5) {
        return cmd_kmsg_grep(line_number, argv, 0, 0, 0);
    }
    if (strcmp(command, "kmsg-grep-optional") == 0 && argc == 5) {
        return cmd_kmsg_grep(line_number, argv, 1, 0, 0);
    }
    if (strcmp(command, "kmsg-grep-quiet") == 0 && argc == 5) {
        return cmd_kmsg_grep(line_number, argv, 0, 0, 1);
    }
    if (strcmp(command, "kmsg-grep-quiet-optional") == 0 && argc == 5) {
        return cmd_kmsg_grep(line_number, argv, 1, 0, 1);
    }
    if (strcmp(command, "kmsg-grep-durable") == 0 && argc == 5) {
        return cmd_kmsg_grep(line_number, argv, 0, 1, 0);
    }
    if (strcmp(command, "kmsg-grep-durable-optional") == 0 && argc == 5) {
        return cmd_kmsg_grep(line_number, argv, 1, 1, 0);
    }
    if (strcmp(command, "kmsg-grep-durable-quiet") == 0 && argc == 5) {
        return cmd_kmsg_grep(line_number, argv, 0, 1, 1);
    }
    if (strcmp(command, "kmsg-grep-durable-quiet-optional") == 0 && argc == 5) {
        return cmd_kmsg_grep(line_number, argv, 1, 1, 1);
    }
    if (strcmp(command, "drm-vblank-sequence") == 0 && argc == 4) {
        return cmd_drm_vblank_sequence(line_number, argv, 0);
    }
    if (strcmp(command, "drm-vblank-sequence-sample") == 0 && argc == 5) {
        return cmd_drm_vblank_sequence(line_number, argv, 1);
    }
    if (strcmp(command, "drm-smoke") == 0 && (argc == 5 || argc == 6)) {
        return cmd_drm_smoke(line_number, argc, argv);
    }
    if (strcmp(command, "drm-inventory") == 0 && (argc == 5 || argc == 6)) {
        return cmd_drm_inventory(line_number, argc, argv);
    }
    if (strcmp(command, "drm-panel-feature-inventory") == 0 && argc == 6) {
        return cmd_drm_panel_feature_inventory(line_number, argv);
    }
    if (strcmp(command, "drm-crtc-property-atomic") == 0 && argc == 8) {
        return cmd_drm_crtc_property_atomic(line_number, argv);
    }
    if (strcmp(command, "drm-crtc-properties-atomic") == 0 &&
            argc >= 8 && ((argc - 6) % 2) == 0) {
        return cmd_drm_crtc_properties_atomic(line_number, argc, argv);
    }
    if (strcmp(command, "drm-visibility-diag") == 0 && argc == 8) {
        return cmd_drm_visibility_diag(line_number, argv);
    }
    if (strcmp(command, "drm-plane-props-diag") == 0 && argc == 5) {
        return cmd_drm_plane_props_diag(line_number, argv);
    }
    if (strcmp(command, "drm-core-state") == 0 && argc == 7) {
        return cmd_drm_core_state(line_number, argv);
    }
    if (strcmp(command, "drm-target-smoke") == 0 && (argc == 10 || argc == 11)) {
        return cmd_drm_target_smoke(line_number, argc, argv);
    }
    if (strcmp(command, "drm-target-test-sweep") == 0 &&
            (argc == 9 || argc == 10)) {
        return cmd_drm_target_test_sweep(line_number, argc, argv);
    }
    if (strcmp(command, "keyboard-hostdiag-loop") == 0 && argc == 5) {
        return cmd_keyboard_hostdiag_loop(line_number, argv);
    }
    if (strcmp(command, "keyboard-hostdiag-observe-loop") == 0 && argc == 5) {
        return cmd_keyboard_hostdiag_observe_loop(line_number, argv);
    }
    if (strcmp(command, "keyboard-hostdiag-nothing-ssusb-loop") == 0 && argc == 5) {
        return cmd_keyboard_hostdiag_nothing_ssusb_loop(line_number, argv);
    }
    if (strcmp(command, "keyboard-command-nothing-ssusb-loop") == 0 && argc == 6) {
        return cmd_keyboard_command_nothing_ssusb_loop(line_number, argv);
    }
    if (strcmp(command, "keyboard-shell-nothing-ssusb-loop") == 0 && argc == 8) {
        return cmd_keyboard_shell_nothing_ssusb_loop(line_number, argc, argv, 0);
    }
    if (strcmp(command, "keyboard-shell-session-nothing-ssusb-loop") == 0 &&
            argc == 9) {
        return cmd_keyboard_shell_nothing_ssusb_loop(line_number, argc, argv, 1);
    }
    if (strcmp(command, "keyboard-shell-pixel-direct-role-host-loop") == 0 &&
            argc == 8) {
        return cmd_keyboard_shell_pixel_direct_role_host_loop(line_number,
            argc, argv, 0);
    }
    if (strcmp(command, "keyboard-shell-session-pixel-direct-role-host-loop") == 0 &&
            argc == 9) {
        return cmd_keyboard_shell_pixel_direct_role_host_loop(line_number,
            argc, argv, 1);
    }
    if (strcmp(command, "drm-keyboard-command-nothing-ssusb-loop") == 0 &&
            argc == 14) {
        return cmd_drm_keyboard_command_nothing_ssusb_loop(line_number, argv);
    }
    if (strcmp(command, "drm-keyboard-shell-session-nothing-ssusb-loop") == 0 &&
            argc == 17) {
        return cmd_drm_keyboard_shell_nothing_ssusb_loop(line_number, argv);
    }
    if (strcmp(command, "drm-keyboard-shell-session-pixel-direct-role-host-loop") == 0 &&
            argc == 17) {
        return cmd_drm_keyboard_shell_pixel_direct_role_host_loop(line_number,
            argv);
    }
    if (strcmp(command, "drm-keyboard-shell-static-display") == 0 &&
            argc == 10) {
        return cmd_drm_keyboard_shell_static_display(line_number, argv);
    }
    if (strcmp(command, "reboot-auto") == 0 && argc == 0) {
        return cmd_reboot_auto(line_number);
    }

    kmsgf("event=payload_unknown_command line=%d command=%s argc=%d", line_number, command, argc);
    payload_acm_markerf("event=payload_unknown_command line=%d command=%s argc=%d",
        line_number, command, argc);
    payload_hid_markerf("cmd_unknown line=%d argc=%d", line_number, argc);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_unknown_command line=%d command=%.64s argc=%d",
        line_number, command, argc);
#endif
    return -1;
}

int main(int argc, char **argv) {
    const char *script_path = argc > 1 ? argv[1] : "/expose-rc";
    FILE *script;
    char line[1024];
    char raw_line[1024];
    int line_number = 0;
    int failures = 0;

    // @ref LLP 0157#1-tappable-counter-with-haptic-feedback — the fixed
    // real-touch runner and its surrounding evidence commands share this
    // bounded volatile workspace.  The payload tool owns the precondition so
    // it also works with the known-good acm-163 init, not only the later
    // noncredit shim that happened to create the directory first.
    if (mkdir("/tmp/expose-control", 0755) != 0 && errno != EEXIST) {
        kmsgf("event=payload_workspace_failed path=/tmp/expose-control errno=%d",
            errno);
        payload_acm_markerf("event=payload_workspace_failed path=/tmp/expose-control errno=%d",
            errno);
        return 1;
    }

    kmsgf("event=payload_enter script=%s argc=%d", script_path, argc);
    payload_acm_markerf("event=payload_enter script=%s argc=%d", script_path, argc);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_enter argc=%d", argc);
#endif

    script = fopen(script_path, "r");
    if (script == 0) {
        kmsgf("event=payload_open_failed script=%s errno=%d", script_path, errno);
        payload_acm_markerf("event=payload_open_failed script=%s errno=%d",
            script_path, errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_open_failed errno=%d", errno);
#endif
        return 1;
    }

    // @ref LLP 0138#workstream-b-make-privileged-stage0-execution-fail-safely -
    // item 9 fail-closed manifest gate. When a build pins an expected manifest
    // hash but the compute/compare is not yet wired, refuse to run rather than
    // execute an unverified recipe. Inert when the pin is empty (the default).
    if (EXPOSE_EXPECTED_RECIPE_SHA256[0] != '\0') {
        kmsgf("event=payload_manifest_verify_unimplemented expected=%s result=refuse",
            EXPOSE_EXPECTED_RECIPE_SHA256);
        payload_acm_markerf("event=payload_manifest_verify_unimplemented result=refuse");
        (void)fclose(script);
        return 1;
    }

    while (fgets(line, sizeof(line), script) != 0) {
        char *exec_line;
        int line_optional = 0;
        size_t line_len;

        line_number++;

        // @ref LLP 0138#workstream-b-make-privileged-stage0-execution-fail-safely -
        // Reject recipe lines that exceed the parser buffer. fgets fills the
        // buffer without a trailing newline when the physical line is longer
        // than the buffer; interpreting the next fgets chunk as a fresh command
        // is the known "tail reinterpreted as a command" weakness. Detect the
        // truncation, drain the remainder of the physical line so it is never
        // dispatched, and stop.
        line_len = strlen(line);
        if (line_len == sizeof(line) - 1 && line[line_len - 1] != '\n') {
            int drained;

            kmsgf("event=payload_line_too_long line=%d limit=%zu",
                line_number, sizeof(line) - 1);
            payload_acm_markerf("event=payload_line_too_long line=%d limit=%zu",
                line_number, sizeof(line) - 1);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_line_too_long line=%d", line_number);
#endif
            while ((drained = fgetc(script)) != '\n' && drained != EOF) {
                /* discard the remainder of the over-length physical line */
            }
            failures++;
            break;
        }

        trim_line(line);
        if (line[0] == '\0' || line[0] == '#') {
            continue;
        }

        // @ref LLP 0138#workstream-b-make-privileged-stage0-execution-fail-safely -
        // Continue-on-failure requires an explicit, reviewable per-line
        // construct. A line prefixed with "optional:" tolerates its own
        // failure; every other line is treated as a hard prerequisite.
        exec_line = line;
        if (strncmp(exec_line, "optional:", 9) == 0) {
            line_optional = 1;
            exec_line += 9;
            while (*exec_line == ' ' || *exec_line == '\t') {
                exec_line++;
            }
            if (*exec_line == '\0' || *exec_line == '#') {
                continue;
            }
        }

        strncpy(raw_line, exec_line, sizeof(raw_line) - 1);
        raw_line[sizeof(raw_line) - 1] = '\0';
        if (run_command(line_number, exec_line) != 0) {
            failures++;
            payload_acm_markerf("event=payload_command_failed line=%d optional=%d text=%.160s",
                line_number, line_optional, raw_line);
            payload_hid_markerf("cmd_fail line=%d text=%.48s", line_number, raw_line);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_command_failed line=%d optional=%d text=%.160s",
                line_number, line_optional, raw_line);
#endif
            // @ref LLP 0138#workstream-b-make-privileged-stage0-execution-fail-safely -
            // Stop on the first non-optional failure rather than continuing
            // past a broken prerequisite.
            if (!line_optional) {
                kmsgf("event=payload_fail_fast_stop line=%d text=%.160s",
                    line_number, raw_line);
                payload_acm_markerf("event=payload_fail_fast_stop line=%d",
                    line_number);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
                pmsg_markerf("event=payload_fail_fast_stop line=%d", line_number);
#endif
                break;
            }
        }
    }

    if (ferror(script)) {
        kmsgf("event=payload_read_script_failed script=%s errno=%d", script_path, errno);
        failures++;
    }
    (void)fclose(script);

    kmsgf("event=payload_done script=%s lines=%d failures=%d", script_path, line_number, failures);
    payload_acm_markerf("event=payload_done script=%s lines=%d failures=%d",
        script_path, line_number, failures);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_done lines=%d failures=%d", line_number, failures);
#endif
    if (payload_acm_fd >= 0) {
        (void)close(payload_acm_fd);
        payload_acm_fd = -2;
    }
    return failures == 0 ? 0 : 1;
}
