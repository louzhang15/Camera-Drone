#!/usr/bin/env python3
"""Packet and failsafe tests for EmberCam.

Run:  python -m unittest tests/test_packets.py   (needs g++ on the PATH, Linux or macOS)

1. Builds commander packets in Python with struct and compares them with the C++
   build_commander_packet() in EmberCam/control.h (via tests/control_test.cpp --dump).
2. Runs a mock ESP-Drone on a UDP port. The mock ports the receive logic from the
   ESP-FLY firmware: checksum check (wifi_esp32.c), thrust lock and MIN/MAX thrust
   (crtp_commander_rpyt.c), and the 500 ms / 2000 ms setpoint watchdog (commander.c).
   control_test --sim flies a scripted session at 50 Hz against it, then the phone "disappears".
"""
import os
import socket
import struct
import subprocess
import tempfile
import threading
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
INC = os.path.join(HERE, "..", "EmberCam")
SRC = os.path.join(HERE, "control_test.cpp")

# Shared test vector, also in control_test.cpp.
VEC1 = (1.5, -2.25, 30.0, 0x1234)
VEC1_HEX = "300000c03f000010c00000f041341276"

MIN_THRUST, MAX_THRUST = 1000, 60000
WDT_STABILIZE_S, WDT_SHUTDOWN_S = 0.5, 2.0


def commander_packet(roll, pitch, yaw, thrust):
    body = struct.pack("<BfffH", 0x30, roll, pitch, yaw, thrust)
    return body + bytes([sum(body) & 0xFF])


_BIN = None


def control_bin():
    global _BIN
    if _BIN is None:
        out = os.path.join(tempfile.mkdtemp(prefix="embercam_"), "control_test")
        subprocess.run(["g++", "-std=c++17", "-O1", "-Wall", "-Wextra", "-I", INC, SRC, "-o", out], check=True)
        _BIN = out
    return _BIN


class MockDrone:
    """Receive side of ESP-Drone, enough to check what the motors would do."""

    def __init__(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.settimeout(0.05)
        self.port = self.sock.getsockname()[1]
        self.packets = []          # (t, roll, pitch, yaw, raw_thrust, motor_thrust)
        self.bad = 0
        self.thrust_locked = True
        self.priority_disabled = True   # commander starts with no setpoint
        self.last_setpoint_t = None
        self.locked_rejects = 0         # nonzero thrust ignored because still locked
        self.watchdog_log = []          # (t, "stabilize"|"shutdown")
        self._stop = False
        self.t0 = None
        self.th = threading.Thread(target=self._run, daemon=True)
        self.th.start()

    def _watchdog(self, now):
        if self.last_setpoint_t is None:
            return
        age = now - self.last_setpoint_t
        if age > WDT_STABILIZE_S and not self.priority_disabled:
            self.priority_disabled = True
            self.watchdog_log.append((now - self.t0, "stabilize"))
        if age > WDT_SHUTDOWN_S and (not self.watchdog_log or self.watchdog_log[-1][1] != "shutdown"):
            self.watchdog_log.append((now - self.t0, "shutdown"))

    def _run(self):
        while not self._stop:
            try:
                data, _ = self.sock.recvfrom(128)
            except socket.timeout:
                self._watchdog(time.monotonic())
                continue
            now = time.monotonic()
            self._watchdog(now)
            if self.t0 is None:
                self.t0 = now
            # wifi_esp32.c: len <= 60, last byte = sum of the rest
            if len(data) > 60 or len(data) < 2 or (sum(data[:-1]) & 0xFF) != data[-1]:
                self.bad += 1
                continue
            crtp = data[:-1]
            if crtp[0] & 0xF3 != 0x30 or len(crtp) != 15:
                self.bad += 1
                continue
            roll, pitch, yaw, thrust = struct.unpack("<fffH", crtp[1:])
            # crtp_commander_rpyt.c
            if self.priority_disabled:
                self.thrust_locked = True
            if thrust == 0:
                self.thrust_locked = False
            if self.thrust_locked or thrust < MIN_THRUST:
                motor = 0
                if self.thrust_locked and thrust >= MIN_THRUST:
                    self.locked_rejects += 1
            else:
                motor = min(thrust, MAX_THRUST)
            self.priority_disabled = False
            self.last_setpoint_t = now
            self.packets.append((now - self.t0, roll, pitch, yaw, thrust, motor))

    def stop(self):
        self._stop = True
        self.th.join(1)
        self.sock.close()


class PacketLayout(unittest.TestCase):
    def test_vector_python(self):
        self.assertEqual(commander_packet(*VEC1).hex(), VEC1_HEX)
        self.assertEqual(len(commander_packet(0, 0, 0, 0)), 16)

    def test_vector_cpp_matches_python(self):
        vecs = [VEC1, (0, 0, 0, 0), (-15.0, 15.0, -120.0, 65535), (0.1, -0.1, 1e-3, 999), (7.25, -3.5, 45.0, 50000)]
        for v in vecs:
            out = subprocess.run([control_bin(), "--dump", *map(repr, v[:3]), str(v[3])],
                                 capture_output=True, text=True, check=True).stdout.strip()
            self.assertEqual(out, commander_packet(*v).hex(), v)

    def test_layout(self):
        p = commander_packet(*VEC1)
        self.assertEqual(p[0], 0x30)                      # port 3 << 4 | channel 0
        self.assertEqual(struct.unpack("<f", p[1:5])[0], 1.5)
        self.assertEqual(struct.unpack("<f", p[5:9])[0], -2.25)
        self.assertEqual(struct.unpack("<f", p[9:13])[0], 30.0)
        self.assertEqual(struct.unpack("<H", p[13:15])[0], 0x1234)
        self.assertEqual(p[15], sum(p[:15]) & 0xFF)

    def test_cpp_unit_tests(self):
        r = subprocess.run([control_bin()], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)


class FailsafeOverUdp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.drone = MockDrone()
        subprocess.run([control_bin(), "--sim", str(cls.drone.port)], check=True, timeout=20)
        time.sleep(2.4)   # let the mock watchdog run out after the last packet
        cls.drone.stop()
        cls.p = cls.drone.packets

    def test_all_packets_valid(self):
        self.assertEqual(self.drone.bad, 0)
        self.assertGreater(len(self.p), 150)

    def test_unlock_before_thrust(self):
        first_nz = next(i for i, x in enumerate(self.p) if x[4] > 0)
        self.assertEqual(self.p[0][4], 0, "first packet must be thrust 0")
        # ARM at 300 ms, then >= 200 ms of zeros
        self.assertGreaterEqual(self.p[first_nz][0], 0.48)
        self.assertEqual(self.drone.locked_rejects, 0, "a nonzero thrust hit a locked drone")
        self.assertTrue(any(x[5] > 0 for x in self.p), "motors never spun in the mock")

    def test_ramp_limit(self):
        for a, b in zip(self.p, self.p[1:]):
            self.assertLessEqual(b[4] - a[4], 800 + 1)

    def test_rate_50hz(self):
        ts = [x[0] for x in self.p]
        gaps = sorted(b - a for a, b in zip(ts, ts[1:]))
        self.assertAlmostEqual(gaps[len(gaps) // 2], 0.020, delta=0.005)

    def test_failsafe_zero_then_silence(self):
        last_nz = max(i for i, x in enumerate(self.p) if x[4] > 0)
        t_last_nz = self.p[last_nz][0]
        # sticks stop at 2.5 s; failsafe after 300 ms (+ one tick + scheduling slack)
        self.assertLess(t_last_nz, 2.5 + 0.30 + 0.08)
        tail = self.p[last_nz + 1:]
        self.assertTrue(all(x[4] == 0 for x in tail))
        self.assertGreaterEqual(len(tail), 40, "about 1 s of thrust 0 expected")
        self.assertLess(self.p[-1][0] - t_last_nz, 1.0 + 0.15)
        # after silence the drone's own watchdog runs: stabilize at 0.5 s, shutdown at 2 s
        kinds = [k for _, k in self.drone.watchdog_log]
        self.assertIn("stabilize", kinds)
        self.assertIn("shutdown", kinds)

    def test_roll_and_pitch_limits(self):
        for x in self.p:
            self.assertLessEqual(abs(x[1]), 15.0)
            self.assertLessEqual(abs(x[2]), 15.0)
            self.assertLessEqual(x[4], 50000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
