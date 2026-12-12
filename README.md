# Mojave Frontlines

A strategy mod for Fallout: New Vegas.

## Requirements

The in-game runtime requires **xNVSE** and the **JIP LN NVSE Plugin**.

## Settings menu (optional)

With [The Mod Configuration Menu](https://www.nexusmods.com/newvegas/mods/42507) and
[UIO](https://www.nexusmods.com/newvegas/mods/57174) installed, pause the game and open Mod Configuration.
Without the optional menu, the core simulation and hotkeys still work.

## Hotkeys

- **F7** — debug checkpoint preview; creates world props in the save. Press through all styles to remove them.
- **F8** — show the chain of command.
- **F10** — show the war report.
- **F11** — debug control that forces the war phase; cycle back to automatic quest-driven phases to disable the override.

Routine Mojave Frontlines feedback avoids the top-left transient notification area. In the game folder, check
`mf_ops.log` for readable war events and orders, `mf_war.log` for structured battle outcomes, `mf_ui.log` for
hotkey/report details, and `mf_load.log` for loader status and errors. F7 preview details go to `mf_checkpoints.txt`.
The MCM's disabled “War event logs” row points to the two war logs; it is not an in-game history viewer.
