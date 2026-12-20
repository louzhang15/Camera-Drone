# EMBER Mini design checks (SolidCraft, 20 Dec 2026)

CAD: `cad/EMBER-Mini.solidcraft`. All parts are modelled with dummy bodies (names start with `D_`) for every bought part, so the checks below include them.

## Fits the Bambu A1

| Part | Size (mm) | Bed | Orientation | Supports | Solid volume |
|---|---|---|---|---|---:|
| 00 Fit coupon | 76 x 30 x 8 | 256 x 256 OK | flat | none | 5.9 cm3 |
| 01 Frame | 88 x 88 x 14 | OK | plate on bed | none (wire grooves are 2.2 mm bridges) | 12.2 cm3 |
| 02 Battery cradle | 53 x 63 x 11 | OK | flange on bed | none (19 mm floor bridge) | 5.3 cm3 |
| 03 Prop guard x4 | 74 x 74 x 22.5 | OK, 4 fit on one plate | ring on bed | **yes, tree supports on build plate only**, under the spokes and collar | 2.0 cm3 each |

Overhangs were measured from the exported STLs (faces steeper than 45 degrees that are not on the bed). The frame was split from the battery cradle so neither needs supports. Only the guards do, and they are optional for the first flights.

## Interference

SolidCraft interference check on all 45 bodies: **0 collisions** (motor hubs and props against their own motors and the XIAO USB plug against its board are excluded on purpose).

Prop clearance (65 mm prop sweep to nearest part):

| Nearest part | Gap |
|---|---:|
| Prop guard ring | 2.7 mm |
| Camera module | 3.3 mm |
| XIAO shield | 3.9 mm |
| Frame | 9 mm |

## Tolerance fit

PETG on the A1 usually prints holes 0.1 to 0.2 mm small. Print the fit coupon first.

| Feature | Design | Coupon tries |
|---|---:|---|
| 8520 motor ring bore (8.5 mm motor) | 8.6 | 8.4 / 8.5 / 8.6 / 8.7 |
| Guard collar on motor ring (12 mm ring) | 12.3 | 12.1 / 12.3 / 12.5 |
| ESP32-CAM pin holes (0.64 mm pins) | 1.0 | 0.9 / 1.0 / 1.1 |
| M2 screw pilot in frame | 1.7 | self-tapping |
| M2 clearance in cradle | 2.3 | |

Motor should press in with thumb pressure and not turn by hand. If a different coupon size fits best, tell Claude and the CAD gets that number.

## Structural

Arm modelled as a cantilever from the plate edge to the motor ring, 21 mm, 6 mm wide x 5 mm tall with a 2.2 x 1.5 mm wire groove underneath (I = 50.5 mm4, S = 18.6 mm3).

| Case | Load | Stress | Tip bend |
|---|---|---:|---:|
| Full throttle | 40 g thrust | 0.4 MPa | under 0.02 mm |
| Crash on one arm | 20 g impact on an 85 g drone | about 19 MPa | 0.6 mm |

PETG is about 40-50 MPa along the layers. The arm bends in the layer plane, so the safety factor in a hard crash is about 2. The first version had 4 mm arms at 30 MPa; they were thickened to 5 mm. Expect the guards and props to break before the arms.

## Weight and thrust (estimate, verify on a scale)

| Part | g |
|---|---:|
| Frame + cradle printed (4 walls, 25 % infill) | about 17 |
| 4 motors + props | 21.6 |
| Battery 450 mAh | 12.7 |
| ESP32-CAM + camera | 10 |
| XIAO, gyro, driver board, plugs, wires | about 12 |
| Boost | 2 |
| **Without guards** | **about 75** |
| 4 guards | about 9 |
| **With guards** | **about 84** |

8520 motors on 65 mm props make roughly 30-40 g each on 1S (not measured). That gives a thrust to weight of about 1.6-2.1 without guards and 1.4-1.9 with them. This is enough to hover but not much more. **Do the first hover without guards**, and if it struggles, leave the camera off for tuning flights.

## Electrical

See `WIRING.md`: current budget, plug ratings, MOSFET heat, boost and brownout checks. Main change from that check: the battery plug is BT2.0 instead of PH2.0.

## Firmware

- ESP32-CAM firmware compiles with zero warnings (Arduino-ESP32 3.3.13, 37 % flash).
- 320 control logic checks, 10 packet checks and 6 browser page tests pass.
- ESP-Drone flight firmware is Seeed's prebuilt ESP-FLY build. Its tuning is for small 30 mm props; 65 mm props on 8520 motors may need lower PID gains. Watch for wobble in the first hover.
