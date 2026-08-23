#ifndef EXPOSE_RUNG17B_TARGET_RUNTIME_H
#define EXPOSE_RUNG17B_TARGET_RUNTIME_H

#include <errno.h>
#include <fcntl.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#ifndef EXPOSE_RUNG17B_TARGET_MANIFEST_PATH
#define EXPOSE_RUNG17B_TARGET_MANIFEST_PATH "/expose-rung17b-target.json"
#endif

#ifndef EXPOSE_RUNG17B_BOOTCONFIG_PATH
#define EXPOSE_RUNG17B_BOOTCONFIG_PATH "/proc/bootconfig"
#endif

#define EXPOSE_RUNG17B_BOOTCONFIG_LIMIT (64u * 1024u)

enum expose_rung17b_target_runtime_result {
    EXPOSE_RUNG17B_TARGET_RUNTIME_OK = 0,
    EXPOSE_RUNG17B_TARGET_RUNTIME_MANIFEST = 1,
    EXPOSE_RUNG17B_TARGET_RUNTIME_BOOTCONFIG = 2,
    EXPOSE_RUNG17B_TARGET_RUNTIME_SERIAL = 3,
    EXPOSE_RUNG17B_TARGET_RUNTIME_SLOT = 4,
};

_Static_assert(sizeof(EXPOSE_RUNG17B_TARGET_MANIFEST_CANONICAL) - 1u ==
    EXPOSE_RUNG17B_TARGET_MANIFEST_BYTES,
    "generated target manifest byte count is inconsistent");

/* Compare the staged target contract byte-for-byte with the canonical JSON
 * embedded in this executable. A digest printed in a log is not an execution
 * boundary: both native components must reject a missing, writable, aliased,
 * or differently generated manifest before touching modem/audio state.
 *
 * @ref LLP 0157#17b-phone-call — QMI call state, data, and call audio must be
 * causally bound to one exact provisioned phone contract. */
static inline int expose_rung17b_validate_manifest_file(void) {
    static const unsigned char expected[] =
        EXPOSE_RUNG17B_TARGET_MANIFEST_CANONICAL;
    struct stat before;
    struct stat after;
    size_t offset = 0;
    int fd;

    fd = open(EXPOSE_RUNG17B_TARGET_MANIFEST_PATH,
        O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) return -1;
    if (fstat(fd, &before) != 0 || !S_ISREG(before.st_mode) ||
            before.st_uid != 0 || before.st_nlink != 1 ||
            (before.st_mode & 022) != 0 ||
            before.st_size != (off_t)EXPOSE_RUNG17B_TARGET_MANIFEST_BYTES)
        goto failed;
    while (offset < EXPOSE_RUNG17B_TARGET_MANIFEST_BYTES) {
        unsigned char buffer[512];
        size_t wanted = EXPOSE_RUNG17B_TARGET_MANIFEST_BYTES - offset;
        ssize_t count;

        if (wanted > sizeof(buffer)) wanted = sizeof(buffer);
        count = read(fd, buffer, wanted);
        if (count < 0) {
            if (errno == EINTR) continue;
            goto failed;
        }
        if (count == 0 || memcmp(buffer, expected + offset,
                (size_t)count) != 0) {
            errno = EPROTO;
            goto failed;
        }
        offset += (size_t)count;
    }
    {
        unsigned char trailing;
        ssize_t count;

        do {
            count = read(fd, &trailing, 1u);
        } while (count < 0 && errno == EINTR);
        if (count != 0) {
            if (count > 0) errno = EFBIG;
            goto failed;
        }
    }
    if (fstat(fd, &after) != 0 || before.st_dev != after.st_dev ||
            before.st_ino != after.st_ino || before.st_size != after.st_size ||
            before.st_mode != after.st_mode || before.st_uid != after.st_uid ||
            before.st_nlink != after.st_nlink)
        goto failed;
    return close(fd);

failed:
    {
        int saved = errno != 0 ? errno : EPROTO;
        close(fd);
        errno = saved;
        return -1;
    }
}

static inline int expose_rung17b_bootconfig_value_matches(
        const char *data, size_t length, const char *wanted_key,
        const char *wanted_value) {
    size_t offset = 0;
    unsigned int matches = 0;

    while (offset < length) {
        size_t line_start = offset;
        size_t line_end;
        size_t equals;
        size_t key_end;
        size_t value_start;
        size_t value_end;

        while (offset < length && data[offset] != '\n') offset++;
        line_end = offset;
        if (offset < length) offset++;
        if (line_end > line_start && data[line_end - 1u] == '\r') line_end--;
        equals = line_start;
        while (equals < line_end && data[equals] != '=') equals++;
        if (equals == line_end) continue;
        key_end = equals;
        while (key_end > line_start &&
                (data[key_end - 1u] == ' ' || data[key_end - 1u] == '\t'))
            key_end--;
        while (line_start < key_end &&
                (data[line_start] == ' ' || data[line_start] == '\t'))
            line_start++;
        if (key_end - line_start != strlen(wanted_key) ||
                memcmp(data + line_start, wanted_key,
                    key_end - line_start) != 0)
            continue;
        if (matches++ != 0u) return 0;
        value_start = equals + 1u;
        while (value_start < line_end &&
                (data[value_start] == ' ' || data[value_start] == '\t'))
            value_start++;
        value_end = line_end;
        while (value_end > value_start &&
                (data[value_end - 1u] == ' ' || data[value_end - 1u] == '\t'))
            value_end--;
        if (value_end - value_start >= 2u && data[value_start] == '"' &&
                data[value_end - 1u] == '"') {
            value_start++;
            value_end--;
        }
        if (value_end - value_start != strlen(wanted_value) ||
                memcmp(data + value_start, wanted_value,
                    value_end - value_start) != 0)
            return 0;
    }
    return matches == 1u;
}

static inline int expose_rung17b_validate_boot_identity(void) {
    struct stat status;
    char *data;
    size_t used = 0;
    int fd;
    int result = EXPOSE_RUNG17B_TARGET_RUNTIME_BOOTCONFIG;

    fd = open(EXPOSE_RUNG17B_BOOTCONFIG_PATH,
        O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) return result;
    if (fstat(fd, &status) != 0 || !S_ISREG(status.st_mode)) {
        close(fd);
        return result;
    }
    data = malloc(EXPOSE_RUNG17B_BOOTCONFIG_LIMIT + 1u);
    if (data == NULL) {
        close(fd);
        return result;
    }
    while (used < EXPOSE_RUNG17B_BOOTCONFIG_LIMIT) {
        ssize_t count = read(fd, data + used,
            EXPOSE_RUNG17B_BOOTCONFIG_LIMIT - used);

        if (count < 0) {
            if (errno == EINTR) continue;
            goto out;
        }
        if (count == 0) break;
        used += (size_t)count;
    }
    if (used == 0u || used == EXPOSE_RUNG17B_BOOTCONFIG_LIMIT) goto out;
    data[used] = '\0';
    if (!expose_rung17b_bootconfig_value_matches(data, used,
            "androidboot.serialno", EXPOSE_RUNG17B_TARGET_SERIAL)) {
        result = EXPOSE_RUNG17B_TARGET_RUNTIME_SERIAL;
        goto out;
    }
    if (!expose_rung17b_bootconfig_value_matches(data, used,
            "androidboot.slot_suffix", EXPOSE_RUNG17B_TARGET_SLOT)) {
        result = EXPOSE_RUNG17B_TARGET_RUNTIME_SLOT;
        goto out;
    }
    result = EXPOSE_RUNG17B_TARGET_RUNTIME_OK;

out:
    free(data);
    close(fd);
    return result;
}

static inline int expose_rung17b_validate_runtime_target(void) {
    if (expose_rung17b_validate_manifest_file() != 0)
        return EXPOSE_RUNG17B_TARGET_RUNTIME_MANIFEST;
    return expose_rung17b_validate_boot_identity();
}

#endif
