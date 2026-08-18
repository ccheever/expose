#ifndef EXPOSE_QMI_PDC_WIRE_H
#define EXPOSE_QMI_PDC_WIRE_H

#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "expose-qmi-voice-wire.h"

#define EXPOSE_QMI_PDC_CONFIG_TYPE_MODEM_SW 1u
#define EXPOSE_QMI_PDC_MAX_CONFIG_ID 255u
#define EXPOSE_QMI_PDC_GET_SELECTED_CONFIG 0x0022u
#define EXPOSE_QMI_PDC_GET_CONFIG_INFO 0x0028u

struct expose_qmi_pdc_result {
    uint16_t result;
    uint16_t error;
};

static inline int expose_qmi_pdc_result_is_success(
        const struct expose_qmi_pdc_result *result) {
    return result != NULL && result->result == 0u && result->error == 0u;
}

struct expose_qmi_pdc_selected_config {
    uint16_t indication_result;
    int active_present;
    uint8_t active_id[EXPOSE_QMI_PDC_MAX_CONFIG_ID];
    size_t active_id_length;
    int pending_present;
    uint8_t pending_id[EXPOSE_QMI_PDC_MAX_CONFIG_ID];
    size_t pending_id_length;
};

static inline void expose_qmi_pdc_put_le16(uint8_t *destination,
        uint16_t value) {
    destination[0] = (uint8_t)(value & 0xffu);
    destination[1] = (uint8_t)((value >> 8) & 0xffu);
}

static inline void expose_qmi_pdc_put_le32(uint8_t *destination,
        uint32_t value) {
    destination[0] = (uint8_t)(value & 0xffu);
    destination[1] = (uint8_t)((value >> 8) & 0xffu);
    destination[2] = (uint8_t)((value >> 16) & 0xffu);
    destination[3] = (uint8_t)((value >> 24) & 0xffu);
}

static inline int expose_qmi_pdc_header_is(const uint8_t *packet,
        size_t packet_length, uint8_t packet_type, uint16_t message_id) {
    return expose_qmi_wire_validate(packet, packet_length) == 0 &&
        packet[0] == packet_type &&
        expose_qmi_wire_le16(packet + 3) == message_id;
}

static inline int expose_qmi_pdc_parse_indication_result(
        const uint8_t *packet, size_t packet_length, uint16_t message_id,
        uint16_t *indication_result) {
    size_t offset;
    unsigned int seen = 0;

    if (indication_result == NULL || !expose_qmi_pdc_header_is(packet,
            packet_length, 0x04u, message_id))
        return -1;
    *indication_result = UINT16_MAX;
    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1);

        offset += 3u;
        if (type == 0x01u) {
            if (seen != 0u || value_length != 2u) return -1;
            *indication_result = expose_qmi_wire_le16(packet + offset);
            seen++;
        }
        offset += value_length;
    }
    return seen == 1u ? 0 : -1;
}

/*
 * Parse the ordinary QMI response result separately from PDC's operation
 * indication. PDC response TLV 0x02 is result+error; operation indication TLV
 * 0x01 is a two-byte result and has a different wire contract.
 *
 * @ref LLP 0157#17b-phone-call — IMS admission must bind each selected modem
 * configuration query to both of its independently framed completions.
 */
static inline int expose_qmi_pdc_parse_response_result(
        const uint8_t *packet, size_t packet_length, uint16_t message_id,
        struct expose_qmi_pdc_result *result) {
    size_t offset;
    unsigned int seen = 0;

    if (result == NULL || !expose_qmi_pdc_header_is(packet, packet_length,
            0x02u, message_id))
        return -1;
    memset(result, 0, sizeof(*result));
    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1);

        offset += 3u;
        if (type == 0x02u) {
            if (seen != 0u || value_length != 4u) return -1;
            result->result = expose_qmi_wire_le16(packet + offset);
            result->error = expose_qmi_wire_le16(packet + offset + 2u);
            seen++;
        }
        offset += value_length;
    }
    return seen == 1u ? 0 : -1;
}

static inline int expose_qmi_pdc_copy_id_tlv(const uint8_t *value,
        uint16_t value_length, int *present, uint8_t *id,
        size_t *id_length) {
    size_t declared_length;

    if (present == NULL || id == NULL || id_length == NULL || *present)
        return -1;
    if (value_length < 2u) return -1;
    declared_length = value[0];
    if (declared_length == 0u || declared_length > EXPOSE_QMI_PDC_MAX_CONFIG_ID ||
            (size_t)value_length != 1u + declared_length)
        return -1;
    memcpy(id, value + 1u, declared_length);
    *id_length = declared_length;
    *present = 1;
    return 0;
}

static inline int expose_qmi_pdc_parse_selected_indication(
        const uint8_t *packet, size_t packet_length, uint16_t message_id,
        struct expose_qmi_pdc_selected_config *selected) {
    size_t offset;
    unsigned int result_seen = 0;

    if (selected == NULL || !expose_qmi_pdc_header_is(packet, packet_length,
            0x04u, message_id))
        return -1;
    memset(selected, 0, sizeof(*selected));
    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1);
        const uint8_t *value;

        offset += 3u;
        value = packet + offset;
        if (type == 0x01u) {
            if (result_seen != 0u || value_length != 2u) return -1;
            selected->indication_result = expose_qmi_wire_le16(value);
            result_seen++;
        } else if (type == 0x11u) {
            if (expose_qmi_pdc_copy_id_tlv(value, value_length,
                    &selected->active_present, selected->active_id,
                    &selected->active_id_length) != 0)
                return -1;
        } else if (type == 0x12u) {
            if (expose_qmi_pdc_copy_id_tlv(value, value_length,
                    &selected->pending_present, selected->pending_id,
                    &selected->pending_id_length) != 0)
                return -1;
        }
        offset += value_length;
    }
    return result_seen == 1u ? 0 : -1;
}

/* Build the vendor-observed QMS selector dialect exactly: type TLV 0x01 and
 * selector TLV 0x11, both little-endian u32. */
static inline int expose_qmi_pdc_build_get_selected_config(uint32_t selector,
        uint8_t *request, size_t request_capacity, size_t *request_length) {
    static const size_t required = 14u;

    if (request == NULL || request_length == NULL || selector > 2u ||
            request_capacity < required)
        return -1;
    request[0] = 0x01u;
    expose_qmi_pdc_put_le16(request + 1u, 4u);
    expose_qmi_pdc_put_le32(request + 3u,
        EXPOSE_QMI_PDC_CONFIG_TYPE_MODEM_SW);
    request[7] = 0x11u;
    expose_qmi_pdc_put_le16(request + 8u, 4u);
    expose_qmi_pdc_put_le32(request + 10u, selector);
    *request_length = required;
    return 0;
}

/* Build Get Config Info directly from the active ID returned by 0x22. */
static inline int expose_qmi_pdc_build_get_config_info(const uint8_t *id,
        size_t id_length, uint8_t *request, size_t request_capacity,
        size_t *request_length) {
    size_t value_length;
    size_t required;

    if (id == NULL || request == NULL || request_length == NULL ||
            id_length == 0u || id_length > EXPOSE_QMI_PDC_MAX_CONFIG_ID)
        return -1;
    value_length = 5u + id_length;
    required = 3u + value_length;
    if (request_capacity < required || value_length > UINT16_MAX) return -1;
    request[0] = 0x01u;
    expose_qmi_pdc_put_le16(request + 1u, (uint16_t)value_length);
    expose_qmi_pdc_put_le32(request + 3u,
        EXPOSE_QMI_PDC_CONFIG_TYPE_MODEM_SW);
    request[7] = (uint8_t)id_length;
    memcpy(request + 8u, id, id_length);
    *request_length = required;
    return 0;
}

#endif
