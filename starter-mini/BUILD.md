# EMBER Mini build plan

Order of work. Do not skip the meter checks. Props stay off until step 9.

## 1. Print (Bambu A1, PETG)

Settings: 0.4 nozzle, 0.2 mm layers, 4 walls, 25 % gyroid, textured PEI plate, Generic PETG profile.

1. `print/00-FitCoupon.3mf` first. Try a motor in each bore and the ESP32-CAM pins in the pin holes. Keep the three collar rings to test on the frame motor ring after step 3. Note which sizes fit.
2. Tell Claude the sizes if they differ from 8.6 / 12.3 / 1.0, and the CAD gets updated.
3. `print/01-Frame.3mf` (no supports).
4. `print/02-BatteryCradle.3mf` (no supports).
5. `print/03-Guard-x4.3mf`: put 4 copies on the plate. No supports needed. Optional for the first flights.
6. `print/04-Cover.3mf`: light grey PETG (#c9ccd1), roof down, no supports, 2 walls, about 5.2 g.

## 2. Driver board

1. Cut the perfboard to 40 x 24 mm. Drill 2 holes on the board centre line, 19 mm apart (model Y -29.5 and -10.5, X 0). Keep 2.5 mm clear of copper and parts around each hole.
2. Solder two 7 pin female headers for the XIAO.
3. Solder 4 AO3400 channels: 100 ohm gate resistor from the XIAO pin, 10k gate to GND, source to GND bus, drain to the motor plug pin 2, 1N5819 from drain to +BAT (band to +BAT). Pins: J1 from D8, J2 from D3, J3 from D2, J4 from D0 (see `WIRING.md`).
4. Battery sense: 100k from +BAT to D1, 100k from D1 to GND, 100 nF from D1 to GND.
5. Gyro socket J6: 3V3, GND, SDA to D4, SCL to D5, INT to D9. The INT wire is required.
6. Solder the +BAT and GND buses with 22 AWG, the 220 uF + 10 uF capacitors across them, a 60 mm 22 AWG power lead ending in a BT2.0 male plug (+ to +BAT, check the shell marks), and short leads to the XIAO BAT+ and BAT- pads.
7. Fit JST-PH sockets: J1-J4 motors, J5 boost input, J6 gyro (5 pin).
8. **Meter check:** +BAT to GND should not beep. Each drain to GND should not beep.

## 3. Boost and camera power

1. Solder JST-PH leads on the MiniBoost IN/GND and OUT/GND pads. Leave EN open.
2. Connect it to a battery alone. The output should read about **5.2 V**.
3. Solder a JST-PH pigtail and a 220 uF capacitor to the top of the ESP32-CAM 5V and GND header pins. The USB programmer still fits underneath.

## 4. Flash firmware (USB only, no battery)

The cover has a 15 mm USB-C slot, so the XIAO can be flashed with the cover on. Take the guards off first: a long USB-C plug touches the rear guards.

Follow `software/README.md`: ESP-Drone on the XIAO, EmberCam on the ESP32-CAM, copy `software/sdcard` to the micro SD card.

## 5. Assemble

1. Screw the battery cradle under the frame (4 x M2).
2. Screw the driver board down with 2 x M2 x 6 into the 2 centre-line posts. The 2 side rests support its edges. Plug the XIAO in after the screws.
3. Stick the GY-521 chip side up on foam tape between the camera pin blocks: Y arrow to the tail, X arrow to the left. Plug in J6.
4. Clip the antenna onto the XIAO U.FL socket and stick the antenna flat on the rear tab.
5. Press each motor into its ring so the wires run in the groove under the arm. Front motor leads come up through the plate opening under the gyro, then back under the driver board to the side plugs. Rear motor leads come up through the opening under the driver board. Plug into J1-J4 following the table in `WIRING.md`.
6. Set the ESP32-CAM pins into the pin blocks, lens to the nose. Its 5 V lead comes up just behind the board and runs forward on top beside the pin row. Plug in its power lead and the boost. The BT2.0 power lead drops off the back of the plate to the battery.
7. Slide a battery into the cradle from the rear with a 2 mm foam strip on top (0.5 mm for an older 7.5 mm pack), lead facing back. Push a 25 mm piece of 1.75 mm filament through the two rear holes to lock it.
8. Fit the cover: hook the 2 nose tabs under the front edge of the ESP32-CAM board with the camera through the window, then press the back down until both sides click. To remove, put a finger in each side opening, lift the back until the snap bumps pop out, and slide the cover forward off the camera.
9. Push a straightened paperclip into the 1.1 mm hole in each cradle leg (9 mm deep) to stiffen the legs.

## 6. Before the first battery

- Meter: +BAT to GND does not beep.
- Boost output about 5.2 V.
- Weigh the drone without the battery and write it down.

## 7. Props off test

Follow `software/README.md` section 4: Wi-Fi join, page, stick directions, failsafe test.

## 8. Motor direction

Front right and rear left spin counter clockwise, the other two clockwise (seen from above). Swap a motor's two wires in its JST plug if one spins the wrong way.

## 9. First hover

Plug the battery in with the drone on the ground and hands clear: the motors pulse once at power-up (front right, rear right, rear left, front left).


Props on, **guards off**, open room or calm outdoor grass, 3 minute timer, iPhone Auto-Lock set to Never. If it wobbles, the PID gains need lowering; stop and ask.

## Maintenance

- Motors wear out. A spare set is about C$15 on Amazon.ca. Unplug, push out, push in the new one.
- Props: check for chips before each flight.
- After each flight, feel the motor plugs. Warm is fine, hot means solder that motor direct.
- Charge packs outside the drone on the Adafruit 4410 charger and BT2.0 lead (see WIRING.md). The XIAO charges at only 50 mA.
- Keep packs at storage voltage (3.8 V) if not flying for a week.
- Guards slide down off the motor rings; a cracked guard reprints in a short print.
