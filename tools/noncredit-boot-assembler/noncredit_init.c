// Expose noncredit diagnostic PID-1 shim.
//
// This is intentionally not the LLP 0137 stock-KMI transaction. It validates
// and announces the positive noncredit marker, performs a hash-declared
// multi-pass module load with finit_module flags=0, then execs the ordinary
// no-handoff stage0 runtime. Any malformed input or hard module refusal
// returns to the bootloader without invoking that runtime.
//
// @ref LLP 0137#stock-kmi-kernel-module-contract — this diagnostic loader
// cannot make an item-12 qualification claim or substitute for its evidence.

#define _GNU_SOURCE

#include <errno.h>
#include <stddef.h>
#include <sys/types.h>
#include <sys/uio.h>
#include <unistd.h>

typedef ssize_t (*noncredit_read_fn)(int, void *, size_t);

static inline ssize_t noncredit_read_until_with(noncredit_read_fn read_fn,
        int fd, void *buffer, size_t length) {
    unsigned char *cursor = buffer;
    size_t total = 0;

    while (total < length) {
        ssize_t result = read_fn(fd, cursor + total, length - total);

        if (result > 0) {
            total += (size_t)result;
            continue;
        }
        if (result == 0) {
            break;
        }
        if (errno == EINTR) {
            continue;
        }
        return -1;
    }
    return (ssize_t)total;
}

static inline ssize_t noncredit_read_until(int fd, void *buffer,
        size_t length) {
    return noncredit_read_until_with(read, fd, buffer, length);
}

static inline int noncredit_write_all(int fd, const void *buffer,
        size_t length) {
    const unsigned char *cursor = buffer;
    size_t total = 0;

    while (total < length) {
        ssize_t result = write(fd, cursor + total, length - total);

        if (result > 0) {
            total += (size_t)result;
            continue;
        }
        if (result < 0 && errno == EINTR) {
            continue;
        }
        if (result == 0) {
            errno = EIO;
        }
        return -1;
    }
    return 0;
}

static inline int noncredit_writev_all(int fd, struct iovec *vectors,
        int vector_count) {
    int index = 0;

    while (index < vector_count) {
        ssize_t result = writev(fd, vectors + index, vector_count - index);
        size_t consumed;

        if (result < 0 && errno == EINTR) {
            continue;
        }
        if (result <= 0) {
            if (result == 0) {
                errno = EIO;
            }
            return -1;
        }
        consumed = (size_t)result;
        while (index < vector_count && consumed >= vectors[index].iov_len) {
            consumed -= vectors[index].iov_len;
            index++;
        }
        if (index < vector_count && consumed > 0) {
            vectors[index].iov_base =
                (unsigned char *)vectors[index].iov_base + consumed;
            vectors[index].iov_len -= consumed;
        }
    }
    return 0;
}

#ifndef EXPOSE_NONCREDIT_IO_TEST

#include <dirent.h>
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
#include <sys/sysmacros.h>
#include <termios.h>
#include <time.h>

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
#ifndef EXPOSE_NONCREDIT_MODULE_LOAD_PASSES
#define EXPOSE_NONCREDIT_MODULE_LOAD_PASSES 4
#endif
#if EXPOSE_NONCREDIT_MODULE_LOAD_PASSES < 1 || EXPOSE_NONCREDIT_MODULE_LOAD_PASSES > 4096
#error EXPOSE_NONCREDIT_MODULE_LOAD_PASSES must be in 1..4096
#endif

#define MARKER_PATH "/expose-noncredit-image.json"
#define MODULE_LIST_PATH "/expose-modules.load"
#define MODULE_ROOT "/lib/modules"
#define RUNTIME_PATH "/expose-init-runtime"
#define MARKER_MAX_BYTES 4096U
#define LIST_MAX_BYTES (1024U * 1024U)
#define MODULE_MAX_BYTES (128U * 1024U * 1024U)
#define MODULE_MAX_ROWS 4096U
#define ACM_GADGET_ROOT "/config/usb_gadget/expose"
#define ACM_READY_REPEATS 40
#define ACM_READY_INTERVAL_US 250000
#define ACM_TERMINAL_REPEATS 40
#define ACM_TERMINAL_INTERVAL_US 250000
#define ANDROID_LOGGER_MAGIC 'l'
#define ANDROID_LOG_ID_MAIN 0
#define ANDROID_LOG_INFO_PRIORITY 4
#define PMSG_TAG "EXPOSE-NONCREDIT"

static int kmsg_fd = -1;
static int pmsg_fd = -1;
static int acm_fd = -1;
static int acm_configured = 0;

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

/*
 * Android's pmsg device does not accept plain text as a logcat record. Match
 * the framing used by the working stage0 runtime so a refusal is recoverable
 * after reboot with stock `adb logcat -L`, without a successful handoff.
 */
static void write_pmsg_record(const char *message) {
    struct android_pmsg_log_header pmsg_header;
    struct android_log_header log_header;
    struct timespec now;
    char priority = ANDROID_LOG_INFO_PRIORITY;
    struct iovec vectors[5];
    size_t tag_length = sizeof(PMSG_TAG);
    size_t message_length = strlen(message) + 1;
    size_t payload_length = sizeof(priority) + tag_length + message_length;

    if (pmsg_fd < 0 || payload_length > 4000U) {
        return;
    }
    if (clock_gettime(CLOCK_REALTIME, &now) != 0) {
        now.tv_sec = 0;
        now.tv_nsec = 0;
    }

    pmsg_header.magic = ANDROID_LOGGER_MAGIC;
    pmsg_header.len = (uint16_t)(sizeof(pmsg_header) + sizeof(log_header) +
        payload_length);
    pmsg_header.uid = (uint16_t)getuid();
    pmsg_header.pid = (uint16_t)getpid();
    log_header.id = ANDROID_LOG_ID_MAIN;
    log_header.tid = (uint16_t)syscall(SYS_gettid);
    log_header.realtime.tv_sec = (uint32_t)now.tv_sec;
    log_header.realtime.tv_nsec = (uint32_t)now.tv_nsec;

    vectors[0].iov_base = &pmsg_header;
    vectors[0].iov_len = sizeof(pmsg_header);
    vectors[1].iov_base = &log_header;
    vectors[1].iov_len = sizeof(log_header);
    vectors[2].iov_base = &priority;
    vectors[2].iov_len = sizeof(priority);
    vectors[3].iov_base = (char *)PMSG_TAG;
    vectors[3].iov_len = tag_length;
    vectors[4].iov_base = (char *)message;
    vectors[4].iov_len = message_length;

    if (noncredit_writev_all(pmsg_fd, vectors, 5) == 0) {
        (void)fsync(pmsg_fd);
    }
}

static void emit(const char *format, ...) {
    char body[1536];
    char record[1664];
    va_list args;
    int body_length;
    int record_length;
    int saved_errno = errno;

    va_start(args, format);
    body_length = vsnprintf(body, sizeof(body), format, args);
    va_end(args);
    if (body_length < 0) {
        errno = saved_errno;
        return;
    }
    body[sizeof(body) - 1] = '\0';
    record_length = snprintf(record, sizeof(record),
        "EXPOSE_NONCREDIT %s\n", body);
    if (record_length < 0) {
        errno = saved_errno;
        return;
    }
    if ((size_t)record_length >= sizeof(record)) {
        record_length = (int)sizeof(record) - 1;
        record[record_length - 1] = '\n';
        record[record_length] = '\0';
    }
    if (kmsg_fd >= 0) {
        (void)noncredit_write_all(kmsg_fd, record, (size_t)record_length);
    }
    write_pmsg_record(body);
    if (acm_fd >= 0) {
        (void)noncredit_write_all(acm_fd, record, (size_t)record_length);
    }
    (void)noncredit_write_all(STDERR_FILENO, record,
        (size_t)record_length);
    errno = saved_errno;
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

static void ensure_pmsg0_node(void) {
    char device[64];
    unsigned int major_number;
    unsigned int minor_number;
    ssize_t length;
    int saved_errno = 0;
    int fd;

    if (access("/dev/pmsg0", F_OK) == 0) {
        return;
    }
    fd = open("/sys/class/pmsg/pmsg0/dev",
        O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) {
        emit("event=pmsg_node_result result=failed step=sysfs-open errno=%d",
            errno);
        return;
    }
    length = noncredit_read_until(fd, device, sizeof(device) - 1);
    if (length < 0) {
        saved_errno = errno;
    }
    (void)close(fd);
    if (length <= 0) {
        emit("event=pmsg_node_result result=failed step=sysfs-read errno=%d",
            length < 0 ? saved_errno : EIO);
        return;
    }
    device[length] = '\0';
    if (sscanf(device, "%u:%u", &major_number, &minor_number) != 2) {
        emit("event=pmsg_node_result result=failed step=sysfs-parse errno=%d",
            EINVAL);
        return;
    }
    if (mknod("/dev/pmsg0", S_IFCHR | 0222,
            makedev(major_number, minor_number)) != 0 && errno != EEXIST) {
        emit("event=pmsg_node_result result=failed step=mknod errno=%d", errno);
        return;
    }
    emit("event=pmsg_node_result result=ready major=%u minor=%u",
        major_number, minor_number);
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
    if (access("/dev/kmsg", F_OK) != 0) {
        (void)mknod("/dev/kmsg", S_IFCHR | 0600, makedev(1, 11));
    }
    kmsg_fd = open("/dev/kmsg", O_WRONLY | O_CLOEXEC | O_NOFOLLOW);
    ensure_pmsg0_node();
    pmsg_fd = open("/dev/pmsg0", O_WRONLY | O_CLOEXEC | O_NOFOLLOW);
    emit("event=runtime_filesystems result=ready pmsg=%d", pmsg_fd >= 0 ? 1 : 0);
}

static int write_config(const char *path, const char *content) {
    size_t length = strlen(content);
    int fd = open(path, O_WRONLY | O_CLOEXEC | O_NOFOLLOW);

    if (fd < 0) {
        emit("event=acm_setup result=failed step=write-open path=%s errno=%d",
            path, errno);
        return -1;
    }
    if (noncredit_write_all(fd, content, length) != 0) {
        int saved_errno = errno;
        (void)close(fd);
        errno = saved_errno;
        emit("event=acm_setup result=failed step=write path=%s errno=%d",
            path, saved_errno);
        return -1;
    }
    if (close(fd) != 0) {
        emit("event=acm_setup result=failed step=close path=%s errno=%d",
            path, errno);
        return -1;
    }
    return 0;
}

static int ensure_config_directory(const char *path) {
    if (mkdir(path, 0755) == 0 || errno == EEXIST) {
        return 0;
    }
    emit("event=acm_setup result=failed step=mkdir path=%s errno=%d",
        path, errno);
    return -1;
}

static int first_directory_entry(const char *path, char *entry,
        size_t entry_size) {
    struct dirent *candidate;
    DIR *directory = opendir(path);

    if (directory == 0) {
        emit("event=acm_setup result=failed step=dir-open path=%s errno=%d",
            path, errno);
        return -1;
    }
    while ((candidate = readdir(directory)) != 0) {
        size_t length;

        if (strcmp(candidate->d_name, ".") == 0 ||
                strcmp(candidate->d_name, "..") == 0) {
            continue;
        }
        length = strlen(candidate->d_name);
        if (length == 0 || length >= entry_size) {
            (void)closedir(directory);
            errno = ENAMETOOLONG;
            emit("event=acm_setup result=failed step=dir-entry path=%s errno=%d",
                path, errno);
            return -1;
        }
        memcpy(entry, candidate->d_name, length + 1);
        (void)closedir(directory);
        return 0;
    }
    (void)closedir(directory);
    errno = ENOENT;
    emit("event=acm_setup result=pending step=dir-empty path=%s errno=%d",
        path, errno);
    return -1;
}

static int ensure_ttygs0_node(void) {
    char device[64];
    unsigned int major_number;
    unsigned int minor_number;
    ssize_t length;
    int saved_errno = 0;
    int fd;

    if (access("/dev/ttyGS0", F_OK) == 0) {
        return 0;
    }
    fd = open("/sys/class/tty/ttyGS0/dev", O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) {
        emit("event=acm_setup result=pending step=tty-dev-open path=/sys/class/tty/ttyGS0/dev errno=%d",
            errno);
        return -1;
    }
    length = noncredit_read_until(fd, device, sizeof(device) - 1);
    if (length < 0) {
        saved_errno = errno;
    }
    (void)close(fd);
    if (length <= 0) {
        errno = length < 0 ? saved_errno : EIO;
        emit("event=acm_setup result=failed step=tty-dev-read path=/sys/class/tty/ttyGS0/dev errno=%d",
            errno);
        return -1;
    }
    device[length] = '\0';
    if (sscanf(device, "%u:%u", &major_number, &minor_number) != 2) {
        errno = EINVAL;
        emit("event=acm_setup result=failed step=tty-dev-parse path=/sys/class/tty/ttyGS0/dev errno=%d",
            errno);
        return -1;
    }
    if (mknod("/dev/ttyGS0", S_IFCHR | 0600,
            makedev(major_number, minor_number)) != 0 && errno != EEXIST) {
        emit("event=acm_setup result=failed step=tty-mknod path=/dev/ttyGS0 errno=%d",
            errno);
        return -1;
    }
    return 0;
}

/*
 * @ref LLP 0120#d3-display-up-per-lane — after validation and the recovered
 * module sequence, the shim must wait for a UDC and bind the same host-visible
 * ACM class as the attended D3 path before handing ownership to the runtime.
 */
static int prepare_acm_evidence(void) {
    static const char function_path[] =
        ACM_GADGET_ROOT "/functions/acm.usb0";
    static const char function_link[] =
        ACM_GADGET_ROOT "/configs/c.1/acm.usb0";
    char udc_name[128];
    struct termios options;
    int fd;

    if (acm_fd >= 0) {
        return 0;
    }
    if (ensure_config_directory("/config") != 0) {
        return -1;
    }
    if (mount("configfs", "/config", "configfs",
            MS_NOSUID | MS_NODEV | MS_NOEXEC, "") != 0 && errno != EBUSY) {
        emit("event=acm_setup result=failed step=configfs-mount path=/config errno=%d",
            errno);
        return -1;
    }
    if (first_directory_entry("/sys/class/udc", udc_name,
            sizeof(udc_name)) != 0) {
        return -1;
    }
    if (!acm_configured) {
        if (ensure_config_directory("/config/usb_gadget") != 0 ||
                ensure_config_directory(ACM_GADGET_ROOT) != 0 ||
                write_config(ACM_GADGET_ROOT "/idVendor", "0x1d6b\n") != 0 ||
                write_config(ACM_GADGET_ROOT "/idProduct", "0x0104\n") != 0 ||
                write_config(ACM_GADGET_ROOT "/bcdDevice", "0x0001\n") != 0 ||
                write_config(ACM_GADGET_ROOT "/bcdUSB", "0x0200\n") != 0 ||
                ensure_config_directory(ACM_GADGET_ROOT "/strings") != 0 ||
                ensure_config_directory(ACM_GADGET_ROOT "/strings/0x409") != 0 ||
                write_config(ACM_GADGET_ROOT "/strings/0x409/serialnumber",
                    "expose-stage0-clear\n") != 0 ||
                write_config(ACM_GADGET_ROOT "/strings/0x409/manufacturer",
                    "Expose OS\n") != 0 ||
                write_config(ACM_GADGET_ROOT "/strings/0x409/product",
                    "Expose Stage0 Console\n") != 0 ||
                ensure_config_directory(ACM_GADGET_ROOT "/configs") != 0 ||
                ensure_config_directory(ACM_GADGET_ROOT "/configs/c.1") != 0 ||
                ensure_config_directory(ACM_GADGET_ROOT
                    "/configs/c.1/strings") != 0 ||
                ensure_config_directory(ACM_GADGET_ROOT
                    "/configs/c.1/strings/0x409") != 0 ||
                write_config(ACM_GADGET_ROOT
                    "/configs/c.1/strings/0x409/configuration",
                    "Expose CDC ACM\n") != 0 ||
                ensure_config_directory(ACM_GADGET_ROOT "/functions") != 0 ||
                ensure_config_directory(function_path) != 0) {
            return -1;
        }
        if (symlink(function_path, function_link) != 0 && errno != EEXIST) {
            emit("event=acm_setup result=failed step=symlink path=%s target=%s errno=%d",
                function_link, function_path, errno);
            return -1;
        }
        acm_configured = 1;
    }
    if (write_config(ACM_GADGET_ROOT "/UDC", udc_name) != 0 &&
            errno != EBUSY) {
        return -1;
    }
    if (ensure_ttygs0_node() != 0) {
        return -1;
    }
    fd = open("/dev/ttyGS0",
        O_RDWR | O_NONBLOCK | O_NOCTTY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) {
        emit("event=acm_setup result=pending step=tty-open path=/dev/ttyGS0 errno=%d",
            errno);
        return -1;
    }
    if (tcgetattr(fd, &options) == 0) {
        cfmakeraw(&options);
        options.c_cc[VMIN] = 0;
        options.c_cc[VTIME] = 0;
        (void)tcsetattr(fd, TCSANOW, &options);
    }
    acm_fd = fd;
    return 0;
}

static int wait_for_acm_evidence(void) {
    int attempt;
    int saved_errno = ENOENT;

    for (attempt = 0; attempt < ACM_READY_REPEATS; attempt++) {
        if (prepare_acm_evidence() == 0) {
            return 0;
        }
        saved_errno = errno;
        if (attempt == 0 || (attempt + 1) % 4 == 0) {
            emit("event=evidence_channel channel=cdc-acm result=pending "
                 "errno=%d attempt=%d runtime_handoff_required=0",
                 saved_errno, attempt + 1);
        }
        usleep(ACM_READY_INTERVAL_US);
    }
    errno = saved_errno;
    return -1;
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
    int saved_errno = 0;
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
    length = noncredit_read_until(fd, marker, (size_t)before.st_size);
    if (length < 0) {
        saved_errno = errno;
    } else if (length != before.st_size) {
        saved_errno = EIO;
    } else if (fstat(fd, &after) != 0) {
        saved_errno = errno;
    } else if (before.st_dev != after.st_dev ||
            before.st_ino != after.st_ino || before.st_size != after.st_size ||
            before.st_mtime != after.st_mtime ||
            memchr(marker, '\0', (size_t)length) != 0) {
        saved_errno = EIO;
    }
    if (saved_errno != 0) {
        (void)close(fd);
        emit("event=marker_result result=failed errno=%d", saved_errno);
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
    unsigned char *resolved;
    unsigned int resolved_count = 0;
    unsigned int pass_limit = EXPOSE_NONCREDIT_MODULE_LOAD_PASSES;
    unsigned int pass;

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
    emit("event=module_list_begin list=%s root=%s expected_count=%u force=0 "
         "item_12_qualified=false",
         MODULE_LIST_PATH, MODULE_ROOT, (unsigned int)EXPOSE_NONCREDIT_MODULE_COUNT);
    resolved = calloc((size_t)EXPOSE_NONCREDIT_MODULE_COUNT, 1);
    if (resolved == 0) {
        (void)fclose(list);
        emit("event=module_list_result result=failed count=0 errno=%d "
             "reason=allocation-failed force=0 item_12_qualified=false",
             ENOMEM);
        return -1;
    }

    for (pass = 1; resolved_count < (unsigned int)EXPOSE_NONCREDIT_MODULE_COUNT; pass++) {
        unsigned int index = 0;
        unsigned int pass_progress = 0;
        unsigned int pass_deferred = 0;

        if (pass > pass_limit) {
            pass_limit++;
            emit("event=module_pass_extend pass=%u proven_passes=%u "
                 "reason=prior-pass-progress force=0 item_12_qualified=false",
                 pass, (unsigned int)EXPOSE_NONCREDIT_MODULE_LOAD_PASSES);
        }
        if (fseek(list, 0, SEEK_SET) != 0) {
            int saved_errno = errno;
            free(resolved);
            (void)fclose(list);
            emit("event=module_list_result result=failed count=%u errno=%d "
                 "reason=rewind-failed force=0 item_12_qualified=false",
                 resolved_count, saved_errno);
            return -1;
        }
        clearerr(list);
        emit("event=module_pass_begin pass=%u pending=%u force=0 "
             "item_12_qualified=false",
             pass, (unsigned int)EXPOSE_NONCREDIT_MODULE_COUNT - resolved_count);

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
            const char *failure_class = "input-invalid";

            index++;
            newline = strchr(line, '\n');
            if (newline == 0 || index > MODULE_MAX_ROWS ||
                index > (unsigned int)EXPOSE_NONCREDIT_MODULE_COUNT) {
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
            if (snprintf(module_path, sizeof(module_path), "%s/%s", MODULE_ROOT, filename) >=
                        (int)sizeof(module_path) ||
                snprintf(sysfs_path, sizeof(sysfs_path), "/sys/module/%s", module_name) >=
                        (int)sizeof(sysfs_path)) {
                saved_errno = ENAMETOOLONG;
                goto row_failed;
            }
            if (resolved[index - 1]) {
                continue;
            }
            if (access(sysfs_path, F_OK) == 0) {
                resolved[index - 1] = 1;
                resolved_count++;
                pass_progress++;
                emit("event=module_result pass=%u index=%u module=%s filename=%s "
                     "result=present errno=0 retryable=0 force=0 "
                     "item_12_qualified=false",
                     pass, index - 1, module_name, filename);
                continue;
            }
            module_fd = open(module_path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
            if (module_fd < 0) {
                saved_errno = errno;
                failure_class = "module-input";
                goto row_failed;
            }
            if (fstat(module_fd, &module_status) != 0) {
                saved_errno = errno;
            } else if (!S_ISREG(module_status.st_mode) || module_status.st_size <= 0 ||
                       (unsigned long long)module_status.st_size > MODULE_MAX_BYTES) {
                saved_errno = EINVAL;
            }
            if (saved_errno != 0) {
                (void)close(module_fd);
                failure_class = "module-input";
                goto row_failed;
            }
            /* Force-loading and ignore-vermagic/modversions flags stay prohibited.
             */
            load_result = (int)syscall(SYS_finit_module, module_fd, arguments, 0);
            if (load_result != 0) {
                saved_errno = errno;
            }
            (void)close(module_fd);
            if (load_result != 0 && saved_errno == EEXIST) {
                load_result = 0;
            }
            if (load_result != 0) {
                if (saved_errno == ENOENT) {
                    pass_deferred++;
                    emit("event=module_result pass=%u index=%u module=%s filename=%s "
                         "result=deferred failure_class=missing-supplier errno=%d "
                         "retryable=1 force=0 item_12_qualified=false",
                         pass, index - 1, module_name, filename, saved_errno);
                    continue;
                }
                if (saved_errno == ENOEXEC || saved_errno == ELIBBAD || saved_errno == ENOKEY ||
                    saved_errno == EKEYREJECTED || saved_errno == EBADMSG) {
                    failure_class = "identity-refusal";
                } else if (saved_errno == EINVAL) {
                    /*
                     * The syscall does not distinguish a symbol-version mismatch
                     * from every invalid module-parameter/format case at this
                     * boundary. Conservatively make the whole class hard.
                     */
                    failure_class = "identity-or-parameter-refusal";
                } else {
                    failure_class = "kernel-refusal";
                }
                goto row_failed;
            }
            resolved[index - 1] = 1;
            resolved_count++;
            pass_progress++;
            emit("event=module_result pass=%u index=%u module=%s filename=%s "
                 "result=%s errno=%d retryable=0 force=0 item_12_qualified=false",
                 pass, index - 1, module_name, filename,
                 saved_errno == EEXIST ? "present" : "loaded", saved_errno);
            continue;

        row_failed:
            emit("event=module_result pass=%u index=%u module=%s filename=%s "
                 "result=failed failure_class=%s errno=%d retryable=0 force=0 "
                 "item_12_qualified=false",
                 pass, index - 1, module_name != 0 ? module_name : "invalid",
                 filename != 0 ? filename : "invalid", failure_class, saved_errno);
            free(resolved);
            (void)fclose(list);
            return -1;
        }
        if (ferror(list) || index != (unsigned int)EXPOSE_NONCREDIT_MODULE_COUNT) {
            int saved_errno = ferror(list) && errno != 0 ? errno : EINVAL;
            free(resolved);
            (void)fclose(list);
            emit("event=module_list_result result=failed count=%u errno=%d "
                 "reason=list-drift force=0 item_12_qualified=false",
                 index, saved_errno);
            return -1;
        }
        emit("event=module_pass_done pass=%u progress=%u deferred=%u resolved=%u "
             "pending=%u force=0 item_12_qualified=false",
             pass, pass_progress, pass_deferred, resolved_count,
             (unsigned int)EXPOSE_NONCREDIT_MODULE_COUNT - resolved_count);
        if (resolved_count == (unsigned int)EXPOSE_NONCREDIT_MODULE_COUNT) {
            break;
        }
        if (pass_progress == 0) {
            free(resolved);
            (void)fclose(list);
            emit("event=module_list_result result=failed count=%u errno=%d "
                 "reason=no-progress pass=%u deferred=%u force=0 "
                 "item_12_qualified=false",
                 resolved_count, ENOENT, pass, pass_deferred);
            return -1;
        }
    }
    free(resolved);
    (void)fclose(list);
    emit("event=module_list_result result=ok count=%u passes=%u errno=0 force=0 item_12_qualified=false",
        resolved_count, pass);
    return 0;
}

/*
 * @ref LLP 0137#stock-kmi-kernel-module-contract — refusal evidence must be
 * retained before recovery and cannot depend on the rejected module closure.
 */
static void fail_to_bootloader(const char *reason) {
    int attempt;

    /* Persist the refusal before trying the module-dependent USB channel. */
    emit("event=terminal result=failed reason=%s action=bootloader "
         "evidence=android-pmsg,kmsg channel=pre-handoff",
         reason);
    /* Repeat long enough for a host watcher to enumerate and open ttyACM*. */
    for (attempt = 0; attempt < ACM_TERMINAL_REPEATS; attempt++) {
        (void)prepare_acm_evidence();
        emit("event=terminal result=failed reason=%s action=bootloader evidence=cdc-acm attempt=%d",
            reason, attempt + 1);
        usleep(ACM_TERMINAL_INTERVAL_US);
    }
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
    if (wait_for_acm_evidence() != 0) {
        emit("event=evidence_channel channel=cdc-acm result=degraded errno=%d "
             "runtime_handoff=proceeding fallback=android-pmsg,kmsg",
             errno);
    } else {
        emit("event=evidence_channel channel=cdc-acm result=ready "
             "runtime_handoff_required=0");
    }
    emit("event=handoff result=exec runtime=%s item_12_qualified=false", RUNTIME_PATH);
    execve(RUNTIME_PATH, argv, envp);
    emit("event=handoff result=failed runtime=%s errno=%d", RUNTIME_PATH, errno);
    fail_to_bootloader("runtime-exec-failed");
}

#endif
