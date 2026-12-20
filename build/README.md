# EMBER 297K | Manual flight, iPhone control, camera tracking

Revision K changes the electronics and the order list only. The J frame, guards, motor mounts, camera carriers and battery tray stay the same. Nothing was ordered, printed or powered.

## What changed from J

| Area | J | K |
|---|---|---|
| Flight controller | SpeedyBee F405 V4 BLS 55A stack (discontinued) | MicoAir743 V2 H743 FC + MicoAir 55A AM32 ESC, bought as two parts |
| Autonomy | GPS, compass, GPS deck, bezel, two navigation posts | Removed. Manual flight in Stabilize or AltHold only |
| Battery | DXF 4S 1550 EC5 + custom EC5 harness | GNB 4S 1400 XT60, plugs into the XT60 lead that ships with the ESC |
| Camera power | Separate Pololu regulator branch | FC 5 V 3 A pad through a 1N5817 diode to the XIAO 5 V pad |
| Phone link | Bench only, sticks print to serial | Planned: iPhone sticks → XIAO → MAVLink RC override → FC (see [Flight-control.md](Flight-control.md)) |
| Prints | 10 projects | Skip 06-GPS and 07-Bezel. All other J files unchanged |

## Compatibility checks

| Check | Result | Basis |
|---|---|---|
| Mounting | Same 30.5 × 30.5 mm pattern, M3 through grommets | [MicoAir spec](https://micoair.com/flightcontroller_micoair743v2/), [ESC listing](https://pyrodrone.com/collections/electronic-speed-controllers/products/micoair-55a-am32-2-6s-4in1-esc-20x20mm-30x30mm) |
| FC envelope | 36 × 36 × 8 mm sits inside the J 41.6 × 39.4 box. Top rises 0.2 mm, leaving 1.0 mm under the 5 V wire run | Bounding boxes from J dual.json |
| ESC envelope | 44 × 43.5 × 5.2 mm sits inside the J 45.6 × 44 × 8 box. 2.8 mm lower | Same |
| USB access | Board edge is now 3.5 mm inboard of the side USB openings. Rotate the board so USB faces a side opening and set AHRS_ORIENTATION to match | J USB corridors at x ±21.5 mm |
| Motor current | ESC 55 A per channel vs 12.5 A peak per motor at 16 V | EMAX chart |
| Main power | XT60 pack to XT60 ESC lead. XT60 fits inside the old 24 × 20 × 44 mm EC5 space | GNB listing |
| Battery fit | 80 × 38 × 27 mm inside the 81 × 38 × 31 mm tray envelope. 4 mm lower, so add a 3-4 mm foam pad or tighten the straps | GNB listing |
| 5 V budget | FC 5 V 3 A feeds RP1 (about 0.1 A) and XIAO with camera and Wi-Fi (about 0.5 A peak) | ArduPilot board page |
| Receiver | RP1 on UART6 (RX6 and TX6) as CRSF | [ArduPilot MicoAir743v2](https://ardupilot.org/copter/docs/common-MicoAir743v2.html) |
| Phone bridge | XIAO D6 TX to FC RX1, XIAO D7 RX to FC TX1, MAVLink2 on SERIAL1. Thermal stays on D4/D5 | Same |
| Current sensing | ESC sensor 12.75 mV/A, so BATT_AMP_PERVLT = 78.4 | ESC listing |

Still open: actual USB-C edge on the board, ESC grommet bore, stack screw length (about M3 × 25-30 with the supplied soft mounts) and motor lead reach. A corner ESC pad is about 110 mm of routing from the motor, and the ECO II leads are about 120 mm. Order the 20 AWG wire in case a lead needs extending.

## Weight and balance

From [balance/results.csv](balance/results.csv), using `python balance/balance.py`.

| | Colour only | With thermal |
|---|---:|---:|
| Estimated weight | 749 g | 757 g |
| Heavy case | 862 g | 873 g |
| CG ahead of centre | 1.5 mm | 2.2 mm |
| Thrust to weight at 16 V peak | 3.5 | 3.5 |
| Heavy case after a 35% thrust loss | 1.99 | 1.96 |

K is about 62 g lighter than J. Removing the rear GPS moved the CG about 2 mm forward. That is a 4% load difference between front and rear motors, which the flight controller trims out. Sliding the pack to its rear stop recovers about 0.5 mm.

Expected flight time is roughly 4-6 minutes per 1400 mAh pack, from the EMAX hover current near 11-12 A. Measure it.

## Camera tracking

The XIAO streams colour video to the iPhone page. The plan runs a COCO object detector (80 classes including people, dogs, cats, birds, cars) in Safari on the iPhone and draws tracking boxes over the video. The iPhone is far faster than the ESP32 and adds no weight. Decided 20 Dec 2026: detection runs on the iPhone. The Grove Vision AI V2 rows in the order list are not needed.

## Order

[EMBER-297K-order-list.xlsx](EMBER-297K-order-list.xlsx) ([CSV copy](Order-list.csv)). Core build about C$840 before shipping and tax. The optional thermal module is C$120.26 more.

## What is in this folder

| Folder or file | Contents |
|---|---|
| [EMBER-297K-order-list.xlsx](EMBER-297K-order-list.xlsx) | Parts, links, C$ prices and stock |
| [Flight-control.md](Flight-control.md) | iPhone control plan and ArduPilot settings |
| [cad](cad) | Jdual and Jlight SolidCraft assemblies, carbon plate STEP, alternate plate |
| [print](print) | 8 Bambu A1 PETG projects, STLs in print/stl. Print 00 gauge first, then 01I tray and one 05J guard |
| [balance](balance) | Mass list and balance script for K |
| [guides](guides) | Copies of the J, H, I and G instructions for printing, camera swaps, battery tray and fasteners. Links inside them point to the original revision folders |
| [Fit-record.csv](Fit-record.csv) | Measurements to fill in as parts arrive |

Old revisions 297A to 297J stay as the full engineering record.
