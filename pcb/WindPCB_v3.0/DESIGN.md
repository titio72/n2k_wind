# WindPCB v3.0 design notes

## Footprint checks

Pin numbers and pads compared with the datasheet of the exact part ordered, before layout.

| Ref | Part ordered | Source checked | Pins | Pads |
|---|---|---|---|---|
| U1 | AP63200WU-7 | Diodes DS41326, top view and pin table | 1 FB, 2 EN, 3 VIN, 4 GND, 5 SW, 6 BST: match | TSOT-23-6, match |
| U2 | TPS7A4901DGNR | TI SBVS121E, DGN drawing | 1 OUT, 2 FB, 4 GND, 5 EN, 6 NR, 8 IN, pad 9: match | 1.57 × 1.89 mm pad, match |
| U3 | MCP3204T-CI/SL | Microchip 21298E | 1 to 4 CH0 to CH3, 7 DGND, 8 CS, 9 DIN, 10 DOUT, 11 CLK, 12 AGND, 13 VREF, 14 VDD: match | SOIC-14, match |
| U4 | 74LVC1G17GV | Tech Public, page 1 | 2 A, 3 GND, 4 Y, 5 VCC: match | SOT-23-5, match |
| U5 | TCAN3413DR | TI TCAN3413, figure 4-2 | 1 TXD, 2 GND, 3 VCC, 4 RXD, 5 VIO, 6 CANL, 7 CANH, 8 STB: match | SOIC-8, match |
| U6 | ESP32-C3-WROOM-02-N4 | Espressif v1.7, table 3-1 | 1 to 18 and pad 19: match | KiCad's own footprint for this module; heat vias enlarged to 0.3 mm (local copy) |
| U7 | USBLC6-2SC6 | ST, figure 1 | 1/6 pair, 3/4 pair, 2 GND, 5 VBUS: match | SOT-23-6, match |
| Q1 | SI2309CDS-T1-GE3 | Vishay, page 1 | 1 gate, 2 source, 3 drain: match | SOT-23, match |
| D11 | NUP2105LT1G | onsemi, page 1 | 1 and 2 bus lines, 3 ground: match | SOT-23, match |
| D1 | SMBJ18CA/TR13 | Package only; works either way round | no polarity | SMB |
| D7 to D10 | SMF12A | Seller data sheet, body marking is the cathode | pad 1 = cathode: match | SOD-123FL |
| D4 | BZT52C12 | Seller data sheet, bar is the cathode | pad 1 = cathode: match | SOD-123 |
| D2, D3, D5 | B5819WS-TP | Data sheet could not be downloaded | pad 1 = cathode (standard): **check in JLCPCB's preview** | SOD-323 |
| D6, D12 | KT-0603R | Data sheet does not state the marking clearly | pad 1 = cathode: **check in JLCPCB's preview** | 0603 |
| L1 | SWPA6045S6R8MT | KiCad's own footprint for this series | no polarity | match |
| J1, J2 | KF2EDGRM-5.08-5P, KF2EDGRM-3.81-5P | Maker's drawings, rev A | pins are interchangeable | drawn from the drawings: 1.6 and 1.4 mm holes, screw flanges |
| J3 | TYPE-C-31-M-12 | HRO drawing | A1 to B12: match | match |
| SW1, SW2 | TS-1187A-B-A-B | XKB drawing | A-B joined, C-D joined: match | match |
