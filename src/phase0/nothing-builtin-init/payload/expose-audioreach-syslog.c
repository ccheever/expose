/* Send the open GraphServices OSAL diagnostics to the process's captured
 * stderr. Stage0 has no syslog daemon, so otherwise the DSP/GSL failure that
 * explains a rejected graph operation is lost.
 *
 * AGM's own logging is deliberately not routed through this formatter: its
 * pinned source contains reachable format/argument defects. The preincluded
 * expose-open-audio-log.h emits only those messages' uninterpreted literals.
 *
 * @ref LLP 0157#17b-phone-call — preserve per-direction native graph failure
 * evidence without importing an Android or proprietary logging service.
 */

#include <errno.h>
#include <stdarg.h>
#include <stdio.h>
#include <syslog.h>

static int expose_audioreach_log_mask = 0xff;

void openlog(const char *ident, int option, int facility)
{
    (void)ident;
    (void)option;
    (void)facility;
}

void closelog(void)
{
}

int setlogmask(int mask)
{
    int previous = expose_audioreach_log_mask;

    if (mask != 0) expose_audioreach_log_mask = mask;
    return previous;
}

static void expose_audioreach_vsyslog(int priority, const char *format,
        va_list arguments)
{
    int saved_errno = errno;

    if ((LOG_MASK(LOG_PRI(priority)) & expose_audioreach_log_mask) == 0) {
        errno = saved_errno;
        return;
    }
    fprintf(stderr, "open_audioreach_log priority=%d ", priority);
    vfprintf(stderr, format, arguments);
    fputc('\n', stderr);
    errno = saved_errno;
}

void syslog(int priority, const char *format, ...)
{
    va_list arguments;

    va_start(arguments, format);
    expose_audioreach_vsyslog(priority, format, arguments);
    va_end(arguments);
}

/* Optimized glibc headers lower syslog calls to this checked entry point.
 * Owning it prevents static libc's complete syslog object (and its duplicate
 * public definitions) from being linked into the Stage0 executable. */
void __syslog_chk(int priority, int flag, const char *format, ...)
{
    va_list arguments;

    (void)flag;
    va_start(arguments, format);
    expose_audioreach_vsyslog(priority, format, arguments);
    va_end(arguments);
}
