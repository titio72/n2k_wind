#include "SensorSupply.h"
#include "WindUtil.h"

bool sensor_supply_ok(uint32_t pin_mv)
{
    return pin_mv >= SENSOR_SUPPLY_MIN_MV;
}

void apply_sensor_supply(wind_data &wd, bool supply_ok)
{
    if (supply_ok) return;
    wd.i_sin = 0;
    wd.i_cos = 0;
    wd.ellipse = NAN;
    wd.angle = NAN;
    wd.smooth_angle = NAN;
    wd.speed = NAN;
    wd.frequency = NAN;
    set_error(wd.angle_error, true, WIND_ERROR_NO_SIGNAL);
    set_error(wd.speed_error, true, WIND_ERROR_NO_SIGNAL);
}
