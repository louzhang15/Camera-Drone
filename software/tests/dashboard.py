"""Run from the software folder with Playwright and Edge installed."""
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from threading import Event, Thread
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge")
    page = browser.new_page(viewport={"width": 375, "height": 810})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    html = Path("dashboard.html").resolve()
    page.goto(html.as_uri())
    expect(page.locator("#hi")).to_contain_text("°C")
    assert page.evaluate("document.body.scrollWidth<=375")
    requests = []
    sticks = []
    fail = False
    photo = page.screenshot(type="jpeg")
    data = {"id": 5, "label": 1, "counts": [3, 4], "t": [24.5]*768}
    def handle(route):
        path = route.request.url.split("test/")[1]
        if path == "":
            route.fulfill(path=html)
        elif path == "camera.jpg" and photo:
            route.fulfill(body=photo, content_type="image/jpeg")
        elif path == "thermal" and data:
            route.fulfill(json=data)
        elif path.startswith("sticks?") and route.request.method == "POST":
            sticks.append(path)
            route.fulfill(status=503 if fail else 200)
        elif path.startswith("teach?") and route.request.method == "POST":
            requests.append(path)
            route.fulfill(body="Learned")
        else:
            route.fulfill(status=503)
    page.route("http://ember.test/**", handle)
    page.goto("http://ember.test/")
    expect(page.locator("#result")).to_contain_text("warm")
    page.click("#a")
    expect(page.locator("#note")).to_contain_text("Saved")
    assert requests == ["teach?class=0&id=5"]
    page.set_viewport_size({"width": 844, "height": 390})
    expect(page.locator("#cs")).to_have_text("JPEG received")
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    assert page.evaluate("document.querySelector('#cam').getContext('2d').getImageData(10,10,1,1).data[3] === 255")
    page.click('[aria-controls="thermal"]')
    expect(page.locator("#thermal")).to_be_visible()
    expect(page.locator("#color")).to_be_hidden()
    # An unchanged sequence number is stale even if HTTP requests succeed.
    expect(page.locator("#ts")).to_contain_text("Stale")
    expect(page.locator("#a")).to_be_disabled()
    data["id"] = 6
    expect(page.locator("#ts")).to_have_text("Frame 6")
    expect(page.locator("#a")).to_be_enabled()
    page.click('[aria-controls="color"]')
    photo = None
    expect(page.locator("#cs")).to_contain_text("Stale")
    assert page.evaluate("document.querySelector('#cam').getContext('2d').getImageData(10,10,1,1).data[3] === 0")
    data.clear()
    expect(page.locator("#a")).to_be_disabled()
    expect(page.locator("#result")).to_have_text("Unknown")
    page.locator("#left").scroll_into_view_if_needed()
    box = page.locator("#left").bounding_box()
    page.mouse.move(box["x"] + box["width"]*.9, box["y"] + box["height"]*.5)
    page.mouse.down()
    expect(page.locator("#link")).to_have_text("Received")
    assert "yaw=100" in sticks[-1]
    page.mouse.up()
    expect(page.locator("#link")).to_have_text("Released")
    assert sticks[-1] == "sticks?yaw=0&lift=0&roll=0&pitch=0"
    page.mouse.down()
    expect(page.locator("#link")).to_have_text("Received")
    fail = True
    expect(page.locator("#link")).to_contain_text("Link lost")
    expect(page.locator("#lval")).to_have_text("0 / 0")
    page.mouse.up()
    assert not errors, errors

    # Exercise a real TCP connection, including a peer that stops replying.
    jpeg = page.screenshot(type="jpeg")
    stalled = Event()
    resume = Event()
    posts = []
    class Bench(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, content, mime):
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.end_headers()
            self.wfile.write(content)

        def do_GET(self):
            if self.path == "/":
                self.reply(html.read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/thermal":
                self.reply(json.dumps(dict(id=17,label=0,counts=[3,3],t=[21]*768)).encode(), "application/json")
            elif self.path == "/camera.jpg":
                if stalled.is_set():
                    resume.wait(4)
                    return
                self.reply(jpeg, "image/jpeg")
            else:
                self.send_error(404)

        def do_POST(self):
            posts.append(self.path)
            if stalled.is_set():
                resume.wait(4)
                return
            self.reply(b"Received", "text/plain")

    with ThreadingHTTPServer(("127.0.0.1", 0), Bench) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        phone = browser.new_page(viewport={"width":844,"height":390},has_touch=True,is_mobile=True)
        phone.on("pageerror", lambda e: errors.append(str(e)))
        phone.add_init_script("AbortSignal.timeout=undefined; window.createImageBitmap=undefined")
        phone.goto(f"http://127.0.0.1:{server.server_port}/")
        expect(phone.locator("#cs")).to_have_text("JPEG received")
        phone.get_by_role("button", name="Thermal", exact=True).tap()
        expect(phone.locator("#ir")).to_be_visible()
        expect(phone.locator("#ts")).to_have_text("Frame 17")
        left, center, right = [phone.locator("#"+i).bounding_box() for i in ("left","ir","right")]
        assert left["x"]+left["width"] < center["x"] < center["x"]+center["width"] < right["x"]
        expect(phone.locator("#ts")).to_contain_text("Stale")
        expect(phone.locator("#a")).to_be_disabled()
        phone.get_by_role("button", name="Color", exact=True).tap()
        expect(phone.locator("#cam")).to_be_visible()
        cdp = phone.context.new_cdp_session(phone)
        pts = [dict(id=i,x=b["x"]+.8*b["width"],y=b["y"]+.2*b["height"]) for i,b in enumerate([left,right])]
        cdp.send("Input.dispatchTouchEvent",dict(type="touchStart",touchPoints=pts))
        expect(phone.locator(".pad.active")).to_have_count(2)
        expect(phone.locator("#link")).to_have_text("Received")
        stalled.set()
        expect(phone.locator("#link")).to_contain_text("Link lost",timeout=1200)
        expect(phone.locator(".pad.active")).to_have_count(0)
        expect(phone.locator("#cs")).to_contain_text("Stale")
        stalled.clear()
        resume.set()
        count = len(posts)
        expect(phone.locator("#cs")).to_have_text("JPEG received")
        assert len(posts)==count
        cdp.send("Input.dispatchTouchEvent",dict(type="touchEnd",touchPoints=[]))
        phone.close()
        server.shutdown()
    assert not errors, errors
    browser.close()
    print("Mobile preview, simulated feed, training and dropout passed")
