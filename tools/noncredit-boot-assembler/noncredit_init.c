// Expose noncredit diagnostic PID-1 shim.
//
// This is intentionally not the LLP 0137 stock-KMI transaction. It validates
// and announces the positive noncredit marker, performs one hash-declared
// ordered module load with finit_module flags=0, then execs the ordinary
// no-handoff stage0 runtime. Any malformed input or module refusal reboots to
// the bootloader without invoking that runtime.
//
// @ref LLP 0137#stock-kmi-kernel-module-contract — this diagnostic loader
// cannot make an item-12 qualification claim or substitute for its evidence.

#define _GNU_SOURCE

#include <errno.h>
#include <fcntl.h>
#include <linux/reboot.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/types.h>
#include <unistd.h>

#ifndef EXPOSE_NONCREDIT_ARTIFACT_NAME
#error EXPOSE_NONCREDIT_ARTIFACT_NAME is required
#endif
#ifndef EXPOSE_NONCREDIT_MODULE_ARCHIVE_BUILD
#error EXPOSE_NONCREDIT_MODULE_ARCHIVE_BUILD is required
#endif
#ifndef EXPOSE_NONCREDIT_INSTALLED_BUILD
#error EXPOSE_NONCREDIT_INSTALLED_BUILD is required
#endif
#ifndef EXPOSE_NONCREDIT_BUILD_RELATION
#error EXPOSE_NONCREDIT_BUILD_RELATION is required
#endif
#ifndef EXPOSE_NONCREDIT_MODULE_LIST_SHA256
#error EXPOSE_NONCREDIT_MODULE_LIST_SHA256 is required
#endif
#ifndef EXPOSE_NONCREDIT_MODULE_COUNT
#error EXPOSE_NONCREDIT_MODULE_COUNT is required
#endif
#ifndef EXPOSE_NONCREDIT_MODULE_SIG_PROTECT
#error EXPOSE_NONCREDIT_MODULE_SIG_PROTECT is required
#endif
#if EXPOSE_NONCREDIT_MODULE_COUNT < 1 || EXPOSE_NONCREDIT_MODULE_COUNT > 4096
#error EXPOSE_NONCREDIT_MODULE_COUNT must be in 1..4096
#endif
#if EXPOSE_NONCREDIT_MODULE_SIG_PROTECT != 0 && EXPOSE_NONCREDIT_MODULE_SIG_PROTECT != 1
#error EXPOSE_NONCREDIT_MODULE_SIG_PROTECT must be 0 or 1
#endif

#define MARKER_PATH "/expose-noncredit-image.json"
#define MODULE_LIST_PATH "/expose-modules.load"
#define MODULE_ROOT "/lib/modules"
#define RUNTIME_PATH "/expose-init-runtime"
#define MARKER_MAX_BYTES 4096U
#define LIST_MAX_BYTES (1024U * 1024U)
#define MODULE_MAX_BYTES (128U * 1024U * 1024U)
#define MODULE_MAX_ROWS 4096U

static int kmsg_fd = -1;
static int pmsg_fd = -1;

static void emit(const char *format, ...) {
    char body[1536];
    char record[1664];
    va_list args;
    int body_length;
    int record_length;

    va_start(args, format);
    body_length = vsnprintf(body, sizeof(body), format, args);
    va_end(args);
    if (body_length < 0) {
        return;
    }
    body[sizeof(body) - 1] = '\0';
    record_length = snprintf(record, sizeof(record),
        "EXPOSE_NONCREDIT %s\n", body);
    if (record_length < 0) {
        return;
    }
    if ((size_t)record_length >= sizeof(record)) {
        record_length = (int)sizeof(record) - 1;
        record[record_length - 1] = '\n';
        record[record_length] = '\0';
    }
    if (kmsg_fd >= 0) {
        (void)write(kmsg_fd, record, (size_t)record_length);
    }
    if (pmsg_fd >= 0) {
        (void)write(pmsg_fd, record, (size_t)record_length);
    }
    (void)write(STDERR_FILENO, record, (size_t)record_length);
}

static void ensure_directory(const char *path, mode_t mode) {
    if (mkdir(path, mode) != 0 && errno != EEXIST) {
        emit("event=mount_setup_failed path=%s errno=%d", path, errno);
    }
}

static void mount_one(const char *source, const char *target,
        const char *type, unsigned long flags, const char *data) {
    if (mount(source, target, type, flags, data) != 0 && errno != EBUSY) {
        emit("event=mount_failed target=%s type=%s errno=%d", target,
            type, errno);
    }
}

static void mount_runtime_filesystems(void) {
    ensure_directory("/proc", 0755);
    ensure_directory("/sys", 0755);
    ensure_directory("/dev", 0755);
    ensure_directory("/tmp", 0755);
    mount_one("proc", "/proc", "proc", MS_NOSUID | MS_NODEV | MS_NOEXEC, "");
    mount_one("sysfs", "/sys", "sysfs", MS_NOSUID | MS_NODEV | MS_NOEXEC, "");
    mount_one("devtmpfs", "/dev", "devtmpfs", MS_NOSUID, "mode=0755");
    mount_one("tmpfs", "/tmp", "tmpfs", MS_NOSUID | MS_NODEV, "mode=0755");
    kmsg_fd = open("/dev/kmsg", O_WRONLY | O_CLOEXEC | O_NOFOLLOW);
    pmsg_fd = open("/dev/pmsg0", O_WRONLY | O_CLOEXEC | O_NOFOLLOW);
}

static int atom_valid(const char *value, int filename) {
    size_t index;
    size_t length = strlen(value);
    size_t maximum = filename ? 126U : 128U;

    if (length == 0 || length > maximum ||
            !((value[0] >= 'a' && value[0] <= 'z') ||
              (value[0] >= 'A' && value[0] <= 'Z') ||
              (value[0] >= '0' && value[0] <= '9'))) {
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

static int marker_contains(const char *marker, const char *key,
        const char *serialized_value) {
    char expected[512];
    int length = snprintf(expected, sizeof(expected), "\"%s\":%s",
        key, serialized_value);

    return length > 0 && (size_t)length < sizeof(expected) &&
        strstr(marker, expected) != 0;
}

static int marker_value_valid(const char *value) {
    size_t index;
    size_t length = strlen(value);

    if (length == 0 || length > 128 ||
            !((value[0] >= 'a' && value[0] <= 'z') ||
              (value[0] >= 'A' && value[0] <= 'Z') ||
              (value[0] >= '0' && value[0] <= '9'))) {
        return 0;
    }
    for (index = 0; index < length; index++) {
        unsigned char character = (unsigned char)value[index];
        if ((character >= 'a' && character <= 'z') ||
                (character >= 'A' && character <= 'Z') ||
                (character >= '0' && character <= '9') ||
                character == '.' || character == '_' || character == '-') {
            continue;
        }
        return 0;
    }
    return 1;
}

static int marker_contains_string(const char *marker, const char *key,
        const char *value) {
    char serialized[384];
    int length;

    if (!marker_value_valid(value)) {
        return 0;
    }
    length = snprintf(serialized, sizeof(serialized), "\"%s\"", value);
    return length > 0 && (size_t)length < sizeof(serialized) &&
        marker_contains(marker, key, serialized);
}

static int validate_and_announce_marker(void) {
    char marker[MARKER_MAX_BYTES + 1];
    char count[32];
    struct stat before;
    struct stat after;
    ssize_t length;
    int fd;

    fd = open(MARKER_PATH, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) {
        emit("event=marker_result result=failed errno=%d", errno);
        return -1;
    }
    if (fstat(fd, &before) != 0) {
        int saved_errno = errno;
        (void)close(fd);
        emit("event=marker_result result=failed errno=%d", saved_errno);
        return -1;
    }
    if (!S_ISREG(before.st_mode) || before.st_size <= 0 ||
            before.st_size > MARKER_MAX_BYTES) {
        int saved_errno = EINVAL;
        (void)close(fd);
        emit("event=marker_result result=failed errno=%d", saved_errno);
        return -1;
    }
    length = read(fd, marker, MARKER_MAX_BYTES + 1);
    if (length != before.st_size || fstat(fd, &after) != 0 ||
            before.st_dev != after.st_dev || before.st_ino != after.st_ino ||
            before.st_size != after.st_size ||
            before.st_mtime != after.st_mtime || memchr(marker, '\0',
                length > 0 ? (size_t)length : 0) != 0) {
        (void)close(fd);
        emit("event=marker_result result=failed errno=%d", EIO);
        return -1;
    }
    (void)close(fd);
    marker[length] = '\0';
    (void)snprintf(count, sizeof(count), "%u",
        (unsigned int)EXPOSE_NONCREDIT_MODULE_COUNT);
    if (!marker_contains(marker, "schema_version", "1") ||
            !marker_contains_string(marker, "image_class",
                "noncredit-diagnostic") ||
            !marker_contains_string(marker, "artifact_name",
                EXPOSE_NONCREDIT_ARTIFACT_NAME) ||
            !marker_contains(marker, "llp_0137_item_12_qualified", "false") ||
            !marker_contains(marker, "llp_0147_developer_pixel_proof", "false") ||
            !marker_contains(marker, "llp_0151_credit", "false") ||
            !marker_contains(marker, "module_load_force", "false") ||
            !marker_contains_string(marker, "module_archive_build",
                EXPOSE_NONCREDIT_MODULE_ARCHIVE_BUILD) ||
            !marker_contains_string(marker, "installed_build",
                EXPOSE_NONCREDIT_INSTALLED_BUILD) ||
            !marker_contains_string(marker, "archive_installed_build_relation",
                EXPOSE_NONCREDIT_BUILD_RELATION) ||
            !marker_contains_string(marker, "module_load_manifest_sha256",
                EXPOSE_NONCREDIT_MODULE_LIST_SHA256) ||
            !marker_contains(marker, "module_load_ordered_count", count) ||
            !marker_contains(marker, "module_sig_protect",
                EXPOSE_NONCREDIT_MODULE_SIG_PROTECT ? "true" : "false")) {
        emit("event=marker_result result=failed errno=%d", EINVAL);
        return -1;
    }
    emit("event=marker_result result=ok image_class=noncredit-diagnostic artifact_name=%s llp_0137_item_12_qualified=false llp_0147_developer_pixel_proof=false llp_0151_credit=false module_archive_build=%s installed_build=%s archive_installed_build_relation=%s module_load_force=false module_load_manifest_sha256=%s module_load_ordered_count=%u module_sig_protect=%d",
        EXPOSE_NONCREDIT_ARTIFACT_NAME,
        EXPOSE_NONCREDIT_MODULE_ARCHIVE_BUILD,
        EXPOSE_NONCREDIT_INSTALLED_BUILD,
        EXPOSE_NONCREDIT_BUILD_RELATION,
        EXPOSE_NONCREDIT_MODULE_LIST_SHA256,
        (unsigned int)EXPOSE_NONCREDIT_MODULE_COUNT,
        (int)EXPOSE_NONCREDIT_MODULE_SIG_PROTECT);
    return 0;
}

static int load_modules(void) {
    char line[1024];
    struct stat list_status;
    FILE *list;
    int list_fd;
    unsigned int index = 0;

    list_fd = open(MODULE_LIST_PATH, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (list_fd < 0) {
        emit("event=module_list_result result=failed count=0 errno=%d force=0 item_12_qualified=false",
            errno);
        return -1;
    }
    if (fstat(list_fd, &list_status) != 0) {
        int saved_errno = errno;
        (void)close(list_fd);
        emit("event=module_list_result result=failed count=0 errno=%d force=0 item_12_qualified=false",
            saved_errno);
        return -1;
    }
    if (!S_ISREG(list_status.st_mode) || list_status.st_size <= 0 ||
            list_status.st_size > LIST_MAX_BYTES) {
        int saved_errno = EINVAL;
        (void)close(list_fd);
        emit("event=module_list_result result=failed count=0 errno=%d force=0 item_12_qualified=false",
            saved_errno);
        return -1;
    }
    list = fdopen(list_fd, "r");
    if (list == 0) {
        int saved_errno = errno;
        (void)close(list_fd);
        emit("event=module_list_result result=failed count=0 errno=%d force=0 item_12_qualified=false",
            saved_errno);
        return -1;
    }
    emit("event=module_list_begin list=%s root=%s expected_count=%u force=0 item_12_qualified=false",
        MODULE_LIST_PATH, MODULE_ROOT,
        (unsigned int)EXPOSE_NONCREDIT_MODULE_COUNT);

    while (fgets(line, sizeof(line), list) != 0) {
        char *first_tab;
        char *second_tab;
        char *newline;
        char *filename = line;
        char *module_name = 0;
        char *arguments = 0;
        char module_path[512];
        char sysfs_path[512];
        struct stat module_status;
        int module_fd;
        int load_result;
        int saved_errno = 0;

        index++;
        newline = strchr(line, '\n');
        if (newline == 0 || index > MODULE_MAX_ROWS) {
            saved_errno = EINVAL;
            goto row_failed;
        }
        *newline = '\0';
        /* Canonical row: filename<TAB>module_name<TAB>arguments. */
        first_tab = strchr(line, '\t');
        if (first_tab == 0) {
            saved_errno = EINVAL;
            goto row_failed;
        }
        *first_tab = '\0';
        module_name = first_tab + 1;
        second_tab = strchr(module_name, '\t');
        if (second_tab == 0 || strchr(second_tab + 1, '\t') != 0) {
            saved_errno = EINVAL;
            goto row_failed;
        }
        *second_tab = '\0';
        arguments = second_tab + 1;
        if (!atom_valid(filename, 1) || !atom_valid(module_name, 0)) {
            saved_errno = EINVAL;
            goto row_failed;
        }
        for (newline = arguments; *newline != '\0'; newline++) {
            unsigned char character = (unsigned char)*newline;
            if (character < 0x20 || character > 0x7e) {
                saved_errno = EINVAL;
                goto row_failed;
            }
        }
        if (snprintf(module_path, sizeof(module_path), "%s/%s", MODULE_ROOT,
                    filename) >= (int)sizeof(module_path) ||
                snprintf(sysfs_path, sizeof(sysfs_path), "/sys/module/%s",
                    module_name) >= (int)sizeof(sysfs_path)) {
            saved_errno = ENAMETOOLONG;
            goto row_failed;
        }
        if (access(sysfs_path, F_OK) == 0) {
            emit("event=module_result index=%u module=%s filename=%s result=present errno=0 force=0 item_12_qualified=false",
                index - 1, module_name, filename);
            continue;
        }
        module_fd = open(module_path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
        if (module_fd < 0) {
            saved_errno = errno;
            goto row_failed;
        }
        if (fstat(module_fd, &module_status) != 0) {
            saved_errno = errno;
        } else if (!S_ISREG(module_status.st_mode) ||
                module_status.st_size <= 0 ||
                (unsigned long long)module_status.st_size > MODULE_MAX_BYTES) {
            saved_errno = EINVAL;
        }
        if (saved_errno != 0) {
            (void)close(module_fd);
            goto row_failed;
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
            goto row_failed;
        }
        emit("event=module_result index=%u module=%s filename=%s result=%s errno=%d force=0 item_12_qualified=false",
            index - 1, module_name, filename,
            saved_errno == EEXIST ? "present" : "loaded", saved_errno);
        continue;

row_failed:
        emit("event=module_result index=%u module=%s filename=%s result=failed errno=%d force=0 item_12_qualified=false",
            index - 1,
            module_name != 0 ? module_name : "invalid",
            filename != 0 ? filename : "invalid", saved_errno);
        (void)fclose(list);
        return -1;
    }
    if (ferror(list) || index != (unsigned int)EXPOSE_NONCREDIT_MODULE_COUNT) {
        int saved_errno = ferror(list) && errno != 0 ? errno : EINVAL;
        (void)fclose(list);
        emit("event=module_list_result result=failed count=%u errno=%d force=0 item_12_qualified=false",
            index, saved_errno);
        return -1;
    }
    (void)fclose(list);
    emit("event=module_list_result result=ok count=%u errno=0 force=0 item_12_qualified=false",
        index);
    return 0;
}

static void fail_to_bootloader(const char *reason) {
    emit("event=terminal result=failed reason=%s action=bootloader", reason);
    sync();
    (void)syscall(SYS_reboot, LINUX_REBOOT_MAGIC1, LINUX_REBOOT_MAGIC2,
        LINUX_REBOOT_CMD_RESTART2, "bootloader");
    (void)syscall(SYS_reboot, LINUX_REBOOT_MAGIC1, LINUX_REBOOT_MAGIC2,
        LINUX_REBOOT_CMD_RESTART, 0);
    for (;;) {
        sleep(30);
    }
}

int main(void) {
    char *const argv[] = {(char *)RUNTIME_PATH, 0};
    char *const envp[] = {0};

    mount_runtime_filesystems();
    if (validate_and_announce_marker() != 0) {
        fail_to_bootloader("marker-invalid");
    }
    if (load_modules() != 0) {
        fail_to_bootloader("module-list-failed");
    }
    emit("event=handoff result=exec runtime=%s item_12_qualified=false", RUNTIME_PATH);
    execve(RUNTIME_PATH, argv, envp);
    emit("event=handoff result=failed runtime=%s errno=%d", RUNTIME_PATH, errno);
    fail_to_bootloader("runtime-exec-failed");
}
