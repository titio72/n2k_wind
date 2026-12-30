#include <unity.h>
#include "../src/N2kError.h"

void setUp(void) {}
void tearDown(void) {}

void test_no_error_while_sends_succeed(void) {
    N2kErrorMonitor m;
    TEST_ASSERT_FALSE(m.update(0, true, 0));
    TEST_ASSERT_FALSE(m.update(10000, true, 0));
}

void test_a_failed_send_clears_after_the_hold(void) {
    N2kErrorMonitor m;
    TEST_ASSERT_TRUE(m.update(1000, true, 1));
    TEST_ASSERT_TRUE(m.update(1000 + N2K_ERROR_HOLD - 1, true, 1));
    TEST_ASSERT_FALSE(m.update(1000 + N2K_ERROR_HOLD, true, 1));
}

void test_a_new_failure_restarts_the_hold(void) {
    N2kErrorMonitor m;
    m.update(1000, true, 1);
    m.update(4000, true, 2);
    TEST_ASSERT_TRUE(m.update(4000 + N2K_ERROR_HOLD - 1, true, 2));
    TEST_ASSERT_FALSE(m.update(4000 + N2K_ERROR_HOLD, true, 2));
}

void test_a_closed_interface_is_an_error(void) {
    N2kErrorMonitor m;
    TEST_ASSERT_TRUE(m.update(1000, false, 0));
    TEST_ASSERT_FALSE(m.update(1010, true, 0));
}

void test_an_old_failure_stays_cleared_when_the_clock_wraps(void) {
    N2kErrorMonitor m;
    m.update(1000, true, 1);
    m.update(1000 + N2K_ERROR_HOLD, true, 1);
    TEST_ASSERT_FALSE(m.update(1001, true, 1));
}

int main(int, char **) {
    UNITY_BEGIN();
    RUN_TEST(test_no_error_while_sends_succeed);
    RUN_TEST(test_a_failed_send_clears_after_the_hold);
    RUN_TEST(test_a_new_failure_restarts_the_hold);
    RUN_TEST(test_a_closed_interface_is_an_error);
    RUN_TEST(test_an_old_failure_stays_cleared_when_the_clock_wraps);
    return UNITY_END();
}
