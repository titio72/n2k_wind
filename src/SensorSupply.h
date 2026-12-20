#ifndef _SENSOR_SUPPLY_H
#define _SENSOR_SUPPLY_H
#include <stdint.h>
#include "DataAndConf.h"

// The masthead needs 8 V. PCB v3.0 brings that supply to a pin through 100k / 33k:
// 8.0 V reads 1985 mV. Below 6.0 V (1489 mV) the masthead readings mean nothing.
#define SENSOR_SUPPLY_MIN_MV 1489

bool sensor_supply_ok(uint32_t pin_mv);

// Without supply, turn the readings into "no signal", so that nothing is sent and
// calibration ignores the sample. With supply, leave them as they are.
void apply_sensor_supply(wind_data &wd, bool supply_ok);

#endif
