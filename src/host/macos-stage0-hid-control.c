// Expose OS - macOS IOHID client for stage0 vendor-defined HID probes

#include <CoreFoundation/CoreFoundation.h>
#include <IOKit/hid/IOHIDKeys.h>
#include <IOKit/hid/IOHIDManager.h>
#include <ctype.h>
#include <errno.h>
#include <getopt.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/time.h>
#include <time.h>
#include <unistd.h>

struct app_config {
    int vendor_id;
    int product_id;
    int wait_seconds;
    int capture_seconds;
    int first_delay_seconds;
    int final_delay_seconds;
    const char *first_command;
    const char *final_command;
    const char *input_bin_path;
};

struct app_context {
    FILE *input_bin;
    int input_reports;
};

static void usage(const char *argv0) {
    fprintf(stderr,
        "Usage: %s [--vendor-id HEX] [--product-id HEX] [--wait-seconds N]\n"
        "          [--capture-seconds N] [--first-command TEXT]\n"
        "          [--first-delay N] [--final-command TEXT] [--final-delay N]\n"
        "          [--input-bin PATH]\n",
        argv0);
}

static int parse_int(const char *value, int *out) {
    char *end = 0;
    long parsed;

    errno = 0;
    parsed = strtol(value, &end, 0);
    if (errno != 0 || end == value || *end != '\0' || parsed < 0 || parsed > 0xffff) {
        return -1;
    }

    *out = (int)parsed;
    return 0;
}

static void print_timestamp(FILE *stream) {
    struct timeval tv;
    struct tm tm;

    gettimeofday(&tv, 0);
    gmtime_r(&tv.tv_sec, &tm);
    fprintf(stream, "%04d-%02d-%02dT%02d:%02d:%02d.%03ldZ",
        tm.tm_year + 1900,
        tm.tm_mon + 1,
        tm.tm_mday,
        tm.tm_hour,
        tm.tm_min,
        tm.tm_sec,
        (long)(tv.tv_usec / 1000));
}

static void print_sanitized(FILE *stream, const uint8_t *bytes, CFIndex length) {
    CFIndex i;

    for (i = 0; i < length; i++) {
        unsigned char value = bytes[i];
        if (value == 0) {
            break;
        }
        fputc(isprint(value) ? value : '.', stream);
    }
}

static void print_hex(FILE *stream, const uint8_t *bytes, CFIndex length) {
    CFIndex i;

    for (i = 0; i < length; i++) {
        fprintf(stream, "%02x", bytes[i]);
    }
}

static CFNumberRef cf_number_int(int value) {
    return CFNumberCreate(kCFAllocatorDefault, kCFNumberIntType, &value);
}

static CFMutableDictionaryRef create_match_dictionary(int vendor_id, int product_id) {
    CFMutableDictionaryRef dict;
    CFNumberRef vendor;
    CFNumberRef product;

    dict = CFDictionaryCreateMutable(
        kCFAllocatorDefault,
        0,
        &kCFTypeDictionaryKeyCallBacks,
        &kCFTypeDictionaryValueCallBacks);
    if (dict == 0) {
        return 0;
    }

    vendor = cf_number_int(vendor_id);
    product = cf_number_int(product_id);
    if (vendor == 0 || product == 0) {
        if (vendor != 0) {
            CFRelease(vendor);
        }
        if (product != 0) {
            CFRelease(product);
        }
        CFRelease(dict);
        return 0;
    }

    CFDictionarySetValue(dict, CFSTR(kIOHIDVendorIDKey), vendor);
    CFDictionarySetValue(dict, CFSTR(kIOHIDProductIDKey), product);
    CFRelease(vendor);
    CFRelease(product);
    return dict;
}

static void copy_string_property(IOHIDDeviceRef device, CFStringRef key, char *buffer, size_t buffer_size) {
    CFTypeRef value;

    if (buffer_size == 0) {
        return;
    }
    buffer[0] = '\0';
    value = IOHIDDeviceGetProperty(device, key);
    if (value == 0 || CFGetTypeID(value) != CFStringGetTypeID()) {
        return;
    }
    if (!CFStringGetCString((CFStringRef)value, buffer, buffer_size, kCFStringEncodingUTF8)) {
        buffer[0] = '\0';
    }
}

static int open_matching_device(
    int vendor_id,
    int product_id,
    IOHIDManagerRef *manager_out,
    IOHIDDeviceRef *device_out) {
    IOHIDManagerRef manager;
    CFMutableDictionaryRef match;
    CFSetRef devices;
    CFIndex count;
    IOHIDDeviceRef *device_refs;
    int i;

    *manager_out = 0;
    *device_out = 0;

    match = create_match_dictionary(vendor_id, product_id);
    if (match == 0) {
        return -1;
    }

    manager = IOHIDManagerCreate(kCFAllocatorDefault, kIOHIDOptionsTypeNone);
    if (manager == 0) {
        CFRelease(match);
        return -1;
    }

    IOHIDManagerSetDeviceMatching(manager, match);
    CFRelease(match);
    IOHIDManagerScheduleWithRunLoop(manager, CFRunLoopGetCurrent(), kCFRunLoopDefaultMode);
    if (IOHIDManagerOpen(manager, kIOHIDOptionsTypeNone) != kIOReturnSuccess) {
        IOHIDManagerUnscheduleFromRunLoop(manager, CFRunLoopGetCurrent(), kCFRunLoopDefaultMode);
        CFRelease(manager);
        return -1;
    }

    CFRunLoopRunInMode(kCFRunLoopDefaultMode, 0.05, false);
    devices = IOHIDManagerCopyDevices(manager);
    if (devices == 0) {
        IOHIDManagerClose(manager, kIOHIDOptionsTypeNone);
        IOHIDManagerUnscheduleFromRunLoop(manager, CFRunLoopGetCurrent(), kCFRunLoopDefaultMode);
        CFRelease(manager);
        return 0;
    }

    count = CFSetGetCount(devices);
    if (count <= 0) {
        CFRelease(devices);
        IOHIDManagerClose(manager, kIOHIDOptionsTypeNone);
        IOHIDManagerUnscheduleFromRunLoop(manager, CFRunLoopGetCurrent(), kCFRunLoopDefaultMode);
        CFRelease(manager);
        return 0;
    }

    device_refs = calloc((size_t)count, sizeof(*device_refs));
    if (device_refs == 0) {
        CFRelease(devices);
        IOHIDManagerClose(manager, kIOHIDOptionsTypeNone);
        IOHIDManagerUnscheduleFromRunLoop(manager, CFRunLoopGetCurrent(), kCFRunLoopDefaultMode);
        CFRelease(manager);
        return -1;
    }

    CFSetGetValues(devices, (const void **)device_refs);
    for (i = 0; i < count; i++) {
        IOHIDDeviceRef device = device_refs[i];
        CFRetain(device);
        if (IOHIDDeviceOpen(device, kIOHIDOptionsTypeNone) == kIOReturnSuccess) {
            *manager_out = manager;
            *device_out = device;
            free(device_refs);
            CFRelease(devices);
            return 1;
        }
        CFRelease(device);
    }

    free(device_refs);
    CFRelease(devices);
    IOHIDManagerClose(manager, kIOHIDOptionsTypeNone);
    IOHIDManagerUnscheduleFromRunLoop(manager, CFRunLoopGetCurrent(), kCFRunLoopDefaultMode);
    CFRelease(manager);
    return 0;
}

static uint8_t command_code(const char *command) {
    if (command == 0 || command[0] == '\0') {
        return 0;
    }
    if (strcmp(command, "status") == 0) {
        return 1;
    }
    if (strcmp(command, "reboot") == 0) {
        return 2;
    }
    if (strcmp(command, "panic") == 0) {
        return 3;
    }
    return 0x7f;
}

static void send_command(IOHIDDeviceRef device, uint8_t seq, const char *command) {
    uint8_t report[64];
    IOReturn result;
    size_t length;
    size_t copy_length;

    memset(report, 0, sizeof(report));
    report[0] = 'E';
    report[1] = 'X';
    report[2] = 'P';
    report[3] = 'O';
    report[4] = seq;
    report[5] = command_code(command);

    length = strlen(command);
    copy_length = length;
    if (copy_length > sizeof(report) - 7) {
        copy_length = sizeof(report) - 7;
    }
    memcpy(report + 6, command, copy_length);

    result = IOHIDDeviceSetReport(device, kIOHIDReportTypeOutput, 0, report, sizeof(report));
    print_timestamp(stdout);
    fprintf(stdout, "\tevent=send_report\tseq=%u\tcommand=%s\tresult=0x%08x\n",
        (unsigned int)seq, command, result);
    fflush(stdout);
}

static void input_report_callback(
    void *context,
    IOReturn result,
    void *sender,
    IOHIDReportType type,
    uint32_t report_id,
    uint8_t *report,
    CFIndex report_length) {
    struct app_context *app = (struct app_context *)context;

    (void)sender;
    app->input_reports++;
    if (app->input_bin != 0 && report_length > 0) {
        fwrite(report, 1, (size_t)report_length, app->input_bin);
        fflush(app->input_bin);
    }

    print_timestamp(stdout);
    fprintf(stdout,
        "\tevent=input_report\tresult=0x%08x\ttype=%ld\treport_id=%u\tbytes=%ld\thex=",
        result,
        (long)type,
        (unsigned int)report_id,
        (long)report_length);
    print_hex(stdout, report, report_length);
    fprintf(stdout, "\tascii=");
    print_sanitized(stdout, report, report_length);
    fprintf(stdout, "\n");
    fflush(stdout);
}

int main(int argc, char **argv) {
    static const struct option options[] = {
        {"vendor-id", required_argument, 0, 'v'},
        {"product-id", required_argument, 0, 'p'},
        {"wait-seconds", required_argument, 0, 'w'},
        {"capture-seconds", required_argument, 0, 'c'},
        {"first-command", required_argument, 0, 'f'},
        {"first-delay", required_argument, 0, 'd'},
        {"final-command", required_argument, 0, 'F'},
        {"final-delay", required_argument, 0, 'D'},
        {"input-bin", required_argument, 0, 'b'},
        {"help", no_argument, 0, 'h'},
        {0, 0, 0, 0},
    };
    struct app_config config = {
        .vendor_id = 0x1d6b,
        .product_id = 0x0106,
        .wait_seconds = 120,
        .capture_seconds = 45,
        .first_delay_seconds = 1,
        .final_delay_seconds = 0,
        .first_command = "status",
        .final_command = "",
        .input_bin_path = 0,
    };
    struct app_context context;
    IOHIDManagerRef manager = 0;
    IOHIDDeviceRef device = 0;
    uint8_t input_buffer[64];
    time_t wait_start;
    time_t capture_start;
    int found = 0;
    int first_sent = 0;
    int final_sent = 0;
    int opt;
    char manufacturer[128];
    char product[128];

    while ((opt = getopt_long(argc, argv, "v:p:w:c:f:d:F:D:b:h", options, 0)) != -1) {
        switch (opt) {
            case 'v':
                if (parse_int(optarg, &config.vendor_id) != 0) {
                    fprintf(stderr, "invalid vendor id: %s\n", optarg);
                    return 2;
                }
                break;
            case 'p':
                if (parse_int(optarg, &config.product_id) != 0) {
                    fprintf(stderr, "invalid product id: %s\n", optarg);
                    return 2;
                }
                break;
            case 'w':
                if (parse_int(optarg, &config.wait_seconds) != 0) {
                    fprintf(stderr, "invalid wait seconds: %s\n", optarg);
                    return 2;
                }
                break;
            case 'c':
                if (parse_int(optarg, &config.capture_seconds) != 0) {
                    fprintf(stderr, "invalid capture seconds: %s\n", optarg);
                    return 2;
                }
                break;
            case 'f':
                config.first_command = optarg;
                break;
            case 'd':
                if (parse_int(optarg, &config.first_delay_seconds) != 0) {
                    fprintf(stderr, "invalid first delay: %s\n", optarg);
                    return 2;
                }
                break;
            case 'F':
                config.final_command = optarg;
                break;
            case 'D':
                if (parse_int(optarg, &config.final_delay_seconds) != 0) {
                    fprintf(stderr, "invalid final delay: %s\n", optarg);
                    return 2;
                }
                break;
            case 'b':
                config.input_bin_path = optarg;
                break;
            case 'h':
                usage(argv[0]);
                return 0;
            default:
                usage(argv[0]);
                return 2;
        }
    }

    memset(&context, 0, sizeof(context));
    if (config.input_bin_path != 0 && config.input_bin_path[0] != '\0') {
        context.input_bin = fopen(config.input_bin_path, "ab");
        if (context.input_bin == 0) {
            perror("fopen input-bin");
            return 2;
        }
    }

    print_timestamp(stdout);
    fprintf(stdout, "\tevent=wait_start\tvendor_id=0x%04x\tproduct_id=0x%04x\twait_seconds=%d\n",
        config.vendor_id, config.product_id, config.wait_seconds);
    fflush(stdout);

    wait_start = time(0);
    while ((int)(time(0) - wait_start) <= config.wait_seconds) {
        found = open_matching_device(config.vendor_id, config.product_id, &manager, &device);
        if (found != 0) {
            break;
        }
        sleep(1);
    }

    if (found < 0) {
        print_timestamp(stdout);
        fprintf(stdout, "\tevent=device_open_error\n");
        return 3;
    }
    if (found == 0 || device == 0 || manager == 0) {
        print_timestamp(stdout);
        fprintf(stdout, "\tevent=device_not_found\n");
        return 4;
    }

    copy_string_property(device, CFSTR(kIOHIDManufacturerKey), manufacturer, sizeof(manufacturer));
    copy_string_property(device, CFSTR(kIOHIDProductKey), product, sizeof(product));
    print_timestamp(stdout);
    fprintf(stdout, "\tevent=device_found\tmanufacturer=%s\tproduct=%s\n",
        manufacturer[0] == '\0' ? "-" : manufacturer,
        product[0] == '\0' ? "-" : product);
    fflush(stdout);

    IOHIDDeviceScheduleWithRunLoop(device, CFRunLoopGetCurrent(), kCFRunLoopDefaultMode);
    IOHIDDeviceRegisterInputReportCallback(
        device,
        input_buffer,
        sizeof(input_buffer),
        input_report_callback,
        &context);

    capture_start = time(0);
    while ((int)(time(0) - capture_start) <= config.capture_seconds) {
        int elapsed = (int)(time(0) - capture_start);

        if (!first_sent &&
                config.first_command != 0 &&
                config.first_command[0] != '\0' &&
                elapsed >= config.first_delay_seconds) {
            send_command(device, 1, config.first_command);
            first_sent = 1;
        }

        if (!final_sent &&
                config.final_command != 0 &&
                config.final_command[0] != '\0' &&
                elapsed >= config.final_delay_seconds) {
            send_command(device, 2, config.final_command);
            final_sent = 1;
        }

        CFRunLoopRunInMode(kCFRunLoopDefaultMode, 0.1, false);
    }

    print_timestamp(stdout);
    fprintf(stdout, "\tevent=capture_done\tinput_reports=%d\n", context.input_reports);
    fflush(stdout);

    IOHIDDeviceUnscheduleFromRunLoop(device, CFRunLoopGetCurrent(), kCFRunLoopDefaultMode);
    IOHIDDeviceClose(device, kIOHIDOptionsTypeNone);
    CFRelease(device);
    IOHIDManagerClose(manager, kIOHIDOptionsTypeNone);
    IOHIDManagerUnscheduleFromRunLoop(manager, CFRunLoopGetCurrent(), kCFRunLoopDefaultMode);
    CFRelease(manager);
    if (context.input_bin != 0) {
        fclose(context.input_bin);
    }
    return 0;
}
