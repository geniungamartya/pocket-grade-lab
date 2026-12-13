# DRX calibration exports (Resolve 21.1 free)

Goal: learn which protobuf param ID = which Resolve control, on **your** Resolve
version, by changing **one control per export** and diffing.

## Setup (once)
1. New project, Color Science **DaVinci YRGB**, timeline/output **Rec.709 Gamma 2.4**.
2. Put any clip on the timeline. Go to the Color page.
3. Reset the grade (right-click node graph > Reset All Grades and Nodes).
   You now have **1 node**. Label it `CAL` (right-click node > Node Label).

## How to export each one
For every row below:
1. Reset node `CAL` (right-click > Reset Node Grade). Change **only** that control.
2. Gallery > right-click viewer > **Grab Still**.
3. Gallery > right-click the still > **Export** > `.drx`, name it as in the table.

| # | File name | Change only this |
|---|---|---|
| 00 | `00_reset.drx` | nothing (baseline) |
| 01 | `01_offset_master_+0.10.drx` | Primaries > Offset wheel master ring: +0.10 (25.00 -> 35.00 in UI) |
| 02 | `02_offset_red_+0.10.drx` | Offset: R only +0.10 |
| 03 | `03_lift_master_+0.05.drx` | Lift master: +0.05 |
| 04 | `04_gamma_master_+0.05.drx` | Gamma master: +0.05 |
| 05 | `05_gain_master_1.20.drx` | Gain master: 1.20 |
| 06 | `06_contrast_1.50.drx` | Contrast: 1.500 |
| 07 | `07_pivot_0.300.drx` | Pivot: 0.300 |
| 08 | `08_saturation_60.drx` | Saturation: 60.00 |
| 09 | `09_temp_+500.drx` | Temp: +500 |
| 10 | `10_tint_+20.drx` | Tint: +20 |
| 11 | `11_hue_60.drx` | Hue: 60.00 |
| 12 | `12_hue_vs_hue_red.drx` | Curves > Hue vs Hue: one point on red, move up a little |
| 13 | `13_lut_rec709_2383.drx` | right-click node > LUT > Film Looks > Rec709 Kodak 2383 D65 |
| 14 | `14_two_serial_nodes.drx` | add a 2nd serial node (Alt+S), label it `CAL2`, no changes |

Send all files in one zip. Values are chosen to be easy to spot as floats.
