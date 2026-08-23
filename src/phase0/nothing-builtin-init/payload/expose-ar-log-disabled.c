/* Fully disable AudioReach diagnostic packet logging in the native call-audio
 * closure.  The upstream generic stub reports every code enabled while also
 * reporting a zero maximum packet size; callers that divide by that size can
 * fault if an RTC/data-log path becomes active.
 *
 * @ref LLP 0104#required-for-bar-b-real-phone-viability — diagnostic vendor
 * transports are outside the admitted native telephony closure.
 */

#include "ar_osal_error.h"
#include "ar_osal_log_pkt_op.h"

#include <stddef.h>

int32_t ar_log_pkt_op_init(ar_log_pkt_op_init_info_t *info)
{
    (void)info;
    return AR_EOK;
}

int32_t ar_log_pkt_op_deinit(void)
{
    return AR_EOK;
}

uint32_t ar_log_pkt_get_max_size(void)
{
    return 0;
}

void *ar_log_pkt_alloc(uint16_t logcode, uint32_t length)
{
    (void)logcode;
    (void)length;
    return NULL;
}

int32_t ar_log_pkt_commit(void *ptr)
{
    (void)ptr;
    return AR_EOK;
}

void ar_log_pkt_free(void *ptr)
{
    (void)ptr;
}

bool_t ar_log_code_status(uint16_t logcode)
{
    (void)logcode;
    return false;
}
