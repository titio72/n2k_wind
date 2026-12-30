#include "N2kError.h"

bool N2kErrorMonitor::update(unsigned long now, bool open, unsigned long failed)
{
    if (failed != last_failed)
    {
        last_failed = failed;
        last_failure_ts = now;
        failing = true;
    }
    else if (failing && now - last_failure_ts >= N2K_ERROR_HOLD)
    {
        failing = false;
    }
    return failing || !open;
}
