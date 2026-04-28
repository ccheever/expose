// Expose OS - built-in initramfs native PID 1 probe for Nothing Phone (4a) Pro
// @ref LLP 0114#m7-built-in-initramfs-probe - native PID 1 runs from a source-kernel built-in initramfs and hands off to stock init_boot /init
// @ref LLP 0114#m9-self-contained-temporary-os-session - no-handoff payload exits by bounded self-reboot

#define _GNU_SOURCE

#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/sysmacros.h>
#include <sys/types.h>
#include <sys/utsname.h>
#include <sys/wait.h>
#include <unistd.h>

#ifndef EXPOSE_INIT_TAG
#define EXPOSE_INIT_TAG "builtin-native-initramfs-001"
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

#ifndef EXPOSE_ENABLE_STAGE0_DURABLE_EVIDENCE
#define EXPOSE_ENABLE_STAGE0_DURABLE_EVIDENCE 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_EXPLICIT_DEV
#define EXPOSE_ENABLE_STAGE0_EXPLICIT_DEV 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_LOAD_VENDOR_MODULES
#define EXPOSE_ENABLE_STAGE0_LOAD_VENDOR_MODULES 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_INSPECT_BY_NAME
#define EXPOSE_ENABLE_STAGE0_INSPECT_BY_NAME 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_STORAGE_PROBE
#define EXPOSE_ENABLE_STAGE0_STORAGE_PROBE 0
#endif

#ifndef EXPOSE_ENABLE_STAGE0_CONTROL_PLANE
#define EXPOSE_ENABLE_STAGE0_CONTROL_PLANE 0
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

#ifndef EXPOSE_MODULE_LOAD_PASSES
#define EXPOSE_MODULE_LOAD_PASSES 4
#endif

#ifndef EXPOSE_STAGE0_DWELL_SECONDS
#define EXPOSE_STAGE0_DWELL_SECONDS 20
#endif

#ifndef EXPOSE_STAGE0_CONTROL_SECONDS
#define EXPOSE_STAGE0_CONTROL_SECONDS 8
#endif

#if EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF && !EXPOSE_ENABLE_STAGE0_PAYLOAD
#error EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF requires EXPOSE_ENABLE_STAGE0_PAYLOAD
#endif

// @ref LLP 0114#m9-self-contained-temporary-os-session - no-handoff runs need post-reboot evidence
#if EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF && !EXPOSE_ENABLE_STAGE0_DURABLE_EVIDENCE
#error EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF requires EXPOSE_ENABLE_STAGE0_DURABLE_EVIDENCE
#endif

#if EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF_PANIC_EXIT && !EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF
#error EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF_PANIC_EXIT requires EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF
#endif

#if (EXPOSE_ENABLE_STAGE0_DWELL + EXPOSE_ENABLE_STAGE0_DWELL_HANDOFF + EXPOSE_ENABLE_STAGE0_POLL_HANDOFF + EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF) > 1
#error stage0 execution modes are mutually exclusive
#endif

#define ARRAY_LEN(array) (sizeof(array) / sizeof((array)[0]))

extern char **environ;

static int kmsg_fd = -1;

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

#if EXPOSE_ENABLE_STAGE0_DWELL || EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF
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

struct explicit_block_scan {
    int nodes;
    int by_name;
    int failures;
};

static struct explicit_block_scan create_block_nodes_from_sysfs(int log_detail_limit) {
    DIR *dir;
    struct dirent *entry;
    struct explicit_block_scan scan;

    scan.nodes = 0;
    scan.by_name = 0;
    scan.failures = 0;

    (void)mkdir("/dev/block", 0755);
    (void)mkdir("/dev/block/by-name", 0755);

    dir = opendir("/sys/class/block");
    if (dir == 0) {
        kmsgf("event=explicit_dev_block_scan_failed path=/sys/class/block errno=%d", errno);
        scan.failures++;
        return scan;
    }

    while ((entry = readdir(dir)) != 0) {
        char dev_path[192];
        char node_path[192];
        char uevent_path[192];
        char dev_text[64];
        char partname[96];
        char symlink_path[192];
        char symlink_target[128];
        unsigned int major;
        unsigned int minor;
        int log_detail = scan.nodes < log_detail_limit;

        if (strcmp(entry->d_name, ".") == 0 || strcmp(entry->d_name, "..") == 0) {
            continue;
        }

        if (snprintf(dev_path, sizeof(dev_path), "/sys/class/block/%s/dev", entry->d_name) >= (int)sizeof(dev_path) ||
                snprintf(node_path, sizeof(node_path), "/dev/block/%s", entry->d_name) >= (int)sizeof(node_path)) {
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
        } else {
            scan.failures++;
            continue;
        }

        if (snprintf(uevent_path, sizeof(uevent_path), "/sys/class/block/%s/uevent", entry->d_name) >=
                (int)sizeof(uevent_path)) {
            continue;
        }
        if (read_block_partname(uevent_path, partname, sizeof(partname)) != 0) {
            continue;
        }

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
    kmsgf("event=explicit_dev_block_scan_done nodes=%d by_name=%d failures=%d",
        scan.nodes, scan.by_name, scan.failures);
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

#if EXPOSE_ENABLE_STAGE0_LOAD_VENDOR_MODULES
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

    return 1;
}

static int load_one_stage0_module(const char *entry, int index, int *already_loaded) {
    char path[256];
    int fd;
    int rc;
    int saved_errno;

    *already_loaded = 0;
    if (!module_entry_is_safe(entry)) {
        kmsgf("event=stage0_module_skip index=%d entry=%s reason=unsafe", index, entry);
        return -1;
    }

    if (snprintf(path, sizeof(path), "%s/%s", EXPOSE_MODULE_BASE_DIR, entry) >= (int)sizeof(path)) {
        kmsgf("event=stage0_module_skip index=%d entry=%s reason=path_too_long", index, entry);
        return -1;
    }

    fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        kmsgf("event=stage0_module_open_failed index=%d path=%s errno=%d", index, path, errno);
        return -1;
    }

    rc = (int)syscall(SYS_finit_module, fd, "", 0);
    saved_errno = errno;
    (void)close(fd);

    if (rc == 0) {
        kmsgf("event=stage0_module_loaded index=%d path=%s result=ok", index, path);
        return 0;
    }

    if (saved_errno == EEXIST) {
        *already_loaded = 1;
        kmsgf("event=stage0_module_loaded index=%d path=%s result=exists", index, path);
        return 0;
    }

    kmsgf("event=stage0_module_load_failed index=%d path=%s errno=%d", index, path, saved_errno);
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

static void parse_boot_like_partition(const char *label, const char *path) {
    unsigned char header[4096];
    char magic_hex[17];
    ssize_t read_len = 0;

    log_block_link_state(label, path);

    if (read_block_at(path, 0, header, sizeof(header), &read_len) != 0) {
        kmsgf("event=stage0_storage_read_failed label=%s path=%s offset=0 errno=%d",
            label, path, errno);
        return;
    }

    bytes_to_hex(header, read_len < 8 ? read_len : 8, magic_hex, sizeof(magic_hex));
    if (read_len >= 44 && memcmp(header, "ANDROID!", 8) == 0) {
        kmsgf("event=stage0_storage_boot_header label=%s path=%s magic=ANDROID kernel_size=%u ramdisk_size=%u os_version=0x%x header_size=%u header_version=%u bytes=%zd",
            label, path, read_le32(header + 8), read_le32(header + 12),
            read_le32(header + 16), read_le32(header + 20), read_le32(header + 40), read_len);
        return;
    }

    if (read_len >= 32 && memcmp(header, "VNDRBOOT", 8) == 0) {
        kmsgf("event=stage0_storage_vendor_boot_header label=%s path=%s magic=VNDRBOOT header_version=%u page_size=%u vendor_ramdisk_size=%u bytes=%zd",
            label, path, read_le32(header + 8), read_le32(header + 12),
            read_le32(header + 24), read_len);
        return;
    }

    kmsgf("event=stage0_storage_unknown_header label=%s path=%s bytes=%zd magic_hex=%s",
        label, path, read_len, magic_hex);
}

static void parse_super_partition(const char *path) {
    unsigned char buffer[64];
    char hex[33];
    ssize_t read_len = 0;

    log_block_link_state("super", path);
    if (read_block_at(path, 4096, buffer, sizeof(buffer), &read_len) != 0) {
        kmsgf("event=stage0_storage_super_read_failed path=%s offset=4096 errno=%d", path, errno);
        return;
    }

    bytes_to_hex(buffer, read_len < 16 ? read_len : 16, hex, sizeof(hex));
    kmsgf("event=stage0_storage_super_probe path=%s offset=4096 bytes=%zd magic_le=0x%x first16=%s",
        path, read_len, read_len >= 4 ? read_le32(buffer) : 0, hex);
}

static int mount_stage0_metadata_ro(const char *target, int sample_limit);

static void try_mount_stage0_metadata(void) {
    const char *target = "/expose-metadata";
    int mounted;

    mounted = mount_stage0_metadata_ro(target, 16);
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

static void try_mount_stage0_dsp(void) {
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
        return;
    }
    ext4_errno = errno;

    kmsgf("event=stage0_storage_mount_failed label=dsp source=%s target=%s ext4_errno=%d",
        source, target, ext4_errno);
    (void)rmdir(target);
}

static void run_stage0_storage_probe(void) {
    char slot[8];
    char path[128];

    get_stage0_slot_suffix(slot, sizeof(slot));
    kmsgf("event=stage0_storage_probe_begin slot=%s", slot);

    if (snprintf(path, sizeof(path), "/dev/block/by-name/boot%s", slot) < (int)sizeof(path)) {
        parse_boot_like_partition("boot_slot", path);
    }
    if (snprintf(path, sizeof(path), "/dev/block/by-name/init_boot%s", slot) < (int)sizeof(path)) {
        parse_boot_like_partition("init_boot_slot", path);
    }
    if (snprintf(path, sizeof(path), "/dev/block/by-name/vendor_boot%s", slot) < (int)sizeof(path)) {
        parse_boot_like_partition("vendor_boot_slot", path);
    }

    parse_super_partition("/dev/block/by-name/super");
    try_mount_stage0_metadata();
    try_mount_stage0_dsp();

    kmsgf("event=stage0_storage_probe_done slot=%s", slot);
}

#if EXPOSE_ENABLE_STAGE0_CONTROL_PLANE
#if EXPOSE_ENABLE_STAGE0_PAYLOAD
static void run_stage0_payload(int metadata_mounted) {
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

    pid = fork();
    if (pid < 0) {
        kmsgf("event=stage0_payload_fork_failed errno=%d", errno);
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
    } else if (exited && WIFSIGNALED(status)) {
        kmsgf("event=stage0_payload_signal pid=%d timed_out=%d signal=%d elapsed_seconds=%d",
            (int)pid, timed_out, WTERMSIG(status), elapsed);
    } else {
        kmsgf("event=stage0_payload_exit_unknown pid=%d timed_out=%d elapsed_seconds=%d",
            (int)pid, timed_out, elapsed);
    }
}
#endif

static void run_stage0_control_plane(void) {
    const char *metadata_target = "/expose-control-metadata";
    int metadata_mounted;
#if !EXPOSE_ENABLE_STAGE0_PAYLOAD
    int tick;
#endif

    (void)mkdir("/tmp/expose-control", 0755);
    metadata_mounted = mount_stage0_metadata_ro(metadata_target, 8);

    kmsgf("event=stage0_control_begin seconds=%d metadata_mounted=%d tmp=/tmp/expose-control",
        EXPOSE_STAGE0_CONTROL_SECONDS, metadata_mounted);

#if EXPOSE_ENABLE_STAGE0_PAYLOAD
    {
        int by_name_count;
        int metadata_count = -1;
        int tmp_count;

        run_stage0_payload(metadata_mounted);
        log_file_prefix("stage0_control_uptime", "/proc/uptime", 64);
        by_name_count = count_dir_entries("stage0_control_by_name", "/dev/block/by-name", 8);
        if (metadata_mounted) {
            metadata_count = count_dir_entries("stage0_control_metadata", metadata_target, 8);
        }
        tmp_count = count_dir_entries("stage0_control_tmp", "/tmp/expose-control", 16);
        kmsgf("event=stage0_control_payload_snapshot by_name=%d metadata_entries=%d tmp_entries=%d",
            by_name_count, metadata_count, tmp_count);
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

#if EXPOSE_ENABLE_STAGE0_DWELL || EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF_PANIC_EXIT
static void trigger_stage0_exit(const char *mode) {
    kmsgf("event=stage0_exit mode=%s action=sysrq_crash", mode);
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

    kmsgf("event=stage0_exit mode=%s action=reboot_auto after_cleanup=1", mode);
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

    kmsgf("event=stage0_enter mode=%s poll_seconds=%d", mode, EXPOSE_STAGE0_DWELL_SECONDS);

    mounts = mount_stage0_filesystems();
#if EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF && EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF_PANIC_EXIT
    (void)mounts;
#endif
#if EXPOSE_ENABLE_STAGE0_LOAD_VENDOR_MODULES
    load_stage0_vendor_modules();
#endif
    run_stage0_inventory();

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

#if EXPOSE_ENABLE_STAGE0_EXPLICIT_DEV
        kmsgf("event=stage0_poll tick=%d sys_block=%d dev_block=%d by_name=%d udc=%d power=%d synthesized=%d synthesized_by_name=%d synth_failures=%d",
            tick, sys_block_count, dev_block_count, by_name_count, udc_count, power_count,
            scan.nodes, scan.by_name, scan.failures);
#else
        kmsgf("event=stage0_poll tick=%d sys_block=%d dev_block=%d by_name=%d udc=%d power=%d",
            tick, sys_block_count, dev_block_count, by_name_count, udc_count, power_count);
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
        }
#endif

#if EXPOSE_ENABLE_STAGE0_CONTROL_PLANE
        if (!ran_control_plane && by_name_count > 0) {
            run_stage0_control_plane();
            ran_control_plane = 1;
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

#if EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF && EXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF_PANIC_EXIT
    kmsgf("event=stage0_no_handoff_exit_begin mode=%s exit_action=sysrq_crash before_cleanup=1", mode);
    trigger_stage0_exit(mode);
#else
    kmsgf("event=stage0_cleanup_begin mode=%s", mode);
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

    stock_argv[out_argc++] = (char *)"/init";
    for (i = 1; i < argc && out_argc < (int)ARRAY_LEN(stock_argv) - 1; i++) {
        stock_argv[out_argc++] = argv[i];
    }
    stock_argv[out_argc] = 0;

    kmsgf("event=handoff target=/init argv_count=%d", out_argc);
    execve("/init", stock_argv, environ);

    kmsgf("event=exec_failed target=/init errno=%d", errno);
    for (;;) {
        sleep(30);
    }
}
