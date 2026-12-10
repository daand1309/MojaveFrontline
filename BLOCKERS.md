# BLOCKERS

## B-01 — No Fallout: New Vegas installation (OPEN)
Impact: cannot run GECK, cannot test in-game, cannot read `FalloutNV.esm`.
Needed: a Windows (or Wine+FNV) machine with FNV 1.4.0.525, GECK, xNVSE, JIP LN.
Workaround: build the reference kernel + authoring specs; user validates via a harness .esp.

## B-02 — No vision-capable model registered (OPEN)
Impact: no screenshot/GECK visual QA. Blocks the directive's vision workflow entirely.
Needed: register a vision model, or accept text-only QA.

## B-03 — ESM data unavailable (OPEN)
Impact: cell ownership, ECZN owners, patrol markers, REPU form IDs unknown.
Needed: FNVEdit export of FACT/ECZN/REFR/REPU for the Mojave worldspace.
Workaround: dataset seeded from wiki + decomp; marked `PROVISIONAL` in the data files.
