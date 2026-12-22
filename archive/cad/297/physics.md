# EMBER 297 mass and propulsion audit

**Hold propulsion purchases and powered propeller tests.** The paper estimate supports a fit prototype. The battery, leads, connector, ESC, cooling and guarded propulsion system still need a joint current and thermal review. Keep propellers off during assembly and electronics checks.

## Provisional mass

This estimate is based on revision B. The revision C tray and cover save about 4.7 g of solid PETG. Retain the original estimate as a planning allowance until the harness and hardware are weighed. Wire clearance blocks in CAD do not represent actual component masses.

The [assembly guide](README.md) gives the starting geometry and parts. Values below are planning allowances in grams. Weigh each complete subsystem once, including supplied leads and fasteners, to avoid double counting.

| Group | Basis | g |
|---|---|---:|
| Base | Carbon 109 + solid PETG 186 + bare motors 121 + pack 164 + stack 34 + props 15 | 629 |
| Aluminum spacers | 12 × 20 + 4 × 30 + 4 × 40 = 520 mm. Approximate Ø6/Ø3 tube at 0.00270 g/mm³ | 30 |
| Steel M3 screws | 16 motor + 24 guard + 8 deck + 4 stack, assumed average 1.04 g each | 54 |
| Other hardware | Studs, nuts, washers, M2 hardware and grommets | 20 |
| Electronics | Thermal 3.5 + [RP1 including antenna](https://rotorvillage.ca/radiomaster-rp1-v2-tcxo-expresslrs-2-4ghz-receiver/) 2.2 + estimated Sense 6, PW-Link 9 and regulator 3 | 24 |
| Wiring | Motor leads, XT60 pigtail, capacitor, solder, signal wires and insulation | 43 |
| Retention | Straps, pads, rubber feet and cable retention | 20 |
| **Total** | **Rounded estimates** | **820** |

For scale, 12 motor leads of 145 mm each with 0.518 mm² copper would contain about 8.1 g of copper before insulation. Actual gauges and lengths are unconfirmed. Substituting brass at 8.5 g/cm³ in the same spacer geometry adds about 64 g. Use 800–900 g for initial sizing only. Weigh the assembled aircraft and confirm balance with the pack secured.

## Thrust and electrical load

At 820 g with equal loading, each motor needs 205 gram-force (gf) to hover and 410 gf for a 2:1 static thrust goal. At 900 g those figures rise to 225 and 450 gf.

[EMAX ECO II 2306 2400 KV test chart](https://cdn.shopify.com/s/files/1/0469/7358/3518/files/6-ECOII2306-2400KV_16.8V_V1.0_-01.jpg?v=1602852122), fifth table, HQ 5×4.3×3 at 16.8 V. The propeller revision is unspecified. The last column simply multiplies one test motor by four and excludes avionics.

| Thrust per motor (gf) | Current per motor (A) | Four motors (A) |
|---:|---:|---:|
| 300 | 4.2 | 16.8 |
| 500 | 8.1 | 32.4 |
| 700 | 12.9 | 51.6 |
| 1,410 | 32.4 | 129.6 |

The 2:1 goal falls between the first two rows. Hover falls below the first row, so these points cannot establish hover current or flight time. Guard interference, actual V2S blades, battery sag, air temperature and motor variation can change the result. At the highest listed point the arithmetic demand is about 2.18 kW across four motors. Treat this as a warning for the shared power path, not a sustained rating or a predicted operating point.

## Before releasing the design

- Obtain continuous and transient limits for every part of the shared power path. Check the pack, mating XT60 pair, wire gauge and length, solder joints, distribution traces and ESC under expected cooling. A battery C label or single-channel ESC rating alone cannot clear the assembly. Resolve any mismatch by redesign before testing.
- Verify the 6.1 mm radial tip gap and vertical clearance with the hub at Z 22.6–29.1 and band at Z 20–32 against actual mounting height, runout and deflection. Provide hard compression stops or independent guard retention to prevent PETG creep from relaxing motor screws. Resolve vibration and arm twist with the outboard guard mass.
- An 85 mm pack leaves 1.25 mm per end when centered between 87.5 mm stops. Confirm lead exits, strap and fastener clearance without loading the cells.
- After electrical and mechanical review, have a competent operator validate the exact guarded combination on a protected thrust stand. Record loaded voltage, thrust, current, temperatures and vibration across the intended operating range. Verify simultaneous load capability and failsafes before considering flight. This audit grants no flight or fire-scene clearance.


## Sensitivity to mass, balance and guard flex

At 820 g and 105 mm motor offsets, a 10 mm forward CG error raises front hover load to about 225 gf per front motor and lowers the rear pair to about 185 gf each, ignoring roll offset. This follows from the fore-aft moment balance. Measure actual CG with everything installed. Keep adjustment available since pack travel is very limited.

As a stiffness illustration, one 6.4 × 3 mm PETG spoke has a vertical bending second moment of 14.4 mm⁴. For a 60 mm free cantilever, a hypothetical 1 N tip load and assumed 1.5–2.0 GPa modulus give 2.5–3.3 mm vertical displacement using FL³/(3EI). This demonstrates sensitivity only. The three connected supports, joint rotation, actual filament properties and dynamic loads are unknown. Vertical deflection changes guard coverage. It is distinct from lateral loss of the 6.1 mm radial gap. Measure both. A static interference check cannot validate either under power.
