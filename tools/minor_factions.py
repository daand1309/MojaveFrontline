"""Write research/factions/MINOR_FACTIONS.md: the structure of every faction besides the NCR and the Legion.

python3 tools/minor_factions.py     Footprints come from the generated war (REGIONS); commanders are from
research/factions/ORDER_OF_BATTLE.md (game records) or marked lore (not checked against the game file). Tiers,
"war action now" and "to build" are mod design / the state of the code. Nothing here has been seen in game.
"""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import gen_runtime as g                                    # noqa: E402
from sim.registry import REGISTRY                          # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "research/factions/MINOR_FACTIONS.md"

# id: (name, chain of command, tiers, war action now, to build)    lore = not checked in the game file
DOC = {
    "KHANS": ("Great Khans", "Papa Khan -> Jessup, Regis -> chapter leads at Red Rock Canyon, Boulder City",
              "Great Khan (line), Great Khan Warrior (shotguns); mobile bands of 3-4 on bikes",
              "raids NCR roads and outposts from Red Rock Canyon; gives up at 7 places",
              "Council vote on peace/war (tribal_council); camps that move; Boulder City chapter as a separate band"),
    "PG": ("Powder Gangers", "Eddie (NCRCF) -> splinter leaders Samuel Cooke, Joe Cobb; cells report to nobody",
           "Powder Ganger (dynamite, 9mm), Escaped Convict, Bodyguard; cells of 4",
           "raids near Vault 19 and the Correctional Facility; harasses the road",
           "cells that act on their own roll (independent_cells); sabotage of NCR depots; retreat to Vault 19"),
    "FIENDS": ("Fiends", "Motor-Runner -> Cook-Cook, Driver Nephi, Violet -> warbands of melee Fiends",
               "Fiend (melee, drugs); warbands of 4",
               "raids the Strip's edge and Freeside's gates; hurts NCR roads",
               "warband sizes that grow after a win; Vault 3 / South Vegas as a base to besiege; fights the Kings"),
    "BOOMERS": ("Boomers", "Pearl -> Loyal, Jack, Raquel (lore) -> gunners; no field army",
                "Boomer (flight suit, rocket and mortar crews); fixed positions",
                "shells nearby caravans and the Crimson Caravan; defends Nellis",
                "ammo stock that limits shelling; shelling only inside a range ring; plane-ride NCR diplomacy"),
    "BOS": ("Brotherhood of Steel", "Elder McNamara -> Paladin, Knights (Hidden Valley ranks)",
            "Knight, Paladin, Scribe; power armour is rare and never leaves the bunker",
            "defends Hidden Valley only",
            "concealed_technology doctrine: a hidden stock that opens at one threshold; no expansion"),
    "FOLLOWERS": ("Followers of the Apocalypse", "Julie Farkas (Follower's Outpost) -> doctors, guards (lore)",
                  "Medic, guard; no soldiers",
                  "mends places in the war (relief +10); no attacks",
                  "clinic network: levels of medical relief that raise morale of whoever holds the local places"),
    "REMNANTS": ("Enclave Remnants", "no single leader (Remnants Bunker veterans)",
                 "Remnant (veteran specialist, armoured)", "defends the Bunker only",
                 "veteran_specialists: a handful of strong units, no supply, one scripted trigger"),
    "BRIGHT": ("Bright Brotherhood", "Jason Bright -> a few researchers",
               "researchers and guards; no army", "defends REPCONN only",
               "technical_departure: they leave on their own timer; the site becomes empty"),
    "UTOBITHA": ("Utobitha (Black Mountain Nightkin)", "Tabitha -> Nightkin squads (lore: Tabitha, no leader record checked)",
                 "Nightkin, super mutants; squads of 3", "raids HELIOS One from Black Mountain",
                 "mountain_stronghold: a leader record check, a real attack rule against the Legion's camps too"),
    "HOUSE": ("Mr. House", "Mr. House -> securitron network (no human chain)",
              "securitrons, Lucky 38 defence; automated_network",
              "defends the Strip; the Chairmen/guards family act separately",
              "securitron army sized by a power budget; a base record for a guard securitron (none found yet)"),
    "OMERTA": ("Omertas (Gomorrah)", "Big Sal (lore) -> capos -> thugs", "Omerta Thug, Omerta Guard (mod)",
               "skim NCR convoys (-3 supplies); 3 guards at Gomorrah", "debt-collection income; open war on the White Glove"),
    "CHAIRMEN": ("Chairmen (The Tops)", "Benny/Swank (lore) -> bodyguards -> goons", "Chairman, Chairman Bodyguard, Chairman Guard (mod)",
                 "reinforce the Strip garrison (10% per tick); 3 guards", "casino_influence: cash that buys garrison"),
    "WHITEGLOVE": ("White Glove Society (Ultra-Luxe)", "Mortimer (lore) -> staff, bouncers", "White Glove, White Glove Guard (mod)",
                   "patronage mends casino condition (+5); 3 guards", "institutional_security: staff that doubles as a garrison"),
    "KINGS": ("Kings (Freeside)", "The King -> Pacer, Kings bodyguards -> gang members", "Kings Gang Member, Kings Guard (mod)",
              "patrol Freeside (+1 garrison), mend East Gate and Wrangler (+10); 2-3 guards each", "neighbourhood_influence: block-by-block loyalty"),
    "VANGRAFF": ("Van Graffs (Silver Rush)", "Alexander Van Graff (lore) -> Gloria -> thugs", "Van Graff Thug, Van Graff Guard (mod)",
                 "sell arms to NCR (+2 supplies, 8%)", "specialist_arms: a stock that scales with trade"),
}


def footprint(run: int) -> str:
    rows = [r for r in g.REGIONS if r["owner"] == run]
    return f"{len(rows)} places, {sum(r['garrison'] for r in rows)} garrison: " + (", ".join(r["name"] for r in rows) or "none")


def build() -> str:
    L = ["# The other factions", "",
         "GENERATED by tools/minor_factions.py. Each faction gets what the NCR and Legion have: a command model, a chain, "
         "unit tiers, a footprint, what it does in the war now, and what to build next. Names marked lore are not checked "
         "against the game file; FormIDs are in ORDER_OF_BATTLE.md. Nothing here has been seen in game.", ""]
    for key, (name, chain, tiers, now, build_next) in DOC.items():
        run, model, doctrine, builds = REGISTRY[key]
        L += [f"## {name}", "", f"- **Model:** {model}; doctrine {doctrine}; infrastructure {builds}",
              f"- **Chain:** {chain}", f"- **Units:** {tiers}", f"- **Holds now:** {footprint(run)}",
              f"- **War action now:** {now}", f"- **To build:** {build_next}", ""]
    L += ["## Left out", "", "Gunrunners, Crimson Caravan, Westside, Jacobstown, Vipers, Jackals and Scorpions share the "
          "'Independent' runtime id and have no chain yet; they need their own runtime ids first."]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    OUT.write_text(build())
    print(OUT)
