"""End-to-end checks for the sample tracks. No Blender required."""
import csv
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "cuetomove-3d-character-animation" / "scripts" / "check_contact.py"
EXAMPLES = ROOT / "examples"


class ExampleTests(unittest.TestCase):
    def run_example(self, path, start, end, code, *extra):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), str(EXAMPLES / path),
             "--start", str(start), "--end", str(end), *extra],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        return result.stdout

    def test_slip_is_found(self):
        message = self.run_example("night-shift/slip.csv", 50, 146, 1, "--tolerance", ".002")
        self.assertIn("First failure at frame 58 ", message)
        self.assertIn("Peak gap 0.044 scene units at frame 70", message)

    def test_corrected_take(self):
        message = self.run_example("night-shift/fixed.csv", 50, 146, 0, "--tolerance", ".002")
        self.assertIn("Measured 97 | occluded 0 | missing 0", message)
        self.assertIn("Peak gap 0 scene units", message)

    def test_hidden_key_press_is_inconclusive(self):
        message = self.run_example("key-press/occlusion.csv", 12, 18, 2)
        self.assertIn("Measured 6 | occluded 1 | missing 0", message)

    def test_correction_is_local_to_one_axis(self):
        def track(take):
            with (EXAMPLES / "night-shift" / (take + ".csv")).open(encoding="utf-8", newline="") as stream:
                return list(csv.DictReader(stream))

        slip, fixed = track("slip"), track("fixed")
        self.assertEqual(len(fixed), 180)
        changed = []
        for f, (a, b) in enumerate(zip(slip, fixed, strict=True)):
            self.assertEqual(int(a["frame"]), f)
            if a.pop("prop_x") != b.pop("prop_x"):
                changed.append(f)
            self.assertEqual(a, b)
        self.assertEqual(changed, list(range(57, 84)))


if __name__ == "__main__":
    unittest.main()
