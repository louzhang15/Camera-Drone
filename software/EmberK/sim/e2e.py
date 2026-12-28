#!/usr/bin/env python3
"""Flies the simulator from the real pilot page.

    make e2e        (from software/EmberK inside WSL Ubuntu or Linux, after sim/setup.sh)

Chain under test: page.html in headless Chromium at iPhone size -> WebSocket text ->
sim/sitl_bridge (the same bridge.h the XIAO runs) -> MAVLink -> official ArduCopter SITL.
Every command comes from a touch on the page. Stick positions are set on the page's own stick
objects 30 times a second. This script answers the WebSocket the way EmberK.ino does: a status
for every 6th stick message and for every command, a pong for a ping.

Not covered: the ESP32 and EmberK.ino themselves, Wi-Fi, the camera, iPhone Safari.
"""
import asyncio
import datetime
import json
import os
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fly  # noqa: E402
from fly import ALTHOLD, K, LAND, RESULTS, SITL, STAB, Sim, check, fmt, log, wait  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

URL = "http://192.168.4.1/"
IPHONE = dict(viewport={"width": 844, "height": 390}, device_scale_factor=3, is_mobile=True, has_touch=True)
BUTTON = {"A,1": ("#arm", 800), "A,0": ("#disarm", 0), "K,1": ("#kill", 800),
          "M,0": ("#m0", 0), "M,2": ("#m2", 0), "M,9": ("#m9", 0)}
STICKS_JS = """([t, y, r, p]) => { const L = ember.left, R = ember.right;
  L.y = t; L.x = y; R.x = r; R.y = p; L.draw(); R.draw(); }"""
HIDE_JS = """h => { Object.defineProperty(document, "hidden", {configurable: true, get: () => h});
  Object.defineProperty(document, "visibilityState", {configurable: true, get: () => h ? "hidden" : "visible"});
  document.dispatchEvent(new Event("visibilitychange")); }"""


class PagePhone:
    """Same interface as fly.Phone. say() is a touch on a page button; st is the bridge's status."""

    def __init__(self):
        self.proc = subprocess.Popen([os.path.join(SITL, "build", "sitl_bridge"), "127.0.0.1", "5762"],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self.on = True           # False = page hidden (iPhone locked, Safari in the background)
        self.thr = self.yaw = self.roll = self.pitch = 0.0
        self.st, self.errors, self.sent, self.sockets = {}, [], [], 0
        self.ws = None
        self.alive = True
        self.loop = asyncio.new_event_loop()
        self.ready = threading.Event()
        threading.Thread(target=self._read, daemon=True).start()
        self.thread = threading.Thread(target=lambda: self.loop.run_until_complete(self._main()), daemon=True)
        self.thread.start()
        if not self.ready.wait(60):
            raise RuntimeError("the page did not load")

    def _read(self):
        for line in self.proc.stdout:
            try:
                j = json.loads(line)
            except ValueError:
                continue
            if "fc" in j:
                self.st = j

    def _line(self, text):
        try:
            self.proc.stdin.write(text + "\n")
            self.proc.stdin.flush()
        except (BrokenPipeError, ValueError, OSError):
            pass

    async def _http(self, route):
        if route.request.url in (URL, URL + "index.html"):
            await route.fulfill(content_type="text/html", path=os.path.join(K, "page.html"))
        else:
            await route.abort()  # no video and no model files here: tracking stays off

    def _ws(self, ws):
        """One WebSocket from the page, answered like ws_handler in EmberK.ino."""
        self.sockets += 1
        self.ws = ws
        count = [0]

        def on_message(m):
            if not isinstance(m, str):
                return
            self.sent.append((time.monotonic(), m))
            if m.startswith("P,"):
                return ws.send('{"pong":%s}' % m[2:])
            if m.startswith("R,"):
                return ws.send('{"res":"QVGA","ok":true}')
            self._line(m)
            count[0] += 1
            if not m.startswith("S,") or count[0] % 6 == 0:
                ws.send(json.dumps(dict(self.st, sd=0, cam=True, res="QVGA", up=int(time.monotonic()))))

        ws.on_message(on_message)
        ws.on_close(lambda *a: self._line("#close"))  # the sketch calls bridge.forget(fd)

    async def _main(self):
        async with async_playwright() as pw:
            browser = await pw.chromium.launch()
            ctx = await browser.new_context(**IPHONE)
            self.page = await ctx.new_page()
            self.page.on("pageerror", lambda e: self.errors.append(str(e)))
            await self.page.route("**/*", self._http)
            await self.page.route_web_socket("ws://192.168.4.1:82/ws", self._ws)
            await self.page.goto(URL)
            await self.page.wait_for_function("window.ember && ember.left && ember.right")
            self.cdp = await ctx.new_cdp_session(self.page)
            self.ready.set()
            hidden = False
            while self.alive:
                if hidden != (not self.on):
                    hidden = not self.on
                    await self.page.evaluate(HIDE_JS, hidden)
                if not hidden:
                    await self.page.evaluate(STICKS_JS, [self.thr, self.yaw, self.roll, self.pitch])
                await asyncio.sleep(1 / 30)
            await browser.close()

    def do(self, coro):
        return asyncio.run_coroutine_threadsafe(coro, self.loop).result(15)

    async def _press(self, sel, hold_ms):
        box = await self.page.locator(sel).bounding_box()
        point = {"x": box["x"] + box["width"] / 2, "y": box["y"] + box["height"] / 2, "id": 7}
        await self.cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point]})
        await asyncio.sleep(hold_ms / 1000 if hold_ms else 0.06)
        await self.cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})

    def say(self, text):
        self.do(self._press(*BUTTON[text]))

    def text(self, el):
        return self.do(self.page.evaluate("id => document.getElementById(id).textContent", el))

    def shown(self, el):
        return self.do(self.page.evaluate("id => getComputedStyle(document.getElementById(id)).display !== 'none'", el))

    def commands_since(self, t):
        return [m for when, m in self.sent if when >= t and m[:2] not in ("S,", "P,")]

    def centre(self):
        self.yaw = self.roll = self.pitch = 0.0

    def drop_socket(self):       # Wi-Fi gone long enough for the socket to close
        self._line("#close")
        self.do(self.ws.close())

    def kill(self):
        self.alive = False
        self.thread.join(10)
        self.proc.kill()
        self.proc.wait()


# ---------------------------------------------------------------- scenarios --------

def climb(sim, ph, height):
    ph.thr = 0.8
    wait(lambda: sim.height() >= height - 0.5, 15)
    ph.thr = 0.5
    time.sleep(2.0)


def e_telemetry(sim, ph):
    fly.ground(sim, ph)
    t = wait(lambda: "16.4" in ph.text("tV"), 5)
    check("Page shows the flight controller's battery and mode", t is not None and ph.text("tMode").strip() not in ("", "?"),
          f"battery {ph.text('tV')!r} {ph.text('tBat')!r}, mode {ph.text('tMode')!r}, link {ph.text('tLink')!r}")


def e_arm_and_fly(sim, ph):
    t0 = time.monotonic()
    t = fly.arm(sim, ph, ALTHOLD)
    cmds = ph.commands_since(t0)
    lag = wait(lambda: ph.text("armLbl") == "ARMED", 3)
    check("ALT HOLD tap and a 0.8 s hold on ARM arm the drone", t is not None and cmds == ["M,2", "A,1"] and lag is not None,
          f"page sent {cmds}, armed {fmt(t)} after the hold, button showed ARMED {fmt(lag)} later")
    ph.thr = 0.8
    wait(lambda: sim.height() >= 2.5, 15)
    ph.thr = 0.5
    time.sleep(2.5)
    h = sim.height()
    check("Throttle stick up climbs, middle holds height", 2.0 < h < 6.0 and abs(sim.vd) < 0.3, f"height {h:.1f} m, climb {-sim.vd:+.2f} m/s")
    ph.roll = 0.6
    time.sleep(1.2)
    r = sim.roll
    ph.roll = 0.0
    time.sleep(1.0)
    ph.pitch = 0.6
    time.sleep(1.2)
    p = sim.pitch
    ph.pitch = 0.0
    time.sleep(1.0)
    y0 = sim.yaw
    ph.yaw = 0.6
    time.sleep(1.5)
    dy = (sim.yaw - y0 + 540) % 360 - 180
    ph.yaw = 0.0
    time.sleep(1.0)
    check("Right stick right rolls right, up pitches the nose down, left stick right yaws right", r > 6 and p < -6 and dy > 10,
          f"roll {r:+.1f} deg, pitch {p:+.1f} deg, heading {dy:+.0f} deg in 1.5 s")


def e_land_rule(sim, ph):
    ph.say("M,9")
    t = wait(lambda: sim.mode == LAND, 3)
    ph.thr = 0.0
    time.sleep(0.5)
    ph.say("M,2")
    t2 = wait(lambda: "middle" in ph.text("toast"), 3)
    check("LAND tap lands; ALT HOLD with the throttle at the bottom is refused and the page says why",
          t is not None and t2 is not None and sim.mode == LAND, f"Land after {fmt(t)}, page shows {ph.text('toast')!r}")
    ph.thr = 0.5
    time.sleep(0.5)
    ph.say("M,2")
    t = wait(lambda: sim.mode == ALTHOLD, 3)
    time.sleep(1.5)
    check("ALT HOLD with the throttle at the middle flies on", t is not None and ph.st.get("ctl") == "phone" and sim.armed,
          f"AltHold after {fmt(t)}, height {sim.height():.1f} m")


def e_pocket(sim, ph):
    sim.pocket[2] = 1500
    sim.pocket[6] = 1000                   # SD to POCKET
    t = wait(lambda: ph.shown("pocket") and "locked out" in ph.text("match"), 3)
    ph.thr = 0.2
    sim.pocket[6] = 2000                   # SD back to PHONE, throttles apart
    t2 = wait(lambda: "Raise yours" in ph.text("match"), 3)
    time.sleep(1.0)
    held = ph.st.get("ctl") == "pocket"
    hint = ph.text("match")
    ph.thr = 0.5
    t3 = wait(lambda: ph.st.get("ctl") == "phone" and not ph.shown("pocket"), 3)
    check("Flight timer counts while armed", ph.text("tTime") not in ("", "0:00"), f"timer shows {ph.text('tTime')!r}")
    check("Pocket switch locks the phone out; the page shows it and the throttle hint; a matched throttle takes over",
          t is not None and t2 is not None and held and t3 is not None,
          f"badge after {fmt(t)}, hint {hint!r}, phone back {fmt(t3)} after matching")


def e_page_hidden(sim, ph):
    climb(sim, ph, 6.0)
    n = ph.sockets
    ph.on = False                          # iPhone locked or Safari in the background
    t = wait(lambda: sim.mode == LAND, 3)
    time.sleep(1.5)
    ph.on = True
    t2 = wait(lambda: ph.st.get("ctl") == "phone", 3)
    first = ph.text("warn")                # before the first status arrives
    wait(lambda: "SIGNAL LOST" in ph.text("warn"), 2)
    banner = ph.text("warn")
    ph.roll = 0.6
    time.sleep(1.2)
    r = sim.roll
    ph.roll = 0.0
    check("Page hidden: Land. Page back on the same socket: banner, and it steers the landing again",
          t is not None and 0.3 < t < 1.2 and t2 is not None and "SIGNAL LOST" in banner and r > 5 and ph.sockets == n,
          f"Land {fmt(t)} after hiding, control back {fmt(t2)} after showing, banner first {first!r} then {banner!r}, roll {r:+.1f} deg")
    ph.thr = 0.5
    time.sleep(0.5)
    ph.say("M,2")
    wait(lambda: sim.mode == ALTHOLD, 3)
    time.sleep(1.0)


def e_socket_drop(sim, ph):
    climb(sim, ph, 6.0)
    n = ph.sockets
    sim.pocket[2] = 1800                   # Pocket throttle 300 PWM above the phone's
    time.sleep(0.5)
    t0 = time.monotonic()
    ph.drop_socket()
    t = None if wait(lambda: sim.mode == LAND, 3) is None else time.monotonic() - t0
    t2 = wait(lambda: ph.sockets > n, 10)
    time.sleep(2.0)
    cmds = ph.commands_since(t0)
    held = ph.st.get("ctl") == "pocket" and sim.mode == LAND and sim.armed
    hint = ph.text("match")
    sim.pocket[2] = 1500                   # the Pocket's throttle comes to the phone's, which nobody touches
    time.sleep(1.5)
    kept = ph.st.get("ctl") == "pocket" and "Move yours" in ph.text("match")
    ph.thr = 0.52
    t3 = wait(lambda: ph.st.get("ctl") == "phone", 3)
    check("Socket closed in flight: Land. The page reconnects as a new phone, sends no command, and needs a matched throttle that moves",
          t is not None and t2 is not None and cmds == [] and held and "Raise yours" in hint and kept and t3 is not None,
          f"Land within {fmt(t)} of the close, reconnect after {fmt(t2)}, commands sent by itself {cmds}, hint {hint!r}, "
          f"matched but untouched for 1.5 s: {'Pocket keeps it' if kept else 'phone took it'}, control {fmt(t3)} after a small move")


def e_kill(sim, ph):
    ph.say("M,9")
    td = fly.wait_landed(sim)
    t = fly.arm(sim, ph, STAB)
    t0 = time.monotonic()
    ph.say("K,1")
    wait(lambda: not sim.armed, 3)
    dt = time.monotonic() - t0
    check("Lands and disarms from the LAND button; a 0.6 s hold on KILL stops the motors", td is not None and t is not None and 0.5 < dt < 1.3,
          f"landed after {fmt(td)}, motors stopped {dt:.2f} s after the finger went down")
    check("No script error on the page during the whole flight", not ph.errors, f"errors {ph.errors[:2]}, flight timer {ph.text('tTime')!r}")


def write_report(started):
    passed = sum(ok for _, ok, _ in RESULTS)
    lines = ["# EmberK end to end: the real page flying the simulator", "",
             f"**Result.** {passed} of {len(RESULTS)} checks passed on {started:%d %b %Y}. Written by `sim/e2e.py`; run `make e2e` to repeat it.", "",
             "Chain: `page.html` in headless Chromium at iPhone size, WebSocket text, `bridge.h`, MAVLink, ArduCopter SITL. "
             "Every command came from a touch on the page.", "",
             "Simulation only. The ESP32, `EmberK.ino`, Wi-Fi, the camera and iPhone Safari took no part.", "",
             "| Check | Result | Measured |", "|---|---|---|"]
    lines += [f"| {name} | {'pass' if ok else 'FAIL'} | {detail.replace('|', '/')} |" for name, ok, detail in RESULTS]
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "e2e-report.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def main():
    started = datetime.datetime.now()
    sim = Sim()
    ph = None
    try:
        ph = PagePhone()
        for step in (e_telemetry, e_arm_and_fly, e_land_rule, e_pocket, e_page_hidden, e_socket_drop, e_kill):
            log("==", step.__name__)
            try:
                step(sim, ph)
            except Exception as e:  # later steps need the flight the failed one left: stop here
                check(f"{step.__name__} ran to the end", False, f"{type(e).__name__}: {e}")
                break
    finally:
        if ph:
            ph.kill()
        sim.close()
    write_report(started)
    passed = sum(ok for _, ok, _ in RESULTS)
    print(f"\n{passed} of {len(RESULTS)} checks passed, report in sim/e2e-report.md")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
