// @ref LLP 0129#headless-analyzer-helper - generate a known host-to-keyboard HID output report for Cynthion capture.
// Send a one-byte keyboard LED output report to a macOS HID keyboard.

#include <CoreFoundation/CoreFoundation.h>
#include <IOKit/hid/IOHIDKeys.h>
#include <IOKit/hid/IOHIDManager.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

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

static void usage(const char *argv0) {
    fprintf(stderr,
        "Usage: %s [--vendor 0x413c] [--product 0x2113] [--location 0x100000] [--value 0x02] [--restore 0x00] [--delay-ms 300]\n",
        argv0);
}

int main(int argc, char **argv) {
    long vendor = 0x413c;
    long product = 0x2113;
    long location = -1;
    long value = 0x02;
    long restore = 0x00;
    long delay_ms = 300;

    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--vendor") && i + 1 < argc) {
            vendor = parse_long(argv[++i], "vendor");
        } else if (!strcmp(argv[i], "--product") && i + 1 < argc) {
            product = parse_long(argv[++i], "product");
        } else if (!strcmp(argv[i], "--location") && i + 1 < argc) {
            location = parse_long(argv[++i], "location");
        } else if (!strcmp(argv[i], "--value") && i + 1 < argc) {
            value = parse_long(argv[++i], "value");
        } else if (!strcmp(argv[i], "--restore") && i + 1 < argc) {
            restore = parse_long(argv[++i], "restore");
        } else if (!strcmp(argv[i], "--delay-ms") && i + 1 < argc) {
            delay_ms = parse_long(argv[++i], "delay-ms");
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
    if (!selected && count == 1) {
        selected = device_list[0];
    }
    if (!selected) {
        fprintf(stderr, "no matching keyboard interface; devices=%ld location_filter=0x%lx\n", count, location);
        return 1;
    }

    long selected_location = device_long_property(selected, CFSTR(kIOHIDLocationIDKey), -1);
    long selected_usage_page = device_long_property(selected, CFSTR(kIOHIDPrimaryUsagePageKey), -1);
    long selected_usage = device_long_property(selected, CFSTR(kIOHIDPrimaryUsageKey), -1);
    printf("selected vendor=0x%lx product=0x%lx location=0x%lx usage_page=%ld usage=%ld\n",
        vendor, product, selected_location, selected_usage_page, selected_usage);

    IOReturn device_open = IOHIDDeviceOpen(selected, kIOHIDOptionsTypeNone);
    if (device_open != kIOReturnSuccess) {
        fprintf(stderr, "IOHIDDeviceOpen failed: 0x%x\n", device_open);
        return 1;
    }

    uint8_t report = (uint8_t)value;
    IOReturn set_result = IOHIDDeviceSetReport(selected, kIOHIDReportTypeOutput, 0, &report, sizeof(report));
    printf("set_report value=0x%02x result=0x%x\n", report, set_result);
    if (set_result != kIOReturnSuccess) {
        return 1;
    }

    if (delay_ms >= 0) {
        usleep((useconds_t)delay_ms * 1000);
        report = (uint8_t)restore;
        set_result = IOHIDDeviceSetReport(selected, kIOHIDReportTypeOutput, 0, &report, sizeof(report));
        printf("restore_report value=0x%02x result=0x%x\n", report, set_result);
        if (set_result != kIOReturnSuccess) {
            return 1;
        }
    }

    IOHIDDeviceClose(selected, kIOHIDOptionsTypeNone);
    free(device_list);
    CFRelease(devices);
    CFRelease(vendor_num);
    CFRelease(product_num);
    CFRelease(match);
    CFRelease(manager);
    return 0;
}
