# EmberK end to end: the real page flying the simulator

**Result.** 12 of 12 checks passed on 28 Dec 2026. Written by `sim/e2e.py`; run `make e2e` to repeat it.

Chain: `page.html` in headless Chromium at iPhone size, WebSocket text, `bridge.h`, MAVLink, ArduCopter SITL. Every command came from a touch on the page.

Simulation only. The ESP32, `EmberK.ino`, Wi-Fi, the camera and iPhone Safari took no part.

| Check | Result | Measured |
|---|---|---|
| Page shows the flight controller's battery and mode | pass | battery '16.4 V' '4.10 V/cell  100%  0.0 A', mode 'STAB', link '20 ms' |
| ALT HOLD tap and a 0.8 s hold on ARM arm the drone | pass | page sent ['M,2', 'A,1'], armed 0.06 s after the hold, button showed ARMED 0.19 s later |
| Throttle stick up climbs, middle holds height | pass | height 3.3 m, climb -0.01 m/s |
| Right stick right rolls right, up pitches the nose down, left stick right yaws right | pass | roll +11.2 deg, pitch -11.7 deg, heading +74 deg in 1.5 s |
| LAND tap lands; ALT HOLD with the throttle at the bottom is refused and the page says why | pass | Land after 0.06 s, page shows 'set the throttle to the middle first' |
| ALT HOLD with the throttle at the middle flies on | pass | AltHold after 0.02 s, height 2.4 m |
| Flight timer counts while armed | pass | timer shows '0:20' |
| Pocket switch locks the phone out; the page shows it and the throttle hint; a matched throttle takes over | pass | badge after 0.36 s, hint 'Throttle: phone 1175, Pocket 1500. Raise yours to take over', phone back 0.38 s after matching |
| Page hidden: Land. Page back on the same socket: banner, and it steers the landing again | pass | Land 0.50 s after hiding, control back 0.18 s after showing, banner first 'SIGNAL LOST, LANDING. Throttle to the middle, then tap a mode' then 'SIGNAL LOST, LANDING. Throttle to the middle, then tap a mode', roll +10.9 deg |
| Socket closed in flight: Land. The page reconnects as a new phone, sends no command, and needs a matched throttle that moves | pass | Land within 0.03 s of the close, reconnect after 0.99 s, commands sent by itself [], hint 'Throttle: phone 1485, Pocket 1800. Raise yours to take over', matched but untouched for 1.5 s: Pocket keeps it, control 0.10 s after a small move |
| Lands and disarms from the LAND button; a 0.6 s hold on KILL stops the motors | pass | landed after 10.37 s, motors stopped 0.88 s after the finger went down |
| No script error on the page during the whole flight | pass | errors [], flight timer '0:00' |
