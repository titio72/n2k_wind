#ifndef _CORRECTION_PERSISTENCE_H
#define _CORRECTION_PERSISTENCE_H

#include "DataAndConf.h"
#include "WindCorrection.h"

// EEPROM block after the configuration struct: magic, version, correction_table.
#define CORRECTION_EEPROM_MAGIC 0xC7
// Versions 1 and 2 held true-wind rows: they are discarded. Version 3 has the
// same layout with apparent-wind rows. Bump it whenever the meaning or the
// validation rules change again.
#define CORRECTION_EEPROM_VERSION 3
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
