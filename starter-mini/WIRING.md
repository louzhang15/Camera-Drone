# EMBER Mini wiring and electrical check

Everything that can break plugs in. Only the driver board itself is soldered. Pin facts come from the prebuilt ESP-FLY flight binary (see `software/README.md`, section "Flight board wiring", for the source lines).

## Wiring diagram

```
 BT2.0 battery (1S, 3.0-4.35 V)
      |
 BT2.0 male plug on 22 AWG lead ---- soldered to DRIVER BOARD (40 x 24 perfboard)
                                |
   +BAT bus --+-----------+-------------+-----------------+------------------+
              |           |             |                 |                  |
       220 uF + 10 uF  XIAO BAT+   motor + (x4)      J5: boost IN +     100k --+-- D1 (GPIO2)
              |           |             |                 |                    |
   GND bus ---+------ XIAO BAT-   AO3400 drain       J5: boost IN -      100k + 100 nF to GND

   Each motor channel (x4):
      XIAO pin --100R-- gate AO3400, 10k gate to GND, source to GND bus
      drain to motor plug pin 2, 1N5819 from drain to +BAT (band to +BAT)
      Motor plugs J1..J4 (JST-PH 2 pin): pin 1 = +BAT (red), pin 2 = drain (black/blue)

   J6 gyro (JST-PH 5 pin) to GY-521: 3V3, GND, SDA (D4), SCL (D5), INT (D9)

   BOOST (Adafruit MiniBoost 4654, fixed 5.2 V, EN left open) OUT --- JST-PH 2 pin --- ESP32-CAM 5V / GND
                                               (pigtail soldered to the top of the 5V and GND header pins,
                                                220 uF across it at the camera)

   XIAO U.FL --- included Wi-Fi antenna, stuck flat on the rear antenna tab of the frame
```

## XIAO ESP32S3 pins

| Signal | XIAO pad | GPIO | Plug |
|---|---|---|---|
| M1, front right, CCW | D8 | 7 | J1 |
| M2, rear right, CW | D3 | 4 | J2 |
| M3, rear left, CCW | D2 | 3 | J3 |
| M4, front left, CW | D0 | 1 | J4 |
| Gyro SDA | D4 | 5 | J6 |
| Gyro SCL | D5 | 6 | J6 |
| Gyro INT (required, the firmware waits on it) | D9 | 8 | J6 |
| Battery sense (100k / 100k divider) | D1 | 2 | on board |
| Gyro power | 3V3, GND | | J6 |
| Battery | BAT+ / BAT- pads | | soldered |

Corners are seen from above with the camera at the front. At every power-up the firmware pulses M1, M2, M3, M4 for 50 ms each: front right, rear right, rear left, front left. If the order differs, a plug is in the wrong socket. If a motor spins the wrong way, swap the two wires in its plug.

## Gyro (GY-521) mounting

- Chip side up, on double-sided foam tape in the square between the ESP32-CAM pin blocks. Foam keeps motor vibration out of the gyro.
- The Y arrow on the board points to the tail. The X arrow points to the drone's left.
- Keep the GY-521's own 4.7k pull-ups. Leave AD0 open.
- The board sits under the ESP32-CAM. Lift the camera off its pin blocks to reach it.

## Antenna

The plain XIAO ESP32S3 has no antenna on the board. It ships with a U.FL antenna that must be fitted, because the XIAO makes the Wi-Fi network the iPhone and camera join. Stick it flat on the rear tab of the frame (18 x 15 mm, behind the driver board), clear of the battery and motor wires.

## Current budget (estimate)

| Load | Hover | Peak |
|---|---:|---:|
| 4 x 8520 motors | about 4.8 A | about 9.2 A |
| ESP32-CAM through boost (5 V, 0.31 A peak) | about 0.4 A | 0.55 A |
| XIAO flight board with Wi-Fi AP | 0.15 A | 0.25 A |
| **Total from battery** | **about 5.4 A** | **about 10 A** |

- Battery: Lava II 480 mAh 95C = 45 A. OK.
- Battery plug: BT2.0, 9 A continuous / 15 A burst. OK.
- Motor plugs (JST-PH, 2 A per pin): hover 1.2 A OK; full throttle 2.3 A is a short burst over rating. Feel them after flights; if hot, solder that motor direct.
- AO3400 at 3.3 V gate: about 0.05 ohm, so 0.25 W at full throttle and 0.07 W at hover. OK.
- Motor PWM is 15 kHz, 8 bit. With a 100 ohm gate resistor each switching edge takes about 0.1-0.2 us. OK.
- 1N5819 flyback: 1 A average, 25 A surge. OK.
- 10k gate pulldowns keep motors off while the XIAO boots.
- Battery divider: 4.35 V full pack gives 2.18 V on D1, inside the ADC range. It draws 21 uA (about 2.5 years to drain a 450 mAh pack, so it can stay connected).
- Boost: MiniBoost (TPS61023) gives 5.2 V at up to 1 A from 3 to 5 V in. The camera needs 0.31 A peak at 5 V, about 0.55 A in at 3.3 V. It keeps the camera powered while motors pull the pack to 3.2 V.
- Flight time: 480 mAh x 80 % / 5.4 A = about 4 minutes. Set a 3 minute timer.

## Charging

The XIAO charges at only 50 mA, so charge packs outside the drone on the Adafruit 4410 USB-C charger from the robot.

1. Make a charge lead: a BT2.0 female plug on one end, a JST-PH 2 pin plug on the other. Match the + marks on the BT2.0 shell to the charger's + pad and check with a meter before the first charge.
2. Close the charger's 500 mA solder jumper (it ships at 100 mA). A 480 mAh pack then takes about 1 hour.
3. The charger stops at 4.2 V. The Lava II is rated to 4.35 V, so it gets about 90 % of its capacity. That is safe and normal.
4. Never leave a charging pack alone. Use the LiPo bag from the robot kit.

## Things that can go wrong

1. **Boost voltage.** The MiniBoost is fixed at 5.2 V. Still meter its output once before connecting the camera.
2. **No low-voltage cutoff.** The firmware only blinks an LED below 3.2 V. Below about 3.3 V under load the XIAO can reset mid-air. Land at 3 minutes.
3. **Motors twitch at power-up.** The 20 % start pulse turns the props. Plug the battery in with the drone on the ground and hands clear.
4. **USB and battery together.** Never arm with USB plugged in.
5. **Reverse battery.** Check the BT2.0 lead polarity with a meter before the first plug-in.
6. **Short circuits.** +BAT to GND must not beep before every first plug-in after soldering.
7. **Wrong I2C order.** SDA must go to D4 and SCL to D5. Swapped wires give "MPU6050 I2C connection [FAIL]" on the serial log and no flight.
8. **No INT wire.** The flight loop waits for the gyro interrupt. Without the INT wire it never starts.

## Wire routing

- Front motor leads run in the arm groove, come up through the plate opening under the gyro (2 mm gap), then run back under the driver board (3 mm gap) to the side plugs.
- Rear motor leads come up through the plate opening under the driver board.
- The camera 5 V lead comes up just behind the ESP32-CAM board, then runs forward on top of the board beside the pin row to the 5V and GND pins.
- The BT2.0 power lead leaves the driver board at its rear edge and drops off the back of the plate, under the cover's rear wall, down to the battery plug.
- Every motor plug can be plugged and unplugged with the cover on.

## Space for wires and repairs

Measured in the CAD on 21 Dec. The cover lifts off without tools, so everything on top is open to fingers once it is off.

| Place | Room | What it is for |
|---|---:|---|
| Behind the boost | 5.5 mm | Input lead and its JST plug. The boost was moved forward 5.3 mm to make this room; it had 0.2 mm |
| In front of the boost | 5.4 mm | Output lead to the camera |
| Under the driver board | 3 mm | Front motor leads run back to the side plugs |
| Under the gyro | 2 mm | Front motor leads come up through the plate |
| Gyro top to camera board | 4.7 mm | Gyro 5 wire lead and the camera 5 V lead |
| Motor plugs to cover wall | 1.3 to 1.7 mm | Plug bodies; the wires leave through the side openings |
| XIAO shield to cover roof | 1.0 mm | No wires go over the XIAO; route them beside it |
| BT2.0 plug to cradle | 2.1 mm | Finger grip on the battery plug |
| Arm wire groove | 2.2 x 1.5 mm | Two 0.8 mm motor wires side by side |

Lead rules, so a part can be lifted out and swapped:

- Cut every lead 15 mm longer than its path and fold the extra into a small loop beside its plug.
- Front motor leads are about 100 mm, rear about 60 mm. Motor wires are shorter than that, so splice them to the pre-crimped JST leads and cover the joint with heat shrink.
- Gyro lead 45 mm, boost input 50 mm, camera 5 V lead 70 mm, battery power lead 60 mm.
- Do not glue or zip-tie any wire. A dab of tape in the arm groove is enough.
- Keep the area over the XIAO and the camera chip free of wires, or the cover will not snap down.

## Easy repair (what unplugs)

| Part | How it comes off | Tools |
|---|---|---|
| Battery | Pull the filament pin at the rear, unplug BT2.0, slide out | none |
| Motor | JST plug, push out of the arm ring | none |
| Prop | Pull off | none |
| Prop guard | Slide down off the motor ring | none |
| XIAO | Unplug antenna, pull out of female headers | none |
| ESP32-CAM | JST power plug, lift off the pin blocks | none |
| Gyro | JST plug, peel off foam tape | none |
| Boost | JST plugs at both ends, double-sided tape | none |
| Battery cradle | 4 x M2 screws | screwdriver |
| Cover | Finger in each side opening, lift the back until the bumps pop out, slide forward off the camera. Then the XIAO, camera board and gyro lift out | none |
| Driver board | Unplug everything, pull the XIAO, 2 x M2 screws | screwdriver |
| Broken frame | Reprint, move every part over | screwdriver |
