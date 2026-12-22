# EMBER H • pre-order lift review

**Hold the full aircraft order.** Published static thrust supports the motor choice on paper. No guarded test or physical weighing has been done. The two camera modes share the same airframe, 4S pack, RGB hardware and thermal lead. This estimate replaces the general G lump sum for these H layouts.

[Interactive calculator](calculator.html) · [Itemized masses and positions](masses.csv) · [Motor loads and sensitivity](results.csv)

| Mode | Estimated grams | Horizontal CG | Hover gf at FL / FR / RL / RR | 2× target per motor |
|---|---:|---|---|---:|
| Colour | 817 | 0.40 mm left, 4.66 aft | 196 / 194 / 214 / 212 | 428 gf |
| Dual | 824 | 0.20 mm left, 4.02 aft | 199 / 198 / 214 / 214 | 429 gf |
| Colour, high masses | 948 | 0.51 mm left, 5.18 aft | 226 / 224 / 250 / 248 | 500 gf |
| Dual, high masses | 959 | 0.26 mm left, 4.37 aft | 230 / 229 / 250 / 249 | 501 gf |

View from above with cameras forward. CG is measured from the midpoint between motor axes. The CAD origin has Z at the bottom of the carbon plate. Nominal vertical CG is about 4–5 mm above that plane. Values below 1 mm show arithmetic changes only. Position uncertainty can readily exceed them.

## Mass and placement

SolidCraft gave 101,960 mm³ for the carbon plate. At assumed 1.55 g/cm³ that is 158 g. Modelled steel guard assemblies approximate 42 g from volume, including nuts and washers. Printed guards are 91.52 g in total plus 6.22 g for nominal aluminium spacers. Keep all four fitted for this assessment. Slicer figures include job allowances and use solid centroids for infilled parts. See the [G slices](../../297G/Slice-results.csv) and [H replacements](../Slice-results.csv). The test gauge, superseded camera pieces, display rotor masses and USB service volume are excluded.

The 177 g pack includes leads in this budget. 12 g is assigned to the rear cable and plug. The separate device-side cable and plug carry an 18 g allowance. Weigh these first. The main tray centroid sits 34.67 mm aft even though the pack is centred. The thermal addition is 3.50 g board, 1.94 g print and 2 g hardware allowance. The 1.5 g lead changes position. The low and high cases vary assumed masses together at fixed positions. They are stress cases, not confidence limits. Extra equipment, asymmetric wiring, actual fasteners, density and fit can move the result outside these cases.

Moving the 165 g pack body forward alone would require about 23 mm for colour or 20 mm for dual to centre the estimate. Nominal stops at ±43.75 mm and an 81 mm pack leave just 3.25 mm each way before tolerances. Using that entire forward gap would leave approximately 4.0 or 3.4 mm aft. Do not override stops, tension leads or add dead weight to compensate. Confirm actual balance before changing the tray. A small static offset produces the motor load differences shown above.

## Thrust and decision

The [EMAX test sheet](https://cdn.shopify.com/s/files/1/1126/9610/files/EMAX-ECO-II-2004-Brushless-Motor-thrust-test-3.jpg?v=1642704720) gives 670 gf at 12.5 A for one ECO II 2004 **2000 KV** with the Gemfan SL5125 three-blade at **16 V**. Four equal test points sum to 2,680 gf and 50 A before electronics. The 1,130 gf row uses 24 V. Neither 50 A nor 670 gf is a guaranteed operating limit on 4S. Verify both the full-charge 16.8 V electrical demands and the intended lowest loaded voltage. See [ArduPilot on battery sag](https://ardupilot.org/copter/docs/setting-up-for-tuning.html).

For the X quad at (±105, ±105) mm, solve level static force and moment balance assuming matched counterrotating pairs with equal torque per thrust. Each motor needs M/4 × (1 + sx X/105 + sy Y/105) gf for mass M in grams. Signs follow the motor quadrant. This assumes matched rotors, no wind or acceleration and no extra torque demand. Divide the weakest available thrust by the highest hover demand. The 2× target is an engineering screen, not a flight certification. A hypothetical 25% loss gives 502.5 gf, just 2.01× in the heavy dual case. A 35% loss gives 435.5 gf, about 1.74×. Neither percentage predicts real guard or voltage losses.

1. Request a guarded thrust/current curve or a qualified protected stand test of one exact motor, manufactured prop, ESC and guard over the operating voltage range. Record loaded voltage, stable thrust, current, temperatures, vibration and clearances. Use the weakest repeatable result. The high case needs at least 501 gf per motor for 2× at the assumed positions. Treat single-motor testing as preliminary and confirm installed performance separately. Do not use an unrestrained aircraft for thrust testing.
2. Keep the [frame pattern, fastener and power path checks](../../297G/Checks.md) open. The discontinued controller stack and any substitutions require rechecking. Do not size the harness from the battery C label.
3. For both modes use four equal-height tared scales simultaneously under the actual feet at X ±28 and Y ±41 mm. Battery secured and disconnected, no props, no external wires pulling. Enter readings and separately weighed removed prop hardware in the calculator. Repeat after rotating the scales to check for bias. If contact positions differ, the calculator's scale method is invalid. Repeat the decision with the measured masses and thrust.

## Reproduce

Run python balance.py in this directory with Python 3 to regenerate results.csv. Keep the mass columns ordered low ≤ estimate ≤ high. The script checks total force, both moments and zero yaw, then sums each part's contributions independently. The HTML contains a snapshot of the design cases and accepts actual readings separately.

Component references include [EMAX](https://shop.emax-usa.com/collections/20xx/products/eco-ii-2004-brushless-motor-choose-kv), [Gemfan](https://www.gemfanhobby.com/sl-5125-pc-3-blade.html), [SpeedyBee](https://www.speedybee.com/speedybee-f405-v4-bls-55a-30x30-fc-esc-stack/), [DXF](https://dxfpower.com/collections/fpv150c/products/dxf-4s-14-8v-1550mah-150c-lipo-multi-connector-ph2-0-jst-xt30-xt60-ec5-fpv-drone-battery), [Foxeer](https://rotorvillage.ca/foxeer-m10-q250-v2-gps/), [Pololu](https://www.pololu.com/product/2858), [Adafruit](https://www.adafruit.com/product/4407) and [Seeed](https://files.seeedstudio.com/wiki/XIAO/Seeed_Studio_XIAO_ESP32-S3_Series_Datasheet-26.11.3.pdf#page=74).
