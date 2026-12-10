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
            if "user_defined_functions" in name:
                self.assertEqual((words.count("begin"), words.count("end")), (1, 1), name)

    def test_every_region_has_a_map_marker(self) -> None:
        self.assertEqual({r[1] for r in g.regions()}, set(g.MARKERS))


if __name__ == "__main__":
    unittest.main()
