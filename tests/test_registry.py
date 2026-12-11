import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from sim.data import FACTIONS
from sim.registry import REGISTRY, CAN_BUILD_NOW
import gen_runtime as g


class TestRegistry(unittest.TestCase):
    def test_covers_exactly_the_sim_factions(self):
        self.assertEqual({f["id"] for f in FACTIONS}, set(REGISTRY))

    def test_runtime_index_exists(self):
        for fid, (idx, *_rest) in REGISTRY.items():
            self.assertIn(idx, g.FACTIONS, fid)

    def test_runtime_names_match_where_not_catch_all(self):
        want = {"NCR": "NCR", "LEGION": "Legion", "HOUSE": "House", "KHANS": "Khans", "BOOMERS": "Boomers",
                "BOS": "Brotherhood", "FOLLOWERS": "Followers", "PG": "Powder Gangers", "FIENDS": "Fiends",
                "REMNANTS": "Remnants", "BRIGHT": "Bright", "UTOBITHA": "Utobitha"}
        for fid, name in want.items():
            self.assertEqual(g.FACTIONS[REGISTRY[fid][0]][0], name, fid)

    def test_builders_are_registered(self):
        self.assertTrue(CAN_BUILD_NOW <= set(REGISTRY))
        self.assertEqual(REGISTRY["BRIGHT"][3], "none")


if __name__ == "__main__":
    unittest.main()
