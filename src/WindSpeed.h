#ifndef _WIND_SPEED_H
#define _WIND_SPEED_H

#define USE_SPEED_SENSOR_INTERRUPT 1 // set to true to use SpeedSensorInterrupt instead of SpeedSensor


#include "SpeedWindow.h"

struct wind_data;
struct configuration;

#if USE_SPEED_SENSOR_INTERRUPT==1
#include <SpeedSensorInterrupt.h>
#else
#include <SpeedSensor.h>
#endif

class WindSpeed
{
public:
    WindSpeed(int pin);
    ~WindSpeed();

    void setup();

    void read_data(wind_data &data, configuration & conf, unsigned long milliseconds);

    void loop_micros(unsigned long now_micros, int test_edges = -1); // test_edges: total edges so far

    void apply_configuration(configuration& conf);

private:
    #if USE_SPEED_SENSOR_INTERRUPT==1
    SpeedSensorInterrupt speed_sensor;
    #else
    SpeedSensor speed_sensor;
    #endif

    double adjustment_factor = 1.0;
    uint8_t vane_type;

    SpeedWindow window;
    int seen_edges = 0;
    uint32_t last_micros = 0;
    double smooth_frequency = 0.0;
};

#endif