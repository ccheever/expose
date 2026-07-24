/*
 * Minimal recovery-side reader for the stock-KMI independent evidence sink.
 *
 * This binary is intentionally separate from the qualification loader.  A
 * no-closure recovery image embeds it with a reviewed build-manifest identity.
 */
/* @ref LLP 0137#stock-kmi-kernel-module-contract — bind recovered bytes to
 * the exact character-device fd that was attested, without a pathname
 * stat/open race or dependency on a module from the rejected closure. */

#define _GNU_SOURCE

#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#if defined(__linux__)
#include <sys/sysmacros.h>
#endif
#include <sys/types.h>
#include <unistd.h>

#ifndef EXPOSE_RECOVERY_RUNTIME_IDENTITY_SHA256
#define EXPOSE_RECOVERY_RUNTIME_IDENTITY_SHA256 ""
#endif

#ifndef EXPOSE_DEVICE_PATH
#define EXPOSE_DEVICE_PATH "/dev/expose-emergency-record"
#endif
#ifndef EXPOSE_OPEN_DEVICE_PATH
#define EXPOSE_OPEN_DEVICE_PATH EXPOSE_DEVICE_PATH
#endif
#define EXPOSE_MIN_REGION_SIZE (64U * 1024U)
#define EXPOSE_MAX_REGION_SIZE (1024U * 1024U)
#define EXPOSE_COPY_BUFFER_SIZE 16384U

static void usage(const char *program)
{
	fprintf(stderr,
		"Usage:\n"
		"  %s --identity\n"
		"  %s --device /dev/expose-emergency-record "
		"--major DEC --minor DEC --size DEC\n",
		program, program);
}

static int is_lower_hex_sha256(const char *value)
{
	size_t index;

	if (strlen(value) != 64U)
		return 0;
	for (index = 0; index < 64U; index++) {
		char byte = value[index];

		if (!((byte >= '0' && byte <= '9') ||
		      (byte >= 'a' && byte <= 'f')))
			return 0;
	}
	return 1;
}

static int parse_canonical_decimal(const char *text, uint64_t maximum,
				   uint64_t *result)
{
	uint64_t value = 0;
	size_t index;

	if (!text[0] || (text[0] == '0' && text[1]))
		return -1;
	for (index = 0; text[index]; index++) {
		unsigned int digit;

		if (text[index] < '0' || text[index] > '9')
			return -1;
		digit = (unsigned int)(text[index] - '0');
		if (value > (maximum - digit) / 10U)
			return -1;
		value = value * 10U + digit;
	}
	*result = value;
	return 0;
}

static int write_all(int fd, const unsigned char *buffer, size_t length)
{
	size_t written = 0;

	while (written < length) {
		ssize_t result = write(fd, buffer + written, length - written);

		if (result < 0 && errno == EINTR)
			continue;
		if (result <= 0)
			return -1;
		written += (size_t)result;
	}
	return 0;
}

static int read_attested_device(unsigned int expected_major,
				unsigned int expected_minor,
				size_t expected_size)
{
	unsigned char buffer[EXPOSE_COPY_BUFFER_SIZE];
	struct stat status;
	size_t total = 0;
	int fd;
	int result = 1;

	fd = open(EXPOSE_OPEN_DEVICE_PATH, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
	if (fd < 0) {
		fprintf(stderr, "ERROR: open %s: %s\n", EXPOSE_DEVICE_PATH,
			strerror(errno));
		return 1;
	}
	if (fstat(fd, &status) != 0) {
		fprintf(stderr, "ERROR: fstat evidence fd: %s\n", strerror(errno));
		goto out;
	}
	if (!S_ISCHR(status.st_mode)) {
		fprintf(stderr, "ERROR: evidence fd is not a character device\n");
		goto out;
	}
	if ((unsigned int)major(status.st_rdev) != expected_major ||
	    (unsigned int)minor(status.st_rdev) != expected_minor) {
		fprintf(stderr,
			"ERROR: evidence fd dev_t mismatch: observed=%u:%u "
			"expected=%u:%u\n",
			(unsigned int)major(status.st_rdev),
			(unsigned int)minor(status.st_rdev),
			expected_major, expected_minor);
		goto out;
	}

	while (total < expected_size) {
		size_t wanted = expected_size - total;
		ssize_t count;

		if (wanted > sizeof(buffer))
			wanted = sizeof(buffer);
		count = read(fd, buffer, wanted);
		if (count < 0 && errno == EINTR)
			continue;
		if (count < 0) {
			fprintf(stderr, "ERROR: read evidence fd: %s\n",
				strerror(errno));
			goto out;
		}
		if (count == 0) {
			fprintf(stderr,
				"ERROR: evidence fd ended early: bytes=%zu "
				"expected=%zu\n",
				total, expected_size);
			goto out;
		}
		if (write_all(STDOUT_FILENO, buffer, (size_t)count) != 0) {
			fprintf(stderr, "ERROR: write stdout: %s\n",
				strerror(errno));
			goto out;
		}
		total += (size_t)count;
	}

	for (;;) {
		ssize_t count = read(fd, buffer, 1U);

		if (count < 0 && errno == EINTR)
			continue;
		if (count < 0) {
			fprintf(stderr, "ERROR: final evidence read: %s\n",
				strerror(errno));
			goto out;
		}
		if (count != 0) {
			fprintf(stderr,
				"ERROR: evidence fd exceeds reviewed size %zu\n",
				expected_size);
			goto out;
		}
		break;
	}
	result = 0;
out:
	if (close(fd) != 0 && result == 0) {
		fprintf(stderr, "ERROR: close evidence fd: %s\n", strerror(errno));
		result = 1;
	}
	return result;
}

int main(int argc, char **argv)
{
	const char *device = NULL;
	const char *major_text = NULL;
	const char *minor_text = NULL;
	const char *size_text = NULL;
	uint64_t major_value;
	uint64_t minor_value;
	uint64_t size_value;
	int index;

	if (argc == 2 && strcmp(argv[1], "--identity") == 0) {
		if (!is_lower_hex_sha256(
			    EXPOSE_RECOVERY_RUNTIME_IDENTITY_SHA256)) {
			fprintf(stderr,
				"ERROR: recovery runtime identity is not pinned\n");
			return 1;
		}
		printf("%s\n", EXPOSE_RECOVERY_RUNTIME_IDENTITY_SHA256);
		return 0;
	}
	for (index = 1; index + 1 < argc; index += 2) {
		if (strcmp(argv[index], "--device") == 0 && !device)
			device = argv[index + 1];
		else if (strcmp(argv[index], "--major") == 0 && !major_text)
			major_text = argv[index + 1];
		else if (strcmp(argv[index], "--minor") == 0 && !minor_text)
			minor_text = argv[index + 1];
		else if (strcmp(argv[index], "--size") == 0 && !size_text)
			size_text = argv[index + 1];
		else {
			usage(argv[0]);
			return 1;
		}
	}
	if (index != argc || !device || !major_text || !minor_text || !size_text ||
	    strcmp(device, EXPOSE_DEVICE_PATH) != 0) {
		usage(argv[0]);
		return 1;
	}
	if (parse_canonical_decimal(major_text, 4095U, &major_value) != 0 ||
	    major_value == 0 ||
	    parse_canonical_decimal(minor_text, 1048575U, &minor_value) != 0 ||
	    parse_canonical_decimal(size_text, EXPOSE_MAX_REGION_SIZE,
				    &size_value) != 0 ||
	    size_value < EXPOSE_MIN_REGION_SIZE ||
	    (size_value & (size_value - 1U)) != 0) {
		fprintf(stderr, "ERROR: invalid canonical dev_t or region size\n");
		return 1;
	}
	return read_attested_device((unsigned int)major_value,
				    (unsigned int)minor_value,
				    (size_t)size_value);
}
