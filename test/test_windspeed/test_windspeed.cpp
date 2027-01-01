#include <unity.h>
#include "../src/SpeedWindow.h"
#include "../src/WindSpeed.h"
#include "../src/DataAndConf.h"

void setUp(void) {}
void tearDown(void) {}

// Plays a signal of the given frequency from t (us), for duration us. duty: share of the cycle spent high.
// Returns the time of the last edge.
static uint32_t play(SpeedWindow &w, uint32_t t, double hz, uint32_t duration, double duty = 0.5)
{
    double period = 1e6 / hz;
    uint32_t last = t;
    for (double c = 0; c < duration; c += period) {
        w.edge(t + (uint32_t)c);
        last = t + (uint32_t)(c + period * duty);
        w.edge(last);
    }
    return last;
}

static void check_steady(double hz, double duty, uint32_t t0 = 0)
{
    SpeedWindow w;
    uint32_t t = play(w, t0, hz, 8000000, duty);
    TEST_ASSERT_DOUBLE_WITHIN(hz * 0.001, hz, w.frequency(t));
}

void test_light_wind_is_not_rounded() {
    check_steady(0.4, 0.5);
    check_steady(0.7, 0.5);
    check_steady(1.3, 0.5);
    check_steady(2.2, 0.5);
}

void test_strong_wind() { check_steady(45.3, 0.5); }

void test_duty_cycle_does_not_matter() {
    check_steady(0.7, 0.2);
    check_steady(1.3, 0.8);
}

void test_micros_wraps() { check_steady(1.3, 0.5, (uint32_t)-7500000); }

void test_still_cups_are_zero() {
    SpeedWindow w;
    TEST_ASSERT_EQUAL_DOUBLE(0.0, w.frequency(5000000));
}

// 1 Hz, then nothing: the cycle in progress is already longer than one second, so the speed is lower.
void test_lull_shows_before_the_next_edge() {
    SpeedWindow w;
    uint32_t t = play(w, 0, 1.0, 5000000);
    TEST_ASSERT_DOUBLE_WITHIN(0.001, 1.0, w.frequency(t + 400000));
    TEST_ASSERT_DOUBLE_WITHIN(0.001, 0.5, w.frequency(t + 1500000)); // 2 s since the edge before the last
    TEST_ASSERT_EQUAL_DOUBLE(0.0, w.frequency(t + 3600000));
}

void test_restart_forgets_the_time_spent_still() {
    SpeedWindow w;
    uint32_t t = play(w, 0, 1.0, 5000000);
    TEST_ASSERT_EQUAL_DOUBLE(0.0, w.frequency(t + 10000000));
    t = play(w, t + 10000000, 2.0, 2000000);
    TEST_ASSERT_DOUBLE_WITHIN(0.002, 2.0, w.frequency(t));
}

// Bounces longer than the sensor's 10 ms filter: one extra cycle, not a gust of 40 kn.
void test_bounce_is_not_a_gust() {
    SpeedWindow w;
    w.edge(5000000); w.edge(5012000); w.edge(5024000);
    TEST_ASSERT_TRUE(w.frequency(5030000) <= 1.0);
    SpeedWindow w2;
    uint32_t t = play(w2, 0, 0.8, 5000000);
    w2.edge(t + 12000); w2.edge(t + 24000);
    TEST_ASSERT_TRUE(w2.frequency(t + 30000) <= 0.8 + 1.0);
}

// ---------- WindSpeed: 1 ms timer + a read every 100 ms ----------

static void run(WindSpeed &speed, configuration &conf, wind_data &wd, double hz, int ms)
{
    for (int i = 1; i <= ms; i++) {
        speed.loop_micros(i * 1000UL, (int)(i * 2 * hz / 1000.0));
        if (i % 100 == 0) speed.read_data(wd, conf, i);
    }
}

void test_wind_speed_st60_one_hz_is_one_knot() {
    WindSpeed speed(5);
    configuration conf;
    conf.vane_type = VANE_TYPE_ST60;
    conf.speed_smoothing = 100;
    speed.apply_configuration(conf);
    wind_data wd;
    run(speed, conf, wd, 1.3, 6000);
    TEST_ASSERT_DOUBLE_WITHIN(0.01, 1.3, wd.frequency);
    TEST_ASSERT_DOUBLE_WITHIN(0.01, 1.3 * conf.get_speed_adjustement(), wd.speed);
    TEST_ASSERT_EQUAL_UINT8(WIND_ERROR_OK, wd.speed_error);
}

void test_wind_speed_smoothing() { // 50% in 250 ms
    WindSpeed speed(5);
    configuration conf;
    conf.speed_smoothing = 100;
    wind_data wd;
    run(speed, conf, wd, 10, 3000);
    TEST_ASSERT_DOUBLE_WITHIN(0.1, 10.0, wd.frequency);
    conf.speed_smoothing = 50;
    speed.loop_micros(20000000UL, 60); // still
    for (int i = 0; i < 5; i++) speed.read_data(wd, conf, 20000 + i * 100); // 5 x 100 ms: a quarter is left
    TEST_ASSERT_DOUBLE_WITHIN(0.05, 2.5, wd.frequency);
}

void test_wind_speed_recovers_after_no_supply() {
    WindSpeed speed(5);
    configuration conf;
    wind_data wd;
    wd.frequency = NAN; wd.speed = NAN; // see apply_sensor_supply
    run(speed, conf, wd, 10, 6000);
    TEST_ASSERT_DOUBLE_WITHIN(0.1, 10.0, wd.frequency);
}

void test_no_pin_is_no_signal() {
    WindSpeed speed(-1);
    configuration conf;
    wind_data wd;
    wd.speed_error = WIND_ERROR_OK;
    speed.read_data(wd, conf, 1000);
    TEST_ASSERT_EQUAL_UINT8(WIND_ERROR_NO_SIGNAL, wd.speed_error);
}

int main(int, char **) {
    UNITY_BEGIN();
    RUN_TEST(test_light_wind_is_not_rounded);
    RUN_TEST(test_strong_wind);
    RUN_TEST(test_duty_cycle_does_not_matter);
    RUN_TEST(test_micros_wraps);
    RUN_TEST(test_still_cups_are_zero);
    RUN_TEST(test_lull_shows_before_the_next_edge);
    RUN_TEST(test_restart_forgets_the_time_spent_still);
    RUN_TEST(test_bounce_is_not_a_gust);
    RUN_TEST(test_wind_speed_st60_one_hz_is_one_knot);
    RUN_TEST(test_wind_speed_smoothing);
    RUN_TEST(test_wind_speed_recovers_after_no_supply);
    RUN_TEST(test_no_pin_is_no_signal);
    return UNITY_END();
}
