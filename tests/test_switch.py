"""Exercise the stand-alone skill, both saved reports and a deliberate lateral slide."""
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "cuetomove-3d-character-animation"
CHECK = SKILL / "scripts" / "check_contact.py"
SWITCH = ROOT / "examples" / "star-switch"


def run_check(script, cwd, *args, expected=0):
    p = subprocess.run([sys.executable, "-B", str(script), *args, "--json"],
                       cwd=cwd, capture_output=True, text=True)
    if p.returncode != expected:
        raise AssertionError(p.stderr + p.stdout)
    return json.loads(p.stdout)


class PlaybackExamples(unittest.TestCase):
    def test_correct_press(self):
        d = run_check(CHECK, SWITCH, "press.csv", "--start", "56", "--end", "84",
                      "--tolerance", ".002", "--normal", "0", "0", "1")
        self.assertEqual(d["status"], "PASS")
        self.assertEqual(d["coverage"]["measured"], 29)
        self.assertEqual(d["peak"]["gap"], 0)

    def test_slide_loses_no_height(self):
        d = run_check(CHECK, SWITCH, "slide.csv", "--start", "56", "--end", "84",
                      "--tolerance", ".002", "--normal", "0", "0", "1", expected=1)
        self.assertEqual(d["status"], "FAIL")
        self.assertEqual(d["components"]["normal_peak"]["gap"], 0)
        self.assertEqual(d["components"]["tangential_peak"], {"frame": 70, "gap": .01})
        self.assertEqual(d["failed_ranges"], [[61, 79]])

    def test_controlled_slide_only_changes_one_coordinate(self):
        with (SWITCH / "press.csv").open(newline="") as src, (SWITCH / "slide.csv").open(newline="") as dst:
            original, altered = list(csv.DictReader(src)), list(csv.DictReader(dst))
        self.assertEqual(len(original), 180)
        for i, (a, b) in enumerate(zip(original, altered, strict=True)):
            self.assertEqual(i, int(a["frame"]))
            self.assertEqual(a.pop("hand_x") != b.pop("hand_x"), 56 < i < 84)
            self.assertEqual(a, b)

    def test_saved_reports(self):
        for folder, take, fault, first, last, extra in [
            ("night-shift", "fixed", "slip", 50, 146, []),
            ("star-switch", "press", "slide", 56, 84, ["--normal","0","0","1"]),
        ]:
            with self.subTest(folder=folder):
                base = ROOT / "examples" / folder
                d = run_check(CHECK, base, take+".csv", "--baseline", fault+".csv",
                              "--start", str(first), "--end", str(last), "--tolerance", ".002", *extra)
                self.assertEqual(d, json.loads((base / "comparison.json").read_text(encoding="utf-8")))
                self.assertEqual((d["baseline"]["status"], d["status"]), ("FAIL", "PASS"))
                self.assertFalse(d["comparison"]["regressed_ranges"])

    def test_portable_folder_without_examples(self):
        with tempfile.TemporaryDirectory() as work:
            copied = Path(work) / ".agents" / "skills" / SKILL.name
            shutil.copytree(SKILL, copied)
            track = Path(work) / "short test.csv"
            track.write_text("frame,hand_x,hand_y,prop_x,prop_y,visibility\n1,10,12,10,12,visible\n",
                             encoding="utf-8")
            report = run_check(copied / "scripts" / "check_contact.py", work, track.name,
                               "--start", "1", "--end", "1")
            self.assertEqual(report["status"], "PASS")
            self.assertEqual(report["coverage"]["measured"], 1)


if __name__ == "__main__":
    unittest.main()
