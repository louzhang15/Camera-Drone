# EMBER 297I | Lighter guards and forward battery tray

**Pre-order decision — hold the flight hardware.** The lighter rings preserve static clearances. The thinner section needs physical deflection and durability tests. No printer or aircraft was operated. The models use the provisional 12 mm bolt-circle frame. Confirm the selected motors before fabrication.

[Colour model](../../archive/cad/297I/Ilight.solidcraft) · [Dual model](../../archive/cad/297I/Idual.solidcraft) · [Underside](../../archive/cad/297I/Idual-bottom.png) · [Balance calculator](../../archive/cad/297I/balance/calculator.html) · [Mass budget](../../archive/cad/297I/balance/masses.csv) · [Results](../../archive/cad/297I/balance/results.csv) · [Slicing record](../../archive/cad/297I/Slice-results.csv)

![Revision I](../../archive/cad/297I/Idual.png)

## Changes from H

| Configuration | Mass H → I | Horizontal offset H → I | I fore-aft | I lateral | Busiest motor at hover |
|---|---:|---:|---:|---:|---:|
| Colour | 816.63 → 803.11 g | 4.67 → 0.55 mm | 0.37 mm aft | 0.41 mm left | 202.3 gf |
| Dual | 824.07 → 810.55 g | 4.02 → 0.31 mm | 0.24 mm forward | 0.20 mm left | 203.5 gf |

These are predictions. The decimal places show the calculation, not achievable assembly precision. Camera orientation and component list are unchanged. Individual printed guard estimates fall from 22.88 to 19.38 g. The tray grows from 35.25 to 35.73 g. Net reduction is 13.52 g. The primary improvement is mass placement. With the same high component assumptions the busiest motor now needs about 238 gf at hover.

The new tray moves the pack and pad forward 19.5 mm. The original mounting holes stay at X ±28, Y ±51 mm. Stops at Y −24.25 and +63.25 leave 87.5 mm inside. For the assumed 81 mm pack, there is nominally 3.25 mm adjustment each way before padding. The 85 mm maximum envelope leaves only 1.25 mm each way. Try the centred pack first. Use measured trim only and secure both ends. The two 15 mm straps go at Y −3 and +25 through 4 × 18 mm slots. Allow for the real buckle outside the clamping path. The largest assumed pack has 6 mm overhead to the frame. The pass-through for the rear lead now reserves 18 × 12 mm over 45.5 mm of length. Confirm the extra 19.5 mm reach, lead exit, strain relief, wire bends, plug and balance connector before purchase. Never stretch the battery harness.

[Original component sources and method](../../archive/cad/297H/balance/README.md) apply with the revised masses here. Pack body is estimated at 165 g. Its 12 g tail now has assumed Y −65 and straps/pad Y +13. Substituting the H tail estimate of −70 shifts CG about 0.075 mm aft. Use the calculator with four tared level scales at the unchanged feet, pack disconnected and secured, props removed. Enter the separate mass of the removed prop assemblies. Rerun in each mode. The calculator presets use the supplied results. Use balance/balance.py for a changed CSV.

## Print and inspect

Use only this folder's [nine Bambu projects](../../archive/cad/297I/Bambu) or [STLs](../../archive/cad/297I/print) for the current set. Start with [00 gauge](../../archive/cad/297I/Bambu/00-Fit-gauge.3mf), [01I tray](../../archive/cad/297I/Bambu/01I-Battery.3mf) and **one** [05I guard](../../archive/cad/297I/Bambu/05I-Ring.3mf). Mount a guard at each corner by quarter turns. Follow the [H modular camera guide](../../archive/cad/297H/README.md) for 03H, 04H and optional 08H. Keep the G electronics cover, GPS deck and bezel supplied here. Reference the [G hardware guide](../../archive/cad/297G/Print-test.md) only for the unchanged fasteners and GPS. Dual mode uses 160.46 g and 8 h 40 min by Studio estimates, excluding gauge and retries. A1, Generic PETG, textured PEI, 0.4 nozzle, 0.2 layers, four walls, 40% gyroid and no supports. Confirm actual material settings and reslice.

1. Fit the tray with a dummy pack, poles, pads and both straps. Check actual contact under each foot, check that the straps do not rub or pull diagonally and ensure there is no pack motion. Measure printed slots and stop distances after cooling. Check the lead route with a mock cable. Do not press-fit a cell.
2. Compare the new ring with the [original full wall](../../archive/cad/297G/Bambu/05-Ring.3mf) on the same unpowered fixture with three 10 mm spacers. Check roundness after tightening. The 14 mm height, Ø148 lips and three Ø3.8 bosses' bores remain. Two 2 mm high full-width edges taper over 1 mm each into an 8 mm high, 1.8 mm nominal wall. The narrowest sampled mesh wall was 1.78 mm.
3. With no propellers installed, compare inward displacement under equal measured side loads at each midpoint between bosses. Measure clearance against a stationary 129.4 mm diameter template, including assembly tolerances and runout. Record load, displacement and residual set. Reject cracks, creep, loose fasteners or intrusion into the enlarged 135.4 mm sweep. Passing this static comparison cannot qualify a guard for impact, vibration or dynamic blade flex. If stiffness is insufficient revert all four guards together and add 14 g to the mass estimate. Do not mix versions in flight.
4. A uniform-material section calculation between bosses gives a second moment for in-plane bending of 11.57 versus 18.23 mm⁴, about 63.5% of the earlier value. Actual printed stiffness, impact strength and vibration remain unknown. Neither ring contains a broken propeller.

## Retest and purchase gates

Both native assemblies have zero open solids and zero reported overlaps or unchecked pairs (133 and 161 bodies). Separate temporary checks added eight strap segments and replaced display blades with four annular envelopes of radius 12.5–67.7 mm at Z 14–29 mm. Zero overlaps and zero unchecked pairs in each mode. The probes are absent from the saved files. They exclude buckles and bends. Mesh tip clearance at the lips is about 9.29 mm.

All nine projects reopened and sliced with no plate warnings. All 70 guard layers were sampled around the inner edge every 0.25°. Mid-height radial samples away from mounts have at least four paths. The largest sampled nearest-path distance from the expected inner track was 0.126 mm. This checks toolpaths only. Run verify.py and compare.py here. Run check_slices.py with the proof folder described in the G guide. The captured JSON envelopes correspond only to the delivered models.

Firmware compiled for XIAO ESP32S3 Sense. Browser switching, release, simulated data loss, thermal learner and laptop sample image tests passed. [Generic autopilot retest](../../software/tests/sitl-retest-I.md) returned and disarmed from Guided and Loiter with matched settings. A logging-related pre-arm refusal cleared on retry. This does not model the new aircraft or verify a phone flight link. Phone sticks remain bench-only.

The [EMAX 16 V test](https://cdn.shopify.com/s/files/1/1126/9610/files/EMAX-ECO-II-2004-Brushless-Motor-thrust-test-3.jpg?v=1642704720) gives 670 gf per ECO II 2004 2000 KV using SL5125. The nominal 2× screen needs 405 and 407 gf per motor. Allow at least **476 gf per motor** as a rounded screening target at the high masses (933 and 944 g) and assumed positions. At hypothetical losses of 25% and 35%, the heavier dual case gives 2.12× and 1.83×. Validate with qualified, protected testing at lowest intended loaded voltage, then check 16.8 V current, wiring and temperatures. Recheck measured mass and motor loads before deciding. Keep [motor pattern, prop retention, discontinued stack and power checks](../../archive/cad/297G/Checks.md) open and obtain [supplier confirmations](../../archive/cad/297G/Supplier.md). Never fly near an emergency or use the sensors for rescue decisions.
