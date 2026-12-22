# EMBER 297G | Pre-order review

**Order decision — keep the propulsion parts and carbon frame on hold.** The electronics bench kit and PETG gauge can be tested independently. Revisions A–F are archived concepts. Do not mix their print files, battery arrangements or motor hardware with G.

[SolidCraft model](EMBER-297G.solidcraft) · [Fit prints](A1-Rev-G-fit-only.zip) · [Fit and electrical checks](Checks.md) · [Supplier questions](Supplier.md) · [Navigation](Navigation.md)

![Assembled model](EMBER-297G.png)

**[Start with the A1 fit test](Print-test.md)** · [Open the gauge in Bambu Studio](Bambu/00-Fit-gauge.3mf) · [Slicer results](Slice-results.csv)

The [simulator report](../../../software/tests/sitl-report.md) covers generic autopilot behaviour. Use an independent radio for any eventual flight. The phone page is a bench instrument.

## Shopping list for Montréal

A link identifies a candidate. Confirm current stock, Canadian delivery and exact revision before payment. No purchase or supplier contact has been made.

| Buy for USB bench tests | Qty | What to check |
|---|---:|---|
| [Seeed XIAO ESP32S3 Sense 113991115](https://www.digikey.ca/en/products/detail/seeed-technology-co-ltd/113991115/18724504) | 1 | Sense camera expansion board and external antenna included. No tall headers. |
| [Adafruit MLX90640 4407](https://www.digikey.ca/en/products/detail/adafruit-industries-llc/4407/11497500) | 1 | 55° × 35° narrow field, 32 × 24 thermal readings. Bench pattern learning only. |
| USB-C data cable, short 4-wire STEMMA QT pigtail, insulating pads | 1 set | Verify wire labels. Use the existing A1 and PETG for the [gauge](print/00-Fit-gauge.stl). |

| Hold until confirmed | Qty | Candidate and decision |
|---|---:|---|
| Motors | 4 | [EMAX ECO II 2004 **2000 KV**](https://shop.emax-usa.com/collections/20xx/products/eco-ii-2004-brushless-motor-choose-kv). Confirm drawing, drilling, bolt depths, lead reach and exact variant. Supersedes 2306. |
| Propellers | 2 CW + 2 CCW, plus spares | [Gemfan SL5125 tri-blade](https://www.gemfanhobby.com/sl-5125-pc-3-blade.html), 129.4 mm diameter, 1.5 mm T-mount, 5.5 mm hub. Confirm retainer pitch, adapters and screw lengths. Discard the old M5 prop selection. Do not fabricate flight props from the display shapes. |
| Controller and ESC | 1 matched set | [SpeedyBee F405 V4 BLS 55 A](https://brushlessgimbal.ca/Auto-Pilot-Flight-Controller/F405-V4-55A-ESC3-6SFPV-30mm-Stack-ICM42688P-Flight-Controller). [Discontinued](https://www.speedybee.com/speedybee-f405-v4-bls-55a-30x30-fc-esc-stack/). Require the exact V4 30.5 mm kit, grommets, 8-pin SH harness and 35 V 1000 µF capacitor. If unavailable, recheck CAD and firmware before any substitution. |
| Battery | 1 installed | [DXF 4S 1550 mAh 150C EC5](https://dxfpower.com/collections/fpv150c/products/dxf-4s-14-8v-1550mah-150c-lipo-multi-connector-ph2-0-jst-xt30-xt60-ec5-fpv-drone-battery), nominal 81 × 38 × 31 mm, 177 g. Listing has multiple connector options and pack quantities. Confirm factory EC5, lead gauge, current data and Canadian shipping. No reliance on C label. |
| Main lead and charging | 1 set | [E-flite EFLAEC501 device end](https://my.spektrumrc.com/Products/Default.aspx?ProdID=EFLAEC501) with correctly specified high-current harness. Qualified builder to verify pad fit, mechanical strain relief, plug ratings and polarity. No XT60 adapter. Obtain matched 4S balance charger, correct EC5 charge lead and exact balance plug. |
| Radio | 1 pair | [RadioMaster Pocket ELRS](https://rotorvillage.ca/radiomaster-pocket-transmitter-elrs-charcoal-edition/) and [RP1 V2 2.4 GHz](https://rotorvillage.ca/radiomaster-rp1-v2-tcxo-expresslrs-2-4ghz-receiver/), transmitter cells, compatible firmware and receiver antenna mount. Keep physical pilot takeover. |
| Camera regulator | 1 | [Pololu D24V22F5](https://www.pololu.com/product/2858). Check voltage transients, 5 V rail under Wi-Fi peaks, cooling, cable length, mounting and USB isolation. |
| Outdoor navigation | 1 | [Foxeer M10-Q250 V2 GPS and IST8310](https://rotorvillage.ca/foxeer-m10-q250-v2-gps/), 25 × 25 × 8 mm, 12 g. The PW-Link is omitted. Confirm six-wire harness and orientation. |
| Main plate | 1 | Ask a [Montréal composite fabricator](https://3drmtech.com/industries/aerospace-drones-uav/) for a quote only. A single 4 mm quasi-isotropic carbon sheet includes the motor pads and guard arms. Envelope about 334 mm square. Have the shop review tool radii, strength, seal exposed edges and inspect the laminate. No flight loads through printed motor supports. |
| Hardware | 1 set | 12 × 10 mm unthreaded guard spacers (Ø6 outside, Ø3.4 bore), 12 M3 × 35 fully threaded bolts, 24 washers and 12 locking nuts, four 30 mm upper, four 40 mm lower and two 30 mm GPS spacers, all nominal Ø6 aluminum. Four Ø10 × 8 rubber feet. Two 15 mm battery straps and 1 mm pad. Insulating board pads, cable sleeves, compliant retention and tie-downs. For the camera, trial-fit two M2 × 8 screws and matching nuts. For the GPS, trial-fit two nonmagnetic M3 × 22 nylon screws with Ø9 × 1 washers underneath and matching locking nuts. Check retention and compass behaviour before selection. Select actual screws only after checking all grip stacks and thread depths. |

## Wiring

The cutaway below is from E for wiring reference only. Use G for mechanical dimensions.

![Wire and connector allowances](Wiring-E.png)

Amber is reserved for power, teal for signals, pale blue for USB access, dark blue for the EC5 mating space and copper for the capacitor. Illustrative blocks cover local constraints only. Solder fillets, insulation, exact cable bends, antenna locations and connector latches are unresolved.

- Use the [V4 hardware manual](https://store-fhxxhuiq8q.mybigcommerce.com/product_images/img_SpeedyBee_F405_V4_Stack/SpeedyBee_F405_V4_Stack_Manual_EN.pdf) for the supplied ESC harness and capacitor polarity. Match both connector pinouts before applying power. Four brushless motors use three phases each. Insulate everything against conductive carbon.
- Keep the RP1 on UART2 and the GPS on UART6. The compass uses the FC I²C bus. Use the manufacturer's correct 5 V and ground pads. Confirm actual signal voltage and connector order. Budget all loads against the shared FC 5 V limit of 3 A.
- Use only USB for bench vision tests. XIAO 3V3 → thermal VIN, GND → GND, D4 → SDA, D5 → SCL. The camera I²C bus is independent of the flight controller. Use separate regulated camera power for eventual airborne operation. Never apply battery voltage directly to the XIAO.
- The iPhone connects to Ember-Bench in Safari for colour snapshots, thermal values and stick checks. Stick messages go to the serial monitor only. Recognition of colour images runs on a laptop. The camera has no authority to command a flight or decide a room is clear.

**No operation at a fire or emergency scene.** The design lacks thermal protection, certified sensing, propulsion qualification and fire suppression.
