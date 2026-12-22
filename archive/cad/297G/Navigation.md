# Supervised outdoor navigation

This is a capability plan. No flight controller was connected, flashed or configured. No mission is loaded. Keep the independent radio. Safari and the vision model have no authority over the aircraft.

## What revision G accommodates

A top-mounted Foxeer M10-Q250 V2 combines u-blox GNSS and an IST8310 compass. The [SpeedyBee F405 V4 board reference](https://ardupilot.org/copter/docs/common-speedybeef4-v3.html) and [hardware definition](https://github.com/ArduPilot/ardupilot/blob/master/libraries/AP_HAL_ChibiOS/hwdef/speedybeef4v4/hwdef.dat) assign UART6 to GPS and UART2 to RC. Reserve I²C for the external compass and verify its orientation and the power rail. Keep wiring away from high-current paths. A raised mount helps with separation but does not prove compass accuracy.

The [stock V4 feature manifest](https://firmware.ardupilot.org/Copter/stable/speedybeef4v4/features.txt) checked for [4.7.3](https://firmware.ardupilot.org/Copter/stable/speedybeef4v4/firmware-version.txt) enabled u-blox, IST8310, CRSF input and fencing. It disabled optical flow, optical-flow EKF fusion, proximity and scripting. The stable link changes over time. Recheck the exact target and binary before relying on a feature. Confirm available flight modes in the actual controller.

## Evaluation sequence

1. Start with [ArduPilot SITL](https://ardupilot.org/dev/docs/sitl-simulator-software-in-the-loop.html). Use simulated coordinates and a supervised pilot override. Exercise poor position estimates, mission interruption, link loss, low battery, fence behaviour and landing. Never infer hardware readiness from simulation.
2. On the bench without props, verify correct firmware, sensor orientation, motor mapping, receiver takeover, battery sensing, [radio failsafe](https://ardupilot.org/copter/docs/radio-failsafe.html), GPS status, compass and logging. Verify actual control response independently of the iPhone. A web input timeout resets the bench display only.
3. After mechanical and power qualification, evaluate manual stabilization and then [Loiter](https://ardupilot.org/copter/docs/loiter-mode.html) in a legal, clear outdoor test area. Require a reliable position estimate and low vibration and magnetic interference.
4. Verify [Return to Launch](https://ardupilot.org/copter/docs/rtl-mode.html) against the actual home location, altitude settings, terrain, obstacles and [fence](https://ardupilot.org/copter/docs/common-geofencing-landing-page.html). Returning directly can intersect obstacles. Never treat it as automatic obstacle avoidance.
5. Only after supervised takeover and return tests, assess [Auto waypoint missions](https://ardupilot.org/copter/docs/auto-mode.html) within the approved operating area. Keep a qualified pilot ready to intervene.

## Loss of control link

In [isolated simulation](../../../software/tests/sitl-report.md), two early Loiter trials descended rapidly. With explicit settings both Guided and Loiter returned and disarmed after loss of ground-station heartbeat. This tests a generic quad. Treat [ground station loss](https://ardupilot.org/copter/docs/gcs-failsafe.html) and [RC loss](https://ardupilot.org/copter/docs/radio-failsafe.html) separately. The bench Wi-Fi page sends no MAVLink heartbeats. Do not copy the simulation override timeout to flight hardware.

## Boundaries

GPS cannot provide dependable indoor position hold. The selected firmware lacks the required optical flow path. Even a more capable autopilot with optical flow and a downward rangefinder needs visible floor texture and independent obstacle sensing. Smoke can defeat those assumptions. The 32 × 24 thermal array is unsuitable for navigating obstacles or declaring a room clear. This aircraft is not for active incidents or rescue decisions.

This build exceeds 250 g. For Montréal, review [Transport Canada registration](https://tc.canada.ca/en/aviation/drone-safety/registering-your-drone), [pilot requirements](https://tc.canada.ca/en/aviation/drone-safety/drone-pilot-licensing/getting-drone-pilot-certificate) and [airspace and emergency restrictions](https://tc.canada.ca/en/aviation/drone-safety/learn-rules-you-fly-your-drone/where-fly-your-drone). Verify local launch rules, permissions, visual line of sight and the specific site before outdoor tests. Do not fly near emergency operations.
