#include "SpeedWindow.h"

void SpeedWindow::edge(uint32_t t_us)
{
    edges[ix] = t_us;
    ix = (ix + 1) % SPEED_WINDOW_EDGES;
    if (n_edges < SPEED_WINDOW_EDGES) n_edges++;
}

double SpeedWindow::frequency(uint32_t now_us)
{
    if (n_edges < 3) return 0.0; // not a whole cycle yet

    // The cycle in progress started one edge before the last, and lasts at least this long
    uint32_t in_progress = now_us - edge_back(1);
    if (in_progress > SPEED_STOP_TIMEOUT * 1000UL)
    {
        n_edges = 0; // still: the next cycle must not include this pause
        return 0.0;
    }

    uint32_t cycles = 0;
    uint32_t span = 0;
    for (uint8_t i = 2; i < n_edges && span < SPEED_WINDOW * 1000UL; i += 2)
    {
        cycles++;
        span = edge_back(0) - edge_back(i);
    }
    // Just started. Also, a few bounces alone must not look like a strong gust.
    if (span < SPEED_WINDOW * 1000UL) span = SPEED_WINDOW * 1000UL;

    double hz = cycles * 1e6 / span;
    // Dropping wind: do not wait for the next edge. Under 250 ms (4 Hz) it is never a long wait,
    // and one missed edge would show.
    if (in_progress > 250000UL && hz * in_progress > 1e6) hz = 1e6 / in_progress;
    return hz;
}
