# EMBER 297K | Flying from the iPhone

Not built yet. This is the plan the firmware work will follow once the parts arrive.

## Signal path

1. Safari on the iPhone joins the XIAO's Wi-Fi and shows two sticks over the live video.
2. The page sends stick positions to the XIAO about 30 times a second over a WebSocket.
3. The XIAO sends MAVLink `RC_CHANNELS_OVERRIDE` to the flight controller on UART1.
4. ArduPilot flies in Stabilize or AltHold. No GPS, no missions, no return-to-home.
5. The RadioMaster Pocket stays on through RP1. A switch on it takes control back from the phone, and another disarms.

## ArduPilot settings to start from

| Parameter | Value | Why |
|---|---|---|
| FRAME_CLASS / FRAME_TYPE | 1 / 1 | Quad X |
| SERIAL1_PROTOCOL | 2 | MAVLink2 from the XIAO |
| SERIAL1_BAUD | 115 | 115200 |
| SERIAL6_PROTOCOL | 23 | RP1 CRSF receiver |
| GPS1_TYPE | 0 | No GPS fitted |
| RC_OVERRIDE_TIME | 0.5 | Phone link lost for 0.5 s → hand back to the Pocket |
| FS_THR_ENABLE | 3 | Pocket and phone both lost → land |
| FLTMODE1 / FLTMODE2 | 0 / 2 | Stabilize / AltHold |
| MOT_PWM_TYPE | 6 | DShot600 to the AM32 ESC |
| BATT_MONITOR | 4 | Voltage and current from ESC sensor |
| BATT_AMP_PERVLT | 78.4 | ESC current sensor 12.75 mV/A |
| BATT_LOW_VOLT | 14.0 | Land warning |
| AHRS_ORIENTATION | set to match | After rotating the board so USB faces a side opening |

Check each value against the ArduPilot release you flash. Test the override timeout and both failsafes with props off before any flight.

## Simulator practice

The Pocket works as a USB joystick on a PC with any FPV simulator.
