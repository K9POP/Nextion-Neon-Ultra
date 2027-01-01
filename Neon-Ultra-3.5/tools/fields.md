# fb2-3.5: live fields on the 480x320 screen

Written by the generator, measured with the panel's own fonts.  Boxes are
x,y wxh in pixels; the last column is the longest text that was tested.

| Page | Field | Shows | Box | Font | Longest text tested |
|---|---|---|---|---|---|
| MMDVM | t1 | status | 47,273 187x21 | Jost 24 | `MMDVM STOPPED` = 145 px |
| MMDVM | t3 | IP address | 47,217 187x18 | Jost 24 | `255.255.255.255` = 142 px; `wlan0:192.168.100.200`: cut after 20 of 21 |
| MMDVM | t5 | owner DMR ID | 47,255 92x18 | Jost 24 | `302123401` = 91 px |
| MMDVM | lc1 | last caller, not the owner: callsign (feeder) | 9,148 222x26 | Roboto Mono 26 | `VA3ABCDEFG` = 170 px |
| MMDVM | lc2 | last caller: name (feeder) | 11,174 93x21 | Jost 24 | `Christopher` = 91 px |
| MMDVM | lc3 | last caller: country (feeder) | 106,174 126x21 | Jost 24 | `UNITED STATES` = 125 px; `UNITED KINGDOM`: cut after 12 of 14 |
| MMDVM | cputemp | CPU temperature, from t20 | 47,235 92x20 | Jost 28 | `100.0 °C` = 75 px |
| MMDVM | own | owner call, from t4 | 144,3 170x28 | Jost 28 | `VA3ABCDE` = 168 px; `VA3ABCDEFG`: cut after 8 of 10 |
| MMDVM | rxf | RX frequency, from t30 | 6,77 180x41 | Roboto Mono 41 | `439.987500` = 180 px; `1296.000000`: cut after 10 of 11 |
| MMDVM | txf | TX frequency, from t32 | 294,77 180x41 | Roboto Mono 41 | `439.987500` = 180 px; `1296.000000`: cut after 10 of 11 |
| MMDVM | ans | answer to Unlink Reflector (helper) | 125,200 103x15 | Jost 16 | `D-STAR UNLINKED` = 102 px |
| MMDVM | utc_mm | UTC month, or what is first in a date | 47,295 22x20 | Roboto Mono 24 | `12` = 22 px |
| MMDVM | utc_dd | UTC day, or what is second | 80,295 22x20 | Roboto Mono 24 | `17` = 22 px |
| MMDVM | utc_yy | UTC year, or what is third | 113,295 22x20 | Roboto Mono 24 | `26` = 22 px |
| MMDVM | utc_hh | UTC hour | 146,295 22x20 | Roboto Mono 24 | `20` = 22 px |
| MMDVM | utc_ms | UTC minutes and seconds | 179,295 55x20 | Roboto Mono 24 | `45:22` = 55 px |
| MMDVM | loc_tz | local time zone | 328,29 35x12 | Roboto Mono 16 | `+0545` = 35 px |
| MMDVM | loc_date | local date | 367,3 110x20 | Roboto Mono 24 | `12/28/2026` = 110 px |
| MMDVM | loc_time | local time | 367,23 110x19 | Roboto Mono 24 | `13:45:22` = 88 px; `04:59:59 PM`: cut after 10 of 11 |
| DMR | t0 | TS1 caller | 88,115 254x38 | Roboto Mono 38 | `1 N VA3ABCDEFGHJ` = 240 px |
| DMR | t1 | TS1 destination | 129,50 146x32 | Roboto Mono 32 | `TG3112345` = 135 px |
| DMR | t2 | TS2 caller | 88,213 254x38 | Roboto Mono 38 | `2 N VA3ABCDEFGHJ` = 240 px |
| DMR | t3 | TS2 destination | 321,50 146x32 | Roboto Mono 32 | `TG3112345` = 135 px |
| DMR | t4 | TS1 RSSI | 382,122 92x24 | Roboto Mono 24 | `-101dBm` = 77 px |
| DMR | t5 | TS2 RSSI | 382,220 92x24 | Roboto Mono 24 | `-101dBm` = 77 px |
| DMR | t6 | TS1 BER | 419,154 55x24 | Roboto Mono 24 | `12.5%` = 55 px |
| DMR | t7 | TS2 BER | 419,252 55x24 | Roboto Mono 24 | `12.5%` = 55 px |
| DMR | t8 | TS1 talker alias | 88,154 300x24 | Jost 24 | `N VA3ABCD Jonathan Smith Ohio` = 258 px; `N VA3ABCD Jonathan Smithson, Ohio`: fits |
| DMR | t9 | TS2 talker alias | 88,252 300x24 | Jost 24 | `N VA3ABCD Jonathan Smith Ohio` = 258 px; `N VA3ABCD Jonathan Smithson, Ohio`: fits |
| DMR | t10 | TS1 talkgroup name | 104,91 172x20 | Jost 16 | `North America Regional` = 127 px; `Pacific Northwest Digital Net`: fits |
| DMR | t11 | TS2 talkgroup name | 104,189 172x20 | Jost 16 | `North America Regional` = 127 px; `Pacific Northwest Digital Net`: fits |
| DMR | t200 | TS1 country | 282,91 188x20 | Jost 16 | `St VINCENT/GRENADINES` = 148 px |
| DMR | t202 | TS2 country | 282,189 188x20 | Jost 16 | `St VINCENT/GRENADINES` = 148 px |
| DMR | loc_tz | local time zone | 328,29 35x12 | Roboto Mono 16 | `+0545` = 35 px |
| DMR | loc_date | local date | 367,3 110x20 | Roboto Mono 24 | `12/28/2026` = 110 px |
| DMR | loc_time | local time | 367,23 110x19 | Roboto Mono 24 | `13:45:22` = 88 px; `04:59:59 PM`: cut after 10 of 11 |
| DStar | t0 | caller MY1/MY2 | 90,91 380x45 | Roboto Mono 45 | `N N0CALL  /ID51` = 300 px |
| DStar | t1 | UR call | 200,50 270x32 | Roboto Mono 32 | `VA3ABCDE` = 120 px |
| DStar | t2 | via reflector | 264,190 211x34 | Roboto Mono 32 | `via REF030 C` = 180 px |
| DStar | t3 | RSSI | 8,190 136x34 | Roboto Mono 32 | `-101dBm` = 105 px |
| DStar | t4 | BER | 154,190 100x34 | Roboto Mono 32 | `12.5%` = 75 px |
| DStar | t200 | country | 90,139 380x22 | Jost 24 | `St VINCENT/GRENADINES` = 212 px |
| DStar | say | answer to Unlink (helper) | 364,172 108x16 | Jost 16 | `D-STAR UNLINKED` = 102 px |
| DStar | loc_tz | local time zone | 328,29 35x12 | Roboto Mono 16 | `+0545` = 35 px |
| DStar | loc_date | local date | 367,3 110x20 | Roboto Mono 24 | `12/28/2026` = 110 px |
| DStar | loc_time | local time | 367,23 110x19 | Roboto Mono 24 | `13:45:22` = 88 px; `04:59:59 PM`: cut after 10 of 11 |
| YSF | t0 | caller | 90,91 380x45 | Roboto Mono 45 | `N VA3ABCDEFG` = 240 px |
| YSF | t1 | destination DG-ID | 200,50 270x32 | Roboto Mono 32 | `DG-ID 127` = 135 px |
| YSF | t2 | origin | 264,190 211x34 | Roboto Mono 32 | `at AMERICALINK` = 210 px |
| YSF | t3 | RSSI | 8,190 136x34 | Roboto Mono 32 | `-101dBm` = 105 px |
| YSF | t4 | BER | 154,190 100x34 | Roboto Mono 32 | `12.5%` = 75 px |
| YSF | t200 | country | 90,139 380x22 | Jost 24 | `St VINCENT/GRENADINES` = 212 px |
| YSF | say | answer to Unlink (helper) | 364,172 108x16 | Jost 16 | `D-STAR UNLINKED` = 102 px |
| YSF | loc_tz | local time zone | 328,29 35x12 | Roboto Mono 16 | `+0545` = 35 px |
| YSF | loc_date | local date | 367,3 110x20 | Roboto Mono 24 | `12/28/2026` = 110 px |
| YSF | loc_time | local time | 367,23 110x19 | Roboto Mono 24 | `13:45:22` = 88 px; `04:59:59 PM`: cut after 10 of 11 |
| P25 | t0 | caller | 90,91 380x45 | Roboto Mono 45 | `N VA3ABCDEFG` = 240 px |
| P25 | t1 | destination | 200,50 270x32 | Roboto Mono 32 | `TG1234567` = 135 px |
| P25 | t2 | RSSI | 8,190 136x34 | Roboto Mono 32 | `-101dBm` = 105 px |
| P25 | t3 | BER | 154,190 100x34 | Roboto Mono 32 | `12.5%` = 75 px |
| P25 | t200 | country | 90,139 380x22 | Jost 24 | `St VINCENT/GRENADINES` = 212 px |
| P25 | say | answer to Unlink (helper) | 364,172 108x16 | Jost 16 | `D-STAR UNLINKED` = 102 px |
| P25 | loc_tz | local time zone | 328,29 35x12 | Roboto Mono 16 | `+0545` = 35 px |
| P25 | loc_date | local date | 367,3 110x20 | Roboto Mono 24 | `12/28/2026` = 110 px |
| P25 | loc_time | local time | 367,23 110x19 | Roboto Mono 24 | `13:45:22` = 88 px; `04:59:59 PM`: cut after 10 of 11 |
| NXDN | t0 | caller | 90,91 380x45 | Roboto Mono 45 | `N VA3ABCDEFG` = 240 px |
| NXDN | t1 | destination | 200,50 270x32 | Roboto Mono 32 | `TG65000` = 105 px |
| NXDN | t2 | RSSI | 8,190 136x34 | Roboto Mono 32 | `-101dBm` = 105 px |
| NXDN | t3 | BER | 154,190 100x34 | Roboto Mono 32 | `12.5%` = 75 px |
| NXDN | t200 | country | 90,139 380x22 | Jost 24 | `St VINCENT/GRENADINES` = 212 px |
| NXDN | say | answer to Unlink (helper) | 364,172 108x16 | Jost 16 | `D-STAR UNLINKED` = 102 px |
| NXDN | loc_tz | local time zone | 328,29 35x12 | Roboto Mono 16 | `+0545` = 35 px |
| NXDN | loc_date | local date | 367,3 110x20 | Roboto Mono 24 | `12/28/2026` = 110 px |
| NXDN | loc_time | local time | 367,23 110x19 | Roboto Mono 24 | `13:45:22` = 88 px; `04:59:59 PM`: cut after 10 of 11 |
| POCSAG | t0 | RIC | 136,50 334x32 | Roboto Mono 32 | `RIC: 2504009` = 180 px |
| POCSAG | t1 | message | 10,112 460x164 | Jost 24 | 200 characters in 4 lines |
| POCSAG | loc_tz | local time zone | 328,29 35x12 | Roboto Mono 16 | `+0545` = 35 px |
| POCSAG | loc_date | local date | 367,3 110x20 | Roboto Mono 24 | `12/28/2026` = 110 px |
| POCSAG | loc_time | local time | 367,23 110x19 | Roboto Mono 24 | `13:45:22` = 88 px; `04:59:59 PM`: cut after 10 of 11 |
| M17 | t0 | caller | 90,91 380x45 | Roboto Mono 45 | `N VA3ABCDEF` = 220 px |
| M17 | t1 | destination | 200,50 270x32 | Roboto Mono 32 | `M17-USA A` = 135 px |
| M17 | t2 | RSSI | 8,190 136x34 | Roboto Mono 32 | `-101dBm` = 105 px |
| M17 | t3 | BER | 154,190 100x34 | Roboto Mono 32 | `12.5%` = 75 px |
| M17 | t200 | country | 90,139 380x22 | Jost 24 | `St VINCENT/GRENADINES` = 212 px |
| M17 | say | answer to Unlink (helper) | 364,172 108x16 | Jost 16 | `D-STAR UNLINKED` = 102 px |
| M17 | loc_tz | local time zone | 328,29 35x12 | Roboto Mono 16 | `+0545` = 35 px |
| M17 | loc_date | local date | 367,3 110x20 | Roboto Mono 24 | `12/28/2026` = 110 px |
| M17 | loc_time | local time | 367,23 110x19 | Roboto Mono 24 | `13:45:22` = 88 px; `04:59:59 PM`: cut after 10 of 11 |
| Info | hostby | hotspot software and its maker (from the helper, by way of the boot page) | 252,229 218x18 | Jost 18 | `WPSD Palisade by W0CHP` = 145 px |
| Info | loc_tz | local time zone | 328,29 35x12 | Roboto Mono 16 | `+0545` = 35 px |
| Info | loc_date | local date | 367,3 110x20 | Roboto Mono 24 | `12/28/2026` = 110 px |
| Info | loc_time | local time | 367,23 110x19 | Roboto Mono 24 | `13:45:22` = 88 px; `04:59:59 PM`: cut after 10 of 11 |
| Callers | c1 | callsign, row 1 | 92,53 172x31 | Roboto Mono 31 | `VA3ABCDEFG` = 170 px |
| Callers | k1 | country, row 1 | 267,55 126x26 | Jost 24 | `UNITED STATES` = 125 px; `UNITED KINGDOM`: cut after 12 of 14 |
| Callers | a1 | age, row 1 | 396,55 72x26 | Jost 24 | `59m ago` = 68 px |
| Callers | m1 | mode, row 1 | 92,84 72x22 | Jost 24 | `POCSAG` = 70 px |
| Callers | r1 | reflector or talkgroup, row 1 | 174,84 116x22 | Jost 24 | `AMERICALINK` = 113 px |
| Callers | n1 | name, row 1 | 300,84 168x22 | Jost 24 | `Żółć Gęślą Jaźń` = 120 px |
| Callers | c2 | callsign, row 2 | 92,109 172x31 | Roboto Mono 31 | `VA3ABCDEFG` = 170 px |
| Callers | k2 | country, row 2 | 267,111 126x26 | Jost 24 | `UNITED STATES` = 125 px; `UNITED KINGDOM`: cut after 12 of 14 |
| Callers | a2 | age, row 2 | 396,111 72x26 | Jost 24 | `59m ago` = 68 px |
| Callers | m2 | mode, row 2 | 92,140 72x22 | Jost 24 | `POCSAG` = 70 px |
| Callers | r2 | reflector or talkgroup, row 2 | 174,140 116x22 | Jost 24 | `AMERICALINK` = 113 px |
| Callers | n2 | name, row 2 | 300,140 168x22 | Jost 24 | `Żółć Gęślą Jaźń` = 120 px |
| Callers | c3 | callsign, row 3 | 92,165 172x31 | Roboto Mono 31 | `VA3ABCDEFG` = 170 px |
| Callers | k3 | country, row 3 | 267,167 126x26 | Jost 24 | `UNITED STATES` = 125 px; `UNITED KINGDOM`: cut after 12 of 14 |
| Callers | a3 | age, row 3 | 396,167 72x26 | Jost 24 | `47m ago` = 68 px |
| Callers | m3 | mode, row 3 | 92,196 72x22 | Jost 24 | `POCSAG` = 70 px |
| Callers | r3 | reflector or talkgroup, row 3 | 174,196 116x22 | Jost 24 | `AMERICALINK` = 113 px |
| Callers | n3 | name, row 3 | 300,196 168x22 | Jost 24 | `Żółć Gęślą Jaźń` = 120 px |
| Callers | c4 | callsign, row 4 | 92,221 172x31 | Roboto Mono 31 | `VA3ABCDEFG` = 170 px |
| Callers | k4 | country, row 4 | 267,223 126x26 | Jost 24 | `UNITED STATES` = 125 px; `UNITED KINGDOM`: cut after 12 of 14 |
| Callers | a4 | age, row 4 | 396,223 72x26 | Jost 24 | `59m ago` = 68 px |
| Callers | m4 | mode, row 4 | 92,252 72x22 | Jost 24 | `POCSAG` = 70 px |
| Callers | r4 | reflector or talkgroup, row 4 | 174,252 116x22 | Jost 24 | `AMERICALINK` = 113 px |
| Callers | n4 | name, row 4 | 300,252 168x22 | Jost 24 | `Żółć Gęślą Jaźń` = 120 px |
| Callers | loc_tz | local time zone | 328,29 35x12 | Roboto Mono 16 | `+0545` = 35 px |
| Callers | loc_date | local date | 367,3 110x20 | Roboto Mono 24 | `12/28/2026` = 110 px |
| Callers | loc_time | local time | 367,23 110x19 | Roboto Mono 24 | `13:45:22` = 88 px; `04:59:59 PM`: cut after 10 of 11 |
| SelDStar | now | what is linked, or the answer (helper) | 168,50 304x32 | Roboto Mono 32 | `00000000000000000000` = 300 px |
| SelDStar | sa | type, as the wheels are turned | 26,145 108x38 | Roboto Mono 38 | `REF` = 60 px |
| SelDStar | sb | number, as the wheels are turned | 164,145 168x38 | Roboto Mono 38 | `001` = 168 px |
| SelDStar | sc | module, as the wheels are turned | 362,145 92x38 | Roboto Mono 38 | `C` = 20 px |
| SelDStar | loc_tz | local time zone | 328,29 35x12 | Roboto Mono 16 | `+0545` = 35 px |
| SelDStar | loc_date | local date | 367,3 110x20 | Roboto Mono 24 | `12/28/2026` = 110 px |
| SelDStar | loc_time | local time | 367,23 110x19 | Roboto Mono 24 | `13:45:22` = 88 px; `04:59:59 PM`: cut after 10 of 11 |
| SelDMR | now | what is linked, or the answer (helper) | 168,50 304x32 | Roboto Mono 32 | `00000000000000000000` = 300 px |
| SelDMR | sa | network, as the wheels are turned | 16,145 96x38 | Roboto Mono 38 | `TGIF` = 80 px |
| SelDMR | sb | talkgroup, as the wheels are turned | 128,145 266x38 | Roboto Mono 38 | `0000091` = 266 px |
| SelDMR | sc | slot, as the wheels are turned | 410,145 54x38 | Roboto Mono 38 | `1` = 20 px |
| SelDMR | loc_tz | local time zone | 328,29 35x12 | Roboto Mono 16 | `+0545` = 35 px |
| SelDMR | loc_date | local date | 367,3 110x20 | Roboto Mono 24 | `12/28/2026` = 110 px |
| SelDMR | loc_time | local time | 367,23 110x19 | Roboto Mono 24 | `13:45:22` = 88 px; `04:59:59 PM`: cut after 10 of 11 |
| SelYSF | now | what is linked, or the answer (helper) | 168,50 304x32 | Roboto Mono 32 | `00000000000000000000` = 300 px |
| SelYSF | sa | type, as the wheels are turned | 19,145 84x38 | Roboto Mono 38 | `YSF` = 60 px |
| SelYSF | sb | room, as the wheels are turned | 121,145 230x38 | Roboto Mono 38 | `00000` = 230 px |
| SelYSF | sc | dg-id, as the wheels are turned | 369,145 92x38 | Roboto Mono 38 | `00` = 92 px |
| SelYSF | loc_tz | local time zone | 328,29 35x12 | Roboto Mono 16 | `+0545` = 35 px |
| SelYSF | loc_date | local date | 367,3 110x20 | Roboto Mono 24 | `12/28/2026` = 110 px |
| SelYSF | loc_time | local time | 367,23 110x19 | Roboto Mono 24 | `13:45:22` = 88 px; `04:59:59 PM`: cut after 10 of 11 |
| SelP25 | now | what is linked, or the answer (helper) | 168,50 304x32 | Roboto Mono 32 | `00000000000000000000` = 300 px |
| SelP25 | sb | talkgroup, as the wheels are turned | 100,145 280x38 | Roboto Mono 38 | `10100` = 280 px |
| SelP25 | loc_tz | local time zone | 328,29 35x12 | Roboto Mono 16 | `+0545` = 35 px |
| SelP25 | loc_date | local date | 367,3 110x20 | Roboto Mono 24 | `12/28/2026` = 110 px |
| SelP25 | loc_time | local time | 367,23 110x19 | Roboto Mono 24 | `13:45:22` = 88 px; `04:59:59 PM`: cut after 10 of 11 |
| SelNXDN | now | what is linked, or the answer (helper) | 168,50 304x32 | Roboto Mono 32 | `00000000000000000000` = 300 px |
| SelNXDN | sb | talkgroup, as the wheels are turned | 100,145 280x38 | Roboto Mono 38 | `65000` = 280 px |
| SelNXDN | loc_tz | local time zone | 328,29 35x12 | Roboto Mono 16 | `+0545` = 35 px |
| SelNXDN | loc_date | local date | 367,3 110x20 | Roboto Mono 24 | `12/28/2026` = 110 px |
| SelNXDN | loc_time | local time | 367,23 110x19 | Roboto Mono 24 | `13:45:22` = 88 px; `04:59:59 PM`: cut after 10 of 11 |
| SelM17 | now | what is linked, or the answer (helper) | 168,50 304x32 | Roboto Mono 32 | `00000000000000000000` = 300 px |
| SelM17 | sa | type, as the wheels are turned | 26,145 108x38 | Roboto Mono 38 | `M17-` = 80 px |
| SelM17 | sb | name, as the wheels are turned | 164,145 168x38 | Roboto Mono 38 | `M17` = 168 px |
| SelM17 | sc | module, as the wheels are turned | 362,145 92x38 | Roboto Mono 38 | `C` = 20 px |
| SelM17 | loc_tz | local time zone | 328,29 35x12 | Roboto Mono 16 | `+0545` = 35 px |
| SelM17 | loc_date | local date | 367,3 110x20 | Roboto Mono 24 | `12/28/2026` = 110 px |
| SelM17 | loc_time | local time | 367,23 110x19 | Roboto Mono 24 | `13:45:22` = 88 px; `04:59:59 PM`: cut after 10 of 11 |

## Fields whose text runs when it is too long

Up to `Surely fits` characters it stands still whatever it says.  Above that it runs in
Roboto Mono (count); in Jost only if the width that the panel adds up is more than the
box (width).  The room is what the field takes; a letter that is not ASCII takes two bytes.  The other fields cannot get too long, see `FIXED` in fb2_scroll.py.

| Page | Field | Shows | Surely fits | Rule | Room, bytes |
|---|---|---|---|---|---|
| MMDVM | t1 | status | 10 | width | 70 |
| MMDVM | t3 | IP address | 10 | width | 35 |
| MMDVM | t5 | owner DMR ID | 5 | width | 12 |
| MMDVM | lc1 | last caller, not the owner: callsign (feeder) | 13 | count | 14 |
| MMDVM | lc2 | last caller: name (feeder) | 5 | width | 44 |
| MMDVM | lc3 | last caller: country (feeder) | 7 | width | 32 |
| MMDVM | own | owner call, from t4 | 5 | width | 12 |
| MMDVM | rxf | RX frequency, from t30 | 10 | count | 15 |
| MMDVM | txf | TX frequency, from t32 | 10 | count | 15 |
| DMR | t0 | TS1 caller | 16 | count | 70 |
| DMR | t1 | TS1 destination | 9 | count | 16 |
| DMR | t2 | TS2 caller | 16 | count | 70 |
| DMR | t3 | TS2 destination | 9 | count | 16 |
| DMR | t8 | TS1 talker alias | 16 | width | 40 |
| DMR | t9 | TS2 talker alias | 16 | width | 40 |
| DMR | t10 | TS1 talkgroup name | 14 | width | 96 |
| DMR | t11 | TS2 talkgroup name | 14 | width | 96 |
| DStar | t0 | caller MY1/MY2 | 19 | count | 70 |
| DStar | t1 | UR call | 18 | count | 20 |
| DStar | t2 | via reflector | 14 | count | 20 |
| YSF | t0 | caller | 19 | count | 70 |
| YSF | t1 | destination DG-ID | 18 | count | 20 |
| YSF | t2 | origin | 14 | count | 20 |
| P25 | t0 | caller | 19 | count | 70 |
| P25 | t1 | destination | 18 | count | 20 |
| NXDN | t0 | caller | 19 | count | 70 |
| NXDN | t1 | destination | 18 | count | 20 |
| POCSAG | t0 | RIC | 22 | count | 24 |
| M17 | t0 | caller | 19 | count | 70 |
| M17 | t1 | destination | 18 | count | 20 |
| Info | hostby | hotspot software and its maker (from the helper, by way of the boot page) | 18 | width | 32 |
| Callers | k1 | country, row 1 | 7 | width | 16 |
| Callers | r1 | reflector or talkgroup, row 1 | 6 | width | 40 |
| Callers | n1 | name, row 1 | 9 | width | 44 |
| Callers | k2 | country, row 2 | 7 | width | 16 |
| Callers | r2 | reflector or talkgroup, row 2 | 6 | width | 40 |
| Callers | n2 | name, row 2 | 9 | width | 44 |
| Callers | k3 | country, row 3 | 7 | width | 16 |
| Callers | r3 | reflector or talkgroup, row 3 | 6 | width | 40 |
| Callers | n3 | name, row 3 | 9 | width | 44 |
| Callers | k4 | country, row 4 | 7 | width | 16 |
| Callers | r4 | reflector or talkgroup, row 4 | 6 | width | 40 |
| Callers | n4 | name, row 4 | 9 | width | 44 |

## Lettering left out because it would be too small to read

None.
