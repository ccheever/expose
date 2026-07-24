#include "stock_kmi.h"

#include <errno.h>
#include <stdio.h>
#include <stdlib.h>

/*
 * Host-only bridge used by the audit compiler tests.
 *
 * @ref LLP 0137#stock-kmi-kernel-module-contract — the manifest emitted by
 * the Python audit compiler must be accepted by the exact C parser linked
 * into Stage0; keeping this executable tiny makes that schema check mandatory.
 */
int main(int argc, char **argv) {
    struct skmi_failure failure;
    struct skmi_manifest *manifest = NULL;
    unsigned char *bytes = NULL;
    long file_length;
    size_t length;
    FILE *file = NULL;
    int result = 1;

    if (argc != 2) {
        (void)fprintf(stderr, "usage: %s MANIFEST\n", argv[0]);
        return 2;
    }
    file = fopen(argv[1], "rb");
    if (file == NULL) {
        (void)fprintf(stderr, "%s: open failed: errno=%d\n", argv[1], errno);
        goto out;
    }
    if (fseek(file, 0L, SEEK_END) != 0 ||
            (file_length = ftell(file)) < 0L ||
            (unsigned long)file_length > (unsigned long)SKMI_MAX_MANIFEST_BYTES ||
            fseek(file, 0L, SEEK_SET) != 0) {
        (void)fprintf(stderr, "%s: invalid or oversized manifest\n", argv[1]);
        goto out;
    }
    length = (size_t)file_length;
    bytes = (unsigned char *)malloc(length == 0U ? 1U : length);
    if (bytes == NULL) {
        (void)fprintf(stderr, "allocation failed\n");
        goto out;
    }
    if (length != 0U && fread(bytes, 1U, length, file) != length) {
        (void)fprintf(stderr, "%s: read failed\n", argv[1]);
        goto out;
    }
    if (fclose(file) != 0) {
        file = NULL;
        (void)fprintf(stderr, "%s: close failed\n", argv[1]);
        goto out;
    }
    file = NULL;

    if (skmi_manifest_parse((const char *)bytes, length, &manifest,
            &failure) != 0) {
        (void)fprintf(stderr,
            "%s: parse failed: code=%s line=%lu errno=%d detail=%s\n",
            argv[1], skmi_failure_code_name(failure.code),
            (unsigned long)failure.line, failure.system_errno,
            failure.detail);
        goto out;
    }
    result = 0;

out:
    if (file != NULL) {
        (void)fclose(file);
    }
    skmi_manifest_free(manifest);
    free(bytes);
    return result;
}
