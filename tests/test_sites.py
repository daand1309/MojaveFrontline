import json, unittest
from pathlib import Path
from sim.geography import load_regions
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

    def test_command_and_runtime_share_the_same_physical_map(self):
        import sys
        sys.path[:0] = [str(ROOT / "tools")]
        import gen_runtime
        from sim.command import War

        regions, base_count = load_regions()
        self.assertEqual(base_count, 54)
        self.assertEqual([r["name"] for r in regions], [r["name"] for r in gen_runtime.REGIONS])
        self.assertEqual(set(War.new().s["places"]), {r["name"] for r in regions})
        war = War.new()
        for i, region in enumerate(regions):
            expected_neighbours = [regions[j]["name"] for j in region["near"]]
            self.assertEqual(war.near[region["name"]], expected_neighbours)
            for neighbour in region["near"]:
                self.assertIn(i, regions[neighbour]["near"],
                              f"non-reciprocal edge: {region['name']} -> {regions[neighbour]['name']}")
        original = json.loads((ROOT / "research/geography/regions.json").read_text())
        self.assertEqual([r["name"] for r in regions[:base_count]], [r["name"] for r in original])
        by_name = {r["name"]: r for r in regions}
        for name in ("Lucky 38", "Gomorrah", "The Tops", "Ultra-Luxe"):
            self.assertIn(6, by_name[name]["near"])
        for name in ("Atomic Wrangler", "Silver Rush", "King's School of Impersonation"):
            self.assertIn(35, by_name[name]["near"])
        self.assertTrue({54, 55, 56, 57}.issubset(set(regions[6]["near"])))
        self.assertTrue({58, 59, 60}.issubset(set(regions[35]["near"])))

    def test_update_never_restarts_a_running_war(self):
        src = (ROOT / "runtime/Data/NVSE/user_defined_functions/mf/war_tick.txt").read_text()
        self.assertIn("if fVer == 0", src)           # only a campaign with no version initialises
        self.assertNotIn("if fVer != 7\n", src)


if __name__ == "__main__":
    unittest.main()
