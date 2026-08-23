#include <assert.h>

#include "../../src/phase0/nothing-builtin-init/payload/expose-open-audio-log.h"

int main(void)
{
    int retry = 0;

    ALOGI("discarded retry diagnostic %d", retry++);
    assert(retry == 1);
    return 0;
}
