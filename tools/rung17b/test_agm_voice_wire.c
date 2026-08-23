#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "../../src/phase0/nothing-builtin-init/payload/expose-agm-voice-wire.h"

#define TEST_VSID UINT32_C(0x11c05000)

static void test_exact_parameters(void)
{
    static const uint8_t expected_vsid[] = {
        0x04,0x00,0x00,0x00, 0xbc,0x11,0x00,0x08,
        0x04,0x00,0x00,0x00, 0x00,0x00,0x00,0x00,
        0x00,0x50,0xc0,0x11, 0x00,0x00,0x00,0x00,
    };
    static const uint8_t expected_channels[] = {
        0x04,0x00,0x00,0x00, 0x10,0x13,0x00,0x08,
        0x08,0x00,0x00,0x00, 0x00,0x00,0x00,0x00,
        0x00,0x50,0xc0,0x11, 0x02,0x00,0x00,0x00,
    };
    static const uint8_t expected_cal[] = {
        0x04,0x00,0x00,0x00, 0x6b,0x11,0x00,0x08,
        0x20,0x00,0x00,0x00, 0x00,0x00,0x00,0x00,
        0x00,0x50,0xc0,0x11, 0x03,0x00,0x00,0x00,
        0x66,0x11,0x00,0x08, 0x04,0x00,0x00,0x00,
        0xb6,0x11,0x00,0x08, 0x00,0x00,0x00,0x00,
        0x67,0x11,0x00,0x08, 0x00,0x00,0x00,0x00,
    };
    static const uint8_t expected_mfc[] = {
        0x78,0x56,0x34,0x12, 0x24,0x10,0x00,0x08,
        0x0c,0x00,0x00,0x00, 0x00,0x00,0x00,0x00,
        0x80,0xbb,0x00,0x00, 0x20,0x00,0x02,0x00,
        0x01,0x00,0x02,0x00, 0x00,0x00,0x00,0x00,
    };
    uint8_t payload[64];
    size_t length = 0;

    assert(expose_agm_voice_pack_vsid(payload, sizeof(payload),
        TEST_VSID, &length) == 0);
    assert(length == sizeof(expected_vsid));
    assert(memcmp(payload, expected_vsid, length) == 0);

    assert(expose_agm_voice_pack_tx_channels(payload, sizeof(payload),
        TEST_VSID, 2u, &length) == 0);
    assert(length == sizeof(expected_channels));
    assert(memcmp(payload, expected_channels, length) == 0);

    assert(expose_agm_voice_pack_calibration(payload, sizeof(payload),
        TEST_VSID, 4u, &length) == 0);
    assert(length == sizeof(expected_cal));
    assert(memcmp(payload, expected_cal, length) == 0);

    assert(expose_agm_voice_pack_stereo_mfc(payload, sizeof(payload),
        0x12345678u, 48000u, 32u, &length) == 0);
    assert(length == sizeof(expected_mfc));
    assert(memcmp(payload, expected_mfc, length) == 0);
}

static void test_tag_list(void)
{
    uint8_t tags[36] = {0};
    uint32_t count = 0;
    uint32_t miid = 0;

    expose_agm_voice_put_le32(tags, 2u);
    expose_agm_voice_put_le32(tags + 4u,
        EXPOSE_AGM_VOICE_TAG_DEVICE_PP_MFC);
    expose_agm_voice_put_le32(tags + 8u, 1u);
    expose_agm_voice_put_le32(tags + 12u, 0x11111111u);
    expose_agm_voice_put_le32(tags + 16u, 0x22222222u);
    expose_agm_voice_put_le32(tags + 20u,
        EXPOSE_AGM_VOICE_TAG_PSPD_MFC);
    expose_agm_voice_put_le32(tags + 24u, 1u);
    expose_agm_voice_put_le32(tags + 28u, 0x33333333u);
    expose_agm_voice_put_le32(tags + 32u, 0x44444444u);

    assert(expose_agm_voice_validate_tag_list(tags, sizeof(tags), &count) == 0);
    assert(count == 2u);
    assert(expose_agm_voice_find_single_miid(tags, sizeof(tags),
        EXPOSE_AGM_VOICE_TAG_DEVICE_PP_MFC, &miid) == 0);
    assert(miid == 0x22222222u);
    assert(expose_agm_voice_find_single_miid(tags, sizeof(tags),
        EXPOSE_AGM_VOICE_TAG_SIDETONE_MFC, &miid) == 1);

    assert(expose_agm_voice_validate_tag_list(tags, sizeof(tags) - 1u,
        &count) == -1);
    expose_agm_voice_put_le32(tags + 8u, UINT32_MAX);
    assert(expose_agm_voice_validate_tag_list(tags, sizeof(tags), &count) == -1);
}

static void test_ambiguous_tag(void)
{
    uint8_t tags[28] = {0};
    uint32_t miid = 0;

    expose_agm_voice_put_le32(tags, 1u);
    expose_agm_voice_put_le32(tags + 4u,
        EXPOSE_AGM_VOICE_TAG_DEVICE_PP_MFC);
    expose_agm_voice_put_le32(tags + 8u, 2u);
    expose_agm_voice_put_le32(tags + 12u, 1u);
    expose_agm_voice_put_le32(tags + 16u, 2u);
    expose_agm_voice_put_le32(tags + 20u, 3u);
    expose_agm_voice_put_le32(tags + 24u, 4u);
    assert(expose_agm_voice_find_single_miid(tags, sizeof(tags),
        EXPOSE_AGM_VOICE_TAG_DEVICE_PP_MFC, &miid) == -1);
}

static void test_speaker_protection_rejection(void)
{
    static const uint32_t forbidden_tags[] = {
        EXPOSE_AGM_VOICE_TAG_VI,
        EXPOSE_AGM_VOICE_TAG_SPEAKER_PROTECTION,
        EXPOSE_AGM_VOICE_TAG_CPS,
        EXPOSE_AGM_VOICE_TAG_VI2,
        EXPOSE_AGM_VOICE_TAG_SPEAKER_PROTECTION2,
        EXPOSE_AGM_VOICE_TAG_CPS2,
    };
    struct expose_agm_voice_protection_violation violation;
    uint8_t tags[20] = {0};

    for (size_t index = 0; index < sizeof(forbidden_tags) /
            sizeof(forbidden_tags[0]); index++) {
        memset(tags, 0, sizeof(tags));
        expose_agm_voice_put_le32(tags, 1u);
        expose_agm_voice_put_le32(tags + 4u, forbidden_tags[index]);
        expose_agm_voice_put_le32(tags + 8u, 0u);
        assert(expose_agm_voice_find_protection_violation(tags, 12u,
            &violation) == 1);
        assert(violation.reason ==
            EXPOSE_AGM_VOICE_PROTECTION_REASON_TAG);
        assert(violation.tag == forbidden_tags[index]);
        assert(violation.module_count == 0u);
    }

    memset(tags, 0, sizeof(tags));
    expose_agm_voice_put_le32(tags, 1u);
    expose_agm_voice_put_le32(tags + 4u, 0x12345678u);
    expose_agm_voice_put_le32(tags + 8u, 1u);
    expose_agm_voice_put_le32(tags + 12u,
        EXPOSE_AGM_VOICE_MODULE_SPEAKER_PROTECTION_V7_VI);
    expose_agm_voice_put_le32(tags + 16u, 0x11223344u);
    assert(expose_agm_voice_find_protection_violation(tags, sizeof(tags),
        &violation) == 1);
    assert(violation.reason ==
        EXPOSE_AGM_VOICE_PROTECTION_REASON_MODULE);
    assert(violation.module_id ==
        EXPOSE_AGM_VOICE_MODULE_SPEAKER_PROTECTION_V7_VI);
    assert(violation.module_iid == 0x11223344u);

    expose_agm_voice_put_le32(tags + 12u, 0x01020304u);
    assert(expose_agm_voice_find_protection_violation(tags, sizeof(tags),
        &violation) == 0);
    assert(expose_agm_voice_find_protection_violation(tags,
        sizeof(tags) - 1u, &violation) == -1);
}

int main(void)
{
    test_exact_parameters();
    test_tag_list();
    test_ambiguous_tag();
    test_speaker_protection_rejection();
    puts("agm voice wire tests: PASS");
    return 0;
}
