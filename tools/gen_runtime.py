"""Generate the in-game war scripts from the shared site map and command model.

Run ``python3 tools/gen_runtime.py`` to write files or ``--check`` to compare without writing.
Scripts model per-site control plus logistics, command, and other runtime systems. They are
unrolled per place and split into files of CHUNK places because the game needs no arrays and a
compiled script is capped at 16 KB. The generated runtime, ``sim.command``, and strategic
``sim.engine`` are distinct models; tests of one are not evidence of in-game parity for another.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sim.command import DOCTRINE, ENEMIES, FORT_COST, FORT_MAX, HOLD, ORG as SIM_ORG, War     # noqa: E402
from sim.core import OCCUPATION_TICKS          # noqa: E402
from sim.geography import load_regions         # noqa: E402
from sim.sites import SITES, SITE_TYPES        # noqa: E402
sys.path.insert(0, str(ROOT / "tools"))
from army_group import CASINO_POSTS, LEGION_DECANI, NEW_OFFICERS, OFFICERS, PATROLS, PLUGIN, SOLDIERS     # noqa: E402

OUT = ROOT / "runtime/Data/NVSE"
REGIONS, BASE_PLACES = load_regions()
FORTS = json.loads((ROOT / "research/geography/forts.json").read_text())     # tools/forts.py
POSTS = json.loads((ROOT / "research/geography/posts.json").read_text())     # tools/forts.py
WAYPOINTS = json.loads((ROOT / "research/geography/patrols.json").read_text())   # tools/forts.py
ICON = r"interface\icons\pipboyimages\reputations\reputations_{}.dds"
# index -> (short name, reputation emblem or None, attack power; 0 = never attacks)
FACTIONS = {
    1: ("NCR", "ncr", 34), 2: ("Legion", "caesars_legion", 42), 3: ("House", "the_strip", 0),
    4: ("Khans", "great_khans", 26), 5: ("Boomers", "boomers", 0), 6: ("Independent", None, 0),
    7: ("Powder Gangers", "powder_ganger", 18), 8: ("Fiends", None, 24),
    9: ("Brotherhood", "brotherhood_of_steel", 0), 10: ("Followers", "followers_apocalypse", 0),
    11: ("Remnants", None, 0), 12: ("Bright", None, 0), 13: ("Utobitha", None, 0),
    14: ("Omertas", None, 0), 15: ("White Glove", None, 0), 16: ("Chairmen", None, 0), 17: ("Kings", None, 0),
    18: ("Van Graffs", None, 0),       # the Strip's families and Freeside's powers: separate factions that hold and defend
}
ATTACKERS = [f for f, v in FACTIONS.items() if v[2]]
NCR = 1
LEGION = 2
# The game's chain of command is the prototype's plus Lanius's host across the river, which goes for the Dam only
# (scout skips every other target), so the Python reference in sim/command.py is left as it was.
ORG = {f: (leader, list(commands)) for f, (leader, commands) in SIM_ORG.items()}
ORG[LEGION][1].append(("Legate Lanius", [("the Fort's decanus", ["The Fort", "Legate's Camp"])]))
CHAIN = list(ORG)                          # NCR and Legion have a chain of command
FREE = [f for f in ATTACKERS if f not in CHAIN]      # these pick on neighbours place by place
# The Legion's guerrilla war. Percent per war tick, times the phase's attack chance (1 or 3).
STRIKE = 1             # a hit-and-run on an NCR place next to Legion ground; twice as often on the road
INFILTRATE = 25        # percent of each attack chance Vulpes's frumentarii take against the road, while Vulpes lives
VULPES = ["131F77", "1300E2", "122B99"]
WAVE = 2.0             # the Legion only assaults to take ground with this many times the defence
WAVE_MEN = 100         # ...and only once this many recruits have massed
RUNNER = 2             # extra ticks per link: the Legion shuns radios, so every order goes on foot
RUNNER_CAUGHT = 12     # percent of messages whose runner never arrives and has to be replaced
TECH = 0.85            # Legion arms against the NCR's, in every fight
# Field works a captain puts up on their own: (supplies, percent better chance of beating off a raid)
CHECKPOINT = (10, 15)  # on a road place; the wagons there cannot be burned either
WATCH_POST = (5, 20)   # on a threatened place; it also watches for its neighbours
TERROR_ODDS = 25       # percent of Legion raids that land which turn into an atrocity
TERROR_MORALE = 3      # NCR morale each one costs
TERROR_CAPTIVES = 2    # recruits the Legion drags off from it
# The covert war around the armies. Gangs live off the NCR's back lines; rangers hit Legion posts. Neither holds ground.
HARASS = {8: ["Camp McCarran", "Aerotech Office Park", "NCR Sharecropper Farms", "Crimson Caravan Company", "Camp Golf"],
          4: ["Ranger Station Foxtrot", "Bitter Springs", "Ranger Station Bravo"],
          7: ["Sloan", "Primm", "Mojave Outpost"]}
# Minor factions that fight as themselves without a field army (no leader record is verified for Utobitha, so it cannot
# be a full attacker): they bleed whichever army holds a place next to their home. name, places, odds (x phase chance).
GUARDS = {5: ("the Boomers shell", ["Crimson Caravan Company"], 2),
          13: ("Black Mountain mutants raid", ["HELIOS One"], 1)}
RELIEF = {10: "Follower's Outpost"}     # the Followers mend the condition of every place next to their outpost
RELIEF_GAIN = 10
# Gangs also prey on the edges of the Strip and Freeside, whoever holds them: the Chairmen and the Kings answer (families()).
OUTSKIRTS = {8: ["The Strip", "Atomic Wrangler", "Freeside's East Gate"], 7: ["Freeside's East Gate"]}
HARASS_ODDS = 1        # times the phase's attack chance, per place per war tick
RANGER_ODDS = 2        # the same, for each Legion post outside the main host
GANG_ASSAULT = 30      # percent of a gang's chances to storm an NCR post that it actually takes
ARMY_EDGE = 1.6        # NCR soldiers holding a post against a gang's assault
DRIVE_OFF = (20, 15)   # percent chance NCR rifles beat a raid off: bare post, plus this per fortification level
RECRUIT = 0.75         # how well its masses of recruits fight
RAID_PARTY = 10        # men in a raiding party
# Burned out before the courier arrives, and the NCR has not heard: its map still shows it as theirs. No army
# goes there until the player has seen it.
RUIN = "Nipton"
RUIN_RANGE = 8000        # game units from the map marker
RUIN_SHOCK = 10          # NCR morale lost when word arrives
MAIN_HOST = {"The Fort": 120, "Legate's Camp": 80}   # Lanius's army, waiting across the river
# NCR Logistics Corps (mod interpretation): its convoys move the supplies. _MF_Lcl counts convoys lost (0 = full
# strength, so saves without it are unharmed). Each lost convoy cuts deliveries LC_LOSS percent. Raids on the road
# and the gauntlet destroy them; the depot at McCarran, while held, replaces LC_REPLACE a day.
LC_MAX, LC_LOSS, LC_REPLACE, LC_BURN, LC_CHOKE = 12, 4, 2, 1, 0.5
BURNED = 3             # NCR supplies lost to a Legion strike on the road, even one that is beaten off
TERROR = 5             # extra NCR morale lost when it is the Legion that takes a place from them
CAPTIVES = 20          # Legion manpower gained for each place it takes...
CAPTIVE_RECRUITS = 8   # ...and how many of them are put under arms at once
CHUNK = 5
FAILED_ATTACK = 4      # garrison lost when a defence holds
VERSION = 7            # additive changes only: a save from an older version is migrated, never restarted
# these never attack and their homes cannot be taken. An attacker's HQ can only be taken once all its
# leaders are dead, so no faction the courier can still side with is wiped out (soft lock).
SAFE = (3, 5, 9, 10, 11, 12, 14, 15, 16, 17, 18)
# how many places a faction may take beyond its starting number before it stops pushing (no steamroll)
CAP_EXTRA = {1: 3, 2: 14, 4: 5, 7: 4, 8: 4}
PHASES = ["standstill", "skirmishes", "open war"]
CHANCE = [0, 1, 3]     # attack percent per place per tick, by phase
# FalloutNV.esm quests: completing one moves the war on, or changes a faction's strength (percent)
PHASE_QUESTS = [("0842DD", 1), ("11345D", 2)]          # They Went That-a-Way, Ring-a-Ding-Ding!
QUEST_POWER = [(1, "131F08", 120), (1, "136166", 120),  # You'll Know It When It Happens, For the Republic 2
               (1, "131F09", 80), (2, "129D14", 120),   # Arizona Killer, Render Unto Caesar
               (7, "104EAE", 50), (7, "15EC5B", 150),   # Ghost Town Gunfight, Run Goodsprings Run
               (8, "0F81BD", 50)]                       # Three-Card Bounty
LEADER_DEAD = 60       # percent strength left for each dead leader
# faction -> (name, NPC base form)
LEADERS = {1: [("President Kimball", "13002D"), ("General Oliver", "1300A9")],
           2: [("Caesar", "121FEF"), ("Legate Lanius", "1300AA")],
           4: [("Papa Khan", "15A936"), ("Papa Khan", "140E53")],
           7: [("Eddie", "08D0E9")], 8: [("Motor-Runner", "0EF3AB")]}
HEADER = "; GENERATED by tools/gen_runtime.py - do not edit by hand."


WORKS_FILE = ROOT / "research/geography/works.json"                          # tools/works.py
WORKS = json.loads(WORKS_FILE.read_text()) if WORKS_FILE.exists() else {}


GARRISON_FILE = ROOT / "research/geography/garrison.json"                    # tools/garrison.py
GARRISON = (json.loads(GARRISON_FILE.read_text()) if GARRISON_FILE.exists()
            else {"posts": {}, "props": {}, "rings": {}})
POSTS.update(GARRISON["posts"])
for _site, _rows in GARRISON["props"].items():
    if _rows:
        WORKS.setdefault(_site, {})["Gn"] = _rows       # the company's tent and troopers: spawned like its works
for _site, _rows in GARRISON.get("legion", {}).items():
    WORKS.setdefault(_site, {})["Lg"] = _rows           # our Legion decanus, there while the Legion holds it
GUARD_FORMS = CASINO_POSTS
CASINOS_FILE = ROOT / "research/geography/casinos.json"                      # tools/casinos.py
if CASINOS_FILE.exists():
    for _site, _rows in json.loads(CASINOS_FILE.read_text()).items():
        if _rows:
            WORKS.setdefault(_site, {})["Cg"] = _rows       # the family's guards, there while it holds the place
WORLD_OF = {"Gomorrah": "TheStripWorldNew", "The Tops": "TheStripWorldNew", "Ultra-Luxe": "TheStripWorldNew",
            "Silver Rush": "FreesideWorld", "King's School of Impersonation": "FreesideWorld", "Atomic Wrangler": "FreesideWorld"}
DEPOT_FILE = ROOT / "research/geography/depot.json"                          # tools/depot.py
DEPOT_SITE = "Camp McCarran"
DEPOT_GROUPS = {"Lc1": 13, "Lc2": 8, "Lc3": 4}      # a group of wagons shows while fewer than this many convoys are lost
if DEPOT_FILE.exists():
    WORKS.setdefault(DEPOT_SITE, {}).update(json.loads(DEPOT_FILE.read_text()))
POOLED = {"Gn", "Lg", "Cg", *DEPOT_GROUPS}      # kinds that hold generic soldiers; named officers are never pooled
SOLDIER_CAP, POOL_RADIUS, POOL_HOLD, POOL_EVERY = 40, 9000, 2500, 300    # soldiers alive at once; units; extra reach once in; frames
RINGS_PER_FILE = 6
RING_PARTS = [f"rings_{n}" for n in range((len(GARRISON["rings"]) + RINGS_PER_FILE - 1) // RINGS_PER_FILE)]


def chunks():
    return [range(i, min(i + CHUNK, len(REGIONS))) for i in range(0, len(REGIONS), CHUNK)]


FORT_CHUNK = 22                # objects per fort script: a compiled script has a size cap
FORT_PARTS = [f"forts_{n}" for n in range((max(map(len, FORTS.values())) + FORT_CHUNK - 1) // FORT_CHUNK)]
INDEX = {r["name"]: i for i, r in enumerate(REGIONS)}
RECALL_PARTS = [f"recall_{n}" for n in range(4)]    # 25 people each; a test checks they all fit


def pool_sites() -> list:
    """(place index, generic soldiers there) for every place whose soldiers are pooled."""
    men = {}
    for name, kinds in WORKS.items():
        n = sum(r[0].startswith(PLUGIN) for kind, rows in kinds.items() if kind in POOLED for r in rows)
        if n:
            men[INDEX[name]] = n
    return sorted(men.items())


def pool_main() -> str:
    """Every few seconds: pick the places near the player, within a fixed number of soldiers, and let the works
    scripts spawn or clear each place. Far places are cleared, so only a few dozen are ever alive. The Strip and
    Freeside are worldspaces of their own: their places count only while the player is in that worldspace, and are
    cleared while the player is in another known one. Anywhere else (an interior) the last choice stands."""
    parts = list(WORK_PARTS)
    V = ["float fD", "float fBudget", "float fHere", "ref rM"] + [f"ref r{p}" for p in parts]
    L = [f'let r{p} := CompileScript "mf\\{p}.txt"' for p in parts]
    sites = pool_sites()
    worlds = ["WastelandNV", *sorted(set(WORLD_OF.values()))]
    for world in worlds:
        L += [f"if player.GetInWorldspace {world} == 1", f"  set fBudget to {SOLDIER_CAP}"]
        for i, n in sites:
            if WORLD_OF.get(REGIONS[i]["name"], "WastelandNV") != world:
                L += [f'  AuxVarSetFlt "*_MF_Near{i}" 0 0 player']       # far away in another worldspace
                continue
            near = f'AuxVarGetFlt "*_MF_Near{i}" 0 player'
            L += [f"  ; {REGIONS[i]['name']} ({n})", f'  set fHere to {near}', f'  AuxVarSetFlt "*_MF_Near{i}" 0 0 player',
                  f'  set rM to GetFormFromMod "FalloutNV.esm" "{REGIONS[i]["marker"]}"',
                  "  set fD to player.GetDistance rM",
                  f"  if fD > 1 && fD < {POOL_RADIUS} + fHere * {POOL_HOLD} && fBudget >= {n}",
                  f"    set fBudget to fBudget - {n}", f'    AuxVarSetFlt "*_MF_Near{i}" 1 0 player', "  endif"]
        L += ["endif"]
    L += [f"call r{p}" for p in parts]
    return function(V, L)


def work_groups() -> list:
    """The captains' works, packed into as few scripts as their object count allows."""
    groups, size = [], FORT_CHUNK
    for name, kinds in WORKS.items():
        for kind, rows in kinds.items():
            if size + len(rows) > FORT_CHUNK:
                groups.append([])
                size = 0
            groups[-1].append((INDEX[name], kind, rows))
            size += len(rows)
    return groups


WORK_PARTS = [f"works_{n}" for n in range(len(work_groups()))]
WORKS_VERSION = 2      # raise when a layout changes, so saves rebuild it


COMMANDS = [(f, colonel, units) for f, (_, commands) in ORG.items() for colonel, units in commands]
UNITS = [(f, k, c, captain, [INDEX[p] for p in names])          # companies, numbered across all commands
         for k, (f, _, units) in enumerate(COMMANDS) for c, (captain, names) in enumerate(units)]
SKILL = {**War.new(1).s["skill"], "Legate Lanius": 90, "the Fort's decanus": 75}     # the same officers in every playthrough
LEGION_OFFICERS = {"Caesar": "121FEF", "Dead Sea": "11F90F", "Aurelius of Phoenix": "12B512",
                   "Decanus Severus": "12B513", "Legate Lanius": "1300AA"}     # Lanius: the game's own record (research/factions/ORDER_OF_BATTLE.md)
# Supply routes: (place, the place its convoys come from), listed outward from the source. A route place is
# supplied only while every place back to the source is held; any other place needs a supplied route place beside it.
ROUTES = {
    # Deathclaws hold the short road past Sloan, so convoys go the long way round through Legion country
    NCR: [("Mojave Outpost", None), ("Primm", "Mojave Outpost"), ("Nipton", "Mojave Outpost"),
          ("Camp Searchlight", "Nipton"), ("Ranger Station Echo", "Camp Searchlight"), ("Novac", "Camp Searchlight"),
          ("Ranger Station Charlie", "Novac"), ("HELIOS One", "Novac"), ("Camp Forlorn Hope", "HELIOS One"),
          ("El Dorado Substation", "HELIOS One"), ("188 Trading Post", "El Dorado Substation"),
          ("Camp McCarran", "188 Trading Post"), ("Sloan", "Camp McCarran"),
          ("NCR Sharecropper Farms", "Camp McCarran"), ("Crimson Caravan Company", "NCR Sharecropper Farms"),
          ("Ranger Station Foxtrot", "Camp McCarran"),
          ("Boulder City", "188 Trading Post"), ("Hoover Dam", "Boulder City"),
          ("Camp Golf", "Camp McCarran"), ("Bitter Springs", "Camp Golf"), ("Ranger Station Bravo", "Bitter Springs")],
    LEGION: [("The Fort", None), ("Legate's Camp", "The Fort"), ("Cottonwood Cove", "The Fort"),
             ("Techatticup Mine", "Cottonwood Cove"), ("Nelson", "Techatticup Mine"),
             ("Legion Raid Camp", "Cottonwood Cove")],
}
ROUTES = {f: [(INDEX[p], None if q is None else INDEX[q]) for p, q in route] for f, route in ROUTES.items()}
# gate: where men and stores enter the Mojave. depot: where recruits must get to before they can be used.
# manpower: men waiting at home; replace: new ones a day there; rest: the morale an army settles back to
RESOURCES = {
    NCR: {"cap": 600, "gate": "Mojave Outpost", "depot": "Camp McCarran", "manpower": 600, "replace": 12, "supplies": 150,
          "delivery": 58, "morale": 55, "rest": 50},
    LEGION: {"cap": 1200, "gate": "The Fort", "depot": "The Fort", "manpower": 900, "replace": 12, "supplies": 150,
             "delivery": 45, "morale": 70, "rest": 70},
}
LIFELINE = {NCR: ["Mojave Outpost", "Nipton", "Camp Searchlight", "Novac", "HELIOS One", "El Dorado Substation",
                  "188 Trading Post", "Camp McCarran"], LEGION: ["The Fort"]}
# the stretch through Legion country: convoys force their way past whoever holds it, and only part gets through
GAUNTLET = {NCR: ["Nipton", "Novac"], LEGION: []}
CHOKE = 30               # percent of men and stores lost for each of those places in enemy hands
SUPPLY_CAP, ATTACK_SUPPLIES, FORTIFY_SUPPLIES = 300, 40, 20
MORALE_LOW = 35          # below this no offensive is ordered
POOL_CAP, WAIT_CAP = {NCR: 80, LEGION: 160}, 60      # recruits ready; men the gate can hold while they wait for the road
MORALE_FLOOR = 20        # an army that is beaten and starved still stands where it is
SUCCESSION_PARTS = [f"succession_{k}" for k in range(len(COMMANDS))]
MEMORY_PARTS = [f"memory_{k}" for k in range(len(COMMANDS))]
PARTS = ([f"{kind}_{n}" for kind in ("tick", "draw", "init", "place", "supply", "strike", "raid", "build", "intel") for n in range(len(chunks()))]
         + [f"{kind}_{n}" for kind in ("scout", "act") for n in range(len(UNITS))]
         + [f"{kind}_{n}" for kind in ("decide", "pass") for n in range(len(COMMANDS))]
         + ["courier", "routes", "sites", "families", "loyalty", "cmd_hq", *MEMORY_PARTS, *SUCCESSION_PARTS, *FORT_PARTS, *WORK_PARTS, *RECALL_PARTS])


def cap(f: int) -> int:
    return sum(r["owner"] == f for r in REGIONS) + CAP_EXTRA[f]


# fW broke every script that declared it (2026-12-11, confirmed by a probe in game). The other names were
# renamed with it before we knew; they are fine either way.
RENAME = {"fSpare": "fExtraMen", "fExp": "fWorstAt", "fTgt": "fTargetAt", "fCost": "fPrice", "fW": "fWeigh",
          "fBestW": "fLightest", "fWorks": "fDidBuild", "fSent": "fMarching", "fKeep": "fStay", "fBack": "fReturned",
          "fMine": "fOwnMen", "fBotch": "fMuddle"}
RENAMED = re.compile(r"\b(?:%s|[gh]\d+)\b" % "|".join(RENAME))


def renamed(name: str) -> str:
    return RENAME.get(name) or {"g": "fGar", "h": "fNear"}[name[0]] + name[1:]


def function(variables: list[str], body: list[str], params: str = "") -> str:
    text = "\n".join([HEADER, *variables, "", "begin function {%s}" % params, *body, "end"]) + "\n"
    return RENAMED.sub(lambda m: renamed(m[0]), text)


# The page in the Mod Configuration Menu. Protocol read from MCM 1.5's own scripts: choosing a mod clears
# the page and sets _Reset; a click sets _ActiveOption and _NewValue. Every setting is a click-to-cycle button.
MCM = "The Mod Configuration Menu.esp"
MENU_ENTRY = "000C00"       # the MISC item in our plugin that stands for us in MCM's list
RAIDS = ["Normal", "Heavy", "Off"]      # stored as 0, 1, 2 so that an old save means Normal
MENU_ROWS = ["Force phase (test)", "War report", "War event logs", "Raids, gangs and rangers", "NCR", "Legion", "Hotkeys (read-only)"]


def menu() -> str:
    variables = ["ref rEntry", "ref rCall", "float fDraw", "float fPick", "float fState", "float fMor"]
    want, raids = "*_MF_Want", "_MF_Raids"

    def item(row: int, label: str) -> list[str]:
        return [f'SetMCMString 1 {row} "_textOff" "{label}"', f'SetMCMString 1 {row} "_textOn" "{label}"',
                f'SetMCMFloat 1 {row} "_value" 0']

    build = []
    for row, title in enumerate(MENU_ROWS, 1):
        build += [f'SetMCMString 1 {row} "_title" "{title}"', f'SetMCMFloat 1 {row} "_type" 4',
                  f'SetMCMFloat 1 {row} "_enable" {0 if row == 3 else 1}']
    build += ['SetMCMFloat 0 0 "_Reset" 0', "set fDraw to 1"]

    pick = ['set fPick to GetMCMFloat 0 0 "_ActiveOption"', 'SetMCMFloat 0 0 "_NewValue" 0', "set fDraw to 1",
            *when("fPick == 1", ['let rCall := CompileScript "mf\\war_phase.txt"', "call rCall 0"]),
            *when("fPick == 2", [put(want, 1)]),
            *when("fPick == 4", [f"set fState to {aux(raids)} + 1", *when("fState > 2", ["set fState to 0"]),
                                 put(raids, "fState")])]

    def status(row: int, f: int) -> list[str]:        # read-only line: places held, men, supplies, morale
        got = [f'set fState to {aux(f"*_MF_C{f}")}', f'set fDraw to {aux(f"_MF_Man{f}")}',
               f'set fPick to {aux(f"_MF_Sup{f}")}', f'set fMor to {aux(f"_MF_Mor{f}")}']
        text = '(sv_Construct "%g places, %g men, %g supplies, morale %g" fState fDraw fPick fMor)'
        return got + [f'SetMCMString 1 {row} "_textOff" {text}', f'SetMCMString 1 {row} "_textOn" {text}',
                      f'SetMCMFloat 1 {row} "_value" 0', f'SetMCMFloat 1 {row} "_enable" 0']

    draw = [f'set fState to {aux("*_MF_Force")}']
    draw += when("fState == 0", item(1, "Automatic (quests)"))
    for n, label in enumerate(PHASES, 1):
        draw += when(f"fState == {n}", item(1, f"Forced: {label}"))
    draw += when(f"{aux(want)} == 1", item(2, "Show report when menu closes"), item(2, "Show report"))
    draw += [*item(3, "Events: mf_ops.log + mf_war.log"), 'SetMCMFloat 1 3 "_enable" 0',
             f"set fState to {aux(raids)}"]
    for n, label in enumerate(RAIDS):
        draw += when(f"fState == {n}", item(4, label))
    draw += [*status(5, NCR), *status(6, LEGION),
             *item(7, "F7 preview, F8 chain, F10 report, F11 test"),
             'SetMCMFloat 1 7 "_enable" 0']

    page = [*when('GetMCMFloat 0 0 "_Reset"', build, when('GetMCMFloat 0 0 "_NewValue"', pick)),
            *when("fDraw == 1", draw)]
    L = ["if MenuMode 1013",
         f'  set rEntry to GetFormFromMod "{PLUGIN}" "{MENU_ENTRY}"',
         *("  " + line for line in when('GetMCMFloat 0 0 "_ActiveMod" == GetSourceModIndex rEntry', page)),
         "else",
         *("  " + line for line in when(f"MenuMode == 0 && {aux(want)} == 1",
                                        [put(want, 0), 'let rCall := CompileScript "mf\\war_report.txt"',
                                         "call rCall 0"])),
         "endif"]
    return function(variables, L)


def menu_loader() -> str:
    """Without MCM its commands do not exist, so nothing is compiled and nothing is reported."""
    return "\n".join([HEADER, "ref r0", "ref rList", "ref rEntry",
        f'if IsModLoaded "{MCM}" && IsModLoaded "{PLUGIN}"',
        '  let r0 := CompileScript "mf\\war_menu.txt"', "  if r0",
        f'    set rList to GetFormFromMod "{MCM}" "000AE6"',                 # MCM's list of mods
        f'    set rEntry to GetFormFromMod "{PLUGIN}" "{MENU_ENTRY}"',
        "    if ListGetFormIndex rList rEntry < 0", "      ListAddForm rList rEntry", "    endif",
        "    SetGameMainLoopCallback r0 1 6 3",
        '    WriteStringToFile "mf_load.log" 1 "menu loaded%r"', "  else",
        '    WriteStringToFile "mf_load.log" 1 "menu FAILED to compile%r"', "  endif", "endif"]) + "\n"


def discover() -> list[str]:
    """The player reaching the ruins: the map is corrected and the NCR hears of it."""
    i = INDEX[RUIN]
    found = [put("_MF_Ruin", 1), put(f"_MF_L{i}", 0), f'set fVer to {aux(f"_MF_Mor{NCR}")} - {RUIN_SHOCK}',
             "if fVer < 20", "  set fVer to 20", "endif", put(f"_MF_Mor{NCR}", "fVer"), put("*_MF_Dirty", 1),
             f'WriteStringToFile "mf_ops.log" 1 "word reaches the NCR: {RUIN} is destroyed%r"']
    return when(f'{aux("_MF_Ruin")} == 0',
                [f'set rRuin to GetFormFromMod "FalloutNV.esm" "{REGIONS[i]["marker"]}"',
                 *when(f"player.GetDistance rRuin < {RUIN_RANGE}", found)])


def war_main() -> str:
    count = range(len(chunks()))
    # only what this script calls; patrol is optional, the war runs without it
    parts = [f"{kind}_{n}" for kind in ("tick", "draw", "init", "supply", "strike", "build", "intel") for n in count]
    parts += ["courier", "routes", "sites", "families", "loyalty", "cmd_hq", *MEMORY_PARTS, *SUCCESSION_PARTS, *FORT_PARTS, *WORK_PARTS, *RECALL_PARTS, *OFFICER_PARTS, "patrol", *RING_PARTS,
              *HUNT_PARTS]
    variables = ["float fNow", "float fNext", "float fTick", "float fVer"] + [f"ref r{p}" for p in parts]
    variables += [f"float f{key}" for key in ("Man", "Wait", "Pool", "Sup", "Mor", "Cut", "Dead")] + ["ref rRuin"]
    L = [f'let r{p} := CompileScript "mf\\{p}.txt"' for p in parts]
    L += ['if AuxVarGetFlt "*_MF_Hello" 0 player == 1', *(f"  call r{p}" for p in OFFICER_PARTS), "endif",
          'WriteStringToFile "mf_alive.txt" 0 "1%r"',            # heartbeat: the map page greys out when this stops changing
          'set fVer to AuxVarGetFlt "_MF_Ver" 0 player',
          # version 1 had only the first ten places: places 10 on were never set up, so that war starts over from the map
          "if fVer == 1",
          '  AuxVarSetFlt "_MF_Ver" 0 0 player',
          "  set fVer to 0",
          "endif",
          # a save with no version is a new campaign; an older one keeps its war (new keys read as 0 = their default)
          "if fVer != 0 && fVer != " + str(VERSION),
          '  AuxVarSetFlt "_MF_PrevVer" fVer 0 player',          # shortcut: additive keys only; a key whose meaning changes needs a real step here
          f'  AuxVarSetFlt "_MF_Ver" {VERSION} 0 player',
          '  AuxVarSetFlt "*_MF_Dirty" 1 0 player',
          "endif",
          "if fVer == 0",
          '  AuxVarSetFlt "_MF_Next" (GameDaysPassed * 24 + 6) 0 player',
          '  AuxVarSetFlt "_MF_Tick" 0 0 player']
    L += [f"  call rinit_{n}" for n in count]
    L += ['  AuxVarSetFlt "_MF_Day" 0 0 player']
    L += [f'  AuxVarSetFlt "_MF_Next{f}" 0 0 player' for f in CHAIN]
    L += [f'  AuxVarSetFlt "_MF_S{k}St" 0 0 player' for k in range(len(COMMANDS))]
    L += [f'  AuxVarSetFlt "_MF_Ver" {VERSION} 0 player',
          '  AuxVarSetFlt "*_MF_Dirty" 1 0 player',
          "endif",
          'if AuxVarGetFlt "*_MF_Hello" 0 player == 1',
          '  AuxVarSetFlt "*_MF_Hello" 0 0 player',
          f'  WriteStringToFile "mf_ui.log" 1 "Mojave Frontlines ready: {len(REGIONS)} places. F10: war report%r"',
          "endif",
          *discover(),
          "set fNow to GameDaysPassed * 24",
          'set fNext to AuxVarGetFlt "_MF_Next" 0 player',
          'set fTick to AuxVarGetFlt "_MF_Tick" 0 player',
          "; one war tick per call, so a long wait is caught up over several calls",
          "if fNow >= fNext",
          "  set fTick to fTick + 1",
          '  AuxVarSetFlt "_MF_Tick" fTick 0 player',
          '  AuxVarSetFlt "_MF_Next" (fNext + 6) 0 player',
          '  AuxVarSetFlt "*_MF_Dirty" 1 0 player']
    L += ["  if rcourier", "    call rcourier", "  endif"]
    L += ["  call rroutes", "  call rsites", "  call rfamilies", *(f"  call rsupply_{n}" for n in count)]      # who is cut off, before any fight
    L += [f"  call rtick_{n}" for n in count]
    L += [f"  call rstrike_{n}" for n in count]
    L += [f"  call rbuild_{n}" for n in count]
    L += [f"  call rintel_{n}" for n in count]               # what the scouts saw this tick, before the commanders read it
    L += [f"  call r{p}" for p in HUNT_PARTS]
    L += [*(f"  call r{p}" for p in (*MEMORY_PARTS, *SUCCESSION_PARTS)), "  call rloyalty", "  call rcmd_hq"]
    L += ["endif",
          'if AuxVarGetFlt "*_MF_Dirty" 0 player == 1',
          '  AuxVarSetFlt "*_MF_Dirty" 0 0 player',
          "  if rcourier", "    call rcourier", "  endif",
          '  set fVer to AuxVarGetFlt "_MF_Phase" 0 player',
          '  WriteStringToFile "mf_state.txt" 0 "T %g %g %g%r" fTick fNow fVer']
    L += [f'  AuxVarSetFlt "*_MF_C{f}" 0 0 player' for f in FACTIONS]
    L += [f"  call rdraw_{n}" for n in count]
    L += [f"  call r{p}" for p in (*FORT_PARTS, *WORK_PARTS)]
    for f in CHAIN:                       # the armies' stores, for the dashboard
        keys = ("Man", "Wait", "Pool", "Sup", "Mor", "Cut", "Dead")
        L += [f'  set f{key} to AuxVarGetFlt "_MF_{key}{f}" 0 player' for key in keys]
        L += [f'  WriteStringToFile "mf_state.txt" 1 "F {f} %g %g %g %g %g %g %g%r" ' + " ".join(f"f{k}" for k in keys)]
    L += [f"  call r{p}" for p in RECALL_PARTS]
    for p in ("patrol", *RING_PARTS):                                       # the war runs without them
        L += [f"  if r{p}", f"    call r{p}", "  endif"]
    L.append("endif")
    return function(variables, L)


def tick_chunk(slots) -> str:
    needed = sorted(set(slots) | {n for i in slots for n in REGIONS[i]["near"]})
    variables = ["float fTick", "float iAtk", "float fAtk", "float fDef", "float fG", "float fLock", "float fChance", "float fZ"]
    variables += [f"float p{f}" for f in ATTACKERS]
    variables += [f"float o{i}" for i in needed]
    variables += ["float fM"] + [f"float f{kind}{f}" for kind in ("Lost", "Fall") for f in CHAIN]
    L = ['set fTick to AuxVarGetFlt "_MF_Tick" 0 player',
         'set fChance to AuxVarGetFlt "*_MF_Chance" 0 player']
    L += [f'set p{f} to AuxVarGetFlt "*_MF_P{f}" 0 player' for f in ATTACKERS]
    L += [f'set o{i} to AuxVarGetFlt "_MF_O{i}" 0 player' for i in needed]
    for i in slots:
        place = REGIONS[i]
        name, base = place["name"], place["garrison"]
        L += [f"; {name}",
              f'set fG to AuxVarGetFlt "_MF_G{i}" 0 player',
              # the armies' places are refilled from their own manpower by the supply scripts; ruins by nobody
              *([] if name == RUIN else
                [f"if fG < {base} && o{i} != {NCR} && o{i} != {LEGION}", "  set fG to fG + 1", "endif"])]
        hq = place["hq"]
        # the NCR's gate is too well held for gangs: only a planned Legion assault can take it
        if name != RESOURCES[NCR]["gate"] and (hq in ATTACKERS or not (hq or place["owner"] in SAFE)):
            broken = f' && AuxVarGetFlt "*_MF_B{hq}" 0 player == 1' if hq else ""
            L += [f'set fLock to AuxVarGetFlt "_MF_L{i}" 0 player',
                  "set iAtk to 0",
                  "if fTick >= fLock && GetRandomPercent < fChance" + broken]
            for n in place["near"]:
                for f in FREE:
                    L += [f"  if o{n} == {f} && o{i} != {f} && p{f} > 0 && (iAtk == 0 || GetRandomPercent < 50)",
                          f"    set iAtk to {f}", "  endif"]
            L += ["endif",
                  # gangs mostly harass an army post (see covert); only now and then do they try to take it
                  f"if o{i} == {NCR} && GetRandomPercent >= {GANG_ASSAULT}", "  set iAtk to 0", "endif",
                  "if iAtk > 0"]
            for f in FREE:
                L += [f"  if iAtk == {f}", f"    set fAtk to p{f} * (50 + GetRandomPercent) / 100", "  endif"]
            L += [f'  set fZ to AuxVarGetFlt "_MF_Z{i}" 0 player',
                  f'  set fM to AuxVarGetFlt "*_MF_Q{i}" 0 player',
                  "  set fDef to fG * (1 + fZ * 0.18) * fM * (90 + GetRandomPercent / 5) / 100",
                  f"  if o{i} == {NCR}", f"    set fDef to fDef * {ARMY_EDGE}", "  endif",
                  "  if fAtk > fDef",
                  *("    " + line for f in CHAIN for line in when(
                      f"o{i} == {f}", [f"set fLost{f} to fLost{f} + 1", f"set fFall{f} to fFall{f} + fG"])),
                  f"    set o{i} to iAtk",
                  f'    AuxVarSetFlt "_MF_O{i}" iAtk 0 player',
                  f'    AuxVarSetFlt "_MF_L{i}" (fTick + {OCCUPATION_TICKS}) 0 player',
                  *("    " + x for x in site_hit(i)),
                  f"    set fG to {base}"]
            for f in FREE:
                short = FACTIONS[f][0]
                L += [f"    if iAtk == {f}", "      " + ops_line(f"{short} takes {name}"), "    endif"]
            L += [f'    WriteStringToFile "mf_war.log" 1 "%g %g {i} 1%r" fTick iAtk',
                  "  else",
                  f"    set fG to fG - {FAILED_ATTACK}",
                  "    if fG < 4", "      set fG to 4", "    endif",
                  *("    " + line for f in CHAIN for line in when(f"o{i} == {f}", [f"set fFall{f} to fFall{f} + {FAILED_ATTACK}"])),
                  f'    WriteStringToFile "mf_war.log" 1 "%g %g {i} 0%r" fTick iAtk',
                  "  endif",
                  "endif"]
        L.append(f'AuxVarSetFlt "_MF_G{i}" fG 0 player')
    for f in CHAIN:
        L += [add(f"*_MF_Lost{f}", f"fLost{f}"), add(f"*_MF_Fall{f}", f"fFall{f}")]
    return function(variables, L)


def draw_chunk(slots) -> str:
    """Rename and reveal the map markers, count holdings, and append to the dashboard's state file."""
    variables = ["float fO", "float fG", "ref rM"] + [f"float c{f}" for f in FACTIONS]
    L = [f"set c{f} to 0" for f in FACTIONS]
    for i in slots:
        name = REGIONS[i]["name"]
        L += [f'set fO to AuxVarGetFlt "_MF_O{i}" 0 player',
              f'set fG to AuxVarGetFlt "_MF_G{i}" 0 player',
              f'set rM to GetFormFromMod "FalloutNV.esm" "{REGIONS[i]["marker"]}"',
              "rM.SetMapMarkerVisible 1",
              "if fO == 0", f'  rM.SetMapMarkerName "[---] {name}"', "endif"]
        for f, (short, *_) in FACTIONS.items():
            tag = f"{short} HQ" if f == REGIONS[i]["hq"] else f"{short} CP" if REGIONS[i]["cp"] else short
            L += [f"if fO == {f}", f'  rM.SetMapMarkerName "[{tag}] {name}"', f"  set c{f} to c{f} + 1", "endif"]
        if name == RUIN:
            L += when(f'{aux("_MF_Ruin")} == 0', [f'rM.SetMapMarkerName "[{FACTIONS[NCR][0]}] {name}"'],
                      [*when("fO == 0", [f'rM.SetMapMarkerName "[destroyed] {name}"']),
                       *(line for f, (short, *_) in FACTIONS.items()
                         for line in when(f"fO == {f}", [f'rM.SetMapMarkerName "[{short}] {name} (destroyed)"']))])
        L.append(f'WriteStringToFile "mf_state.txt" 1 "R {i} %g %g%r" fO fG')
    L += [f'AuxVarSetFlt "*_MF_C{f}" (AuxVarGetFlt "*_MF_C{f}" 0 player + c{f}) 0 player' for f in FACTIONS]
    return function(variables, L)


def init_chunk(slots) -> str:
    L = []
    for i in slots:
        L += [f'AuxVarSetFlt "_MF_O{i}" {REGIONS[i]["owner"]} 0 player',
              f'AuxVarSetFlt "_MF_G{i}" {MAIN_HOST.get(REGIONS[i]["name"], REGIONS[i]["garrison"])} 0 player',
              f'AuxVarSetFlt "_MF_Z{i}" {REGIONS[i]["fort"]} 0 player',
              f'AuxVarSetFlt "_MF_L{i}" 0 0 player', put(f"_MF_Kp{i}", 0), put(f"_MF_Wp{i}", 0)]
    if INDEX[RUIN] in slots:       # empty ruins, locked until seen
        L += [put(f"_MF_O{INDEX[RUIN]}", 0), put(f"_MF_G{INDEX[RUIN]}", 0), put(f"_MF_L{INDEX[RUIN]}", 999999)]
    if 0 in slots:
        L += [put("_MF_Ruin", 0)]
        for f, res in RESOURCES.items():
            start = {"Man": res["manpower"], "Sup": res["supplies"], "Mor": res["morale"], "Wait": 0, "Pool": 0,
                     "Cut": 0, "Dead": 0}
            L += [put(f"_MF_{key}{f}", value) for key, value in start.items()]
    return function([], L)


def raid_floor(i: int) -> int:
    """What hit-and-run cannot go below: wagon guards on the road stay with their post."""
    return REGIONS[i]["garrison"] * 3 // 4 if i in dict(ROUTES[NCR]) else 4


DEFENCE = f"GetRandomPercent < {DRIVE_OFF[0]} + fZ * {DRIVE_OFF[1]} + fKp * {CHECKPOINT[1]} + fEye * {WATCH_POST[1]}"


def works(i: int) -> list[str]:
    """fKp: a checkpoint stands at this place. fEye: a watch post here or next door sees the raid coming."""
    L = [f'set fKp to {aux(f"_MF_Kp{i}")}', f'set fEye to {aux(f"_MF_Wp{i}")}']
    for n in REGIONS[i]["near"]:
        L += when(f'{aux(f"_MF_Wp{n}")} == 1', ["set fEye to 1"])
    return L


def strike_chunk(slots) -> str:
    """Legion hit-and-run: it bleeds a garrison and burns stores but holds nothing."""
    needed = sorted(set(slots) | {n for i in slots for n in REGIONS[i]["near"]})
    road = dict(ROUTES[NCR])
    variables = [f"float {v}" for v in ("fTick", "fChance", "fP", "fVul", "fG", "fHit", "fRaid", "fFall", "fBurn", "fLoss", "fZ", "fKp", "fEye", "fHorror")]
    variables += [f"float o{i}" for i in needed] + [f"float fP{g}" for g in sorted({NCR, *HARASS, *OUTSKIRTS})] + ["ref rOff"]
    L = [f'set fTick to AuxVarGetFlt "_MF_Tick" 0 player', 'set fChance to AuxVarGetFlt "*_MF_Chance" 0 player',
         f'set fP to AuxVarGetFlt "*_MF_P{LEGION}" 0 player', "set fVul to 1", "set fRaid to 0", "set fFall to 0",
         "set fBurn to 0", "set fLoss to 0", "set fHorror to 0"]
    L += [f'set fP{g} to AuxVarGetFlt "*_MF_P{g}" 0 player' for g in sorted({NCR, *HARASS, *OUTSKIRTS})]
    for form in VULPES:
        L += [f'set rOff to GetFormFromMod "FalloutNV.esm" "{form}"', "if GetDeadCount rOff > 0", "  set fVul to 0", "endif"]
    L += [f'set o{i} to AuxVarGetFlt "_MF_O{i}" 0 player' for i in needed]
    for i in slots:
        name = REGIONS[i]["name"]
        body = ["set fHit to 0"]
        beside = " || ".join(f"o{n} == {LEGION}" for n in REGIONS[i]["near"])
        if beside:
            body += when(beside, [f"if GetRandomPercent < fChance * {STRIKE * (2 if i in road else 1)}",
                                  "  set fHit to 1", "endif"])
        if i in road:
            body += when("fHit == 0 && fVul == 1",
                         [f"if GetRandomPercent < fChance && GetRandomPercent < {INFILTRATE}", "  set fHit to 1", "endif"])
        hurt = [f'set fG to AuxVarGetFlt "_MF_G{i}" 0 player', "set fHit to 3 + GetRandomPercent / 34",
                *works(i), f'set fZ to AuxVarGetFlt "_MF_Z{i}" 0 player',
                # the wagons burn even if the post holds, unless a checkpoint guards them
                *(when("fKp == 0", ["set fBurn to fBurn + 1"]) if i in road else [])]
        bled = [f"if fG - fHit < {raid_floor(i)}", f"  set fHit to fG - {raid_floor(i)}", "endif",
                "if fHit < 0", "  set fHit to 0", "endif",
                f'AuxVarSetFlt "_MF_G{i}" (fG - fHit) 0 player', "set fFall to fFall + fHit", "set fRaid to fRaid + 1",
                f'WriteStringToFile "mf_ops.log" 1 "tick %g: Legion raiders strike {name}%r" fTick',
                *when(f"GetRandomPercent < {TERROR_ODDS}",
                      ["set fHorror to fHorror + 1",
                       f'WriteStringToFile "mf_ops.log" 1 "tick %g: the Legion leaves crosses at {name}%r" fTick'])]
        beaten = ["set fLoss to fLoss + fHit",
                  f'WriteStringToFile "mf_ops.log" 1 "tick %g: the raid on {name} is driven off%r" fTick']
        body += when("fHit == 1", [*hurt, *when(DEFENCE, beaten, bled)])
        L += [f"; {name}", *when(f"o{i} == {NCR} && fP > 0 && fChance > 0", body)]
        L += covert(i)
    first = next(n for n, line in enumerate(L) if line.startswith("; "))
    L[first:first] = [*when(f'{aux("_MF_Raids")} == 1', ["set fChance to fChance * 2"]),      # the menu's setting
                      *when(f'{aux("_MF_Raids")} == 2', ["set fChance to 0"])]
    L += [f'AuxVarSetFlt "{key}" (AuxVarGetFlt "{key}" 0 player + {value}) 0 player' for key, value in
          (("*_MF_Raid", "fRaid"), (f"*_MF_Fall{NCR}", "fFall"), ("*_MF_Burn", "fBurn"),
           (f"*_MF_Fall{LEGION}", "fLoss"), ("*_MF_Horror", "fHorror"))]
    return function(variables, L)


def covert(i: int) -> list[str]:
    """Strikes that bleed a post and leave: gangs on the NCR's back lines, NCR rangers on Legion posts."""
    name = REGIONS[i]["name"]

    def strike(floor: int, fallen: str, text: str) -> list[str]:
        return [f'set fG to AuxVarGetFlt "_MF_G{i}" 0 player', "set fHit to 3 + GetRandomPercent / 34",
                *when(f"fG - fHit < {floor}", [f"set fHit to fG - {floor}"]), *when("fHit < 0", ["set fHit to 0"]),
                f'AuxVarSetFlt "_MF_G{i}" (fG - fHit) 0 player', f"set {fallen} to {fallen} + fHit",
                f'WriteStringToFile "mf_ops.log" 1 "tick %g: {text} {name}%r" fTick']

    L = []
    for gang, places in HARASS.items():
        if name in places:
            L += when(f"o{i} == {NCR} && fP{gang} > 0 && GetRandomPercent < fChance * {HARASS_ODDS}",
                      strike(raid_floor(i), "fFall", f"{FACTIONS[gang][0]} harass"))
    for gang, places in OUTSKIRTS.items():
        if name in places:
            L += when(f"o{i} != 0 && o{i} != {gang} && fP{gang} > 0 && GetRandomPercent < fChance * {HARASS_ODDS}",
                      strike(6, "fFall", f"{FACTIONS[gang][0]} prey on"))
    for _guard, (text, places, odds) in GUARDS.items():
        if name in places:
            for army, fallen in ((NCR, "fFall"), (LEGION, "fLoss")):
                L += when(f"o{i} == {army} && GetRandomPercent < fChance * {odds}", strike(raid_floor(i) if army == NCR else 4, fallen, text))
    for _helper, home in RELIEF.items():
        if i in REGIONS[INDEX[home]]["near"]:
            L += when(f"o{i} != 0", [f'set fG to AuxVarGetFlt "_MF_Cd{i}" 0 player + {RELIEF_GAIN}',
                                     *when("fG > 100", ["set fG to 100"]), put(f"_MF_Cd{i}", "fG")])
    if name not in MAIN_HOST:
        L += when(f"o{i} == {LEGION} && fP{NCR} > 0 && GetRandomPercent < fChance * {RANGER_ODDS}",
                  strike(4, "fLoss", "NCR rangers hit"))
    return L


def raid_chunk(slots) -> str:
    """A raiding party sent by order arrives: it bleeds an NCR garrison, or moves into empty ground."""
    L = [f'set fTick to {aux("_MF_Tick")}', f'set fRd to {aux("*_MF_Rd")}']
    road = dict(ROUTES[NCR])
    for i in slots:
        name = REGIONS[i]["name"]
        hit = [f'set fG to {aux(f"_MF_G{i}")}', "set fHurt to 3 + GetRandomPercent / 34",
               *works(i), f'set fZ to {aux(f"_MF_Z{i}")}',
               *(when("fKp == 0", [add("*_MF_Burn", 1)]) if i in road else [])]
        bled = [*when(f"fG - fHurt < {raid_floor(i)}", [f"set fHurt to fG - {raid_floor(i)}"]),
                *when("fHurt < 0", ["set fHurt to 0"]), put(f"_MF_G{i}", "(fG - fHurt)"), put("*_MF_Back", "(fMen - 2)"),
                add("*_MF_Raid", 1), add(f"*_MF_Fall{NCR}", "fHurt"), ops_line(f"Legion raiders strike {name}")]
        beaten = [put("*_MF_Back", "(fMen - fHurt)"), add(f"*_MF_Fall{LEGION}", "fHurt"),
                  ops_line(f"the raid on {name} is driven off")]
        hit += when(DEFENCE, beaten, bled)
        move_in = [put(f"_MF_O{i}", LEGION), put(f"_MF_G{i}", "fMen"), put("*_MF_Back", 0), *site_hit(i),
                   ops_line(f"the Legion moves into empty {name}"),
                   f'WriteStringToFile "mf_war.log" 1 "%g {LEGION} {i} 1%r" fTick']
        L += [f"; {name}", *when(f"fRd == {i + 1}",
                                 [put("*_MF_Rd", 0), f'set fMen to {aux("*_MF_Men")}', f'set fO to {aux(f"_MF_O{i}")}',
                                  put("*_MF_Back", "fMen"),
                                  *when("fMen > 0", [*when(f'fO == {NCR} && {aux("_MF_Raids")} != 2', hit),     # menu: raids off
                                                    *when("fO == 0", move_in)])])]
    return function([f"float {v}" for v in ("fTick", "fRd", "fMen", "fO", "fG", "fHurt", "fZ", "fKp", "fEye")], L)


def courier() -> str:
    """War phase and faction strength, read from the courier's quests and from dead leaders."""
    variables = ["float fPhase", "float fForce", "float fLead", "float fCnt", "float fTick", "ref rOff"]
    L = [f'set fTick to {aux("_MF_Tick")}', "set fPhase to 0"]
    for quest, phase in PHASE_QUESTS:
        L += [f'set rOff to GetFormFromMod "FalloutNV.esm" "{quest}"',     # editor ids do not resolve at load
              "if GetQuestCompleted rOff", f"  set fPhase to {phase}", "endif"]
    L += ['set fForce to AuxVarGetFlt "*_MF_Force" 0 player',     # F11 test override
          "if fForce > 0", "  set fPhase to fForce - 1", "endif",
          'if fPhase != AuxVarGetFlt "_MF_Phase" 0 player',
          '  AuxVarSetFlt "_MF_Phase" fPhase 0 player']
    for n, label in enumerate(PHASES):
        L += [f"  if fPhase == {n}", f'    WriteStringToFile "mf_ops.log" 1 "tick %g: war phase {label}%r" fTick', "  endif"]
    L.append("endif")
    for n, chance in enumerate(CHANCE):
        L += [f"if fPhase == {n}", f'  AuxVarSetFlt "*_MF_Chance" {chance} 0 player', "endif"]
    for f in ATTACKERS:
        L.append(f"set fLead to {FACTIONS[f][2]}")
        for owner, quest, percent in QUEST_POWER:
            if owner == f:
                L += [f'set rOff to GetFormFromMod "FalloutNV.esm" "{quest}"',
                      "if GetQuestCompleted rOff", f"  set fLead to fLead * {percent} / 100", "endif"]
        L.append("set fCnt to 0")
        for _, npc in LEADERS[f]:
            L += [f'set rOff to GetFormFromMod "FalloutNV.esm" "{npc}"',
                  "if GetDeadCount rOff > 0", f"  set fLead to fLead * {LEADER_DEAD} / 100",
                  "  set fCnt to fCnt + 1", "endif"]
        # broken = every named leader dead (Papa Khan has two forms, one of them in use)
        L += [f'AuxVarSetFlt "*_MF_B{f}" 0 0 player',
              f"if fCnt >= {len({name for name, _ in LEADERS[f]})}", f'  AuxVarSetFlt "*_MF_B{f}" 1 0 player', "endif"]
        L += [f'if AuxVarGetFlt "*_MF_C{f}" 0 player >= {cap(f)}', "  set fLead to 0", "endif",
              f'AuxVarSetFlt "*_MF_P{f}" fLead 0 player']
    return function(variables, L)


def force_phase() -> str:
    """F11, for testing: automatic -> standstill -> skirmishes -> open war."""
    L = ['set fForce to AuxVarGetFlt "*_MF_Force" 0 player + 1',
         "if fForce > 3", "  set fForce to 0", "endif",
         'AuxVarSetFlt "*_MF_Force" fForce 0 player',
         'AuxVarSetFlt "*_MF_Dirty" 1 0 player',
         'if fForce == 0', '  WriteStringToFile "mf_ui.log" 1 "War phase follows your quests%r"', "endif"]
    for n, label in enumerate(PHASES):
        L += [f"if fForce == {n + 1}", f'  WriteStringToFile "mf_ui.log" 1 "War phase forced: {label}%r"', "endif"]
    return function(["int iKey", "float fForce"], L, "iKey")


# Checkpoint props, all vanilla forms. (form, right, forward, turn, lift) from the player, across the
# direction they face. lift raises forms whose origin is not at their base.
BARRIER = [("0213F2", -260, 500, 90, 0), ("0213F2", 260, 500, 90, 0),        # sandbag walls, gap between
           ("05F342", -80, 340, 90, 0), ("05F342", 80, 660, 90, 0),          # jersey barriers, staggered
           ("0E849C", -330, 640, 0, 0), ("0F2174", 300, 580, 0, 0)]          # fire barrel, ammo box
STYLES = [
    ("NCR", [("10C949", -460, 500, 180, 329), ("10C949", 460, 500, 180, 329),   # NCR flags
             ("0213F2", -400, 620, 0, 0), ("1384B4", 750, 720, 90, 0)]),        # side wall, tent
    ("Legion", [("12A9A8", -460, 500, 180, 4), ("12A9A8", 460, 500, 180, 4),    # Legion banners
                ("128FF5", -640, 320, 180, 0), ("128F26", 760, 760, 90, 0)]),   # crucifix, soldiers' tent
    ("Great Khans", [("13F406", -460, 500, 180, 4), ("13F406", 460, 500, 180, 4),
                     ("0E8688", 800, 760, 0, 0)]),                              # Khan tent
    ("neutral", []),
]
PROP_SLOTS = max(len(BARRIER) + len(extra) for _, extra in STYLES)


def checkpoint_preview() -> str:
    """F7: build a checkpoint in front of the player, cycling faction styles, then remove it."""
    variables = ["int iKey", "float fStyle", "float fAng", "float fHeadingSin", "float fHeadingCos",
                 "float fX", "float fY", "float fPosZ", "float fTurn", "ref rProp", "ref rBase"]
    L = []
    for n in range(PROP_SLOTS):
        L += [f'set rProp to AuxVarGetRef "_MF_Prop{n}" 0 player', "if rProp", "  rProp.Disable", "  rProp.MarkForDelete",
              f'  AuxVarErase "_MF_Prop{n}" -1 player', "endif"]
    L += ['set fStyle to AuxVarGetFlt "_MF_Style" 0 player + 1',
          f"if fStyle > {len(STYLES)}", "  set fStyle to 0", "endif",
          'AuxVarSetFlt "_MF_Style" fStyle 0 player',
          'if fStyle == 0', '  WriteStringToFile "mf_checkpoints.txt" 1 "Checkpoint preview props removed%r"', "endif",
          "set fAng to player.GetAngle Z", "set fHeadingSin to dSin fAng", "set fHeadingCos to dCos fAng"]
    for s, (label, extra) in enumerate(STYLES, 1):
        L.append(f"if fStyle == {s}")
        for n, (form, right, forward, turn, lift) in enumerate(BARRIER + extra):
            L += [f'  set rBase to GetFormFromMod "FalloutNV.esm" "{form}"',
                  "  set rProp to player.PlaceAtMe rBase 1",
                  f"  set fX to {right} * fHeadingCos + {forward} * fHeadingSin",
                  f"  set fY to {forward} * fHeadingCos - {right} * fHeadingSin",
                  f"  set fPosZ to {lift}",
                  f"  set fTurn to fAng + {turn}",
                  "  rProp.MoveTo player fX fY fPosZ",
                  "  rProp.SetAngle Z fTurn",
                  "  rProp.Disable",       # redraw statics at their new place
                  "  rProp.Enable",
                  f'  AuxVarSetRef "_MF_Prop{n}" rProp 0 player',
                  "  set fX to rProp.GetPos X", "  set fY to rProp.GetPos Y", "  set fPosZ to rProp.GetPos Z",
                  f'  WriteStringToFile "mf_checkpoints.txt" 1 "  prop {form} {right} {forward}: %g %g %g%r" fX fY fPosZ']
        L += [f'  WriteStringToFile "mf_checkpoints.txt" 1 "Checkpoint preview: {label}%r"',
              "  set fX to player.GetPos X", "  set fY to player.GetPos Y", "  set fPosZ to player.GetPos Z",
              f'  WriteStringToFile "mf_checkpoints.txt" 1 "{label}: x %g y %g z %g angle %g%r" fX fY fPosZ fAng',
              "endif"]
    return function(variables, L, "iKey")


def ops_line(text: str, args: str = "") -> str:
    return f'WriteStringToFile "mf_ops.log" 1 "tick %g: {text}%r" fTick{args}'


STALL = 4              # extra war ticks (a day) a message waits when the officer who should pass it on is dead
ACTIONS = {1: "defend", 2: "attack", 3: "fortify", 4: "raid"}


def aux(name: str) -> str:
    return f'AuxVarGetFlt "{name}" 0 player'


def put(name: str, value) -> str:
    return f'AuxVarSetFlt "{name}" {value} 0 player'


def site_hit(i: int) -> list[str]:
    """A place changing hands scars it: condition keeps 60%, and the capture is counted (history)."""
    return [put(f"_MF_Cd{i}", f'(AuxVarGetFlt "_MF_Cd{i}" 0 player * 0.6)'),
            put(f"_MF_Hc{i}", f'(AuxVarGetFlt "_MF_Hc{i}" 0 player + 1)'), put(f"_MF_Pj{i}", 0)]


BUILD_RESERVE, BUILD_COST, BUILD_TICKS, BUILD_CHANCE = 150, 30, 4, 12   # shortcut: untuned; needs the 50-seed balance run
REPAIR_COST, REPAIR_BELOW, REPAIR_GAIN = 15, 80, 20


def build_chunk(slots) -> str:
    """Development projects for the two armies: spend surplus supplies, take BUILD_TICKS war ticks, stop while the place
    is cut off (supply factor 0.75 or below), vanish if it is captured (site_hit). Repairs run first and are instant. Others do not build yet."""
    L = ['set fTick to ' + aux("_MF_Tick")]
    for i in slots:
        r = REGIONS[i]; name = r["name"]; top = SITE_TYPES[SITES[name][0]]
        L += [f"; {name}", f'set fO to {aux(f"_MF_O{i}")}', f'set fQ to {aux(f"*_MF_Q{i}")}',
              *when(f"(fO == {NCR} || fO == {LEGION}) && {aux(f'_MF_L{i}')} <= fTick", [
                  f'set fPj to {aux(f"_MF_Pj{i}")}', f'set fDv to {aux(f"_MF_Dv{i}")}', f'set fCd to {aux(f"_MF_Cd{i}")}',
                  *("; the army's stores" and [f'if fO == {NCR}', f'  set fSup to {aux(f"_MF_Sup{NCR}")}', "else",
                                              f'  set fSup to {aux(f"_MF_Sup{LEGION}")}', "endif"]),
                  *when("fPj > 0", when("fQ > 0.8", [
                      "set fPj to fPj - 1", put(f"_MF_Pj{i}", "fPj"),
                      *when("fPj == 0", [put(f"_MF_Dv{i}", "(fDv + 1)"), put(f"_MF_Hs{i}", f"(fTick)"),
                                         ops_line(f"{name} is built up")])]),
                       [*when(f"fCd < {REPAIR_BELOW} && fSup >= {BUILD_RESERVE}", [
                           put(f"_MF_Cd{i}", f"(fCd + {REPAIR_GAIN})"), "set fCost to " + str(REPAIR_COST)]),
                        *when(f"fCd >= {REPAIR_BELOW} && fDv < {top} && fQ > 0.8 && fSup >= {BUILD_RESERVE + BUILD_COST} "
                              f"&& GetRandomPercent < {BUILD_CHANCE}",
                              [put(f"_MF_Pj{i}", BUILD_TICKS), "set fCost to " + str(BUILD_COST)]),
                        *when("fCost > 0", [*when(f"fO == {NCR}", [add(f"_MF_Sup{NCR}", "(0 - fCost)")]),
                                            *when(f"fO == {LEGION}", [add(f"_MF_Sup{LEGION}", "(0 - fCost)")]),
                                            "set fCost to 0"])])])]
    return function([f"float {v}" for v in ("fTick", "fO", "fQ", "fPj", "fDv", "fCd", "fSup", "fCost")], L)


# The Strip's families and Freeside's powers. Rules, not armies: each acts the way the directive's doctrine says.
# odds are percent per war tick (Omertas: times the phase's attack chance); effects are small and bounded.
FAMILY_SKIM, FAMILY_CONTRACT, FAMILY_GUARD, FAMILY_PATRON, KINGS_MEND = 3, 8, 10, 10, 10


def families() -> str:
    """Once a war tick: Omertas skim NCR convoys, Van Graffs sell arms to the NCR, the Chairmen back the Strip's
    garrison, White Glove patronage mends the casinos, the Kings look after Freeside. Each only while it holds its place."""
    def at(name):
        return INDEX[name]

    def held(name, faction):
        return f'AuxVarGetFlt "_MF_O{at(name)}" 0 player == {faction}'

    strip = at("The Strip")
    L = ['set fTick to ' + aux("_MF_Tick"), 'set fChance to ' + aux("*_MF_Chance")]
    L += when(f'fChance > 0 && ({held("NCR Sharecropper Farms", NCR)} || {held("Crimson Caravan Company", NCR)}) && '
              f'{held("Gomorrah", 14)} && GetRandomPercent < fChance * {FAMILY_SKIM}',
              ['set fSup to ' + aux(f"_MF_Sup{NCR}") + " - 3", *when("fSup < 0", ["set fSup to 0"]), put(f"_MF_Sup{NCR}", "fSup"),
               ops_line("Omertas smugglers skim an NCR convoy")])
    L += when(f'{held("Silver Rush", 18)} && GetRandomPercent < {FAMILY_CONTRACT}',
              ['set fSup to ' + aux(f"_MF_Sup{NCR}") + " + 2", *when(f"fSup > {SUPPLY_CAP}", [f"set fSup to {SUPPLY_CAP}"]),
               put(f"_MF_Sup{NCR}", "fSup"), ops_line("a Van Graff arms contract reaches the NCR")])
    L += when(f'{held("The Tops", 16)} && {held("The Strip", 3)} && GetRandomPercent < {FAMILY_GUARD}',
              [f'set fG to {aux(f"_MF_G{strip}")}', *when(f"fG < {REGIONS[strip]['garrison']}", [put(f"_MF_G{strip}", "(fG + 1)"),
               ops_line("Chairmen security reinforces the Strip")])])
    for name in ("The Strip", "Lucky 38", "Gomorrah", "The Tops", "Ultra-Luxe"):
        i = at(name)
        L += when(f'{held("Ultra-Luxe", 15)} && GetRandomPercent < {FAMILY_PATRON}',
                  [f'set fG to {aux(f"_MF_Cd{i}")}', *when("fG < 100", [f"set fG to fG + 5", *when("fG > 100", ["set fG to 100"]),
                   put(f"_MF_Cd{i}", "fG")])])
    for name in ("Freeside's East Gate", "Atomic Wrangler"):
        i = at(name)
        L += when(held("King's School of Impersonation", 17),
                  [f'set fG to {aux(f"_MF_Cd{i}")} + {KINGS_MEND}', *when("fG > 100", ["set fG to 100"]), put(f"_MF_Cd{i}", "fG")])
        L += when(f'{held("King\'s School of Impersonation", 17)} && GetRandomPercent < {FAMILY_GUARD}',
                  [f'set fG to {aux(f"_MF_G{i}")}', *when(f"fG < {REGIONS[i]['garrison']}", [put(f"_MF_G{i}", "(fG + 1)"),
                   ops_line("the Kings patrol Freeside")])])
    return function(["float fTick", "float fChance", "float fSup", "float fG"], L)


def sites() -> str:
    """One-time setup of per-place state. A save that already has a place's state is left alone; places added later
    (BASE_PLACES on) start from the map the first time they are seen, so old campaigns keep their war."""
    L = ['set fInit to AuxVarGetFlt "_MF_SiteInit" 0 player']
    for i, r in enumerate(REGIONS):
        known = 1 if i < BASE_PLACES else 2         # SiteInit 1 = the original places, 2 = all
        body = [put(f"_MF_Dv{i}", SITES[r["name"]][1]), put(f"_MF_Cd{i}", 100), put(f"_MF_Hc{i}", 0)]
        if i >= BASE_PLACES:
            body += [put(f"_MF_O{i}", r["owner"]), put(f"_MF_G{i}", r["garrison"]), put(f"_MF_Z{i}", r["fort"]),
                     put(f"_MF_L{i}", 0), put(f"_MF_Kp{i}", 0), put(f"_MF_Wp{i}", 0)]
        L += when(f"fInit < {known}", body)
    L += [put("_MF_SiteInit", 2)]
    return function(["float fInit"], L)


def when(condition: str, body: list[str], other: list[str] | None = None) -> list[str]:
    tail = ["else", *("  " + line for line in other)] if other else []
    return [f"if {condition}", *("  " + line for line in body), *tail, "endif"]


def officer_form(name: str) -> str | None:
    """An officer's record. The war rules use short names ("Colonel Moore"); the army list has full ones."""
    if name in LEGION_OFFICERS:
        return f'GetFormFromMod "FalloutNV.esm" "{LEGION_OFFICERS[name]}"'
    if name in ("the Nelson decanus", "the Fort's decanus"):
        return None                          # nobody in the game to die
    rank, *_, last = name.split()
    full = name if name in OFFICERS else next(n for n in OFFICERS if n.split()[0] == rank and n.split()[-1] == last)
    mod, _, formid = OFFICERS[full].rpartition(":")
    return f'GetFormFromMod "{mod or "FalloutNV.esm"}" "{formid}"'


# Officer hunters: Oliver's rangers and Caesar's frumentarii, two teams each. A kill leaves that command short an
# officer for a while, so its orders crawl. A rule of the war only: no one in the world is touched, because the
# Legion's officers are the game's own quest characters.
HUNTERS = {NCR: ("an NCR ranger team", "1300A9"), LEGION: ("the frumentarii", "121FEF")}    # name, who sends them
HUNT_TEAMS = 2
HUNT_ODDS = 4             # percent per team per war tick: about one kill every three days for each side
HUNT_LOSS = 3             # percent that the team does not come back
HUNT_RESPAWN = 16         # ticks until a new team is ready
OFFICER_GONE = 12         # ticks until the dead officer is replaced
OFFICER_MORALE = 3
COMMANDERS = {f: [n for colonel, companies in ORG[f][1] for n in (colonel, *(c for c, _ in companies))
                  if n != "Captain Jinx"] for f in CHAIN}              # a friend of the author is left alone
GONE = {n: x for x, n in enumerate(n for f in CHAIN for n in COMMANDERS[f])}
HUNT_PARTS = [f"hunt_{n}" for n in range(len(CHAIN) * HUNT_TEAMS)]     # one team a file: compiled size cap


def victim(commander: str) -> list[str]:
    """Aux keys of the people a hunter may kill for this commander. Only characters this mod added: the platoon
    lieutenant at his first post, or our Legion decani on his ground. Never a character from the game itself."""
    faction, places = next((f, [p for c, ps in companies if commander in (colonel, c) for p in ps])
                           for f in CHAIN for colonel, companies in ORG[f][1]
                           if commander in (colonel, *(c for c, _ in companies)))
    if faction == LEGION:
        posts = {site: i for i, (_, site) in enumerate(LEGION_DECANI)}
        return [f"_MF_Work{INDEX[p]}Lg_0" for p in places if p in posts and p in GARRISON.get("legion", {})]
    for place in places:
        for n, (name, post) in enumerate(NEW_OFFICERS):
            if post == place and name.startswith("Lieutenant"):
                return [f"_MF_Officer{n}"]
    return []


def hunt(part: int) -> str:
    faction, team = CHAIN[part // HUNT_TEAMS], part % HUNT_TEAMS
    foe = next(f for f in CHAIN if f != faction)
    team_name, leader = HUNTERS[faction]
    targets = COMMANDERS[foe]
    L = [f'set fTick to {aux("_MF_Tick")}', f'set rOff to GetFormFromMod "FalloutNV.esm" "{leader}"']
    teams = []
    for who in targets if team == 0 else []:        # a dead officer's post is filled again
        mark = f"_MF_Gone{GONE[who]}"
        for key in victim(who):              # shortcut: the same person comes back, standing in for the replacement
            L += [f'set rVic to AuxVarGetRef "{key}" 0 player',
                  *when("rVic", when(f"rVic.GetDead && fTick >= {aux(mark)} && {aux('_MF_Slain' + key[3:])} == 1",
                                     [put("_MF_Slain" + key[3:], 0), "rVic.Resurrect"]))]
    for team in (team,):
        ready = f"_MF_Hunt{faction}{team}"
        kill = ["set fPick to GetRandomPercent"]
        for k, who in enumerate(targets):
            mark = f"_MF_Gone{GONE[who]}"
            low, high = 100 * k // len(targets), 100 * (k + 1) // len(targets)
            dies = []
            for key in victim(who):          # only out of the player's sight; the body is found later
                dies += [f'set rVic to AuxVarGetRef "{key}" 0 player',
                         *when("rVic", when("rVic.GetDead == 0 && player.GetDistance rVic > 5000",
                                            ["rVic.Kill", put("_MF_Slain" + key[3:], 1)]))]
            kill += when(f"fPick >= {low} && fPick < {high} && fTick >= {aux(mark)}",
                         [put(mark, f"(fTick + {OFFICER_GONE})"), *dies,
                          f'set fMor to {aux(f"_MF_Mor{foe}")} - {OFFICER_MORALE}',
                          *when(f"fMor < {MORALE_FLOOR}", [f"set fMor to {MORALE_FLOOR}"]), put(f"_MF_Mor{foe}", "fMor"),
                          ops_line(f"{team_name} kills an officer on the staff of {who}")])
        teams += when(f"fTick >= {aux(ready)}",
                      ["set fChance to GetRandomPercent",
                       *when(f"fChance < {HUNT_ODDS}", kill),
                       *when(f"fChance >= {HUNT_ODDS} && fChance < {HUNT_ODDS + HUNT_LOSS}",
                             [put(ready, f"(fTick + {HUNT_RESPAWN})"),
                              ops_line(f"{team_name} does not come back")])])
    L += when(f'{aux("_MF_Phase")} > 0 && {aux("_MF_Raids")} != 2', when("GetDeadCount rOff == 0", teams))
    return function(["float fTick", "float fChance", "float fPick", "float fMor", "ref rOff", "ref rVic"], L)


# Successors (directive 13.2-13.3). A dead officer's command goes to a named living officer after the usual wait: a colonel's
# to the best of that command's captains, a captain's to the lieutenant or decanus this mod posted on his ground.
# shortcut: the heir keeps the command's ambition and duty; give heirs their own when they need to behave differently.


def heirs(officer: str) -> list[tuple[str, str, str]]:
    """Who may take over from this officer, best first: (name, record or "", placed-reference key or "")."""
    for _, colonel, units in COMMANDS:
        if officer == colonel:
            captains = sorted((c for c, _ in units if c != "Captain Jinx"), key=lambda c: -SKILL.get(c, 80))
            return [(c, officer_form(c) or "", "") for c in captains]
    named = []
    for key in victim(officer):
        if key.startswith("_MF_Officer"):
            named.append((NEW_OFFICERS[int(key[len("_MF_Officer"):])][0], "", key))
        else:
            site = int(key[len("_MF_Work"):-len("Lg_0")])
            named.append((next(n for n, p in LEGION_DECANI if p == REGIONS[site]["name"]), "", key))
    return named


def skill(officer: str) -> list[str]:
    """Set fSk to the skill of whoever holds this post now."""
    L = [f"set fSk to {SKILL.get(officer, 80)}"]
    if officer in GONE and officer_form(officer):
        L += when(f'{aux(f"_MF_Heir{GONE[officer]}")} > 0', [f'set fSk to {aux(f"_MF_Skill{GONE[officer]}")}'])
    return L


def succession(k: int) -> str:
    faction, colonel, units = COMMANDS[k]
    L = [f'set fTick to {aux("_MF_Tick")}']
    for officer in (colonel, *(c for c, _ in units)):
        if officer not in GONE or not officer_form(officer):
            continue
        n = GONE[officer]
        dead, held = f"_MF_Fell{n}", f"_MF_Heir{n}"      # not _MF_Dead: that is each army's fallen
        look, take = [f"set fHeir to {aux(held)}"], []
        for m, (name, record, key) in enumerate(heirs(officer), 1):
            alive = ["set fAlive to 1"]
            if record:
                alive += [f"set rOff to {record}", *when("GetDeadCount rOff > 0", ["set fAlive to 0"])]
            if key:           # a hunter's kill is made good later (see hunt); only a real death passes the post on
                alive += [f'set rVic to AuxVarGetRef "{key}" 0 player',
                          *when("rVic", when(f"rVic.GetDead && {aux('_MF_Slain' + key[3:])} == 0", ["set fAlive to 0"]))]
            look += when(f"fHeir == {m}", [*alive, *when("fAlive == 0", [
                "set fHeir to 0", put(held, 0), put(dead, "fTick"), ops_line(f"{name}, who took over from {officer}, is dead")])])
            promoted = ["set fHeir to " + str(m), put(held, m), "set fT to 50 + GetRandomPercent / 2", put(f"_MF_Skill{n}", "fT"),
                        ops_line(f"{name} takes over from {officer}")]
            if officer == colonel:      # a new man carries no old grudge
                promoted += [put(f"_MF_Loy{k}", TRAITS[colonel][2]), put(f"_MF_Fav{k}", 0)]
            take += when("fHeir == 0", [*alive, *when("fAlive == 1", promoted)])
        first = [put(dead, "fTick"), ops_line(f"{officer} is dead")]
        L += [f"; {officer}", f"set rOff to {officer_form(officer)}",
              *when("GetDeadCount rOff > 0",
                    [*look, f"set fDied to {aux(dead)}",
                     *when("fHeir == 0 && fDied == 0", first),
                     *when(f"fHeir == 0 && fDied > 0 && fTick >= fDied + {OFFICER_GONE}", take)])]
    return function(["float fTick", "float fHeir", "float fDied", "float fAlive", "float fT", "ref rOff", "ref rVic"], L)


# Enemy memory (directive 14): a company remembers its people the Courier killed. shortcut: only soldiers and officers this
# mod placed count, a companion's kills do not, and the memory belongs to the company, so a successor inherits it.
MEMORY_GRUDGE, MEMORY_MEN, MEMORY_OFFICER = 5, 10, 5      # dead before it acts; recruits it calls; what an officer counts


def memory(k: int) -> str:
    faction = COMMANDS[k][0]
    L: list[str] = []
    for u, (_, kk, _, captain, own) in enumerate(UNITS):
        if kk != k:
            continue
        L += [f"; {captain}"]
        for n, (name, post) in enumerate(NEW_OFFICERS):
            if faction == NCR and name.startswith("Lieutenant") and INDEX[post] in own:
                slew = f"_MF_Slew{faction}_{INDEX[post]}"
                L += [f'set rVic to AuxVarGetRef "_MF_Officer{n}" 0 player',
                      *when("rVic", when(f'rVic.GetDead && {aux(f"_MF_Counted{n}")} == 0', [
                          put(f"_MF_Counted{n}", 1), "set rWho to rVic.GetKiller",
                          *when("rWho == player", [add(slew, MEMORY_OFFICER)])]))]
        L += [f'set fGrudge to {aux(f"_MF_Grudge{u}")}', f'set fAll to {aux(f"_MF_Courier{u}")}',
              f'set fAt to {aux(f"_MF_GrudgeAt{u}")}']
        for i in own:
            slew = f"_MF_Slew{faction}_{i}"
            L += [f"set fNew to {aux(slew)}",
                  *when("fNew > 0", ["set fGrudge to fGrudge + fNew", "set fAll to fAll + fNew", f"set fAt to {i + 1}",
                                     put(slew, 0)])]
        for i in own:
            L += when(f'fGrudge >= {MEMORY_GRUDGE} && fAt == {i + 1} && {aux(f"_MF_O{i}")} == {faction} && '
                      f'{aux(f"_MF_Pool{faction}")} >= {MEMORY_MEN}',
                      [add(f"_MF_Pool{faction}", -MEMORY_MEN), add(f"_MF_G{i}", MEMORY_MEN), "set fGrudge to 0",
                       ops_line(f"{captain}'s company calls for men against the Courier at {REGIONS[i]['name']}")])
        L += [put(f"_MF_Grudge{u}", "fGrudge"), put(f"_MF_Courier{u}", "fAll"), put(f"_MF_GrudgeAt{u}", "fAt")]
    return function(["float fTick", "float fGrudge", "float fAll", "float fAt", "float fNew", "ref rVic", "ref rWho"],
                    [f'set fTick to {aux("_MF_Tick")}', *L])


def delay(faction: int, officer: str, task: str) -> list[str]:
    """Set fT to the war ticks one link of the chain takes (see War.delay in sim/command.py)."""
    L = [f"set fT to {DOCTRINE[faction]['hop']}", f'set fHeld to {aux(f"*_MF_C{faction}")}']
    for step in (12, 24, 36):                                  # overstretch: more places, slower orders
        L += when(f"fHeld >= {step}", ["set fT to fT + 1"])
    if faction == LEGION:
        L += [f"set fT to fT + {RUNNER}",
              *when(f"GetRandomPercent < {RUNNER_CAUGHT}",
                    ["set fT to fT + 4", ops_line(f"a Legion runner never arrives with {task}, another is sent")])]
    L += skill(officer)
    L += when("GetRandomPercent * 7 / 5 > fSk",
              ["set fT to fT + 2 + GetRandomPercent / 34", ops_line(f"{officer} sits on {task}")])
    if officer in GONE:
        L += when(f'fTick < {aux(f"_MF_Gone{GONE[officer]}")}',
                  [f"set fT to fT + {STALL}", ops_line(f"{officer} is short an officer: {task} is slow")])
    if officer_form(officer) is None:
        return L
    L += [f"set rOff to {officer_form(officer)}"]
    L += when("GetDeadCount rOff > 0",
              when(f'{aux(f"_MF_Heir{GONE[officer]}")} == 0' if officer in GONE else "1 == 1",
                   [f"set fT to fT + {STALL}", ops_line(f"{officer} is dead: {task} waits for a successor")]))
    return L


def readings(places: list[int], kinds: str = "og") -> tuple[list[str], list[str]]:
    keys = {"o": "O", "g": "G", "z": "Z"}
    return ([f"float {v}{i}" for v in kinds for i in places],
            [f'set {v}{i} to {aux(f"_MF_{keys[v]}{i}")}' for v in kinds for i in places])


# Intel: a commander does not read the enemy's garrisons. A scout who sees a hostile place that borders the army's own
# ground (SCOUT_ODDS percent per war tick) records its real garrison and the tick; the commander prices targets and threats
# from that record, which goes stale, and from PRIOR where nothing has been seen. Fights use the real numbers.
FRUMENTARII_ODDS = 40      # percent per tick that Vulpes's agents, living among the NCR's roads, report a road place
PRIOR, SCOUT_ODDS = 20, {NCR: 35, LEGION: 60}      # NCR rangers and scouts are few and spread thin; the Legion's explorers are many


def guesses(faction: int, places: list[int]) -> tuple[list[str], list[str]]:
    """k{j}: the garrison the commander believes is at j (last scouted, else PRIOR)."""
    L = []
    for j in places:
        L += [f'set k{j} to {aux(f"_MF_I{faction}K{j}")}', *when(f"k{j} == 0", [f"set k{j} to {PRIOR}"])]
    return [f"float k{j}" for j in places], L


def intel_chunk(slots) -> str:
    """What each army's scouts see: hostile places that border its own ground (not the main host waiting for the Dam)."""
    needed = sorted(set(slots) | {n for i in slots for n in REGIONS[i]["near"]})
    road = dict(ROUTES[NCR])
    L = ['set fTick to ' + aux("_MF_Tick"), "set fVul to 1"]
    for form in VULPES:                                     # no Vulpes, no agents
        L += [f'set rOff to GetFormFromMod "FalloutNV.esm" "{form}"', "if GetDeadCount rOff > 0", "  set fVul to 0", "endif"]
    L += [f'set o{i} to {aux(f"_MF_O{i}")}' for i in needed]
    for i in slots:
        L += [f"; {REGIONS[i]['name']}"]
        if i in road:       # the frumentarii see the NCR's supply road from inside, whatever the front looks like
            L += when(f"fVul == 1 && o{i} == {NCR} && GetRandomPercent < {FRUMENTARII_ODDS}", [
                f'set fG to {aux(f"_MF_G{i}")}', *when("fG < 1", ["set fG to 1"]),
                put(f"_MF_I{LEGION}K{i}", "fG"), put(f"_MF_I{LEGION}T{i}", "fTick"), add("_MF_FavV", 1)])
        for f, odds in SCOUT_ODDS.items():
            hostile = " || ".join(f"o{i} == {e}" for e in sorted(ENEMIES[f] - {0}))
            beside = " || ".join(f"o{n} == {f}" for n in REGIONS[i]["near"])
            if not beside or not hostile:
                continue
            L += when(f"({hostile}) && ({beside})", when(f"GetRandomPercent < {odds}", [
                f'set fG to {aux(f"_MF_G{i}")}', *when("fG < 1", ["set fG to 1"]),
                put(f"_MF_I{f}K{i}", "fG"), put(f"_MF_I{f}T{i}", "fTick")]))
    return function(["float fTick", "float fG", "float fVul", "ref rOff"] + [f"float o{i}" for i in needed], L)


def threats(faction: int, own: list[int]) -> list[str]:
    """h{i}: the biggest enemy garrison next to each of these places."""
    L = []
    for i in own:
        L.append(f"set h{i} to 0")
        for n in REGIONS[i]["near"]:
            if REGIONS[n]["name"] in MAIN_HOST:        # it is waiting for the Dam: no reason to pile men against it
                continue
            hostile = " || ".join(f"o{n} == {e}" for e in sorted(ENEMIES[faction] - {0}))
            L += when(hostile, when(f"k{n} > h{i}", [f"set h{i} to k{n}"]))
    return L


def protected(i: int) -> str | None:
    """None if no army may ever take this place, else the extra condition for attacking it."""
    place = REGIONS[i]
    hq = place["hq"]
    if hq:
        return f'{aux(f"*_MF_B{hq}")} == 1' if hq in ATTACKERS else None
    return None if place["owner"] in SAFE else ""


def life(faction: int) -> list[int]:
    return [INDEX[p] for p in LIFELINE[faction]]


def hold(faction: int, i: int) -> int:
    """Men who never leave a place; the road home keeps its whole garrison."""
    return REGIONS[i]["garrison"] if i in life(faction) else HOLD


def add(name: str, value) -> str:
    sign, amount = ("-", -value) if isinstance(value, int) and value < 0 else ("+", value)
    return put(name, f"({aux(name)} {sign} {amount})")


def routes() -> str:
    """Walk each supply route outward from its source; *_MF_U{place} names the army whose convoys reach it."""
    variables, L = [], []
    for f, route in ROUTES.items():
        L += [put(f"*_MF_Cut{f}", 0), put(f"*_MF_Fld{f}", 0), put(f"*_MF_Choke{f}", 0)]
        gauntlet = {INDEX[p] for p in GAUNTLET[f]}
        for i, parent in route:
            variables += [f"float s{i}"]
            held = [f'set fO to {aux(f"_MF_O{i}")}', f"set s{i} to 0"]
            reach = [f"set s{i} to 1"] if parent is None else when(f"s{parent} == 1", [f"set s{i} to 1"])
            if i in gauntlet:
                L += held + reach + when(f"fO != 0 && fO != {f}", [add(f"*_MF_Choke{f}", 1)])
            else:
                L += held + when(f"fO == {f}", reach)
            L += when(f"s{i} == 1", [put(f"*_MF_U{i}", f)], [put(f"*_MF_U{i}", 0)])
    return function(["float fO", *variables], L)


def supply_chunk(slots) -> str:
    """Each army's places: cut off or not, their fighting weight, and refilling from manpower."""
    L = []
    for i in slots:
        base = REGIONS[i]["garrison"]
        L += [f"; {REGIONS[i]['name']}", f'set fO to {aux(f"_MF_O{i}")}', "set fQ to 1", "set fX to 0"]
        for f in CHAIN:
            onroute = dict(ROUTES[f])
            reach = ["set fOk to 0"]
            sources = [i] if i in onroute else [n for n in REGIONS[i]["near"] if n in onroute]
            for n in sources:
                reach += when(f'{aux(f"*_MF_U{n}")} == {f}', ["set fOk to 1"])
            refill = [f'set fG to {aux(f"_MF_G{i}")}', f'set fMan to {aux(f"_MF_Man{f}")}',
                      *when(f"fG < {base} && fMan >= 1", [add(f"_MF_G{i}", 1), add(f"_MF_Man{f}", -1)])]
            dug_in = ["set fQ to fQ * 1.5"] if i in life(f) else []           # the road home is fortified
            if f == LEGION:
                dug_in = [*dug_in, f"set fQ to fQ * {TECH}"]
            body = [*reach, *when("fOk == 1", refill, ["set fX to 1", "set fQ to 0.75", add(f"*_MF_Cut{f}", 1)]), *dug_in,
                    f'set fQ to fQ * (75 + {aux(f"_MF_Mor{f}")} / 2) / 100',
                    f'set fG to {aux(f"_MF_G{i}")}', add(f"*_MF_Fld{f}", "fG")]
            L += when(f"fO == {f}", body)
        L += [put(f"*_MF_Q{i}", "fQ"), put(f"*_MF_X{i}", "fX")]
        L += when(f"fO != {NCR}", [put(f"_MF_Kp{i}", 0), put(f"_MF_Wp{i}", 0)])     # works are lost with the place
    return function([f"float {v}" for v in ("fO", "fQ", "fX", "fOk", "fG", "fMan")], L)


def ledger(faction: int) -> list[str]:
    """One day of an army's stores: men through the gate and up the road, supplies in and eaten, morale."""
    res = RESOURCES[faction]
    gate, depot = INDEX[res["gate"]], INDEX[res["depot"]]
    income = DOCTRINE[faction]["income"]
    short = FACTIONS[faction][0]
    keys = ("Man", "Wait", "Pool", "Sup", "Mor", "Cut")
    L = [f'set f{key} to {aux(f"_MF_{key}{faction}")}' for key in keys]
    L += [f'set fHeld to {aux(f"*_MF_C{faction}")}', f'set fFld to {aux(f"*_MF_Fld{faction}")}']
    L += when("fHeld < 1", ["set fHeld to 1"])
    if faction == NCR:
        L += [f'set fLc to {aux("_MF_Lcl")}',
              *when(f'{aux(f"*_MF_U{depot}")} == {NCR}', [f"set fLc to fLc - {LC_REPLACE}"]),
              *when("fLc < 0", ["set fLc to 0"]), *when(f"fLc > {LC_MAX}", [f"set fLc to {LC_MAX}"])]
    L += [f'set fChoke to {aux(f"*_MF_Choke{faction}")}', f"set fFlow to 100 - fChoke * {CHOKE}",
          *when("fFlow < 20", ["set fFlow to 20"]),
          *(["set fLc to fLc + fChoke * %s" % LC_CHOKE, *when(f"fLc > {LC_MAX}", [f"set fLc to {LC_MAX}"]),
             put("_MF_Lcl", "fLc"),
             *when(f"fLc >= {LC_MAX // 2}", [ops_line("the NCR Logistics Corps is short of wagons: convoys are thin")])]
            if faction == NCR else []),
          *when("fChoke > 0", [ops_line(f"{short} convoys run the gauntlet: %g road posts in enemy hands", " fChoke")])]
    L += [f"set fMan to fMan + {res['replace']}",
          *when(f"fMan > {res['cap']}", [f"set fMan to {res['cap']}"])]
    # new men and stores only come through the gate
    arrive = [f"set fT to {income} * fFlow / 100", *when(f"fT > {WAIT_CAP} - fWait", [f"set fT to {WAIT_CAP} - fWait"]),
              *when("fT > fMan", ["set fT to fMan"]),
              *when(f'{aux("_MF_Phase")} == 0', ["set fT to 0"]),          # no call-up until there is a war
              "set fMan to fMan - fT",
              "set fWait to fWait + fT",
              f"set fSup to fSup + {res['delivery']} * (fHeld - fCut) / fHeld * fFlow / 100" + (
                  f" * (100 - fLc * {LC_LOSS}) / 100" if faction == NCR else "")]
    L += when(f'{aux(f"*_MF_U{gate}")} == {faction}', arrive,
              ["set fSup to fSup + 5", ops_line(f"{short}: {res['gate']} is lost, nothing gets in")])
    march = ["set fT to fWait", *when(f"fT > {income}", [f"set fT to {income}"]),
             *when(f"fT > {POOL_CAP[faction]} - fPool", [f"set fT to {POOL_CAP[faction]} - fPool"]),
             *when("fT < 0", ["set fT to 0"]),                      # returned men can overfill the pool
             "set fWait to fWait - fT", "set fPool to fPool + fT"]
    L += when(f'{aux(f"*_MF_U{depot}")} == {faction}', march)
    L += ["set fSup to fSup - (fHeld - fCut) - fFld / 32",       # cut off places eat what they have
          *when("fSup < 0", ["set fSup to 0"]),
          *when(f"fSup > {SUPPLY_CAP}", [f"set fSup to {SUPPLY_CAP}"])]
    L += when(f"fMor < {res['rest']}", ["set fMor to fMor + 2"])
    L += when(f"fMor > {res['rest']}", ["set fMor to fMor - 1"])
    L += when("fSup <= 0", ["set fMor to fMor - 4"])
    L += when("fCut * 4 > fHeld", ["set fMor to fMor - 2"])
    L += when(f"fMor < {MORALE_FLOOR}", [f"set fMor to {MORALE_FLOOR}"])
    L += [put(f"_MF_{key}{faction}", f"f{key}") for key in ("Man", "Wait", "Pool", "Sup", "Mor")]
    L += [ops_line(f"{short} stores: %g at home, %g waiting, %g recruits, %g supplies, %g morale",
                   " fMan fWait fPool fSup fMor")]
    return L


def events(faction: int) -> list[str]:
    """What this tick's fighting did to an army: morale and its dead."""
    L = [f'set fCut to {aux(f"*_MF_Cut{faction}")}', put(f"_MF_Cut{faction}", "fCut")]
    L += [f'set f{key} to {aux(f"*_MF_{key}{faction}")}' for key in ("Won", "Lost", "Beat", "Fall")]
    L += [f'set fMor to {aux(f"_MF_Mor{faction}")} + fWon * 4 - fLost * 5 - fBeat * 4',
          *when(f"fMor < {MORALE_FLOOR}", [f"set fMor to {MORALE_FLOOR}"]), *when("fMor > 100", ["set fMor to 100"]),
          put(f"_MF_Mor{faction}", "fMor"), add(f"_MF_Dead{faction}", "fFall")]
    L += [put(f"*_MF_{key}{faction}", 0) for key in ("Won", "Lost", "Beat", "Fall")]
    return L


def legion_methods() -> list[str]:
    """Fire on the road, terror and captives: what the Legion does that the NCR does not."""
    L = [f'set fBurn to {aux("*_MF_Burn")}', f'set fTerror to {aux("*_MF_Terror")}', f'set fWon to {aux(f"*_MF_Won{LEGION}")}']
    L += when("fBurn > 0",
              [f'set fSup to {aux(f"_MF_Sup{NCR}")} - fBurn * {BURNED}', *when("fSup < 0", ["set fSup to 0"]),
               put(f"_MF_Sup{NCR}", "fSup"), ops_line("Legion raiders burn NCR supplies on the road"),
               f'set fLc to {aux("_MF_Lcl")} + fBurn * {LC_BURN}', *when(f"fLc > {LC_MAX}", [f"set fLc to {LC_MAX}"]),
               put("_MF_Lcl", "fLc")])
    L += when("fTerror > 0",
              [f'set fMor to {aux(f"_MF_Mor{NCR}")} - fTerror * {TERROR}',
               *when(f"fMor < {MORALE_FLOOR}", [f"set fMor to {MORALE_FLOOR}"]), put(f"_MF_Mor{NCR}", "fMor"),
               ops_line("word of the crosses spreads through the NCR ranks")])
    cap = RESOURCES[LEGION]["cap"]
    L += [f'set fRaid to {aux("*_MF_Raid")}']
    L += when("fRaid > 0",
              [f'set fMor to {aux(f"_MF_Mor{NCR}")} - fRaid / 4', *when(f"fMor < {MORALE_FLOOR}", [f"set fMor to {MORALE_FLOOR}"]),
               put(f"_MF_Mor{NCR}", "fMor"), f'set fMan to {aux(f"_MF_Man{LEGION}")} + fRaid * 2',
               *when(f"fMan > {cap}", [f"set fMan to {cap}"]), put(f"_MF_Man{LEGION}", "fMan"), put("*_MF_Raid", 0)])
    L += [f'set fHorror to {aux("*_MF_Horror")}']
    L += when("fHorror > 0",
              [f'set fMor to {aux(f"_MF_Mor{NCR}")} - fHorror * {TERROR_MORALE}',
               *when(f"fMor < {MORALE_FLOOR}", [f"set fMor to {MORALE_FLOOR}"]), put(f"_MF_Mor{NCR}", "fMor"),
               add(f"_MF_Pool{LEGION}", f"fHorror * {TERROR_CAPTIVES}"), put("*_MF_Horror", 0)])
    L += when("fWon > 0",
              [f'set fMan to {aux(f"_MF_Man{LEGION}")} + fWon * {CAPTIVES}', *when(f"fMan > {cap}", [f"set fMan to {cap}"]),
               put(f"_MF_Man{LEGION}", "fMan"), add(f"_MF_Pool{LEGION}", f"fWon * {CAPTIVE_RECRUITS}"),
               ops_line("the Legion takes captives and puts them under arms")])
    return L + [put("*_MF_Burn", 0), put("*_MF_Terror", 0)]


def field_works(unit: int) -> list[str]:
    """One work per look around, if the stores allow and the captain gets round to it."""
    faction, _, _, captain, own = UNITS[unit]
    stores = f"_MF_Sup{faction}"
    road = dict(ROUTES[faction])
    jobs = [(i, "Kp", CHECKPOINT[0], "a checkpoint", "") for i in own if i in road]
    jobs += [(i, "Wp", WATCH_POST[0], "a watch post", f" && h{i} > 0") for i in own]
    L = []
    for i, key, cost, what, extra in jobs:
        mark = f"_MF_{key}{i}"
        L += when(f"fWorks == 0 && o{i} == {faction}{extra} && {aux(mark)} == 0",
                  ["set fWorks to 1", put(mark, 1), add(stores, -cost),
                   ops_line(f"{captain} sets up {what} at {REGIONS[i]['name']}")])
    return ["set fWorks to 0", *when(f"{aux(stores)} >= {ATTACK_SUPPLIES + CHECKPOINT[0]} && "
                                     f"GetRandomPercent < {SKILL[captain]}", L)]


def scout(unit: int) -> str:
    """A company's share of its colonel's report: spare men, most exposed place, cheapest target."""
    faction, _, _, _, own = UNITS[unit]
    around = sorted({n for i in own for n in REGIONS[i]["near"]})
    wanted = sorted(set(own) | set(around))
    second = sorted({m for n in wanted for m in REGIONS[n]["near"]} - set(wanted))
    variables, L = readings(sorted(wanted + second))
    seen, believed = guesses(faction, sorted(wanted + second))
    variables, L = variables + seen, L + believed
    variables += ["float fTick", "float fSpare", "float fExp", "float fShort", "float fTgt", "float fCost", "float fC",
                  "float fOk", "float fZ", "float fW", "float fBestW", "float fRoad", "float fWorks",
                  *(f"float h{i}" for i in own)]
    lifeline = {INDEX[p] for p in LIFELINE[faction]}
    onroute = dict(ROUTES[faction])
    L = [f'set fTick to {aux("_MF_Tick")}', *L, "set fSpare to 0", "set fExp to -1", "set fShort to -999",
         "set fTgt to -1", "set fCost to 99999", "set fBestW to 99999", "set fRoad to 0", *threats(faction, own)]
    for i in own:
        worry = f"h{i} - g{i} + {HOLD}" if i in lifeline else f"h{i} - g{i}"       # the road home comes first
        L += when(f"o{i} == {faction}",
                  [*when(f"g{i} > {hold(faction, i)}", [f"set fSpare to fSpare + g{i} - {hold(faction, i)}"]),
                   *when(f"{worry} > fShort", [f"set fShort to {worry}", f"set fExp to {i}"])])
    waiting = bool({REGIONS[i]["name"] for i in own} & set(MAIN_HOST))
    for j in wanted:
        guard = protected(j)
        if guard is None or waiting and not REGIONS[j]["hq"]:        # Lanius's host goes for the Dam and nothing else
            continue
        hostile = " || ".join(f"o{j} == {e}" for e in sorted(ENEMIES[faction]))
        body = ["set fOk to 1"] if j in own else ["set fOk to 0"]
        if j not in own:
            for i in own:
                if j in REGIONS[i]["near"]:
                    body += when(f"o{i} == {faction}", ["set fOk to 1"])
        hunted = faction == LEGION and j in dict(ROUTES[NCR])
        weight = 0.1 if j in lifeline else 0.5 if j in onroute or hunted else 1
        price = [f'set fZ to {aux(f"_MF_Z{j}")}', f"set fC to k{j} * (1 + fZ * 0.18)",
                 f"set fW to fC * {weight}",                       # reopen our road; the Legion also cuts the NCR's
                 *when("fW < fBestW", ["set fBestW to fW", "set fCost to fC", f"set fTgt to {j}",
                                       f"set fRoad to {1 if j in lifeline else 0}"])]
        ready = f'fOk == 1 && fTick >= {aux(f"_MF_L{j}")}' + (f" && {guard}" if guard else "")
        L += [f"; {REGIONS[j]['name']}", *when(hostile, [*body, *when(ready, price)])]
    if faction == NCR:
        L += field_works(unit)
    L += [put(f"*_MF_R{unit}{key}", value) for key, value in
          (("S", "fSpare"), ("E", "fExp"), ("D", "fShort"), ("T", "fTgt"), ("C", "fCost"), ("L", "fRoad"))]
    return function(variables, L)


# The officers' own minds (mod design, not game data): ambition, duty, starting loyalty to the leader, 0-100. An ambitious
# colonel who is not loyal sometimes attacks without waiting for the leader; a loyal or dutiful one obeys. Hsu despises Oliver
# but does his duty; the NCR's officers want power, and the Legion's branches fight each other for Caesar's favour.
TRAITS = {"Colonel Moore": (60, 55, 55), "Colonel Hsu": (20, 90, 25), "Colonel Everett": (80, 35, 40),
          "Colonel Gatlin": (65, 40, 45), "Aurelius of Phoenix": (80, 60, 75), "Dead Sea": (75, 65, 75), "Legate Lanius": (85, 70, 80)}
FREE_SCALE = {NCR: 300, LEGION: 400}      # chance (percent) at a council: ambition * (100 - loyalty) * (100 - duty) / (scale * 50)
RIVAL_ODDS, RIVAL_TAKE, PAMPER_BELOW, PAMPER_COST, PAMPER_GAIN, PAMPER_EVERY = 8, 2, 30, 5, 15, 4
FAVOUR_FADE = 25      # percent chance a branch's favour moves a point towards nothing each tick


def loy(k: int) -> list[str]:
    """fLoy: this colonel's loyalty to the leader (first read starts from the officer's base)."""
    return [f'set fLoy to {aux(f"_MF_Loy{k}")}', *when("fLoy == 0", [f"set fLoy to {TRAITS[COMMANDS[k][1]][2]}"])]


def decide(k: int) -> str:
    """The leader's directive for one region, from the report as it was when it left the colonel."""
    faction, colonel, _ = COMMANDS[k]
    mine = [(u, c) for u, (_, kk, c, *_) in enumerate(UNITS) if kk == k]
    L = [f'set fTick to {aux("_MF_Tick")}', "set fShort to -999", "set fCo to -1", "set fAct to 0"]
    for u, c in mine:
        L += [f'set fE to {aux(f"*_MF_R{u}E")}', f'set fD to {aux(f"*_MF_R{u}D")}']
        L += when("fE >= 0 && fD > fShort", ["set fShort to fD", f"set fCo to {c}", "set fPlace to fE"])
    L += [f'set fFree to {aux("_MF_Phase")}', "if fFree > 0", "  set fFree to 1", "endif"]
    L += when(f'{aux(f"*_MF_P{faction}")} <= 0', ["set fFree to 0"])      # holds all it can, or leaderless
    L += ["set fWar to fFree"]
    for u, c in mine:       # a cut road comes before everything, and the men stuck at the gate can help
        L += [f'set fE to {aux(f"*_MF_R{u}T")}', f'set fD to {aux(f"*_MF_R{u}S")} + {aux(f"_MF_Wait{faction}")} + {aux(f"_MF_Pool{faction}")}',
              f'set fC to {aux(f"*_MF_R{u}C")}']
        L += when(f'fAct == 0 && fFree == 1 && {aux(f"*_MF_R{u}L")} == 1 && fE >= 0 && fD >= fC * {DOCTRINE[faction]["odds"]}',
                  ["set fAct to 2", f"set fCo to {c}", "set fPlace to fE"])
    # a few raid casualties are not a reason to march; the road posts' extra worry still gets them help
    L += when(f"fAct == 0 && fShort > {HOLD}", ["set fAct to 1"])
    L += when(f'{aux(f"_MF_Sup{faction}")} < {ATTACK_SUPPLIES} || {aux(f"_MF_Mor{faction}")} < {MORALE_LOW}',
              ["set fFree to 0"])
    for other, (f, *_) in enumerate(COMMANDS):                            # one offensive at a time
        if f == faction:
            L += when(f'{aux(f"_MF_S{other}St")} > 0 && {aux(f"_MF_S{other}Act")} == 2', ["set fFree to 0"])
    chances = []
    for u, c in mine:
        chances += [f'set fE to {aux(f"*_MF_R{u}T")}', f'set fD to {aux(f"*_MF_R{u}S")}',
                    f'set fC to {aux(f"*_MF_R{u}C")}']
        if faction == LEGION:                   # the recruits waiting at the Fort go in with the wave
            chances += [f'set fD to fD + {aux(f"_MF_Pool{faction}")}']
            chances += when(f'{aux(f"_MF_Pool{faction}")} < {WAVE_MEN}', ["set fD to 0"])
        else:                                   # half the recruits can be marched up to stiffen an attack
            chances += [f'set fD to fD + {aux(f"_MF_Pool{faction}")} / 2']
        chances += when(f"fE >= 0 && fD >= fC * {WAVE if faction == LEGION else DOCTRINE[faction]['odds']}",
                        when("fAct == 0 || fD - fC > fBest",
                             ["set fAct to 2", "set fBest to fD - fC", f"set fCo to {c}", "set fPlace to fE"]))
    L += when("fAct == 0 && fFree == 1", chances)
    if faction == LEGION:                       # no wave to be had: raid instead, which needs no stores
        for u, c in mine:
            L += [f'set fE to {aux(f"*_MF_R{u}T")}']
            L += when("fAct == 0 && fWar == 1 && fE >= 0", ["set fAct to 4", f"set fCo to {c}", "set fPlace to fE"])
    # an ambitious colonel who is strong enough attacks without waiting for the leader's leave
    amb = TRAITS[colonel][0]
    own_call = ["set fOwn to 0", *loy(k), "set fSelf to 0", "set fLag to 0"]
    for u, c in mine:
        own_call += [f'set fE to {aux(f"*_MF_R{u}T")}', f'set fD to {aux(f"*_MF_R{u}S")} + {aux(f"_MF_Pool{faction}")}' + (" / 2" if faction != LEGION else ""),
                     f'set fC to {aux(f"*_MF_R{u}C")}']
        if faction == LEGION:
            own_call += when(f'{aux(f"_MF_Pool{faction}")} < {WAVE_MEN}', ["set fD to 0"])
        own_call += when(f"fE >= 0 && fD >= fC * {WAVE if faction == LEGION else DOCTRINE[faction]['odds']}",
                         ["set fSelf to 1", f"set fSCo to {c}", "set fSPlace to fE"])
    if faction == LEGION:                       # the branch that trails the others in Caesar's eyes is hungrier
        own_call += when(f'{aux("_MF_FavV")} - {aux(f"_MF_Fav{k}")} > fLag', [f'set fLag to {aux("_MF_FavV")} - {aux(f"_MF_Fav{k}")}'])
        for r, (f, *_) in enumerate(COMMANDS):
            if f == faction and r != k:
                own_call += when(f'{aux(f"_MF_Fav{r}")} - {aux(f"_MF_Fav{k}")} > fLag', [f'set fLag to {aux(f"_MF_Fav{r}")} - {aux(f"_MF_Fav{k}")}'])
    own_call += when(f'{aux(f"_MF_Sup{faction}")} >= {ATTACK_SUPPLIES} && {aux(f"_MF_Mor{faction}")} >= {MORALE_LOW} && '
                     f"fAct != 2 && fWar == 1 && fSelf == 1 && GetRandomPercent * {FREE_SCALE[faction] * 50} < {amb} * (100 - fLoy) * {100 - TRAITS[colonel][1]} + fLag * {FREE_SCALE[faction] * 50}",
                     ["set fAct to 2", "set fOwn to 1", "set fCo to fSCo", "set fPlace to fSPlace"])
    L += own_call
    # no order to dig in that the stores cannot pay for
    L += when(f'fAct == 0 && fCo >= 0 && {aux(f"_MF_Pool{faction}")} >= {FORT_COST} && '
              f'{aux(f"_MF_Sup{faction}")} >= {FORTIFY_SUPPLIES + ATTACK_SUPPLIES}', ["set fAct to 3"])
    if all(REGIONS[i]["name"] in MAIN_HOST for _, kk, _, _, own in UNITS if kk == k for i in own):
        L += when("fAct != 2", ["set fAct to 0"])      # the main host draws on the Legion's shared stores only to attack
    send = [put(f"_MF_S{k}Act", "fAct"), put(f"_MF_S{k}Co", "fCo"), put(f"_MF_S{k}Place", "fPlace"),
            put(f"_MF_S{k}Short", "fShort"), *delay(faction, colonel, "the report"),
            put(f"_MF_S{k}Due", "(fTick + fT)"),
            # only an offensive goes up the chain; looking after their own ground is the colonel's call
            *when("fAct == 2 && fOwn == 0", [put(f"_MF_S{k}St", 1)],
                  [put(f"_MF_S{k}St", 2), ops_line(f"{colonel} acts without waiting for {ORG[faction][0]}")])]
    L += when("fOwn == 1", [ops_line(f"{colonel} attacks on his own, without {ORG[faction][0]}'s leave")])
    L += when("fAct > 0", send)
    return function([f"float {v}" for v in ("fTick", "fShort", "fCo", "fPlace", "fAct", "fFree", "fWar", "fBest", "fE", "fD",
                                            "fC", "fT", "fHeld", "fOwn", "fLoy", "fSelf", "fLag", "fSCo", "fSPlace")] + ["ref rOff"], L)


def calls(places: list[int], kind: str = "place") -> tuple[list[str], list[str], list[str]]:
    """(variables, compile lines, call lines) for the place scripts covering these places."""
    ns = [n for n, slots in enumerate(chunks()) if set(slots) & set(places)]
    ref = f"r{kind[0].upper()}"
    return ([f"ref {ref}{n}" for n in ns], [f'let {ref}{n} := CompileScript "mf\\{kind}_{n}.txt"' for n in ns],
            [f"call {ref}{n}" for n in ns])


def reach(k: int) -> list[int]:
    """Every place an order from this region can name."""
    own = [i for _, kk, _, _, places in UNITS if kk == k for i in places]
    return sorted(set(own) | {n for i in own for n in REGIONS[i]["near"]})


def pass_down(k: int) -> str:
    """Move one region's message along: leader's directive, colonel's order, then the captain acts."""
    faction, colonel, _ = COMMANDS[k]
    leader = ORG[faction][0]
    mine = [(u, c, captain) for u, (_, kk, c, captain, _) in enumerate(UNITS) if kk == k]
    variables, compiles, say = calls(reach(k))
    variables += [f"float {v}" for v in ("fTick", "fStage", "fT", "fHeld", "fAct", "fCo", "fPlace", "fLoy")]
    variables += ["ref rOff", *(f"ref rA{u}" for u, *_ in mine)]
    L = compiles + [f'let rA{u} := CompileScript "mf\\act_{u}.txt"' for u, *_ in mine]
    L += [f'set fTick to {aux("_MF_Tick")}', f'set fStage to {aux(f"_MF_S{k}St")}',
          f'set fAct to {aux(f"_MF_S{k}Act")}', f'set fCo to {aux(f"_MF_S{k}Co")}',
          f'set fPlace to {aux(f"_MF_S{k}Place")}']
    directive = []
    for act, word in ACTIONS.items():
        text = f"{leader} orders {colonel} to {word}"
        directive += when(f"fAct == {act}", [ops_line(text)])
    directive += [put("*_MF_Say", "(fPlace + 1)")]
    directive += when(f"fAct != 3 && {faction} == {NCR}", [put("*_MF_Pop", 1)], [put("*_MF_Pop", 0)])
    directive += [*say, *delay(faction, colonel, "the directive"), put(f"_MF_S{k}St", 2),
                  put(f"_MF_S{k}Due", "(fTick + fT)")]
    order, execute = [], [put(f"_MF_S{k}St", 0)]
    for u, c, captain in mine:
        order += when(f"fCo == {c}", [*(line for act, word in ACTIONS.items()
                                        for line in when(f"fAct == {act}",
                                                         [ops_line(f"{colonel} tells {captain} to {word}")])),
                                      *delay(faction, captain, "the order")])
        execute += when(f"fCo == {c}", [f"call rA{u}"])
    order += [put(f"_MF_S{k}St", 3), put(f"_MF_S{k}Due", "(fTick + fT)")]
    L += [f'if fStage > 0 && fTick >= {aux(f"_MF_S{k}Due")}',
          "if fStage == 1", *loy(k),
          # a colonel who is neither loyal nor dutiful sometimes lets the leader's order lapse
          *when(f"GetRandomPercent * 250 < (100 - fLoy) * {100 - TRAITS[colonel][1]}",
                [ops_line(f"{colonel} lets {leader}'s order lapse"), put(f"_MF_S{k}St", 0)], directive),
          "elseif fStage == 2", *order, "else", *execute, "endif", "endif"]
    return function(variables, L)


def act(unit: int) -> str:
    """The captain carries out the order with the company's three places."""
    faction, k, _, captain, own = UNITS[unit]
    around = sorted({n for i in own for n in REGIONS[i]["near"]} - set(own))
    variables, reads = readings(sorted(own + around))
    seen, believed = guesses(faction, sorted(own + around))
    variables, reads = variables + seen, reads + believed
    refs, compiles, apply = calls(reach(k))
    variables += refs + [f"float h{i}" for i in own]
    variables += [f"float {v}" for v in ("fTick", "fAct", "fPlace", "fShort", "fMine", "fBotch", "fForce", "fSpare",
                                         "fBack", "fPool", "fSent", "fBest", "fKeep", "fSup", "fMor")]
    held = " || ".join(f"o{i} == {faction}" for i in own)
    pool = f"_MF_Pool{faction}"
    L = compiles + [f'set fTick to {aux("_MF_Tick")}', f'set fAct to {aux(f"_MF_S{k}Act")}',
                    f'set fPlace to {aux(f"_MF_S{k}Place")}', f'set fShort to {aux(f"_MF_S{k}Short")}', *reads,
                    "set fBotch to 0", put("*_MF_Bf", faction)]
    L += skill(captain)
    L += when("GetRandomPercent * 2 > 100 + fSk",
              ["set fBotch to 1", ops_line(f"{captain} botches the order")])

    attack = ["set fForce to 0"]
    for i in own:
        send = [f"set fSpare to g{i} - {hold(faction, i)}", *when("fBotch == 1", ["set fSpare to fSpare / 2"]),
                "set fForce to fForce + fSpare", put(f"_MF_G{i}", f"(g{i} - fSpare)")]
        attack += when(f"o{i} == {faction} && g{i} > {hold(faction, i)}", send)
    attack += [put("*_MF_Bt", "(fPlace + 1)"), put("*_MF_Men", "fForce"), put("*_MF_Back", 0),
               put("*_MF_Pw", f'({aux(f"*_MF_P{faction}")} / {FACTIONS[faction][2]})'),
               put("*_MF_Am", f'({aux(f"_MF_Mor{faction}")})'), *apply,
               f'set fBack to {aux("*_MF_Back")}']
    for i in own:                                            # survivors fall back to the first place still held
        attack += when(f"fBack > 0 && o{i} == {faction}",
                       [put(f"_MF_G{i}", f'({aux(f"_MF_G{i}")} + fBack)'), "set fBack to 0"])

    stores, heart = f"_MF_Sup{faction}", f"_MF_Mor{faction}"
    road = " || ".join(f"fPlace == {i}" for i in life(faction))
    waiting = [f'set fSent to {aux(f"_MF_Wait{faction}")} + {aux(f"_MF_Pool{faction}")}', "set fForce to fForce + fSent",
               put(f"_MF_Wait{faction}", 0), put(f"_MF_Pool{faction}", 0),
               ops_line(f"%g recruits join {captain} to reopen the road", " fSent")]
    attack[attack.index(put("*_MF_Bt", "(fPlace + 1)")):0] = when(road, waiting)
    if faction == LEGION:
        send_all = [f'set fSent to {aux(pool)}', "set fForce to fForce + fSent", put(pool, 0),
                    ops_line(f"a wave of %g recruits goes in behind {captain}", " fSent")]
        attack[attack.index(put("*_MF_Bt", "(fPlace + 1)")):0] = send_all
        pw = attack.index(put("*_MF_Am", f'({aux(f"_MF_Mor{faction}")})'))
        attack[pw:0] = [put("*_MF_Pw", f'({aux("*_MF_Pw")} * {RECRUIT * TECH:.2f})')]
    else:                                          # road posts hold their garrisons, so the recruits make the numbers
        stiffen = [f'set fSent to {aux(pool)} / 2', "set fForce to fForce + fSent", put(pool, f"({aux(pool)} - fSent)"),
                   ops_line(f"%g recruits march with {captain}", " fSent")]
        attack[attack.index(put("*_MF_Bt", "(fPlace + 1)")):0] = when(road, ["set fMarching to 0"], stiffen)
    march = [add(stores, -ATTACK_SUPPLIES), *attack]
    nerve = when("GetRandomPercent < fMor + 25", march,                       # the morale check
                 [ops_line(f"{captain}'s company refuses to move")])
    careful = [f"set fSup to {aux(stores)}", f"set fMor to {aux(heart)}",
               *when(f"fSup < {ATTACK_SUPPLIES}", [ops_line(f"{captain} has no supplies to attack with")], nerve)]
    attack = when(road, attack, careful)                      # nobody has to be talked into reopening the road

    defend = [*threats(faction, own)]
    quiet = ["set fBest to 99999"]                             # a botched order reinforces the quietest place
    for i in own:
        quiet += when(f"o{i} == {faction} && h{i} < fBest", [f"set fBest to h{i}", f"set fPlace to {i}"])
    defend += when("fBotch == 1", quiet)
    defend += [f'set fPool to {aux(pool)}', "set fKeep to 0"]
    for i in own:                                            # recruits cannot get through to a cut off place
        defend += when(f'fPlace == {i} && {aux(f"*_MF_X{i}")} == 1', ["set fKeep to 1"])
    defend += when("fKeep == 1", ["set fPool to 0"])
    defend += [f"set fSent to {HOLD}",
               *when("fShort > fSent", ["set fSent to fShort"]), *when("fSent > fPool", ["set fSent to fPool"]),
               put(pool, f"({aux(pool)} - fSent)")]
    for i in own:
        spare = [f"set fKeep to {hold(faction, i)}", *when(f"h{i} > fKeep", [f"set fKeep to h{i}"]),
                 *when(f"g{i} > fKeep", [f"set fSent to fSent + g{i} - fKeep", put(f"_MF_G{i}", "fKeep")])]
        defend += when(f"o{i} == {faction} && fPlace != {i}", spare)
    defend += [put("*_MF_Fx", "(fPlace + 1)"), put("*_MF_Add", "fSent"), *apply,
               ops_line(f"{captain} sends %g men forward", " fSent")]

    fortify = when(f"fBotch == 1 || {aux(pool)} < {FORT_COST} || {aux(stores)} < {FORTIFY_SUPPLIES + ATTACK_SUPPLIES}",
                   [ops_line(f"{captain} gets no fortifying done")],
                   [add(stores, -FORTIFY_SUPPLIES), put("*_MF_Fx", "(fPlace + 1)"), put("*_MF_Add", -1), *apply])

    # a raiding party: what the company can spare, made up with recruits
    raid_refs, raid_compiles, raid_calls = calls(reach(k), "raid")
    if faction == LEGION:
        variables += raid_refs
        L[:0] = raid_compiles
    raid = ["set fSent to 0"]
    for i in own:
        take = [f"set fSpare to g{i} - {hold(faction, i)}", *when(f"fSent + fSpare > {RAID_PARTY}",
                [f"set fSpare to {RAID_PARTY} - fSent"]), "set fSent to fSent + fSpare", put(f"_MF_G{i}", f"(g{i} - fSpare)")]
        raid += when(f"o{i} == {faction} && g{i} > {hold(faction, i)} && fSent < {RAID_PARTY}", take)
    raid += [f"set fPool to {aux(pool)}", f"set fSpare to {RAID_PARTY} - fSent", *when("fSpare > fPool", ["set fSpare to fPool"]),
             add(pool, "0 + 0"), put(pool, "(fPool - fSpare)"), "set fSent to fSent + fSpare",
             put("*_MF_Rd", "(fPlace + 1)"), put("*_MF_Men", "fSent"), put("*_MF_Back", 0), *raid_calls,
             f'set fBack to {aux("*_MF_Back")}']
    raid.remove(add(pool, "0 + 0"))
    for i in own:
        raid += when(f"fBack > 0 && o{i} == {faction}",
                     [put(f"_MF_G{i}", f'({aux(f"_MF_G{i}")} + fBack)'), "set fBack to 0"])

    body = [*when("fAct == 2", attack), *when("fAct == 1", defend), *when("fAct == 3", fortify)]
    if faction == LEGION:
        body += when("fAct == 4", raid)
    retake = " || ".join(f"fPlace == {i}" for i in life(faction))           # the gate's waiting men need no ground
    L += when(f"{held} || (fAct == 2 && ({retake}))", body, [ops_line(f"{captain} has no ground left to act from")])
    return function(variables, L)


def place_chunk(slots) -> str:
    """What reaches a place: its name in an order, an assault, reinforcements or fortifying."""
    L = [f'set fTick to {aux("_MF_Tick")}', f'set fSay to {aux("*_MF_Say")}', f'set fBt to {aux("*_MF_Bt")}',
         f'set fFx to {aux("*_MF_Fx")}', f'set fFac to {aux("*_MF_Bf")}', "set fWin to 0", "set fFail to 0",
         "set fBuilt to 0", "set fUnsent to 0", "set fRoad to 0"]
    for i in slots:
        place = REGIONS[i]
        name = place["name"]
        L += [f"; {name}"]
        if i in dict(ROUTES[NCR]):
            L += when(f"fBt == {i + 1}", ["set fRoad to 1"])
        L += when(f"fSay == {i + 1}", [put("*_MF_Say", 0), ops_line(f"objective {name}")])
        taken, held = [], []                      # capture outcomes go to the operations log
        for f in CHAIN:
            short = FACTIONS[f][0]
            taken += when(f"fFac == {f}", [ops_line(f"{short} takes {name}")])
            held += when(f"fFac == {f}", [ops_line(f"{short} is thrown back at {name}")])
        win = ["set fWin to 1", "set fLostD to fG", put(f"_MF_O{i}", "fFac"), put(f"_MF_L{i}", f"(fTick + {OCCUPATION_TICKS})"), *site_hit(i),
               "set fG to fMen * (70 + GetRandomPercent / 5) / 100", *when("fG < 1", ["set fG to 1"]),
               put(f"_MF_G{i}", "fG"), "set fLostA to fMen - fG", *when("fZ > 0", [put(f"_MF_Z{i}", "(fZ - 1)")]),
               *taken, f'WriteStringToFile "mf_war.log" 1 "%g %g {i} 1%r" fTick fFac']
        lose = ["set fFail to 1", "set fLostD to fG", "set fG to fG * (75 + GetRandomPercent * 3 / 20) / 100",
                *when("fG < 4", ["set fG to 4"]), "set fLostD to fLostD - fG",
                put(f"_MF_G{i}", "fG"), "set fT to fMen * (50 + GetRandomPercent / 5) / 100",
                put("*_MF_Back", "fT"), "set fLostA to fMen - fT", *held,
                ops_line(f"the assault on {name} failed"),
                f'WriteStringToFile "mf_war.log" 1 "%g %g {i} 0%r" fTick fFac']
        fight = [f'set fAtk to fMen * {aux("*_MF_Pw")} * (80 + GetRandomPercent * 2 / 5) / 100',
                 f'set fAtk to fAtk * (75 + {aux("*_MF_Am")} / 2) / 100',
                 f'set fZ to {aux(f"_MF_Z{i}")}', f'set fM to {aux(f"*_MF_Q{i}")}',
                 "set fDef to fG * (1 + fZ * 0.18) * fM * (90 + GetRandomPercent / 5) / 100",
                 "set fFoe to fO", *when("fAtk > fDef", win, lose)]
        stale = [put("*_MF_Back", "fMen"), ops_line(f"{name} is already ours, the order is stale")]
        L += when(f"fBt == {i + 1}",
                  [put("*_MF_Bt", 0), f'set fMen to {aux("*_MF_Men")}', f'set fO to {aux(f"_MF_O{i}")}',
                   f'set fG to {aux(f"_MF_G{i}")}',
                   *when("fO == fFac", stale, when("fMen > 0", fight))])
        build = [f'set fZ to {aux(f"_MF_Z{i}")}',
                 *when(f"fZ < {FORT_MAX}",
                       [put(f"_MF_Z{i}", "(fZ + 1)"), "set fBuilt to 1", ops_line(f"{name} is fortified")])]
        reinforce = [f'set fG to {aux(f"_MF_G{i}")}', put(f"_MF_G{i}", "(fG + fMen)")]
        too_late = when("fMen > 0", ["set fUnsent to fMen"])
        L += when(f"fFx == {i + 1}",
                  [put("*_MF_Fx", 0), f'set fMen to {aux("*_MF_Add")}', f'set fO to {aux(f"_MF_O{i}")}',
                   *when("fO == fFac", when("fMen < 0", build, reinforce), too_late)])
    for f in CHAIN:
        books = [*when("fWin == 1", [add(f"*_MF_Won{f}", 1)]), *when("fFail == 1", [add(f"*_MF_Beat{f}", 1)]),
                 *when("fWin == 1 || fFail == 1", [add(f"*_MF_Fall{f}", "fLostA")]),
                 *when("fBuilt == 1", [add(f"_MF_Pool{f}", -FORT_COST)]), add(f"_MF_Pool{f}", "fUnsent")]
        L += when(f"fFac == {f}", books)
        L += when(f"fFoe == {f}", [*when("fWin == 1", [add(f"*_MF_Lost{f}", 1)]), add(f"*_MF_Fall{f}", "fLostD")])
    L += when(f"fFac == {LEGION} && fFoe == {NCR} && (fWin == 1 || fFail == 1)",
              [*when("fWin == 1", [add("*_MF_Terror", 1)]), *when("fRoad == 1", [add("*_MF_Burn", 1)])])
    return function([f"float {v}" for v in ("fTick", "fSay", "fBt", "fFx", "fFac", "fMen", "fO", "fG", "fZ", "fAtk",
                                            "fDef", "fM", "fT", "fWin", "fFail", "fBuilt", "fUnsent", "fFoe",
                                            "fLostA", "fLostD", "fRoad")], L)


def loyalty() -> str:
    """Once a war tick: how each colonel feels about the leader, and (Legion) who stands highest with Caesar.
    Losing ground costs loyalty, winning gains it, grudges fade, and an NCR whose stores are empty breeds resentment.
    The NCR leader can buy goodwill with supplies; the Legion's lagging branch takes men from the leading one."""
    L = [f'set fTick to {aux("_MF_Tick")}']
    for k, (faction, colonel, _) in enumerate(COMMANDS):
        amb, duty, base = TRAITS[colonel]
        places = sorted({i for _, kk, _, _, pl in UNITS if kk == k for i in pl})
        L += [f"; {colonel}", *loy(k), f'set fFav to {aux(f"_MF_Fav{k}")}', "set fNow to 0",
              *(line for i in places for line in when(f'{aux(f"_MF_O{i}")} == {faction}', ["set fNow to fNow + 1"])),
              f'set fOld to {aux(f"_MF_LoyHeld{k}")}']
        L += when("fOld > 0", [
            "set fOld to fOld - 1",
            *when("fNow < fOld", ["set fLoy to fLoy - 4 * (fOld - fNow)", "set fFav to fFav - 3 * (fOld - fNow)"]),
            *when("fNow > fOld", ["set fLoy to fLoy + 2 * (fNow - fOld)", "set fFav to fFav + 10 * (fNow - fOld)"])])
        L += [put(f"_MF_LoyHeld{k}", "(fNow + 1)"),
              f"if fLoy > {base}", "  set fLoy to fLoy - 1", f"elseif fLoy < {base}", "  set fLoy to fLoy + 1", "endif",
              f"if GetRandomPercent < {FAVOUR_FADE}", "  if fFav > 0", "    set fFav to fFav - 1", "  elseif fFav < 0", "    set fFav to fFav + 1", "  endif", "endif",
              "if fFav > 50", "  set fFav to 50", "endif", "if fFav < -50", "  set fFav to -50", "endif"]
        if faction == NCR:
            L += when(f'{aux(f"_MF_Sup{NCR}")} < 5', ["set fLoy to fLoy - 1"])
        L += ["if fLoy < 1", "  set fLoy to 1", "endif", "if fLoy > 100", "  set fLoy to 100", "endif",
              put(f"_MF_Loy{k}", "fLoy"), put(f"_MF_Fav{k}", "fFav")]
    L += [f"if GetRandomPercent < {FAVOUR_FADE}", f'  set fFav to {aux("_MF_FavV")}', "  if fFav > 0", "    set fFav to fFav - 1", "  endif",
          put("_MF_FavV", "fFav"), "endif", f'if {aux("_MF_FavV")} > 50', put("_MF_FavV", 50), "endif"]
    ncr = [k for k, (f, *_) in enumerate(COMMANDS) if f == NCR]
    pamper = ["set fMin to 101", "set fWho to -1"]
    for k in ncr:
        pamper += [*loy(k), *when("fLoy < fMin", ["set fMin to fLoy", f"set fWho to {k}"])]
    treat = [put("_MF_Pamper", f"(fTick + {PAMPER_EVERY})"), *when(
        f'fWho >= 0 && fMin < {PAMPER_BELOW} && {aux(f"_MF_Sup{NCR}")} >= {ATTACK_SUPPLIES + PAMPER_COST}',
        [add(f"_MF_Sup{NCR}", -PAMPER_COST),
         *(line for k in ncr for line in when(f"fWho == {k}", [
             put(f"_MF_Loy{k}", f"(fMin + {PAMPER_GAIN})"),
             ops_line(f"{ORG[NCR][0]} buys {COMMANDS[k][1]}'s goodwill with supplies")]))])]
    L += when(f'fTick >= {aux("_MF_Pamper")}', pamper + treat)
    legion = [k for k, (f, *_) in enumerate(COMMANDS) if f == LEGION]
    for k in legion:                              # a branch that trails takes men from the one Caesar favours
        for r in legion:
            if r == k:
                continue
            theirs = sorted({i for _, kk, _, _, pl in UNITS if kk == r for i in pl})
            mine = sorted({i for _, kk, _, _, pl in UNITS if kk == k for i in pl})
            steal = ["set fBest to -1", "set fAt to -1", "set fTo to -1"]
            for i in theirs:
                steal += when(f'{aux(f"_MF_O{i}")} == {LEGION} && {aux(f"_MF_G{i}")} > fBest', [f'set fBest to {aux(f"_MF_G{i}")}', f"set fAt to {i}"])
            for i in mine:
                steal += when(f'fTo < 0 && {aux(f"_MF_O{i}")} == {LEGION}', [f"set fTo to {i}"])
            move = [line for i in theirs for line in when(f"fAt == {i}", [add(f"_MF_G{i}", -RIVAL_TAKE)])]
            move += [line for i in mine for line in when(f"fTo == {i}", [add(f"_MF_G{i}", RIVAL_TAKE)])]
            move += [ops_line(f"{COMMANDS[k][1]}'s men take recruits meant for {COMMANDS[r][1]}'s post")]
            L += when(f'{aux(f"_MF_Fav{k}")} + 5 < {aux(f"_MF_Fav{r}")} && GetRandomPercent < {RIVAL_ODDS}',
                      [*steal, *when(f"fAt >= 0 && fTo >= 0 && fBest >= {HOLD + RIVAL_TAKE}", move)])
    return function([f"float {v}" for v in ("fTick", "fLoy", "fFav", "fNow", "fOld", "fMin", "fWho", "fBest", "fAt", "fTo")], L)


def cmd_hq() -> str:
    """Once a war tick: recruits arrive, messages move, and each leader holds council when it is due."""
    variables = [f"float {v}" for v in ("fTick", "fT", "fMan", "fWait", "fPool", "fSup", "fMor", "fCut", "fHeld",
                                        "fFld", "fWon", "fLost", "fBeat", "fFall", "fBurn", "fTerror",
                                        "fRaid", "fChoke", "fFlow", "fHorror", "fLc")]
    variables += [f"ref rS{u}" for u in range(len(UNITS))]
    variables += [f"ref r{kind}{k}" for kind in ("D", "M") for k in range(len(COMMANDS))]
    L = [f'let rS{u} := CompileScript "mf\\scout_{u}.txt"' for u in range(len(UNITS))]
    for k in range(len(COMMANDS)):
        L += [f'let rD{k} := CompileScript "mf\\decide_{k}.txt"', f'let rM{k} := CompileScript "mf\\pass_{k}.txt"']
    L.append(f'set fTick to {aux("_MF_Tick")}')
    L += [f"call rM{k}" for k in range(len(COMMANDS))]
    L += legion_methods()          # before events() clears the victory counts
    for f in CHAIN:
        L += events(f)
    day = [put("_MF_Day", "(fTick + 4)")]
    for f in CHAIN:
        day += ledger(f)
    L += when(f'fTick >= {aux("_MF_Day")}', day)
    for f in CHAIN:
        council = [put(f"_MF_Next{f}", f"(fTick + {DOCTRINE[f]['council']})")]
        for k, (faction, *_) in enumerate(COMMANDS):
            if faction == f:
                council += when(f'{aux(f"_MF_S{k}St")} == 0',
                                [*(f"call rS{u}" for u, unit in enumerate(UNITS) if unit[1] == k), f"call rD{k}"])
        L += when(f'fTick >= {aux(f"_MF_Next{f}")}', council)
    return function(variables, L)


OFFICER_CHUNK = 25
OFFICER_PARTS = [f"officers_{n}" for n in range((len(NEW_OFFICERS) + OFFICER_CHUNK - 1) // OFFICER_CHUNK)]


OFFICER_VERSION = 9      # raise when posts change: officers already in a save are moved


def place_officers(part: int) -> str:
    """Put these added characters in the world once per save; a dead one is not replaced."""
    marker = {r["name"]: r["marker"] for r in REGIONS}
    ground = {r["name"]: r["ground"] for r in REGIONS}
    L = []
    if part == 0:
        L += [f'set rBase to GetFormFromMod "{PLUGIN}" "000800"',
              'if rBase == 0 && AuxVarGetFlt "_MF_OfficerPluginWarned" 0 player == 0',
              f'  WriteStringToFile "mf_load.log" 1 "WARNING: enable {PLUGIN} for the new officers%r"',
              '  AuxVarSetFlt "_MF_OfficerPluginWarned" 1 0 player', "endif"]
    for n in range(part * OFFICER_CHUNK, min((part + 1) * OFFICER_CHUNK, len(NEW_OFFICERS))):
        name, post = NEW_OFFICERS[n]
        slot = sum(p == post for _, p in NEW_OFFICERS[:n])      # rows of four beside the marker
        spot = [ground[post][0] + (slot % 4) * 110 - 165, ground[post][1] + (slot // 4) * 110,
                ground[post][2] + 40]          # a little above, so nobody clips in
        face = []
        if name in POSTS:                      # stationed by name: command post or road block
            site, dx, dy, dz, angle, *indoors = POSTS[name]
            spot = [dx, dy, dz]
            post, face = site, [f"    set fPosZ to {angle}", "    rNpc.SetAngle Z fPosZ"]
        if name not in POSTS:
            indoors = []
        L += [f"set rBase to {officer_form(name)}",
              f'if rBase && AuxVarGetFlt "_MF_Npc{n}" 0 player < {OFFICER_VERSION} && GetDeadCount rBase == 0',
              f'  set rOld to AuxVarGetRef "_MF_Officer{n}" 0 player',
              "  if rOld", "    rOld.MarkForDelete", "  endif",
              f'  set rMarker to GetFormFromMod "FalloutNV.esm" "{marker[post]}"',
              "  set rNpc to rMarker.PlaceAtMe rBase 1",
              "  if rNpc",
              f"    set fX to {spot[0]}",
              f"    set fY to {spot[1]}",
              f"    set fPosZ to {spot[2]}",
              *(f'    set rMarker to GetFormFromMod "FalloutNV.esm" "{d}"' for d in indoors if name in POSTS),
              "    rNpc.MoveTo rMarker fX fY fPosZ", *face,
              f'    AuxVarSetFlt "_MF_Npc{n}" {OFFICER_VERSION} 0 player',
              f'    AuxVarSetRef "_MF_Officer{n}" rNpc 0 player', "  endif", "endif"]
    return function(["ref rBase", "ref rMarker", "ref rNpc", "ref rOld", "float fX", "float fY", "float fPosZ"], L)


FORT_VERSION = 6       # raise when a layout changes, so saves rebuild it


def forts(part: int) -> str:
    """Build a share of each place's fortifications while the NCR holds it, and clear them when it does not.

    shortcut: objects past the end of a shortened layout are not cleared from old saves.
    """
    index = {r["name"]: i for i, r in enumerate(REGIONS)}
    L = []
    for f, (name, props) in enumerate(FORTS.items()):
        i = index[name]
        rows = list(enumerate(props))[part * FORT_CHUNK:(part + 1) * FORT_CHUNK]
        built = f'AuxVarGetFlt "_MF_Fort{f}c{part}" 0 player'
        L += [f'set fOwner to AuxVarGetFlt "_MF_O{i}" 0 player',
              f'if fOwner != {NCR} || {built} != {FORT_VERSION}']      # lost the place, or an old layout
        for n, _ in rows:
            L += [f'  set rProp to AuxVarGetRef "_MF_Fort{f}_{n}" 0 player',
                  "  if rProp", "    rProp.Disable", "    rProp.MarkForDelete",
                  f'    AuxVarErase "_MF_Fort{f}_{n}" -1 player', "  endif"]
        L += [f'  AuxVarSetFlt "_MF_Fort{f}c{part}" 0 0 player', "endif",
              f'if fOwner == {NCR} && {built} == 0',
              f'  AuxVarSetFlt "_MF_Fort{f}c{part}" {FORT_VERSION} 0 player',
              f'  set rMarker to GetFormFromMod "FalloutNV.esm" "{REGIONS[i]["marker"]}"']
        for n, (form, dx, dy, dz, angle) in rows:
            mod, _, formid = form.rpartition(":")           # squad members come from our plugin
            L += [f'  set rBase to GetFormFromMod "{mod or "FalloutNV.esm"}" "{formid}"',
                  "  set rProp to rMarker.PlaceAtMe rBase 1",
                  f"  set fX to {dx}", f"  set fY to {dy}", f"  set fPosZ to {dz}",
                  "  rProp.MoveTo rMarker fX fY fPosZ", f"  set fTurn to {angle}", "  rProp.SetAngle Z fTurn",
                  "  rProp.Disable", "  rProp.Enable",
                  f'  AuxVarSetRef "_MF_Fort{f}_{n}" rProp 0 player']
        L.append("endif")
    return function(["float fOwner", "float fX", "float fY", "float fPosZ", "float fTurn",
                     "ref rMarker", "ref rBase", "ref rProp"], L)


def works_script(group: int) -> str:
    """Put a captain's checkpoint or watch post in the world while it stands, and clear it when it is lost.
    Pooled soldiers (see pool_main) are alive only as far as the war says: a place's garrison share decides how many
    of its men appear, and men who die while it is loaded are taken off that garrison when it is cleared."""
    L = []
    for i, kind, rows in work_groups()[group]:
        key = f"_MF_Work{i}{kind}"
        built = f'AuxVarGetFlt "{key}" 0 player'
        ordered = "" if kind == "Gn" else f' && AuxVarGetFlt "_MF_Lcl" 0 player < {DEPOT_GROUPS[kind]}' if kind in DEPOT_GROUPS \
            else f' && AuxVarGetFlt "_MF_{kind}{i}" 0 player == 1'
        owner = LEGION if kind == "Lg" else REGIONS[i]["owner"] if kind == "Cg" else NCR
        pooled = kind in POOLED
        if pooled:       # generic soldiers only exist while the player is near and the pool has room
            ordered += f' && AuxVarGetFlt "*_MF_Near{i}" 0 player == 1'
        men = sum(r[0].startswith(PLUGIN) for r in rows)
        L += ["set fWant to 0",
              *when(f'AuxVarGetFlt "_MF_O{i}" 0 player == {owner}{ordered}', [f"set fWant to {WORKS_VERSION}"]),
              f"if {built} != fWant"]
        for n, row in enumerate(rows):
            dead = []
            if pooled and row[0].startswith(PLUGIN):
                dead = ["    if rProp.GetDead == 1", f'      set fG to AuxVarGetFlt "_MF_G{i}" 0 player',
                        "      if fG > 1", f'        AuxVarSetFlt "_MF_G{i}" (fG - 1) 0 player', "      endif",
                        "      set rWho to rProp.GetKiller", "      if rWho == player",       # the company will remember this
                        f'        AuxVarSetFlt "_MF_Slew{owner}_{i}" (AuxVarGetFlt "_MF_Slew{owner}_{i}" 0 player + 1) 0 player',
                        "      endif", "    endif"]
            L += [f'  set rProp to AuxVarGetRef "{key}_{n}" 0 player',
                  "  if rProp", *dead, "    rProp.Disable", "    rProp.MarkForDelete",
                  f'    AuxVarErase "{key}_{n}" -1 player', "  endif"]
        L += ["  if fWant > 0", f'    set rMarker to GetFormFromMod "FalloutNV.esm" "{REGIONS[i]["marker"]}"']
        if pooled:
            L += [f'    set fAlive to AuxVarGetFlt "_MF_G{i}" 0 player * {men} / {max(REGIONS[i]["garrison"], 1)}']
        rank = 0
        for n, (form, dx, dy, dz, angle) in enumerate(rows):
            mod, _, formid = form.rpartition(":")
            body = [f'    set rBase to GetFormFromMod "{mod or "FalloutNV.esm"}" "{formid}"',
                    "    set rProp to rMarker.PlaceAtMe rBase 1",
                    f"    set fX to {dx}", f"    set fY to {dy}", f"    set fPosZ to {dz}",
                    "    rProp.MoveTo rMarker fX fY fPosZ", f"    set fTurn to {angle}", "    rProp.SetAngle Z fTurn",
                    "    rProp.Disable", "    rProp.Enable",
                    f'    AuxVarSetRef "{key}_{n}" rProp 0 player']
            if pooled and form.startswith(PLUGIN):
                L += [f"    if fAlive > {rank}", *("  " + b for b in body), "    endif"]
                rank += 1
            else:
                L += body
        L += ["  endif", f'  AuxVarSetFlt "{key}" fWant 0 player', "endif"]
    return function(["float fWant", "float fX", "float fY", "float fPosZ", "float fTurn", "float fAlive", "float fG",
                     "ref rMarker", "ref rBase", "ref rProp", "ref rWho"], L)


RECALL_PER_FILE = 25


def stationed() -> list:
    """(aux key, site, dx, dy, dz, angle[, indoor anchor]) for everyone who has a post to return to."""
    number = {name: n for n, (name, _) in enumerate(NEW_OFFICERS)}
    people = [(f"_MF_Officer{number[who]}", *post) for who, post in POSTS.items()]
    return people + [(f"_MF_Fort{f}_{n}", name, dx, dy, dz, angle)
                     for f, (name, props) in enumerate(FORTS.items())
                     for n, (form, dx, dy, dz, angle) in enumerate(props) if form.startswith(PLUGIN)]


def recall(part: int) -> str:
    """Send stationed people back to their posts after a fight has moved them. Only when the player is far
    enough away not to see it; near the player they idle where they are."""
    marker = {r["name"]: r["marker"] for r in REGIONS}
    L = []
    for key, site, dx, dy, dz, angle, *indoors in stationed()[part * RECALL_PER_FILE:(part + 1) * RECALL_PER_FILE]:
        L += [f'set rNpc to AuxVarGetRef "{key}" 0 player',
              "if rNpc",
              "  if rNpc.GetDead == 0 && rNpc.IsInCombat == 0 && player.GetDistance rNpc > 5000",
              f'    set rMarker to GetFormFromMod "FalloutNV.esm" "{indoors[0] if indoors else marker[site]}"',
              f"    set fX to {dx}", f"    set fY to {dy}", f"    set fPosZ to {dz}",
              "    rNpc.MoveTo rMarker fX fY fPosZ", f"    set fPosZ to {angle}", "    rNpc.SetAngle Z fPosZ",
              "  endif", "endif"]
    return function(["ref rNpc", "ref rMarker", "float fX", "float fY", "float fPosZ"], L)


def patrol() -> str:
    """Link each team to its ring of waypoint markers; the patrol package in their record walks it. Links are
    not kept in saves, so this runs again after every load."""
    site = "188 Trading Post"
    i = next(n for n, r in enumerate(REGIONS) if r["name"] == site)
    number = {name: n for n, (name, _) in enumerate(NEW_OFFICERS)}
    row = {form: n for n, (form, *_) in enumerate(FORTS[site])}
    f = list(FORTS).index(site)

    def key(who):
        if who in number:
            return f"_MF_Officer{number[who]}"
        return f"_MF_Fort{f}_{row[f'{PLUGIN}:{0xA00 + SOLDIERS.index(who):06X}']}"

    L = [f'if AuxVarGetFlt "_MF_O{i}" 0 player == {NCR}',
         f'  set rMarker to GetFormFromMod "FalloutNV.esm" "{REGIONS[i]["marker"]}"',
         '  set rBase to GetFormFromMod "FalloutNV.esm" "00003B"']
    for team, route in WAYPOINTS.items():
        for n, (dx, dy, dz) in enumerate(route):
            L += [f'  set rW{n} to AuxVarGetRef "_MF_Way{team}{n}" 0 player',
                  f"  if rW{n} == 0", f"    set rW{n} to rMarker.PlaceAtMe rBase 1",
                  f"    set fX to {dx}", f"    set fY to {dy}", f"    set fPosZ to {dz}",
                  f"    rW{n}.MoveTo rMarker fX fY fPosZ",
                  f'    AuxVarSetRef "_MF_Way{team}{n}" rW{n} 0 player', "  endif"]
        L += [f"  rW{n}.SetLinkedReference rW{(n + 1) % len(route)}" for n in range(len(route))]
        for who in PATROLS[team]:
            L += [f'  set rNpc to AuxVarGetRef "{key(who)}" 0 player',
                  "  if rNpc", "    rNpc.SetLinkedReference rW0", "    rNpc.EvaluatePackage", "  endif"]
    L.append("endif")
    points = max(map(len, WAYPOINTS.values()))
    return function(["ref rMarker", "ref rBase", "ref rNpc", *(f"ref rW{n}" for n in range(points)),
                     "float fX", "float fY", "float fPosZ"], L)


def rings(part: int) -> str:
    """The lieutenants' rounds at each company place. Links are not kept in saves, like the patrols' above."""
    number = {name: n for n, (name, _) in enumerate(NEW_OFFICERS)}
    L = []
    for site, ring in list(GARRISON["rings"].items())[part * RINGS_PER_FILE:(part + 1) * RINGS_PER_FILE]:
        i, route = INDEX[site], ring["route"]
        L += [f'if AuxVarGetFlt "_MF_O{i}" 0 player == {NCR}',
              f'  set rMarker to GetFormFromMod "FalloutNV.esm" "{REGIONS[i]["marker"]}"',
              '  set rBase to GetFormFromMod "FalloutNV.esm" "00003B"']
        for n, (dx, dy, dz) in enumerate(route):
            L += [f'  set rW{n} to AuxVarGetRef "_MF_Ring{i}x{n}" 0 player',
                  f"  if rW{n} == 0", f"    set rW{n} to rMarker.PlaceAtMe rBase 1",
                  f"    set fX to {dx}", f"    set fY to {dy}", f"    set fPosZ to {dz}",
                  f"    rW{n}.MoveTo rMarker fX fY fPosZ",
                  f'    AuxVarSetRef "_MF_Ring{i}x{n}" rW{n} 0 player', "  endif"]
        L += [f"  rW{n}.SetLinkedReference rW{(n + 1) % len(route)}" for n in range(len(route))]
        for k, who in enumerate(ring["who"]):
            L += [f'  set rNpc to AuxVarGetRef "_MF_Officer{number[who]}" 0 player',
                  "  if rNpc", f"    rNpc.SetLinkedReference rW{k % len(route)}",     # spread round the ring
                  "    rNpc.EvaluatePackage", "  endif"]
        L.append("endif")
    return function(["ref rMarker", "ref rBase", "ref rNpc", "ref rW0", "ref rW1", "ref rW2", "ref rW3",
                     "float fX", "float fY", "float fPosZ"], L)


def report() -> str:
    """F10: how many places each side holds. A separate file so an error here cannot stop the war."""
    variables = ["int iKey", "float fPhase"] + [f"float c{f}" for f in FACTIONS]
    keys = ("Man", "Wait", "Pool", "Sup", "Mor", "Cut", "Dead")
    variables += [f"float f{key}" for key in keys]
    L = [f'set c{f} to AuxVarGetFlt "*_MF_C{f}" 0 player' for f in FACTIONS]
    L.append('set fPhase to AuxVarGetFlt "_MF_Phase" 0 player')
    rows = "%r".join(f"{short}: %g" for short, *_ in FACTIONS.values())
    L.append(f'MessageBoxEx "MOJAVE FRONTLINES - phase %g (0 standstill, 1 skirmishes, 2 war)%r%r{rows}" fPhase '
             + " ".join(f"c{f}" for f in FACTIONS))
    for f in CHAIN:
        L += [f'set f{key} to AuxVarGetFlt "_MF_{key}{f}" 0 player' for key in keys]
        L.append(f'WriteStringToFile "mf_ui.log" 1 "{FACTIONS[f][0]}: %g men at home, %g waiting, %g recruits%r'
                 f'supplies %g, morale %g, places cut off %g, fallen %g%r" ' + " ".join(f"f{k}" for k in keys))
    return function(variables, L, "iKey")


def chain() -> str:
    """F8: the chain of command as it stands, one line per command; an officer the hunters killed shows as vacant."""
    L = [f'set fTick to {aux("_MF_Tick")}']
    for k, (f, colonel, units) in enumerate(COMMANDS):
        L += [f"set fVac to 0"]
        names = [colonel] + [captain for captain, _ in units]
        text = f"{FACTIONS[f][0]}: {colonel}"
        for name in names:
            if name in GONE:
                L += when(f'fTick < {aux(f"_MF_Gone{GONE[name]}")}', ["set fVac to fVac + 1"])
        text += " commands " + ", ".join(f"{c} ({REGIONS[INDEX[ps[0]]]['name']})" for c, ps in units)
        L += [f'WriteStringToFile "mf_ui.log" 1 "{text}, officers short: %g%r" fVac']
        for u, (_, kk, _, captain, _) in enumerate(UNITS):
            if kk == k:
                L += [f'set fDead to {aux(f"_MF_Courier{u}")}',
                      *when("fDead > 0", [f'WriteStringToFile "mf_ui.log" 1 "  {captain}\'s company remembers the Courier: %g dead by their hand%r" fDead'])]
        for name in names:                                   # who stands in the dead officer's place now
            for m, (heir, _, _) in enumerate(heirs(name) if name in GONE and officer_form(name) else [], 1):
                L += when(f'{aux(f"_MF_Heir{GONE[name]}")} == {m}', [f'WriteStringToFile "mf_ui.log" 1 "  {heir} has taken over from {name}%r"'])
    return function(["float fTick", "float fVac", "float fDead"], L)


def loader(name: str, files: list[str], register: list[str]):
    """A Script Runner file that compiles its function files; registers the first only if all compiled."""
    def build() -> str:
        L = [HEADER, "int iGood", "float fDay"] + [f"ref r{n}" for n in range(len(files))]
        L += ["set fDay to GameDaysPassed", f'WriteStringToFile "mf_load.log" 1 "--- {name}: loading on game day %g%r" fDay']
        L += [f'let r{n} := CompileScript "mf\\{f}.txt"' for n, f in enumerate(files)]
        groups = [range(i, min(i + 20, len(files))) for i in range(0, len(files), 20)]    # a line has a length cap
        L.append("set iGood to 0")
        for k, group in enumerate(groups):          # a failed group is logged: files 20k to 20k+19 of the list
            L += ["if " + " && ".join(f"r{n}" for n in group), "  set iGood to iGood + 1", "else",
                  f'  WriteStringToFile "mf_load.log" 1 "  file group {k} failed%r"', "endif"]
        L.append(f'WriteStringToFile "mf_load.log" 1 "{name} loader: %g of {len(groups)} groups compiled%r" iGood')
        L.append(f"if iGood == {len(groups)}")
        L += [f"  {line}" for line in register]
        L += [f'  WriteStringToFile "mf_load.log" 1 "{name} loaded%r"', "else"]
        L += [f'  WriteStringToFile "mf_load.log" 1 "{name} FAILED to compile%r"',
              f'  MessageExAlt 10 "Mojave Frontlines: {name} failed to load. See mf_load.log"',      # the one screen notice: silence looks like a working mod
              "endif"]
        return "\n".join(L) + "\n"
    return build


SCRIPTS = {
    "plugins/scripts/ln_mf_war.txt": loader("war", ["war_tick", *PARTS, *OFFICER_PARTS], [
        'AuxVarSetFlt "*_MF_Dirty" 1 0 player',      # redraw after every load
        'AuxVarSetFlt "*_MF_Hello" 1 0 player',
        'AuxVarSetFlt "_MF_Phase" 0 0 player',
        "SetGameMainLoopCallback r0 1 60 1"]),       # every 60 frames, gameplay only
    "plugins/scripts/ln_mf_ui.txt": loader("ui", ["war_report", "war_phase", "war_chain"], [
        "SetOnKeyDownEventHandler r0 1 68",          # 68 = F10
        "SetOnKeyDownEventHandler r1 1 87",          # 87 = F11
        "SetOnKeyDownEventHandler r2 1 66"]),        # 66 = F8, not bound in the vanilla game
    "user_defined_functions/mf/war_chain.txt": chain,
    "plugins/scripts/ln_mf_pool.txt": loader("pool", ["pool_main", *WORK_PARTS], [f"SetGameMainLoopCallback r0 1 {POOL_EVERY} 1"]),
    "user_defined_functions/mf/pool_main.txt": pool_main,
    "user_defined_functions/mf/war_tick.txt": war_main,
    "user_defined_functions/mf/war_report.txt": report,
    "user_defined_functions/mf/war_phase.txt": force_phase,
    "user_defined_functions/mf/war_menu.txt": menu,
    "plugins/scripts/ln_mf_menu.txt": menu_loader,
    "user_defined_functions/mf/courier.txt": courier,
    "user_defined_functions/mf/loyalty.txt": loyalty,
    "user_defined_functions/mf/cmd_hq.txt": cmd_hq,
    "user_defined_functions/mf/routes.txt": routes,
    "user_defined_functions/mf/sites.txt": sites,
    "user_defined_functions/mf/families.txt": families,
    **{f"user_defined_functions/mf/{p}.txt": (lambda k=k: succession(k)) for k, p in enumerate(SUCCESSION_PARTS)},
    **{f"user_defined_functions/mf/{p}.txt": (lambda k=k: memory(k)) for k, p in enumerate(MEMORY_PARTS)},
    **{f"user_defined_functions/mf/{p}.txt": (lambda n=n: forts(n)) for n, p in enumerate(FORT_PARTS)},
    **{f"user_defined_functions/mf/{p}.txt": (lambda n=n: works_script(n)) for n, p in enumerate(WORK_PARTS)},
    **{f"user_defined_functions/mf/{p}.txt": (lambda n=n: recall(n)) for n, p in enumerate(RECALL_PARTS)},
    **{f"user_defined_functions/mf/{p}.txt": (lambda n=n: rings(n)) for n, p in enumerate(RING_PARTS)},
    **{f"user_defined_functions/mf/{p}.txt": (lambda n=n: hunt(n)) for n, p in enumerate(HUNT_PARTS)},
    "user_defined_functions/mf/patrol.txt": patrol,
    "plugins/scripts/ln_mf_patrol.txt": loader("patrol", ["patrol"], []),
    **{f"user_defined_functions/mf/officers_{n}.txt": (lambda n=n: place_officers(n)) for n in range(len(OFFICER_PARTS))},
    **{f"user_defined_functions/mf/{kind}_{n}.txt": (lambda b=build, n=n: b(n))
       for kind, build, count in (("scout", scout, len(UNITS)), ("act", act, len(UNITS)),
                                  ("decide", decide, len(COMMANDS)), ("pass", pass_down, len(COMMANDS)))
       for n in range(count)},
    "user_defined_functions/mf/checkpoint.txt": checkpoint_preview,
    "plugins/scripts/ln_mf_props.txt": loader("checkpoint", ["checkpoint"], [
        "SetOnKeyDownEventHandler r0 1 65"]),        # 65 = F7
}
for _n, _slots in enumerate(chunks()):
    for _kind, _build in (("tick", tick_chunk), ("draw", draw_chunk), ("init", init_chunk), ("place", place_chunk),
                          ("supply", supply_chunk), ("strike", strike_chunk),
                          ("raid", raid_chunk), ("build", build_chunk), ("intel", intel_chunk)):
        SCRIPTS[f"user_defined_functions/mf/{_kind}_{_n}.txt"] = lambda b=_build, s=_slots: b(s)

def generated_file_mismatches(output: Path = OUT) -> list[str]:
    """List missing, stale, or unexpected generated paths without writing to disk."""
    expected = set(SCRIPTS)
    actual = (
        {path.relative_to(output).as_posix() for path in output.rglob("*") if path.is_file()}
        if output.exists() else set()
    )
    mismatches = [f"missing: {path}" for path in sorted(expected - actual)]
    mismatches.extend(f"unexpected: {path}" for path in sorted(actual - expected))
    for path in sorted(expected & actual):
        if (output / path).read_text() != SCRIPTS[path]():
            mismatches.append(f"stale: {path}")
    return mismatches


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check generated files without writing")
    args = parser.parse_args(argv)
    if args.check:
        mismatches = generated_file_mismatches()
        if mismatches:
            print("Generated runtime files are out of sync:")
            print("\n".join(mismatches))
            return 1
        print(len(REGIONS), "places,", len(SCRIPTS), "files in sync")
        return 0

    for path, build in SCRIPTS.items():
        target = OUT / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(build())
    print(len(REGIONS), "places,", len(SCRIPTS), "files generated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
