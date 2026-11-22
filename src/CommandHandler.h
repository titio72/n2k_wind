// CommandHandler.h
#ifndef COMMAND_HANDLER_H
#define COMMAND_HANDLER_H

#include <stdint.h>

enum class CommandResult : uint8_t
{
    SUCCESS = 0,
    INVALID_FORMAT = 1,
    MISSING_INPUT = 2,
    OUT_OF_RANGE = 3,
    INTERNAL_ERROR = 4,
    BUFFER_OVERFLOW = 5,
    WRITE_ERROR = 6,
    UNKNOWN_COMMAND = 7,
    TABLE_CONFLICT = 8 // correction row breaks the slope limits against a neighbouring row
};

class Calibration;
struct configuration;
class ConfPersistence;
class IBLEWind;
struct correction_table;
class CorrectionPersistence;

// Called after an accepted, persisted change to the correction table, with the
// table as committed. It runs on the caller's (BLE) task.
typedef void (*table_changed_callback)(const correction_table &committed);

class CommandHandler
{
public:
    CommandHandler(configuration &conf, ConfPersistence &confPersistence, Calibration &cal, IBLEWind &ble,
                   correction_table &table, CorrectionPersistence &tablePersistence,
                   table_changed_callback on_table_changed); // callback may be nullptr

    CommandResult exec_command(const char *value);
    
private:
    ConfPersistence &confPersistence;
    configuration &conf;
    Calibration &calibration;
    IBLEWind &ble;
    correction_table &table;
    CorrectionPersistence &tablePersistence;
    table_changed_callback on_table_changed;
};
#endif