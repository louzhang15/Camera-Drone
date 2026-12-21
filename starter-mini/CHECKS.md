# EMBER Mini design checks (SolidCraft, 20 Dec 2026, second pass)

CAD: `cad/EMBER-Mini.solidcraft`. Every bought part is modelled as a dummy body (names start with `D_`), so the checks include them. Print copies (`P_Guard`, `P_Cradle`) sit off to the side in print orientation.

## Fits the Bambu A1, no supports

| Part | Size (mm) | Orientation | Supports | Solid volume |
|---|---|---|---|---:|
| 00 Fit coupon | 76 x 30 x 8 | flat | none | 5.9 cm3 |
| 01 Frame | 88 x 90 x 14 | plate on bed | none (2.2 mm wire-groove bridges) | 13.5 cm3 |
| 02 Battery cradle | 53 x 68 x 12.5 | flange on bed | none (16 mm floor bridge, 8 mm window bridges) | 6.0 cm3 |
| 03 Prop guard x4 | 69 x 69 x 27 | base on bed | none (11.6 mm bridges between posts) | 2.2 cm3 each |
| 04 Cover | 44 x 71 x 18.5 | roof on bed | none (bridges 10 mm or less) | 4.1 cm3 |

Overhangs were measured from the exported STLs: every face steeper than 45 degrees that is not on the bed is a short bridge. The guards were redesigned in this pass: the old ones needed tree supports.

## Interference

SolidCraft interference check on all bodies: **0 collisions** apart from the expected ones (prop hub inside its own prop disc, XIAO USB plug inside the XIAO).

| Pair | Gap |
|---|---:|
| Prop tip to guard band | 2.9 mm |
| Prop to camera module | 3.3 mm |
| Prop to XIAO shield | 3.9 mm |
| Prop to frame | 9 mm |
| Prop to cover roof | 2.0 mm |
| Cover nose tab under camera board | 0.4 mm (intended) |
| Cover to camera module top | 0.3 mm (roof skin over the window now 0.7 mm, was 0.5) |
| Screw heads to any part | 1 mm or more |
| Cover snap ear to motor plug J3 | 0.6 mm |
| Motor plugs to cover side openings | 0.5 mm or more (plug in with the cover on) |
| USB-C plug (20 mm long) in cover slot | fits; touches the rear guards, so remove guards to flash |
| Guard to neighbour guard | 11.1 mm |
| Guard collar to motor ring | 0.15 mm a side (sliding fit, set by the coupon) |
| Battery to cradle | Lava II 480 (15.5 mm): 0.3 mm a side, 1.9 mm on top for a 2 mm foam strip. Older 15 mm packs: 0.55 mm a side |
| MiniBoost to cradle wall | 0.2 mm at its side (taped to the plate underside); 5.5 mm behind and 5.4 mm in front for its leads |
| MiniBoost to cover | 2.5 mm |
| BT2.0 plug to cradle | 2.1 mm |

## Tolerance fit

PETG on the A1 usually prints holes 0.1 to 0.2 mm small. Print the fit coupon first.

| Feature | Design | Coupon tries |
|---|---:|---|
| 8520 motor ring bore (8.5 mm motor) | 8.6 | 8.4 / 8.5 / 8.6 / 8.7 |
| Guard collar on motor ring (12 mm ring) | 12.3 | 12.1 / 12.3 / 12.5 |
| ESP32-CAM pin holes (0.64 mm pins) | 1.0 | 0.9 / 1.0 / 1.1 |
| Battery pin hole (1.75 mm filament) | 1.9 | 1.6 x 2 mm lug behind each hole leaves 2.55 mm of plastic (was 0.55) |
| Battery pocket width | 16.1 | for a 15.5 mm pack; side walls now 1.35 mm, 3 lines of a 0.4 mm nozzle |
| Cover snap: bump r0.9 into socket d1.66, 1 mm lead-in chamfer on the ear, side wall flexes 0.6 mm | 1.8 / 1.66 | tune the bump by 0.1 mm after a test print |
| M2 screw pilot in frame | 1.7 | self-tapping |
| Driver board screw posts | d5.0 (was d4.2) | 1.65 mm wall around the 1.7 mm pilot |
| M2 clearance in cradle | 2.3 | 2 mm boss under the flange, so an M2 x 6 screw ends flush with the plate top |

## Structural

Crash case: the drone (about 85 g) lands on one motor at 20 g, so 16.7 N acts at the motor centre. The arm is 5 mm tall with a 2.2 x 1.5 mm wire groove underneath. New in this pass: stepped gussets at the arm root (14, 10.5 and 8 mm wide).

| Section (distance from centre) | Width | Crash stress | Full throttle |
|---|---:|---:|---:|
| 35 mm | 10.5 mm | 8.3 MPa | 0.2 MPa |
| 38.5 mm | 8 mm | 9.4 MPa | 0.2 MPa |
| 42 mm | 6 mm | 10.5 MPa | 0.3 MPa |
| Old design, plate edge | 6 mm | 19 MPa | 0.4 MPa |

PETG is about 40-50 MPa along the layers, so the crash safety factor rose from about 2 to about 4. Arm tip bend in that crash fell from 0.5 to 0.3 mm.

## Final audit (21 Dec)

- 0 collisions across all bodies, apart from the expected prop hub and XIAO USB pairs.
- Every part prints without supports. The largest part, the frame at 88 x 90 mm, fits the A1 bed.
- Modelled prop pitch matches the M1 to M4 spin table in WIRING.md.
- Arm crash safety factor stays about 4. Weights barely change (about 84 g, 93 g with guards).
- Still unproven until printed and flown: snap and motor fit tightness, real weight, hover thrust (T/W 1.4 to 1.9).

## Fast parts list rebuild (21 Dec)

Changed: cradle pocket 15.6 to 16.1 mm for the Lava II 480 pack, MiniBoost body in place of the MT3608, BT2.0 plug on the power lead. Rechecked in SolidCraft for PETG on the A1:

- Interference on all 52 bodies: no new contacts. The only overlaps are the prop hubs inside their prop discs, the XIAO USB plug, and 0.005 mm3 where the cover's snap bumps press into the frame sockets (the intended snap preload).
- New gaps: battery 0.3 mm a side, MiniBoost 0.2 mm to the cradle and 2.5 mm to the cover, BT2.0 plug 2.1 mm to the cradle.
- Cradle STL: floor bridge 16 mm, window bridges unchanged, no supports. Volume 6.0 cm3, about 7.6 g solid.
- Cradle side walls 1.35 mm. The cradle only carries the 12.6 g pack, so this is fine for PETG.
- Electrical: MiniBoost 1 A limit against a 0.55 A peak draw; Lava II 95C against a 10 A peak.
- Print files against the CAD: frame, cover, guard and fit coupon STLs match their CAD bodies and did not change. Only `02-BatteryCradle` changed.
- Software rerun 21 Dec: 328 control checks, 10 packet tests and 7 page tests pass, including the real detector model. The firmware needs no change for the new parts.
- Charging: the Adafruit 4410 has a JST-PH socket. The adapter is one BT2.0 female plug (from the 5 pair pack) soldered to one JST-PH 2 pin lead (from the kit). Both are in the order list.
- Weight about 83 g, 92 g with guards. Crash stress drops slightly with the lighter boost, so the safety factor stays about 4.

## Known limits, not changed

- The front guards' inner posts sit 15 to 25 degrees off the camera axis and show at the edges of the image. Tracking still works; take the front guards off for clean video.
- Motors are held by press fit only. If a motor loosens after crashes, add a drop of hot glue or a wrap of tape on the can, or reprint the frame with the next smaller bore from the coupon.

## Weight and thrust (estimate, verify on a scale)

| Part | g |
|---|---:|
| Frame + cradle printed (4 walls, 25 % infill) | about 20 |
| Cover | 5.2 |
| 4 motors + props | 21.6 |
| Battery Lava II 480 mAh | 12.6 |
| ESP32-CAM + camera | 10 |
| XIAO, gyro, driver board, plugs, wires, antenna | about 13 |
| Boost (MiniBoost) | 1 |
| **Without guards** | **about 83** |
| 4 guards | about 9 |
| **With guards** | **about 92** |

8520 motors on 65 mm props make roughly 30-40 g each on 1S (not measured). Thrust to weight is about 1.4-1.9 without guards and 1.3-1.7 with them. Enough to hover, not for fast flying. **First hover without guards or cover** (saves about 14 g).

## Electrical

See `WIRING.md`. Fixes in this pass: motor pins and I2C order corrected from the flight binary, battery divider added on D1, gyro INT wire marked as required, XIAO antenna added, USB charger moved into the core list.

## Firmware

- ESP32-CAM firmware compiles with zero warnings (Arduino-ESP32 3.3.13, 37 % flash, 71 KB RAM).
- 328 control checks, 10 packet checks and 7 browser page tests pass (one model test runs separately).
- Fixed in this pass: a second phone could arm with another phone's low throttle; an oversized WebSocket frame corrupted the stream; video now capped at 15 fps to save Wi-Fi airtime; the page restarts a frozen video after reconnecting.
- The flight PIDs are tuned for 30 mm props. 65 mm props will likely wobble at first. The gains can be lowered at runtime with cfclient (`pid_rate.*`, `pid_attitude.*`).
- Nothing has run on real hardware yet.
