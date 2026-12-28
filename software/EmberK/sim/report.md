# EMBER Revision K in the ArduCopter simulator

**Result.** 54 of 54 checks passed on 28 Dec 2026. Written by `sim/fly.py`; run `make sim` to repeat it.

Simulation only. No MicoAir743, ESC, motor, RP1, Pocket, XIAO or iPhone took part.

## What ran

- Flight controller: official ArduCopter V4.7.3 Linux SITL build, SHA-256 `37e8502e9dd7ed19f4e825c37e2992f4128d41f1cc92837c1dc07a172b62cb1e`, generic quad model, real-time speed.
- Parameters: upstream `copter.parm`, then [`ember-k.param`](../ember-k.param), then [`sitl.param`](sitl.param).
- Phone link: [`bridge.h`](../bridge.h), the file the XIAO sketch compiles, built for the PC as `sitl_bridge` and joined to SERIAL1 over TCP.
- Phone: a script writing the page's stick text 30 times a second.
- Pocket: PWM values on SITL's RC input port. `SIM_RC_FAIL 1` stands for the Pocket switched off.
- Height and tilt come from the simulator's own `SIM_STATE`, read on a separate link.

## Checks

| # | Check | Result | Measured |
|---:|---|---|---|
| 1 | Every ember-k.param name exists in ArduCopter and holds its value | pass | 46 parameters; not in the simulator: SERIAL8_PROTOCOL; replaced for the simulator: BATT_AMP_PERVLT, FRAME_TYPE, SIM_BATT_VOLTAGE, SIM_GPS1_ENABLE |
| 2 | Arming refused with throttle up | pass | page shows: 'throttle not at bottom' |
| 3 | Arming refused with Pocket switch on POCKET | pass | page shows: 'Pocket switch is on POCKET' |
| 4 | Arming refused with the Pocket throttle up | pass | page shows: 'Pocket throttle not at bottom' |
| 5 | Arming refused with the Pocket switched off | pass | page shows: 'Pocket radio not seen: switch it on' |
| 6 | Arming refused by ArduPilot on a low battery | pass | page shows: 'flight controller refused to arm' |
| 7 | ArduPilot's reason reaches the page | pass | page shows: 'Arm: Battery 1 below minimum arming voltage' |
| 8 | Still disarmed after four refused attempts | pass |  |
| 9 | Phone arms in Stabilize with all ArduPilot arming checks on | pass | armed after 0.18 s, no GPS, no compass |
| 10 | Phone throttle holds a hover by hand in Stabilize | pass | height 2.2 m after 14 s, aim 2.5 m, thumb at 35% |
| 11 | Right stick forward tilts the nose down | pass | pitch -12.1 deg at 60% stick |
| 12 | Right stick right tilts the right side down | pass | roll 10.8 deg at 60% stick |
| 13 | Left stick right turns clockwise | pass | heading change 74 deg in 1.5 s |
| 14 | Phone switches to AltHold and the height holds | pass | mode change after 0.02 s, drift +0.03 m in 5 s with throttle at middle |
| 15 | Pocket switch takes the sticks in flight | pass | ArduPilot follows the Pocket 0.16 s after the switch, page says POCKET after 0.16 s |
| 16 | Pocket flies and the phone sticks do nothing | pass | roll +11.3 deg: Pocket right, phone full left |
| 17 | ArduPilot itself ignores phone overrides while the switch is on POCKET | pass | full-left overrides sent around the bridge for 1.5 s, peak roll -0.5 deg |
| 18 | Phone mode change refused while the Pocket flies | pass | page shows: 'Pocket has control' |
| 19 | Mode unchanged by the phone during takeover | pass | mode 2 |
| 20 | No takeover while the phone throttle differs from the Pocket's | pass | phone 90%, Pocket 50%, ArduPilot throttle 1500 |
| 21 | Control test: the same overrides do steer when the switch is on PHONE | pass | peak roll -24.9 deg |
| 22 | Phone takes over once its throttle matches | pass | after 0.12 s, throttle step -15 PWM |
| 23 | Phone signal lost: Land | pass | Land mode 0.52 s after the last stick message |
| 24 | Landing descent is gentle | pass | 0.58 m/s, page counter fs=1 |
| 25 | Phone steers again when the signal returns, still landing | pass | control back after 0.04 s, roll +9.5 deg, mode 9 |
| 26 | Leaving Land refused with the throttle at the bottom | pass | page shows: 'set the throttle to the middle first' |
| 27 | Still landing after the refused mode tap | pass | mode 9 |
| 28 | Pilot resumes AltHold with one tap | pass | after 0.02 s, height 0.0 m |
| 29 | Plain disarm is refused in the air | pass | page shows: 'in flight: hold KILL to stop the motors' |
| 30 | KILL stops the motors in the air | pass | disarmed after 0.06 s |
| 31 | Pocket motor-stop switch drops the drone at once | pass | on the ground 0.90 s after the switch from 2.0 m |
| 32 | Arming refused while the motor-stop switch is up | pass | page shows: 'flight controller refused to arm' |
| 33 | Motor-stop reason reaches the page | pass | page shows: 'Arm: Motors Emergency Stopped' |
| 34 | Pocket lost alone: the phone keeps flying | pass | mode 2, height 3.4 m |
| 35 | Phone and Pocket both lost: lands and disarms alone | pass | Land after 0.52 s, ArduPilot radio failsafe after 1.57 s, disarmed 12.69 s after the loss |
| 36 | A landing flown by the Pocket is not taken by the phone | pass | phone throttle 0%, Pocket 50%, page says pocket |
| 37 | Pocket's mode switch out of Land takes the sticks back | pass | phone steered the landing after 0.20 s, Pocket had the sticks 0.30 s after its switch, height change +0.01 m in 2 s |
| 38 | XIAO dies in flight, Pocket on: the Pocket has the sticks | pass | Pocket throttle applies after 0.58 s (RC_OVERRIDE_TIME 0.5), mode 2 |
| 39 | XIAO dead for 5 s: ArduPilot lands by its GCS failsafe | pass | Land 5.18 s after the XIAO died (FS_GCS_TIMEOUT 5) |
| 40 | Pocket leaves that landing with its mode switch and flies on | pass | AltHold 0.22 s after the switch, roll +9.2 deg from the Pocket |
| 41 | Pocket lands it with its own mode switch | pass | Land after 0.24 s, disarmed after 11.16 s |
| 42 | XIAO dies in flight, Pocket off: ArduPilot lands alone | pass | Land 1.01 s after the XIAO died (radio failsafe 1 s after the last stick frame, RC_FS_TIMEOUT 1), disarmed after 13.98 s |
| 43 | Arming refused while the mode is still Land | pass | ArduPilot says: ['Arm: Land mode not armable'] |
| 44 | Pocket arms and flies alone with the switch on POCKET | pass | armed after 0.34 s, page says pocket |
| 45 | Phone ARM refused while the Pocket has it armed | pass | page shows: 'already armed by the Pocket' |
| 46 | Pocket arm switch disarms | pass | after 0.42 s |
| 47 | Pocket disarms a phone-armed drone with SA up then down | pass | disarmed 0.40 s after SA went down |
| 48 | Phone disarms on the ground | pass | after 0.10 s |
| 49 | Low battery in flight: Land | pass | Land after 10.10 s below 14.0 V (BATT_LOW_TIMER 10 s) |
| 50 | Battery warning reaches the page | pass | page shows: 'Battery Failsafe', 13.9 V |
| 51 | Phone still steers during the battery landing | pass | roll +9.8 deg |
| 52 | Battery landing ends disarmed | pass | disarmed 22.93 s after the voltage fell |
| 53 | Re-arming refused after a battery failsafe | pass | page shows: 'flight controller refused to arm' |
| 54 | Battery failsafe reason reaches the page | pass | page shows: 'Arm: Battery failsafe' |

## What this does not show

- The generic SITL quad is not Revision K. Its weight, motors, thrust and tuning differ, so climb rates and touchdown speeds are not K's.
- CRSF, the RP1, DShot, the AM32 ESC and its current sensor are not simulated. `SERIAL6_PROTOCOL`, `MOT_PWM_TYPE` and `BATT_AMP_PERVLT` were only checked to load.
- The Pocket switched off is modelled as no RC frames. What the real RP1 sends on signal loss was not tested: check it with the props off.
- The XIAO, its UART, Wi-Fi range, video load and the iPhone's Safari timing are absent. Times above have about 0.1 s resolution.
- KILL and the motor-stop switch drop the drone. The simulator does not model the damage.
