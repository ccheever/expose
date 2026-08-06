#include <string.h>

#define EXPOSE_NONCREDIT_IO_TEST 1
#include "noncredit_init.c"

static const unsigned char input[] = "marker-read-must-survive-short-reads";
static size_t input_offset;
static unsigned int read_calls;

static ssize_t short_read(int fd, void *buffer, size_t length) {
    size_t remaining = sizeof(input) - 1U - input_offset;
    size_t chunk = length;

    (void)fd;
    read_calls++;
    if (remaining == 0) {
        return 0;
    }
    if (chunk > 3U) {
        chunk = 3U;
    }
    if (chunk > remaining) {
        chunk = remaining;
    }
    memcpy(buffer, input + input_offset, chunk);
    input_offset += chunk;
    return (ssize_t)chunk;
}

int main(void) {
    unsigned char output[sizeof(input)];
    ssize_t length;

    memset(output, 0, sizeof(output));
    length = noncredit_read_until_with(short_read, -1, output,
        sizeof(input) - 1U);
    if (length != (ssize_t)(sizeof(input) - 1U) ||
            memcmp(output, input, sizeof(input) - 1U) != 0 ||
            read_calls < 2U) {
        return 1;
    }
    return 0;
}
