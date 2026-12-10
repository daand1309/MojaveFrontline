# xNVSE / JIP LN capability audit (T-001)

2026-12-10. Read from source, not run in game. xNVSE `dfb7928` (header 6.4.9), JIP LN `5a30ac4` (57.30).
The GECK wiki refused automated fetches (403), so nothing here relies on it.

## Script Runner (JIP `internal/jip_core.cpp`, `JIPScriptRunner`)
- Folder `Data/NVSE/plugins/scripts/*.txt`; third character must be `_`.
- Prefix: `gr_` game start, `gl_` load, `gn_` new game, `ln_` load or new game, `gs_` save, `gx_` exit game,
  `xm_` exit to main menu.
- Compiled once at start; `gr_` also runs once then. Compile errors go to `jip_ln_nvse.log`.
- File read buffer 256 KiB.

## Persistence
- `AuxVarSetFlt "name" value [index] [form]` (also string/ref forms; `jip_fn_aux_variable.h`).
- Name prefix `*` = not saved; `_` = public (mod index 0xFF); saved ones go in the co-save
  (`internal/serialization.h`, `kJIPTag_AuxVars`), and 0xFF resolves on load.
- NVSE arrays owned by index 0xFF: do not use for saved state (`xNVSE ArrayVar.cpp`, load path).

## Scheduling
- `SetGameMainLoopCallback script doAdd callDelay modeFlag` (`jip_fn_script.h`). Not yet exercised.

## NVSEScript
- xNVSE uses its new compiler for scripts whose text starts with `name` (`Hooks_Script.cpp`), including at
  runtime. Not exercised; the probe uses classic syntax.

## Not covered
JohnnyGuitar, ShowOff, UIO, MCM, faction/actor/spawn commands, array limits, event handlers.
