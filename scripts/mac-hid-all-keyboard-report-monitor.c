// @ref LLP 0129#headless-analyzer-helper - distinguish Dell/Cynthion input from other macOS keyboards.
// Monitor raw input reports from every macOS HID keyboard interface.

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
    uint64_t nonzero_count;
    int nonzero_only;
} AggregateContext;

typedef struct {
    AggregateContext *aggregate;
    uint64_t event_count;
    uint64_t printed_count;
    uint64_t nonzero_count;
    int index;
    long vendor;
    long product;
    long location;
    long usage_page;
    long usage;
    long max_input_report_size;
    char product_name[128];
    uint8_t *report_buffer;
    IOHIDDeviceRef device;
} DeviceContext;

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

static void device_string_property(IOHIDDeviceRef device, CFStringRef key, char *buffer, size_t buffer_size) {
    if (buffer_size == 0) {
        return;
    }
    buffer[0] = '\0';
    CFTypeRef value = IOHIDDeviceGetProperty(device, key);
    if (!value || CFGetTypeID(value) != CFStringGetTypeID()) {
        snprintf(buffer, buffer_size, "unknown");
        return;
    }
    if (!CFStringGetCString((CFStringRef)value, buffer, (CFIndex)buffer_size, kCFStringEncodingUTF8)) {
        snprintf(buffer, buffer_size, "unprintable");
    }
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
    DeviceContext *device = (DeviceContext *)context;
    AggregateContext *aggregate = device->aggregate;
    device->event_count++;
    aggregate->event_count++;

    int nonzero = report_has_nonzero(report, report_length);
    if (nonzero) {
        device->nonzero_count++;
        aggregate->nonzero_count++;
    }
    if (aggregate->nonzero_only && !nonzero) {
        return;
    }

    device->printed_count++;
    aggregate->printed_count++;

    struct timeval tv;
    gettimeofday(&tv, NULL);
    printf(
        "event=%" PRIu64 " device_event=%" PRIu64 " time=%lld.%06d result=0x%x type=%d report_id=%u "
        "index=%d vendor=0x%lx product=0x%lx location=0x%lx usage_page=%ld usage=%ld name=\"%s\" "
        "len=%ld nonzero=%s data=",
        aggregate->event_count,
        device->event_count,
        (long long)tv.tv_sec,
        tv.tv_usec,
        result,
        (int)type,
        report_id,
        device->index,
        device->vendor,
        device->product,
        device->location,
        device->usage_page,
        device->usage,
        device->product_name,
        (long)report_length,
        nonzero ? "yes" : "no");
    for (CFIndex i = 0; i < report_length; i++) {
        printf("%02x", report[i]);
    }
    printf("\n");
    fflush(stdout);
}

static int is_keyboard_device(IOHIDDeviceRef device) {
    long usage_page = device_long_property(device, CFSTR(kIOHIDPrimaryUsagePageKey), -1);
    long usage = device_long_property(device, CFSTR(kIOHIDPrimaryUsageKey), -1);
    return usage_page == 1 && usage == 6;
}

static void usage(const char *argv0) {
    fprintf(stderr,
        "Usage: %s [--timeout 30] [--nonzero-only]\n",
        argv0);
}

int main(int argc, char **argv) {
    long timeout_s = 30;
    int nonzero_only = 0;

    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--timeout") && i + 1 < argc) {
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
    CFNumberRef usage_page_num = cf_number(1);
    CFNumberRef usage_num = cf_number(6);
    CFDictionarySetValue(match, CFSTR(kIOHIDDeviceUsagePageKey), usage_page_num);
    CFDictionarySetValue(match, CFSTR(kIOHIDDeviceUsageKey), usage_num);
    IOHIDManagerSetDeviceMatching(manager, match);

    IOReturn open_result = IOHIDManagerOpen(manager, kIOHIDOptionsTypeNone);
    if (open_result != kIOReturnSuccess) {
        fprintf(stderr, "IOHIDManagerOpen failed: 0x%x\n", open_result);
        return 1;
    }

    CFSetRef devices = IOHIDManagerCopyDevices(manager);
    if (!devices || CFSetGetCount(devices) == 0) {
        fprintf(stderr, "no keyboard HID devices found\n");
        return 1;
    }

    CFIndex count = CFSetGetCount(devices);
    IOHIDDeviceRef *device_list = calloc((size_t)count, sizeof(*device_list));
    DeviceContext *contexts = calloc((size_t)count, sizeof(*contexts));
    if (!device_list || !contexts) {
        fprintf(stderr, "calloc failed\n");
        return 1;
    }
    CFSetGetValues(devices, (const void **)device_list);

    AggregateContext aggregate = {
        .event_count = 0,
        .printed_count = 0,
        .nonzero_count = 0,
        .nonzero_only = nonzero_only,
    };

    int registered_count = 0;
    for (CFIndex i = 0; i < count; i++) {
        IOHIDDeviceRef device = device_list[i];
        if (!is_keyboard_device(device)) {
            continue;
        }

        DeviceContext *context = &contexts[registered_count];
        context->aggregate = &aggregate;
        context->index = registered_count;
        context->vendor = device_long_property(device, CFSTR(kIOHIDVendorIDKey), -1);
        context->product = device_long_property(device, CFSTR(kIOHIDProductIDKey), -1);
        context->location = device_long_property(device, CFSTR(kIOHIDLocationIDKey), -1);
        context->usage_page = device_long_property(device, CFSTR(kIOHIDPrimaryUsagePageKey), -1);
        context->usage = device_long_property(device, CFSTR(kIOHIDPrimaryUsageKey), -1);
        context->max_input_report_size = device_long_property(device, CFSTR(kIOHIDMaxInputReportSizeKey), 8);
        if (context->max_input_report_size <= 0 || context->max_input_report_size > 4096) {
            context->max_input_report_size = 8;
        }
        device_string_property(device, CFSTR(kIOHIDProductKey), context->product_name, sizeof(context->product_name));
        context->report_buffer = calloc((size_t)context->max_input_report_size, sizeof(*context->report_buffer));
        if (!context->report_buffer) {
            fprintf(stderr, "calloc report buffer failed\n");
            return 1;
        }
        context->device = device;

        IOReturn device_open = IOHIDDeviceOpen(device, kIOHIDOptionsTypeNone);
        if (device_open != kIOReturnSuccess) {
            fprintf(stderr,
                "device_open_failed index=%d vendor=0x%lx product=0x%lx location=0x%lx result=0x%x\n",
                context->index, context->vendor, context->product, context->location, device_open);
            free(context->report_buffer);
            context->report_buffer = NULL;
            continue;
        }

        printf(
            "selected index=%d vendor=0x%lx product=0x%lx location=0x%lx usage_page=%ld usage=%ld "
            "max_input_report_size=%ld name=\"%s\"\n",
            context->index,
            context->vendor,
            context->product,
            context->location,
            context->usage_page,
            context->usage,
            context->max_input_report_size,
            context->product_name);

        IOHIDDeviceRegisterInputReportCallback(
            device,
            context->report_buffer,
            context->max_input_report_size,
            input_report_callback,
            context);
        IOHIDDeviceScheduleWithRunLoop(device, CFRunLoopGetCurrent(), kCFRunLoopDefaultMode);
        registered_count++;
    }

    if (registered_count == 0) {
        fprintf(stderr, "no keyboard HID devices could be opened\n");
        return 1;
    }

    printf("all_keyboard_report_monitor_start devices=%d timeout_s=%ld nonzero_only=%s\n",
        registered_count, timeout_s, nonzero_only ? "yes" : "no");
    fflush(stdout);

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

    printf("all_keyboard_report_monitor_complete devices=%d events=%" PRIu64 " printed=%" PRIu64 " nonzero=%" PRIu64 " nonzero_only=%s\n",
        registered_count,
        aggregate.event_count,
        aggregate.printed_count,
        aggregate.nonzero_count,
        aggregate.nonzero_only ? "yes" : "no");
    for (int i = 0; i < registered_count; i++) {
        DeviceContext *context = &contexts[i];
        printf(
            "device_summary index=%d vendor=0x%lx product=0x%lx location=0x%lx usage_page=%ld usage=%ld "
            "events=%" PRIu64 " printed=%" PRIu64 " nonzero=%" PRIu64 " name=\"%s\"\n",
            context->index,
            context->vendor,
            context->product,
            context->location,
            context->usage_page,
            context->usage,
            context->event_count,
            context->printed_count,
            context->nonzero_count,
            context->product_name);
    }

    for (int i = 0; i < registered_count; i++) {
        DeviceContext *context = &contexts[i];
        IOHIDDeviceUnscheduleFromRunLoop(context->device, CFRunLoopGetCurrent(), kCFRunLoopDefaultMode);
        IOHIDDeviceClose(context->device, kIOHIDOptionsTypeNone);
        free(context->report_buffer);
    }
    free(contexts);
    free(device_list);
    CFRelease(devices);
    CFRelease(usage_page_num);
    CFRelease(usage_num);
    CFRelease(match);
    CFRelease(manager);
    return 0;
}
