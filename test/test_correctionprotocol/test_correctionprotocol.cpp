#include <unity.h>
#include <string.h>
#include <math.h>
#include "../src/WindCorrection.h"
#include "../src/CorrectionProtocol.h"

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

static const uint8_t T1_PAYLOAD[] = {
    0xFE, 0x9F, 0x01, 0x02, 0xB5, 0x0E, 0xA0, 0xA2, 0x03, 0x02, 0x3C, 0x00, 0x2D, 0xC4, 0xFF, 0x00, 0x00, 0x5F, 0xD8, 0xFF, 0x00, 0x00, 0x96, 0xEC, 0xFF, 0x00, 0x00, 0x64, 0x00, 0x28, 0xDD, 0xFF, 0x00, 0x00, 0x5F, 0xF6, 0xFF, 0x00, 0x00, 0x96, 0x14, 0x00, 0x05, 0x00};

void setUp(void) {}
void tearDown(void) {}

void test_crc32_check_value(void)
{
    TEST_ASSERT_EQUAL_HEX32(0xCBF43926, crc32_ieee((const uint8_t *)"123456789", 9));
}

void test_encode_t1_golden(void)
{
    correction_table t = make_t1();
    uint8_t buf[CORRECTION_MAX_PAYLOAD];
    size_t n = encode_correction_table(t, 2046, buf, sizeof(buf));
    TEST_ASSERT_EQUAL_UINT32(sizeof(T1_PAYLOAD), n);
    TEST_ASSERT_EQUAL_HEX8_ARRAY(T1_PAYLOAD, buf, sizeof(T1_PAYLOAD));
}

void test_table_ids(void)
{
    correction_table t = make_t1();
    TEST_ASSERT_EQUAL_HEX32(0xA2A00EB5, correction_table_id(t));
    t.enabled = 0;
    TEST_ASSERT_EQUAL_HEX32(0x37D0DA20, correction_table_id(t));
    correction_clear(t);
    TEST_ASSERT_EQUAL_HEX32(0x73EF707D, correction_table_id(t));
}

// The same rows published by the true-wind firmware (payload version 1) had this id.
void test_id_differs_from_true_wind_scheme(void)
{
    TEST_ASSERT_TRUE(correction_table_id(make_t1()) != 0x5330A1DEUL);
}

// Encoding once is enough: the table_id is in the payload header.
void test_payload_table_id_matches_table_id(void)
{
    correction_table t = make_t1();
    uint8_t buf[CORRECTION_MAX_PAYLOAD];
    size_t n = encode_correction_table(t, 0x123, buf, sizeof(buf));
    TEST_ASSERT_TRUE(n > 0);
    TEST_ASSERT_EQUAL_HEX32(correction_table_id(t), correction_payload_table_id(buf, n));
    correction_clear(t);
    n = encode_correction_table(t, 0x123, buf, sizeof(buf));
    TEST_ASSERT_EQUAL_HEX32(0x73EF707D, correction_payload_table_id(buf, n));
    TEST_ASSERT_EQUAL_HEX32(0, correction_payload_table_id(buf, 7));
    TEST_ASSERT_EQUAL_HEX32(0, correction_payload_table_id(nullptr, 20));
}

void test_full_table_size(void)
{
    correction_table t;
    correction_clear(t);
    for (int i = 0; i < CORRECTION_MAX_ROWS; i++)
        correction_upsert(t, {(uint16_t)(10 * (i + 1)), {{40, -35, 0}, {95, -10, 0}, {150, 20, 5}}});
    TEST_ASSERT_EQUAL_UINT8(CORRECTION_MAX_ROWS, t.n_rows);
    uint8_t buf[CORRECTION_MAX_PAYLOAD];
    TEST_ASSERT_EQUAL_UINT32(180, encode_correction_table(t, 2046, buf, sizeof(buf)));
}

void test_buffer_too_small(void)
{
    correction_table t = make_t1();
    uint8_t buf[CORRECTION_MAX_PAYLOAD];
    TEST_ASSERT_EQUAL_UINT32(0, encode_correction_table(t, 2046, buf, 43));
}

// PGN 130306 byte 7: bit 3 corrected, bits 4-7 table_id low nibble.
void test_status_byte(void)
{
    TEST_ASSERT_EQUAL_HEX8(0xE8, wind_status_byte(true, 0x5330A1DE));
    TEST_ASSERT_EQUAL_HEX8(0x08, wind_status_byte(true, 0x41D912F0));
    TEST_ASSERT_EQUAL_HEX8(0x00, wind_status_byte(false, 0x5330A1DE));
}

// PGN 130306 byte 6: ellipse x100, 0..254, 0xFF n/a. Matches the low byte of
// the old 2-byte encoding for ellipse < 2.55, whose high byte (now byte 7)
// was 0 = "uncorrected".
void test_ellipse_byte(void)
{
    TEST_ASSERT_EQUAL_HEX8(100, wind_ellipse_byte(1.0));
    TEST_ASSERT_EQUAL_HEX8(123, wind_ellipse_byte(1.234));
    TEST_ASSERT_EQUAL_HEX8(0, wind_ellipse_byte(0.0));
    TEST_ASSERT_EQUAL_HEX8(254, wind_ellipse_byte(2.54));
    TEST_ASSERT_EQUAL_HEX8(254, wind_ellipse_byte(7.0));
    TEST_ASSERT_EQUAL_HEX8(0xFF, wind_ellipse_byte(NAN));
    TEST_ASSERT_EQUAL_HEX8(0xFF, wind_ellipse_byte(-1.0));
}

int main(int argc, char **argv)
{
    (void)argc;
    (void)argv;
    UNITY_BEGIN();
    RUN_TEST(test_crc32_check_value);
    RUN_TEST(test_encode_t1_golden);
    RUN_TEST(test_table_ids);
    RUN_TEST(test_id_differs_from_true_wind_scheme);
    RUN_TEST(test_payload_table_id_matches_table_id);
    RUN_TEST(test_full_table_size);
    RUN_TEST(test_buffer_too_small);
    RUN_TEST(test_status_byte);
    RUN_TEST(test_ellipse_byte);
    return UNITY_END();
}
