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
        status.bearer_id == 7u);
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
        sizeof(connected_ipv6), 6u) == 0);
    CHECK(!observation.failed && observation.seen == 1u &&
        observation.current_connected == 1u);
    CHECK(expose_qmi_wds_connected_observe(&observation, connected_ipv6,
        sizeof(connected_ipv6), 6u) == 0);
    CHECK(!observation.failed && observation.seen == 1u);

    memcpy(packet, connected_ipv6, sizeof(packet));
    packet[10] = 0x01; /* A later DISCONNECTED poisons prior credit. */
    CHECK(expose_qmi_wds_connected_observe(&observation, packet,
        sizeof(packet), 6u) == 0);
    CHECK(observation.failed && observation.seen == 1u);
    CHECK(observation.failure ==
        EXPOSE_QMI_WDS_CONNECTED_FAILURE_NOT_CONNECTED);
    CHECK(observation.transition_seen == 1u &&
        observation.transition_class ==
            EXPOSE_QMI_WDS_STATUS_CLASS_DISCONNECTED &&
        observation.current_connected == 0u);
    CHECK(expose_qmi_wds_connected_observe(&observation, connected_ipv6,
        sizeof(connected_ipv6), 6u) == 0);
    CHECK(observation.failed && observation.recovered_after_transition == 1u &&
        observation.current_connected == 1u);

    memset(&observation, 0, sizeof(observation));
    CHECK(expose_qmi_wds_connected_observe(&observation, connected_ipv6,
        sizeof(connected_ipv6) - 1u, 6u) == 0);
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
                sizeof(packet), 6u) == 0);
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
        sizeof(packet), 6u) == 0);
    CHECK(observation.failed && observation.seen == 1u &&
        observation.reconfiguration_seen == 1u);
    CHECK(observation.failure ==
        EXPOSE_QMI_WDS_CONNECTED_FAILURE_RECONFIGURATION);

    memcpy(packet, connected_ipv6, sizeof(packet));
    memset(&observation, 0, sizeof(observation));
    packet[15] = 0x04; /* Explicit IPv4 on the retained IPv6 owner. */
    CHECK(expose_qmi_wds_connected_observe(&observation, packet,
        sizeof(packet), 6u) == 0);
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
        sizeof(packet), 6u) == 0);
    CHECK(observation.failed && observation.transition_seen == 1u &&
        observation.reconfiguration_seen == 1u &&
        observation.wrong_family_seen == 1u);
    packet[10] = EXPOSE_QMI_WDS_CONNECTION_STATUS_SUSPENDED;
    packet[11] = 0x00;
    packet[15] = 0x06;
    CHECK(expose_qmi_wds_connected_observe(&observation, packet,
        sizeof(packet), 6u) == 0);
    CHECK(observation.transition_class == EXPOSE_QMI_WDS_STATUS_CLASS_MIXED);

    memset(&observation, 0, sizeof(observation));
    CHECK(expose_qmi_wds_connected_observe(&observation,
        connected_unspecified_family, sizeof(connected_unspecified_family),
        6u) == 0);
    CHECK(!observation.failed && observation.seen == 1u);

    CHECK(expose_qmi_wds_connected_observe(NULL, connected_ipv6,
        sizeof(connected_ipv6), 6u) != 0);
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

int main(void) {
    CHECK(test_start_network() == 0);
    CHECK(test_status() == 0);
    CHECK(test_status_indication() == 0);
    CHECK(test_connected_observation() == 0);
    CHECK(test_passive_connect_classification() == 0);
    CHECK(test_statistics() == 0);
    CHECK(test_ipv4_settings() == 0);
    puts("qmi_wds_wire_tests=PASS");
    return 0;
}
