"""Commander AI:  python3 -m sim.command [--days 20] [--seed 1]

Faction leader -> region commander (colonel) -> company commander (captain). Reports travel up, orders travel
down, and every hop takes time, so the leader always decides on old news. One rule set for every faction with
a chain of command; its doctrine says how slow and how sloppy it is. The NCR is overstretched and badly
officered; the Legion is quick and obedient. Factions without a chain only raid.

Prototype on the real war map (research/geography/regions.json); not yet in the game. One tick is 6 hours.
State is plain dicts and lists so it can be saved and later ported to the game scripts.
"""

from __future__ import annotations

import argparse

from .core import Rng
from .geography import load_regions
NCR, LEGION = 1, 2
# who a faction fights; the Strip, the Boomers, the Followers and the like are left alone. 0 = unclaimed
ENEMIES = {NCR: {0, 2, 4, 7, 8}, LEGION: {0, 1}}
HOLD = 8                 # men who never leave a place
FORT_MAX, FORT_COST = 5, 10

DOCTRINE = {
    # hop: ticks per link of the chain; council: ticks between leader decisions; skill: officer quality range
    # income: new men per day; odds: strength advantage wanted before attacking
    NCR: {"hop": 2, "council": 8, "skill": (15, 55), "income": 12, "odds": 1.1},
    LEGION: {"hop": 1, "council": 4, "skill": (70, 95), "income": 14, "odds": 1.2},
}

# (region commander, [(captain, the three places of the company's sector)])
ORG = {
    NCR: ("General Oliver", [
        ("Colonel Moore", [("Captain Finch", ["Hoover Dam", "The Fort", "Legate's Camp"]),
                           ("Captain Gorman", ["Boulder City", "Ranger Station Delta", "Ranger Station Alpha"]),
                           ("Captain Gilles", ["Bitter Springs", "Camp Golf", "Ranger Station Bravo"])]),
        ("Colonel Hsu", [("Captain Abbott", ["Camp McCarran", "Aerotech Office Park", "Ranger Station Foxtrot"]),
                         ("Captain Heffernan", ["NCR Sharecropper Farms", "Crimson Caravan Company",
                                                "Freeside's East Gate"]),
                         ("Captain Jinx", ["188 Trading Post", "El Dorado Substation", "Sloan"])]),
        ("Colonel Everett", [("Captain Acosta", ["Camp Forlorn Hope", "Nelson", "Techatticup Mine"]),
                             ("Captain Berryman", ["HELIOS One", "Ranger Station Charlie", "Novac"]),
                             ("Captain Caffrey", ["Camp Searchlight", "Ranger Station Echo", "Cottonwood Cove"])]),
        ("Colonel Gatlin", [("Captain Conley", ["Mojave Outpost", "Nipton", "Legion Raid Camp"]),
                            ("Captain Devlin", ["Primm", "NCR Correctional Facility", "Powder Ganger Camp South"])]),
    ]),
    # only the detachment west of the river takes orders here: Lanius's host waits at The Fort for the Dam
    LEGION: ("Caesar", [
        ("Aurelius of Phoenix", [("Decanus Severus", ["Cottonwood Cove", "Legion Raid Camp", "Nipton"])]),
        ("Dead Sea", [("the Nelson decanus", ["Nelson", "Techatticup Mine"])]),
    ]),
}


# The whole map in four regions, one per colonel: a region is its companies' sectors plus the ground around
# them that nobody holds for the NCR yet. Every place is in exactly one.
REGION = {"Colonel Moore": "Dam and Lake", "Colonel Hsu": "The Strip and North",
          "Colonel Everett": "Colorado Front", "Colonel Gatlin": "Southern Road"}
BEYOND = {
    "Colonel Moore": ["Nellis Air Force Base", "Nellis Hangars", "Nellis Array", "Camp Guardian"],
    "Colonel Hsu": ["The Strip", "Lucky 38", "Gomorrah", "The Tops", "Ultra-Luxe", "Atomic Wrangler",
                    "Silver Rush", "King's School of Impersonation", "Westside South Entrance", "Jacobstown",
                    "Red Rock Canyon", "Red Rock Drug Lab", "Allied Technologies Offices", "Remnants Bunker",
                    "South Vegas Ruins East Entrance", "Follower's Outpost", "Vault 19"],
    "Colonel Everett": ["REPCONN Test Site", "Black Mountain", "Hidden Valley"],
    "Colonel Gatlin": ["Goodsprings", "Powder Ganger Camp North", "Powder Ganger Camp East",
                       "Powder Ganger Camp West"],
}


def region_of() -> dict:
    """{place: region commander}"""
    return {place: colonel for colonel, companies in ORG[NCR][1]
            for place in [*(p for _, names in companies for p in names), *BEYOND[colonel]]}


class War:
    def __init__(self, state: dict, regions: list) -> None:
        self.s = state
        self.near = {r["name"]: [regions[n]["name"] for n in r["near"]] for r in regions}

    @classmethod
    def new(cls, seed: int = 1) -> "War":
        regions, _base_count = load_regions()
        rng = Rng(seed ^ 0x9E3779B9)
        places = {r["name"]: {"owner": r["owner"], "men": r["garrison"], "base": r["garrison"], "fort": r["fort"]}
                  for r in regions}
        skill = {}
        for faction, (_, commands) in ORG.items():
            low, high = DOCTRINE[faction]["skill"]
            for colonel, companies in commands:
                for name in [colonel, *(c for c, _ in companies)]:
                    skill[name] = int(rng.roll(low, high))
        return cls({"tick": 0, "rng": rng.state, "places": places, "skill": skill, "mail": [], "busy": {},
                    "pool": {str(f): 0 for f in ORG}, "log": []}, regions)

    # ------------------------------------------------------------------ small helpers

    def roll(self, low: float = 0.0, high: float = 1.0) -> float:
        rng = Rng(self.s["rng"])
        value = rng.roll(low, high)
        self.s["rng"] = rng.state
        return value

    def log(self, text: str) -> None:
        self.s["log"] = [*self.s["log"], f"day {self.s['tick'] / 4:5.2f}  {text}"][-600:]

    def held(self, faction: int, names=None) -> list:
        return [n for n in (names or self.s["places"]) if self.s["places"][n]["owner"] == faction]

    def threat(self, faction: int, name: str) -> int:
        """The biggest enemy garrison next to a place."""
        return max((self.s["places"][n]["men"] for n in self.near[name]
                    if self.s["places"][n]["owner"] in ENEMIES[faction] - {0}), default=0)

    def delay(self, faction: int, officer: str, task: str) -> int:
        """Ticks for one hop. Holding more places slows everyone; a poor officer sometimes sits on it."""
        ticks = DOCTRINE[faction]["hop"] + len(self.held(faction)) // 12
        if self.roll(0, 140) > self.s["skill"].get(officer, 80):
            ticks += int(self.roll(2, 6))
            self.log(f"{officer} sits on {task}")
        return ticks

    def send(self, ticks: int, kind: str, **data) -> None:
        self.s["mail"].append({"due": self.s["tick"] + ticks, "kind": kind, **data})

    # ------------------------------------------------------------------ up the chain

    def report(self, faction: int, colonel: str, companies: list) -> dict:
        """What the colonel knows right now; it is out of date by the time the leader reads it."""
        sectors = []
        for captain, names in companies:
            mine = self.held(faction, names)
            enemies = sorted({n for n in [*names, *(x for m in mine for x in self.near[m])]
                              if self.s["places"][n]["owner"] in ENEMIES[faction]},
                             key=lambda n: (self.s["places"][n]["men"] * (1 + 0.18 * self.s["places"][n]["fort"]), n))
            exposed = max(mine, key=lambda n: (self.threat(faction, n) - self.s["places"][n]["men"], n), default=None)
            sectors.append({
                "captain": captain,
                "spare": sum(max(0, self.s["places"][n]["men"] - HOLD) for n in mine),
                "exposed": exposed,
                "short": self.threat(faction, exposed) - self.s["places"][exposed]["men"] if exposed else 0,
                "target": enemies[0] if enemies else None,
                "cost": self.s["places"][enemies[0]]["men"] * (1 + 0.18 * self.s["places"][enemies[0]]["fort"])
                        if enemies else 0,
            })
        return {"colonel": colonel, "sectors": sectors}

    # ------------------------------------------------------------------ the leader

    @staticmethod
    def decide(faction: int, report: dict, offensive_free: bool = True) -> dict:
        """The directive for one region: defend, else attack if clearly stronger, else fortify."""
        worst = max(report["sectors"], key=lambda s: s["short"])
        if worst["short"] > 0:
            return {"action": "defend", "captain": worst["captain"], "place": worst["exposed"], "short": worst["short"]}
        odds = DOCTRINE[faction]["odds"]
        chances = [s for s in report["sectors"] if s["target"] and s["spare"] >= s["cost"] * odds]
        if offensive_free and chances:
            best = max(chances, key=lambda s: (s["spare"] - s["cost"], s["captain"]))
            return {"action": "attack", "captain": best["captain"], "place": best["target"]}
        weak = max((s for s in report["sectors"] if s["exposed"]), key=lambda s: s["short"], default=worst)
        return {"action": "fortify", "captain": weak["captain"], "place": weak["exposed"]}

    def council(self, faction: int) -> None:
        """Ask every region for a report; the leader answers when it arrives."""
        _, commands = ORG[faction]
        for colonel, companies in commands:
            if self.s["busy"].get(colonel):
                continue                       # still working through the last directive
            self.s["busy"][colonel] = True
            self.send(self.delay(faction, colonel, "the report"), "report", faction=faction,
                      report=self.report(faction, colonel, companies))

    # ------------------------------------------------------------------ mail

    def deliver(self, m: dict) -> None:
        faction = m["faction"]
        leader = ORG[faction][0]
        if m["kind"] == "report":
            offensive_free = not any(x.get("order", {}).get("action") == "attack" and x["faction"] == faction
                                     for x in self.s["mail"])        # one offensive at a time
            order = self.decide(faction, m["report"], offensive_free)
            colonel = m["report"]["colonel"]
            self.log(f"{leader} -> {colonel}: {order['action'].upper()} {order['place'] or ''}")
            self.send(self.delay(faction, colonel, "the directive"), "directive", faction=faction,
                      colonel=colonel, order=order)
        elif m["kind"] == "directive":
            captain = m["order"]["captain"]
            self.log(f"{m['colonel']} -> {captain}: {m['order']['action']} {m['order']['place'] or ''}")
            self.send(self.delay(faction, captain, "the order"), "order", faction=faction, colonel=m["colonel"],
                      order=m["order"])
        else:
            self.s["busy"][m["colonel"]] = False
            self.execute(faction, m["order"])

    # ------------------------------------------------------------------ the captain

    def sector(self, faction: int, captain: str) -> list:
        return next(names for _, companies in ORG[faction][1] for c, names in companies if c == captain)

    def execute(self, faction: int, order: dict) -> None:
        captain, action, place = order["captain"], order["action"], order["place"]
        names = self.sector(faction, captain)
        mine = self.held(faction, names)
        if not mine or not place:
            self.log(f"{captain} has no ground left to act from")
            return
        botched = self.roll(0, 200) > 100 + self.s["skill"][captain]
        if botched:
            self.log(f"{captain} botches the {action}")
        if action == "attack":
            if self.s["places"][place]["owner"] == faction:
                self.log(f"{captain}: {place} is already ours, the order is stale")
                return
            force = 0
            for name in mine:
                spare = max(0, self.s["places"][name]["men"] - HOLD)
                spare = spare // 2 if botched else spare           # half the company never gets the word
                self.s["places"][name]["men"] -= spare
                force += spare
            self.assault(faction, place, force, mine[0], captain)
        elif action == "defend":
            if botched:
                place = min(mine, key=lambda n: (self.threat(faction, n), n))       # reinforces the quiet place
            target = self.s["places"][place]
            sent = min(self.s["pool"][str(faction)], max(order.get("short", 0), HOLD))
            self.s["pool"][str(faction)] -= sent
            for name in mine:
                if name != place:
                    spare = max(0, self.s["places"][name]["men"] - max(HOLD, self.threat(faction, name)))
                    self.s["places"][name]["men"] -= spare
                    sent += spare
            target["men"] += sent
            self.log(f"{captain} reinforces {place} with {sent} men")
        else:
            target = self.s["places"][place]
            if botched or target["fort"] >= FORT_MAX or self.s["pool"][str(faction)] < FORT_COST:
                self.log(f"{captain} gets no fortifying done at {place}")
                return
            self.s["pool"][str(faction)] -= FORT_COST
            target["fort"] += 1
            self.log(f"{captain} fortifies {place} (level {target['fort']})")

    # ------------------------------------------------------------------ battles

    def assault(self, faction: int, place: str, force: int, origin: str, leader: str) -> None:
        target = self.s["places"][place]
        if force <= 0:
            self.log(f"{leader} has no men to attack {place} with")
            return
        attack = force * self.roll(0.8, 1.2)
        defence = target["men"] * (1 + 0.18 * target["fort"]) * self.roll(0.9, 1.1)
        if attack > defence:
            target.update(owner=faction, men=max(1, int(force * self.roll(0.7, 0.9))), fort=max(0, target["fort"] - 1))
            self.log(f"{leader} TAKES {place}")
        else:
            target["men"] = max(1, int(target["men"] * self.roll(0.75, 0.9)))
            self.s["places"][origin]["men"] += int(force * self.roll(0.5, 0.7))
            self.log(f"{leader} is thrown back from {place}")

    def raids(self) -> None:
        """Factions without a chain of command (and the Legion's skirmishers) pick on weak neighbours."""
        for name, p in sorted(self.s["places"].items()):
            if p["owner"] not in ENEMIES[NCR] - {0} or self.roll() > (0.02 if p["owner"] == LEGION else 0.006):
                continue
            spare = p["men"] - HOLD
            targets = [n for n in self.near[name] if self.s["places"][n]["owner"] == NCR
                       and spare > self.s["places"][n]["men"] * (1 + 0.18 * self.s["places"][n]["fort"])]
            if targets:
                p["men"] -= spare
                self.assault(p["owner"], min(targets, key=lambda n: (self.s["places"][n]["men"], n)), spare, name,
                             f"a raid from {name}")

    # ------------------------------------------------------------------ the clock

    def tick(self) -> None:
        self.s["tick"] += 1
        now = self.s["tick"]
        if now % 4 == 0:                               # a day: recruits arrive, garrisons recover
            for faction in ORG:
                self.s["pool"][str(faction)] = min(80, self.s["pool"][str(faction)] + DOCTRINE[faction]["income"])
            for p in self.s["places"].values():
                if p["owner"] not in ORG and p["men"] < p["base"]:
                    p["men"] += 1
        due = [m for m in self.s["mail"] if m["due"] <= now]
        self.s["mail"] = [m for m in self.s["mail"] if m["due"] > now]
        for m in due:
            self.deliver(m)
        for faction in ORG:
            if now % DOCTRINE[faction]["council"] == 0:
                self.council(faction)
        self.raids()


def main() -> None:
    ap = argparse.ArgumentParser(description="watch the commander AI fight")
    ap.add_argument("--days", type=int, default=20)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    war = War.new(args.seed)
    seen = []
    for _ in range(args.days * 4):
        before = war.s["log"][-1:] or [""]
        war.tick()
        log = war.s["log"]
        start = next((i + 1 for i in range(len(log) - 1, -1, -1) if log[i] == before[0]), 0)
        seen += log[start:]
    print("\n".join(seen))
    print("\nplaces held:", {name: len(war.held(f)) for f, name in ((NCR, "NCR"), (LEGION, "Legion"))})


if __name__ == "__main__":
    main()
