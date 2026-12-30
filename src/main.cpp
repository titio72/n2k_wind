#ifndef NATIVE
#include <Arduino.h>
#include <math.h>
#include <Log.h>

#include "Wind360.h"
#include "WindSpeed.h"
#ifdef USE_MCP320X
#include "WindDirectionMCP320x.h"
#else
#include "WindDirection.h"
#endif
#include "LedDriver.h"
#ifdef SENSOR_SUPPLY_PIN
#include "SensorSupply.h"
#endif
#include "DataAndConf.h"
#include "Calibration.h"
#include "CommandHandler.h"
#include "BLEWind.h"
#include "N2kWind.hpp"
#include "WindSystem.h"
#include "WindCorrection.h"
#include "CorrectionPersistence.h"
#include "CorrectionProtocol.h"
#include "WindOutput.h"

void on_n2k_source(unsigned char old_src, unsigned char new_src);
bool on_calibration_complete(const Range &s_range, const Range &c_range);
void on_ble_command(const char *command);
void on_table_changed(const correction_table &committed);
void on_n2k_message(const tN2kMsg &msg);

#pragma region Global objects
configuration conf;
#ifdef USE_MCP320X
WindDirectionMCP320x wind_direction;
#else
WindDirection wind_direction(COS_PIN, SIN_PIN);
#endif
WindSpeed wind_speed(SPEED_PIN);
Calibration calibration(on_calibration_complete);
BLEWind ble_wind(on_ble_command);
N2KWind n2k_wind(on_n2k_message, on_n2k_source);
ConfPersistence confPersistence;
// BLE commands (NimBLE task) edit table_edit. After each committed edit the
// callback hands the whole table over in table_pending, under table_lock, and
// the main loop adopts it into table_active (see manage_correction_table).
// The main loop never reads table_edit after setup.
correction_table table_edit;
CorrectionPersistence correctionPersistence;
static portMUX_TYPE table_lock = portMUX_INITIALIZER_UNLOCKED;
correction_table table_pending; // guarded by table_lock
bool table_changed = false;     // guarded by table_lock
correction_table table_active;  // used by the main loop only
uint32_t table_id = 0;          // id of table_active
// table_active encoded once (PGN 130900 payload = BLE characteristic value)
uint8_t table_payload[CORRECTION_MAX_PAYLOAD];
size_t table_payload_len = 0;
CommandHandler cmd_handler(conf, confPersistence, calibration, ble_wind, table_edit, correctionPersistence, on_table_changed);
#pragma endregion

#ifdef SENSOR_SUPPLY_PIN
SensorSupply sensor_supply;
static volatile uint32_t sensor_supply_mv = 0;
#endif

// ESP32 hw timer callback
inline void on_timer(unsigned long t_micros)
{
  wind_speed.loop_micros(t_micros);
  wind_direction.loop_micros(t_micros);
  #ifdef SENSOR_SUPPLY_PIN
  static uint8_t n = 0;
  if (++n >= 10) // every 10 ms
  {
    n = 0;
    sensor_supply_mv = analogReadMilliVolts(SENSOR_SUPPLY_PIN);
    sensor_supply.sample(sensor_supply_mv);
  }
  #endif
}

// Makes t the active table and encodes it once: the same payload feeds the
// table_id, the N2K broadcast and the BLE characteristic.
void adopt_table(const correction_table &t)
{
  table_active = t;
  table_payload_len = encode_correction_table(table_active, N2K_MANIFACTURER_CODE, table_payload, sizeof(table_payload));
  table_id = correction_payload_table_id(table_payload, table_payload_len);
}

void _setup()
{
  Serial.begin(115200);
  msleep(1000);

  // read configuration from eeprom
  confPersistence.read(conf);
  correctionPersistence.read(table_edit); // empty + disabled if missing/invalid
  adopt_table(table_edit);
  WindSystem::enable_usb_tracing(true);

  // initialize wind measurement
  wind_speed.setup();
  wind_direction.setup();

  // init system (CPU freq & timers)

  WindSystem::set_timer_callback(on_timer);
  WindSystem::setup();
  
  // initialize n2k
  Log::trace("[N2K] Setting source to {%d} enabled {%d}\n", conf.n2k_source, N2K_ENABLED?1:0);
  n2k_wind.set_source(conf.n2k_source);
  n2k_wind.setup();

  // initialize ble
  ble_wind.set_device_name(conf.ble_name);
  ble_wind.setup();
  ble_wind.set_correction_table(table_payload, table_payload_len);

  Log::trace("[APP] Setup done\n");
}

void update_led(const wind_data &wdata)
{
  LedDriver &led = WindSystem::get_led();
  led.set_bluetooth(ble_wind.is_alive());
  led.set_error(wdata.angle_error);
  led.set_running(true);
}

void do_log(const configuration &conf, const all_data &wdata, const Wind360 &cal_progr)
{
  if (!Log::is_enabled()) return;
  
  Log::trace("[APP] Wind %s Sin/Cos {%d[%d..%d]/%d[%d..%d] %.1f} Dir {%5.1f[%5.1f]} Speed {%.1fKn/%.1fHz} Auto {%d} Err {%d %d} N2K tx {%lu/%lu} rx {%lu} drop {%lu}",
             conf.vane_type ? "ST60" : "ST50",
             wdata.wind.i_sin, conf.sin_range.low(), conf.sin_range.high(),
             wdata.wind.i_cos, conf.cos_range.low(), conf.cos_range.high(),
             wdata.wind.ellipse, wdata.wind.angle, wdata.wind.smooth_angle,
             wdata.wind.speed, wdata.wind.frequency,
             calibration.is_enabled(), wdata.wind.angle_error, wdata.n2k_err,
             (unsigned long)wdata.n2k.sent, (unsigned long)wdata.n2k.failed,
             (unsigned long)wdata.n2k.received, (unsigned long)wdata.n2k.dropped);

  if (cal_progr.size())
  {
    Log::trace(" {%02d/%02d/%02d} {", cal_progr.progress(), cal_progr.size(), cal_progr.buffer_size());
    for (int i = 0; i < cal_progr.buffer_size(); i++)
      Log::trace(" %02x", cal_progr.get_data(i));
    Log::trace(" - %.2f }", cal_progr.get_score());
  }
  Log::trace("\n");
}

void on_ble_command(const char *command)
{
  CommandResult res = cmd_handler.exec_command(command);
}

// Runs on the BLE task, after the table was validated and persisted.
void on_table_changed(const correction_table &committed)
{
  portENTER_CRITICAL(&table_lock);
  table_pending = committed;
  table_changed = true;
  portEXIT_CRITICAL(&table_lock);
}

// Called from n2k_wind.loop() (main loop). The sensor consumes no PGN.
void on_n2k_message(const tN2kMsg &)
{
}

// Adopts the table edited over BLE, then keeps broadcasting it.
// The new table is broadcast before it is used for any sample.
void manage_correction_table(unsigned long t_ms)
{
  static bool broadcast_done = false;
  static unsigned long last_broadcast = 0;
  bool changed = false;
  correction_table copy;
  portENTER_CRITICAL(&table_lock);
  if (table_changed)
  {
    table_changed = false;
    copy = table_pending; // whole table: the BLE task writes it under the same lock
    changed = true;
  }
  portEXIT_CRITICAL(&table_lock);
  if (changed)
  {
    adopt_table(copy);
    Log::trace("[CORR] New table id {%08x} enabled {%d} rows {%d}\n", table_id, table_active.enabled, table_active.n_rows);
    n2k_wind.send_correction_table(table_payload, table_payload_len);
    ble_wind.set_correction_table(table_payload, table_payload_len);
    broadcast_done = true;
    last_broadcast = t_ms;
  }
  else if ((!broadcast_done && t_ms >= CORRECTION_TABLE_FIRST_BROADCAST) ||
           (broadcast_done && (t_ms - last_broadcast) >= CORRECTION_TABLE_BROADCAST_PERIOD))
  {
    n2k_wind.send_correction_table(table_payload, table_payload_len);
    broadcast_done = true;
    last_broadcast = t_ms;
  }
}

void on_n2k_source(unsigned char old_src, unsigned char new_src)
{
  Log::trace("[N2K] Source changed from {%d} to {%d}\n", old_src, new_src);
  conf.n2k_source = new_src;
  confPersistence.write(conf);
}

bool on_calibration_complete(const Range &s_range, const Range &c_range)
{
  if (s_range.is_valid() && c_range.is_valid())
  {
    conf.sin_range.set(s_range);
    conf.cos_range.set(c_range);
    if (confPersistence.write(conf))
    {
      Log::trace("[CAL] Calibration updated : sin {%d %d} cos {%d %d}\n",
               conf.sin_range.low(), conf.sin_range.high(),
               conf.cos_range.low(), conf.cos_range.high());
               return true;
    }
  }
  Log::trace("[CAL] Calibration invalid : sin {%d %d} cos {%d %d}\n",
              conf.sin_range.low(), conf.sin_range.high(),
              conf.cos_range.low(), conf.cos_range.high());
  return false;
}

void _loop()
{
  static all_data current_data;
  unsigned long t_ms = millis();
  static unsigned long t0 = t_ms;
  static unsigned long wind_t0 = t_ms;
  static int x = 0;

  // wind angle: read and sent on the N2K bus
  if (periodic_due(t_ms, wind_t0, WIND_SENSING_PERIOD))
  {
    wind_direction.apply_configuration(conf);
    wind_direction.read_data(current_data.wind, conf, t_ms);
    #ifdef SENSOR_SUPPLY_PIN
    apply_sensor_supply(current_data.wind, sensor_supply.update(sensor_supply_mv, t_ms));
    #endif

    manage_correction_table(t_ms); // a new table goes out before any sample using it
    wind_output out = compute_wind_output(table_active, table_id, current_data.get_out_angle(conf), current_data.wind.speed);
    current_data.correction.table_id = table_id;
    current_data.correction.enabled = table_active.enabled;
    current_data.correction.corrected = out.corrected ? 1 : 0;
    current_data.correction.awa = out.awa;
    current_data.correction.aws = out.aws;
    n2k_wind.send_N2K(out.awa, out.aws, current_data.wind.ellipse, out.status);
  }

  if (check_elapsed(t_ms, t0, MAIN_LOOP_PERIOD_LOW_FREQ))
  {
    current_data.heap = get_free_mem();

    // reload configuration
    wind_speed.apply_configuration(conf);
    calibration.apply_configuration(conf);
    
    // read data
    if (x==0) wind_speed.read_data(current_data.wind, conf, t_ms);
    x = (x + 1) % SPEED_SENSING_PERIOD_MULTIPLIER; // read speed every 4 loops to reduce noise
    
    #ifdef SENSOR_SUPPLY_PIN
    apply_sensor_supply(current_data.wind, sensor_supply.update(sensor_supply_mv, t_ms));
    #endif

    // manage calibration
    if (t_ms > CALIBRATION_SAMPLING_EXCLUSION_PERIOD) // do not sample for X seconds after restart
    {
      calibration.record_reading(current_data.wind.i_sin, current_data.wind.i_cos, current_data.wind.angle);
    }
    set_error(current_data.wind.angle_error, calibration.is_off_calibration(), WIND_ERROR_OFF_CALIBRATION);

    // send data to bluetooth
    ble_wind.send_BLE(conf, current_data, calibration);
    ble_wind.loop(t_ms);

    current_data.n2k_err = n2k_wind.is_n2k_err() ? 1 : 0;
    current_data.n2k = n2k_wind.get_stats();

    // update led
    update_led(current_data.wind);

    WindSystem::loop(t_ms);

    // log data
    do_log(conf, current_data, calibration.get_wind360());
  }

  // Drain the CAN RX queue every pass, not every 250 ms: the TWAI driver
  // queues only 5 frames and drops the rest, so a busy bus could lose
  // address claims and requests addressed to us.
  n2k_wind.loop(t_ms);

  delay(10); // short enough to send wind close to every WIND_SENSING_PERIOD
}

#ifndef PIO_UNIT_TESTING
void setup()
{
  _setup();
}
void loop()
{
  _loop();
}
#endif

#else
#ifndef PIO_UNIT_TESTING
int main()
{
    return 0;
}
#endif
#endif// NATIVE