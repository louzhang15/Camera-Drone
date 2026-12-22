# ArduCopter simulation of ground station loss

**Result.** A simulated quad returned, landed and disarmed after ground station heartbeat loss from both GUIDED and LOITER with matched failsafe settings. An earlier LOITER trial with different options continued pilot control and descended rapidly. Configuration mattered in these tests.

## Environment

Ubuntu on WSL, Python 3.12.3, pymavlink 2.4.50 and [official Linux SITL](https://firmware.ardupilot.org/Copter/stable/SITL_x86_64_linux_gnu/) ArduCopter 4.7.3. The successful trial used the generic quad model, clean simulated EEPROM, [upstream copter defaults](https://raw.githubusercontent.com/ArduPilot/ardupilot/master/Tools/autotest/default_params/copter.parm) and requested 6× speed. SHA-256 values identify the exact downloads.

- arducopter `37e8502e9dd7ed19f4e825c37e2992f4128d41f1cc92837c1dc07a172b62cb1e`
- copter.parm `5e01345b45d1c6190b28bece5638bbdd4cf1cce35e05bbbf480ab24d2b51aa0e`

The temporary test client and simulator ran inside a private network namespace with only loopback enabled, using TCP 127.0.0.1 port 5760. No physical controller, aircraft, radio or mission file was used. The simulator was terminated and process exit verified.

## Evidence

Pre-arm checks rejected missing frame data, missing simulated calibration and a premature arm attempt. The successful run used the simulator defaults and waited for both EKF instances to report GPS use. Arming and takeoff returned accepted command acknowledgments. The test requested 5 m altitude and 15 m northward displacement. Centered simulated controls were supplied for LOITER. A temporary 100 s RC override timeout kept the virtual stick input available during the hold. This was a simulation fixture only.

The simulator echoed FS_GCS_ENABLE = 1 and FS_OPTIONS = 0. The test returned to GUIDED before stopping ground station heartbeats. Incoming telemetry continued. Times below use the most recent GLOBAL_POSITION_INT sample at each event, so mode and position timestamps can differ. Distances are approximate horizontal offsets from the pre-arm GPS sample.

| Event | Simulated seconds since boot | Relative altitude (m) | Offset (m) |
|---|---:|---:|---:|
| GUIDED climb | 60.317 | 4.878 | 0.02 |
| LOITER entered while moving | 64.517 | 4.867 | 13.42 |
| LOITER after braking | 74.717 | 4.885 | 15.85 |
| GUIDED confirmed, outbound heartbeat stopped | 74.717 | 4.885 | 15.85 |
| RTL observed with GCS Failsafe message | 79.517 | 4.883 | 15.86 |
| RTL landed and disarmed | 125.917 | −0.010 | 0.01 |

SITL reported ground contact at 0.499841 m/s. LOITER entry and exit samples alone cannot bound drift during the interval.

## Matched LOITER control

The repeat omitted only the switch back to GUIDED after the hold. Both runs used the same binary and defaults hashes, centered channels 1–4 at 1500, and confirmed FS_GCS_ENABLE = 1, FS_OPTIONS = 0 and RC_OVERRIDE_TIME = 100 s. The GCS heartbeat timeout was left at the simulator default. The 100 s setting applies to the simulated RC override. Only loopback was present and process exit was verified again.

| Event | Simulated seconds since boot | Relative altitude (m) | Offset (m) |
|---|---:|---:|---:|
| GUIDED climb | 60.270 | 4.864 | 0.02 |
| LOITER entered | 64.470 | 4.852 | 13.45 |
| LOITER held, outbound heartbeat stopped | 74.670 | 4.872 | 15.86 |
| RTL observed with GCS Failsafe message | 79.469 | 4.871 | 15.86 |
| RTL landed and disarmed | 125.869 | −0.018 | 0.01 |

The observed transition interval was 4.799 s in LOITER and 4.800 s in GUIDED. These telemetry samples do not measure the exact configured timeout. SITL reported “SIM Hit ground at 0.499766 m/s” and “Disarming motors” in the LOITER repeat.

## Negative results and scope

The first LOITER trial inherited low virtual throttle and hit ground at 2.456229 m/s. A second trial centered the controls and held altitude until heartbeat loss in LOITER. With the original failsafe options and GCS failsafe enabled, it reported “GCS Failsafe - Continuing Pilot Control” and hit ground at 2.449199 m/s. The matched control shows that switching back to GUIDED was unnecessary for RTL under the explicit settings. The original FS_OPTIONS numeric value was not logged.

This exercise covers generic simulated flight logic. It does not verify Ember's frame, power system, guarded propulsion, real receiver loss, phone link, navigation hardware, controller build, obstacle avoidance or suitability for fire response.
