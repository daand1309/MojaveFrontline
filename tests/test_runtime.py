"""The committed game scripts match the generator and their blocks are balanced."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import gen_runtime as g  # noqa: E402


class TestGeneratedScripts(unittest.TestCase):
    def test_in_sync_and_balanced(self) -> None:
        for name, build in g.SCRIPTS.items():
            text = (g.OUT / name).read_text()
            self.assertEqual(text, build(), f"{name}: run tools/gen_runtime.py")
            words = [line.split()[0] for line in text.splitlines() if line.strip()]
            self.assertEqual(words.count("if"), words.count("endif"), name)
            # a parenthesised block is capped at 512 characters in game: no inline functions
            self.assertNotIn("(begin", text, name)
            self.assertLess(max(map(len, text.splitlines())), 500, name)
            if "user_defined_functions" in name:
                self.assertEqual((words.count("begin"), words.count("end")), (1, 1), name)
                # compiled scripts are capped at 16 KB; 24 KB of source stays well below that
                self.assertLess(len(text), 24000, name)

    def test_ncr_fights_only_by_order(self) -> None:
        for n, slots in enumerate(g.chunks()):
            self.assertNotIn("set iAtk to 1\n", g.tick_chunk(slots))
            for i in slots:
                if g.REGIONS[i]["hq"] == g.NCR:
                    self.assertNotIn(f'"_MF_OpTarget" {i} ', g.ncr_chunk(slots))
        self.assertTrue(all(0 <= g.company_of(i) < len(g.COMPANIES) for i in range(len(g.REGIONS))))

    def test_a_gap_in_the_chain_stalls_the_order(self) -> None:
        briefs = g.ncr_step(1)
        for c, (unit, officer, *_) in enumerate(g.COMPANIES):
            block = briefs.split(f"if fCo == {c}\n")[1].split("\nif fCo ==")[0]
            self.assertIn(f'"_MF_OpLate" {g.STALL}', block, unit)      # every unit can stall
            self.assertIsNotNone(officer, unit)                         # no post is left empty
            self.assertIn("GetDeadCount", block, unit)

    def test_no_variable_is_named_like_a_command(self) -> None:
        reserved = (g.ROOT / "research/nvse/reserved_names.txt").read_text().lower().split()
        self.assertIn("fsin", reserved)
        for name, build in g.SCRIPTS.items():
            for line in build().splitlines():
                p = line.split()
                if len(p) == 2 and p[0] in ("float", "int", "ref", "string_var"):
                    self.assertNotIn(p[1].lower(), reserved, name)

    def test_nobody_spawns_at_a_marker_height(self) -> None:
        posts = {post for _, post in g.NEW_OFFICERS}
        ground = {r["name"]: r["ground"] for r in g.REGIONS}
        self.assertTrue(all(ground[p][2] != 0 for p in posts))

    def test_road_blocks_leave_a_way_through(self) -> None:
        import forts
        rows = g.FORTS[forts.SITE]
        for name, x, y, _, axis, _ in forts.GATES:
            along, across = (0, 1) if axis == "x" else (1, 0)
            near = [r for r in rows if abs(r[1 + along] - (x, y)[along]) < 250
                    and abs(r[1 + across] - (x, y)[across]) < 900]
            self.assertTrue(near, name)
            self.assertFalse([r for r in near if abs(r[1 + across] - (x, y)[across]) < 80], name)

    def test_ranks_match_the_commands(self) -> None:
        line = [c for c in g.COMPANIES if c[0].endswith("Company")]
        self.assertEqual(len(line), 11)
        for unit, captain, colonel, _ in line:
            self.assertTrue(captain and captain.startswith("Captain "), unit)
            self.assertTrue(colonel.startswith("Colonel ") and colonel in g.OFFICERS, unit)

    def test_everyone_stationed_can_be_sent_back(self) -> None:
        self.assertEqual(g.recall().count("MoveTo"), len(g.POSTS) + 15)

    def test_sergeants_lead_the_patrols(self) -> None:
        for team in g.PATROLS.values():
            self.assertTrue(team[0].startswith("Sergeant ") and len(team) == 3, team)
        self.assertEqual(g.patrol().count("rNpc.SetLinkedReference"), 6)

    def test_every_fortification_is_built(self) -> None:
        built = sum(g.forts(n).count("PlaceAtMe") for n in range(len(g.FORT_PARTS)))
        self.assertEqual(built, sum(map(len, g.FORTS.values())))

    def test_stationed_people_exist(self) -> None:
        self.assertTrue(set(g.POSTS) <= {name for name, _ in g.NEW_OFFICERS})
        self.assertIn("Captain Jinx", g.POSTS)

    def test_platoon_has_three_squads_of_five(self) -> None:
        men = [r[0] for r in g.FORTS["188 Trading Post"] if r[0].startswith(g.PLUGIN)]
        self.assertEqual(len(set(men)), 15)     # everyone has their own record, so their own name

    def test_checkpoints_marked(self) -> None:
        self.assertEqual(len([r for r in g.REGIONS if r["cp"]]), 8)

    def test_places_are_connected_and_first_slots_unchanged(self) -> None:
        self.assertEqual(g.REGIONS[0]["name"], "Primm")
        self.assertEqual(g.REGIONS[9]["name"], "Hoover Dam")
        self.assertEqual(len({r["marker"] for r in g.REGIONS}), len(g.REGIONS))
        seen, todo = {0}, [0]
        while todo:
            for n in set(g.REGIONS[todo.pop()]["near"]) - seen:
                seen.add(n)
                todo.append(n)
        self.assertEqual(len(seen), len(g.REGIONS))

    def test_hqs_and_quest_homes_are_protected(self) -> None:
        for n, slots in enumerate(g.chunks()):
            text = g.tick_chunk(slots)
            for i in slots:
                place = g.REGIONS[i]
                attacked = f'"_MF_O{i}" iAtk' in text
                hq = place["hq"]
                self.assertEqual(attacked, hq in g.ATTACKERS or not (hq or place["owner"] in g.SAFE), place["name"])
        # every faction that can lose ground has a home that holds while any of its leaders lives
        self.assertTrue(set(g.ATTACKERS) <= {r["hq"] for r in g.REGIONS})
        self.assertTrue(set(g.ATTACKERS) <= set(g.LEADERS))


if __name__ == "__main__":
    unittest.main()
