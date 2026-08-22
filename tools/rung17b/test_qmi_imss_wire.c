#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "../../src/phase0/nothing-builtin-init/payload/expose-qmi-imss-wire.h"

static unsigned int failures;

#define CHECK(condition) do { \
    if (!(condition)) { \
        fprintf(stderr, "FAIL line=%d condition=%s\n", __LINE__, #condition); \
        failures++; \
    } \
} while (0)

static void test_builder(void) {
    uint8_t request[8] = { 0 };
    size_t length = 0;
    static const uint8_t expected[] = { 0x18, 0x01, 0x00, 0x01 };

    CHECK(expose_qmi_imss_build_registration_enabled(1, request,
        sizeof(request), &length) == 0);
    CHECK(length == sizeof(expected));
    CHECK(memcmp(request, expected, sizeof(expected)) == 0);
    CHECK(expose_qmi_imss_build_registration_enabled(0, request,
        sizeof(request), &length) != 0);
    CHECK(expose_qmi_imss_build_registration_enabled(2, request,
        sizeof(request), &length) != 0);
    CHECK(expose_qmi_imss_build_registration_enabled(1, request, 3,
        &length) != 0);
}

static void test_getter(void) {
    static const uint8_t enabled[] = {
        0x02, 0x09, 0x00, 0x90, 0x00, 0x0b, 0x00,
        0x02, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x19, 0x01, 0x00, 0x01,
    };
    static const uint8_t disabled[] = {
        0x02, 0x09, 0x00, 0x90, 0x00, 0x0b, 0x00,
        0x19, 0x01, 0x00, 0x00,
        0x02, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00,
    };
    uint8_t malformed[sizeof(enabled) + 4];
    uint8_t value = 0xff;

    CHECK(expose_qmi_imss_parse_registration_enabled(enabled,
        sizeof(enabled), &value) == 0 && value == 1);
    CHECK(expose_qmi_imss_parse_registration_enabled(disabled,
        sizeof(disabled), &value) == 0 && value == 0);

    memcpy(malformed, enabled, sizeof(enabled));
    malformed[sizeof(enabled) - 1] = 2;
    CHECK(expose_qmi_imss_parse_registration_enabled(malformed,
        sizeof(enabled), &value) != 0);

    memcpy(malformed, enabled, sizeof(enabled));
    malformed[14] = 0x18;
    CHECK(expose_qmi_imss_parse_registration_enabled(malformed,
        sizeof(enabled), &value) != 0);

    memcpy(malformed, enabled, sizeof(enabled));
    malformed[15] = 0x02;
    CHECK(expose_qmi_imss_parse_registration_enabled(malformed,
        sizeof(enabled), &value) != 0);

    memcpy(malformed, enabled, sizeof(enabled));
    malformed[16] = 0x01;
    CHECK(expose_qmi_imss_parse_registration_enabled(malformed,
        sizeof(enabled), &value) != 0);

    memcpy(malformed, enabled, sizeof(enabled));
    malformed[9] = 0x01;
    CHECK(expose_qmi_imss_parse_registration_enabled(malformed,
        sizeof(enabled), &value) != 0);

    memcpy(malformed, enabled, sizeof(enabled));
    malformed[3] = 0x8f;
    CHECK(expose_qmi_imss_parse_registration_enabled(malformed,
        sizeof(enabled), &value) != 0);

    memcpy(malformed, enabled, sizeof(enabled));
    malformed[sizeof(enabled) + 0] = 0x19;
    malformed[sizeof(enabled) + 1] = 0x01;
    malformed[sizeof(enabled) + 2] = 0x00;
    malformed[sizeof(enabled) + 3] = 0x01;
    malformed[5] = 0x0f;
    CHECK(expose_qmi_imss_parse_registration_enabled(malformed,
        sizeof(malformed), &value) != 0);
}

static void test_setter_response(void) {
    static const uint8_t success[] = {
        0x02, 0x0a, 0x00, 0x8f, 0x00, 0x07, 0x00,
        0x02, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00,
    };
    uint8_t malformed[sizeof(success) + 1];

    CHECK(expose_qmi_imss_set_response_is_success(success,
        sizeof(success)) == 0);
    memcpy(malformed, success, sizeof(success));
    malformed[9] = 1;
    CHECK(expose_qmi_imss_set_response_is_success(malformed,
        sizeof(success)) != 0);
    memcpy(malformed, success, sizeof(success));
    malformed[3] = 0x90;
    CHECK(expose_qmi_imss_set_response_is_success(malformed,
        sizeof(success)) != 0);
    memcpy(malformed, success, sizeof(success));
    malformed[sizeof(success)] = 0;
    malformed[5] = 8;
    CHECK(expose_qmi_imss_set_response_is_success(malformed,
        sizeof(malformed)) != 0);
}

static void test_exact_u32(void) {
    static const uint8_t exact[] = {
        0x02, 0x01, 0x00, 0x20, 0x00, 0x0e, 0x00,
        0x02, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x12, 0x04, 0x00, 0x02, 0x00, 0x00, 0x00,
    };
    static const uint8_t duplicate[] = {
        0x02, 0x01, 0x00, 0x20, 0x00, 0x15, 0x00,
        0x02, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x12, 0x04, 0x00, 0x02, 0x00, 0x00, 0x00,
        0x12, 0x04, 0x00, 0x01, 0x00, 0x00, 0x00,
    };
    static const uint8_t overlong[] = {
        0x02, 0x01, 0x00, 0x20, 0x00, 0x0f, 0x00,
        0x02, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x12, 0x05, 0x00, 0x02, 0x00, 0x00, 0x00, 0x00,
    };
    uint32_t value = UINT32_MAX;

    CHECK(expose_qmi_wire_exact_u32_tlv(exact, sizeof(exact), 0x12,
        &value) == 0 && value == 2u);
    CHECK(expose_qmi_wire_exact_u32_tlv(exact, sizeof(exact), 0x14,
        &value) != 0);
    value = 99u;
    CHECK(expose_qmi_wire_exact_u32_tlv(duplicate, sizeof(duplicate), 0x12,
        &value) != 0 && value == 99u);
    CHECK(expose_qmi_wire_exact_u32_tlv(overlong, sizeof(overlong), 0x12,
        &value) != 0);
}

int main(void) {
    test_builder();
    test_getter();
    test_setter_response();
    test_exact_u32();
    if (failures != 0) return 1;
    puts("qmi_imss_wire_tests=PASS");
    return 0;
}
