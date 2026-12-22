# Revision G | Fit and current checks

Read [the print test and revised hardware requirements](Print-test.md) before using this sheet.

## Which frame?

[Print the static gauge](print/00-Fit-gauge.stl) before committing to a frame. Use 100% scale in mm, flat, 0.4 mm nozzle, 0.2 mm layers and the profile for your spool. Measure after cooling. The moulded shape, shrinkage and elephant foot matter more than a slicer preview. Use calipers and an actual drawing to cross-check. A printed gauge is not a machining standard.

With the clipped corner at the bottom left, the gauge measures 110 × 48 × 4 mm. The two large openings are shaft reliefs.

| Test | Selection |
|---|---|
| Left cross, 12 mm opposite and 8.49 mm adjacent centres | [Main model](EMBER-297G.solidcraft) and [12 PCD quote file](Frame-12PCD-HOLD.step) |
| Right square, 12 mm adjacent and 16.97 mm opposite | [Alternate model](alternate-square/EMBER-297G-square.solidcraft) and [square quote file](alternate-square/HullG-square.step) |
| Any other result, conflict in lead direction or a protruding central clip | Stop. Do not elongate holes or force screws. |

The [drawing](https://cdn.shopify.com/s/files/1/1126/9610/files/EMAX-ECO-II-2004-Brushless-Motor-dimensions.jpg?v=1642704721) and common 12 × 12 naming are easy to interpret differently. Only one frame variant may be used. Ask for the actual hole positions and wire orientation before purchasing. All four M2 fasteners must locate by hand without preload across a flat base. Check screw depth against the windings. The motor centre relief is Ø5.2. At a 6 mm bolt radius the ligament between relief and mounting hole is 2.25 mm. Confirm the retainer clears and the carbon shop approves.

The lower row at right tests 2.2, 2.4, 2.6 and 2.8 mm holes left to right. Above it are 3.2, 3.4, 3.6 and 3.8 mm. Along the upper edge, the first pair is 56 mm apart and the last pair 30.5 mm. Both pairs run along X. Print the gauge a second time rotated 90° on the bed to check Y. Do not compensate a tight hole by scaling an entire part. Target printed hole centres within ±0.15 mm per axis of nominal, machined centres within ±0.05 mm per axis, and validate paired holes against actual hardware. These are requests for inspection, not guaranteed process capability.

## Fit-build sequence

Use the [A1 print set](A1-Rev-G-fit-only.zip). All eight meshes are flat-oriented. Start with the gauge and one corner. Use four walls and solid thin features for fit trials. Check bridge quality above connector strap slots, clean stringing and reject warped rings. Measure the real part and repeat after clamping. Printed parts are fit prototypes.

| File | Copies | Interface and acceptance check |
|---|---:|---|
| 00 gauge | 1 | Do not attach to a powered motor. |
| 01 battery | 1 | 70 × 159 × 39 mm. Nominal pack leaves 3.25 mm per end inside 87.5 mm stops. Accept a maximum 85 × 44 × 33 mm envelope only after checking strap thickness, balance plug and a 6 mm overhead allowance. Two straps through 4 × 18 mm slots. Route the pair through the 24 mm rear opening. Retain the lower connector housing with a compliant strap through the aft wall. Ensure the strap does not squeeze wires or obstruct disconnect. |
| 02 cover | 1 | Flip about X after printing so fins face down, 14 × 9 mm port forward and 12 × 7 mm aft. 37 mm access between fins, 18 × 10 mm USB gauge space. Check actual USB orientation. |
| 03 bracket + 04 carrier | 1 each | Shared front posts, carrier Ø2.7 M2 holes on 30 mm spacing at Z 47.5. Ø4.5 heads leave about 3.45 mm to the lower board edge. Use rear nuts and insulating pads. Retain both boards independently outside optical paths. |
| 05 guard ring | 4 | Each mounts on three unthreaded 10 mm spacers with through-bolts above the carbon outriggers. Rotation increments 90°. Nominal Ø148 inside and 14 mm tall at Z 14–28. The 129.4 mm prop gives 9.3 mm nominal radial gap. Verify real blades at every angle with power removed. Ring deflection, blade flex, tip runout and the blade's full vertical envelope remain unverified. An open ring cannot contain a broken blade. |
| 06 GPS + 07 bezel | 1 each | Mount on two rear 30 mm posts. 26.5 mm inside width for nominal 25 mm module. 0.75 mm each side before print error. Secure with nonmagnetic retention outside the antenna area. Confirm plug direction, I²C routing and compass interference under load. |

M3 printed through holes are Ø3.8, carbon post holes Ø3.4 and FC frame holes Ø3.3 on a 30.5 mm square. The frame sits between 40 mm lower and 30 mm upper pillars. Use compatible studs and verify engagement at both ends. Front top screws cross a 3 mm bracket plus 3 mm roof. Rear upper posts must clamp through the roof. Allow space for washers and actual screw heads. The Ø10 feet moved 10 mm away from the screw centres, leaving 1.8 mm edge clearance to the modelled Ø6.4 heads.

The FC opening allows 30 mm between the frame and roof. The two loose electronics shelves were replaced by continuous carbon with paired retention slots. Use insulating pads and straps for the receiver and regulator. Check strap tails against battery and wiring. Each 120 mm motor lead must reach its actual pad with slack. The closest corner is about 117 mm from the motor centre. Mock all three phase paths per arm including fan-out, strain relief and lead orientation. Request longer leads where needed. Do not stretch them.

## Electrical and flight limits

At 16 V, [EMAX's 2000 KV / Gemfan SL5125 test sheet](https://cdn.shopify.com/s/files/1/1126/9610/files/EMAX-ECO-II-2004-Brushless-Motor-thrust-test-3.jpg?v=1642704720) reports these static results. Multiplying by four ignores voltage sag, guards, cooling, control transients and avionics.

| Thrust per rotor | Current per motor | Four-motor arithmetic |
|---:|---:|---:|
| 213 gf | 2.8 A | 11.2 A |
| 358 gf | 5.4 A | 21.6 A |
| 445 gf | 7.1 A | 28.4 A |
| 670 gf | 12.5 A | 50.0 A |

A full 4S pack reaches 16.8 V. The 50 A figure is not an upper bound. As a screening target, obtain written confirmation of at least 75 A continuous capacity for the complete shared path and separately check transient limits. This 1.5× allowance over one test point is a design assumption. Revisit it after measuring actual load. The [EC5 device rating](https://my.spektrumrc.com/Products/Default.aspx?ProdID=EFLAEC501) depends on 10 AWG wire and cannot be transferred to an unknown mate, ESC pad or pack. Do not use the previous XT60 lead or an adapter. Do not change a live pack connector yourself. If a factory-matched harness cannot be confirmed, keep the order on hold.

The model reserves 24 × 20 × 44 mm for the mated EC5 and 13 × 7 mm for the main wire pair. Check actual jackets, solder joints, insulated boots, bracket retention, minimum bend radius and hand access. The upper bend allowance is only provisional. Allowance for capacitor is Ø14 × 28 mm with only 1 mm to the roof. Check the real part and lead strain relief. The regulator sits 2 mm from the wire corridor in plan. Keep carbon edges insulated.

**Mass estimate.** 158 g frame at assumed 1.55 g/cm³ + 200 g solid PETG + 66 g bare motors + 177 g pack + 34 g stack + 12 g GPS + about 12 g props + 165–245 g for spacers, fasteners, leads, radio, regulator, sensors and retention gives about 824–904 g. The gauge is excluded. Do not use the CAD material mass of placeholder blocks. At 904 g the static 2:1 design goal is 452 gf per motor. Weigh all four corners, check balance with pack installed and verify performance at operating voltage, including near discharge. Published data alone cannot establish endurance or flight suitability.

**What passed.** SolidCraft reported 121 closed solids and zero overlaps for the primary layout. Both layouts passed interference checks with zero unchecked pairs. Both frame exports have 40 verified hole centres. Every print export is a single watertight solid. A temporary sweep check of each layout used a 67.7 mm outer radius and was rolled back. Run python cad/297G/verify.py with numpy, shapely and trimesh to recheck the export coordinates, print archive, mesh dimensions and ring ID.

**What has not passed yet.** Physical fit, dynamic stiffness, carbon strength, antenna placement, electrical rating, connector temperatures, real CG, motor thrust and endurance, flight configuration and failsafes. Have an experienced builder inspect wiring and insulation with the battery disconnected. Proceed to current-limited electronics checks without propellers only after review. Any powered propeller testing needs a competent operator with a protected test rig. Verify worst-case current, heating, voltage drop, vibration and guarded thrust before any flight decision.
