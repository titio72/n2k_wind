#ifndef _CORRECTION_PERSISTENCE_H
#define _CORRECTION_PERSISTENCE_H

#include "DataAndConf.h"
#include "WindCorrection.h"

// EEPROM block after the configuration struct: magic, version, correction_table.
#define CORRECTION_EEPROM_MAGIC 0xC7
// Version 2: same layout as 1, written under the tighter validation rules
// (slope limits between rows). Bump it whenever the rules change again.
// Version 1 blocks are still read, but must pass the current validation.
#define CORRECTION_EEPROM_VERSION 2
#define CORRECTION_EEPROM_VERSION_PREVIOUS 1
#define CORRECTION_EEPROM_OFFSET (sizeof(configuration))

class CorrectionPersistence
{
public:
    virtual ~CorrectionPersistence() {}
    virtual bool write(const correction_table &t);
    // false + cleared table if magic/version/validation fails
    virtual bool read(correction_table &t);
};

#endif
