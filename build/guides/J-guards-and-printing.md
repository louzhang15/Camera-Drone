# EMBER 297J | Replaceable reinforced guards

**Keep the full aircraft order on hold.** Check one motor, its hub and a guarded thrust sample before buying four sets or paying for carbon. No physical printing, impact test, power-up or flight took place.

[Dual SolidCraft assembly](../../archive/cad/297J/Jdual.solidcraft) · [Colour only](../../archive/cad/297J/Jlight.solidcraft) · [Motor fit](Motor-fit.md) · [Electrical selection](../../archive/cad/297J/Electrical.md) · [Balance calculator](../../archive/cad/297J/balance/calculator.html)

![Reinforced ring and motor](../../archive/cad/297J/Jdual-rim.png)

## Printing and spares

Use [05J](../../archive/cad/297J/Bambu/05J-Ring.3mf) in place of 05I on all four arms. All other aircraft print geometries carry over from I. The new [09J key](../../archive/cad/297J/Bambu/09J-Fit-key.3mf) and [00 gauge](../../archive/cad/297J/Bambu/00-Fit-gauge.3mf) are measuring aids, never flight parts. Print one sample first. If it passes, print the remaining three and one matching spare. Each ring is a single PETG print. Keep the same three fasteners, 10 mm spacers and carbon supports per ring. No motor wire passes through a ring. Rotating the identical part by quarter turns covers all four arms.

| Ring version | Bambu estimate | Four rings | Ideal in-plane second moment between bosses |
|---|---:|---:|---:|
| Original full wall | 22.88 g | 91.52 g | 18.23 mm⁴ |
| I lightweight | 19.38 g | 77.52 g | 11.57 mm⁴ |
| J reinforced | 21.22 g | 84.88 g | 19.08 mm⁴ |

Both exposed edges gain a 1.25 mm outward flange with a 0.6 mm land and 1.4 mm taper. A 1.8 mm nominal middle wall limits added mass. All three bosses retain full height with Ø3.82 mm bores. Static minimum tip clearance on the STL is 9.29 mm. The enlarged sweep retains about 6.29 mm at the lips. Dynamic deflection can consume this.

For the same material the ideal section stiffness rises 65% from I. The smaller elastic section modulus rises only 12% (7.98 to 8.91 mm³) and remains below the original 14.58 mm³. This is a simple uniform beam comparison. It does not predict fracture, buckling, attachment loads, print defects or crash energy. For frequent impacts, test the original full wall alongside J. Neither contains blade fragments. Keep a spare of the tested design and inspect the carbon spokes, threads and spacers after any strike.

## Fit, replacement and rejection

1. Use the A1 0.4 mm nozzle, 0.20 mm layers, Generic PETG, four walls, 40% gyroid, textured PEI. Reslice for your spool. [05J](../../archive/cad/297J/Bambu/05J-Ring.3mf) takes about 57 minutes, 09J about 34 minutes. Each plate contains one part. All aircraft prints for dual mode total 167.82 g and about 8 h 58 min, excluding gauges and spares.
2. Power off. Disconnect and remove the battery and propellers. Remove the three nuts, washers, bolts and spacers for just the damaged ring. Replace cracked, stretched, stripped or loose hardware. Fit the replacement without pinching leads. Retain the previous nominal 29 mm grip, M3 × 35 bolts, washers and locking nuts. Verify nut engagement and avoid crushing PETG. Do not glue a broken guard for flight.
3. Test with a stationary 129.4 mm disc and a 135.4 mm clearance template on an unpowered fixture. Compare J and the original guard at equal measured radial loads at each midspan. Measure installed runout, deflection and residual set. Reject intrusion into the clearance envelope, permanent set, looseness, cracks, whitening or layer separation. A representative guarded test by a competent operator is still required. Keep fingers away from any powered setup.
4. Follow [camera mounting and swaps](../../archive/cad/297H/README.md) and [I battery positioning](../../archive/cad/297I/README.md). For current masses and motor loads use J data only.

## Procurement and verification

Record supplier responses and actual measurements in the [fit record](../../archive/cad/297J/Fit-record.csv). The printed key locates patterns only. Calipers and the mating parts take precedence over a tight printed gauge.

* [Motor fit](Motor-fit.md) covers the two mounting interpretations, the T-mount pairs and provisional screw engagement. [Electrical selection](../../archive/cad/297J/Electrical.md) covers the specific controller, trigger for a redesign, USB isolation, receiver and battery. The [existing supplier questions](../../archive/cad/297G/Supplier.md) remain open.
* [Mass inputs](../../archive/cad/297J/balance/masses.csv) include 16.6 g per bare motor, 1 g additional harness allowance and all four new rings. [Calculated loads](../../archive/cad/297J/balance/results.csv) estimate 812 g colour and 819 g dual, with horizontal offset 0.53 and 0.32 mm respectively. The 954 g high case needs about 480 gf per motor at the 2× design target. The [EMAX chart](https://cdn.shopify.com/s/files/1/1126/9610/files/EMAX-ECO-II-2004-Brushless-Motor-thrust-test-3.jpg?v=1642704720) shows 670 gf at 16 V. No guarded low-voltage result is available. A hypothetical 35% loss would put the heavy case below target. Verify using actual masses and the weakest tested motor.
* SolidCraft checked the two assemblies and the final guard-to-assembly pairs. The enlarged radius 67.7 mm sweeps cover Z 14–29 outside R12.5. Temporary probes were rolled back. These checks cannot determine screw thread depth or cable bend compliance. The motor cylinders and hub illustrate interfaces only.
* [Slice record](../../archive/cad/297J/Slice-results.csv) reports all ten Bambu projects. All 70 guard layers were sampled at 1,440 angles around the expected inner track. Mid-wall samples outside the bosses had at least four tracks. The mesh test checks the flange bores across seven heights, guard clearances, battery, camera withdrawal and all 14 gauge apertures.
* Reproduce with python verify.py, python motor_checks.py and python balance/balance.py from this directory. Use Python 3 with NumPy, Shapely and trimesh. For check_slices.py use SciPy and the parent folder of the Bambu proof outputs as described in [the G procedure](../../archive/cad/297G/Print-test.md). The balance calculator uses the published snapshot plus an optional four-scale mode. Rerun the measurements after any change to hardware or guards.

The ESP32 controls remain bench-only. The generic flight simulation from I does not validate these changes or fire response.
