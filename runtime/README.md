# Runtime probe (passed in game 2026-12-10)

Proves two assumptions before the kernel is ported: JIP's Script Runner compiles and runs our text scripts, and
a `_MF` aux variable survives save/load.

Needs xNVSE and JIP LN NVSE. Besides the console line, the probe appends to `mf_probe.log` in the game folder.

1. Copy `runtime/Data/NVSE/plugins/scripts/ln_mf_probe.txt` to the same path in the game copy.
2. Start with `nvse_loader.exe`, load a save, open the console: expect `[MF] probe load count 1`.
3. Save, quit, restart, load that save: expect `2`. Load a save made before step 2: expect `1`.
4. If nothing prints, check `jip_ln_nvse.log` for `[SCRIPT RUNNER]` errors.

## Timer probe (`ln_mf_tick.txt`, passed in game 2026-12-10)
Load a save, wait 24 in-game hours (T key, somewhere safe and out of dialogue), then stand around for a few
seconds. `mf_tick.log` should show `timer registered` and four `tick` lines. Wait again: the numbers continue.
After a save, restart and load, they continue from the saved count and nothing is repeated.
