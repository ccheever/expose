// In-memory Richtap device used by rt6010-capture-aac-richtap.c.
//
// @ref LLP 0157#1-tappable-counter-with-haptic-feedback — acquire the exact
// stock waveform through the documented RT6010 mmap ABI without actuation.

#define _GNU_SOURCE

#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>

enum {
  RICHTAP_GET_HWINFO = 0x5203,
  RICHTAP_SET_FREQ = 0x5204,
  RICHTAP_SETTING_GAIN = 0x5205,
  RICHTAP_RTP_MODE = 0x5209,
  RICHTAP_STREAM_MODE = 0x520a,
  RICHTAP_GET_F0 = 0x5211,
  RICHTAP_STOP_MODE = 0x5212,
  RICHTAP_GET_F0_UPDATE = 0x5213,
  RICHTAP_MMAP_BYTES = 16384,
  RICHTAP_BUFFER_BYTES = 1024,
  RICHTAP_DATA_OFFSET = 24,
  MMAP_BUF_DATA_VALID = 0x55,
  MMAP_BUF_DATA_FINISHED = 0xaa,
};

static int (*real_open_fn)(const char *, int, ...);
static int (*real_close_fn)(int);
static void *(*real_mmap_fn)(void *, size_t, int, int, int, off_t);
static int (*real_ioctl_fn)(int, int, ...);

static pthread_mutex_t state_lock = PTHREAD_MUTEX_INITIALIZER;
static bool fake_fds[4096];
static int backing_fd = -1;
static uint8_t *richtap_mapping;
static size_t richtap_mapping_length;

static void resolve_symbols(void) {
  if (real_open_fn != NULL) {
    return;
  }
  real_open_fn = dlsym(RTLD_NEXT, "open");
  real_close_fn = dlsym(RTLD_NEXT, "close");
  real_mmap_fn = dlsym(RTLD_NEXT, "mmap");
  real_ioctl_fn = dlsym(RTLD_NEXT, "ioctl");
}

static bool is_fake_path(const char *path) {
  const char *fake = getenv("RICHTAP_DEVICE_PATH");
  return path != NULL && fake != NULL && strcmp(path, fake) == 0;
}

static bool is_fake_fd(int fd) {
  return fd >= 0 && fd < (int)(sizeof(fake_fds) / sizeof(fake_fds[0])) &&
         fake_fds[fd];
}

static int open_fake_device(void) {
  pthread_mutex_lock(&state_lock);
  if (backing_fd < 0) {
    backing_fd = syscall(SYS_memfd_create, "expose_fake_richtap", 0);
    if (backing_fd >= 0 && ftruncate(backing_fd, RICHTAP_MMAP_BYTES) != 0) {
      syscall(SYS_close, backing_fd);
      backing_fd = -1;
    }
  }
  int fd = backing_fd < 0 ? -1 : dup(backing_fd);
  if (fd >= 0 && fd < (int)(sizeof(fake_fds) / sizeof(fake_fds[0]))) {
    fake_fds[fd] = true;
  }
  pthread_mutex_unlock(&state_lock);
  return fd;
}

int open(const char *path, int flags, ...) {
  resolve_symbols();
  if (is_fake_path(path)) {
    return open_fake_device();
  }
  mode_t mode = 0;
  if ((flags & O_CREAT) != 0) {
    va_list args;
    va_start(args, flags);
    mode = (mode_t)va_arg(args, int);
    va_end(args);
    return real_open_fn(path, flags, mode);
  }
  return real_open_fn(path, flags);
}

int __open_2(const char *path, int flags) { return open(path, flags); }

int close(int fd) {
  resolve_symbols();
  if (fd >= 0 && fd < (int)(sizeof(fake_fds) / sizeof(fake_fds[0]))) {
    pthread_mutex_lock(&state_lock);
    fake_fds[fd] = false;
    pthread_mutex_unlock(&state_lock);
  }
  return real_close_fn(fd);
}

void *mmap(void *address, size_t length, int protection, int flags, int fd,
           off_t offset) {
  resolve_symbols();
  void *result = real_mmap_fn(address, length, protection, flags, fd, offset);
  if (result != MAP_FAILED && is_fake_fd(fd) && length == RICHTAP_MMAP_BYTES) {
    pthread_mutex_lock(&state_lock);
    richtap_mapping = result;
    richtap_mapping_length = length;
    pthread_mutex_unlock(&state_lock);
    fprintf(stderr, "captured Richtap mmap at %p (%zu bytes)\n", result,
            length);
  }
  return result;
}

static void capture_buffers(void) {
  pthread_mutex_lock(&state_lock);
  uint8_t *mapping = richtap_mapping;
  size_t mapping_length = richtap_mapping_length;
  pthread_mutex_unlock(&state_lock);
  if (mapping == NULL || mapping_length != RICHTAP_MMAP_BYTES) {
    fprintf(stderr, "STREAM_MODE without the expected mmap\n");
    return;
  }

  const char *output = getenv("EXPOSE_RICHTAP_CAPTURE");
  if (output == NULL || output[0] == '\0') {
    output = "/data/local/tmp/expose-rt6010-stock-oneshot.bin";
  }
  int output_fd = syscall(SYS_openat, AT_FDCWD, output,
                          O_WRONLY | O_CREAT | O_TRUNC, 0644);
  if (output_fd < 0) {
    fprintf(stderr, "capture open failed: %s\n", strerror(errno));
    return;
  }

  size_t total = 0;
  for (size_t i = 0; i < RICHTAP_MMAP_BYTES / RICHTAP_BUFFER_BYTES; ++i) {
    uint8_t *buffer = mapping + i * RICHTAP_BUFFER_BYTES;
    uint8_t status = buffer[0];
    int16_t length;
    memcpy(&length, buffer + 2, sizeof(length));
    fprintf(stderr, "buffer[%zu] status=0x%02x length=%d\n", i, status,
            length);
    if (status == MMAP_BUF_DATA_FINISHED) {
      break;
    }
    if (status != MMAP_BUF_DATA_VALID || length < 0 || length > 1000) {
      continue;
    }
    ssize_t written = syscall(SYS_write, output_fd,
                              buffer + RICHTAP_DATA_OFFSET, (size_t)length);
    if (written != length) {
      fprintf(stderr, "capture write failed: %s\n", strerror(errno));
      break;
    }
    total += (size_t)length;
  }
  syscall(SYS_close, output_fd);
  fprintf(stderr, "captured %zu stock Richtap bytes to %s\n", total, output);
}

static void capture_rtp(const void *argument) {
  const uint8_t *packet = argument;
  int32_t length;
  memcpy(&length, packet, sizeof(length));
  if (length < 0 || length > 1020) {
    fprintf(stderr, "invalid RTP length %d\n", length);
    return;
  }
  const char *output = getenv("EXPOSE_RICHTAP_CAPTURE");
  if (output == NULL || output[0] == '\0') {
    output = "/data/local/tmp/expose-rt6010-stock-oneshot.bin";
  }
  int output_fd = syscall(SYS_openat, AT_FDCWD, output,
                          O_WRONLY | O_CREAT | O_TRUNC, 0644);
  if (output_fd < 0) {
    fprintf(stderr, "capture open failed: %s\n", strerror(errno));
    return;
  }
  ssize_t written = syscall(SYS_write, output_fd, packet + sizeof(length),
                            (size_t)length);
  syscall(SYS_close, output_fd);
  if (written != length) {
    fprintf(stderr, "capture write failed: %s\n", strerror(errno));
    return;
  }
  fprintf(stderr, "captured %d stock Richtap RTP bytes to %s\n", length,
          output);
}

int ioctl(int fd, int request, ...) {
  resolve_symbols();
  va_list args;
  va_start(args, request);
  unsigned long argument = va_arg(args, unsigned long);
  va_end(args);
  if (!is_fake_fd(fd)) {
    return real_ioctl_fn(fd, request, argument);
  }

  fprintf(stderr, "fake Richtap ioctl 0x%x arg=0x%lx\n", request,
          argument);
  switch (request) {
    case RICHTAP_GET_HWINFO:
      *(int *)(uintptr_t)argument = 7;
      return 0;
    case RICHTAP_GET_F0:
      *(int *)(uintptr_t)argument = 1725;
      return 0;
    case RICHTAP_GET_F0_UPDATE:
      memset((void *)(uintptr_t)argument, 0, 32);
      return 0;
    case RICHTAP_RTP_MODE:
      capture_rtp((const void *)(uintptr_t)argument);
      return 0;
    case RICHTAP_STREAM_MODE:
      capture_buffers();
      return 0;
    case RICHTAP_SET_FREQ:
    case RICHTAP_SETTING_GAIN:
    case RICHTAP_STOP_MODE:
      return 0;
    default:
      return 0;
  }
}
