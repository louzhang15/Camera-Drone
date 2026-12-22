# Revision I regression check

Both generic heartbeat-loss scenarios returned, landed and disarmed. One additional LOITER attempt stopped before takeoff because the simulator refused to arm. No pre-arm checks were bypassed.

## Scope and controls

The [original run](sitl-report.md) and this check used the same ArduCopter 4.7.3 Linux SITL binary and copter defaults, verified by SHA-256. Both scripts ran locally under WSL Ubuntu, Python 3.12.3 and pymavlink 2.4.50. A private network namespace exposed only loopback and had no external route. The telemetry endpoint was 127.0.0.1 port 5760. No hardware or external connection was involved. The simulator exited after each attempt. The final process check found no arducopter process.

Each completed run started with clean simulated EEPROM, the generic quad model and requested 6× speed. Both echoed FS_GCS_ENABLE = 1, FS_OPTIONS = 0 and RC_OVERRIDE_TIME = 100 s. The last setting controls the simulated stick override. The GCS timeout stayed at its default. Channels 1–4 were centered at 1500 before LOITER. Only the first case switched back to GUIDED after the hold. Outgoing GCS heartbeats then stopped while telemetry continued.

## Evidence

Recorded lines give the event, latest position timestamp in simulated milliseconds, relative altitude in mm, approximate horizontal offset from the pre-arm GPS sample in metres, mode and armed flag. Negative landing altitudes are relative sensor readings.

**GUIDED passed.** The interval between the last pre-loss sample and observed RTL was 4.802 simulated seconds.

```text
takeoff 60290 4858 0.02 GUIDED 128
loiter 64490 4841 13.46 LOITER 128
hold 74690 4865 15.86 LOITER 128
beforeLoss 74690 4865 15.86 GUIDED 128
RTL 79492 4862 15.87 RTL 128
GCS Failsafe
SIM Hit ground at 0.500627 m/s
Disarming motors
land 125892 -22 0.01 RTL 0
```

**LOITER passed on retry.** The first attempt returned command 400 result 4 and “Arm: Logging not started” in GUIDED. The harness timed out waiting for arming and exited without exercising heartbeat loss. The same script and settings in a fresh isolated namespace then completed with a 4.800 simulated second interval.

```text
takeoff 60312 4865 0.02 GUIDED 128
loiter 64512 4852 13.45 LOITER 128
hold 74712 4869 15.86 LOITER 128
beforeLoss 74712 4869 15.86 LOITER 128
RTL 79512 4868 15.87 RTL 128
GCS Failsafe
SIM Hit ground at 0.500651 m/s
Disarming motors
land 125912 -16 0.01 RTL 0
```

These intervals reflect sampled telemetry. They do not establish exact timeout timing, physical landing accuracy, radio receiver loss behaviour or the performance of Revision I hardware. The simulation did not model this aircraft's mass, guards, motors, batteries or camera.
