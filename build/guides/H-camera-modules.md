# EMBER 297H | Removable thermal camera

**Keep the colour camera installed.** The [light assembly](../../archive/cad/297H/Hlight.solidcraft) uses one XIAO ESP32S3 Sense. Add the [thermal module](../../archive/cad/297H/Hdual.solidcraft) with two screws and one 4-pin STEMMA QT plug. This change applies to the G primary frame. The camera parts do not depend on motor drilling. Both full models use the provisional 12 mm PCD frame. Keep the [aircraft order on hold](../../archive/cad/297G/Checks.md).

| Colour only | Colour and thermal |
|---|---|
| ![Colour](../../archive/cad/297H/Hlight.png) | ![Dual](../../archive/cad/297H/Hdual.png) |
| [Rear cable parking](../../archive/cad/297H/Hlight-back.png) | [Rear wire route](../../archive/cad/297H/Hdual-back.png) |

Blue plate holds the colour camera. Orange plate carries the thermal board. Yellow shapes reserve room for the removable lead and plug, copper for power, dark blue for antenna coax and translucent blue for a USB service plug. These are keep-out volumes. The large USB block is removable and excluded from airborne mass.

[Pre-order weight and lift review](../../archive/cad/297H/balance/README.md) · [Interactive balance calculator](../../archive/cad/297H/balance/calculator.html)

## Print only these replacements

Use 03H and 04H instead of G parts 03 and 04. Add 08H for thermal. Keep the other G parts. Do not drill the old bracket by hand to match. The carrier plates print flat. The common bracket prints base down. Reslice at 100% with your own PETG profile. Estimates use A1, 0.4 mm nozzle, textured PEI, 0.20 mm standard, four walls, 40% gyroid and no supports.

| Editable project | PETG | Time |
|---|---:|---:|
| [03H common bracket](../../archive/cad/297H/Bambu/03H-Bracket.3mf) | 7.06 g | 38 min |
| [04H colour plate](../../archive/cad/297H/Bambu/04H-Colour.3mf) | 1.44 g | 11 min |
| [08H thermal plate](../../archive/cad/297H/Bambu/08H-Thermal.3mf) | 1.94 g | 12 min |

Removing 08H also removes the thermal sensor, four spacers, four board fasteners and two bracket fasteners. Measure the complete mass and lateral balance of both modes separately. The colour lens stays 22 mm off the aircraft centreline. There is no claim of a 2 g complete camera system.

## Build and inspect without propellers

1. Start with the [G fit gauge](../../archive/cad/297G/Bambu/00-Fit-gauge.3mf). Let the prints cool. Inspect all roofs, slots and holes. Each plate uses two M2 × 8 through screws with heads up to Ø4.5 × 2 and rear nuts up to Ø4.9 × 2. Use four sets total for dual mode. Outer centres are 30 mm apart, inner centres 18 mm apart and 3 mm lower. Ø2.7 plate holes mate to nominal Ø2.3 outer and Ø2.5 inner bracket holes. Check both screws slide freely together. Reject interference, play after tightening or inadequate locking engagement.
2. Facing the lenses, put the [Sense](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/) on your right, USB outboard. Fit its antenna before installing it. Use two 3 × 9 mm insulating supports, 6 mm tall, only on confirmed component-free surfaces. Secure with two narrow nonconductive bands through the four 3.5 × 2.4 mm slots. Trial size 2.5 × 1.1 mm. Keep locks away from the lens, ribbon, pads, USB and board connectors. The 10 × 15 rear window is a coax access opening. Check your specific U.FL location and actual lead bend by hand. Do not bend against the socket or compress the camera stack. If parts touch, stop and revise the supports.
3. On the left, attach the [Adafruit 4407](https://www.adafruit.com/product/4407) to 08H with four insulating Ø4 × 6 mm spacers, nominal Ø2.3 bores, and four M2 × 12 screws. Model assumes front heads Ø4 × 1.6, nuts Ø4.7 × 2 behind and 2 mm board thickness. Verify thread projection, pad clearance and locking on the actual board. The [Adafruit PCB drawing](https://github.com/adafruit/Adafruit-MLX90640-PCB) gives Ø2.5 drilled holes on 20.32 × 12.70 mm centres. The nominal PCB is 25.4 × 17.78 mm. Check the assembled 25.7 mm envelope too. Keep the reverse-side sockets clear. The 6 mm offset reserves 3.8 mm for the plug and leaves 2.2 mm behind it.
4. From the Sense, use a flexible 4-wire JST SH 1 mm STEMMA QT pigtail to the **inner** thermal socket. Match signal labels at both ends. Sense 3V3 to VIN, GND to GND, D4 to SDA and D5 to SCL. Do not rely on insulation colour. Secure a service loop to the colour side with slack for removal and parking. Route power behind the bracket through the centre. The CAD blocks end at board-edge allowances. Match solder tails to actual pad locations. Check continuity, polarity and strain relief before USB bench power. The full regulator run, antenna radiator placement and flight harness are unverified.

## Switching modes

1. Remove props and disconnect the battery and USB before either change. Support the aircraft and the thermal plate.
2. Grip the plug housing, never the wires. Unplug toward the centre, clear the lead and fit an insulating cap. Secure the capped end behind the top of the colour plate with a removable strap through the rear window and over the top edge. Confirm it cannot move into the propellers. The model reserves 8 × 5.5 × 8 mm there. Measure your cap and strain relief.
3. Remove only the two low screws and rear nuts on the thermal side. Slide 08H forward along the viewing direction. Leave the four board screws, colour plate and common bracket alone. Store both loose hardware sets off the drone.
4. Reverse the steps for dual mode. Seat the plug last, then recheck wires, fastening, balance and optics. The [existing firmware](../../software/Ember/Ember.ino) probes the thermal sensor at startup. Restart on USB after each change. In colour mode an unavailable thermal feed is expected. In dual mode confirm both feeds update in [the bench page](../../README.md). No hot swapping.

## Verification and limits

SolidCraft reported zero overlapping and zero unchecked pairs in both modes, with 133 closed bodies in colour mode and 161 in dual mode. The count includes service volumes. The [mesh and clearance test](../../archive/cad/297H/verify.py) checks actual exported openings, tie lanes, a 6 mm plug pull, 25 mm USB withdrawal, straight 6 mm tool envelopes and a 40 mm module removal stroke after disconnecting and parking the flexible lead. It uses axis-aligned bounds from these revisions. Regenerate the JSON if the geometry changes. Nominal USB envelope is 23.5 × 7 × 11 mm. Tool handles, flex, plug latches, tie locks and actual cable bend radii still need hand checks.

Run python cad/297H/verify.py with trimesh, NumPy and Shapely. [Slice results](../../archive/cad/297H/Slice-results.csv) are from three reopened A1 projects. The [slicer audit](../../archive/cad/297H/check_slices.py) uses the same procedure as the [G print test](../../archive/cad/297G/Print-test.md) with SciPy. No print job, physical fit, powered test or flight was performed. Confirm all fasteners and repeat a gentle unpowered pull and shake check with real hardware in both modes. Keep the assembly on the bench pending physical validation.

