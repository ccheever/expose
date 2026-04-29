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
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/sysmacros.h>
#include <sys/types.h>
#include <sys/uio.h>
#include <time.h>
#include <unistd.h>
#include <drm/drm.h>
#include <drm/drm_fourcc.h>
#include <drm/drm_mode.h>

#ifndef EXPOSE_TOOL_TAG
#define EXPOSE_TOOL_TAG "builtin-native-initramfs-tool"
#endif

#ifndef EXPOSE_ENABLE_PMSG_EVIDENCE
#define EXPOSE_ENABLE_PMSG_EVIDENCE 0
#endif

#define MAX_IO_BYTES 512
#define MAX_DIR_ENTRIES 512
#define DRM_CONNECTED 1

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
    static const uint8_t k[7] = {0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11};
    static const uint8_t l[7] = {0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1f};
    static const uint8_t m[7] = {0x11, 0x1b, 0x15, 0x15, 0x11, 0x11, 0x11};
    static const uint8_t n[7] = {0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11};
    static const uint8_t o[7] = {0x0e, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0e};
    static const uint8_t p[7] = {0x1e, 0x11, 0x11, 0x1e, 0x10, 0x10, 0x10};
    static const uint8_t r[7] = {0x1e, 0x11, 0x11, 0x1e, 0x14, 0x12, 0x11};
    static const uint8_t s[7] = {0x0f, 0x10, 0x10, 0x0e, 0x01, 0x01, 0x1e};
    static const uint8_t t[7] = {0x1f, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04};
    static const uint8_t u[7] = {0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0e};
    static const uint8_t x[7] = {0x11, 0x11, 0x0a, 0x04, 0x0a, 0x11, 0x11};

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
        case 'K': return k;
        case 'L': return l;
        case 'M': return m;
        case 'N': return n;
        case 'O': return o;
        case 'P': return p;
        case 'R': return r;
        case 'S': return s;
        case 'T': return t;
        case 'U': return u;
        case 'X': return x;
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

static int drm_choose_connector(int fd, const uint32_t *connector_ids, uint32_t connector_count,
        struct drm_mode_get_connector *chosen,
        struct drm_mode_modeinfo *mode,
        uint32_t *encoder_id_out) {
    uint32_t i;
    int found = 0;

    memset(chosen, 0, sizeof(*chosen));
    memset(mode, 0, sizeof(*mode));
    *encoder_id_out = 0;

    for (i = 0; i < connector_count; i++) {
        struct drm_mode_get_connector conn;
        struct drm_mode_modeinfo *modes = 0;
        uint32_t *encoders = 0;
        int usable;
        uint32_t m;

        if (drm_load_connector(fd, connector_ids[i], &conn, &modes, &encoders) != 0) {
            kmsgf("event=payload_drm_connector_failed connector=%u errno=%d",
                connector_ids[i], errno);
            continue;
        }

        kmsgf("event=payload_drm_connector id=%u type=%u type_id=%u connection=%u modes=%u encoders=%u current_encoder=%u",
            conn.connector_id, conn.connector_type, conn.connector_type_id, conn.connection,
            conn.count_modes, conn.count_encoders, conn.encoder_id);

        usable = conn.count_modes > 0 && conn.connector_type != DRM_MODE_CONNECTOR_WRITEBACK;
        if (usable && (!found || conn.connection == DRM_CONNECTED)) {
            uint32_t selected = 0;

            for (m = 0; m < conn.count_modes; m++) {
                if (modes[m].type & DRM_MODE_TYPE_PREFERRED) {
                    selected = m;
                    break;
                }
            }
            *chosen = conn;
            *mode = modes[selected];
            *encoder_id_out = conn.encoder_id != 0 ? conn.encoder_id :
                (conn.count_encoders > 0 ? encoders[0] : 0);
            found = conn.connection == DRM_CONNECTED ? 2 : 1;
        }

        free(modes);
        free(encoders);
        if (found == 2) {
            break;
        }
    }

    return found ? 0 : -1;
}

static uint32_t drm_choose_crtc(int fd, uint32_t encoder_id,
        const uint32_t *crtc_ids, uint32_t crtc_count) {
    struct drm_mode_get_encoder encoder;

    if (encoder_id != 0) {
        memset(&encoder, 0, sizeof(encoder));
        encoder.encoder_id = encoder_id;
        if (ioctl(fd, DRM_IOCTL_MODE_GETENCODER, &encoder) == 0) {
            if (encoder.crtc_id != 0) {
                return encoder.crtc_id;
            }
            if (encoder.possible_crtcs != 0 && crtc_count > 0) {
                uint32_t i;

                for (i = 0; i < crtc_count; i++) {
                    if (encoder.possible_crtcs & (1U << i)) {
                        return crtc_ids[i];
                    }
                }
            }
        } else {
            kmsgf("event=payload_drm_encoder_failed encoder=%u errno=%d", encoder_id, errno);
        }
    }

    return crtc_count > 0 ? crtc_ids[0] : 0;
}

static int drm_add_fb(int fd, struct drm_mode_create_dumb *dumb, uint32_t *fb_id_out) {
    struct drm_mode_fb_cmd fb;
    struct drm_mode_fb_cmd2 fb2;

    memset(&fb2, 0, sizeof(fb2));
    fb2.width = dumb->width;
    fb2.height = dumb->height;
    fb2.pixel_format = DRM_FORMAT_XRGB8888;
    fb2.handles[0] = dumb->handle;
    fb2.pitches[0] = dumb->pitch;
    if (ioctl(fd, DRM_IOCTL_MODE_ADDFB2, &fb2) == 0) {
        *fb_id_out = fb2.fb_id;
        return 0;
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

static int drm_choose_plane(int fd, uint32_t crtc_id, const uint32_t *crtc_ids,
        uint32_t crtc_count, uint32_t *plane_id_out) {
    struct drm_mode_get_plane_res plane_res;
    uint32_t *planes = 0;
    uint32_t crtc_index = 0;
    uint32_t i;
    uint32_t fallback = 0;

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

        if (drm_load_plane(fd, planes[i], &plane, &formats) != 0) {
            continue;
        }
        if ((plane.possible_crtcs & (1U << crtc_index)) == 0 ||
                !drm_plane_supports_format(formats, plane.count_format_types, DRM_FORMAT_XRGB8888)) {
            free(formats);
            continue;
        }
        if (fallback == 0) {
            fallback = plane.plane_id;
        }
        if (drm_find_property(fd, plane.plane_id, DRM_MODE_OBJECT_PLANE,
                    "type", &type_prop, &type_value) == 0 && type_value == 1) {
            *plane_id_out = plane.plane_id;
            free(formats);
            free(planes);
            return 0;
        }
        free(formats);
    }

    free(planes);
    if (fallback != 0) {
        *plane_id_out = fallback;
        return 0;
    }
    errno = ENODEV;
    return -1;
}

static int drm_atomic_smoke_commit(int fd, uint32_t connector_id, uint32_t crtc_id,
        uint32_t fb_id, const struct drm_mode_modeinfo *mode,
        const uint32_t *crtc_ids, uint32_t crtc_count, uint32_t *plane_id_out) {
    struct drm_mode_create_blob blob;
    struct drm_mode_destroy_blob destroy_blob;
    struct drm_mode_atomic atomic;
    uint32_t plane_id = 0;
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
    uint32_t props[13];
    uint64_t values[13];
    int ret;
    int saved_errno;

    if (drm_set_client_cap(fd, DRM_CLIENT_CAP_ATOMIC, 1) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_cap_failed cap=atomic errno=%d", saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_cap_failed cap=atomic errno=%d", saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    if (drm_set_client_cap(fd, DRM_CLIENT_CAP_UNIVERSAL_PLANES, 1) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_cap_failed cap=universal_planes errno=%d", saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_cap_failed cap=universal errno=%d", saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }

    if (drm_choose_plane(fd, crtc_id, crtc_ids, crtc_count, &plane_id) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_plane_failed crtc=%u errno=%d",
            crtc_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_plane_failed crtc=%u errno=%d",
            crtc_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    kmsgf("event=payload_drm_atomic_begin connector=%u crtc=%u plane=%u fb=%u mode=%ux%u",
        connector_id, crtc_id, plane_id, fb_id, mode->hdisplay, mode->vdisplay);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_atomic_begin conn=%u crtc=%u plane=%u mode=%ux%u",
        connector_id, crtc_id, plane_id, mode->hdisplay, mode->vdisplay);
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
        kmsgf("event=payload_drm_atomic_props_failed connector=%u crtc=%u plane=%u errno=%d",
            connector_id, crtc_id, plane_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_props_failed conn=%u crtc=%u plane=%u errno=%d",
            connector_id, crtc_id, plane_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }

    memset(&blob, 0, sizeof(blob));
    blob.data = (uint64_t)(uintptr_t)mode;
    blob.length = sizeof(*mode);
    if (ioctl(fd, DRM_IOCTL_MODE_CREATEPROPBLOB, &blob) != 0) {
        saved_errno = errno;
        kmsgf("event=payload_drm_atomic_blob_failed errno=%d", saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_blob_failed errno=%d", saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }

    objs[0] = connector_id;
    counts[0] = 1;
    props[0] = conn_crtc_id;
    values[0] = crtc_id;

    objs[1] = crtc_id;
    counts[1] = 2;
    props[1] = crtc_mode_id;
    values[1] = blob.blob_id;
    props[2] = crtc_active;
    values[2] = 1;

    objs[2] = plane_id;
    counts[2] = 10;
    props[3] = plane_fb_id;
    values[3] = fb_id;
    props[4] = plane_crtc_id;
    values[4] = crtc_id;
    props[5] = plane_src_x;
    values[5] = 0;
    props[6] = plane_src_y;
    values[6] = 0;
    props[7] = plane_src_w;
    values[7] = (uint64_t)mode->hdisplay << 16;
    props[8] = plane_src_h;
    values[8] = (uint64_t)mode->vdisplay << 16;
    props[9] = plane_crtc_x;
    values[9] = 0;
    props[10] = plane_crtc_y;
    values[10] = 0;
    props[11] = plane_crtc_w;
    values[11] = mode->hdisplay;
    props[12] = plane_crtc_h;
    values[12] = mode->vdisplay;

    memset(&atomic, 0, sizeof(atomic));
    atomic.flags = DRM_MODE_ATOMIC_ALLOW_MODESET;
    atomic.count_objs = 3;
    atomic.objs_ptr = (uint64_t)(uintptr_t)objs;
    atomic.count_props_ptr = (uint64_t)(uintptr_t)counts;
    atomic.props_ptr = (uint64_t)(uintptr_t)props;
    atomic.prop_values_ptr = (uint64_t)(uintptr_t)values;
    ret = ioctl(fd, DRM_IOCTL_MODE_ATOMIC, &atomic);
    saved_errno = errno;

    memset(&destroy_blob, 0, sizeof(destroy_blob));
    destroy_blob.blob_id = blob.blob_id;
    (void)ioctl(fd, DRM_IOCTL_MODE_DESTROYPROPBLOB, &destroy_blob);

    if (ret != 0) {
        kmsgf("event=payload_drm_atomic_commit_failed connector=%u crtc=%u plane=%u fb=%u errno=%d",
            connector_id, crtc_id, plane_id, fb_id, saved_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
        pmsg_markerf("event=payload_drm_atomic_commit_failed plane=%u errno=%d",
            plane_id, saved_errno);
#endif
        errno = saved_errno;
        return -1;
    }
    kmsgf("event=payload_drm_atomic_done connector=%u crtc=%u plane=%u fb=%u result=ok",
        connector_id, crtc_id, plane_id, fb_id);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_atomic_done plane=%u result=ok", plane_id);
#endif
    *plane_id_out = plane_id;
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

// @ref LLP 0120#d3-display-up-per-lane - raw KMS smoke gates D4 keyboard work
static int cmd_drm_smoke(int line_number, char **argv) {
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
    uint32_t *connectors = 0;
    uint32_t *crtcs = 0;
    uint32_t connector_id = 0;
    uint32_t crtc_id = 0;
    uint32_t encoder_id = 0;
    uint32_t fb_id = 0;
    uint32_t plane_id = 0;
    struct drm_mode_card_res res;
    struct drm_mode_get_connector conn;
    struct drm_mode_modeinfo mode;
    struct drm_mode_create_dumb dumb;
    struct drm_mode_map_dumb map_req;
    struct drm_mode_destroy_dumb destroy_req;
    void *map = MAP_FAILED;
    char summary[1024];
    size_t waited;

    memset(&res, 0, sizeof(res));
    memset(&conn, 0, sizeof(conn));
    memset(&mode, 0, sizeof(mode));
    memset(&dumb, 0, sizeof(dumb));
    memset(&map_req, 0, sizeof(map_req));
    memset(&destroy_req, 0, sizeof(destroy_req));

    if (parse_size(argv[2], &wait_seconds, 120) != 0 ||
            parse_size(argv[3], &hold_seconds, 60) != 0) {
        kmsgf("event=payload_arg_failed line=%d command=drm-smoke", line_number);
        return -1;
    }

    kmsgf("event=payload_drm_smoke_begin line=%d label=%s card=%s wait=%zu hold=%zu",
        line_number, label, card_path, wait_seconds, hold_seconds);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_smoke_begin wait=%zu hold=%zu", wait_seconds, hold_seconds);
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
        snprintf(summary, sizeof(summary),
            "label=%s\nresult=open_failed\ncard=%s\nerrno=%d\nwaited=%zu\n",
            label, card_path, saved_errno, waited);
        (void)write_file(out_path, summary, strlen(summary));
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
    step = "connector";
    if (drm_choose_connector(fd, connectors, res.count_connectors, &conn, &mode, &encoder_id) != 0) {
        saved_errno = ENODEV;
        goto out;
    }
    connector_id = conn.connector_id;
    step = "crtc";
    crtc_id = drm_choose_crtc(fd, encoder_id, crtcs, res.count_crtcs);
    if (crtc_id == 0) {
        saved_errno = ENODEV;
        goto out;
    }

    memset(&dumb, 0, sizeof(dumb));
    dumb.width = mode.hdisplay;
    dumb.height = mode.vdisplay;
    dumb.bpp = 32;
    step = "create_dumb";
    if (ioctl(fd, DRM_IOCTL_MODE_CREATE_DUMB, &dumb) != 0) {
        saved_errno = errno;
        goto out;
    }

    step = "addfb";
    if (drm_add_fb(fd, &dumb, &fb_id) != 0) {
        saved_errno = errno;
        goto out;
    }

    memset(&map_req, 0, sizeof(map_req));
    map_req.handle = dumb.handle;
    step = "map_dumb";
    if (ioctl(fd, DRM_IOCTL_MODE_MAP_DUMB, &map_req) != 0) {
        saved_errno = errno;
        goto out;
    }

    step = "mmap";
    map = mmap(0, dumb.size, PROT_READ | PROT_WRITE, MAP_SHARED, fd, (off_t)map_req.offset);
    if (map == MAP_FAILED) {
        saved_errno = errno;
        goto out;
    }

    drm_draw_smoke_pattern((uint32_t *)map, dumb.pitch, dumb.width, dumb.height, label);
    msync(map, dumb.size, MS_SYNC);

    {
        struct drm_mode_crtc crtc;
        uint32_t connector_list[1];

        memset(&crtc, 0, sizeof(crtc));
        connector_list[0] = connector_id;
        crtc.set_connectors_ptr = (uint64_t)(uintptr_t)connector_list;
        crtc.count_connectors = 1;
        crtc.crtc_id = crtc_id;
        crtc.fb_id = fb_id;
        crtc.mode_valid = 1;
        crtc.mode = mode;
        step = "setcrtc";
        if (ioctl(fd, DRM_IOCTL_MODE_SETCRTC, &crtc) != 0) {
            legacy_errno = errno;
#if EXPOSE_ENABLE_PMSG_EVIDENCE
            pmsg_markerf("event=payload_drm_smoke_legacy_failed errno=%d mode=%ux%u",
                legacy_errno, mode.hdisplay, mode.vdisplay);
#endif
            step = "atomic";
            if (drm_atomic_smoke_commit(fd, connector_id, crtc_id, fb_id, &mode,
                        crtcs, res.count_crtcs, &plane_id) != 0) {
                saved_errno = errno;
                goto out;
            }
            method = "atomic";
        } else {
            method = "legacy";
        }
    }

    result = 0;
    saved_errno = 0;
    kmsgf("event=payload_drm_smoke_setcrtc line=%d label=%s method=%s connector=%u crtc=%u plane=%u fb=%u mode=%ux%u name=%s hold=%zu legacy_errno=%d",
        line_number, label, method, connector_id, crtc_id, plane_id, fb_id,
        mode.hdisplay, mode.vdisplay, mode.name, hold_seconds, legacy_errno);
#if EXPOSE_ENABLE_PMSG_EVIDENCE
    pmsg_markerf("event=payload_drm_smoke_setcrtc method=%s conn=%u crtc=%u plane=%u mode=%ux%u",
        method, connector_id, crtc_id, plane_id, mode.hdisplay, mode.vdisplay);
#endif
    if (hold_seconds > 0) {
        sleep((unsigned int)hold_seconds);
    }

out:
    if (result != 0 && saved_errno == 0) {
        saved_errno = errno;
    }
    snprintf(summary, sizeof(summary),
        "label=%s\nresult=%s\nstep=%s\nmethod=%s\ncard=%s\nerrno=%d\nlegacy_errno=%d\nwaited=%zu\nconnectors=%u\nencoders=%u\ncrtcs=%u\nconnector=%u\nencoder=%u\ncrtc=%u\nplane=%u\nfb=%u\nmode=%ux%u\nmode_name=%s\npitch=%u\nsize=%llu\nhold=%zu\n",
        label, result == 0 ? "ok" : "failed", step, method, card_path,
        saved_errno, legacy_errno, waited,
        res.count_connectors, res.count_encoders, res.count_crtcs, connector_id, encoder_id, crtc_id,
        plane_id, fb_id, mode.hdisplay, mode.vdisplay, mode.name, dumb.pitch,
        (unsigned long long)dumb.size, hold_seconds);
    if (write_file(out_path, summary, strlen(summary)) != 0) {
        kmsgf("event=payload_write_failed line=%d label=%s path=%s errno=%d",
            line_number, label, out_path, errno);
    }

    if (map != MAP_FAILED) {
        (void)munmap(map, dumb.size);
    }
    if (fb_id != 0) {
        (void)ioctl(fd, DRM_IOCTL_MODE_RMFB, &fb_id);
    }
    if (dumb.handle != 0) {
        memset(&destroy_req, 0, sizeof(destroy_req));
        destroy_req.handle = dumb.handle;
        (void)ioctl(fd, DRM_IOCTL_MODE_DESTROY_DUMB, &destroy_req);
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
    return result;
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
    if (strcmp(command, "drm-smoke") == 0 && argc == 5) {
        return cmd_drm_smoke(line_number, argv);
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
