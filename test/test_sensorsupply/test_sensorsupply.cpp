#include <unity.h>
#include <math.h>
#include "../src/SensorSupply.h"
#include "../src/LedDriver.h"

void setUp(void) {}
void tearDown(void) {}

void test_supply_threshold() { // 6.0 V through 100k/33k = 1489 mV
    TEST_ASSERT_TRUE(sensor_supply_ok(1985)); // 8.0 V
    TEST_ASSERT_TRUE(sensor_supply_ok(1489));
    TEST_ASSERT_FALSE(sensor_supply_ok(1488));
    TEST_ASSERT_FALSE(sensor_supply_ok(0));
}

void test_unpowered_masthead_is_no_signal() {
    wind_data wd; wd.angle = 42; wd.smooth_angle = 42; wd.speed = 12; wd.i_sin = 2048; wd.i_cos = 2048;
    wd.angle_error = WIND_ERROR_OK; wd.speed_error = WIND_ERROR_OK;
    apply_sensor_supply(wd, false);
    TEST_ASSERT_TRUE(isnan(wd.angle)); TEST_ASSERT_TRUE(isnan(wd.smooth_angle)); TEST_ASSERT_TRUE(isnan(wd.speed));
    TEST_ASSERT_EQUAL_UINT16(0, wd.i_sin); TEST_ASSERT_EQUAL_UINT16(0, wd.i_cos); // calibration ignores 0
    TEST_ASSERT_TRUE(wd.angle_error & WIND_ERROR_NO_SIGNAL); TEST_ASSERT_TRUE(wd.speed_error & WIND_ERROR_NO_SIGNAL);
}

void test_powered_masthead_is_untouched() {
    wind_data wd; wd.angle = 42; wd.i_sin = 2048; wd.angle_error = WIND_ERROR_OK;
    apply_sensor_supply(wd, true);
    TEST_ASSERT_EQUAL_DOUBLE(42, wd.angle); TEST_ASSERT_EQUAL_UINT16(2048, wd.i_sin);
    TEST_ASSERT_EQUAL_UINT8(WIND_ERROR_OK, wd.angle_error);
}

void test_status_led() {
    TEST_ASSERT_FALSE(status_led_on(WIND_ERROR_OK, false, 0));
    TEST_ASSERT_TRUE(status_led_on(WIND_ERROR_OK, true, 0));
    TEST_ASSERT_TRUE(status_led_on(WIND_ERROR_OK, true, 500));
    TEST_ASSERT_TRUE(status_led_on(WIND_ERROR_NO_SIGNAL, true, 0)); // blinks: 500 ms on, 500 ms off
    TEST_ASSERT_FALSE(status_led_on(WIND_ERROR_NO_SIGNAL, true, 500));
}

// The angle is an average over the last 200 ms. Right after the supply returns that average still
// holds samples taken without supply, so the first loops (250 ms each) must not be trusted.
void test_supply_must_be_steady() {
    SensorSupply supply;
    TEST_ASSERT_FALSE(supply.update(1985, 0));      // first sight: not proven yet
    TEST_ASSERT_FALSE(supply.update(1985, 499));
    TEST_ASSERT_TRUE(supply.update(1985, 500));
    TEST_ASSERT_FALSE(supply.update(0, 750));       // lost: at once
    TEST_ASSERT_FALSE(supply.update(1985, 1000));   // back, but the average is still mixed
    TEST_ASSERT_FALSE(supply.update(1985, 1250));
    TEST_ASSERT_TRUE(supply.update(1985, 1500));
}

void test_supply_clock_wraps() { // millis() restarts from 0 after 49 days
    SensorSupply supply;
    TEST_ASSERT_FALSE(supply.update(1985, (uint32_t)-250));
    TEST_ASSERT_FALSE(supply.update(1985, 0));
    TEST_ASSERT_TRUE(supply.update(1985, 250));
}

// A dip shorter than one loop is seen by the 1 ms timer, not by the loop.
void test_short_dip_is_remembered() {
    SensorSupply supply;
    supply.update(1985, 0);
    TEST_ASSERT_TRUE(supply.update(1985, 500));
    supply.sample(0);
    TEST_ASSERT_FALSE(supply.update(1985, 750));
    TEST_ASSERT_TRUE(supply.update(1985, 1250));
}

int main(int, char **) {
    UNITY_BEGIN();
    RUN_TEST(test_supply_threshold);
    RUN_TEST(test_unpowered_masthead_is_no_signal);
    RUN_TEST(test_powered_masthead_is_untouched);
    RUN_TEST(test_status_led);
    RUN_TEST(test_supply_must_be_steady);
    RUN_TEST(test_supply_clock_wraps);
    RUN_TEST(test_short_dip_is_remembered);
    return UNITY_END();
}
