import json, re, unittest
from pathlib import Path
from sim.sites import SITES, SITE_TYPES

ROOT = Path(__file__).resolve().parent.parent


class TestSites(unittest.TestCase):
    def test_every_place_has_a_valid_site(self):
        import sys
        sys.path[:0] = [str(ROOT / "tools")]
        import gen_runtime
        self.assertEqual(sorted(r["name"] for r in gen_runtime.REGIONS), sorted(SITES))
        for name, (kind, level) in SITES.items():
            self.assertIn(kind, SITE_TYPES, name)
            self.assertLessEqual(level, SITE_TYPES[kind], name)

    def test_update_never_restarts_a_running_war(self):
        src = (ROOT / "runtime/Data/NVSE/user_defined_functions/mf/war_tick.txt").read_text()
        self.assertIn("if fVer == 0", src)           # only a campaign with no version initialises
        self.assertNotIn("if fVer != 7\n", src)


if __name__ == "__main__":
    unittest.main()
