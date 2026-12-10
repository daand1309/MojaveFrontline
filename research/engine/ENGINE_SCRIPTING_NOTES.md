# ENGINE SCRIPTING NOTES — FNV 1.4.0.525

Date 2026-12-10 · Source: `fnv_decomp` (byte-exact decompilation of `FalloutNV.exe` 1.4.0.525).
Every claim below is anchored to a file/line in that tree. xNVSE/JIP LN behaviour is **not** covered
here: their source is not in this workspace, so anything they add is marked `[xNVSE/JIP]` and remains
T-001's job (`research/nvse/` is still empty).

Paths are relative to the decomp root.

## 1. The script runtime is the legacy TES script system, not Papyrus

- Grep for `papyrus` over `src/` + `include/`: **0 files**. FNV 1.4.0.525 ships no Papyrus
  implementation. Papyrus is Skyrim-onward. The runtime the engine actually executes is the
  bytecode produced by `TESScriptCompiler` (`src/fallout_shared/tesscriptcompiler.cpp`).
- Consequence for MASTER_ARCHITECTURE §1: "Papyrus quest scripts" is not a runtime FNV provides.
  The real target is the legacy script language (compiled by GECK, executed by
  `ScriptRunner`/`ScriptExecutor`), optionally extended by xNVSE. This should be resolved in
  DECISION_LOG before Phase 1 freezes.

## 2. Script data model

`include/Script.h`, `include/ScriptLocals.h`, `include/ScriptLocalVariable.h`,
`include/ScriptVariableInfo.h`, `include/game_constants.h:14-30`:

- `ScriptLocals` (size 0x14) holds `m_pLocalList` (a `BSSimpleList<ScriptLocalVariable*>`) plus an
  action list and script-effect data. One `ScriptLocals` per running script instance.
- `ScriptLocalVariable` is `{ uiID; double fValue; bool m_bIsString; }`. A double plus a string
  flag. **There is no array type and no string-local type in the vanilla engine**; the only
  variable kinds are the ones the compiler knows (`game_constants.h:17-21`):
  `G` global, `r` reference, `l` long, `s` short, `f` float.
- Arrays (`ArrHolder`, `GetData`) exist only as an opaque pointer in `Script.h:7,220`; the script
  commands that manipulate them (`ArrayVar`, `StringVar`, ...) are **not** in the engine. Grep for
  `ArrayVar`/`StringVar` in `src/`+`include/`: 0 hits. These are xNVSE/JIP additions `[xNVSE/JIP]`.

## 3. Persistence: how script state survives a save

`src/fallout_shared/tesscript.cpp`:

- `ScriptLocals::SaveGame(BGSSaveFormBuffer*)` (line 1816) walks `m_pLocalList` and writes each
  local. **Only locals whose `fValue != 0.0` are written** (line ~1824). Reference locals are
  converted with `Script_GetNumericIDFromDouble` and written as an ID with the high bit
  (`0x80000000`) set; everything else is written as `uiID` + 8-byte double.
- `ScriptLocals::LoadGame(BGSLoadFormBuffer*)` (line 1220) reads that block back; a variable ID not
  found in the current script logs
  `"SCRIPTS: Trying to set variableID %d -- variable not found."` (line ~1210). This is exactly the
  failure mode when a script's variables change between save and load, i.e. the migration risk
  DECISION_LOG/MASTER_ARCHITECTURE §6 must handle.
- `ScriptLocals::GetSaveSize()` (line 1751) exists, so save-size can be measured.
- `TESQuest::SaveGame` writes quest script locals at `src/fallout_shared/tesquest.cpp:1668`
  (`m_pScriptLocals->SaveGame(apSaveGameBuffer)`), and `tesquest.cpp:1118` adds their size to the
  quest's save size. Quest scripts are therefore the natural persistence host, consistent with
  MASTER_ARCHITECTURE §6.
- `QuestData.fQuestDelayTime` (`include/QuestData.h:9`) is saved/loaded with the quest
  (`tesquest.cpp:460,1622`) and is the backing field for `SetQuestDelay`
  (`src/fallout_shared/tesscriptfunctions.cpp:12692`, writes `+0x40` through a vtable). This is the
  engine's own tick-cadence control for quest scripts, i.e. the budget knob T-003 should model.

## 4. Faction / reputation surface present in the exe

All in `src/fallout_shared/tesscriptfunctions.cpp` (~473 `Cmd_*_Execute` functions total):

| Command | Anchor | What it touches |
|---|---|---|
| `SetFactionRank` / `ModFactionRank` | 30116 / ~16788 | `Actor::ModFactionRank` → `ExtraFactionChanges` (runtime override, not the base record) |
| `GetFactionRank` | 16755 | reads the actor's effective rank |
| `SetReputation` / `AddReputation` / `AddReputationExact` / `RemoveReputation` | 22127 / 22036 / 22072 / 10056 | REPU fame/infamy |
| `GetReputation` / `GetReputationPct` / `GetReputationThreshold` | 39364 / 21981 / 22008 | reads |
| `SetEnemy` | `Script_SetEnemyFunction` (around 10340) | edits the faction reaction matrix (`TESReactionForm::SetFightReaction`, `include/TESReactionForm.h:36`) |
| `GetFactionCombatReaction` | around 20900 | `GetFactionCombatRelation` |
| `SetOwnership` / `SetCellOwnership` / `IsOwner` / `IsCellOwner` | 10625 / 18804 / 8526 / 18761 | reference and cell ownership at runtime |

- Faction membership changes are stored as `ExtraFactionChanges` (`include/ExtraFactionChanges.h`)
  on the reference: `AddToFaction`, `RemoveFaction`, `SetFactionRank`, with `m_pFactionChanges`
  serialised as part of the reference's extra data. That means rank edits are save-persistent per
  reference, not per world state.
- Reputation is data-driven: `TESReputation` (`LORE.md` layer 6) links from `TESFaction::pReputation`,
  and rank cut-offs come from GMSTs, so thresholds are per-faction data, not constants.

## 5. What the engine does *not* give us

Verified by grep over the whole tree:

- **No reference enumeration for scripts**: `GetFirstRef`, `GetNextRef`, `GetNumRefs` → 0 hits
  `[xNVSE/JIP]`. A script cannot walk actors by itself; the mod must keep its own registry in
  script locals/arrays.
- **No encounter-zone script command**: `BGSEncounterZone` exists (`src/bgsencounterzone.cpp`, with
  ownership, rank and min/max level data) but no `Cmd_*EncounterZone*` exists in
  `tesscriptfunctions.cpp`. Zone ownership can only be changed by editing the ESM record (GECK/
  xEdit), not at runtime from a script. This matters for the "region ownership" design: ownership
  must be modelled as our own state, keyed by region, not by mutating ECZN records.
- **No cell-change / location-change event exposed to scripts**: the engine has internal
  `OnCellChanged` (`tesobjectrefr.cpp:32490,32696`) but no script block name for it. The 38 script
  blocks are a data table (`g_scriptBlocks[kScriptBlockCount]`, `tesscriptrunmanager.cpp:27`,
  `game_constants.h:14`); their names live in the exe data, not in source strings, so the exact
  block list cannot be read from the decomp alone. Treat the block list as a GECK-documented fact.
- **No dynamic form creation exposed to scripts**: `TESDataHandler::CreateFormOfType`
  (`include/TESDataHandler.h:427`) and `FormHeap_Allocate` (`tesform.cpp:3345`) are internal. Scripts
  spawn only via `PlaceAtMe` from an existing base form.

## 6. Implications for MOJAVE FRONTLINES

1. Runtime target wording must change from "Papyrus" to "legacy FNV script (GECK compiler) +
   xNVSE/JIP extensions" before architecture freeze.
2. Arrays and string variables are entirely an xNVSE/JIP dependency: if they are unavailable, the
   whole parallel-array persistence plan (§6) collapses to fixed-size locals. T-001 is a hard
   gate, not a nice-to-have.
3. Region/garrison state should live in quest script locals (save-persistent, size measurable via
   `GetSaveSize`) with an explicit version field, and must tolerate the engine's "variable not
   found" path when the script changes.
4. Do not plan to change ECZN ownership at runtime. Keep region ownership in our own registry and
   only read engine ownership (`IsCellOwner`, `GetOwner`) for reconciliation.
5. `SetQuestDelay`/`fQuestDelayTime` is the native cadence control; the budget work (T-003) should
   quantify cost per tick against it.

## 7. Open items

- T-001: xNVSE/JIP inventory (arrays, string vars, timers, form lookup, event hooks) — source not in
  this workspace.
- T-002: warfare-mod survey.
- T-003: script budget (array sizes, tick cadence, save bloat) against `ScriptLocals::GetSaveSize`.
- Enumerate the 38 script blocks from GECK documentation and cross-check against the block table.
