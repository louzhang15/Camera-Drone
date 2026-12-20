# EMBER Mini wiring and electrical check

Everything that can break plugs in. Only the driver board itself is soldered.

## Wiring diagram

```
 BT2.0 battery (1S, 3.0-4.35 V)
      |
 BT2.0 pigtail (22 AWG) ---- soldered to DRIVER BOARD (40 x 24 perfboard)
                                |
   +BAT bus --------------------+-------------+-----------------+------------------+
      |                         |             |                 |                  |
   220 uF + 10 uF          XIAO BAT+ pad   motor + (x4)      J5: boost IN +     (nothing else)
      |                         |             |                 |
   GND bus -------------- XIAO BAT- pad   AO3400 drain       J5: boost IN -
                                              |
   Each motor channel (x4):                   |
      XIAO pin --100R-- gate AO3400 ----------+  source -> GND bus
                         |                    |
                       10k to GND        1N5819 across motor (band to +BAT)
      Motor plugs into J1..J4 (JST-PH 2 pin): pin 1 = +BAT (red), pin 2 = drain (black/blue)

   J6 gyro (JST-PH 5 pin) to GY-521: 3V3, GND, SCL, SDA, INT

   BOOST (MT3608, set to 5.0 V first) OUT --- JST-PH 2 pin --- ESP32-CAM 5V / GND
                                               (pigtail soldered to the top of the 5V and GND header pins,
                                                220 uF across it at the camera)
```

## XIAO ESP32S3 pins (ESP-Drone / ESP-FLY map)

| Signal | XIAO pin | GPIO | Plug |
|---|---|---|---|
| Motor 1, front right, CCW | D0 | 1 | J1 |
| Motor 2, rear right, CW | D2 | 3 | J2 |
| Motor 3, rear left, CCW | D3 | 4 | J3 |
| Motor 4, front left, CW | D8 | 7 | J4 |
| MPU6050 SDA | D5 | 6 | J6 |
| MPU6050 SCL | D4 | 5 | J6 |
| MPU6050 INT | D9 | 8 | J6 |
| 3V3 / GND to gyro | 3V3 / GND | | J6 |
| Battery | BAT+ / BAT- pads | | soldered |

Motor corners follow the Crazyflie X layout that ESP-Drone uses (seen from above, nose forward). The props-off test in the software guide confirms each one before flying. If one is wrong, swap its plug, not the code.

## Current budget (estimate)

| Load | Hover | Peak |
|---|---:|---:|
| 4 x 8520 motors | about 4.8 A | about 9.2 A |
| ESP32-CAM through boost (5 V, 0.31 A peak) | about 0.4 A | 0.55 A |
| XIAO flight board with Wi-Fi | 0.15 A | 0.25 A |
| **Total from battery** | **about 5.4 A** | **about 10 A** |

- Battery: 450 mAh 30C = 13.5 A. OK.
- Battery plug: **BT2.0, 9 A continuous / 15 A burst. OK.** The PH2.0 plug of the earlier plan is rated about 2 A and would heat and sag. Switched in the order list.
- Motor plugs (JST-PH, 2 A per pin): hover 1.2 A OK; full throttle 2.3 A is a short burst over rating. Feel them after the first flights; if warm, solder the motors directly and keep the plug only on the battery and camera.
- AO3400 at 3.3 V gate: about 0.05 ohm, so 0.25 W at full throttle and 0.07 W at hover. OK for SOT-23 on perfboard.
- 1N5819 flyback diode: 1 A average, 25 A surge. OK for motor turn-off spikes.
- 100 ohm gate resistor limits ringing; 10k pulldown keeps motors off while the XIAO boots. Without it, motors can twitch at power-up.
- Boost: about 0.55 A in at 3.3 V, well under the MT3608 4 A switch limit. Keeps the camera at 5 V when motors pull the pack down to 3.2 V.
- Flight time: 450 mAh x 80 % / 5.4 A = about 4 minutes. Set a 3 minute timer.

## Things that can go wrong

1. **Boost voltage.** MT3608 boards often ship set to 12 V or more. Turn the trimmer until the output reads 5.0 V on a multimeter before it ever touches the ESP32-CAM.
2. **Low battery brownout.** The XIAO runs from the pack through its own 3.3 V regulator. Below about 3.3 V under load it can reset mid-air, and the drone drops. Land at 3 minutes; rest voltage after landing should stay above 3.6 V.
3. **USB and battery together.** The XIAO charges the pack from USB. Never arm motors with USB plugged in, and never leave a pack charging unattended.
4. **Reverse battery.** BT2.0 is keyed, but a hand-made pigtail can be wired backwards. Check red to +BAT with a meter before the first plug-in.
5. **Short circuits.** Check +BAT to GND with a meter (should not beep) before every first plug-in after soldering.

## Easy repair (what unplugs)

| Part | How it comes off | Tools |
|---|---|---|
| Battery | BT2.0 plug, slide out of cradle | none |
| Motor | JST plug, push out of the arm ring | none |
| Prop | Pull off | none |
| Prop guard | Slide off the motor ring (split collar) | none |
| XIAO | Pull out of female headers | none |
| Gyro | JST plug, 2 screws or tape | screwdriver |
| ESP32-CAM | JST power plug, lift off the pin blocks | none |
| Boost | JST plugs at both ends, double-sided tape | none |
| Battery cradle | 4 x M2 screws | screwdriver |
| Driver board | 4 x M2 screws, unplug everything | screwdriver |
| Frame arm broken | Reprint the frame, move every part over | screwdriver |
