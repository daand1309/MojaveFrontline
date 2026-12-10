"""Named Mojave locations at their real map positions, with starting holders.

Holders are transcribed from the faction map the user supplied (2026-12-10, a community map,
not game data). Positions come from the map markers in the user's FalloutNV.esm.
usage: python3 tools/atlas.py ["<game folder>"]   -> lists locations, reports names not found
"""
import struct
import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from esm import records, text      # noqa: E402

DEFAULT_GAME = Path.home() / "games/Fallout - New Vegas"
# The world map picture, in exterior cells. Fitted to 8 icons on the in-game map (error under 3 px of 1024);
# the WRLD MNAM corner cells (-35..25) do not describe the picture and placed everything wrongly.
MAP_LEFT, MAP_TOP, MAP_SPAN = -43.0, 43.9, 76.9

HOLDERS = {
    "NCR": ["Ranger Station Foxtrot", "Camp McCarran", "NCR Sharecropper Farms", "Aerotech Office Park",
            "Camp Golf", "Ranger Station Alpha", "188 Trading Post", "Boulder City", "Hoover Dam",
            "Ranger Station Delta", "Camp Forlorn Hope", "HELIOS One", "El Dorado Substation", "Sloan",
            "Ranger Station Charlie", "Ranger Station Echo", "Mojave Outpost", "Bitter Springs",
            "Ranger Station Bravo", "Crimson Caravan Company"],
    "LEGION": ["Fortification Hill", "Legate's Camp", "Nelson", "Techatticup Mine", "Legion Raid Camp",
               "Cottonwood Cove", "Dry Wells"],
    "HOUSE": ["Freeside's North Gate"],
    "INDEPENDENT": ["Jacobstown", "Westside South Entrance", "Freeside's East Gate", "Goodsprings",
                    "Novac", "Primm"],
    "KHANS": ["Red Rock Canyon", "Red Rock Drug Lab"],
    "PG": ["Vault 19", "NCR Correctional Facility", "Powder Ganger Camp North",
           "Powder Ganger Camp South", "Powder Ganger Camp East", "Powder Ganger Camp West"],
    "BOOMERS": ["Nellis Air Force Base", "Nellis Hangars", "Nellis Array"],
    "BOS": ["Hidden Valley"],
    "FIENDS": ["South Vegas Ruins East Entrance", "Allied Technologies Offices"],
    "FOLLOWERS": ["Follower's Outpost"],
    "REMNANTS": ["Remnants Bunker"],
    "BRIGHT": ["REPCONN Test Site"],
    "UTOBITHA": ["Black Mountain"],
    "DESTROYED": ["Nipton", "Camp Searchlight", "Camp Guardian"],
}


@lru_cache
def markers(game: Path = DEFAULT_GAME) -> dict:
    """{marker name: (u, v)} as fractions of the Mojave world map (0,0 = top left)."""
    out = {}
    world = None
    for rtype, _, subs in records(game / "Data/FalloutNV.esm", {"WRLD"}):
        if rtype == "WRLD":
            world = text(subs, "EDID")      # its references follow it
        elif rtype == "REFR" and "XMRK" in subs and world == "WastelandNV":
            x, y = struct.unpack_from("<ff", subs["DATA"][0])
            u, v = (x / 4096 - MAP_LEFT) / MAP_SPAN, (MAP_TOP - y / 4096) / MAP_SPAN
            if 0 <= u <= 1 and 0 <= v <= 1:
                out.setdefault(text(subs, "FULL"), (u, v))
    return out


def locations(game: Path = DEFAULT_GAME):
    """[(name, holder, u, v)] and the names that have no marker."""
    found, missing, all_markers = [], [], markers(game)
    for holder, names in HOLDERS.items():
        for name in names:
            if name in all_markers:
                found.append((name, holder, *all_markers[name]))
            else:
                missing.append(name)
    return found, missing


if __name__ == "__main__":
    found, missing = locations(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_GAME)
    print(len(found), "found; missing:", missing)
    wanted = [w.split()[-1] for w in missing]
    print("similar markers:", sorted(n for n in markers() if any(w in n for w in wanted)))
