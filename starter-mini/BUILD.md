# EMBER Mini build plan

Order of work. Do not skip the meter checks. Props stay off until step 9.

## 1. Print (Bambu A1, PETG)

Settings: 0.4 nozzle, 0.2 mm layers, 4 walls, 25 % gyroid, textured PEI plate, Generic PETG profile.

1. `print/00-FitCoupon.3mf` first. Try a motor in each bore and the ESP32-CAM pins in the pin holes. Keep the three collar rings to test on the frame motor ring after step 3. Note which sizes fit.
2. Tell Claude the sizes if they differ from 8.6 / 12.3 / 1.0, and the CAD gets updated.
3. `print/01-Frame.3mf` (no supports).
4. `print/02-BatteryCradle.3mf` (no supports).
5. `print/03-Guard-x4.3mf`: put 4 copies on the plate, turn on tree supports, "on build plate only". Optional for the first flights.

## 2. Driver board

1. Cut the perfboard to 40 x 24 mm. Drill or check the 4 corner holes line up with the frame posts (35 x 19 mm spacing).
2. Solder two 7 pin female headers for the XIAO.
3. Solder 4 AO3400 channels: 100 ohm gate resistor from the XIAO pin, 10k gate to GND, source to GND bus, drain to the motor plug pin 2, 1N5819 from drain to +BAT (band to +BAT).
4. Solder the +BAT and GND buses with 22 AWG, the 220 uF + 10 uF capacitors across them, the BT2.0 pigtail, and short leads to the XIAO BAT+ and BAT- pads.
5. Fit JST-PH sockets: J1-J4 motors, J5 boost input, J6 gyro (5 pin).
6. **Meter check:** +BAT to GND should not beep. Each drain to GND should not beep.

## 3. Boost and camera power

1. Connect the boost to a battery alone. Turn the trimmer until the output reads **5.0 V**.
2. Solder JST-PH leads on both sides of the boost.
3. Solder a JST-PH pigtail and a 220 uF capacitor to the top of the ESP32-CAM 5V and GND header pins. The USB programmer still fits underneath.

## 4. Flash firmware (USB only, no battery)

Follow `software/README.md`: ESP-Drone on the XIAO, EmberCam on the ESP32-CAM, copy `software/sdcard` to the micro SD card.

## 5. Assemble

1. Screw the battery cradle under the frame (4 x M2).
2. Screw the driver board onto its 4 posts (4 x M2), plug in the XIAO.
3. Press the GY-521 onto its two posts, arrow toward the nose, and plug in J6.
4. Press each motor into its ring so the wires exit through the slit and run in the groove under the arm. Plug into J1-J4 following the table in `WIRING.md`.
5. Set the ESP32-CAM pins into the pin blocks, lens to the nose. Plug in its power lead and the boost.
6. Slide a battery into the cradle with a foam strip (the pack is 15 mm wide in an 18.8 mm pocket).

## 6. Before the first battery

- Meter: +BAT to GND does not beep.
- Boost output 5.0 V.
- Weigh the drone without the battery and write it down.

## 7. Props off test

Follow `software/README.md` section 4: Wi-Fi join, page, stick directions, failsafe test.

## 8. Motor direction

Front right and rear left spin counter clockwise, the other two clockwise (seen from above). Swap a motor's two wires in its JST plug if one spins the wrong way.

## 9. First hover

Props on, **guards off**, open room or calm outdoor grass, 3 minute timer. If it wobbles, the PID gains need lowering; stop and ask.

## Maintenance

- Motors wear out. Spare set is in the order list. Unplug, push out, push in the new one.
- Props: check for chips before each flight.
- After each flight, feel the motor plugs. Warm is fine, hot means solder that motor direct.
- Keep packs at storage voltage (3.8 V) if not flying for a week.
