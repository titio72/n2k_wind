#ifndef _CORRECTION_PROTOCOL_H
#define _CORRECTION_PROTOCOL_H

#include <stdint.h>
#include <stddef.h>
#include "WindCorrection.h"

// Proprietary fast-packet PGN carrying the active correction table.
// Payload (little-endian):
//   0  2   manufacturer code (11 bits) | reserved (2 bits, 1s) | industry code (3 bits) = 4
//   2  1   message type = 1 (correction table)
//   3  1   payload format version = 2 (1 was the true-wind table)
//   4  4   table_id = CRC-32 over bytes 8..end
//   8  1   flags: bit 0 enabled, bit 1 always 1 (apparent wind). The CRC does not
//          cover the version, so bit 1 keeps ids distinct from version 1 tables
//   9  1   row count N
//   10 17N rows: aws u16 0.1 kn, 3 x [angle u8 deg, dA i16 0.1 deg, dS i16 0.1 kn]

#define CORRECTION_PGN 130900UL
#define CORRECTION_MSG_TYPE_TABLE 1
#define CORRECTION_PAYLOAD_VERSION 2
#define CORRECTION_FLAG_ENABLED 0x01
#define CORRECTION_FLAG_APPARENT 0x02
#define CORRECTION_MAX_PAYLOAD 223
#define CORRECTION_INDUSTRY_CODE 4

uint32_t crc32_ieee(const uint8_t *data, size_t len);

// Returns the number of bytes written, 0 if buf_len is too small.
size_t encode_correction_table(const correction_table &t, uint16_t manufacturer_code,
                               uint8_t *buf, size_t buf_len);

uint32_t correction_table_id(const correction_table &t);

// The table_id stored in an already encoded payload (bytes 4..7); 0 if the
// payload is shorter than its header. Lets callers encode a table once.
uint32_t correction_payload_table_id(const uint8_t *payload, size_t len);

// PGN 130306 trailer. Byte 5 stays the standard wind reference (apparent),
// so standard equipment sees a normal message. The last two bytes are
// reserved in the standard; this sensor has always used them for the vane
// ellipse, and now splits them:
//   byte 6: ellipse x100 (0..254 = 0.00..2.54, 0xFF n/a)
//   byte 7: correction status: bit 3 corrected, bits 4-7 table_id low nibble
// Older firmware sent the ellipse as a 2-byte value here: for ellipse < 2.55
// its byte 6 is identical and its byte 7 is 0 (= uncorrected).
uint8_t wind_ellipse_byte(double ellipse);
uint8_t wind_status_byte(bool corrected, uint32_t table_id);

#endif
