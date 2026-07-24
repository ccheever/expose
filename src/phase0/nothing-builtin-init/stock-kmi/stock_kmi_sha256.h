#ifndef EXPOSE_STOCK_KMI_SHA256_H
#define EXPOSE_STOCK_KMI_SHA256_H

#include <stddef.h>
#include <stdint.h>

#define STOCK_KMI_SHA256_BYTES 32
#define STOCK_KMI_SHA256_HEX_BYTES 64

struct stock_kmi_sha256 {
    uint32_t state[8];
    uint64_t total_bytes;
    unsigned char block[64];
    size_t block_bytes;
};

void stock_kmi_sha256_init(struct stock_kmi_sha256 *context);
void stock_kmi_sha256_update(
    struct stock_kmi_sha256 *context,
    const void *data,
    size_t length);
void stock_kmi_sha256_final(
    struct stock_kmi_sha256 *context,
    unsigned char digest[STOCK_KMI_SHA256_BYTES]);
void stock_kmi_sha256_hex(
    const unsigned char digest[STOCK_KMI_SHA256_BYTES],
    char output[STOCK_KMI_SHA256_HEX_BYTES + 1]);
int stock_kmi_sha256_hex_is_canonical(const char *value);

#endif
