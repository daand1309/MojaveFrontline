"""The commander AI: regions, the chain of command and the NCR's weaknesses."""

import json
import unittest

from sim.command import DOCTRINE, ENEMIES, HOLD, LEGION, NCR, ORG, War, region_of


def run(seed: int, days: int) -> War:
    war = War.new(seed)
    for _ in range(days * 4):
        war.tick()
    return war


def sector(captain: str, spare: int = 0, short: int = -5, cost: float = 20, target: str = "T") -> dict:
    return {"captain": captain, "spare": spare, "short": short, "cost": cost, "target": target, "exposed": "E"}


class TestRegions(unittest.TestCase):
    def test_every_place_is_in_one_region(self) -> None:
        places = set(War.new().s["places"])
        listed = [p for _, cos in ORG[NCR][1] for _, names in cos for p in names]
        self.assertEqual(len(listed), len(set(listed)))
        self.assertEqual(set(region_of()), places)

    def test_each_company_has_three_places(self) -> None:
        companies = [names for _, cos in ORG[NCR][1] for _, names in cos]
        self.assertEqual((len(companies), {len(c) for c in companies}), (11, {3}))


class TestDecisions(unittest.TestCase):
    def test_leader_defends_then_attacks_then_fortifies(self) -> None:
        decide = lambda *s: War.decide(NCR, {"sectors": list(s)})
        self.assertEqual(decide(sector("a", spare=99), sector("b", short=10))["action"], "defend")
        self.assertEqual(decide(sector("a", spare=99))["action"], "attack")
        self.assertEqual(decide(sector("a", spare=5))["action"], "fortify")
        self.assertEqual(War.decide(NCR, {"sectors": [sector("a", spare=99)]}, False)["action"], "fortify")

    def test_neutrals_are_left_alone(self) -> None:
        war = War.new()
        for colonel, companies in ORG[NCR][1]:
            for s in war.report(NCR, colonel, companies)["sectors"]:
                if s["target"]:
                    self.assertIn(war.s["places"][s["target"]]["owner"], ENEMIES[NCR])


class TestChain(unittest.TestCase):
    def test_nothing_happens_before_the_orders_arrive(self) -> None:
        war = run(1, 3)
        done = [line for line in war.s["log"] if "reinforces" in line or "fortifies" in line or "TAKES" in line]
        self.assertFalse([line for line in done if float(line.split()[1]) < 2.0])

    def test_the_ncr_is_slower_than_the_legion(self) -> None:
        ncr, legion = War.new(), War.new()
        self.assertGreater(sum(ncr.delay(NCR, "Colonel Moore", "x") for _ in range(200)),
                           1.5 * sum(legion.delay(LEGION, "Dead Sea", "x") for _ in range(200)))
        self.assertGreater(DOCTRINE[NCR]["council"], DOCTRINE[LEGION]["council"])


class TestLongRun(unittest.TestCase):
    def test_same_seed_same_war_and_state_saves(self) -> None:
        self.assertEqual(json.dumps(run(4, 20).s), json.dumps(run(4, 20).s))

    def test_the_ncr_neither_steamrolls_nor_collapses(self) -> None:
        start = len(War.new().held(NCR))
        for seed in range(1, 7):
            war = run(seed, 60)
            self.assertTrue(start * 0.6 <= len(war.held(NCR)) <= start * 1.25, (seed, len(war.held(NCR))))
            self.assertTrue(all(p["men"] >= 0 for p in war.s["places"].values()))


if __name__ == "__main__":
    unittest.main()
