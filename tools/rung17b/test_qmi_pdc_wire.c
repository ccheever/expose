#include <stdio.h>
#include <string.h>

#include "../../src/phase0/nothing-builtin-init/payload/expose-qmi-pdc-wire.h"

#define CHECK(condition) do { \
    if (!(condition)) { \
        fprintf(stderr, "CHECK failed at %s:%d: %s\n", __FILE__, __LINE__, \
            #condition); \
        return 1; \
    } \
} while (0)

static int test_response_result(void) {
    static const uint8_t success[] = {
        0x02, 0x34, 0x12, 0x22, 0x00, 0x07, 0x00,
        0x02, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00,
    };
    uint8_t malformed[sizeof(success) + 7u];
    struct expose_qmi_pdc_result result;

    CHECK(expose_qmi_pdc_parse_response_result(success, sizeof(success),
        EXPOSE_QMI_PDC_GET_SELECTED_CONFIG, &result) == 0);
    CHECK(result.result == 0 && result.error == 0);
    CHECK(expose_qmi_pdc_result_is_success(&result));
    CHECK(expose_qmi_pdc_parse_response_result(success, sizeof(success),
        EXPOSE_QMI_PDC_GET_CONFIG_INFO, &result) != 0);
    memcpy(malformed, success, sizeof(success));
    malformed[0] = 0x04;
    CHECK(expose_qmi_pdc_parse_response_result(malformed, sizeof(success),
        EXPOSE_QMI_PDC_GET_SELECTED_CONFIG, &result) != 0);
    memcpy(malformed, success, sizeof(success));
    malformed[12] = 0x01; /* A nonzero error cannot accompany success. */
    CHECK(expose_qmi_pdc_parse_response_result(malformed, sizeof(success),
        EXPOSE_QMI_PDC_GET_SELECTED_CONFIG, &result) == 0);
    CHECK(!expose_qmi_pdc_result_is_success(&result));
    memcpy(malformed, success, sizeof(success));
    malformed[5] = 0x0e;
    memcpy(malformed + sizeof(success), success + 7u, 7u);
    CHECK(expose_qmi_pdc_parse_response_result(malformed, sizeof(malformed),
        EXPOSE_QMI_PDC_GET_SELECTED_CONFIG, &result) != 0);
    return 0;
}

static int test_selected_indications(void) {
    static const uint8_t no_id[] = {
        0x04, 0x00, 0x00, 0x22, 0x00, 0x05, 0x00,
        0x01, 0x02, 0x00, 0x00, 0x00,
    };
    static const uint8_t active_20[] = {
        0x04, 0x00, 0x00, 0x22, 0x00, 0x1d, 0x00,
        0x01, 0x02, 0x00, 0x00, 0x00,
        0x11, 0x15, 0x00, 0x14,
        0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07,
        0x08, 0x09, 0x0a, 0x0b, 0x0c, 0x0d, 0x0e, 0x0f,
        0x10, 0x11, 0x12, 0x13,
    };
    static const uint8_t pending[] = {
        0x04, 0x00, 0x00, 0x22, 0x00, 0x0a, 0x00,
        0x01, 0x02, 0x00, 0x00, 0x00,
        0x12, 0x02, 0x00, 0x01, 0xa5,
    };
    struct expose_qmi_pdc_selected_config selected;
    uint16_t indication_result = UINT16_MAX;

    CHECK(sizeof(no_id) == 12u);
    CHECK(expose_qmi_pdc_parse_indication_result(no_id, sizeof(no_id),
        EXPOSE_QMI_PDC_GET_SELECTED_CONFIG, &indication_result) == 0);
    CHECK(indication_result == 0);
    CHECK(expose_qmi_pdc_parse_selected_indication(no_id, sizeof(no_id),
        EXPOSE_QMI_PDC_GET_SELECTED_CONFIG, &selected) == 0);
    CHECK(selected.indication_result == 0 && !selected.active_present &&
        !selected.pending_present);
    CHECK(expose_qmi_pdc_parse_selected_indication(active_20,
        sizeof(active_20), EXPOSE_QMI_PDC_GET_SELECTED_CONFIG, &selected) == 0);
    CHECK(selected.active_present && selected.active_id_length == 20u &&
        selected.active_id[0] == 0x00 && selected.active_id[19] == 0x13 &&
        !selected.pending_present);
    CHECK(expose_qmi_pdc_parse_selected_indication(pending, sizeof(pending),
        EXPOSE_QMI_PDC_GET_SELECTED_CONFIG, &selected) == 0);
    CHECK(!selected.active_present && selected.pending_present &&
        selected.pending_id_length == 1u && selected.pending_id[0] == 0xa5);
    CHECK(expose_qmi_pdc_parse_indication_result(active_20,
        sizeof(active_20), EXPOSE_QMI_PDC_GET_SELECTED_CONFIG,
        &indication_result) == 0 && indication_result == 0);
    return 0;
}

static int test_malformed_indications(void) {
    static const uint8_t active[] = {
        0x04, 0x00, 0x00, 0x22, 0x00, 0x0a, 0x00,
        0x01, 0x02, 0x00, 0x00, 0x00,
        0x11, 0x02, 0x00, 0x01, 0xa5,
    };
    uint8_t packet[32];
    struct expose_qmi_pdc_selected_config selected;
    size_t length;

    for (length = 0; length < sizeof(active); length++)
        CHECK(expose_qmi_pdc_parse_selected_indication(active, length,
            EXPOSE_QMI_PDC_GET_SELECTED_CONFIG, &selected) != 0);

    memcpy(packet, active, sizeof(active));
    packet[15] = 0x00; /* A present ID must be nonempty. */
    CHECK(expose_qmi_pdc_parse_selected_indication(packet, sizeof(active),
        EXPOSE_QMI_PDC_GET_SELECTED_CONFIG, &selected) != 0);

    memcpy(packet, active, sizeof(active));
    packet[15] = 0x02; /* Declared ID exceeds this TLV. */
    CHECK(expose_qmi_pdc_parse_selected_indication(packet, sizeof(active),
        EXPOSE_QMI_PDC_GET_SELECTED_CONFIG, &selected) != 0);

    memcpy(packet, active, sizeof(active));
    packet[5] = 0x0f;
    memcpy(packet + sizeof(active), active + 12u, 5u); /* Duplicate ID. */
    CHECK(expose_qmi_pdc_parse_selected_indication(packet,
        sizeof(active) + 5u, EXPOSE_QMI_PDC_GET_SELECTED_CONFIG,
        &selected) != 0);

    /* Duplicate pending IDs are just as ambiguous as duplicate active IDs. */
    memcpy(packet, active, sizeof(active));
    packet[12] = 0x12;
    packet[5] = 0x0f;
    memcpy(packet + sizeof(active), packet + 12u, 5u);
    CHECK(expose_qmi_pdc_parse_selected_indication(packet,
        sizeof(active) + 5u, EXPOSE_QMI_PDC_GET_SELECTED_CONFIG,
        &selected) != 0);

    /* Unknown, well-framed TLVs are allowed and cannot supply required data. */
    memcpy(packet, active, sizeof(active));
    packet[12] = 0x40;
    CHECK(expose_qmi_pdc_parse_selected_indication(packet, sizeof(active),
        EXPOSE_QMI_PDC_GET_SELECTED_CONFIG, &selected) == 0);
    CHECK(!selected.active_present && !selected.pending_present);

    memcpy(packet, active, sizeof(active));
    packet[10] = 0x01; /* Parsed, but never semantically successful. */
    CHECK(expose_qmi_pdc_parse_selected_indication(packet, sizeof(active),
        EXPOSE_QMI_PDC_GET_SELECTED_CONFIG, &selected) == 0);
    CHECK(selected.indication_result == 1u);

    memcpy(packet, active, sizeof(active));
    packet[5] = 0x0f;
    memcpy(packet + sizeof(active), active + 7u, 5u); /* Duplicate result. */
    CHECK(expose_qmi_pdc_parse_selected_indication(packet,
        sizeof(active) + 5u, EXPOSE_QMI_PDC_GET_SELECTED_CONFIG,
        &selected) != 0);
    return 0;
}

static int test_request_builders(void) {
    static const uint8_t expected_selected[] = {
        0x01, 0x04, 0x00, 0x01, 0x00, 0x00, 0x00,
        0x11, 0x04, 0x00, 0x02, 0x00, 0x00, 0x00,
    };
    static const uint8_t id[] = { 0xde, 0xad, 0xbe, 0xef };
    static const uint8_t expected_info[] = {
        0x01, 0x09, 0x00, 0x01, 0x00, 0x00, 0x00, 0x04,
        0xde, 0xad, 0xbe, 0xef,
    };
    uint8_t request[263];
    uint8_t max_id[EXPOSE_QMI_PDC_MAX_CONFIG_ID];
    size_t request_length = 0;

    CHECK(expose_qmi_pdc_build_get_selected_config(2, request,
        sizeof(expected_selected) - 1u, &request_length) != 0);
    CHECK(expose_qmi_pdc_build_get_selected_config(2, request,
        sizeof(request), &request_length) == 0);
    CHECK(request_length == sizeof(expected_selected) &&
        memcmp(request, expected_selected, sizeof(expected_selected)) == 0);
    CHECK(expose_qmi_pdc_build_get_selected_config(3, request,
        sizeof(request), &request_length) != 0);

    CHECK(expose_qmi_pdc_build_get_config_info(id, sizeof(id), request,
        sizeof(expected_info) - 1u, &request_length) != 0);
    CHECK(expose_qmi_pdc_build_get_config_info(id, sizeof(id), request,
        sizeof(request), &request_length) == 0);
    CHECK(request_length == sizeof(expected_info) &&
        memcmp(request, expected_info, sizeof(expected_info)) == 0);
    CHECK(expose_qmi_pdc_build_get_config_info(id, 0, request,
        sizeof(request), &request_length) != 0);

    memset(max_id, 0xa5, sizeof(max_id));
    CHECK(expose_qmi_pdc_build_get_config_info(max_id, sizeof(max_id),
        request, sizeof(request), &request_length) == 0);
    CHECK(request_length == 263u && request[7] == 0xffu);
    return 0;
}

int main(void) {
    CHECK(test_response_result() == 0);
    CHECK(test_selected_indications() == 0);
    CHECK(test_malformed_indications() == 0);
    CHECK(test_request_builders() == 0);
    puts("qmi_pdc_wire_tests=PASS");
    return 0;
}
