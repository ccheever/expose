// @ref LLP 0129#headless-analyzer-helper - correlate parsed Dell HID element values with Cynthion pcaps.
// Monitor IOHID element values from a selected macOS HID keyboard interface.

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
    uint64_t value_count;
    uint64_t printed_count;
    uint64_t nonzero_count;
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

static void input_value_callback(
    void *context,
    IOReturn result,
    void *sender,
    IOHIDValueRef value
) {
    (void)sender;
    MonitorContext *monitor = (MonitorContext *)context;
    monitor->value_count++;

    IOHIDElementRef element = IOHIDValueGetElement(value);
    long integer_value = IOHIDValueGetIntegerValue(value);
    int nonzero = integer_value != 0;
    if (nonzero) {
        monitor->nonzero_count++;
    }
    if (monitor->nonzero_only && !nonzero) {
        return;
    }
    monitor->printed_count++;

    struct timeval tv;
    gettimeofday(&tv, NULL);
    printf(
        "value=%" PRIu64 " time=%lld.%06d result=0x%x cookie=%ld type=%ld report_id=%ld usage_page=%ld usage=%ld logical=%ld nonzero=%s\n",
        monitor->value_count,
        (long long)tv.tv_sec,
        tv.tv_usec,
        result,
        (long)IOHIDElementGetCookie(element),
        (long)IOHIDElementGetType(element),
        (long)IOHIDElementGetReportID(element),
        (long)IOHIDElementGetUsagePage(element),
        (long)IOHIDElementGetUsage(element),
        integer_value,
        nonzero ? "yes" : "no");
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

    if (timeout_s <= 0) {
        fprintf(stderr, "timeout must be positive\n");
        return 2;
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
    printf(
        "selected vendor=0x%lx product=0x%lx location=0x%lx usage_page=%ld usage=%ld timeout_s=%ld\n",
        vendor, product, selected_location, selected_usage_page, selected_usage, timeout_s);
    fflush(stdout);

    IOReturn device_open = IOHIDDeviceOpen(selected, kIOHIDOptionsTypeNone);
    if (device_open != kIOReturnSuccess) {
        fprintf(stderr, "IOHIDDeviceOpen failed: 0x%x\n", device_open);
        return 1;
    }

    MonitorContext context = {
        .value_count = 0,
        .printed_count = 0,
        .nonzero_count = 0,
        .nonzero_only = nonzero_only,
    };
    IOHIDDeviceRegisterInputValueCallback(selected, input_value_callback, &context);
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

    printf("value_monitor_complete values=%" PRIu64 " printed=%" PRIu64 " nonzero=%" PRIu64 " nonzero_only=%s\n",
        context.value_count,
        context.printed_count,
        context.nonzero_count,
        context.nonzero_only ? "yes" : "no");
    IOHIDDeviceUnscheduleFromRunLoop(selected, CFRunLoopGetCurrent(), kCFRunLoopDefaultMode);
    IOHIDDeviceClose(selected, kIOHIDOptionsTypeNone);
    free(device_list);
    CFRelease(devices);
    CFRelease(vendor_num);
    CFRelease(product_num);
    CFRelease(match);
    CFRelease(manager);
    return 0;
}
