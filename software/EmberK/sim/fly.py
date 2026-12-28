#!/usr/bin/env python3
"""Flies EmberK/bridge.h against ArduCopter SITL: phone flight, Pocket takeover, every failsafe.

    make sim        (from software/EmberK inside WSL Ubuntu or Linux, after sim/setup.sh)

Three actors:
  flight controller  the official ArduCopter SITL binary, loaded with ember-k.param
  phone link         sim/sitl_bridge, the same bridge.h the XIAO runs, fed stick text on stdin
  Pocket radio       PWM values sent to SITL's RC input port (UDP 5501), like the RP1 receiver
The script reads the truth (height, tilt) from the simulator on a separate link and writes
sim/report.md. Nothing here touches real hardware.
"""
import datetime
import hashlib
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import threading
import time

os.environ["MAVLINK20"] = "1"
from pymavlink import mavutil  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
K = os.path.dirname(HERE)
SITL = os.environ.get("EMBER_SITL_DIR", os.path.expanduser("~/ember-sitl"))
PARAM = os.path.join(K, "ember-k.param")
SIMPARAM = os.path.join(HERE, "sitl.param")
STAB, ALTHOLD, LAND = 0, 2, 9
T0 = time.monotonic()
RESULTS = []


def log(*a):
    print(f"[{time.monotonic() - T0:6.1f}]", *a, flush=True)


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    log("PASS" if ok else "FAIL", name, "|", detail)
    return bool(ok)


def wait(cond, timeout, step=0.02):
    t = time.monotonic()
    while time.monotonic() - t < timeout:
        if cond():
            return time.monotonic() - t
        time.sleep(step)
    return None


def fmt(t):
    return "never" if t is None else f"{t:.2f} s"


class Sim:
    """SITL process, a read-only observer link, and the simulated Pocket."""

    def __init__(self):
        self.run = os.path.join(SITL, "run")
        shutil.rmtree(self.run, ignore_errors=True)
        os.makedirs(self.run)
        self.logf = open(os.path.join(self.run, "sitl.log"), "w")
        self.proc = subprocess.Popen(
            [os.path.join(SITL, "arducopter"), "-w", "--model", "quad", "--speedup", "1", "-I0",
             "--defaults", ",".join([os.path.join(SITL, "copter.parm"), PARAM, SIMPARAM])],
            cwd=self.run, stdout=self.logf, stderr=subprocess.STDOUT)
        time.sleep(2)
        self.obs = mavutil.mavlink_connection("tcp:127.0.0.1:5760", source_system=250)
        self.obs.wait_heartbeat(timeout=30)
        self.alive = True
        self.armed, self.mode, self.rc, self.volt = False, None, None, None
        self.alt, self.alt0, self.vd = None, None, 0.0
        self.roll = self.pitch = self.yaw = 0.0
        self.texts, self.params = [], {}
        # Pocket channels: 1 roll, 2 pitch, 3 throttle, 4 yaw, 5 SA arm, 6 SB mode, 7 SD phone switch, 8 SC motor stop
        self.pocket = [1500, 1500, 1000, 1500, 1000, 1000, 2000, 1000] + [1500] * 8
        self.reader = threading.Thread(target=self._reader, daemon=True)
        self.reader.start()
        threading.Thread(target=self._pocket, daemon=True).start()
        for msg_id, hz in ((0, 10), (65, 10), (108, 10), (1, 2)):  # heartbeat, RC_CHANNELS, SIM_STATE, SYS_STATUS
            self.obs.mav.command_long_send(1, 1, mavutil.mavlink.MAV_CMD_SET_MESSAGE_INTERVAL, 0,
                                           msg_id, 1e6 / hz, 0, 0, 0, 0, 0)

    def _reader(self):
        while self.alive:
            try:
                m = self.obs.recv_match(blocking=True, timeout=0.5)
            except Exception:
                return
            if m is None:
                continue
            t = m.get_type()
            if t == "HEARTBEAT" and m.get_srcSystem() == 1 and m.get_srcComponent() == 1:
                self.armed, self.mode = bool(m.base_mode & 128), m.custom_mode
            elif t == "RC_CHANNELS":
                self.rc = [getattr(m, f"chan{i}_raw") for i in range(1, 9)]
            elif t == "SIM_STATE":
                if self.alt0 is None:
                    self.alt0 = m.alt
                self.alt, self.vd = m.alt, m.vd
                self.roll, self.pitch, self.yaw = (57.2958 * v for v in (m.roll, m.pitch, m.yaw))
            elif t == "SYS_STATUS":
                self.volt = m.voltage_battery / 1000.0
            elif t == "STATUSTEXT":
                self.texts.append((time.monotonic(), m.text))
                log("   FC:", m.text)
            elif t == "PARAM_VALUE":
                self.params[m.param_id] = m.param_value

    def _pocket(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        while self.alive:
            s.sendto(struct.pack("<16H", *self.pocket), ("127.0.0.1", 5501))
            time.sleep(0.02)

    def height(self):
        return 0.0 if self.alt is None else self.alt - self.alt0

    def get_param(self, name):
        for _ in range(3):
            self.params.pop(name, None)
            self.obs.mav.param_request_read_send(1, 1, name.encode(), -1)
            if wait(lambda: name in self.params, 1.5) is not None:
                return self.params[name]
        return None

    def set_param(self, name, value):
        for _ in range(3):
            self.params.pop(name, None)
            self.obs.mav.param_set_send(1, 1, name.encode(), value, mavutil.mavlink.MAV_PARAM_TYPE_REAL32)
            if wait(lambda: abs(self.params.get(name, 1e9) - value) < 1e-3, 1.5) is not None:
                return
        raise RuntimeError(f"could not set {name}")

    def text_since(self, t, part):
        return [x for when, x in self.texts if when >= t and part.lower() in x.lower()]

    def close(self):
        self.alive = False
        self.reader.join(2)
        self.proc.terminate()
        try:
            self.proc.wait(5)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        self.logf.close()


class Phone:
    """The bridge process plus a scripted thumb on each stick."""

    def __init__(self):
        self.proc = subprocess.Popen([os.path.join(SITL, "build", "sitl_bridge"), "127.0.0.1", "5762"],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self.on = True           # False = phone locked, Safari in background or Wi-Fi gone
        self.thr = self.yaw = self.roll = self.pitch = 0.0
        self.st = {}
        self.alive = True
        threading.Thread(target=self._send, daemon=True).start()
        threading.Thread(target=self._read, daemon=True).start()

    def _send(self):
        seq = 0
        while self.alive:
            if self.on:
                seq += 1
                self.say(f"S,{seq},{self.thr:.3f},{self.yaw:.3f},{self.roll:.3f},{self.pitch:.3f}")
            time.sleep(1 / 30)

    def _read(self):
        for line in self.proc.stdout:
            try:
                j = json.loads(line)
            except ValueError:
                continue
            if "fc" in j:
                self.st = j

    def say(self, text):
        try:
            self.proc.stdin.write(text + "\n")
            self.proc.stdin.flush()
        except (BrokenPipeError, ValueError, OSError):
            pass

    def centre(self):
        self.yaw = self.roll = self.pitch = 0.0

    def kill(self):                # the XIAO loses power
        self.alive = False
        self.proc.kill()
        self.proc.wait()


# ---------------------------------------------------------------- pilot helpers ----

def expect_reject(ph, name, action, want):
    n = ph.st.get("rejn", 0)
    action()
    t = wait(lambda: ph.st.get("rejn", 0) != n, 5)
    return check(name, t is not None and want in ph.st.get("rej", ""), f"page shows: {ph.st.get('rej', '')!r}")


def ground(sim, ph):
    """Disarmed on the ground, Pocket on with the switch on PHONE, phone connected, checks passed."""
    if sim.armed:
        ph.say("K,1")
        wait(lambda: not sim.armed, 5)
    moved = sim.pocket[5] != 1000
    sim.pocket[:8] = [1500, 1500, 1000, 1500, 1000, 1000, 2000, 1000]
    if moved:
        time.sleep(1.0)                    # ArduPilot debounces the mode switch: let SB settle before the phone picks a mode
    ph.on = True
    ph.thr = 0.0
    ph.centre()
    wait(lambda: sim.height() < 0.3 and abs(sim.vd) < 0.1, 20)
    t = wait(lambda: ph.st.get("fc") == 1 and ph.st.get("arm") == 0 and ph.st.get("pre") == 1 and ph.st.get("rc") == 1
             and ph.st.get("sw") == 1 and ph.st.get("thr", 2000) <= 1100, 60)   # thr: the Pocket throttle the bridge last saw
    if t is None:
        raise RuntimeError(f"not ready to arm: {ph.st}")
    time.sleep(0.3)                        # a hand needs 0.6 s to hold ARM; the bridge refuses one 0.1 s after a flight


def arm(sim, ph, mode):
    ground(sim, ph)
    ph.say(f"M,{mode}")
    wait(lambda: sim.mode == mode, 3)
    ph.say("A,1")
    return wait(lambda: sim.armed, 6)


def takeoff(sim, ph, height=3.0):
    """AltHold take-off: throttle above middle climbs, middle holds."""
    t = arm(sim, ph, ALTHOLD)
    if t is None:
        raise RuntimeError(f"did not arm: {ph.st}")
    ph.thr = 0.8
    wait(lambda: sim.height() >= height - 0.5, 15)
    ph.thr = 0.5
    time.sleep(2.5)


TRIM = [0.0]  # what the thumb has learned about the hover throttle, kept between calls


def fly_stabilize(sim, ph, seconds, target=2.5):
    """A pilot's thumb on the throttle in Stabilize: hold a height by hand, learning the hover point."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        err = target - sim.height()
        TRIM[0] = min(0.2, max(-0.3, TRIM[0] + 0.05 * err * 0.05))
        ph.thr = min(0.75, max(0.2, 0.5 + TRIM[0] + 0.10 * err + 0.18 * sim.vd))
        time.sleep(0.05)


def wait_landed(sim, timeout=45):
    return wait(lambda: not sim.armed, timeout)


# ---------------------------------------------------------------- scenarios --------

BOARD_ONLY = {"SERIAL8_PROTOCOL"}   # the simulator has serial ports 0 to 7, the MicoAir743 V2 has 0 to 8


def s_params(sim):
    bad, n = [], 0
    replaced = {line.split(",")[0] for line in open(SIMPARAM, encoding="utf-8") if "," in line and not line.startswith("#")}
    for line in open(PARAM, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name, value = line.split(",")
        if name in BOARD_ONLY:
            continue
        n += 1
        got = sim.get_param(name)
        # sim/sitl.param replaces some values for the simulated airframe and sensor: those are checked by name only
        if got is None or (name not in replaced and abs(got - float(value)) > 1e-3):
            bad.append(f"{name}={got}")
    check("Every ember-k.param name exists in ArduCopter and holds its value", not bad,
          f"{n} parameters" + (", wrong: " + " ".join(bad) if bad else "") +
          f"; not in the simulator: {', '.join(sorted(BOARD_ONLY))}; replaced for the simulator: {', '.join(sorted(replaced))}")


def s_arming_checks(sim, ph):
    ground(sim, ph)
    ph.thr = 0.5
    time.sleep(0.3)
    expect_reject(ph, "Arming refused with throttle up", lambda: ph.say("A,1"), "throttle not at bottom")
    ph.thr = 0.0
    sim.pocket[6] = 1000
    wait(lambda: ph.st.get("sw") == 0, 3)
    expect_reject(ph, "Arming refused with Pocket switch on POCKET", lambda: ph.say("A,1"), "Pocket switch is on POCKET")
    sim.pocket[6] = 2000
    sim.pocket[2] = 1600                  # Pocket throttle left up
    wait(lambda: ph.st.get("sw") == 1 and ph.st.get("thr", 0) > 1500, 3)
    expect_reject(ph, "Arming refused with the Pocket throttle up", lambda: ph.say("A,1"), "Pocket throttle not at bottom")
    sim.pocket[2] = 1000
    wait(lambda: ph.st.get("thr", 9999) < 1100, 3)
    sim.set_param("SIM_RC_FAIL", 1)       # Pocket switched off
    t = wait(lambda: ph.st.get("rc") == 0, 6)
    expect_reject(ph, "Arming refused with the Pocket switched off", lambda: ph.say("A,1"), "Pocket radio not seen")
    log(f"   bridge saw the Pocket go away after {fmt(t)}")
    sim.set_param("SIM_RC_FAIL", 0)
    wait(lambda: ph.st.get("rc") == 1, 6)
    sim.set_param("SIM_BATT_VOLTAGE", 14.6)   # below BATT_ARM_VOLT 15.0
    wait(lambda: sim.volt is not None and sim.volt < 14.8, 5)
    time.sleep(1.0)
    t0 = time.monotonic()
    ok = expect_reject(ph, "Arming refused by ArduPilot on a low battery", lambda: ph.say("A,1"), "flight controller refused to arm")
    check("ArduPilot's reason reaches the page", ok and "batt" in ph.st.get("txt", "").lower(), f"page shows: {ph.st.get('txt', '')!r}")
    check("Still disarmed after four refused attempts", not sim.armed and not sim.text_since(t0, "Arming motors"))
    sim.set_param("SIM_BATT_VOLTAGE", 16.4)
    wait(lambda: sim.volt is not None and sim.volt > 16.0, 5)
    time.sleep(1.0)


def s_stabilize(sim, ph):
    t = arm(sim, ph, STAB)
    check("Phone arms in Stabilize with all ArduPilot arming checks on", t is not None, f"armed after {fmt(t)}, no GPS, no compass")
    fly_stabilize(sim, ph, 14)
    h = sim.height()
    check("Phone throttle holds a hover by hand in Stabilize", 1.5 < h < 3.5,
          f"height {h:.1f} m after 14 s, aim 2.5 m, thumb at {ph.thr * 100:.0f}%")
    ph.pitch = 0.6
    fly_stabilize(sim, ph, 1.5)
    p = sim.pitch
    ph.centre()
    fly_stabilize(sim, ph, 1.0)
    ph.roll = 0.6
    fly_stabilize(sim, ph, 1.5)
    r = sim.roll
    ph.centre()
    fly_stabilize(sim, ph, 1.0)
    y0 = sim.yaw
    ph.yaw = 0.6
    fly_stabilize(sim, ph, 1.5)
    dy = (sim.yaw - y0 + 540) % 360 - 180
    ph.centre()
    check("Right stick forward tilts the nose down", -16 < p < -8, f"pitch {p:.1f} deg at 60% stick")
    check("Right stick right tilts the right side down", 8 < r < 16, f"roll {r:.1f} deg at 60% stick")
    check("Left stick right turns clockwise", dy > 15, f"heading change {dy:.0f} deg in 1.5 s")
    fly_stabilize(sim, ph, 1.0)


def s_althold(sim, ph):
    ph.say("M,2")
    t = wait(lambda: sim.mode == ALTHOLD, 3)
    ph.thr = 0.5
    time.sleep(2.0)
    h0 = sim.height()
    time.sleep(5.0)
    check("Phone switches to AltHold and the height holds", t is not None and abs(sim.height() - h0) < 0.5,
          f"mode change after {fmt(t)}, drift {sim.height() - h0:+.2f} m in 5 s with throttle at middle")


def rogue_roll(sim, pwm, seconds):
    """Stick overrides sent straight to ArduPilot on another port, as a faulty XIAO would."""
    r = mavutil.mavlink_connection("tcp:127.0.0.1:5763", source_system=255, source_component=1)
    end = time.monotonic() + seconds
    peak = 0.0
    while time.monotonic() < end:
        r.mav.rc_channels_override_send(1, 1, pwm, 65535, 65535, 65535, 65535, 65535, 65535, 65535)
        peak = sim.roll if abs(sim.roll) > abs(peak) else peak
        time.sleep(1 / 30)
    r.close()
    return peak


def s_pocket_takeover(sim, ph):
    sim.pocket[2] = 1500                   # Pocket pilot holds the throttle at middle
    t0 = time.monotonic()
    sim.pocket[6] = 1000                   # and flips SD to POCKET
    t_fc = wait(lambda: sim.rc and sim.rc[2] == 1500, 3)
    t_ui = wait(lambda: ph.st.get("ctl") == "pocket", 3)
    check("Pocket switch takes the sticks in flight", t_fc is not None and t_fc < 0.6,
          f"ArduPilot follows the Pocket {fmt(t_fc)} after the switch, page says POCKET after {fmt(None if t_ui is None else time.monotonic() - t0)}")
    ph.roll = -1.0                         # phone pilot pushes full left, Pocket pilot rolls right
    sim.pocket[0] = 1700
    time.sleep(1.5)
    r = sim.roll
    sim.pocket[0] = 1500
    ph.centre()
    check("Pocket flies and the phone sticks do nothing", r > 8, f"roll {r:+.1f} deg: Pocket right, phone full left")
    time.sleep(1.5)
    peak = rogue_roll(sim, 1100, 1.5)
    check("ArduPilot itself ignores phone overrides while the switch is on POCKET", abs(peak) < 4,
          f"full-left overrides sent around the bridge for 1.5 s, peak roll {peak:+.1f} deg")
    expect_reject(ph, "Phone mode change refused while the Pocket flies", lambda: ph.say("M,0"), "Pocket has control")
    check("Mode unchanged by the phone during takeover", sim.mode == ALTHOLD and sim.armed, f"mode {sim.mode}")

    # Hand back to the phone
    ph.thr = 0.9                           # phone throttle far from the Pocket's
    sim.pocket[6] = 2000
    time.sleep(2.0)
    check("No takeover while the phone throttle differs from the Pocket's",
          ph.st.get("ctl") == "pocket" and sim.rc[2] == 1500, f"phone 90%, Pocket 50%, ArduPilot throttle {sim.rc[2]}")
    peak = rogue_roll(sim, 1100, 1.5)
    check("Control test: the same overrides do steer when the switch is on PHONE", peak < -8, f"peak roll {peak:+.1f} deg")
    time.sleep(1.0)
    ph.thr = 0.5
    t = wait(lambda: ph.st.get("ctl") == "phone", 3)
    time.sleep(0.5)
    check("Phone takes over once its throttle matches", t is not None and abs(sim.rc[2] - 1500) <= 60,
          f"after {fmt(t)}, throttle step {sim.rc[2] - 1500:+d} PWM")


def s_phone_loss(sim, ph):
    h0 = sim.height()
    t0 = time.monotonic()
    ph.on = False                          # phone locks or Wi-Fi drops
    t = wait(lambda: sim.mode == LAND, 3)
    check("Phone signal lost: Land", t is not None and 0.4 < t < 1.0, f"Land mode {fmt(t)} after the last stick message")
    time.sleep(3.0)
    rate = (h0 - sim.height()) / (time.monotonic() - t0)
    check("Landing descent is gentle", 0.2 < rate < 0.8, f"{rate:.2f} m/s, page counter fs={ph.st.get('fs')}")
    ph.on = True
    t = wait(lambda: ph.st.get("ctl") == "phone", 2)
    ph.roll = 0.6
    time.sleep(1.2)
    r = sim.roll
    ph.centre()
    check("Phone steers again when the signal returns, still landing", t is not None and sim.mode == LAND and r > 6,
          f"control back after {fmt(t)}, roll {r:+.1f} deg, mode {sim.mode}")
    ph.thr = 0.0                           # thumb slid to the bottom during the landing
    time.sleep(0.3)
    expect_reject(ph, "Leaving Land refused with the throttle at the bottom", lambda: ph.say("M,2"), "set the throttle to the middle first")
    check("Still landing after the refused mode tap", sim.mode == LAND and sim.armed, f"mode {sim.mode}")
    ph.thr = 0.5
    time.sleep(0.3)
    ph.say("M,2")
    t = wait(lambda: sim.mode == ALTHOLD, 3)
    time.sleep(2.0)
    check("Pilot resumes AltHold with one tap", t is not None and sim.armed, f"after {fmt(t)}, height {sim.height():.1f} m")


def s_kill(sim, ph):
    ph.say("A,0")
    time.sleep(1.5)
    check("Plain disarm is refused in the air", sim.armed and "KILL" in ph.st.get("rej", ""), f"page shows: {ph.st.get('rej', '')!r}")
    ph.say("K,1")
    t = wait(lambda: not sim.armed, 3)
    check("KILL stops the motors in the air", t is not None and t < 1.0, f"disarmed after {fmt(t)}")
    t = wait(lambda: sim.height() < 0.3, 6)
    log(f"   on the ground {fmt(t)} after the motors stopped")


def s_pocket_motor_stop(sim, ph):
    takeoff(sim, ph, 2.0)
    h = sim.height()
    sim.pocket[7] = 2000                   # SC fully up
    t = wait(lambda: sim.height() < 0.3, 5)
    check("Pocket motor-stop switch drops the drone at once", t is not None, f"on the ground {fmt(t)} after the switch from {h:.1f} m")
    ph.thr = 0.0
    ph.say("A,0")
    wait(lambda: not sim.armed, 15)
    wait(lambda: ph.st.get("arm") == 0 and ph.st.get("rc") == 1, 8)
    ok = expect_reject(ph, "Arming refused while the motor-stop switch is up", lambda: ph.say("A,1"), "flight controller refused to arm")
    check("Motor-stop reason reaches the page", ok and "emergency" in ph.st.get("txt", "").lower(), f"page shows: {ph.st.get('txt', '')!r}")
    sim.pocket[7] = 1000
    time.sleep(1.0)


def s_both_lost(sim, ph):
    takeoff(sim, ph, 3.0)
    sim.set_param("SIM_RC_FAIL", 1)        # Pocket battery dies
    time.sleep(3.0)
    check("Pocket lost alone: the phone keeps flying", sim.armed and sim.mode == ALTHOLD and ph.st.get("ctl") == "phone",
          f"mode {sim.mode}, height {sim.height():.1f} m")
    t0 = time.monotonic()
    ph.on = False                          # then the phone signal goes too
    t = wait(lambda: sim.mode == LAND, 4)
    tfs = wait(lambda: sim.text_since(t0, "Radio Failsafe"), 4)
    td = wait_landed(sim)
    check("Phone and Pocket both lost: lands and disarms alone", t is not None and td is not None,
          f"Land after {fmt(t)}, ArduPilot radio failsafe after {fmt(None if tfs is None else t + tfs)}, disarmed {fmt(None if td is None else time.monotonic() - t0)} after the loss")
    sim.set_param("SIM_RC_FAIL", 0)
    ph.on = True


def s_land_handover(sim, ph):
    takeoff(sim, ph, 5.0)
    sim.pocket[2] = 1500
    sim.pocket[6] = 1000                   # Pocket takes over
    wait(lambda: ph.st.get("ctl") == "pocket", 3)
    ph.thr = 0.0                           # phone throttle at the bottom
    sim.pocket[6] = 2000                   # switch back on PHONE
    sim.pocket[5] = 2000                   # Pocket SB: Land
    wait(lambda: sim.mode == LAND, 3)
    time.sleep(2.0)
    check("A landing flown by the Pocket is not taken by the phone", ph.st.get("ctl") == "pocket" and sim.mode == LAND,
          f"phone throttle 0%, Pocket 50%, page says {ph.st.get('ctl')}")
    ph.thr = 0.5                           # matched: now the phone may steer the landing
    t = wait(lambda: ph.st.get("ctl") == "phone", 3)
    ph.thr = 0.0                           # Land ignores the throttle stick
    time.sleep(0.5)
    sim.pocket[5] = 1500                   # Pocket SB: AltHold, with the phone throttle at the bottom
    t2 = wait(lambda: ph.st.get("ctl") == "pocket", 3)
    time.sleep(2.0)
    h1 = sim.height()
    time.sleep(2.0)
    h2 = sim.height()
    check("Pocket's mode switch out of Land takes the sticks back",
          t is not None and t2 is not None and sim.mode == ALTHOLD and sim.rc[2] == 1500 and abs(h2 - h1) < 0.5,
          f"phone steered the landing after {fmt(t)}, Pocket had the sticks {fmt(t2)} after its switch, "
          f"height change {h2 - h1:+.2f} m in 2 s")
    sim.pocket[5] = 2000                   # the Pocket lands it; a KILL from this height upsets the simulator's EKF
    wait_landed(sim)


def s_xiao_dies(sim, ph):
    takeoff(sim, ph, 4.0)
    sim.pocket[2] = 1500
    t0 = time.monotonic()
    ph.kill()                              # XIAO brown-out or crash
    t = wait(lambda: sim.rc and sim.rc[2] == 1500, 3)
    check("XIAO dies in flight, Pocket on: the Pocket has the sticks", t is not None and 0.3 < t < 1.0 and sim.armed and sim.mode == ALTHOLD,
          f"Pocket throttle applies after {fmt(t)} (RC_OVERRIDE_TIME 0.5), mode {sim.mode}")
    t = wait(lambda: sim.mode == LAND, 10)
    tl = None if t is None else time.monotonic() - t0
    check("XIAO dead for 5 s: ArduPilot lands by its GCS failsafe", tl is not None and 4.5 < tl < 7.5,
          f"Land {fmt(tl)} after the XIAO died (FS_GCS_TIMEOUT 5)")
    sim.pocket[5] = 1500                   # Pocket SB to AltHold: the Pocket pilot takes the flight back
    t = wait(lambda: sim.mode == ALTHOLD, 3)
    sim.pocket[0] = 1700
    time.sleep(1.5)
    r = sim.roll
    sim.pocket[0] = 1500
    check("Pocket leaves that landing with its mode switch and flies on", t is not None and r > 8 and sim.armed,
          f"AltHold {fmt(t)} after the switch, roll {r:+.1f} deg from the Pocket")
    sim.pocket[5] = 2000                   # Pocket SB to Land
    t = wait(lambda: sim.mode == LAND, 3)
    td = wait_landed(sim)
    check("Pocket lands it with its own mode switch", t is not None and td is not None, f"Land after {fmt(t)}, disarmed after {fmt(td)}")
    sim.pocket[5] = 1000
    return Phone()                         # XIAO reboots


def s_xiao_dies_no_pocket(sim, ph):
    takeoff(sim, ph, 3.0)
    sim.set_param("SIM_RC_FAIL", 1)
    time.sleep(1.0)
    t0 = time.monotonic()
    ph.kill()
    t = wait(lambda: sim.mode == LAND, 5)
    td = wait_landed(sim)
    check("XIAO dies in flight, Pocket off: ArduPilot lands alone", t is not None and 0.7 < t < 2.2 and td is not None,
          f"Land {fmt(t)} after the XIAO died (radio failsafe 1 s after the last stick frame, RC_FS_TIMEOUT 1), "
          f"disarmed after {fmt(None if td is None else time.monotonic() - t0)}")
    sim.set_param("SIM_RC_FAIL", 0)
    return Phone()


def s_pocket_arm_switch(sim, ph):
    ground(sim, ph)
    sim.pocket[6] = 1000                   # POCKET only
    time.sleep(0.5)
    t0 = time.monotonic()
    sim.pocket[4] = 2000                   # SA up, mode still Land from the last automatic landing
    time.sleep(2.0)
    check("Arming refused while the mode is still Land", not sim.armed and sim.mode == LAND and sim.text_since(t0, "not armable"),
          f"ArduPilot says: {sim.text_since(t0, 'Arm:')[-1:]}")
    sim.pocket[4] = 1000
    sim.pocket[5] = 1500                   # SB to AltHold and back to Stabilize
    time.sleep(0.5)
    sim.pocket[5] = 1000
    wait(lambda: sim.mode == STAB, 3)
    sim.pocket[4] = 2000                   # SA up: Pocket arms
    t = wait(lambda: sim.armed, 5)
    time.sleep(2.0)
    check("Pocket arms and flies alone with the switch on POCKET", t is not None and ph.st.get("ctl") == "pocket",
          f"armed after {fmt(t)}, page says {ph.st.get('ctl')}")
    expect_reject(ph, "Phone ARM refused while the Pocket has it armed", lambda: ph.say("A,1"), "already armed by the Pocket")
    sim.pocket[4] = 1000                   # SA down: disarm
    t = wait(lambda: not sim.armed, 3)
    check("Pocket arm switch disarms", t is not None, f"after {fmt(t)}")
    sim.pocket[6] = 2000
    # A phone-armed drone on the ground: the Pocket's SA goes up, then down, to disarm it.
    t = arm(sim, ph, STAB)
    sim.pocket[4] = 2000
    time.sleep(0.6)
    sim.pocket[4] = 1000
    t2 = wait(lambda: not sim.armed, 3)
    check("Pocket disarms a phone-armed drone with SA up then down", t is not None and t2 is not None, f"disarmed {fmt(t2)} after SA went down")
    t = arm(sim, ph, STAB)
    ph.say("A,0")
    t2 = wait(lambda: not sim.armed, 3)
    check("Phone disarms on the ground", t is not None and t2 is not None, f"after {fmt(t2)}")


def s_low_battery(sim, ph):
    takeoff(sim, ph, 3.0)
    t0 = time.monotonic()
    sim.set_param("SIM_BATT_VOLTAGE", 13.9)    # below BATT_LOW_VOLT 14.0
    t = wait(lambda: sim.mode == LAND, 25)
    time.sleep(0.6)
    check("Low battery in flight: Land", t is not None and 9 < t < 16, f"Land after {fmt(t)} below 14.0 V (BATT_LOW_TIMER 10 s)")
    check("Battery warning reaches the page", "batt" in ph.st.get("txt", "").lower(), f"page shows: {ph.st.get('txt', '')!r}, {ph.st.get('v')} V")
    ph.roll = 0.6
    time.sleep(1.2)
    r = sim.roll
    ph.centre()
    check("Phone still steers during the battery landing", r > 6, f"roll {r:+.1f} deg")
    td = wait_landed(sim)
    check("Battery landing ends disarmed", td is not None, f"disarmed {fmt(None if td is None else time.monotonic() - t0)} after the voltage fell")
    ph.thr = 0.0
    wait(lambda: ph.st.get("rc") == 1, 6)
    ok = expect_reject(ph, "Re-arming refused after a battery failsafe", lambda: ph.say("A,1"), "flight controller refused to arm")
    check("Battery failsafe reason reaches the page", ok and "batt" in ph.st.get("txt", "").lower(), f"page shows: {ph.st.get('txt', '')!r}")


def write_report(version, started):
    sha = hashlib.sha256(open(os.path.join(SITL, "arducopter"), "rb").read()).hexdigest()
    passed = sum(ok for _, ok, _ in RESULTS)
    lines = [
        "# EMBER Revision K in the ArduCopter simulator",
        "",
        f"**Result.** {passed} of {len(RESULTS)} checks passed on {started:%d %b %Y}. Written by `sim/fly.py`; run `make sim` to repeat it.",
        "",
        "Simulation only. No MicoAir743, ESC, motor, RP1, Pocket, XIAO or iPhone took part.",
        "",
        "## What ran",
        "",
        f"- Flight controller: official {version} Linux SITL build, SHA-256 `{sha}`, generic quad model, real-time speed.",
        "- Parameters: upstream `copter.parm`, then [`ember-k.param`](../ember-k.param), then [`sitl.param`](sitl.param).",
        "- Phone link: [`bridge.h`](../bridge.h), the file the XIAO sketch compiles, built for the PC as `sitl_bridge` and joined to SERIAL1 over TCP.",
        "- Phone: a script writing the page's stick text 30 times a second.",
        "- Pocket: PWM values on SITL's RC input port. `SIM_RC_FAIL 1` stands for the Pocket switched off.",
        "- Height and tilt come from the simulator's own `SIM_STATE`, read on a separate link.",
        "",
        "## Checks",
        "",
        "| # | Check | Result | Measured |",
        "|---:|---|---|---|",
    ]
    for i, (name, ok, detail) in enumerate(RESULTS, 1):
        lines.append(f"| {i} | {name} | {'pass' if ok else '**FAIL**'} | {detail.replace('|', '/')} |")
    lines += [
        "",
        "## What this does not show",
        "",
        "- The generic SITL quad is not Revision K. Its weight, motors, thrust and tuning differ, so climb rates and touchdown speeds are not K's.",
        "- CRSF, the RP1, DShot, the AM32 ESC and its current sensor are not simulated. `SERIAL6_PROTOCOL`, `MOT_PWM_TYPE` and `BATT_AMP_PERVLT` were only checked to load.",
        "- The Pocket switched off is modelled as no RC frames. What the real RP1 sends on signal loss was not tested: check it with the props off.",
        "- The XIAO, its UART, Wi-Fi range, video load and the iPhone's Safari timing are absent. Times above have about 0.1 s resolution.",
        "- KILL and the motor-stop switch drop the drone. The simulator does not model the damage.",
        "",
    ]
    with open(os.path.join(HERE, "report.md"), "w", newline="\n", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main():
    started = datetime.datetime.now()
    version = "ArduCopter"
    try:
        m = re.search(r"APMVERSION: (.*)", open(os.path.join(SITL, "git-version.txt")).read())
        version = m.group(1).strip() if m else version
    except OSError:
        pass
    sim = Sim()
    ph = Phone()
    try:
        s_params(sim)
        steps = [s_arming_checks, s_stabilize, s_althold, s_pocket_takeover, s_phone_loss, s_kill, s_pocket_motor_stop,
                 s_both_lost, s_land_handover, s_xiao_dies, s_xiao_dies_no_pocket, s_pocket_arm_switch, s_low_battery]
        for step in steps:
            log("==", step.__name__)
            try:
                new = step(sim, ph)
                ph = new or ph
            except Exception as e:  # keep going so one broken scenario does not hide the rest
                check(f"{step.__name__} ran to the end", False, f"{type(e).__name__}: {e}")
                if not ph.alive:
                    ph = Phone()
                sim.set_param("SIM_RC_FAIL", 0)
    finally:
        ph.kill()
        sim.close()
    write_report(version, started)
    passed = sum(ok for _, ok, _ in RESULTS)
    print(f"\n{passed} of {len(RESULTS)} checks passed, report in sim/report.md")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
