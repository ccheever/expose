#include "stock_kmi_sha256.h"

#include <string.h>

static uint32_t rotate_right(uint32_t value, unsigned int count) {
    return (value >> count) | (value << (32U - count));
}

static uint32_t load_be32(const unsigned char *input) {
    return ((uint32_t)input[0] << 24) |
        ((uint32_t)input[1] << 16) |
        ((uint32_t)input[2] << 8) |
        (uint32_t)input[3];
}

static void store_be32(unsigned char *output, uint32_t value) {
    output[0] = (unsigned char)(value >> 24);
    output[1] = (unsigned char)(value >> 16);
    output[2] = (unsigned char)(value >> 8);
    output[3] = (unsigned char)value;
}

static void stock_kmi_sha256_transform(
        struct stock_kmi_sha256 *context,
        const unsigned char block[64]) {
    static const uint32_t round_constant[64] = {
        0x428a2f98U, 0x71374491U, 0xb5c0fbcfU, 0xe9b5dba5U,
        0x3956c25bU, 0x59f111f1U, 0x923f82a4U, 0xab1c5ed5U,
        0xd807aa98U, 0x12835b01U, 0x243185beU, 0x550c7dc3U,
        0x72be5d74U, 0x80deb1feU, 0x9bdc06a7U, 0xc19bf174U,
        0xe49b69c1U, 0xefbe4786U, 0x0fc19dc6U, 0x240ca1ccU,
        0x2de92c6fU, 0x4a7484aaU, 0x5cb0a9dcU, 0x76f988daU,
        0x983e5152U, 0xa831c66dU, 0xb00327c8U, 0xbf597fc7U,
        0xc6e00bf3U, 0xd5a79147U, 0x06ca6351U, 0x14292967U,
        0x27b70a85U, 0x2e1b2138U, 0x4d2c6dfcU, 0x53380d13U,
        0x650a7354U, 0x766a0abbU, 0x81c2c92eU, 0x92722c85U,
        0xa2bfe8a1U, 0xa81a664bU, 0xc24b8b70U, 0xc76c51a3U,
        0xd192e819U, 0xd6990624U, 0xf40e3585U, 0x106aa070U,
        0x19a4c116U, 0x1e376c08U, 0x2748774cU, 0x34b0bcb5U,
        0x391c0cb3U, 0x4ed8aa4aU, 0x5b9cca4fU, 0x682e6ff3U,
        0x748f82eeU, 0x78a5636fU, 0x84c87814U, 0x8cc70208U,
        0x90befffaU, 0xa4506cebU, 0xbef9a3f7U, 0xc67178f2U
    };
    uint32_t schedule[64];
    uint32_t a;
    uint32_t b;
    uint32_t c;
    uint32_t d;
    uint32_t e;
    uint32_t f;
    uint32_t g;
    uint32_t h;
    size_t i;

    for (i = 0; i < 16; i++) {
        schedule[i] = load_be32(block + i * 4);
    }
    for (i = 16; i < 64; i++) {
        uint32_t s0 = rotate_right(schedule[i - 15], 7) ^
            rotate_right(schedule[i - 15], 18) ^
            (schedule[i - 15] >> 3);
        uint32_t s1 = rotate_right(schedule[i - 2], 17) ^
            rotate_right(schedule[i - 2], 19) ^
            (schedule[i - 2] >> 10);
        schedule[i] = schedule[i - 16] + s0 + schedule[i - 7] + s1;
    }

    a = context->state[0];
    b = context->state[1];
    c = context->state[2];
    d = context->state[3];
    e = context->state[4];
    f = context->state[5];
    g = context->state[6];
    h = context->state[7];

    for (i = 0; i < 64; i++) {
        uint32_t sum1 = rotate_right(e, 6) ^ rotate_right(e, 11) ^
            rotate_right(e, 25);
        uint32_t choice = (e & f) ^ ((~e) & g);
        uint32_t temporary1 =
            h + sum1 + choice + round_constant[i] + schedule[i];
        uint32_t sum0 = rotate_right(a, 2) ^ rotate_right(a, 13) ^
            rotate_right(a, 22);
        uint32_t majority = (a & b) ^ (a & c) ^ (b & c);
        uint32_t temporary2 = sum0 + majority;

        h = g;
        g = f;
        f = e;
        e = d + temporary1;
        d = c;
        c = b;
        b = a;
        a = temporary1 + temporary2;
    }

    context->state[0] += a;
    context->state[1] += b;
    context->state[2] += c;
    context->state[3] += d;
    context->state[4] += e;
    context->state[5] += f;
    context->state[6] += g;
    context->state[7] += h;
}

void stock_kmi_sha256_init(struct stock_kmi_sha256 *context) {
    context->state[0] = 0x6a09e667U;
    context->state[1] = 0xbb67ae85U;
    context->state[2] = 0x3c6ef372U;
    context->state[3] = 0xa54ff53aU;
    context->state[4] = 0x510e527fU;
    context->state[5] = 0x9b05688cU;
    context->state[6] = 0x1f83d9abU;
    context->state[7] = 0x5be0cd19U;
    context->total_bytes = 0;
    context->block_bytes = 0;
}

void stock_kmi_sha256_update(
        struct stock_kmi_sha256 *context,
        const void *data,
        size_t length) {
    const unsigned char *cursor = (const unsigned char *)data;

    context->total_bytes += length;
    while (length > 0) {
        size_t available = sizeof(context->block) - context->block_bytes;
        size_t take = length < available ? length : available;

        memcpy(context->block + context->block_bytes, cursor, take);
        context->block_bytes += take;
        cursor += take;
        length -= take;

        if (context->block_bytes == sizeof(context->block)) {
            stock_kmi_sha256_transform(context, context->block);
            context->block_bytes = 0;
        }
    }
}

void stock_kmi_sha256_final(
        struct stock_kmi_sha256 *context,
        unsigned char digest[STOCK_KMI_SHA256_BYTES]) {
    uint64_t total_bits = context->total_bytes * 8U;
    size_t i;

    context->block[context->block_bytes++] = 0x80;
    if (context->block_bytes > 56) {
        memset(context->block + context->block_bytes, 0,
            sizeof(context->block) - context->block_bytes);
        stock_kmi_sha256_transform(context, context->block);
        context->block_bytes = 0;
    }

    memset(context->block + context->block_bytes, 0, 56 - context->block_bytes);
    for (i = 0; i < 8; i++) {
        context->block[63 - i] = (unsigned char)(total_bits >> (i * 8));
    }
    stock_kmi_sha256_transform(context, context->block);

    for (i = 0; i < 8; i++) {
        store_be32(digest + i * 4, context->state[i]);
    }
    memset(context, 0, sizeof(*context));
}

void stock_kmi_sha256_hex(
        const unsigned char digest[STOCK_KMI_SHA256_BYTES],
        char output[STOCK_KMI_SHA256_HEX_BYTES + 1]) {
    static const char hexadecimal[] = "0123456789abcdef";
    size_t i;

    for (i = 0; i < STOCK_KMI_SHA256_BYTES; i++) {
        output[i * 2] = hexadecimal[digest[i] >> 4];
        output[i * 2 + 1] = hexadecimal[digest[i] & 0x0f];
    }
    output[STOCK_KMI_SHA256_HEX_BYTES] = '\0';
}

int stock_kmi_sha256_hex_is_canonical(const char *value) {
    size_t i;

    if (value == 0 || strlen(value) != STOCK_KMI_SHA256_HEX_BYTES) {
        return 0;
    }
    for (i = 0; i < STOCK_KMI_SHA256_HEX_BYTES; i++) {
        if (!((value[i] >= '0' && value[i] <= '9') ||
                (value[i] >= 'a' && value[i] <= 'f'))) {
            return 0;
        }
    }
    return 1;
}
