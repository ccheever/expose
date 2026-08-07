// Capture the stock AAC/Richtap buffer without touching haptic hardware.
//
// Build this file for Android arm64, push it beside libaacvibrator.so, and run
// it with rt6010-capture-aac-richtap-preload.so in LD_PRELOAD. The preload
// substitutes an in-memory Richtap device and records the buffer submitted by
// the stock library.
//
// @ref LLP 0157#1-tappable-counter-with-haptic-feedback — preserve the
// stock-generated RT6010 waveform instead of guessing one.

#include <dlfcn.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

typedef int (*aac_vibra_init_fn)(int *status);
typedef int (*aac_vibra_set_amplitude_fn)(int amplitude);
typedef int (*aac_vibra_stop_fn)(uint64_t *stop_time_ns);
typedef int (*aac_vibra_looper_start_fn)(void);
typedef int (*aac_vibra_looper_on_fn)(unsigned int duration_ms);
typedef int (*aac_vibra_looper_stop_fn)(void);

static void *required_symbol(void *handle, const char *name) {
  void *symbol = dlsym(handle, name);
  if (symbol == NULL) {
    fprintf(stderr, "missing %s: %s\n", name, dlerror());
    exit(2);
  }
  return symbol;
}

int main(int argc, char **argv) {
  if (argc != 2) {
    fprintf(stderr, "usage: %s /path/to/libaacvibrator.so\n", argv[0]);
    return 2;
  }

  setenv("ENV_RICHTAP_CONFIG_PATH", "/odm/etc/aac_richtap.config", 1);
  setenv("RICHTAP_DEVICE_PATH", "/dev/expose_fake_richtap", 1);

  void *handle = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
  if (handle == NULL) {
    fprintf(stderr, "dlopen: %s\n", dlerror());
    return 2;
  }

  aac_vibra_init_fn init =
      (aac_vibra_init_fn)required_symbol(handle, "aac_vibra_init");
  aac_vibra_set_amplitude_fn set_amplitude =
      (aac_vibra_set_amplitude_fn)required_symbol(
          handle, "aac_vibra_setAmplitude");
  aac_vibra_stop_fn stop =
      (aac_vibra_stop_fn)required_symbol(handle, "aac_vibra_stop");
  aac_vibra_looper_start_fn looper_start =
      (aac_vibra_looper_start_fn)required_symbol(
          handle, "_Z22aac_vibra_looper_startv");
  aac_vibra_looper_on_fn looper_on =
      (aac_vibra_looper_on_fn)required_symbol(
          handle, "_Z19aac_vibra_looper_onj");
  aac_vibra_looper_stop_fn looper_stop =
      (aac_vibra_looper_stop_fn)required_symbol(
          handle, "_Z30aac_vibra_looper_stopPerformHev");

  int init_status = -1;
  int rc = init(&init_status);
  fprintf(stderr, "aac_vibra_init rc=%d status=%d\n", rc, init_status);
  if (rc != 0) {
    return 3;
  }

  rc = looper_start();
  fprintf(stderr, "aac_vibra_looper_start rc=%d\n", rc);
  if (rc != 0) {
    return 4;
  }

  rc = set_amplitude(255);
  fprintf(stderr, "aac_vibra_setAmplitude rc=%d\n", rc);
  if (rc != 0) {
    return 5;
  }

  rc = looper_on(50);
  fprintf(stderr, "aac_vibra_looper_on rc=%d\n", rc);

  usleep(500000);
  rc = looper_stop();
  fprintf(stderr, "aac_vibra_looper_stopPerformHe rc=%d\n", rc);
  uint64_t stop_time_ns = 0;
  int stop_rc = stop(&stop_time_ns);
  fprintf(stderr, "aac_vibra_stop rc=%d stop_time_ns=%llu\n", stop_rc,
          (unsigned long long)stop_time_ns);
  usleep(100000);
  return rc == 0 && stop_rc == 0 ? 0 : 7;
}
