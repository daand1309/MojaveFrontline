"""Fight the war headless, many times over, and report how both commanders did:  python3 tools/campaign.py

Runs the generated scripts (tests/obscript.py), so it measures the war's rules, not the game.
"""
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "tests")]
import gen_runtime as g          # noqa: E402
from obscript import Game        # noqa: E402

SEEDS, DAYS = 20, 90
LEGION_NAMES = ("Caesar", "Aurelius", "Dead Sea", "Severus", "Nelson decanus")


def fight(seed: int, days: int = DAYS) -> dict:
    war = Game(seed, 2)
    for f in g.FACTIONS:
        war.aux[f"*_MF_C{f}"] = len(war.held(f))
    out = dict.fromkeys(("ncr_won", "ncr_lost", "leg_won", "leg_lost", "sends", "sent", "big_sends", "built",
                         "no_build", "works", "own_call", "terror", "harassed", "rangers", "driven_off", "botch", "refuse", "no_supply", "stale", "no_ground", "raids", "waves",
                         "morale", "supply"), 0)
    for day in range(days):
        for _ in range(4):
            war.step()
        out["morale"] += war.aux["_MF_Mor1"] / days
        out["supply"] += war.aux["_MF_Sup1"] / days
    for line in war.log:
        if m := re.fullmatch(r"\d+ (\d+) \d+ ([01])", line):
            side = {"1": "ncr", "2": "leg"}.get(m[1])
            if side:
                out[f"{side}_{'won' if m[2] == '1' else 'lost'}"] += 1
        elif m := re.search(r": (.+?) sends (\d+)(?:\.\d+)? men forward", line):
            if not any(n in m[1] for n in LEGION_NAMES):
                out["sends"] += 1
                out["sent"] += int(m[2])
                out["big_sends"] += int(m[2]) >= 40
        elif " is fortified" in line:
            out["built"] += 1
        elif "gets no fortifying done" in line:
            out["no_build"] += 1
        elif "botches" in line:
            out["botch"] += 1
        elif "refuses to move" in line:
            out["refuse"] += 1
        elif "no supplies to attack" in line:
            out["no_supply"] += 1
        elif "order is stale" in line:
            out["stale"] += 1
        elif "no ground left" in line:
            out["no_ground"] += 1
        elif " sets up " in line:
            out["works"] += 1
        elif "leaves crosses" in line:
            out["terror"] += 1
        elif " harass " in line:
            out["harassed"] += 1
        elif "rangers hit" in line:
            out["rangers"] += 1
        elif "without waiting" in line:
            out["own_call"] += 1
        elif "is driven off" in line:
            out["driven_off"] += 1
        elif "raiders strike" in line:
            out["raids"] += 1
        elif "a wave of" in line:
            out["waves"] += 1
    gate = g.INDEX["Mojave Outpost"]
    out["ncr"], out["legion"] = len(war.held(1)), len(war.held(2))
    out["outpost_lost"] = int(war.aux[f"_MF_O{gate}"] != 1)
    out["ncr_dead"], out["leg_dead"] = war.aux.get("_MF_Dead1", 0), war.aux.get("_MF_Dead2", 0)
    return out


def campaign(seeds: int = SEEDS, days: int = DAYS) -> dict:
    """The median of each count over the seeds, except the gate: how many wars lost it."""
    runs = [fight(seed, days) for seed in range(1, seeds + 1)]
    out = {key: round(statistics.median(r[key] for r in runs), 1) for key in runs[0]}
    out["outpost_lost"] = sum(r["outpost_lost"] for r in runs)
    out["ncr_range"] = (min(r["ncr"] for r in runs), max(r["ncr"] for r in runs))
    out["leg_range"] = (min(r["legion"] for r in runs), max(r["legion"] for r in runs))
    return out


if __name__ == "__main__":
    for key, value in campaign().items():
        print(f"{key:13} {value}")
