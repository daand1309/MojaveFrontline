"""Site types and starting development: the one table the Python simulation and the generated scripts share.

A *site* is one physical place in the shared map adapter (the 54 authored rows in
research/geography/regions.json plus seven appended Strip/Freeside places). A development level (0-5) says how
built-up it is; fortification (0-5, `fort` in regions.json) is a separate track. Which levels a place can reach
depends on its type. Starting levels are the mod's reading of the place at the start of the game
(mod interpretation, not canon). Only the NCR and the Legion build in this version; see PROJECT_STATUS.md.
"""

# type -> highest development level a place of that type can reach
SITE_TYPES = {
    "military_base": 5, "minor_outpost": 3, "forward_position": 3, "road_checkpoint": 2, "caravan_stop": 3,
    "trading_settlement": 4, "civilian_settlement": 4, "fortified_community": 4, "industrial_facility": 4,
    "research_facility": 4, "power_facility": 4, "water_facility": 4, "natural_stronghold": 4, "ruined_building": 2,
    "casino_headquarters": 5, "hidden_bunker": 5, "specialist_installation": 5,
}

# place -> (type, development level at the start of the game)
SITES = {
    "Primm": ("trading_settlement", 2), "Nipton": ("ruined_building", 0), "Camp Searchlight": ("forward_position", 2),
    "Camp Forlorn Hope": ("military_base", 3), "Novac": ("trading_settlement", 2), "Camp McCarran": ("military_base", 4),
    "The Strip": ("casino_headquarters", 5), "Red Rock Canyon": ("natural_stronghold", 3),
    "Nellis Air Force Base": ("specialist_installation", 4), "Hoover Dam": ("military_base", 5),
    "Ranger Station Foxtrot": ("minor_outpost", 1), "NCR Sharecropper Farms": ("civilian_settlement", 2),
    "Aerotech Office Park": ("industrial_facility", 2), "Camp Golf": ("minor_outpost", 2),
    "Ranger Station Alpha": ("minor_outpost", 1), "188 Trading Post": ("caravan_stop", 2),
    "Boulder City": ("civilian_settlement", 2), "Ranger Station Delta": ("minor_outpost", 1),
    "HELIOS One": ("power_facility", 3), "El Dorado Substation": ("power_facility", 1), "Sloan": ("road_checkpoint", 1),
    "Ranger Station Charlie": ("minor_outpost", 1), "Ranger Station Echo": ("minor_outpost", 1),
    "Mojave Outpost": ("military_base", 3), "Bitter Springs": ("civilian_settlement", 1),
    "Ranger Station Bravo": ("minor_outpost", 1), "Crimson Caravan Company": ("caravan_stop", 3),
    "The Fort": ("military_base", 5), "Legate's Camp": ("forward_position", 2), "Nelson": ("forward_position", 1),
    "Techatticup Mine": ("forward_position", 1), "Legion Raid Camp": ("forward_position", 1),
    "Cottonwood Cove": ("forward_position", 2), "Jacobstown": ("fortified_community", 3),
    "Westside South Entrance": ("fortified_community", 2), "Freeside's East Gate": ("civilian_settlement", 2),
    "Goodsprings": ("civilian_settlement", 2), "Red Rock Drug Lab": ("industrial_facility", 1),
    "Vault 19": ("hidden_bunker", 2), "NCR Correctional Facility": ("fortified_community", 3),
    "Powder Ganger Camp North": ("minor_outpost", 1), "Powder Ganger Camp South": ("minor_outpost", 1),
    "Powder Ganger Camp East": ("minor_outpost", 1), "Powder Ganger Camp West": ("minor_outpost", 1),
    "Nellis Hangars": ("specialist_installation", 3), "Nellis Array": ("specialist_installation", 2),
    "Hidden Valley": ("hidden_bunker", 4), "South Vegas Ruins East Entrance": ("ruined_building", 1),
    "Allied Technologies Offices": ("research_facility", 1), "Follower's Outpost": ("civilian_settlement", 3),
    "Remnants Bunker": ("hidden_bunker", 2), "REPCONN Test Site": ("research_facility", 2),
    "Black Mountain": ("natural_stronghold", 3), "Camp Guardian": ("ruined_building", 0),
    # appended later by sim/geography.py: the Strip's casinos and Freeside's powers
    "Lucky 38": ("casino_headquarters", 5), "Gomorrah": ("casino_headquarters", 4), "The Tops": ("casino_headquarters", 4),
    "Ultra-Luxe": ("casino_headquarters", 4), "Atomic Wrangler": ("trading_settlement", 2),
    "Silver Rush": ("specialist_installation", 2), "King's School of Impersonation": ("fortified_community", 2),
}
