#include "WindSpeed.h"
#include "WindUtil.h"
#include "Utils.h"
#include "DataAndConf.h"
#include <Log.h>
/*
The vane are r=55mm from the center, so a full round is 2*pi*r
With a frequency of f HZ (there are 4 magnets, so 2 transitions per round, hence the round per seconds are f/2),
it makes a total distance of L=(f/2)*2*pi*r in 1 second, hence the speed in knots is L*3600/1852.
This is assuming that there is no friction - let's assume that the rotation speed is 50% of.
The magic number to convert Hz in Knots is 2*(pi*0.055*2600/1852) = 0.672

Raymarine says that 20Hz (10Hz considering a full revolution) is 20Knots, which would mean a factor of 1.0

ST50 Wind Speed
The ST50 instrument does not have a user-adjustable wind speed calibration factor in its software. The instrument assumes a specific rotation rate from its original masthead transducer.
Transducer Compatibility: If a newer ST60 masthead transducer (which has an egg-shaped body and spins faster) is connected to an older ST50 display (which used a cylindrical body transducer), the ST50 will over-read the wind speed.
Correction: The only intended method to correct this is to use the correct type of masthead unit for the display or to use an ST60+ display and set its calibration factor to 0.7 to match the older ST50 transducer's output.
*/

#ifndef USE_SPEED_SENSOR_INTERRUPT
#define USE_SPEED_SENSOR_INTERRUPT 0
#endif

// The timer task writes the window, the loop reads it
#ifndef NATIVE
#include <Arduino.h>
static portMUX_TYPE window_lock = portMUX_INITIALIZER_UNLOCKED;
#define LOCK_WINDOW() portENTER_CRITICAL(&window_lock)
#define UNLOCK_WINDOW() portEXIT_CRITICAL(&window_lock)
#else
#define LOCK_WINDOW()
#define UNLOCK_WINDOW()
#endif

WindSpeed::WindSpeed(int pin) : vane_type(VANE_TYPE_DEFAULT), speed_sensor(pin)
{
}

WindSpeed::~WindSpeed()
{
}

// Call every WIND_SENSING_PERIOD
void WindSpeed::read_data(wind_data &data, configuration &conf, unsigned long)
{
  if (speed_sensor.get_pin() < 0)
  {
    data.speed_error = WIND_ERROR_NO_SIGNAL;
    return;
  }

  LOCK_WINDOW();
  double frequency = window.frequency(last_micros);
  UNLOCK_WINDOW();

  double alpha = rescale_alpha(conf.get_speed_smoothing_factor(), SPEED_SMOOTHING_REFERENCE_PERIOD, WIND_SENSING_PERIOD);
  smooth_frequency += alpha * (frequency - smooth_frequency);

  data.frequency = smooth_frequency;
  data.speed = data.frequency * adjustment_factor * ((vane_type == VANE_TYPE_ST60) ? HZ_TO_KNOTS_ST60 : HZ_TO_KNOTS_ST50);
  data.speed_error = WIND_ERROR_OK;
}

void WindSpeed::apply_configuration(configuration &conf)
{
  adjustment_factor = conf.get_speed_adjustement();
  vane_type = conf.vane_type;
}

// the time is in micros! called every 1ms from the timer task, not from the loop.
// The sensor counts the edges in its ISR; its counter is never reset here, so a change is a new edge.
void WindSpeed::loop_micros(unsigned long t, int test_edges)
{
  speed_sensor.loop_micros(t);
  int edges = test_edges >= 0 ? test_edges : speed_sensor.get_counter();

  LOCK_WINDOW();
  for (; seen_edges != edges; seen_edges++) window.edge(t);
  last_micros = t;
  UNLOCK_WINDOW();
}

void WindSpeed::setup()
{
  Log::tracex("WIND", "WindSpeed", "Setting up frequency meter");
  speed_sensor.setup();
}