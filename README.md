> **Current build** — [Revision K, manual flight and iPhone control](cad/297K/README.md). J mechanics with a MicoAir743 V2 controller, no GPS. [Order list](cad/297K/EMBER-297K-order-list.xlsx).

# EMBER | Dual-camera drone experiment

## Folder layout

| Folder | What is in it |
|---|---|
| `starter-mini` | EMBER Mini, the cheap starter drone. Build this first |
| `build` | Everything for Revision K in one place: order list, CAD, print files, guides |
| `cad/297K` | Revision K source files |
| `software` | Bench camera code (`Ember`), the [Revision K iPhone link](software/EmberK/README.md) (`EmberK`), the phone page, laptop recognition and tests |
| `archive` | Revisions 297 to 297J, the review zips and leftovers. Kept for reference |

Start with a USB-powered tabletop camera. The prototype can show two views on a phone, learn a simple thermal pattern on the sensor board, and send color snapshots to a laptop for recognition.

**Keep this prototype away from active incidents, flames, hot smoke and people in danger.** It provides no fire suppression, fire protection or rescue assurance. A missing detection never means a room is clear. No combined aircraft has flown or been qualified.

![Revision J assembly](archive/cad/297J/Jdual.png)

## What to get first

| Part | Purpose |
|---|---|
| 1 × [Seeed XIAO ESP32S3 Sense](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/) with the camera expansion board and Wi-Fi antenna | Top-stacked color camera, local web server and thermal classifier. The base board alone lacks the camera. |
| 1 × [Adafruit MLX90640 #4407](https://www.adafruit.com/product/4407) | 32 × 24 thermal array, 55° × 35°, 3.5 g. The wide-angle model sees fewer pixels per target. |
| USB-C data cable, short I²C leads or STEMMA QT pigtail, insulating pads, fixture and PETG | USB bench power, wiring and [A1 camera prints](archive/cad/297H/README.md). |
| Phone and optional laptop | Browser for sensor readings. [Laptop setup](software/recognition/README.md) for pretrained object recognition. |

Hold the aircraft order until the [mechanical and electrical checks](archive/cad/297G/Checks.md) are resolved.

## iPhone touch controls

The ESP32 hosts [the local page](software/dashboard.html). Rotate Safari to landscape for both sticks and a choice of colour or thermal view. Stick inputs reach the USB serial monitor only. The laptop runs RGB recognition.

## Bench assembly

1. With USB disconnected, seat the Sense camera expansion board and attach the supplied antenna. Place the camera above the main PCB with both lenses looking forward when the [modular mount](archive/cad/297H/README.md) stands upright. Support the carrier independently. Leave the thermal sensor exposed.
2. Connect the labeled pads below. Check continuity, polarity and shorts before powering. Use USB only. Do not connect the aircraft power rails.

| Sense | Adafruit #4407 |
|---|---|
| 3V3 | VIN |
| GND | GND |
| D4 / GPIO5 | SDA |
| D5 / GPIO6 | SCL |

3. Use Arduino CLI with the Espressif board package index configured. Tested build target below. The camera uses its own control bus on GPIO40/39. The MLX uses Wire at address 0x33. If you edit dashboard.html, run python software/embed.py to refresh the embedded page.

```powershell
arduino-cli core install esp32:esp32@3.3.12
arduino-cli lib install "Adafruit BusIO@1.17.4" --no-deps
arduino-cli lib install "Adafruit MLX90640@1.1.2" --no-deps
$board = "esp32:esp32:XIAO_ESP32S3:PSRAM=opi,CDCOnBoot=default"   # on this board "default" is USB serial Enabled, "cdc" is Disabled
arduino-cli compile --fqbn $board software/Ember
arduino-cli board list
# Replace COM7 with the actual board port
arduino-cli upload --fqbn $board -p COM7 software/Ember
arduino-cli monitor -p COM7 --config baudrate=115200
```

4. Join **Ember-Bench** on the phone using the password printed repeatedly over serial. It changes on reboot. Stay connected without internet and open http://192.168.4.1/ or the printed IP. Anyone on this local network can see images and train the model. Use a private bench space. Opening [dashboard.html](software/dashboard.html) directly on a computer gives a synthetic preview only.
5. Check each view independently. If one shows unavailable, disconnect power and check seating, wiring and PSRAM settings. Move a warm mug from side to side and check image orientation, latency and field of view. The images are neither aligned nor synchronized. The palette rescales per frame. Watch the numeric extrema as well.
6. Fix the camera in place. Collect at least three empty frames and three frames with a warm mug at a fixed spot. The ESP32 learns two averages of 8 × 6 temperature patterns relative to each frame's mean. It compares new frames by squared distance, withholding near ties. Labels reset on power loss. A changed viewpoint, new heat source or warm background can cause wrong matches. Test on separate trials, vary distance and record misses and false alarms.
7. Run the [laptop detector](software/recognition/README.md) on color images, first on a saved photo and then over the camera network. Predictions appear on the laptop. The board does not run this larger model. Check camera-only and concurrent viewing for stalls or restarts. Unplug USB to check how the viewer handles lost frames.

## Phone controls and flight readiness

Revision H mounts the carriers on the front top posts of a proposed carbon frame. Test the [GPS retainer](archive/cad/297G/Print-test.md) without power. Use manufactured propellers only. The local phone page has no motor connection. The proposed flight controller requires a separate pilot radio and independent failsafe tests. See [navigation limits](archive/cad/297G/Navigation.md) and the [simulation results](software/tests/sitl-report.md).

## What seeing through smoke means

[Thermal imaging can reveal heat through some smoke](https://www.flir.com/discover/home-outdoor/can-thermal-imaging-see-through-walls/). Walls and regular window glass block the view. Water droplets, hot backgrounds and low contrast can hide a target. A 0.5 m wide subject at 5 m spans roughly 3 pixels on this sensor, using 32 × 0.5 / (2 × 5 × tan(27.5°)). That is too little detail to count on distinguishing a person from an animal. The color camera also loses detail in smoke.

For future recognition work, evaluate a higher resolution LWIR module such as [Lepton 3.5](https://oem.flir.com/products/lepton?model=500-0771-01) on the bench with a compatible interface. It needs different firmware and mounting. Train on real thermal data with separate scenes for evaluation, including occlusion and hot objects. Measure missed targets and false alarms by range. A color model's scores cannot validate this task.

## Local checks

- Compile and run software/tests/learner.cpp with a C++11 or newer compiler. It checks synthetic patterns and rejected invalid readings.
- Run python tests/dashboard.py from the software folder with Playwright and Microsoft Edge installed. It checks portrait and landscape layouts, camera switching, stale images, training, release and link loss.
- See archive/cad/297G/Checks.md for the geometry checks and software/recognition/README.md for sample-photo testing.

