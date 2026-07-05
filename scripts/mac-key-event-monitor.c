// @ref LLP 0129#headless-analyzer-helper - correlate operator keypress timing with Cynthion captures.
// Monitor macOS keyboard events during an attended capture window.

#include <ApplicationServices/ApplicationServices.h>
#include <CoreFoundation/CoreFoundation.h>
#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/time.h>

typedef struct {
    uint64_t event_count;
    uint64_t printed_count;
    int keydown_only;
} MonitorContext;

typedef struct {
    CGEventTapLocation location;
    const char *name;
} TapChoice;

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

static const char *event_type_name(CGEventType type) {
    switch (type) {
        case kCGEventKeyDown:
            return "keydown";
        case kCGEventKeyUp:
            return "keyup";
        case kCGEventFlagsChanged:
            return "flags";
        default:
            return "other";
    }
}

static CGEventRef keyboard_event_callback(
    CGEventTapProxy proxy,
    CGEventType type,
    CGEventRef event,
    void *user_info
) {
    (void)proxy;
    MonitorContext *context = (MonitorContext *)user_info;

    if (type == kCGEventTapDisabledByTimeout || type == kCGEventTapDisabledByUserInput) {
        return event;
    }
    if (type != kCGEventKeyDown && type != kCGEventKeyUp && type != kCGEventFlagsChanged) {
        return event;
    }

    context->event_count++;
    if (context->keydown_only && type != kCGEventKeyDown) {
        return event;
    }
    context->printed_count++;

    struct timeval tv;
    gettimeofday(&tv, NULL);
    int64_t keycode = CGEventGetIntegerValueField(event, kCGKeyboardEventKeycode);
    int64_t autorepeat = CGEventGetIntegerValueField(event, kCGKeyboardEventAutorepeat);
    CGEventFlags flags = CGEventGetFlags(event);

    printf(
        "event=%" PRIu64 " time=%lld.%06d type=%s keycode=%lld autorepeat=%lld flags=0x%llx\n",
        context->event_count,
        (long long)tv.tv_sec,
        tv.tv_usec,
        event_type_name(type),
        (long long)keycode,
        (long long)autorepeat,
        (unsigned long long)flags);
    fflush(stdout);
    return event;
}

static void usage(const char *argv0) {
    fprintf(stderr,
        "Usage: %s [--timeout 30] [--keydown-only] [--tap auto|hid|session|annotated]\n"
        "Requires macOS permission to monitor keyboard input for this terminal process.\n",
        argv0);
}

int main(int argc, char **argv) {
    long timeout_s = 30;
    int keydown_only = 0;
    const char *tap_arg = "auto";

    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--timeout") && i + 1 < argc) {
            timeout_s = parse_long(argv[++i], "timeout");
        } else if (!strcmp(argv[i], "--keydown-only")) {
            keydown_only = 1;
        } else if (!strcmp(argv[i], "--tap") && i + 1 < argc) {
            tap_arg = argv[++i];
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

    MonitorContext context = {.event_count = 0, .printed_count = 0, .keydown_only = keydown_only};
    CGEventMask mask =
        CGEventMaskBit(kCGEventKeyDown) |
        CGEventMaskBit(kCGEventKeyUp) |
        CGEventMaskBit(kCGEventFlagsChanged);

    TapChoice choices[3];
    size_t choice_count = 0;
    if (!strcmp(tap_arg, "auto")) {
        choices[choice_count++] = (TapChoice){kCGSessionEventTap, "session"};
        choices[choice_count++] = (TapChoice){kCGHIDEventTap, "hid"};
        choices[choice_count++] = (TapChoice){kCGAnnotatedSessionEventTap, "annotated"};
    } else if (!strcmp(tap_arg, "hid")) {
        choices[choice_count++] = (TapChoice){kCGHIDEventTap, "hid"};
    } else if (!strcmp(tap_arg, "session")) {
        choices[choice_count++] = (TapChoice){kCGSessionEventTap, "session"};
    } else if (!strcmp(tap_arg, "annotated")) {
        choices[choice_count++] = (TapChoice){kCGAnnotatedSessionEventTap, "annotated"};
    } else {
        usage(argv[0]);
        return 2;
    }

    const char *tap_name = NULL;
    CFMachPortRef tap = NULL;
    for (size_t i = 0; i < choice_count; i++) {
        tap = CGEventTapCreate(
            choices[i].location,
            kCGHeadInsertEventTap,
            kCGEventTapOptionListenOnly,
            mask,
            keyboard_event_callback,
            &context);
        if (tap) {
            tap_name = choices[i].name;
            break;
        }
    }
    if (!tap) {
        fprintf(stderr,
            "CGEventTapCreate failed; grant keyboard monitoring/Input Monitoring permission to this terminal process\n");
        return 1;
    }

    CFRunLoopSourceRef source = CFMachPortCreateRunLoopSource(kCFAllocatorDefault, tap, 0);
    if (!source) {
        fprintf(stderr, "CFMachPortCreateRunLoopSource failed\n");
        CFRelease(tap);
        return 1;
    }
    CFRunLoopAddSource(CFRunLoopGetCurrent(), source, kCFRunLoopDefaultMode);
    CGEventTapEnable(tap, true);

    printf("selected_tap=%s timeout_s=%ld keydown_only=%s\n",
        tap_name, timeout_s, keydown_only ? "yes" : "no");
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

    printf("event_monitor_complete events=%" PRIu64 " printed=%" PRIu64 " keydown_only=%s\n",
        context.event_count,
        context.printed_count,
        context.keydown_only ? "yes" : "no");

    CGEventTapEnable(tap, false);
    CFRunLoopRemoveSource(CFRunLoopGetCurrent(), source, kCFRunLoopDefaultMode);
    CFRelease(source);
    CFRelease(tap);
    return 0;
}
