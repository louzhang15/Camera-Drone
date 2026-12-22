# Motor fit • Revision J

The [EMAX dimensional drawing](https://cdn.shopify.com/s/files/1/1126/9610/files/EMAX-ECO-II-2004-Brushless-Motor-dimensions.jpg?v=1642704721) shows two 12 mm dimensions across opposite base holes. The table also calls the pattern 12 × 12. Those descriptions can be misread. Use the following decision table and an unpowered fit check before ordering carbon. Do not drill both patterns on the same flight plate.

| Actual motor underside | Candidate |
|---|---|
| Four M2, opposite 12.00 mm, adjacent 8.49 mm | J assembly and [primary 4 mm plate](../../archive/cad/297G/Frame-12PCD-HOLD.step), dimensions in mm. |
| Four M2, adjacent 12.00 mm, opposite 16.97 mm | [Alternate only](../../archive/cad/297G/alternate-square/HullG-square.step). Stop and recheck motor wire direction, frame and fasteners. J checks assume the primary plate. |
| Other result or uncertain | Hold machining. Get the actual motor manufacturer's drawing for the lot. |

## What was modelled

Four 24.7 mm motor envelopes at X/Y ±105 mm, with a 14.7 mm stack above the frame, Ø1.5 × 4.5 shafts and a 5.5 mm [Gemfan SL5125 hub](https://www.gemfanhobby.com/sl-5125-pc-3-blade.html). Use factory propellers, two of each hand, with the correct 1.5 mm insert if needed. The 1 mm shaft setback from the hub face is intentional in this model. It does not establish retention. The rotor outlines are display envelopes only.

J adds sixteen motor base screw shanks with Ø3.9 × 2 mm heads, eight hub screw shanks and matching simplified pockets. Nominal M2 × 6 through a flat 4 mm plate and M2 × 7.5 through the assumed flat 5.5 mm hub each project 2 mm. These are **test candidates**. Modelled pockets have no threads and are not evidence of available thread depth. Washers increase grip. A counterbore reduces grip and can drive the same screw too far.

| Supplied length under head | Projection through 4 mm | Projection through 5.5 mm |
|---|---:|---:|
| 6 mm | 2.0 | 0.5 |
| 7.5 mm | 3.5 | 2.0 |
| 8.5 mm | 4.5 | 3.0 |

## Dry assembly

Use the [09J fit key](../../archive/cad/297J/Bambu/09J-Fit-key.3mf) on the bench before cutting the plate. At 100% it measures 86 × 32 × 4 mm. With the single edge notch at the bottom towards the right, the left cluster is 12 mm across opposite holes, the centre cluster is 12 mm between adjacent holes. Both have a Ø5.2 centre relief. On the far right, the lower pair is 5 mm apart and the upper pair is 6 mm apart. Compare with the prop adapter off the motor using smooth pins and calipers. Do not run a motor on this key. Check gauge dimensions with calipers. Printed PETG is not a machining standard or a flight motor mount. Seat the unpowered motor flat. Check the underside shaft retainer against Ø5.2 clearance, wire exit down the arm, bolt heads, and access to the screws. All four screws should start without sideways preload. Confirm winding and rotor clearance with no power and props removed. Obtain the allowed engagement range and tightening specification from the motor supplier. Never tighten a screw to find a winding or a blind-hole bottom. Reject protrusion, rubbing or a rocking base.

The top drawing has opposed 5 and 6 mm M2 pairs at right angles. The J display uses the 5 mm pair. Measure the real hub and adapter centre spacing, seated thickness under the screw heads and fit before selecting the actual pair. If 6 mm, use only the matching pair with the insert and confirm all clearances again. Do not force or slot a propeller. The shaft service screw and washer are not substitute prop hardware.
