"""The one faction table: sim id -> game FACT, runtime index, command model, doctrine, infrastructure.

FACT FormIDs come from sim/data.py (checked against FalloutNV.esm). `runtime` is the index used by the generated
scripts (tools/gen_runtime.py FACTIONS); 6 = "Independent" catch-all, so several sim factions share it for now.
Command types and doctrines are the directive's wording (mod interpretation); `builds` is the infrastructure
profile: "full" has a five-level progression, "limited" tops out lower, "none" is not a normal path.
Only NCR and LEGION build in the current version.
"""

# id: (runtime index, command model, doctrine, builds)
REGISTRY = {
    "NCR": (1, "conventional_hierarchy", "attrition_logistics", "full"),
    "LEGION": (2, "conventional_hierarchy", "shock_occupation", "full"),
    "HOUSE": (3, "automated_network", "automation_security", "full"),
    "YESMAN": (6, "automated_network", "independent_coalition", "full"),
    "KHANS": (4, "tribal_council", "mobile_raiding", "full"),
    "PG": (7, "independent_cells", "ambush_sabotage", "limited"),
    "FIENDS": (8, "independent_warbands", "raid_intimidation", "limited"),
    "BOOMERS": (5, "specialist_group", "fixed_artillery_defence", "full"),
    "BOS": (9, "specialist_group", "concealed_technology", "full"),
    "FOLLOWERS": (10, "humanitarian_administration", "medical_relief", "full"),
    "KINGS": (17, "political_family", "neighbourhood_influence", "full"),
    "OMERTA": (14, "political_family", "intrigue_sabotage", "full"),
    "WHITEGLOVE": (15, "political_family", "institutional_security", "full"),
    "CHAIRMEN": (16, "political_family", "casino_influence", "full"),
    "VANGRAFF": (18, "commercial_administration", "specialist_arms", "full"),
    "GUNRUNNERS": (6, "informal_collective", "arms_production", "full"),
    "CRIMSON": (6, "commercial_administration", "caravan_trade", "full"),
    "WESTSIDE": (6, "volunteer_militia", "water_agriculture", "full"),
    "VIPERS": (6, "independent_warbands", "opportunistic_ambush", "limited"),
    "JACKALS": (6, "independent_warbands", "local_ambush", "limited"),
    "SCORPIONS": (6, "independent_warbands", "urban_intimidation", "limited"),
    "UTOBITHA": (13, "independent_warbands", "mountain_stronghold", "full"),
    "BRIGHT": (12, "specialist_group", "technical_departure", "none"),
    "REMNANTS": (11, "specialist_group", "veteran_specialists", "none"),
    "JACOBSTOWN": (6, "volunteer_militia", "mountain_community", "full"),
}
CAN_BUILD_NOW = {"NCR", "LEGION"}      # shortcut: others get a profile only; construction comes after the project system
