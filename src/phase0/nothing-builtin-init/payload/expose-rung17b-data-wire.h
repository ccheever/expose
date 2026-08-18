#ifndef EXPOSE_RUNG17B_DATA_WIRE_H
#define EXPOSE_RUNG17B_DATA_WIRE_H

#include <stddef.h>
#include <stdint.h>
#include <string.h>

#define EXPOSE_RUNG17B_DNS_PACKET_MAX 1024u
#define EXPOSE_RUNG17B_DNS_NAME_MAX 255u
#define EXPOSE_RUNG17B_DNS_RECORD_MAX 96u
#define EXPOSE_RUNG17B_DNS_CHAIN_MAX 16u
#define EXPOSE_RUNG17B_JSON_DEPTH_MAX 16u
#define EXPOSE_RUNG17B_JSON_NODE_MAX 512u

#define EXPOSE_RUNG17B_NLMSG_ERROR 2u
#define EXPOSE_RUNG17B_RTM_NEWROUTE 24u
#define EXPOSE_RUNG17B_RTM_GETROUTE 26u
#define EXPOSE_RUNG17B_RTA_DST 1u
#define EXPOSE_RUNG17B_RTA_SRC 2u
#define EXPOSE_RUNG17B_RTA_OIF 4u
#define EXPOSE_RUNG17B_RTA_GATEWAY 5u
#define EXPOSE_RUNG17B_RTA_PREFSRC 7u
#define EXPOSE_RUNG17B_RTA_MULTIPATH 9u
#define EXPOSE_RUNG17B_RTA_TABLE 15u
#define EXPOSE_RUNG17B_RTA_VIA 18u
#define EXPOSE_RUNG17B_RTA_NEWDST 19u
#define EXPOSE_RUNG17B_RTA_ENCAP_TYPE 21u
#define EXPOSE_RUNG17B_RTA_ENCAP 22u
#define EXPOSE_RUNG17B_RTA_IP_PROTO 27u
#define EXPOSE_RUNG17B_RTA_SPORT 28u
#define EXPOSE_RUNG17B_RTA_DPORT 29u
#define EXPOSE_RUNG17B_RTA_NH_ID 30u
#define EXPOSE_RUNG17B_RT_TABLE_MAIN 254u
#define EXPOSE_RUNG17B_RTM_F_LOOKUP_TABLE 0x1000u

static inline uint16_t expose_rung17b_be16(const uint8_t *value) {
    return (uint16_t)((uint16_t)value[0] << 8) | value[1];
}

static inline uint16_t expose_rung17b_le16(const uint8_t *value) {
    return (uint16_t)value[0] | ((uint16_t)value[1] << 8);
}

static inline uint32_t expose_rung17b_le32(const uint8_t *value) {
    return (uint32_t)value[0] | ((uint32_t)value[1] << 8) |
        ((uint32_t)value[2] << 16) | ((uint32_t)value[3] << 24);
}

static inline uint32_t expose_rung17b_be32(const uint8_t *value) {
    return ((uint32_t)value[0] << 24) | ((uint32_t)value[1] << 16) |
        ((uint32_t)value[2] << 8) | value[3];
}

static inline void expose_rung17b_put_le16(uint8_t *output,
        uint16_t value) {
    output[0] = (uint8_t)value;
    output[1] = (uint8_t)(value >> 8);
}

static inline void expose_rung17b_put_le32(uint8_t *output,
        uint32_t value) {
    output[0] = (uint8_t)value;
    output[1] = (uint8_t)(value >> 8);
    output[2] = (uint8_t)(value >> 16);
    output[3] = (uint8_t)(value >> 24);
}

static inline int expose_rung17b_route_add_attribute(uint8_t *request,
        size_t request_capacity, size_t *request_length, uint16_t type,
        const uint8_t *value, uint16_t value_length) {
    size_t attribute_length = 4u + value_length;
    size_t aligned_length = (attribute_length + 3u) & ~(size_t)3u;

    if (request == NULL || request_length == NULL || value == NULL ||
            *request_length > request_capacity ||
            aligned_length > request_capacity - *request_length)
        return -1;
    expose_rung17b_put_le16(request + *request_length,
        (uint16_t)attribute_length);
    expose_rung17b_put_le16(request + *request_length + 2u, type);
    memcpy(request + *request_length + 4u, value, value_length);
    memset(request + *request_length + attribute_length, 0,
        aligned_length - attribute_length);
    *request_length += aligned_length;
    return 0;
}

static inline int expose_rung17b_route_build_request(uint8_t *request,
        size_t request_capacity, size_t *request_length, uint32_t sequence,
        uint32_t port_id, uint32_t destination, uint32_t source,
        uint32_t output_ifindex, uint8_t protocol, uint16_t source_port,
        uint16_t destination_port) {
    uint8_t destination_bytes[4];
    uint8_t source_bytes[4];
    uint8_t output_bytes[4];
    uint8_t source_port_bytes[2];
    uint8_t destination_port_bytes[2];
    size_t length = 28u;

    if (request == NULL || request_length == NULL ||
            request_capacity < 76u || sequence == 0u || port_id == 0u ||
            destination == 0u || source == 0u || output_ifindex == 0u ||
            (protocol != 6u && protocol != 17u) || source_port == 0u ||
            destination_port == 0u)
        return -1;
    memset(request, 0, request_capacity);
    expose_rung17b_put_le16(request + 4u, EXPOSE_RUNG17B_RTM_GETROUTE);
    expose_rung17b_put_le16(request + 6u, 1u); /* NLM_F_REQUEST */
    expose_rung17b_put_le32(request + 8u, sequence);
    expose_rung17b_put_le32(request + 12u, port_id);
    request[16] = 2u; /* AF_INET */
    request[17] = 32u;
    request[18] = 32u;
    expose_rung17b_put_le32(request + 24u,
        EXPOSE_RUNG17B_RTM_F_LOOKUP_TABLE);
    destination_bytes[0] = (uint8_t)(destination >> 24);
    destination_bytes[1] = (uint8_t)(destination >> 16);
    destination_bytes[2] = (uint8_t)(destination >> 8);
    destination_bytes[3] = (uint8_t)destination;
    source_bytes[0] = (uint8_t)(source >> 24);
    source_bytes[1] = (uint8_t)(source >> 16);
    source_bytes[2] = (uint8_t)(source >> 8);
    source_bytes[3] = (uint8_t)source;
    expose_rung17b_put_le32(output_bytes, output_ifindex);
    source_port_bytes[0] = (uint8_t)(source_port >> 8);
    source_port_bytes[1] = (uint8_t)source_port;
    destination_port_bytes[0] = (uint8_t)(destination_port >> 8);
    destination_port_bytes[1] = (uint8_t)destination_port;
    if (expose_rung17b_route_add_attribute(request, request_capacity,
            &length, EXPOSE_RUNG17B_RTA_DST, destination_bytes, 4u) != 0 ||
            expose_rung17b_route_add_attribute(request, request_capacity,
                &length, EXPOSE_RUNG17B_RTA_SRC, source_bytes, 4u) != 0 ||
            expose_rung17b_route_add_attribute(request, request_capacity,
                &length, EXPOSE_RUNG17B_RTA_OIF, output_bytes, 4u) != 0 ||
            expose_rung17b_route_add_attribute(request, request_capacity,
                &length, EXPOSE_RUNG17B_RTA_IP_PROTO, &protocol, 1u) != 0 ||
            expose_rung17b_route_add_attribute(request, request_capacity,
                &length, EXPOSE_RUNG17B_RTA_SPORT, source_port_bytes, 2u) !=
                0 ||
            expose_rung17b_route_add_attribute(request, request_capacity,
                &length, EXPOSE_RUNG17B_RTA_DPORT, destination_port_bytes,
                2u) != 0)
        return -1;
    expose_rung17b_put_le32(request, (uint32_t)length);
    *request_length = length;
    return 0;
}

static inline int expose_rung17b_dns_name(const uint8_t *packet,
        size_t packet_length, size_t *offset,
        char output[EXPOSE_RUNG17B_DNS_NAME_MAX + 1u]) {
    uint8_t visited[EXPOSE_RUNG17B_DNS_PACKET_MAX] = { 0 };
    size_t cursor;
    size_t next = SIZE_MAX;
    size_t output_length = 0;
    size_t expanded_wire_length = 1u;
    unsigned int hops = 0;

    if (packet == NULL || offset == NULL || output == NULL ||
            packet_length < 12u ||
            packet_length > EXPOSE_RUNG17B_DNS_PACKET_MAX ||
            *offset >= packet_length)
        return -1;
    cursor = *offset;
    for (;;) {
        uint8_t label_length;
        size_t label_start;
        size_t index;

        if (cursor >= packet_length || visited[cursor] != 0u) return -1;
        visited[cursor] = 1u;
        label_length = packet[cursor];
        if (label_length == 0u) {
            if (next == SIZE_MAX) next = cursor + 1u;
            if (output_length == 0u || output_length > 253u) return -1;
            output[output_length] = '\0';
            *offset = next;
            return 0;
        }
        if ((label_length & 0xc0u) == 0xc0u) {
            size_t target;

            if (cursor + 1u >= packet_length || ++hops > 16u) return -1;
            target = ((size_t)(label_length & 0x3fu) << 8) |
                packet[cursor + 1u];
            /* Backward-only compression both matches ordinary DNS encoders
             * and makes a pointer cycle or forward alias non-credit. */
            if (target >= cursor || target >= packet_length) return -1;
            if (next == SIZE_MAX) next = cursor + 2u;
            cursor = target;
            continue;
        }
        if ((label_length & 0xc0u) != 0u || label_length > 63u)
            return -1;
        label_start = cursor + 1u;
        if (label_start + label_length > packet_length ||
                expanded_wire_length + 1u + label_length > 255u ||
                output_length + (output_length != 0u ? 1u : 0u) +
                    label_length > 253u)
            return -1;
        if (packet[label_start] == '-' ||
                packet[label_start + label_length - 1u] == '-')
            return -1;
        if (output_length != 0u) output[output_length++] = '.';
        for (index = 0; index < label_length; index++) {
            uint8_t character = packet[label_start + index];

            if (character >= 'A' && character <= 'Z')
                character = (uint8_t)(character - 'A' + 'a');
            if (!((character >= 'a' && character <= 'z') ||
                    (character >= '0' && character <= '9') ||
                    character == '-'))
                return -1;
            output[output_length++] = (char)character;
        }
        expanded_wire_length += 1u + label_length;
        cursor = label_start + label_length;
    }
}

struct expose_rung17b_dns_cname {
    char owner[EXPOSE_RUNG17B_DNS_NAME_MAX + 1u];
    char target[EXPOSE_RUNG17B_DNS_NAME_MAX + 1u];
};

struct expose_rung17b_dns_a {
    char owner[EXPOSE_RUNG17B_DNS_NAME_MAX + 1u];
    uint32_t address;
};

/*
 * Validate the entire DNS message and accept an A record only when its owner
 * is the exact query name or the terminal member of a unique CNAME chain.
 * Authority/additional records are fully framed but cannot supply the credited
 * address.  The returned address is host-order IPv4.
 *
 * @ref LLP 0157#17b-phone-call — each data phase needs fresh, attributable
 * network traffic; an unrelated A record in the same datagram is insufficient.
 */
static inline int expose_rung17b_dns_parse_a_response(const uint8_t *query,
        size_t query_length, const uint8_t *packet, size_t packet_length,
        uint32_t *address) {
    struct expose_rung17b_dns_cname cnames[EXPOSE_RUNG17B_DNS_CHAIN_MAX];
    struct expose_rung17b_dns_a addresses[EXPOSE_RUNG17B_DNS_RECORD_MAX];
    char query_name[EXPOSE_RUNG17B_DNS_NAME_MAX + 1u];
    char response_name[EXPOSE_RUNG17B_DNS_NAME_MAX + 1u];
    char current[EXPOSE_RUNG17B_DNS_NAME_MAX + 1u];
    char seen[EXPOSE_RUNG17B_DNS_CHAIN_MAX + 1u]
        [EXPOSE_RUNG17B_DNS_NAME_MAX + 1u];
    uint16_t section_counts[3];
    size_t query_offset = 12u;
    size_t offset = 12u;
    size_t cname_count = 0;
    size_t address_count = 0;
    size_t record_total = 0;
    unsigned int section;
    unsigned int depth;

    if (query == NULL || packet == NULL || address == NULL ||
            query_length < 17u || query_length > 256u ||
            packet_length < 17u ||
            packet_length > EXPOSE_RUNG17B_DNS_PACKET_MAX ||
            (query[2] & 0xf8u) != 0u || query[3] != 0u ||
            expose_rung17b_be16(query + 4u) != 1u ||
            expose_rung17b_be16(query + 6u) != 0u ||
            expose_rung17b_be16(query + 8u) != 0u ||
            expose_rung17b_be16(query + 10u) != 0u ||
            packet[0] != query[0] || packet[1] != query[1] ||
            (packet[2] & 0x80u) == 0u || (packet[2] & 0x78u) != 0u ||
            (packet[2] & 0x02u) != 0u || (packet[3] & 0x0fu) != 0u ||
            expose_rung17b_be16(packet + 4u) != 1u)
        return -1;
    if (expose_rung17b_dns_name(query, query_length, &query_offset,
            query_name) != 0 || query_offset + 4u != query_length ||
            expose_rung17b_be16(query + query_offset) != 1u ||
            expose_rung17b_be16(query + query_offset + 2u) != 1u)
        return -1;
    if (expose_rung17b_dns_name(packet, packet_length, &offset,
            response_name) != 0 || strcmp(query_name, response_name) != 0 ||
            offset + 4u > packet_length ||
            expose_rung17b_be16(packet + offset) != 1u ||
            expose_rung17b_be16(packet + offset + 2u) != 1u)
        return -1;
    offset += 4u;
    section_counts[0] = expose_rung17b_be16(packet + 6u);
    section_counts[1] = expose_rung17b_be16(packet + 8u);
    section_counts[2] = expose_rung17b_be16(packet + 10u);
    record_total = (size_t)section_counts[0] + section_counts[1] +
        section_counts[2];
    if (record_total == 0u || record_total > EXPOSE_RUNG17B_DNS_RECORD_MAX)
        return -1;

    for (section = 0; section < 3u; section++) {
        uint16_t record;

        for (record = 0; record < section_counts[section]; record++) {
            char owner[EXPOSE_RUNG17B_DNS_NAME_MAX + 1u];
            uint16_t type;
            uint16_t class_value;
            uint16_t data_length;
            size_t data_start;
            size_t data_end;

            if (expose_rung17b_dns_name(packet, packet_length, &offset,
                    owner) != 0 || offset + 10u > packet_length)
                return -1;
            type = expose_rung17b_be16(packet + offset);
            class_value = expose_rung17b_be16(packet + offset + 2u);
            data_length = expose_rung17b_be16(packet + offset + 8u);
            data_start = offset + 10u;
            if (data_start > packet_length ||
                    data_length > packet_length - data_start)
                return -1;
            data_end = data_start + data_length;
            if (section == 0u && type == 5u && class_value == 1u) {
                size_t cname_offset = data_start;

                if (cname_count >= EXPOSE_RUNG17B_DNS_CHAIN_MAX ||
                        expose_rung17b_dns_name(packet, packet_length,
                            &cname_offset, cnames[cname_count].target) != 0 ||
                        cname_offset != data_end)
                    return -1;
                memcpy(cnames[cname_count].owner, owner, sizeof(owner));
                cname_count++;
            } else if (section == 0u && type == 1u && class_value == 1u) {
                if (data_length != 4u ||
                        address_count >= EXPOSE_RUNG17B_DNS_RECORD_MAX)
                    return -1;
                memcpy(addresses[address_count].owner, owner, sizeof(owner));
                addresses[address_count].address =
                    ((uint32_t)packet[data_start] << 24) |
                    ((uint32_t)packet[data_start + 1u] << 16) |
                    ((uint32_t)packet[data_start + 2u] << 8) |
                    packet[data_start + 3u];
                address_count++;
            }
            offset = data_end;
        }
    }
    if (offset != packet_length) return -1;

    memcpy(current, query_name, sizeof(current));
    memcpy(seen[0], current, sizeof(current));
    for (depth = 0; depth <= EXPOSE_RUNG17B_DNS_CHAIN_MAX; depth++) {
        size_t matching_cnames = 0;
        size_t matching_addresses = 0;
        size_t cname_index = 0;
        size_t address_index = 0;
        size_t index;

        for (index = 0; index < cname_count; index++)
            if (strcmp(cnames[index].owner, current) == 0) {
                matching_cnames++;
                cname_index = index;
            }
        for (index = 0; index < address_count; index++)
            if (strcmp(addresses[index].owner, current) == 0) {
                matching_addresses++;
                address_index = index;
            }
        if (matching_cnames != 0u) {
            if (matching_cnames != 1u || matching_addresses != 0u ||
                    depth == EXPOSE_RUNG17B_DNS_CHAIN_MAX)
                return -1;
            for (index = 0; index <= depth; index++)
                if (strcmp(seen[index], cnames[cname_index].target) == 0)
                    return -1;
            memcpy(current, cnames[cname_index].target, sizeof(current));
            memcpy(seen[depth + 1u], current, sizeof(current));
            continue;
        }
        if (matching_addresses == 0u) return -1;
        *address = addresses[address_index].address;
        return 0;
    }
    return -1;
}

struct expose_rung17b_route_proof {
    uint32_t destination;
    uint32_t source;
    uint32_t gateway;
    uint32_t output_ifindex;
    uint32_t table;
};

/* Parse one little-endian Linux RTM_GETROUTE reply without depending on host
 * netlink headers, so the acceptance vectors run on the development Mac too. */
static inline int expose_rung17b_route_parse_response(const uint8_t *packet,
        size_t packet_length, uint32_t expected_sequence,
        uint32_t expected_port_id, struct expose_rung17b_route_proof *proof) {
    struct expose_rung17b_route_proof parsed = { 0 };
    size_t message_offset = 0;
    unsigned int route_count = 0;

    if (packet == NULL || proof == NULL || packet_length < 28u ||
            packet_length > 8192u || expected_sequence == 0u ||
            expected_port_id == 0u)
        return -1;
    while (message_offset < packet_length) {
        uint32_t message_length;
        uint16_t message_type;
        size_t aligned_message_length;
        size_t attribute_offset;
        uint8_t route_table;
        unsigned int destination_seen = 0;
        unsigned int source_seen = 0;
        unsigned int preferred_source_seen = 0;
        unsigned int gateway_seen = 0;
        unsigned int output_seen = 0;
        unsigned int table_seen = 0;

        if (packet_length - message_offset < 16u) return -1;
        message_length = expose_rung17b_le32(packet + message_offset);
        message_type = expose_rung17b_le16(packet + message_offset + 4u);
        if (message_length < 16u ||
                (size_t)message_length > packet_length - message_offset)
            return -1;
        aligned_message_length = ((size_t)message_length + 3u) &
            ~(size_t)3u;
        if (aligned_message_length > packet_length - message_offset ||
                expose_rung17b_le32(packet + message_offset + 8u) !=
                    expected_sequence ||
                expose_rung17b_le32(packet + message_offset + 12u) !=
                    expected_port_id ||
                message_type == EXPOSE_RUNG17B_NLMSG_ERROR ||
                message_type != EXPOSE_RUNG17B_RTM_NEWROUTE ||
                message_length < 28u || route_count++ != 0u)
            return -1;
        if (packet[message_offset + 16u] != 2u ||
                packet[message_offset + 17u] != 32u ||
                (packet[message_offset + 18u] != 0u &&
                 packet[message_offset + 18u] != 32u) ||
                packet[message_offset + 19u] != 0u ||
                packet[message_offset + 22u] != 0u ||
                packet[message_offset + 23u] != 1u)
            return -1;
        route_table = packet[message_offset + 20u];
        if (route_table != 0u &&
                route_table != EXPOSE_RUNG17B_RT_TABLE_MAIN)
            return -1;
        parsed.table = route_table;
        attribute_offset = message_offset + 28u;
        while (attribute_offset < message_offset + message_length) {
            uint16_t attribute_length;
            uint16_t attribute_type;
            size_t aligned_attribute_length;
            const uint8_t *value;

            if (message_offset + message_length - attribute_offset < 4u)
                return -1;
            attribute_length = expose_rung17b_le16(packet + attribute_offset);
            attribute_type = expose_rung17b_le16(
                packet + attribute_offset + 2u) & 0x3fffu;
            aligned_attribute_length = (attribute_length + 3u) & ~(size_t)3u;
            if (attribute_length < 4u ||
                    aligned_attribute_length > message_offset +
                        message_length - attribute_offset)
                return -1;
            value = packet + attribute_offset + 4u;
            if (attribute_type == EXPOSE_RUNG17B_RTA_MULTIPATH ||
                    attribute_type == EXPOSE_RUNG17B_RTA_VIA ||
                    attribute_type == EXPOSE_RUNG17B_RTA_NEWDST ||
                    attribute_type == EXPOSE_RUNG17B_RTA_ENCAP_TYPE ||
                    attribute_type == EXPOSE_RUNG17B_RTA_ENCAP ||
                    attribute_type == EXPOSE_RUNG17B_RTA_NH_ID)
                return -1;
            if (attribute_type == EXPOSE_RUNG17B_RTA_DST) {
                if (destination_seen++ != 0u || attribute_length != 8u)
                    return -1;
                parsed.destination = expose_rung17b_be32(value);
            } else if (attribute_type == EXPOSE_RUNG17B_RTA_SRC) {
                if (source_seen++ != 0u || attribute_length != 8u)
                    return -1;
                if (preferred_source_seen != 0u &&
                        parsed.source != expose_rung17b_be32(value))
                    return -1;
                parsed.source = expose_rung17b_be32(value);
            } else if (attribute_type == EXPOSE_RUNG17B_RTA_PREFSRC) {
                uint32_t preferred;

                if (preferred_source_seen++ != 0u || attribute_length != 8u)
                    return -1;
                preferred = expose_rung17b_be32(value);
                if (source_seen != 0u && parsed.source != preferred)
                    return -1;
                parsed.source = preferred;
            } else if (attribute_type == EXPOSE_RUNG17B_RTA_GATEWAY) {
                if (gateway_seen++ != 0u || attribute_length != 8u)
                    return -1;
                parsed.gateway = expose_rung17b_be32(value);
            } else if (attribute_type == EXPOSE_RUNG17B_RTA_OIF) {
                if (output_seen++ != 0u || attribute_length != 8u)
                    return -1;
                parsed.output_ifindex = expose_rung17b_le32(value);
            } else if (attribute_type == EXPOSE_RUNG17B_RTA_TABLE) {
                uint32_t table;

                if (table_seen++ != 0u || attribute_length != 8u)
                    return -1;
                table = expose_rung17b_le32(value);
                if (parsed.table != 0u && parsed.table != table) return -1;
                parsed.table = table;
            }
            attribute_offset += aligned_attribute_length;
        }
        if (attribute_offset != message_offset + message_length ||
                destination_seen != 1u ||
                source_seen + preferred_source_seen == 0u ||
                gateway_seen != 1u || output_seen != 1u ||
                parsed.table != EXPOSE_RUNG17B_RT_TABLE_MAIN)
            return -1;
        message_offset += aligned_message_length;
    }
    if (message_offset != packet_length || route_count != 1u) return -1;
    *proof = parsed;
    return 0;
}

struct expose_rung17b_json_parser {
    const uint8_t *bytes;
    size_t length;
    size_t offset;
    unsigned int depth;
    unsigned int nodes;
};

static inline int expose_rung17b_http_token(uint8_t character) {
    return (character >= '0' && character <= '9') ||
        (character >= 'A' && character <= 'Z') ||
        (character >= 'a' && character <= 'z') ||
        character == '!' || character == '#' || character == '$' ||
        character == '%' || character == '&' || character == '\'' ||
        character == '*' || character == '+' || character == '-' ||
        character == '.' || character == '^' || character == '_' ||
        character == '`' || character == '|' || character == '~';
}

static inline int expose_rung17b_http_name_is(const uint8_t *name,
        size_t name_length, const char *expected) {
    size_t expected_length = strlen(expected);
    size_t index;

    if (name_length != expected_length) return 0;
    for (index = 0; index < name_length; index++) {
        uint8_t character = name[index];
        uint8_t wanted = (uint8_t)expected[index];

        if (character >= 'A' && character <= 'Z') character += 'a' - 'A';
        if (wanted >= 'A' && wanted <= 'Z') wanted += 'a' - 'A';
        if (character != wanted) return 0;
    }
    return 1;
}

static inline int expose_rung17b_http_line(const uint8_t *response,
        size_t response_length, size_t start, size_t *end) {
    size_t index;

    if (start >= response_length || end == NULL) return -1;
    for (index = start; index < response_length; index++) {
        if (response[index] == '\n') return -1;
        if (response[index] != '\r') continue;
        if (index + 1u >= response_length || response[index + 1u] != '\n')
            return -1;
        *end = index;
        return 0;
    }
    return -1;
}

/* Strictly frame the one HTTP response used as a fresh-data oracle. */
static inline int expose_rung17b_http_parse_response(
        const uint8_t *response, size_t response_length, size_t *body_offset,
        size_t *body_length) {
    static const char status10[] = "HTTP/1.0 200 OK";
    static const char status11[] = "HTTP/1.1 200 OK";
    size_t offset = 0;
    size_t line_end;
    size_t content_length = 0;
    unsigned int content_length_seen = 0;
    unsigned int header_count = 0;

    if (response == NULL || body_offset == NULL || body_length == NULL ||
            response_length == 0u || response_length > 4096u ||
            expose_rung17b_http_line(response, response_length, 0u,
                &line_end) != 0 ||
            !((line_end == sizeof(status10) - 1u &&
               memcmp(response, status10, sizeof(status10) - 1u) == 0) ||
              (line_end == sizeof(status11) - 1u &&
               memcmp(response, status11, sizeof(status11) - 1u) == 0)))
        return -1;
    offset = line_end + 2u;
    for (;;) {
        size_t colon;
        size_t value_start;
        size_t value_end;
        size_t index;

        if (offset + 2u > response_length) return -1;
        if (response[offset] == '\r' && response[offset + 1u] == '\n') {
            offset += 2u;
            break;
        }
        if (++header_count > 64u ||
                expose_rung17b_http_line(response, response_length, offset,
                    &line_end) != 0 || line_end == offset ||
                line_end - offset > 1024u || response[offset] == ' ' ||
                response[offset] == '\t')
            return -1;
        colon = offset;
        while (colon < line_end && response[colon] != ':') {
            if (!expose_rung17b_http_token(response[colon])) return -1;
            colon++;
        }
        if (colon == offset || colon == line_end) return -1;
        value_start = colon + 1u;
        while (value_start < line_end &&
                (response[value_start] == ' ' ||
                 response[value_start] == '\t'))
            value_start++;
        value_end = line_end;
        while (value_end > value_start &&
                (response[value_end - 1u] == ' ' ||
                 response[value_end - 1u] == '\t'))
            value_end--;
        for (index = value_start; index < value_end; index++)
            if ((response[index] < 0x20u && response[index] != '\t') ||
                    response[index] > 0x7eu)
                return -1;
        if (expose_rung17b_http_name_is(response + offset,
                colon - offset, "content-length")) {
            size_t value = 0;

            if (content_length_seen++ != 0u || value_start == value_end)
                return -1;
            for (index = value_start; index < value_end; index++) {
                if (response[index] < '0' || response[index] > '9' ||
                        value > (SIZE_MAX -
                            (size_t)(response[index] - '0')) / 10u)
                    return -1;
                value = value * 10u + (size_t)(response[index] - '0');
            }
            content_length = value;
        } else if (expose_rung17b_http_name_is(response + offset,
                colon - offset, "transfer-encoding")) {
            return -1;
        }
        offset = line_end + 2u;
    }
    if (content_length_seen != 1u || offset > response_length ||
            content_length != response_length - offset)
        return -1;
    *body_offset = offset;
    *body_length = content_length;
    return 0;
}

static inline void expose_rung17b_json_space(
        struct expose_rung17b_json_parser *parser) {
    while (parser->offset < parser->length &&
            (parser->bytes[parser->offset] == ' ' ||
             parser->bytes[parser->offset] == '\t' ||
             parser->bytes[parser->offset] == '\r' ||
             parser->bytes[parser->offset] == '\n'))
        parser->offset++;
}

static inline int expose_rung17b_json_hex(uint8_t character) {
    if (character >= '0' && character <= '9') return character - '0';
    if (character >= 'a' && character <= 'f') return character - 'a' + 10;
    if (character >= 'A' && character <= 'F') return character - 'A' + 10;
    return -1;
}

static inline int expose_rung17b_json_string(
        struct expose_rung17b_json_parser *parser, char *decoded,
        size_t decoded_capacity) {
    size_t decoded_length = 0;

    if (parser->offset >= parser->length ||
            parser->bytes[parser->offset++] != '"')
        return -1;
    while (parser->offset < parser->length) {
        uint8_t character = parser->bytes[parser->offset++];

        if (character == '"') {
            if (decoded != NULL) {
                if (decoded_length >= decoded_capacity) return -1;
                decoded[decoded_length] = '\0';
            }
            return 0;
        }
        if (character < 0x20u || character >= 0x80u) return -1;
        if (character == '\\') {
            uint8_t escape;

            if (parser->offset >= parser->length) return -1;
            escape = parser->bytes[parser->offset++];
            if (escape == '"' || escape == '\\' || escape == '/')
                character = escape;
            else if (escape == 'b') character = '\b';
            else if (escape == 'f') character = '\f';
            else if (escape == 'n') character = '\n';
            else if (escape == 'r') character = '\r';
            else if (escape == 't') character = '\t';
            else if (escape == 'u') {
                unsigned int codepoint = 0;
                unsigned int digit;

                if (parser->offset + 4u > parser->length) return -1;
                for (digit = 0; digit < 4u; digit++) {
                    int value = expose_rung17b_json_hex(
                        parser->bytes[parser->offset++]);
                    if (value < 0) return -1;
                    codepoint = (codepoint << 4) | (unsigned int)value;
                }
                /* The retained echo contract is deliberately ASCII-only.
                 * Rejecting non-ASCII escapes also rejects disguised keys. */
                if (codepoint == 0u || codepoint >= 0x80u) return -1;
                character = (uint8_t)codepoint;
            } else {
                return -1;
            }
        }
        if (decoded != NULL) {
            if (decoded_length + 1u >= decoded_capacity) return -1;
            decoded[decoded_length] = (char)character;
        }
        decoded_length++;
    }
    return -1;
}

static inline int expose_rung17b_json_value(
    struct expose_rung17b_json_parser *parser);

static inline int expose_rung17b_json_number(
        struct expose_rung17b_json_parser *parser) {
    size_t start = parser->offset;

    if (parser->offset < parser->length &&
            parser->bytes[parser->offset] == '-')
        parser->offset++;
    if (parser->offset >= parser->length) return -1;
    if (parser->bytes[parser->offset] == '0') {
        parser->offset++;
        if (parser->offset < parser->length &&
                parser->bytes[parser->offset] >= '0' &&
                parser->bytes[parser->offset] <= '9')
            return -1;
    } else {
        if (parser->bytes[parser->offset] < '1' ||
                parser->bytes[parser->offset] > '9')
            return -1;
        while (parser->offset < parser->length &&
                parser->bytes[parser->offset] >= '0' &&
                parser->bytes[parser->offset] <= '9')
            parser->offset++;
    }
    if (parser->offset < parser->length &&
            parser->bytes[parser->offset] == '.') {
        parser->offset++;
        if (parser->offset >= parser->length ||
                parser->bytes[parser->offset] < '0' ||
                parser->bytes[parser->offset] > '9')
            return -1;
        while (parser->offset < parser->length &&
                parser->bytes[parser->offset] >= '0' &&
                parser->bytes[parser->offset] <= '9')
            parser->offset++;
    }
    if (parser->offset < parser->length &&
            (parser->bytes[parser->offset] == 'e' ||
             parser->bytes[parser->offset] == 'E')) {
        parser->offset++;
        if (parser->offset < parser->length &&
                (parser->bytes[parser->offset] == '+' ||
                 parser->bytes[parser->offset] == '-'))
            parser->offset++;
        if (parser->offset >= parser->length ||
                parser->bytes[parser->offset] < '0' ||
                parser->bytes[parser->offset] > '9')
            return -1;
        while (parser->offset < parser->length &&
                parser->bytes[parser->offset] >= '0' &&
                parser->bytes[parser->offset] <= '9')
            parser->offset++;
    }
    return parser->offset > start ? 0 : -1;
}

static inline int expose_rung17b_json_value(
        struct expose_rung17b_json_parser *parser) {
    uint8_t first;

    expose_rung17b_json_space(parser);
    if (parser->offset >= parser->length ||
            ++parser->nodes > EXPOSE_RUNG17B_JSON_NODE_MAX)
        return -1;
    first = parser->bytes[parser->offset];
    if (first == '"') return expose_rung17b_json_string(parser, NULL, 0u);
    if (first == '{' || first == '[') {
        uint8_t close = first == '{' ? '}' : ']';
        int object = first == '{';

        if (++parser->depth > EXPOSE_RUNG17B_JSON_DEPTH_MAX) return -1;
        parser->offset++;
        expose_rung17b_json_space(parser);
        if (parser->offset < parser->length &&
                parser->bytes[parser->offset] == close) {
            parser->offset++;
            parser->depth--;
            return 0;
        }
        for (;;) {
            if (object) {
                if (expose_rung17b_json_string(parser, NULL, 0u) != 0)
                    return -1;
                expose_rung17b_json_space(parser);
                if (parser->offset >= parser->length ||
                        parser->bytes[parser->offset++] != ':')
                    return -1;
            }
            if (expose_rung17b_json_value(parser) != 0) return -1;
            expose_rung17b_json_space(parser);
            if (parser->offset >= parser->length) return -1;
            if (parser->bytes[parser->offset] == close) {
                parser->offset++;
                parser->depth--;
                return 0;
            }
            if (parser->bytes[parser->offset++] != ',') return -1;
            expose_rung17b_json_space(parser);
        }
    }
    if (first == 't' && parser->length - parser->offset >= 4u &&
            memcmp(parser->bytes + parser->offset, "true", 4u) == 0) {
        parser->offset += 4u;
        return 0;
    }
    if (first == 'f' && parser->length - parser->offset >= 5u &&
            memcmp(parser->bytes + parser->offset, "false", 5u) == 0) {
        parser->offset += 5u;
        return 0;
    }
    if (first == 'n' && parser->length - parser->offset >= 4u &&
            memcmp(parser->bytes + parser->offset, "null", 4u) == 0) {
        parser->offset += 4u;
        return 0;
    }
    return expose_rung17b_json_number(parser);
}

static inline int expose_rung17b_json_exact_args(const uint8_t *body,
        size_t body_length, const char *expected_phase,
        const char *expected_nonce) {
    struct expose_rung17b_json_parser parser = {
        .bytes = body,
        .length = body_length,
    };
    unsigned int args_seen = 0;

    if (body == NULL || body_length == 0u || body_length > 4096u ||
            expected_phase == NULL || expected_nonce == NULL ||
            strlen(expected_phase) > 48u || strlen(expected_nonce) != 64u)
        return -1;
    expose_rung17b_json_space(&parser);
    if (parser.offset >= parser.length || parser.bytes[parser.offset++] != '{')
        return -1;
    parser.depth = 1u;
    expose_rung17b_json_space(&parser);
    if (parser.offset < parser.length && parser.bytes[parser.offset] == '}')
        return -1;
    for (;;) {
        char key[64];

        if (++parser.nodes > EXPOSE_RUNG17B_JSON_NODE_MAX ||
                expose_rung17b_json_string(&parser, key, sizeof(key)) != 0)
            return -1;
        expose_rung17b_json_space(&parser);
        if (parser.offset >= parser.length ||
                parser.bytes[parser.offset++] != ':')
            return -1;
        expose_rung17b_json_space(&parser);
        if (strcmp(key, "args") == 0) {
            unsigned int phase_seen = 0;
            unsigned int nonce_seen = 0;

            if (args_seen++ != 0u || parser.offset >= parser.length ||
                    parser.bytes[parser.offset++] != '{')
                return -1;
            expose_rung17b_json_space(&parser);
            if (parser.offset < parser.length &&
                    parser.bytes[parser.offset] == '}')
                return -1;
            for (;;) {
                char member[64];
                char value[96];

                if (++parser.nodes > EXPOSE_RUNG17B_JSON_NODE_MAX ||
                        expose_rung17b_json_string(&parser, member,
                            sizeof(member)) != 0)
                    return -1;
                expose_rung17b_json_space(&parser);
                if (parser.offset >= parser.length ||
                        parser.bytes[parser.offset++] != ':')
                    return -1;
                expose_rung17b_json_space(&parser);
                if (expose_rung17b_json_string(&parser, value,
                        sizeof(value)) != 0)
                    return -1;
                if (strcmp(member, "expose_rung17_phase") == 0) {
                    if (phase_seen++ != 0u ||
                            strcmp(value, expected_phase) != 0)
                        return -1;
                } else if (strcmp(member, "expose_rung17_nonce") == 0) {
                    if (nonce_seen++ != 0u ||
                            strcmp(value, expected_nonce) != 0)
                        return -1;
                } else {
                    return -1;
                }
                expose_rung17b_json_space(&parser);
                if (parser.offset >= parser.length) return -1;
                if (parser.bytes[parser.offset] == '}') {
                    parser.offset++;
                    break;
                }
                if (parser.bytes[parser.offset++] != ',') return -1;
                expose_rung17b_json_space(&parser);
            }
            if (phase_seen != 1u || nonce_seen != 1u) return -1;
        } else if (expose_rung17b_json_value(&parser) != 0) {
            return -1;
        }
        expose_rung17b_json_space(&parser);
        if (parser.offset >= parser.length) return -1;
        if (parser.bytes[parser.offset] == '}') {
            parser.offset++;
            break;
        }
        if (parser.bytes[parser.offset++] != ',') return -1;
        expose_rung17b_json_space(&parser);
    }
    parser.depth = 0u;
    expose_rung17b_json_space(&parser);
    return args_seen == 1u && parser.offset == parser.length ? 0 : -1;
}

#endif
