# EMBER Mini | Starter drone, about C$182 delivered

A small 1S brushed quad to prove the iPhone controls and camera tracking before spending on Revision K. Nothing ordered or built yet.

## How it works

1. The flight XIAO ESP32S3 runs Espressif's open-source [ESP-Drone](https://docs.espressif.com/projects/espressif-esp-drone/en/latest/hardware.html) firmware with an MPU6050. Seeed's [ESP-FLY kit](https://github.com/Seeed-Projects/Co-Create_ESP-FLY) uses this firmware on the same board, so the flight code is proven.
2. The flight XIAO makes its own Wi-Fi network. The iPhone and the ESP32-CAM camera board both join it.
3. The ESP32-CAM serves the iPhone page: two sticks, live video and tracking boxes.
4. Stick moves go from Safari to the ESP32-CAM, which forwards them to the flight XIAO as ESP-Drone commands. The flight board needs no extra wiring for this.
5. The iPhone runs the 80-class object detector on the video, as chosen for K.

## Estimated numbers

| | EMBER Mini | Revision K |
|---|---:|---:|
| Parts cost | about C$182 with shipping, all here by about 29 Dec | about C$840 |
| Weight | about 83 g, 92 g with guards | about 757 g |
| Motors | 4 × 8520 brushed, 65 mm props | 4 × 2004 brushless, 5 in props |
| Thrust to weight | about 1.4-1.9 (unverified) | 3.5 |
| Flight time | about 3-4 min | about 4-6 min |
| Control range | Wi-Fi, about 30-50 m | Wi-Fi from the phone, plus a physical radio |
| Wind | Indoors or calm days only | Light wind |
| Thermal camera | No, too heavy | Optional |
| Backup radio and failsafe | No. If Wi-Fi drops, the motors stop and it falls | Yes |
| Crash durability | Cheap printed parts, motors wear out | Carbon plate and guards |

The thrust and flight time are estimates. 8520 motors on 65 mm props usually lift 30-40 g each on 1S. Weigh the finished drone before the first flight.

## Fast parts list (21 Dec)

Everything comes from 3 Canadian-shipping stores, so it arrives in about 3 to 8 days instead of 3 to 5 weeks. See `EMBER-Mini-order-list.xlsx`.

- Rotor Village (Manitoba, checked live): BetaFPV Lava II 480 mAh BT2.0 4 pack and BT2.0 plugs. Pick UPS and order before 11 AM Montreal time.
- DigiKey (1 to 2 days, duties paid): XIAO ESP32S3, Adafruit MiniBoost 5 V, MOSFETs, diodes, resistors, capacitors, headers, perfboard.
- Amazon.ca Prime: ESP32-CAM with USB board, 8520 motors, 65 mm props, GY-521, JST-PH kit.
- Owned: the Adafruit 4410 USB-C LiPo charger from the robot charges the packs through a BT2.0 lead.

Design changes for this list: cradle pocket widened to 16.1 mm for the 15.5 mm Lava II pack, MT3608 replaced by the fixed 5.2 V MiniBoost (no trimmer to set), BT2.0 plug on the drone lead instead of a pigtail, one motor set instead of two. The ELEGOO ESP32 boards from the robot were not used: they are 3 times the XIAO's size and the prebuilt flight binary only runs on the XIAO.

## What carries over to K

The iPhone page, the tracking code and the PETG skills all carry over. The ESP32-CAM, flight XIAO and motors stay with the Mini. K keeps the smaller XIAO Sense when it is back in stock.

## Folder

| Path | What |
|---|---|
| `cad/EMBER-Mini.solidcraft` | SolidCraft model with every bought part as a dummy body |
| `cad/EMBER-Mini-iso.png` | Picture of the model |
| `print/` | A1 print files (3MF and STL), already turned to print orientation |
| `software/` | ESP32-CAM firmware, iPhone page, tests, SD card files, flashing guide |
| `BUILD.md` | Build steps in order, with maintenance |
| `WIRING.md` | Wiring diagram, pin map, current budget, electrical checks, easy repair table |
| `CHECKS.md` | Printability, interference, tolerance fit, strength, weight |
| `EMBER-Mini-order-list.xlsx` | Parts with links and prices |

## Styled version, Variant A (20 Dec)

- New light grey cover (5.2 g) over the electronics, held by 2 nose tabs and 2 snap bumps; no tools to remove. Motor plugs and USB-C reach it with the cover on. See `cad/EMBER-Mini-cover.png`.
- Driver board now screws down with 2 centre-line screws; the 4 corner posts became 2 side rests.
- Cradle legs take a paperclip wire for strength.
- Weight now about 84 g without guards, 93 g with them.

## Second review pass (20 Dec)

- Flight binary checked line by line: motor pins and I2C order corrected, gyro INT wire required, battery divider added on D1.
- Gyro now on foam tape with a stated orientation; the old posts were removed.
- Arm roots got gussets: crash stress down from 19 to 10.5 MPa.
- Prop guards redesigned to print with no supports.
- Battery cradle resized for the 15 mm BT2.0 pack, with a front stop and a filament locking pin.
- Rear tab added for the XIAO's Wi-Fi antenna, which the board needs.
- A separate charger is needed because the XIAO charges at 50 mA. The robot's Adafruit 4410 charger now does this job.
- Camera firmware: 4 bugs fixed (see `CHECKS.md`).

## Changes after the first checks (20 Dec)

- Battery plug changed from PH2.0 (about 2 A) to BT2.0 (9 A). The drone pulls about 5-6 A hovering.
- Every motor, the gyro and the camera power now plug in (JST-PH), so a broken part swaps without soldering.
- Arms thickened from 4 to 5 mm after the crash check.
- Frame and battery cradle split so both print on the A1 without supports.

## Camera choice

The XIAO ESP32S3 Sense is out of stock at every Canadian seller checked (Digi-Key, Robot Shop, Polar Parts, Newark, TME). The ESP32-CAM is a camera with a small Wi-Fi computer built in, in stock at Universal Solder in Windsor. It is about 6 g heavier and 27 × 40 mm, so the printed camera mount uses its shape. The camera code switches to the standard ESP32-CAM (AI-Thinker) pin map. Tracking still runs on the iPhone, so nothing else changes.
