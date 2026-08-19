#ifndef EXPOSE_QMI_WDS_WIRE_H
#define EXPOSE_QMI_WDS_WIRE_H

#include <errno.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "expose-qmi-voice-wire.h"

#define EXPOSE_QMI_WDS_START_NETWORK 0x0020u
#define EXPOSE_QMI_WDS_GET_PACKET_SERVICE_STATUS 0x0022u
#define EXPOSE_QMI_WDS_GET_PACKET_STATISTICS 0x0024u
#define EXPOSE_QMI_WDS_GET_CURRENT_SETTINGS 0x002du
#define EXPOSE_QMI_WDS_CONNECTION_STATUS_UNKNOWN 0x00u
#define EXPOSE_QMI_WDS_CONNECTION_STATUS_DISCONNECTED 0x01u
#define EXPOSE_QMI_WDS_CONNECTION_STATUS_CONNECTED 0x02u
#define EXPOSE_QMI_WDS_CONNECTION_STATUS_SUSPENDED 0x03u
#define EXPOSE_QMI_WDS_CONNECTION_STATUS_AUTHENTICATING 0x04u

struct expose_qmi_wds_statistics {
    uint32_t tx_packets;
    uint32_t rx_packets;
    uint64_t tx_bytes;
    uint64_t rx_bytes;
};

struct expose_qmi_wds_ipv4_settings {
    uint32_t address;
    uint32_t gateway;
    uint32_t netmask;
    uint32_t dns_primary;
    uint32_t dns_secondary;
    uint32_t mtu;
    int dns_secondary_present;
};

struct expose_qmi_wds_status_indication {
    uint8_t status;
    uint8_t reconfiguration_required;
    uint8_t family;
    uint8_t bearer_id;
    int family_present;
    int bearer_id_present;
};

struct expose_qmi_wds_continuity {
    uint8_t bearer_id;
    uint32_t indications_seen;
    int bearer_id_present;
    int failed;
};

enum expose_qmi_wds_connected_failure {
    EXPOSE_QMI_WDS_CONNECTED_FAILURE_NONE = 0,
    EXPOSE_QMI_WDS_CONNECTED_FAILURE_MALFORMED = 1,
    EXPOSE_QMI_WDS_CONNECTED_FAILURE_NOT_CONNECTED = 2,
    EXPOSE_QMI_WDS_CONNECTED_FAILURE_RECONFIGURATION = 3,
    EXPOSE_QMI_WDS_CONNECTED_FAILURE_WRONG_FAMILY = 4,
};

enum expose_qmi_wds_status_class {
    EXPOSE_QMI_WDS_STATUS_CLASS_NONE = 0,
    EXPOSE_QMI_WDS_STATUS_CLASS_UNKNOWN = 1,
    EXPOSE_QMI_WDS_STATUS_CLASS_DISCONNECTED = 2,
    EXPOSE_QMI_WDS_STATUS_CLASS_SUSPENDED = 3,
    EXPOSE_QMI_WDS_STATUS_CLASS_AUTHENTICATING = 4,
    EXPOSE_QMI_WDS_STATUS_CLASS_RESERVED = 5,
    EXPOSE_QMI_WDS_STATUS_CLASS_MIXED = 6,
};

enum expose_qmi_wds_passive_connect_result {
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_OK = 0,
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_OWNER_SETUP,
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_START_TRANSPORT,
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_START_RESULT,
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_TIMEOUT,
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_WIRE,
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_TRANSPORT,
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_MALFORMED,
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_NOT_CONNECTED,
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_RECONFIGURATION,
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_WRONG_FAMILY,
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_TRANSACTION_INVARIANT,
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_OBSERVER_INVARIANT,
};

enum expose_qmi_wds_passive_connect_boundary {
    EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_BEFORE_START = 0,
    EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_START_RESPONSE,
    EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_START_RESPONSE_OBSERVER,
    EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_POST_START_WAIT,
    EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_POST_OBSERVATION,
};

struct expose_qmi_wds_connected_observation {
    unsigned int seen;
    int failed;
    enum expose_qmi_wds_connected_failure failure;
    enum expose_qmi_wds_status_class transition_class;
    unsigned int transition_seen;
    unsigned int reconfiguration_seen;
    unsigned int wrong_family_seen;
    unsigned int recovered_after_transition;
    unsigned int current_connected;
    unsigned int malformed_seen;
};

static inline uint32_t expose_qmi_wds_le32(const uint8_t *value) {
    return (uint32_t)value[0] | ((uint32_t)value[1] << 8) |
        ((uint32_t)value[2] << 16) | ((uint32_t)value[3] << 24);
}

static inline uint64_t expose_qmi_wds_le64(const uint8_t *value) {
    uint64_t result = 0;
    unsigned int byte;

    for (byte = 0; byte < 8u; byte++)
        result |= (uint64_t)value[byte] << (byte * 8u);
    return result;
}

static inline int expose_qmi_wds_response_header_is(const uint8_t *packet,
        size_t packet_length, uint16_t message_id) {
    return expose_qmi_wire_validate(packet, packet_length) == 0 &&
        packet[0] == 0x02u &&
        expose_qmi_wire_le16(packet + 3u) == message_id;
}

static inline int expose_qmi_wds_response_is_success(const uint8_t *packet,
        size_t packet_length, uint16_t message_id) {
    size_t offset;
    unsigned int seen = 0;

    if (!expose_qmi_wds_response_header_is(packet, packet_length, message_id))
        return 0;
    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1u);

        offset += 3u;
        if (type == 0x02u) {
            if (seen != 0u || value_length != 4u) return 0;
            if (expose_qmi_wire_le16(packet + offset) != 0u ||
                    expose_qmi_wire_le16(packet + offset + 2u) != 0u)
                return 0;
            seen++;
        }
        offset += value_length;
    }
    return seen == 1u;
}

static inline int expose_qmi_wds_parse_start_network_response(
        const uint8_t *packet, size_t packet_length, uint32_t *handle) {
    size_t offset;
    unsigned int seen = 0;
    uint32_t parsed_handle = 0;

    if (handle == NULL || !expose_qmi_wds_response_is_success(packet,
            packet_length, EXPOSE_QMI_WDS_START_NETWORK))
        return -1;
    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1u);

        offset += 3u;
        if (type == 0x01u) {
            if (seen++ != 0u || value_length != 4u) return -1;
            parsed_handle = expose_qmi_wds_le32(packet + offset);
        }
        offset += value_length;
    }
    if (seen != 1u || parsed_handle == 0u) return -1;
    *handle = parsed_handle;
    return 0;
}

/*
 * Require the one-byte WDS connection-status TLV exactly once. Oversized,
 * duplicate, absent, or partially framed status evidence is non-credit.
 *
 * @ref LLP 0157#17b-phone-call — usable cellular data is independently
 * required before, during, and after the native call.
 */
static inline int expose_qmi_wds_parse_connection_status(
        const uint8_t *packet, size_t packet_length, uint8_t *status) {
    size_t offset;
    unsigned int seen = 0;

    if (status == NULL || !expose_qmi_wds_response_is_success(packet,
            packet_length, EXPOSE_QMI_WDS_GET_PACKET_SERVICE_STATUS))
        return -1;
    *status = 0xffu;
    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1u);

        offset += 3u;
        if (type == 0x01u) {
            if (seen != 0u || value_length != 1u) return -1;
            *status = packet[offset];
            seen++;
        }
        offset += value_length;
    }
    return seen == 1u ? 0 : -1;
}

static inline int expose_qmi_wds_parse_status_indication(
        const uint8_t *packet, size_t packet_length,
        struct expose_qmi_wds_status_indication *status) {
    struct expose_qmi_wds_status_indication parsed = { 0 };
    size_t offset;
    unsigned int status_seen = 0;
    unsigned int family_seen = 0;
    unsigned int bearer_seen = 0;

    if (status == NULL || !expose_qmi_wire_has_envelope(packet,
            packet_length, 0x04u,
            EXPOSE_QMI_WDS_GET_PACKET_SERVICE_STATUS))
        return -1;
    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1u);
        const uint8_t *value = packet + offset + 3u;

        offset += 3u;
        if (type == 0x01u) {
            if (status_seen++ != 0u || value_length != 2u) return -1;
            parsed.status = value[0];
            parsed.reconfiguration_required = value[1];
        } else if (type == 0x12u) {
            if (family_seen++ != 0u || value_length != 1u) return -1;
            parsed.family = value[0];
            parsed.family_present = 1;
        } else if (type == 0x14u) {
            if (bearer_seen++ != 0u || value_length != 1u) return -1;
            parsed.bearer_id = value[0];
            parsed.bearer_id_present = 1;
        }
        offset += value_length;
    }
    if (status_seen != 1u || family_seen > 1u || bearer_seen > 1u)
        return -1;
    *status = parsed;
    return 0;
}

/*
 * Admit one or more strict CONNECTED indications for a selected WDS family.
 * Family omission is allowed by the wire grammar, but an explicit family
 * must match. Every malformed, non-CONNECTED, reconfiguration, or wrong-
 * family indication poisons the observation permanently; repeated valid
 * CONNECTED indications are continuity rather than a second credit. The
 * retained state distinguishes unknown, disconnected, suspended,
 * authenticating, reserved, and mixed transitions without retaining bytes.
 *
 * The helper retains only bounded semantic state; bearer IDs and packet bytes
 * never cross this interface.
 *
 * @ref LLP 0157#17b-phone-call — the N-CLEAR IMS discriminator compares an
 * active status request with a fail-closed passive indication observation.
 */
static inline enum expose_qmi_wds_status_class
expose_qmi_wds_status_classify(uint8_t status) {
    switch (status) {
    case EXPOSE_QMI_WDS_CONNECTION_STATUS_UNKNOWN:
        return EXPOSE_QMI_WDS_STATUS_CLASS_UNKNOWN;
    case EXPOSE_QMI_WDS_CONNECTION_STATUS_DISCONNECTED:
        return EXPOSE_QMI_WDS_STATUS_CLASS_DISCONNECTED;
    case EXPOSE_QMI_WDS_CONNECTION_STATUS_SUSPENDED:
        return EXPOSE_QMI_WDS_STATUS_CLASS_SUSPENDED;
    case EXPOSE_QMI_WDS_CONNECTION_STATUS_AUTHENTICATING:
        return EXPOSE_QMI_WDS_STATUS_CLASS_AUTHENTICATING;
    default:
        return EXPOSE_QMI_WDS_STATUS_CLASS_RESERVED;
    }
}

static inline int expose_qmi_wds_connected_observe(
        struct expose_qmi_wds_connected_observation *state,
        const uint8_t *packet, size_t packet_length,
        uint8_t required_family) {
    struct expose_qmi_wds_status_indication status;
    enum expose_qmi_wds_status_class status_class;

    if (state == NULL) return -1;
    if (expose_qmi_wds_parse_status_indication(packet, packet_length,
            &status) != 0) {
        state->failed = 1;
        state->malformed_seen = 1u;
        if (state->failure == EXPOSE_QMI_WDS_CONNECTED_FAILURE_NONE)
            state->failure = EXPOSE_QMI_WDS_CONNECTED_FAILURE_MALFORMED;
        return 0;
    }
    if (status.status != EXPOSE_QMI_WDS_CONNECTION_STATUS_CONNECTED) {
        status_class = expose_qmi_wds_status_classify(status.status);
        if (state->transition_seen == 0u)
            state->transition_class = status_class;
        else if (state->transition_class != status_class)
            state->transition_class = EXPOSE_QMI_WDS_STATUS_CLASS_MIXED;
        state->transition_seen = 1u;
        state->current_connected = 0u;
        state->failed = 1;
        if (state->failure == EXPOSE_QMI_WDS_CONNECTED_FAILURE_NONE)
            state->failure = EXPOSE_QMI_WDS_CONNECTED_FAILURE_NOT_CONNECTED;
    } else {
        state->seen = 1u;
        state->current_connected = 1u;
        if (state->transition_seen != 0u)
            state->recovered_after_transition = 1u;
    }
    if (status.reconfiguration_required != 0u) {
        state->reconfiguration_seen = 1u;
        state->failed = 1;
        if (state->failure == EXPOSE_QMI_WDS_CONNECTED_FAILURE_NONE)
            state->failure = EXPOSE_QMI_WDS_CONNECTED_FAILURE_RECONFIGURATION;
    }
    if (status.family_present && status.family != required_family) {
        state->wrong_family_seen = 1u;
        state->failed = 1;
        if (state->failure == EXPOSE_QMI_WDS_CONNECTED_FAILURE_NONE)
            state->failure = EXPOSE_QMI_WDS_CONNECTED_FAILURE_WRONG_FAMILY;
    }
    return 0;
}

/*
 * Collapse only public observer state and local wait failures to a closed
 * passive-boundary category. The caller retains the boundary separately and
 * never emits errno, packet contents, endpoint identity, or bearer identity.
 *
 * @ref LLP 0157#17b-phone-call — a missing passive CONNECTED indication is
 * infrastructure evidence, not a fabricated later bearer transition.
 */
static inline enum expose_qmi_wds_passive_connect_result
expose_qmi_wds_passive_observation_result(
        const struct expose_qmi_wds_connected_observation *observation) {
    if (observation == NULL)
        return EXPOSE_QMI_WDS_PASSIVE_CONNECT_OBSERVER_INVARIANT;
    switch (observation->failure) {
    case EXPOSE_QMI_WDS_CONNECTED_FAILURE_MALFORMED:
        return EXPOSE_QMI_WDS_PASSIVE_CONNECT_MALFORMED;
    case EXPOSE_QMI_WDS_CONNECTED_FAILURE_NOT_CONNECTED:
        return EXPOSE_QMI_WDS_PASSIVE_CONNECT_NOT_CONNECTED;
    case EXPOSE_QMI_WDS_CONNECTED_FAILURE_RECONFIGURATION:
        return EXPOSE_QMI_WDS_PASSIVE_CONNECT_RECONFIGURATION;
    case EXPOSE_QMI_WDS_CONNECTED_FAILURE_WRONG_FAMILY:
        return EXPOSE_QMI_WDS_PASSIVE_CONNECT_WRONG_FAMILY;
    case EXPOSE_QMI_WDS_CONNECTED_FAILURE_NONE:
    default:
        return EXPOSE_QMI_WDS_PASSIVE_CONNECT_OBSERVER_INVARIANT;
    }
}

static inline enum expose_qmi_wds_passive_connect_result
expose_qmi_wds_passive_wait_result(int wait_error) {
    if (wait_error == ETIMEDOUT)
        return EXPOSE_QMI_WDS_PASSIVE_CONNECT_TIMEOUT;
    if (wait_error == EPROTO || wait_error == EMSGSIZE)
        return EXPOSE_QMI_WDS_PASSIVE_CONNECT_WIRE;
    return EXPOSE_QMI_WDS_PASSIVE_CONNECT_TRANSPORT;
}

static inline enum expose_qmi_wds_passive_connect_result
expose_qmi_wds_passive_state_result(
        const struct expose_qmi_wds_connected_observation *observation,
        uint16_t next_transaction) {
    if (observation == NULL)
        return EXPOSE_QMI_WDS_PASSIVE_CONNECT_OBSERVER_INVARIANT;
    if (observation->failed)
        return expose_qmi_wds_passive_observation_result(observation);
    if (observation->seen != 1u || observation->current_connected != 1u)
        return EXPOSE_QMI_WDS_PASSIVE_CONNECT_OBSERVER_INVARIANT;
    if (next_transaction != 7u)
        return EXPOSE_QMI_WDS_PASSIVE_CONNECT_TRANSACTION_INVARIANT;
    return EXPOSE_QMI_WDS_PASSIVE_CONNECT_OK;
}

static inline const char *expose_qmi_wds_passive_connect_result_name(
        enum expose_qmi_wds_passive_connect_result result) {
    switch (result) {
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_OK:
        return "ok";
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_OWNER_SETUP:
        return "owner-setup";
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_START_TRANSPORT:
        return "start-transport";
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_START_RESULT:
        return "start-result";
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_TIMEOUT:
        return "timeout";
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_WIRE:
        return "wire";
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_TRANSPORT:
        return "transport";
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_MALFORMED:
        return "malformed";
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_NOT_CONNECTED:
        return "not-connected";
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_RECONFIGURATION:
        return "reconfiguration";
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_WRONG_FAMILY:
        return "wrong-family";
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_TRANSACTION_INVARIANT:
        return "transaction-invariant";
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_OBSERVER_INVARIANT:
        return "observer-invariant";
    default:
        return NULL;
    }
}

static inline const char *expose_qmi_wds_passive_connect_boundary_name(
        enum expose_qmi_wds_passive_connect_boundary boundary) {
    switch (boundary) {
    case EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_BEFORE_START:
        return "before-start";
    case EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_START_RESPONSE:
        return "start-response";
    case EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_START_RESPONSE_OBSERVER:
        return "start-response-observer";
    case EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_POST_START_WAIT:
        return "post-start-wait";
    case EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_POST_OBSERVATION:
        return "post-observation";
    default:
        return NULL;
    }
}

static inline unsigned int expose_qmi_wds_passive_connect_wait_started(
        enum expose_qmi_wds_passive_connect_boundary boundary) {
    return boundary == EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_POST_START_WAIT ||
        boundary == EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_POST_OBSERVATION;
}

/*
 * Consume every retained-client packet-service indication without aborting
 * the request that happened to receive it.  A malformed or discontinuous
 * indication is sticky evidence failure: a later CONNECTED packet cannot
 * rehabilitate the same six-phase data epoch.
 *
 * The return value deliberately means "packet drained", not "proof valid".
 * Callers inspect state->failed only after the matching QMI response has been
 * consumed, so an indication cannot orphan that transaction in the socket.
 *
 * @ref LLP 0157#17b-phone-call — data continuity must survive every observed
 * packet-service transition before, during, and after both calls.
 */
static inline int expose_qmi_wds_continuity_observe(
        struct expose_qmi_wds_continuity *state, const uint8_t *packet,
        size_t packet_length) {
    struct expose_qmi_wds_status_indication status;

    if (state == NULL || state->failed) return 0;
    if (expose_qmi_wds_parse_status_indication(packet, packet_length,
            &status) != 0 ||
            status.status != EXPOSE_QMI_WDS_CONNECTION_STATUS_CONNECTED ||
            status.reconfiguration_required != 0u ||
            (status.family_present && status.family != 4u) ||
            (status.bearer_id_present && state->bearer_id_present &&
             status.bearer_id != state->bearer_id)) {
        state->failed = 1;
        return 0;
    }
    if (status.bearer_id_present && !state->bearer_id_present) {
        state->bearer_id = status.bearer_id;
        state->bearer_id_present = 1;
    }
    state->indications_seen++;
    return 0;
}

static inline int expose_qmi_wds_parse_statistics(const uint8_t *packet,
        size_t packet_length, struct expose_qmi_wds_statistics *statistics) {
    size_t offset;
    unsigned int tx_packets_seen = 0;
    unsigned int rx_packets_seen = 0;
    unsigned int tx_bytes_seen = 0;
    unsigned int rx_bytes_seen = 0;

    if (statistics == NULL || !expose_qmi_wds_response_is_success(packet,
            packet_length, EXPOSE_QMI_WDS_GET_PACKET_STATISTICS))
        return -1;
    memset(statistics, 0, sizeof(*statistics));
    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1u);
        const uint8_t *value;

        offset += 3u;
        value = packet + offset;
        if (type == 0x10u) {
            if (tx_packets_seen++ != 0u || value_length != 4u) return -1;
            statistics->tx_packets = expose_qmi_wds_le32(value);
        } else if (type == 0x11u) {
            if (rx_packets_seen++ != 0u || value_length != 4u) return -1;
            statistics->rx_packets = expose_qmi_wds_le32(value);
        } else if (type == 0x19u) {
            if (tx_bytes_seen++ != 0u || value_length != 8u) return -1;
            statistics->tx_bytes = expose_qmi_wds_le64(value);
        } else if (type == 0x1au) {
            if (rx_bytes_seen++ != 0u || value_length != 8u) return -1;
            statistics->rx_bytes = expose_qmi_wds_le64(value);
        }
        offset += value_length;
    }
    return tx_packets_seen == 1u && rx_packets_seen == 1u &&
        tx_bytes_seen == 1u && rx_bytes_seen == 1u ? 0 : -1;
}

static inline int expose_qmi_wds_statistics_increased(
        const struct expose_qmi_wds_statistics *before,
        const struct expose_qmi_wds_statistics *after) {
    return before != NULL && after != NULL &&
        after->tx_packets > before->tx_packets &&
        after->rx_packets > before->rx_packets &&
        after->tx_bytes > before->tx_bytes &&
        after->rx_bytes > before->rx_bytes;
}

static inline int expose_qmi_wds_build_current_settings_request(
        uint8_t *request, size_t request_capacity, size_t *request_length) {
    static const uint8_t exact_request[] = {
        0x10, 0x04, 0x00, 0x10, 0xa3, 0x00, 0x00,
    };

    if (request == NULL || request_length == NULL ||
            request_capacity < sizeof(exact_request))
        return -1;
    memcpy(request, exact_request, sizeof(exact_request));
    *request_length = sizeof(exact_request);
    return 0;
}

static inline int expose_qmi_wds_parse_ipv4_settings(const uint8_t *packet,
        size_t packet_length, struct expose_qmi_wds_ipv4_settings *settings) {
    size_t offset;
    unsigned int primary_dns_seen = 0;
    unsigned int secondary_dns_seen = 0;
    unsigned int address_seen = 0;
    unsigned int gateway_seen = 0;
    unsigned int netmask_seen = 0;
    unsigned int mtu_seen = 0;
    unsigned int family_seen = 0;

    if (settings == NULL || !expose_qmi_wds_response_is_success(packet,
            packet_length, EXPOSE_QMI_WDS_GET_CURRENT_SETTINGS))
        return -1;
    memset(settings, 0, sizeof(*settings));
    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1u);
        const uint8_t *value;

        offset += 3u;
        value = packet + offset;
        if (type == 0x15u) {
            if (primary_dns_seen++ != 0u || value_length != 4u) return -1;
            settings->dns_primary = expose_qmi_wds_le32(value);
        } else if (type == 0x16u) {
            if (secondary_dns_seen++ != 0u || value_length != 4u) return -1;
            settings->dns_secondary = expose_qmi_wds_le32(value);
            settings->dns_secondary_present = 1;
        } else if (type == 0x1eu) {
            if (address_seen++ != 0u || value_length != 4u) return -1;
            settings->address = expose_qmi_wds_le32(value);
        } else if (type == 0x20u) {
            if (gateway_seen++ != 0u || value_length != 4u) return -1;
            settings->gateway = expose_qmi_wds_le32(value);
        } else if (type == 0x21u) {
            if (netmask_seen++ != 0u || value_length != 4u) return -1;
            settings->netmask = expose_qmi_wds_le32(value);
        } else if (type == 0x29u) {
            if (mtu_seen++ != 0u || value_length != 4u) return -1;
            settings->mtu = expose_qmi_wds_le32(value);
        } else if (type == 0x2bu) {
            if (family_seen++ != 0u || value_length != 1u || value[0] != 4u)
                return -1;
        }
        offset += value_length;
    }
    return primary_dns_seen == 1u && secondary_dns_seen <= 1u &&
        address_seen == 1u && gateway_seen == 1u && netmask_seen == 1u &&
        mtu_seen == 1u && family_seen == 1u ? 0 : -1;
}

#endif
