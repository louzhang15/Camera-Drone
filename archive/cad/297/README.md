> **Archived design.** Use [revision F](../297F/README.md) for current fit tests and purchasing decisions.

# EMBER 297 • Montréal prototype C

[Open the SolidCraft model](EMBER-297C.solidcraft) · [Frame quote file](Hull-B.step) · [Camera carrier](../EMBER.stl) · [Sensor firmware](../../../README.md)

![Forward view](EMBER-297C.png)

[Wiring paths and electronics](Wiring.md) · [Cutaway](Wiring-C.png)

**Revision C is a fit study. Do not machine revision A or mix its parts with C.** The [EMAX drawing](https://cdn.shopify.com/s/files/1/0469/7358/3518/files/2306-2020-10-29-2.jpg?v=1603940970) shows Ø16 across opposing M3 holes. Check actual motor spacing before ordering the frame. Revision A used 16 mm between adjacent holes and is kept for reference only. [Weight and current audit](physics.md) · [A1 fit prints](A1-fit-parts-C.zip)

This replaces the earlier Crazyflie proposal for the combined aircraft. It is a 297 mm diagonal X quad, designed for fit tests. It is neither flight qualified nor fire resistant. No suppression system is included. Keep away from fires and emergency scenes.

## Buy in stages

1. Start with the two sensors, a USB data cable, short STEMMA QT leads and the printed bracket. Prove both views work and the PCB edges, cables and screw heads clear the optics.
2. Check one actual motor, prop, guard set and the FC stack before ordering machining. Confirm the motor drilling and shaft clearance with a drawing or calipers. Compare against the dimensions below. Do not order the discontinued stack without confirmation of the exact version and Canadian stock.
3. Get a frame quote and weigh parts before buying the remaining hardware. Links are product leads, with availability, shipping and taxes to confirm. No orders placed.

| Qty | Equipment chosen | Sourcing and fit |
|---|---|---|
| 1 each | Seeed XIAO ESP32S3 Sense 113991115 and Adafruit 4407 | [DigiKey Canada RGB](https://www.digikey.ca/en/products/detail/seeed-technology-co-ltd/113991115/18724504) and [55° thermal](https://www.digikey.ca/en/products/detail/adafruit-industries-llc/4407/11497500). Check for the Sense camera board and antenna. |
| 4 | EMAX ECO II 2306 **2400 KV** | [Canadian listing](https://brushlessgimbal.ca/Multi-Rotor-Products-Parts/Brushless-Motor/EMAX-ECO-II-2306-4S-2400KV-Brushless-Motor) · [manufacturer](https://shop.emaxmodel.com/collections/23xx/products/emax-eco-ii-series-2306-1700kv-1900kv-2400kv-brushless-motor-for-rc-drone-fpv-racing). Choose 4S version. Model uses Ø28 motor envelope with provisional bell and prop seating heights. |
| 1 set + spare | HQProp 5×4.3×3 V2S | [Rotor Village](https://rotorvillage.ca/hq-5x4-3x3v2s/), two CW and two CCW, 5 mm bore. The three-blade shapes in C illustrate the [HQ hub and diameter](https://www.hqprop.com/hq-freestyle-prop-5x43x3v2s-2cw2ccw-poly-carbonate-p0233.html) with simplified flat silhouettes. They omit actual airfoil, pitch and blade thickness. Orange rings are physical guards. Never print propellers. |
| 1 | SpeedyBee F405 V4 BLS 55A 30×30 stack | [Canadian listing](https://brushlessgimbal.ca/Auto-Pilot-Flight-Controller/F405-V4-55A-ESC3-6SFPV-30mm-Stack-ICM42688P-Flight-Controller), [discontinued by SpeedyBee](https://www.speedybee.com/speedybee-f405-v4-bls-55a-30x30-fc-esc-stack/). Confirm genuine V4, harness, grommets, XT60 lead and capacitor. No silent substitution of a mini stack. |
| 1 in aircraft | CNHL Black V2 1500 mAh 4S XT60 #1501304BK | [Canadian warehouse](https://chinahobbyline.com/collections/ca-warehouse/products/2-packs-cnhl-black-series-v2-0-1500mah-14-8v-4s-130c-lipo-battery-with-xt60-plug). Nominal 80 × 39 × 28 mm, about 164 g. Also obtain a genuine 4S balance charger, correct leads and two 15 mm straps. |
| 1 each | RadioMaster Pocket ELRS and RP1 V2 2.4 GHz | [Transmitter](https://rotorvillage.ca/radiomaster-pocket-transmitter-elrs-charcoal-edition/) and [receiver](https://rotorvillage.ca/radiomaster-rp1-v2-tcxo-expresslrs-2-4ghz-receiver/). Include the correct transmitter cells and antenna retention. |
| 1 | CUAV PW-Link | [ArduPilot guide](https://ardupilot.org/copter/docs/common-cuav-pwlink.html). Allow 37 × 20 × 9 mm plus connector and antenna. Confirm actual module and connector before ordering. |
| 1 | Pololu D24V22F5 regulator | [5 V supply](https://www.pololu.com/product/2858) dedicated to camera electronics. Verify ripple, heat, current and power isolation before connecting. Never put pack voltage on the camera or connect competing USB and external supplies. |
| 1 | 4 mm quasi-isotropic carbon plate | [Montréal fabrication inquiry](https://3drmtech.com/industries/aerospace-drones-uav/). Ask for CNC routing to Hull-B.step, deburring and sealed edges. Request tolerances and laminate details. Nominal 244 mm square envelope. No PETG substitution for flight. |

For Amazon.ca or Temu, compare M3 spacer kits, M2 hardware, nylon washers, 15 mm hook-and-loop straps, rubber pads, wire sleeves and cable ties by actual measured size. Choose traceable sources for propulsion parts, batteries, radio and charger.

## Bambu A1 fit set

Open each STL separately in Bambu Studio at 100% in mm. The exports are already oriented for a flat bed. Use the installed plate, correct PETG preset, 0.4 mm nozzle, 0.20 mm layers, 4 walls and supports off. Check thin sections in the slicer. Mass estimates use fully solid PETG at 1.28 g/cm³. Reweigh each print. Start with just one corner.

| File | Copies | Purpose | Approx. g each |
|---|---:|---|---:|
| [Guard spider](Guard-spider-B.stl) | 4 | Beneath motor pad, one long spoke points diagonally away from frame centre | 7.6 |
| [Guard band](Guard-band.stl) | 4 | Upper ring on three posts | 18.0 |
| [Battery tray](Battery-tray-C.stl) | 1 | Lower deck, stops up | 26.6 |
| [Electronics cover](Electronics-cover-C.stl) | 1 | Vented deck, printed upside down, fins down in assembly | 37.0 |
| [Shelf](Shelf.stl) | 2 | Insulating bridges under RX and regulator | 2.0 |
| [Camera bracket](Camera-bracket.stl) | 1 | L bracket on two front deck fasteners | 9.5 |
| [EMBER stencil plate](../EMBER.stl) | 1 | Upright dual sensor plate | 2.4 |

## Assembly map and hardware

Front is +Y. Measurements in mm. Standoffs are modelled as Ø6 envelopes. Fasteners, solder joints, straps, wires, antennas, capacitor, strain relief and connector exits still need fit checks. Use a props-off mock-up.

- Hull spans Z 0–4. Four motor stations at (±105, ±105), each with a Ø16 bolt circle of four Ø3.3 M3 holes (11.31 adjacent centres) and Ø9 relief. The matching 3 mm spider shares four motor screws per corner. Check the 7 mm grip plus washers against actual thread depth and winding clearance. PETG creep can loosen this joint. Before powered use, provide metal compression stops or independent guard retention and verify clamp load. Never guess screw length.
- Each band uses three 20 mm M3 female spacers, six screws per guard and washers. Use 12 spacers total. The 12 mm band has through holes. Check thread engagement on both ends. Radius 69.6 vs 63.5 gives 6.1 mm static tip clearance. The drawing places the seat at Z 22.6 and the hub top at 29.1. The ring spans Z 20–32. The pitched blade envelope is unknown. Verify the real swept height, tip deflection, runout and guard flex. These open rings cannot contain a broken blade.
- Central pillars are at (±28, ±51). Use four 30 mm upper and four 40 mm lower M3 spacers, coupled through the frame with studs, plus four upper and four lower screws. Allow extra grip through the 3 mm camera foot on the forward pair. Use four rubber feet approximately Ø12 × 8 below the tray with appropriate screw recesses.
- Battery rests on 1 mm foam. Two 15 mm straps loop through paired tray slots at Y ±25. End stops leave 87.5 mm between them. Limit the installed pack to 85 × 44 × 33 before wiring. Check the 6 mm overhead gap for mounting bolts, straps and leads. Remove the lower tray to fit the pack. No sharp hardware against the pack.
- Use stack grommets and four M3 screws on the 30.5 square. Board holes are Ø4 for grommets, frame holes Ø3.3. Keep carbon insulated. Secure shelves across front and rear cutouts on their ledges, with positive retention for electronics. Check access to USB and cooling. PW-Link sits aft on the roof. Secure the coax and antenna outside carbon shadow and prop paths.
- Two M2 through screws, washers and locking nuts secure the carrier through its outer lower slots to the bracket. Check head clearance to the boards. Retain each board independently before any flight. The original adhesive layout is bench-only. The two sensors are forward looking. Check horizon, image rotation and field overlap with a target.

## Local iPhone controller prototype

Use the USB-powered ESP32-S3 Sense and Safari. Join Ember-Bench with the password in the serial monitor and open http://192.168.4.1/ without internet. Turn the phone sideways. The colour snapshots sit between yaw/lift and roll/pitch inputs. Scroll down for thermal frames and pattern training. Try both sticks, release, switch tabs and disconnect Wi-Fi while watching the serial log. The bench input monitor clears its values after 450 ms of silence. The web page does not arm, send MAVLink or drive motors. Its snapshot latency and dropout behaviour are unqualified for piloting. A real wireless control bridge needs independent link-loss handling, pilot takeover and simulator and hardware validation. See [ArduPilot input](https://ardupilot.org/dev/docs/mavlink-rcinput.html) and [GCS failsafe](https://ardupilot.org/copter/docs/gcs-failsafe.html).

## Future flight system

PW-Link and Android are optional alternatives. Neither is needed for the iPhone bench page. The model retains space and mass for the module.

Use [ArduCopter's exact board target](https://ardupilot.org/copter/docs/common-speedybeef4-v3.html) and independent ELRS control on UART2. Reserve UART3 for PW-Link MAVLink2, following the module guide. Confirm UART mapping and signal voltage on the specific revision. Android QGroundControl is the proposed phone ground station. [Virtual sticks](https://docs.qgroundcontrol.com/master/en/qgc-user-guide/setup_view/joystick.html) require a reliable link. Keep an independent physical pilot control and test [RC takeover](https://ardupilot.org/dev/docs/mavlink-rcinput.html), link loss, low battery and disarm with props removed. No phone flight software has been configured or flight tested. No GPS, position hold or autonomous rescue assumed.

The camera hotspot and PW-Link can both default to 192.168.4.1. Use the phone on the telemetry network and the laptop on Ember-Bench. Test 2.4 GHz coexistence with ELRS before use. The laptop performs RGB recognition. The ESP32 learns a static thermal pattern only. Neither identifies people reliably in smoke. Use the [bench instructions](../../../README.md) for USB tests.

## Verification and release limits

SolidCraft checked 87 closed bodies including local cable spaces, zero modelled overlaps, zero unchecked pairs. All four guard and motor patterns and deck holes matched design coordinates. A temporary 12 → 13 mm Band parameter test rebuilt the ring and rolled back to 12. Revision C replaces the B tray and cover only. Keep the B guard spiders and B hull. Both updated print meshes are single watertight solids. The CAD contains simplified equipment envelopes. Manufacturing variation, prop shape, actual power draw, real mounting hardware and loaded behaviour are unresolved.

Planning mass is about 109 g carbon at an assumed 1.55 g/cm³, 181 g solid PETG, 121 g motors before leads, 164 g pack, 34 g stack and 15 g props. That is about 624 g before fasteners, radio, sensors, cables, pads and power hardware. Budget 800–900 g provisionally. Reweigh and check CG. At 900 g a 2:1 static thrust design goal requires 450 gf per motor. The EMAX test chart covers a matching nominal prop size. The V2S revision, guard and complete battery system still need a matched test. Confirm on a protected test rig with competent supervision. Verify thermal limits, voltage sag, vibration and structural strength before considering flight.

In Canada this is over 250 g. Review [registration and marking](https://tc.canada.ca/en/aviation/drone-safety/registering-your-drone), [pilot certification](https://tc.canada.ca/en/aviation/drone-safety/drone-pilot-licensing/getting-drone-pilot-certificate) and [site restrictions](https://tc.canada.ca/en/aviation/drone-safety/learn-rules-you-fly-your-drone/where-fly-your-drone) before outdoor use. Check Montréal airspace and local launch rules for the exact location. Stay away from emergency response sites.
