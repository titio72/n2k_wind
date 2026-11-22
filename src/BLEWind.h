#ifndef _BLE_WIND_H
#define _BLE_WIND_H
#include <stddef.h>
#include <stdint.h>
#include <BTInterface.h>
#include "WindUtil.h"

class Calibration;
struct all_data;
struct configuration;

typedef void (*on_command_callback)(const char *command);

/* use for test purposes? */
class IBLEWind
{
public:
    virtual void set_device_name(const char* name) = 0;
};

class BLEWind: public IBLEWind, ABBLEWriteCallback
{
public:
    BLEWind(on_command_callback cback);

    void on_write(int handle, const char* value);

    void setup();

    void send_BLE(const configuration& conf, const all_data& wdata, const Calibration &calib);

    // Sets the value of the table characteristic to an encoded table payload
    // (see CorrectionProtocol.h). Call after setup(), from the main loop.
    void set_correction_table(const uint8_t *payload, size_t len);

    void loop(unsigned long milli_seconds);

    bool is_alive() const;

    void set_device_name(const char* name);

private:
    BTInterface bt;
    bool alive;
    ByteBuffer buffer;
    int ble_command_handle = -1;
    int ble_conf_handle = -1;
    int ble_wind_data_handle = -1;
    int ble_table_handle = -1;
    on_command_callback command_callback;
    unsigned long last_BT_is_alive = 0;
};

#endif