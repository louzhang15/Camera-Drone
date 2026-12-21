# EMBER Mini software

Two boards run code. The flight board (Seeed XIAO ESP32S3) runs ESP-Drone as a ready-made binary. The camera board (AI-Thinker ESP32-CAM) runs `EmberCam`, written here. The iPhone opens a web page served by the camera.

```
iPhone Safari --Wi-Fi--> ESP32-CAM 192.168.43.200 --UDP 2390--> flight XIAO 192.168.43.42
   page, sticks, tracking      video, stick relay, safety          AP "ESP-DRONE_xxxx", motors
```

All three join the Wi-Fi network that the flight board makes. The phone never talks to the flight board directly.

## Folder

| Path | What |
|---|---|
| `EmberCam/EmberCam.ino` | Camera sketch: Wi-Fi, video, web page, WebSocket, 50 Hz stick relay |
| `EmberCam/control.h` | Stick-to-packet logic and safety rules, plain C++ (tested on a PC) |
| `EmberCam/page.html` | iPhone page. Open it on a computer for a demo |
| `EmberCam/page_html.h` | `page.html` gzipped into the sketch. Made by `tools/embed_page.py` |
| `tools/embed_page.py` | Run after every edit of `page.html` |
| `tools/fetch_models.py` | Downloads the tracker files for the SD card |
| `sdcard/` | Card contents (`models/` already filled) and `sdcard/README.md` |
| `tests/` | `control_test.cpp`, `test_packets.py` (mock drone over UDP), `test_page.py` (headless browser) |

## Settings to know

At the top of `EmberCam.ino`:

| Setting | Default | Meaning |
|---|---|---|
| `MAX_TILT_DEG` | 15 | Full right stick = 15 degrees of roll or pitch |
| `MAX_YAW_RATE_DPS` | 120 | Full yaw = 120 degrees per second |
| `THRUST_IDLE` / `THRUST_MAX` | 12000 / 50000 | Thrust just above zero throttle / at full throttle (firmware range 1000-60000) |
| `THRUST_RAMP_PER_S` | 40000 | Thrust can rise at most this much per second. Cutting is instant |
| `LINK_TIMEOUT_MS` | 300 | No stick message for 300 ms: thrust 0 and disarm |
| `FAILSAFE_ZERO_MS` | 1000 | After a timeout, thrust 0 is sent for 1 s, then nothing |
| `ROLL_SIGN`, `PITCH_SIGN`, `YAW_SIGN` | +1, -1, +1 | Flip one if that axis is reversed in the props-off test |
| `STREAM_MAX_FPS` | 15 | Video frame cap. Video goes camera -> drone AP -> phone, so it uses the flight board's radio twice |

## Safety rules in the camera code

- Nothing is sent to the drone until a phone sends sticks.
- Disarmed sends thrust 0 at 50 Hz.
- ARM is refused unless the throttle is at the bottom (page and camera both check).
- After ARM, the camera sends 200 ms of thrust 0 first. ESP-Drone ignores thrust until it sees a 0.
- No stick message for 300 ms (phone locked, Safari in background, Wi-Fi drop): thrust 0 for 1 s, then silence. The drone also cuts its motors 2 s after the last packet. You must re-arm.
- Only the phone that armed can fly. Any phone can disarm.
- ARM is judged on the arming phone's own last stick message. A second phone with its throttle down cannot let a phone with its throttle up arm.
- The throttle stays where you leave it. If the iPhone auto-locks, the sticks stop and the failsafe drops the drone. Set Auto-Lock to Never (the page reminds you; the Wake Lock API needs HTTPS, which the camera does not serve).
- Tracking draws boxes only. The tracker code has no path to the stick messages; `tests/test_page.py` checks this.

## 1. Flash the flight board (XIAO ESP32S3)

The binary is from Seeed's ESP-FLY repo (`https://github.com/Seeed-Projects/Co-Create_ESP-FLY`), folder `Firmware/esp-drone/build`. It is ESP-Drone, licensed GPL-3.0. If you share a modified copy, you must share its source too.

The three files and their addresses (from `build/flash_args`):

| Address | File in `Firmware/esp-drone/build/` |
|---|---|
| `0x0` | `bootloader/bootloader.bin` |
| `0x8000` | `partition_table/partition-table.bin` |
| `0x10000` | `ESPDrone.bin` |

Windows PowerShell, from `Firmware\esp-drone\build`. Replace `COM6` with the XIAO's port (Device Manager, "Ports"):

```powershell
py -m pip install esptool
py -m esptool --chip esp32s3 -p COM6 -b 460800 write_flash --flash_mode dio --flash_freq 80m --flash_size 8MB `
  0x0 bootloader\bootloader.bin 0x8000 partition_table\partition-table.bin 0x10000 ESPDrone.bin
```

If no port shows up, hold the XIAO's BOOT button while plugging in USB, then flash again.

### Flight board wiring (checked in the prebuilt binary)

The prebuilt `ESPDrone.bin` is older than the source next to it. Its app header says built Jan 29 2025, git `2bcb94f-dirty`, ESP-IDF v5.0.7. The source in the same folder (commit Dec 2026, "New IMU and Boards Support") adds LSM6DSV16X support, I2C pin auto-swap and a motor-order swap that the binary does not have. The binary was built with `build/config/sdkconfig.h`, which matches `sdkconfig.old`. The top-level `sdkconfig` has different I2C and motor pins. Every value below was read from `build/ESPDrone.elf` (data tables and disassembly), so it is what the binary does.

| Signal | GPIO | XIAO pad | Where it comes from |
|---|---|---|---|
| Motor M1, front right | GPIO7 | D8 | `motors_channel[0]` in the ELF; `build/config/sdkconfig.h:364` |
| Motor M2, rear right | GPIO4 | D3 | `motors_channel[1]`; `sdkconfig.h:365` |
| Motor M3, rear left | GPIO3 | D2 | `motors_channel[2]`; `sdkconfig.h:366` |
| Motor M4, front left | GPIO1 | D0 | `motors_channel[3]`; `sdkconfig.h:367` |
| MPU6050 SDA | GPIO5 | D4 | `sensorBusDef` in the ELF (SCL 6, SDA 5); `sdkconfig.h:349` |
| MPU6050 SCL | GPIO6 | D5 | same; `sdkconfig.h:350` |
| MPU6050 INT | GPIO8 | D9 | ISR on GPIO8, rising edge (disassembly of `sensorsInit`) |
| Battery sense | GPIO2 | D1 | ADC1 channel 1 (`adcInit` disassembly; `adc_esp32.c:40`) |
| LEDs (optional) | GPIO9, GPIO11, GPIO43 | D10, none, D6 | `sdkconfig.h:360-362` |

The binary uses SDA on GPIO5 (D4) and SCL on GPIO6 (D5). That is the XIAO's normal I2C pair. If the GY-521 is wired SDA to D5 and SCL to D4, swap the two wires. The binary does not try the other order, so a swapped bus gives `MPU6050 I2C connection [FAIL]` and no flight.

The INT wire is required. The binary's sensor task waits for the GPIO8 interrupt with no timeout. No INT, no stabilizer loop.

The GY-521 has 4.7 kOhm pull-ups on SDA and SCL. The firmware turns the ESP32 pull-ups off (`i2c_drv.c:62`), so keep the GY-521 pull-ups. Power the GY-521 VCC from the XIAO 3V3 pin. Leave AD0 open (address 0x68).

### GY-521 orientation

The firmware reads the MPU6050 as: body X (nose) = minus sensor Y, body Y (left) = sensor X, body Z (up) = sensor Z. Source: `sensors_mpu6050_hm5883L_ms5611.c:298-304` (X/Y swap) and `:441-458` (X negated). The same swap and negation are in the binary's `sensorsTask` disassembly. Gyro scale is 1/16.4 deg/s per count (+-2000 dps), accel 1/2048 g per count (+-16 g). `CONFIG_PITCH_CALIB` and `CONFIG_ROLL_CALIB` are 0, so there is no extra rotation.

Mount the GY-521:

- Chip side up, board flat.
- The Y arrow on the silkscreen points to the tail (backwards).
- The X arrow points to the drone's left side.
- Mount it near the centre of the frame, on foam tape, away from the motor wires.

At power-up the firmware measures gyro bias and gravity. Keep the drone still and level for about 3 s after plugging in the battery.

### Motor corners and spin (QUAD_FORMATION_X)

`config.h:47` defines `QUAD_FORMATION_X`. The mixer is in `power_distribution_stock.c:96-102`. `controller_pid.c:116` negates yaw before the mixer. Seen from above, nose up:

```
      front
  M4 (D0)   M1 (D8)
   CW         CCW
        \   /
         XIAO
        /   \
   CCW        CW
  M3 (D2)   M2 (D3)
      rear
```

| Motor | Corner | GPIO / pad | Spins (from above) | Prop |
|---|---|---|---|---|
| M1 | front right | GPIO7 / D8 | counter-clockwise | CCW prop |
| M2 | rear right | GPIO4 / D3 | clockwise | CW prop |
| M3 | rear left | GPIO3 / D2 | counter-clockwise | CCW prop |
| M4 | front left | GPIO1 / D0 | clockwise | CW prop |

Many 8520 motors are sold as red/blue wires = CW and black/white = CCW. Check each one on the bench before fitting props: reversing the two wires of a brushed motor reverses its spin.

At every power-up the binary pulses each motor at 20 % for 50 ms, with 150 ms gaps, in the order M1, M2, M3, M4. Watch the order: front right, rear right, rear left, front left. If the order is different, a motor is on the wrong pad.

### Motor PWM

The binary sets the LEDC timer to 15 kHz, 8-bit (256 steps). Values from the `pwm_timmer_init` disassembly: `0x3a98` = 15000 Hz, 8 bits. The current source says 24 kHz (`motors.c:35`), so a rebuild changes it.

15 kHz is fine for 8520 coreless motors with AO3400 MOSFETs and a 100 Ohm gate resistor. The AO3400 gate charge is about 6 nC. Through 100 Ohm from a 3.3 V pin, each edge takes roughly 0.1 to 0.2 us against a 66.7 us period, so switching loss is a few mW. Per motor also fit:

- a Schottky diode across the motor (SS14, B5819W or 1N5819), cathode to battery plus. Without it the drain spikes on every PWM edge.
- a 10 to 100 kOhm resistor from gate to GND, so the motor stays off while the XIAO boots and the pin floats.

The motors may whine at 15 kHz. That is normal.

### Battery voltage divider

The firmware reads the battery on GPIO2 (D1), ADC1 channel 1, 11 dB attenuation, 30 samples every 100 ms. It multiplies the pin voltage by 2 (`pm_esplane.c:120`, `pmEnableExtBatteryVoltMeasuring(..., 2)`; the binary stores 2.0f in `extBatVoltMultiplier`). So it expects a 1:1 divider:

```
BAT+ ---[100k 1%]---+--- D1 (GPIO2)
                    |
                 [100k 1%]   [100 nF]
                    |            |
GND  ---------------+------------+
```

At 4.35 V (full LiHV BT2.0 cell) the pin sees 2.18 V, inside the ADC range. The divider draws 21 uA.

What the firmware does with the reading (`pm_esplane.c:340-420`, `pm_esplane.h:37-64`):

- Below 3.2 V for 5 s: state "lowPower", it runs the low-battery LED sequence. It still allows flight (`systemSetCanFly(true)`).
- Below 3.0 V: the shutdown function is empty. Nothing happens.
- Thrust is not compensated for voltage (`ENABLE_THRUST_BAT_COMPENSATED` is commented out in `motors.h`).
- `CONFIG_ADC1_PIN=10` in sdkconfig is not the battery pin on the S3. `adc_esp32.c:40` hard-codes ADC1 channel 1.

If D1 is left floating, the ADC reads noise, `pm.vbat` in cfclient shows nonsense, and the low-battery LED pattern may run. Flight is not affected. There is no low-voltage motor cutoff in either case. Land when the drone sags, or after 3 minutes on a 480 mAh pack, until battery telemetry exists.

### Flight controller limits

| Item | Value in the binary | Change at runtime (CRTP param) | Source |
|---|---|---|---|
| Rate PID roll/pitch | kp 190, ki 440, kd 2.6, i-limit 33.3 | yes, `pid_rate.roll_kp` etc. | `pid.h:33-42`, `attitude_pid_controller.c:201-211` |
| Rate PID yaw | kp 120, ki 16.7, kd 0 | yes, `pid_rate.yaw_*` | `pid.h:44-47` |
| Attitude PID roll/pitch | kp 5.3, ki 2.5, kd 0 | yes, `pid_attitude.*` | `pid.h:49-57`, `attitude_pid_controller.c:189-199` |
| Attitude PID yaw | kp 6, ki 1, kd 0.35 | yes | `pid.h:59-62` |
| Roll/pitch mode | angle (yaw: rate) | yes, `flightmode.stabModeRoll/Pitch/Yaw` | `crtp_commander_rpyt.c:74-76, 263-273` |
| Idle thrust when armed | 0 | yes, `powerDist.idleThrust` | `power_distribution_stock.c:57-61, 151-153` |
| Motor test values | off | yes, `motorPowerSet.enable/m1..m4` | `power_distribution_stock.c:143-149` |
| Commander thrust range | below 1000 = 0, cap 60000 | no, rebuild | `crtp_commander_rpyt.c:41-42` |
| Thrust lock until a thrust 0 packet | always | no | `crtp_commander_rpyt.c:166-171` |
| Setpoint watchdog | 500 ms level, 2000 ms motors off | no | `commander.h:35-36` |
| Armed at boot | yes (`ARM_INIT true`); the thrust lock is the only arming | no | `system.c:76-85` |
| Low battery | 3.2 V warn, 3.0 V does nothing | no | `pm_esplane.h:37-50` |
| PWM | 15 kHz, 8-bit | no | binary |
| Hover thrust `thrustBase` | 42000 | yes, but only used in alt-hold/pos-hold (needs a flow deck) | `position_controller_pid.c:143-146` |

The PID gains are for ESP-FLY's 30 mm props. 8520 motors with 65 mm props have more thrust and more rotor inertia, so expect roll/pitch oscillation. If it shakes, lower `pid_rate.roll_kp` and `pid_rate.pitch_kp` first (try 120, then 90), then `ki`. Params live in RAM and reset at every reboot. To keep values, edit `pid.h` and rebuild.

To tune, connect cfclient with UDP support to `udp://192.168.43.42` (props off for the first try). The drone replies to whoever sent the last packet, and cfclient sends its own setpoints, so close the iPhone page while cfclient is connected.

The binary also probes for a PMW3901 flow sensor on SPI (GPIO34-37). The boot log must show `PMW3901 SPI connection [FAIL]`. If it ever says OK, the firmware switches to position hold and the sticks control velocity, not angle.

What the build does on power-up: makes a Wi-Fi network `ESP-DRONE_` plus its 12-digit MAC address, password `12345678`, channel 1, address 192.168.43.42, at most 3 devices. It listens for commands on UDP port 2390.

## 2. Flash the camera (ESP32-CAM) on Windows

Plug the ESP32-CAM onto the ESP32-CAM-MB adapter and connect USB. Find its COM port in Device Manager.

Install arduino-cli once (PowerShell):

```powershell
winget install ArduinoSA.CLI
arduino-cli config init
arduino-cli config add board_manager.additional_urls https://espressif.github.io/arduino-esp32/package_esp32_index.json
arduino-cli core update-index
arduino-cli core install esp32:esp32@3.3.13
```

Build and upload, from the `software` folder. Replace `COM5`:

```powershell
py tools\embed_page.py
arduino-cli compile --fqbn esp32:esp32:esp32cam EmberCam
arduino-cli upload -p COM5 --fqbn esp32:esp32:esp32cam EmberCam
arduino-cli monitor -p COM5 -c baudrate=115200
```

If upload fails with "Failed to connect", hold the IO0 button on the MB adapter, press and release RST on the camera, then release IO0 and upload again. After upload, press RST once.

The serial monitor shows `SD card: mounted`, then `connected to ESP-DRONE_..., IP 192.168.43.200` once the flight board is on, then a status line every 5 s.

## 3. Prepare the SD card

Format a 32 GB or smaller card as FAT32. Copy the `sdcard/models` folder to the card root, so the card has `models/tf.min.js`. Details and download sources: `sdcard/README.md`. To download fresh copies: `py tools\fetch_models.py`.

## 4. First power-up, props OFF

1. Take all four props off.
2. Power the drone from the battery and keep it still and level for 3 s (gyro calibration). Watch the motor pulses: front right, rear right, rear left, front left (M1 to M4). The flight board makes `ESP-DRONE_xxxxxxxxxxxx`. The ESP32-CAM joins it within about 10 s.
3. On the iPhone: Settings, Display & Brightness, Auto-Lock, Never. Turn Low Power Mode off (it forces a 30 s auto-lock). Then Settings, Wi-Fi, join `ESP-DRONE_xxxxxxxxxxxx`, password `12345678`. iOS will say "No Internet Connection". Stay connected. If iOS jumps to another known network, turn off Auto-Join for that network.
4. In Safari open `http://192.168.43.200` (or `http://embercam.local`). For full screen, use Share, Add to Home Screen.
5. Turn the phone sideways. Check the top-left chip shows a time in ms with a green dot, and the video plays.
6. Pull the left stick fully down. Slide the ARM switch to the right. The label shows ARMED.
7. Raise the left stick a little. All four motors spin up slowly.
8. Direction checks (the drone should tilt the stated way, so the named motors speed up):
   - Right stick forward: rear motors faster (nose down).
   - Right stick right: left motors faster (right side down).
   - Left stick right: the drone would yaw clockwise seen from above. Motors spinning one way (the clockwise pair) slow down. Hard to see without props; confirm in the first hover.
   If an axis is reversed, flip its `*_SIGN` in `EmberCam.ino`, upload, test again.
9. Failsafe test: with motors spinning, press the iPhone's lock button. Motors stop within about half a second. Unlock, re-arm needed.
10. Tap the ARM switch. Motors stop at once.

How the phone finds the camera: the camera always takes 192.168.43.200. The flight board's DHCP server hands out 192.168.43.43 to .142 (ESP-IDF 5.0.7 default for a server at .42: start at .43, 100 addresses), so .200 never collides with the phone.

## 5. First flight

- Indoors, open room, prop guards on, battery charged.
- Arm, raise throttle slowly until it lifts. ESP-Drone holds the angle level, not the height. You control height with throttle.
- Tracking: pick a class under "Track", tap a box to lock it. The text shows how far the target is from the centre. You steer by hand.
- The drone has no backup radio. If Wi-Fi drops, motors stop and it falls. Fly low.

## Tests

From the `software` folder on Linux or macOS:

```
g++ -std=c++17 -Wall -Wextra -I EmberCam tests/control_test.cpp -o /tmp/control_test && /tmp/control_test
python3 tests/test_packets.py
pip install playwright websockets pillow && python3 -m playwright install chromium
sudo python3 tests/test_page.py                  # ports 81 and 82 need root
sudo MODELS=sdcard python3 tests/test_page.py    # also loads the real detector
```

Expected: `control_test` 328 checks, `test_packets.py` 10 tests, `test_page.py` 7 tests (1 skipped without `MODELS`). `test_page.py` includes a reconnect test: the mock camera drops the WebSocket, and the page must reconnect and re-request the video stream. If Playwright's own Chromium is missing, set `CHROME=/path/to/chrome`.

Opening `EmberCam/page.html` straight from disk starts demo mode: moving test shapes as video, a fake detector, working sticks and ARM, no network.

## Protocol notes (checked in the ESP-FLY source)

- Packet: byte `0x30`, then little-endian float roll (deg), float pitch (deg), float yaw rate (deg/s), uint16 thrust, then one checksum byte = sum of the first 15 bytes mod 256. 16 bytes total.
- Thrust below 1000 counts as 0. Thrust above 60000 is capped at 60000.
- The firmware negates the yaw value internally. Pitch follows the Crazyflie habit: forward is negative on the wire.
- After 500 ms without packets the drone levels out and re-locks thrust. The next nonzero thrust is ignored until a 0 arrives. After 2 s it stops the motors.
- The drone sends any replies to whoever sent the last packet. Only the camera sends, so replies come to the camera.
- If the flight board reboots (for example a brownout when the 1S pack sags), it starts with thrust locked (`crtp_commander_rpyt.c:81`). It ignores the camera's nonzero thrust until the throttle goes to the bottom. It also recalibrates the gyro, which needs the drone still. The camera and the phone lose the Wi-Fi with it: the camera failsafes, rescans every 8 s, and the page reconnects and restarts the video by itself. Arm again.
- Checksum and size checks: `wifi_esp32.c:144-163` (packet must be at most 60 bytes with a valid sum byte). AP: channel 1, WPA/WPA2, at most 3 stations, 192.168.43.42 (`wifi_esp32.c:28-31, 229-253`).
