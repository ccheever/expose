// Expose OS - bounded initramfs payload runner for Nothing Phone stage0 probes
// @ref LLP 0114#m8-deterministic-initramfs-userspace-payload - scripted payload runs from tmpfs before stock handoff

#define _GNU_SOURCE

#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/sysmacros.h>
#include <sys/types.h>
#include <sys/uio.h>
#include <time.h>
#include <unistd.h>

#ifndef EXPOSE_TOOL_TAG
#define EXPOSE_TOOL_TAG "builtin-native-initramfs-tool"
#endif

#ifndef EXPOSE_ENABLE_PMSG_EVIDENCE
#define EXPOSE_ENABLE_PMSG_EVIDENCE 0
#endif

#define MAX_IO_BYTES 512
#define MAX_DIR_ENTRIES 512

static int kmsg_fd = -1;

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

    ensure_kmsg();
    if (kmsg_fd < 0) {
        return;
    }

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
    ignored = write(kmsg_fd, buffer, strlen(buffer));
    (void)ignored;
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

static int write_file(const char *path, const void *data, size_t length) {
    int fd;
    int result;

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

    if (write_file(out_path, buffer, (size_t)read_len) != 0) {
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, errno);
        return -1;
    }

    memcpy(text, buffer, (size_t)read_len);
    sanitize_text(text, read_len);
    kmsgf("event=payload_read_file line=%d label=%s path=%s bytes=%zd out=%s data=%s",
        line_number, label, path, read_len, out_path, text);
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
    if (write_file(out_path, hex, strlen(hex)) != 0) {
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, errno);
        return -1;
    }

    bytes_to_hex(buffer, read_len < 16 ? (size_t)read_len : 16, first16, sizeof(first16));
    kmsgf("event=payload_read_block line=%d label=%s path=%s offset=%lld bytes=%zd out=%s first16=%s",
        line_number, label, path, (long long)offset, read_len, out_path, first16);
    return 0;
}

static int cmd_list_dir(int line_number, char **argv) {
    const char *label = argv[0];
    const char *path = argv[1];
    const char *out_path = argv[3];
    DIR *dir;
    struct dirent *entry;
    char output[8192];
    char *names[MAX_DIR_ENTRIES];
    size_t output_len = 0;
    size_t max_entries;
    size_t observed = 0;
    size_t count = 0;
    size_t i;

    if (parse_size(argv[2], &max_entries, 128) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=list-dir arg=max_entries value=%s",
            line_number, argv[2]);
        return -1;
    }

    dir = opendir(path);
    if (dir == 0) {
        kmsgf("event=payload_list_dir_failed line=%d label=%s path=%s errno=%d",
            line_number, label, path, errno);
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
            kmsgf("event=payload_list_dir_failed line=%d label=%s path=%s errno=%d",
                line_number, label, path, errno);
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
        if (count < 8) {
            kmsgf("event=payload_list_dir_entry line=%d label=%s path=%s name=%s",
                line_number, label, path, names[i]);
        }
        count++;
    }

    if (write_file(out_path, output, output_len) != 0) {
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, errno);
        for (i = 0; i < observed; i++) {
            free(names[i]);
        }
        return -1;
    }

    kmsgf("event=payload_list_dir line=%d label=%s path=%s entries=%zu observed=%zu out=%s",
        line_number, label, path, count, observed, out_path);
    for (i = 0; i < observed; i++) {
        free(names[i]);
    }
    return 0;
}

static int cmd_stat(int line_number, char **argv) {
    const char *label = argv[0];
    const char *path = argv[1];
    struct stat st;

    if (stat(path, &st) != 0) {
        kmsgf("event=payload_stat_failed line=%d label=%s path=%s errno=%d",
            line_number, label, path, errno);
        return -1;
    }

    kmsgf("event=payload_stat line=%d label=%s path=%s mode=%o is_block=%d major=%u minor=%u size=%lld",
        line_number, label, path, st.st_mode & 07777, S_ISBLK(st.st_mode) ? 1 : 0,
        (unsigned int)major(st.st_rdev), (unsigned int)minor(st.st_rdev),
        (long long)st.st_size);
    return 0;
}

static int run_command(int line_number, char *line) {
    char *command;
    char *argv[6];
    char *saveptr = 0;
    int argc = 0;

    command = strtok_r(line, " \t", &saveptr);
    if (command == 0) {
        return 0;
    }

    if (strcmp(command, "log") == 0) {
        return cmd_log(line_number, saveptr != 0 ? saveptr : (char *)"");
    }

    while (argc < (int)(sizeof(argv) / sizeof(argv[0])) &&
            (argv[argc] = strtok_r(0, " \t", &saveptr)) != 0) {
        argc++;
    }

    if (strcmp(command, "read-file") == 0 && argc == 4) {
        return cmd_read_file(line_number, argv);
    }
    if (strcmp(command, "read-block") == 0 && argc == 5) {
        return cmd_read_block(line_number, argv);
    }
    if (strcmp(command, "list-dir") == 0 && argc == 4) {
        return cmd_list_dir(line_number, argv);
    }
    if (strcmp(command, "stat") == 0 && argc == 2) {
        return cmd_stat(line_number, argv);
    }

    kmsgf("event=payload_unknown_command line=%d command=%s argc=%d", line_number, command, argc);
    return -1;
}

int main(int argc, char **argv) {
    const char *script_path = argc > 1 ? argv[1] : "/expose-rc";
    FILE *script;
    char line[1024];
    int line_number = 0;
    int failures = 0;

    kmsgf("event=payload_enter script=%s argc=%d", script_path, argc);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_enter argc=%d", argc);
#endif

    script = fopen(script_path, "r");
    if (script == 0) {
        kmsgf("event=payload_open_failed script=%s errno=%d", script_path, errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_open_failed errno=%d", errno);
#endif
        return 1;
    }

    while (fgets(line, sizeof(line), script) != 0) {
        line_number++;
        trim_line(line);
        if (line[0] == '\0' || line[0] == '#') {
            continue;
        }
        if (run_command(line_number, line) != 0) {
            failures++;
        }
    }

    if (ferror(script)) {
        kmsgf("event=payload_read_script_failed script=%s errno=%d", script_path, errno);
        failures++;
    }
    (void)fclose(script);

    kmsgf("event=payload_done script=%s lines=%d failures=%d", script_path, line_number, failures);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_done lines=%d failures=%d", line_number, failures);
#endif
    return failures == 0 ? 0 : 1;
}
