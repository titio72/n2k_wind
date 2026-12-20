#ifndef _LED_DRIVER_H
#define _LED_DRIVER_H

#include <stdint.h>

// Single colour status LED: off until running, steady when all is well, blinking (500 ms) on any wind error
bool status_led_on(uint8_t error, bool running, unsigned long t_ms);

class LedDriver
{
public:
    LedDriver();
    virtual ~LedDriver();

    void setup();
    void loop(unsigned long time);

    void set_bluetooth(bool blue);
    void set_error(uint8_t error);
    void set_running(bool normal);

private:
    bool blue;
    bool running;
    uint8_t error;
};
#endif
