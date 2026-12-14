"""Acceptance tests for the reference kernel (directive tests A, B, C, H)."""

from __future__ import annotations

import os
import tempfile
import unittest

from sim.data import dataset
from sim.engine import World
from sim.core import CAP_EVENTS, OCCUPATION_TICKS


def new_world(seed: int = 7) -> World:
    return World.new(seed, dataset())


class TestOffensive(unittest.TestCase):
    """TEST A - NCR offensive takes ground and is recorded."""

    def test_assault_captures_region(self) -> None:
        w = new_world()
        reg = w.r("se_nipton")
        reg["control"], reg["garrison"] = {"LEGION": 55, "NCR": 40}, 8
        op = w.launch("NCR", "LEGION", "se_nipton", 100.0)
        self.assertIsNotNone(op)
        w.tick(2)
        self.assertEqual(op["status"], "done")
        self.assertEqual(reg["owner"], "NCR")
        self.assertIn("conquest", [e["type"] for e in w.s["events"]])
        self.assertLess(w.f("LEGION")["strength"], 85.0)


class TestSuccession(unittest.TestCase):
    """TEST B - permanent death, meaningful successor, no resurrection."""

    def test_death_and_succession(self) -> None:
        w = new_world()
        dead = w.c("ncr-polarli")
        w._kill("ncr-polarli", w.rng(), "for test")
        self.assertFalse(dead["alive"])
        heirs = [c for c in w.s["cmds"].values()
                 if c["faction"] == "NCR" and c["alive"] and c["tier"] >= dead["tier"] - 1]
        self.assertTrue(heirs, "no viable successor")
        w.tick(30)
        self.assertFalse(w.c("ncr-polarli")["alive"])
        same = [c for c in w.s["cmds"].values() if c["name"] == "Maj. Polatli"]
        self.assertEqual(len(same), 1, "commander duplicated after reload/sim")


class TestOffscreen(unittest.TestCase):
    """TEST C - the world progresses without the player."""

    def test_ten_days_progress(self) -> None:
        w = new_world(seed=99)
        w.tick(40)  # 10 days
        battles = [e for e in w.s["events"] if e["type"] in ("battle", "conquest")]
        self.assertGreaterEqual(len(battles), 1)
        self.assertGreater(w.s["day"], 9.0)

    def test_deterministic(self) -> None:
        a, b = new_world(seed=5), new_world(seed=5)
        a.tick(60)
        b.tick(60)
        self.assertEqual([e["text"] for e in a.s["events"]],
                         [e["text"] for e in b.s["events"]])
        self.assertEqual(a.s["rng"], b.s["rng"])

    def test_event_cap(self) -> None:
        w = new_world(seed=3)
        w.tick(400)
        self.assertLessEqual(len(w.s["events"]), CAP_EVENTS)


class TestPersistence(unittest.TestCase):
    """TEST H - save/load integrity."""

    def test_roundtrip_continues_identically(self) -> None:
        w = new_world(seed=11)
        w.tick(20)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "camp.json")
            w.save(p)
            w2 = World.load(p)
            self.assertEqual(w.s, w2.s)
            w.tick(30)
            w2.tick(30)
            self.assertEqual([e["seq"] for e in w.s["events"]],
                             [e["seq"] for e in w2.s["events"]])
            self.assertEqual(w.report(), w2.report())

    def test_owner_computed_on_load(self) -> None:
        w = new_world()
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "c.json")
            w.save(p)
            w2 = World.load(p)
            self.assertEqual(w2.r("dam")["owner"], "NCR")
            self.assertEqual(w2.r("ne_nellis")["owner"], "BOOMERS")


class TestControlRules(unittest.TestCase):
    def test_patrol_does_not_conquer(self) -> None:
        w = new_world()
        reg = w.r("se_nipton")
        reg["control"] = {"LEGION": 45, "NCR": 25}  # presence without winning an operation
        w._recompute(reg)
        self.assertEqual(reg["owner"], "LEGION")

    def test_contested_flag(self) -> None:
        w = new_world()
        w.r("forlorn")["control"] = {"NCR": 50, "LEGION": 32}
        w._recompute(w.r("forlorn"))
        self.assertTrue(w.r("forlorn")["contested"])


class TestRegressions(unittest.TestCase):
    def test_only_the_owner_can_be_assaulted(self) -> None:
        w = new_world()
        self.assertIsNone(w.launch("NCR", "NCR", "dam"))
        self.assertIsNone(w.launch("LEGION", "KHANS", "dam"))

    def test_strength_cannot_be_committed_twice(self) -> None:
        w = new_world()
        w.launch("NCR", "LEGION", "se_nipton", 100.0)
        self.assertIsNone(w.launch("NCR", "BOOMERS", "ne_nellis"))

    def test_capture_costs_committed_strength(self) -> None:
        from unittest.mock import patch

        def capture(cost: float) -> float:
            with patch("sim.engine.OCCUPATION_STRENGTH_COST", cost):
                w = new_world()
                reg = w.r("se_nipton")
                reg["control"], reg["garrison"] = {"LEGION": 55, "NCR": 40}, 8
                w.launch("NCR", "LEGION", "se_nipton", 100.0)
                w.tick(2)
                self.assertEqual(reg["owner"], "NCR")
                return w.f("NCR")["strength"]

        with_cost = capture(0.20)
        without_cost = capture(0.0)
        self.assertAlmostEqual(without_cost - with_cost, 20.0, places=3)

    def test_occupation_lock_lasts_fourteen_days(self) -> None:
        w = new_world()
        reg = w.r("se_nipton")
        reg["control"], reg["garrison"] = {"LEGION": 55, "NCR": 40}, 8
        w.launch("NCR", "LEGION", "se_nipton", 100.0)
        w.tick(2)
        self.assertEqual(reg["locked_until"], w.s["tick"] + OCCUPATION_TICKS)
        self.assertIsNone(w.launch("LEGION", "NCR", "se_nipton"))

        w.player_region = "se_nipton"
        w.tick(OCCUPATION_TICKS - 1)
        self.assertIsNone(w.launch("LEGION", "NCR", "se_nipton"))
        w.tick(1)
        self.assertIsNotNone(w.launch("LEGION", "NCR", "se_nipton"))

    def test_watched_battle_waits_even_after_reload(self) -> None:
        w = new_world()
        w.launch("NCR", "LEGION", "se_nipton")
        w.player_region = "se_nipton"
        with tempfile.TemporaryDirectory() as d:
            w.save(os.path.join(d, "c.json"))
            w = World.load(os.path.join(d, "c.json"))
        w.tick(4)
        self.assertEqual(w.s["ops"][0]["status"], "marching")

    def test_resolving_keeps_every_marching_operation(self) -> None:
        w = new_world()
        w.player_region = "se_nipton"                      # a watched battle keeps marching
        op = w.launch("NCR", "LEGION", "se_nipton")
        w.s["ops"] += [dict(op) for _ in range(19)]
        w.tick(4)
        self.assertEqual(sum(o["status"] == "marching" for o in w.s["ops"]), 20)

    def test_heir_inherits_post_and_chain_of_command(self) -> None:
        w = new_world()
        w._kill("ncr-polarli", w.rng(), "for test")
        heir = next(c for c in w.s["cmds"].values()
                    if any(h["event"] == "succeeded Maj. Polatli" for h in c["history"]))
        self.assertEqual((heir["tier"], heir["superior"]), (3, "ncr-moore"))
        self.assertIn(heir["id"], w.c("ncr-moore")["subs"])
        gilles = w.c("ncr-gilles")
        self.assertIn(gilles["superior"], (heir["id"], "ncr-moore"))
        self.assertNotEqual(gilles["superior"], "ncr-polarli")

    def test_protected_characters_survive_offscreen_war(self) -> None:
        for seed in range(20):
            w = new_world(seed)
            w.tick(400)
            self.assertTrue(all(c["alive"] for c in w.s["cmds"].values() if c.get("protected")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
