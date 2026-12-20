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

## Safety rules in the camera code

- Nothing is sent to the drone until a phone sends sticks.
- Disarmed sends thrust 0 at 50 Hz.
- ARM is refused unless the throttle is at the bottom (page and camera both check).
- After ARM, the camera sends 200 ms of thrust 0 first. ESP-Drone ignores thrust until it sees a 0.
- No stick message for 300 ms (phone locked, Safari in background, Wi-Fi drop): thrust 0 for 1 s, then silence. The drone also cuts its motors 2 s after the last packet. You must re-arm.
- Only the phone that armed can fly. Any phone can disarm.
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

Pins this build uses (from its `sdkconfig`, checked):

| Signal | GPIO | XIAO pad |
|---|---|---|
| Motor 1 | GPIO1 | D0 |
| Motor 2 | GPIO3 | D2 |
| Motor 3 | GPIO4 | D3 |
| Motor 4 | GPIO7 | D8 |
| MPU6050 SDA | GPIO6 | D5 |
| MPU6050 SCL | GPIO5 | D4 |
| MPU6050 INT | GPIO8 | D9 |

The build also sets battery sense on GPIO10, and LEDs on GPIO9 (D10), GPIO11 and GPIO43 (D6). Leave D10 and D6 unconnected unless you add those LEDs.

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
2. Power the drone from the battery. The flight board makes `ESP-DRONE_xxxxxxxxxxxx`. The ESP32-CAM joins it within about 10 s.
3. On the iPhone: Settings, Wi-Fi, join `ESP-DRONE_xxxxxxxxxxxx`, password `12345678`. iOS will say "No Internet Connection". Stay connected.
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

Opening `EmberCam/page.html` straight from disk starts demo mode: moving test shapes as video, a fake detector, working sticks and ARM, no network.

## Protocol notes (checked in the ESP-FLY source)

- Packet: byte `0x30`, then little-endian float roll (deg), float pitch (deg), float yaw rate (deg/s), uint16 thrust, then one checksum byte = sum of the first 15 bytes mod 256. 16 bytes total.
- Thrust below 1000 counts as 0. Thrust above 60000 is capped at 60000.
- The firmware negates the yaw value internally. Pitch follows the Crazyflie habit: forward is negative on the wire.
- After 500 ms without packets the drone levels out and re-locks thrust. The next nonzero thrust is ignored until a 0 arrives. After 2 s it stops the motors.
- The drone sends any replies to whoever sent the last packet. Only the camera sends, so replies come to the camera.
