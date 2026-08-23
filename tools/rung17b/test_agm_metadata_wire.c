#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "../../src/phase0/nothing-builtin-init/payload/expose-agm-metadata-wire.h"

#define CHECK(condition) do { \
    if (!(condition)) { \
        fprintf(stderr, "CHECK failed at %s:%d: %s\n", __FILE__, __LINE__, \
            #condition); \
        return 1; \
    } \
} while (0)

static int test_exact_voice_vectors(void)
{
    static const struct expose_agm_metadata_kv rx_graph[] = {
        { 0xa1000000u, 0xa1000010u },
        { 0xb3000000u, 0xb3000001u },
        { 0xaf000000u, 0xaf000001u },
    };
    static const uint32_t stream_property[] = { 1u };
    static const uint8_t expected[] = {
        0x03,0x00,0x00,0x00,
        0x00,0x00,0x00,0xa1, 0x10,0x00,0x00,0xa1,
        0x00,0x00,0x00,0xb3, 0x01,0x00,0x00,0xb3,
        0x00,0x00,0x00,0xaf, 0x01,0x00,0x00,0xaf,
        0x00,0x00,0x00,0x00,
        0x10,0x00,0x00,0x08,
        0x01,0x00,0x00,0x00,
        0x01,0x00,0x00,0x00,
    };
    uint8_t packed[64];
    size_t length = 0;

    CHECK(expose_agm_metadata_pack(packed, sizeof(packed), rx_graph,
        sizeof(rx_graph) / sizeof(rx_graph[0]), NULL, 0, 0x08000010u,
        stream_property, 1, &length) == 0);
    CHECK(length == 44u);
    CHECK(length == sizeof(expected));
    CHECK(memcmp(packed, expected, sizeof(expected)) == 0);
    return 0;
}

static int test_lengths_and_rejections(void)
{
    static const struct expose_agm_metadata_kv graph[] = {
        { 1u, 2u }, { 3u, 4u }, { 5u, 6u }, { 7u, 8u }, { 9u, 10u },
    };
    static const struct expose_agm_metadata_kv calibration[] = {
        { 11u, 12u },
    };
    static const uint32_t stream_property[] = { 1u };
    static const uint32_t device_property[] = { 2u, 5u };
    uint8_t packed[128];
    size_t size = 0;
    size_t length = 0;

    CHECK(expose_agm_metadata_size(3, 0, 1, &size) == 0 && size == 44u);
    CHECK(expose_agm_metadata_size(2, 0, 1, &size) == 0 && size == 36u);
    CHECK(expose_agm_metadata_size(1, 1, 2, &size) == 0 && size == 40u);
    CHECK(expose_agm_metadata_size(1, 0, 2, &size) == 0 && size == 32u);
    CHECK(expose_agm_metadata_size(5, 0, 1, &size) == 0 && size == 60u);
    CHECK(expose_agm_metadata_pack(packed, 39, graph, 1, calibration, 1,
        0x08000010u, device_property, 2, &length) != 0);
    CHECK(expose_agm_metadata_pack(packed, sizeof(packed), NULL, 1, NULL, 0,
        0x08000010u, stream_property, 1, &length) != 0);
    CHECK(expose_agm_metadata_pack(packed, sizeof(packed), graph, 1, NULL, 0,
        0x08000010u, NULL, 1, &length) != 0);
    CHECK(expose_agm_metadata_size(SIZE_MAX, 0, 0, &size) != 0);
    return 0;
}

int main(void)
{
    CHECK(test_exact_voice_vectors() == 0);
    CHECK(test_lengths_and_rejections() == 0);
    puts("agm_metadata_wire_tests=PASS");
    return 0;
}
