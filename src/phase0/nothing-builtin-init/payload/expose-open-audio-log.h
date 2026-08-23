#ifndef EXPOSE_OPEN_AUDIO_LOG_H
#define EXPOSE_OPEN_AUDIO_LOG_H

/* The upstream AGM tree contains format-string defects in diagnostic calls,
 * including a %s fed an integer on a reachable error path. Never interpret
 * those format arguments. Error-level records retain the literal format so a
 * failed native graph step can be localized safely; lower-level noise stays
 * disabled. Calling the variadic helpers still evaluates every argument: one
 * upstream retry counter is incremented inside an ALOG argument. GraphServices
 * keeps its separate open OSAL logging path. */
#include <stdio.h>

static inline void expose_open_audio_log_discard(const char *format, ...)
{
    (void)format;
}

static inline void expose_open_audio_error_literal(const char *format, ...)
{
    fputs("open_agm_error format=", stderr);
    fputs(format, stderr);
    fputc('\n', stderr);
}

#ifndef ALOGD
#define ALOGD(...) expose_open_audio_log_discard(__VA_ARGS__)
#endif
#ifndef ALOGI
#define ALOGI(...) expose_open_audio_log_discard(__VA_ARGS__)
#endif
#ifndef ALOGE
#define ALOGE(...) expose_open_audio_error_literal(__VA_ARGS__)
#endif
#ifndef ALOGV
#define ALOGV(...) expose_open_audio_log_discard(__VA_ARGS__)
#endif

#endif
