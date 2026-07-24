#ifndef EXPOSE_STOCK_KMI_LINUX_H
#define EXPOSE_STOCK_KMI_LINUX_H

#include <stddef.h>

/*
 * Parse one tracefs per-CPU stats file and accept it only when the three loss
 * counters needed by the stock-KMI observer are present exactly once and are
 * zero. This narrow helper is public so the host fixture can exercise the
 * exact production parser without mounting tracefs.
 */
int stock_kmi_linux_trace_stats_are_clean(
    const char *bytes,
    size_t length);

/*
 * @ref LLP 0137#stock-kmi-kernel-module-contract — success is the sealed
 * credit boundary, not merely a sequence of successful finit_module calls.
 *
 * Runs the LLP 0137 stock-KMI transaction. Success means kernel.modprobe is
 * empty, the exact manifest union is loaded and attested, and
 * kernel.modules_disabled has been irreversibly set and read back. Failure
 * returns only to let PID 1 enter stock_kmi_linux_recover(); callers must not
 * dispatch payload or stock userspace.
 */
int stock_kmi_linux_run(
    const char *manifest_path,
    const char *expected_manifest_sha256);

void stock_kmi_linux_recover(const char *reason)
    __attribute__((noreturn));

#endif
