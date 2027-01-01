#ifndef _SPEED_WINDOW_H
#define _SPEED_WINDOW_H
#include <stdint.h>
#include "Constants.h"

// The sensor accepts an edge every 10 ms at most, so SPEED_WINDOW holds about 100 of them.
#define SPEED_WINDOW_EDGES 128

// Frequency of the speed signal, from the time taken by whole cycles. Counting the edges in a
// fixed time would give steps of 0.5 Hz (0.5 kn on ST60), too coarse in light wind.
// A cycle is two edges: this way the duty cycle of the signal does not matter.
class SpeedWindow
{
public:
    // An edge, rising or falling, at t_us (micros, can wrap)
    void edge(uint32_t t_us);

    // Hz. Uses the last whole cycles covering at least SPEED_WINDOW.
    double frequency(uint32_t now_us);

private:
    // i = 0 is the last edge, 1 the one before...
    uint32_t edge_back(uint8_t i) const { return edges[(ix + SPEED_WINDOW_EDGES - 1 - i) % SPEED_WINDOW_EDGES]; }

    uint32_t edges[SPEED_WINDOW_EDGES] = {0};
    uint8_t ix = 0;
    uint8_t n_edges = 0;
};

#endif
