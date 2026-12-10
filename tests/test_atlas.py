"""Map projection against icon positions read from the in-game map (needs the game's data)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import atlas  # noqa: E402


@unittest.skipUnless((atlas.DEFAULT_GAME / "Data/FalloutNV.esm").exists(), "no game data")
class TestProjection(unittest.TestCase):
    def test_known_icons(self) -> None:
        m = atlas.markers()
        for name, (x, y) in {"Hoover Dam": (813, 503), "Goodsprings": (340, 578),
                             "Nipton": (466, 893), "Jacobstown": (221, 272)}.items():
            u, v = m[name]
            self.assertLess(max(abs(u * 1024 - x), abs(v * 1024 - y)), 5, name)

    def test_checkpoint_props_exist(self) -> None:
        import gen_runtime as g
        from esm import records
        wanted = {p[0] for p in g.BARRIER} | {p[0] for _, extra in g.STYLES for p in extra}
        found = {f"{formid:06X}" for _, formid, _ in records(atlas.DEFAULT_GAME / "Data/FalloutNV.esm",
                                                              {"STAT", "LIGH", "MSTT"})}
        self.assertEqual(wanted - found, set())

    def test_plugin_reads_back(self) -> None:
        import tempfile
        import gen_plugin
        from esm import records, text
        with tempfile.NamedTemporaryFile(suffix=".esp") as fh:
            fh.write(gen_plugin.build())
            fh.flush()
            got = [(f, text(s, "FULL"), len(s["ACBS"][0])) for _, f, s in records(fh.name, {"NPC_"})]
        self.assertEqual(got[0], (0x01000800, "Captain Jinx", 24))
        self.assertEqual(len(got), len(gen_plugin.NEW_OFFICERS) + len(gen_plugin.SOLDIERS))
        with tempfile.NamedTemporaryFile(suffix=".esp") as fh:
            fh.write(gen_plugin.build())
            fh.flush()
            # never shoot a neutral player on sight
            self.assertEqual({s["AIDT"][0][0] for _, _, s in records(fh.name, {"NPC_"})}, {1})
            for _, _, s in records(fh.name, {"NPC_"}):
                walks = s["FULL"][0].rstrip(b"\0").decode() in gen_plugin.WALKERS
                package = gen_plugin.PATROL_PACKAGE if walks else gen_plugin.IDLE_PACKAGE
                self.assertEqual(s["PKID"], [package.to_bytes(4, "little")])
            jinx = next(s for _, _, s in records(fh.name, {"NPC_"}))
            self.assertIn(gen_plugin.BERET.to_bytes(4, "little"), [c[:4] for c in jinx["CNTO"]])


if __name__ == "__main__":
    unittest.main()
