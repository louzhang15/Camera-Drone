# EMBER 297K | Flying from the iPhone

Not built yet. The firmware is written and flown in the ArduCopter simulator only. No hardware has been tested.

## Signal path

1. Safari on the iPhone joins the XIAO's Wi-Fi and shows two sticks over the live video.
2. The page sends stick positions to the XIAO about 30 times a second over a WebSocket.
3. The XIAO sends MAVLink `RC_CHANNELS_OVERRIDE` to the flight controller on UART1.
4. ArduPilot flies in Stabilize or AltHold. No GPS, no missions, no return-to-home.
5. The RadioMaster Pocket stays on through RP1. Switch SD takes control back from the phone, SA disarms and SC stops the motors.

## ArduPilot settings

The full, loadable list is [`software/EmberK/ember-k.param`](../../software/EmberK/ember-k.param). Every name in it loads in ArduCopter 4.7.3 in the simulator, except `SERIAL8_PROTOCOL`, a port only the real board has. None has run on the MicoAir743.

| Parameter | Value | Why |
|---|---|---|
| FRAME_CLASS / FRAME_TYPE | 1 / 12 | Quad X, Betaflight motor order of the stock ESC cable. Motor Test with props off decides between 12 and 1 |
| SERIAL1_PROTOCOL / SERIAL1_BAUD | 2 / 115 | MAVLink2 from the XIAO at 115200 |
| MAV_GCS_SYSID | 255 | Stick overrides are accepted from the XIAO only |
| SERIAL6_PROTOCOL | 23 | RP1 CRSF receiver |
| RC_OPTIONS / RSSI_TYPE | 8224 / 3 | ExpressLRS baud rate, signal strength from the receiver |
| SERIAL8_PROTOCOL | -1 | Board Bluetooth off: it accepts MAVLink without pairing |
| GPS1_TYPE | 0 | No GPS fitted |
| COMPASS_ENABLE | 0 | No compass used |
| EK3_SRC1_POSXY / VELXY / VELZ / YAW | 0 | No position, velocity or compass source |
| RC_OVERRIDE_TIME | 0.5 | XIAO silent for 0.5 s: the Pocket's sticks apply |
| RC5_OPTION | 153 | Pocket SA: arm and disarm |
| ARMING_RUDDER | 0 | No arming or disarming with the yaw stick |
| FLTMODE_CH, FLTMODE1 to 6 | 6, then 0 0 2 2 9 9 | Pocket SB: Stabilize, AltHold, Land |
| RC7_OPTION | 46 | Pocket SD: high lets the phone fly, low ignores the phone |
| RC8_OPTION | 31 | Pocket SC: high stops the motors |
| FS_THR_ENABLE / FS_THR_VALUE / RC_FS_TIMEOUT | 3 / 950 / 1 | Pocket and phone both lost for 1 s: Land |
| FS_GCS_ENABLE / FS_OPTIONS | 5 / 0 | XIAO dead for 5 s while armed: Land, also in Stabilize and AltHold |
| MOT_PWM_TYPE | 6 | DShot600 to the AM32 ESC |
| BATT_MONITOR | 4 | Voltage and current from the ESC sensor |
| BATT_AMP_PERVLT | 78.4 | ESC current sensor 12.75 mV/A |
| BATT_CAPACITY | 1400 | GNB 4S 1400 mAh |
| BATT_ARM_VOLT | 15.0 | No arming below 3.75 V per cell |
| BATT_LOW_VOLT / BATT_FS_LOW_ACT | 14.0 / 1 | 3.5 V per cell for 10 s: Land |
| BATT_CRT_VOLT / BATT_FS_CRT_ACT | 13.2 / 1 | 3.3 V per cell for 10 s: Land |
| MOT_BAT_VOLT_MAX / MIN, MOT_THST_EXPO, INS_GYRO_FILTER | 16.8 / 13.2, 0.55, 80 | ArduPilot starting values for 5 inch props on 4S |
| ARMING_SKIPCHK | 0 | Every arming check stays on |
| AHRS_ORIENTATION | set to match | After rotating the board so USB faces a side opening |

Firmware, wiring, Pocket switches and the props-off tests are in [`software/EmberK/README.md`](../../software/EmberK/README.md). The simulator flight is in [`software/EmberK/sim/report.md`](../../software/EmberK/sim/report.md).

## Simulator practice

The Pocket works as a USB joystick on a PC with any FPV simulator.
