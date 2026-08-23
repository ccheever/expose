#ifndef EXPOSE_AGM_VOICE_WIRE_H
#define EXPOSE_AGM_VOICE_WIRE_H

#include <stddef.h>
#include <stdint.h>

/* Wire helpers for the open AudioReach voice parameters used by rung 17b.
 * Keep this header independent of AGM/PAL headers so its bounds checks and
 * exact little-endian payloads can be exercised by host sanitizers.
 *
 * @ref LLP 0157#17b-phone-call — the native call-audio graph must carry both
 * directions of an actually connected call; a merely running PCM is not
 * sufficient.
 */

#define EXPOSE_AGM_VOICE_VCPM_MIID 0x00000004u
#define EXPOSE_AGM_VOICE_VSID_PARAM 0x080011bcu
#define EXPOSE_AGM_VOICE_CAL_KEYS_PARAM 0x0800116bu
#define EXPOSE_AGM_VOICE_TX_CHANNEL_PARAM 0x08001310u
#define EXPOSE_AGM_VOICE_MFC_PARAM 0x08001024u
#define EXPOSE_AGM_VOICE_CAL_VOLUME_KEY 0x08001166u
#define EXPOSE_AGM_VOICE_CAL_BOOST_KEY 0x080011b6u
#define EXPOSE_AGM_VOICE_CAL_BWE_KEY 0x08001167u

#define EXPOSE_AGM_VOICE_TAG_PSPD_MFC 0xc0000019u
#define EXPOSE_AGM_VOICE_TAG_DEVICE_PP_MFC 0xc0000011u
#define EXPOSE_AGM_VOICE_TAG_SIDETONE_MFC 0xc000004au

/* Public speaker-protection/VI/CPS topology identifiers. The current Expose
 * service has no validated AW882xx protection owner, so encountering any of
 * these is a hard pre-start failure, including a tag with zero modules. */
#define EXPOSE_AGM_VOICE_TAG_VI 0xc0000028u
#define EXPOSE_AGM_VOICE_TAG_SPEAKER_PROTECTION 0xc0000029u
#define EXPOSE_AGM_VOICE_TAG_CPS 0xc0000044u
#define EXPOSE_AGM_VOICE_TAG_VI2 0xc0000047u
#define EXPOSE_AGM_VOICE_TAG_SPEAKER_PROTECTION2 0xc0000048u
#define EXPOSE_AGM_VOICE_TAG_CPS2 0xc0000049u
#define EXPOSE_AGM_VOICE_MODULE_SPEAKER_PROTECTION_V7 0x0701000fu
#define EXPOSE_AGM_VOICE_MODULE_SPEAKER_PROTECTION_V7_VI 0x0702c003u

#define EXPOSE_AGM_VOICE_CHANNEL_LEFT 1u
#define EXPOSE_AGM_VOICE_CHANNEL_RIGHT 2u

static inline uint16_t expose_agm_voice_get_le16(const uint8_t *source)
{
    return (uint16_t)source[0] | ((uint16_t)source[1] << 8);
}

static inline uint32_t expose_agm_voice_get_le32(const uint8_t *source)
{
    return (uint32_t)source[0] | ((uint32_t)source[1] << 8) |
        ((uint32_t)source[2] << 16) | ((uint32_t)source[3] << 24);
}

static inline void expose_agm_voice_put_le16(uint8_t *destination,
        uint16_t value)
{
    destination[0] = (uint8_t)value;
    destination[1] = (uint8_t)(value >> 8);
}

static inline void expose_agm_voice_put_le32(uint8_t *destination,
        uint32_t value)
{
    destination[0] = (uint8_t)value;
    destination[1] = (uint8_t)(value >> 8);
    destination[2] = (uint8_t)(value >> 16);
    destination[3] = (uint8_t)(value >> 24);
}

static inline int expose_agm_voice_put_header(uint8_t *payload,
        size_t capacity, uint32_t miid, uint32_t parameter,
        uint32_t parameter_size)
{
    if (payload == NULL || capacity < 16u) return -1;
    expose_agm_voice_put_le32(payload, miid);
    expose_agm_voice_put_le32(payload + 4u, parameter);
    expose_agm_voice_put_le32(payload + 8u, parameter_size);
    expose_agm_voice_put_le32(payload + 12u, 0u);
    return 0;
}

static inline int expose_agm_voice_pack_vsid(uint8_t *payload,
        size_t capacity, uint32_t vsid, size_t *length)
{
    if (payload == NULL || length == NULL || capacity < 24u) return -1;
    for (size_t index = 0; index < 24u; index++) payload[index] = 0;
    if (expose_agm_voice_put_header(payload, capacity,
            EXPOSE_AGM_VOICE_VCPM_MIID, EXPOSE_AGM_VOICE_VSID_PARAM,
            4u) != 0) return -1;
    expose_agm_voice_put_le32(payload + 16u, vsid);
    *length = 24u;
    return 0;
}

static inline int expose_agm_voice_pack_tx_channels(uint8_t *payload,
        size_t capacity, uint32_t vsid, uint32_t channels, size_t *length)
{
    if (payload == NULL || length == NULL || channels == 0u ||
            capacity < 24u) return -1;
    for (size_t index = 0; index < 24u; index++) payload[index] = 0;
    if (expose_agm_voice_put_header(payload, capacity,
            EXPOSE_AGM_VOICE_VCPM_MIID,
            EXPOSE_AGM_VOICE_TX_CHANNEL_PARAM, 8u) != 0) return -1;
    expose_agm_voice_put_le32(payload + 16u, vsid);
    expose_agm_voice_put_le32(payload + 20u, channels);
    *length = 24u;
    return 0;
}

static inline int expose_agm_voice_pack_calibration(uint8_t *payload,
        size_t capacity, uint32_t vsid, uint32_t volume_index,
        size_t *length)
{
    if (payload == NULL || length == NULL || capacity < 48u) return -1;
    for (size_t index = 0; index < 48u; index++) payload[index] = 0;
    if (expose_agm_voice_put_header(payload, capacity,
            EXPOSE_AGM_VOICE_VCPM_MIID, EXPOSE_AGM_VOICE_CAL_KEYS_PARAM,
            32u) != 0) return -1;
    expose_agm_voice_put_le32(payload + 16u, vsid);
    expose_agm_voice_put_le32(payload + 20u, 3u);
    expose_agm_voice_put_le32(payload + 24u,
        EXPOSE_AGM_VOICE_CAL_VOLUME_KEY);
    expose_agm_voice_put_le32(payload + 28u, volume_index);
    expose_agm_voice_put_le32(payload + 32u,
        EXPOSE_AGM_VOICE_CAL_BOOST_KEY);
    expose_agm_voice_put_le32(payload + 36u, 0u);
    expose_agm_voice_put_le32(payload + 40u,
        EXPOSE_AGM_VOICE_CAL_BWE_KEY);
    expose_agm_voice_put_le32(payload + 44u, 0u);
    *length = 48u;
    return 0;
}

static inline int expose_agm_voice_pack_stereo_mfc(uint8_t *payload,
        size_t capacity, uint32_t miid, uint32_t sample_rate,
        uint16_t bit_width, size_t *length)
{
    if (payload == NULL || length == NULL || miid == 0u ||
            sample_rate == 0u || bit_width == 0u || capacity < 32u)
        return -1;
    for (size_t index = 0; index < 32u; index++) payload[index] = 0;
    if (expose_agm_voice_put_header(payload, capacity, miid,
            EXPOSE_AGM_VOICE_MFC_PARAM, 12u) != 0) return -1;
    expose_agm_voice_put_le32(payload + 16u, sample_rate);
    expose_agm_voice_put_le16(payload + 20u, bit_width);
    expose_agm_voice_put_le16(payload + 22u, 2u);
    expose_agm_voice_put_le16(payload + 24u,
        EXPOSE_AGM_VOICE_CHANNEL_LEFT);
    expose_agm_voice_put_le16(payload + 26u,
        EXPOSE_AGM_VOICE_CHANNEL_RIGHT);
    *length = 32u;
    return 0;
}

/* Validate the complete variable-length AGM tag list. The reported byte size
 * is exact, so trailing bytes are rejected instead of silently ignored. */
static inline int expose_agm_voice_validate_tag_list(const uint8_t *payload,
        size_t length, uint32_t *tag_count)
{
    uint32_t count;
    size_t offset = 4u;

    if (payload == NULL || tag_count == NULL || length < 4u) return -1;
    count = expose_agm_voice_get_le32(payload);
    if ((size_t)count > (length - 4u) / 8u) return -1;
    for (uint32_t index = 0; index < count; index++) {
        uint32_t modules;
        size_t module_bytes;

        if (offset > length || length - offset < 8u) return -1;
        modules = expose_agm_voice_get_le32(payload + offset + 4u);
        offset += 8u;
        if ((size_t)modules > (length - offset) / 8u) return -1;
        module_bytes = (size_t)modules * 8u;
        offset += module_bytes;
    }
    if (offset != length) return -1;
    *tag_count = count;
    return 0;
}

/* Return 0 for one unambiguous MIID, 1 when the tag is absent, and -1 for a
 * malformed, duplicate, empty, or multi-module match. Voice graph parameters
 * must never be sent to a guessed module instance. */
static inline int expose_agm_voice_find_single_miid(const uint8_t *payload,
        size_t length, uint32_t wanted_tag, uint32_t *miid)
{
    uint32_t count;
    uint32_t matches = 0;
    uint32_t selected = 0;
    size_t offset = 4u;

    if (miid == NULL || expose_agm_voice_validate_tag_list(payload, length,
            &count) != 0) return -1;
    for (uint32_t index = 0; index < count; index++) {
        uint32_t tag = expose_agm_voice_get_le32(payload + offset);
        uint32_t modules = expose_agm_voice_get_le32(payload + offset + 4u);

        offset += 8u;
        if (tag == wanted_tag) {
            matches++;
            if (modules != 1u) return -1;
            selected = expose_agm_voice_get_le32(payload + offset + 4u);
            if (selected == 0u) return -1;
        }
        offset += (size_t)modules * 8u;
    }
    if (matches == 0u) return 1;
    if (matches != 1u) return -1;
    *miid = selected;
    return 0;
}

struct expose_agm_voice_protection_violation {
    uint32_t tag;
    uint32_t module_count;
    uint32_t module_id;
    uint32_t module_iid;
    uint32_t reason;
};

#define EXPOSE_AGM_VOICE_PROTECTION_REASON_TAG 1u
#define EXPOSE_AGM_VOICE_PROTECTION_REASON_MODULE 2u

static inline int expose_agm_voice_is_protection_tag(uint32_t tag)
{
    return tag == EXPOSE_AGM_VOICE_TAG_VI ||
        tag == EXPOSE_AGM_VOICE_TAG_SPEAKER_PROTECTION ||
        tag == EXPOSE_AGM_VOICE_TAG_CPS ||
        tag == EXPOSE_AGM_VOICE_TAG_VI2 ||
        tag == EXPOSE_AGM_VOICE_TAG_SPEAKER_PROTECTION2 ||
        tag == EXPOSE_AGM_VOICE_TAG_CPS2;
}

/* Return 0 for a validated graph without known protection machinery, 1 for a
 * protection violation, and -1 for malformed input. Tags and module IDs are
 * both checked because topology selection and calibration are independent. */
static inline int expose_agm_voice_find_protection_violation(
        const uint8_t *payload, size_t length,
        struct expose_agm_voice_protection_violation *violation)
{
    uint32_t count;
    size_t offset = 4u;

    if (violation == NULL) return -1;
    violation->tag = 0u;
    violation->module_count = 0u;
    violation->module_id = 0u;
    violation->module_iid = 0u;
    violation->reason = 0u;
    if (expose_agm_voice_validate_tag_list(payload, length, &count) != 0)
        return -1;
    for (uint32_t index = 0; index < count; index++) {
        uint32_t tag = expose_agm_voice_get_le32(payload + offset);
        uint32_t modules = expose_agm_voice_get_le32(payload + offset + 4u);
        size_t modules_offset = offset + 8u;

        if (expose_agm_voice_is_protection_tag(tag)) {
            violation->tag = tag;
            violation->module_count = modules;
            violation->reason = EXPOSE_AGM_VOICE_PROTECTION_REASON_TAG;
            if (modules != 0u) {
                violation->module_id = expose_agm_voice_get_le32(
                    payload + modules_offset);
                violation->module_iid = expose_agm_voice_get_le32(
                    payload + modules_offset + 4u);
            }
            return 1;
        }
        for (uint32_t module = 0; module < modules; module++) {
            uint32_t module_id = expose_agm_voice_get_le32(payload +
                modules_offset + (size_t)module * 8u);

            if (module_id ==
                        EXPOSE_AGM_VOICE_MODULE_SPEAKER_PROTECTION_V7 ||
                    module_id ==
                        EXPOSE_AGM_VOICE_MODULE_SPEAKER_PROTECTION_V7_VI) {
                violation->tag = tag;
                violation->module_count = modules;
                violation->module_id = module_id;
                violation->module_iid = expose_agm_voice_get_le32(payload +
                    modules_offset + (size_t)module * 8u + 4u);
                violation->reason =
                    EXPOSE_AGM_VOICE_PROTECTION_REASON_MODULE;
                return 1;
            }
        }
        offset = modules_offset + (size_t)modules * 8u;
    }
    return 0;
}

#endif
