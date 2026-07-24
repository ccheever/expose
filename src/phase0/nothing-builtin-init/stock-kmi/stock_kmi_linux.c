#define _GNU_SOURCE

#include "stock_kmi_linux.h"

#include "stock_kmi.h"
#include "stock_kmi_sha256.h"

#include <errno.h>
#include <limits.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

/*
 * @ref LLP 0137#stock-kmi-kernel-module-contract — a trace snapshot cannot
 * prove absence when its ring buffer has overwritten, failed to commit, or
 * dropped records. Keep this parser platform-neutral so host tests exercise
 * the exact fail-closed parser used for every production acceptance.
 */
int stock_kmi_linux_trace_stats_are_clean(const char *bytes, size_t length) {
    static const char *const keys[] = {
        "overrun:",
        "commit overrun:",
        "dropped events:"
    };
    unsigned int seen = 0U;
    size_t offset = 0U;

    if (bytes == NULL || length == 0U || length > 65536U) {
        errno = EINVAL;
        return -1;
    }
    while (offset < length) {
        const char *line = bytes + offset;
        const char *newline = memchr(line, '\n', length - offset);
        size_t line_length;
        size_t key_index;

        if (newline == NULL) {
            errno = EBADMSG;
            return -1;
        }
        line_length = (size_t)(newline - line);
        if (line_length == 0U ||
                memchr(line, '\0', line_length) != NULL ||
                memchr(line, '\r', line_length) != NULL) {
            errno = EBADMSG;
            return -1;
        }
        for (key_index = 0U;
                key_index < sizeof(keys) / sizeof(keys[0]);
                key_index++) {
            size_t key_length = strlen(keys[key_index]);

            if (line_length >= key_length &&
                    memcmp(line, keys[key_index], key_length) == 0) {
                const char *cursor = line + key_length;
                const char *end = line + line_length;
                unsigned long long value = 0ULL;
                unsigned int bit = 1U << key_index;
                int have_digit = 0;

                if ((seen & bit) != 0U) {
                    errno = EBADMSG;
                    return -1;
                }
                while (cursor < end &&
                        (*cursor == ' ' || *cursor == '\t')) {
                    cursor++;
                }
                while (cursor < end && *cursor >= '0' && *cursor <= '9') {
                    unsigned int digit = (unsigned int)(*cursor - '0');

                    have_digit = 1;
                    if (value > (ULLONG_MAX - digit) / 10ULL) {
                        errno = EOVERFLOW;
                        return -1;
                    }
                    value = value * 10ULL + digit;
                    cursor++;
                }
                while (cursor < end &&
                        (*cursor == ' ' || *cursor == '\t')) {
                    cursor++;
                }
                if (!have_digit || cursor != end) {
                    errno = EBADMSG;
                    return -1;
                }
                if (value != 0ULL) {
                    errno = ENOBUFS;
                    return -1;
                }
                seen |= bit;
                break;
            }
        }
        offset += line_length + 1U;
    }
    if (seen != 0x7U) {
        errno = ENODATA;
        return -1;
    }
    return 0;
}

/*
 * @ref LLP 0137#stock-kmi-kernel-module-contract — the stock-build and slot
 * predicates must be runtime observations, not values asserted only by the
 * manifest embedded beside the loader. Android moved androidboot.* identity
 * into bootconfig, so parse that immutable kernel view directly and reject
 * duplicates or non-canonical target records.
 */
int stock_kmi_linux_bootconfig_value(const char *bytes, size_t length,
        const char *key, char *value, size_t value_size) {
    size_t key_length;
    size_t offset = 0U;
    int found = 0;

    if (bytes == NULL || key == NULL || value == NULL || value_size < 2U ||
            length == 0U || length > 65536U) {
        errno = EINVAL;
        return -1;
    }
    key_length = strlen(key);
    if (key_length == 0U || key_length > 127U) {
        errno = EINVAL;
        return -1;
    }
    while (offset < key_length) {
        char byte = key[offset];

        if (!((byte >= 'a' && byte <= 'z') ||
                (byte >= '0' && byte <= '9') ||
                byte == '.' || byte == '_' || byte == '-')) {
            errno = EINVAL;
            return -1;
        }
        offset++;
    }
    offset = 0U;
    while (offset < length) {
        const char *line = bytes + offset;
        const char *newline = memchr(line, '\n', length - offset);
        const char *cursor;
        const char *end;
        size_t line_length;
        size_t value_length;

        if (newline == NULL) {
            errno = EBADMSG;
            return -1;
        }
        line_length = (size_t)(newline - line);
        if (line_length == 0U ||
                memchr(line, '\0', line_length) != NULL ||
                memchr(line, '\r', line_length) != NULL) {
            errno = EBADMSG;
            return -1;
        }
        if (line_length <= key_length ||
                memcmp(line, key, key_length) != 0 ||
                (line[key_length] != ' ' && line[key_length] != '\t' &&
                 line[key_length] != '=')) {
            offset += line_length + 1U;
            continue;
        }
        if (found || line_length < key_length + 6U ||
                memcmp(line + key_length, " = \"", 4U) != 0 ||
                line[line_length - 1U] != '"') {
            errno = EBADMSG;
            return -1;
        }
        cursor = line + key_length + 4U;
        end = line + line_length - 1U;
        value_length = (size_t)(end - cursor);
        if (value_length == 0U || value_length >= value_size) {
            errno = value_length == 0U ? EBADMSG : EOVERFLOW;
            return -1;
        }
        while (cursor < end) {
            unsigned char byte = (unsigned char)*cursor;

            if (byte < 0x20U || byte > 0x7eU ||
                    byte == '"' || byte == '\\') {
                errno = EBADMSG;
                return -1;
            }
            cursor++;
        }
        memcpy(value, line + key_length + 4U, value_length);
        value[value_length] = '\0';
        found = 1;
        offset += line_length + 1U;
    }
    if (!found) {
        errno = ENODATA;
        return -1;
    }
    return 0;
}

/*
 * @ref LLP 0137#stock-kmi-kernel-module-contract — stale retained records
 * must not be credited to a later boot. PID 1 and a failed clock are not
 * transaction identities; use the kernel's canonical per-boot UUID and fail
 * closed if it cannot produce a nonzero nonce.
 */
int stock_kmi_linux_boot_id_nonce(const char *bytes, size_t length,
        unsigned long long *nonce_out) {
    unsigned long long halves[2] = { 0ULL, 0ULL };
    size_t hex_index = 0U;
    size_t index;

    if (bytes == NULL || nonce_out == NULL ||
            !((length == 36U) ||
              (length == 37U && bytes[36] == '\n'))) {
        errno = EINVAL;
        return -1;
    }
    for (index = 0U; index < 36U; index++) {
        unsigned int value;
        char byte = bytes[index];

        if (index == 8U || index == 13U || index == 18U || index == 23U) {
            if (byte != '-') {
                errno = EBADMSG;
                return -1;
            }
            continue;
        }
        if (byte >= '0' && byte <= '9') {
            value = (unsigned int)(byte - '0');
        } else if (byte >= 'a' && byte <= 'f') {
            value = (unsigned int)(byte - 'a') + 10U;
        } else {
            errno = EBADMSG;
            return -1;
        }
        halves[hex_index / 16U] =
            (halves[hex_index / 16U] << 4U) | value;
        hex_index++;
    }
    if (hex_index != 32U || (halves[0] ^ halves[1]) == 0ULL) {
        errno = EBADMSG;
        return -1;
    }
    *nonce_out = halves[0] ^ halves[1];
    return 0;
}

#if defined(__linux__)

#include <dirent.h>
#include <fcntl.h>
#include <linux/memfd.h>
#include <linux/reboot.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <sys/syscall.h>
#include <sys/sysmacros.h>
#include <sys/types.h>
#include <sys/utsname.h>
#include <sys/vfs.h>
#include <time.h>

#ifndef O_NOFOLLOW
#define O_NOFOLLOW 0
#endif

#ifndef MFD_CLOEXEC
#define MFD_CLOEXEC 0x0001U
#endif

#ifndef MFD_ALLOW_SEALING
#define MFD_ALLOW_SEALING 0x0002U
#endif

#ifndef F_ADD_SEALS
#define F_ADD_SEALS 1033
#endif

#ifndef F_GET_SEALS
#define F_GET_SEALS 1034
#endif

#ifndef F_SEAL_SEAL
#define F_SEAL_SEAL 0x0001
#endif

#ifndef F_SEAL_SHRINK
#define F_SEAL_SHRINK 0x0002
#endif

#ifndef F_SEAL_GROW
#define F_SEAL_GROW 0x0004
#endif

#ifndef F_SEAL_WRITE
#define F_SEAL_WRITE 0x0008
#endif

#ifndef EXPOSE_STOCK_KMI_EMERGENCY_SINK0_KIND
#define EXPOSE_STOCK_KMI_EMERGENCY_SINK0_KIND ""
#endif

#ifndef EXPOSE_STOCK_KMI_EMERGENCY_SINK0_PATH
#define EXPOSE_STOCK_KMI_EMERGENCY_SINK0_PATH ""
#endif

#ifndef EXPOSE_STOCK_KMI_EMERGENCY_SINK1_KIND
#define EXPOSE_STOCK_KMI_EMERGENCY_SINK1_KIND ""
#endif

#ifndef EXPOSE_STOCK_KMI_EMERGENCY_SINK1_PATH
#define EXPOSE_STOCK_KMI_EMERGENCY_SINK1_PATH ""
#endif

#ifndef EXPOSE_STOCK_KMI_EMERGENCY_SINK1_MAJOR
#define EXPOSE_STOCK_KMI_EMERGENCY_SINK1_MAJOR 0U
#endif

#ifndef EXPOSE_STOCK_KMI_EMERGENCY_SINK1_MINOR
#define EXPOSE_STOCK_KMI_EMERGENCY_SINK1_MINOR 0U
#endif

#ifndef EXPOSE_STOCK_KMI_EMERGENCY_SINK1_SYSFS_IDENTITY_SHA256
#define EXPOSE_STOCK_KMI_EMERGENCY_SINK1_SYSFS_IDENTITY_SHA256 ""
#endif

#ifndef EXPOSE_STOCK_KMI_EMERGENCY_SINK1_PROVISIONING_SHA256
#define EXPOSE_STOCK_KMI_EMERGENCY_SINK1_PROVISIONING_SHA256 ""
#endif

#ifndef EXPOSE_STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR
#define EXPOSE_STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR 0ULL
#endif

#ifndef EXPOSE_STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE
#define EXPOSE_STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE 0ULL
#endif

#ifndef EXPOSE_STOCK_KMI_COMPILER
#define EXPOSE_STOCK_KMI_COMPILER ""
#endif

#ifndef EXPOSE_STOCK_KMI_STOCK_BUILD
#define EXPOSE_STOCK_KMI_STOCK_BUILD ""
#endif

#ifndef EXPOSE_STOCK_KMI_KERNEL_CONFIG_SHA256
#define EXPOSE_STOCK_KMI_KERNEL_CONFIG_SHA256 ""
#endif

#ifndef EXPOSE_STOCK_KMI_KMI_SHA256
#define EXPOSE_STOCK_KMI_KMI_SHA256 ""
#endif

#ifndef EXPOSE_STOCK_KMI_BOOT_CHAIN_SHA256
#define EXPOSE_STOCK_KMI_BOOT_CHAIN_SHA256 ""
#endif

#ifndef EXPOSE_STOCK_KMI_BOOTCONFIG_PATH
#define EXPOSE_STOCK_KMI_BOOTCONFIG_PATH "/proc/bootconfig"
#endif

#ifndef EXPOSE_STOCK_KMI_BOOT_ID_PATH
#define EXPOSE_STOCK_KMI_BOOT_ID_PATH "/proc/sys/kernel/random/boot_id"
#endif

#ifndef EXPOSE_STOCK_KMI_DEVICE_TREE_PATH
#define EXPOSE_STOCK_KMI_DEVICE_TREE_PATH "/sys/firmware/fdt"
#endif

#ifndef EXPOSE_STOCK_KMI_KERNEL_SOURCE_SHA256
#define EXPOSE_STOCK_KMI_KERNEL_SOURCE_SHA256 ""
#endif

#ifndef EXPOSE_STOCK_KMI_COMPILER_SHA256
#define EXPOSE_STOCK_KMI_COMPILER_SHA256 ""
#endif

#ifndef EXPOSE_STOCK_KMI_ABI_SHA256
#define EXPOSE_STOCK_KMI_ABI_SHA256 ""
#endif

#ifndef EXPOSE_STOCK_KMI_MODULE_SIGNING_CERT_SHA256
#define EXPOSE_STOCK_KMI_MODULE_SIGNING_CERT_SHA256 ""
#endif

#ifndef EXPOSE_STOCK_KMI_MODULE_ROOT
#define EXPOSE_STOCK_KMI_MODULE_ROOT "/lib/modules"
#endif

#ifndef EXPOSE_STOCK_KMI_FIRMWARE_ROOT
#define EXPOSE_STOCK_KMI_FIRMWARE_ROOT "/lib/firmware"
#endif

#ifndef EXPOSE_STOCK_KMI_FIRMWARE_SEARCH_PATH_RUNTIME_PATH
#define EXPOSE_STOCK_KMI_FIRMWARE_SEARCH_PATH_RUNTIME_PATH \
    "/sys/module/firmware_class/parameters/path"
#endif

#ifndef EXPOSE_STOCK_KMI_MODULE_SIG_PROTECT
#define EXPOSE_STOCK_KMI_MODULE_SIG_PROTECT 0
#endif

#ifndef EXPOSE_STOCK_KMI_FIRMWARE_FALLBACK_DISABLED
#define EXPOSE_STOCK_KMI_FIRMWARE_FALLBACK_DISABLED 0
#endif

#ifndef EXPOSE_STOCK_KMI_MODULE_SIG_PROTECT_RUNTIME_PATH
#define EXPOSE_STOCK_KMI_MODULE_SIG_PROTECT_RUNTIME_PATH ""
#endif

#ifndef EXPOSE_STOCK_KMI_FIRMWARE_FALLBACK_RUNTIME_PATH
#define EXPOSE_STOCK_KMI_FIRMWARE_FALLBACK_RUNTIME_PATH ""
#endif

#ifndef EXPOSE_STOCK_KMI_ALLOW_REGULAR_SECOND_SINK
#define EXPOSE_STOCK_KMI_ALLOW_REGULAR_SECOND_SINK 0
#endif

#ifndef EXPOSE_STOCK_KMI_TRACEFS_ROOT
#define EXPOSE_STOCK_KMI_TRACEFS_ROOT "/sys/kernel/tracing"
#endif

#ifndef EXPOSE_STOCK_KMI_MODULE_TRACE_INSTANCE
#define EXPOSE_STOCK_KMI_MODULE_TRACE_INSTANCE \
    "/sys/kernel/tracing/instances/expose-stock-kmi-module"
#endif

#ifndef EXPOSE_STOCK_KMI_FIRMWARE_TRACE_INSTANCE
#define EXPOSE_STOCK_KMI_FIRMWARE_TRACE_INSTANCE \
    "/sys/kernel/tracing/instances/expose-stock-kmi-firmware"
#endif

#ifndef EXPOSE_STOCK_KMI_TRACE_BUFFER_SIZE_KB
#define EXPOSE_STOCK_KMI_TRACE_BUFFER_SIZE_KB 256U
#endif

#ifndef EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACE_ENABLE_PATH
#define EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACE_ENABLE_PATH \
    EXPOSE_STOCK_KMI_MODULE_TRACE_INSTANCE \
        "/events/module/module_request/enable"
#endif

#ifndef EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACING_ON_PATH
#define EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACING_ON_PATH \
    EXPOSE_STOCK_KMI_MODULE_TRACE_INSTANCE "/tracing_on"
#endif

#ifndef EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACE_PATH
#define EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACE_PATH \
    EXPOSE_STOCK_KMI_MODULE_TRACE_INSTANCE "/trace"
#endif

#ifndef EXPOSE_STOCK_KMI_MODULE_LOAD_TRACE_ENABLE_PATH
#define EXPOSE_STOCK_KMI_MODULE_LOAD_TRACE_ENABLE_PATH \
    EXPOSE_STOCK_KMI_MODULE_TRACE_INSTANCE "/events/module/module_load/enable"
#endif

#ifndef EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACE_ENABLE_PATH
#define EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACE_ENABLE_PATH \
    EXPOSE_STOCK_KMI_FIRMWARE_TRACE_INSTANCE \
        "/events/expose_stock_kmi/firmware_request/enable"
#endif

#ifndef EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACING_ON_PATH
#define EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACING_ON_PATH \
    EXPOSE_STOCK_KMI_FIRMWARE_TRACE_INSTANCE "/tracing_on"
#endif

#ifndef EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACE_PATH
#define EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACE_PATH \
    EXPOSE_STOCK_KMI_FIRMWARE_TRACE_INSTANCE "/trace"
#endif

#ifndef EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACE_MARKER
#define EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACE_MARKER "firmware_request:"
#endif

#ifndef EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_FIELD_PREFIX
#define EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_FIELD_PREFIX "name="
#endif

#ifndef EXPOSE_STOCK_KMI_KPROBE_EVENTS_PATH
#define EXPOSE_STOCK_KMI_KPROBE_EVENTS_PATH \
    EXPOSE_STOCK_KMI_TRACEFS_ROOT "/kprobe_events"
#endif

#ifndef EXPOSE_STOCK_KMI_FIRMWARE_KPROBE_DEFINITION
#define EXPOSE_STOCK_KMI_FIRMWARE_KPROBE_DEFINITION \
    "p:expose_stock_kmi/firmware_request _request_firmware " \
        "name=$arg2:string\n"
#endif

#ifndef TRACEFS_MAGIC
#define TRACEFS_MAGIC 0x74726163
#endif

#define STOCK_KMI_CMDLINE_PATH "/proc/cmdline"
#define STOCK_KMI_MODULES_PATH "/proc/modules"
#define STOCK_KMI_MODPROBE_PATH "/proc/sys/kernel/modprobe"
#define STOCK_KMI_MODULES_DISABLED_PATH "/proc/sys/kernel/modules_disabled"
#define STOCK_KMI_TAINT_PATH "/proc/sys/kernel/tainted"
#define STOCK_KMI_SYSRQ_ENABLE_PATH "/proc/sys/kernel/sysrq"
#define STOCK_KMI_SYSRQ_TRIGGER_PATH "/proc/sysrq-trigger"
#define STOCK_KMI_MAX_TEXT_BYTES (1024U * 1024U)
#define STOCK_KMI_MAX_MODULE_BYTES (128U * 1024U * 1024U)
#define STOCK_KMI_EVIDENCE_BYTES 512U
#define STOCK_KMI_TRACE_STATS_MAX_BYTES (64U * 1024U)
#define STOCK_KMI_SINK1_LINK_MAX_BYTES 4096U
#define STOCK_KMI_SINK1_UEVENT_MAX_BYTES (16U * 1024U)

struct stock_kmi_linux_context {
    struct skmi_sink sinks[SKMI_EVIDENCE_SINKS];
    unsigned int sink_preflight_mask;
    unsigned long long evidence_nonce;
    const struct skmi_manifest *manifest;
    int autoload_monitor_ready;
    int firmware_monitor_ready;
    size_t firmware_event_count;
    size_t firmware_event_positions[SKMI_MAX_FIRMWARE];
};

struct stock_kmi_module_set {
    size_t count;
    char names[SKMI_MAX_MODULES][SKMI_MAX_IDENTIFIER_BYTES];
};

static int stock_kmi_text_equal_constant_time(const char *left,
        const char *right) {
    size_t left_length;
    size_t right_length;
    size_t length;
    unsigned int difference;
    size_t i;

    if (left == NULL || right == NULL) {
        return 0;
    }
    left_length = strlen(left);
    right_length = strlen(right);
    length = left_length > right_length ? left_length : right_length;
    difference = (unsigned int)(left_length ^ right_length);
    for (i = 0U; i < length; i++) {
        unsigned char left_byte = i < left_length ?
            (unsigned char)left[i] : 0U;
        unsigned char right_byte = i < right_length ?
            (unsigned char)right[i] : 0U;

        difference |= (unsigned int)(left_byte ^ right_byte);
    }
    return difference == 0U;
}

static int stock_kmi_path_is_beneath(const char *path, const char *root) {
    size_t root_length;

    if (path == NULL || root == NULL || path[0] != '/' || root[0] != '/') {
        return 0;
    }
    root_length = strlen(root);
    while (root_length > 1U && root[root_length - 1U] == '/') {
        root_length--;
    }
    if (root_length == 1U) {
        return 1;
    }
    if (strncmp(path, root, root_length) != 0) {
        return 0;
    }
    return path[root_length] == '\0' || path[root_length] == '/';
}

static int stock_kmi_write_full(int fd, const void *bytes, size_t length) {
    const unsigned char *cursor = (const unsigned char *)bytes;

    while (length > 0U) {
        ssize_t written = write(fd, cursor, length);

        if (written < 0) {
            if (errno == EINTR) {
                continue;
            }
            return -1;
        }
        if (written == 0) {
            errno = EIO;
            return -1;
        }
        cursor += (size_t)written;
        length -= (size_t)written;
    }
    return 0;
}

static void stock_kmi_close_preserving_errno(int fd) {
    int saved_errno = errno;

    if (fd >= 0) {
        (void)close(fd);
    }
    errno = saved_errno;
}

static int stock_kmi_read_bounded_fd(int fd, size_t limit,
        char **bytes_out, size_t *length_out) {
    char *bytes;
    size_t used = 0U;

    if (bytes_out == NULL || length_out == NULL || limit == 0U) {
        errno = EINVAL;
        return -1;
    }
    *bytes_out = NULL;
    *length_out = 0U;
    bytes = (char *)malloc(limit + 1U);
    if (bytes == NULL) {
        return -1;
    }
    while (used < limit) {
        ssize_t amount = read(fd, bytes + used, limit - used);

        if (amount < 0) {
            if (errno == EINTR) {
                continue;
            }
            free(bytes);
            return -1;
        }
        if (amount == 0) {
            bytes[used] = '\0';
            *bytes_out = bytes;
            *length_out = used;
            return 0;
        }
        used += (size_t)amount;
    }
    for (;;) {
        char extra;
        ssize_t amount = read(fd, &extra, 1U);

        if (amount < 0 && errno == EINTR) {
            continue;
        }
        if (amount == 0) {
            bytes[used] = '\0';
            *bytes_out = bytes;
            *length_out = used;
            return 0;
        }
        free(bytes);
        errno = EFBIG;
        return -1;
    }
}

static int stock_kmi_read_path_bounded(const char *path, size_t limit,
        char **bytes_out, size_t *length_out) {
    int fd;
    int result;

    if (path == NULL || path[0] != '/') {
        errno = EINVAL;
        return -1;
    }
    fd = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) {
        return -1;
    }
    result = stock_kmi_read_bounded_fd(fd, limit, bytes_out, length_out);
    stock_kmi_close_preserving_errno(fd);
    return result;
}

static int stock_kmi_read_text(const char *path, char *output,
        size_t output_size) {
    char *bytes = NULL;
    size_t length = 0U;
    size_t i;

    if (output == NULL || output_size < 2U ||
            stock_kmi_read_path_bounded(path, output_size - 1U,
                &bytes, &length) != 0) {
        return -1;
    }
    for (i = 0U; i < length; i++) {
        if (bytes[i] == '\0' || bytes[i] == '\r') {
            free(bytes);
            errno = EINVAL;
            return -1;
        }
    }
    if (length > 0U && bytes[length - 1U] == '\n') {
        length--;
    }
    for (i = 0U; i < length; i++) {
        if (bytes[i] == '\n') {
            free(bytes);
            errno = EINVAL;
            return -1;
        }
    }
    memcpy(output, bytes, length);
    output[length] = '\0';
    free(bytes);
    return 0;
}

static int stock_kmi_write_control(const char *path, const char *bytes,
        size_t length) {
    int fd;
    int result;

    fd = open(path, O_WRONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) {
        return -1;
    }
    result = stock_kmi_write_full(fd, bytes, length);
    stock_kmi_close_preserving_errno(fd);
    return result;
}

static int stock_kmi_sha256_fd(int fd,
        char output[STOCK_KMI_SHA256_HEX_BYTES + 1U]) {
    struct stock_kmi_sha256 context;
    unsigned char digest[STOCK_KMI_SHA256_BYTES];
    unsigned char buffer[32768];

    if (lseek(fd, 0, SEEK_SET) < 0) {
        return -1;
    }
    stock_kmi_sha256_init(&context);
    for (;;) {
        ssize_t amount = read(fd, buffer, sizeof(buffer));

        if (amount < 0) {
            if (errno == EINTR) {
                continue;
            }
            return -1;
        }
        if (amount == 0) {
            break;
        }
        stock_kmi_sha256_update(&context, buffer, (size_t)amount);
    }
    stock_kmi_sha256_final(&context, digest);
    stock_kmi_sha256_hex(digest, output);
    return 0;
}

static void stock_kmi_sha256_bytes(const void *bytes, size_t length,
        char output[STOCK_KMI_SHA256_HEX_BYTES + 1U]) {
    struct stock_kmi_sha256 context;
    unsigned char digest[STOCK_KMI_SHA256_BYTES];

    stock_kmi_sha256_init(&context);
    stock_kmi_sha256_update(&context, bytes, length);
    stock_kmi_sha256_final(&context, digest);
    stock_kmi_sha256_hex(digest, output);
}

static int stock_kmi_hash_regular_path(const char *path,
        const char *expected_sha256, int require_read_only_store) {
    struct stat status;
    struct statvfs filesystem;
    char actual[STOCK_KMI_SHA256_HEX_BYTES + 1U];
    int fd;
    int result = -1;

    if (path == NULL || path[0] != '/' ||
            !stock_kmi_sha256_hex_is_canonical(expected_sha256)) {
        errno = EINVAL;
        return -1;
    }
    fd = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) {
        return -1;
    }
    if (fstat(fd, &status) != 0 || !S_ISREG(status.st_mode) ||
            status.st_size < 0 ||
            (uintmax_t)status.st_size > (uintmax_t)STOCK_KMI_MAX_MODULE_BYTES) {
        errno = EINVAL;
        goto out;
    }
    if (require_read_only_store) {
        if (fstatvfs(fd, &filesystem) != 0 ||
                (filesystem.f_flag & ST_RDONLY) == 0) {
            errno = EROFS;
            goto out;
        }
    }
    if (stock_kmi_sha256_fd(fd, actual) != 0) {
        goto out;
    }
    if (!stock_kmi_text_equal_constant_time(actual, expected_sha256)) {
        errno = EBADMSG;
        goto out;
    }
    result = 0;

out:
    stock_kmi_close_preserving_errno(fd);
    return result;
}

static int stock_kmi_format(char *output, size_t output_size,
        const char *format, ...) {
    va_list arguments;
    int amount;

    va_start(arguments, format);
    amount = vsnprintf(output, output_size, format, arguments);
    va_end(arguments);
    if (amount < 0 || (size_t)amount >= output_size) {
        errno = EOVERFLOW;
        return -1;
    }
    return 0;
}

/*
 * @ref LLP 0137#stock-kmi-kernel-module-contract — the second evidence sink
 * is useful only if the opened character device is the reviewed, built-in
 * pre-transaction endpoint. Bind the device number, sysfs link/uevent,
 * physical range, on-media format, and provisioning proof into one canonical
 * digest; a pathname or dev_t alone is not an identity.
 */
static int stock_kmi_attest_sink1_sysfs_identity(void) {
    struct stock_kmi_sink1_attribute {
        const char *name;
        const char *expected;
        char *observed;
        size_t observed_length;
    };
    struct stock_kmi_sink1_attribute attributes[6] = {{ 0 }};
    struct stock_kmi_sha256 digest;
    unsigned char digest_bytes[STOCK_KMI_SHA256_BYTES];
    char sysfs_path[128];
    char uevent_path[160];
    char attribute_path[192];
    char link_bytes[STOCK_KMI_SINK1_LINK_MAX_BYTES + 1U];
    char canonical_line[256];
    char expected_physical[32];
    char expected_region_size[32];
    char expected_provisioning[STOCK_KMI_SHA256_HEX_BYTES + 2U];
    char actual_sha256[STOCK_KMI_SHA256_HEX_BYTES + 1U];
    char *uevent = NULL;
    size_t uevent_length = 0U;
    size_t link_length;
    size_t line_bytes = 0U;
    size_t i;
    struct stat link_status;
    ssize_t link_amount;
    uint64_t expected_physical_value =
        (uint64_t)EXPOSE_STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR;
    uint64_t expected_region_size_value =
        (uint64_t)EXPOSE_STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE;
    unsigned int expected_major =
        (unsigned int)EXPOSE_STOCK_KMI_EMERGENCY_SINK1_MAJOR;
    unsigned int expected_minor =
        (unsigned int)EXPOSE_STOCK_KMI_EMERGENCY_SINK1_MINOR;
    int result = -1;

    if (expected_major == 0U || expected_major > 4095U ||
            expected_minor > 1048575U ||
            expected_physical_value == 0U ||
            expected_region_size_value < 65536U ||
            expected_region_size_value > 1048576U ||
            (expected_region_size_value &
                (expected_region_size_value - 1U)) != 0U ||
            (expected_physical_value % 65536U) != 0U ||
            (expected_region_size_value % 65536U) != 0U ||
            expected_physical_value >
                UINT64_MAX - expected_region_size_value ||
            !stock_kmi_sha256_hex_is_canonical(
                EXPOSE_STOCK_KMI_EMERGENCY_SINK1_SYSFS_IDENTITY_SHA256) ||
            !stock_kmi_sha256_hex_is_canonical(
                EXPOSE_STOCK_KMI_EMERGENCY_SINK1_PROVISIONING_SHA256) ||
            stock_kmi_format(expected_physical,
                sizeof(expected_physical), "0x%016llx\n",
                (unsigned long long)expected_physical_value) != 0 ||
            stock_kmi_format(expected_region_size,
                sizeof(expected_region_size), "%llu\n",
                (unsigned long long)expected_region_size_value) != 0 ||
            stock_kmi_format(expected_provisioning,
                sizeof(expected_provisioning), "%s\n",
                EXPOSE_STOCK_KMI_EMERGENCY_SINK1_PROVISIONING_SHA256) != 0 ||
            stock_kmi_format(sysfs_path, sizeof(sysfs_path),
                "/sys/dev/char/%u:%u", expected_major, expected_minor) != 0 ||
            stock_kmi_format(uevent_path, sizeof(uevent_path),
                "%s/uevent", sysfs_path) != 0 ||
            lstat(sysfs_path, &link_status) != 0 ||
            !S_ISLNK(link_status.st_mode)) {
        errno = EPERM;
        return -1;
    }
    link_amount = readlink(sysfs_path, link_bytes, sizeof(link_bytes));
    if (link_amount <= 0 ||
            (size_t)link_amount > STOCK_KMI_SINK1_LINK_MAX_BYTES) {
        errno = link_amount < 0 ? errno : EOVERFLOW;
        return -1;
    }
    link_length = (size_t)link_amount;
    for (i = 0U; i < link_length; i++) {
        unsigned char byte = (unsigned char)link_bytes[i];

        if (byte < 0x20U || byte > 0x7eU) {
            errno = EBADMSG;
            return -1;
        }
    }
    if (stock_kmi_read_path_bounded(uevent_path,
            STOCK_KMI_SINK1_UEVENT_MAX_BYTES, &uevent,
            &uevent_length) != 0) {
        return -1;
    }
    if (uevent_length == 0U || uevent[uevent_length - 1U] != '\n') {
        errno = EBADMSG;
        goto out;
    }
    for (i = 0U; i < uevent_length; i++) {
        unsigned char byte = (unsigned char)uevent[i];

        if (byte == '\n') {
            if (line_bytes == 0U) {
                errno = EBADMSG;
                goto out;
            }
            line_bytes = 0U;
        } else {
            if (byte < 0x20U || byte > 0x7eU) {
                errno = EBADMSG;
                goto out;
            }
            line_bytes++;
        }
    }

    attributes[0] = (struct stock_kmi_sink1_attribute){
        "format", "stock-kmi-emergency-record-v1\n", NULL, 0U
    };
    attributes[1] = (struct stock_kmi_sink1_attribute){
        "physical_address", expected_physical, NULL, 0U
    };
    attributes[2] = (struct stock_kmi_sink1_attribute){
        "region_size", expected_region_size, NULL, 0U
    };
    attributes[3] = (struct stock_kmi_sink1_attribute){
        "slot_size", "1024\n", NULL, 0U
    };
    attributes[4] = (struct stock_kmi_sink1_attribute){
        "max_payload", "512\n", NULL, 0U
    };
    attributes[5] = (struct stock_kmi_sink1_attribute){
        "provisioning_sha256", expected_provisioning, NULL, 0U
    };
    for (i = 0U; i < sizeof(attributes) / sizeof(attributes[0]); i++) {
        size_t expected_length = strlen(attributes[i].expected);

        if (stock_kmi_format(attribute_path, sizeof(attribute_path),
                "%s/%s", sysfs_path, attributes[i].name) != 0 ||
                stock_kmi_read_path_bounded(attribute_path, 128U,
                    &attributes[i].observed,
                    &attributes[i].observed_length) != 0 ||
                attributes[i].observed_length != expected_length ||
                memcmp(attributes[i].observed, attributes[i].expected,
                    expected_length) != 0) {
            errno = EPERM;
            goto out;
        }
    }

    stock_kmi_sha256_init(&digest);
    if (stock_kmi_format(canonical_line, sizeof(canonical_line),
            "stock-kmi-sink1-sysfs-v2\n"
            "major=%u\nminor=%u\nlink-size=%lu\n",
            expected_major, expected_minor, (unsigned long)link_length) != 0) {
        goto out;
    }
    stock_kmi_sha256_update(&digest, canonical_line, strlen(canonical_line));
    stock_kmi_sha256_update(&digest, link_bytes, link_length);
    stock_kmi_sha256_update(&digest, "\n", 1U);
    if (stock_kmi_format(canonical_line, sizeof(canonical_line),
            "uevent-size=%lu\n", (unsigned long)uevent_length) != 0) {
        goto out;
    }
    stock_kmi_sha256_update(&digest, canonical_line, strlen(canonical_line));
    stock_kmi_sha256_update(&digest, uevent, uevent_length);
    if (stock_kmi_format(canonical_line, sizeof(canonical_line),
            "attribute-count=%lu\n",
            (unsigned long)(sizeof(attributes) / sizeof(attributes[0]))) !=
            0) {
        goto out;
    }
    stock_kmi_sha256_update(&digest, canonical_line, strlen(canonical_line));
    for (i = 0U; i < sizeof(attributes) / sizeof(attributes[0]); i++) {
        if (stock_kmi_format(canonical_line, sizeof(canonical_line),
                "attribute=%s\nvalue-size=%lu\n", attributes[i].name,
                (unsigned long)attributes[i].observed_length) != 0) {
            goto out;
        }
        stock_kmi_sha256_update(&digest, canonical_line,
            strlen(canonical_line));
        stock_kmi_sha256_update(&digest, attributes[i].observed,
            attributes[i].observed_length);
    }
    stock_kmi_sha256_final(&digest, digest_bytes);
    stock_kmi_sha256_hex(digest_bytes, actual_sha256);
    if (!stock_kmi_text_equal_constant_time(actual_sha256,
            EXPOSE_STOCK_KMI_EMERGENCY_SINK1_SYSFS_IDENTITY_SHA256)) {
        errno = EBADMSG;
        goto out;
    }
    result = 0;

out:
    for (i = 0U; i < sizeof(attributes) / sizeof(attributes[0]); i++) {
        free(attributes[i].observed);
    }
    free(uevent);
    return result;
}

static int stock_kmi_sink_configuration(unsigned int sink_index,
        const struct skmi_sink *sink, const char **kind_out,
        const char **path_out) {
    const char *pinned_kind;
    const char *pinned_path;

    if (sink_index == 0U) {
        pinned_kind = EXPOSE_STOCK_KMI_EMERGENCY_SINK0_KIND;
        pinned_path = EXPOSE_STOCK_KMI_EMERGENCY_SINK0_PATH;
    } else if (sink_index == 1U) {
        pinned_kind = EXPOSE_STOCK_KMI_EMERGENCY_SINK1_KIND;
        pinned_path = EXPOSE_STOCK_KMI_EMERGENCY_SINK1_PATH;
    } else {
        errno = EINVAL;
        return -1;
    }
    if (pinned_kind[0] == '\0' || pinned_path[0] != '/') {
        errno = ENODEV;
        return -1;
    }
    if (sink_index == 0U && strcmp(pinned_kind, "pmsg") != 0) {
        errno = EPERM;
        return -1;
    }
    if (sink_index == 1U && strcmp(pinned_kind, "pmsg") == 0) {
        errno = EPERM;
        return -1;
    }
    if (sink != NULL) {
        if (sink->index != sink_index ||
                (sink->proof_pending ?
                    strcmp(sink->proof, "pending") != 0 :
                    !stock_kmi_sha256_hex_is_canonical(sink->proof)) ||
                strcmp(sink->kind, pinned_kind) != 0 ||
                strcmp(sink->path, pinned_path) != 0) {
            errno = EPERM;
            return -1;
        }
    }
    *kind_out = pinned_kind;
    *path_out = pinned_path;
    return 0;
}

static int stock_kmi_readback_regular_record(const char *path, off_t offset,
        const char *record, size_t record_length) {
    char readback[STOCK_KMI_EVIDENCE_BYTES];
    size_t used = 0U;
    int fd;

    if (record_length > sizeof(readback)) {
        errno = EOVERFLOW;
        return -1;
    }
    fd = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) {
        return -1;
    }
    while (used < record_length) {
        ssize_t amount = pread(fd, readback + used, record_length - used,
            offset + (off_t)used);

        if (amount < 0) {
            if (errno == EINTR) {
                continue;
            }
            stock_kmi_close_preserving_errno(fd);
            return -1;
        }
        if (amount == 0) {
            errno = EIO;
            stock_kmi_close_preserving_errno(fd);
            return -1;
        }
        used += (size_t)amount;
    }
    stock_kmi_close_preserving_errno(fd);
    if (memcmp(readback, record, record_length) != 0) {
        errno = EBADMSG;
        return -1;
    }
    return 0;
}

static int stock_kmi_write_sink_record(unsigned int sink_index,
        const struct skmi_sink *sink, const char *record) {
    const char *kind;
    const char *path;
    struct stat status;
    size_t record_length;
    off_t offset = (off_t)-1;
    int fd;
    int sync_errno;
    int result = -1;

    if (record == NULL ||
            stock_kmi_sink_configuration(sink_index, sink, &kind, &path) !=
                0) {
        return -1;
    }
    record_length = strlen(record);
    if (record_length == 0U || record_length > STOCK_KMI_EVIDENCE_BYTES) {
        errno = EOVERFLOW;
        return -1;
    }
    fd = open(path, O_WRONLY | O_APPEND | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) {
        return -1;
    }
    if (fstat(fd, &status) != 0) {
        goto out;
    }
    if (sink_index == 0U) {
        if (!S_ISCHR(status.st_mode)) {
            errno = ENODEV;
            goto out;
        }
    } else if (!S_ISCHR(status.st_mode) &&
            !(EXPOSE_STOCK_KMI_ALLOW_REGULAR_SECOND_SINK &&
                S_ISREG(status.st_mode))) {
        errno = ENODEV;
        goto out;
    }
    if (sink_index == 1U &&
            (!S_ISCHR(status.st_mode) ||
             major(status.st_rdev) !=
                (unsigned int)EXPOSE_STOCK_KMI_EMERGENCY_SINK1_MAJOR ||
             minor(status.st_rdev) !=
                (unsigned int)EXPOSE_STOCK_KMI_EMERGENCY_SINK1_MINOR ||
             stock_kmi_attest_sink1_sysfs_identity() != 0)) {
        errno = EPERM;
        goto out;
    }
    if (S_ISREG(status.st_mode)) {
        offset = lseek(fd, 0, SEEK_END);
        if (offset < 0) {
            goto out;
        }
    }
    if (stock_kmi_write_full(fd, record, record_length) != 0) {
        goto out;
    }
    if (fsync(fd) != 0) {
        sync_errno = errno;
        if (!(sink_index == 0U &&
                (sync_errno == EINVAL || sync_errno == ENOTTY ||
                    sync_errno == EOPNOTSUPP))) {
            errno = sync_errno;
            goto out;
        }
    }
    if (S_ISREG(status.st_mode) &&
            stock_kmi_readback_regular_record(path, offset, record,
                record_length) != 0) {
        goto out;
    }
    result = 0;

out:
    stock_kmi_close_preserving_errno(fd);
    (void)kind;
    return result;
}

static void stock_kmi_sanitize_detail(const char *input, char *output,
        size_t output_size) {
    size_t used = 0U;

    if (output_size == 0U) {
        return;
    }
    while (input != NULL && *input != '\0' && used + 1U < output_size) {
        unsigned char value = (unsigned char)*input++;

        output[used++] = (value >= 0x20U && value <= 0x7eU &&
            value != '\t' && value != '\n' && value != '\r') ?
            (char)value : '_';
    }
    output[used] = '\0';
}

static int stock_kmi_preflight_sink(void *opaque, unsigned int sink_index,
        const struct skmi_sink *sink) {
    struct stock_kmi_linux_context *context =
        (struct stock_kmi_linux_context *)opaque;
    char record[STOCK_KMI_EVIDENCE_BYTES];

    if (context == NULL || sink == NULL ||
            stock_kmi_format(record, sizeof(record),
                "expose-stock-kmi event=sink-preflight sink=%u nonce=%llu\n",
                sink_index, context->evidence_nonce) != 0 ||
            stock_kmi_write_sink_record(sink_index, sink, record) != 0) {
        return -1;
    }
    context->sinks[sink_index] = *sink;
    context->sink_preflight_mask |= 1U << sink_index;
    return 0;
}

static int stock_kmi_identity_equals(const struct skmi_manifest *manifest,
        const char *key, const char *actual) {
    const char *expected = skmi_identity_value(manifest, key);

    if (expected == NULL || actual == NULL || actual[0] == '\0' ||
            strcmp(expected, actual) != 0) {
        errno = EPERM;
        return -1;
    }
    return 0;
}

static int stock_kmi_optional_compiled_pin(
        const struct skmi_manifest *manifest, const char *key,
        const char *compiled_value) {
    const char *expected = skmi_identity_value(manifest, key);

    if (expected == NULL) {
        return 0;
    }
    if (!stock_kmi_sha256_hex_is_canonical(compiled_value) ||
            !stock_kmi_text_equal_constant_time(expected, compiled_value)) {
        errno = EPERM;
        return -1;
    }
    return 0;
}

static int stock_kmi_optional_path_pin(const struct skmi_manifest *manifest,
        const char *key, const char *path) {
    const char *expected = skmi_identity_value(manifest, key);

    if (expected == NULL) {
        return 0;
    }
    if (path == NULL || path[0] != '/' ||
            stock_kmi_hash_regular_path(path, expected, 0) != 0) {
        return -1;
    }
    return 0;
}

static int stock_kmi_attest_bootconfig_identity(
        const struct skmi_manifest *manifest) {
    static const struct {
        const char *identity_key;
        const char *bootconfig_key;
    } bindings[] = {
        { "bootloader_version", "androidboot.bootloader" },
        { "vbmeta_device_state", "androidboot.vbmeta.device_state" },
        { "vbmeta_sha256", "androidboot.vbmeta.digest" },
        { "verified_boot_state", "androidboot.verifiedbootstate" }
    };
    char *bootconfig = NULL;
    size_t bootconfig_length = 0U;
    size_t i;
    int result = -1;

    if (manifest == NULL ||
            stock_kmi_read_path_bounded(
                EXPOSE_STOCK_KMI_BOOTCONFIG_PATH, 65536U,
                &bootconfig, &bootconfig_length) != 0) {
        return -1;
    }
    for (i = 0U; i < sizeof(bindings) / sizeof(bindings[0]); i++) {
        char actual[SKMI_MAX_IDENTITY_VALUE_BYTES + 1U];

        if (stock_kmi_linux_bootconfig_value(
                bootconfig, bootconfig_length, bindings[i].bootconfig_key,
                actual, sizeof(actual)) != 0 ||
                stock_kmi_identity_equals(
                    manifest, bindings[i].identity_key, actual) != 0 ||
                (strcmp(bindings[i].identity_key, "vbmeta_sha256") == 0 &&
                 !stock_kmi_sha256_hex_is_canonical(actual))) {
            errno = EPERM;
            goto out;
        }
    }
    result = 0;

out:
    free(bootconfig);
    return result;
}

static int stock_kmi_attest_identity(void *opaque,
        const struct skmi_manifest *manifest) {
    struct utsname identity;

    (void)opaque;
    if (manifest == NULL || uname(&identity) != 0 ||
            stock_kmi_identity_equals(manifest, "kernel_release",
                identity.release) != 0 ||
            stock_kmi_identity_equals(manifest, "compiler",
                EXPOSE_STOCK_KMI_COMPILER) != 0 ||
            stock_kmi_identity_equals(manifest, "stock_build",
                EXPOSE_STOCK_KMI_STOCK_BUILD) != 0 ||
            stock_kmi_optional_compiled_pin(manifest,
                "kernel_source_sha256",
                EXPOSE_STOCK_KMI_KERNEL_SOURCE_SHA256) != 0 ||
            stock_kmi_optional_compiled_pin(manifest, "compiler_sha256",
                EXPOSE_STOCK_KMI_COMPILER_SHA256) != 0 ||
            stock_kmi_optional_compiled_pin(manifest, "abi_sha256",
                EXPOSE_STOCK_KMI_ABI_SHA256) != 0 ||
            stock_kmi_optional_compiled_pin(manifest,
                "module_signing_cert_sha256",
                EXPOSE_STOCK_KMI_MODULE_SIGNING_CERT_SHA256) != 0 ||
            stock_kmi_optional_path_pin(manifest, "cmdline_sha256",
                STOCK_KMI_CMDLINE_PATH) != 0 ||
            stock_kmi_optional_path_pin(manifest, "bootconfig_sha256",
                EXPOSE_STOCK_KMI_BOOTCONFIG_PATH) != 0 ||
            stock_kmi_optional_path_pin(manifest, "device_tree_sha256",
                EXPOSE_STOCK_KMI_DEVICE_TREE_PATH) != 0 ||
            stock_kmi_attest_bootconfig_identity(manifest) != 0) {
        return -1;
    }
    return 0;
}

static int stock_kmi_attest_kmi(void *opaque,
        const struct skmi_manifest *manifest) {
    const char *config_sha256;
    const char *kmi_sha256;

    (void)opaque;
    config_sha256 = skmi_identity_value(manifest, "kernel_config_sha256");
    kmi_sha256 = skmi_identity_value(manifest, "kmi_sha256");
    if (config_sha256 == NULL || kmi_sha256 == NULL ||
            !stock_kmi_sha256_hex_is_canonical(
                EXPOSE_STOCK_KMI_KERNEL_CONFIG_SHA256) ||
            !stock_kmi_sha256_hex_is_canonical(
                EXPOSE_STOCK_KMI_KMI_SHA256) ||
            !stock_kmi_text_equal_constant_time(config_sha256,
                EXPOSE_STOCK_KMI_KERNEL_CONFIG_SHA256) ||
            !stock_kmi_text_equal_constant_time(kmi_sha256,
                EXPOSE_STOCK_KMI_KMI_SHA256)) {
        errno = EPERM;
        return -1;
    }
    return 0;
}

static int stock_kmi_bootconfig_slot(char *slot, size_t slot_size) {
    char *bootconfig = NULL;
    size_t length = 0U;
    int result = -1;

    if (slot == NULL || slot_size < 2U ||
            stock_kmi_read_path_bounded(
                EXPOSE_STOCK_KMI_BOOTCONFIG_PATH, 65536U,
                &bootconfig, &length) != 0) {
        return -1;
    }
    if (stock_kmi_linux_bootconfig_value(
            bootconfig, length, "androidboot.slot_suffix",
            slot, slot_size) != 0 ||
            (strcmp(slot, "_a") != 0 && strcmp(slot, "_b") != 0)) {
        errno = EPERM;
        goto out;
    }
    result = 0;

out:
    free(bootconfig);
    return result;
}

static int stock_kmi_attest_slot(void *opaque,
        const struct skmi_manifest *manifest) {
    const char *boot_chain_sha256;
    char slot[SKMI_MAX_IDENTITY_VALUE_BYTES + 1U];

    (void)opaque;
    boot_chain_sha256 = skmi_identity_value(manifest, "boot_chain_sha256");
    if (stock_kmi_bootconfig_slot(slot, sizeof(slot)) != 0 ||
            stock_kmi_identity_equals(manifest, "slot", slot) != 0 ||
            boot_chain_sha256 == NULL ||
            !stock_kmi_sha256_hex_is_canonical(
                EXPOSE_STOCK_KMI_BOOT_CHAIN_SHA256) ||
            !stock_kmi_text_equal_constant_time(boot_chain_sha256,
                EXPOSE_STOCK_KMI_BOOT_CHAIN_SHA256)) {
        errno = EPERM;
        return -1;
    }
    return 0;
}

static int stock_kmi_attest_signature_policy(void *opaque,
        const struct skmi_policy *policy) {
    char runtime_value[32];

    (void)opaque;
    if (policy == NULL || policy->module_sig_protect != 1 ||
            policy->firmware_fallback_disabled != 1 ||
            EXPOSE_STOCK_KMI_MODULE_SIG_PROTECT != 1 ||
            EXPOSE_STOCK_KMI_FIRMWARE_FALLBACK_DISABLED != 1) {
        errno = EPERM;
        return -1;
    }
    if (EXPOSE_STOCK_KMI_MODULE_SIG_PROTECT_RUNTIME_PATH[0] != '\0' &&
            (stock_kmi_read_text(
                EXPOSE_STOCK_KMI_MODULE_SIG_PROTECT_RUNTIME_PATH,
                runtime_value, sizeof(runtime_value)) != 0 ||
             strcmp(runtime_value, "1") != 0)) {
        errno = EPERM;
        return -1;
    }
    if (EXPOSE_STOCK_KMI_FIRMWARE_FALLBACK_RUNTIME_PATH[0] != '\0' &&
            (stock_kmi_read_text(
                EXPOSE_STOCK_KMI_FIRMWARE_FALLBACK_RUNTIME_PATH,
                runtime_value, sizeof(runtime_value)) != 0 ||
             strcmp(runtime_value, "1") != 0)) {
        errno = EPERM;
        return -1;
    }
    return 0;
}

static int stock_kmi_module_name_valid(const char *name) {
    size_t i;

    if (name == NULL || name[0] == '\0' ||
            strlen(name) >= SKMI_MAX_IDENTIFIER_BYTES) {
        return 0;
    }
    for (i = 0U; name[i] != '\0'; i++) {
        if (!((name[i] >= 'a' && name[i] <= 'z') ||
                (name[i] >= 'A' && name[i] <= 'Z') ||
                (name[i] >= '0' && name[i] <= '9') ||
                name[i] == '_' || name[i] == '-')) {
            return 0;
        }
    }
    return 1;
}

static int stock_kmi_read_module_set(struct stock_kmi_module_set *set) {
    char *bytes = NULL;
    size_t length = 0U;
    size_t offset = 0U;
    int result = -1;

    if (set == NULL) {
        errno = EINVAL;
        return -1;
    }
    memset(set, 0, sizeof(*set));
    if (stock_kmi_read_path_bounded(STOCK_KMI_MODULES_PATH,
            STOCK_KMI_MAX_TEXT_BYTES, &bytes, &length) != 0) {
        return -1;
    }
    if (length > 0U && bytes[length - 1U] != '\n') {
        errno = EINVAL;
        goto out;
    }
    while (offset < length) {
        char *line = bytes + offset;
        char *newline = memchr(line, '\n', length - offset);
        char *space;
        size_t line_length;
        size_t i;

        if (newline == NULL) {
            errno = EINVAL;
            goto out;
        }
        line_length = (size_t)(newline - line);
        if (line_length == 0U || line_length > 4096U ||
                set->count >= SKMI_MAX_MODULES) {
            errno = E2BIG;
            goto out;
        }
        *newline = '\0';
        space = strchr(line, ' ');
        if (space == NULL) {
            errno = EINVAL;
            goto out;
        }
        *space = '\0';
        if (!stock_kmi_module_name_valid(line)) {
            errno = EINVAL;
            goto out;
        }
        for (i = 0U; i < set->count; i++) {
            if (strcmp(set->names[i], line) == 0) {
                errno = EEXIST;
                goto out;
            }
        }
        (void)snprintf(set->names[set->count],
            sizeof(set->names[set->count]), "%s", line);
        set->count++;
        offset += line_length + 1U;
    }
    result = 0;

out:
    free(bytes);
    return result;
}

static int stock_kmi_module_set_matches_prefix(
        const struct stock_kmi_module_set *set,
        const struct skmi_manifest *manifest, size_t prefix_count) {
    size_t i;

    if (set == NULL || manifest == NULL || prefix_count > manifest->module_count ||
            set->count != prefix_count) {
        return 0;
    }
    for (i = 0U; i < set->count; i++) {
        size_t j;
        int found = 0;

        for (j = 0U; j < prefix_count; j++) {
            if (strcmp(set->names[i], manifest->modules[j].kernel_name) == 0) {
                found = 1;
                break;
            }
        }
        if (!found) {
            return 0;
        }
    }
    return 1;
}

static int stock_kmi_trace_instance_is_lossless(const char *instance);

static int stock_kmi_attest_module_trace_prefix(
        const struct skmi_manifest *manifest, size_t prefix_count) {
    static const char marker_text[] = "module_load:";
    unsigned char seen[SKMI_MAX_MODULES];
    char *trace = NULL;
    size_t trace_length = 0U;
    size_t offset = 0U;
    size_t observed = 0U;
    int result = -1;

    if (manifest == NULL || prefix_count > manifest->module_count ||
            stock_kmi_trace_instance_is_lossless(
                EXPOSE_STOCK_KMI_MODULE_TRACE_INSTANCE) != 0 ||
            stock_kmi_read_path_bounded(
                EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACE_PATH,
                STOCK_KMI_MAX_TEXT_BYTES, &trace, &trace_length) != 0) {
        return -1;
    }
    memset(seen, 0, sizeof(seen));
    while (offset < trace_length) {
        char *line = trace + offset;
        char *newline = memchr(line, '\n', trace_length - offset);
        char *marker;
        char *cursor;
        char *name_end;
        char name[SKMI_MAX_IDENTIFIER_BYTES];
        size_t name_length;
        size_t position;
        int expected_position = -1;
        int actual_sig_ok = -1;

        if (newline == NULL) {
            errno = EINVAL;
            goto out;
        }
        offset += (size_t)(newline - line) + 1U;
        marker = memmem(line, (size_t)(newline - line), marker_text,
            sizeof(marker_text) - 1U);
        if (marker == NULL) {
            continue;
        }
        cursor = marker + sizeof(marker_text) - 1U;
        while (cursor < newline && (*cursor == ' ' || *cursor == '\t')) {
            cursor++;
        }
        name_end = cursor;
        while (name_end < newline && *name_end != ' ' &&
                *name_end != '\t') {
            name_end++;
        }
        name_length = (size_t)(name_end - cursor);
        if (name_length == 0U || name_length >= sizeof(name)) {
            errno = EBADMSG;
            goto out;
        }
        memcpy(name, cursor, name_length);
        name[name_length] = '\0';
        for (position = 0U; position < prefix_count; position++) {
            if (strcmp(manifest->modules[position].kernel_name, name) == 0) {
                expected_position = (int)position;
                break;
            }
        }
        if (expected_position < 0 || seen[(size_t)expected_position]) {
            errno = EPERM;
            goto out;
        }
        cursor = name_end;
        while (cursor < newline) {
            if (*cursor == ' ' || *cursor == '\t') {
                cursor++;
                continue;
            }
            if ((size_t)(newline - cursor) >= 8U &&
                    memcmp(cursor, "sig_ok=", 7U) == 0 &&
                    (cursor[7] == '0' || cursor[7] == '1') &&
                    actual_sig_ok < 0) {
                actual_sig_ok = cursor[7] - '0';
                cursor += 8;
                continue;
            }
            if (*cursor != 'P' && *cursor != 'O' && *cursor != 'F' &&
                    *cursor != 'C' && *cursor != 'E') {
                errno = EBADMSG;
                goto out;
            }
            cursor++;
        }
        if (actual_sig_ok < 0 || actual_sig_ok !=
                manifest->modules[(size_t)expected_position].expected_sig_ok) {
            errno = EKEYREJECTED;
            goto out;
        }
        seen[(size_t)expected_position] = 1U;
        observed++;
    }
    if (observed != prefix_count) {
        errno = ENODATA;
        goto out;
    }
    if (stock_kmi_trace_instance_is_lossless(
            EXPOSE_STOCK_KMI_MODULE_TRACE_INSTANCE) != 0) {
        goto out;
    }
    result = 0;

out:
    free(trace);
    return result;
}

static int stock_kmi_parameter_position(
        const struct skmi_manifest *manifest, const char *module,
        const char *name, size_t *position_out) {
    size_t i;

    for (i = 0U; i < manifest->parameter_count; i++) {
        if (strcmp(manifest->parameters[i].module, module) == 0 &&
                strcmp(manifest->parameters[i].name, name) == 0) {
            if (position_out != NULL) {
                *position_out = i;
            }
            return 0;
        }
    }
    return -1;
}

static int stock_kmi_parameter_declared(
        const struct skmi_manifest *manifest, const char *module,
        const char *name) {
    return stock_kmi_parameter_position(manifest, module, name, NULL) == 0;
}

static int stock_kmi_arguments_attested(
        const struct skmi_manifest *manifest, const struct skmi_module *module) {
    const char *cursor = module->arguments;

    while (*cursor != '\0') {
        const char *token;
        const char *equals = NULL;
        int quoted = 0;
        int escaped = 0;
        char name[SKMI_MAX_IDENTIFIER_BYTES];
        size_t name_length;

        while (*cursor == ' ') {
            cursor++;
        }
        if (*cursor == '\0') {
            break;
        }
        token = cursor;
        while (*cursor != '\0') {
            if (escaped) {
                escaped = 0;
            } else if (*cursor == '\\') {
                escaped = 1;
            } else if (*cursor == '"') {
                quoted = !quoted;
            } else if (*cursor == '=' && equals == NULL && !quoted) {
                equals = cursor;
            } else if (*cursor == ' ' && !quoted) {
                break;
            }
            cursor++;
        }
        if (quoted || escaped || equals == NULL || equals == token) {
            errno = EINVAL;
            return -1;
        }
        name_length = (size_t)(equals - token);
        if (name_length >= sizeof(name)) {
            errno = E2BIG;
            return -1;
        }
        memcpy(name, token, name_length);
        name[name_length] = '\0';
        if (!stock_kmi_module_name_valid(name) ||
                !stock_kmi_parameter_declared(manifest,
                    module->kernel_name, name)) {
            errno = ENOENT;
            return -1;
        }
    }
    return 0;
}

static int stock_kmi_trace_cpu_name_valid(const char *name) {
    size_t i;

    if (name == NULL || name[0] != 'c' || name[1] != 'p' ||
            name[2] != 'u' || name[3] == '\0' ||
            (name[3] == '0' && name[4] != '\0')) {
        return 0;
    }
    for (i = 3U; name[i] != '\0'; i++) {
        if (name[i] < '0' || name[i] > '9') {
            return 0;
        }
    }
    return 1;
}

static int stock_kmi_trace_buffer_size_is_pinned(const char *instance) {
    char path[SKMI_MAX_PATH_BYTES];
    char expected[32];
    char actual[32];

    if (instance == NULL || instance[0] != '/' ||
            EXPOSE_STOCK_KMI_TRACE_BUFFER_SIZE_KB == 0U ||
            EXPOSE_STOCK_KMI_TRACE_BUFFER_SIZE_KB > 65536U ||
            stock_kmi_format(path, sizeof(path), "%s/buffer_size_kb",
                instance) != 0 ||
            stock_kmi_format(expected, sizeof(expected), "%u",
                (unsigned int)EXPOSE_STOCK_KMI_TRACE_BUFFER_SIZE_KB) != 0 ||
            stock_kmi_read_text(path, actual, sizeof(actual)) != 0 ||
            strcmp(actual, expected) != 0) {
        errno = EPERM;
        return -1;
    }
    return 0;
}

/*
 * @ref LLP 0137#stock-kmi-kernel-module-contract — every negative trace
 * observation is accepted only while the dedicated instance still has the
 * pinned capacity and every CPU reports zero overrun, commit-overrun, and
 * dropped-event counters.
 */
static int stock_kmi_trace_instance_is_lossless(const char *instance) {
    char per_cpu_path[SKMI_MAX_PATH_BYTES];
    DIR *directory = NULL;
    struct dirent *entry;
    int directory_fd = -1;
    int scan_fd = -1;
    unsigned int cpu_count = 0U;
    int result = -1;

    if (stock_kmi_trace_buffer_size_is_pinned(instance) != 0 ||
            stock_kmi_format(per_cpu_path, sizeof(per_cpu_path),
                "%s/per_cpu", instance) != 0) {
        return -1;
    }
    directory_fd = open(per_cpu_path,
        O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW);
    if (directory_fd < 0) {
        return -1;
    }
    scan_fd = dup(directory_fd);
    if (scan_fd < 0) {
        goto out;
    }
    directory = fdopendir(scan_fd);
    if (directory == NULL) {
        goto out;
    }
    scan_fd = -1;
    errno = 0;
    while ((entry = readdir(directory)) != NULL) {
        struct stat status;
        char stats_path[SKMI_MAX_PATH_BYTES];
        char *stats = NULL;
        size_t stats_length = 0U;

        if (strcmp(entry->d_name, ".") == 0 ||
                strcmp(entry->d_name, "..") == 0) {
            errno = 0;
            continue;
        }
        if (!stock_kmi_trace_cpu_name_valid(entry->d_name) ||
                fstatat(directory_fd, entry->d_name, &status,
                    AT_SYMLINK_NOFOLLOW) != 0 ||
                !S_ISDIR(status.st_mode) ||
                stock_kmi_format(stats_path, sizeof(stats_path),
                    "%s/%s/stats", per_cpu_path, entry->d_name) != 0 ||
                stock_kmi_read_path_bounded(stats_path,
                    STOCK_KMI_TRACE_STATS_MAX_BYTES, &stats,
                    &stats_length) != 0 ||
                stock_kmi_linux_trace_stats_are_clean(stats,
                    stats_length) != 0) {
            free(stats);
            errno = errno != 0 ? errno : EBADMSG;
            goto out;
        }
        free(stats);
        if (cpu_count == (unsigned int)-1) {
            errno = EOVERFLOW;
            goto out;
        }
        cpu_count++;
        errno = 0;
    }
    if (errno != 0 || cpu_count == 0U) {
        errno = errno != 0 ? errno : ENODATA;
        goto out;
    }
    result = 0;

out:
    {
        int saved_errno = errno;

        if (directory != NULL) {
            (void)closedir(directory);
        } else if (scan_fd >= 0) {
            (void)close(scan_fd);
        }
        if (directory_fd >= 0) {
            (void)close(directory_fd);
        }
        errno = saved_errno;
    }
    return result;
}

static int stock_kmi_configure_trace_buffer(const char *instance) {
    char path[SKMI_MAX_PATH_BYTES];
    char value[32];
    size_t value_length;

    if (instance == NULL || instance[0] != '/' ||
            stock_kmi_format(path, sizeof(path), "%s/buffer_size_kb",
                instance) != 0 ||
            stock_kmi_format(value, sizeof(value), "%u\n",
                (unsigned int)EXPOSE_STOCK_KMI_TRACE_BUFFER_SIZE_KB) != 0) {
        return -1;
    }
    value_length = strlen(value);
    if (stock_kmi_write_control(path, value, value_length) != 0 ||
            stock_kmi_trace_buffer_size_is_pinned(instance) != 0) {
        return -1;
    }
    return 0;
}

/*
 * @ref LLP 0137#stock-kmi-kernel-module-contract — The autoload observer is
 * part of the pinned loader, not an ambient userspace service. PID 1 mounts
 * tracefs and creates fresh, dedicated instances before it clears modprobe so
 * no transaction can silently inherit a disabled, filtered, or stale buffer.
 */
static int stock_kmi_prepare_tracefs(void) {
    struct stat root_status;
    struct statfs filesystem;

    if (strcmp(EXPOSE_STOCK_KMI_TRACEFS_ROOT, "/sys/kernel/tracing") != 0 ||
            strncmp(EXPOSE_STOCK_KMI_MODULE_TRACE_INSTANCE,
                EXPOSE_STOCK_KMI_TRACEFS_ROOT "/instances/",
                strlen(EXPOSE_STOCK_KMI_TRACEFS_ROOT "/instances/")) != 0 ||
            strncmp(EXPOSE_STOCK_KMI_FIRMWARE_TRACE_INSTANCE,
                EXPOSE_STOCK_KMI_TRACEFS_ROOT "/instances/",
                strlen(EXPOSE_STOCK_KMI_TRACEFS_ROOT "/instances/")) != 0 ||
            strcmp(EXPOSE_STOCK_KMI_MODULE_TRACE_INSTANCE,
                EXPOSE_STOCK_KMI_FIRMWARE_TRACE_INSTANCE) == 0 ||
            lstat(EXPOSE_STOCK_KMI_TRACEFS_ROOT, &root_status) != 0 ||
            !S_ISDIR(root_status.st_mode) ||
            S_ISLNK(root_status.st_mode)) {
        errno = EINVAL;
        return -1;
    }
    if (statfs(EXPOSE_STOCK_KMI_TRACEFS_ROOT, &filesystem) != 0) {
        return -1;
    }
    if ((unsigned long)filesystem.f_type != (unsigned long)TRACEFS_MAGIC) {
        if (mount("tracefs", EXPOSE_STOCK_KMI_TRACEFS_ROOT, "tracefs",
                MS_NOSUID | MS_NODEV | MS_NOEXEC, NULL) != 0 ||
                statfs(EXPOSE_STOCK_KMI_TRACEFS_ROOT, &filesystem) != 0 ||
                (unsigned long)filesystem.f_type !=
                    (unsigned long)TRACEFS_MAGIC) {
            errno = EOPNOTSUPP;
            return -1;
        }
    }
    if (mkdir(EXPOSE_STOCK_KMI_MODULE_TRACE_INSTANCE, 0700) != 0 ||
            mkdir(EXPOSE_STOCK_KMI_FIRMWARE_TRACE_INSTANCE, 0700) != 0) {
        /*
         * EEXIST is deliberately fatal: a fresh boot must not inherit an
         * instance whose event filters or lost records are unknowable.
         */
        return -1;
    }
    if (stock_kmi_write_control(
            EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACING_ON_PATH, "0\n", 2U) != 0 ||
            stock_kmi_write_control(
                EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACING_ON_PATH,
                "0\n", 2U) != 0 ||
            stock_kmi_configure_trace_buffer(
                EXPOSE_STOCK_KMI_MODULE_TRACE_INSTANCE) != 0 ||
            stock_kmi_configure_trace_buffer(
                EXPOSE_STOCK_KMI_FIRMWARE_TRACE_INSTANCE) != 0 ||
            stock_kmi_write_control(EXPOSE_STOCK_KMI_KPROBE_EVENTS_PATH,
                EXPOSE_STOCK_KMI_FIRMWARE_KPROBE_DEFINITION,
                strlen(EXPOSE_STOCK_KMI_FIRMWARE_KPROBE_DEFINITION)) != 0) {
        return -1;
    }
    return 0;
}

static int stock_kmi_trace_count_requests(unsigned int *count_out) {
    static const char marker[] = "module_request:";
    char *trace = NULL;
    size_t length = 0U;
    size_t offset = 0U;
    unsigned int count = 0U;

    if (count_out == NULL ||
            stock_kmi_trace_instance_is_lossless(
                EXPOSE_STOCK_KMI_MODULE_TRACE_INSTANCE) != 0 ||
            stock_kmi_read_path_bounded(
                EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACE_PATH,
                STOCK_KMI_MAX_TEXT_BYTES, &trace, &length) != 0) {
        return -1;
    }
    while (offset + sizeof(marker) - 1U <= length) {
        void *match = memmem(trace + offset, length - offset,
            marker, sizeof(marker) - 1U);

        if (match == NULL) {
            break;
        }
        if (count == (unsigned int)-1) {
            free(trace);
            errno = EOVERFLOW;
            return -1;
        }
        count++;
        offset = (size_t)((char *)match - trace) + sizeof(marker) - 1U;
    }
    free(trace);
    if (stock_kmi_trace_instance_is_lossless(
            EXPOSE_STOCK_KMI_MODULE_TRACE_INSTANCE) != 0) {
        return -1;
    }
    *count_out = count;
    return 0;
}

static int stock_kmi_trace_clear(void) {
    unsigned int count;

    if (stock_kmi_write_control(
            EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACE_PATH, "\n", 1U) != 0 ||
            stock_kmi_trace_count_requests(&count) != 0 || count != 0U) {
        errno = EIO;
        return -1;
    }
    return 0;
}

/*
 * Empty kernel.modprobe prevents helper execution, but it does not make a
 * blocked request_module() attempt observable. A dedicated, reviewed tracefs
 * instance is therefore mandatory and is armed before the first insertion.
 */
static int stock_kmi_prepare_autoload_monitor(
        struct stock_kmi_linux_context *context) {
    char value[32];
    unsigned int request_count;

    if (context == NULL ||
            stock_kmi_prepare_tracefs() != 0 ||
            EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACE_ENABLE_PATH[0] != '/' ||
            EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACING_ON_PATH[0] != '/' ||
            EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACE_PATH[0] != '/' ||
            strstr(EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACE_ENABLE_PATH,
                "/instances/") == NULL ||
            strstr(EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACING_ON_PATH,
                "/instances/") == NULL ||
            strstr(EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACE_PATH,
                "/instances/") == NULL ||
            stock_kmi_write_control(
                EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACING_ON_PATH,
                "0\n", 2U) != 0 ||
            stock_kmi_read_text(
                EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACING_ON_PATH,
                value, sizeof(value)) != 0 ||
            strcmp(value, "0") != 0 ||
            stock_kmi_trace_clear() != 0 ||
            stock_kmi_write_control(
                EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACE_ENABLE_PATH,
                "1\n", 2U) != 0 ||
            stock_kmi_read_text(
                EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACE_ENABLE_PATH,
                value, sizeof(value)) != 0 ||
            strcmp(value, "1") != 0 ||
            stock_kmi_write_control(
                EXPOSE_STOCK_KMI_MODULE_LOAD_TRACE_ENABLE_PATH,
                "1\n", 2U) != 0 ||
            stock_kmi_read_text(
                EXPOSE_STOCK_KMI_MODULE_LOAD_TRACE_ENABLE_PATH,
                value, sizeof(value)) != 0 ||
            strcmp(value, "1") != 0 ||
            stock_kmi_write_control(
                EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACING_ON_PATH,
                "1\n", 2U) != 0 ||
            stock_kmi_read_text(
                EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACING_ON_PATH,
                value, sizeof(value)) != 0 ||
            strcmp(value, "1") != 0 ||
            stock_kmi_trace_count_requests(&request_count) != 0 ||
            request_count != 0U) {
        errno = EOPNOTSUPP;
        return -1;
    }
    context->autoload_monitor_ready = 1;
    return 0;
}

static int stock_kmi_trace_count_marker(const char *path, const char *marker,
        unsigned int *count_out) {
    const char *instance;
    char *trace = NULL;
    size_t length = 0U;
    size_t marker_length;
    size_t offset = 0U;
    unsigned int count = 0U;

    if (path == NULL || path[0] != '/' || marker == NULL ||
            marker[0] == '\0' || count_out == NULL) {
        errno = EINVAL;
        return -1;
    }
    if (strcmp(path, EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACE_PATH) == 0) {
        instance = EXPOSE_STOCK_KMI_MODULE_TRACE_INSTANCE;
    } else if (strcmp(path,
            EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACE_PATH) == 0) {
        instance = EXPOSE_STOCK_KMI_FIRMWARE_TRACE_INSTANCE;
    } else {
        errno = EINVAL;
        return -1;
    }
    marker_length = strlen(marker);
    if (stock_kmi_trace_instance_is_lossless(instance) != 0 ||
            stock_kmi_read_path_bounded(path, STOCK_KMI_MAX_TEXT_BYTES,
            &trace, &length) != 0) {
        return -1;
    }
    while (offset + marker_length <= length) {
        void *match = memmem(trace + offset, length - offset,
            marker, marker_length);

        if (match == NULL) {
            break;
        }
        if (count == (unsigned int)-1) {
            free(trace);
            errno = EOVERFLOW;
            return -1;
        }
        count++;
        offset = (size_t)((char *)match - trace) + marker_length;
    }
    free(trace);
    if (stock_kmi_trace_instance_is_lossless(instance) != 0) {
        return -1;
    }
    *count_out = count;
    return 0;
}

static int stock_kmi_prepare_firmware_monitor(
        struct stock_kmi_linux_context *context) {
    char value[32];
    unsigned int count;

    if (context == NULL ||
            EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACE_ENABLE_PATH[0] != '/' ||
            EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACING_ON_PATH[0] != '/' ||
            EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACE_PATH[0] != '/' ||
            EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACE_MARKER[0] == '\0' ||
            EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_FIELD_PREFIX[0] == '\0' ||
            strstr(EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACE_ENABLE_PATH,
                "/instances/") == NULL ||
            strstr(EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACING_ON_PATH,
                "/instances/") == NULL ||
            strstr(EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACE_PATH,
                "/instances/") == NULL ||
            strcmp(EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACE_PATH,
                EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACE_PATH) == 0 ||
            stock_kmi_write_control(
                EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACING_ON_PATH,
                "0\n", 2U) != 0 ||
            stock_kmi_read_text(
                EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACING_ON_PATH,
                value, sizeof(value)) != 0 ||
            strcmp(value, "0") != 0 ||
            stock_kmi_write_control(
                EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACE_PATH,
                "\n", 1U) != 0 ||
            stock_kmi_trace_count_marker(
                EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACE_PATH,
                EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACE_MARKER,
                &count) != 0 ||
            count != 0U ||
            stock_kmi_write_control(
                EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACE_ENABLE_PATH,
                "1\n", 2U) != 0 ||
            stock_kmi_read_text(
                EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACE_ENABLE_PATH,
                value, sizeof(value)) != 0 ||
            strcmp(value, "1") != 0 ||
            stock_kmi_write_control(
                EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACING_ON_PATH,
                "1\n", 2U) != 0 ||
            stock_kmi_read_text(
                EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACING_ON_PATH,
                value, sizeof(value)) != 0 ||
            strcmp(value, "1") != 0 ||
            stock_kmi_trace_count_marker(
                EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACE_PATH,
                EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACE_MARKER,
                &count) != 0 ||
            count != 0U) {
        errno = EOPNOTSUPP;
        return -1;
    }
    context->firmware_monitor_ready = 1;
    return 0;
}

static int stock_kmi_monitors_are_armed(
        const struct stock_kmi_linux_context *context) {
    const char *paths[] = {
        EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACE_ENABLE_PATH,
        EXPOSE_STOCK_KMI_MODULE_LOAD_TRACE_ENABLE_PATH,
        EXPOSE_STOCK_KMI_MODULE_REQUEST_TRACING_ON_PATH,
        EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACE_ENABLE_PATH,
        EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACING_ON_PATH
    };
    char value[32];
    size_t i;

    if (context == NULL || !context->autoload_monitor_ready ||
            !context->firmware_monitor_ready) {
        errno = EOPNOTSUPP;
        return -1;
    }
    if (stock_kmi_trace_instance_is_lossless(
            EXPOSE_STOCK_KMI_MODULE_TRACE_INSTANCE) != 0 ||
            stock_kmi_trace_instance_is_lossless(
                EXPOSE_STOCK_KMI_FIRMWARE_TRACE_INSTANCE) != 0) {
        return -1;
    }
    for (i = 0U; i < sizeof(paths) / sizeof(paths[0]); i++) {
        if (stock_kmi_read_text(paths[i], value, sizeof(value)) != 0 ||
                strcmp(value, "1") != 0) {
            errno = EPERM;
            return -1;
        }
    }
    return 0;
}

static int stock_kmi_firmware_manifest_position(
        const struct skmi_manifest *manifest, const char *path,
        size_t *position_out) {
    size_t i;

    for (i = 0U; i < manifest->firmware_count; i++) {
        if (strcmp(manifest->firmware[i].path, path) == 0) {
            if (position_out != NULL) {
                *position_out = i;
            }
            return 0;
        }
    }
    return -1;
}

static int stock_kmi_inventory_firmware_directory(int directory_fd,
        const char *directory_path, const struct skmi_manifest *manifest,
        unsigned char seen[SKMI_MAX_FIRMWARE], unsigned int depth) {
    DIR *directory;
    struct dirent *entry;
    int scan_fd;
    int result = -1;

    if (depth > 32U) {
        errno = ELOOP;
        return -1;
    }
    scan_fd = dup(directory_fd);
    if (scan_fd < 0) {
        return -1;
    }
    directory = fdopendir(scan_fd);
    if (directory == NULL) {
        stock_kmi_close_preserving_errno(scan_fd);
        return -1;
    }
    errno = 0;
    while ((entry = readdir(directory)) != NULL) {
        struct stat status;
        char path[SKMI_MAX_PATH_BYTES];
        int amount;

        if (strcmp(entry->d_name, ".") == 0 ||
                strcmp(entry->d_name, "..") == 0) {
            errno = 0;
            continue;
        }
        if (strchr(entry->d_name, '/') != NULL) {
            errno = EINVAL;
            goto out;
        }
        amount = snprintf(path, sizeof(path), "%s/%s",
            directory_path, entry->d_name);
        if (amount < 0 || (size_t)amount >= sizeof(path) ||
                fstatat(directory_fd, entry->d_name, &status,
                    AT_SYMLINK_NOFOLLOW) != 0) {
            errno = amount < 0 || (size_t)amount >= sizeof(path) ?
                EOVERFLOW : errno;
            goto out;
        }
        if (S_ISDIR(status.st_mode)) {
            int child_fd = openat(directory_fd, entry->d_name,
                O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW);

            if (child_fd < 0 ||
                    stock_kmi_inventory_firmware_directory(child_fd, path,
                        manifest, seen, depth + 1U) != 0) {
                stock_kmi_close_preserving_errno(child_fd);
                goto out;
            }
            if (close(child_fd) != 0) {
                goto out;
            }
        } else if (S_ISREG(status.st_mode)) {
            size_t position;

            if (stock_kmi_firmware_manifest_position(manifest, path,
                    &position) != 0 || seen[position]) {
                errno = EPERM;
                goto out;
            }
            seen[position] = 1U;
        } else {
            errno = EPERM;
            goto out;
        }
        errno = 0;
    }
    if (errno != 0) {
        goto out;
    }
    result = 0;

out:
    {
        int saved_errno = errno;
        (void)closedir(directory);
        errno = saved_errno;
    }
    return result;
}

static int stock_kmi_attest_exact_firmware_store(
        const struct skmi_manifest *manifest) {
    unsigned char seen[SKMI_MAX_FIRMWARE];
    int root_fd;
    size_t i;

    memset(seen, 0, sizeof(seen));
    root_fd = open(EXPOSE_STOCK_KMI_FIRMWARE_ROOT,
        O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW);
    if (root_fd < 0) {
        return -1;
    }
    if (stock_kmi_inventory_firmware_directory(root_fd,
            EXPOSE_STOCK_KMI_FIRMWARE_ROOT, manifest, seen, 0U) != 0) {
        stock_kmi_close_preserving_errno(root_fd);
        return -1;
    }
    if (close(root_fd) != 0) {
        return -1;
    }
    for (i = 0U; i < manifest->firmware_count; i++) {
        if (!seen[i]) {
            errno = ENOENT;
            return -1;
        }
    }
    return 0;
}

static int stock_kmi_attest_immutable_firmware_store(
        const struct skmi_manifest *manifest) {
    char search_path[SKMI_MAX_PATH_BYTES];
    struct statvfs filesystem;
    size_t i;

    /*
     * @ref LLP 0137#stock-kmi-kernel-module-contract — matching a request
     * name is not enough if firmware_class.path can redirect the kernel to
     * unattested bytes. V1 admits only the default empty override; the build
     * separately forbids CONFIG_EXTRA_FIRMWARE.
     */
    if (manifest == NULL ||
            stock_kmi_read_text(
                EXPOSE_STOCK_KMI_FIRMWARE_SEARCH_PATH_RUNTIME_PATH,
                search_path, sizeof(search_path)) != 0 ||
            search_path[0] != '\0' ||
            EXPOSE_STOCK_KMI_FIRMWARE_ROOT[0] != '/' ||
            (strlen(EXPOSE_STOCK_KMI_FIRMWARE_ROOT) > 1U &&
             EXPOSE_STOCK_KMI_FIRMWARE_ROOT[
                strlen(EXPOSE_STOCK_KMI_FIRMWARE_ROOT) - 1U] == '/') ||
            statvfs(EXPOSE_STOCK_KMI_FIRMWARE_ROOT, &filesystem) != 0 ||
            (filesystem.f_flag & ST_RDONLY) == 0) {
        errno = EROFS;
        return -1;
    }
    for (i = 0U; i < manifest->firmware_count; i++) {
        const struct skmi_firmware *firmware = &manifest->firmware[i];

        if (!stock_kmi_path_is_beneath(firmware->path,
                EXPOSE_STOCK_KMI_FIRMWARE_ROOT) ||
                stock_kmi_hash_regular_path(firmware->path,
                    firmware->sha256, 1) != 0) {
            return -1;
        }
    }
    return stock_kmi_attest_exact_firmware_store(manifest);
}

/*
 * @ref LLP 0137#stock-kmi-kernel-module-contract — even a manifest with zero
 * firmware rows must seal and attest an empty firmware file set: otherwise an
 * undeclared request during module init could consume mutable initramfs bytes.
 *
 * The built-in initramfs is writable. Permission bits are therefore not an
 * immutable firmware store: bind the reviewed store onto itself, remount it
 * read-only, verify the mount flag, and hash every admitted file before any
 * module can request it.
 */
static int stock_kmi_prepare_firmware_store(
        const struct skmi_manifest *manifest) {
    struct stat status;
    struct statvfs filesystem;
    int root_fd;

    if (manifest == NULL) {
        errno = EINVAL;
        return -1;
    }
    if (EXPOSE_STOCK_KMI_FIRMWARE_ROOT[0] != '/' ||
            (strlen(EXPOSE_STOCK_KMI_FIRMWARE_ROOT) > 1U &&
                EXPOSE_STOCK_KMI_FIRMWARE_ROOT[
                    strlen(EXPOSE_STOCK_KMI_FIRMWARE_ROOT) - 1U] == '/')) {
        errno = EINVAL;
        return -1;
    }
    root_fd = open(EXPOSE_STOCK_KMI_FIRMWARE_ROOT,
        O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW);
    if (root_fd < 0) {
        return -1;
    }
    if (fstat(root_fd, &status) != 0 || !S_ISDIR(status.st_mode)) {
        errno = ENOTDIR;
        stock_kmi_close_preserving_errno(root_fd);
        return -1;
    }
    if (fstatvfs(root_fd, &filesystem) != 0) {
        stock_kmi_close_preserving_errno(root_fd);
        return -1;
    }
    if ((filesystem.f_flag & ST_RDONLY) == 0) {
        if (mount(EXPOSE_STOCK_KMI_FIRMWARE_ROOT,
                EXPOSE_STOCK_KMI_FIRMWARE_ROOT, NULL,
                MS_BIND | MS_REC, NULL) != 0 ||
                mount(NULL, EXPOSE_STOCK_KMI_FIRMWARE_ROOT, NULL,
                    MS_BIND | MS_REMOUNT | MS_RDONLY | MS_NOSUID |
                        MS_NODEV | MS_NOEXEC,
                    NULL) != 0 ||
                statvfs(EXPOSE_STOCK_KMI_FIRMWARE_ROOT, &filesystem) != 0 ||
                (filesystem.f_flag & ST_RDONLY) == 0) {
            stock_kmi_close_preserving_errno(root_fd);
            return -1;
        }
    }
    if (close(root_fd) != 0) {
        return -1;
    }
    return stock_kmi_attest_immutable_firmware_store(manifest);
}

static int stock_kmi_preflight_closure(void *opaque,
        const struct skmi_manifest *manifest) {
    struct stock_kmi_linux_context *context =
        (struct stock_kmi_linux_context *)opaque;
    struct stock_kmi_module_set loaded;
    char modules_disabled[32];
    size_t i;

    if (context == NULL || manifest == NULL || getpid() != 1) {
        errno = EPERM;
        return -1;
    }
    if (stock_kmi_read_module_set(&loaded) != 0 || loaded.count != 0U ||
            stock_kmi_read_text(STOCK_KMI_MODULES_DISABLED_PATH,
                modules_disabled, sizeof(modules_disabled)) != 0 ||
            strcmp(modules_disabled, "0") != 0) {
        errno = EEXIST;
        return -1;
    }
    for (i = 0U; i < manifest->module_count; i++) {
        const struct skmi_module *module = &manifest->modules[i];
        struct stat status;
        size_t dependency_index;
        int fd;

        if (!stock_kmi_path_is_beneath(module->path,
                EXPOSE_STOCK_KMI_MODULE_ROOT) ||
                stock_kmi_arguments_attested(manifest, module) != 0) {
            return -1;
        }
        for (dependency_index = 0U;
                dependency_index < module->dependency_count;
                dependency_index++) {
            size_t candidate;
            int found = 0;

            for (candidate = 0U; candidate < i; candidate++) {
                if (strcmp(module->dependencies[dependency_index],
                        manifest->modules[candidate].kernel_name) == 0) {
                    found = 1;
                    break;
                }
            }
            if (!found) {
                errno = ENOENT;
                return -1;
            }
        }
        fd = open(module->path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
        if (fd < 0) {
            return -1;
        }
        if (fstat(fd, &status) != 0 || !S_ISREG(status.st_mode) ||
                status.st_size <= 0 ||
                (uintmax_t)status.st_size >
                    (uintmax_t)STOCK_KMI_MAX_MODULE_BYTES) {
            errno = EINVAL;
            stock_kmi_close_preserving_errno(fd);
            return -1;
        }
        if (close(fd) != 0) {
            return -1;
        }
    }
    /*
     * @ref LLP 0137#stock-kmi-kernel-module-contract — v1 credits only
     * firmware requests completed synchronously inside the observed
     * finit_module call. A bounded post-load wait cannot prove that a late or
     * asynchronous request will not occur after the credit boundary.
     */
    for (i = 0U; i < manifest->firmware_count; i++) {
        if (strcmp(manifest->firmware[i].request_timing,
                "synchronous") != 0) {
            errno = EOPNOTSUPP;
            return -1;
        }
    }
    context->manifest = manifest;
    if (stock_kmi_prepare_firmware_store(manifest) != 0 ||
            stock_kmi_prepare_autoload_monitor(context) != 0 ||
            stock_kmi_prepare_firmware_monitor(context) != 0) {
        return -1;
    }
    return 0;
}

static int stock_kmi_set_modprobe_empty(void *opaque) {
    (void)opaque;
    return stock_kmi_write_control(STOCK_KMI_MODPROBE_PATH, "\n", 1U);
}

static int stock_kmi_readback_modprobe_empty(void *opaque) {
    char value[SKMI_MAX_PATH_BYTES];

    (void)opaque;
    if (stock_kmi_read_text(STOCK_KMI_MODPROBE_PATH, value,
            sizeof(value)) != 0 || value[0] != '\0') {
        errno = EPERM;
        return -1;
    }
    return 0;
}

static int stock_kmi_create_memfd(const char *name) {
#if defined(SYS_memfd_create)
    return (int)syscall(SYS_memfd_create, name,
        (unsigned int)(MFD_CLOEXEC | MFD_ALLOW_SEALING));
#elif defined(__NR_memfd_create)
    return (int)syscall(__NR_memfd_create, name,
        (unsigned int)(MFD_CLOEXEC | MFD_ALLOW_SEALING));
#else
    (void)name;
    errno = ENOSYS;
    return -1;
#endif
}

static int stock_kmi_finit_module_once(int fd, const char *arguments) {
#if defined(SYS_finit_module)
    return (int)syscall(SYS_finit_module, fd, arguments, 0);
#elif defined(__NR_finit_module)
    return (int)syscall(__NR_finit_module, fd, arguments, 0);
#else
    (void)fd;
    (void)arguments;
    errno = ENOSYS;
    return -1;
#endif
}

static int stock_kmi_attest_firmware_trace(
        struct stock_kmi_linux_context *context,
        const struct skmi_manifest *manifest,
        const struct skmi_module *active_module,
        int require_complete);

/*
 * @ref LLP 0137#stock-kmi-kernel-module-contract — Copy the reviewed bytes
 * into a sealable memfd, digest those exact bytes, seal against every write
 * and size mutation, read the seals back, then invoke finit_module exactly
 * once. EEXIST is never credited.
 */
static int stock_kmi_load_module_once(void *opaque,
        const struct skmi_module *module,
        struct skmi_module_observation *observation) {
    struct stock_kmi_linux_context *context =
        (struct stock_kmi_linux_context *)opaque;
    struct stock_kmi_module_set loaded;
    struct stock_kmi_sha256 digest_context;
    unsigned char digest[STOCK_KMI_SHA256_BYTES];
    char copied_sha256[STOCK_KMI_SHA256_HEX_BYTES + 1U];
    char sealed_sha256[STOCK_KMI_SHA256_HEX_BYTES + 1U];
    unsigned char buffer[32768];
    struct stat before;
    struct stat after;
    int source_fd = -1;
    int memfd = -1;
    int seals = F_SEAL_WRITE | F_SEAL_GROW | F_SEAL_SHRINK | F_SEAL_SEAL;
    int loaded_seals;
    int load_result;
    int load_errno;
    unsigned int request_count = 0U;

    if (context == NULL || module == NULL || observation == NULL) {
        errno = EINVAL;
        return -1;
    }
    memset(observation, 0, sizeof(*observation));
    observation->outcome = SKMI_MODULE_READ_FAILED;
    if (context->manifest == NULL ||
            stock_kmi_monitors_are_armed(context) != 0) {
        observation->autoload_attempts = 1U;
        observation->system_errno = EOPNOTSUPP;
        return 0;
    }
    if (stock_kmi_monitors_are_armed(context) != 0 ||
            stock_kmi_trace_count_requests(&request_count) != 0) {
        observation->autoload_attempts = 1U;
        observation->system_errno = errno;
        return 0;
    }
    if (request_count != 0U) {
        observation->autoload_attempts = request_count;
        observation->system_errno = EBUSY;
        return 0;
    }
    if (stock_kmi_attest_firmware_trace(context, context->manifest,
            NULL, 0) != 0) {
        observation->outcome = SKMI_MODULE_FIRMWARE_MISMATCH;
        observation->system_errno = errno;
        return 0;
    }
    if (stock_kmi_read_module_set(&loaded) != 0 ||
            !stock_kmi_module_set_matches_prefix(&loaded,
                context->manifest, module->index)) {
        observation->autoload_attempts = 1U;
        observation->system_errno = EBUSY;
        return 0;
    }
    source_fd = open(module->path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (source_fd < 0) {
        observation->system_errno = errno;
        return 0;
    }
    if (fstat(source_fd, &before) != 0 || !S_ISREG(before.st_mode) ||
            before.st_size <= 0 ||
            (uintmax_t)before.st_size >
                (uintmax_t)STOCK_KMI_MAX_MODULE_BYTES) {
        observation->system_errno = errno != 0 ? errno : EINVAL;
        goto out;
    }
    memfd = stock_kmi_create_memfd(module->kernel_name);
    if (memfd < 0) {
        observation->outcome = SKMI_MODULE_SEAL_FAILED;
        observation->system_errno = errno;
        goto out;
    }
    stock_kmi_sha256_init(&digest_context);
    for (;;) {
        ssize_t amount = read(source_fd, buffer, sizeof(buffer));

        if (amount < 0) {
            if (errno == EINTR) {
                continue;
            }
            observation->system_errno = errno;
            goto out;
        }
        if (amount == 0) {
            break;
        }
        if (stock_kmi_write_full(memfd, buffer, (size_t)amount) != 0) {
            observation->system_errno = errno;
            goto out;
        }
        stock_kmi_sha256_update(&digest_context, buffer, (size_t)amount);
    }
    if (fstat(source_fd, &after) != 0 ||
            before.st_dev != after.st_dev || before.st_ino != after.st_ino ||
            before.st_size != after.st_size ||
            before.st_mtime != after.st_mtime ||
            before.st_ctime != after.st_ctime) {
        observation->system_errno = ESTALE;
        goto out;
    }
    stock_kmi_sha256_final(&digest_context, digest);
    stock_kmi_sha256_hex(digest, copied_sha256);
    if (!stock_kmi_text_equal_constant_time(copied_sha256, module->sha256)) {
        observation->outcome = SKMI_MODULE_HASH_MISMATCH;
        observation->system_errno = EBADMSG;
        goto out;
    }
    observation->outcome = SKMI_MODULE_SEAL_FAILED;
    if (fcntl(memfd, F_ADD_SEALS, seals) != 0) {
        observation->system_errno = errno;
        goto out;
    }
    loaded_seals = fcntl(memfd, F_GET_SEALS);
    if (loaded_seals < 0 || loaded_seals != seals) {
        observation->system_errno = loaded_seals < 0 ? errno : EPERM;
        goto out;
    }
    if (stock_kmi_sha256_fd(memfd, sealed_sha256) != 0 ||
            !stock_kmi_text_equal_constant_time(sealed_sha256,
                module->sha256) ||
            lseek(memfd, 0, SEEK_SET) < 0) {
        observation->system_errno = errno != 0 ? errno : EBADMSG;
        goto out;
    }
    observation->outcome = SKMI_MODULE_LOAD_FAILED;
    if (stock_kmi_monitors_are_armed(context) != 0 ||
            stock_kmi_trace_count_requests(&request_count) != 0) {
        observation->autoload_attempts = 1U;
        observation->system_errno = errno;
        goto out;
    }
    if (request_count != 0U) {
        observation->autoload_attempts = request_count;
        observation->system_errno = EBUSY;
        goto out;
    }
    if (stock_kmi_attest_firmware_trace(context, context->manifest,
            NULL, 0) != 0) {
        observation->outcome = SKMI_MODULE_FIRMWARE_MISMATCH;
        observation->system_errno = errno;
        goto out;
    }
    errno = 0;
    load_result = stock_kmi_finit_module_once(memfd, module->arguments);
    load_errno = errno;
    if (stock_kmi_monitors_are_armed(context) != 0 ||
            stock_kmi_trace_count_requests(&request_count) != 0) {
        observation->autoload_attempts = 1U;
        observation->system_errno = errno;
        goto out;
    }
    observation->autoload_attempts = request_count;
    if (load_result != 0) {
        observation->system_errno = load_errno;
        observation->outcome = load_errno == EEXIST ?
            SKMI_MODULE_EEXIST : SKMI_MODULE_LOAD_FAILED;
        goto out;
    }
    if (stock_kmi_attest_firmware_trace(context, context->manifest,
            module, 0) != 0) {
        observation->outcome = SKMI_MODULE_FIRMWARE_MISMATCH;
        observation->system_errno = errno;
        goto out;
    }
    if (stock_kmi_attest_module_trace_prefix(context->manifest,
            module->index + 1U) != 0) {
        observation->outcome = SKMI_MODULE_SIGNATURE_MISMATCH;
        observation->system_errno = errno;
        goto out;
    }
    observation->outcome = SKMI_MODULE_LOADED;
    observation->system_errno = 0;
    if (stock_kmi_read_module_set(&loaded) != 0 ||
            !stock_kmi_module_set_matches_prefix(&loaded,
                context->manifest, module->index + 1U)) {
        observation->autoload_attempts =
            observation->autoload_attempts == 0U ? 1U :
            observation->autoload_attempts;
        observation->system_errno = EBUSY;
    }

out:
    if (memfd >= 0) {
        (void)close(memfd);
    }
    if (source_fd >= 0) {
        (void)close(source_fd);
    }
    return 0;
}

/*
 * @ref LLP 0137#stock-kmi-kernel-module-contract — attesting only named
 * values is insufficient: an unlisted readable parameter is an unreviewed
 * effective input. Inventory every loaded module's parameter directory,
 * reject extras and unreadable entries, and require every manifest value.
 */
static int stock_kmi_attest_exact_parameter_inventory(
        const struct skmi_manifest *manifest) {
    unsigned char seen[SKMI_MAX_PARAMETERS];
    size_t module_index;
    size_t parameter_index;

    if (manifest == NULL) {
        errno = EINVAL;
        return -1;
    }
    memset(seen, 0, sizeof(seen));
    for (module_index = 0U; module_index < manifest->module_count;
            module_index++) {
        const char *module_name =
            manifest->modules[module_index].kernel_name;
        char directory_path[
            SKMI_MAX_PATH_BYTES + SKMI_MAX_IDENTIFIER_BYTES * 2U];
        DIR *directory = NULL;
        struct dirent *entry;
        int directory_fd = -1;
        int scan_fd = -1;
        size_t expected_count = 0U;
        int result = -1;

        for (parameter_index = 0U;
                parameter_index < manifest->parameter_count;
                parameter_index++) {
            if (strcmp(manifest->parameters[parameter_index].module,
                    module_name) == 0) {
                expected_count++;
            }
        }
        if (stock_kmi_format(directory_path, sizeof(directory_path),
                "/sys/module/%s/parameters", module_name) != 0) {
            return -1;
        }
        directory_fd = open(directory_path,
            O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW);
        if (directory_fd < 0) {
            if (errno == ENOENT && expected_count == 0U) {
                continue;
            }
            return -1;
        }
        scan_fd = dup(directory_fd);
        if (scan_fd < 0) {
            goto parameter_directory_out;
        }
        directory = fdopendir(scan_fd);
        if (directory == NULL) {
            goto parameter_directory_out;
        }
        scan_fd = -1;
        errno = 0;
        while ((entry = readdir(directory)) != NULL) {
            struct stat status;
            char value_path[
                SKMI_MAX_PATH_BYTES + SKMI_MAX_IDENTIFIER_BYTES * 2U];
            char value[SKMI_MAX_PARAMETER_VALUE_BYTES + 2U];
            size_t position;

            if (strcmp(entry->d_name, ".") == 0 ||
                    strcmp(entry->d_name, "..") == 0) {
                errno = 0;
                continue;
            }
            if (stock_kmi_parameter_position(manifest, module_name,
                    entry->d_name, &position) != 0 ||
                    seen[position] ||
                    fstatat(directory_fd, entry->d_name, &status,
                        AT_SYMLINK_NOFOLLOW) != 0 ||
                    !S_ISREG(status.st_mode) ||
                    stock_kmi_format(value_path, sizeof(value_path),
                        "%s/%s", directory_path, entry->d_name) != 0 ||
                    stock_kmi_read_text(value_path, value,
                        sizeof(value)) != 0 ||
                    strcmp(value,
                        manifest->parameters[position].expected) != 0) {
                errno = errno != 0 ? errno : EPERM;
                goto parameter_directory_out;
            }
            seen[position] = 1U;
            errno = 0;
        }
        if (errno != 0) {
            goto parameter_directory_out;
        }
        result = 0;

parameter_directory_out:
        {
            int saved_errno = errno;

            if (directory != NULL) {
                (void)closedir(directory);
            } else if (scan_fd >= 0) {
                (void)close(scan_fd);
            }
            if (directory_fd >= 0) {
                (void)close(directory_fd);
            }
            errno = saved_errno;
        }
        if (result != 0) {
            return -1;
        }
    }
    for (parameter_index = 0U;
            parameter_index < manifest->parameter_count;
            parameter_index++) {
        if (!seen[parameter_index]) {
            errno = ENOENT;
            return -1;
        }
    }
    return 0;
}

static int stock_kmi_attest_parameters(void *opaque,
        const struct skmi_manifest *manifest) {
    struct stock_kmi_linux_context *context =
        (struct stock_kmi_linux_context *)opaque;
    unsigned int request_count;

    if (stock_kmi_monitors_are_armed(context) != 0 ||
            stock_kmi_trace_count_requests(&request_count) != 0 ||
            request_count != 0U ||
            stock_kmi_attest_firmware_trace(context, manifest, NULL, 0) !=
                0) {
        errno = EBUSY;
        return -1;
    }
    if (stock_kmi_attest_exact_parameter_inventory(manifest) != 0 ||
            stock_kmi_monitors_are_armed(context) != 0 ||
            stock_kmi_trace_count_requests(&request_count) != 0 ||
            request_count != 0U ||
            stock_kmi_attest_firmware_trace(context, manifest, NULL, 0) !=
                0) {
        errno = errno != 0 ? errno : EIO;
        return -1;
    }
    return 0;
}

static int stock_kmi_firmware_request_matches(
        const struct skmi_manifest *manifest, const char *request,
        size_t request_length, size_t *position_out) {
    size_t root_length = strlen(EXPOSE_STOCK_KMI_FIRMWARE_ROOT);
    size_t i;

    for (i = 0U; i < manifest->firmware_count; i++) {
        const char *path = manifest->firmware[i].path;
        const char *relative;

        if (!stock_kmi_path_is_beneath(path,
                EXPOSE_STOCK_KMI_FIRMWARE_ROOT)) {
            continue;
        }
        relative = path + root_length;
        if (*relative == '/') {
            relative++;
        }
        if ((strlen(relative) == request_length &&
                memcmp(relative, request, request_length) == 0) ||
                (strlen(path) == request_length &&
                    memcmp(path, request, request_length) == 0)) {
            if (position_out != NULL) {
                *position_out = i;
            }
            return 1;
        }
    }
    return 0;
}

static int stock_kmi_trace_line_pid(const char *line, const char *marker,
        unsigned long *pid_out) {
    const char *bracket;
    const char *end;
    const char *dash = NULL;
    const char *cursor;
    unsigned long value = 0UL;

    if (line == NULL || marker == NULL || marker <= line ||
            pid_out == NULL) {
        errno = EINVAL;
        return -1;
    }
    bracket = memchr(line, '[', (size_t)(marker - line));
    if (bracket == NULL) {
        errno = EBADMSG;
        return -1;
    }
    end = bracket;
    while (end > line && (end[-1] == ' ' || end[-1] == '\t')) {
        end--;
    }
    for (cursor = line; cursor < end; cursor++) {
        if (*cursor == '-') {
            dash = cursor;
        }
    }
    if (dash == NULL || dash + 1 >= end) {
        errno = EBADMSG;
        return -1;
    }
    for (cursor = dash + 1; cursor < end; cursor++) {
        unsigned int digit;

        if (*cursor < '0' || *cursor > '9') {
            errno = EBADMSG;
            return -1;
        }
        digit = (unsigned int)(*cursor - '0');
        if (value > (ULONG_MAX - digit) / 10UL) {
            errno = EOVERFLOW;
            return -1;
        }
        value = value * 10UL + digit;
    }
    *pid_out = value;
    return 0;
}

/*
 * @ref LLP 0137#stock-kmi-kernel-module-contract — v1 attributes a firmware
 * request only when it is emitted by the PID 1 thread while finit_module for
 * the manifest-declared requester is synchronously in progress. Any event
 * before, between, or after those windows, or any duplicate, is fatal.
 */
static int stock_kmi_attest_firmware_trace(
        struct stock_kmi_linux_context *context,
        const struct skmi_manifest *manifest,
        const struct skmi_module *active_module,
        int require_complete) {
    unsigned char seen[SKMI_MAX_FIRMWARE];
    size_t positions[SKMI_MAX_FIRMWARE];
    char *trace = NULL;
    size_t trace_length = 0U;
    size_t offset = 0U;
    size_t marker_length =
        strlen(EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACE_MARKER);
    size_t field_length =
        strlen(EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_FIELD_PREFIX);
    size_t i;
    size_t observed = 0U;
    int result = -1;

    memset(seen, 0, sizeof(seen));
    if (context == NULL || manifest == NULL ||
            context->firmware_event_count > manifest->firmware_count ||
            marker_length == 0U || field_length == 0U ||
            stock_kmi_trace_instance_is_lossless(
                EXPOSE_STOCK_KMI_FIRMWARE_TRACE_INSTANCE) != 0 ||
            stock_kmi_read_path_bounded(
                EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACE_PATH,
                STOCK_KMI_MAX_TEXT_BYTES, &trace, &trace_length) != 0) {
        return -1;
    }
    memcpy(positions, context->firmware_event_positions,
        context->firmware_event_count * sizeof(positions[0]));
    while (offset < trace_length) {
        char *line = trace + offset;
        char *newline = memchr(line, '\n', trace_length - offset);
        size_t line_length;
        char *marker;
        char *field;
        char *value;
        char *value_end;
        int quoted = 0;
        size_t position;
        unsigned long event_pid;

        if (newline == NULL) {
            errno = EINVAL;
            goto out;
        }
        line_length = (size_t)(newline - line);
        offset += line_length + 1U;
        marker = memmem(line, line_length,
            EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_TRACE_MARKER, marker_length);
        if (marker == NULL) {
            continue;
        }
        if (stock_kmi_trace_line_pid(line, marker, &event_pid) != 0 ||
                event_pid != (unsigned long)getpid()) {
            errno = EPERM;
            goto out;
        }
        field = memmem(marker, (size_t)(newline - marker),
            EXPOSE_STOCK_KMI_FIRMWARE_REQUEST_FIELD_PREFIX, field_length);
        if (field == NULL) {
            errno = EBADMSG;
            goto out;
        }
        value = field + field_length;
        while (value < newline && *value == ' ') {
            value++;
        }
        if (value < newline && *value == '"') {
            quoted = 1;
            value++;
        }
        value_end = value;
        while (value_end < newline) {
            if ((quoted && *value_end == '"') ||
                    (!quoted && (*value_end == ' ' ||
                        *value_end == '\t'))) {
                break;
            }
            value_end++;
        }
        if (value_end == value ||
                (quoted && (value_end == newline || *value_end != '"')) ||
                !stock_kmi_firmware_request_matches(manifest, value,
                    (size_t)(value_end - value), &position)) {
            errno = EPERM;
            goto out;
        }
        {
            char *trailing = value_end + (quoted ? 1 : 0);

            while (trailing < newline &&
                    (*trailing == ' ' || *trailing == '\t')) {
                trailing++;
            }
            if (trailing != newline) {
                errno = EBADMSG;
                goto out;
            }
        }
        if (strcmp(manifest->firmware[position].request_timing,
                "synchronous") != 0 ||
                seen[position] || observed >= manifest->firmware_count) {
            errno = EPERM;
            goto out;
        }
        seen[position] = 1U;
        if (observed < context->firmware_event_count) {
            if (positions[observed] != position) {
                errno = ESTALE;
                goto out;
            }
        } else {
            if (active_module == NULL ||
                    strcmp(manifest->firmware[position].requester_module,
                        active_module->kernel_name) != 0) {
                errno = EPERM;
                goto out;
            }
            positions[observed] = position;
        }
        observed++;
    }
    if (observed < context->firmware_event_count ||
            (active_module == NULL &&
             observed != context->firmware_event_count)) {
        errno = observed < context->firmware_event_count ?
            ENODATA : EPERM;
        goto out;
    }
    if (require_complete && observed != manifest->firmware_count) {
        errno = ENODATA;
        goto out;
    }
    if (require_complete) {
        for (i = 0U; i < manifest->firmware_count; i++) {
            if (!seen[i]) {
                errno = ENODATA;
                goto out;
            }
        }
    }
    if (stock_kmi_trace_instance_is_lossless(
            EXPOSE_STOCK_KMI_FIRMWARE_TRACE_INSTANCE) != 0) {
        goto out;
    }
    if (observed > context->firmware_event_count) {
        memcpy(context->firmware_event_positions, positions,
            observed * sizeof(positions[0]));
        context->firmware_event_count = observed;
    }
    if (context->firmware_event_count != observed) {
        errno = ESTALE;
        goto out;
    }
    result = 0;

out:
    free(trace);
    return result;
}

static int stock_kmi_attest_firmware(void *opaque,
        const struct skmi_manifest *manifest) {
    struct stock_kmi_linux_context *context =
        (struct stock_kmi_linux_context *)opaque;
    char runtime_value[32];
    size_t i;

    if (stock_kmi_monitors_are_armed(context) != 0) {
        return -1;
    }
    if (EXPOSE_STOCK_KMI_FIRMWARE_FALLBACK_DISABLED != 1) {
        errno = EPERM;
        return -1;
    }
    if (EXPOSE_STOCK_KMI_FIRMWARE_FALLBACK_RUNTIME_PATH[0] != '\0' &&
            (stock_kmi_read_text(
                EXPOSE_STOCK_KMI_FIRMWARE_FALLBACK_RUNTIME_PATH,
                runtime_value, sizeof(runtime_value)) != 0 ||
             strcmp(runtime_value, "1") != 0)) {
        errno = EPERM;
        return -1;
    }
    for (i = 0U; i < manifest->firmware_count; i++) {
        if (strcmp(manifest->firmware[i].request_timing,
                "synchronous") != 0) {
            errno = EOPNOTSUPP;
            return -1;
        }
    }
    if (stock_kmi_attest_firmware_trace(context, manifest, NULL, 1) != 0 ||
            stock_kmi_attest_immutable_firmware_store(manifest) != 0 ||
            stock_kmi_monitors_are_armed(context) != 0 ||
            stock_kmi_attest_firmware_trace(context, manifest, NULL, 1) !=
                0) {
        return -1;
    }
    return 0;
}

static int stock_kmi_set_modules_disabled(void *opaque) {
    (void)opaque;
    return stock_kmi_write_control(STOCK_KMI_MODULES_DISABLED_PATH,
        "1\n", 2U);
}

static int stock_kmi_readback_modules_disabled(void *opaque) {
    char value[32];

    (void)opaque;
    if (stock_kmi_read_text(STOCK_KMI_MODULES_DISABLED_PATH,
            value, sizeof(value)) != 0 || strcmp(value, "1") != 0) {
        errno = EPERM;
        return -1;
    }
    return 0;
}

static int stock_kmi_attest_union(void *opaque,
        const struct skmi_manifest *manifest) {
    struct stock_kmi_linux_context *context =
        (struct stock_kmi_linux_context *)opaque;
    struct stock_kmi_module_set loaded;
    unsigned int request_count;

    if (stock_kmi_monitors_are_armed(context) != 0 ||
            stock_kmi_trace_count_requests(&request_count) != 0 ||
            request_count != 0U ||
            stock_kmi_attest_module_trace_prefix(manifest,
                manifest->module_count) != 0 ||
            stock_kmi_attest_firmware_trace(context, manifest, NULL, 1) !=
                0 ||
            stock_kmi_attest_exact_parameter_inventory(manifest) != 0 ||
            stock_kmi_attest_immutable_firmware_store(manifest) != 0 ||
            stock_kmi_read_module_set(&loaded) != 0 ||
            !stock_kmi_module_set_matches_prefix(&loaded, manifest,
                manifest->module_count)) {
        errno = EIO;
        return -1;
    }
    if (stock_kmi_monitors_are_armed(context) != 0 ||
            stock_kmi_trace_count_requests(&request_count) != 0 ||
            request_count != 0U ||
            stock_kmi_attest_module_trace_prefix(manifest,
                manifest->module_count) != 0 ||
            stock_kmi_attest_firmware_trace(context, manifest, NULL, 1) !=
                0) {
        errno = EIO;
        return -1;
    }
    return 0;
}

static int stock_kmi_read_ulong(const char *path, unsigned long *value_out) {
    char value[64];
    char *end = NULL;
    unsigned long parsed;

    if (value_out == NULL ||
            stock_kmi_read_text(path, value, sizeof(value)) != 0 ||
            value[0] == '\0' || (value[0] == '0' && value[1] != '\0')) {
        errno = EINVAL;
        return -1;
    }
    errno = 0;
    parsed = strtoul(value, &end, 10);
    if (errno != 0 || end == NULL || *end != '\0') {
        errno = EINVAL;
        return -1;
    }
    *value_out = parsed;
    return 0;
}

static int stock_kmi_attest_taint(void *opaque,
        unsigned long expected_taint) {
    struct stock_kmi_linux_context *context =
        (struct stock_kmi_linux_context *)opaque;
    char record[STOCK_KMI_EVIDENCE_BYTES];
    unsigned long actual_taint;
    unsigned int i;

    if (context == NULL ||
            stock_kmi_read_ulong(STOCK_KMI_TAINT_PATH, &actual_taint) != 0 ||
            actual_taint != expected_taint ||
            stock_kmi_format(record, sizeof(record),
                "expose-stock-kmi event=credit-boundary taint=%lu nonce=%llu\n",
                actual_taint, context->evidence_nonce) != 0) {
        errno = EIO;
        return -1;
    }
    for (i = 0U; i < SKMI_EVIDENCE_SINKS; i++) {
        if ((context->sink_preflight_mask & (1U << i)) == 0U ||
                stock_kmi_write_sink_record(i, &context->sinks[i],
                    record) != 0) {
            return -1;
        }
    }
    return 0;
}

static int stock_kmi_write_failure_evidence(void *opaque,
        unsigned int sink_index, const struct skmi_sink *sink,
        const struct skmi_failure *failure) {
    struct stock_kmi_linux_context *context =
        (struct stock_kmi_linux_context *)opaque;
    char detail[sizeof(failure->detail)];
    char taint_text[32];
    char record[STOCK_KMI_EVIDENCE_BYTES];
    unsigned long taint;
    int taint_errno = 0;

    if (context == NULL || failure == NULL ||
            context->evidence_nonce == 0ULL) {
        errno = EINVAL;
        return -1;
    }
    stock_kmi_sanitize_detail(failure->detail, detail, sizeof(detail));
    if (stock_kmi_read_ulong(STOCK_KMI_TAINT_PATH, &taint) == 0) {
        (void)snprintf(taint_text, sizeof(taint_text), "%lu", taint);
    } else {
        taint_errno = errno;
        (void)snprintf(taint_text, sizeof(taint_text), "unreadable");
    }
    if (stock_kmi_format(record, sizeof(record),
            "expose-stock-kmi event=failure sink=%u code=%s primary=%s "
            "line=%lu module=%lu errno=%d taint=%s taint_errno=%d "
            "nonce=%llu detail=%s\n",
            sink_index, skmi_failure_code_name(failure->code),
            skmi_failure_code_name(failure->primary_code),
            (unsigned long)failure->line,
            (unsigned long)failure->module_index,
            failure->system_errno, taint_text, taint_errno,
            context->evidence_nonce, detail) != 0) {
        return -1;
    }
    return stock_kmi_write_sink_record(sink_index, sink, record);
}

static void stock_kmi_sysrq(const char *command) {
    (void)stock_kmi_write_control(STOCK_KMI_SYSRQ_ENABLE_PATH, "1\n", 2U);
    (void)stock_kmi_write_control(STOCK_KMI_SYSRQ_TRIGGER_PATH,
        command, strlen(command));
}

/*
 * @ref LLP 0137#stock-kmi-kernel-module-contract — Once insertion starts,
 * recovery cannot return to userspace: reset is the only real stop for loaded
 * kernel code, while missing durable evidence selects the safe-halt branch.
 */
static void stock_kmi_recover_internal(enum skmi_recovery_action action,
        const char *reason) __attribute__((noreturn));

static void stock_kmi_recover_internal(enum skmi_recovery_action action,
        const char *reason) {
    (void)reason;

    /*
     * @ref LLP 0137#stock-kmi-kernel-module-contract — recovery after a
     * rejected insertion is deliberately free of sync(2) and other
     * unbounded storage waits.  Both outcomes first request the pinned
     * bootloader target; the remaining calls are a finite, non-returning
     * fallback ladder for kernels which reject an earlier reboot command.
     */
#if defined(SYS_reboot)
    (void)syscall(SYS_reboot, LINUX_REBOOT_MAGIC1,
        LINUX_REBOOT_MAGIC2, LINUX_REBOOT_CMD_RESTART2, "bootloader");
#endif
    if (action == SKMI_RECOVER_RESET) {
        (void)reboot(RB_AUTOBOOT);
        stock_kmi_sysrq("b\n");
    } else {
        (void)reboot(RB_POWER_OFF);
        stock_kmi_sysrq("o\n");
    }

    /*
     * A rejected reboot/poweroff must still not return to Stage0.  A sysrq
     * panic gives the kernel's configured panic watchdog one last bounded
     * recovery route; killing global init is the terminal kernel fail-stop
     * if sysrq is unavailable.  Exact restart2/sysrq/watchdog behavior is an
     * attended qualification item, never inferred from host tests.
     */
    stock_kmi_sysrq("c\n");
    (void)reboot(RB_HALT_SYSTEM);
    _exit(action == SKMI_RECOVER_RESET ? 125 : 126);
}

static void stock_kmi_recover_callback(void *opaque,
        enum skmi_recovery_action action,
        const struct skmi_failure *failure) {
    (void)opaque;
    stock_kmi_recover_internal(action,
        failure == NULL ? "stock-kmi-failure" : failure->detail);
}

static const struct skmi_ops stock_kmi_linux_ops = {
    .preflight_sink = stock_kmi_preflight_sink,
    .attest_identity = stock_kmi_attest_identity,
    .attest_kmi = stock_kmi_attest_kmi,
    .attest_slot = stock_kmi_attest_slot,
    .attest_signature_policy = stock_kmi_attest_signature_policy,
    .preflight_closure = stock_kmi_preflight_closure,
    .set_modprobe_empty = stock_kmi_set_modprobe_empty,
    .readback_modprobe_empty = stock_kmi_readback_modprobe_empty,
    .load_module_once = stock_kmi_load_module_once,
    .attest_parameters = stock_kmi_attest_parameters,
    .attest_firmware = stock_kmi_attest_firmware,
    .set_modules_disabled = stock_kmi_set_modules_disabled,
    .readback_modules_disabled = stock_kmi_readback_modules_disabled,
    .attest_union = stock_kmi_attest_union,
    .attest_taint = stock_kmi_attest_taint,
    .write_failure_evidence = stock_kmi_write_failure_evidence,
    .recover = stock_kmi_recover_callback
};

static void stock_kmi_emergency_failure(struct stock_kmi_linux_context *context,
        enum skmi_failure_code code, int system_errno,
        const char *detail) __attribute__((noreturn));

static void stock_kmi_emergency_failure(struct stock_kmi_linux_context *context,
        enum skmi_failure_code code, int system_errno, const char *detail) {
    struct skmi_failure failure;
    unsigned int i;

    memset(&failure, 0, sizeof(failure));
    failure.code = code;
    failure.primary_code = code;
    failure.module_index = (size_t)-1;
    failure.system_errno = system_errno;
    if (detail != NULL) {
        (void)snprintf(failure.detail, sizeof(failure.detail), "%s", detail);
    }
    for (i = 0U; i < SKMI_EVIDENCE_SINKS; i++) {
        (void)stock_kmi_write_failure_evidence(context, i, NULL, &failure);
    }
    stock_kmi_recover_internal(SKMI_RECOVER_SAFE_HALT, failure.detail);
}

/*
 * @ref LLP 0137#stock-kmi-kernel-module-contract — The manifest is read in
 * full under a hard bound and compared with the digest embedded by the caller
 * before the portable parser can authorize the first insertion.
 */
int stock_kmi_linux_run(const char *manifest_path,
        const char *expected_manifest_sha256) {
    struct stock_kmi_linux_context context;
    struct stat before;
    struct stat after;
    struct skmi_result result;
    char *manifest_bytes = NULL;
    size_t manifest_length = 0U;
    char parsed_sha256[STOCK_KMI_SHA256_HEX_BYTES + 1U];
    char fd_sha256[STOCK_KMI_SHA256_HEX_BYTES + 1U];
    char boot_id[38];
    int manifest_fd = -1;
    int saved_errno;

    memset(&context, 0, sizeof(context));
    if (stock_kmi_read_text(EXPOSE_STOCK_KMI_BOOT_ID_PATH,
            boot_id, sizeof(boot_id)) != 0 ||
            stock_kmi_linux_boot_id_nonce(
                boot_id, strlen(boot_id), &context.evidence_nonce) != 0) {
        saved_errno = errno != 0 ? errno : EINVAL;
        stock_kmi_emergency_failure(&context,
            SKMI_FAIL_EVIDENCE_PREFLIGHT, saved_errno,
            "canonical per-boot evidence nonce is unavailable");
    }
    if (manifest_path == NULL || manifest_path[0] != '/' ||
            !stock_kmi_sha256_hex_is_canonical(
                expected_manifest_sha256)) {
        stock_kmi_emergency_failure(&context, SKMI_FAIL_API, EINVAL,
            "manifest path or compiled digest is invalid");
    }
    manifest_fd = open(manifest_path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (manifest_fd < 0 || fstat(manifest_fd, &before) != 0 ||
            !S_ISREG(before.st_mode) || before.st_size <= 0 ||
            (uintmax_t)before.st_size > (uintmax_t)SKMI_MAX_MANIFEST_BYTES) {
        saved_errno = errno != 0 ? errno : EINVAL;
        stock_kmi_close_preserving_errno(manifest_fd);
        stock_kmi_emergency_failure(&context, SKMI_FAIL_MANIFEST,
            saved_errno, "manifest open or bounded regular-file check failed");
    }
    if (stock_kmi_read_bounded_fd(manifest_fd, SKMI_MAX_MANIFEST_BYTES,
            &manifest_bytes, &manifest_length) != 0 ||
            manifest_length != (size_t)before.st_size ||
            fstat(manifest_fd, &after) != 0 ||
            before.st_dev != after.st_dev || before.st_ino != after.st_ino ||
            before.st_size != after.st_size ||
            before.st_mtime != after.st_mtime ||
            before.st_ctime != after.st_ctime) {
        saved_errno = errno != 0 ? errno : ESTALE;
        stock_kmi_close_preserving_errno(manifest_fd);
        free(manifest_bytes);
        stock_kmi_emergency_failure(&context, SKMI_FAIL_MANIFEST,
            saved_errno, "whole-file manifest read failed or changed");
    }
    stock_kmi_sha256_bytes(manifest_bytes, manifest_length, parsed_sha256);
    if (stock_kmi_sha256_fd(manifest_fd, fd_sha256) != 0 ||
            fstat(manifest_fd, &after) != 0 ||
            before.st_dev != after.st_dev || before.st_ino != after.st_ino ||
            before.st_size != after.st_size ||
            before.st_mtime != after.st_mtime ||
            before.st_ctime != after.st_ctime) {
        saved_errno = errno != 0 ? errno : ESTALE;
        stock_kmi_close_preserving_errno(manifest_fd);
        free(manifest_bytes);
        stock_kmi_emergency_failure(&context, SKMI_FAIL_MANIFEST,
            saved_errno, "manifest same-fd digest or final metadata check failed");
    }
    if (close(manifest_fd) != 0) {
        saved_errno = errno;
        free(manifest_bytes);
        stock_kmi_emergency_failure(&context, SKMI_FAIL_MANIFEST,
            saved_errno, "manifest close failed");
    }
    if (!stock_kmi_text_equal_constant_time(parsed_sha256, fd_sha256) ||
            !stock_kmi_text_equal_constant_time(parsed_sha256,
                expected_manifest_sha256)) {
        free(manifest_bytes);
        stock_kmi_emergency_failure(&context, SKMI_FAIL_MANIFEST,
            EBADMSG, "compiled manifest digest mismatch");
    }
    result = skmi_execute_bytes(manifest_bytes, manifest_length,
        &stock_kmi_linux_ops, &context);
    free(manifest_bytes);
    if (!result.success) {
        stock_kmi_emergency_failure(&context, result.failure.code,
            result.failure.system_errno,
            "portable stock-kmi transaction returned after recovery");
    }
    return 0;
}

void stock_kmi_linux_recover(const char *reason) {
    stock_kmi_recover_internal(SKMI_RECOVER_RESET, reason);
}

#else

/*
 * The production backend is Linux-only. Keeping a tiny non-Linux translation
 * unit lets host/static macOS checks compile the source without pretending
 * that kernel admission can be exercised there.
 */
int stock_kmi_linux_run(const char *manifest_path,
        const char *expected_manifest_sha256) {
    (void)manifest_path;
    (void)expected_manifest_sha256;
    errno = ENOTSUP;
    return -1;
}

void stock_kmi_linux_recover(const char *reason) {
    (void)reason;
    _exit(127);
}

#endif
