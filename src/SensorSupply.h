#ifndef _SENSOR_SUPPLY_H
#define _SENSOR_SUPPLY_H
#include <stdint.h>
#include <atomic>
#include "DataAndConf.h"

// The masthead needs 8 V. PCB v3.0 brings that supply to a pin through 100k / 33k:
// 8.0 V reads 1985 mV. Below 6.0 V (1489 mV) the masthead readings mean nothing.
#define SENSOR_SUPPLY_MIN_MV 1489

// The angle is an average over 200 ms, so right after the supply returns it still holds samples
// taken without supply. Trust it again only after this time (millis).
#define SENSOR_SUPPLY_STEADY_MS 500

bool sensor_supply_ok(uint32_t pin_mv);

class SensorSupply
{
public:
    // Call often (timer task): remembers dips too short for the main loop to see.
    void sample(uint32_t pin_mv);
    // Call from the main loop. True once the supply has been good for SENSOR_SUPPLY_STEADY_MS; false at once when it is lost.
    bool update(uint32_t pin_mv, uint32_t t_ms);

private:
    std::atomic<bool> dipped{false};
    bool good = false;
    uint32_t good_since = 0;
};

// Without supply, turn the readings into "no signal", so that nothing is sent and
// calibration ignores the sample. With supply, leave them as they are.
void apply_sensor_supply(wind_data &wd, bool supply_ok);

#endif
