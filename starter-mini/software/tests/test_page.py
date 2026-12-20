#!/usr/bin/env python3
"""Headless browser tests for EmberCam/page.html (Playwright + Chromium).

    pip install playwright websockets pillow
    python -m playwright install chromium      # or set CHROME=/path/to/chrome
    python tests/test_page.py                  # needs ports 8080, 81 and 82 free (81/82 need root on Linux)
    MODELS=../sdcard python tests/test_page.py # also load the real COCO-SSD files

Part 1 (demo, file://): landscape layout, portrait warning, two-finger multi-touch,
ARM slide rules, fake-detector tracking with tap-to-lock, and no flight command from tracking.
Part 2 (mock ESP32-CAM over HTTP + WebSocket + MJPEG): stick messages reach the WebSocket,
missing model files show the warning and flying still works, and (with MODELS set) the real
TF.js + COCO-SSD files load from /models and the detector runs on the MJPEG stream.
"""
import asyncio
import io
import json
import os
import re
import sys
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.abspath(os.path.join(HERE, "..", "EmberCam", "page.html"))
MODELS = os.environ.get("MODELS")  # folder that contains models/
CHROME = os.environ.get("CHROME")
IPHONE = dict(viewport={"width": 844, "height": 390}, device_scale_factor=3, is_mobile=True, has_touch=True)


def center(page, sel):
    b = page.locator(sel).bounding_box()
    return b["x"] + b["width"] / 2, b["y"] + b["height"] / 2


def touch(cdp, kind, pts):
    cdp.send("Input.dispatchTouchEvent", {
        "type": kind,
        "touchPoints": [{"x": x, "y": y, "id": i, "radiusX": 5, "radiusY": 5, "force": 1} for i, (x, y) in pts.items()],
    })


def slide(cdp, page, sel, frac):
    b = page.locator(sel).bounding_box()
    x0, y = b["x"] + 20, b["y"] + b["height"] / 2
    touch(cdp, "touchStart", {7: (x0, y)})
    for k in range(1, 9):
        touch(cdp, "touchMove", {7: (x0 + (b["width"] - 40) * frac * k / 8, y)})
    touch(cdp, "touchEnd", {})


def sticks_msgs(log):
    out = []
    for m in log:
        if m.startswith("S,"):
            _, seq, thr, yaw, roll, pitch = m.split(",")
            out.append((float(thr), float(yaw), float(roll), float(pitch)))
    return out


def launch(pw):
    kw = {"args": ["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]}
    if CHROME:
        kw["executable_path"] = CHROME
    return pw.chromium.launch(**kw)


class DemoPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = launch(cls.pw)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def open(self, **ctx):
        c = self.browser.new_context(**{**IPHONE, **ctx})
        p = c.new_page()
        errs = []
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.goto("file://" + PAGE)
        p.wait_for_timeout(600)
        return c, p, errs

    def test_landscape_layout(self):
        c, p, errs = self.open()
        L = p.locator("#padL").bounding_box()
        V = p.locator("#view").bounding_box()
        R = p.locator("#padR").bounding_box()
        A = p.locator("#arm").bounding_box()
        self.assertLessEqual(L["x"] + L["width"], V["x"] + 1)
        self.assertLessEqual(V["x"] + V["width"], R["x"] + 1)
        self.assertGreater(V["height"], 200, "video area too small")
        self.assertGreaterEqual(A["width"], 150)
        self.assertLessEqual(A["y"] + A["height"], 390 + 1, "ARM switch off screen")
        for b in (L, R):
            self.assertGreaterEqual(p.locator("#padL .base").bounding_box()["width"], 120)
        self.assertFalse(p.locator("#rot").is_visible())
        self.assertTrue(p.evaluate("ember.DEMO"))
        self.assertEqual(errs, [])
        p.screenshot(path="/tmp/embercam_demo_landscape.png")
        c.close()

    def test_portrait_warning(self):
        c, p, _ = self.open(viewport={"width": 390, "height": 844})
        self.assertTrue(p.locator("#rot").is_visible())
        c.close()

    def test_multitouch_and_arm(self):
        c, p, errs = self.open()
        cdp = c.new_cdp_session(p)
        lx, ly = center(p, "#padL .base")
        rx, ry = center(p, "#padR .base")
        r = p.locator("#padL .base").bounding_box()["width"] / 2
        # two fingers down, both move at once
        touch(cdp, "touchStart", {0: (lx, ly), 1: (rx, ry)})
        for k in range(1, 6):
            touch(cdp, "touchMove", {0: (lx + 0.1 * r * k, ly - 0.16 * r * k), 1: (rx + 0.12 * r * k, ry - 0.1 * r * k)})
        s = p.evaluate("({t:ember.left.y, yaw:ember.left.x, roll:ember.right.x, pitch:ember.right.y})")
        self.assertAlmostEqual(s["t"], 0.4, delta=0.03)
        self.assertAlmostEqual(s["yaw"], 0.5, delta=0.03)
        self.assertAlmostEqual(s["roll"], 0.6, delta=0.03)
        self.assertAlmostEqual(s["pitch"], 0.5, delta=0.03)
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
        # arming with throttle up is refused
        slide(cdp, p, "#arm", 1.0)
        p.wait_for_timeout(300)
        self.assertFalse(p.evaluate("ember.Link.armed()"))
        self.assertNotIn("A,1", p.evaluate("ember.Link.log"))
        # throttle down (new touch lands mid-pad: no jump), then a short slide does nothing
        touch(cdp, "touchStart", {0: (lx, ly)})
        touch(cdp, "touchMove", {0: (lx, ly + 0.5 * r)})
        self.assertAlmostEqual(p.evaluate("ember.left.y"), 0.15, delta=0.03)
        touch(cdp, "touchMove", {0: (lx, ly + 2 * r)})
        touch(cdp, "touchEnd", {})
        self.assertEqual(p.evaluate("ember.left.y"), 0)
        slide(cdp, p, "#arm", 0.4)
        p.wait_for_timeout(300)
        self.assertFalse(p.evaluate("ember.Link.armed()"))
        slide(cdp, p, "#arm", 1.0)
        p.wait_for_timeout(400)
        self.assertTrue(p.evaluate("ember.Link.armed()"))
        self.assertEqual(p.locator("#arm").get_attribute("aria-checked"), "true")
        # tap disarms
        ax, ay = center(p, "#arm")
        touch(cdp, "touchStart", {3: (ax, ay)})
        touch(cdp, "touchEnd", {})
        p.wait_for_timeout(400)
        self.assertFalse(p.evaluate("ember.Link.armed()"))
        self.assertEqual(errs, [])
        c.close()

    def test_tracking_lock_sends_no_commands(self):
        c, p, errs = self.open()
        cdp = c.new_cdp_session(p)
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
        p.screenshot(path="/tmp/embercam_demo_tracking.png")
        self.assertEqual(errs, [])
        c.close()


# ------------------------------------------------------------------ mock ESP32-CAM ---------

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


class MockCam:
    """Port 8080: page + /models + /capture. Port 81: /stream. Port 82: /ws."""

    def __init__(self, models_dir, drop_first_ws=False):
        self.jpeg = make_jpeg()
        self.drop_first_ws = drop_first_ws   # close the first WebSocket after 1 s (camera reboot)
        self.ws_conns = 0
        self.stream_hits = 0
        self.ws_msgs = []
        self.ws_times = []
        self.models_dir = models_dir
        self.model_hits = []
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
                    except (BrokenPipeError, ConnectionResetError):
                        pass
                else:
                    self.send_error(404)

        self.servers = [ThreadingHTTPServer(("127.0.0.1", 8080), Web), ThreadingHTTPServer(("127.0.0.1", 81), Web)]
        for s in self.servers:
            s.daemon_threads = True
            threading.Thread(target=s.serve_forever, daemon=True).start()
        self.loop = asyncio.new_event_loop()
        self.ready = threading.Event()
        self.ws_th = threading.Thread(target=self._ws_thread, daemon=True)
        self.ws_th.start()
        self.ready.wait(5)

    def _ws_thread(self):
        import websockets
        asyncio.set_event_loop(self.loop)
        state = {"st": "disarmed", "thr": 0.0}

        async def handler(ws):
            self.ws_conns += 1
            if self.drop_first_ws and self.ws_conns == 1:
                async def drop():
                    await asyncio.sleep(1.0)
                    await ws.close()
                asyncio.ensure_future(drop())
            async for m in ws:
                self.ws_msgs.append(m)
                if m.startswith("S,"):
                    self.ws_times.append(time.monotonic())
                k = m.split(",")
                if k[0] == "S":
                    state["thr"] = float(k[2])
                    if int(k[1]) % 6 == 0:
                        await ws.send(json.dumps({"st": state["st"], "thr": 0, "wifi": True, "rssi": -45}))
                elif k[0] == "P":
                    await ws.send(json.dumps({"pong": float(k[1])}))
                elif m == "A,1":
                    if state["thr"] <= 0.05:
                        state["st"] = "armed"
                        await ws.send(json.dumps({"st": "armed", "thr": 0, "wifi": True, "rssi": -45}))
                    else:
                        await ws.send(json.dumps({"armfail": "throttle not at bottom"}))
                elif m == "A,0":
                    state["st"] = "disarmed"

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


class ServedPage(unittest.TestCase):
    def run_page(self, models_dir, wait_ms):
        cam = MockCam(models_dir)
        try:
            with sync_playwright() as pw:
                b = launch(pw)
                c = b.new_context(**IPHONE)
                p = c.new_page()
                errs, console = [], []
                p.on("pageerror", lambda e: errs.append(str(e)))
                p.on("console", lambda m: console.append(m.text))
                p.goto("http://127.0.0.1:8080/", wait_until="commit")
                p.wait_for_timeout(wait_ms)
                res = p.evaluate("""({demo: ember.DEMO, mode: ember.Track.mode, msg: document.getElementById('msg').textContent,
                    link: document.getElementById('tLink').textContent, trk: document.getElementById('tTrk').textContent,
                    img: document.getElementById('video').naturalWidth})""")
                p.screenshot(path=f"/tmp/embercam_served_{'models' if models_dir else 'nomodels'}.png")
                b.close()
            t = cam.ws_times
            self.max_gap = max((b - a for a, b in zip(t, t[1:])), default=99)
            return res, list(cam.ws_msgs), errs, console, list(cam.model_hits)
        finally:
            cam.close()
            time.sleep(0.3)

    def test_reconnect_restarts_video(self):
        # Camera drops the WebSocket (reboot, Wi-Fi loss). The page must reconnect, keep
        # sending sticks, and re-request the MJPEG stream (Safari can freeze on the last frame).
        cam = MockCam(None, drop_first_ws=True)
        try:
            with sync_playwright() as pw:
                b = launch(pw)
                p = b.new_context(**IPHONE).new_page()
                errs = []
                p.on("pageerror", lambda e: errs.append(str(e)))
                p.goto("http://127.0.0.1:8080/", wait_until="commit")
                p.wait_for_timeout(4000)
                b.close()
            self.assertEqual(errs, [])
            self.assertGreaterEqual(cam.ws_conns, 2, "page did not reconnect the WebSocket")
            self.assertGreaterEqual(cam.stream_hits, 2, "video stream was not restarted after reconnect")
            self.assertGreater(len([m for m in cam.ws_msgs if m.startswith("S,")]), 60)
        finally:
            cam.close()
            time.sleep(0.3)

    def test_without_models(self):
        res, msgs, errs, _, _ = self.run_page(None, 3000)
        self.assertFalse(res["demo"])
        self.assertIn("Tracking off", res["msg"])
        self.assertEqual(res["mode"], "none")
        self.assertEqual(res["img"], 320, "MJPEG stream not shown")
        self.assertTrue(re.match(r"\d+ ms|link", res["link"]), res["link"])
        st = [m for m in msgs if m.startswith("S,")]
        self.assertGreater(len(st), 40, "stick messages did not reach the WebSocket")
        self.assertLess(self.max_gap, 0.25, f"stick message gap {self.max_gap:.3f} s")
        self.assertEqual(errs, [])

    @unittest.skipUnless(MODELS, "set MODELS=<folder containing models/> to test the real model files")
    def test_with_models(self):
        res, msgs, errs, console, hits = self.run_page(os.path.abspath(MODELS), 45000)
        self.assertIn("/models/tf.min.js", hits)
        self.assertIn("/models/ssdlite_mobilenet_v2/model.json", hits)
        self.assertEqual(res["mode"], "coco", (res, console[-5:]))
        self.assertIn("fps", res["trk"])
        # TF.js runs in a worker: stick messages must keep flowing while it loads and runs
        self.assertLess(self.max_gap, 0.25, f"stick message gap {self.max_gap:.3f} s")
        self.assertEqual(res["msg"], "")
        for m in sticks_msgs([m for m in msgs]):
            self.assertEqual(m, (0.0, 0.0, 0.0, 0.0))
        self.assertTrue({m.split(",")[0] for m in msgs} <= {"S", "P"})
        self.assertEqual(errs, [])
        print(f"\n  detector: {res['trk']}", file=sys.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
