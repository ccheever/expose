#include <stdio.h>
#include <string.h>

#include "../../src/phase0/nothing-builtin-init/payload/expose-qmi-wds-wire.h"

#define CHECK(condition) do { \
    if (!(condition)) { \
        fprintf(stderr, "CHECK failed at %s:%d: %s\n", __FILE__, __LINE__, \
            #condition); \
        return 1; \
    } \
} while (0)

static void put_le16(uint8_t *value, uint16_t number) {
    value[0] = (uint8_t)(number & 0xffu);
    value[1] = (uint8_t)(number >> 8);
}

static void put_le32(uint8_t *value, uint32_t number) {
    value[0] = (uint8_t)(number & 0xffu);
    value[1] = (uint8_t)((number >> 8) & 0xffu);
    value[2] = (uint8_t)((number >> 16) & 0xffu);
    value[3] = (uint8_t)(number >> 24);
}

static int append_tlv(uint8_t *packet, size_t capacity, size_t *length,
        uint8_t type, const uint8_t *value, uint16_t value_length) {
    size_t next_length;

    if (packet == NULL || length == NULL ||
            (value == NULL && value_length != 0u) || *length < 7u)
        return -1;
    next_length = *length + 3u + (size_t)value_length;
    if (next_length > capacity || next_length - 7u > UINT16_MAX)
        return -1;
    packet[*length] = type;
    put_le16(packet + *length + 1u, value_length);
    if (value_length != 0u)
        memcpy(packet + *length + 3u, value, value_length);
    *length = next_length;
    put_le16(packet + 5u, (uint16_t)(next_length - 7u));
    return 0;
}

static int begin_nas_serving_response(uint8_t *packet, size_t capacity,
        size_t *length) {
    static const uint8_t success[] = { 0x00, 0x00, 0x00, 0x00 };

    if (packet == NULL || length == NULL || capacity < 14u) return -1;
    memset(packet, 0, capacity);
    packet[0] = 0x02u;
    packet[1] = 0x01u;
    put_le16(packet + 3u, EXPOSE_QMI_NAS_GET_SERVING_SYSTEM);
    *length = EXPOSE_QMI_WIRE_HEADER_SIZE;
    return append_tlv(packet, capacity, length, 0x02u, success,
        (uint16_t)sizeof(success));
}

static int begin_imsa_pre_response(uint8_t *packet, size_t capacity,
        size_t *length, uint16_t transaction, uint16_t result,
        uint16_t error) {
    uint8_t status[4];

    if (packet == NULL || length == NULL || capacity < 14u) return -1;
    memset(packet, 0, capacity);
    packet[0] = 0x02u;
    put_le16(packet + 1u, transaction);
    put_le16(packet + 3u,
        EXPOSE_QMI_IMSA_REGISTRATION_REQUEST_MESSAGE);
    *length = EXPOSE_QMI_WIRE_HEADER_SIZE;
    put_le16(status, result);
    put_le16(status + 2u, error);
    return append_tlv(packet, capacity, length, 0x02u, status,
        (uint16_t)sizeof(status));
}

static int begin_qmi_success_response(uint8_t *packet, size_t capacity,
        size_t *length, uint16_t transaction, uint16_t message) {
    static const uint8_t success[] = { 0x00, 0x00, 0x00, 0x00 };

    if (packet == NULL || length == NULL || capacity < 14u) return -1;
    memset(packet, 0, capacity);
    packet[0] = 0x02u;
    put_le16(packet + 1u, transaction);
    put_le16(packet + 3u, message);
    *length = EXPOSE_QMI_WIRE_HEADER_SIZE;
    return append_tlv(packet, capacity, length, 0x02u, success,
        (uint16_t)sizeof(success));
}

static int test_profile_resolution_wire(void) {
    static const uint8_t profile_list[] = {
        3u,
        0u, 2u, 3u, 'i', 'm', 's',
        0u, 7u, 5u, 'a', 'd', 'm', 'i', 'n',
        0u, 11u, 4u, 'd', 'a', 't', 'a',
    };
    static const uint8_t ims_apn[] = { 'I', 'M', 'S' };
    static const uint8_t admin_start_expected[] = {
        0x14u, 0x08u, 0x00u,
        'l', 'i', 'n', 'k', 'l', 'o', 'c', 'a',
        0x19u, 0x01u, 0x00u, 0x06u,
        0x34u, 0x02u, 0x00u, 0x88u, 0x88u,
        0x35u, 0x01u, 0x00u, 0x01u,
    };
    uint8_t packet[256];
    uint8_t request[16];
    uint8_t admin_request[32];
    uint8_t changed_admin_request[sizeof(admin_start_expected)];
    uint8_t changed_list[sizeof(profile_list)];
    uint8_t long_apn[EXPOSE_QMI_WDS_PROFILE_APN_MAX + 1u];
    size_t packet_length;
    size_t request_length = 99u;
    size_t mutation;
    struct expose_qmi_wds_profile_list profiles;
    struct expose_qmi_wds_profile_apn apn;

    CHECK(EXPOSE_QMI_WDS_GET_PROFILE_LIST == 0x002au);
    CHECK(EXPOSE_QMI_WDS_GET_PROFILE_SETTINGS == 0x002bu);
    CHECK(expose_qmi_wds_profile_request_is_read_only(0x002au));
    CHECK(expose_qmi_wds_profile_request_is_read_only(0x002bu));
    CHECK(!expose_qmi_wds_profile_request_is_read_only(0x0027u));
    CHECK(!expose_qmi_wds_profile_request_is_read_only(0x0028u));
    CHECK(!expose_qmi_wds_profile_request_is_read_only(0x0029u));
    CHECK(expose_qmi_wds_build_get_profile_list_request(request,
        sizeof(request), &request_length) == 0);
    CHECK(request_length == 4u);
    CHECK(memcmp(request, "\x10\x01\x00\x00", 4u) == 0);
    CHECK(expose_qmi_wds_build_get_profile_list_request(request, 3u,
        &request_length) != 0);
    CHECK(expose_qmi_wds_build_get_profile_settings_request(11u, request,
        sizeof(request), &request_length) == 0);
    CHECK(request_length == 5u);
    CHECK(memcmp(request, "\x01\x02\x00\x00\x0b", 5u) == 0);
    CHECK(expose_qmi_wds_build_get_profile_settings_request(11u, request,
        4u, &request_length) != 0);
    CHECK(EXPOSE_QMI_WDS_ADMIN_START_REQUEST_SIZE ==
        sizeof(admin_start_expected));
    CHECK(expose_qmi_wds_build_admin_start_request(admin_request,
        sizeof(admin_request), &request_length) == 0);
    CHECK(request_length == sizeof(admin_start_expected));
    CHECK(memcmp(admin_request, admin_start_expected,
        sizeof(admin_start_expected)) == 0);
    CHECK(expose_qmi_wds_admin_start_request_is_exact(admin_request,
        request_length));
    CHECK(!expose_qmi_wds_admin_start_request_is_exact(NULL,
        request_length));
    CHECK(!expose_qmi_wds_admin_start_request_is_exact(admin_request,
        request_length - 1u));
    CHECK(expose_qmi_wds_build_admin_start_request(admin_request,
        EXPOSE_QMI_WDS_ADMIN_START_REQUEST_SIZE - 1u,
        &request_length) != 0);
    CHECK(expose_qmi_wds_build_admin_start_request(NULL,
        sizeof(admin_request), &request_length) != 0);
    CHECK(expose_qmi_wds_build_admin_start_request(admin_request,
        sizeof(admin_request), NULL) != 0);
    for (mutation = 0u; mutation < sizeof(admin_start_expected); mutation++) {
        memcpy(changed_admin_request, admin_start_expected,
            sizeof(changed_admin_request));
        changed_admin_request[mutation] ^= 0x01u;
        CHECK(!expose_qmi_wds_admin_start_request_is_exact(
            changed_admin_request, sizeof(changed_admin_request)));
    }

    CHECK(begin_qmi_success_response(packet, sizeof(packet), &packet_length,
        1u, EXPOSE_QMI_WDS_GET_PROFILE_LIST) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        profile_list, (uint16_t)sizeof(profile_list)) == 0);
    CHECK(expose_qmi_wds_parse_profile_list_response(packet, packet_length,
        &profiles) == 0);
    CHECK(profiles.count == 3u);
    CHECK(profiles.indices[0] == 2u);
    CHECK(profiles.indices[1] == 7u);
    CHECK(profiles.indices[2] == 11u);
    CHECK(expose_qmi_wds_parse_profile_list_response(NULL, packet_length,
        &profiles) != 0);
    CHECK(expose_qmi_wds_parse_profile_list_response(packet, packet_length,
        NULL) != 0);

    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        profile_list, (uint16_t)sizeof(profile_list)) == 0);
    CHECK(expose_qmi_wds_parse_profile_list_response(packet, packet_length,
        &profiles) != 0);

    memcpy(changed_list, profile_list, sizeof(changed_list));
    changed_list[8] = 2u;
    CHECK(begin_qmi_success_response(packet, sizeof(packet), &packet_length,
        2u, EXPOSE_QMI_WDS_GET_PROFILE_LIST) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        changed_list, (uint16_t)sizeof(changed_list)) == 0);
    CHECK(expose_qmi_wds_parse_profile_list_response(packet, packet_length,
        &profiles) != 0);
    memcpy(changed_list, profile_list, sizeof(changed_list));
    changed_list[1] = 1u;
    CHECK(begin_qmi_success_response(packet, sizeof(packet), &packet_length,
        3u, EXPOSE_QMI_WDS_GET_PROFILE_LIST) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        changed_list, (uint16_t)sizeof(changed_list)) == 0);
    CHECK(expose_qmi_wds_parse_profile_list_response(packet, packet_length,
        &profiles) != 0);
    memcpy(changed_list, profile_list, sizeof(changed_list));
    changed_list[3] = 0xffu;
    CHECK(begin_qmi_success_response(packet, sizeof(packet), &packet_length,
        4u, EXPOSE_QMI_WDS_GET_PROFILE_LIST) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        changed_list, (uint16_t)sizeof(changed_list)) == 0);
    CHECK(expose_qmi_wds_parse_profile_list_response(packet, packet_length,
        &profiles) != 0);

    CHECK(begin_qmi_success_response(packet, sizeof(packet), &packet_length,
        5u, EXPOSE_QMI_WDS_GET_PROFILE_SETTINGS) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x14u, ims_apn,
        (uint16_t)sizeof(ims_apn)) == 0);
    CHECK(expose_qmi_wds_parse_profile_apn_response(packet, packet_length,
        &apn) == 0);
    CHECK(apn.present == 1u && apn.length == 3u);
    CHECK(strcmp(apn.text, "IMS") == 0);
    CHECK(expose_qmi_wds_profile_apn_equals(&apn, "ims"));
    CHECK(!expose_qmi_wds_profile_apn_equals(&apn, "linkloca"));

    CHECK(begin_qmi_success_response(packet, sizeof(packet), &packet_length,
        6u, EXPOSE_QMI_WDS_GET_PROFILE_SETTINGS) == 0);
    CHECK(expose_qmi_wds_parse_profile_apn_response(packet, packet_length,
        &apn) == 1);
    CHECK(apn.present == 0u && apn.length == 0u && apn.text[0] == '\0');

    CHECK(begin_qmi_success_response(packet, sizeof(packet), &packet_length,
        7u, EXPOSE_QMI_WDS_GET_PROFILE_SETTINGS) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x14u, ims_apn,
        (uint16_t)sizeof(ims_apn)) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x14u, ims_apn,
        (uint16_t)sizeof(ims_apn)) == 0);
    CHECK(expose_qmi_wds_parse_profile_apn_response(packet, packet_length,
        &apn) != 0);

    memset(long_apn, 'a', sizeof(long_apn));
    CHECK(begin_qmi_success_response(packet, sizeof(packet), &packet_length,
        8u, EXPOSE_QMI_WDS_GET_PROFILE_SETTINGS) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x14u, long_apn,
        (uint16_t)sizeof(long_apn)) == 0);
    CHECK(expose_qmi_wds_parse_profile_apn_response(packet, packet_length,
        &apn) != 0);
    long_apn[0] = '\n';
    CHECK(begin_qmi_success_response(packet, sizeof(packet), &packet_length,
        9u, EXPOSE_QMI_WDS_GET_PROFILE_SETTINGS) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x14u, long_apn,
        1u) == 0);
    CHECK(expose_qmi_wds_parse_profile_apn_response(packet, packet_length,
        &apn) != 0);
    return 0;
}

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE
static int begin_qmi_result_response(uint8_t *packet, size_t capacity,
        size_t *length, uint16_t transaction, uint16_t message,
        uint16_t result, uint16_t error) {
    uint8_t status[4];

    if (packet == NULL || length == NULL || capacity < 14u) return -1;
    put_le16(status, result);
    put_le16(status + 2u, error);
    memset(packet, 0, capacity);
    packet[0] = 0x02u;
    put_le16(packet + 1u, transaction);
    put_le16(packet + 3u, message);
    *length = EXPOSE_QMI_WIRE_HEADER_SIZE;
    return append_tlv(packet, capacity, length, 0x02u, status,
        (uint16_t)sizeof(status));
}
#endif

static int nas_terminal_matrix_expected(
        enum expose_qmi_nas_terminal_phase phase,
        enum expose_qmi_nas_terminal_outcome outcome,
        unsigned int attempts, unsigned int observation,
        unsigned int legacy_registration_one) {
    if (phase == EXPOSE_QMI_NAS_TERMINAL_PHASE_SERVING &&
            outcome == EXPOSE_QMI_NAS_TERMINAL_OUTCOME_SUCCESS)
        return attempts >= 1u && attempts <= 7u && observation == 0u &&
            legacy_registration_one <= 1u;
    if (observation != 1u || legacy_registration_one != 0u) return 0;
    if (phase == EXPOSE_QMI_NAS_TERMINAL_PHASE_OPEN)
        return outcome == EXPOSE_QMI_NAS_TERMINAL_OUTCOME_LOOKUP_FAILED &&
            attempts == 0u;
    if (phase == EXPOSE_QMI_NAS_TERMINAL_PHASE_BIND)
        return attempts == 0u &&
            (outcome == EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TRANSPORT_FAILED ||
             outcome == EXPOSE_QMI_NAS_TERMINAL_OUTCOME_RESPONSE_STATUS_1 ||
             outcome ==
                EXPOSE_QMI_NAS_TERMINAL_OUTCOME_RESPONSE_STATUS_MINUS_1);
    if (phase != EXPOSE_QMI_NAS_TERMINAL_PHASE_SERVING || attempts < 1u ||
            attempts > 7u)
        return 0;
    return outcome == EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TRANSPORT_FAILED ||
        outcome == EXPOSE_QMI_NAS_TERMINAL_OUTCOME_RESPONSE_STATUS_1 ||
        outcome == EXPOSE_QMI_NAS_TERMINAL_OUTCOME_RESPONSE_STATUS_MINUS_1 ||
        outcome == EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_MISSING ||
        outcome == EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_DUPLICATE ||
        outcome == EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_MALFORMED ||
        outcome == EXPOSE_QMI_NAS_TERMINAL_OUTCOME_ENUM_INVALID;
}

static int test_nas_terminal_observation(void) {
    static const struct {
        enum expose_qmi_nas_terminal_phase value;
        const char *name;
    } phases[] = {
        { EXPOSE_QMI_NAS_TERMINAL_PHASE_OPEN, "open" },
        { EXPOSE_QMI_NAS_TERMINAL_PHASE_BIND, "bind" },
        { EXPOSE_QMI_NAS_TERMINAL_PHASE_SERVING, "serving" },
    };
    static const struct {
        enum expose_qmi_nas_terminal_outcome value;
        const char *name;
    } outcomes[] = {
        { EXPOSE_QMI_NAS_TERMINAL_OUTCOME_SUCCESS, "success" },
        { EXPOSE_QMI_NAS_TERMINAL_OUTCOME_LOOKUP_FAILED, "lookup-failed" },
        { EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TRANSPORT_FAILED,
          "transport-failed" },
        { EXPOSE_QMI_NAS_TERMINAL_OUTCOME_RESPONSE_STATUS_1,
          "response-status-1" },
        { EXPOSE_QMI_NAS_TERMINAL_OUTCOME_RESPONSE_STATUS_MINUS_1,
          "response-status-minus-1" },
        { EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_MISSING, "tlv-missing" },
        { EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_DUPLICATE, "tlv-duplicate" },
        { EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_MALFORMED, "tlv-malformed" },
        { EXPOSE_QMI_NAS_TERMINAL_OUTCOME_ENUM_INVALID, "enum-invalid" },
    };
    uint8_t packet[128];
    uint8_t serving[8] = { 0u, 1u, 1u, 0u, 0u, 0u, 0u, 0u };
    size_t packet_length;
    size_t index;
    unsigned int attempts;
    unsigned int observation;
    unsigned int legacy;
    int phase;
    int outcome;
    struct expose_qmi_nas_terminal_observation terminal;

    for (index = 0; index < sizeof(phases) / sizeof(phases[0]); index++)
        CHECK(strcmp(expose_qmi_nas_terminal_phase_name(phases[index].value),
            phases[index].name) == 0);
    CHECK(expose_qmi_nas_terminal_phase_name(
        (enum expose_qmi_nas_terminal_phase)-1) == NULL);
    CHECK(expose_qmi_nas_terminal_phase_name(
        (enum expose_qmi_nas_terminal_phase)3) == NULL);
    for (index = 0; index < sizeof(outcomes) / sizeof(outcomes[0]); index++)
        CHECK(strcmp(expose_qmi_nas_terminal_outcome_name(
            outcomes[index].value), outcomes[index].name) == 0);
    CHECK(expose_qmi_nas_terminal_outcome_name(
        (enum expose_qmi_nas_terminal_outcome)-1) == NULL);
    CHECK(expose_qmi_nas_terminal_outcome_name(
        (enum expose_qmi_nas_terminal_outcome)9) == NULL);

    CHECK(!expose_qmi_nas_terminal_observation_valid(NULL));
    for (phase = 0; phase <= 3; phase++) {
        for (outcome = 0; outcome <= 9; outcome++) {
            for (attempts = 0u; attempts <= 8u; attempts++) {
                for (observation = 0u; observation <= 2u; observation++) {
                    for (legacy = 0u; legacy <= 2u; legacy++) {
                        int expected;

                        terminal.phase =
                            (enum expose_qmi_nas_terminal_phase)phase;
                        terminal.outcome =
                            (enum expose_qmi_nas_terminal_outcome)outcome;
                        terminal.attempts = attempts;
                        terminal.nas_serving_observation = observation;
                        terminal.nas_legacy_registration_one = legacy;
                        expected = nas_terminal_matrix_expected(
                            terminal.phase, terminal.outcome, attempts,
                            observation, legacy);
                        CHECK(!!expose_qmi_nas_terminal_observation_valid(
                            &terminal) == expected);
                    }
                }
            }
        }
    }

    for (index = 0u; index <= 4u; index++) {
        CHECK(begin_nas_serving_response(packet, sizeof(packet),
            &packet_length) == 0);
        serving[0] = (uint8_t)index;
        serving[4] = 0u;
        CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
            serving, 5u) == 0);
        CHECK(expose_qmi_nas_terminal_from_serving_response(packet,
            packet_length, 0, (unsigned int)index + 1u, &terminal) == 0);
        CHECK(expose_qmi_nas_legacy_registration(packet, packet_length) ==
            (int)index);
        CHECK(terminal.phase == EXPOSE_QMI_NAS_TERMINAL_PHASE_SERVING &&
            terminal.outcome == EXPOSE_QMI_NAS_TERMINAL_OUTCOME_SUCCESS &&
            terminal.attempts == (unsigned int)index + 1u &&
            terminal.nas_serving_observation == 0u &&
            terminal.nas_legacy_registration_one == (index == 1u) &&
            expose_qmi_nas_terminal_observation_valid(&terminal));
    }

    CHECK(begin_nas_serving_response(packet, sizeof(packet),
        &packet_length) == 0);
    serving[0] = 1u;
    serving[4] = 2u;
    serving[5] = 0x08u;
    serving[6] = 0x0bu;
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        serving, 7u) == 0);
    CHECK(expose_qmi_nas_terminal_from_serving_response(packet,
        packet_length, 0, 7u, &terminal) == 0);
    CHECK(expose_qmi_nas_legacy_registration(packet, packet_length) == 1);
    CHECK(terminal.outcome == EXPOSE_QMI_NAS_TERMINAL_OUTCOME_SUCCESS &&
        terminal.attempts == 7u && terminal.nas_serving_observation == 0u &&
        terminal.nas_legacy_registration_one == 1u);

    CHECK(expose_qmi_nas_terminal_from_serving_response(NULL, 0u, 1, 1u,
        &terminal) == 0);
    CHECK(terminal.outcome ==
        EXPOSE_QMI_NAS_TERMINAL_OUTCOME_RESPONSE_STATUS_1 &&
        expose_qmi_nas_terminal_observation_valid(&terminal));
    CHECK(expose_qmi_nas_terminal_from_serving_response(NULL, 0u, -1, 7u,
        &terminal) == 0);
    CHECK(terminal.outcome ==
        EXPOSE_QMI_NAS_TERMINAL_OUTCOME_RESPONSE_STATUS_MINUS_1 &&
        expose_qmi_nas_terminal_observation_valid(&terminal));

    CHECK(begin_nas_serving_response(packet, sizeof(packet),
        &packet_length) == 0);
    CHECK(expose_qmi_nas_terminal_from_serving_response(packet,
        packet_length, 0, 1u, &terminal) == 0);
    CHECK(terminal.outcome == EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_MISSING);
    CHECK(expose_qmi_nas_legacy_registration(packet, packet_length) == -1);

    serving[0] = 1u;
    serving[4] = 0u;
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        serving, 5u) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        serving, 5u) == 0);
    CHECK(expose_qmi_nas_terminal_from_serving_response(packet,
        packet_length, 0, 2u, &terminal) == 0);
    CHECK(terminal.outcome ==
        EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_DUPLICATE);
    CHECK(expose_qmi_nas_legacy_registration(packet, packet_length) == 1);

    CHECK(begin_nas_serving_response(packet, sizeof(packet),
        &packet_length) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        serving, 4u) == 0);
    CHECK(expose_qmi_nas_terminal_from_serving_response(packet,
        packet_length, 0, 3u, &terminal) == 0);
    CHECK(terminal.outcome ==
        EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_MALFORMED);

    CHECK(begin_nas_serving_response(packet, sizeof(packet),
        &packet_length) == 0);
    serving[4] = 1u;
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        serving, 5u) == 0);
    CHECK(expose_qmi_nas_terminal_from_serving_response(packet,
        packet_length, 0, 4u, &terminal) == 0);
    CHECK(terminal.outcome ==
        EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_MALFORMED);
    CHECK(expose_qmi_nas_legacy_registration(packet, packet_length) == 1);

    CHECK(begin_nas_serving_response(packet, sizeof(packet),
        &packet_length) == 0);
    serving[4] = 0u;
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        serving, 6u) == 0);
    CHECK(expose_qmi_nas_terminal_from_serving_response(packet,
        packet_length, 0, 5u, &terminal) == 0);
    CHECK(terminal.outcome ==
        EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_MALFORMED);
    CHECK(expose_qmi_nas_legacy_registration(packet, packet_length) == 1);

    CHECK(begin_nas_serving_response(packet, sizeof(packet),
        &packet_length) == 0);
    serving[0] = 5u;
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        serving, 5u) == 0);
    CHECK(expose_qmi_nas_terminal_from_serving_response(packet,
        packet_length, 0, 6u, &terminal) == 0);
    CHECK(terminal.outcome == EXPOSE_QMI_NAS_TERMINAL_OUTCOME_ENUM_INVALID);
    CHECK(expose_qmi_nas_legacy_registration(packet, packet_length) == 5);

    packet[5]++;
    CHECK(expose_qmi_nas_terminal_from_serving_response(packet,
        packet_length, 0, 6u, &terminal) == 0);
    CHECK(terminal.outcome ==
        EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_MALFORMED);
    packet[5]--;
    CHECK(expose_qmi_nas_terminal_from_serving_response(packet,
        packet_length - 1u, 0, 6u, &terminal) == 0);
    CHECK(terminal.outcome ==
        EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_MALFORMED);
    packet[3] = 0x25u;
    CHECK(expose_qmi_nas_terminal_from_serving_response(packet,
        packet_length, 0, 6u, &terminal) == 0);
    CHECK(terminal.outcome ==
        EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_MALFORMED);

    CHECK(begin_nas_serving_response(packet, sizeof(packet),
        &packet_length) == 0);
    serving[0] = 1u;
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        serving, 5u) == 0);
    packet[10] = 1u;
    CHECK(expose_qmi_nas_terminal_from_serving_response(packet,
        packet_length, 0, 7u, &terminal) == 0);
    CHECK(terminal.outcome ==
        EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_MALFORMED);

    CHECK(expose_qmi_nas_terminal_from_serving_response(packet,
        packet_length, 2, 1u, &terminal) != 0);
    CHECK(expose_qmi_nas_terminal_from_serving_response(packet,
        packet_length, 0, 0u, &terminal) != 0);
    CHECK(expose_qmi_nas_terminal_from_serving_response(packet,
        packet_length, 0, 8u, &terminal) != 0);
    CHECK(expose_qmi_nas_terminal_from_serving_response(packet,
        packet_length, 0, 1u, NULL) != 0);
    return 0;
}

static int begin_status_indication(uint8_t *packet, size_t capacity,
        size_t *length, uint8_t status, uint8_t reconfiguration_required) {
    const uint8_t value[] = { status, reconfiguration_required };

    if (packet == NULL || length == NULL || capacity < 12u) return -1;
    memset(packet, 0, capacity);
    packet[0] = 0x04u;
    packet[1] = 0x01u;
    put_le16(packet + 3u, EXPOSE_QMI_WDS_GET_PACKET_SERVICE_STATUS);
    *length = 7u;
    return append_tlv(packet, capacity, length, 0x01u, value,
        (uint16_t)sizeof(value));
}

static int append_basic_cause(uint8_t *packet, size_t capacity,
        size_t *length, uint16_t reason) {
    uint8_t value[2];

    put_le16(value, reason);
    return append_tlv(packet, capacity, length, 0x10u, value,
        (uint16_t)sizeof(value));
}

static int append_verbose_cause(uint8_t *packet, size_t capacity,
        size_t *length, uint16_t type, int16_t reason) {
    uint8_t value[4];

    put_le16(value, type);
    put_le16(value + 2u, (uint16_t)reason);
    return append_tlv(packet, capacity, length, 0x11u, value,
        (uint16_t)sizeof(value));
}

static int test_start_network(void) {
    static const uint8_t response[] = {
        0x02, 0x01, 0x00, 0x20, 0x00, 0x0e, 0x00,
        0x02, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x01, 0x04, 0x00, 0x78, 0x56, 0x34, 0x12,
    };
    uint8_t malformed[sizeof(response) + 7u];
    uint32_t handle = 0;

    CHECK(expose_qmi_wds_parse_start_network_response(response,
        sizeof(response), &handle) == 0);
    CHECK(handle == 0x12345678u);
    memcpy(malformed, response, sizeof(response));
    memset(malformed + 17u, 0, 4u);
    CHECK(expose_qmi_wds_parse_start_network_response(malformed,
        sizeof(response), &handle) != 0);
    memcpy(malformed, response, sizeof(response));
    malformed[15] = 0x03;
    CHECK(expose_qmi_wds_parse_start_network_response(malformed,
        sizeof(response), &handle) != 0);
    memcpy(malformed, response, sizeof(response));
    malformed[5] = 0x15;
    memcpy(malformed + sizeof(response), response + 14u, 7u);
    CHECK(expose_qmi_wds_parse_start_network_response(malformed,
        sizeof(malformed), &handle) != 0);
    CHECK(expose_qmi_wds_parse_start_network_response(response,
        sizeof(response) - 1u, &handle) != 0);
    return 0;
}

static int test_status(void) {
    static const uint8_t connected[] = {
        0x02, 0x01, 0x00, 0x22, 0x00, 0x0b, 0x00,
        0x02, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x01, 0x01, 0x00, 0x02,
    };
    uint8_t malformed[sizeof(connected) + 4u];
    uint8_t status = 0;

    CHECK(expose_qmi_wds_parse_connection_status(connected,
        sizeof(connected), &status) == 0);
    CHECK(status == EXPOSE_QMI_WDS_CONNECTION_STATUS_CONNECTED);
    memcpy(malformed, connected, sizeof(connected));
    malformed[15] = 0x02;
    malformed[5] = 0x0c;
    malformed[sizeof(connected)] = 0xff;
    CHECK(expose_qmi_wds_parse_connection_status(malformed,
        sizeof(connected) + 1u, &status) != 0);
    memcpy(malformed, connected, sizeof(connected));
    malformed[5] = 0x0f;
    memcpy(malformed + sizeof(connected), connected + 14u, 4u);
    CHECK(expose_qmi_wds_parse_connection_status(malformed,
        sizeof(malformed), &status) != 0);
    CHECK(expose_qmi_wds_parse_connection_status(connected,
        sizeof(connected) - 1u, &status) != 0);
    memcpy(malformed, connected, sizeof(connected));
    malformed[12] = 0x01; /* Success result with nonzero error is invalid. */
    CHECK(expose_qmi_wds_parse_connection_status(malformed,
        sizeof(connected), &status) != 0);
    return 0;
}

static int test_status_indication(void) {
    static const uint8_t connected[] = {
        0x04, 0x00, 0x00, 0x22, 0x00, 0x0d, 0x00,
        0x01, 0x02, 0x00, 0x02, 0x00,
        0x12, 0x01, 0x00, 0x04,
        0x14, 0x01, 0x00, 0x07,
    };
    uint8_t malformed[sizeof(connected) + 5u];
    struct expose_qmi_wds_status_indication status;
    struct expose_qmi_wds_continuity continuity = { 0 };

    CHECK(expose_qmi_wds_parse_status_indication(connected,
        sizeof(connected), &status) == 0);
    CHECK(status.status == EXPOSE_QMI_WDS_CONNECTION_STATUS_CONNECTED &&
        status.reconfiguration_required == 0u && status.family_present &&
        status.family == 4u && status.bearer_id_present &&
        status.bearer_id == 7u &&
        status.cause_shape == EXPOSE_QMI_WDS_CAUSE_SHAPE_NONE &&
        status.basic_end == EXPOSE_QMI_WDS_BASIC_END_ABSENT &&
        status.verbose_type == EXPOSE_QMI_WDS_VERBOSE_TYPE_ABSENT &&
        status.verbose_end == EXPOSE_QMI_WDS_VERBOSE_END_ABSENT);
    memcpy(malformed, connected, sizeof(connected));
    malformed[0] = 0x02;
    CHECK(expose_qmi_wds_parse_status_indication(malformed,
        sizeof(connected), &status) != 0);
    memcpy(malformed, connected, sizeof(connected));
    malformed[8] = 0x01;
    CHECK(expose_qmi_wds_parse_status_indication(malformed,
        sizeof(connected), &status) != 0);
    memcpy(malformed, connected, sizeof(connected));
    malformed[5] = 0x12;
    memcpy(malformed + sizeof(connected), connected + 7u, 5u);
    CHECK(expose_qmi_wds_parse_status_indication(malformed,
        sizeof(connected) + 5u, &status) != 0);
    CHECK(expose_qmi_wds_parse_status_indication(connected,
        sizeof(connected) - 1u, &status) != 0);

    CHECK(expose_qmi_wds_continuity_observe(&continuity, connected,
        sizeof(connected)) == 0);
    CHECK(!continuity.failed && continuity.indications_seen == 1u &&
        continuity.bearer_id_present && continuity.bearer_id == 7u);
    memcpy(malformed, connected, sizeof(connected));
    malformed[10] = 0x01; /* DISCONNECTED is a sticky continuity failure. */
    CHECK(expose_qmi_wds_continuity_observe(&continuity, malformed,
        sizeof(connected)) == 0);
    CHECK(continuity.failed && continuity.indications_seen == 1u);
    CHECK(expose_qmi_wds_continuity_observe(&continuity, connected,
        sizeof(connected)) == 0);
    CHECK(continuity.failed && continuity.indications_seen == 1u);

    memset(&continuity, 0, sizeof(continuity));
    memcpy(malformed, connected, sizeof(connected));
    malformed[5] = 0x12;
    memcpy(malformed + sizeof(connected), connected + 7u, 5u);
    CHECK(expose_qmi_wire_validate(malformed,
        sizeof(connected) + 5u) == 0);
    CHECK(expose_qmi_wds_continuity_observe(&continuity, malformed,
        sizeof(connected) + 5u) == 0);
    CHECK(continuity.failed);
    CHECK(expose_qmi_wds_continuity_observe(&continuity, connected,
        sizeof(connected)) == 0);
    CHECK(continuity.failed && continuity.indications_seen == 0u);
    return 0;
}

static int test_disconnect_cause_projection(void) {
    static const struct {
        uint16_t reason;
        enum expose_qmi_wds_basic_end expected;
    } basic_cases[] = {
        { 2u, EXPOSE_QMI_WDS_BASIC_END_CLIENT_END },
        { 1003u, EXPOSE_QMI_WDS_BASIC_END_NETWORK_END },
        { 1008u, EXPOSE_QMI_WDS_BASIC_END_REGULAR_DEACTIVATION },
        { 1020u, EXPOSE_QMI_WDS_BASIC_END_FILTER_TFT },
        { 1021u, EXPOSE_QMI_WDS_BASIC_END_FILTER_TFT },
        { 1023u, EXPOSE_QMI_WDS_BASIC_END_FILTER_TFT },
        { 1024u, EXPOSE_QMI_WDS_BASIC_END_FILTER_TFT },
        { 1025u, EXPOSE_QMI_WDS_BASIC_END_FILTER_TFT },
        { 0xffffu, EXPOSE_QMI_WDS_BASIC_END_OTHER },
    };
    static const struct {
        uint16_t type;
        enum expose_qmi_wds_verbose_type expected;
    } type_cases[] = {
        { 1u, EXPOSE_QMI_WDS_VERBOSE_TYPE_MIP },
        { 2u, EXPOSE_QMI_WDS_VERBOSE_TYPE_INTERNAL },
        { 3u, EXPOSE_QMI_WDS_VERBOSE_TYPE_CM },
        { 6u, EXPOSE_QMI_WDS_VERBOSE_TYPE_3GPP },
        { 7u, EXPOSE_QMI_WDS_VERBOSE_TYPE_PPP },
        { 8u, EXPOSE_QMI_WDS_VERBOSE_TYPE_EHRPD },
        { 9u, EXPOSE_QMI_WDS_VERBOSE_TYPE_IPV6 },
        { 0xffffu, EXPOSE_QMI_WDS_VERBOSE_TYPE_OTHER },
    };
    static const struct {
        uint16_t type;
        int16_t reason;
        enum expose_qmi_wds_verbose_end expected;
    } verbose_cases[] = {
        { 2u, 227, EXPOSE_QMI_WDS_VERBOSE_END_PDN_INACTIVITY_TIMER },
        { 2u, 221, EXPOSE_QMI_WDS_VERBOSE_END_MPIT_EXPIRED },
        { 2u, 206, EXPOSE_QMI_WDS_VERBOSE_END_NETWORK_INITIATED },
        { 2u, 207, EXPOSE_QMI_WDS_VERBOSE_END_APP_PREEMPTED },
        { 6u, 36, EXPOSE_QMI_WDS_VERBOSE_END_REGULAR_DEACTIVATION },
        { 2u, 245, EXPOSE_QMI_WDS_VERBOSE_END_DATA_POLICY },
        { 2u, 214, EXPOSE_QMI_WDS_VERBOSE_END_RADIO_MOBILITY },
        { 2u, 237, EXPOSE_QMI_WDS_VERBOSE_END_RESOURCE_INTERFACE },
        { 6u, 41, EXPOSE_QMI_WDS_VERBOSE_END_FILTER_TFT },
        { 6u, 42, EXPOSE_QMI_WDS_VERBOSE_END_FILTER_TFT },
        { 6u, 44, EXPOSE_QMI_WDS_VERBOSE_END_FILTER_TFT },
        { 6u, 45, EXPOSE_QMI_WDS_VERBOSE_END_FILTER_TFT },
        { 6u, 46, EXPOSE_QMI_WDS_VERBOSE_END_FILTER_TFT },
        { 6u, 29, EXPOSE_QMI_WDS_VERBOSE_END_AUTH_PROFILE },
        { 6u, 111, EXPOSE_QMI_WDS_VERBOSE_END_PROTOCOL },
        { 3u, 1077, EXPOSE_QMI_WDS_VERBOSE_END_PDN_INACTIVITY_TIMER },
        { 3u, 1069, EXPOSE_QMI_WDS_VERBOSE_END_PROTOCOL_TIMEOUT },
        { 3u, 1075, EXPOSE_QMI_WDS_VERBOSE_END_PROTOCOL_TIMEOUT },
        { 3u, 1076, EXPOSE_QMI_WDS_VERBOSE_END_PROTOCOL_TIMEOUT },
        { 3u, 2000, EXPOSE_QMI_WDS_VERBOSE_END_CLIENT_END },
        { 3u, 2003, EXPOSE_QMI_WDS_VERBOSE_END_REGULAR_DEACTIVATION },
        { 3u, 1039, EXPOSE_QMI_WDS_VERBOSE_END_EXPLICIT_DEACTIVATION },
        { 3u, 1119, EXPOSE_QMI_WDS_VERBOSE_END_EXPLICIT_DEACTIVATION },
        { 3u, 1014, EXPOSE_QMI_WDS_VERBOSE_END_RADIO_MOBILITY },
        { 3u, 2006, EXPOSE_QMI_WDS_VERBOSE_END_RADIO_MOBILITY },
        { 3u, 0, EXPOSE_QMI_WDS_VERBOSE_END_OTHER },
        { 3u, -1, EXPOSE_QMI_WDS_VERBOSE_END_OTHER },
        { 2u, -1, EXPOSE_QMI_WDS_VERBOSE_END_OTHER },
        { 6u, 206, EXPOSE_QMI_WDS_VERBOSE_END_OTHER },
        { 99u, 227, EXPOSE_QMI_WDS_VERBOSE_END_OTHER },
    };
    static const struct {
        enum expose_qmi_wds_cause_shape value;
        const char *name;
    } shape_names[] = {
        { EXPOSE_QMI_WDS_CAUSE_SHAPE_NONE, "none" },
        { EXPOSE_QMI_WDS_CAUSE_SHAPE_BASIC, "basic" },
        { EXPOSE_QMI_WDS_CAUSE_SHAPE_VERBOSE, "verbose" },
        { EXPOSE_QMI_WDS_CAUSE_SHAPE_BOTH, "both" },
    };
    static const struct {
        enum expose_qmi_wds_basic_end value;
        const char *name;
    } basic_names[] = {
        { EXPOSE_QMI_WDS_BASIC_END_ABSENT, "absent" },
        { EXPOSE_QMI_WDS_BASIC_END_CLIENT_END, "client-end" },
        { EXPOSE_QMI_WDS_BASIC_END_NETWORK_END, "network-end" },
        { EXPOSE_QMI_WDS_BASIC_END_REGULAR_DEACTIVATION,
          "regular-deactivation" },
        { EXPOSE_QMI_WDS_BASIC_END_FILTER_TFT, "filter-tft" },
        { EXPOSE_QMI_WDS_BASIC_END_OTHER, "other" },
    };
    static const struct {
        enum expose_qmi_wds_verbose_type value;
        const char *name;
    } type_names[] = {
        { EXPOSE_QMI_WDS_VERBOSE_TYPE_ABSENT, "absent" },
        { EXPOSE_QMI_WDS_VERBOSE_TYPE_MIP, "mip" },
        { EXPOSE_QMI_WDS_VERBOSE_TYPE_INTERNAL, "internal" },
        { EXPOSE_QMI_WDS_VERBOSE_TYPE_CM, "cm" },
        { EXPOSE_QMI_WDS_VERBOSE_TYPE_3GPP, "3gpp" },
        { EXPOSE_QMI_WDS_VERBOSE_TYPE_PPP, "ppp" },
        { EXPOSE_QMI_WDS_VERBOSE_TYPE_EHRPD, "ehrpd" },
        { EXPOSE_QMI_WDS_VERBOSE_TYPE_IPV6, "ipv6" },
        { EXPOSE_QMI_WDS_VERBOSE_TYPE_OTHER, "other" },
    };
    static const struct {
        enum expose_qmi_wds_verbose_end value;
        const char *name;
    } verbose_names[] = {
        { EXPOSE_QMI_WDS_VERBOSE_END_ABSENT, "absent" },
        { EXPOSE_QMI_WDS_VERBOSE_END_PDN_INACTIVITY_TIMER,
          "pdn-inactivity-timer" },
        { EXPOSE_QMI_WDS_VERBOSE_END_MPIT_EXPIRED, "mpit-expired" },
        { EXPOSE_QMI_WDS_VERBOSE_END_NETWORK_INITIATED,
          "network-initiated" },
        { EXPOSE_QMI_WDS_VERBOSE_END_APP_PREEMPTED, "app-preempted" },
        { EXPOSE_QMI_WDS_VERBOSE_END_REGULAR_DEACTIVATION,
          "regular-deactivation" },
        { EXPOSE_QMI_WDS_VERBOSE_END_DATA_POLICY, "data-policy" },
        { EXPOSE_QMI_WDS_VERBOSE_END_RADIO_MOBILITY, "radio-mobility" },
        { EXPOSE_QMI_WDS_VERBOSE_END_RESOURCE_INTERFACE,
          "resource-interface" },
        { EXPOSE_QMI_WDS_VERBOSE_END_FILTER_TFT, "filter-tft" },
        { EXPOSE_QMI_WDS_VERBOSE_END_AUTH_PROFILE, "auth-profile" },
        { EXPOSE_QMI_WDS_VERBOSE_END_PROTOCOL, "protocol" },
        { EXPOSE_QMI_WDS_VERBOSE_END_PROTOCOL_TIMEOUT,
          "protocol-timeout" },
        { EXPOSE_QMI_WDS_VERBOSE_END_CLIENT_END, "client-end" },
        { EXPOSE_QMI_WDS_VERBOSE_END_EXPLICIT_DEACTIVATION,
          "explicit-deactivation" },
        { EXPOSE_QMI_WDS_VERBOSE_END_OTHER, "other" },
    };
    uint8_t packet[64];
    uint8_t malformed_value[5] = { 0 };
    size_t packet_length;
    size_t index;
    struct expose_qmi_wds_status_indication status;

    for (index = 0; index < sizeof(basic_cases) / sizeof(basic_cases[0]);
            index++)
        CHECK(expose_qmi_wds_basic_end_project(basic_cases[index].reason) ==
            basic_cases[index].expected);
    for (index = 0; index < sizeof(type_cases) / sizeof(type_cases[0]);
            index++)
        CHECK(expose_qmi_wds_verbose_type_project(type_cases[index].type) ==
            type_cases[index].expected);
    for (index = 0; index < sizeof(verbose_cases) / sizeof(verbose_cases[0]);
            index++)
        CHECK(expose_qmi_wds_verbose_end_project(verbose_cases[index].type,
            verbose_cases[index].reason) == verbose_cases[index].expected);
    for (index = 0; index < sizeof(shape_names) / sizeof(shape_names[0]);
            index++)
        CHECK(strcmp(expose_qmi_wds_cause_shape_name(shape_names[index].value),
            shape_names[index].name) == 0);
    for (index = 0; index < sizeof(basic_names) / sizeof(basic_names[0]);
            index++)
        CHECK(strcmp(expose_qmi_wds_basic_end_name(basic_names[index].value),
            basic_names[index].name) == 0);
    for (index = 0; index < sizeof(type_names) / sizeof(type_names[0]);
            index++)
        CHECK(strcmp(expose_qmi_wds_verbose_type_name(type_names[index].value),
            type_names[index].name) == 0);
    for (index = 0; index < sizeof(verbose_names) / sizeof(verbose_names[0]);
            index++)
        CHECK(strcmp(expose_qmi_wds_verbose_end_name(
            verbose_names[index].value), verbose_names[index].name) == 0);
    CHECK(expose_qmi_wds_cause_shape_name(
        (enum expose_qmi_wds_cause_shape)99) == NULL);
    CHECK(expose_qmi_wds_basic_end_name(
        (enum expose_qmi_wds_basic_end)99) == NULL);
    CHECK(expose_qmi_wds_verbose_type_name(
        (enum expose_qmi_wds_verbose_type)99) == NULL);
    CHECK(expose_qmi_wds_verbose_end_name(
        (enum expose_qmi_wds_verbose_end)99) == NULL);

    CHECK(begin_status_indication(packet, sizeof(packet), &packet_length,
        EXPOSE_QMI_WDS_CONNECTION_STATUS_DISCONNECTED, 0u) == 0);
    CHECK(expose_qmi_wds_parse_status_indication(packet, packet_length,
        &status) == 0);
    CHECK(status.cause_shape == EXPOSE_QMI_WDS_CAUSE_SHAPE_NONE &&
        status.basic_end == EXPOSE_QMI_WDS_BASIC_END_ABSENT &&
        status.verbose_type == EXPOSE_QMI_WDS_VERBOSE_TYPE_ABSENT &&
        status.verbose_end == EXPOSE_QMI_WDS_VERBOSE_END_ABSENT);

    CHECK(begin_status_indication(packet, sizeof(packet), &packet_length,
        EXPOSE_QMI_WDS_CONNECTION_STATUS_DISCONNECTED, 0u) == 0);
    CHECK(append_basic_cause(packet, sizeof(packet), &packet_length, 1003u) ==
        0);
    CHECK(expose_qmi_wds_parse_status_indication(packet, packet_length,
        &status) == 0);
    CHECK(status.cause_shape == EXPOSE_QMI_WDS_CAUSE_SHAPE_BASIC &&
        status.basic_end == EXPOSE_QMI_WDS_BASIC_END_NETWORK_END &&
        status.verbose_type == EXPOSE_QMI_WDS_VERBOSE_TYPE_ABSENT &&
        status.verbose_end == EXPOSE_QMI_WDS_VERBOSE_END_ABSENT);

    CHECK(begin_status_indication(packet, sizeof(packet), &packet_length,
        EXPOSE_QMI_WDS_CONNECTION_STATUS_SUSPENDED, 1u) == 0);
    CHECK(append_verbose_cause(packet, sizeof(packet), &packet_length, 2u,
        227) == 0);
    CHECK(expose_qmi_wds_parse_status_indication(packet, packet_length,
        &status) == 0);
    CHECK(status.status == EXPOSE_QMI_WDS_CONNECTION_STATUS_SUSPENDED &&
        status.reconfiguration_required == 1u &&
        status.cause_shape == EXPOSE_QMI_WDS_CAUSE_SHAPE_VERBOSE &&
        status.basic_end == EXPOSE_QMI_WDS_BASIC_END_ABSENT &&
        status.verbose_type == EXPOSE_QMI_WDS_VERBOSE_TYPE_INTERNAL &&
        status.verbose_end ==
            EXPOSE_QMI_WDS_VERBOSE_END_PDN_INACTIVITY_TIMER);

    CHECK(begin_status_indication(packet, sizeof(packet), &packet_length,
        EXPOSE_QMI_WDS_CONNECTION_STATUS_DISCONNECTED, 0u) == 0);
    CHECK(append_basic_cause(packet, sizeof(packet), &packet_length, 1020u) ==
        0);
    CHECK(append_verbose_cause(packet, sizeof(packet), &packet_length, 6u,
        36) == 0);
    CHECK(expose_qmi_wds_parse_status_indication(packet, packet_length,
        &status) == 0);
    CHECK(status.cause_shape == EXPOSE_QMI_WDS_CAUSE_SHAPE_BOTH &&
        status.basic_end == EXPOSE_QMI_WDS_BASIC_END_FILTER_TFT &&
        status.verbose_type == EXPOSE_QMI_WDS_VERBOSE_TYPE_3GPP &&
        status.verbose_end ==
            EXPOSE_QMI_WDS_VERBOSE_END_REGULAR_DEACTIVATION);

    CHECK(begin_status_indication(packet, sizeof(packet), &packet_length,
        EXPOSE_QMI_WDS_CONNECTION_STATUS_DISCONNECTED, 0u) == 0);
    CHECK(append_verbose_cause(packet, sizeof(packet), &packet_length, 2u,
        -1) == 0);
    CHECK(expose_qmi_wds_parse_status_indication(packet, packet_length,
        &status) == 0);
    CHECK(status.verbose_type == EXPOSE_QMI_WDS_VERBOSE_TYPE_INTERNAL &&
        status.verbose_end == EXPOSE_QMI_WDS_VERBOSE_END_OTHER);

    CHECK(begin_status_indication(packet, sizeof(packet), &packet_length,
        EXPOSE_QMI_WDS_CONNECTION_STATUS_DISCONNECTED, 0u) == 0);
    CHECK(append_basic_cause(packet, sizeof(packet), &packet_length, 2u) == 0);
    CHECK(append_basic_cause(packet, sizeof(packet), &packet_length, 1003u) ==
        0);
    CHECK(expose_qmi_wds_parse_status_indication(packet, packet_length,
        &status) != 0);
    CHECK(begin_status_indication(packet, sizeof(packet), &packet_length,
        EXPOSE_QMI_WDS_CONNECTION_STATUS_DISCONNECTED, 0u) == 0);
    CHECK(append_verbose_cause(packet, sizeof(packet), &packet_length, 2u,
        206) == 0);
    CHECK(append_verbose_cause(packet, sizeof(packet), &packet_length, 6u,
        36) == 0);
    CHECK(expose_qmi_wds_parse_status_indication(packet, packet_length,
        &status) != 0);

    CHECK(begin_status_indication(packet, sizeof(packet), &packet_length,
        EXPOSE_QMI_WDS_CONNECTION_STATUS_DISCONNECTED, 0u) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x10u,
        malformed_value, 1u) == 0);
    CHECK(expose_qmi_wds_parse_status_indication(packet, packet_length,
        &status) != 0);
    CHECK(begin_status_indication(packet, sizeof(packet), &packet_length,
        EXPOSE_QMI_WDS_CONNECTION_STATUS_DISCONNECTED, 0u) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x10u,
        malformed_value, 3u) == 0);
    CHECK(expose_qmi_wds_parse_status_indication(packet, packet_length,
        &status) != 0);
    CHECK(begin_status_indication(packet, sizeof(packet), &packet_length,
        EXPOSE_QMI_WDS_CONNECTION_STATUS_DISCONNECTED, 0u) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x11u,
        malformed_value, 3u) == 0);
    CHECK(expose_qmi_wds_parse_status_indication(packet, packet_length,
        &status) != 0);
    CHECK(begin_status_indication(packet, sizeof(packet), &packet_length,
        EXPOSE_QMI_WDS_CONNECTION_STATUS_DISCONNECTED, 0u) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x11u,
        malformed_value, 5u) == 0);
    CHECK(expose_qmi_wds_parse_status_indication(packet, packet_length,
        &status) != 0);
    return 0;
}

static int test_connected_observation(void) {
    static const uint8_t connected_ipv6[] = {
        /* Stock header-only traces carry nonzero indication transactions. */
        0x04, 0x07, 0x00, 0x22, 0x00, 0x0d, 0x00,
        0x01, 0x02, 0x00, 0x02, 0x00,
        0x12, 0x01, 0x00, 0x06,
        0x14, 0x01, 0x00, 0x07,
    };
    static const uint8_t connected_unspecified_family[] = {
        0x04, 0x01, 0x00, 0x22, 0x00, 0x09, 0x00,
        0x01, 0x02, 0x00, 0x02, 0x00,
        0x14, 0x01, 0x00, 0x07,
    };
    uint8_t packet[sizeof(connected_ipv6)];
    struct expose_qmi_wds_connected_observation observation = { 0 };

    CHECK(expose_qmi_wds_connected_observe(&observation, connected_ipv6,
        sizeof(connected_ipv6), 6u, 1000) == 0);
    CHECK(!observation.failed && observation.seen == 1u &&
        observation.current_connected == 1u);
    CHECK(expose_qmi_wds_connected_observe(&observation, connected_ipv6,
        sizeof(connected_ipv6), 6u, 1001) == 0);
    CHECK(!observation.failed && observation.seen == 1u);

    memcpy(packet, connected_ipv6, sizeof(packet));
    packet[10] = 0x01; /* A later DISCONNECTED poisons prior credit. */
    CHECK(expose_qmi_wds_connected_observe(&observation, packet,
        sizeof(packet), 6u, 6000) == 0);
    CHECK(observation.failed && observation.seen == 1u);
    CHECK(observation.failure ==
        EXPOSE_QMI_WDS_CONNECTED_FAILURE_NOT_CONNECTED);
    CHECK(observation.transition_seen == 1u &&
        observation.transition_class ==
            EXPOSE_QMI_WDS_STATUS_CLASS_DISCONNECTED &&
        observation.current_connected == 0u);
    CHECK(expose_qmi_wds_connected_observe(&observation, connected_ipv6,
        sizeof(connected_ipv6), 6u, 6001) == 0);
    CHECK(observation.failed && observation.recovered_after_transition == 1u &&
        observation.current_connected == 1u);

    memset(&observation, 0, sizeof(observation));
    CHECK(expose_qmi_wds_connected_observe(&observation, connected_ipv6,
        sizeof(connected_ipv6) - 1u, 6u, 1000) == 0);
    CHECK(observation.failed && observation.seen == 0u);
    CHECK(observation.failure == EXPOSE_QMI_WDS_CONNECTED_FAILURE_MALFORMED);
    CHECK(observation.malformed_seen == 1u);

    {
        static const uint8_t not_connected_statuses[] = {
            0x00, /* UNKNOWN */
            0x01, /* DISCONNECTED */
            0x03, /* SUSPENDED */
            0x04, /* AUTHENTICATING */
            0xff, /* Reserved/unknown enum value. */
        };
        static const enum expose_qmi_wds_status_class expected_classes[] = {
            EXPOSE_QMI_WDS_STATUS_CLASS_UNKNOWN,
            EXPOSE_QMI_WDS_STATUS_CLASS_DISCONNECTED,
            EXPOSE_QMI_WDS_STATUS_CLASS_SUSPENDED,
            EXPOSE_QMI_WDS_STATUS_CLASS_AUTHENTICATING,
            EXPOSE_QMI_WDS_STATUS_CLASS_RESERVED,
        };
        size_t index;

        for (index = 0; index < sizeof(not_connected_statuses); index++) {
            memcpy(packet, connected_ipv6, sizeof(packet));
            memset(&observation, 0, sizeof(observation));
            packet[10] = not_connected_statuses[index];
            CHECK(expose_qmi_wds_connected_observe(&observation, packet,
                sizeof(packet), 6u, 1000) == 0);
            CHECK(observation.failed && observation.seen == 0u);
            CHECK(observation.failure ==
                EXPOSE_QMI_WDS_CONNECTED_FAILURE_NOT_CONNECTED);
            CHECK(observation.transition_class == expected_classes[index] &&
                observation.transition_seen == 1u &&
                observation.current_connected == 0u);
        }
    }

    memcpy(packet, connected_ipv6, sizeof(packet));
    memset(&observation, 0, sizeof(observation));
    packet[11] = 0x01; /* Reconfiguration required. */
    CHECK(expose_qmi_wds_connected_observe(&observation, packet,
        sizeof(packet), 6u, 1000) == 0);
    CHECK(observation.failed && observation.seen == 1u &&
        observation.reconfiguration_seen == 1u);
    CHECK(observation.failure ==
        EXPOSE_QMI_WDS_CONNECTED_FAILURE_RECONFIGURATION);

    memcpy(packet, connected_ipv6, sizeof(packet));
    memset(&observation, 0, sizeof(observation));
    packet[15] = 0x04; /* Explicit IPv4 on the retained IPv6 owner. */
    CHECK(expose_qmi_wds_connected_observe(&observation, packet,
        sizeof(packet), 6u, 1000) == 0);
    CHECK(observation.failed && observation.seen == 1u &&
        observation.wrong_family_seen == 1u);
    CHECK(observation.failure ==
        EXPOSE_QMI_WDS_CONNECTED_FAILURE_WRONG_FAMILY);

    memcpy(packet, connected_ipv6, sizeof(packet));
    memset(&observation, 0, sizeof(observation));
    packet[10] = EXPOSE_QMI_WDS_CONNECTION_STATUS_DISCONNECTED;
    packet[11] = 0x01; /* Preserve simultaneous ancillary semantics. */
    packet[15] = 0x04;
    CHECK(expose_qmi_wds_connected_observe(&observation, packet,
        sizeof(packet), 6u, 1000) == 0);
    CHECK(observation.failed && observation.transition_seen == 1u &&
        observation.reconfiguration_seen == 1u &&
        observation.wrong_family_seen == 1u);
    packet[10] = EXPOSE_QMI_WDS_CONNECTION_STATUS_SUSPENDED;
    packet[11] = 0x00;
    packet[15] = 0x06;
    CHECK(expose_qmi_wds_connected_observe(&observation, packet,
        sizeof(packet), 6u, 1001) == 0);
    CHECK(observation.transition_class == EXPOSE_QMI_WDS_STATUS_CLASS_MIXED);

    memset(&observation, 0, sizeof(observation));
    CHECK(expose_qmi_wds_connected_observe(&observation,
        connected_unspecified_family, sizeof(connected_unspecified_family),
        6u, 1000) == 0);
    CHECK(!observation.failed && observation.seen == 1u);

    CHECK(expose_qmi_wds_connected_observe(NULL, connected_ipv6,
        sizeof(connected_ipv6), 6u, 1000) != 0);
    return 0;
}

static int test_connected_age_and_cause_latch(void) {
    uint8_t connected[64];
    uint8_t first_disconnect[64];
    uint8_t later_transition[64];
    uint8_t cause_free_transition[64];
    size_t connected_length;
    size_t first_disconnect_length;
    size_t later_transition_length;
    size_t cause_free_transition_length;
    struct expose_qmi_wds_connected_observation observation = { 0 };
    struct expose_qmi_wds_connected_observation before;
    uint64_t age_ms = UINT64_MAX;
    unsigned int bucket;

    CHECK(begin_status_indication(connected, sizeof(connected),
        &connected_length, EXPOSE_QMI_WDS_CONNECTION_STATUS_CONNECTED,
        0u) == 0);
    CHECK(begin_status_indication(first_disconnect, sizeof(first_disconnect),
        &first_disconnect_length,
        EXPOSE_QMI_WDS_CONNECTION_STATUS_DISCONNECTED, 0u) == 0);
    CHECK(append_basic_cause(first_disconnect, sizeof(first_disconnect),
        &first_disconnect_length, 1003u) == 0);
    CHECK(append_verbose_cause(first_disconnect, sizeof(first_disconnect),
        &first_disconnect_length, 2u, 227) == 0);
    CHECK(begin_status_indication(later_transition, sizeof(later_transition),
        &later_transition_length,
        EXPOSE_QMI_WDS_CONNECTION_STATUS_SUSPENDED, 0u) == 0);
    CHECK(append_basic_cause(later_transition, sizeof(later_transition),
        &later_transition_length, 2u) == 0);
    CHECK(append_verbose_cause(later_transition, sizeof(later_transition),
        &later_transition_length, 6u, 111) == 0);
    CHECK(begin_status_indication(cause_free_transition,
        sizeof(cause_free_transition), &cause_free_transition_length,
        EXPOSE_QMI_WDS_CONNECTION_STATUS_DISCONNECTED, 0u) == 0);

    CHECK(expose_qmi_wds_first_nonconnected_age(&observation, &age_ms) == 0);
    CHECK(age_ms == 0u && strcmp(
        expose_qmi_wds_first_nonconnected_age_bucket_name(&observation),
        "absent") == 0);
    CHECK(expose_qmi_wds_first_nonconnected_age(NULL, &age_ms) != 0);
    CHECK(expose_qmi_wds_first_nonconnected_age(&observation, NULL) != 0);
    CHECK(expose_qmi_wds_first_nonconnected_age_bucket_name(NULL) == NULL);

    before = observation;
    CHECK(expose_qmi_wds_connected_credit(&observation, -1) != 0);
    CHECK(memcmp(&observation, &before, sizeof(observation)) == 0);
    CHECK(expose_qmi_wds_connected_observe(&observation, connected,
        connected_length, 6u, -1) != 0);
    CHECK(memcmp(&observation, &before, sizeof(observation)) == 0);

    CHECK(expose_qmi_wds_connected_observe(&observation, connected,
        connected_length, 6u, 10000) == 0);
    CHECK(observation.seen == 1u && observation.current_connected == 1u &&
        observation.first_connected_ms_present == 1u &&
        observation.first_connected_ms == 10000 &&
        observation.last_monotonic_ms_present == 1u &&
        observation.last_monotonic_ms == 10000);
    CHECK(expose_qmi_wds_connected_credit(&observation, 12000) == 0);
    CHECK(observation.first_connected_ms == 10000 &&
        observation.last_monotonic_ms == 12000);
    CHECK(expose_qmi_wds_connected_observe(&observation, first_disconnect,
        first_disconnect_length, 6u, 14999) == 0);
    CHECK(observation.failed && observation.transition_seen == 1u &&
        observation.current_connected == 0u &&
        observation.first_nonconnected_cause_shape ==
            EXPOSE_QMI_WDS_CAUSE_SHAPE_BOTH &&
        observation.first_nonconnected_basic_end ==
            EXPOSE_QMI_WDS_BASIC_END_NETWORK_END &&
        observation.first_nonconnected_verbose_type ==
            EXPOSE_QMI_WDS_VERBOSE_TYPE_INTERNAL &&
        observation.first_nonconnected_verbose_end ==
            EXPOSE_QMI_WDS_VERBOSE_END_PDN_INACTIVITY_TIMER);
    CHECK(expose_qmi_wds_first_nonconnected_age(&observation, &age_ms) == 1);
    CHECK(age_ms == 4999u && strcmp(
        expose_qmi_wds_first_nonconnected_age_bucket_name(&observation),
        "0") == 0);

    CHECK(expose_qmi_wds_connected_observe(&observation, later_transition,
        later_transition_length, 6u, 15000) == 0);
    CHECK(observation.transition_class == EXPOSE_QMI_WDS_STATUS_CLASS_MIXED &&
        observation.first_nonconnected_cause_shape ==
            EXPOSE_QMI_WDS_CAUSE_SHAPE_BOTH &&
        observation.first_nonconnected_basic_end ==
            EXPOSE_QMI_WDS_BASIC_END_NETWORK_END &&
        observation.first_nonconnected_verbose_type ==
            EXPOSE_QMI_WDS_VERBOSE_TYPE_INTERNAL &&
        observation.first_nonconnected_verbose_end ==
            EXPOSE_QMI_WDS_VERBOSE_END_PDN_INACTIVITY_TIMER &&
        observation.first_nonconnected_age_ms == 4999u);
    CHECK(expose_qmi_wds_connected_credit(&observation, 16000) == 0);
    CHECK(observation.failed && observation.recovered_after_transition == 1u &&
        observation.current_connected == 1u &&
        observation.first_connected_ms == 10000 &&
        observation.first_nonconnected_age_ms == 4999u);
    CHECK(expose_qmi_wds_connected_observe(&observation, later_transition,
        later_transition_length, 6u, 17000) == 0);
    CHECK(observation.current_connected == 0u &&
        observation.first_nonconnected_basic_end ==
            EXPOSE_QMI_WDS_BASIC_END_NETWORK_END &&
        observation.first_nonconnected_verbose_end ==
            EXPOSE_QMI_WDS_VERBOSE_END_PDN_INACTIVITY_TIMER &&
        observation.first_nonconnected_age_ms == 4999u);

    before = observation;
    CHECK(expose_qmi_wds_connected_credit(&observation, 16999) != 0);
    CHECK(memcmp(&observation, &before, sizeof(observation)) == 0);
    CHECK(expose_qmi_wds_connected_observe(&observation, connected,
        connected_length, 6u, 16999) != 0);
    CHECK(memcmp(&observation, &before, sizeof(observation)) == 0);

    memset(&observation, 0, sizeof(observation));
    CHECK(expose_qmi_wds_connected_observe(&observation,
        cause_free_transition, cause_free_transition_length, 6u, 1000) == 0);
    CHECK(observation.first_nonconnected_cause_shape ==
        EXPOSE_QMI_WDS_CAUSE_SHAPE_NONE);
    CHECK(strcmp(expose_qmi_wds_first_nonconnected_age_bucket_name(
        &observation), "absent") == 0);
    CHECK(expose_qmi_wds_connected_credit(&observation, 2000) == 0);
    CHECK(expose_qmi_wds_connected_observe(&observation, first_disconnect,
        first_disconnect_length, 6u, 3000) == 0);
    CHECK(observation.first_nonconnected_cause_shape ==
        EXPOSE_QMI_WDS_CAUSE_SHAPE_NONE &&
        observation.first_nonconnected_basic_end ==
            EXPOSE_QMI_WDS_BASIC_END_ABSENT &&
        observation.first_nonconnected_verbose_type ==
            EXPOSE_QMI_WDS_VERBOSE_TYPE_ABSENT &&
        observation.first_nonconnected_verbose_end ==
            EXPOSE_QMI_WDS_VERBOSE_END_ABSENT &&
        observation.first_nonconnected_age_present == 0u);
    CHECK(strcmp(expose_qmi_wds_first_nonconnected_age_bucket_name(
        &observation), "absent") == 0);

    for (bucket = 0u; bucket < 24u; bucket++) {
        char expected[3];
        int expected_length;
        int64_t first_ms = 100000;
        int64_t lower_ms = first_ms + (int64_t)bucket * 5000;
        int64_t upper_ms = lower_ms + 4999;

        expected_length = snprintf(expected, sizeof(expected), "%u", bucket);
        CHECK(expected_length > 0 && (size_t)expected_length < sizeof(expected));
        memset(&observation, 0, sizeof(observation));
        CHECK(expose_qmi_wds_connected_credit(&observation, first_ms) == 0);
        CHECK(expose_qmi_wds_connected_observe(&observation,
            cause_free_transition, cause_free_transition_length, 6u,
            lower_ms) == 0);
        CHECK(strcmp(expose_qmi_wds_first_nonconnected_age_bucket_name(
            &observation), expected) == 0);
        memset(&observation, 0, sizeof(observation));
        CHECK(expose_qmi_wds_connected_credit(&observation, first_ms) == 0);
        CHECK(expose_qmi_wds_connected_observe(&observation,
            cause_free_transition, cause_free_transition_length, 6u,
            upper_ms) == 0);
        CHECK(strcmp(expose_qmi_wds_first_nonconnected_age_bucket_name(
            &observation), expected) == 0);
    }
    memset(&observation, 0, sizeof(observation));
    CHECK(expose_qmi_wds_connected_credit(&observation, 100000) == 0);
    CHECK(expose_qmi_wds_connected_observe(&observation,
        cause_free_transition, cause_free_transition_length, 6u,
        220000) == 0);
    CHECK(strcmp(expose_qmi_wds_first_nonconnected_age_bucket_name(
        &observation), "24plus") == 0);
    memset(&observation, 0, sizeof(observation));
    CHECK(expose_qmi_wds_connected_credit(&observation, 0) == 0);
    CHECK(expose_qmi_wds_connected_observe(&observation,
        cause_free_transition, cause_free_transition_length, 6u,
        INT64_MAX) == 0);
    CHECK(strcmp(expose_qmi_wds_first_nonconnected_age_bucket_name(
        &observation), "24plus") == 0);

    memset(&observation, 0, sizeof(observation));
    observation.first_nonconnected_age_present = 1u;
    CHECK(expose_qmi_wds_first_nonconnected_age(&observation, &age_ms) != 0);
    CHECK(expose_qmi_wds_first_nonconnected_age_bucket_name(&observation) ==
        NULL);
    CHECK(expose_qmi_wds_connected_credit(NULL, 0) != 0);
    return 0;
}

static int test_final_observation_prerequisite_contract(void) {
    static const struct {
        size_t offset;
        enum expose_qmi_wds_final_observation_failed_check failure;
        const char *name;
    } cases[] = {
#define FINAL_CASE(member, failure, name) \
        { offsetof(struct expose_qmi_wds_final_observation_contract, member), \
          failure, name }
        FINAL_CASE(bootstrap_syshealth_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_SYSHEALTH,
            "bootstrap-init-syshealth"),
        FINAL_CASE(bootstrap_time_sync_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_TIME_SYNC,
            "bootstrap-init-time-sync"),
        FINAL_CASE(bootstrap_pdc_primary_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_PDC_PRIMARY,
            "bootstrap-init-pdc-primary"),
        FINAL_CASE(bootstrap_pdc_secondary_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_PDC_SECONDARY,
            "bootstrap-init-pdc-secondary"),
        FINAL_CASE(bootstrap_pdc_qms_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_PDC_QMS,
            "bootstrap-init-pdc-qms"),
        FINAL_CASE(bootstrap_voice_global_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_VOICE_GLOBAL,
            "bootstrap-init-voice-global"),
        FINAL_CASE(bootstrap_voice_secondary_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_VOICE_SECONDARY,
            "bootstrap-init-voice-secondary"),
        FINAL_CASE(bootstrap_voice_primary_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_VOICE_PRIMARY,
            "bootstrap-init-voice-primary"),
        FINAL_CASE(bootstrap_imss_primary_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_IMSS_PRIMARY,
            "bootstrap-init-imss-primary"),
        FINAL_CASE(bootstrap_imss_secondary_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_IMSS_SECONDARY,
            "bootstrap-init-imss-secondary"),
        FINAL_CASE(bootstrap_imsa_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_IMSA,
            "bootstrap-init-imsa"),
        FINAL_CASE(bootstrap_dfs_watch_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_DFS_WATCH,
            "bootstrap-init-dfs-watch"),
        FINAL_CASE(bootstrap_nas_primary_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_NAS_PRIMARY,
            "bootstrap-init-nas-primary"),
        FINAL_CASE(bootstrap_nas_secondary_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_NAS_SECONDARY,
            "bootstrap-init-nas-secondary"),
        FINAL_CASE(bootstrap_wds_primary_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_WDS_PRIMARY,
            "bootstrap-init-wds-primary"),
        FINAL_CASE(bootstrap_wds_secondary_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_WDS_SECONDARY,
            "bootstrap-init-wds-secondary"),
        FINAL_CASE(bootstrap_dsd_secondary_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_DSD_SECONDARY,
            "bootstrap-init-dsd-secondary"),
        FINAL_CASE(bootstrap_dsd_primary_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_DSD_PRIMARY,
            "bootstrap-init-dsd-primary"),
        FINAL_CASE(data_dpm_ok, EXPOSE_QMI_WDS_FINAL_CHECK_DATA_DPM,
            "uim-data-plane-dpm"),
        FINAL_CASE(data_wda_ok, EXPOSE_QMI_WDS_FINAL_CHECK_DATA_WDA,
            "uim-data-plane-wda"),
        FINAL_CASE(data_ipa_ok, EXPOSE_QMI_WDS_FINAL_CHECK_DATA_IPA,
            "uim-data-plane-ipa"),
        FINAL_CASE(uim_primary_ok, EXPOSE_QMI_WDS_FINAL_CHECK_UIM_PRIMARY,
            "uim-data-plane-uim-primary"),
        FINAL_CASE(uim_query_ok, EXPOSE_QMI_WDS_FINAL_CHECK_UIM_QUERY,
            "uim-data-plane-uim-query"),
        FINAL_CASE(uim_provisioning_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_UIM_PROVISIONING,
            "uim-data-plane-provisioning"),
        FINAL_CASE(data_dms_ok, EXPOSE_QMI_WDS_FINAL_CHECK_DATA_DMS,
            "uim-data-plane-dms"),
        FINAL_CASE(ims_imss_rebind_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_IMS_IMSS_REBIND,
            "ims-owner-dfs-imss-rebind"),
        FINAL_CASE(ims_dsd_secondary_rebind_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_IMS_DSD_SECONDARY_REBIND,
            "ims-owner-dfs-dsd-secondary-rebind"),
        FINAL_CASE(ims_admin_wds_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_IMS_ADMIN_WDS,
            "ims-owner-dfs-admin-wds"),
        FINAL_CASE(ims_dsd_primary_rebind_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_IMS_DSD_PRIMARY_REBIND,
            "ims-owner-dfs-dsd-primary-rebind"),
        FINAL_CASE(ims_dsd_ok, EXPOSE_QMI_WDS_FINAL_CHECK_IMS_DSD,
            "ims-owner-dfs-dsd-ims"),
        FINAL_CASE(ims_control_ok, EXPOSE_QMI_WDS_FINAL_CHECK_IMS_CONTROL,
            "ims-owner-dfs-control"),
        FINAL_CASE(ims_wds_ok, EXPOSE_QMI_WDS_FINAL_CHECK_IMS_WDS,
            "ims-owner-dfs-wds"),
        FINAL_CASE(ims_qos_invariant_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_IMS_QOS_INVARIANT,
            "ims-owner-dfs-qos-invariant"),
        FINAL_CASE(ims_link_observer_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_IMS_LINK_OBSERVER,
            "ims-owner-dfs-link-observer"),
        FINAL_CASE(ims_wds_policy_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_IMS_WDS_POLICY,
            "ims-owner-dfs-wds-policy"),
        FINAL_CASE(ims_ipa_filter_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_IMS_IPA_FILTER,
            "ims-owner-dfs-ipa-filter"),
        FINAL_CASE(ims_dfs_policy_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_IMS_DFS_POLICY,
            "ims-owner-dfs-policy"),
        FINAL_CASE(post_dfs_settings_link_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_POST_DFS_SETTINGS_LINK,
            "post-dfs-settings-link"),
        FINAL_CASE(pre_window_complete,
            EXPOSE_QMI_WDS_FINAL_CHECK_PRE_WINDOW_COMPLETE,
            "pre-window-incomplete"),
        FINAL_CASE(pre_dfs_socket_prepare_skipped,
            EXPOSE_QMI_WDS_FINAL_CHECK_PRE_DFS_SOCKET_PREPARE,
            "pre-window-dfs-socket-prepare"),
        FINAL_CASE(pre_dfs_socket_query_skipped,
            EXPOSE_QMI_WDS_FINAL_CHECK_PRE_DFS_SOCKET_QUERY,
            "pre-window-dfs-socket-query"),
        FINAL_CASE(post_general_wds_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_POST_GENERAL_WDS,
            "post-general-wds"),
        FINAL_CASE(post_nas_health_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_POST_NAS_HEALTH,
            "post-nas-health"),
        FINAL_CASE(entry_imsa_fd_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_IMSA_FD,
            "entry-imsa-fd"),
        FINAL_CASE(entry_ims_wds_fd_ok,
            EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_IMS_WDS_FD,
            "entry-ims-wds-fd"),
        FINAL_CASE(entry_imsa_transaction_exact,
            EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_IMSA_TRANSACTION_EXACT,
            "entry-imsa-transaction-mismatch"),
        FINAL_CASE(entry_ims_wds_transaction_8,
            EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_IMS_WDS_TRANSACTION_8,
            "entry-ims-wds-transaction-not-8"),
        FINAL_CASE(entry_observer_seen,
            EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_SEEN,
            "entry-observer-unseen"),
        FINAL_CASE(entry_observer_no_transition,
            EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_TRANSITION,
            "entry-observer-transition"),
        FINAL_CASE(entry_observer_not_malformed,
            EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_MALFORMED,
            "entry-observer-malformed"),
        FINAL_CASE(entry_observer_no_reconfiguration,
            EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_RECONFIGURATION,
            "entry-observer-reconfiguration"),
        FINAL_CASE(entry_observer_right_family,
            EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_WRONG_FAMILY,
            "entry-observer-wrong-family"),
        FINAL_CASE(entry_observer_not_failed,
            EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_FAILED,
            "entry-observer-failed"),
        FINAL_CASE(entry_observer_current,
            EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_CURRENT,
            "entry-observer-not-current"),
#undef FINAL_CASE
    };
    struct expose_qmi_wds_final_observation_contract contract = { 0 };
    struct expose_qmi_wds_pdc_qms_contract pdc_qms_contract;
    size_t index;

    CHECK(expose_qmi_wds_final_observation_first_failed_check(NULL) ==
        EXPOSE_QMI_WDS_FINAL_CHECK_INTERNAL_CONTRACT);
    CHECK(strcmp(expose_qmi_wds_final_observation_failed_check_name(
        EXPOSE_QMI_WDS_FINAL_CHECK_NONE), "none") == 0);
    CHECK(strcmp(expose_qmi_wds_final_observation_failed_check_name(
        EXPOSE_QMI_WDS_FINAL_CHECK_INTERNAL_CONTRACT),
        "internal-contract") == 0);
    CHECK(expose_qmi_wds_final_observation_failed_check_name(
        (enum expose_qmi_wds_final_observation_failed_check)999) == NULL);

    for (index = 0; index < sizeof(cases) / sizeof(cases[0]); index++)
        *(unsigned int *)((unsigned char *)&contract + cases[index].offset) =
            1u;
    CHECK(expose_qmi_wds_final_observation_first_failed_check(&contract) ==
        EXPOSE_QMI_WDS_FINAL_CHECK_NONE);

    /* A targetless diagnostic consumes only successful read-only bootstrap
     * evidence, so it does not synthesize bootstrap-init-pdc-qms.  The same
     * absent selector remains fail-closed at a call-enabled admission gate. */
    pdc_qms_contract = expose_qmi_wds_pdc_qms_contract_result(0, -1, 1);
    contract.bootstrap_pdc_qms_ok =
        expose_qmi_wds_pdc_qms_bootstrap_ok(&pdc_qms_contract);
    CHECK(expose_qmi_wds_final_observation_first_failed_check(&contract) ==
        EXPOSE_QMI_WDS_FINAL_CHECK_NONE);
    CHECK(!expose_qmi_wds_pdc_qms_call_admitted(&pdc_qms_contract));

    /* A real bootstrap failure still names the existing PDC/QMS prerequisite
     * even if its configured call-target selector was otherwise admitted. */
    pdc_qms_contract = expose_qmi_wds_pdc_qms_contract_result(1, 1, 0);
    contract.bootstrap_pdc_qms_ok =
        expose_qmi_wds_pdc_qms_bootstrap_ok(&pdc_qms_contract);
    CHECK(expose_qmi_wds_final_observation_first_failed_check(&contract) ==
        EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_PDC_QMS);
    CHECK(!expose_qmi_wds_pdc_qms_call_admitted(&pdc_qms_contract));

    /* Conversely, a failed required selector blocks the call but does not
     * rewrite a successful read-only bootstrap as a bootstrap failure. */
    pdc_qms_contract = expose_qmi_wds_pdc_qms_contract_result(0, 1, 1);
    contract.bootstrap_pdc_qms_ok =
        expose_qmi_wds_pdc_qms_bootstrap_ok(&pdc_qms_contract);
    CHECK(expose_qmi_wds_final_observation_first_failed_check(&contract) ==
        EXPOSE_QMI_WDS_FINAL_CHECK_NONE);
    CHECK(!expose_qmi_wds_pdc_qms_call_admitted(&pdc_qms_contract));
    pdc_qms_contract = expose_qmi_wds_pdc_qms_contract_result(0, 1, 0);
    CHECK(expose_qmi_wds_pdc_qms_call_admitted(&pdc_qms_contract));
    CHECK(!expose_qmi_wds_pdc_qms_bootstrap_ok(NULL));
    CHECK(!expose_qmi_wds_pdc_qms_call_admitted(NULL));

    for (index = 0; index < sizeof(cases) / sizeof(cases[0]); index++) {
        unsigned int *field = (unsigned int *)
            ((unsigned char *)&contract + cases[index].offset);

        *field = 0u;
        CHECK(expose_qmi_wds_final_observation_first_failed_check(&contract) ==
            cases[index].failure);
        CHECK(strcmp(expose_qmi_wds_final_observation_failed_check_name(
            cases[index].failure), cases[index].name) == 0);
        *field = 2u;
        CHECK(expose_qmi_wds_final_observation_first_failed_check(&contract) ==
            cases[index].failure);
        *field = 1u;
        if (index + 1u < sizeof(cases) / sizeof(cases[0])) {
            unsigned int *next = (unsigned int *)((unsigned char *)&contract +
                cases[index + 1u].offset);

            *field = 0u;
            *next = 0u;
            CHECK(expose_qmi_wds_final_observation_first_failed_check(
                &contract) == cases[index].failure);
            *field = 1u;
            *next = 1u;
        }
    }
    return 0;
}

/* @ref LLP 0157#v18-imsa-message-identity-and-entry-drain-classification —
 * exhaust the split IMSA identities and the closed entry-drain projection. */
static int test_imsa_pre_window_contract(void) {
    static const struct {
        enum expose_qmi_imsa_pre_window_strategy value;
        const char *name;
    } strategies[] = {
        { EXPOSE_QMI_IMSA_PRE_WINDOW_QUERY_REGISTRATION,
          "query-imsa-registration-60x1s" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_QUIET_RX,
          "quiet-imsa-rx-60x1s" },
    };
    static const struct {
        enum expose_qmi_imsa_pre_window_boundary value;
        const char *name;
    } boundaries[] = {
        { EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_ENTRY, "entry" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_SLOT_START, "slot-start" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_REQUEST_WINDOW,
          "request-window" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_SLOT_END, "slot-end" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_WINDOW_END, "window-end" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_POST_DELAY, "post-delay" },
    };
    static const struct {
        enum expose_qmi_imsa_pre_window_invalid_reason value;
        const char *name;
    } reasons[] = {
        { EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_INTERNAL_CONTRACT,
          "internal-contract" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_CLOCK, "clock" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_DEADLINE, "deadline" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_IMSA_DRAIN, "imsa-drain" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_UNEXPECTED_RESPONSE,
          "unexpected-response" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_REGISTRATION_TRANSPORT,
          "registration-transport" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_REGISTRATION_RESPONSE,
          "registration-response" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_REGISTRATION_MISSING,
          "registration-missing" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_REGISTRATION_NONZERO,
          "registration-nonzero" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_TRANSACTION, "transaction" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_WDS_DRAIN, "wds-drain" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_WDS_CONTINUITY,
          "wds-continuity" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_OBSERVER, "observer" },
    };
    static const struct {
        enum expose_qmi_imsa_pre_window_failed_check value;
        const char *name;
    } checks[] = {
        { EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_INTERNAL_CONTRACT,
          "internal-contract" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_ENTRY_IMSA_DRAIN,
          "entry-imsa-drain" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_ENTRY_WDS_DRAIN,
          "entry-wds-drain" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_ENTRY_WDS_CONTINUITY,
          "entry-wds-continuity" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_ORIGIN_CLOCK, "origin-clock" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_SLOT_START_CLOCK,
          "slot-start-clock" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_SLOT_START_DEADLINE,
          "slot-start-deadline" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REGISTRATION_SEND,
          "registration-send" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REGISTRATION_RESPONSE,
          "registration-response" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REGISTRATION_MISSING,
          "registration-missing" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REGISTRATION_NONZERO,
          "registration-nonzero" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REQUEST_WINDOW_RX,
          "request-window-rx" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REQUEST_WINDOW_DEADLINE,
          "request-window-deadline" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_SLOT_END_RX, "slot-end-rx" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_SLOT_END_DEADLINE,
          "slot-end-deadline" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_UNEXPECTED_RESPONSE,
          "unexpected-response" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_TRANSACTION, "transaction" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_CUTOFF_CLOCK, "cutoff-clock" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_CUTOFF_WDS_DRAIN,
          "cutoff-wds-drain" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_CUTOFF_WDS_CONTINUITY,
          "cutoff-wds-continuity" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_POST_DELAY_CLOCK,
          "post-delay-clock" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_POST_DELAY_DEADLINE,
          "post-delay-deadline" },
    };
    static const struct {
        enum expose_qmi_imsa_pre_window_response_result value;
        const char *name;
    } response_names[] = {
        { EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_ZERO, "zero" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_WIRE, "wire" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_STATUS, "status" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_MISSING, "missing" },
        { EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_NONZERO, "nonzero" },
    };
    static const struct {
        enum expose_qmi_imsa_entry_drain_failure_class value;
        const char *name;
    } entry_drain_failures[] = {
        { EXPOSE_QMI_IMSA_ENTRY_DRAIN_RECEIVE_STOPPED,
          "receive-stopped" },
        { EXPOSE_QMI_IMSA_ENTRY_DRAIN_RECEIVE_TRANSPORT,
          "receive-transport" },
        { EXPOSE_QMI_IMSA_ENTRY_DRAIN_PEER_MISMATCH, "peer-mismatch" },
        { EXPOSE_QMI_IMSA_ENTRY_DRAIN_PACKET_OVERSIZE,
          "packet-oversize" },
        { EXPOSE_QMI_IMSA_ENTRY_DRAIN_WIRE_INVALID, "wire-invalid" },
        { EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_INDICATION,
          "unexpected-indication" },
        { EXPOSE_QMI_IMSA_ENTRY_DRAIN_INDICATION_CAP, "indication-cap" },
        { EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_BOOTSTRAP_BIND_RESPONSE,
          "unexpected-bootstrap-bind-response" },
        {
          EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_BOOTSTRAP_INDICATIONS_RESPONSE,
          "unexpected-bootstrap-indications-response" },
        { EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_OTHER_RESPONSE,
          "unexpected-other-response" },
        { EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_PACKET_TYPE,
          "unexpected-packet-type" },
    };
    uint8_t packet[128];
    uint8_t zero[] = { 0u, 0u, 0u, 0u };
    uint8_t nonzero[] = { 1u, 0u, 0u, 0u };
    uint8_t short_value[] = { 0u, 0u, 0u };
    size_t packet_length;
    size_t index;
    unsigned int count;
    unsigned int slot;
    unsigned int indications;
    unsigned int message_id;
    unsigned int packet_type;
    uint32_t offset_ms = UINT32_MAX;
    enum expose_qmi_imsa_entry_drain_failure_class receive_failure;

    CHECK(EXPOSE_QMI_IMSA_REGISTRATION_REQUEST_MESSAGE == 0x0020u);
    CHECK(EXPOSE_QMI_IMSA_VOICE_REQUEST_MESSAGE == 0x0021u);
    CHECK(EXPOSE_QMI_IMSA_BOOTSTRAP_INDICATIONS_REQUEST_MESSAGE == 0x0022u);
    CHECK(EXPOSE_QMI_IMSA_REGISTRATION_INDICATION_MESSAGE == 0x0023u);
    CHECK(EXPOSE_QMI_IMSA_SERVICES_INDICATION_MESSAGE == 0x0024u);
    CHECK(EXPOSE_QMI_IMSA_BOOTSTRAP_BIND_REQUEST_MESSAGE == 0x0033u);
    CHECK(EXPOSE_QMI_IMSA_REGISTRATION_REQUEST_MESSAGE !=
        EXPOSE_QMI_IMSA_REGISTRATION_INDICATION_MESSAGE);
    CHECK(EXPOSE_QMI_IMSA_VOICE_REQUEST_MESSAGE !=
        EXPOSE_QMI_IMSA_SERVICES_INDICATION_MESSAGE);
    CHECK(EXPOSE_QMI_IMSA_PRE_WINDOW_SLOTS == 60u);
    CHECK(EXPOSE_QMI_IMSA_PRE_WINDOW_SLOT_MS == 1000u);
    CHECK(EXPOSE_QMI_IMSA_PRE_WINDOW_REQUEST_DEADLINE_MS == 900u);
    CHECK(EXPOSE_QMI_IMSA_PRE_WINDOW_MAX_LATE_MS == 100u);
    CHECK(EXPOSE_QMI_IMSA_PRE_WINDOW_WINDOW_MS == 60000u);
    CHECK(EXPOSE_QMI_IMSA_PRE_WINDOW_POST_DELAY_MS == 8000u);
    CHECK(EXPOSE_QMI_IMSA_PRE_WINDOW_POST_DELAY_OFFSET_MS == 68000u);
    CHECK(EXPOSE_QMI_IMSA_PRE_WINDOW_DRAIN_CHECKPOINTS == 61u);
    CHECK(EXPOSE_QMI_IMSA_PRE_WINDOW_WDS_DRAINS == 2u);
    CHECK(EXPOSE_QMI_IMSA_PRE_WINDOW_IMSA_INDICATION_CAP == 64u);
    CHECK(EXPOSE_QMI_IMSA_PRE_WINDOW_INITIAL_TRANSACTION == 3u);
    CHECK(EXPOSE_QMI_IMSA_PRE_WINDOW_IMS_WDS_TRANSACTION == 8u);
    CHECK(EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE == 0);
    CHECK(EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_INFRASTRUCTURE_INVALID == 1);
    CHECK(EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_SEMANTIC_CONTINUITY_INVALID == 2);
    CHECK(EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_NOT_ATTEMPTED == 3);

    for (message_id = 0u; message_id <= UINT16_MAX; message_id++)
        CHECK(expose_qmi_imsa_indication_message_is_expected(
            (uint16_t)message_id) ==
            (message_id == EXPOSE_QMI_IMSA_REGISTRATION_INDICATION_MESSAGE ||
             message_id == EXPOSE_QMI_IMSA_SERVICES_INDICATION_MESSAGE));

    CHECK(sizeof(entry_drain_failures) /
        sizeof(entry_drain_failures[0]) == 11u);
    for (index = 0u;
            index < sizeof(entry_drain_failures) /
                sizeof(entry_drain_failures[0]); index++) {
        CHECK(strcmp(expose_qmi_imsa_entry_drain_failure_class_name(
            entry_drain_failures[index].value),
            entry_drain_failures[index].name) == 0);
        for (count = 0u;
                count <=
                    EXPOSE_QMI_IMSA_PRE_WINDOW_IMSA_INDICATION_CAP + 1u;
                count++)
            CHECK(expose_qmi_imsa_entry_drain_failure_is_valid(
                entry_drain_failures[index].value, count) ==
                (count <= EXPOSE_QMI_IMSA_PRE_WINDOW_IMSA_INDICATION_CAP &&
                 (entry_drain_failures[index].value ==
                    EXPOSE_QMI_IMSA_ENTRY_DRAIN_INDICATION_CAP) ==
                 (count ==
                    EXPOSE_QMI_IMSA_PRE_WINDOW_IMSA_INDICATION_CAP)));
    }
    CHECK(expose_qmi_imsa_entry_drain_failure_class_name(
        (enum expose_qmi_imsa_entry_drain_failure_class)-1) == NULL);
    CHECK(expose_qmi_imsa_entry_drain_failure_class_name(
        (enum expose_qmi_imsa_entry_drain_failure_class)11) == NULL);
    CHECK(!expose_qmi_imsa_entry_drain_failure_is_valid(
        (enum expose_qmi_imsa_entry_drain_failure_class)-1, 0u));
    CHECK(!expose_qmi_imsa_entry_drain_failure_is_valid(
        (enum expose_qmi_imsa_entry_drain_failure_class)11, 0u));

    for (packet_type = 0u; packet_type <= UINT8_MAX; packet_type++) {
        for (message_id = 0u; message_id <= UINT16_MAX; message_id++) {
            enum expose_qmi_imsa_entry_drain_failure_class expected;

            if (packet_type == 4u)
                expected =
                    EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_INDICATION;
            else if (packet_type != 2u)
                expected =
                    EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_PACKET_TYPE;
            else if (message_id ==
                    EXPOSE_QMI_IMSA_BOOTSTRAP_BIND_REQUEST_MESSAGE)
                expected =
                    EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_BOOTSTRAP_BIND_RESPONSE;
            else if (message_id ==
                    EXPOSE_QMI_IMSA_BOOTSTRAP_INDICATIONS_REQUEST_MESSAGE)
                expected =
                    EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_BOOTSTRAP_INDICATIONS_RESPONSE;
            else
                expected =
                    EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_OTHER_RESPONSE;
            CHECK(expose_qmi_imsa_entry_drain_unexpected_packet_class(
                (uint8_t)packet_type, (uint16_t)message_id) == expected);
        }
    }

    CHECK(expose_qmi_imsa_entry_drain_receive_failure_class(EINTR, 1u,
        &receive_failure) == 0);
    CHECK(receive_failure == EXPOSE_QMI_IMSA_ENTRY_DRAIN_RECEIVE_STOPPED);
    CHECK(expose_qmi_imsa_entry_drain_receive_failure_class(EIO, 0u,
        &receive_failure) == 0);
    CHECK(receive_failure == EXPOSE_QMI_IMSA_ENTRY_DRAIN_RECEIVE_TRANSPORT);
    CHECK(expose_qmi_imsa_entry_drain_receive_failure_class(EIO, 1u,
        &receive_failure) == 0);
    CHECK(receive_failure == EXPOSE_QMI_IMSA_ENTRY_DRAIN_RECEIVE_TRANSPORT);
    CHECK(expose_qmi_imsa_entry_drain_receive_failure_class(EINTR, 0u,
        &receive_failure) != 0);
    CHECK(expose_qmi_imsa_entry_drain_receive_failure_class(EAGAIN, 0u,
        &receive_failure) != 0);
    CHECK(expose_qmi_imsa_entry_drain_receive_failure_class(EIO, 2u,
        &receive_failure) != 0);
    CHECK(expose_qmi_imsa_entry_drain_receive_failure_class(EIO, 0u,
        NULL) != 0);

    /* Entry uses its own counter; the 65th accepted-shape indication is not
     * credited and therefore cannot make a capped drain look clean. */
    indications = 0u;
    for (index = 0u;
            index < EXPOSE_QMI_IMSA_PRE_WINDOW_IMSA_INDICATION_CAP; index++)
        CHECK(expose_qmi_imsa_pre_window_credit_indication(
            &indications) == 0);
    CHECK(indications == 64u);
    CHECK(expose_qmi_imsa_pre_window_credit_indication(&indications) != 0);
    CHECK(indications == 64u);

    /* A slot shares one counter across its request-window pump, slot-end pump,
     * and endpoint drain; splitting those calls must not reset the cap. */
    indications = 0u;
    for (index = 0u; index < 32u; index++)
        CHECK(expose_qmi_imsa_pre_window_credit_indication(
            &indications) == 0);
    for (; index < EXPOSE_QMI_IMSA_PRE_WINDOW_IMSA_INDICATION_CAP; index++)
        CHECK(expose_qmi_imsa_pre_window_credit_indication(
            &indications) == 0);
    CHECK(indications == 64u);
    CHECK(expose_qmi_imsa_pre_window_credit_indication(&indications) != 0);
    CHECK(indications == 64u);
    CHECK(expose_qmi_imsa_pre_window_credit_indication(NULL) != 0);
    for (index = 0; index < sizeof(strategies) / sizeof(strategies[0]);
            index++)
        CHECK(strcmp(expose_qmi_imsa_pre_window_strategy_name(
            strategies[index].value), strategies[index].name) == 0);
    CHECK(expose_qmi_imsa_pre_window_strategy_name(
        (enum expose_qmi_imsa_pre_window_strategy)99) == NULL);
    for (index = 0; index < sizeof(boundaries) / sizeof(boundaries[0]);
            index++)
        CHECK(strcmp(expose_qmi_imsa_pre_window_boundary_name(
            boundaries[index].value), boundaries[index].name) == 0);
    CHECK(expose_qmi_imsa_pre_window_boundary_name(
        (enum expose_qmi_imsa_pre_window_boundary)99) == NULL);
    for (index = 0; index < sizeof(reasons) / sizeof(reasons[0]); index++)
        CHECK(strcmp(expose_qmi_imsa_pre_window_invalid_reason_name(
            reasons[index].value), reasons[index].name) == 0);
    CHECK(expose_qmi_imsa_pre_window_invalid_reason_name(
        (enum expose_qmi_imsa_pre_window_invalid_reason)99) == NULL);
    for (index = 0; index < sizeof(checks) / sizeof(checks[0]); index++)
        CHECK(strcmp(expose_qmi_imsa_pre_window_failed_check_name(
            checks[index].value), checks[index].name) == 0);
    CHECK(expose_qmi_imsa_pre_window_failed_check_name(
        (enum expose_qmi_imsa_pre_window_failed_check)99) == NULL);
    for (index = 0; index <
            sizeof(response_names) / sizeof(response_names[0]); index++)
        CHECK(strcmp(expose_qmi_imsa_pre_window_response_result_name(
            response_names[index].value), response_names[index].name) == 0);
    CHECK(expose_qmi_imsa_pre_window_response_result_name(
        (enum expose_qmi_imsa_pre_window_response_result)99) == NULL);

    CHECK(expose_qmi_imsa_pre_window_receive_errno(EAGAIN, 0u) ==
        EXPOSE_QMI_IMSA_PRE_WINDOW_RECEIVE_EMPTY);
    CHECK(expose_qmi_imsa_pre_window_receive_errno(EWOULDBLOCK, 0u) ==
        EXPOSE_QMI_IMSA_PRE_WINDOW_RECEIVE_EMPTY);
    CHECK(expose_qmi_imsa_pre_window_receive_errno(EINTR, 0u) ==
        EXPOSE_QMI_IMSA_PRE_WINDOW_RECEIVE_RETRY);
    CHECK(expose_qmi_imsa_pre_window_receive_errno(EINTR, 1u) ==
        EXPOSE_QMI_IMSA_PRE_WINDOW_RECEIVE_FAIL);
    CHECK(expose_qmi_imsa_pre_window_receive_errno(EIO, 0u) ==
        EXPOSE_QMI_IMSA_PRE_WINDOW_RECEIVE_FAIL);
    CHECK(expose_qmi_imsa_pre_window_receive_errno(EAGAIN, 2u) ==
        EXPOSE_QMI_IMSA_PRE_WINDOW_RECEIVE_FAIL);

    CHECK(expose_qmi_imsa_pre_window_datagram_complete(7u, 7));
    CHECK(!expose_qmi_imsa_pre_window_datagram_complete(7u, -1));
    CHECK(!expose_qmi_imsa_pre_window_datagram_complete(7u, 0));
    CHECK(!expose_qmi_imsa_pre_window_datagram_complete(7u, 6));
    CHECK(!expose_qmi_imsa_pre_window_datagram_complete(7u, 8));

    for (slot = 0u; slot <= EXPOSE_QMI_IMSA_PRE_WINDOW_SLOTS; slot++) {
        struct expose_qmi_imsa_pre_window_progress progress;
        struct expose_qmi_imsa_pre_window_progress broken;
        int strategy;

        CHECK(expose_qmi_imsa_pre_window_offset_ms(slot, &offset_ms) == 0);
        CHECK(offset_ms == slot * EXPOSE_QMI_IMSA_PRE_WINDOW_SLOT_MS);
        for (strategy = EXPOSE_QMI_IMSA_PRE_WINDOW_QUERY_REGISTRATION;
                strategy <= EXPOSE_QMI_IMSA_PRE_WINDOW_QUIET_RX;
                strategy++) {
            unsigned int requests = strategy ==
                EXPOSE_QMI_IMSA_PRE_WINDOW_QUERY_REGISTRATION ? slot : 0u;

            CHECK(expose_qmi_imsa_pre_window_expected_progress(
                (enum expose_qmi_imsa_pre_window_strategy)strategy, slot, 0u,
                &progress) == 0);
            CHECK(progress.slots_completed == slot);
            CHECK(progress.imsa_drain_checkpoints == slot + 1u);
            CHECK(progress.ims_wds_drains == 1u);
            CHECK(progress.imsa_registration_requests == requests);
            CHECK(progress.imsa_response_successes == requests);
            CHECK(progress.imsa_registration_present == requests);
            CHECK(progress.imsa_registration_nonzero == 0u);
            CHECK(progress.imsa_next_transaction == 3u + requests);
            CHECK(progress.ims_wds_next_transaction == 8u);
            CHECK(expose_qmi_imsa_pre_window_progress_is_exact(
                (enum expose_qmi_imsa_pre_window_strategy)strategy, 0u,
                &progress));
#define BREAK_PROGRESS(member) do { \
    broken = progress; \
    broken.member++; \
    CHECK(!expose_qmi_imsa_pre_window_progress_is_exact( \
        (enum expose_qmi_imsa_pre_window_strategy)strategy, 0u, &broken)); \
} while (0)
            BREAK_PROGRESS(slots_completed);
            BREAK_PROGRESS(imsa_drain_checkpoints);
            BREAK_PROGRESS(ims_wds_drains);
            BREAK_PROGRESS(imsa_registration_requests);
            BREAK_PROGRESS(imsa_response_successes);
            BREAK_PROGRESS(imsa_registration_present);
            BREAK_PROGRESS(imsa_registration_nonzero);
            BREAK_PROGRESS(imsa_next_transaction);
            BREAK_PROGRESS(ims_wds_next_transaction);
#undef BREAK_PROGRESS
            if (slot == EXPOSE_QMI_IMSA_PRE_WINDOW_SLOTS) {
                CHECK(expose_qmi_imsa_pre_window_expected_progress(
                    (enum expose_qmi_imsa_pre_window_strategy)strategy, slot,
                    1u, &progress) == 0);
                CHECK(progress.ims_wds_drains == 2u);
                CHECK(expose_qmi_imsa_pre_window_progress_is_exact(
                    (enum expose_qmi_imsa_pre_window_strategy)strategy, 1u,
                    &progress));
            }
        }
    }
    CHECK(expose_qmi_imsa_pre_window_offset_ms(61u, &offset_ms) != 0);
    CHECK(expose_qmi_imsa_pre_window_offset_ms(0u, NULL) != 0);
    CHECK(expose_qmi_imsa_pre_window_expected_progress(
        EXPOSE_QMI_IMSA_PRE_WINDOW_QUERY_REGISTRATION, 61u, 0u,
        &(struct expose_qmi_imsa_pre_window_progress){ 0 }) != 0);
    CHECK(expose_qmi_imsa_pre_window_expected_progress(
        EXPOSE_QMI_IMSA_PRE_WINDOW_QUERY_REGISTRATION, 59u, 1u,
        &(struct expose_qmi_imsa_pre_window_progress){ 0 }) != 0);
    CHECK(expose_qmi_imsa_pre_window_expected_progress(
        (enum expose_qmi_imsa_pre_window_strategy)99, 0u, 0u,
        &(struct expose_qmi_imsa_pre_window_progress){ 0 }) != 0);
    CHECK(!expose_qmi_imsa_pre_window_progress_is_exact(
        EXPOSE_QMI_IMSA_PRE_WINDOW_QUIET_RX, 0u, NULL));

    CHECK(begin_imsa_pre_response(packet, sizeof(packet), &packet_length,
        3u, 0u, 0u) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x12u, zero,
        sizeof(zero)) == 0);
    CHECK(expose_qmi_imsa_pre_window_registration_response(packet,
        packet_length, 3u) == EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_ZERO);
    CHECK(expose_qmi_imsa_pre_window_registration_response(packet,
        packet_length, 4u) == EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_WIRE);
    packet[0] = 0x04u;
    CHECK(expose_qmi_imsa_pre_window_registration_response(packet,
        packet_length, 3u) == EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_WIRE);
    packet[0] = 0x02u;
    put_le16(packet + 3u, EXPOSE_QMI_IMSA_VOICE_REQUEST_MESSAGE);
    CHECK(expose_qmi_imsa_pre_window_registration_response(packet,
        packet_length, 3u) == EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_WIRE);
    put_le16(packet + 3u, EXPOSE_QMI_IMSA_REGISTRATION_INDICATION_MESSAGE);
    CHECK(expose_qmi_imsa_pre_window_registration_response(packet,
        packet_length, 3u) == EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_WIRE);
    put_le16(packet + 3u, EXPOSE_QMI_IMSA_SERVICES_INDICATION_MESSAGE);
    CHECK(expose_qmi_imsa_pre_window_registration_response(packet,
        packet_length, 3u) == EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_WIRE);

    CHECK(begin_imsa_pre_response(packet, sizeof(packet), &packet_length,
        3u, 0u, 0u) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x12u, zero,
        sizeof(zero)) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x12u, zero,
        sizeof(zero)) == 0);
    CHECK(expose_qmi_imsa_pre_window_registration_response(packet,
        packet_length, 3u) == EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_WIRE);

    CHECK(begin_imsa_pre_response(packet, sizeof(packet), &packet_length,
        3u, 0u, 0u) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x02u, zero,
        sizeof(zero)) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x12u, zero,
        sizeof(zero)) == 0);
    CHECK(expose_qmi_imsa_pre_window_registration_response(packet,
        packet_length, 3u) == EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_WIRE);

    CHECK(begin_imsa_pre_response(packet, sizeof(packet), &packet_length,
        3u, 0u, 0u) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x12u, zero,
        sizeof(zero)) == 0);
    packet[8] = 3u;
    CHECK(expose_qmi_imsa_pre_window_registration_response(packet,
        packet_length, 3u) == EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_WIRE);

    CHECK(begin_imsa_pre_response(packet, sizeof(packet), &packet_length,
        3u, 0u, 0u) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x12u, zero,
        sizeof(zero)) == 0);
    packet[7] = 0x10u;
    CHECK(expose_qmi_imsa_pre_window_registration_response(packet,
        packet_length, 3u) == EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_WIRE);

    CHECK(begin_imsa_pre_response(packet, sizeof(packet), &packet_length,
        3u, 0u, 0u) == 0);
    CHECK(expose_qmi_imsa_pre_window_registration_response(packet,
        packet_length, 3u) == EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_MISSING);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x12u, nonzero,
        sizeof(nonzero)) == 0);
    CHECK(expose_qmi_imsa_pre_window_registration_response(packet,
        packet_length, 3u) == EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_NONZERO);

    CHECK(begin_imsa_pre_response(packet, sizeof(packet), &packet_length,
        3u, 1u, 42u) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x12u, zero,
        sizeof(zero)) == 0);
    CHECK(expose_qmi_imsa_pre_window_registration_response(packet,
        packet_length, 3u) == EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_STATUS);

    CHECK(begin_imsa_pre_response(packet, sizeof(packet), &packet_length,
        3u, 0u, 0u) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x12u,
        short_value, sizeof(short_value)) == 0);
    CHECK(expose_qmi_imsa_pre_window_registration_response(packet,
        packet_length, 3u) == EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_WIRE);
    packet[5]++;
    CHECK(expose_qmi_imsa_pre_window_registration_response(packet,
        packet_length, 3u) == EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_WIRE);
    return 0;
}

static int test_final_observation_contract(void) {
    static const struct {
        enum expose_qmi_wds_final_observation_strategy value;
        const char *name;
    } strategies[] = {
        { EXPOSE_QMI_WDS_FINAL_OBSERVATION_PAIRED_IMSA,
          "paired-imsa-16x3s" },
        { EXPOSE_QMI_WDS_FINAL_OBSERVATION_QUIET_WDS_RX,
          "quiet-wds-rx-16x3s" },
    };
    static const struct {
        enum expose_qmi_wds_final_observation_boundary value;
        const char *name;
    } boundaries[] = {
        { EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_ENTRY, "entry" },
        { EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_START,
          "slot-start" },
        { EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_POST_SUBSLOTS,
          "slot-post-subslots" },
        { EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_WINDOW_END,
          "window-end" },
    };
    static const struct {
        enum expose_qmi_wds_final_observation_invalid_reason value;
        const char *name;
    } reasons[] = {
        { EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_PREREQUISITE,
          "prerequisite" },
        { EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_CLOCK, "clock" },
        { EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_DEADLINE, "deadline" },
        { EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_WDS_DRAIN, "wds-drain" },
        { EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_WDS_CONTINUITY,
          "wds-continuity" },
        { EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_IMSA_DRAIN,
          "imsa-drain" },
        { EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_REGISTRATION_QUERY,
          "registration-query" },
        { EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_VOICE_QUERY,
          "voice-query" },
        { EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_TRANSACTION,
          "transaction" },
        { EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_OBSERVER, "observer" },
    };
    uint8_t connected[32];
    uint8_t disconnected[32];
    size_t connected_length;
    size_t disconnected_length;
    size_t index;
    uint32_t offset_ms = UINT32_MAX;
    struct expose_qmi_wds_connected_observation observation = { 0 };

    CHECK(EXPOSE_QMI_WDS_FINAL_OBSERVATION_SLOTS == 16u);
    CHECK(EXPOSE_QMI_WDS_FINAL_OBSERVATION_SLOT_MS == 3000u);
    CHECK(EXPOSE_QMI_WDS_FINAL_OBSERVATION_SUBSLOT_MS == 1000u);
    CHECK(EXPOSE_QMI_WDS_FINAL_OBSERVATION_REQUEST_DEADLINE_MS == 900u);
    CHECK(EXPOSE_QMI_WDS_FINAL_OBSERVATION_MAX_LATE_MS == 100u);
    CHECK(EXPOSE_QMI_WDS_FINAL_OBSERVATION_WINDOW_MS == 48000u);
    CHECK(EXPOSE_QMI_WDS_FINAL_OBSERVATION_WDS_DRAINS == 33u);
    CHECK(EXPOSE_QMI_WDS_FINAL_OBSERVATION_POLL_COMPLETE == 3);
    CHECK(EXPOSE_QMI_WDS_FINAL_OBSERVATION_QUIET_COMPLETE == 4);
    for (index = 0; index < sizeof(strategies) / sizeof(strategies[0]);
            index++)
        CHECK(strcmp(expose_qmi_wds_final_observation_strategy_name(
            strategies[index].value), strategies[index].name) == 0);
    CHECK(expose_qmi_wds_final_observation_strategy_name(
        (enum expose_qmi_wds_final_observation_strategy)99) == NULL);
    for (index = 0; index < sizeof(boundaries) / sizeof(boundaries[0]);
            index++)
        CHECK(strcmp(expose_qmi_wds_final_observation_boundary_name(
            boundaries[index].value), boundaries[index].name) == 0);
    CHECK(expose_qmi_wds_final_observation_boundary_name(
        (enum expose_qmi_wds_final_observation_boundary)99) == NULL);
    for (index = 0; index < sizeof(reasons) / sizeof(reasons[0]); index++)
        CHECK(strcmp(expose_qmi_wds_final_observation_invalid_name(
            reasons[index].value), reasons[index].name) == 0);
    CHECK(expose_qmi_wds_final_observation_invalid_name(
        (enum expose_qmi_wds_final_observation_invalid_reason)99) == NULL);

    CHECK(expose_qmi_wds_final_observation_offset_ms(0u, 0u,
        &offset_ms) == 0 && offset_ms == 0u);
    CHECK(expose_qmi_wds_final_observation_offset_ms(0u, 900u,
        &offset_ms) == 0 && offset_ms == 900u);
    CHECK(expose_qmi_wds_final_observation_offset_ms(15u, 1900u,
        &offset_ms) == 0 && offset_ms == 46900u);
    CHECK(expose_qmi_wds_final_observation_offset_ms(15u, 2000u,
        &offset_ms) == 0 && offset_ms == 47000u);
    CHECK(expose_qmi_wds_final_observation_offset_ms(16u, 0u,
        &offset_ms) == 0 && offset_ms == 48000u);
    CHECK(expose_qmi_wds_final_observation_offset_ms(16u, 1u,
        &offset_ms) != 0);
    CHECK(expose_qmi_wds_final_observation_offset_ms(17u, 0u,
        &offset_ms) != 0);
    CHECK(expose_qmi_wds_final_observation_offset_ms(0u, 3001u,
        &offset_ms) != 0);
    CHECK(expose_qmi_wds_final_observation_offset_ms(0u, 0u, NULL) != 0);

    CHECK(begin_status_indication(connected, sizeof(connected),
        &connected_length, EXPOSE_QMI_WDS_CONNECTION_STATUS_CONNECTED,
        0u) == 0);
    CHECK(begin_status_indication(disconnected, sizeof(disconnected),
        &disconnected_length,
        EXPOSE_QMI_WDS_CONNECTION_STATUS_DISCONNECTED, 0u) == 0);
    CHECK(strcmp(expose_qmi_wds_final_age_3s_bucket_name(&observation),
        "absent") == 0);
    CHECK(expose_qmi_wds_final_observation_start(&observation, 1000) != 0);
    CHECK(expose_qmi_wds_connected_observe(&observation, connected,
        connected_length, 6u, 1000) == 0);
    CHECK(expose_qmi_wds_final_observation_start(&observation, 2000) == 0);
    CHECK(observation.final_observation_start_ms_present == 1u &&
        observation.final_observation_start_ms == 2000);
    CHECK(expose_qmi_wds_final_observation_start(&observation, 2000) != 0);
    CHECK(expose_qmi_wds_connected_observe(&observation, disconnected,
        disconnected_length, 6u, 4999) == 0);
    CHECK(observation.first_nonconnected_final_age_present == 1u &&
        observation.first_nonconnected_final_age_ms == 2999u &&
        strcmp(expose_qmi_wds_final_age_3s_bucket_name(&observation),
            "0") == 0);

    for (index = 0; index < 16u; index++) {
        char expected[3];
        int expected_length;
        int64_t origin_ms = 100000;
        int64_t transition_ms = origin_ms + (int64_t)index * 3000 + 2999;

        memset(&observation, 0, sizeof(observation));
        CHECK(expose_qmi_wds_connected_observe(&observation, connected,
            connected_length, 6u, origin_ms - 1) == 0);
        CHECK(expose_qmi_wds_final_observation_start(&observation,
            origin_ms) == 0);
        CHECK(expose_qmi_wds_connected_observe(&observation, disconnected,
            disconnected_length, 6u, transition_ms) == 0);
        expected_length = snprintf(expected, sizeof(expected), "%zu", index);
        CHECK(expected_length > 0 && (size_t)expected_length <
            sizeof(expected));
        CHECK(strcmp(expose_qmi_wds_final_age_3s_bucket_name(&observation),
            expected) == 0);
    }
    memset(&observation, 0, sizeof(observation));
    CHECK(expose_qmi_wds_connected_observe(&observation, connected,
        connected_length, 6u, 99999) == 0);
    CHECK(expose_qmi_wds_final_observation_start(&observation, 100000) == 0);
    CHECK(expose_qmi_wds_connected_observe(&observation, disconnected,
        disconnected_length, 6u, 148000) == 0);
    CHECK(strcmp(expose_qmi_wds_final_age_3s_bucket_name(&observation),
        "16plus") == 0);
    observation.first_nonconnected_final_age_present = 1u;
    observation.final_observation_start_ms_present = 0u;
    CHECK(expose_qmi_wds_final_age_3s_bucket_name(&observation) == NULL);
    CHECK(expose_qmi_wds_final_age_3s_bucket_name(NULL) == NULL);
    CHECK(expose_qmi_wds_final_observation_start(NULL, 0) != 0);
    return 0;
}

static int test_passive_connect_classification(void) {
    struct expose_qmi_wds_connected_observation observation = { 0 };
    static const struct {
        enum expose_qmi_wds_connected_failure failure;
        enum expose_qmi_wds_passive_connect_result expected;
    } semantic_cases[] = {
        { EXPOSE_QMI_WDS_CONNECTED_FAILURE_MALFORMED,
          EXPOSE_QMI_WDS_PASSIVE_CONNECT_MALFORMED },
        { EXPOSE_QMI_WDS_CONNECTED_FAILURE_NOT_CONNECTED,
          EXPOSE_QMI_WDS_PASSIVE_CONNECT_NOT_CONNECTED },
        { EXPOSE_QMI_WDS_CONNECTED_FAILURE_RECONFIGURATION,
          EXPOSE_QMI_WDS_PASSIVE_CONNECT_RECONFIGURATION },
        { EXPOSE_QMI_WDS_CONNECTED_FAILURE_WRONG_FAMILY,
          EXPOSE_QMI_WDS_PASSIVE_CONNECT_WRONG_FAMILY },
    };
    static const struct {
        enum expose_qmi_wds_passive_connect_result result;
        const char *name;
    } result_names[] = {
        { EXPOSE_QMI_WDS_PASSIVE_CONNECT_OK, "ok" },
        { EXPOSE_QMI_WDS_PASSIVE_CONNECT_OWNER_SETUP, "owner-setup" },
        { EXPOSE_QMI_WDS_PASSIVE_CONNECT_START_TRANSPORT,
          "start-transport" },
        { EXPOSE_QMI_WDS_PASSIVE_CONNECT_START_RESULT, "start-result" },
        { EXPOSE_QMI_WDS_PASSIVE_CONNECT_TIMEOUT, "timeout" },
        { EXPOSE_QMI_WDS_PASSIVE_CONNECT_WIRE, "wire" },
        { EXPOSE_QMI_WDS_PASSIVE_CONNECT_TRANSPORT, "transport" },
        { EXPOSE_QMI_WDS_PASSIVE_CONNECT_MALFORMED, "malformed" },
        { EXPOSE_QMI_WDS_PASSIVE_CONNECT_NOT_CONNECTED, "not-connected" },
        { EXPOSE_QMI_WDS_PASSIVE_CONNECT_RECONFIGURATION,
          "reconfiguration" },
        { EXPOSE_QMI_WDS_PASSIVE_CONNECT_WRONG_FAMILY, "wrong-family" },
        { EXPOSE_QMI_WDS_PASSIVE_CONNECT_TRANSACTION_INVARIANT,
          "transaction-invariant" },
        { EXPOSE_QMI_WDS_PASSIVE_CONNECT_OBSERVER_INVARIANT,
          "observer-invariant" },
    };
    static const struct {
        enum expose_qmi_wds_passive_connect_boundary boundary;
        const char *name;
        unsigned int wait_started;
    } boundaries[] = {
        { EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_BEFORE_START, "before-start", 0u },
        { EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_START_RESPONSE,
          "start-response", 0u },
        { EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_START_RESPONSE_OBSERVER,
          "start-response-observer", 0u },
        { EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_POST_START_WAIT,
          "post-start-wait", 1u },
        { EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_POST_OBSERVATION,
          "post-observation", 1u },
    };
    size_t index;

    for (index = 0; index < sizeof(result_names) / sizeof(result_names[0]);
            index++) {
        const char *name = expose_qmi_wds_passive_connect_result_name(
            result_names[index].result);

        CHECK(name != NULL && strcmp(name, result_names[index].name) == 0);
    }
    CHECK(expose_qmi_wds_passive_connect_result_name(
        (enum expose_qmi_wds_passive_connect_result)999) == NULL);
    for (index = 0; index < sizeof(boundaries) / sizeof(boundaries[0]);
            index++) {
        const char *name = expose_qmi_wds_passive_connect_boundary_name(
            boundaries[index].boundary);

        CHECK(name != NULL && strcmp(name, boundaries[index].name) == 0);
        CHECK(expose_qmi_wds_passive_connect_wait_started(
            boundaries[index].boundary) == boundaries[index].wait_started);
    }
    CHECK(expose_qmi_wds_passive_connect_boundary_name(
        (enum expose_qmi_wds_passive_connect_boundary)999) == NULL);
    CHECK(expose_qmi_wds_passive_connect_wait_started(
        (enum expose_qmi_wds_passive_connect_boundary)999) == 0u);

    CHECK(expose_qmi_wds_passive_wait_result(ETIMEDOUT) ==
        EXPOSE_QMI_WDS_PASSIVE_CONNECT_TIMEOUT);
    CHECK(expose_qmi_wds_passive_wait_result(EPROTO) ==
        EXPOSE_QMI_WDS_PASSIVE_CONNECT_WIRE);
    CHECK(expose_qmi_wds_passive_wait_result(EMSGSIZE) ==
        EXPOSE_QMI_WDS_PASSIVE_CONNECT_WIRE);
    CHECK(expose_qmi_wds_passive_wait_result(EIO) ==
        EXPOSE_QMI_WDS_PASSIVE_CONNECT_TRANSPORT);
    CHECK(expose_qmi_wds_passive_wait_result(EINVAL) ==
        EXPOSE_QMI_WDS_PASSIVE_CONNECT_TRANSPORT);

    CHECK(expose_qmi_wds_passive_observation_result(NULL) ==
        EXPOSE_QMI_WDS_PASSIVE_CONNECT_OBSERVER_INVARIANT);
    CHECK(expose_qmi_wds_passive_observation_result(&observation) ==
        EXPOSE_QMI_WDS_PASSIVE_CONNECT_OBSERVER_INVARIANT);
    for (index = 0; index < sizeof(semantic_cases) / sizeof(semantic_cases[0]);
            index++) {
        memset(&observation, 0, sizeof(observation));
        observation.failed = 1;
        observation.failure = semantic_cases[index].failure;
        /* Ancillary overlap never changes the first sticky semantic reason. */
        observation.malformed_seen = 1u;
        observation.reconfiguration_seen = 1u;
        observation.wrong_family_seen = 1u;
        CHECK(expose_qmi_wds_passive_observation_result(&observation) ==
            semantic_cases[index].expected);
        CHECK(expose_qmi_wds_passive_state_result(&observation, 7u) ==
            semantic_cases[index].expected);
    }

    memset(&observation, 0, sizeof(observation));
    CHECK(expose_qmi_wds_passive_state_result(&observation, 7u) ==
        EXPOSE_QMI_WDS_PASSIVE_CONNECT_OBSERVER_INVARIANT);
    observation.seen = 1u;
    CHECK(expose_qmi_wds_passive_state_result(&observation, 7u) ==
        EXPOSE_QMI_WDS_PASSIVE_CONNECT_OBSERVER_INVARIANT);
    observation.current_connected = 1u;
    CHECK(expose_qmi_wds_passive_state_result(&observation, 6u) ==
        EXPOSE_QMI_WDS_PASSIVE_CONNECT_TRANSACTION_INVARIANT);
    CHECK(expose_qmi_wds_passive_state_result(&observation, 8u) ==
        EXPOSE_QMI_WDS_PASSIVE_CONNECT_TRANSACTION_INVARIANT);
    CHECK(expose_qmi_wds_passive_state_result(&observation, 7u) ==
        EXPOSE_QMI_WDS_PASSIVE_CONNECT_OK);
    CHECK(expose_qmi_wds_passive_state_result(NULL, 7u) ==
        EXPOSE_QMI_WDS_PASSIVE_CONNECT_OBSERVER_INVARIANT);
    return 0;
}

static int test_statistics(void) {
    static const uint8_t packet[] = {
        0x02, 0x02, 0x00, 0x24, 0x00, 0x2b, 0x00,
        0x02, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x10, 0x04, 0x00, 0x01, 0x00, 0x00, 0x00,
        0x11, 0x04, 0x00, 0x02, 0x00, 0x00, 0x00,
        0x19, 0x08, 0x00, 0x03, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x00,
        0x1a, 0x08, 0x00, 0x04, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x00,
    };
    uint8_t malformed[sizeof(packet)];
    struct expose_qmi_wds_statistics before;
    struct expose_qmi_wds_statistics after;

    CHECK(expose_qmi_wds_parse_statistics(packet, sizeof(packet),
        &before) == 0);
    CHECK(before.tx_packets == 1u && before.rx_packets == 2u &&
        before.tx_bytes == 3u && before.rx_bytes == 4u);
    after = before;
    after.tx_packets++;
    after.rx_packets++;
    after.tx_bytes++;
    after.rx_bytes++;
    CHECK(expose_qmi_wds_statistics_increased(&before, &after));
    after.rx_bytes = before.rx_bytes;
    CHECK(!expose_qmi_wds_statistics_increased(&before, &after));
    after = before;
    after.tx_packets = 0; /* Reset/wrap is not phase credit. */
    CHECK(!expose_qmi_wds_statistics_increased(&before, &after));

    memcpy(malformed, packet, sizeof(packet));
    malformed[14] = 0x12; /* Required TX packet TLV absent. */
    CHECK(expose_qmi_wds_parse_statistics(malformed, sizeof(malformed),
        &before) != 0);
    memcpy(malformed, packet, sizeof(packet));
    malformed[15] = 0x08; /* Wrong width. */
    CHECK(expose_qmi_wds_parse_statistics(malformed, sizeof(malformed),
        &before) != 0);
    CHECK(expose_qmi_wds_parse_statistics(packet, sizeof(packet) - 1u,
        &before) != 0);
    return 0;
}

static int test_ipv4_settings(void) {
    static const uint8_t packet[] = {
        0x02, 0x03, 0x00, 0x2d, 0x00, 0x35, 0x00,
        0x02, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x15, 0x04, 0x00, 0x01, 0x00, 0x00, 0x00,
        0x16, 0x04, 0x00, 0x02, 0x00, 0x00, 0x00,
        0x1e, 0x04, 0x00, 0x03, 0x00, 0x00, 0x00,
        0x20, 0x04, 0x00, 0x04, 0x00, 0x00, 0x00,
        0x21, 0x04, 0x00, 0x05, 0x00, 0x00, 0x00,
        0x29, 0x04, 0x00, 0x06, 0x00, 0x00, 0x00,
        0x2b, 0x01, 0x00, 0x04,
    };
    static const uint8_t expected_request[] = {
        0x10, 0x04, 0x00, 0x10, 0xa3, 0x00, 0x00,
    };
    uint8_t request[16];
    uint8_t malformed[sizeof(packet)];
    size_t request_length = 0;
    struct expose_qmi_wds_ipv4_settings settings;

    CHECK(expose_qmi_wds_build_current_settings_request(request,
        sizeof(expected_request) - 1u, &request_length) != 0);
    CHECK(expose_qmi_wds_build_current_settings_request(request,
        sizeof(request), &request_length) == 0);
    CHECK(request_length == sizeof(expected_request) &&
        memcmp(request, expected_request, sizeof(expected_request)) == 0);
    CHECK(expose_qmi_wds_parse_ipv4_settings(packet, sizeof(packet),
        &settings) == 0);
    CHECK(settings.dns_primary == 1u && settings.dns_secondary == 2u &&
        settings.dns_secondary_present && settings.address == 3u &&
        settings.gateway == 4u && settings.netmask == 5u &&
        settings.mtu == 6u);

    memcpy(malformed, packet, sizeof(packet));
    malformed[21] = 0x15; /* Duplicate primary DNS. */
    CHECK(expose_qmi_wds_parse_ipv4_settings(malformed, sizeof(malformed),
        &settings) != 0);
    memcpy(malformed, packet, sizeof(packet));
    malformed[28] = 0x40; /* Required address absent. */
    CHECK(expose_qmi_wds_parse_ipv4_settings(malformed, sizeof(malformed),
        &settings) != 0);
    memcpy(malformed, packet, sizeof(packet));
    malformed[59] = 0x06; /* IPv6 is not the general IPv4 lease. */
    CHECK(expose_qmi_wds_parse_ipv4_settings(malformed, sizeof(malformed),
        &settings) != 0);
    return 0;
}

static int test_nas_auto_register_cellular_done_projection(void) {
    static const struct {
        int dms_status;
        int pre_status;
        int wds_status;
        enum expose_qmi_nas_auto_register_cellular_done_gate gate;
        unsigned int dms_success;
    } no_action_cases[] = {
        { -1, EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_NOT_ATTEMPTED, 1,
          EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_DMS, 0u },
        { 1, EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_NOT_ATTEMPTED, 1,
          EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_DMS, 0u },
        { 0, EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_NOT_ATTEMPTED, 1,
          EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_PRE_WINDOW, 1u },
        { 0, EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE, -1,
          EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_POST_GENERAL_WDS,
          1u },
        { 0, EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE, 1,
          EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_POST_GENERAL_WDS,
          1u },
    };
    static const struct {
        int continuity_status;
        int readiness_status;
        int imsa_status;
        enum expose_qmi_nas_auto_register_cellular_done_continuity_result
            result;
        unsigned int readiness_slots;
    } terminal_cases[] = {
        { EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_SURVIVED,
          EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_COMPLETE,
          EXPOSE_QMI_WDS_FINAL_OBSERVATION_QUIET_COMPLETE,
          EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_SURVIVED,
          EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_SLOTS },
        { EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_TARGET_DISCONNECTED,
          EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED,
          EXPOSE_QMI_WDS_FINAL_OBSERVATION_TARGET_DISCONNECTED_COMPLETE,
          EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_TARGET_DISCONNECTED,
          0u },
        { EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NON_TARGET,
          EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED,
          EXPOSE_QMI_WDS_FINAL_OBSERVATION_NON_TARGET_COMPLETE,
          EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_NON_TARGET,
          0u },
    };
    struct expose_qmi_nas_auto_register_cellular_done_projection projection;
    size_t index;
    int dms_status;
    int pre_status;
    int wds_status;
    int action_status;
    int continuity_status;
    int readiness_status;
    unsigned int serving;
    unsigned int legacy;
    int imsa_status;

    CHECK(strcmp(EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_MARKER,
        "nas_auto_register_cellular_done phase=invalid") == 0);
    CHECK(strcmp(EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_FAMILY,
        "nas-auto-register-cellular-done-invalid-v1") == 0);
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE
    CHECK(strcmp(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_FIELD_ORDER,
        "cellular-done-invalid-21-field-order-v5") == 0);
#elif defined(EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE)
    CHECK(strcmp(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_FIELD_ORDER,
        "cellular-done-invalid-20-field-order-v4") == 0);
#elif defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE)
    CHECK(strcmp(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_FIELD_ORDER,
        "cellular-done-invalid-19-field-order-v3") == 0);
#elif defined(EXPOSE_RUNG17B_DIAGNOSTIC_PRE_WINDOW_ENTRY_BLOCKER)
    CHECK(strcmp(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_FIELD_ORDER,
        "cellular-done-invalid-18-field-order-v2") == 0);
#else
    CHECK(strcmp(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_FIELD_ORDER,
        "cellular-done-invalid-17-field-order-v1") == 0);
#endif
    CHECK(strcmp(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_CARDINALITY,
        "exactly-one-on-projected-failure-otherwise-zero") == 0);
    CHECK(strcmp(expose_qmi_nas_auto_register_cellular_done_gate_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_DMS), "dms") == 0);
    CHECK(strcmp(expose_qmi_nas_auto_register_cellular_done_gate_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_PRE_WINDOW),
        "pre-window") == 0);
    CHECK(strcmp(expose_qmi_nas_auto_register_cellular_done_gate_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_POST_GENERAL_WDS),
        "post-general-wds") == 0);
    CHECK(strcmp(expose_qmi_nas_auto_register_cellular_done_gate_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_CELLULAR_FIXED),
        "cellular-fixed") == 0);
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE
    CHECK(strcmp(expose_qmi_nas_auto_register_cellular_done_gate_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_IMS_LINK_LIVENESS),
        "ims-link-liveness") == 0);
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE
    CHECK(strcmp(expose_qmi_nas_auto_register_cellular_done_gate_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_NAS_OWNER_LIFETIME),
        "nas-owner-lifetime") == 0);
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE
    CHECK(strcmp(expose_qmi_nas_auto_register_cellular_done_gate_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_IMS_WDS_SECOND_START),
        "ims-wds-second-start") == 0);
#endif
    CHECK(expose_qmi_nas_auto_register_cellular_done_gate_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_NONE) == NULL);
    CHECK(strcmp(expose_qmi_nas_auto_register_cellular_done_action_state_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_BEFORE_PREFIX),
        "before-prefix") == 0);
    CHECK(strcmp(expose_qmi_nas_auto_register_cellular_done_action_state_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_CUTOFF),
        "cutoff") == 0);
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE
    CHECK(strcmp(expose_qmi_nas_auto_register_cellular_done_action_state_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_LIVENESS_PREPARE),
        "liveness-prepare") == 0);
    CHECK(strcmp(expose_qmi_nas_auto_register_cellular_done_action_state_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_LIVENESS_SLOT4),
        "liveness-slot4") == 0);
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE
    CHECK(strcmp(expose_qmi_nas_auto_register_cellular_done_action_state_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_OWNER_CUTOFF),
        "owner-cutoff") == 0);
    CHECK(strcmp(expose_qmi_nas_auto_register_cellular_done_action_state_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_OWNER_RELEASE),
        "owner-release") == 0);
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE
    CHECK(strcmp(expose_qmi_nas_auto_register_cellular_done_action_state_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_IMS_WDS_SECOND_START),
        "ims-wds-second-start") == 0);
#endif
    CHECK(strcmp(
        expose_qmi_nas_auto_register_cellular_done_continuity_state_name(
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_CONTINUITY_BEFORE_ENTRY),
        "before-entry") == 0);
    CHECK(strcmp(
        expose_qmi_nas_auto_register_cellular_done_continuity_state_name(
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_CONTINUITY_TERMINAL),
        "terminal") == 0);
    CHECK(strcmp(
        expose_qmi_nas_auto_register_cellular_done_continuity_result_name(
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_ABSENT),
        "absent") == 0);
    CHECK(strcmp(
        expose_qmi_nas_auto_register_cellular_done_continuity_result_name(
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_SURVIVED),
        "survived") == 0);
    CHECK(strcmp(
        expose_qmi_nas_auto_register_cellular_done_continuity_result_name(
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_TARGET_DISCONNECTED),
        "target-disconnected") == 0);
    CHECK(strcmp(
        expose_qmi_nas_auto_register_cellular_done_continuity_result_name(
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_NON_TARGET),
        "non-target") == 0);
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE
    CHECK(strcmp(
        expose_qmi_nas_auto_register_cellular_done_continuity_result_name(
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_INFRASTRUCTURE_INVALID),
        "infrastructure-invalid") == 0);
#endif
    CHECK(strcmp(
        expose_qmi_nas_auto_register_cellular_done_fixed_failure_name(
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_FIXED_NONE),
        "none") == 0);
    CHECK(strcmp(
        expose_qmi_nas_auto_register_cellular_done_fixed_failure_name(
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_FIXED_SYSHEALTH),
        "syshealth") == 0);
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_PRE_WINDOW_ENTRY_BLOCKER
    CHECK(strcmp(expose_qmi_nas_auto_register_pre_window_entry_blocker_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_NOT_REACHED),
        "not-reached") == 0);
    CHECK(strcmp(expose_qmi_nas_auto_register_pre_window_entry_blocker_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_IMS_WDS_PREFIX),
        "ims-wds-prefix") == 0);
    CHECK(strcmp(expose_qmi_nas_auto_register_pre_window_entry_blocker_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_DFS_POLICY_PREFIX),
        "dfs-policy-prefix") == 0);
    CHECK(strcmp(expose_qmi_nas_auto_register_pre_window_entry_blocker_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_POST_DFS_SETTINGS),
        "post-dfs-settings") == 0);
    CHECK(strcmp(expose_qmi_nas_auto_register_pre_window_entry_blocker_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_NONE),
        "none") == 0);
    CHECK(expose_qmi_nas_auto_register_pre_window_entry_blocker_name(
        (enum expose_qmi_nas_auto_register_pre_window_entry_blocker)-1) ==
        NULL);
    CHECK(expose_qmi_nas_auto_register_pre_window_entry_blocker_name(
        (enum expose_qmi_nas_auto_register_pre_window_entry_blocker)
            (EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_NONE + 1)) ==
        NULL);
#endif

    for (index = 0u; index < sizeof(no_action_cases) /
            sizeof(no_action_cases[0]); index++) {
        CHECK(expose_qmi_nas_auto_register_cellular_done_no_action(
            no_action_cases[index].dms_status,
            no_action_cases[index].pre_status,
            no_action_cases[index].wds_status,
            EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_NOT_ATTEMPTED,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NOT_ATTEMPTED,
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED,
            1u, 0u, &projection) == 1);
        CHECK(projection.failed_gate == no_action_cases[index].gate);
        CHECK(projection.action_state ==
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_BEFORE_PREFIX);
        CHECK(projection.action_slots_completed == 0u);
        CHECK(projection.continuity_state ==
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_CONTINUITY_BEFORE_ENTRY);
        CHECK(projection.continuity_result ==
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_ABSENT);
        CHECK(projection.readiness_slots_completed == 0u);
        CHECK(projection.dms_success == no_action_cases[index].dms_success);
        CHECK(projection.imsa_pre_window_status ==
            (unsigned int)no_action_cases[index].pre_status);
        CHECK(projection.post_general_wds_success == 0u);
        CHECK(projection.nas_action_status ==
            EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_NOT_ATTEMPTED);
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE
        CHECK(projection.ims_link_liveness_status ==
            EXPOSE_QMI_IMS_LINK_LIVENESS_NOT_ATTEMPTED);
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE
        CHECK(projection.nas_owner_lifetime_status ==
            EXPOSE_QMI_NAS_OWNER_LIFETIME_NOT_ATTEMPTED);
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE
        CHECK(projection.ims_wds_second_start_status ==
            EXPOSE_QMI_IMS_WDS_SECOND_START_NOT_ATTEMPTED);
#endif
        CHECK(projection.nas_continuity_status ==
            EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NOT_ATTEMPTED);
        CHECK(projection.nas_readiness_status ==
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED);
        CHECK(projection.nas_serving_observation == 1u);
        CHECK(projection.nas_legacy_registration_one == 0u);
        CHECK(projection.expected_nas_legacy_registration_one == 0u);
        CHECK(projection.cellular_fixed_failure ==
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_FIXED_NONE);
    }
    CHECK(expose_qmi_nas_auto_register_cellular_done_no_action(0,
        EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_NOT_ATTEMPTED, 1,
        EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_NOT_ATTEMPTED,
        EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NOT_ATTEMPTED,
        EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED,
        1u, 0u, NULL) == 0);

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_PRE_WINDOW_ENTRY_BLOCKER
    {
        int ims_prefix;
        int dfs_prefix;
        int settings;

        for (ims_prefix = -1; ims_prefix <= 2; ims_prefix++) {
            for (dfs_prefix = -1; dfs_prefix <= 2; dfs_prefix++) {
                for (settings = -1; settings <= 2; settings++) {
                    enum expose_qmi_nas_auto_register_pre_window_entry_blocker
                        expected;
                    int expected_success;
                    int actual;

                    expected_success = ims_prefix != 0 || dfs_prefix != 0 ||
                        settings != 0;
                    if (ims_prefix != 0) {
                        expected =
                            EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_IMS_WDS_PREFIX;
                    } else if (dfs_prefix != 0) {
                        expected =
                            EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_DFS_POLICY_PREFIX;
                    } else {
                        expected =
                            EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_POST_DFS_SETTINGS;
                    }
                    memset(&projection, 0xa5, sizeof(projection));
                    actual =
                        expose_qmi_nas_auto_register_cellular_done_no_action_with_entry_blocker(
                            0,
                            EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_NOT_ATTEMPTED,
                            1,
                            EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_NOT_ATTEMPTED,
                            EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NOT_ATTEMPTED,
                            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED,
                            1u, 0u, ims_prefix, dfs_prefix, settings,
                            &projection);
                    CHECK(actual == expected_success);
                    if (expected_success) {
                        CHECK(projection.failed_gate ==
                            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_PRE_WINDOW);
                        CHECK(projection.pre_window_entry_blocker == expected);
                    } else {
                        const unsigned char *bytes =
                            (const unsigned char *)&projection;
                        size_t byte_index;

                        for (byte_index = 0u; byte_index < sizeof(projection);
                                byte_index++)
                            CHECK(bytes[byte_index] == 0xa5u);
                    }
                }
            }
        }
    }
    CHECK(
        expose_qmi_nas_auto_register_cellular_done_no_action_with_entry_blocker(
            -1, EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_NOT_ATTEMPTED, 1,
            EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_NOT_ATTEMPTED,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NOT_ATTEMPTED,
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED,
            1u, 0u, 1, 1, 1, &projection) == 1);
    CHECK(projection.pre_window_entry_blocker ==
        EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_NOT_REACHED);
    CHECK(
        expose_qmi_nas_auto_register_cellular_done_no_action_with_entry_blocker(
            0, EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE, 1,
            EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_NOT_ATTEMPTED,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NOT_ATTEMPTED,
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED,
            1u, 0u, 1, 1, 1, &projection) == 1);
    CHECK(projection.pre_window_entry_blocker ==
        EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_NONE);
    CHECK(
        expose_qmi_nas_auto_register_cellular_done_no_action_with_entry_blocker(
            0, EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_NOT_ATTEMPTED, 1,
            EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_NOT_ATTEMPTED,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NOT_ATTEMPTED,
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED,
            1u, 0u, 1, 0, 0, NULL) == 0);
#endif

    /* Exhaust the bounded producer domains.  Exactly the five source tuples
     * above may authorize a no-action projection. */
    for (dms_status = -2; dms_status <= 2; dms_status++) {
        for (pre_status = -1; pre_status <= 4; pre_status++) {
            for (wds_status = -2; wds_status <= 2; wds_status++) {
                for (action_status = 0; action_status <= 3; action_status++) {
                    for (continuity_status = 0; continuity_status <= 4;
                            continuity_status++) {
                        for (readiness_status = 0; readiness_status <= 2;
                                readiness_status++) {
                            int expected;
                            int actual;

                            expected = action_status ==
                                    EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_NOT_ATTEMPTED &&
                                continuity_status ==
                                    EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NOT_ATTEMPTED &&
                                readiness_status ==
                                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED &&
                                (((dms_status == -1 || dms_status == 1) &&
                                  pre_status ==
                                    EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_NOT_ATTEMPTED &&
                                  wds_status == 1) ||
                                 (dms_status == 0 && pre_status ==
                                    EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_NOT_ATTEMPTED &&
                                  wds_status == 1) ||
                                 (dms_status == 0 && pre_status ==
                                    EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE &&
                                  (wds_status == -1 || wds_status == 1)));
                            actual =
                                expose_qmi_nas_auto_register_cellular_done_no_action(
                                    dms_status, pre_status, wds_status,
                                    action_status, continuity_status,
                                    readiness_status, 1u, 0u, &projection);
                            CHECK(actual == expected);
                        }
                    }
                }
            }
        }
    }
    for (serving = 0u; serving <= 2u; serving++) {
        for (legacy = 0u; legacy <= 2u; legacy++) {
            int actual =
                expose_qmi_nas_auto_register_cellular_done_no_action(0,
                    EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_NOT_ATTEMPTED, 1,
                    EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_NOT_ATTEMPTED,
                    EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NOT_ATTEMPTED,
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED,
                    serving, legacy, &projection);

            CHECK(actual == (serving == 1u && legacy == 0u));
        }
    }

    for (index = 0u; index < sizeof(terminal_cases) /
            sizeof(terminal_cases[0]); index++) {
        for (legacy = 0u; legacy <= 1u; legacy++) {
            CHECK(expose_qmi_nas_auto_register_cellular_done_syshealth(
                1u, 1, 1u, 0,
                EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE, 0,
                EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_COMPLETE,
                terminal_cases[index].continuity_status,
                terminal_cases[index].readiness_status, 0u, legacy,
                terminal_cases[index].imsa_status, &projection) == 1);
            CHECK(projection.failed_gate ==
                EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_CELLULAR_FIXED);
            CHECK(projection.action_state ==
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE
                EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_OWNER_RELEASE);
#else
                EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_CUTOFF);
#endif
            CHECK(projection.action_slots_completed ==
                EXPOSE_QMI_NAS_AUTO_REGISTER_SLOTS);
            CHECK(projection.continuity_state ==
                EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_CONTINUITY_TERMINAL);
            CHECK(projection.continuity_result ==
                terminal_cases[index].result);
            CHECK(projection.readiness_slots_completed ==
                terminal_cases[index].readiness_slots);
            CHECK(projection.dms_success == 1u);
            CHECK(projection.imsa_pre_window_status ==
                EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE);
            CHECK(projection.post_general_wds_success == 1u);
            CHECK(projection.nas_action_status ==
                EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_COMPLETE);
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE
            CHECK(projection.ims_link_liveness_status ==
                EXPOSE_QMI_IMS_LINK_LIVENESS_COMPLETE);
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE
            CHECK(projection.nas_owner_lifetime_status ==
                EXPOSE_QMI_NAS_OWNER_LIFETIME_COMPLETE);
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE
            CHECK(projection.ims_wds_second_start_status ==
                EXPOSE_QMI_IMS_WDS_SECOND_START_COMPLETE);
#endif
            CHECK(projection.nas_continuity_status ==
                (unsigned int)terminal_cases[index].continuity_status);
            CHECK(projection.nas_readiness_status ==
                (unsigned int)terminal_cases[index].readiness_status);
            CHECK(projection.nas_serving_observation == 0u);
            CHECK(projection.nas_legacy_registration_one == legacy);
            CHECK(projection.expected_nas_legacy_registration_one == legacy);
            CHECK(projection.cellular_fixed_failure ==
                EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_FIXED_SYSHEALTH);
        }
    }
    CHECK(expose_qmi_nas_auto_register_cellular_done_syshealth(1u, 1, 1u, 0,
        EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE, 0,
        EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_COMPLETE,
        EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_SURVIVED,
        EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_COMPLETE, 0u, 0u,
        EXPOSE_QMI_WDS_FINAL_OBSERVATION_QUIET_COMPLETE, NULL) == 0);
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_PRE_WINDOW_ENTRY_BLOCKER
    CHECK(expose_qmi_nas_auto_register_cellular_done_syshealth_with_entry_blocker(
        1u, 1, 1u, 0, EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE, 0,
        EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_COMPLETE,
        EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_SURVIVED,
        EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_COMPLETE, 0u, 0u,
        EXPOSE_QMI_WDS_FINAL_OBSERVATION_QUIET_COMPLETE, &projection) == 1);
    CHECK(projection.failed_gate ==
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_CELLULAR_FIXED);
    CHECK(projection.pre_window_entry_blocker ==
        EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_NONE);
    CHECK(expose_qmi_nas_auto_register_cellular_done_syshealth_with_entry_blocker(
        1u, 1, 1u, 0, EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE, 0,
        EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_COMPLETE,
        EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_SURVIVED,
        EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_COMPLETE, 0u, 0u,
        EXPOSE_QMI_WDS_FINAL_OBSERVATION_QUIET_COMPLETE, NULL) == 0);
#endif

    /* The terminal result is a three-way exact join; no status laundering is
     * permitted between continuity, readiness, and the final observation. */
    for (continuity_status = 0; continuity_status <= 4;
            continuity_status++) {
        for (readiness_status = 0; readiness_status <= 2;
                readiness_status++) {
            for (imsa_status = 0; imsa_status <= 7; imsa_status++) {
                int expected =
                    (continuity_status ==
                        EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_SURVIVED &&
                     readiness_status ==
                        EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_COMPLETE &&
                     imsa_status ==
                        EXPOSE_QMI_WDS_FINAL_OBSERVATION_QUIET_COMPLETE) ||
                    (continuity_status ==
                        EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_TARGET_DISCONNECTED &&
                     readiness_status ==
                        EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED &&
                     imsa_status ==
                        EXPOSE_QMI_WDS_FINAL_OBSERVATION_TARGET_DISCONNECTED_COMPLETE) ||
                    (continuity_status ==
                        EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NON_TARGET &&
                     readiness_status ==
                        EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED &&
                     imsa_status ==
                        EXPOSE_QMI_WDS_FINAL_OBSERVATION_NON_TARGET_COMPLETE);
                int actual =
                    expose_qmi_nas_auto_register_cellular_done_syshealth(
                        1u, 1, 1u, 0,
                        EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE, 0,
                        EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_COMPLETE,
                        continuity_status, readiness_status, 0u, 0u,
                        imsa_status, &projection);

                CHECK(actual == expected);
            }
        }
    }
#define CHECK_SYSHEALTH_REJECT(stop_attempted, syshealth, fixed_ok, dms, pre, \
        wds, action, serving_value, legacy_value) \
    CHECK(expose_qmi_nas_auto_register_cellular_done_syshealth( \
        stop_attempted, syshealth, fixed_ok, dms, pre, wds, action, \
        EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_SURVIVED, \
        EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_COMPLETE, serving_value, \
        legacy_value, EXPOSE_QMI_WDS_FINAL_OBSERVATION_QUIET_COMPLETE, \
        &projection) == 0)
    CHECK_SYSHEALTH_REJECT(0u, 1, 1u, 0, 0, 0, 0, 0u, 0u);
    CHECK_SYSHEALTH_REJECT(2u, 1, 1u, 0, 0, 0, 0, 0u, 0u);
    CHECK_SYSHEALTH_REJECT(1u, 0, 1u, 0, 0, 0, 0, 0u, 0u);
    CHECK_SYSHEALTH_REJECT(1u, -1, 1u, 0, 0, 0, 0, 0u, 0u);
    CHECK_SYSHEALTH_REJECT(1u, 2, 1u, 0, 0, 0, 0, 0u, 0u);
    CHECK_SYSHEALTH_REJECT(1u, 1, 0u, 0, 0, 0, 0, 0u, 0u);
    CHECK_SYSHEALTH_REJECT(1u, 1, 2u, 0, 0, 0, 0, 0u, 0u);
    CHECK_SYSHEALTH_REJECT(1u, 1, 1u, -1, 0, 0, 0, 0u, 0u);
    CHECK_SYSHEALTH_REJECT(1u, 1, 1u, 1, 0, 0, 0, 0u, 0u);
    CHECK_SYSHEALTH_REJECT(1u, 1, 1u, 0, 1, 0, 0, 0u, 0u);
    CHECK_SYSHEALTH_REJECT(1u, 1, 1u, 0, 2, 0, 0, 0u, 0u);
    CHECK_SYSHEALTH_REJECT(1u, 1, 1u, 0, 3, 0, 0, 0u, 0u);
    CHECK_SYSHEALTH_REJECT(1u, 1, 1u, 0, 0, -1, 0, 0u, 0u);
    CHECK_SYSHEALTH_REJECT(1u, 1, 1u, 0, 0, 1, 0, 0u, 0u);
    CHECK_SYSHEALTH_REJECT(1u, 1, 1u, 0, 0, 0, 1, 0u, 0u);
    CHECK_SYSHEALTH_REJECT(1u, 1, 1u, 0, 0, 0, 2, 0u, 0u);
    CHECK_SYSHEALTH_REJECT(1u, 1, 1u, 0, 0, 0, 3, 0u, 0u);
    CHECK_SYSHEALTH_REJECT(1u, 1, 1u, 0, 0, 0, 0, 1u, 0u);
    CHECK_SYSHEALTH_REJECT(1u, 1, 1u, 0, 0, 0, 0, 0u, 2u);
#undef CHECK_SYSHEALTH_REJECT
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE
    {
        static const enum
            expose_qmi_nas_auto_register_cellular_done_action_state states[] = {
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_LIVENESS_PREPARE,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_LIVENESS_SLOT4,
        };
        static const unsigned int statuses[] = {
            EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID,
            EXPOSE_QMI_IMS_LINK_LIVENESS_PRETREATMENT_SEMANTIC_LOSS,
        };
        size_t state_index;
        size_t status_index;

        for (state_index = 0u; state_index < sizeof(states) / sizeof(states[0]);
                state_index++) {
            for (status_index = 0u; status_index < sizeof(statuses) /
                    sizeof(statuses[0]); status_index++) {
                CHECK(
                    expose_qmi_nas_auto_register_cellular_done_liveness_invalid(
                        0, EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE, 0,
                        (int)statuses[status_index],
                        (int)statuses[status_index], states[state_index],
                        EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NOT_ATTEMPTED,
                        EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED,
                        0u, 0u, &projection) == 1);
                CHECK(projection.failed_gate ==
                    EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_IMS_LINK_LIVENESS);
                CHECK(projection.pre_window_entry_blocker ==
                    EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_NONE);
                CHECK(projection.action_state == states[state_index]);
                CHECK(projection.action_slots_completed ==
                    (state_index == 0u ? 0u :
                        EXPOSE_QMI_IMS_LINK_LIVENESS_NAS_SLOT));
                CHECK(projection.continuity_state ==
                    EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_CONTINUITY_BEFORE_ENTRY);
                CHECK(projection.continuity_result ==
                    EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_ABSENT);
                CHECK(projection.readiness_slots_completed == 0u);
                CHECK(projection.dms_success == 1u);
                CHECK(projection.imsa_pre_window_status ==
                    EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE);
                CHECK(projection.post_general_wds_success == 1u);
                CHECK(projection.nas_action_status == statuses[status_index]);
                CHECK(projection.ims_link_liveness_status ==
                    statuses[status_index]);
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE
                CHECK(projection.nas_owner_lifetime_status ==
                    EXPOSE_QMI_NAS_OWNER_LIFETIME_NOT_ATTEMPTED);
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE
                CHECK(projection.ims_wds_second_start_status ==
                    EXPOSE_QMI_IMS_WDS_SECOND_START_NOT_ATTEMPTED);
#endif
                CHECK(projection.nas_continuity_status ==
                    EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NOT_ATTEMPTED);
                CHECK(projection.nas_readiness_status ==
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED);
                CHECK(projection.nas_serving_observation == 0u);
                CHECK(projection.nas_legacy_registration_one == 0u);
                CHECK(projection.expected_nas_legacy_registration_one == 0u);
                CHECK(projection.cellular_fixed_failure ==
                    EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_FIXED_NONE);
            }
        }
        CHECK(!expose_qmi_nas_auto_register_cellular_done_liveness_invalid(
            0, EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE, 0,
            EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_INFRASTRUCTURE_INVALID,
            EXPOSE_QMI_IMS_LINK_LIVENESS_PRETREATMENT_SEMANTIC_LOSS,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_LIVENESS_SLOT4,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NOT_ATTEMPTED,
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED,
            0u, 0u, &projection));
        CHECK(!expose_qmi_nas_auto_register_cellular_done_liveness_invalid(
            0, EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE, 0,
            EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_INFRASTRUCTURE_INVALID,
            EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_CUTOFF,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NOT_ATTEMPTED,
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED,
            0u, 0u, &projection));
        CHECK(!expose_qmi_nas_auto_register_cellular_done_liveness_invalid(
            0, EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE, 0,
            EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_INFRASTRUCTURE_INVALID,
            EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_LIVENESS_PREPARE,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NOT_ATTEMPTED,
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED,
            0u, 0u, NULL));
    }
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE
    {
        static const unsigned int cutoff_statuses[] = {
            EXPOSE_QMI_NAS_OWNER_LIFETIME_INFRASTRUCTURE_INVALID,
            EXPOSE_QMI_NAS_OWNER_LIFETIME_PRETREATMENT_SEMANTIC_LOSS,
        };
        static const struct {
            int continuity_status;
            enum expose_qmi_nas_auto_register_cellular_done_continuity_result
                result;
        } release_cases[] = {
            { EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_SURVIVED,
              EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_SURVIVED },
            { EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_INFRASTRUCTURE_INVALID,
              EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_INFRASTRUCTURE_INVALID },
            { EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_TARGET_DISCONNECTED,
              EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_TARGET_DISCONNECTED },
            { EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NON_TARGET,
              EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_NON_TARGET },
        };
        size_t status_index;
        size_t case_index;

        for (status_index = 0u; status_index < sizeof(cutoff_statuses) /
                sizeof(cutoff_statuses[0]); status_index++) {
            CHECK(
                expose_qmi_nas_auto_register_cellular_done_owner_lifetime_invalid(
                    0, EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE, 0,
                    (int)cutoff_statuses[status_index],
                    EXPOSE_QMI_IMS_LINK_LIVENESS_COMPLETE,
                    (int)cutoff_statuses[status_index],
                    EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_OWNER_CUTOFF,
                    EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NOT_ATTEMPTED,
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED,
                    0u, 0u, &projection) == 1);
            CHECK(projection.failed_gate ==
                EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_NAS_OWNER_LIFETIME);
            CHECK(projection.action_state ==
                EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_OWNER_CUTOFF);
            CHECK(projection.action_slots_completed ==
                EXPOSE_QMI_NAS_AUTO_REGISTER_SLOTS);
            CHECK(projection.continuity_state ==
                EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_CONTINUITY_BEFORE_ENTRY);
            CHECK(projection.continuity_result ==
                EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_ABSENT);
            CHECK(projection.nas_action_status ==
                cutoff_statuses[status_index]);
            CHECK(projection.ims_link_liveness_status ==
                EXPOSE_QMI_IMS_LINK_LIVENESS_COMPLETE);
            CHECK(projection.nas_owner_lifetime_status ==
                cutoff_statuses[status_index]);
        }
        for (case_index = 0u; case_index < sizeof(release_cases) /
                sizeof(release_cases[0]); case_index++) {
            CHECK(
                expose_qmi_nas_auto_register_cellular_done_owner_lifetime_invalid(
                    0, EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE, 0,
                    EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_COMPLETE,
                    EXPOSE_QMI_IMS_LINK_LIVENESS_COMPLETE,
                    EXPOSE_QMI_NAS_OWNER_LIFETIME_INFRASTRUCTURE_INVALID,
                    EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_OWNER_RELEASE,
                    release_cases[case_index].continuity_status,
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED,
                    0u, 0u, &projection) == 1);
            CHECK(projection.failed_gate ==
                EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_NAS_OWNER_LIFETIME);
            CHECK(projection.action_state ==
                EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_OWNER_RELEASE);
            CHECK(projection.continuity_state ==
                EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_CONTINUITY_TERMINAL);
            CHECK(projection.continuity_result ==
                release_cases[case_index].result);
            CHECK(projection.nas_action_status ==
                EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_COMPLETE);
            CHECK(projection.nas_owner_lifetime_status ==
                EXPOSE_QMI_NAS_OWNER_LIFETIME_INFRASTRUCTURE_INVALID);
            CHECK(projection.nas_readiness_status ==
                EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED);
        }
        CHECK(!expose_qmi_nas_auto_register_cellular_done_owner_lifetime_invalid(
            0, EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE, 0,
            EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_COMPLETE,
            EXPOSE_QMI_IMS_LINK_LIVENESS_COMPLETE,
            EXPOSE_QMI_NAS_OWNER_LIFETIME_PRETREATMENT_SEMANTIC_LOSS,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_OWNER_RELEASE,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_SURVIVED,
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED,
            0u, 0u, &projection));
        CHECK(!expose_qmi_nas_auto_register_cellular_done_owner_lifetime_invalid(
            0, EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE, 0,
            EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_INFRASTRUCTURE_INVALID,
            EXPOSE_QMI_IMS_LINK_LIVENESS_COMPLETE,
            EXPOSE_QMI_NAS_OWNER_LIFETIME_INFRASTRUCTURE_INVALID,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_OWNER_CUTOFF,
            EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NOT_ATTEMPTED,
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED,
            0u, 0u, NULL));
    }
#endif
    return 0;
}

static int test_nas_auto_register_package(void) {
    static const char *const boundary_names[] = {
        "prefix-open", "prefix-bind-response", "prefix-serving-response",
        "prefix-system-response", "prefix-signal-response",
        "prefix-rf-band-response", "entry-imsa-drain", "entry-wds-drain",
        "origin", "slot-start", "request-window", "rx-cutoff",
        "slot-end", "window-end", "owner-close",
    };
    static const char *const reason_names[] = {
        "internal-contract", "lookup", "transport", "response-status",
        "response-shape", "serving-state", "imsa-drain", "wds-drain",
        "wds-continuity", "clock", "deadline", "unexpected-response",
        "unexpected-packet-type", "peer-mismatch", "packet-oversize",
        "wire-invalid", "indication-cap", "transaction", "owner-close",
    };
    static const char *const check_names[] = {
        "internal-contract", "prefix-open", "prefix-bind-send",
        "prefix-bind-response", "prefix-serving-send",
        "prefix-serving-response", "prefix-system-send",
        "prefix-system-response", "prefix-signal-send",
        "prefix-signal-response", "prefix-rf-band-send",
        "prefix-rf-band-response", "entry-imsa-drain", "entry-wds-drain",
        "entry-wds-continuity", "origin-clock", "slot-start-clock",
        "slot-start-deadline", "treatment-reserve", "request-send",
        "request-response", "request-window-rx", "request-window-deadline",
        "rx-cutoff-rx", "rx-cutoff-deadline", "slot-end-deadline",
        "transaction", "window-end-clock", "window-end-deadline",
        "window-end-rx", "owner-close",
    };
    static const char *const readiness_boundary_names[] = {
        "entry", "registration-request", "registration-slot-end",
        "voice-request", "voice-slot-end", "terminal",
    };
    static const char *const readiness_reason_names[] = {
        "internal-contract", "clock", "deadline", "transport",
        "peer-mismatch", "packet-oversize", "wire-invalid",
        "unexpected-response", "unexpected-packet-type",
        "unexpected-indication", "indication-cap", "response-status",
        "response-shape", "transaction",
    };
    static const char *const readiness_check_names[] = {
        "internal-contract", "entry-transaction", "origin-clock",
        "slot-start-deadline", "request-send", "request-response",
        "request-window-rx", "slot-end-rx", "slot-end-deadline",
        "terminal-transaction",
    };
    static const uint16_t prefix_messages[] = {
        EXPOSE_QMI_NAS_BIND_SUBSCRIPTION,
        EXPOSE_QMI_NAS_GET_SERVING_SYSTEM,
        EXPOSE_QMI_NAS_GET_SYSTEM_INFO,
        EXPOSE_QMI_NAS_GET_SIGNAL_INFO,
        EXPOSE_QMI_NAS_GET_RF_BAND_INFO,
    };
    static const uint16_t common_messages[] = {
        EXPOSE_QMI_NAS_GET_SERVING_SYSTEM,
        EXPOSE_QMI_NAS_GET_SYSTEM_INFO,
        EXPOSE_QMI_NAS_GET_SIGNAL_INFO,
        EXPOSE_QMI_NAS_GET_RF_BAND_INFO,
    };
    static const uint8_t exact_tlv[] = { 0x01u, 0x01u, 0x00u, 0x01u };
    struct expose_qmi_nas_auto_register_progress progress;
    struct expose_qmi_nas_auto_register_progress changed;
    struct expose_qmi_wds_connected_observation continuity = { 0 };
    uint8_t packet[128];
    uint8_t serving[] = { 0u, 0u, 0u, 0u, 0u };
    uint8_t value[4];
    uint8_t technology[4];
    size_t packet_length;
    size_t index;
    ptrdiff_t sent_length;
    unsigned int strategy;
    unsigned int slot;
    unsigned int ordinal;
    uint16_t transaction;
    uint16_t message;
    uint32_t offset;
    unsigned int ready;

    CHECK(EXPOSE_QMI_NAS_INITIATE_NETWORK_REGISTER == 0x0022u);
    CHECK(EXPOSE_QMI_NAS_GET_SERVING_SYSTEM == 0x0024u);
    CHECK(EXPOSE_QMI_NAS_GET_RF_BAND_INFO == 0x0031u);
    CHECK(EXPOSE_QMI_NAS_BIND_SUBSCRIPTION == 0x0045u);
    CHECK(EXPOSE_QMI_NAS_GET_SYSTEM_INFO == 0x004du);
    CHECK(EXPOSE_QMI_NAS_GET_SIGNAL_INFO == 0x004fu);
    CHECK(EXPOSE_QMI_NAS_AUTO_REGISTER_SLOTS == 7u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_SLOT_MS == 9000u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_REQUEST_WINDOW_MS == 900u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_RX_CUTOFF_MS == 1000u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_TAIL_CUTOFF_MS == 63000u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_HORIZON_MS == 111000u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_RECEIVE_CAP == 64u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_DRAIN_CHECKPOINTS == 15u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RECEIVE_CAP == 64u);
    CHECK(EXPOSE_QMI_NAS_AUTO_REGISTER_TREATMENT_TRANSACTION == 6u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_COMMON_TAIL_FIRST_TRANSACTION == 7u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_FINAL_TRANSACTION == 31u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_PREFIX_REQUESTS == 5u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_COMMON_TAIL_SLOTS == 6u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_COMMON_REQUESTS_PER_SLOT == 4u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_COMMON_TAIL_REQUESTS == 24u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_SEND_TOTAL_REQUESTS == 30u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_OMIT_TOTAL_REQUESTS == 29u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_POLL24_TOTAL_REQUESTS == 29u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_POLL24_TOTAL_RESPONSES == 29u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_POLL24_TOTAL_RESERVATIONS == 1u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_RESERVE24_TOTAL_REQUESTS == 5u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_RESERVE24_TOTAL_RESPONSES == 5u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_RESERVE24_TOTAL_RESERVATIONS == 25u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_SLOTS == 2u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_SLOT_MS == 1000u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_REQUEST_WINDOW_MS == 900u &&
        EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_FINAL_TRANSACTION == 5u);

    CHECK(strcmp(expose_qmi_nas_auto_register_strategy_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_SEND_ONCE),
        "send-nas-auto-register-once") == 0);
    CHECK(strcmp(expose_qmi_nas_auto_register_strategy_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_OMIT),
        "omit-nas-auto-register") == 0);
    CHECK(strcmp(expose_qmi_nas_auto_register_strategy_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_POLL_TAIL_24),
        "poll-nas-tail-24") == 0);
    CHECK(strcmp(expose_qmi_nas_auto_register_strategy_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_RESERVE_TAIL_24),
        "reserve-nas-tail-24") == 0);
    CHECK(expose_qmi_nas_auto_register_strategy_name(
        (enum expose_qmi_nas_auto_register_strategy)-1) == NULL);
    CHECK(expose_qmi_nas_auto_register_strategy_name(
        (enum expose_qmi_nas_auto_register_strategy)4) == NULL);
    CHECK(expose_qmi_nas_auto_register_treatment_sends(
        EXPOSE_QMI_NAS_AUTO_REGISTER_SEND_ONCE) == 1);
    CHECK(expose_qmi_nas_auto_register_treatment_sends(
        EXPOSE_QMI_NAS_AUTO_REGISTER_OMIT) == 0);
    CHECK(expose_qmi_nas_auto_register_treatment_sends(
        EXPOSE_QMI_NAS_AUTO_REGISTER_POLL_TAIL_24) == 0);
    CHECK(expose_qmi_nas_auto_register_treatment_sends(
        EXPOSE_QMI_NAS_AUTO_REGISTER_RESERVE_TAIL_24) == 0);
    CHECK(expose_qmi_nas_auto_register_tail_sends(
        EXPOSE_QMI_NAS_AUTO_REGISTER_SEND_ONCE) == 1);
    CHECK(expose_qmi_nas_auto_register_tail_sends(
        EXPOSE_QMI_NAS_AUTO_REGISTER_OMIT) == 1);
    CHECK(expose_qmi_nas_auto_register_tail_sends(
        EXPOSE_QMI_NAS_AUTO_REGISTER_POLL_TAIL_24) == 1);
    CHECK(expose_qmi_nas_auto_register_tail_sends(
        EXPOSE_QMI_NAS_AUTO_REGISTER_RESERVE_TAIL_24) == 0);
    CHECK(expose_qmi_nas_auto_register_treatment_sends(
        (enum expose_qmi_nas_auto_register_strategy)4) == -1);
    CHECK(expose_qmi_nas_auto_register_tail_sends(
        (enum expose_qmi_nas_auto_register_strategy)4) == -1);
    for (index = 0u; index < sizeof(boundary_names) /
            sizeof(boundary_names[0]); index++)
        CHECK(strcmp(expose_qmi_nas_auto_register_boundary_name(
            (enum expose_qmi_nas_auto_register_boundary)index),
            boundary_names[index]) == 0);
    CHECK(expose_qmi_nas_auto_register_boundary_name(
        (enum expose_qmi_nas_auto_register_boundary)-1) == NULL);
    CHECK(expose_qmi_nas_auto_register_boundary_name(
        (enum expose_qmi_nas_auto_register_boundary)
            (sizeof(boundary_names) / sizeof(boundary_names[0]))) == NULL);
    for (index = 0u; index < sizeof(reason_names) /
            sizeof(reason_names[0]); index++)
        CHECK(strcmp(expose_qmi_nas_auto_register_invalid_reason_name(
            (enum expose_qmi_nas_auto_register_invalid_reason)index),
            reason_names[index]) == 0);
    CHECK(expose_qmi_nas_auto_register_invalid_reason_name(
        (enum expose_qmi_nas_auto_register_invalid_reason)-1) == NULL);
    CHECK(expose_qmi_nas_auto_register_invalid_reason_name(
        (enum expose_qmi_nas_auto_register_invalid_reason)
            (sizeof(reason_names) / sizeof(reason_names[0]))) == NULL);
    for (index = 0u; index < sizeof(check_names) /
            sizeof(check_names[0]); index++)
        CHECK(strcmp(expose_qmi_nas_auto_register_failed_check_name(
            (enum expose_qmi_nas_auto_register_failed_check)index),
            check_names[index]) == 0);
    CHECK(expose_qmi_nas_auto_register_failed_check_name(
        (enum expose_qmi_nas_auto_register_failed_check)-1) == NULL);
    CHECK(expose_qmi_nas_auto_register_failed_check_name(
        (enum expose_qmi_nas_auto_register_failed_check)
            (sizeof(check_names) / sizeof(check_names[0]))) == NULL);

    for (slot = 0u; slot <= EXPOSE_QMI_NAS_AUTO_REGISTER_SLOTS; slot++) {
        CHECK(expose_qmi_nas_auto_register_offset_ms(slot, 0u, &offset) == 0);
        CHECK(offset == slot * EXPOSE_QMI_NAS_AUTO_REGISTER_SLOT_MS);
        if (slot < EXPOSE_QMI_NAS_AUTO_REGISTER_SLOTS) {
            CHECK(expose_qmi_nas_auto_register_offset_ms(slot, 900u,
                &offset) == 0);
            CHECK(offset == slot * 9000u + 900u);
            CHECK(expose_qmi_nas_auto_register_offset_ms(slot, 1000u,
                &offset) == 0);
            CHECK(offset == slot * 9000u + 1000u);
        } else {
            CHECK(expose_qmi_nas_auto_register_offset_ms(slot, 1u,
                &offset) != 0);
        }
    }
    CHECK(expose_qmi_nas_auto_register_offset_ms(8u, 0u, &offset) != 0);
    CHECK(expose_qmi_nas_auto_register_offset_ms(0u, 9001u, &offset) != 0);
    CHECK(expose_qmi_nas_auto_register_offset_ms(0u, 0u, NULL) != 0);

    for (ordinal = 0u; ordinal <
            EXPOSE_QMI_NAS_AUTO_REGISTER_PREFIX_REQUESTS; ordinal++) {
        CHECK(expose_qmi_nas_auto_register_prefix_request(ordinal,
            &transaction, &message) == 0);
        CHECK(transaction == ordinal + 1u &&
            message == prefix_messages[ordinal]);
    }
    CHECK(expose_qmi_nas_auto_register_prefix_request(5u, &transaction,
        &message) != 0);
    CHECK(expose_qmi_nas_auto_register_prefix_request(0u, NULL,
        &message) != 0);
    transaction = EXPOSE_QMI_NAS_AUTO_REGISTER_COMMON_TAIL_FIRST_TRANSACTION;
    for (slot = 1u; slot < EXPOSE_QMI_NAS_AUTO_REGISTER_SLOTS; slot++) {
        for (ordinal = 0u; ordinal <
                EXPOSE_QMI_NAS_AUTO_REGISTER_COMMON_REQUESTS_PER_SLOT;
                ordinal++) {
            uint16_t expected_transaction = transaction++;

            CHECK(expose_qmi_nas_auto_register_common_request(slot, ordinal,
                &transaction, &message) == 0);
            CHECK(transaction == expected_transaction &&
                message == common_messages[ordinal]);
            transaction = (uint16_t)(expected_transaction + 1u);
        }
    }
    CHECK(transaction == EXPOSE_QMI_NAS_AUTO_REGISTER_FINAL_TRANSACTION);
    CHECK(expose_qmi_nas_auto_register_common_request(0u, 0u, &transaction,
        &message) != 0);
    CHECK(expose_qmi_nas_auto_register_common_request(7u, 0u, &transaction,
        &message) != 0);
    CHECK(expose_qmi_nas_auto_register_common_request(1u, 4u, &transaction,
        &message) != 0);

    CHECK(expose_qmi_nas_auto_register_tlv_is_exact(exact_tlv,
        sizeof(exact_tlv)));
    for (index = 0u; index < sizeof(exact_tlv); index++) {
        uint8_t changed_tlv[sizeof(exact_tlv)];

        memcpy(changed_tlv, exact_tlv, sizeof(changed_tlv));
        changed_tlv[index] ^= 1u;
        CHECK(!expose_qmi_nas_auto_register_tlv_is_exact(changed_tlv,
            sizeof(changed_tlv)));
    }
    CHECK(!expose_qmi_nas_auto_register_tlv_is_exact(NULL,
        sizeof(exact_tlv)));
    CHECK(!expose_qmi_nas_auto_register_tlv_is_exact(exact_tlv, 3u));
    for (index = 0u; index <= 32u; index++) {
        for (sent_length = -1; sent_length <= 33; sent_length++)
            CHECK(!!expose_qmi_nas_auto_register_datagram_complete(index,
                sent_length) ==
                (sent_length >= 0 && (size_t)sent_length == index));
    }
    CHECK(!expose_qmi_nas_auto_register_datagram_complete(11u,
        PTRDIFF_MAX));

    for (strategy = 0u; strategy <= 3u; strategy++) {
        for (slot = 0u; slot <= EXPOSE_QMI_NAS_AUTO_REGISTER_SLOTS; slot++) {
            enum expose_qmi_nas_auto_register_strategy strategy_value =
                (enum expose_qmi_nas_auto_register_strategy)strategy;
            unsigned int treatment = slot != 0u;
            unsigned int tail_groups = treatment ? slot - 1u : 0u;
            unsigned int treatment_send = treatment &&
                expose_qmi_nas_auto_register_treatment_sends(
                    strategy_value) == 1;
            unsigned int treatment_reserve = treatment && !treatment_send;
            unsigned int tail_send =
                expose_qmi_nas_auto_register_tail_sends(strategy_value) == 1;
            unsigned int expected_sent = 5u +
                treatment_send + (tail_send ? tail_groups * 4u : 0u);
            unsigned int expected_reserved = treatment_reserve +
                (tail_send ? 0u : tail_groups * 4u);
            uint16_t expected_next = slot == 0u ? 6u :
                (uint16_t)(7u + (slot - 1u) * 4u);

            CHECK(expose_qmi_nas_auto_register_expected_progress(
                strategy_value, slot, 0u, &progress) == 0);
            CHECK(progress.nas_requests_sent == expected_sent &&
                progress.nas_responses == expected_sent &&
                progress.nas_transactions_reserved == expected_reserved &&
                progress.nas_slots_completed == slot &&
                progress.nas_drain_checkpoints == slot * 2u &&
                progress.nas_next_transaction == expected_next &&
                progress.owner_closed == 0u &&
                expose_qmi_nas_auto_register_progress_is_exact(
                    strategy_value, 0u, &progress));
            changed = progress;
            changed.nas_requests_sent++;
            CHECK(!expose_qmi_nas_auto_register_progress_is_exact(
                strategy_value, 0u, &changed));
            changed = progress;
            changed.nas_responses++;
            CHECK(!expose_qmi_nas_auto_register_progress_is_exact(
                strategy_value, 0u, &changed));
            changed = progress;
            changed.nas_drain_checkpoints++;
            CHECK(!expose_qmi_nas_auto_register_progress_is_exact(
                strategy_value, 0u, &changed));
            changed = progress;
            changed.nas_transactions_reserved ^= 1u;
            CHECK(!expose_qmi_nas_auto_register_progress_is_exact(
                strategy_value, 0u, &changed));
            changed = progress;
            changed.owner_closed ^= 1u;
            CHECK(!expose_qmi_nas_auto_register_progress_is_exact(
                strategy_value, 0u, &changed));
            changed = progress;
            changed.ims_wds_drains++;
            CHECK(!expose_qmi_nas_auto_register_progress_is_exact(
                strategy_value, 0u, &changed));
            changed = progress;
            changed.imsa_drain_checkpoints++;
            CHECK(!expose_qmi_nas_auto_register_progress_is_exact(
                strategy_value, 0u, &changed));
            changed = progress;
            changed.nas_next_transaction++;
            CHECK(!expose_qmi_nas_auto_register_progress_is_exact(
                strategy_value, 0u, &changed));
            changed = progress;
            changed.ims_wds_next_transaction++;
            CHECK(!expose_qmi_nas_auto_register_progress_is_exact(
                strategy_value, 0u, &changed));
            changed = progress;
            changed.imsa_next_transaction++;
            CHECK(!expose_qmi_nas_auto_register_progress_is_exact(
                strategy_value, 0u, &changed));
            changed = progress;
            changed.nas_indications_consumed = 64u;
            CHECK(expose_qmi_nas_auto_register_progress_is_exact(
                strategy_value, 0u, &changed));
            changed.nas_indications_consumed = 65u;
            CHECK(!expose_qmi_nas_auto_register_progress_is_exact(
                strategy_value, 0u, &changed));
            changed = progress;
            changed.nas_legacy_registration_one = 1u;
            CHECK(!!expose_qmi_nas_auto_register_progress_is_exact(
                strategy_value, 0u, &changed) ==
                (slot > 1u && tail_send));
        }
        CHECK(expose_qmi_nas_auto_register_expected_progress(
            (enum expose_qmi_nas_auto_register_strategy)strategy, 7u, 1u,
            &progress) == 0);
        CHECK(progress.nas_requests_sent ==
                (strategy == 0u ? 30u : strategy == 1u || strategy == 2u ?
                    29u : 5u) &&
            progress.nas_responses == progress.nas_requests_sent &&
            progress.nas_transactions_reserved ==
                (strategy == 0u ? 0u : strategy == 3u ? 25u : 1u) &&
            progress.nas_drain_checkpoints == 15u &&
            progress.nas_next_transaction == 31u &&
            progress.owner_closed == 1u &&
            expose_qmi_nas_auto_register_progress_is_exact(
                (enum expose_qmi_nas_auto_register_strategy)strategy, 1u,
                &progress));
    }
    /* Pin the v23 causal lattice independently of the strategy helpers used
     * by the producer.  In particular, reserve24 never acquires a sixth send
     * or response while its local cursor still reaches transaction 31. */
    for (slot = 0u; slot <= EXPOSE_QMI_NAS_AUTO_REGISTER_SLOTS; slot++) {
        unsigned int tail_groups = slot == 0u ? 0u : slot - 1u;
        uint16_t expected_next = slot == 0u ? 6u :
            (uint16_t)(7u + tail_groups * 4u);

        CHECK(expose_qmi_nas_auto_register_expected_progress(
            EXPOSE_QMI_NAS_AUTO_REGISTER_POLL_TAIL_24, slot, 0u,
            &progress) == 0);
        CHECK(progress.nas_requests_sent == 5u + tail_groups * 4u &&
            progress.nas_responses == 5u + tail_groups * 4u &&
            progress.nas_transactions_reserved == (slot == 0u ? 0u : 1u) &&
            progress.nas_next_transaction == expected_next);
        CHECK(expose_qmi_nas_auto_register_expected_progress(
            EXPOSE_QMI_NAS_AUTO_REGISTER_RESERVE_TAIL_24, slot, 0u,
            &progress) == 0);
        CHECK(progress.nas_requests_sent == 5u &&
            progress.nas_responses == 5u &&
            progress.nas_transactions_reserved ==
                (slot == 0u ? 0u : 1u + tail_groups * 4u) &&
            progress.nas_next_transaction == expected_next);
    }
    CHECK(expose_qmi_nas_auto_register_expected_progress(
        (enum expose_qmi_nas_auto_register_strategy)4, 0u, 0u,
        &progress) != 0);
    CHECK(expose_qmi_nas_auto_register_expected_progress(
        EXPOSE_QMI_NAS_AUTO_REGISTER_SEND_ONCE, 8u, 0u, &progress) != 0);
    CHECK(expose_qmi_nas_auto_register_expected_progress(
        EXPOSE_QMI_NAS_AUTO_REGISTER_SEND_ONCE, 6u, 1u, &progress) != 0);

    continuity.current_connected = 1u;
    CHECK(expose_qmi_nas_auto_register_continuity_classify(&continuity, 0u,
        0u) == EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NOT_ATTEMPTED);
    CHECK(expose_qmi_nas_auto_register_continuity_classify(&continuity, 0u,
        1u) == EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_SURVIVED);
    continuity.failed = 1;
    continuity.transition_seen = 1u;
    continuity.transition_class = EXPOSE_QMI_WDS_STATUS_CLASS_DISCONNECTED;
    continuity.current_connected = 0u;
    CHECK(expose_qmi_nas_auto_register_continuity_classify(&continuity, 0u,
        0u) ==
        EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_TARGET_DISCONNECTED);
    CHECK(expose_qmi_nas_auto_register_continuity_classify(&continuity, 0u,
        1u) == EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_TARGET_DISCONNECTED);
    CHECK(strcmp(expose_qmi_nas_auto_register_continuity_result_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_TARGET_DISCONNECTED),
        "target-disconnected") == 0);
    changed = progress; /* Keep a differently typed live object out of UB. */
    (void)changed;
    continuity.reconfiguration_seen = 1u;
    CHECK(expose_qmi_nas_auto_register_continuity_classify(&continuity, 0u,
        0u) == EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NON_TARGET);
    continuity.reconfiguration_seen = 0u;
    continuity.wrong_family_seen = 1u;
    CHECK(expose_qmi_nas_auto_register_continuity_classify(&continuity, 0u,
        0u) == EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NON_TARGET);
    continuity.wrong_family_seen = 0u;
    continuity.recovered_after_transition = 1u;
    CHECK(expose_qmi_nas_auto_register_continuity_classify(&continuity, 0u,
        0u) == EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NON_TARGET);
    continuity.recovered_after_transition = 0u;
    continuity.transition_class = EXPOSE_QMI_WDS_STATUS_CLASS_SUSPENDED;
    CHECK(expose_qmi_nas_auto_register_continuity_classify(&continuity, 0u,
        0u) == EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NON_TARGET);
    continuity.transition_class = EXPOSE_QMI_WDS_STATUS_CLASS_AUTHENTICATING;
    CHECK(expose_qmi_nas_auto_register_continuity_classify(&continuity, 0u,
        0u) == EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NON_TARGET);
    continuity.transition_class = EXPOSE_QMI_WDS_STATUS_CLASS_UNKNOWN;
    CHECK(expose_qmi_nas_auto_register_continuity_classify(&continuity, 0u,
        0u) == EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NON_TARGET);
    continuity.transition_class = EXPOSE_QMI_WDS_STATUS_CLASS_RESERVED;
    CHECK(expose_qmi_nas_auto_register_continuity_classify(&continuity, 0u,
        0u) == EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NON_TARGET);
    continuity.transition_class = EXPOSE_QMI_WDS_STATUS_CLASS_MIXED;
    CHECK(expose_qmi_nas_auto_register_continuity_classify(&continuity, 0u,
        0u) == EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NON_TARGET);
    continuity.transition_class = EXPOSE_QMI_WDS_STATUS_CLASS_DISCONNECTED;
    continuity.malformed_seen = 1u;
    CHECK(expose_qmi_nas_auto_register_continuity_classify(&continuity, 0u,
        0u) ==
        EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_INFRASTRUCTURE_INVALID);
    continuity.malformed_seen = 0u;
    CHECK(expose_qmi_nas_auto_register_continuity_classify(&continuity, 1u,
        0u) ==
        EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_INFRASTRUCTURE_INVALID);
    CHECK(expose_qmi_nas_auto_register_continuity_classify(NULL, 0u, 0u) ==
        EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_INFRASTRUCTURE_INVALID);
    CHECK(strcmp(expose_qmi_nas_auto_register_continuity_result_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_SURVIVED), "survived") == 0);
    CHECK(strcmp(expose_qmi_nas_auto_register_continuity_result_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NON_TARGET),
        "non-target") == 0);
    CHECK(expose_qmi_nas_auto_register_continuity_result_name(
        EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NOT_ATTEMPTED) == NULL);

    CHECK(expose_qmi_nas_auto_register_final_progress_valid(
        EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_ENTRY, 0u, 0u));
    for (slot = 0u; slot < EXPOSE_QMI_WDS_FINAL_OBSERVATION_SLOTS; slot++)
        CHECK(expose_qmi_nas_auto_register_final_progress_valid(
            EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_START, slot,
            slot * 2u));
    for (slot = 0u; slot < EXPOSE_QMI_WDS_FINAL_OBSERVATION_SLOTS; slot++)
        CHECK(expose_qmi_nas_auto_register_final_progress_valid(
            EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_POST_SUBSLOTS,
            slot, slot * 2u + 1u));
    CHECK(expose_qmi_nas_auto_register_final_progress_valid(
        EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_WINDOW_END, 16u, 32u));
    CHECK(!expose_qmi_nas_auto_register_final_progress_valid(
        EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_ENTRY, 0u, 1u));
    CHECK(!expose_qmi_nas_auto_register_final_progress_valid(
        EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_START, 16u, 32u));
    CHECK(!expose_qmi_nas_auto_register_final_progress_valid(
        EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_POST_SUBSLOTS, 16u,
        33u));
    CHECK(!expose_qmi_nas_auto_register_final_progress_valid(
        (enum expose_qmi_wds_final_observation_boundary)-1, 0u, 0u));
    CHECK(strcmp(expose_qmi_nas_auto_register_final_boundary_name(
        EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_ENTRY), "final-entry") == 0);
    CHECK(strcmp(expose_qmi_nas_auto_register_final_boundary_name(
        EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_WINDOW_END),
        "final-cutoff") == 0);

    for (index = 0u; index < sizeof(readiness_boundary_names) /
            sizeof(readiness_boundary_names[0]); index++)
        CHECK(strcmp(expose_qmi_nas_auto_register_readiness_boundary_name(
            (enum expose_qmi_nas_auto_register_readiness_boundary)index),
            readiness_boundary_names[index]) == 0);
    for (index = 0u; index < sizeof(readiness_reason_names) /
            sizeof(readiness_reason_names[0]); index++)
        CHECK(strcmp(
            expose_qmi_nas_auto_register_readiness_invalid_reason_name(
                (enum expose_qmi_nas_auto_register_readiness_invalid_reason)
                    index), readiness_reason_names[index]) == 0);
    for (index = 0u; index < sizeof(readiness_check_names) /
            sizeof(readiness_check_names[0]); index++)
        CHECK(strcmp(expose_qmi_nas_auto_register_readiness_failed_check_name(
            (enum expose_qmi_nas_auto_register_readiness_failed_check)index),
            readiness_check_names[index]) == 0);

    for (index = 0u; index <= 4u; index++) {
        CHECK(begin_qmi_success_response(packet, sizeof(packet),
            &packet_length, 2u, EXPOSE_QMI_NAS_GET_SERVING_SYSTEM) == 0);
        serving[0] = (uint8_t)index;
        CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
            serving, (uint16_t)sizeof(serving)) == 0);
        CHECK(expose_qmi_nas_auto_register_response(packet, packet_length,
            2u, EXPOSE_QMI_NAS_GET_SERVING_SYSTEM, 1u, &serving[0]) ==
            EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_SUCCESS);
        CHECK(serving[0] == index);
    }
    CHECK(begin_qmi_success_response(packet, sizeof(packet), &packet_length,
        2u, EXPOSE_QMI_NAS_GET_SERVING_SYSTEM) == 0);
    serving[0] = 5u;
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u, serving,
        (uint16_t)sizeof(serving)) == 0);
    CHECK(expose_qmi_nas_auto_register_response(packet, packet_length, 2u,
        EXPOSE_QMI_NAS_GET_SERVING_SYSTEM, 1u, &serving[0]) ==
        EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_SERVING_ENUM);
    CHECK(begin_qmi_success_response(packet, sizeof(packet), &packet_length,
        2u, EXPOSE_QMI_NAS_GET_SERVING_SYSTEM) == 0);
    CHECK(expose_qmi_nas_auto_register_response(packet, packet_length, 2u,
        EXPOSE_QMI_NAS_GET_SERVING_SYSTEM, 1u, &serving[0]) ==
        EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_SERVING_MISSING);
    serving[0] = 0u;
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u, serving,
        4u) == 0);
    CHECK(expose_qmi_nas_auto_register_response(packet, packet_length, 2u,
        EXPOSE_QMI_NAS_GET_SERVING_SYSTEM, 1u, &serving[0]) ==
        EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_SERVING_MALFORMED);
    CHECK(begin_qmi_success_response(packet, sizeof(packet), &packet_length,
        2u, EXPOSE_QMI_NAS_GET_SERVING_SYSTEM) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u, serving,
        (uint16_t)sizeof(serving)) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u, serving,
        (uint16_t)sizeof(serving)) == 0);
    CHECK(expose_qmi_nas_auto_register_response(packet, packet_length, 2u,
        EXPOSE_QMI_NAS_GET_SERVING_SYSTEM, 1u, &serving[0]) ==
        EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_SERVING_DUPLICATE);
    CHECK(expose_qmi_nas_auto_register_response(packet, packet_length, 2u,
        EXPOSE_QMI_NAS_GET_SERVING_SYSTEM, 1u, NULL) ==
        EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_WIRE);
    CHECK(expose_qmi_nas_auto_register_response(packet, packet_length, 2u,
        EXPOSE_QMI_NAS_GET_SERVING_SYSTEM, 2u, &serving[0]) ==
        EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_WIRE);
    CHECK(begin_qmi_success_response(packet, sizeof(packet), &packet_length,
        3u, EXPOSE_QMI_NAS_GET_SYSTEM_INFO) == 0);
    CHECK(expose_qmi_nas_auto_register_response(packet, packet_length, 3u,
        EXPOSE_QMI_NAS_GET_SYSTEM_INFO, 0u, NULL) ==
        EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_SUCCESS);
    CHECK(expose_qmi_nas_auto_register_response(packet, packet_length, 4u,
        EXPOSE_QMI_NAS_GET_SYSTEM_INFO, 0u, NULL) ==
        EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_WIRE);
    packet[10] = 1u;
    CHECK(expose_qmi_nas_auto_register_response(packet, packet_length, 3u,
        EXPOSE_QMI_NAS_GET_SYSTEM_INFO, 0u, NULL) ==
        EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_STATUS);
    packet[10] = 0u;
    packet[7] = 0x7fu;
    CHECK(expose_qmi_nas_auto_register_response(packet, packet_length, 3u,
        EXPOSE_QMI_NAS_GET_SYSTEM_INFO, 0u, NULL) ==
        EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_WIRE);
    packet[0] = 4u;
    CHECK(expose_qmi_nas_auto_register_response(packet, packet_length, 3u,
        EXPOSE_QMI_NAS_GET_SYSTEM_INFO, 0u, NULL) ==
        EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_WIRE);

    for (index = 0u; index < 2u; index++) {
        uint16_t readiness_message = index == 0u ?
            EXPOSE_QMI_IMSA_REGISTRATION_REQUEST_MESSAGE :
            EXPOSE_QMI_IMSA_VOICE_REQUEST_MESSAGE;
        uint8_t readiness_type = index == 0u ? 0x12u : 0x11u;
        unsigned int value_number;
        unsigned int technology_number;

        for (value_number = 0u; value_number <= 3u; value_number++) {
            for (technology_number = 0u; technology_number <= 2u;
                    technology_number++) {
                put_le32(value, value_number);
                put_le32(technology, technology_number);
                CHECK(begin_qmi_success_response(packet, sizeof(packet),
                    &packet_length, (uint16_t)(3u + index),
                    readiness_message) == 0);
                CHECK(append_tlv(packet, sizeof(packet), &packet_length,
                    readiness_type, value, sizeof(value)) == 0);
                CHECK(append_tlv(packet, sizeof(packet), &packet_length,
                    0x14u, technology, sizeof(technology)) == 0);
                ready = 9u;
                CHECK(expose_qmi_nas_auto_register_readiness_response(packet,
                    packet_length, (uint16_t)(3u + index), readiness_message,
                    readiness_type, &ready) ==
                    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RESPONSE_SUCCESS);
                CHECK(ready ==
                    (value_number == 2u && technology_number == 1u));
            }
        }
        CHECK(expose_qmi_nas_auto_register_readiness_response(packet,
            packet_length, (uint16_t)(4u + index), readiness_message,
            readiness_type, &ready) ==
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RESPONSE_WIRE);
        CHECK(expose_qmi_nas_auto_register_readiness_response(packet,
            packet_length, (uint16_t)(3u + index), readiness_message,
            index == 0u ? 0x11u : 0x12u, &ready) ==
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RESPONSE_WIRE);
        CHECK(expose_qmi_nas_auto_register_readiness_response(packet,
            packet_length, (uint16_t)(3u + index), readiness_message,
            readiness_type, NULL) ==
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RESPONSE_WIRE);

        CHECK(begin_qmi_success_response(packet, sizeof(packet),
            &packet_length, (uint16_t)(3u + index), readiness_message) == 0);
        CHECK(append_tlv(packet, sizeof(packet), &packet_length,
            readiness_type, value, sizeof(value)) == 0);
        CHECK(expose_qmi_nas_auto_register_readiness_response(packet,
            packet_length, (uint16_t)(3u + index), readiness_message,
            readiness_type, &ready) ==
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RESPONSE_MISSING);
        CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x14u,
            technology, sizeof(technology)) == 0);
        CHECK(append_tlv(packet, sizeof(packet), &packet_length,
            readiness_type, value, sizeof(value)) == 0);
        CHECK(expose_qmi_nas_auto_register_readiness_response(packet,
            packet_length, (uint16_t)(3u + index), readiness_message,
            readiness_type, &ready) ==
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RESPONSE_DUPLICATE);

        CHECK(begin_qmi_success_response(packet, sizeof(packet),
            &packet_length, (uint16_t)(3u + index), readiness_message) == 0);
        CHECK(append_tlv(packet, sizeof(packet), &packet_length,
            readiness_type, value, sizeof(value)) == 0);
        CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x14u,
            technology, sizeof(technology)) == 0);
        packet[10] = 1u;
        CHECK(expose_qmi_nas_auto_register_readiness_response(packet,
            packet_length, (uint16_t)(3u + index), readiness_message,
            readiness_type, &ready) ==
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RESPONSE_STATUS);
    }
    CHECK(expose_qmi_nas_auto_register_readiness_boundary_name(
        (enum expose_qmi_nas_auto_register_readiness_boundary)6) == NULL);
    CHECK(expose_qmi_nas_auto_register_readiness_invalid_reason_name(
        (enum expose_qmi_nas_auto_register_readiness_invalid_reason)14) ==
        NULL);
    CHECK(expose_qmi_nas_auto_register_readiness_failed_check_name(
        (enum expose_qmi_nas_auto_register_readiness_failed_check)10) == NULL);
    return 0;
}

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE
/* @ref LLP 0157#v26-c0-plus110-late-ims-router-solicitation-discriminator
 * — close packet, proc-source, timing, progress, and projection domains. */
#define IMS_LINK_LIVENESS_FIXTURE_RESERVE 1u
#define IMS_LINK_LIVENESS_FIXTURE_SEND 2u
#define IMS_LINK_LIVENESS_FIXTURE_BOTH 3u
#define IMS_LINK_LIVENESS_PROGRESS(met, interface_value, source_value, socket_value, packet_value, drain, reserved, sent, successes) \
    { (met), (interface_value), (source_value), (socket_value), \
      (packet_value), (drain), (reserved), (sent), (successes) }

struct ims_link_liveness_invalid_fixture {
    unsigned int strategy_mask;
    enum expose_qmi_ims_link_liveness_boundary boundary;
    enum expose_qmi_ims_link_liveness_invalid_reason reason;
    enum expose_qmi_ims_link_liveness_failed_check failed_check;
    unsigned int status;
    uint32_t action_origin_offset_ms;
    struct expose_qmi_ims_link_liveness_progress progress;
};

static const struct ims_link_liveness_invalid_fixture
ims_link_liveness_invalid_fixtures[] = {
    { IMS_LINK_LIVENESS_FIXTURE_BOTH,
      EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_PREPARE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_CLOCK,
      EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_ACTION_ORIGIN,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID, 0u,
      IMS_LINK_LIVENESS_PROGRESS(0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u) },
    { IMS_LINK_LIVENESS_FIXTURE_BOTH,
      EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_PREPARE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_INTERNAL_CONTRACT,
      EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_INTERNAL_CONTRACT,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID,
      EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MIN_MS,
      IMS_LINK_LIVENESS_PROGRESS(0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u) },
    { IMS_LINK_LIVENESS_FIXTURE_BOTH,
      EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_PREPARE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_INTERFACE_NOT_READY,
      EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_INTERFACE_READY,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID,
      EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MIN_MS,
      IMS_LINK_LIVENESS_PROGRESS(0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u) },
    { IMS_LINK_LIVENESS_FIXTURE_BOTH,
      EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_PREPARE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_SOURCE_NOT_READY,
      EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_SOURCE_READY,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID,
      EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MIN_MS,
      IMS_LINK_LIVENESS_PROGRESS(0u, 1u, 0u, 0u, 0u, 0u, 0u, 0u, 0u) },
    { IMS_LINK_LIVENESS_FIXTURE_BOTH,
      EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_PREPARE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_SOCKET_NOT_READY,
      EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_SOCKET_READY,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID,
      EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MIN_MS,
      IMS_LINK_LIVENESS_PROGRESS(0u, 1u, 1u, 0u, 0u, 0u, 0u, 0u, 0u) },
    { IMS_LINK_LIVENESS_FIXTURE_BOTH,
      EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_PREPARE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_PACKET_NOT_READY,
      EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_PACKET_READY,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID,
      EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MIN_MS,
      IMS_LINK_LIVENESS_PROGRESS(0u, 1u, 1u, 1u, 0u, 0u, 0u, 0u, 0u) },
    { IMS_LINK_LIVENESS_FIXTURE_BOTH,
      EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_SLOT_IDLE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_INTERNAL_CONTRACT,
      EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_TERMINAL_PROGRESS,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID,
      EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MIN_MS,
      IMS_LINK_LIVENESS_PROGRESS(0u, 1u, 1u, 1u, 1u, 0u, 0u, 0u, 0u) },
    { IMS_LINK_LIVENESS_FIXTURE_BOTH,
      EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_SLOT_IDLE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_DEADLINE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_ACTION_DEADLINE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID,
      EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MIN_MS,
      IMS_LINK_LIVENESS_PROGRESS(0u, 1u, 1u, 1u, 1u, 0u, 0u, 0u, 0u) },
    { IMS_LINK_LIVENESS_FIXTURE_BOTH,
      EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_SLOT_IDLE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_INTERFACE_NOT_READY,
      EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_INTERFACE_REVALIDATE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID,
      EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MIN_MS,
      IMS_LINK_LIVENESS_PROGRESS(0u, 1u, 1u, 1u, 1u, 0u, 0u, 0u, 0u) },
    { IMS_LINK_LIVENESS_FIXTURE_BOTH,
      EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_SLOT_IDLE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_SOURCE_NOT_READY,
      EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_SOURCE_REVALIDATE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID,
      EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MIN_MS,
      IMS_LINK_LIVENESS_PROGRESS(0u, 1u, 1u, 1u, 1u, 0u, 0u, 0u, 0u) },
    { IMS_LINK_LIVENESS_FIXTURE_BOTH,
      EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_SLOT_IDLE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_WDS_DRAIN,
      EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_ENTRY_WDS_DRAIN,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID,
      EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MIN_MS,
      IMS_LINK_LIVENESS_PROGRESS(0u, 1u, 1u, 1u, 1u, 0u, 0u, 0u, 0u) },
    { IMS_LINK_LIVENESS_FIXTURE_BOTH,
      EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_SLOT_IDLE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_WDS_CONTINUITY,
      EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_ENTRY_WDS_CONTINUITY,
      EXPOSE_QMI_IMS_LINK_LIVENESS_PRETREATMENT_SEMANTIC_LOSS,
      EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MIN_MS,
      IMS_LINK_LIVENESS_PROGRESS(0u, 1u, 1u, 1u, 1u, 0u, 0u, 0u, 0u) },
    { IMS_LINK_LIVENESS_FIXTURE_BOTH,
      EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_SLOT_IDLE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_INTERNAL_CONTRACT,
      EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_TERMINAL_PROGRESS,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID,
      EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MIN_MS,
      IMS_LINK_LIVENESS_PROGRESS(0u, 1u, 1u, 1u, 1u, 1u, 0u, 0u, 0u) },
    { IMS_LINK_LIVENESS_FIXTURE_BOTH,
      EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_SLOT_IDLE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_DEADLINE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_ACTION_DEADLINE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID,
      EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MIN_MS,
      IMS_LINK_LIVENESS_PROGRESS(0u, 1u, 1u, 1u, 1u, 1u, 0u, 0u, 0u) },
    { IMS_LINK_LIVENESS_FIXTURE_RESERVE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_SLOT_IDLE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_INTERNAL_CONTRACT,
      EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_PACKET_RESERVE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID,
      EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MIN_MS,
      IMS_LINK_LIVENESS_PROGRESS(0u, 1u, 1u, 1u, 1u, 1u, 0u, 0u, 0u) },
    { IMS_LINK_LIVENESS_FIXTURE_SEND,
      EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_SLOT_IDLE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_SEND,
      EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_PACKET_SEND,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID,
      EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MIN_MS,
      IMS_LINK_LIVENESS_PROGRESS(0u, 1u, 1u, 1u, 1u, 1u, 0u, 0u, 0u) },
    { IMS_LINK_LIVENESS_FIXTURE_RESERVE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_SLOT_IDLE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_DEADLINE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_ACTION_DEADLINE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID,
      EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MIN_MS,
      IMS_LINK_LIVENESS_PROGRESS(0u, 1u, 1u, 1u, 1u, 1u, 1u, 0u, 0u) },
    { IMS_LINK_LIVENESS_FIXTURE_SEND,
      EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_SLOT_IDLE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_DEADLINE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_ACTION_DEADLINE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID,
      EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MIN_MS,
      IMS_LINK_LIVENESS_PROGRESS(0u, 1u, 1u, 1u, 1u, 1u, 0u, 1u, 1u) },
    { IMS_LINK_LIVENESS_FIXTURE_RESERVE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_SLOT_IDLE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_SOCKET_CLOSE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_SOCKET_CLOSE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID,
      EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MIN_MS,
      IMS_LINK_LIVENESS_PROGRESS(1u, 1u, 1u, 1u, 1u, 1u, 1u, 0u, 0u) },
    { IMS_LINK_LIVENESS_FIXTURE_SEND,
      EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_SLOT_IDLE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_SOCKET_CLOSE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_SOCKET_CLOSE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID,
      EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MIN_MS,
      IMS_LINK_LIVENESS_PROGRESS(1u, 1u, 1u, 1u, 1u, 1u, 0u, 1u, 1u) },
    { IMS_LINK_LIVENESS_FIXTURE_RESERVE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_SLOT_IDLE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_INTERNAL_CONTRACT,
      EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_TERMINAL_PROGRESS,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID,
      EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MIN_MS,
      IMS_LINK_LIVENESS_PROGRESS(1u, 1u, 1u, 1u, 1u, 1u, 1u, 0u, 0u) },
    { IMS_LINK_LIVENESS_FIXTURE_SEND,
      EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_SLOT_IDLE,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_INTERNAL_CONTRACT,
      EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_TERMINAL_PROGRESS,
      EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID,
      EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MIN_MS,
      IMS_LINK_LIVENESS_PROGRESS(1u, 1u, 1u, 1u, 1u, 1u, 0u, 1u, 1u) },
};

static int ims_link_liveness_invalid_fixture_expected(
        enum expose_qmi_ims_link_liveness_strategy strategy,
        enum expose_qmi_ims_link_liveness_boundary boundary,
        enum expose_qmi_ims_link_liveness_invalid_reason reason,
        enum expose_qmi_ims_link_liveness_failed_check failed_check,
        unsigned int status, uint32_t action_origin_offset_ms,
        const struct expose_qmi_ims_link_liveness_progress *progress) {
    unsigned int strategy_mask = strategy ==
            EXPOSE_QMI_IMS_LINK_LIVENESS_RESERVE_LATE_RS_ONCE ?
        IMS_LINK_LIVENESS_FIXTURE_RESERVE :
        IMS_LINK_LIVENESS_FIXTURE_SEND;
    size_t index;

    for (index = 0u; index < sizeof(ims_link_liveness_invalid_fixtures) /
            sizeof(ims_link_liveness_invalid_fixtures[0]); index++) {
        const struct ims_link_liveness_invalid_fixture *fixture =
            &ims_link_liveness_invalid_fixtures[index];
        int offset_matches = fixture->action_origin_offset_ms == 0u ?
            action_origin_offset_ms == 0u :
            action_origin_offset_ms >=
                EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MIN_MS &&
            action_origin_offset_ms <=
                EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MAX_MS;

        if ((fixture->strategy_mask & strategy_mask) != 0u &&
                fixture->boundary == boundary && fixture->reason == reason &&
                fixture->failed_check == failed_check &&
                fixture->status == status && offset_matches &&
                expose_qmi_ims_link_liveness_progress_matches(progress,
                    fixture->progress.deadline_met,
                    fixture->progress.interface_ready,
                    fixture->progress.source_ready,
                    fixture->progress.socket_ready,
                    fixture->progress.packet_ready,
                    fixture->progress.entry_wds_drains,
                    fixture->progress.packet_reserved,
                    fixture->progress.packet_sent,
                    fixture->progress.send_successes))
            return 1;
    }
    return 0;
}

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_SEND_LATE_RS_ONCE
static int ims_link_liveness_test_send_once(void *context) {
    unsigned int *calls = context;

    if (calls == NULL) return -1;
    (*calls)++;
    return (int)EXPOSE_QMI_IMS_LINK_LIVENESS_PACKET_SIZE;
}
#endif

#undef IMS_LINK_LIVENESS_PROGRESS

static int test_ims_link_liveness_package(void) {
    static const char *const boundary_names[] = {
        "prepare", "slot-idle",
    };
    static const char *const reason_names[] = {
        "internal-contract", "interface-not-ready", "source-not-ready",
        "socket-not-ready", "packet-not-ready", "clock-invalid",
        "deadline-missed", "wds-drain-invalid", "wds-continuity-loss",
        "send-failed", "socket-close-failed",
    };
    static const char *const check_names[] = {
        "internal-contract", "action-origin", "interface-ready",
        "source-ready", "socket-ready", "packet-ready",
        "action-deadline", "interface-revalidate", "source-revalidate",
        "entry-wds-drain", "entry-wds-continuity", "packet-reserve",
        "packet-send", "socket-close", "terminal-progress",
    };
    struct expose_qmi_ims_link_liveness_progress liveness = {
        .deadline_met = 1u,
        .interface_ready = 1u,
        .source_ready = 1u,
        .socket_ready = 1u,
        .packet_ready = 1u,
        .entry_wds_drains = 1u,
        .packet_reserved = 1u,
    };
    struct expose_qmi_ims_link_liveness_progress changed_liveness;
    struct expose_qmi_nas_auto_register_progress nas = {
        .nas_requests_sent = 5u,
        .nas_responses = 5u,
        .nas_transactions_reserved = 0u,
        .nas_slots_completed = 0u,
        .nas_drain_checkpoints = 0u,
        .nas_indications_consumed = 0u,
        .nas_legacy_registration_one = 0u,
        .owner_closed = 0u,
        .ims_wds_drains = 1u,
        .imsa_drain_checkpoints = 1u,
        .nas_next_transaction = 6u,
        .ims_wds_next_transaction = 8u,
        .imsa_next_transaction = 3u,
    };
    struct expose_qmi_nas_auto_register_progress changed_nas;
    static const char proc_global[] =
        "20010db8000000000000000000000001 06 40 00 80 rmnet_data1\n";
    static const char proc_link_local[] =
        "fe800000000000000000000000000001 06 40 20 80 rmnet_data1\n";
    static const char *const rejected_scope_lines[] = {
        "fe800000000000000000000000000001 06 40 fd 80 rmnet_data1\n",
        "fe800000000000000000000000000001 06 40 02 80 rmnet_data1\n",
        "fe800000000000000000000000000001 06 40 40 80 rmnet_data1\n",
    };
    static const char *const rejected_flag_lines[] = {
        "fe800000000000000000000000000001 06 40 20 04 rmnet_data1\n",
        "fe800000000000000000000000000001 06 40 20 08 rmnet_data1\n",
        "fe800000000000000000000000000001 06 40 20 20 rmnet_data1\n",
        "fe800000000000000000000000000001 06 40 20 40 rmnet_data1\n",
    };
    struct expose_qmi_ims_link_liveness_proc_ipv6_entry proc_global_entry;
    struct expose_qmi_ims_link_liveness_proc_ipv6_entry proc_link_entry;
    struct expose_qmi_ims_link_liveness_proc_ipv6_entry proc_entry;
    struct expose_qmi_ims_link_liveness_proc_ipv6_inventory proc_inventory;
    uint8_t wrong_source[16];
    uint8_t packet[EXPOSE_QMI_IMS_LINK_LIVENESS_PACKET_SIZE];
    uint8_t mutated_packet[EXPOSE_QMI_IMS_LINK_LIVENESS_PACKET_SIZE];
    static const uint8_t expected_packet[] = {
        133u, 0u, 0u, 0u, 0u, 0u, 0u, 0u,
    };
    size_t packet_length = 0u;
    size_t index;
    uint32_t offset = 0u;
    unsigned int action_status_value;
    unsigned int liveness_status_value;
    unsigned int *liveness_fields = (unsigned int *)&changed_liveness;
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_SEND_LATE_RS_ONCE
    unsigned int send_calls = 0u;
#endif

    CHECK(EXPOSE_QMI_IMS_LINK_LIVENESS_FIRST_CONNECTED_AGE_MS == 110000u);
    CHECK(EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MIN_MS == 37000u);
    CHECK(EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MAX_MS == 44900u);
    CHECK(EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_DEADLINE_MS == 100u);
    CHECK(EXPOSE_QMI_IMS_LINK_LIVENESS_NAS_SLOT == 4u);
    CHECK(EXPOSE_QMI_IMS_LINK_LIVENESS_PACKET_SIZE == 8u);
    CHECK(EXPOSE_QMI_IMS_LINK_LIVENESS_ROUTER_SOLICITATION_TYPE == 133u);
    CHECK(EXPOSE_QMI_IMS_LINK_LIVENESS_MULTICAST_HOPS == 255u);
    CHECK(EXPOSE_QMI_PROC_IPV6_SCOPE_GLOBAL == 0x00u);
    CHECK(EXPOSE_QMI_PROC_IPV6_SCOPE_LINKLOCAL == 0x20u);
    CHECK(EXPOSE_QMI_PROC_IPV6_FLAG_OPTIMISTIC == 0x04u);
    CHECK(EXPOSE_QMI_PROC_IPV6_FLAG_DADFAILED == 0x08u);
    CHECK(EXPOSE_QMI_PROC_IPV6_FLAG_DEPRECATED == 0x20u);
    CHECK(EXPOSE_QMI_PROC_IPV6_FLAG_TENTATIVE == 0x40u);
    CHECK(EXPOSE_QMI_IMS_LINK_LIVENESS_COMPLETE == 0 &&
        EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID == 1 &&
        EXPOSE_QMI_IMS_LINK_LIVENESS_PRETREATMENT_SEMANTIC_LOSS == 2 &&
        EXPOSE_QMI_IMS_LINK_LIVENESS_NOT_ATTEMPTED == 3);
    for (action_status_value = 0u; action_status_value <= 3u;
            action_status_value++)
        for (liveness_status_value = 0u; liveness_status_value <= 3u;
                liveness_status_value++)
            CHECK(expose_qmi_ims_link_liveness_voice_gate_complete(
                (int)action_status_value, liveness_status_value) ==
                (action_status_value ==
                    EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_COMPLETE &&
                 liveness_status_value ==
                    EXPOSE_QMI_IMS_LINK_LIVENESS_COMPLETE));
    CHECK(!expose_qmi_ims_link_liveness_voice_gate_complete(-1,
        EXPOSE_QMI_IMS_LINK_LIVENESS_COMPLETE));
    CHECK(!expose_qmi_ims_link_liveness_voice_gate_complete(
        EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_COMPLETE, 4u));
    CHECK(strcmp(expose_qmi_ims_link_liveness_strategy_name(
        EXPOSE_QMI_IMS_LINK_LIVENESS_RESERVE_LATE_RS_ONCE),
        "reserve-late-ims-rs-once") == 0);
    CHECK(strcmp(expose_qmi_ims_link_liveness_strategy_name(
        EXPOSE_QMI_IMS_LINK_LIVENESS_SEND_LATE_RS_ONCE),
        "send-late-ims-rs-once") == 0);
    CHECK(expose_qmi_ims_link_liveness_strategy_name(
        (enum expose_qmi_ims_link_liveness_strategy)-1) == NULL);
    CHECK(expose_qmi_ims_link_liveness_strategy_name(
        (enum expose_qmi_ims_link_liveness_strategy)2) == NULL);
    CHECK(expose_qmi_ims_link_liveness_strategy_sends(
        EXPOSE_QMI_IMS_LINK_LIVENESS_RESERVE_LATE_RS_ONCE) == 0);
    CHECK(expose_qmi_ims_link_liveness_strategy_sends(
        EXPOSE_QMI_IMS_LINK_LIVENESS_SEND_LATE_RS_ONCE) == 1);
    CHECK(expose_qmi_ims_link_liveness_strategy_sends(
        (enum expose_qmi_ims_link_liveness_strategy)2) == -1);
    for (index = 0u; index < sizeof(boundary_names) /
            sizeof(boundary_names[0]); index++)
        CHECK(strcmp(expose_qmi_ims_link_liveness_boundary_name(
            (enum expose_qmi_ims_link_liveness_boundary)index),
            boundary_names[index]) == 0);
    CHECK(expose_qmi_ims_link_liveness_boundary_name(
        (enum expose_qmi_ims_link_liveness_boundary)-1) == NULL);
    CHECK(expose_qmi_ims_link_liveness_boundary_name(
        (enum expose_qmi_ims_link_liveness_boundary)2) == NULL);
    for (index = 0u; index < sizeof(reason_names) / sizeof(reason_names[0]);
            index++)
        CHECK(strcmp(expose_qmi_ims_link_liveness_invalid_reason_name(
            (enum expose_qmi_ims_link_liveness_invalid_reason)index),
            reason_names[index]) == 0);
    CHECK(expose_qmi_ims_link_liveness_invalid_reason_name(
        (enum expose_qmi_ims_link_liveness_invalid_reason)-1) == NULL);
    CHECK(expose_qmi_ims_link_liveness_invalid_reason_name(
        (enum expose_qmi_ims_link_liveness_invalid_reason)11) == NULL);
    for (index = 0u; index < sizeof(check_names) / sizeof(check_names[0]);
            index++)
        CHECK(strcmp(expose_qmi_ims_link_liveness_failed_check_name(
            (enum expose_qmi_ims_link_liveness_failed_check)index),
            check_names[index]) == 0);
    CHECK(expose_qmi_ims_link_liveness_failed_check_name(
        (enum expose_qmi_ims_link_liveness_failed_check)-1) == NULL);
    CHECK(expose_qmi_ims_link_liveness_failed_check_name(
        (enum expose_qmi_ims_link_liveness_failed_check)15) == NULL);

    CHECK(expose_qmi_ims_link_liveness_action_origin_offset(1000, 74000,
        &offset) == 0 && offset == 37000u);
    CHECK(expose_qmi_ims_link_liveness_action_origin_offset(1000, 66100,
        &offset) == 0 && offset == 44900u);
    CHECK(expose_qmi_ims_link_liveness_action_origin_offset(1000, 74001,
        &offset) != 0);
    CHECK(expose_qmi_ims_link_liveness_action_origin_offset(1000, 66099,
        &offset) != 0);
    CHECK(expose_qmi_ims_link_liveness_action_origin_offset(-1, 0,
        &offset) != 0);
    CHECK(expose_qmi_ims_link_liveness_action_origin_offset(INT64_MAX, 0,
        &offset) != 0);
    CHECK(expose_qmi_ims_link_liveness_action_origin_offset(1000, 74000,
        NULL) != 0);

    CHECK(expose_qmi_ims_link_liveness_build_router_solicitation(packet,
        sizeof(packet), &packet_length) == 0);
    CHECK(packet_length == sizeof(expected_packet));
    CHECK(memcmp(packet, expected_packet, sizeof(expected_packet)) == 0);
    CHECK(expose_qmi_ims_link_liveness_packet_is_exact(packet,
        packet_length));
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_SEND_LATE_RS_ONCE
    CHECK(expose_qmi_ims_link_liveness_send_exact_packet_once(packet,
        packet_length, ims_link_liveness_test_send_once, &send_calls) ==
        (int)sizeof(expected_packet));
    CHECK(send_calls == 1u);
#endif
    for (index = 0u; index < sizeof(packet); index++) {
        memcpy(mutated_packet, packet, sizeof(mutated_packet));
        mutated_packet[index] ^= 1u;
        CHECK(!expose_qmi_ims_link_liveness_packet_is_exact(mutated_packet,
            sizeof(mutated_packet)));
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_SEND_LATE_RS_ONCE
        send_calls = 0u;
        CHECK(expose_qmi_ims_link_liveness_send_exact_packet_once(
            mutated_packet, sizeof(mutated_packet),
            ims_link_liveness_test_send_once, &send_calls) != 0);
        CHECK(send_calls == 0u);
#endif
    }
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_SEND_LATE_RS_ONCE
    send_calls = 0u;
    CHECK(expose_qmi_ims_link_liveness_send_exact_packet_once(packet,
        sizeof(packet) - 1u, ims_link_liveness_test_send_once,
        &send_calls) != 0 && send_calls == 0u);
    CHECK(expose_qmi_ims_link_liveness_send_exact_packet_once(packet,
        sizeof(packet), NULL, &send_calls) != 0 && send_calls == 0u);
#endif
    CHECK(!expose_qmi_ims_link_liveness_packet_is_exact(NULL,
        sizeof(packet)));
    CHECK(expose_qmi_ims_link_liveness_build_router_solicitation(NULL,
        sizeof(packet), &packet_length) != 0);
    CHECK(expose_qmi_ims_link_liveness_build_router_solicitation(packet,
        sizeof(packet) - 1u, &packet_length) != 0);
    CHECK(expose_qmi_ims_link_liveness_build_router_solicitation(packet,
        sizeof(packet), NULL) != 0);

    CHECK(expose_qmi_ims_link_liveness_parse_proc_ipv6_line(proc_global,
        &proc_global_entry) == 0);
    CHECK(proc_global_entry.ifindex == 6u &&
        proc_global_entry.prefix_length == 64u &&
        proc_global_entry.scope == EXPOSE_QMI_PROC_IPV6_SCOPE_GLOBAL &&
        proc_global_entry.flags == 0x80u &&
        strcmp(proc_global_entry.interface_name, "rmnet_data1") == 0);
    CHECK(expose_qmi_ims_link_liveness_parse_proc_ipv6_line(proc_link_local,
        &proc_link_entry) == 0);
    CHECK(proc_link_entry.scope == EXPOSE_QMI_PROC_IPV6_SCOPE_LINKLOCAL &&
        expose_qmi_ims_link_liveness_proc_ipv6_is_linklocal(
            proc_link_entry.address));
    memset(&proc_inventory, 0, sizeof(proc_inventory));
    CHECK(expose_qmi_ims_link_liveness_proc_ipv6_inventory_add(
        &proc_global_entry, 6u, "rmnet_data1", proc_global_entry.address,
        64u, &proc_inventory) == 0);
    CHECK(expose_qmi_ims_link_liveness_proc_ipv6_inventory_add(
        &proc_link_entry, 6u, "rmnet_data1", proc_global_entry.address,
        64u, &proc_inventory) == 0);
    CHECK(expose_qmi_ims_link_liveness_proc_ipv6_inventory_is_exact(
        &proc_inventory, proc_link_entry.address));
    memcpy(wrong_source, proc_link_entry.address, sizeof(wrong_source));
    wrong_source[15] ^= 1u;
    CHECK(!expose_qmi_ims_link_liveness_proc_ipv6_inventory_is_exact(
        &proc_inventory, wrong_source));

    for (index = 0u; index < sizeof(rejected_scope_lines) /
            sizeof(rejected_scope_lines[0]); index++) {
        CHECK(expose_qmi_ims_link_liveness_parse_proc_ipv6_line(
            rejected_scope_lines[index], &proc_entry) == 0);
        memset(&proc_inventory, 0, sizeof(proc_inventory));
        CHECK(expose_qmi_ims_link_liveness_proc_ipv6_inventory_add(
            &proc_global_entry, 6u, "rmnet_data1",
            proc_global_entry.address, 64u, &proc_inventory) == 0);
        CHECK(expose_qmi_ims_link_liveness_proc_ipv6_inventory_add(
            &proc_entry, 6u, "rmnet_data1", proc_global_entry.address,
            64u, &proc_inventory) == 0);
        CHECK(!expose_qmi_ims_link_liveness_proc_ipv6_inventory_is_exact(
            &proc_inventory, NULL));
    }
    for (index = 0u; index < sizeof(rejected_flag_lines) /
            sizeof(rejected_flag_lines[0]); index++) {
        CHECK(expose_qmi_ims_link_liveness_parse_proc_ipv6_line(
            rejected_flag_lines[index], &proc_entry) == 0);
        memset(&proc_inventory, 0, sizeof(proc_inventory));
        CHECK(expose_qmi_ims_link_liveness_proc_ipv6_inventory_add(
            &proc_global_entry, 6u, "rmnet_data1",
            proc_global_entry.address, 64u, &proc_inventory) == 0);
        CHECK(expose_qmi_ims_link_liveness_proc_ipv6_inventory_add(
            &proc_entry, 6u, "rmnet_data1", proc_global_entry.address,
            64u, &proc_inventory) == 0);
        CHECK(!expose_qmi_ims_link_liveness_proc_ipv6_inventory_is_exact(
            &proc_inventory, NULL));
    }

    memset(&proc_inventory, 0, sizeof(proc_inventory));
    CHECK(expose_qmi_ims_link_liveness_proc_ipv6_inventory_add(
        &proc_global_entry, 6u, "rmnet_data1", proc_global_entry.address,
        64u, &proc_inventory) == 0);
    CHECK(!expose_qmi_ims_link_liveness_proc_ipv6_inventory_is_exact(
        &proc_inventory, NULL));
    memset(&proc_inventory, 0, sizeof(proc_inventory));
    CHECK(expose_qmi_ims_link_liveness_proc_ipv6_inventory_add(
        &proc_link_entry, 6u, "rmnet_data1", proc_global_entry.address,
        64u, &proc_inventory) == 0);
    CHECK(!expose_qmi_ims_link_liveness_proc_ipv6_inventory_is_exact(
        &proc_inventory, NULL));
    memset(&proc_inventory, 0, sizeof(proc_inventory));
    CHECK(expose_qmi_ims_link_liveness_proc_ipv6_inventory_add(
        &proc_global_entry, 6u, "rmnet_data1", proc_global_entry.address,
        64u, &proc_inventory) == 0);
    CHECK(expose_qmi_ims_link_liveness_proc_ipv6_inventory_add(
        &proc_global_entry, 6u, "rmnet_data1", proc_global_entry.address,
        64u, &proc_inventory) == 0);
    CHECK(expose_qmi_ims_link_liveness_proc_ipv6_inventory_add(
        &proc_link_entry, 6u, "rmnet_data1", proc_global_entry.address,
        64u, &proc_inventory) == 0);
    CHECK(!expose_qmi_ims_link_liveness_proc_ipv6_inventory_is_exact(
        &proc_inventory, NULL));
    memset(&proc_inventory, 0, sizeof(proc_inventory));
    CHECK(expose_qmi_ims_link_liveness_proc_ipv6_inventory_add(
        &proc_global_entry, 6u, "rmnet_data1", proc_global_entry.address,
        64u, &proc_inventory) == 0);
    CHECK(expose_qmi_ims_link_liveness_proc_ipv6_inventory_add(
        &proc_link_entry, 6u, "rmnet_data1", proc_global_entry.address,
        64u, &proc_inventory) == 0);
    CHECK(expose_qmi_ims_link_liveness_proc_ipv6_inventory_add(
        &proc_link_entry, 6u, "rmnet_data1", proc_global_entry.address,
        64u, &proc_inventory) == 0);
    CHECK(!expose_qmi_ims_link_liveness_proc_ipv6_inventory_is_exact(
        &proc_inventory, NULL));
    CHECK(expose_qmi_ims_link_liveness_proc_ipv6_inventory_add(
        &proc_link_entry, 7u, "rmnet_data1", proc_global_entry.address,
        64u, &proc_inventory) != 0);
    CHECK(expose_qmi_ims_link_liveness_parse_proc_ipv6_line(NULL,
        &proc_entry) != 0);
    CHECK(expose_qmi_ims_link_liveness_parse_proc_ipv6_line(proc_global,
        NULL) != 0);
    CHECK(expose_qmi_ims_link_liveness_parse_proc_ipv6_line(
        "fe800000000000000000000000000001 06 40 20 80 rmnet_data1",
        &proc_entry) != 0);
    CHECK(expose_qmi_ims_link_liveness_parse_proc_ipv6_line(
        "fe800000000000000000000000000001 06 40 20 80 rmnet_data1 extra\n",
        &proc_entry) != 0);

    CHECK(expose_qmi_ims_link_liveness_progress_is_exact(
        EXPOSE_QMI_IMS_LINK_LIVENESS_RESERVE_LATE_RS_ONCE, &liveness));
    changed_liveness = liveness;
    changed_liveness.packet_reserved = 0u;
    changed_liveness.packet_sent = 1u;
    changed_liveness.send_successes = 1u;
    CHECK(expose_qmi_ims_link_liveness_progress_is_exact(
        EXPOSE_QMI_IMS_LINK_LIVENESS_SEND_LATE_RS_ONCE, &changed_liveness));
    CHECK(!expose_qmi_ims_link_liveness_progress_is_exact(
        (enum expose_qmi_ims_link_liveness_strategy)2, &liveness));
    CHECK(!expose_qmi_ims_link_liveness_progress_is_exact(
        EXPOSE_QMI_IMS_LINK_LIVENESS_RESERVE_LATE_RS_ONCE, NULL));
    for (index = 0u; index < sizeof(changed_liveness) /
            sizeof(unsigned int); index++) {
        changed_liveness = liveness;
        liveness_fields = (unsigned int *)&changed_liveness;
        liveness_fields[index]++;
        CHECK(!expose_qmi_ims_link_liveness_progress_is_exact(
            EXPOSE_QMI_IMS_LINK_LIVENESS_RESERVE_LATE_RS_ONCE,
            &changed_liveness));
    }

    CHECK(expose_qmi_ims_link_liveness_nas_progress_is_exact(
        EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_PREPARE, &nas));
    nas.nas_transactions_reserved = 17u;
    nas.nas_slots_completed = 4u;
    nas.nas_drain_checkpoints = 10u;
    nas.nas_next_transaction = 23u;
    CHECK(expose_qmi_ims_link_liveness_nas_progress_is_exact(
        EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_SLOT_IDLE, &nas));
    CHECK(!expose_qmi_ims_link_liveness_nas_progress_is_exact(
        (enum expose_qmi_ims_link_liveness_boundary)2, &nas));
    CHECK(!expose_qmi_ims_link_liveness_nas_progress_is_exact(
        EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_SLOT_IDLE, NULL));
#define CHECK_NAS_PROGRESS_MUTATION(field) do { \
    changed_nas = nas; \
    changed_nas.field++; \
    CHECK(!expose_qmi_ims_link_liveness_nas_progress_is_exact( \
        EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_SLOT_IDLE, &changed_nas)); \
} while (0)
    CHECK_NAS_PROGRESS_MUTATION(nas_requests_sent);
    CHECK_NAS_PROGRESS_MUTATION(nas_responses);
    CHECK_NAS_PROGRESS_MUTATION(nas_transactions_reserved);
    CHECK_NAS_PROGRESS_MUTATION(nas_slots_completed);
    CHECK_NAS_PROGRESS_MUTATION(nas_drain_checkpoints);
    changed_nas = nas;
    changed_nas.nas_indications_consumed =
        EXPOSE_QMI_NAS_AUTO_REGISTER_RECEIVE_CAP + 1u;
    CHECK(!expose_qmi_ims_link_liveness_nas_progress_is_exact(
        EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_SLOT_IDLE, &changed_nas));
    CHECK_NAS_PROGRESS_MUTATION(nas_legacy_registration_one);
    CHECK_NAS_PROGRESS_MUTATION(owner_closed);
    CHECK_NAS_PROGRESS_MUTATION(ims_wds_drains);
    CHECK_NAS_PROGRESS_MUTATION(imsa_drain_checkpoints);
    CHECK_NAS_PROGRESS_MUTATION(nas_next_transaction);
    CHECK_NAS_PROGRESS_MUTATION(ims_wds_next_transaction);
    CHECK_NAS_PROGRESS_MUTATION(imsa_next_transaction);
#undef CHECK_NAS_PROGRESS_MUTATION
    for (index = 0u; index < sizeof(ims_link_liveness_invalid_fixtures) /
            sizeof(ims_link_liveness_invalid_fixtures[0]); index++) {
        const struct ims_link_liveness_invalid_fixture *fixture =
            &ims_link_liveness_invalid_fixtures[index];
        unsigned int strategy_value;
        unsigned int field;

        for (strategy_value = 0u; strategy_value < 2u; strategy_value++) {
            enum expose_qmi_ims_link_liveness_strategy fixture_strategy =
                (enum expose_qmi_ims_link_liveness_strategy)strategy_value;
            unsigned int fixture_mask = strategy_value == 0u ?
                IMS_LINK_LIVENESS_FIXTURE_RESERVE :
                IMS_LINK_LIVENESS_FIXTURE_SEND;

            if ((fixture->strategy_mask & fixture_mask) == 0u) continue;
            CHECK(expose_qmi_ims_link_liveness_invalid_tuple_is_exact(
                fixture_strategy, fixture->boundary, fixture->reason,
                fixture->failed_check, fixture->status,
                fixture->action_origin_offset_ms, &fixture->progress));
            if (fixture->action_origin_offset_ms != 0u) {
                CHECK(expose_qmi_ims_link_liveness_invalid_tuple_is_exact(
                    fixture_strategy, fixture->boundary, fixture->reason,
                    fixture->failed_check, fixture->status,
                    EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MAX_MS,
                    &fixture->progress));
                CHECK(!expose_qmi_ims_link_liveness_invalid_tuple_is_exact(
                    fixture_strategy, fixture->boundary, fixture->reason,
                    fixture->failed_check, fixture->status,
                    EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MIN_MS -
                        1u,
                    &fixture->progress));
                CHECK(!expose_qmi_ims_link_liveness_invalid_tuple_is_exact(
                    fixture_strategy, fixture->boundary, fixture->reason,
                    fixture->failed_check, fixture->status,
                    EXPOSE_QMI_IMS_LINK_LIVENESS_ACTION_ORIGIN_OFFSET_MAX_MS +
                        1u,
                    &fixture->progress));
            }
            for (field = 0u; field < sizeof(changed_liveness) /
                    sizeof(unsigned int); field++) {
                changed_liveness = fixture->progress;
                liveness_fields = (unsigned int *)&changed_liveness;
                liveness_fields[field] += 2u;
                CHECK(!expose_qmi_ims_link_liveness_invalid_tuple_is_exact(
                    fixture_strategy, fixture->boundary, fixture->reason,
                    fixture->failed_check, fixture->status,
                    fixture->action_origin_offset_ms, &changed_liveness));
            }
        }
    }
    for (index = 0u; index < sizeof(ims_link_liveness_invalid_fixtures) /
            sizeof(ims_link_liveness_invalid_fixtures[0]); index++) {
        const struct ims_link_liveness_invalid_fixture *fixture =
            &ims_link_liveness_invalid_fixtures[index];
        unsigned int strategy_value;
        unsigned int boundary_value;
        unsigned int reason_value;
        unsigned int check_value;
        unsigned int status_value;

        for (strategy_value = 0u; strategy_value < 2u; strategy_value++)
            for (boundary_value = 0u; boundary_value < 2u; boundary_value++)
                for (reason_value = 0u; reason_value < 11u; reason_value++)
                    for (check_value = 0u; check_value < 15u; check_value++)
                        for (status_value = 0u; status_value < 4u;
                                status_value++) {
                            enum expose_qmi_ims_link_liveness_strategy
                                candidate_strategy =
                                    (enum expose_qmi_ims_link_liveness_strategy)
                                        strategy_value;
                            enum expose_qmi_ims_link_liveness_boundary
                                candidate_boundary =
                                    (enum expose_qmi_ims_link_liveness_boundary)
                                        boundary_value;
                            enum expose_qmi_ims_link_liveness_invalid_reason
                                candidate_reason =
                                    (enum expose_qmi_ims_link_liveness_invalid_reason)
                                        reason_value;
                            enum expose_qmi_ims_link_liveness_failed_check
                                candidate_check =
                                    (enum expose_qmi_ims_link_liveness_failed_check)
                                        check_value;
                            int expected =
                                ims_link_liveness_invalid_fixture_expected(
                                    candidate_strategy, candidate_boundary,
                                    candidate_reason, candidate_check,
                                    status_value,
                                    fixture->action_origin_offset_ms,
                                    &fixture->progress);
                            int actual =
                                expose_qmi_ims_link_liveness_invalid_tuple_is_exact(
                                    candidate_strategy, candidate_boundary,
                                    candidate_reason, candidate_check,
                                    status_value,
                                    fixture->action_origin_offset_ms,
                                    &fixture->progress);

                            CHECK(actual == expected);
                        }
    }
    CHECK(!expose_qmi_ims_link_liveness_invalid_tuple_is_exact(
        (enum expose_qmi_ims_link_liveness_strategy)2,
        EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_PREPARE,
        EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_CLOCK,
        EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_ACTION_ORIGIN,
        EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID, 0u,
        &ims_link_liveness_invalid_fixtures[0].progress));
    CHECK(!expose_qmi_ims_link_liveness_invalid_tuple_is_exact(
        EXPOSE_QMI_IMS_LINK_LIVENESS_RESERVE_LATE_RS_ONCE,
        EXPOSE_QMI_IMS_LINK_LIVENESS_BOUNDARY_PREPARE,
        EXPOSE_QMI_IMS_LINK_LIVENESS_INVALID_CLOCK,
        EXPOSE_QMI_IMS_LINK_LIVENESS_CHECK_ACTION_ORIGIN,
        EXPOSE_QMI_IMS_LINK_LIVENESS_INFRASTRUCTURE_INVALID, 0u, NULL));
    return 0;
}
#endif

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE
struct ims_wds_second_start_invalid_fixture {
    enum expose_qmi_ims_wds_second_start_strategy strategy;
    enum expose_qmi_ims_wds_second_start_boundary boundary;
    enum expose_qmi_ims_wds_second_start_invalid_reason reason;
    enum expose_qmi_ims_wds_second_start_failed_check failed_check;
    enum expose_qmi_ims_wds_second_start_rejection_class rejection_class;
    unsigned int status;
    uint16_t ims_wds_next_transaction;
    struct expose_qmi_ims_wds_second_start_progress progress;
};

#define SECOND_START_FIXTURE(strategy_value, boundary_value, reason_value, \
        check_value, status_value, transaction_value, drain, reserved, sent, \
        responses, accepted_value) \
    { (strategy_value), (boundary_value), (reason_value), (check_value), \
      EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_NOT_APPLICABLE, \
      (status_value), (transaction_value), \
      { 0u, (drain), (reserved), (sent), (responses), (accepted_value) } }

#define SECOND_START_REJECTION_FIXTURE(class_value) \
    { EXPOSE_QMI_IMS_WDS_SECOND_START_SEND_ONCE, \
      EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_WINDOW, \
      EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_START_REJECTED, \
      EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_START_RESULT, (class_value), \
      1u, 9u, { 0u, 1u, 0u, 1u, 0u, 0u } }

#define SECOND_START_COMMON_ROWS(strategy_value) \
    SECOND_START_FIXTURE(strategy_value, \
        EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_ENTRY, \
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_INTERNAL_CONTRACT, \
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_ACTION_ENTRY, 1u, 8u, \
        0u, 0u, 0u, 0u, 0u), \
    SECOND_START_FIXTURE(strategy_value, \
        EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_ENTRY, \
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_CLOCK, \
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_ACTION_ORIGIN, 1u, 8u, \
        0u, 0u, 0u, 0u, 0u), \
    SECOND_START_FIXTURE(strategy_value, \
        EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_ENTRY, \
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_DEADLINE, \
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_SEND_DEADLINE, 1u, 8u, \
        0u, 0u, 0u, 0u, 0u), \
    SECOND_START_FIXTURE(strategy_value, \
        EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_ENTRY, \
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_WDS_DRAIN, \
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_ENTRY_WDS_DRAIN, 1u, 8u, \
        0u, 0u, 0u, 0u, 0u), \
    SECOND_START_FIXTURE(strategy_value, \
        EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_ENTRY, \
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_DEADLINE, \
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_SEND_DEADLINE, 1u, 8u, \
        1u, 0u, 0u, 0u, 0u), \
    SECOND_START_FIXTURE(strategy_value, \
        EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_ENTRY, \
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_WDS_CONTINUITY, \
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_ENTRY_WDS_CONTINUITY, 2u, 8u, \
        1u, 0u, 0u, 0u, 0u)

static const struct ims_wds_second_start_invalid_fixture
ims_wds_second_start_invalid_fixtures[] = {
    SECOND_START_COMMON_ROWS(EXPOSE_QMI_IMS_WDS_SECOND_START_RESERVE),
    SECOND_START_FIXTURE(EXPOSE_QMI_IMS_WDS_SECOND_START_RESERVE,
        EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_ENTRY,
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_INTERNAL_CONTRACT,
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_START_RESERVE, 1u, 8u,
        1u, 0u, 0u, 0u, 0u),
    SECOND_START_FIXTURE(EXPOSE_QMI_IMS_WDS_SECOND_START_RESERVE,
        EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_WINDOW,
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_WDS_PUMP,
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_ACTION_WINDOW_RX, 1u, 9u,
        1u, 1u, 0u, 0u, 0u),
    SECOND_START_FIXTURE(EXPOSE_QMI_IMS_WDS_SECOND_START_RESERVE,
        EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_WINDOW,
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_WDS_CONTINUITY,
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_ACTION_WINDOW_CONTINUITY,
        2u, 9u, 1u, 1u, 0u, 0u, 0u),
    SECOND_START_FIXTURE(EXPOSE_QMI_IMS_WDS_SECOND_START_RESERVE,
        EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_TERMINAL,
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_WDS_DRAIN,
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_EXIT_WDS_DRAIN, 1u, 9u,
        1u, 1u, 0u, 0u, 0u),
    SECOND_START_FIXTURE(EXPOSE_QMI_IMS_WDS_SECOND_START_RESERVE,
        EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_TERMINAL,
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_WDS_CONTINUITY,
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_EXIT_WDS_CONTINUITY, 2u, 9u,
        2u, 1u, 0u, 0u, 0u),
    SECOND_START_FIXTURE(EXPOSE_QMI_IMS_WDS_SECOND_START_RESERVE,
        EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_TERMINAL,
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_DEADLINE,
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_ACTION_DEADLINE, 1u, 9u,
        2u, 1u, 0u, 0u, 0u),

    SECOND_START_COMMON_ROWS(EXPOSE_QMI_IMS_WDS_SECOND_START_SEND_ONCE),
    SECOND_START_FIXTURE(EXPOSE_QMI_IMS_WDS_SECOND_START_SEND_ONCE,
        EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_ENTRY,
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_INTERNAL_CONTRACT,
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_START_REQUEST, 1u, 8u,
        1u, 0u, 0u, 0u, 0u),
    SECOND_START_FIXTURE(EXPOSE_QMI_IMS_WDS_SECOND_START_SEND_ONCE,
        EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_ENTRY,
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_START_SEND,
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_START_SEND, 1u, 9u,
        1u, 0u, 0u, 0u, 0u),
#define SECOND_START_SEND_WINDOW_ROWS(reason_value, check_value, status_value) \
    SECOND_START_FIXTURE(EXPOSE_QMI_IMS_WDS_SECOND_START_SEND_ONCE, \
        EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_WINDOW, \
        reason_value, check_value, status_value, 9u, \
        1u, 0u, 1u, 0u, 0u), \
    SECOND_START_FIXTURE(EXPOSE_QMI_IMS_WDS_SECOND_START_SEND_ONCE, \
        EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_WINDOW, \
        reason_value, check_value, status_value, 9u, \
        1u, 0u, 1u, 1u, 1u)
    SECOND_START_SEND_WINDOW_ROWS(
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_WDS_PUMP,
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_ACTION_WINDOW_RX, 1u),
    SECOND_START_SEND_WINDOW_ROWS(
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_WDS_CONTINUITY,
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_ACTION_WINDOW_CONTINUITY, 2u),
#undef SECOND_START_SEND_WINDOW_ROWS
#define SECOND_START_SEND_RESPONSE_ROW(reason_value, check_value) \
    SECOND_START_FIXTURE(EXPOSE_QMI_IMS_WDS_SECOND_START_SEND_ONCE, \
        EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_WINDOW, \
        reason_value, check_value, 1u, 9u, 1u, 0u, 1u, 0u, 0u)
    SECOND_START_SEND_RESPONSE_ROW(
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_DEADLINE,
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_START_RESPONSE_DEADLINE),
    SECOND_START_SEND_RESPONSE_ROW(
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_START_RESPONSE,
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_START_RESPONSE),
    SECOND_START_REJECTION_FIXTURE(
        EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_CANONICAL_NO_EFFECT),
    SECOND_START_REJECTION_FIXTURE(
        EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_CANONICAL_OTHER_ERROR),
    SECOND_START_REJECTION_FIXTURE(
        EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_NONCANONICAL_REJECTED_PAIR),
    SECOND_START_SEND_RESPONSE_ROW(
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_START_RESPONSE,
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_START_HANDLE),
#undef SECOND_START_SEND_RESPONSE_ROW
    SECOND_START_FIXTURE(EXPOSE_QMI_IMS_WDS_SECOND_START_SEND_ONCE,
        EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_TERMINAL,
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_WDS_DRAIN,
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_EXIT_WDS_DRAIN, 1u, 9u,
        1u, 0u, 1u, 1u, 1u),
    SECOND_START_FIXTURE(EXPOSE_QMI_IMS_WDS_SECOND_START_SEND_ONCE,
        EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_TERMINAL,
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_WDS_CONTINUITY,
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_EXIT_WDS_CONTINUITY, 2u, 9u,
        2u, 0u, 1u, 1u, 1u),
    SECOND_START_FIXTURE(EXPOSE_QMI_IMS_WDS_SECOND_START_SEND_ONCE,
        EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_TERMINAL,
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_DEADLINE,
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_ACTION_DEADLINE, 1u, 9u,
        2u, 0u, 1u, 1u, 1u),
};
#undef SECOND_START_REJECTION_FIXTURE
#undef SECOND_START_COMMON_ROWS
#undef SECOND_START_FIXTURE

static int ims_wds_second_start_fixture_expected(
        enum expose_qmi_ims_wds_second_start_strategy strategy,
        enum expose_qmi_ims_wds_second_start_boundary boundary,
        enum expose_qmi_ims_wds_second_start_invalid_reason reason,
        enum expose_qmi_ims_wds_second_start_failed_check failed_check,
        enum expose_qmi_ims_wds_second_start_rejection_class rejection_class,
        unsigned int status, uint16_t ims_wds_next_transaction,
        const struct expose_qmi_ims_wds_second_start_progress *progress) {
    size_t index;

    if (progress == NULL) return 0;
    for (index = 0u; index < sizeof(ims_wds_second_start_invalid_fixtures) /
            sizeof(ims_wds_second_start_invalid_fixtures[0]); index++) {
        const struct ims_wds_second_start_invalid_fixture *fixture =
            &ims_wds_second_start_invalid_fixtures[index];

        if (fixture->strategy == strategy && fixture->boundary == boundary &&
                fixture->reason == reason &&
                fixture->failed_check == failed_check &&
                fixture->rejection_class == rejection_class &&
                fixture->status == status &&
                fixture->ims_wds_next_transaction ==
                    ims_wds_next_transaction &&
                memcmp(&fixture->progress, progress,
                    sizeof(*progress)) == 0)
            return 1;
    }
    return 0;
}

static int test_ims_wds_second_start_package(void) {
    static const uint8_t exact_request[] = {
        0x19u, 0x01u, 0x00u, 0x06u,
        0x31u, 0x01u, 0x00u, 0x01u,
        0x32u, 0x01u, 0x00u, 0xffu,
        0x35u, 0x01u, 0x00u, 0x01u,
    };
    static const char *const boundary_names[] = {
        "action-entry", "action-window", "action-terminal",
    };
    static const char *const reason_names[] = {
        "internal-contract", "clock-invalid", "deadline-missed",
        "wds-drain-invalid", "wds-continuity-loss", "wds-pump-invalid",
        "start-send-failed", "start-response-invalid", "start-rejected",
    };
    static const char *const check_names[] = {
        "action-entry", "action-origin", "send-deadline",
        "entry-wds-drain", "entry-wds-continuity", "start-reserve",
        "start-request", "start-send", "action-window-rx",
        "action-window-continuity", "start-response-deadline",
        "start-response", "start-result", "start-handle",
        "exit-wds-drain", "exit-wds-continuity", "action-deadline",
    };
    static const char *const rejection_class_names[] = {
        "not-applicable", "canonical-no-effect", "canonical-other-error",
        "noncanonical-rejected-pair",
    };
    struct expose_qmi_nas_auto_register_progress nas_progress = {
        .nas_requests_sent = 5u,
        .nas_responses = 5u,
        .nas_transactions_reserved = 21u,
        .nas_slots_completed = 5u,
        .nas_drain_checkpoints = 12u,
        .nas_indications_consumed = 0u,
        .nas_legacy_registration_one = 0u,
        .owner_closed = 0u,
        .ims_wds_drains = 1u,
        .imsa_drain_checkpoints = 1u,
        .nas_next_transaction = 27u,
        .ims_wds_next_transaction = 8u,
        .imsa_next_transaction = 3u,
    };
    const struct expose_qmi_ims_wds_second_start_progress reserve_terminal = {
        1u, 2u, 1u, 0u, 0u, 0u,
    };
    const struct expose_qmi_ims_wds_second_start_progress send_terminal = {
        1u, 2u, 0u, 1u, 1u, 1u,
    };
    struct expose_qmi_ims_wds_second_start_progress provisional_credit = {
        0u, 1u, 0u, 1u, 1u, 1u,
    };
    struct expose_qmi_nas_auto_register_cellular_done_projection projection;
    struct expose_qmi_nas_auto_register_progress post_action_progress;
    uint8_t packet[128];
    uint8_t mutated_request[sizeof(exact_request)];
    uint8_t handle[4];
    uint8_t success_status[4] = { 0u, 0u, 0u, 0u };
    uint8_t unknown = 0u;
    enum expose_qmi_ims_wds_second_start_rejection_class rejection_class =
        EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_NOT_APPLICABLE;
    size_t packet_length;
    size_t index;
    size_t reserve_invalid_rows = 0u;
    size_t send_invalid_rows = 0u;
    size_t rejection_class_rows[4] = { 0u, 0u, 0u, 0u };

    CHECK(EXPOSE_QMI_IMS_WDS_SECOND_START_ACTION_AGE_MS == 46000u);
    CHECK(EXPOSE_QMI_IMS_WDS_SECOND_START_SEND_DEADLINE_MS == 100u);
    CHECK(EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_WINDOW_MS == 900u);
    CHECK(EXPOSE_QMI_IMS_WDS_SECOND_START_ACTION_DEADLINE_MS == 1000u);
    CHECK(EXPOSE_QMI_IMS_WDS_SECOND_START_NAS_SLOT == 5u);
    CHECK(EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION == 8u);
    CHECK(EXPOSE_QMI_IMS_WDS_SECOND_START_TERMINAL_TRANSACTION == 9u);
    CHECK(EXPOSE_QMI_IMS_WDS_SECOND_START_REQUEST_SIZE ==
        sizeof(exact_request));
    CHECK(sizeof(ims_wds_second_start_invalid_fixtures) /
        sizeof(ims_wds_second_start_invalid_fixtures[0]) == 33u);
    CHECK(strcmp(expose_qmi_ims_wds_second_start_strategy_name(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESERVE),
        "reserve-second-same-owner-ims-wds-start") == 0);
    CHECK(strcmp(expose_qmi_ims_wds_second_start_strategy_name(
        EXPOSE_QMI_IMS_WDS_SECOND_START_SEND_ONCE),
        "send-second-same-owner-ims-wds-start-once") == 0);
    CHECK(expose_qmi_ims_wds_second_start_strategy_sends(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESERVE) == 0);
    CHECK(expose_qmi_ims_wds_second_start_strategy_sends(
        EXPOSE_QMI_IMS_WDS_SECOND_START_SEND_ONCE) == 1);
    CHECK(expose_qmi_ims_wds_second_start_strategy_name(
        (enum expose_qmi_ims_wds_second_start_strategy)-1) == NULL);
    CHECK(expose_qmi_ims_wds_second_start_strategy_sends(
        (enum expose_qmi_ims_wds_second_start_strategy)2) == -1);
    for (index = 0u; index < sizeof(boundary_names) /
            sizeof(boundary_names[0]); index++)
        CHECK(strcmp(expose_qmi_ims_wds_second_start_boundary_name(
            (enum expose_qmi_ims_wds_second_start_boundary)index),
            boundary_names[index]) == 0);
    for (index = 0u; index < sizeof(reason_names) /
            sizeof(reason_names[0]); index++)
        CHECK(strcmp(expose_qmi_ims_wds_second_start_invalid_reason_name(
            (enum expose_qmi_ims_wds_second_start_invalid_reason)index),
            reason_names[index]) == 0);
    for (index = 0u; index < sizeof(check_names) /
            sizeof(check_names[0]); index++)
        CHECK(strcmp(expose_qmi_ims_wds_second_start_failed_check_name(
            (enum expose_qmi_ims_wds_second_start_failed_check)index),
            check_names[index]) == 0);
    for (index = 0u; index < sizeof(rejection_class_names) /
            sizeof(rejection_class_names[0]); index++)
        CHECK(strcmp(expose_qmi_ims_wds_second_start_rejection_class_name(
            (enum expose_qmi_ims_wds_second_start_rejection_class)index),
            rejection_class_names[index]) == 0);
    CHECK(expose_qmi_ims_wds_second_start_rejection_class_name(
        (enum expose_qmi_ims_wds_second_start_rejection_class)-1) == NULL);
    CHECK(expose_qmi_ims_wds_second_start_rejection_class_name(
        (enum expose_qmi_ims_wds_second_start_rejection_class)4) == NULL);
    CHECK(sizeof(ims_wds_second_start_invalid_fixtures) /
        sizeof(ims_wds_second_start_invalid_fixtures[0]) == 33u);
    for (index = 0u; index < sizeof(ims_wds_second_start_invalid_fixtures) /
            sizeof(ims_wds_second_start_invalid_fixtures[0]); index++) {
        if (ims_wds_second_start_invalid_fixtures[index].strategy ==
                EXPOSE_QMI_IMS_WDS_SECOND_START_RESERVE)
            reserve_invalid_rows++;
        else if (ims_wds_second_start_invalid_fixtures[index].strategy ==
                EXPOSE_QMI_IMS_WDS_SECOND_START_SEND_ONCE)
            send_invalid_rows++;
        else
            CHECK(0);
        CHECK(ims_wds_second_start_invalid_fixtures[index].rejection_class >=
            EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_NOT_APPLICABLE);
        CHECK(ims_wds_second_start_invalid_fixtures[index].rejection_class <=
            EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_NONCANONICAL_REJECTED_PAIR);
        rejection_class_rows[
            ims_wds_second_start_invalid_fixtures[index].rejection_class]++;
        {
            size_t other;

            for (other = index + 1u;
                    other < sizeof(ims_wds_second_start_invalid_fixtures) /
                        sizeof(ims_wds_second_start_invalid_fixtures[0]);
                    other++)
                CHECK(memcmp(&ims_wds_second_start_invalid_fixtures[index],
                    &ims_wds_second_start_invalid_fixtures[other],
                    sizeof(ims_wds_second_start_invalid_fixtures[index])) != 0);
        }
    }
    CHECK(reserve_invalid_rows == 12u);
    CHECK(send_invalid_rows == 21u);
    CHECK(rejection_class_rows[
        EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_NOT_APPLICABLE] == 30u);
    CHECK(rejection_class_rows[
        EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_CANONICAL_NO_EFFECT] == 1u);
    CHECK(rejection_class_rows[
        EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_CANONICAL_OTHER_ERROR] == 1u);
    CHECK(rejection_class_rows[
        EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_NONCANONICAL_REJECTED_PAIR] == 1u);

    CHECK(expose_qmi_ims_wds_second_start_request_is_exact(exact_request,
        sizeof(exact_request), 1u));
    CHECK(!expose_qmi_ims_wds_second_start_request_is_exact(NULL,
        sizeof(exact_request), 1u));
    CHECK(!expose_qmi_ims_wds_second_start_request_is_exact(exact_request,
        sizeof(exact_request) - 1u, 1u));
    for (index = 0u; index < sizeof(exact_request); index++) {
        memcpy(mutated_request, exact_request, sizeof(exact_request));
        mutated_request[index] ^= 0x01u;
        CHECK(!expose_qmi_ims_wds_second_start_request_is_exact(
            mutated_request, sizeof(mutated_request), 1u));
    }
    memcpy(mutated_request, exact_request, sizeof(exact_request));
    mutated_request[7] = 9u;
    CHECK(expose_qmi_ims_wds_second_start_request_is_exact(mutated_request,
        sizeof(mutated_request), 9u));

    {
        unsigned int value;
        static const uint16_t representative_errors[] = {
            0u, 1u, 26u, UINT16_MAX,
        };

        rejection_class =
            EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_CANONICAL_NO_EFFECT;
        CHECK(expose_qmi_ims_wds_second_start_classify_rejection(
            0u, 0u, &rejection_class) == -1);
        CHECK(rejection_class ==
            EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_NOT_APPLICABLE);
        CHECK(expose_qmi_ims_wds_second_start_classify_rejection(
            1u, 26u, NULL) == -1);
        for (value = 0u; value <= UINT16_MAX; value++) {
            enum expose_qmi_ims_wds_second_start_rejection_class expected =
                value == 26u ?
                    EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_CANONICAL_NO_EFFECT :
                value == 0u ?
                    EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_NONCANONICAL_REJECTED_PAIR :
                    EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_CANONICAL_OTHER_ERROR;

            CHECK(expose_qmi_ims_wds_second_start_classify_rejection(
                1u, (uint16_t)value, &rejection_class) == 0);
            CHECK(rejection_class == expected);
        }
        for (value = 1u; value <= UINT16_MAX; value++) {
            CHECK(expose_qmi_ims_wds_second_start_classify_rejection(
                0u, (uint16_t)value, &rejection_class) == 0);
            CHECK(rejection_class ==
                EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_NONCANONICAL_REJECTED_PAIR);
        }
        for (value = 2u; value <= UINT16_MAX; value++) {
            size_t error_index;

            for (error_index = 0u;
                    error_index < sizeof(representative_errors) /
                        sizeof(representative_errors[0]); error_index++) {
                CHECK(expose_qmi_ims_wds_second_start_classify_rejection(
                    (uint16_t)value, representative_errors[error_index],
                    &rejection_class) == 0);
                CHECK(rejection_class ==
                    EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_NONCANONICAL_REJECTED_PAIR);
            }
        }
    }

#define CHECK_SECOND_START_RESPONSE(expected_result, expected_class) do { \
    rejection_class = \
        EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_CANONICAL_OTHER_ERROR; \
    CHECK(expose_qmi_ims_wds_second_start_response(packet, packet_length, \
        EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION, &rejection_class) == \
        (expected_result)); \
    CHECK(rejection_class == (expected_class)); \
} while (0)
#define CHECK_SECOND_START_RESPONSE_UNCLASSIFIED(expected_result) \
    CHECK_SECOND_START_RESPONSE((expected_result), \
        EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_NOT_APPLICABLE)

    CHECK(begin_qmi_success_response(packet, sizeof(packet), &packet_length,
        EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION,
        EXPOSE_QMI_WDS_START_NETWORK) == 0);
    put_le32(handle, 0x12345678u);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        handle, sizeof(handle)) == 0);
    CHECK_SECOND_START_RESPONSE_UNCLASSIFIED(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_ACCEPTED);
    CHECK(expose_qmi_ims_wds_second_start_response(NULL, 0u,
        EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION, &rejection_class) ==
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_WIRE);
    CHECK(rejection_class ==
        EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_NOT_APPLICABLE);
    CHECK(expose_qmi_ims_wds_second_start_response(packet, packet_length,
        EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION, NULL) ==
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_WIRE);
    packet[1] = 9u;
    CHECK_SECOND_START_RESPONSE_UNCLASSIFIED(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_WIRE);
    packet[1] = 8u;
    packet[0] = 4u;
    CHECK_SECOND_START_RESPONSE_UNCLASSIFIED(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_WIRE);
    packet[0] = 2u;
    put_le16(packet + 3u, EXPOSE_QMI_WDS_GET_PACKET_SERVICE_STATUS);
    CHECK_SECOND_START_RESPONSE_UNCLASSIFIED(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_WIRE);
    put_le16(packet + 3u, EXPOSE_QMI_WDS_START_NETWORK);
    packet[5]++;
    CHECK_SECOND_START_RESPONSE_UNCLASSIFIED(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_WIRE);
    packet[5]--;
    packet[8] = 0xffu;
    CHECK_SECOND_START_RESPONSE_UNCLASSIFIED(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_WIRE);
    packet[8] = 0x04u;
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x02u,
        success_status, sizeof(success_status)) == 0);
    CHECK_SECOND_START_RESPONSE_UNCLASSIFIED(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_WIRE);

    CHECK(begin_qmi_success_response(packet, sizeof(packet), &packet_length,
        EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION,
        EXPOSE_QMI_WDS_START_NETWORK) == 0);
    put_le32(handle, 0x12345678u);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        handle, sizeof(handle)) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        handle, sizeof(handle)) == 0);
    CHECK_SECOND_START_RESPONSE_UNCLASSIFIED(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_HANDLE);
    CHECK(begin_qmi_success_response(packet, sizeof(packet), &packet_length,
        EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION,
        EXPOSE_QMI_WDS_START_NETWORK) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        handle, 3u) == 0);
    CHECK_SECOND_START_RESPONSE_UNCLASSIFIED(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_HANDLE);
    CHECK(begin_qmi_success_response(packet, sizeof(packet), &packet_length,
        EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION,
        EXPOSE_QMI_WDS_START_NETWORK) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x7fu,
        &unknown, sizeof(unknown)) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        handle, sizeof(handle)) == 0);
    CHECK_SECOND_START_RESPONSE_UNCLASSIFIED(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_WIRE);
    CHECK(begin_qmi_success_response(packet, sizeof(packet), &packet_length,
        EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION,
        EXPOSE_QMI_WDS_START_NETWORK) == 0);
    memset(handle, 0, sizeof(handle));
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        handle, sizeof(handle)) == 0);
    CHECK_SECOND_START_RESPONSE_UNCLASSIFIED(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_HANDLE);
    CHECK(begin_qmi_success_response(packet, sizeof(packet), &packet_length,
        EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION,
        EXPOSE_QMI_WDS_START_NETWORK) == 0);
    CHECK_SECOND_START_RESPONSE_UNCLASSIFIED(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_HANDLE);
    memset(packet, 0, sizeof(packet));
    packet[0] = 0x02u;
    put_le16(packet + 1u, EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION);
    put_le16(packet + 3u, EXPOSE_QMI_WDS_START_NETWORK);
    packet_length = EXPOSE_QMI_WIRE_HEADER_SIZE;
    put_le32(handle, 0x12345678u);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        handle, sizeof(handle)) == 0);
    CHECK_SECOND_START_RESPONSE_UNCLASSIFIED(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_WIRE);

#define CHECK_REJECTED_PAIR(result_value, error_value, expected_class) do { \
    CHECK(begin_qmi_result_response(packet, sizeof(packet), &packet_length, \
        EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION, \
        EXPOSE_QMI_WDS_START_NETWORK, (result_value), (error_value)) == 0); \
    CHECK_SECOND_START_RESPONSE( \
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_REJECTED, \
        (expected_class)); \
} while (0)
    CHECK_REJECTED_PAIR(1u, 26u,
        EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_CANONICAL_NO_EFFECT);
    put_le32(handle, 0x12345678u);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        handle, sizeof(handle)) == 0);
    CHECK_SECOND_START_RESPONSE(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_REJECTED,
        EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_CANONICAL_NO_EFFECT);
    memset(handle, 0, sizeof(handle));
    CHECK(begin_qmi_result_response(packet, sizeof(packet), &packet_length,
        EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION,
        EXPOSE_QMI_WDS_START_NETWORK, 1u, 26u) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        handle, sizeof(handle)) == 0);
    CHECK_SECOND_START_RESPONSE(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_REJECTED,
        EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_CANONICAL_NO_EFFECT);
    CHECK_REJECTED_PAIR(1u, 1u,
        EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_CANONICAL_OTHER_ERROR);
    CHECK_REJECTED_PAIR(1u, UINT16_MAX,
        EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_CANONICAL_OTHER_ERROR);
    CHECK_REJECTED_PAIR(1u, 0u,
        EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_NONCANONICAL_REJECTED_PAIR);
    CHECK_REJECTED_PAIR(0u, 26u,
        EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_NONCANONICAL_REJECTED_PAIR);
    CHECK_REJECTED_PAIR(2u, 0u,
        EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_NONCANONICAL_REJECTED_PAIR);

    CHECK(begin_qmi_result_response(packet, sizeof(packet), &packet_length,
        EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION,
        EXPOSE_QMI_WDS_START_NETWORK, 1u, 26u) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x02u,
        success_status, sizeof(success_status)) == 0);
    CHECK_SECOND_START_RESPONSE_UNCLASSIFIED(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_WIRE);
    CHECK(begin_qmi_result_response(packet, sizeof(packet), &packet_length,
        EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION,
        EXPOSE_QMI_WDS_START_NETWORK, 1u, 26u) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x7fu,
        &unknown, sizeof(unknown)) == 0);
    CHECK_SECOND_START_RESPONSE_UNCLASSIFIED(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_WIRE);
    CHECK(begin_qmi_result_response(packet, sizeof(packet), &packet_length,
        EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION,
        EXPOSE_QMI_WDS_START_NETWORK, 1u, 26u) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        handle, 3u) == 0);
    CHECK_SECOND_START_RESPONSE_UNCLASSIFIED(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_HANDLE);
    CHECK(begin_qmi_result_response(packet, sizeof(packet), &packet_length,
        EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION,
        EXPOSE_QMI_WDS_START_NETWORK, 1u, 26u) == 0);
    put_le32(handle, 0x12345678u);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        handle, sizeof(handle)) == 0);
    CHECK(append_tlv(packet, sizeof(packet), &packet_length, 0x01u,
        handle, sizeof(handle)) == 0);
    CHECK_SECOND_START_RESPONSE_UNCLASSIFIED(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_HANDLE);
    CHECK(begin_qmi_result_response(packet, sizeof(packet), &packet_length,
        EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION,
        EXPOSE_QMI_WDS_START_NETWORK, 1u, 26u) == 0);
    rejection_class =
        EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_CANONICAL_OTHER_ERROR;
    CHECK(expose_qmi_ims_wds_second_start_response(packet, packet_length,
        EXPOSE_QMI_IMS_WDS_SECOND_START_TRANSACTION + 1u,
        &rejection_class) == EXPOSE_QMI_IMS_WDS_SECOND_START_RESPONSE_WIRE);
    CHECK(rejection_class ==
        EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_NOT_APPLICABLE);
#undef CHECK_REJECTED_PAIR
#undef CHECK_SECOND_START_RESPONSE_UNCLASSIFIED
#undef CHECK_SECOND_START_RESPONSE

    CHECK(expose_qmi_ims_wds_second_start_progress_is_exact(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESERVE, &reserve_terminal));
    CHECK(expose_qmi_ims_wds_second_start_progress_is_exact(
        EXPOSE_QMI_IMS_WDS_SECOND_START_SEND_ONCE, &send_terminal));
    CHECK(!expose_qmi_ims_wds_second_start_progress_is_exact(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESERVE, &send_terminal));
    CHECK(!expose_qmi_ims_wds_second_start_progress_is_exact(
        EXPOSE_QMI_IMS_WDS_SECOND_START_SEND_ONCE, &reserve_terminal));
    {
        unsigned int response_seen = 1u;

        CHECK(expose_qmi_ims_wds_second_start_finalize_response_credit(
            999u, 1000u, &response_seen, &provisional_credit) == 1);
        CHECK(response_seen == 1u &&
            provisional_credit.response_successes == 1u &&
            provisional_credit.accepted == 1u);
        CHECK(expose_qmi_ims_wds_second_start_finalize_response_credit(
            1000u, 1000u, &response_seen, &provisional_credit) == 1);
        CHECK(expose_qmi_ims_wds_second_start_finalize_response_credit(
            1001u, 1000u, &response_seen, &provisional_credit) == 0);
        CHECK(response_seen == 0u &&
            provisional_credit.response_successes == 0u &&
            provisional_credit.accepted == 0u);
        CHECK(expose_qmi_ims_wds_second_start_finalize_response_credit(
            1000u, 1000u, &response_seen, &provisional_credit) == -1);
    }
    CHECK(expose_qmi_ims_wds_second_start_nas_progress_is_exact(8u,
        &nas_progress));
    nas_progress.ims_wds_next_transaction = 9u;
    CHECK(expose_qmi_ims_wds_second_start_nas_progress_is_exact(9u,
        &nas_progress));
    CHECK(!expose_qmi_ims_wds_second_start_nas_progress_is_exact(8u,
        &nas_progress));
    nas_progress.ims_wds_next_transaction = 8u;
    nas_progress.nas_drain_checkpoints = 13u;
    CHECK(!expose_qmi_ims_wds_second_start_nas_progress_is_exact(8u,
        &nas_progress));
    CHECK(expose_qmi_nas_auto_register_expected_progress(
        EXPOSE_QMI_NAS_AUTO_REGISTER_RESERVE_TAIL_24, 6u, 0u,
        &post_action_progress) == 0);
    CHECK(post_action_progress.ims_wds_next_transaction == 9u);
    CHECK(expose_qmi_nas_auto_register_progress_is_exact(
        EXPOSE_QMI_NAS_AUTO_REGISTER_RESERVE_TAIL_24, 0u,
        &post_action_progress));
    CHECK(expose_qmi_nas_auto_register_expected_progress(
        EXPOSE_QMI_NAS_AUTO_REGISTER_RESERVE_TAIL_24, 7u, 0u,
        &post_action_progress) == 0);
    CHECK(post_action_progress.ims_wds_next_transaction == 9u);

    /* Both defensive transaction guards validate pre-close progress, whereas
     * their generic reporter then maps owner_closed to one.  Pin that exact
     * existential image: a sole owner_closed mismatch normalizes to the
     * nominal printed row; every other one-coordinate mismatch remains
     * visible after the close projection. */
    {
        struct expose_qmi_nas_auto_register_progress slot5 = {
            5u, 5u, 21u, 5u, 12u, 0u, 0u, 0u, 1u, 1u,
            27u, 8u, 3u,
        };
        struct expose_qmi_nas_auto_register_progress printed = slot5;
        struct expose_qmi_nas_auto_register_progress changed;

        CHECK(expose_qmi_ims_wds_second_start_nas_progress_is_exact(8u,
            &slot5));
        printed.owner_closed = 1u;
        changed = slot5;
        changed.owner_closed = 1u;
        CHECK(!expose_qmi_ims_wds_second_start_nas_progress_is_exact(8u,
            &changed));
        changed.owner_closed = 1u;
        CHECK(memcmp(&changed, &printed, sizeof(changed)) == 0);
#define CHECK_SLOT5_VISIBLE(member) do { \
    changed = slot5; \
    changed.member++; \
    CHECK(!expose_qmi_ims_wds_second_start_nas_progress_is_exact(8u, \
        &changed)); \
    changed.owner_closed = 1u; \
    CHECK(memcmp(&changed, &printed, sizeof(changed)) != 0); \
} while (0)
        CHECK_SLOT5_VISIBLE(nas_requests_sent);
        CHECK_SLOT5_VISIBLE(nas_responses);
        CHECK_SLOT5_VISIBLE(nas_transactions_reserved);
        CHECK_SLOT5_VISIBLE(nas_slots_completed);
        CHECK_SLOT5_VISIBLE(nas_drain_checkpoints);
        changed = slot5;
        changed.nas_indications_consumed =
            EXPOSE_QMI_NAS_AUTO_REGISTER_RECEIVE_CAP + 1u;
        CHECK(!expose_qmi_ims_wds_second_start_nas_progress_is_exact(8u,
            &changed));
        changed.owner_closed = 1u;
        CHECK(memcmp(&changed, &printed, sizeof(changed)) != 0);
        CHECK_SLOT5_VISIBLE(nas_legacy_registration_one);
        CHECK_SLOT5_VISIBLE(ims_wds_drains);
        CHECK_SLOT5_VISIBLE(imsa_drain_checkpoints);
        CHECK_SLOT5_VISIBLE(nas_next_transaction);
        CHECK_SLOT5_VISIBLE(ims_wds_next_transaction);
        CHECK_SLOT5_VISIBLE(imsa_next_transaction);
#undef CHECK_SLOT5_VISIBLE
    }
    {
        struct expose_qmi_nas_auto_register_progress slot7 = {
            5u, 5u, 25u, 7u, 15u, 0u, 0u, 0u, 1u, 1u,
            31u, 9u, 3u,
        };
        struct expose_qmi_nas_auto_register_progress printed = slot7;
        struct expose_qmi_nas_auto_register_progress changed;

        CHECK(expose_qmi_nas_owner_lifetime_nas_progress_is_exact(
            EXPOSE_QMI_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF,
            0u, 0u, &slot7));
        printed.owner_closed = 1u;
        changed = slot7;
        changed.owner_closed = 1u;
        CHECK(!expose_qmi_nas_owner_lifetime_nas_progress_is_exact(
            EXPOSE_QMI_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF,
            0u, 0u, &changed));
        changed.owner_closed = 1u;
        CHECK(memcmp(&changed, &printed, sizeof(changed)) == 0);
#define CHECK_SLOT7_VISIBLE(member) do { \
    changed = slot7; \
    changed.member++; \
    CHECK(!expose_qmi_nas_owner_lifetime_nas_progress_is_exact( \
        EXPOSE_QMI_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF, 0u, 0u, &changed)); \
    changed.owner_closed = 1u; \
    CHECK(memcmp(&changed, &printed, sizeof(changed)) != 0); \
} while (0)
        CHECK_SLOT7_VISIBLE(nas_requests_sent);
        CHECK_SLOT7_VISIBLE(nas_responses);
        CHECK_SLOT7_VISIBLE(nas_transactions_reserved);
        CHECK_SLOT7_VISIBLE(nas_slots_completed);
        CHECK_SLOT7_VISIBLE(nas_drain_checkpoints);
        changed = slot7;
        changed.nas_indications_consumed =
            EXPOSE_QMI_NAS_AUTO_REGISTER_RECEIVE_CAP + 1u;
        CHECK(!expose_qmi_nas_owner_lifetime_nas_progress_is_exact(
            EXPOSE_QMI_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF,
            0u, 0u, &changed));
        changed.owner_closed = 1u;
        CHECK(memcmp(&changed, &printed, sizeof(changed)) != 0);
        CHECK_SLOT7_VISIBLE(nas_legacy_registration_one);
        CHECK_SLOT7_VISIBLE(ims_wds_drains);
        CHECK_SLOT7_VISIBLE(imsa_drain_checkpoints);
        CHECK_SLOT7_VISIBLE(nas_next_transaction);
        CHECK_SLOT7_VISIBLE(ims_wds_next_transaction);
        CHECK_SLOT7_VISIBLE(imsa_next_transaction);
#undef CHECK_SLOT7_VISIBLE
    }

    for (index = 0u; index < sizeof(ims_wds_second_start_invalid_fixtures) /
            sizeof(ims_wds_second_start_invalid_fixtures[0]); index++) {
        const struct ims_wds_second_start_invalid_fixture *fixture =
            &ims_wds_second_start_invalid_fixtures[index];
        struct expose_qmi_ims_wds_second_start_progress changed;
        unsigned int *fields;
        size_t field;

        CHECK(expose_qmi_ims_wds_second_start_invalid_tuple_is_exact(
            fixture->strategy, fixture->boundary, fixture->reason,
            fixture->failed_check, fixture->rejection_class, fixture->status,
            fixture->ims_wds_next_transaction, &fixture->progress));
        for (field = 0u; field < sizeof(changed) / sizeof(unsigned int);
                field++) {
            changed = fixture->progress;
            fields = (unsigned int *)&changed;
            fields[field] += 2u;
            CHECK(!expose_qmi_ims_wds_second_start_invalid_tuple_is_exact(
                fixture->strategy, fixture->boundary, fixture->reason,
                fixture->failed_check, fixture->rejection_class,
                fixture->status,
                fixture->ims_wds_next_transaction, &changed));
        }
    }
    for (index = 0u; index < sizeof(ims_wds_second_start_invalid_fixtures) /
            sizeof(ims_wds_second_start_invalid_fixtures[0]); index++) {
        const struct expose_qmi_ims_wds_second_start_progress *progress =
            &ims_wds_second_start_invalid_fixtures[index].progress;
        unsigned int strategy;
        unsigned int boundary;
        unsigned int reason;
        unsigned int check;
        unsigned int rejection;
        unsigned int status;
        uint16_t transaction;

        for (strategy = 0u; strategy < 2u; strategy++)
            for (boundary = 0u; boundary < 3u; boundary++)
                for (reason = 0u; reason < 9u; reason++)
                    for (check = 0u; check < 17u; check++)
                        for (rejection = 0u; rejection < 4u; rejection++)
                            for (status = 0u; status < 4u; status++)
                                for (transaction = 8u; transaction <= 9u;
                                        transaction++) {
                                int expected =
                                    ims_wds_second_start_fixture_expected(
                                        (enum expose_qmi_ims_wds_second_start_strategy)
                                            strategy,
                                        (enum expose_qmi_ims_wds_second_start_boundary)
                                            boundary,
                                        (enum expose_qmi_ims_wds_second_start_invalid_reason)
                                            reason,
                                        (enum expose_qmi_ims_wds_second_start_failed_check)
                                            check,
                                        (enum expose_qmi_ims_wds_second_start_rejection_class)
                                            rejection,
                                        status, transaction, progress);
                                int actual =
                                    expose_qmi_ims_wds_second_start_invalid_tuple_is_exact(
                                        (enum expose_qmi_ims_wds_second_start_strategy)
                                            strategy,
                                        (enum expose_qmi_ims_wds_second_start_boundary)
                                            boundary,
                                        (enum expose_qmi_ims_wds_second_start_invalid_reason)
                                            reason,
                                        (enum expose_qmi_ims_wds_second_start_failed_check)
                                            check,
                                        (enum expose_qmi_ims_wds_second_start_rejection_class)
                                            rejection,
                                        status, transaction, progress);

                                CHECK(actual == expected);
                            }
    }
    CHECK(!expose_qmi_ims_wds_second_start_invalid_tuple_is_exact(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESERVE,
        EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_ENTRY,
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_CLOCK,
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_ACTION_ORIGIN,
        EXPOSE_QMI_IMS_WDS_SECOND_START_REJECTION_CLASS_NOT_APPLICABLE,
        EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID, 8u, NULL));
    CHECK(!expose_qmi_ims_wds_second_start_invalid_tuple_is_exact(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESERVE,
        EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_ENTRY,
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_CLOCK,
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_ACTION_ORIGIN,
        (enum expose_qmi_ims_wds_second_start_rejection_class)-1,
        EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID, 8u,
        &ims_wds_second_start_invalid_fixtures[0].progress));
    CHECK(!expose_qmi_ims_wds_second_start_invalid_tuple_is_exact(
        EXPOSE_QMI_IMS_WDS_SECOND_START_RESERVE,
        EXPOSE_QMI_IMS_WDS_SECOND_START_BOUNDARY_ACTION_ENTRY,
        EXPOSE_QMI_IMS_WDS_SECOND_START_INVALID_CLOCK,
        EXPOSE_QMI_IMS_WDS_SECOND_START_CHECK_ACTION_ORIGIN,
        (enum expose_qmi_ims_wds_second_start_rejection_class)4,
        EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID, 8u,
        &ims_wds_second_start_invalid_fixtures[0].progress));

    CHECK(expose_qmi_nas_auto_register_cellular_done_second_start_invalid(
        0, EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE, 0,
        EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID,
        EXPOSE_QMI_IMS_LINK_LIVENESS_COMPLETE,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_NOT_ATTEMPTED,
        EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID,
        EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NOT_ATTEMPTED,
        EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED,
        0u, 0u, &projection));
    CHECK(projection.failed_gate ==
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_IMS_WDS_SECOND_START);
    CHECK(projection.action_state ==
        EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_IMS_WDS_SECOND_START);
    CHECK(projection.action_slots_completed == 5u);
    CHECK(projection.ims_link_liveness_status ==
        EXPOSE_QMI_IMS_LINK_LIVENESS_COMPLETE);
    CHECK(projection.nas_owner_lifetime_status ==
        EXPOSE_QMI_NAS_OWNER_LIFETIME_NOT_ATTEMPTED);
    CHECK(projection.ims_wds_second_start_status ==
        EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID);
    CHECK(!expose_qmi_nas_auto_register_cellular_done_second_start_invalid(
        0, EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE, 0,
        EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID,
        EXPOSE_QMI_IMS_LINK_LIVENESS_COMPLETE,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_COMPLETE,
        EXPOSE_QMI_IMS_WDS_SECOND_START_INFRASTRUCTURE_INVALID,
        EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NOT_ATTEMPTED,
        EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED,
        0u, 0u, &projection));
    return 0;
}
#endif

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE
struct nas_owner_lifetime_invalid_fixture {
    enum expose_qmi_nas_owner_lifetime_strategy strategy;
    enum expose_qmi_nas_owner_lifetime_boundary boundary;
    enum expose_qmi_nas_owner_lifetime_invalid_reason reason;
    enum expose_qmi_nas_owner_lifetime_failed_check failed_check;
    unsigned int status;
    struct expose_qmi_nas_owner_lifetime_progress progress;
};

#define OWNER_FIXTURE(strategy_value, boundary_value, reason_value, \
        check_value, status_value, deadline, drain, closed, retained, \
        released, closes) \
    { (strategy_value), (boundary_value), (reason_value), (check_value), \
      (status_value), { (deadline), (drain), (closed), (retained), \
        (released), (closes) } }

static const struct nas_owner_lifetime_invalid_fixture
nas_owner_lifetime_invalid_fixtures[] = {
#define COMMON_CUTOFF_ROWS(strategy_value) \
    OWNER_FIXTURE(strategy_value, \
        EXPOSE_QMI_NAS_OWNER_LIFETIME_BOUNDARY_CUTOFF_ACTION, \
        EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_INTERNAL_CONTRACT, \
        EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_TERMINAL_PROGRESS, 1u, \
        0u, 0u, 0u, 0u, 0u, 0u), \
    OWNER_FIXTURE(strategy_value, \
        EXPOSE_QMI_NAS_OWNER_LIFETIME_BOUNDARY_CUTOFF_ACTION, \
        EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_CLOCK, \
        EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_ACTION_ORIGIN, 1u, \
        0u, 0u, 0u, 0u, 0u, 0u), \
    OWNER_FIXTURE(strategy_value, \
        EXPOSE_QMI_NAS_OWNER_LIFETIME_BOUNDARY_CUTOFF_ACTION, \
        EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_DEADLINE, \
        EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_ACTION_DEADLINE, 1u, \
        0u, 0u, 0u, 0u, 0u, 0u), \
    OWNER_FIXTURE(strategy_value, \
        EXPOSE_QMI_NAS_OWNER_LIFETIME_BOUNDARY_CUTOFF_ACTION, \
        EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_WDS_DRAIN, \
        EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_ENTRY_WDS_DRAIN, 1u, \
        0u, 0u, 0u, 0u, 0u, 0u), \
    OWNER_FIXTURE(strategy_value, \
        EXPOSE_QMI_NAS_OWNER_LIFETIME_BOUNDARY_CUTOFF_ACTION, \
        EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_WDS_CONTINUITY, \
        EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_ENTRY_WDS_CONTINUITY, 2u, \
        0u, 1u, 0u, 0u, 0u, 0u), \
    OWNER_FIXTURE(strategy_value, \
        EXPOSE_QMI_NAS_OWNER_LIFETIME_BOUNDARY_CUTOFF_ACTION, \
        EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_DEADLINE, \
        EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_ACTION_DEADLINE, 1u, \
        0u, 1u, 0u, 0u, 0u, 0u)
    COMMON_CUTOFF_ROWS(EXPOSE_QMI_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF),
    COMMON_CUTOFF_ROWS(
        EXPOSE_QMI_NAS_OWNER_LIFETIME_RETAIN_THROUGH_CONTINUITY),
    OWNER_FIXTURE(EXPOSE_QMI_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_BOUNDARY_CUTOFF_ACTION,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_OWNER_CLOSE,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_OWNER_ACTION, 1u,
        0u, 1u, 0u, 0u, 0u, 1u),
    OWNER_FIXTURE(EXPOSE_QMI_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_BOUNDARY_CUTOFF_ACTION,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_DEADLINE,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_ACTION_DEADLINE, 1u,
        0u, 1u, 1u, 0u, 0u, 1u),
    OWNER_FIXTURE(EXPOSE_QMI_NAS_OWNER_LIFETIME_RETAIN_THROUGH_CONTINUITY,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_BOUNDARY_CUTOFF_ACTION,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_INTERNAL_CONTRACT,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_OWNER_ACTION, 1u,
        0u, 1u, 0u, 0u, 0u, 0u),
    OWNER_FIXTURE(EXPOSE_QMI_NAS_OWNER_LIFETIME_RETAIN_THROUGH_CONTINUITY,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_BOUNDARY_CUTOFF_ACTION,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_DEADLINE,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_ACTION_DEADLINE, 1u,
        0u, 1u, 0u, 1u, 0u, 0u),
    OWNER_FIXTURE(EXPOSE_QMI_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_BOUNDARY_CONTINUITY_RELEASE,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_INTERNAL_CONTRACT,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_CONTINUITY_RELEASE, 1u,
        1u, 1u, 1u, 0u, 0u, 1u),
    OWNER_FIXTURE(EXPOSE_QMI_NAS_OWNER_LIFETIME_RETAIN_THROUGH_CONTINUITY,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_BOUNDARY_CONTINUITY_RELEASE,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_INTERNAL_CONTRACT,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_CONTINUITY_RELEASE, 1u,
        1u, 1u, 0u, 1u, 0u, 0u),
    OWNER_FIXTURE(EXPOSE_QMI_NAS_OWNER_LIFETIME_RETAIN_THROUGH_CONTINUITY,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_BOUNDARY_CONTINUITY_RELEASE,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_OWNER_CLOSE,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_CONTINUITY_RELEASE, 1u,
        1u, 1u, 0u, 1u, 0u, 1u),
#undef COMMON_CUTOFF_ROWS
};
#undef OWNER_FIXTURE

static int nas_owner_lifetime_fixture_expected(
        enum expose_qmi_nas_owner_lifetime_strategy strategy,
        enum expose_qmi_nas_owner_lifetime_boundary boundary,
        enum expose_qmi_nas_owner_lifetime_invalid_reason reason,
        enum expose_qmi_nas_owner_lifetime_failed_check failed_check,
        unsigned int status,
        const struct expose_qmi_nas_owner_lifetime_progress *progress) {
    size_t index;

    if (progress == NULL) return 0;
    for (index = 0u; index < sizeof(nas_owner_lifetime_invalid_fixtures) /
            sizeof(nas_owner_lifetime_invalid_fixtures[0]); index++) {
        const struct nas_owner_lifetime_invalid_fixture *fixture =
            &nas_owner_lifetime_invalid_fixtures[index];

        if (fixture->strategy == strategy && fixture->boundary == boundary &&
                fixture->reason == reason &&
                fixture->failed_check == failed_check &&
                fixture->status == status &&
                memcmp(&fixture->progress, progress,
                    sizeof(*progress)) == 0)
            return 1;
    }
    return 0;
}

static int test_nas_owner_lifetime_package(void) {
    static const char *const boundary_names[] = {
        "cutoff-action", "continuity-release",
    };
    static const char *const reason_names[] = {
        "internal-contract", "clock-invalid", "deadline-missed",
        "wds-drain-invalid", "wds-continuity-loss", "owner-close-failed",
    };
    static const char *const check_names[] = {
        "terminal-progress", "action-origin", "action-deadline",
        "entry-wds-drain", "entry-wds-continuity", "owner-action",
        "continuity-release",
    };
    struct expose_qmi_nas_auto_register_progress nas_progress = {
        .nas_requests_sent = 5u,
        .nas_responses = 5u,
        .nas_transactions_reserved = 25u,
        .nas_slots_completed = 7u,
        .nas_drain_checkpoints = 15u,
        .nas_indications_consumed = 0u,
        .nas_legacy_registration_one = 0u,
        .owner_closed = 0u,
        .ims_wds_drains = 1u,
        .imsa_drain_checkpoints = 1u,
        .nas_next_transaction = 31u,
        .ims_wds_next_transaction =
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE
            EXPOSE_QMI_IMS_WDS_SECOND_START_TERMINAL_TRANSACTION,
#else
            8u,
#endif
        .imsa_next_transaction = 3u,
    };
    const struct expose_qmi_nas_owner_lifetime_progress close_cutoff = {
        1u, 1u, 1u, 0u, 0u, 1u,
    };
    const struct expose_qmi_nas_owner_lifetime_progress retain_cutoff = {
        1u, 1u, 0u, 1u, 0u, 0u,
    };
    const struct expose_qmi_nas_owner_lifetime_progress retain_release = {
        1u, 1u, 0u, 1u, 1u, 1u,
    };
    size_t index;

    CHECK(EXPOSE_QMI_NAS_OWNER_LIFETIME_ACTION_AGE_MS == 63000u);
    CHECK(EXPOSE_QMI_NAS_OWNER_LIFETIME_ACTION_DEADLINE_MS == 100u);
    CHECK(EXPOSE_QMI_NAS_OWNER_LIFETIME_COMPLETE == 0);
    CHECK(EXPOSE_QMI_NAS_OWNER_LIFETIME_INFRASTRUCTURE_INVALID == 1);
    CHECK(EXPOSE_QMI_NAS_OWNER_LIFETIME_PRETREATMENT_SEMANTIC_LOSS == 2);
    CHECK(EXPOSE_QMI_NAS_OWNER_LIFETIME_NOT_ATTEMPTED == 3);
    CHECK(sizeof(nas_owner_lifetime_invalid_fixtures) /
        sizeof(nas_owner_lifetime_invalid_fixtures[0]) == 19u);
    CHECK(strcmp(expose_qmi_nas_owner_lifetime_strategy_name(
        EXPOSE_QMI_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF),
        "close-nas-owner-at-cutoff") == 0);
    CHECK(strcmp(expose_qmi_nas_owner_lifetime_strategy_name(
        EXPOSE_QMI_NAS_OWNER_LIFETIME_RETAIN_THROUGH_CONTINUITY),
        "retain-nas-owner-through-continuity") == 0);
    CHECK(expose_qmi_nas_owner_lifetime_strategy_name(
        (enum expose_qmi_nas_owner_lifetime_strategy)-1) == NULL);
    for (index = 0u; index < sizeof(boundary_names) /
            sizeof(boundary_names[0]); index++)
        CHECK(strcmp(expose_qmi_nas_owner_lifetime_boundary_name(
            (enum expose_qmi_nas_owner_lifetime_boundary)index),
            boundary_names[index]) == 0);
    for (index = 0u; index < sizeof(reason_names) /
            sizeof(reason_names[0]); index++)
        CHECK(strcmp(expose_qmi_nas_owner_lifetime_invalid_reason_name(
            (enum expose_qmi_nas_owner_lifetime_invalid_reason)index),
            reason_names[index]) == 0);
    for (index = 0u; index < sizeof(check_names) /
            sizeof(check_names[0]); index++)
        CHECK(strcmp(expose_qmi_nas_owner_lifetime_failed_check_name(
            (enum expose_qmi_nas_owner_lifetime_failed_check)index),
            check_names[index]) == 0);
    CHECK(expose_qmi_nas_owner_lifetime_nas_progress_is_exact(
        EXPOSE_QMI_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF, 0u, 0u,
        &nas_progress));
    nas_progress.owner_closed = 1u;
    CHECK(expose_qmi_nas_owner_lifetime_nas_progress_is_exact(
        EXPOSE_QMI_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF, 1u, 1u,
        &nas_progress));
    CHECK(!expose_qmi_nas_owner_lifetime_nas_progress_is_exact(
        EXPOSE_QMI_NAS_OWNER_LIFETIME_RETAIN_THROUGH_CONTINUITY, 1u, 0u,
        &nas_progress));
    nas_progress.owner_closed = 0u;
    CHECK(expose_qmi_nas_owner_lifetime_nas_progress_is_exact(
        EXPOSE_QMI_NAS_OWNER_LIFETIME_RETAIN_THROUGH_CONTINUITY, 1u, 0u,
        &nas_progress));
    CHECK(expose_qmi_nas_owner_lifetime_cutoff_is_exact(
        EXPOSE_QMI_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF, &close_cutoff));
    CHECK(expose_qmi_nas_owner_lifetime_release_is_exact(
        EXPOSE_QMI_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF, &close_cutoff));
    CHECK(expose_qmi_nas_owner_lifetime_cutoff_is_exact(
        EXPOSE_QMI_NAS_OWNER_LIFETIME_RETAIN_THROUGH_CONTINUITY,
        &retain_cutoff));
    CHECK(expose_qmi_nas_owner_lifetime_release_is_exact(
        EXPOSE_QMI_NAS_OWNER_LIFETIME_RETAIN_THROUGH_CONTINUITY,
        &retain_release));
    CHECK(!expose_qmi_nas_owner_lifetime_release_is_exact(
        EXPOSE_QMI_NAS_OWNER_LIFETIME_RETAIN_THROUGH_CONTINUITY,
        &retain_cutoff));

    for (index = 0u; index < sizeof(nas_owner_lifetime_invalid_fixtures) /
            sizeof(nas_owner_lifetime_invalid_fixtures[0]); index++) {
        const struct nas_owner_lifetime_invalid_fixture *fixture =
            &nas_owner_lifetime_invalid_fixtures[index];
        struct expose_qmi_nas_owner_lifetime_progress changed;
        unsigned int *fields;
        size_t field;

        CHECK(expose_qmi_nas_owner_lifetime_invalid_tuple_is_exact(
            fixture->strategy, fixture->boundary, fixture->reason,
            fixture->failed_check, fixture->status, &fixture->progress));
        for (field = 0u; field < sizeof(changed) / sizeof(unsigned int);
                field++) {
            changed = fixture->progress;
            fields = (unsigned int *)&changed;
            fields[field] += 2u;
            CHECK(!expose_qmi_nas_owner_lifetime_invalid_tuple_is_exact(
                fixture->strategy, fixture->boundary, fixture->reason,
                fixture->failed_check, fixture->status, &changed));
        }
    }
    for (index = 0u; index < sizeof(nas_owner_lifetime_invalid_fixtures) /
            sizeof(nas_owner_lifetime_invalid_fixtures[0]); index++) {
        const struct expose_qmi_nas_owner_lifetime_progress *progress =
            &nas_owner_lifetime_invalid_fixtures[index].progress;
        unsigned int strategy;
        unsigned int boundary;
        unsigned int reason;
        unsigned int check;
        unsigned int status;

        for (strategy = 0u; strategy < 2u; strategy++)
            for (boundary = 0u; boundary < 2u; boundary++)
                for (reason = 0u; reason < 6u; reason++)
                    for (check = 0u; check < 7u; check++)
                        for (status = 0u; status < 4u; status++) {
                            int expected =
                                nas_owner_lifetime_fixture_expected(
                                    (enum expose_qmi_nas_owner_lifetime_strategy)
                                        strategy,
                                    (enum expose_qmi_nas_owner_lifetime_boundary)
                                        boundary,
                                    (enum expose_qmi_nas_owner_lifetime_invalid_reason)
                                        reason,
                                    (enum expose_qmi_nas_owner_lifetime_failed_check)
                                        check,
                                    status, progress);
                            int actual =
                                expose_qmi_nas_owner_lifetime_invalid_tuple_is_exact(
                                    (enum expose_qmi_nas_owner_lifetime_strategy)
                                        strategy,
                                    (enum expose_qmi_nas_owner_lifetime_boundary)
                                        boundary,
                                    (enum expose_qmi_nas_owner_lifetime_invalid_reason)
                                        reason,
                                    (enum expose_qmi_nas_owner_lifetime_failed_check)
                                        check,
                                    status, progress);

                            CHECK(actual == expected);
                        }
    }
    CHECK(!expose_qmi_nas_owner_lifetime_invalid_tuple_is_exact(
        EXPOSE_QMI_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_BOUNDARY_CUTOFF_ACTION,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_INVALID_CLOCK,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_CHECK_ACTION_ORIGIN,
        EXPOSE_QMI_NAS_OWNER_LIFETIME_INFRASTRUCTURE_INVALID, NULL));
    return 0;
}
#endif

int main(void) {
    CHECK(test_profile_resolution_wire() == 0);
    CHECK(test_nas_terminal_observation() == 0);
    CHECK(test_start_network() == 0);
    CHECK(test_status() == 0);
    CHECK(test_status_indication() == 0);
    CHECK(test_disconnect_cause_projection() == 0);
    CHECK(test_connected_observation() == 0);
    CHECK(test_connected_age_and_cause_latch() == 0);
    CHECK(test_final_observation_prerequisite_contract() == 0);
    CHECK(test_imsa_pre_window_contract() == 0);
    CHECK(test_final_observation_contract() == 0);
    CHECK(test_passive_connect_classification() == 0);
    CHECK(test_statistics() == 0);
    CHECK(test_ipv4_settings() == 0);
    CHECK(test_nas_auto_register_cellular_done_projection() == 0);
    CHECK(test_nas_auto_register_package() == 0);
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE
    CHECK(test_ims_link_liveness_package() == 0);
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE
    CHECK(test_nas_owner_lifetime_package() == 0);
#endif
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE
    CHECK(test_ims_wds_second_start_package() == 0);
#endif
    puts("qmi_wds_wire_tests=PASS");
    return 0;
}
