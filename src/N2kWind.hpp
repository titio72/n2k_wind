#ifndef _N2K_WIND_H
#define _N2K_WIND_H

#include <N2K.h>
#include <Log.h>
#include "Constants.h"
#include "WindUtil.h"
#include "WindCorrection.h"
#include "CorrectionProtocol.h"
#include "DataAndConf.h"
#include "N2kError.h"

#ifndef N2K_ENABLED
#define N2K_ENABLED true
#endif

class N2KWind
{
public:
    N2KWind(n2k_msg_handler on_msg, n2k_source_change_handler on_src) : n2k(*N2K::get_instance(on_msg, on_src)), src(DEFAULT_N2K_SOURCE), no_stats(true), n2k_err(false)
    {
    }

    void setup()
    {
        if (N2K_ENABLED)
        {
            n2k.set_desired_source(src);
            n2k.add_pgn(130306L);
            n2k.add_pgn(CORRECTION_PGN);
            n2k.set_rx_queue_size(N2K_RX_QUEUE_SIZE);
            n2k_device_info info;
            info.ModelSerialCode = N2K_MODEL_SERIAL_CODE;
            info.ProductCode = N2K_PRODUCT_CODE;
            info.ModelID = N2K_MODEL_ID;
            info.SwCode = N2K_SW_CODE;
            info.ModelVersion = N2K_MODEL_VERSION;
            info.UniqueNumber = N2K_UNIQUE_NUMBER;
            info.DeviceFunction = N2K_DEVICEE_FUNCTION;
            info.DeviceClass = N2K_DEVICE_CLASS;
            info.ManufacturerCode = N2K_MANIFACTURER_CODE;
            n2k.setup(info);
        }
    }

    void set_source(uint8_t s)
    {
        src = s;
        n2k.set_desired_source(src);
    }

    // status: PGN 130306 byte 7 (see wind_status_byte)
    void send_N2K(double awd_deg, double aws_kn, double ellipse, uint8_t status)
    {
        if (N2K_ENABLED && isnan(awd_deg) == false && isnan(aws_kn) == false)
        {
            tN2kMsg msg(n2k.get_source());
            //SetN2kWindSpeed(msg, 0, KnotsToms(aws_kn), DegToRad(awd_deg), tN2kWindReference::N2kWind_Apparent);

            msg.SetPGN(130306L);
            msg.Priority=2;
            msg.AddByte(0);
            msg.Add2ByteUDouble(KnotsToms(aws_kn),0.01);
            msg.Add2ByteUDouble(DegToRad(awd_deg),0.0001);
            msg.AddByte((unsigned char)tN2kWindReference::N2kWind_Apparent);
            // Custom data in the two "reserved" bytes (see CorrectionProtocol.h)
            msg.AddByte(wind_ellipse_byte(ellipse));
            msg.AddByte(status);
            
            n2k.send_msg(msg);
        }
    }

    // Proprietary fast-packet PGN 130900 with the active correction table,
    // already encoded (encode_correction_table with N2K_MANIFACTURER_CODE).
    void send_correction_table(const uint8_t *payload, size_t len)
    {
        if (N2K_ENABLED)
        {
            if (payload == nullptr || len == 0)
                return;
            tN2kMsg msg(n2k.get_source());
            msg.SetPGN(CORRECTION_PGN);
            msg.Priority = 7;
            for (size_t i = 0; i < len; i++)
                msg.AddByte(payload[i]);
            bool ok = n2k.send_msg(msg);
            Log::trace("[N2K] Correction table sent {%d bytes} {%s}\n", (int)len, ok ? "OK" : "KO");
        }
    }

    void loop(unsigned long milliseconds)
    {
        if (N2K_ENABLED)
        {
            n2k.loop(milliseconds);

            N2KStats s = n2k.getStats();

            last_stats = s;
            no_stats = false;
            n2k_err = error_monitor.update(milliseconds, s.canbus != 0, s.fail);
        }
    }

    bool is_n2k_err()
    {
        return n2k_err;
    }

    n2k_stats get_stats() const
    {
        n2k_stats s;
        s.sent = last_stats.sent;
        s.failed = last_stats.fail;
        s.received = last_stats.recv;
        s.dropped = last_stats.dropped;
        s.open = last_stats.canbus;
        return s;
    }

private:
    N2K &n2k;
    uint8_t src;
    N2KStats last_stats;
    bool no_stats;
    bool n2k_err;
    N2kErrorMonitor error_monitor;
};

#endif
