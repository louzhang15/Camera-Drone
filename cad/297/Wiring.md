# EMBER 297C • Electronics and wire clearance

[Assembly](EMBER-297C.solidcraft) · [Print set](A1-fit-parts-C.zip) · [Shopping list](README.md) · [Load review](physics.md)

![Revision C with cover hidden](Wiring-C.png)

Orange paths show motor and battery wire allowances. Translucent green paths reserve signal wiring space. Light blue blocks reserve USB access from either side. The copper cylinder represents the capacitor allowance. The roof, camera assembly, optional telemetry module and prop silhouettes are hidden for this view. These blocks test local clearance. They do not define connector pinouts, simulate cable bending or prove end-to-end routing.

## Electrical groups

| Group | Connections and limits |
|---|---|
| Propulsion | 4S pack → XT60 → SpeedyBee 55 A 4-in-1 ESC. Each motor has three phase leads. Fit the specified 35 V 1000 µF low-ESR capacitor at the ESC supply pads per the [SpeedyBee V4 manual](https://store-fhxxhuiq8q.mybigcommerce.com/product_images/img_SpeedyBee_F405_V4_Stack/SpeedyBee_F405_V4_Stack_Manual_EN.pdf). Confirm polarity and insulation. The shared current path is still under review. |
| Flight | SpeedyBee F405 V4 above the ESC, connected by the supplied matching 8-pin harness. Verify pin order and board orientation before power. The controller handles stabilization. Route the harness around the board edge. The small envelope between boards is a spacing check only. |
| Pilot | RadioMaster Pocket ELRS → RP1 V2 → FC [UART2](https://ardupilot.org/copter/docs/common-speedybeef4-v3.html). Receiver TX goes to R2 and RX to T2 for CRSF. Check the actual 5 V and ground pads. Keep antennas away from props, high-current wiring and carbon shielding. Antenna mounts remain unresolved. |
| Cameras | XIAO ESP32S3 Sense with its camera and Wi-Fi antenna. Adafruit 4407 uses XIAO 3V3 to VIN, GND to GND, D4 to SDA and D5 to SCL. Keep the four conductors short on the carrier. Use USB alone for the first bench tests. |
| Camera supply | Reserve a dedicated Pololu D24V22F5 regulated 5 V supply from the pack for the payload. Verify its transients, cooling, cable drop, board input and USB isolation before integrating. No direct pack voltage to XIAO. |
| Optional telemetry | CUAV PW-Link on UART3 for a separate ground station. Leave it out for the iPhone bench prototype. The ESP32 itself serves Safari. Its sticks currently report to USB serial, with no flight command link to the autopilot. |

## Physical checks before ordering or cutting

- **Arm runs.** Each straight orange section is about 98 × 8 × 4 mm above its arm. There is 7 mm between the arm and lower cover fins. The motor centre to the closest ESC corner is 116.8 mm. The [motor drawing](https://cdn.shopify.com/s/files/1/0469/7358/3518/files/2306-2020-10-29-2.jpg?v=1603940970) lists 120 mm leads. Depending on lead exit and pad choice, this may be short. Mock all 12 phase runs with string from actual wire exits to pads, allowing flex, strain relief and fan-out. Plan for longer factory leads if necessary. Avoid stretching leads or dragging them over exposed carbon. Secure the bundles to the arms and check the spinning motor bells remain clear.
- **Pack.** Face the pack leads aft. The new 24 mm opening between two stops clears the 18 mm-wide exit allowance. Two 3.5 × 6 mm chamfered slots accept a narrow tie for a protective sleeve. Keep the two battery straps. The tie should never pinch insulation. Secure and insulate the unused balance plug separately. Only 1.25 mm free length per end remains with the largest assumed battery. Check the exit side before buying.
- **Power.** A 9 × 6 mm passage alongside the regulator, two bend spaces and an 18 × 14 × 32 mm mated XT60 allowance are provisional. The kit lists a 70 mm power lead. Check both plug halves, boots, pull access, actual wire radius and clearance from the ground. The lower bend envelope ends 10 mm above the nominal skid plane. The connector still needs positive retention. The model reserves Ø14 × 28 mm for the capacitor, with 1 mm to the cover and 1 mm to the regulator. Measure the actual can, insulated leads and retention before accepting it.
- **Access.** Removing the centre side fins gives 37 mm between the remaining fins on each side. The blue test boxes allow 18 mm wide × 10 mm high plugs. Check actual FC port position and attach USB with the cover off if needed. Do not leave a USB cable sticking toward the rotor during operation.
- **Roof.** The front 14 × 9 mm opening passes camera power. The rear 12 × 7 mm opening is for optional telemetry. Both have chamfered corners. Use abrasion protection and route unterminated wires if plug shells are larger. The top carrier centre window allows small sensor wires above the bracket. The front loom must stay out of both lenses.
- **Verification.** 87 closed model bodies, zero static overlaps and no unchecked pairs in the SolidCraft interference test. Both changed STLs are single watertight solids. Hardware, jackets, cable routing between the illustrated spaces, vibration, connector latches, loads and cooling need props-off physical validation. No airworthiness claim.
