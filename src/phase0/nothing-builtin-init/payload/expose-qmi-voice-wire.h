#ifndef EXPOSE_QMI_VOICE_WIRE_H
#define EXPOSE_QMI_VOICE_WIRE_H

#include <stddef.h>
#include <stdint.h>

#define EXPOSE_QMI_WIRE_HEADER_SIZE 7u
#define EXPOSE_QMI_VOICE_CALL_RECORD_SIZE 7u

#define EXPOSE_QMI_VOICE_STATE_ORIGINATION 0x01u
#define EXPOSE_QMI_VOICE_STATE_INCOMING 0x02u
#define EXPOSE_QMI_VOICE_STATE_CONVERSATION 0x03u
#define EXPOSE_QMI_VOICE_STATE_CC_IN_PROGRESS 0x04u
#define EXPOSE_QMI_VOICE_STATE_ALERTING 0x05u
#define EXPOSE_QMI_VOICE_STATE_HOLD 0x06u
#define EXPOSE_QMI_VOICE_STATE_WAITING 0x07u
#define EXPOSE_QMI_VOICE_STATE_DISCONNECTING 0x08u
#define EXPOSE_QMI_VOICE_STATE_END 0x09u
#define EXPOSE_QMI_VOICE_STATE_SETUP 0x0au
#define EXPOSE_QMI_VOICE_CALL_TYPE_VOICE 0x00u
#define EXPOSE_QMI_VOICE_CALL_TYPE_VOICE_IP 0x02u
#define EXPOSE_QMI_VOICE_DIRECTION_MO 0x01u
#define EXPOSE_QMI_VOICE_DIRECTION_MT 0x02u
#define EXPOSE_QMI_VOICE_MODE_LTE 0x04u
#define EXPOSE_QMI_VOICE_PRESENTATION_ALLOWED 0x00u
#define EXPOSE_QMI_VOICE_END_REASON_NORMAL_RELEASE 25u
#define EXPOSE_QMI_VOICE_END_REASON_CLIENT_END 29u
#define EXPOSE_QMI_VOICE_END_REASON_NETWORK_END 104u
#define EXPOSE_QMI_VOICE_END_REASON_NORMAL_CALL_CLEARING 145u
#define EXPOSE_QMI_VOICE_END_REASON_NORMAL_UNSPECIFIED 156u

struct expose_qmi_voice_call_record {
    uint8_t call_id;
    uint8_t state;
    uint8_t call_type;
    uint8_t direction;
    uint8_t mode;
    uint8_t multipart;
    uint8_t als;
};

static inline uint16_t expose_qmi_wire_le16(const uint8_t *value) {
    return (uint16_t)value[0] | ((uint16_t)value[1] << 8);
}

/*
 * Validate the complete seven-byte QMI service header and every TLV before a
 * caller is allowed to interpret any field. Partial trailing TLV headers are
 * malformed rather than ignorable.
 *
 * @ref LLP 0157#17b-phone-call — call credit must fail closed on malformed or
 * ambiguously framed modem evidence.
 */
static inline int expose_qmi_wire_validate(const uint8_t *packet,
        size_t packet_length) {
    size_t offset;

    if (packet == NULL || packet_length < EXPOSE_QMI_WIRE_HEADER_SIZE)
        return -1;
    if ((size_t)expose_qmi_wire_le16(packet + 5) !=
            packet_length - EXPOSE_QMI_WIRE_HEADER_SIZE)
        return -1;

    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint16_t value_length;

        if (packet_length - offset < 3u) return -1;
        value_length = expose_qmi_wire_le16(packet + offset + 1);
        offset += 3u;
        if ((size_t)value_length > packet_length - offset) return -1;
        offset += value_length;
    }
    return offset == packet_length ? 0 : -1;
}

static inline int expose_qmi_wire_has_envelope(const uint8_t *packet,
        size_t packet_length, uint8_t expected_type,
        uint16_t expected_message) {
    return expose_qmi_wire_validate(packet, packet_length) == 0 &&
        packet[0] == expected_type &&
        expose_qmi_wire_le16(packet + 3) == expected_message;
}

/* A QMI response result is successful only when its one exact result TLV
 * contains both result=0 and error=0. Some modems have emitted malformed
 * mixed pairs; accepting result alone would turn those into false success. */
static inline int expose_qmi_wire_success_result(const uint8_t *packet,
        size_t packet_length) {
    size_t offset;
    unsigned int seen = 0;

    if (expose_qmi_wire_validate(packet, packet_length) != 0)
        return -1;
    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1);

        offset += 3u;
        if (type == 0x02u) {
            if (seen != 0u || value_length != 4u ||
                    expose_qmi_wire_le16(packet + offset) != 0u ||
                    expose_qmi_wire_le16(packet + offset + 2u) != 0u)
                return -1;
            seen++;
        }
        offset += value_length;
    }
    return seen == 1u ? 0 : -1;
}

static inline int expose_qmi_wire_optional_exact_u8_tlv(
        const uint8_t *packet, size_t packet_length, uint8_t wanted_type,
        int *present, uint8_t *value) {
    size_t offset;
    unsigned int seen = 0;

    if (present == NULL || value == NULL ||
            expose_qmi_wire_validate(packet, packet_length) != 0)
        return -1;
    *present = 0;
    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1);

        offset += 3u;
        if (type == wanted_type) {
            if (value_length != 1u || seen != 0u) return -1;
            *value = packet[offset];
            seen++;
        }
        offset += value_length;
    }
    *present = seen == 1u;
    return 0;
}

/* Return zero only when exactly one one-byte TLV of wanted_type is present. */
static inline int expose_qmi_wire_exact_u8_tlv(const uint8_t *packet,
        size_t packet_length, uint8_t wanted_type, uint8_t *value) {
    int present = 0;

    if (expose_qmi_wire_optional_exact_u8_tlv(packet, packet_length,
            wanted_type, &present, value) != 0)
        return -1;
    return present ? 0 : -1;
}

/* Return zero only when exactly one four-byte little-endian TLV is present. */
static inline int expose_qmi_wire_exact_u32_tlv(const uint8_t *packet,
        size_t packet_length, uint8_t wanted_type, uint32_t *value) {
    size_t offset;
    unsigned int seen = 0;
    uint32_t candidate = 0;

    if (value == NULL ||
            expose_qmi_wire_validate(packet, packet_length) != 0)
        return -1;
    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1);

        offset += 3u;
        if (type == wanted_type) {
            if (value_length != 4u || seen != 0u) return -1;
            candidate = (uint32_t)packet[offset] |
                ((uint32_t)packet[offset + 1u] << 8) |
                ((uint32_t)packet[offset + 2u] << 16) |
                ((uint32_t)packet[offset + 3u] << 24);
            seen++;
        }
        offset += value_length;
    }
    if (seen != 1u) return -1;
    *value = candidate;
    return 0;
}

/*
 * Parse a Voice call-list TLV (0x01 indication or 0x10 query response). The
 * entire count-delimited record array must be present. A target call ID may
 * occur at most once, even when unrelated calls precede it.
 */
static inline int expose_qmi_voice_call_list(const uint8_t *packet,
        size_t packet_length, uint8_t list_tlv_type, uint8_t target_call_id,
        int match_target, size_t *call_count, int *target_found,
        struct expose_qmi_voice_call_record *target) {
    size_t offset;
    unsigned int list_seen = 0;

    if (call_count == NULL || target_found == NULL ||
            (match_target && target == NULL) ||
            expose_qmi_wire_validate(packet, packet_length) != 0)
        return -1;
    *call_count = 0;
    *target_found = 0;
    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1);
        const uint8_t *value;
        size_t record_index;

        offset += 3u;
        value = packet + offset;
        if (type == list_tlv_type) {
            size_t expected_length;

            if (list_seen != 0u || value_length < 1u) return -1;
            list_seen++;
            expected_length = 1u +
                (size_t)value[0] * EXPOSE_QMI_VOICE_CALL_RECORD_SIZE;
            if ((size_t)value_length != expected_length) return -1;
            *call_count = value[0];
            for (record_index = 0; record_index < *call_count;
                    record_index++) {
                const uint8_t *record = value + 1u +
                    record_index * EXPOSE_QMI_VOICE_CALL_RECORD_SIZE;

                if (!match_target || record[0] != target_call_id) continue;
                if (*target_found) return -1;
                target->call_id = record[0];
                target->state = record[1];
                target->call_type = record[2];
                target->direction = record[3];
                target->mode = record[4];
                target->multipart = record[5];
                target->als = record[6];
                *target_found = 1;
            }
        }
        offset += value_length;
    }
#ifdef EXPOSE_RUNG17B_DISCOVERY_DIAL
    /* N-CLEAR omits the call-list TLV entirely when no call exists. The
     * discovery arm reads that as an empty table; the credited parser keeps
     * requiring an explicit (possibly empty) list. */
    return list_seen <= 1u ? 0 : -1;
#else
    return list_seen == 1u ? 0 : -1;
#endif
}

/* Return 0 for a decoded index, 1 when the list/index is absent, or -1 when
 * framing is malformed. This is used only to recover an unambiguous new call
 * for cleanup after a lost Dial response. */
static inline int expose_qmi_voice_call_at(const uint8_t *packet,
        size_t packet_length, uint8_t list_tlv_type, size_t wanted_index,
        size_t *call_count, struct expose_qmi_voice_call_record *call) {
    size_t offset;
    unsigned int list_seen = 0;

    if (call_count == NULL || call == NULL ||
            expose_qmi_wire_validate(packet, packet_length) != 0)
        return -1;
    *call_count = 0;
    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1);
        const uint8_t *value;

        offset += 3u;
        value = packet + offset;
        if (type == list_tlv_type) {
            const uint8_t *record;
            size_t expected_length;

            if (list_seen != 0u || value_length < 1u) return -1;
            list_seen++;
            expected_length = 1u +
                (size_t)value[0] * EXPOSE_QMI_VOICE_CALL_RECORD_SIZE;
            if ((size_t)value_length != expected_length) return -1;
            *call_count = value[0];
            if (wanted_index >= *call_count) {
                offset += value_length;
                continue;
            }
            record = value + 1u +
                wanted_index * EXPOSE_QMI_VOICE_CALL_RECORD_SIZE;
            call->call_id = record[0];
            call->state = record[1];
            call->call_type = record[2];
            call->direction = record[3];
            call->mode = record[4];
            call->multipart = record[5];
            call->als = record[6];
        }
        offset += value_length;
    }
    if (list_seen == 0u || wanted_index >= *call_count) return 1;
    return 0;
}

/* Parse the count-delimited Remote Party Number TLV. The parser consumes the
 * complete record set, rejects duplicate call IDs, and never treats a suffix
 * match or unavailable presentation as peer identity. Raw digits are copied
 * only to the caller-provided bounded buffer and need never be logged.
 *
 * @ref LLP 0157#17b-phone-call — an incoming call must be bound to the exact
 * attended peer, not merely to an arbitrary MT/LTE call ID.
 */
static inline int expose_qmi_voice_remote_party_lookup(
        const uint8_t *packet, size_t packet_length, uint8_t tlv_type,
        uint8_t target_call_id, size_t *record_count, int *target_found,
        uint8_t *presentation, uint8_t *number, size_t number_capacity,
        size_t *number_length) {
    uint8_t seen_call_ids[32] = { 0 };
    size_t outer_offset;
    unsigned int tlv_seen = 0;

    if (record_count == NULL || target_found == NULL ||
            presentation == NULL || number == NULL ||
            number_length == NULL || number_capacity == 0u ||
            expose_qmi_wire_validate(packet, packet_length) != 0)
        return -1;
    *record_count = 0;
    *target_found = 0;
    *presentation = UINT8_MAX;
    *number_length = 0;
    outer_offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (outer_offset < packet_length) {
        uint8_t type = packet[outer_offset];
        uint16_t value_length =
            expose_qmi_wire_le16(packet + outer_offset + 1u);
        const uint8_t *value = packet + outer_offset + 3u;

        outer_offset += 3u;
        if (type == tlv_type) {
            size_t value_offset;
            size_t record_index;

            if (tlv_seen != 0u || value_length < 1u) return -1;
            tlv_seen++;
            *record_count = value[0];
            value_offset = 1u;
            for (record_index = 0; record_index < *record_count;
                    record_index++) {
                uint8_t call_id;
                uint8_t record_presentation;
                uint8_t record_number_length;
                size_t index;

                if ((size_t)value_length - value_offset < 3u) return -1;
                call_id = value[value_offset++];
                record_presentation = value[value_offset++];
                record_number_length = value[value_offset++];
                if ((size_t)record_number_length >
                        (size_t)value_length - value_offset)
                    return -1;
                if ((seen_call_ids[call_id / 8u] &
                        (uint8_t)(1u << (call_id % 8u))) != 0u)
                    return -1;
                seen_call_ids[call_id / 8u] |=
                    (uint8_t)(1u << (call_id % 8u));
                for (index = 0; index < record_number_length; index++)
                    if (value[value_offset + index] == 0u) return -1;
                if (call_id == target_call_id) {
                    if (*target_found ||
                            (size_t)record_number_length >= number_capacity)
                        return -1;
                    *presentation = record_presentation;
                    *number_length = record_number_length;
                    for (index = 0; index < record_number_length; index++)
                        number[index] = value[value_offset + index];
                    number[record_number_length] = 0u;
                    *target_found = 1;
                }
                value_offset += record_number_length;
            }
            if (value_offset != value_length) return -1;
        }
        outer_offset += value_length;
    }
    return 0;
}

static inline int expose_qmi_voice_query_remote_party(
        const uint8_t *packet, size_t packet_length, uint8_t target_call_id,
        size_t *record_count, int *target_found, uint8_t *presentation,
        uint8_t *number, size_t number_capacity, size_t *number_length) {
    if (!expose_qmi_wire_has_envelope(packet, packet_length, 0x02u,
            0x002fu) ||
            expose_qmi_wire_success_result(packet, packet_length) != 0)
        return -1;
    return expose_qmi_voice_remote_party_lookup(packet, packet_length, 0x11u,
        target_call_id, record_count, target_found, presentation, number,
        number_capacity, number_length);
}

static inline int expose_qmi_voice_indication_remote_party(
        const uint8_t *packet, size_t packet_length, uint8_t target_call_id,
        size_t *record_count, int *target_found, uint8_t *presentation,
        uint8_t *number, size_t number_capacity, size_t *number_length) {
    if (!expose_qmi_wire_has_envelope(packet, packet_length, 0x04u,
            0x002eu))
        return -1;
    return expose_qmi_voice_remote_party_lookup(packet, packet_length, 0x10u,
        target_call_id, record_count, target_found, presentation, number,
        number_capacity, number_length);
}

static inline int expose_qmi_voice_remote_party_matches_e164(
        uint8_t presentation, const uint8_t *number, size_t number_length,
        const char *expected, size_t expected_length) {
    size_t index;

    if (number == NULL || expected == NULL ||
            presentation != EXPOSE_QMI_VOICE_PRESENTATION_ALLOWED ||
            number_length != expected_length || expected_length < 9u ||
            expected_length > 16u || expected[0] != '+')
        return 0;
    for (index = 1u; index < expected_length; index++)
        if (expected[index] < '0' || expected[index] > '9') return 0;
    for (index = 0; index < expected_length; index++)
        if (number[index] != (uint8_t)expected[index]) return 0;
    return 1;
}

/* Parse the complete count-delimited Call End Reason TLV. End reasons are
 * UINT16 values. None of the normal/network reason enums independently proves
 * that the peer issued End; that attribution belongs to the peer transcript. */
static inline int expose_qmi_voice_end_reason_lookup(
        const uint8_t *packet, size_t packet_length, uint8_t tlv_type,
        uint8_t target_call_id, size_t *record_count, int *target_found,
        uint16_t *reason) {
    uint8_t seen_call_ids[32] = { 0 };
    size_t outer_offset;
    unsigned int tlv_seen = 0;

    if (record_count == NULL || target_found == NULL || reason == NULL ||
            expose_qmi_wire_validate(packet, packet_length) != 0)
        return -1;
    *record_count = 0;
    *target_found = 0;
    *reason = UINT16_MAX;
    outer_offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (outer_offset < packet_length) {
        uint8_t type = packet[outer_offset];
        uint16_t value_length =
            expose_qmi_wire_le16(packet + outer_offset + 1u);
        const uint8_t *value = packet + outer_offset + 3u;

        outer_offset += 3u;
        if (type == tlv_type) {
            size_t value_offset;
            size_t record_index;

            if (tlv_seen != 0u || value_length < 1u) return -1;
            tlv_seen++;
            *record_count = value[0];
            if ((size_t)value_length != 1u + *record_count * 3u)
                return -1;
            value_offset = 1u;
            for (record_index = 0; record_index < *record_count;
                    record_index++) {
                uint8_t call_id = value[value_offset++];
                uint16_t record_reason =
                    expose_qmi_wire_le16(value + value_offset);

                value_offset += 2u;
                if ((seen_call_ids[call_id / 8u] &
                        (uint8_t)(1u << (call_id % 8u))) != 0u)
                    return -1;
                seen_call_ids[call_id / 8u] |=
                    (uint8_t)(1u << (call_id % 8u));
                if (call_id == target_call_id) {
                    if (*target_found) return -1;
                    *reason = record_reason;
                    *target_found = 1;
                }
            }
        }
        outer_offset += value_length;
    }
    return 0;
}

static inline int expose_qmi_voice_query_end_reason(
        const uint8_t *packet, size_t packet_length, uint8_t target_call_id,
        size_t *record_count, int *target_found, uint16_t *reason) {
    if (!expose_qmi_wire_has_envelope(packet, packet_length, 0x02u,
            0x002fu) ||
            expose_qmi_wire_success_result(packet, packet_length) != 0)
        return -1;
    return expose_qmi_voice_end_reason_lookup(packet, packet_length, 0x18u,
        target_call_id, record_count, target_found, reason);
}

static inline int expose_qmi_voice_indication_end_reason(
        const uint8_t *packet, size_t packet_length, uint8_t target_call_id,
        size_t *record_count, int *target_found, uint16_t *reason) {
    if (!expose_qmi_wire_has_envelope(packet, packet_length, 0x04u,
            0x002eu))
        return -1;
    return expose_qmi_voice_end_reason_lookup(packet, packet_length, 0x14u,
        target_call_id, record_count, target_found, reason);
}

static inline int expose_qmi_voice_is_mo_lte_conversation(
        const struct expose_qmi_voice_call_record *call) {
    return call != NULL &&
        call->state == EXPOSE_QMI_VOICE_STATE_CONVERSATION &&
        call->direction == EXPOSE_QMI_VOICE_DIRECTION_MO &&
        call->mode == EXPOSE_QMI_VOICE_MODE_LTE &&
        (call->call_type == EXPOSE_QMI_VOICE_CALL_TYPE_VOICE ||
         call->call_type == EXPOSE_QMI_VOICE_CALL_TYPE_VOICE_IP);
}

static inline int expose_qmi_voice_is_mt_lte_incoming(
        const struct expose_qmi_voice_call_record *call) {
    return call != NULL &&
        call->state == EXPOSE_QMI_VOICE_STATE_INCOMING &&
        call->direction == EXPOSE_QMI_VOICE_DIRECTION_MT &&
        call->mode == EXPOSE_QMI_VOICE_MODE_LTE &&
        (call->call_type == EXPOSE_QMI_VOICE_CALL_TYPE_VOICE ||
         call->call_type == EXPOSE_QMI_VOICE_CALL_TYPE_VOICE_IP);
}

static inline int expose_qmi_voice_is_mt_lte_conversation(
        const struct expose_qmi_voice_call_record *call) {
    return call != NULL &&
        call->state == EXPOSE_QMI_VOICE_STATE_CONVERSATION &&
        call->direction == EXPOSE_QMI_VOICE_DIRECTION_MT &&
        call->mode == EXPOSE_QMI_VOICE_MODE_LTE &&
        (call->call_type == EXPOSE_QMI_VOICE_CALL_TYPE_VOICE ||
         call->call_type == EXPOSE_QMI_VOICE_CALL_TYPE_VOICE_IP);
}

/* These normal/network-clearing reasons are compatible with a peer hangup
 * only when a separately correlated peer transcript proves the action. They
 * are never attribution by themselves; CLIENT_END is explicitly excluded. */
static inline int expose_qmi_voice_end_reason_peer_compatible(
        uint16_t reason) {
    return reason == EXPOSE_QMI_VOICE_END_REASON_NORMAL_RELEASE ||
        reason == EXPOSE_QMI_VOICE_END_REASON_NETWORK_END ||
        reason == EXPOSE_QMI_VOICE_END_REASON_NORMAL_CALL_CLEARING ||
        reason == EXPOSE_QMI_VOICE_END_REASON_NORMAL_UNSPECIFIED;
}

#endif
