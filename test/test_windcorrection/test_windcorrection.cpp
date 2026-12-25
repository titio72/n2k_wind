#include <unity.h>
#include <math.h>
#include <string.h>
#include "../src/WindCorrection.h"

#define TOL 1e-3

static correction_table make_t1()
{
    correction_table t;
    correction_clear(t);
    t.enabled = 1;
    t.n_rows = 2;
    t.rows[0] = {60, {{45, -60, 0}, {95, -40, 0}, {150, -20, 0}}};
    t.rows[1] = {100, {{40, -35, 0}, {95, -10, 0}, {150, 20, 5}}};
    return t;
}

static correction_row make_row(uint16_t aws)
{
    return {aws, {{40, -35, 0}, {95, -10, 0}, {150, 20, 5}}};
}

static double circ_diff(double a, double b)
{
    double d = fmod(a - b + 540.0, 360.0) - 180.0;
    return fabs(d);
}

void setUp(void) {}
void tearDown(void) {}

// ---------------------------------------------------------------- lookup

static void check_lookup(double aws, double awa, double exp_da, double exp_ds)
{
    correction_table t = make_t1();
    double da = NAN, ds = NAN;
    correction_lookup(t, aws, awa, da, ds);
    TEST_ASSERT_DOUBLE_WITHIN(TOL, exp_da, da);
    TEST_ASSERT_DOUBLE_WITHIN(TOL, exp_ds, ds);
}

void test_lookup_on_anchor(void) { check_lookup(10, 40, -3.5, 0.0); }
void test_lookup_taper_bow(void) { check_lookup(10, 20, -1.75, 0.0); }
void test_lookup_zero_at_bow(void) { check_lookup(10, 0, 0.0, 0.0); }
void test_lookup_zero_at_stern(void) { check_lookup(10, 180, 0.0, 0.0); }
void test_lookup_taper_stern(void) { check_lookup(10, 165, 1.0, 0.25); }
void test_lookup_between_anchors(void) { check_lookup(10, 67.5, -2.25, 0.0); }
void test_lookup_between_rows(void) { check_lookup(8, 95, -2.5, 0.0); }
void test_lookup_clamped_below(void) { check_lookup(3, 95, -4.0, 0.0); }
void test_lookup_clamped_above(void) { check_lookup(20, 95, -1.0, 0.0); }

// ---------------------------------------------------------- correct_wind

static void check_correct(double awa, double aws, double exp_awa, double exp_aws)
{
    correction_table t = make_t1();
    double oa = NAN, os = NAN;
    TEST_ASSERT_TRUE(correct_wind(t, awa, aws, oa, os));
    TEST_ASSERT_DOUBLE_WITHIN(TOL, exp_awa, oa);
    TEST_ASSERT_DOUBLE_WITHIN(TOL, exp_aws, os);
}

void test_correct_upwind(void) { check_correct(40, 15, 36.5, 15.0); }
void test_correct_upwind_port_mirror(void) { check_correct(320, 15, 323.5, 15.0); }
void test_correct_reaching(void) { check_correct(95, 12, 94.0, 12.0); }
void test_correct_downwind(void) { check_correct(150, 20, 152.0, 20.5); }
void test_correct_downwind_between_rows(void) { check_correct(150, 8, 150.0, 8.25); }
void test_correct_light_air(void) { check_correct(40, 4, 34.6667, 4.0); }
void test_correct_below_first_anchor(void) { check_correct(20, 8, 17.7917, 8.0); }
void test_correct_near_stern(void) { check_correct(170, 8, 170.0, 8.0833); }
void test_correct_dead_ahead(void) { check_correct(0, 10, 0.0, 10.0); }
void test_correct_dead_astern(void) { check_correct(180, 10, 180.0, 10.0); }

void test_correct_continuous_across_bow(void)
{
    correction_table t = make_t1();
    double a1, s1, a2, s2;
    TEST_ASSERT_TRUE(correct_wind(t, 0.1, 15, a1, s1));
    TEST_ASSERT_TRUE(correct_wind(t, 359.9, 15, a2, s2));
    TEST_ASSERT_TRUE(circ_diff(a1, a2) < 0.5);
    TEST_ASSERT_DOUBLE_WITHIN(0.05, s1, s2);
}

void test_correct_continuous_across_stern(void)
{
    correction_table t = make_t1();
    double a1, s1, a2, s2;
    TEST_ASSERT_TRUE(correct_wind(t, 179.9, 15, a1, s1));
    TEST_ASSERT_TRUE(correct_wind(t, 180.1, 15, a2, s2));
    TEST_ASSERT_TRUE(circ_diff(a1, a2) < 0.5);
    TEST_ASSERT_DOUBLE_WITHIN(0.05, s1, s2);
}

static void check_passthrough(const correction_table &t, double awa, double aws)
{
    double oa = 12345, os = 12345;
    TEST_ASSERT_FALSE(correct_wind(t, awa, aws, oa, os));
    if (isnan(awa)) TEST_ASSERT_TRUE(isnan(oa)); else TEST_ASSERT_EQUAL_DOUBLE(awa, oa);
    if (isnan(aws)) TEST_ASSERT_TRUE(isnan(os)); else TEST_ASSERT_EQUAL_DOUBLE(aws, os);
}

void test_correct_disabled_passthrough(void)
{
    correction_table t = make_t1();
    t.enabled = 0;
    check_passthrough(t, 40, 15);
}

void test_correct_empty_passthrough(void)
{
    correction_table t;
    correction_clear(t);
    t.enabled = 1;
    check_passthrough(t, 40, 15);
}

void test_correct_nan_passthrough(void)
{
    correction_table t = make_t1();
    check_passthrough(t, NAN, 15);
    check_passthrough(t, 40, NAN);
}

// Review finding: cups stopped (AWS 0) must not fabricate a correction.
void test_correct_no_wind_passthrough(void)
{
    correction_table t = make_t1();
    check_passthrough(t, 40, 0);
    check_passthrough(t, 300, 0.05);
}

// Output angle must increase monotonically (circularly) as AWA sweeps 0..360.
void test_correct_monotonic_sweep(void)
{
    correction_table t = make_t1();
    const double speeds[] = {15, 4, 30, 8};
    for (double sp : speeds)
    {
        double prev = NAN;
        for (int i = 0; i <= 3600; i++)
        {
            double oa, os;
            TEST_ASSERT_TRUE(correct_wind(t, i / 10.0, sp, oa, os));
            // 360 and 0 are the same direction
            if (!isnan(prev))
            {
                double step = fmod(oa - prev + 540.0, 360.0) - 180.0;
                TEST_ASSERT_TRUE(step >= 0.0 && step < 1.0);
            }
            prev = oa;
        }
    }
}

// Spec "Testing": correct, then invert (fixed point, as the offline analysis
// does), gives back the original within 0.05 deg and 0.05 kn.
static void invert(const correction_table &t, double awa, double aws,
                   double &raw_awa, double &raw_aws)
{
    double sign = awa > 180 ? -1.0 : 1.0;
    double cabs = awa > 180 ? 360.0 - awa : awa;
    double rabs = cabs, rs = aws;
    for (int i = 0; i < 10; i++)
    {
        double da, ds;
        correction_lookup(t, rs, rabs, da, ds);
        rabs = cabs - da;
        rs = aws - ds;
    }
    raw_awa = fmod(sign * rabs + 360.0, 360.0);
    raw_aws = rs;
}

void test_roundtrip_inversion(void)
{
    correction_table t = make_t1();
    const double cases[][2] = {{40, 15}, {320, 15}, {95, 12}, {150, 20}, {150, 8},
                               {40, 4}, {20, 8}, {170, 8}, {250, 9}};
    for (auto &c : cases)
    {
        double oa, os, ra, rs;
        TEST_ASSERT_TRUE(correct_wind(t, c[0], c[1], oa, os));
        invert(t, oa, os, ra, rs);
        TEST_ASSERT_TRUE(circ_diff(ra, c[0]) < 0.05);
        TEST_ASSERT_DOUBLE_WITHIN(0.05, c[1], rs);
    }
}

// --------------------------------------------------------- edit operations

void test_upsert_orders_and_replaces(void)
{
    correction_table t;
    correction_clear(t);
    TEST_ASSERT_TRUE(correction_upsert(t, make_row(100)));
    TEST_ASSERT_TRUE(correction_upsert(t, make_row(60)));
    TEST_ASSERT_EQUAL_UINT8(2, t.n_rows);
    TEST_ASSERT_EQUAL_UINT16(60, t.rows[0].aws);
    TEST_ASSERT_EQUAL_UINT16(100, t.rows[1].aws);

    correction_row r = make_row(100);
    r.anchors[0].d_angle = -50;
    TEST_ASSERT_TRUE(correction_upsert(t, r));
    TEST_ASSERT_EQUAL_UINT8(2, t.n_rows);
    TEST_ASSERT_EQUAL_INT16(-50, t.rows[1].anchors[0].d_angle);
}

void test_upsert_full_table_rejected(void)
{
    correction_table t;
    correction_clear(t);
    for (int i = 0; i < CORRECTION_MAX_ROWS; i++)
        TEST_ASSERT_TRUE(correction_upsert(t, make_row(10 * (i + 1))));
    correction_table before = t;
    TEST_ASSERT_FALSE(correction_upsert(t, make_row(500)));
    TEST_ASSERT_EQUAL_MEMORY(&before, &t, sizeof(t));
}

void test_upsert_invalid_rows_rejected(void)
{
    correction_table t = make_t1();
    correction_table before = t;
    correction_row r;

    r = make_row(80); r.anchors[0].angle = 0;
    TEST_ASSERT_FALSE(correction_upsert(t, r));
    r = make_row(80); r.anchors[1].angle = r.anchors[0].angle;
    TEST_ASSERT_FALSE(correction_upsert(t, r));
    r = make_row(80); r.anchors[0].d_angle = 301;
    TEST_ASSERT_FALSE(correction_upsert(t, r));
    TEST_ASSERT_EQUAL_MEMORY(&before, &t, sizeof(t));
}

// Review finding: rows whose correction slope would fold the output
// (or break the router's fixed-point inversion) are rejected.
void test_row_rejects_folding_slopes(void)
{
    correction_row r;
    r = {60, {{5, -100, 0}, {95, -10, 0}, {150, 0, 0}}};     // -10 deg at 5 deg: folds across the bow
    TEST_ASSERT_FALSE(correction_row_valid(r));
    r = {60, {{40, 0, 0}, {95, 0, 0}, {170, 300, 0}}};       // +30 deg at 170: folds across the stern
    TEST_ASSERT_FALSE(correction_row_valid(r));
    r = {60, {{40, 300, 0}, {50, -300, 0}, {150, 0, 0}}};    // mid-range fold
    TEST_ASSERT_FALSE(correction_row_valid(r));
    r = {60, {{45, 0, -40}, {95, 0, -40}, {150, 0, -40}}};   // -4 kn at 6 kn AWS
    TEST_ASSERT_FALSE(correction_row_valid(r));
    // limits are inclusive
    r = {60, {{40, -200, 30}, {95, 75, 30}, {150, -75, 30}}};
    TEST_ASSERT_TRUE(correction_row_valid(r));
}

void test_table_rejects_steep_speed_change_between_rows(void)
{
    correction_table t;
    correction_clear(t);
    TEST_ASSERT_TRUE(correction_upsert(t, {60, {{45, 0, 0}, {95, 0, 0}, {150, 0, 0}}}));
    correction_table before = t;
    // +3 kn over 4 kn of AWS
    TEST_ASSERT_FALSE(correction_upsert(t, {100, {{45, 0, 30}, {95, 0, 0}, {150, 0, 0}}}));
    TEST_ASSERT_EQUAL_MEMORY(&before, &t, sizeof(t));
    t.n_rows = 2;
    t.rows[1] = {100, {{45, 0, 30}, {95, 0, 0}, {150, 0, 0}}};
    TEST_ASSERT_FALSE(correction_table_valid(t));
}

// Review finding: the slope between rows must hold at every angle, not only
// between anchors with the same index. These rows have different anchor
// angles, so an anchor-by-anchor comparison sees no difference at all.
void test_table_rejects_steep_speed_change_with_different_anchor_angles(void)
{
    correction_table t;
    correction_clear(t);
    t.n_rows = 2;
    // +1 kn peak at 20 deg; the second row is flat there. 1 kn over 1 kn of AWS.
    t.rows[0] = {100, {{10, 0, 0}, {20, 0, 10}, {30, 0, 0}}};
    t.rows[1] = {110, {{100, 0, 0}, {110, 0, 10}, {170, 0, 0}}};
    TEST_ASSERT_FALSE(correction_table_valid(t));

    // peak of the first row falls inside a segment of the second row
    t.rows[0] = {100, {{50, 0, 0}, {60, 0, 10}, {70, 0, 0}}};
    t.rows[1] = {110, {{40, 0, 0}, {95, 0, 0}, {150, 0, 0}}};
    TEST_ASSERT_FALSE(correction_table_valid(t));

    // upsert refuses it and leaves the table alone
    correction_table u;
    correction_clear(u);
    TEST_ASSERT_TRUE(correction_upsert(u, {100, {{50, 0, 0}, {60, 0, 10}, {70, 0, 0}}}));
    correction_table before = u;
    TEST_ASSERT_FALSE(correction_upsert(u, {110, {{40, 0, 0}, {95, 0, 0}, {150, 0, 0}}}));
    TEST_ASSERT_EQUAL_MEMORY(&before, &u, sizeof(u));
}

void test_table_accepts_gentle_speed_change_with_different_anchor_angles(void)
{
    correction_table t;
    correction_clear(t);
    t.n_rows = 2;
    t.rows[0] = {100, {{10, 0, 0}, {20, 0, 0}, {30, 0, 0}}};
    // 1 kn over 2 kn of AWS: exactly on the limit (inclusive)
    t.rows[1] = {120, {{40, 0, 10}, {95, 0, 0}, {150, 0, 0}}};
    TEST_ASSERT_TRUE(correction_table_valid(t));
    // just over
    t.rows[1].anchors[0].d_speed = 11;
    TEST_ASSERT_FALSE(correction_table_valid(t));
}

void test_delete(void)
{
    correction_table t = make_t1();
    TEST_ASSERT_TRUE(correction_delete(t, 60));
    TEST_ASSERT_EQUAL_UINT8(1, t.n_rows);
    TEST_ASSERT_EQUAL_UINT16(100, t.rows[0].aws);
    TEST_ASSERT_FALSE(correction_delete(t, 60));
    TEST_ASSERT_EQUAL_UINT8(1, t.n_rows);
}

void test_table_valid(void)
{
    correction_table t = make_t1();
    TEST_ASSERT_TRUE(correction_table_valid(t));
    t.enabled = 2;
    TEST_ASSERT_FALSE(correction_table_valid(t));
    t = make_t1();
    t.rows[1].aws = 60;
    TEST_ASSERT_FALSE(correction_table_valid(t));
    t = make_t1();
    t.n_rows = 11;
    TEST_ASSERT_FALSE(correction_table_valid(t));
}

// ------------------------------------------------------------------ parse

void test_parse_row(void)
{
    correction_row r;
    TEST_ASSERT_TRUE(parse_correction_row("10.0,40,-3.5,0.0,95,-1.0,0.0,150,2.0,0.5", r));
    TEST_ASSERT_EQUAL_UINT16(100, r.aws);
    TEST_ASSERT_EQUAL_UINT8(40, r.anchors[0].angle);
    TEST_ASSERT_EQUAL_INT16(-35, r.anchors[0].d_angle);
    TEST_ASSERT_EQUAL_INT16(0, r.anchors[0].d_speed);
    TEST_ASSERT_EQUAL_UINT8(95, r.anchors[1].angle);
    TEST_ASSERT_EQUAL_INT16(-10, r.anchors[1].d_angle);
    TEST_ASSERT_EQUAL_INT16(0, r.anchors[1].d_speed);
    TEST_ASSERT_EQUAL_UINT8(150, r.anchors[2].angle);
    TEST_ASSERT_EQUAL_INT16(20, r.anchors[2].d_angle);
    TEST_ASSERT_EQUAL_INT16(5, r.anchors[2].d_speed);
}

void test_parse_row_rejects_malformed(void)
{
    correction_row r;
    TEST_ASSERT_FALSE(parse_correction_row("10.0,40,-3.5", r));
    TEST_ASSERT_FALSE(parse_correction_row("10.0,40,-3.5,0.0,95,-1.0,0.0,150,2.0,0.5,1", r));
    TEST_ASSERT_FALSE(parse_correction_row("10.0,40,x,0,95,-1,0,150,2,0.5", r));
    TEST_ASSERT_FALSE(parse_correction_row("", r));
    TEST_ASSERT_FALSE(parse_correction_row("10.0,0,-3.5,0.0,95,-1.0,0.0,150,2.0,0.5", r));
    TEST_ASSERT_FALSE(parse_correction_row("10.0,40,-3.5,0.0,95,-1.0,0.0,180,2.0,0.5", r));
}

void test_zero_ds_leaves_speed_unchanged(void)
{
    correction_table t = make_t1();
    t.rows[1].anchors[2].d_speed = 0;
    double a, s;
    for (double awa = 0; awa < 360; awa += 7.5)
    {
        TEST_ASSERT_TRUE(correct_wind(t, awa, 12.3, a, s));
        TEST_ASSERT_EQUAL_DOUBLE(12.3, s);
    }
}

void test_input_angle_is_normalized(void)
{
    correction_table t = make_t1();
    double a, s;
    TEST_ASSERT_TRUE(correct_wind(t, -40, 15, a, s));
    TEST_ASSERT_DOUBLE_WITHIN(1e-6, 323.5, a);
    TEST_ASSERT_TRUE(correct_wind(t, 400, 15, a, s));
    TEST_ASSERT_DOUBLE_WITHIN(1e-6, 36.5, a);
    TEST_ASSERT_TRUE(correct_wind(t, 360, 15, a, s));
    TEST_ASSERT_DOUBLE_WITHIN(1e-6, 0.0, a);
}

void test_light_air_negative_ds_stops_at_zero(void)
{
    correction_table t;
    correction_clear(t);
    correction_row r;
    TEST_ASSERT_TRUE(parse_correction_row("6,45,-6,-3,95,-4,-3,150,-2,-3", r));
    TEST_ASSERT_TRUE(correction_upsert(t, r));
    t.enabled = 1;
    double a, s;
    TEST_ASSERT_TRUE(correct_wind(t, 45, 1.0, a, s));
    TEST_ASSERT_DOUBLE_WITHIN(1e-6, 39.0, a);
    TEST_ASSERT_EQUAL_DOUBLE(0.0, s);
}

void test_starting_table_is_accepted(void)
{
    const char *rows[] = {
        "5,30,-12.6,0,90,-12.6,0,150,-12.6,0", "6,30,-10.3,0,90,-10.3,0,150,-10.3,0",
        "8,30,-8.0,0,90,-8.0,0,150,-8.0,0",    "10,30,-6.9,0,90,-6.9,0,150,-6.9,0",
        "15,30,-5.8,0,90,-5.8,0,150,-5.8,0",   "20,30,-5.5,0,90,-5.5,0,150,-5.5,0",
        "30,30,-5.2,0,90,-5.2,0,150,-5.2,0"};
    correction_table t;
    correction_clear(t);
    for (const char *s : rows)
    {
        correction_row r;
        TEST_ASSERT_TRUE(parse_correction_row(s, r));
        TEST_ASSERT_TRUE(correction_upsert(t, r));
    }
    for (double aws = 5; aws <= 30; aws += 0.5)
    {
        double da, ds;
        correction_lookup(t, aws, 40, da, ds);
        TEST_ASSERT_DOUBLE_WITHIN(0.3, -(5.0 + 1.9 * (10 / aws) * (10 / aws)), da);
        TEST_ASSERT_EQUAL_DOUBLE(0.0, ds);
    }
}

int runUnityTests(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_lookup_on_anchor);
    RUN_TEST(test_lookup_taper_bow);
    RUN_TEST(test_lookup_zero_at_bow);
    RUN_TEST(test_lookup_zero_at_stern);
    RUN_TEST(test_lookup_taper_stern);
    RUN_TEST(test_lookup_between_anchors);
    RUN_TEST(test_lookup_between_rows);
    RUN_TEST(test_lookup_clamped_below);
    RUN_TEST(test_lookup_clamped_above);
    RUN_TEST(test_correct_upwind);
    RUN_TEST(test_correct_upwind_port_mirror);
    RUN_TEST(test_correct_reaching);
    RUN_TEST(test_correct_downwind);
    RUN_TEST(test_correct_downwind_between_rows);
    RUN_TEST(test_correct_light_air);
    RUN_TEST(test_correct_below_first_anchor);
    RUN_TEST(test_correct_near_stern);
    RUN_TEST(test_correct_dead_ahead);
    RUN_TEST(test_correct_dead_astern);
    RUN_TEST(test_correct_continuous_across_bow);
    RUN_TEST(test_correct_continuous_across_stern);
    RUN_TEST(test_correct_disabled_passthrough);
    RUN_TEST(test_correct_empty_passthrough);
    RUN_TEST(test_correct_nan_passthrough);
    RUN_TEST(test_correct_no_wind_passthrough);
    RUN_TEST(test_correct_monotonic_sweep);
    RUN_TEST(test_roundtrip_inversion);
    RUN_TEST(test_upsert_orders_and_replaces);
    RUN_TEST(test_upsert_full_table_rejected);
    RUN_TEST(test_upsert_invalid_rows_rejected);
    RUN_TEST(test_row_rejects_folding_slopes);
    RUN_TEST(test_table_rejects_steep_speed_change_between_rows);
    RUN_TEST(test_table_rejects_steep_speed_change_with_different_anchor_angles);
    RUN_TEST(test_table_accepts_gentle_speed_change_with_different_anchor_angles);
    RUN_TEST(test_delete);
    RUN_TEST(test_table_valid);
    RUN_TEST(test_parse_row);
    RUN_TEST(test_parse_row_rejects_malformed);
    RUN_TEST(test_zero_ds_leaves_speed_unchanged);
    RUN_TEST(test_input_angle_is_normalized);
    RUN_TEST(test_light_air_negative_ds_stops_at_zero);
    RUN_TEST(test_starting_table_is_accepted);
    return UNITY_END();
}

int main(int argc, char **argv)
{
    (void)argc;
    (void)argv;
    return runUnityTests();
}
