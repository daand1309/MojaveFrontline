"""Initial campaign dataset (PROVISIONAL - seeded from wiki + fnv_decomp research).

Every form id here is a vanilla `FalloutNV.esm` FACT. Region control values are the
author's initial hypothesis from research/factions/LORE.md; they MUST be replaced by
an XEdit export before Phase 2 sign-off.
"""

from __future__ import annotations

from .core import commander, faction, region

FACTIONS = [
    faction("NCR", "0x000A46E7", "New California Republic", 100.0, 62, 70, 12000, "ncr", True),
    faction("LEGION", "0x000EE68A", "Caesar's Legion", 85.0, 70, 65, 9000, "legion", True, 0.65),
    faction("HOUSE", "0x00175C2F", "Mr. House / Lucky 38", 70.0, 55, 90, 400, "house", True, 0.15),
    faction("YESMAN", "0x0016A21B", "Independent Vegas", 0.0, 40, 50, 50, "independent"),
    faction("KHANS", "0x000E78C5", "Great Khans", 22.0, 58, 45, 900, "independent", False, 0.40),
    faction("PG", "0x00101F42", "Powder Gangers", 15.0, 45, 35, 600, "raider"),
    faction("FIENDS", "0x000EF323", "Fiends", 18.0, 52, 30, 800, "raider"),
    faction("BOOMERS", "0x000FED3F", "Boomers", 20.0, 60, 60, 400, "independent", False, 0.10),
    faction("BOS", "0x0001D3FE", "Brotherhood of Steel", 25.0, 55, 55, 300, "independent", False, 0.20),
    faction("FOLLOWERS", "0x00117E12", "Followers of the Apocalypse", 6.0, 60, 40, 200, "independent"),
    faction("KINGS", "0x00111484", "The Kings", 10.0, 55, 40, 300, "independent"),
    faction("OMERTA", "0x0010C6F8", "Omertas", 8.0, 50, 50, 200, "house"),
    faction("WHITEGLOVE", "0x00116F10", "White Glove Society", 8.0, 50, 50, 200, "house"),
    faction("CHAIRMEN", "0x00117508", "Chairmen", 8.0, 50, 50, 200, "house"),
    faction("VANGRAFF", "0x00118368", "Van Graffs", 7.0, 50, 55, 120, "independent"),
    faction("GUNRUNNERS", "0x000E6050", "Gun Runners", 9.0, 55, 70, 150, "independent"),
    faction("CRIMSON", "0x000FED1D", "Crimson Caravan", 7.0, 50, 60, 150, "ncr"),
    faction("WESTSIDE", "0x000F9DD6", "Westside", 5.0, 50, 35, 120, "independent"),
    faction("VIPERS", "0x0015F16E", "Vipers", 6.0, 45, 25, 200, "raider"),
    faction("JACKALS", "0x00168992", "Jackals", 6.0, 45, 25, 200, "raider"),
    faction("SCORPIONS", "0x000F7A4E", "Scorpions", 5.0, 45, 25, 150, "raider"),
    faction("UTOBITHA", "0x000E9481", "State of Utobitha", 9.0, 50, 30, 250, "raider"),
    faction("BRIGHT", "0x0008058D", "Bright Brotherhood", 6.0, 50, 30, 150, "independent"),
    faction("REMNANTS", "0x001680A8", "Enclave Remnants", 12.0, 45, 50, 60, "independent"),
    faction("JACOBSTOWN", "0x0013DE87", "Jacobstown", 10.0, 55, 40, 150, "independent"),
]

REGIONS = [
    region("south_corridor", "Southern Corridor", 3, ["se_nipton", "novac", "vegas_west"],
           {"NCR": 55, "PG": 35}, fort=1),
    region("se_nipton", "Nipton Road", 2, ["south_corridor", "e_searchlight", "novac"],
           {"LEGION": 60, "NCR": 15}),
    region("e_searchlight", "Searchlight Basin", 3, ["se_nipton", "forlorn", "dam"],
           {"NCR": 50, "LEGION": 35}, fort=1),
    region("forlorn", "Forlorn Hope Front", 4, ["e_searchlight", "novac", "dam"],
           {"NCR": 50, "LEGION": 45}, fort=2),
    region("novac", "Novac Hills", 3, ["south_corridor", "se_nipton", "forlorn", "vegas_west"],
           {"NCR": 30, "LEGION": 20}, fort=1),
    region("vegas_west", "West Vegas", 4, ["south_corridor", "novac", "vegas_core", "nw_redrock"],
           {"NCR": 60, "FIENDS": 30}, fort=2),
    region("vegas_core", "The Strip", 5, ["vegas_west", "nw_redrock", "ne_nellis"],
           {"HOUSE": 88, "KINGS": 12}, fort=5),
    region("nw_redrock", "Red Rock Canyon", 3, ["vegas_west", "vegas_core", "ne_nellis"],
           {"KHANS": 80, "NCR": 8}, fort=3),
    region("ne_nellis", "Nellis", 3, ["vegas_core", "nw_redrock", "dam"],
           {"BOOMERS": 95}, fort=4),
    region("dam", "Hoover Dam", 5, ["e_searchlight", "forlorn", "ne_nellis"],
           {"NCR": 55, "LEGION": 45}, fort=3),
]

CMDS = [
    commander("ncr-hsu", "Col. James Hsu", "NCR", 5, "vegas_west", 80, 85),
    commander("ncr-moore", "Col. Cassandra Moore", "NCR", 5, "dam", 75, 88, "ncr-hsu"),
    commander("ncr-hanlon", "Chief Hanlon", "NCR", 4, "dam", 55, 82, "ncr-hsu"),
    commander("ncr-polarli", "Maj. Polatli", "NCR", 3, "forlorn", 70, 60, "ncr-moore"),
    commander("ncr-haggerty", "Lt. Haggerty", "NCR", 3, "novac", 60, 55, "ncr-hsu"),
    commander("ncr-jackson", "Ranger Jackson", "NCR", 2, "south_corridor", 65, 50, "ncr-hanlon"),
    commander("ncr-hayes", "Lt. Hayes", "NCR", 2, "south_corridor", 60, 45, "ncr-jackson"),
    commander("ncr-gilles", "Capt. Gilles", "NCR", 2, "forlorn", 62, 48, "ncr-polarli"),
    commander("leg-caesar", "Caesar", "LEGION", 5, "dam", 90, 95),
    commander("leg-lanius", "Legate Lanius", "LEGION", 5, "dam", 85, 98, "leg-caesar"),
    commander("leg-vulpes", "Vulpes Inculta", "LEGION", 4, "se_nipton", 80, 88, "leg-caesar"),
    commander("leg-deadsea", "Dead Sea", "LEGION", 3, "forlorn", 70, 65, "leg-lanius"),
    commander("leg-aurelius", "Aurelius of Phoenix", "LEGION", 3, "e_searchlight", 65, 60, "leg-lanius"),
    commander("leg-alexus", "Alexus", "LEGION", 2, "e_searchlight", 60, 45, "leg-aurelius"),
    commander("khan-papa", "Papa Khan", "KHANS", 4, "nw_redrock", 80, 70),
    commander("khan-karl", "Karl", "KHANS", 2, "nw_redrock", 55, 60, "khan-papa"),
    commander("khan-jessup", "Jessup", "KHANS", 2, "nw_redrock", 60, 40, "khan-papa"),
    commander("house-house", "Mr. House", "HOUSE", 5, "vegas_core", 100, 100),
    commander("house-benny", "Benny", "HOUSE", 3, "vegas_core", 45, 55, "house-house"),
    commander("house-swank", "Swank", "HOUSE", 2, "vegas_core", 60, 40, "house-benny"),
    commander("pg-eddie", "Eddie", "PG", 3, "south_corridor", 55, 45),
    commander("pg-cobb", "Joe Cobb", "PG", 2, "south_corridor", 45, 40, "pg-eddie"),
    commander("pg-cooke", "Samuel Cooke", "PG", 2, "south_corridor", 50, 55, "pg-eddie"),
    commander("fiend-motor", "Motor-Runner", "FIENDS", 3, "vegas_west", 65, 55),
    commander("fiend-cook", "Cook-Cook", "FIENDS", 2, "vegas_west", 40, 50, "fiend-motor"),
    commander("fiend-violet", "Violet", "FIENDS", 2, "vegas_west", 45, 45, "fiend-motor"),
    commander("boomer-pearl", "Pearl", "BOOMERS", 4, "ne_nellis", 80, 60),
    commander("boomer-loyal", "Loyal", "BOOMERS", 3, "ne_nellis", 70, 55, "boomer-pearl"),
    commander("bos-mcnamara", "Elder McNamara", "BOS", 4, "nw_redrock", 65, 70),
    commander("bos-hardin", "Head Paladin Hardin", "BOS", 3, "nw_redrock", 50, 75, "bos-mcnamara"),
    commander("kings-king", "The King", "KINGS", 3, "vegas_core", 85, 50),
    commander("kings-pacer", "Pacer", "KINGS", 2, "vegas_core", 40, 40, "kings-king"),
]


# Quest-pivotal NPCs: the abstract simulation may never kill them (only the game may).
# Provisional list, pending a quest-usage audit. Lanius is flagged essential in FalloutNV.esm.
PROTECTED = {
    "ncr-hsu", "ncr-moore", "ncr-hanlon", "leg-caesar", "leg-lanius", "leg-vulpes",
    "house-house", "house-benny", "house-swank", "khan-papa", "boomer-pearl",
    "bos-mcnamara", "kings-king",
}
for _c in CMDS:
    _c["protected"] = _c["id"] in PROTECTED


def dataset() -> dict:
    return {"factions": FACTIONS, "regions": REGIONS, "cmds": CMDS}
