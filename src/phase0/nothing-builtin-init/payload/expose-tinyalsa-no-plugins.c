/* tinyalsa's pcm_close() calls this helper even when plugin support is not
 * compiled. In a no-plugin build pcm->snd_node is always NULL, so the correct
 * implementation is a no-op. Keeping this symbol here avoids linking the
 * upstream helper whose only other purpose is to dlopen libsndcardparser.so.
 *
 * @ref LLP 0104#required-for-bar-b-real-phone-viability — the native
 * call-audio process must not acquire a vendor userspace island through an
 * optional tinyalsa plugin loader.
 */

#include "snd_card_plugin.h"

void snd_utils_close_dev_node(struct snd_node *node)
{
    (void)node;
}
