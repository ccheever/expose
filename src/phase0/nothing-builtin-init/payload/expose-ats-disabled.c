/* AudioReach's ATS component is an online calibration/diagnostic transport,
 * not part of graph construction or steady-state call audio. The upstream AGM
 * library nevertheless starts it unconditionally. This source-built stub
 * keeps that optional diagnostic surface disabled in the rung-17b image and
 * avoids pulling a TCP server or Qualcomm diag userspace into the native
 * telephony closure.
 *
 * @ref LLP 0104#required-for-bar-b-real-phone-viability — no proprietary
 * diagnostic userspace may enter the native call-audio process.
 * @ref LLP 0157#17b-phone-call — call-audio readiness is established by AGM
 * graph/tag checks and acoustic evidence, not an ATS connection.
 */

#include "ats.h"

int32_t ats_init(void)
{
    return 0;
}

int32_t ats_deinit(void)
{
    return 0;
}
