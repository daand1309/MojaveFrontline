"""Write the NCR army group document and chart:  python3 tools/army_group.py

Named officers are actors in FalloutNV.esm, posted where the game places them (nearest war place or cell).
The unit structure is mod design. Unfilled posts stay unnamed: no characters are invented.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sim.command import NCR, ORG          # noqa: E402  the companies' sectors
OUT = ROOT / "research/factions"
SQUAD, PLATOON_HQ, COMPANY_HQ, BATTALION_HQ = 5, 2, 4, 6
# generic characters are named from this list, in a fixed spread so reruns give the same people
_POOL = [n for n in (OUT / "names.txt").read_text().split("\n") if n and not n.startswith("#")]
NAMES = [_POOL[(i * 37) % len(_POOL)] for i in range(len(_POOL))]
# captain's surname -> the three places of the company's sector, one per platoon
_SECTOR = {captain.split()[-1]: places for _, units in ORG[NCR][1] for captain, places in units}
# (battalion, commander, HQ, companies); a company is (letter, commander, [places of its 3 platoons])
# Colonels run battalions and captains run companies. The game's majors, lieutenants and sergeants who held
# those posts before serve as seconds; the colonels and captains it lacks are generic (NAMES[80..89]).
BATTALIONS = [
    ("1st Battalion - the Dam", "Colonel Cassandra Moore", "Hoover Dam", [
        ("A", f"Captain {NAMES[80]}, with Sergeant Andrews", _SECTOR[NAMES[80].split()[-1]]),
        ("B", f"Captain {NAMES[81]}, with Lieutenant Monroe", _SECTOR[NAMES[81].split()[-1]]),
        ("C", "Captain Gilles, with Lieutenant Markland", _SECTOR["Gilles"])]),
    ("2nd Battalion - McCarran and the Strip road", "Colonel James Hsu", "Camp McCarran", [
        ("D", f"Captain {NAMES[0]}", _SECTOR[NAMES[0].split()[-1]]),
        ("E", f"Captain {NAMES[82]}, with Lieutenant Romanowski", _SECTOR[NAMES[82].split()[-1]]),
        ("F", "Captain Jinx", _SECTOR["Jinx"])]),
    ("3rd Battalion - Colorado front (second: Major Polatli)", f"Colonel {NAMES[88]}", "Camp Forlorn Hope", [
        ("G", f"Captain {NAMES[83]}, with Tech Sergeant Reyes", _SECTOR[NAMES[83].split()[-1]]),
        ("H", f"Captain {NAMES[84]}, with Lieutenant Haggerty", _SECTOR[NAMES[84].split()[-1]]),
        ("I", f"Captain {NAMES[85]}, with First Sergeant Astor", _SECTOR[NAMES[85].split()[-1]])]),
    ("4th Battalion - southern road (second: Major Knight)", f"Colonel {NAMES[89]}", "Mojave Outpost", [
        ("J", f"Captain {NAMES[86]}, with Sergeant Kilborn", _SECTOR[NAMES[86].split()[-1]]),
        ("K", f"Captain {NAMES[87]}, with Lieutenant Hayes", _SECTOR[NAMES[87].split()[-1]])]),
]
RANGERS = [("Alpha", "Ranger Lineholm"), ("Bravo", "Ranger Ericsen"), ("Charlie", f"Ranger {NAMES[1]}"),
           ("Delta", "Ranger Pason"), ("Echo", "Ranger Erasmus"), ("Foxtrot", "Ranger Kudlow")]
ATTACHED = [("1st Recon (snipers)", "Major Dhatri, Lieutenant Gorobets", "Camp McCarran", 10),
            ("Military Police", "Captain Marie Pappas", "NCR Military Police HQ", 12),
            ("Quartermaster", "Sergeant Daniel Contreras", "Camp McCarran", 5),
            ("Medical and engineers", f"Captain {NAMES[5]}", "Hoover Dam", 10)]
# actor base forms in FalloutNV.esm
OFFICERS = {
    "General Lee Oliver": "1300A9", "Colonel Cassandra Moore": "1206FC", "Colonel James Hsu": "0E8992",
    "Chief Hanlon": "104310", "Major Polatli": "120DCC", "Major Knight": "13D6A4", "Captain Gilles": "12AC9E",
    "First Sergeant Astor": "13FE78", "Lieutenant Hayes": "0E2C94", "Lieutenant Monroe": "10C6DD",
    "Lieutenant Romanowski": "0F05E2", "Lieutenant Haggerty": "0E07D5", "Sergeant Kilborn": "136FD3",
    "Tech Sergeant Reyes": "10D23D", "Ranger Lineholm": "11BAEE", "Ranger Ericsen": "11E4FC",
    "Ranger Pason": "11EBDD", "Ranger Erasmus": "11FB7C", "Ranger Kudlow": "120183",
    "Sergeant Andrews": "137121",
}
PLUGIN = "MojaveFrontlines.esp"
# our own Legion officers, so the hunters have someone to kill that no quest needs. FormID 0xC10 + position.
# Guards for the Strip's casinos and Freeside (mod-added, generic): plugin FormID, name, vanilla base NPC, faction it joins.
# Bases are self-contained (no template, no script); "Casino Guard" 14EFEF and a Kings Gang Member 118392.
CASINO_GUARDS = [(0xC20, "Omerta Guard", 0x14EFEF, 0x10C6F8), (0xC21, "Chairman Guard", 0x14EFEF, 0x117508),
                 (0xC22, "White Glove Guard", 0x14EFEF, 0x116F10), (0xC23, "Van Graff Guard", 0x14EFEF, 0x118368),
                 (0xC24, "Kings Guard", 0x118392, 0x111484)]
CASINO_POSTS = {"Gomorrah": 0xC20, "The Tops": 0xC21, "Ultra-Luxe": 0xC22, "Silver Rush": 0xC23,
                "King's School of Impersonation": 0xC24, "Atomic Wrangler": 0xC24}
LEGION_DECANI = [("Decanus Cassius", "Cottonwood Cove"), ("Decanus Titus", "Legion Raid Camp"),
                 ("Decanus Marius", "Nelson"), ("Decanus Brutus", "Techatticup Mine")]


def places() -> set:
    return {r["name"] for r in json.loads((ROOT / "research/geography/regions.json").read_text()) if r["owner"] == 1}


def post_of(spot: str, sector: list) -> str:
    """Where a platoon's officers stand: its own place, or the company's first when the enemy holds it."""
    return spot if spot in places() else next(s for s in sector if s in places())


# officers the game lacks, added by the plugin: (name, post). Their FormID is 0x800 + position, so only append.
NEW_OFFICERS = [
    ("Captain Jinx", "El Dorado Substation"),            # friend of the mod's author
    (f"Captain {NAMES[0]}", "Camp McCarran"), (f"Ranger {NAMES[1]}", "Ranger Station Charlie"),
    (f"Colonel {NAMES[2]}", "Hoover Dam"), (f"Major {NAMES[3]}", "Hoover Dam"),
    (f"Major {NAMES[4]}", "Hoover Dam"), (f"Captain {NAMES[5]}", "Hoover Dam"),
]
_STAFF = len(NEW_OFFICERS)
# every platoon's lieutenant and sergeant, posted with the platoon
for _k, _spot in enumerate(post_of(spot, spots) for *_, units in BATTALIONS for *_, spots in units for spot in spots):
    _lt, _sgt = NAMES[_STAFF - 1 + 2 * _k:_STAFF + 1 + 2 * _k]      # NAMES[0..5] name the officers above
    NEW_OFFICERS += [(f"Lieutenant {_lt}", _spot), (f"Sergeant {_sgt}", _spot)]
# appended last so earlier FormIDs keep their people
for _n, (_, _boss, _hq, _units) in enumerate(BATTALIONS):
    NEW_OFFICERS += [(_captain.split(",")[0], post_of(_spots[0], _spots)) for _, _captain, _spots in _units
                     if any(_captain.startswith(f"Captain {NAMES[80 + _k]}") for _k in range(8))]
    if _boss in (f"Colonel {NAMES[88]}", f"Colonel {NAMES[89]}"):
        NEW_OFFICERS.append((_boss, _hq))
OFFICERS.update({name: f"{PLUGIN}:{0x800 + n:06X}" for n, (name, _) in enumerate(NEW_OFFICERS)})
DUTY = ["gate", "patrol", "reserve"]
# teams that walk the trading post, sergeant first: F1-2 (the patrol squad), and the platoon sergeant with two
# of the reserve. The names are filled in below.
PATROLS = {"south": [], "north": []}
# squad members the plugin defines: a corporal and 4 privates each; FormID is 0xA00 + position, so only append.
# shortcut: F1 platoon only, until seen in game. Names start at NAMES[100], clear of the officers'.
SOLDIERS = [f"{'Private' if i else 'Sergeant' if s == 1 else 'Corporal'} {NAMES[100 + 5 * s + i]}, F1-{s + 1}"
            for s in range(3) for i in range(5)]
KIND = {"1": "rifle", "2": "rifle", "3": "heavy"}   # 3rd platoon of each company carries the heavy weapons


PATROLS["south"] = SOLDIERS[5:8]
PATROLS["north"] = [next(n for n, p in NEW_OFFICERS if p == "188 Trading Post" and n.startswith("Sergeant"))]
PATROLS["north"] += SOLDIERS[11:13]


def companies() -> list:
    """The chain of command per unit: (unit, its officer or None, commander above, [places it holds])."""
    out = []
    for _, boss, _, units in BATTALIONS:
        for letter, captain, spots in units:
            officer = next((n for n in OFFICERS if captain.startswith(n)), None)
            out.append((f"{letter} Company", officer, boss, list(dict.fromkeys(spots))))
    out += [(f"Ranger team {n}", who if who in OFFICERS else None, "Chief Hanlon", [f"Ranger Station {n}"])
            for n, who in RANGERS]
    return out


def build():
    posted = {p for *_, companies in BATTALIONS for _, _, spots in companies for p in spots}
    posted |= {f"Ranger Station {n}" for n, _ in RANGERS}
    assert places() <= posted, f"NCR places with no unit: {places() - posted}"
    platoon = 3 * SQUAD + PLATOON_HQ
    company = 3 * platoon + COMPANY_HQ
    n_companies = sum(len(b[3]) for b in BATTALIONS)
    line = sum(len(b[3]) * company + BATTALION_HQ for b in BATTALIONS)
    ranger = len(RANGERS) * SQUAD + BATTALION_HQ
    attached = sum(a[3] for a in ATTACHED)
    total = line + ranger + attached + 8

    d = ["# NCR Army Group Mojave", "",
         "GENERATED by tools/army_group.py - edit the tables there.",
         "Named officers exist in the game and are shown near where it places them; ranks above squad, unit",
         "numbers and postings are mod design. Posts the game has nobody for are filled by officers the mod adds",
         f"({PLUGIN}): " + ", ".join(f"{n} at {p}" for n, p in NEW_OFFICERS) + ".",
         "", f"**Paper strength:** {total} soldiers: {len(BATTALIONS)} battalions, {n_companies} companies,",
         f"{n_companies * 3} platoons, {n_companies * 9} line squads, {len(RANGERS)} ranger teams. "
         "This is an organisation, not what the game can spawn at once.",
         "", "## Command", "",
         "| Post | Holder | Where |", "|---|---|---|",
         "| Head of state | President Kimball (outside the army group) | - |",
         "| Commanding General | General Lee Oliver | Hoover Dam |",
         "| Deputy, the Dam | Colonel Cassandra Moore | Hoover Dam |",
         "| Deputy, McCarran | Colonel James Hsu | Camp McCarran |",
         "| Ranger Chief | Chief Hanlon | Camp Golf |",
         "| Chief of staff | Colonel " + NAMES[2] + " | Hoover Dam |",
         "| Intelligence | Major " + NAMES[3] + " | Hoover Dam |",
         "| Operations | Major " + NAMES[4] + " | Hoover Dam |",
         "", "## Standard units", "",
         "| Unit | Made of | Strength | Led by |", "|---|---|---|---|",
         f"| Squad | 4 troopers + 1 leader | {SQUAD} | Corporal or Sergeant |",
         f"| Platoon | 3 squads + HQ | {platoon} | Lieutenant, platoon sergeant |",
         f"| Company | 3 platoons + HQ | {company} | Captain, first sergeant |",
         "| Battalion | 2-3 companies + HQ | - | Colonel or Major |",
         "", "Rifle squad: service rifles, grenades. Heavy squad: marksman carbines, sniper rifles. "
         "Ranger team: repeaters, revolvers."]
    people = iter(name for name, _ in NEW_OFFICERS[_STAFF:])
    for name, boss, hq, companies in BATTALIONS:
        d += ["", f"## {name}", "", f"Commander: **{boss}**, HQ {hq}. Strength {len(companies) * company + BATTALION_HQ}."]
        for letter, captain, spots in companies:
            d += ["", f"### {letter} Company - {captain}", "",
                  "| Platoon | Lieutenant | Sergeant | Posted at | Type | 1st squad | 2nd squad | 3rd squad |",
                  "|---|---|---|---|---|---|---|---|"]
            for n, spot in enumerate(spots, 1):
                squads = " | ".join(f"{letter}{n}-{s} {DUTY[s - 1]}" for s in (1, 2, 3))
                d.append(f"| {n}/{letter} | {next(people)} | {next(people)} | {post_of(spot, spots)} | {KIND[str(n)]} | {squads} |")
    d += ["", "## Ranger Command", "", f"Chief Hanlon, Camp Golf. Strength {ranger}.", "",
          "| Team | Station | Leader |", "|---|---|---|"]
    d += [f"| {n} | Ranger Station {n} | {who} |" for n, who in RANGERS]
    d += ["", "Other named rangers, unassigned: Ghost and Jackson (Mojave Outpost), Milo (Nelson), Grant, Stella and",
          "Stevens (Hoover Dam), Andy (retired, Novac), Gomez (safehouse).",
          "", "## Attached units", "", "| Unit | Led by | Where | Strength |", "|---|---|---|---|"]
    d += [f"| {u} | {who} | {where} | {n} |" for u, who, where, n in ATTACHED]
    d += ["", "Other named soldiers: Lt. Carrie Boyd (McCarran), Captain Parker, Corporals Betsy and Sterling and",
          "Sergeant Bitter-Root (McCarran), Sergeant McCredie (Camp Golf), Sergeant Cooper (Nelson), Sergeant Lee",
          "(held at the Powder Ganger south camp).",
          "", "## Using this in the mod", "",
          "- Named officers are quest characters: never spawn copies or kill them.",
          "- A checkpoint is one squad plus one ranger. Spawn only the squads near the player.",
          "- The war still tracks one garrison number per place; platoons are not simulated yet.", ""]

    c = ["flowchart LR", '  G["General Oliver<br/>Army Group Mojave"]']
    for i, (name, boss, _, companies) in enumerate(BATTALIONS):
        c.append(f'  G --> B{i}["{name}<br/>{boss}"]')
        c += [f'  B{i} --> {letter}["{letter} Coy: {", ".join(dict.fromkeys(spots))}"]' for letter, _, spots in companies]
    c += ['  G --> R["Ranger Command<br/>Chief Hanlon"]', '  R --> RT["6 ranger teams, stations Alpha to Foxtrot"]']
    c += [f'  G --> X{i}["{u}<br/>{who}"]' for i, (u, who, _, _) in enumerate(ATTACHED)]
    return "\n".join(d), "\n".join(c) + "\n", total


if __name__ == "__main__":
    doc, chart, total = build()
    (OUT / "NCR_ARMY_GROUP.md").write_text(doc)
    (OUT / "ncr_army_group.mermaid").write_text(chart)
    print("strength", total)
