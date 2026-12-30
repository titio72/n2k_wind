#ifndef _N2K_ERROR_H
#define _N2K_ERROR_H

#define N2K_ERROR_HOLD 5000L // (millis) how long a failed send is reported as an error

// Turns the count of failed sends since boot into a current error state: a failure
// is reported for N2K_ERROR_HOLD, then it clears unless other sends fail.
class N2kErrorMonitor
{
public:
    // open: the CAN interface is open; failed: failed sends since boot
    bool update(unsigned long now, bool open, unsigned long failed);

private:
    unsigned long last_failed = 0;
    unsigned long last_failure_ts = 0;
    bool failing = false;
};

#endif
