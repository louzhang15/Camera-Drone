# EmberK: iPhone link for EMBER Revision K

The iPhone flies Revision K by hand through the XIAO, and the RadioMaster Pocket can take the sticks back at any moment.

Nothing here has run on hardware. The link logic is tested on a PC and flown in the ArduCopter simulator ([sim/report.md](sim/report.md)), also from the real page ([sim/e2e-report.md](sim/e2e-report.md)). The sketch compiles for the XIAO. Every step marked "props off" below is a test that has not been done yet.

## How it works

1. The XIAO ESP32S3 Sense makes a Wi-Fi network, `EMBER-K`, and serves the pilot page and the video.
2. The page sends both stick positions 30 times a second over a WebSocket.
3. [`bridge.h`](bridge.h) turns them into MAVLink `RC_CHANNELS_OVERRIDE` for channels 1 to 4 on the flight controller's UART1.
4. ArduCopter flies in Stabilize or AltHold. There is no GPS, no mission and no return-to-home.
5. The RP1 receiver stays connected on UART6. Channels 5 to 8 always come from the Pocket.

Tracking of people, animals and objects runs in Safari on the iPhone and only draws boxes. It never sends a command.

## Who has the sticks

| Situation | Result |
|---|---|
| Pocket switch SD on PHONE, phone armed the drone | Phone flies |
| SD flipped to POCKET | Pocket flies within 0.3 s. ArduPilot ignores the phone |
| Phone signal lost for 0.5 s (locked, held upright, out of range, Safari closed) | Land mode. Pocket has the sticks if it is on |
| XIAO loses power or crashes | Pocket has the sticks after 0.5 s. After 5 s ArduPilot goes to Land (GCS failsafe). Moving SB to another position flies on |
| Flight controller silent to the XIAO for 2.5 s while the phone flies | Land is sent blind for 2 s. Pocket has the sticks |
| Phone and Pocket both lost | ArduPilot radio failsafe after 1 s more: Land, then disarm |
| Battery below 14.0 V for 10 s (13.2 V uses the same timer) | Land. The sticks still steer |
| Pocket switch SC to stop | Motors stop at once, in the air too |
| KILL held on the page for 0.6 s | Motors stop at once, in the air too. Sent even when the flight controller does not answer |

ARM and KILL on the page act after a 0.6 s hold. A tap does nothing, and a finger that slides off the button cancels it. With no link the page says NOT SENT and does not send the command later. Phone arming is refused unless the flight controller link is up, the phone throttle is at the bottom, the Pocket is switched on with its throttle at the bottom and SD is on PHONE. ArduPilot then runs its own arming checks, all enabled, and its reason for a refusal shows on the page.

Arm with the Pocket's throttle at the bottom. Once the drone is in the air, move that stick to the middle and keep it there. The Pocket's sticks apply the moment it takes over, so a throttle left at the bottom drops the drone in Stabilize.

After any automatic landing the mode stays Land. ArduPilot does not arm in Land: pick Stabilize or AltHold first.

During Land the phone steers and the throttle channel stays with the Pocket. Leaving Land in the air brings the throttle stick back at once. From the phone, set the throttle to the middle and tap a mode. A tap with the throttle elsewhere is refused. From the Pocket, move SB. The Pocket then has the sticks, also with SD on PHONE.

The phone that lost its signal may steer again during the Land that followed, if its page stayed connected. In every other case a phone takes the sticks only with a matched throttle, and never with its throttle at the bottom. An open page that nobody touches takes nothing.

To take the sticks from the Pocket in the air, set SD to PHONE and move the phone throttle to match. The page shows both numbers. The phone takes over when they are within 60 of each other and its throttle has moved in the last 2 s, so the motors do not jump and a phone nobody touches takes nothing.

## Files

| File | Purpose |
|---|---|
| `EmberK.ino` | XIAO sketch: Wi-Fi, page, video, WebSocket, UART |
| `bridge.h` | Link and safety logic, plain C++, shared by the sketch, the tests and the simulator |
| `page.html`, `page_html.h` | Pilot page and its embedded copy |
| `ember-k.param` | ArduCopter 4.7 settings |
| `tests/bridge_test.cpp` | PC unit tests of `bridge.h` |
| `tests/test_page.py` | Browser tests of the page against a mock XIAO |
| `sim/` | ArduCopter simulator flights (`fly.py` scripted phone, `e2e.py` real page) and their reports |

## Setup

### 1. Wire the XIAO (battery unplugged)

| XIAO pad | Flight controller UART1 (4-pin plug or pads) |
|---|---|
| D6 (TX) | RX1 |
| D7 (RX) | TX1 |
| 5V | 5V through a 1N5817 diode, stripe toward the XIAO |
| GND | GND |

The RP1 goes on UART6 as in [cad/297K/README.md](../../cad/297K/README.md), crossed: RP1 TX to RX6, RP1 RX to TX6. The camera ribbon and the microSD card sit on the Sense board.

### 2. Flight controller

1. Fit a FAT32 microSD card in the flight controller's own slot. ArduPilot logs to it and refuses to arm without one ("No SD card"). The parts list has no card for it yet.
2. Flash ArduCopter 4.7 for `MicoAir743v2`. The [ArduPilot board page](https://ardupilot.org/copter/docs/common-MicoAir743v2.html) has the steps.
3. In Mission Planner open Config, Full Parameter List, Load from file, pick `ember-k.param`, Write Params, reboot. Load it a second time if any name was reported missing, then reboot again. The file turns the board's Bluetooth off (`SERIAL8_PROTOCOL` -1), so connect by USB.
4. Set `AHRS_ORIENTATION` for how the board is turned. Tilt the frame and check the horizon moves the right way.
5. Calibrate the accelerometer and the radio.
6. Props off: run Motor Test. Motor A is front right, then B, C, D go clockwise seen from above. The file sets `FRAME_TYPE` 12, the Betaflight motor order of the stock ESC cable with the battery leads aft. If the order is wrong, set `FRAME_TYPE` 1 and test again. If it is still wrong the ESC sits turned: swap `SERVO1_FUNCTION` to `SERVO4_FUNCTION` (33 to 36) until each letter spins its corner. Reverse a wrong motor in the AM32 configurator. A wrong order flips the drone at take-off.
7. Compare the battery voltage in Mission Planner with a multimeter. Correct `BATT_VOLT_MULT` if they differ.

### 3. Pocket

| Channel | Switch | Function |
|---|---|---|
| 5 | SA | Arm (high) and disarm (low) |
| 6 | SB, 3 positions | Stabilize, AltHold, Land |
| 7 | SD | High = PHONE may fly. Low = POCKET only |
| 8 | SC | High = motors stop. Low = run |

The model uses channel order AETR: roll, pitch, throttle and yaw on channels 1 to 4. Fly with SD on POCKET unless the phone is meant to fly. Check SC reads low on power-up in the Radio Calibration screen.

Update ExpressLRS on the Pocket and the RP1 to the latest release first. Version 4.0.0 had a 2.4 GHz receiver bug that could corrupt channel data, and [one ArduPilot report](https://discuss.ardupilot.org/t/elrs-not-triggering-rc-failsafe-until-its-too-late/145602) describes disarms in flight on 4.0.x. Arm and motor stop sit on channels 5 and 8 here.

### 4. XIAO

1. Copy the `models` folder from `starter-mini/software/sdcard` to a FAT32 microSD card (32 GB or smaller) and fit it. Flying works without the card. Tracking does not.
2. Install the tools once:
   ```
   arduino-cli core install esp32:esp32
   arduino-cli lib install MAVLink@2.0.36
   ```
3. From the repository root, compile and upload (replace `COM5`):
   ```
   arduino-cli compile --fqbn esp32:esp32:XIAO_ESP32S3:PSRAM=opi,CDCOnBoot=default software/EmberK
   arduino-cli upload  --fqbn esp32:esp32:XIAO_ESP32S3:PSRAM=opi,CDCOnBoot=default -p COM5 software/EmberK
   ```
   On this board `CDCOnBoot=default` means Enabled and `cdc` means Disabled. In the Arduino IDE pick USB CDC On Boot "Enabled". Disabled sends the serial text to the flight controller wires, so the password never shows.
4. Open the serial monitor at 115200. Every 5 s it prints the Wi-Fi password, made once per board at random.
5. On the iPhone join `EMBER-K`, keep the connection when iOS says it has no internet, and open `http://192.168.4.1` in Safari. Turn mobile data off for the flight, so iOS does not move the page to cellular when Wi-Fi gets weak.

After editing `page.html`, rebuild the embedded copy:

```
python starter-mini/software/tools/embed_page.py --src software/EmberK/page.html --dst software/EmberK/page_html.h
```

### 5. Props-off tests, in this order

Do all of these on the bench with the props off and the battery in. Stop at the first one that fails.

1. The page shows the flight controller link, the battery voltage and a horizon that follows the frame.
2. With the Pocket off, holding ARM on the page is refused: "Pocket radio not seen".
3. With SD on POCKET, holding ARM on the page is refused. With SD on PHONE and the Pocket's throttle raised, it is refused too.
4. With SD on PHONE and both throttles at the bottom, holding ARM spins the motors. Throttle, roll, pitch and yaw on the page change the motor speeds the right way. If one axis is reversed, flip its sign in the SETTINGS block of `EmberK.ino`.
5. Flip SD to POCKET. The page says POCKET HAS CONTROL and only the Pocket changes the motors.
6. Back on PHONE, lock the iPhone. Mission Planner shows Land within 1 s.
7. Arm again, switch the Pocket off, then lock the iPhone. Mission Planner shows a radio failsafe and Land.
8. Arm again and press the XIAO reset button. The Pocket has the sticks within 1 s. Then close Mission Planner, arm, leave the Pocket throttle at the bottom and unplug the XIAO's 5 V wire. The motors stop after about 5 s. Mission Planner also sends heartbeats as system 255, so with it connected this failsafe does not trigger.
9. Arm again. SC stops the motors. Arm again. KILL on the page stops the motors.
10. Disarmed: lock and unlock the iPhone 10 times. The page is back online within 3 s each time. If it stays offline, reload it, and note the iOS version.
11. Disarmed: turn the iPhone's Wi-Fi off for 10 s and on again, 3 times. The page is back online within 5 s of rejoining `EMBER-K` each time. This checks that the XIAO frees the connection of a phone that left without closing it. If the page stays offline the third time, do not fly from the phone.

### 6. First flights

Make the first hover and any tuning with the Pocket alone. `ember-k.param` holds ArduPilot's starting values for 5 inch props. Read [Setting the aircraft up for tuning](https://ardupilot.org/copter/docs/setting-up-for-tuning.html) before the first hover. For the first phone flight a second person holds the Pocket with a thumb on SD. Start in AltHold over grass.

## Limits

- Wi-Fi from the XIAO sits a few centimetres from the RP1 antenna on the same 2.4 GHz band. It may shorten the Pocket's range. Range-test with the XIAO streaming before flying far.
- While the phone flies, ArduPilot cannot tell whether the Pocket is still connected. The page shows the Pocket as "not checked" during phone flight.
- Phone range is the XIAO's Wi-Fi range, likely tens of metres. Past it the drone lands where it is.
- No GPS means no position hold. AltHold holds height only and the drone drifts with the wind.
- KILL and SC drop the drone from any height.
- A XIAO that dies after power-up blocks arming ("GCS failsafe on") until it is back or the flight controller restarts. With the XIAO unplugged from the start, the Pocket flies alone as normal.
- When the Pocket's SB leaves Land while the phone steers, the phone's roll, pitch and yaw apply for up to 0.3 s more. The throttle is the Pocket's at once.
- A XIAO that restarts in flight sends no Land. The Pocket has the sticks after 0.5 s. With the Pocket off, the radio failsafe lands.
- At reset the XIAO prints boot text on the wire to RX1. ArduPilot discards it.
- The video size changes only while disarmed.
- One phone sees video at a time. A second phone can connect and can disarm or KILL. Its page does not say that the other phone is the pilot. After a video break the stream goes to the phone that asked first, which can be the second phone: close its page to get the video back.
- The XIAO serves 2 pages in total, one tab per phone. A third page stays offline until one of the two closes. Close old tabs of the page before flying.
- The page works only when loaded from the XIAO at `http://192.168.4.1`. The XIAO closes control connections from pages of any other address.
- The flight timer runs on the page. Reloading the page in flight restarts it at 0:00.
- Skipped: thermal camera view, tuning from the page, a throttle cap for the phone.

## Tests

Run from `software/EmberK`. The first three need Linux or WSL Ubuntu and one `bash sim/setup.sh`.

| Command | Checks |
|---|---|
| `make test` | `bridge.h` against a scripted flight controller |
| `make sim` | `bridge.h` flying the official ArduCopter 4.7.3 simulator: phone flight, Pocket takeover, every failsafe. About 6 minutes. Writes `sim/report.md` |
| `make e2e` | The real page in headless Chromium flying the simulator through `bridge.h`: arm, sticks, modes, Pocket takeover, hidden page, closed socket, KILL. About 2 minutes. Writes `sim/e2e-report.md` |
| `python tests/test_page.py` | The page in a browser at iPhone size against a mock XIAO |
