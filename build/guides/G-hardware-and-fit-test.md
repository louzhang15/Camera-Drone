# A1 print and fit test • EMBER 297G

**Start with [00-Fit-gauge.3mf](../../archive/cad/297G/Bambu/00-Fit-gauge.3mf).** It is a static measuring aid. Keep motors disconnected and propellers removed. No physical print has been run. The project files contain geometry and editable settings, with no embedded G-code or print command.

## Bambu Studio settings used

Bambu Studio 02.09.01.70 on Windows reopened and sliced each project separately. A1, 0.4 mm nozzle, textured PEI, Generic PETG, 0.20 mm Standard, four walls, 40% gyroid, supports off, brim off, zero XY hole compensation. Slicer temperature settings were 255 °C nozzle and 80 °C plate. Confirm your actual spool and build plate in Studio and reslice before printing. If you use a different plate, nozzle, filament or profile, treat these estimates as provisional.

| Project | Copies | Layers each | PETG each | Time each |
|---|---:|---:|---:|---:|
| [00 Fit gauge](../../archive/cad/297G/Bambu/00-Fit-gauge.3mf) | 1 for testing | 20 | 17.88 g | 54 min |
| [01 Battery tray](../../archive/cad/297G/Bambu/01-Battery.3mf) | 1 | 195 | 35.25 g | 1 h 50 min |
| [02 Electronics cover](../../archive/cad/297G/Bambu/02-Cover.3mf) | 1 | 130 | 29.00 g | 1 h 31 min |
| [03 Camera bracket](../../archive/cad/297G/Bambu/03-Bracket.3mf) | 1 | 105 | 7.10 g | 38 min |
| [04 Camera plate](../../archive/cad/297G/Bambu/04-Camera.3mf) | 1 | 7 | 2.29 g | 15 min |
| [05 Guard ring](../../archive/cad/297G/Bambu/05-Ring.3mf) | 4 | 70 | 22.88 g | 59 min |
| [06 GPS deck](../../archive/cad/297G/Bambu/06-GPS.3mf) | 1 | 35 | 5.21 g | 24 min |
| [07 GPS bezel](../../archive/cad/297G/Bambu/07-Bezel.3mf) | 1 | 58 | 2.56 g | 22 min |

The ten aircraft prints total **172.93 g and 8 h 56 min**. With one gauge, plan on **190.81 g and 9 h 50 min** before retries. These are slicer estimates, including per-job overhead. The fully solid CAD volume estimate is 200 g for the aircraft prints alone. Weigh installed parts rather than using either estimate as a measured mass.

## Test sequence

1. Allow the gauge to cool flat. With the clipped corner at lower left, check 110 × 48 × 4 mm, then the 56 and 30.5 mm centre distances along the upper edge. For equal diameter holes measure outside span minus the measured diameter. Print a second gauge rotated 90° to compare Y axis scaling. Record actuals in [Fit-record.csv](../../archive/cad/297G/Fit-record.csv). A fit on one axis does not certify the other.
2. Compare the two motor patterns using a dimensioned drawing or unpowered motor sample. Follow [Checks.md](../../archive/cad/297G/Checks.md). Verify actual fit of M2 and M3 fasteners without forcing, tapping or pulling holes into alignment. Evaluate diameter error separately from pitch. Do not apply a global scale or a guessed shrink factor.
3. Print one bracket and carrier. The horizontal bracket bores now have relieved roofs to reduce unsupported spans. Check that M2 screws insert freely, the faces meet flush, and the PCB underside is clear. A head above Ø4.5 mm or a large front washer can foul the stencil. Check both lenses and plugs with real boards attached.
4. Print one guard. Measure the opening in several directions and check flatness on a flat reference surface. Dry-fit with a frame sample or hole template. Recheck roundness after fastening. Do not print the other three until this passes. Increasing infill does not establish impact strength.
5. Inspect the battery wall slots for sag or fused strands. The EC5 wall was widened from 40 to 44 mm, with two 4 × 6 mm passages. The inside slot edges now leave 2 mm beside the 24 mm connector envelope. Start with a slim nonconductive strap at most 4 mm wide and 1 mm thick. Confirm actual threading, insulation clearance and hand access. Aft regulator tie tails stay above the carbon and away from the pack lead exit. The GPS strap slots moved outward, leaving 2.25 mm between slot and side wall. Keep the antenna face clear.
6. Check post lengths, accessible threads, connector sizes, prop clearances and actual wire reach with power disconnected. Use a dummy pack first. Never use a battery as a press fit. A bowed tray, pinched wires, unsupported plug, loose motor base or guard that can reach the propeller means stop and revise.

## Guard mounting hardware

Use one through-bolt per guard mounting point. The old opposing-screw arrangement could bottom out inside a 10 mm threaded spacer.

- Twelve fully threaded M3 × 35 bolts overall, three per ring, nominal Ø5.5 × 3 mm head. Fit from the top.
- Twelve unthreaded aluminum spacers, 10 mm long, Ø6 outside, Ø3.4 bore. Use a washer on each outside clamping face, nominal Ø7 × 0.5 mm, 24 total.
- Twelve M3 locking nuts under the frame. The CAD envelope allows nominal Ø6.4 across corners × 4 mm high. Check your hardware and tool access.
- Nominal grip is 0.5 + 14 + 10 + 4 + 0.5 = 29 mm. A 35 mm bolt leaves 6 mm for nut and exposed thread. With the assumed 4 mm nut, projection is 2 mm. Measure actual thicknesses and confirm full locking engagement. Do not crush the PETG or rely on printed plastic to maintain motor bolt preload. Recheck for creep. The bolt geometry represents occupied space, without helical threads or a simulated torque test.

## Camera and navigation fit

Face the lenses and read the stencil. Thermal goes on your left and Sense on your right. Lace the carrier through the four exposed lower windows before installing boards. Each nominal 4.2 × 2.20 mm opening was checked with a straight 3 × 1.1 mm probe. The fifth probe passed through the centre window below the reserved feed. Use narrower flexible ties and protect PCB edges. Verify bends, plugs, tie locks and actual component positions. Never tighten against the sensor package, flex cable, antenna or lens. The camera loom now runs centrally to clear the M2 × 8 screw ends. The model allows Ø4.5 × 2 heads and Ø4.9 × 2 rear nut envelopes. Check thread engagement and use positive locking.

Print the bezel face-down with both pillars up. Trial-fit it over an inert 25 × 25 × 8 mm block on a 1 mm pad. The four stops give 0.75 mm nominal room per edge. The 22.5 mm opening leaves 1.25 mm nominal overlap and a 0.5 mm vertical gap. Verify the actual antenna, component heights and exposed PCB rim before using compliant insulating corner pads. Reject any pressure on the ceramic or components and any motion after fastening. The two Ø3.8 bores line up with 3.5 × 6 deck slots. Centre them before tightening. A Ø9 washer spans the slot, with nominal 1.5 mm overlap at each end. Check nut access, locking and clearance to wiring. Nylon creep and vibration remain untested.

## What the tests cover

Revision G contains 121 closed bodies in the main layout. Both motor-pattern variants returned zero overlaps and zero unchecked pairs. The two assemblies also cleared four temporary annular sweep volumes spanning radius 12.5–67.7 mm and Z 14–29 mm. That tests an extra 3 mm radially beyond the nominal tip, outside the motor bell. It does not simulate flex, the hub, loose leads or a crash. Guard mesh clearance is 9.29 mm nominal.

Each of the eight editable 3MF files was reopened in Bambu Studio and sliced with no plate warnings. All expected layers contained extrusion moves. Forty-two round openings across the eight designs were sampled on layer 3. The nearest toolpath centre lines were 0.199–0.210 mm outside their nominal bore radii. This is consistent with perimeter placement. It does not measure finished bore diameter, deposited line width, adhesion, shrinkage, stringing or actual tolerances.

[Slice-results.csv](../../archive/cad/297G/Slice-results.csv) contains project hashes and individual results. Run python verify.py to verify both STEP patterns and the STL archive. For a fresh slicer audit, place Bambu CLI result.json and plate_1.gcode from each resliced 3MF into a separate proof-<project stem> folder and run python check_slices.py with their parent folder as the argument. The checks use NumPy, SciPy, trimesh and Shapely.

Firmware compiled for XIAO ESP32S3 Sense. Browser preview, simulated thermal feed, stick release, dropout, synthetic learner and laptop sample-photo checks passed. No physical iPhone, sensor, aircraft or printer test was performed. The touch controls log bench inputs only. Use the [pre-order review](../../archive/cad/297G/README.md) for the unresolved hardware and power checks.
