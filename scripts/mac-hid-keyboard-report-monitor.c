// @ref LLP 0129#headless-analyzer-helper - correlate macOS host-side HID reports with Cynthion pcaps.
// Monitor raw input reports from a selected macOS HID keyboard interface.

#include <CoreFoundation/CoreFoundation.h>
#include <IOKit/hid/IOHIDKeys.h>
#include <IOKit/hid/IOHIDManager.h>
#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/time.h>

typedef struct {
    uint64_t event_count;
    uint64_t printed_count;
    int nonzero_only;
} MonitorContext;

static CFNumberRef cf_number(long value) {
    return CFNumberCreate(kCFAllocatorDefault, kCFNumberLongType, &value);
}

static long parse_long(const char *text, const char *name) {
    char *end = NULL;
    errno = 0;
    long value = strtol(text, &end, 0);
    if (errno || end == text || *end != '\0') {
        fprintf(stderr, "invalid %s: %s\n", name, text);
        exit(2);
    }
    return value;
}

static long device_long_property(IOHIDDeviceRef device, CFStringRef key, long default_value) {
    CFTypeRef value = IOHIDDeviceGetProperty(device, key);
    if (!value || CFGetTypeID(value) != CFNumberGetTypeID()) {
        return default_value;
    }
    long result = default_value;
    CFNumberGetValue((CFNumberRef)value, kCFNumberLongType, &result);
    return result;
}

static int report_has_nonzero(const uint8_t *report, CFIndex report_length) {
    for (CFIndex i = 0; i < report_length; i++) {
        if (report[i] != 0) {
            return 1;
        }
    }
    return 0;
}

static void input_report_callback(
    void *context,
    IOReturn result,
    void *sender,
    IOHIDReportType type,
    uint32_t report_id,
    uint8_t *report,
    CFIndex report_length
) {
    (void)sender;
    MonitorContext *monitor = (MonitorContext *)context;
    monitor->event_count++;
    int nonzero = report_has_nonzero(report, report_length);
    if (monitor->nonzero_only && !nonzero) {
        return;
    }
    monitor->printed_count++;

    struct timeval tv;
    gettimeofday(&tv, NULL);
    printf(
        "event=%" PRIu64 " time=%lld.%06d result=0x%x type=%d report_id=%u len=%ld nonzero=%s data=",
        monitor->event_count,
        (long long)tv.tv_sec,
        tv.tv_usec,
        result,
        (int)type,
        report_id,
        (long)report_length,
        nonzero ? "yes" : "no");
    for (CFIndex i = 0; i < report_length; i++) {
        printf("%02x", report[i]);
    }
    printf("\n");
    fflush(stdout);
}

static void usage(const char *argv0) {
    fprintf(stderr,
        "Usage: %s [--vendor 0x413c] [--product 0x2113] [--location 0x100000] [--timeout 30] [--nonzero-only]\n",
        argv0);
}

int main(int argc, char **argv) {
    long vendor = 0x413c;
    long product = 0x2113;
    long location = -1;
    long timeout_s = 30;
    int nonzero_only = 0;

    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--vendor") && i + 1 < argc) {
            vendor = parse_long(argv[++i], "vendor");
        } else if (!strcmp(argv[i], "--product") && i + 1 < argc) {
            product = parse_long(argv[++i], "product");
        } else if (!strcmp(argv[i], "--location") && i + 1 < argc) {
            location = parse_long(argv[++i], "location");
        } else if (!strcmp(argv[i], "--timeout") && i + 1 < argc) {
            timeout_s = parse_long(argv[++i], "timeout");
        } else if (!strcmp(argv[i], "--nonzero-only")) {
            nonzero_only = 1;
        } else if (!strcmp(argv[i], "--help") || !strcmp(argv[i], "-h")) {
            usage(argv[0]);
            return 0;
        } else {
            usage(argv[0]);
            return 2;
        }
    }

    IOHIDManagerRef manager = IOHIDManagerCreate(kCFAllocatorDefault, kIOHIDOptionsTypeNone);
    if (!manager) {
        fprintf(stderr, "IOHIDManagerCreate failed\n");
        return 1;
    }

    CFMutableDictionaryRef match = CFDictionaryCreateMutable(
        kCFAllocatorDefault, 0,
        &kCFTypeDictionaryKeyCallBacks,
        &kCFTypeDictionaryValueCallBacks);
    CFNumberRef vendor_num = cf_number(vendor);
    CFNumberRef product_num = cf_number(product);
    CFDictionarySetValue(match, CFSTR(kIOHIDVendorIDKey), vendor_num);
    CFDictionarySetValue(match, CFSTR(kIOHIDProductIDKey), product_num);
    IOHIDManagerSetDeviceMatching(manager, match);

    IOReturn open_result = IOHIDManagerOpen(manager, kIOHIDOptionsTypeNone);
    if (open_result != kIOReturnSuccess) {
        fprintf(stderr, "IOHIDManagerOpen failed: 0x%x\n", open_result);
        return 1;
    }

    CFSetRef devices = IOHIDManagerCopyDevices(manager);
    if (!devices || CFSetGetCount(devices) == 0) {
        fprintf(stderr, "no matching HID devices for vendor=0x%lx product=0x%lx\n", vendor, product);
        return 1;
    }

    CFIndex count = CFSetGetCount(devices);
    IOHIDDeviceRef *device_list = calloc((size_t)count, sizeof(*device_list));
    if (!device_list) {
        fprintf(stderr, "calloc failed\n");
        return 1;
    }
    CFSetGetValues(devices, (const void **)device_list);

    IOHIDDeviceRef selected = NULL;
    for (CFIndex i = 0; i < count; i++) {
        long device_location = device_long_property(device_list[i], CFSTR(kIOHIDLocationIDKey), -1);
        long usage_page = device_long_property(device_list[i], CFSTR(kIOHIDPrimaryUsagePageKey), -1);
        long usage = device_long_property(device_list[i], CFSTR(kIOHIDPrimaryUsageKey), -1);
        if (location >= 0 && device_location != location) {
            continue;
        }
        if (usage_page == 1 && usage == 6) {
            selected = device_list[i];
            break;
        }
    }
    if (!selected) {
        fprintf(stderr, "no matching keyboard interface; devices=%ld location_filter=0x%lx\n", count, location);
        return 1;
    }

    long selected_location = device_long_property(selected, CFSTR(kIOHIDLocationIDKey), -1);
    long selected_usage_page = device_long_property(selected, CFSTR(kIOHIDPrimaryUsagePageKey), -1);
    long selected_usage = device_long_property(selected, CFSTR(kIOHIDPrimaryUsageKey), -1);
    long max_input_report_size = device_long_property(selected, CFSTR(kIOHIDMaxInputReportSizeKey), 8);
    if (max_input_report_size <= 0 || max_input_report_size > 4096) {
        max_input_report_size = 8;
    }

    printf(
        "selected vendor=0x%lx product=0x%lx location=0x%lx usage_page=%ld usage=%ld max_input_report_size=%ld timeout_s=%ld\n",
        vendor, product, selected_location, selected_usage_page, selected_usage, max_input_report_size, timeout_s);
    fflush(stdout);

    IOReturn device_open = IOHIDDeviceOpen(selected, kIOHIDOptionsTypeNone);
    if (device_open != kIOReturnSuccess) {
        fprintf(stderr, "IOHIDDeviceOpen failed: 0x%x\n", device_open);
        return 1;
    }

    uint8_t *report_buffer = calloc((size_t)max_input_report_size, sizeof(*report_buffer));
    if (!report_buffer) {
        fprintf(stderr, "calloc report buffer failed\n");
        return 1;
    }

    MonitorContext context = {.event_count = 0, .printed_count = 0, .nonzero_only = nonzero_only};
    IOHIDDeviceRegisterInputReportCallback(
        selected,
        report_buffer,
        max_input_report_size,
        input_report_callback,
        &context);
    IOHIDDeviceScheduleWithRunLoop(selected, CFRunLoopGetCurrent(), kCFRunLoopDefaultMode);

    struct timeval start;
    gettimeofday(&start, NULL);
    while (1) {
        CFRunLoopRunInMode(kCFRunLoopDefaultMode, 0.1, true);
        struct timeval now;
        gettimeofday(&now, NULL);
        long elapsed = (long)(now.tv_sec - start.tv_sec);
        if (elapsed >= timeout_s) {
            break;
        }
    }

    printf("monitor_complete events=%" PRIu64 " printed=%" PRIu64 " nonzero_only=%s\n",
        context.event_count,
        context.printed_count,
        context.nonzero_only ? "yes" : "no");
    IOHIDDeviceUnscheduleFromRunLoop(selected, CFRunLoopGetCurrent(), kCFRunLoopDefaultMode);
    IOHIDDeviceClose(selected, kIOHIDOptionsTypeNone);
    free(report_buffer);
    free(device_list);
    CFRelease(devices);
    CFRelease(vendor_num);
    CFRelease(product_num);
    CFRelease(match);
    CFRelease(manager);
    return 0;
}
