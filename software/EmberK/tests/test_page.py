#!/usr/bin/env python3
"""Headless browser tests for EmberK/page.html (Playwright with Chromium, or Edge if Chromium is missing).

    pip install playwright websockets pillow
    python -m playwright install chromium          # or set CHROME=/path/to/chrome
    python software/EmberK/tests/test_page.py      # needs ports 81 and 82 free (81/82 need root on Linux)
    MODELS=starter-mini/software/sdcard python software/EmberK/tests/test_page.py   # also load the real COCO-SSD files
    SHOTS=<folder> python software/EmberK/tests/test_page.py                        # save screenshots there

Part 1 (demo, file://): portrait warning, two-finger sticks, hold-to-arm rules, KILL hold,
fake-detector tracking with tap-to-lock, and no flight command from tracking.
Part 2 (mock XIAO over HTTP + WebSocket + MJPEG): layout at iPhone size, stick message format
and rate, battery, attitude and mode readouts, ARM, mode and KILL buttons, the Pocket badge and
throttle-match hint, toasts and warnings, the flight timer and alarm, a hidden or upright page, a
reconnect, a finger that slides off a button, and commands tapped without a link.

Browser only. No XIAO, no flight controller and no iPhone takes part.
"""
import asyncio
import io
import json
import os
import pathlib
import re
import sys
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.abspath(os.path.join(HERE, "..", "page.html"))
MODELS = os.environ.get("MODELS")  # folder that contains models/
CHROME = os.environ.get("CHROME")
SHOTS = os.environ.get("SHOTS")
IPHONE = dict(viewport={"width": 844, "height": 390}, device_scale_factor=3, is_mobile=True, has_touch=True)
STICK_RE = re.compile(r"^S,\d+,[01]\.\d{3},-?[01]\.\d{3},-?[01]\.\d{3},-?[01]\.\d{3}$")
# The status the XIAO sends (bridge.h status_json plus sd, cam, res, up from the sketch).
STATUS = {"fc": 1, "arm": 0, "mode": 0, "ctl": "idle", "sw": 1, "rc": 1, "pre": 1, "v": 16.40, "a": 0.0, "pct": 100,
          "roll": 0.0, "pitch": 0.0, "yaw": 0, "thr": 1000, "rej": "", "rejn": 0, "txt": "", "txtn": 0, "fs": 0,
          "sd": True, "cam": True, "res": "QVGA", "up": 12}
READY = "window.ember && ember.Link.status.fc !== undefined"


def center(page, sel):
    b = page.locator(sel).bounding_box()
    return b["x"] + b["width"] / 2, b["y"] + b["height"] / 2


def touch(cdp, kind, pts):
    cdp.send("Input.dispatchTouchEvent", {
        "type": kind,
        "touchPoints": [{"x": x, "y": y, "id": i, "radiusX": 5, "radiusY": 5, "force": 1} for i, (x, y) in pts.items()],
    })


def press(cdp, page, sel, hold_ms=0):
    """One finger on a button: a tap, or a hold of hold_ms."""
    x, y = center(page, sel)
    touch(cdp, "touchStart", {7: (x, y)})
    if hold_ms:
        page.wait_for_timeout(hold_ms)
    touch(cdp, "touchEnd", {})


def text(page, el):
    return page.evaluate("id => document.getElementById(id).textContent", el)


def wait_text(page, el, part):
    page.wait_for_function("([id, s]) => document.getElementById(id).textContent.includes(s)", arg=[el, part], timeout=4000)


def set_throttle(page, t):
    page.evaluate("t => { ember.left.y = t; ember.left.draw(); }", t)


def has_class(page, el, cls):
    return page.evaluate("([id, c]) => document.getElementById(id).classList.contains(c)", [el, cls])


def lit_modes(page):
    return page.evaluate("[...document.querySelectorAll('#m0.on,#m2.on,#m9.on')].map(b => b.id)")


def commands(msgs):
    return [m for m in msgs if m[0] not in "SP"]


def shot(page, name):
    if SHOTS:
        page.screenshot(path=os.path.join(SHOTS, name))


def sticks_msgs(log):
    out = []
    for m in log:
        if m.startswith("S,"):
            _, seq, thr, yaw, roll, pitch = m.split(",")
            out.append((float(thr), float(yaw), float(roll), float(pitch)))
    return out


def two_fingers(test, page, cdp):
    """Both sticks at once: throttle 0.4, yaw 0.5, roll 0.6, pitch 0.5. Fingers stay down."""
    lx, ly = center(page, "#padL .base")
    rx, ry = center(page, "#padR .base")
    r = page.locator("#padL .base").bounding_box()["width"] / 2
    touch(cdp, "touchStart", {0: (lx, ly), 1: (rx, ry)})
    for k in range(1, 6):
        touch(cdp, "touchMove", {0: (lx + 0.1 * r * k, ly - 0.16 * r * k), 1: (rx + 0.12 * r * k, ry - 0.1 * r * k)})
    s = page.evaluate("({t:ember.left.y, yaw:ember.left.x, roll:ember.right.x, pitch:ember.right.y})")
    test.assertAlmostEqual(s["t"], 0.4, delta=0.03)
    test.assertAlmostEqual(s["yaw"], 0.5, delta=0.03)
    test.assertAlmostEqual(s["roll"], 0.6, delta=0.03)
    test.assertAlmostEqual(s["pitch"], 0.5, delta=0.03)
    return lx, ly, rx, ry, r


def launch(pw):
    kw = {"args": ["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]}
    if CHROME:
        return pw.chromium.launch(executable_path=CHROME, **kw)
    try:
        return pw.chromium.launch(**kw)
    except Exception:  # Playwright's own Chromium is not installed: use Edge
        return pw.chromium.launch(channel="msedge", **kw)


class Browser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = launch(cls.pw)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def new_page(self, url, init=None, **ctx):
        c = self.browser.new_context(**{**IPHONE, **ctx})
        self.addCleanup(c.close)
        if init:
            c.add_init_script(init)
        p = c.new_page()
        self.errs = []
        p.on("pageerror", lambda e: self.errs.append(str(e)))
        # The mock has no model files unless MODELS is set, so their 404 lines are expected.
        p.on("console", lambda m: self.errs.append(m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)
        p.goto(url, wait_until="commit")
        p.wait_for_function(READY, timeout=8000)
        return p, c.new_cdp_session(p)

    def tearDown(self):
        self.assertEqual(getattr(self, "errs", []), [], "page or console errors")


class DemoPage(Browser):
    def open(self, **ctx):
        return self.new_page(pathlib.Path(PAGE).as_uri(), **ctx)

    def test_demo_and_portrait_warning(self):
        p, _ = self.open()
        self.assertTrue(p.evaluate("ember.DEMO"))
        self.assertEqual(text(p, "tLink"), "demo")
        self.assertFalse(p.locator("#rot").is_visible())
        self.assertFalse(p.locator("#warn").is_visible())
        self.assertEqual(text(p, "tV"), "16.4 V")
        shot(p, "emberk_demo.png")
        p.set_viewport_size({"width": 390, "height": 844})
        self.assertTrue(p.locator("#rot").is_visible())

    def test_sticks_arm_and_kill(self):
        p, cdp = self.open()
        log = lambda: p.evaluate("ember.Link.log")
        lx, ly, rx, ry, r = two_fingers(self, p, cdp)
        # lift the right finger only (CDP: touchEnd lists the released points), left keeps going
        touch(cdp, "touchEnd", {1: (rx + 0.6 * r, ry - 0.5 * r)})
        touch(cdp, "touchMove", {0: (lx + 0.5 * r, ly - 0.8 * r)})
        s = p.evaluate("({t:ember.left.y, roll:ember.right.x, pitch:ember.right.y})")
        self.assertEqual((s["roll"], s["pitch"]), (0, 0))
        self.assertAlmostEqual(s["t"], 0.4, delta=0.03)
        touch(cdp, "touchEnd", {})
        s = p.evaluate("({t:ember.left.y, yaw:ember.left.x})")
        self.assertAlmostEqual(s["t"], 0.4, delta=0.03, msg="throttle must not spring back")
        self.assertEqual(s["yaw"], 0, "yaw must spring back")
        # arming with the throttle up is refused on the page
        wait_text(p, "armWhy", "throttle down")
        press(cdp, p, "#arm", 800)
        self.assertIn("Cannot arm: throttle down", text(p, "toast"))
        self.assertNotIn("A,1", log())
        # throttle down (a new touch lands mid-pad: no jump), then a tap on ARM does nothing
        touch(cdp, "touchStart", {0: (lx, ly)})
        touch(cdp, "touchMove", {0: (lx, ly + 0.5 * r)})
        self.assertAlmostEqual(p.evaluate("ember.left.y"), 0.15, delta=0.03)
        touch(cdp, "touchMove", {0: (lx, ly + 2 * r)})
        touch(cdp, "touchEnd", {})
        self.assertEqual(p.evaluate("ember.left.y"), 0)
        press(cdp, p, "#arm", 150)
        p.wait_for_timeout(700)
        self.assertFalse(p.evaluate("ember.Link.armed()"))
        self.assertNotIn("A,1", log())
        press(cdp, p, "#arm", 800)
        p.wait_for_function("ember.Link.armed()", timeout=3000)
        self.assertEqual(text(p, "armLbl"), "ARMED")
        wait_text(p, "tTime", "0:01")
        # throttle up: DISARM is refused as ArduPilot refuses it in the air, a KILL tap does nothing
        set_throttle(p, 0.5)
        press(cdp, p, "#disarm")
        wait_text(p, "toast", "hold KILL")
        press(cdp, p, "#kill", 150)
        p.wait_for_timeout(700)
        self.assertTrue(p.evaluate("ember.Link.armed()"))
        self.assertNotIn("K,1", log())
        press(cdp, p, "#kill", 800)
        p.wait_for_function("!ember.Link.armed()", timeout=3000)
        self.assertEqual(log().count("K,1"), 1)

    def test_tracking_lock_sends_no_commands(self):
        p, cdp = self.open()
        p.wait_for_function("ember.Track.tracks.length >= 3", timeout=5000)
        self.assertEqual(p.evaluate("ember.Track.mode"), "fake")
        # tap the centre of the first track's box
        box = p.evaluate("""(() => { const t = ember.Track.tracks[0]; const v = document.getElementById('view');
            const sw = 320, sh = 240, s = Math.min(v.clientWidth/sw, v.clientHeight/sh);
            const ox = (v.clientWidth - sw*s)/2, oy = (v.clientHeight - sh*s)/2, b = v.getBoundingClientRect();
            return {id: t.id, x: b.left + ox + (t.box[0] + t.box[2]/2)*s, y: b.top + oy + (t.box[1] + t.box[3]/2)*s}; })()""")
        touch(cdp, "touchStart", {5: (box["x"], box["y"])})
        touch(cdp, "touchEnd", {})
        p.wait_for_timeout(200)
        locked = p.evaluate("ember.Track.lockedId")
        self.assertIsNotNone(locked)
        n0 = p.evaluate("ember.Link.log.length")
        p.wait_for_timeout(2500)   # target keeps moving across the frame
        self.assertEqual(p.evaluate("ember.Track.lockedId"), locked, "IoU tracker lost the moving target")
        off = p.evaluate("ember.Track.offset")
        self.assertIsNotNone(off)
        self.assertTrue(-1.01 <= off["dx"] <= 1.01 and -1.01 <= off["dy"] <= 1.01)
        self.assertIn("Locked #", p.locator("#tgt").inner_text())
        log = p.evaluate("ember.Link.log")[-(p.evaluate("ember.Link.log.length") - n0):]
        kinds = {m.split(",")[0] for m in log}
        self.assertTrue(kinds <= {"S", "P"}, kinds)
        for m in sticks_msgs(log):
            self.assertEqual(m, (0.0, 0.0, 0.0, 0.0), "tracking changed a stick value")
        self.assertGreater(len(sticks_msgs(log)), 50)   # 30 Hz for 2.5 s
        # static check: the Track module never touches Link, the WebSocket or the sticks
        with open(PAGE, encoding="utf-8") as f:
            src = f.read()
        track_src = src[src.index("const Track = (() =>"):src.index("window.ember =")]
        for word in ("Link", "WebSocket", "ws.", "send(", "left.", "right."):
            self.assertNotIn(word, track_src, f"Track module mentions {word}")
        shot(p, "emberk_demo_tracking.png")


# ------------------------------------------------------------------ mock XIAO --------------

def make_jpeg():
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (320, 240), (90, 120, 160))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 170, 320, 240], fill=(100, 140, 80))
    d.ellipse([140, 60, 180, 100], fill=(220, 180, 150))
    d.rectangle([135, 100, 185, 200], fill=(40, 60, 160))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=80)
    return b.getvalue()


class MockXiao:
    """A free port: page + /models + /capture. Port 81: /stream. Port 82: /ws.

    Records every WebSocket message. Answers like the sketch: a status for every 6th stick
    message and for every A, K and M message, a pong, and a video size reply.
    """

    def __init__(self, models_dir):
        self.jpeg = make_jpeg()
        self.models_dir = models_dir
        self.conns = set()
        self.reset()
        mock = self

        class Web(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                path = self.path.split("?")[0]
                if path in ("/", "/index.html"):
                    with open(PAGE, "rb") as f:
                        body = f.read()
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html")
                    self.end_headers()
                    self.wfile.write(body)
                elif path.startswith("/models/") and mock.models_dir and ".." not in path:
                    f = os.path.join(mock.models_dir, path.lstrip("/"))
                    if not os.path.isfile(f):
                        return self.send_error(404)
                    mock.model_hits.append(path)
                    self.send_response(200)
                    self.send_header("Cache-Control", "public, max-age=31536000, immutable")
                    self.send_header("Content-Type", "application/javascript" if f.endswith(".js") else
                                     "application/json" if f.endswith(".json") else "application/octet-stream")
                    self.end_headers()
                    with open(f, "rb") as fh:
                        self.wfile.write(fh.read())
                elif path == "/capture":
                    self.send_response(200)
                    self.send_header("Content-Type", "image/jpeg")
                    self.end_headers()
                    self.wfile.write(mock.jpeg)
                elif path == "/stream":
                    mock.stream_hits += 1
                    self.send_response(200)
                    self.send_header("Content-Type", "multipart/x-mixed-replace;boundary=embercamframe")
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    try:
                        while True:
                            self.wfile.write(b"\r\n--embercamframe\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(mock.jpeg))
                            self.wfile.write(mock.jpeg)
                            self.wfile.flush()
                            time.sleep(0.1)
                    except OSError:
                        pass
                else:
                    self.send_error(404)

        # The page port is free to choose (8080 is often taken); the page itself fixes 81 and 82.
        self.servers = [ThreadingHTTPServer(("127.0.0.1", 0), Web), ThreadingHTTPServer(("127.0.0.1", 81), Web)]
        self.port = self.servers[0].server_address[1]
        for s in self.servers:
            s.daemon_threads = True
            threading.Thread(target=s.serve_forever, daemon=True).start()
        self.loop = asyncio.new_event_loop()
        self.ready = threading.Event()
        self.ws_th = threading.Thread(target=self._ws_thread, daemon=True)
        self.ws_th.start()
        self.ready.wait(5)

    def reset(self, **state):
        self.state = {**STATUS, **state}
        self.auto = True       # act on A, K and M like the bridge; False leaves the state to the test
        self.silent = False    # True: send no status
        self.thr = 0.0
        self.ws_msgs, self.ws_times, self.model_hits = [], [], []
        self.ws_conns = self.stream_hits = 0

    def drop(self):
        """Close every WebSocket, as a XIAO reboot does."""
        self.loop.call_soon_threadsafe(lambda: [asyncio.ensure_future(w.close()) for w in list(self.conns)])

    def _ws_thread(self):
        import websockets
        asyncio.set_event_loop(self.loop)

        async def handler(ws):
            self.ws_conns += 1
            self.conns.add(ws)
            try:
                async for m in ws:
                    self.ws_msgs.append(m)
                    k, st = m.split(","), self.state
                    if k[0] == "S":
                        self.ws_times.append(time.monotonic())
                        self.thr = float(k[2])
                        if int(k[1]) % 6:
                            continue
                    elif k[0] == "P":
                        await ws.send(json.dumps({"pong": float(k[1])}))
                        continue
                    elif k[0] == "R":
                        ok = k[1] != "VGA"   # as a XIAO without PSRAM answers
                        if ok:
                            st["res"] = k[1]
                        await ws.send(json.dumps({"res": st["res"], "ok": ok}))
                        continue
                    elif self.auto:
                        if m == "A,1":
                            if self.thr <= 0.03:
                                st.update(arm=1, ctl="phone", rc=-1)
                            else:
                                st.update(rej="throttle not at bottom", rejn=st["rejn"] + 1)
                        elif m in ("A,0", "K,1"):
                            st.update(arm=0, ctl="idle", rc=1)
                        elif k[0] == "M":
                            st["mode"] = int(k[1])
                    if not self.silent:
                        await ws.send(json.dumps(st))
            finally:
                self.conns.discard(ws)

        async def main():
            async with websockets.serve(handler, "127.0.0.1", 82):
                self.stop_fut = asyncio.get_running_loop().create_future()
                self.ready.set()
                await self.stop_fut

        self.loop.run_until_complete(main())

    def close(self):
        for s in self.servers:
            s.shutdown()
            s.server_close()
        self.loop.call_soon_threadsafe(self.stop_fut.set_result, None)
        self.ws_th.join(5)


class ServedPage(Browser):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.xiao = MockXiao(os.path.abspath(MODELS) if MODELS else None)

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.xiao.close()

    def open(self, init=None, ctx=None, **state):
        self.xiao.reset(**state)
        return self.new_page(f"http://127.0.0.1:{self.xiao.port}/", init=init, **(ctx or {}))

    def wait_status(self, p, **want):
        """Waits until the page has received a status holding these values."""
        p.wait_for_function("w => Object.keys(w).every(k => ember.Link.status[k] === w[k])", arg=want, timeout=4000)

    def test_layout_at_iphone_size(self):
        # 844 x 390 is the whole iPhone 14 screen. 750 x 369 is what its notch and home bar leave.
        for w, h in ((844, 390), (750, 369)):
            # the longest chip texts and the longest ARM reason
            p, _ = self.open(ctx={"viewport": {"width": w, "height": h}}, mode=17, sw=0)
            p.wait_for_function("document.getElementById('video').naturalWidth === 320", timeout=5000)
            wait_text(p, "armWhy", "Pocket switch")
            box = lambda s: p.locator(s).bounding_box()
            L, V, R = box("#padL"), box("#view"), box("#padR")
            self.assertLessEqual(L["x"] + L["width"], V["x"] + 1)
            self.assertLessEqual(V["x"] + V["width"], R["x"] + 1)
            self.assertGreater(V["height"], 200, "video area too small")
            self.assertGreaterEqual(box("#padL .base")["width"], 120)
            # the readouts sit above the sticks, inside their pad, and do not cover the stick
            for ro, pad in (("#bat", "#padL"), ("#fly", "#padR")):
                self.assertLessEqual(box(ro)["y"] + box(ro)["height"], box(pad + " .base")["y"], ro)
                wide = p.evaluate("s => { const e = document.querySelector(s); return e.scrollWidth - e.clientWidth; }", ro)
                self.assertLessEqual(wide, 0, ro + " is wider than its pad")
            for b in ("arm", "disarm", "m0", "m2", "m9", "kill"):
                B = box("#" + b)
                self.assertGreaterEqual(B["width"], 44, b)
                self.assertGreaterEqual(B["height"], 44, b)
                self.assertLessEqual(B["y"] + B["height"], h + 1, b)
                self.assertGreaterEqual(B["x"], V["x"] - 1, b)
                self.assertLessEqual(B["x"] + B["width"], V["x"] + V["width"] + 1, b)
            clipped = p.evaluate("[...document.querySelectorAll('.btn')].filter(b => b.scrollWidth > b.clientWidth + 1 || b.scrollHeight > b.clientHeight + 1).map(b => b.id)")
            self.assertEqual(clipped, [], f"button label does not fit at {w} px")
            self.assertLessEqual(box("#bar")["height"], 70, "status chips take more than two lines")
            self.assertFalse(p.locator("#rot").is_visible())
            self.assertFalse(p.evaluate("ember.DEMO"))
            self.assertFalse(p.locator("#warn").is_visible())
            self.assertFalse(p.locator("#pocket").is_visible())
            if not MODELS:   # no model files: the page says so and flying still works
                wait_text(p, "msg", "Tracking off")
                self.assertEqual(p.evaluate("ember.Track.mode"), "none")
            shot(p, f"emberk_served_{w}.png")

    def test_stick_messages(self):
        p, cdp = self.open()
        x = self.xiao
        p.wait_for_timeout(2000)
        msgs = [m for m in x.ws_msgs if m.startswith("S,")]
        for m in msgs:
            self.assertRegex(m, STICK_RE)
        seqs = [int(m.split(",")[1]) for m in msgs]
        self.assertEqual(seqs, list(range(seqs[0], seqs[0] + len(seqs))))
        t = list(x.ws_times)
        rate = (len(t) - 1) / (t[-1] - t[0])
        self.assertTrue(27 <= rate <= 33, f"{rate:.1f} messages a second")
        self.assertLess(max(b - a for a, b in zip(t, t[1:])), 0.25)
        self.assertEqual(sticks_msgs(msgs)[-1], (0.0, 0.0, 0.0, 0.0))
        self.assertTrue(any(m.startswith("P,") for m in x.ws_msgs))
        self.assertRegex(text(p, "tLink"), r"^\d+ ms$")
        # both sticks at once reach the XIAO; releasing keeps the throttle and centres the rest
        two_fingers(self, p, cdp)
        p.wait_for_timeout(200)
        thr, yaw, roll, pitch = sticks_msgs(x.ws_msgs)[-1]
        self.assertAlmostEqual(thr, 0.4, delta=0.03)
        self.assertAlmostEqual(yaw, 0.5, delta=0.03)
        self.assertAlmostEqual(roll, 0.6, delta=0.03)
        self.assertAlmostEqual(pitch, 0.5, delta=0.03)
        touch(cdp, "touchEnd", {})
        p.wait_for_timeout(200)
        last = sticks_msgs(x.ws_msgs)[-1]
        self.assertAlmostEqual(last[0], 0.4, delta=0.03)
        self.assertEqual(last[1:], (0.0, 0.0, 0.0))
        self.assertEqual(commands(x.ws_msgs), [], "sticks alone sent a command")

    def test_battery_attitude_and_mode_readouts(self):
        p, _ = self.open(v=15.2, a=12.3, pct=64, roll=12.4, pitch=-5.2, yaw=-90, mode=2)
        x = self.xiao
        self.assertEqual(text(p, "tV"), "15.2 V")
        self.assertEqual(text(p, "tBat"), "3.80 V/cell  64%  12.3 A")
        self.assertEqual(text(p, "tAtt"), "R +12°  P -5°")
        self.assertEqual(text(p, "tHdg"), "HDG 270° (drifts)")
        self.assertIn("rotate(-12.4deg)", p.evaluate("document.getElementById('hz').style.transform"))
        self.assertEqual(text(p, "tMode"), "ALT HOLD")
        self.assertEqual(lit_modes(p), ["m2"])
        self.assertEqual(text(p, "tPocket"), "PHONE")
        # 14.8 V and up normal, 14.0 to 14.8 amber, below 14.0 red
        for v, cls in ((14.8, "ro"), (14.79, "ro warn"), (14.0, "ro warn"), (13.99, "ro bad"), (16.8, "ro")):
            x.state["v"] = v
            self.wait_status(p, v=v)
            self.assertEqual(p.evaluate("document.getElementById('bat').className"), cls, v)
        x.state.update(mode=5, v=-1, a=-1, pct=-1, sw=0)
        self.wait_status(p, mode=5)
        self.assertEqual(text(p, "tMode"), "MODE 5")
        self.assertEqual(lit_modes(p), [])
        self.assertEqual(text(p, "tV"), "--.- V")
        self.assertEqual(text(p, "tBat"), "-.-- V/cell  --%  -- A")
        self.assertEqual(text(p, "tPocket"), "POCKET")
        shot(p, "emberk_readouts.png")

    def test_arm_only_when_allowed(self):
        p, cdp = self.open()
        x = self.xiao
        press(cdp, p, "#arm", 150)                       # a tap is not a hold
        p.wait_for_timeout(700)
        self.assertEqual(text(p, "armLbl"), "HOLD ARM")
        # each blocked state shows its reason, and a full hold sends nothing
        for change, why in (({"fc": 0}, "no FC"), ({"sw": 0}, "Pocket switch"), ({"rc": 0}, "Pocket off")):
            x.state.update(change)
            wait_text(p, "armWhy", why)
            self.assertEqual(p.locator("#arm").get_attribute("aria-disabled"), "true")
            press(cdp, p, "#arm", 800)
            self.assertIn("Cannot arm: " + why, text(p, "toast"))
            x.state.update(fc=1, sw=1, rc=1)
            p.wait_for_function("document.getElementById('armWhy').textContent === ''", timeout=4000)
        set_throttle(p, 0.04)
        wait_text(p, "armWhy", "throttle down")
        press(cdp, p, "#arm", 800)
        self.assertEqual(commands(x.ws_msgs), [])
        # pre-arm checks failing: shown, and the button stays live so ArduPilot can give its reason
        set_throttle(p, 0.03)
        x.state["pre"] = 0
        wait_text(p, "armWhy", "checks fail")
        self.assertEqual(p.locator("#arm").get_attribute("aria-disabled"), "false")
        press(cdp, p, "#arm", 800)
        p.wait_for_function("ember.Link.armed()", timeout=3000)
        self.assertEqual(text(p, "armLbl"), "ARMED")
        self.assertTrue(has_class(p, "arm", "on"))
        press(cdp, p, "#arm", 800)                       # already armed: nothing more is sent
        press(cdp, p, "#disarm")
        p.wait_for_function("!ember.Link.armed()", timeout=3000)
        self.assertEqual(commands(x.ws_msgs), ["A,1", "A,0"])

    def test_mode_buttons(self):
        p, cdp = self.open()
        self.assertEqual(lit_modes(p), ["m0"])
        for n, name in ((2, "ALT HOLD"), (9, "LAND"), (0, "STAB")):
            press(cdp, p, f"#m{n}")
            wait_text(p, "tMode", name)
            self.assertEqual(lit_modes(p), [f"m{n}"])
        self.assertEqual(commands(self.xiao.ws_msgs), ["M,2", "M,9", "M,0"])

    def test_kill_needs_a_hold(self):
        p, cdp = self.open(arm=1, ctl="phone", rc=-1)
        press(cdp, p, "#kill", 150)
        p.wait_for_timeout(900)
        self.assertEqual(commands(self.xiao.ws_msgs), [], "a tap on KILL sent something")
        self.assertTrue(p.evaluate("ember.Link.armed()"))
        press(cdp, p, "#kill", 800)
        p.wait_for_function("!ember.Link.armed()", timeout=3000)
        self.assertEqual(commands(self.xiao.ws_msgs), ["K,1"])

    def test_sliding_off_a_button_cancels_it(self):
        # KILL sits beside the right stick and ARM beside the left one: a thumb that lands on a
        # button and slides onto the stick must not stop or start the motors.
        p, cdp = self.open(arm=1, ctl="phone", rc=-1)
        x = self.xiao
        for sel, pad in (("#kill", "#padR .base"), ("#arm", "#padL .base"), ("#disarm", "#padR .base"), ("#m0", "#view")):
            if sel == "#arm":
                x.state.update(arm=0, ctl="idle", rc=1)
                p.wait_for_function("!ember.Link.armed()", timeout=3000)
            touch(cdp, "touchStart", {7: center(p, sel)})
            p.wait_for_timeout(100)
            touch(cdp, "touchMove", {7: center(p, pad)})
            p.wait_for_timeout(800)
            touch(cdp, "touchEnd", {})
            self.assertEqual(commands(x.ws_msgs), [], f"{sel} fired after the finger left it")
        # and there is a gap between them and the pads
        gap = lambda a, b: abs(p.locator(a).bounding_box()["x"] - sum(p.locator(b).bounding_box()[k] for k in ("x", "width")))
        self.assertGreaterEqual(gap("#arm", "#padL"), 12)
        self.assertGreaterEqual(gap("#padR", "#kill"), 12)
        # a thumb that only rolls a few pixels still completes the hold
        cx, cy = center(p, "#kill")
        touch(cdp, "touchStart", {7: (cx, cy)})
        touch(cdp, "touchMove", {7: (cx + 6, cy - 4)})
        p.wait_for_timeout(800)
        touch(cdp, "touchEnd", {})
        self.assertEqual(commands(x.ws_msgs), ["K,1"])

    def test_hold_does_not_survive_a_hidden_page(self):
        p, cdp = self.open()
        touch(cdp, "touchStart", {7: center(p, "#arm")})
        p.wait_for_timeout(200)
        p.evaluate("""() => { Object.defineProperty(document, 'hidden', {get: () => true, configurable: true});
                              document.dispatchEvent(new Event('visibilitychange')); }""")
        p.wait_for_timeout(900)
        self.assertEqual(commands(self.xiao.ws_msgs), [])

    def test_upright_phone_stops_sticks(self):
        # Upright, the rotate notice covers KILL and LAND: the page goes silent and the XIAO lands.
        p, _ = self.open()
        x = self.xiao
        set_throttle(p, 0.5)
        p.set_viewport_size({"width": 390, "height": 844})
        p.wait_for_timeout(300)
        n = len(x.ws_msgs)
        self.assertGreater(n, 0)
        p.wait_for_timeout(1000)
        self.assertEqual(len(x.ws_msgs), n, "an upright page kept sending sticks")
        p.set_viewport_size(IPHONE["viewport"])
        p.wait_for_timeout(700)
        self.assertGreater(len(sticks_msgs(x.ws_msgs[n:])), 8, "sticks did not resume in landscape")

    def test_stick_works_after_blur_with_the_thumb_down(self):
        p, cdp = self.open()
        rx, ry = center(p, "#padR .base")
        r = p.locator("#padR .base").bounding_box()["width"] / 2
        touch(cdp, "touchStart", {1: (rx, ry)})
        touch(cdp, "touchMove", {1: (rx + 0.5 * r, ry)})
        self.assertAlmostEqual(p.evaluate("ember.right.x"), 0.5, delta=0.05)
        p.evaluate("window.dispatchEvent(new Event('blur'))")
        self.assertEqual(p.evaluate("ember.right.x"), 0)
        touch(cdp, "touchMove", {1: (rx + 0.6 * r, ry)})          # taken again, centred where the thumb is
        self.assertAlmostEqual(p.evaluate("ember.right.x"), 0, delta=0.05)
        touch(cdp, "touchMove", {1: (rx + 1.0 * r, ry)})
        self.assertAlmostEqual(p.evaluate("ember.right.x"), 0.4, delta=0.05)
        touch(cdp, "touchEnd", {})
        self.assertEqual(p.evaluate("ember.right.x"), 0)

    def test_commands_without_a_link(self):
        # A KILL that never left the phone must not read "KILL sent", and nothing is sent late.
        p, cdp = self.open(arm=1, ctl="phone", rc=-1, mode=2)
        x = self.xiao
        p.evaluate("() => { window.RealWS = WebSocket; window.WebSocket = class { constructor() { this.readyState = 3; setTimeout(() => this.onclose && this.onclose(), 20); } close() {} }; }")
        x.drop()
        p.wait_for_function("document.getElementById('tLink').textContent === 'offline'", timeout=4000)
        self.assertEqual(text(p, "armLbl"), "ARMED?")
        press(cdp, p, "#kill", 800)
        self.assertIn("NOT SENT", text(p, "toast"))
        self.assertNotIn("KILL sent", text(p, "toast"))
        press(cdp, p, "#m9")
        p.evaluate("() => { window.WebSocket = window.RealWS; }")
        p.wait_for_function("ember.Link.armed()", timeout=5000)
        p.wait_for_timeout(500)
        self.assertEqual(commands(x.ws_msgs), [])
        self.assertEqual(text(p, "armLbl"), "ARMED")

    def test_stuck_handshake_is_retried(self):
        # The first connection never answers. The page gives up after 3 s and connects again.
        p, _ = self.open(init="""(() => { const Real = WebSocket; let n = 0;
            window.WebSocket = function (u) { window.tries = ++n; return n > 1 ? new Real(u) : { readyState: 0, close() {} }; }; })()""")
        self.assertEqual((p.evaluate("tries"), self.xiao.ws_conns), (2, 1))   # open() returns once a status has arrived

    def test_low_battery_banner(self):
        p, _ = self.open(arm=1, ctl="phone", rc=-1, v=14.2)
        self.assertFalse(p.locator("#warn").is_visible())
        self.xiao.state["v"] = 13.9
        wait_text(p, "warn", "BATTERY LOW")

    def test_pocket_badge_and_throttle_hint(self):
        p, _ = self.open(arm=1, ctl="pocket", sw=1, mode=0, thr=1500)
        x = self.xiao
        self.assertTrue(p.locator("#pocket").is_visible())
        self.assertIn("POCKET HAS CONTROL", text(p, "pocket"))
        self.assertGreaterEqual(p.evaluate("parseFloat(getComputedStyle(document.querySelector('#pocket b')).fontSize)"), 18)
        self.assertEqual(text(p, "armWhy"), "by Pocket")
        match = lambda want: p.wait_for_function("s => document.getElementById('match').textContent === s", arg=want, timeout=4000)
        match("Throttle: phone 1000, Pocket 1500. Raise yours to take over")
        set_throttle(p, 0.9)
        match("Throttle: phone 1897, Pocket 1500. Lower yours to take over")
        set_throttle(p, 0.5)
        match("Throttle matched: phone 1485, Pocket 1500. Move yours a little to take over")
        x.state["thr"] = 1545                             # 60 apart still matches, 61 does not
        match("Throttle matched: phone 1485, Pocket 1545. Move yours a little to take over")
        x.state["thr"] = 1546
        match("Throttle: phone 1485, Pocket 1546. Raise yours to take over")
        shot(p, "emberk_pocket.png")
        x.state["mode"] = 9                               # a landing flown by the Pocket: same rule
        match("Throttle: phone 1485, Pocket 1546. Raise yours to take over")
        set_throttle(p, 0.0)
        x.state["thr"] = 1000                             # both at the bottom: an untouched page never takes over
        match("Throttle: phone 1000, Pocket 1000. Raise yours to take over")
        x.state.update(mode=0, sw=0)
        match("Switch is on POCKET: the phone is locked out")
        x.state.update(ctl="phone", sw=1)
        p.wait_for_function("getComputedStyle(document.getElementById('pocket')).display === 'none'", timeout=4000)
        self.assertEqual(commands(x.ws_msgs), [])

    def test_toasts_and_warnings(self):
        p, _ = self.open(rej="old refusal", rejn=5, txt="old warning", txtn=3, fs=2)
        x = self.xiao
        p.wait_for_timeout(600)
        self.assertFalse(p.locator("#toast").is_visible(), "messages from before the page load were shown")
        self.assertFalse(p.locator("#warn").is_visible())
        x.state.update(rej="Pocket switch is on POCKET", rejn=6)
        wait_text(p, "toast", "Pocket switch is on POCKET")
        x.state.update(txt="Arm: Throttle too high", txtn=4)
        wait_text(p, "toast", "FC: Arm: Throttle too high")
        self.assertIn("Pocket switch is on POCKET", text(p, "toast"), "the second message replaced the first")
        self.assertTrue(p.locator("#toast").is_visible())
        x.state["fs"] = 3
        wait_text(p, "warn", "SIGNAL LOST, LANDING")
        self.assertTrue(p.locator("#warn").is_visible())
        x.state["fc"] = 0
        wait_text(p, "warn", "NO FLIGHT CONTROLLER LINK")
        self.assertEqual(text(p, "tMode"), "NO FC")
        self.assertEqual(text(p, "tV"), "--.- V")
        x.state["fc"] = 1
        x.silent = True                                   # status stops: Wi-Fi out of range
        wait_text(p, "warn", "NO LINK TO THE DRONE")
        x.silent = False
        p.wait_for_function("!document.getElementById('warn').textContent.includes('NO LINK')", timeout=4000)

    def test_flight_timer_and_alarm(self):
        p, _ = self.open(init="try { localStorage.setItem('emberk.alarm', '2'); } catch (e) {}")
        x = self.xiao
        flown = lambda: p.evaluate("ember.Link.flown")
        self.assertEqual(p.evaluate("document.getElementById('alarm').value"), "2")
        p.wait_for_timeout(700)
        self.assertEqual(text(p, "tTime"), "0:00", "the timer ran while disarmed")
        x.state.update(arm=1, ctl="phone")
        wait_text(p, "tTime", "0:01")
        self.assertFalse(has_class(p, "tTime", "alarm"))
        x.state.update(fc=0, arm=0)                       # flight controller link glitch: the timer keeps going
        self.wait_status(p, fc=0)
        p.wait_for_timeout(400)
        x.state.update(fc=1, arm=1)
        p.wait_for_function("document.getElementById('tTime').classList.contains('alarm')", timeout=4000)
        self.assertGreaterEqual(flown(), 2.0)
        self.assertEqual(p.evaluate("getComputedStyle(document.getElementById('tTime')).animationName"), "blink")
        shot(p, "emberk_alarm.png")
        x.state.update(arm=0, ctl="idle")                 # disarm: the time stays
        self.wait_status(p, arm=0)
        frozen = flown()
        self.assertGreaterEqual(frozen, 2.0)
        p.wait_for_timeout(1300)
        self.assertEqual(flown(), frozen)
        self.assertEqual(text(p, "tTime"), "0:0%d" % int(frozen))
        self.assertFalse(has_class(p, "tTime", "alarm"))
        x.state.update(arm=1, ctl="phone")                # next arm: starts again from zero
        self.wait_status(p, arm=1)
        self.assertLess(flown(), 0.5)

    def test_alarm_time_is_saved(self):
        p, _ = self.open()
        self.assertEqual(p.evaluate("document.getElementById('alarm').value"), "240")
        p.select_option("#alarm", "180")
        p.reload(wait_until="commit")
        p.wait_for_function(READY, timeout=8000)
        self.assertEqual(p.evaluate("document.getElementById('alarm').value"), "180")

    def test_hidden_page_stops_sticks(self):
        p, _ = self.open()
        x = self.xiao
        p.evaluate("""() => { Object.defineProperty(document, 'hidden', {get: () => true, configurable: true});
                              document.dispatchEvent(new Event('visibilitychange')); }""")
        p.wait_for_timeout(200)
        n = len(x.ws_msgs)
        self.assertGreater(n, 0)
        p.wait_for_timeout(1000)
        self.assertEqual(len(x.ws_msgs), n, "a hidden page kept sending")
        p.evaluate("() => { delete document.hidden; document.dispatchEvent(new Event('visibilitychange')); }")
        p.wait_for_timeout(500)
        self.assertGreater(len(sticks_msgs(x.ws_msgs[n:])), 8, "sticks did not resume")

    def test_video_size_reply(self):
        p, _ = self.open()
        x = self.xiao
        p.select_option("#res", "HVGA")
        p.wait_for_function("ember.Link.status.res === 'HVGA'", timeout=4000)
        p.select_option("#res", "VGA")                    # refused: the select goes back, the page says why
        wait_text(p, "toast", "Video size not available")
        self.assertEqual(p.evaluate("document.getElementById('res').value"), "HVGA")
        self.assertEqual(commands(x.ws_msgs), ["R,HVGA", "R,VGA"])

    def test_reconnect_restarts_video(self):
        # The XIAO drops the WebSocket (reboot, Wi-Fi loss). The page must reconnect, keep sending
        # sticks, and ask for the MJPEG stream again (Safari can freeze on the last frame).
        p, _ = self.open()
        x = self.xiao
        p.wait_for_function("document.getElementById('video').naturalWidth === 320", timeout=5000)
        x.drop()
        for _ in range(60):
            if x.ws_conns >= 2 and x.stream_hits >= 2:
                break
            p.wait_for_timeout(100)
        self.assertGreaterEqual(x.ws_conns, 2, "page did not reconnect the WebSocket")
        self.assertGreaterEqual(x.stream_hits, 2, "video stream was not restarted after reconnect")
        n = len(x.ws_msgs)
        p.wait_for_timeout(1000)
        self.assertGreater(len(sticks_msgs(x.ws_msgs[n:])), 20)
        self.assertFalse(p.locator("#warn").is_visible())

    @unittest.skipUnless(MODELS, "set MODELS=<folder containing models/> to test the real model files")
    def test_with_models(self):
        p, _ = self.open()
        x = self.xiao
        p.wait_for_function("ember.Track.mode === 'coco'", timeout=90000)
        p.wait_for_function("document.getElementById('tTrk').textContent.includes('fps')", timeout=20000)
        p.wait_for_timeout(3000)
        self.assertIn("/models/tf.min.js", x.model_hits)
        self.assertIn("/models/ssdlite_mobilenet_v2/model.json", x.model_hits)
        self.assertEqual(text(p, "msg"), "")
        # TF.js runs in a worker: stick messages must keep flowing while it loads and runs
        t = list(x.ws_times)
        self.assertLess(max(b - a for a, b in zip(t, t[1:])), 0.25)
        for m in sticks_msgs(x.ws_msgs):
            self.assertEqual(m, (0.0, 0.0, 0.0, 0.0))
        self.assertEqual(commands(x.ws_msgs), [])
        print(f"\n  detector: {text(p, 'tTrk')}", file=sys.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
