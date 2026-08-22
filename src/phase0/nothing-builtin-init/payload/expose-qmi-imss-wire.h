#ifndef EXPOSE_QMI_IMSS_WIRE_H
#define EXPOSE_QMI_IMSS_WIRE_H

#include <stddef.h>
#include <stdint.h>

#include "expose-qmi-voice-wire.h"

#define EXPOSE_QMI_IMSS_SET_SERVICES_ENABLED 0x008fu
#define EXPOSE_QMI_IMSS_GET_SERVICES_ENABLED 0x0090u
#define EXPOSE_QMI_IMSS_SET_SERVICE_ENABLED_TLV 0x18u
#define EXPOSE_QMI_IMSS_GET_REGISTRATION_ENABLED_TLV 0x19u

/*
 * Build only the typed, one-field IMS registration-service enable request.
 * No identifier, carrier payload, or unrelated service switch is admitted.
 *
 * @ref LLP 0157#imss-registration-enable-edge — the native experiment may
 * reassert an already-true modem setting, but may not replay opaque stock
 * payloads or change a false baseline.
 */
static inline int expose_qmi_imss_build_registration_enabled(
        uint8_t enabled, uint8_t *request, size_t request_capacity,
        size_t *request_length) {
    if (request == NULL || request_length == NULL || enabled != 1u ||
            request_capacity < 4u)
        return -1;
    request[0] = EXPOSE_QMI_IMSS_SET_SERVICE_ENABLED_TLV;
    request[1] = 0x01u;
    request[2] = 0x00u;
    request[3] = enabled;
    *request_length = 4u;
    return 0;
}

/*
 * The stock modem's 0x0090 response returns registration-service enablement
 * as TLV 0x19. Other documented service booleans may coexist, but this field
 * must occur exactly once and must be a Boolean before it can authorize any
 * setter request.
 */
static inline int expose_qmi_imss_parse_registration_enabled(
        const uint8_t *packet, size_t packet_length, uint8_t *enabled) {
    uint8_t value = 0xffu;

    if (enabled == NULL ||
            !expose_qmi_wire_has_envelope(packet, packet_length, 0x02u,
                EXPOSE_QMI_IMSS_GET_SERVICES_ENABLED) ||
            expose_qmi_wire_success_result(packet, packet_length) != 0 ||
            expose_qmi_wire_exact_u8_tlv(packet, packet_length,
                EXPOSE_QMI_IMSS_GET_REGISTRATION_ENABLED_TLV, &value) != 0 ||
            value > 1u)
        return -1;
    *enabled = value;
    return 0;
}

/* The reviewed setter has only the standard QMI result response. */
static inline int expose_qmi_imss_set_response_is_success(
        const uint8_t *packet, size_t packet_length) {
    return packet_length == EXPOSE_QMI_WIRE_HEADER_SIZE + 7u &&
        expose_qmi_wire_has_envelope(packet, packet_length, 0x02u,
            EXPOSE_QMI_IMSS_SET_SERVICES_ENABLED) &&
        expose_qmi_wire_success_result(packet, packet_length) == 0 ? 0 : -1;
}

#endif
