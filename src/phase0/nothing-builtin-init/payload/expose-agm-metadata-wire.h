#ifndef EXPOSE_AGM_METADATA_WIRE_H
#define EXPOSE_AGM_METADATA_WIRE_H

#include <stddef.h>
#include <stdint.h>

/* AudioReach graph metadata is a little-endian, length-implied wire format:
 *   u32 graph_count; graph KVs; u32 calibration_count; calibration KVs;
 *   u32 property_id; u32 property_value_count; property values.
 * Keep this packer independent of AGM/PAL headers so malformed and overflow
 * cases can be tested on the host.
 * @ref LLP 0157#17b-phone-call — native call audio authors the exact voice
 * graph rather than importing Android PAL or a vendor userspace island. */

struct expose_agm_metadata_kv {
    uint32_t key;
    uint32_t value;
};

static void expose_agm_metadata_put_le32(uint8_t *out, uint32_t value)
{
    out[0] = (uint8_t)value;
    out[1] = (uint8_t)(value >> 8);
    out[2] = (uint8_t)(value >> 16);
    out[3] = (uint8_t)(value >> 24);
}

static int expose_agm_metadata_size(size_t graph_count,
        size_t calibration_count, size_t property_value_count,
        size_t *size_out)
{
    size_t word_count;

    if (size_out == NULL || graph_count > UINT32_MAX ||
            calibration_count > UINT32_MAX ||
            property_value_count > UINT32_MAX)
        return -1;
    if (graph_count > (SIZE_MAX - 4u) / 2u) return -1;
    word_count = 4u + graph_count * 2u;
    if (calibration_count > (SIZE_MAX - word_count) / 2u) return -1;
    word_count += calibration_count * 2u;
    if (property_value_count > SIZE_MAX - word_count) return -1;
    word_count += property_value_count;
    if (word_count > SIZE_MAX / 4u) return -1;
    *size_out = word_count * 4u;
    return 0;
}

static int expose_agm_metadata_pack(uint8_t *out, size_t capacity,
        const struct expose_agm_metadata_kv *graph, size_t graph_count,
        const struct expose_agm_metadata_kv *calibration,
        size_t calibration_count, uint32_t property_id,
        const uint32_t *property_values, size_t property_value_count,
        size_t *length_out)
{
    size_t required;
    size_t offset = 0;
    size_t index;

    if (out == NULL || length_out == NULL ||
            (graph_count != 0 && graph == NULL) ||
            (calibration_count != 0 && calibration == NULL) ||
            (property_value_count != 0 && property_values == NULL) ||
            expose_agm_metadata_size(graph_count, calibration_count,
                property_value_count, &required) != 0 ||
            required > capacity)
        return -1;

#define EXPOSE_AGM_METADATA_APPEND(value) do { \
    expose_agm_metadata_put_le32(out + offset, (uint32_t)(value)); \
    offset += 4u; \
} while (0)

    EXPOSE_AGM_METADATA_APPEND(graph_count);
    for (index = 0; index < graph_count; index++) {
        EXPOSE_AGM_METADATA_APPEND(graph[index].key);
        EXPOSE_AGM_METADATA_APPEND(graph[index].value);
    }
    EXPOSE_AGM_METADATA_APPEND(calibration_count);
    for (index = 0; index < calibration_count; index++) {
        EXPOSE_AGM_METADATA_APPEND(calibration[index].key);
        EXPOSE_AGM_METADATA_APPEND(calibration[index].value);
    }
    EXPOSE_AGM_METADATA_APPEND(property_id);
    EXPOSE_AGM_METADATA_APPEND(property_value_count);
    for (index = 0; index < property_value_count; index++)
        EXPOSE_AGM_METADATA_APPEND(property_values[index]);

#undef EXPOSE_AGM_METADATA_APPEND

    if (offset != required) return -1;
    *length_out = required;
    return 0;
}

#endif
