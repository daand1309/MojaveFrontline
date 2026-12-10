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


if __name__ == "__main__":
    unittest.main()
