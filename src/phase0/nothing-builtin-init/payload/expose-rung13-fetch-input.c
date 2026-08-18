// Rung 13/17 network value fetcher and closed virtual-input bridge.
//
// Each nonce-bound HTTP echo value N is accepted only when it is the next
// value, then converted to exactly one activation of Exact's counter. Consequently
// the visible Exact state Count: N cannot advance when the Wi-Fi response is
// absent, stale, duplicated, or malformed.
//
// @ref LLP 0157#13-wi-fi-with-visible-data — the value-bearing socket is bound
// to the admitted interface and the resulting value gates Exact output.
// @ref LLP 0157#17-cellular-data — the cellular build uses the same closed
// three-value Exact bridge but binds every request to the modem rmnet route.

#define _GNU_SOURCE
#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/input.h>
#include <linux/uinput.h>
#include <poll.h>
#include <signal.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <sys/types.h>
#include <unistd.h>

#define ACM_FD 3
#ifdef EXPOSE_RUNG17_CELLULAR
#define NETWORK_PATH "/tmp/expose-control/rung17-cellular-network.txt"
#define PROOF_PATH "/tmp/expose-control/rung17-cellular-fetch-input-proof.txt"
#define INPUT_NAME "expose_rung17_cellular_input"
#define NETWORK_INTERFACE "rmnet_data2"
#define NETWORK_TRANSPORT "cellular"
#define QUERY_SEQUENCE "expose_rung17_sequence"
#define QUERY_NONCE "expose_rung17_nonce"
#define USER_AGENT "expose-rung17/1"
#define RUNG_LABEL "rung17"
#else
#define NETWORK_PATH "/tmp/expose-control/rung13-network.txt"
#define PROOF_PATH "/tmp/expose-control/rung13-fetch-input-proof.txt"
#define INPUT_NAME "expose_rung13_wifi_input"
#define NETWORK_INTERFACE "wlan0"
#define NETWORK_TRANSPORT "wifi"
#define QUERY_SEQUENCE "expose_rung13_sequence"
#define QUERY_NONCE "expose_rung13_nonce"
#define USER_AGENT "expose-rung13/1"
#define RUNG_LABEL "rung13"
#endif
#define UINPUT_SYSFS_DEV "/sys/class/misc/uinput/dev"
#define UINPUT_NODE "/dev/uinput"
#define VALUE_COUNT 3U
#define LOGICAL_WIDTH 320
#define LOGICAL_HEIGHT 240
#define DISPLAY_WIDTH 1260
#define DISPLAY_HEIGHT 2800
#define DISPLAY_SCALE 3
#define COUNTER_LOGICAL_X 80
#define COUNTER_LOGICAL_Y 84
#define COUNTER_TAP_DELTA 2
#define FETCH_ATTEMPTS 4U
#define FETCH_RETRY_DELAY_MS 500

struct network_config {
#ifdef EXPOSE_RUNG17_CELLULAR
    char operator_name[16];
    char plmn[7];
    char apn[32];
    char gateway_ipv4[INET_ADDRSTRLEN];
    char netmask_ipv4[INET_ADDRSTRLEN];
    char dns_primary_ipv4[INET_ADDRSTRLEN];
    char dns_secondary_ipv4[INET_ADDRSTRLEN];
    unsigned int mtu;
#else
    char security[6];
    char ssid_sha256[65];
    char bssid[18];
#endif
    char server_ipv4[INET_ADDRSTRLEN];
    uint16_t server_port;
    char run_nonce[65];
    char local_ipv4[INET_ADDRSTRLEN];
};

struct fetch_result {
    char local_socket[64];
    char peer_socket[64];
    char response_date[64];
    char rejection_phase[32];
    char response_status[18];
    size_t response_bytes;
    size_t response_body_bytes;
    unsigned long declared_body_bytes;
    unsigned long long rx_before;
    unsigned long long rx_after;
    unsigned long long tx_before;
    unsigned long long tx_after;
};

static void set_rejection_phase(struct fetch_result *result,
        const char *phase) {
    (void)snprintf(result->rejection_phase,
        sizeof(result->rejection_phase), "%s", phase);
}

static int write_all(int fd, const void *buffer, size_t length) {
    const unsigned char *bytes = buffer;
    while (length > 0) {
        ssize_t written = write(fd, bytes, length);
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
        bytes += (size_t)written;
        length -= (size_t)written;
    }
    return 0;
}

static void acm_marker(const char *format, ...) {
    char message[320];
    char line[384];
    va_list args;
    int length;
    va_start(args, format);
    (void)vsnprintf(message, sizeof(message), format, args);
    va_end(args);
    message[sizeof(message) - 1] = '\0';
    length = snprintf(line, sizeof(line), "EXPOSE %s %s\n", RUNG_LABEL,
        message);
    if (length > 0 && (size_t)length < sizeof(line)) {
        (void)write_all(ACM_FD, line, (size_t)length);
    }
}

static bool lower_hex(const char *value, size_t length) {
    size_t index;
    if (strlen(value) != length) {
        return false;
    }
    for (index = 0; index < length; index++) {
        unsigned char byte = (unsigned char)value[index];
        if (!((byte >= '0' && byte <= '9') || (byte >= 'a' && byte <= 'f'))) {
            return false;
        }
    }
    return true;
}

#ifndef EXPOSE_RUNG17_CELLULAR
static bool valid_bssid(const char *value) {
    size_t index;
    if (strlen(value) != 17) {
        return false;
    }
    for (index = 0; index < 17; index++) {
        unsigned char byte = (unsigned char)value[index];
        if (index == 2 || index == 5 || index == 8 || index == 11 ||
                index == 14) {
            if (byte != ':') {
                return false;
            }
        } else if (!((byte >= '0' && byte <= '9') ||
                    (byte >= 'a' && byte <= 'f'))) {
            return false;
        }
    }
    return true;
}
#endif

static int read_small_file(const char *path, char *buffer, size_t capacity) {
    int fd = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    ssize_t count;
    if (fd < 0) {
        return -1;
    }
    count = read(fd, buffer, capacity - 1);
    if (count < 0) {
        int saved = errno;
        (void)close(fd);
        errno = saved;
        return -1;
    }
    if ((size_t)count == capacity - 1) {
        unsigned char extra;
        if (read(fd, &extra, 1) != 0) {
            (void)close(fd);
            errno = EOVERFLOW;
            return -1;
        }
    }
    (void)close(fd);
    buffer[count] = '\0';
    return 0;
}

static int validate_network_isolation(void) {
#ifdef EXPOSE_RUNG17_CELLULAR
    if (access("/sys/class/net/wlan0", F_OK) == 0) {
        errno = EPERM;
        return -1;
    }
    if (errno != ENOENT) return -1;
#endif
    return 0;
}

static int parse_network_config(struct network_config *config) {
    char document[2048];
    char *save = NULL;
    unsigned int fields = 0;
    struct in_addr address;
#ifdef EXPOSE_RUNG17_CELLULAR
    const unsigned int expected_fields = (1U << 0) | (1U << 1) |
        (1U << 2) | (1U << 3) | (1U << 4) | (1U << 7) | (1U << 9) |
        (1U << 10) | (1U << 11) | (1U << 12) | (1U << 13) |
        (1U << 14) | (1U << 15) | (1U << 16) | (1U << 17);
#else
    const unsigned int expected_fields = 0x3ffU;
#endif

    memset(config, 0, sizeof(*config));
    if (read_small_file(NETWORK_PATH, document, sizeof(document)) != 0) {
        return -1;
    }
    for (char *line = strtok_r(document, "\n", &save); line != NULL;
            line = strtok_r(NULL, "\n", &save)) {
        char *equals = strchr(line, '=');
        const char *key;
        const char *value;
        char *end = NULL;
        long port;
        if (equals == NULL || equals == line || equals[1] == '\0') {
            errno = EINVAL;
            return -1;
        }
        *equals = '\0';
        key = line;
        value = equals + 1;
        if (strcmp(key, "version") == 0 && strcmp(value, "1") == 0) {
            fields |= 1U << 0;
        } else if (strcmp(key, "interface") == 0 &&
                strcmp(value, NETWORK_INTERFACE) == 0) {
            fields |= 1U << 1;
#ifndef EXPOSE_RUNG17_CELLULAR
        } else if (strcmp(key, "security") == 0 &&
                (strcmp(value, "open") == 0 || strcmp(value, "wpa2") == 0)) {
            (void)snprintf(config->security, sizeof(config->security), "%s",
                value);
            fields |= 1U << 9;
#endif
        } else if (strcmp(key, "server_ipv4") == 0 &&
                inet_pton(AF_INET, value, &address) == 1 &&
                strlen(value) < sizeof(config->server_ipv4)) {
            (void)snprintf(config->server_ipv4,
                sizeof(config->server_ipv4), "%s", value);
            fields |= 1U << 2;
        } else if (strcmp(key, "server_port") == 0) {
            errno = 0;
            port = strtol(value, &end, 10);
            if (errno != 0 || end == value || *end != '\0' || port <= 0 ||
                    port > 65535) {
                errno = EINVAL;
                return -1;
            }
            config->server_port = (uint16_t)port;
            fields |= 1U << 3;
        } else if (strcmp(key, "run_nonce") == 0 && lower_hex(value, 64)) {
            (void)snprintf(config->run_nonce, sizeof(config->run_nonce),
                "%s", value);
            fields |= 1U << 4;
#ifndef EXPOSE_RUNG17_CELLULAR
        } else if (strcmp(key, "ssid_sha256") == 0 && lower_hex(value, 64)) {
            (void)snprintf(config->ssid_sha256,
                sizeof(config->ssid_sha256), "%s", value);
            fields |= 1U << 5;
        } else if (strcmp(key, "bssid") == 0 && valid_bssid(value)) {
            (void)snprintf(config->bssid, sizeof(config->bssid), "%s", value);
            fields |= 1U << 6;
#endif
        } else if (strcmp(key, "local_ipv4") == 0 &&
                inet_pton(AF_INET, value, &address) == 1 &&
                strlen(value) < sizeof(config->local_ipv4)) {
            (void)snprintf(config->local_ipv4,
                sizeof(config->local_ipv4), "%s", value);
            fields |= 1U << 7;
#ifdef EXPOSE_RUNG17_CELLULAR
        } else if (strcmp(key, "transport") == 0 &&
                strcmp(value, "cellular") == 0) {
            fields |= 1U << 9;
        } else if (strcmp(key, "operator") == 0 &&
                strcmp(value, "Verizon") == 0) {
            (void)snprintf(config->operator_name,
                sizeof(config->operator_name), "%s", value);
            fields |= 1U << 10;
        } else if (strcmp(key, "plmn") == 0 &&
                strcmp(value, "311480") == 0) {
            (void)snprintf(config->plmn, sizeof(config->plmn), "%s", value);
            fields |= 1U << 11;
        } else if (strcmp(key, "apn") == 0 &&
                strcmp(value, "VZWINTERNET") == 0) {
            (void)snprintf(config->apn, sizeof(config->apn), "%s", value);
            fields |= 1U << 12;
        } else if (strcmp(key, "gateway_ipv4") == 0 &&
                inet_pton(AF_INET, value, &address) == 1 &&
                strlen(value) < sizeof(config->gateway_ipv4)) {
            (void)snprintf(config->gateway_ipv4,
                sizeof(config->gateway_ipv4), "%s", value);
            fields |= 1U << 13;
        } else if (strcmp(key, "netmask_ipv4") == 0 &&
                inet_pton(AF_INET, value, &address) == 1 &&
                strlen(value) < sizeof(config->netmask_ipv4)) {
            (void)snprintf(config->netmask_ipv4,
                sizeof(config->netmask_ipv4), "%s", value);
            fields |= 1U << 14;
        } else if (strcmp(key, "dns_primary_ipv4") == 0 &&
                inet_pton(AF_INET, value, &address) == 1 &&
                strlen(value) < sizeof(config->dns_primary_ipv4)) {
            (void)snprintf(config->dns_primary_ipv4,
                sizeof(config->dns_primary_ipv4), "%s", value);
            fields |= 1U << 15;
        } else if (strcmp(key, "dns_secondary_ipv4") == 0 &&
                inet_pton(AF_INET, value, &address) == 1 &&
                strlen(value) < sizeof(config->dns_secondary_ipv4)) {
            (void)snprintf(config->dns_secondary_ipv4,
                sizeof(config->dns_secondary_ipv4), "%s", value);
            fields |= 1U << 16;
        } else if (strcmp(key, "mtu") == 0) {
            errno = 0;
            port = strtol(value, &end, 10);
            if (errno != 0 || end == value || *end != '\0' || port < 576 ||
                    port > 65535) {
                errno = EINVAL;
                return -1;
            }
            config->mtu = (unsigned int)port;
            fields |= 1U << 17;
#else
        } else if (strcmp(key, "driver") == 0 &&
                strcmp(value, "qca_cld3_qca6750") == 0) {
            fields |= 1U << 8;
#endif
        } else {
            errno = EINVAL;
            return -1;
        }
    }
    if (fields != expected_fields) {
        errno = EINVAL;
        return -1;
    }
    return 0;
}

static int create_uinput_node(void) {
    char dev[64];
    unsigned int major_number;
    unsigned int minor_number;
    struct stat status;
    dev_t expected;

    if (read_small_file(UINPUT_SYSFS_DEV, dev, sizeof(dev)) != 0 ||
            sscanf(dev, "%u:%u", &major_number, &minor_number) != 2) {
        return -1;
    }
    expected = makedev(major_number, minor_number);
    if (lstat(UINPUT_NODE, &status) == 0) {
        if (S_ISCHR(status.st_mode) && status.st_rdev == expected) {
            return 0;
        }
        errno = EEXIST;
        return -1;
    }
    if (errno != ENOENT || mknod(UINPUT_NODE, S_IFCHR | 0600, expected) != 0) {
        return -1;
    }
    return 0;
}

static int create_input_device(void) {
    struct uinput_user_dev setup;
    int fd;
    if (create_uinput_node() != 0) {
        return -1;
    }
    fd = open(UINPUT_NODE, O_WRONLY | O_CLOEXEC | O_NOCTTY);
    if (fd < 0) {
        return -1;
    }
    if (ioctl(fd, UI_SET_EVBIT, EV_KEY) != 0 ||
            ioctl(fd, UI_SET_EVBIT, EV_ABS) != 0 ||
            ioctl(fd, UI_SET_KEYBIT, BTN_TOUCH) != 0 ||
            ioctl(fd, UI_SET_ABSBIT, ABS_MT_SLOT) != 0 ||
            ioctl(fd, UI_SET_ABSBIT, ABS_MT_TRACKING_ID) != 0 ||
            ioctl(fd, UI_SET_ABSBIT, ABS_MT_POSITION_X) != 0 ||
            ioctl(fd, UI_SET_ABSBIT, ABS_MT_POSITION_Y) != 0) {
        int saved = errno;
        (void)close(fd);
        errno = saved;
        return -1;
    }
    memset(&setup, 0, sizeof(setup));
    (void)snprintf(setup.name, sizeof(setup.name), "%s", INPUT_NAME);
    setup.id.bustype = BUS_VIRTUAL;
    setup.id.vendor = 0x4558;
    setup.id.product = 0x0013;
    setup.id.version = 1;
    setup.absmin[ABS_MT_SLOT] = 0;
    setup.absmax[ABS_MT_SLOT] = 0;
    setup.absmin[ABS_MT_TRACKING_ID] = 0;
    setup.absmax[ABS_MT_TRACKING_ID] = 65535;
    setup.absmin[ABS_MT_POSITION_X] = 0;
    // @ref LLP 0157#13-wi-fi-with-visible-data — Exact maps evdev through
    // the centered 3x DRM viewport. Model the Nothing panel's full touch
    // surface so network-gated taps land inside that viewport.
    setup.absmax[ABS_MT_POSITION_X] = DISPLAY_WIDTH - 1;
    setup.absmin[ABS_MT_POSITION_Y] = 0;
    setup.absmax[ABS_MT_POSITION_Y] = DISPLAY_HEIGHT - 1;
    if (write_all(fd, &setup, sizeof(setup)) != 0 ||
            ioctl(fd, UI_DEV_CREATE) != 0) {
        int saved = errno;
        (void)close(fd);
        errno = saved;
        return -1;
    }
    return fd;
}

static int emit_event(int fd, uint16_t type, uint16_t code, int32_t value) {
    struct input_event event;
    memset(&event, 0, sizeof(event));
    event.type = type;
    event.code = code;
    event.value = value;
    return write_all(fd, &event, sizeof(event));
}

static int inject_tap(int fd, int x, int y, int tracking_id) {
    if (emit_event(fd, EV_ABS, ABS_MT_SLOT, 0) != 0 ||
            emit_event(fd, EV_ABS, ABS_MT_TRACKING_ID, tracking_id) != 0 ||
            emit_event(fd, EV_ABS, ABS_MT_POSITION_X, x) != 0 ||
            emit_event(fd, EV_ABS, ABS_MT_POSITION_Y, y) != 0 ||
            emit_event(fd, EV_KEY, BTN_TOUCH, 1) != 0 ||
            emit_event(fd, EV_SYN, SYN_REPORT, 0) != 0) {
        return -1;
    }
    (void)poll(NULL, 0, 120);
    if (emit_event(fd, EV_ABS, ABS_MT_SLOT, 0) != 0 ||
            emit_event(fd, EV_ABS, ABS_MT_TRACKING_ID, -1) != 0 ||
            emit_event(fd, EV_KEY, BTN_TOUCH, 0) != 0 ||
            emit_event(fd, EV_SYN, SYN_REPORT, 0) != 0) {
        return -1;
    }
    return 0;
}

static int logical_to_raw_x(int logical_x) {
    return (DISPLAY_WIDTH - LOGICAL_WIDTH * DISPLAY_SCALE) / 2 +
        logical_x * DISPLAY_SCALE;
}

static int logical_to_raw_y(int logical_y) {
    return (DISPLAY_HEIGHT - LOGICAL_HEIGHT * DISPLAY_SCALE) / 2 +
        logical_y * DISPLAY_SCALE;
}

static int counter_raw_x(unsigned int sequence) {
    return logical_to_raw_x(COUNTER_LOGICAL_X +
        (int)sequence * COUNTER_TAP_DELTA);
}

static int counter_raw_y(unsigned int sequence) {
    return logical_to_raw_y(COUNTER_LOGICAL_Y +
        (int)sequence * COUNTER_TAP_DELTA);
}

static int interface_counter(const char *name, unsigned long long *value) {
    char path[128];
    char text[64];
    char *end = NULL;
    if (strcmp(name, "rx_bytes") != 0 && strcmp(name, "tx_bytes") != 0) {
        errno = EINVAL;
        return -1;
    }
    (void)snprintf(path, sizeof(path),
        "/sys/class/net/%s/statistics/%s", NETWORK_INTERFACE, name);
    if (read_small_file(path, text, sizeof(text)) != 0) {
        return -1;
    }
    errno = 0;
    *value = strtoull(text, &end, 10);
    if (errno != 0 || end == text || (*end != '\0' && *end != '\n')) {
        errno = EINVAL;
        return -1;
    }
    return 0;
}

static int extract_json_string(const char *document, const char *key,
        char *output, size_t capacity) {
    char needle[96];
    const char *cursor;
    const char *end;
    size_t length;

    if (snprintf(needle, sizeof(needle), "\"%s\"", key) >=
            (int)sizeof(needle)) {
        errno = ENOSPC;
        return -1;
    }
    cursor = strstr(document, needle);
    if (cursor == NULL) {
        errno = EPROTO;
        return -1;
    }
    cursor += strlen(needle);
    while (*cursor == ' ' || *cursor == '\t' || *cursor == '\r' ||
            *cursor == '\n') {
        cursor++;
    }
    if (*cursor++ != ':') {
        errno = EPROTO;
        return -1;
    }
    while (*cursor == ' ' || *cursor == '\t' || *cursor == '\r' ||
            *cursor == '\n') {
        cursor++;
    }
    if (*cursor++ != '"') {
        errno = EPROTO;
        return -1;
    }
    end = cursor;
    while (*end != '\0' && *end != '"') {
        unsigned char byte = (unsigned char)*end;
        if (byte < 0x20 || byte == '\\') {
            errno = EPROTO;
            return -1;
        }
        end++;
    }
    length = (size_t)(end - cursor);
    if (*end != '"' || length == 0 || length >= capacity) {
        errno = EPROTO;
        return -1;
    }
    memcpy(output, cursor, length);
    output[length] = '\0';
    return 0;
}

static int extract_http_header(const char *response, const char *header_end,
        const char *name, char *output, size_t capacity) {
    char needle[64];
    const char *cursor;
    const char *end;
    size_t length;

    if (snprintf(needle, sizeof(needle), "\r\n%s:", name) >=
            (int)sizeof(needle)) {
        errno = ENOSPC;
        return -1;
    }
    cursor = strcasestr(response, needle);
    if (cursor == NULL || cursor >= header_end) {
        errno = EPROTO;
        return -1;
    }
    cursor += strlen(needle);
    while (*cursor == ' ' || *cursor == '\t') {
        cursor++;
    }
    end = strstr(cursor, "\r\n");
    if (end == NULL || end > header_end) {
        errno = EPROTO;
        return -1;
    }
    length = (size_t)(end - cursor);
    if (length == 0 || length >= capacity) {
        errno = EPROTO;
        return -1;
    }
    for (size_t index = 0; index < length; index++) {
        unsigned char byte = (unsigned char)cursor[index];
        if (byte < 0x20 || byte > 0x7e) {
            errno = EPROTO;
            return -1;
        }
    }
    memcpy(output, cursor, length);
    output[length] = '\0';
    return 0;
}

static int fetch_value(const struct network_config *config,
        unsigned int sequence, struct fetch_result *result) {
    struct sockaddr_in peer;
    struct sockaddr_in local;
    socklen_t local_length = sizeof(local);
    char request[512];
    char response[4097];
    char echoed[128];
    char expected[128];
    char *header_end;
    char *content_length_line;
    char *content_length_end;
    unsigned long content_length;
    size_t used = 0;
    int fd = -1;
    int saved_errno = 0;

    memset(result, 0, sizeof(*result));
    if (interface_counter("rx_bytes", &result->rx_before) != 0 ||
            interface_counter("tx_bytes", &result->tx_before) != 0) {
        return -1;
    }
    fd = socket(AF_INET, SOCK_STREAM | SOCK_CLOEXEC, 0);
    if (fd < 0) {
        return -1;
    }
    if (setsockopt(fd, SOL_SOCKET, SO_BINDTODEVICE, NETWORK_INTERFACE,
            sizeof(NETWORK_INTERFACE)) != 0) {
        saved_errno = errno;
        goto failed;
    }
    memset(&peer, 0, sizeof(peer));
    peer.sin_family = AF_INET;
    peer.sin_port = htons(config->server_port);
    if (inet_pton(AF_INET, config->server_ipv4, &peer.sin_addr) != 1 ||
            connect(fd, (struct sockaddr *)&peer, sizeof(peer)) != 0) {
        saved_errno = errno != 0 ? errno : EINVAL;
        goto failed;
    }
    memset(&local, 0, sizeof(local));
    if (getsockname(fd, (struct sockaddr *)&local, &local_length) != 0 ||
            inet_ntop(AF_INET, &local.sin_addr, result->local_socket,
                sizeof(result->local_socket)) == NULL ||
            strcmp(result->local_socket, config->local_ipv4) != 0) {
        saved_errno = errno != 0 ? errno : EADDRNOTAVAIL;
        goto failed;
    }
    {
        size_t length = strlen(result->local_socket);
        (void)snprintf(result->local_socket + length,
            sizeof(result->local_socket) - length, ":%u", ntohs(local.sin_port));
    }
    (void)snprintf(result->peer_socket, sizeof(result->peer_socket), "%s:%u",
        config->server_ipv4, config->server_port);
    if (snprintf(request, sizeof(request),
                "GET /get?" QUERY_SEQUENCE "=%u&" QUERY_NONCE "=%s HTTP/1.0\r\n"
                "Host: postman-echo.com\r\n"
                "Connection: close\r\n"
                "User-Agent: " USER_AGENT "\r\n"
                "X-Expose-Run-Nonce: %s\r\n"
                "X-Expose-Sequence: %u\r\n\r\n",
                sequence, config->run_nonce, config->run_nonce, sequence) >=
            (int)sizeof(request) ||
            write_all(fd, request, strlen(request)) != 0) {
        saved_errno = errno != 0 ? errno : ENOSPC;
        goto failed;
    }
    while (used < sizeof(response) - 1) {
        ssize_t count = read(fd, response + used, sizeof(response) - 1 - used);
        if (count < 0) {
            if (errno == EINTR) {
                continue;
            }
            saved_errno = errno;
            goto failed;
        }
        if (count == 0) {
            break;
        }
        used += (size_t)count;
    }
    if (used == sizeof(response) - 1) {
        unsigned char extra;
        if (read(fd, &extra, 1) != 0) {
            saved_errno = EOVERFLOW;
            goto failed;
        }
    }
    response[used] = '\0';
    result->response_bytes = used;
    for (size_t index = 0; index < sizeof(result->response_status) - 1 &&
            index < used; index++) {
        unsigned char byte = (unsigned char)response[index];
        result->response_status[index] =
            byte >= 0x20 && byte <= 0x7e ? (char)byte : '_';
        result->response_status[index + 1] = '\0';
    }
    if (strncmp(response, "HTTP/1.0 200 OK\r\n", 17) != 0 &&
            strncmp(response, "HTTP/1.1 200 OK\r\n", 17) != 0) {
        set_rejection_phase(result, "status");
        saved_errno = EPROTO;
        goto failed;
    }
    header_end = strstr(response, "\r\n\r\n");
    content_length_line = strcasestr(response, "\r\nContent-Length:");
    if (header_end == NULL || content_length_line == NULL ||
            content_length_line > header_end) {
        set_rejection_phase(result, "framing");
        saved_errno = EPROTO;
        goto failed;
    }
    content_length_line += strlen("\r\nContent-Length:");
    errno = 0;
    content_length = strtoul(content_length_line, &content_length_end, 10);
    result->declared_body_bytes = content_length;
    if (header_end != NULL) {
        result->response_body_bytes =
            used - (size_t)(header_end + 4 - response);
    }
    if (errno != 0 || content_length_end == content_length_line ||
            content_length != used - (size_t)(header_end + 4 - response)) {
        set_rejection_phase(result, "content-length");
        saved_errno = EPROTO;
        goto failed;
    }
    if (snprintf(expected, sizeof(expected), "%u", sequence) >=
            (int)sizeof(expected)) {
        set_rejection_phase(result, "expected-sequence");
        saved_errno = EPROTO;
        goto failed;
    }
    if (extract_json_string(header_end + 4, QUERY_SEQUENCE,
            echoed, sizeof(echoed)) != 0 || strcmp(echoed, expected) != 0) {
        set_rejection_phase(result, "query-sequence");
        saved_errno = EPROTO;
        goto failed;
    }
    if (extract_json_string(header_end + 4, QUERY_NONCE,
            echoed, sizeof(echoed)) != 0 ||
            strcmp(echoed, config->run_nonce) != 0) {
        set_rejection_phase(result, "query-nonce");
        saved_errno = EPROTO;
        goto failed;
    }
    if (extract_json_string(header_end + 4, "x-expose-sequence",
            echoed, sizeof(echoed)) != 0 || strcmp(echoed, expected) != 0) {
        set_rejection_phase(result, "header-sequence");
        saved_errno = EPROTO;
        goto failed;
    }
    if (extract_json_string(header_end + 4, "x-expose-run-nonce",
            echoed, sizeof(echoed)) != 0 ||
            strcmp(echoed, config->run_nonce) != 0) {
        set_rejection_phase(result, "header-nonce");
        saved_errno = EPROTO;
        goto failed;
    }
    if (extract_json_string(header_end + 4, "user-agent", echoed,
            sizeof(echoed)) != 0 || strcmp(echoed, USER_AGENT) != 0) {
        set_rejection_phase(result, "user-agent");
        saved_errno = EPROTO;
        goto failed;
    }
    if (extract_http_header(response, header_end, "Date",
            result->response_date, sizeof(result->response_date)) != 0) {
        set_rejection_phase(result, "date");
        saved_errno = EPROTO;
        goto failed;
    }
    (void)close(fd);
    fd = -1;
    if (interface_counter("rx_bytes", &result->rx_after) != 0 ||
            interface_counter("tx_bytes", &result->tx_after) != 0 ||
            result->rx_after <= result->rx_before ||
            result->tx_after <= result->tx_before) {
        return -1;
    }
    return 0;

failed:
    if (fd >= 0) {
        (void)close(fd);
    }
    errno = saved_errno != 0 ? saved_errno : EIO;
    return -1;
}

static int write_proof(const struct network_config *config,
        const struct fetch_result results[VALUE_COUNT]) {
    char proof[4096];
    size_t used = 0;
    int fd;
    int written;
    (void)unlink(PROOF_PATH);
#ifdef EXPOSE_RUNG17_CELLULAR
    written = snprintf(proof, sizeof(proof),
        "version=1\n"
        "result=passed\n"
        "transport=cellular\n"
        "interface=%s\n"
        "operator=%s\n"
        "plmn=%s\n"
        "apn=%s\n"
        "socket_route_constraint=SO_BINDTODEVICE\n"
        "input_device=%s\n"
        "mapping=echoed_sequence_N_to_exact_counter_Count_N\n"
        "request_endpoint=http://postman-echo.com/get\n"
        "request_echo_validation=query+headers+nonce+sequence\n"
        "server_ipv4=%s\n"
        "server_port=%u\n"
        "run_nonce=%s\n"
        "local_ipv4=%s\n"
        "gateway_ipv4=%s\n"
        "netmask_ipv4=%s\n"
        "dns_primary_ipv4=%s\n"
        "dns_secondary_ipv4=%s\n"
        "mtu=%u\n"
        "wifi_interface_absent_required=true\n"
        "completed_values=%u\n",
        NETWORK_INTERFACE, config->operator_name, config->plmn, config->apn,
        INPUT_NAME, config->server_ipv4, config->server_port,
        config->run_nonce, config->local_ipv4, config->gateway_ipv4,
        config->netmask_ipv4, config->dns_primary_ipv4,
        config->dns_secondary_ipv4, config->mtu, VALUE_COUNT);
#else
    written = snprintf(proof, sizeof(proof),
        "version=1\n"
        "result=passed\n"
        "interface=wlan0\n"
        "security=%s\n"
        "socket_route_constraint=SO_BINDTODEVICE\n"
        "input_device=%s\n"
        "mapping=echoed_sequence_N_to_exact_counter_Count_N\n"
        "request_endpoint=http://postman-echo.com/get\n"
        "request_echo_validation=query+headers+nonce+sequence\n"
        "server_ipv4=%s\n"
        "server_port=%u\n"
        "run_nonce=%s\n"
        "ssid_sha256=%s\n"
        "bssid=%s\n"
        "local_ipv4=%s\n"
        "completed_values=%u\n",
        config->security, INPUT_NAME, config->server_ipv4, config->server_port,
        config->run_nonce, config->ssid_sha256, config->bssid,
        config->local_ipv4, VALUE_COUNT);
#endif
    if (written < 0 || (size_t)written >= sizeof(proof)) {
        errno = ENOSPC;
        return -1;
    }
    used = (size_t)written;
    for (unsigned int index = 0; index < VALUE_COUNT; index++) {
        written = snprintf(proof + used, sizeof(proof) - used,
            "value%u=%u\n"
            "value%u_local_socket=%s\n"
            "value%u_peer_socket=%s\n"
            "value%u_http_date=%s\n"
            "value%u_rx_bytes=%llu..%llu\n"
            "value%u_tx_bytes=%llu..%llu\n",
            index + 1, index + 1,
            index + 1, results[index].local_socket,
            index + 1, results[index].peer_socket,
            index + 1, results[index].response_date,
            index + 1, results[index].rx_before, results[index].rx_after,
            index + 1, results[index].tx_before, results[index].tx_after);
        if (written < 0 || (size_t)written >= sizeof(proof) - used) {
            errno = ENOSPC;
            return -1;
        }
        used += (size_t)written;
    }
    fd = open(PROOF_PATH,
        O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, 0644);
    if (fd < 0) {
        return -1;
    }
    if (write_all(fd, proof, used) != 0 || fsync(fd) != 0) {
        int saved = errno;
        (void)close(fd);
        (void)unlink(PROOF_PATH);
        errno = saved;
        return -1;
    }
    if (close(fd) != 0) {
        int saved = errno;
        (void)unlink(PROOF_PATH);
        errno = saved;
        return -1;
    }
    return 0;
}

int main(void) {
    struct network_config config;
    struct fetch_result results[VALUE_COUNT];
    int input_fd = -1;
    int result = 1;
    int saved_errno = 0;

    if (fcntl(ACM_FD, F_GETFD) < 0 ||
            validate_network_isolation() != 0 ||
            parse_network_config(&config) != 0) {
        saved_errno = errno;
        goto done;
    }
    input_fd = create_input_device();
    if (input_fd < 0) {
        saved_errno = errno;
        goto done;
    }
    acm_marker("event=%s_input_ready input_name=%s mapping=echoed_sequence_N_to_exact_counter_Count_N",
        NETWORK_TRANSPORT, INPUT_NAME);
    acm_marker("event=%s_input_geometry raw=%dx%d logical=%dx%d scale=%d counter_raw_sequence_1=%d,%d counter_raw_sequence_3=%d,%d done_raw=%d,%d",
        NETWORK_TRANSPORT, DISPLAY_WIDTH, DISPLAY_HEIGHT, LOGICAL_WIDTH, LOGICAL_HEIGHT,
        DISPLAY_SCALE, counter_raw_x(1), counter_raw_y(1),
        counter_raw_x(3), counter_raw_y(3),
        logical_to_raw_x(160), logical_to_raw_y(206));
    // The parent starts Exact after spawning this sidecar. Keep the uinput node
    // stable long enough for name discovery, evdev open, and Count: 0 proof.
    sleep(10);
    for (unsigned int sequence = 1; sequence <= VALUE_COUNT; sequence++) {
        unsigned int attempt;
        int fetch_errno = 0;

        if (validate_network_isolation() != 0) {
            saved_errno = errno;
            goto done;
        }
        // A public echo edge can transiently reject or reshape one response.
        // Retry only before admission: no input is injected until the full
        // nonce, sequence, headers, route, and byte-counter proof validates.
        for (attempt = 1; attempt <= FETCH_ATTEMPTS; attempt++) {
            if (fetch_value(&config, sequence, &results[sequence - 1]) == 0) {
                break;
            }
            fetch_errno = errno != 0 ? errno : EIO;
            if (attempt < FETCH_ATTEMPTS) {
                acm_marker("event=%s_value_retry interface=%s sequence=%u attempt=%u errno=%d phase=%s status=%s response_bytes=%zu body_bytes=%zu declared_body_bytes=%lu action=retry-unvalidated-response",
                    NETWORK_TRANSPORT, NETWORK_INTERFACE, sequence, attempt,
                    fetch_errno,
                    results[sequence - 1].rejection_phase[0] != '\0' ?
                        results[sequence - 1].rejection_phase : "-",
                    results[sequence - 1].response_status[0] != '\0' ?
                        results[sequence - 1].response_status : "-",
                    results[sequence - 1].response_bytes,
                    results[sequence - 1].response_body_bytes,
                    results[sequence - 1].declared_body_bytes);
                (void)poll(NULL, 0, FETCH_RETRY_DELAY_MS);
            }
        }
        if (attempt > FETCH_ATTEMPTS || validate_network_isolation() != 0) {
            saved_errno = attempt > FETCH_ATTEMPTS ? fetch_errno : errno;
            goto done;
        }
        acm_marker("event=%s_value_fetched interface=%s sequence=%u endpoint=postman-echo.com request_echo=validated http_date=%s local_socket=%s peer_socket=%s rx_bytes=%llu..%llu tx_bytes=%llu..%llu action=inject-exact-counter",
            NETWORK_TRANSPORT, NETWORK_INTERFACE, sequence,
            results[sequence - 1].response_date,
            results[sequence - 1].local_socket,
            results[sequence - 1].peer_socket,
            results[sequence - 1].rx_before, results[sequence - 1].rx_after,
            results[sequence - 1].tx_before, results[sequence - 1].tx_after);
        // Linux suppresses unchanged absolute-axis values. Give every
        // activation a distinct point safely inside the same counter button
        // so each network value produces a complete Protocol-B contact.
        if (inject_tap(input_fd, counter_raw_x(sequence),
                counter_raw_y(sequence), (int)sequence) != 0) {
            saved_errno = errno;
            goto done;
        }
        acm_marker("event=%s_value_injected sequence=%u expected_visible_state=Count:%u",
            NETWORK_TRANSPORT, sequence, sequence);
        sleep(2);
    }
    if (write_proof(&config, results) != 0) {
        saved_errno = errno;
        goto done;
    }
    // Leave Count: 3 visibly stable, then activate Exact's stage0 DONE control.
    sleep(3);
    if (inject_tap(input_fd, logical_to_raw_x(160), logical_to_raw_y(206),
            100) != 0) {
        saved_errno = errno;
        goto done;
    }
    acm_marker("event=%s_done_injected completed_values=3 proof=%s action=await-consumption",
        NETWORK_TRANSPORT, PROOF_PATH);
    // Keep the producer alive after the final SYN_REPORT. This gives Exact's
    // persistent evdev reader time to consume DONE before UI_DEV_DESTROY turns
    // the descriptor into POLLHUP.
    sleep(5);
    acm_marker("event=%s_fetch_input_complete completed_values=3 proof=%s action=done-consumed-window",
        NETWORK_TRANSPORT, PROOF_PATH);
    result = 0;

done:
    if (input_fd >= 0) {
        (void)ioctl(input_fd, UI_DEV_DESTROY);
        (void)close(input_fd);
    }
    if (result != 0) {
        (void)unlink(PROOF_PATH);
        if (saved_errno == 0) {
            saved_errno = errno != 0 ? errno : EIO;
        }
        acm_marker("event=%s_fetch_input_failed errno=%d", NETWORK_TRANSPORT,
            saved_errno);
        fprintf(stderr, "%s_fetch_input result=failed errno=%d\n",
            RUNG_LABEL, saved_errno);
    } else {
        fprintf(stdout,
            "%s_fetch_input result=ok transport=%s completed_values=3 input=%s proof=%s\n",
            RUNG_LABEL, NETWORK_TRANSPORT, INPUT_NAME, PROOF_PATH);
    }
    return result;
}
