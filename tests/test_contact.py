"""Exercise the contact checker CLI without using files outside the repository."""

import io
import runpy
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

SCRIPT = (Path(__file__).resolve().parents[1] / "skills" / "cuetomove-3d-character-animation"
          / "scripts" / "check_contact.py")
main = runpy.run_path(str(SCRIPT))["main"]
HEADER_3D = "frame,hand_x,hand_y,hand_z,prop_x,prop_y,prop_z,visibility\n"
HEADER_2D = "frame,hand_x,hand_y,prop_x,prop_y,visibility\n"


class ContactTests(unittest.TestCase):
    def check_cli(self, rows, expected, *args, header=HEADER_2D):
        data = (header + rows).encode("utf-8")
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.object(Path, "open", side_effect=lambda **kw: io.TextIOWrapper(io.BytesIO(data), **kw)):
            with redirect_stdout(stdout), redirect_stderr(stderr):
                try:
                    code = main(["test.csv", *args])
                except SystemExit as exc:
                    code = exc.code
        self.assertEqual(code, expected, stdout.getvalue() + stderr.getvalue())
        if expected == 3:
            self.assertIn("ERROR", stderr.getvalue())
            self.assertEqual(stdout.getvalue(), "")
            return stderr.getvalue()
        self.assertEqual(stderr.getvalue(), "")
        self.assertEqual(stdout.getvalue().split()[0], ("PASS", "FAIL", "REVIEW")[expected])
        return stdout.getvalue()

    def test_3d_requires_scene_tolerance(self):
        error = self.check_cli("0,0,0,0,0,0,0,tracked", 3, "--start", "0", "--end", "0",
                               header=HEADER_3D)
        self.assertIn("--tolerance in scene units", error)

    def test_3d_visible_and_tracked_share_the_same_scene_units(self):
        rows = ("29,0,0,0,9,9,9,tracked\n"
                "30,1,1,1,2,3,3,tracked\n"
                "31,0,0,0,1,1,0,visible\n")
        output = self.check_cli(rows, 0, "--start", "30", "--end", "31",
                                "--tolerance", "3", header=HEADER_3D)
        self.assertIn("tolerance 3 scene units", output)
        self.assertIn("Measured 2 | occluded 0 | missing 0", output)
        self.assertIn("Peak gap 3 scene units at frame 30", output)

    def test_3d_depth_failure_overrides_unknown_and_missing_frames(self):
        rows = ("30,,,,,,,occluded\n"
                "31,1,2,0,1,2,0.001,tracked\n"
                "33,1,2,0,1,2,2.437000000000001,visible\n")
        output = self.check_cli(rows, 1, "--start", "30", "--end", "33",
                                "--tolerance", "0", header=HEADER_3D)
        self.assertIn("Measured 2 | occluded 1 | missing 1", output)
        self.assertIn("First failure at frame 31 (0.001 scene units)", output)
        self.assertIn("Peak gap 2.437 scene units at frame 33", output)

    def test_3d_zero_tolerance_and_unknown_contact(self):
        rows = "0,1,-1,0.5,1,-1,0.5,tracked\n1,0,0,0,0,0,10,occluded\n"
        self.check_cli(rows, 0, "--start", "0", "--end", "0", "--tolerance", "0",
                       header=HEADER_3D)
        output = self.check_cli(rows, 2, "--start", "0", "--end", "1",
                                "--tolerance", "0", header=HEADER_3D)
        self.assertIn("Measured 1 | occluded 1 | missing 0", output)
        self.assertIn("Peak gap 0 scene units at frame 0", output)

    def test_3d_decimal_tolerance_is_inclusive(self):
        args = ("--start", "0", "--end", "0", "--tolerance", "0.01")
        self.check_cli("0,0,0,1.01,0,0,1,tracked", 0, *args, header=HEADER_3D)
        self.check_cli("0,0,0,1.010001,0,0,1,tracked", 1, *args, header=HEADER_3D)

    def test_3d_requires_exact_header_and_complete_measurable_landmarks(self):
        args = ("--start", "0", "--end", "0", "--tolerance", "0.001")
        self.check_cli("", 3, *args, header=HEADER_3D.replace("hand_z", "prop_z"))
        for row in ("0,0,0,,0,0,0,tracked", "0,0,0,0,0,0,inf,visible", "0,0,0,0,0,visible",
                    "0,0,0,0,0,0,0,tracked\n0,,,,,,,occluded"):
            with self.subTest(row=row):
                self.check_cli(row, 3, *args, header=HEADER_3D)

    def test_2d_rejects_tracked_visibility(self):
        self.check_cli("0,0,0,0,0,tracked", 3, "--start", "0", "--end", "0")

    def test_inclusive_bounds_default_tolerance_and_extra_frames(self):
        rows = ("29,0,0,12,16,visible\n"
                "30,0,0,2,0,visible\n"
                "31,4,0,4,0,visible\n"
                "32,,,,,occluded\n")
        output = self.check_cli(rows, 0, "--start", "30", "--end", "31", header="\ufeff" + HEADER_2D)
        self.assertIn("tolerance 2 px", output)
        self.assertIn("Measured 2 | occluded 0 | missing 0", output)
        self.assertIn("Peak gap 2 px at frame 30", output)

    def test_earliest_failure_and_peak_with_unsorted_rows_and_partial_visibility(self):
        rows = ("5,0,0,3,4,visible\n"
                "1,0,0,0,0,occluded\n"
                "3,3,4,0,0,visible\n"
                "0,0,0,2,2,visible\n")
        output = self.check_cli(rows, 1, "--start", "0", "--end", "5", "--tolerance", "2.5")
        self.assertIn("Measured 3 | occluded 1 | missing 2", output)
        self.assertIn("First failure at frame 0", output)
        self.assertIn("Peak gap 5 px at frame 3", output)

    def test_occluded_landmarks_are_never_measured(self):
        rows = "0,0,0,100,100,occluded\n1,0,,,,occluded\n2,,,,,occluded\n"
        output = self.check_cli(rows, 2, "--start", "0", "--end", "2")
        self.assertIn("Measured 0 | occluded 3 | missing 0", output)
        self.assertIn("No measured gap", output)

    def test_missing_frames_are_not_interpolated(self):
        rows = "30,0,0,0,0,visible\n72,0,0,0,0,visible\n"
        output = self.check_cli(rows, 2, "--start", "30", "--end", "72")
        self.assertIn("Measured 2 | occluded 0 | missing 41", output)

    def test_no_samples_in_interval(self):
        output = self.check_cli("", 2, "--start", "0", "--end", "0")
        self.assertIn("Measured 0 | occluded 0 | missing 1", output)

    def test_zero_tolerance(self):
        args = ("--start", "0", "--end", "0", "--tolerance", "0")
        self.check_cli("0,-2,3,-2,3,visible", 0, *args)
        self.check_cli("0,-2,3,-2,3.01,visible", 1, *args)

    def test_invalid_args(self):
        for args in ([], ["--start", "0"], ["--start", "-1", "--end", "0"],
                     ["--start", "1", "--end", "0"], ["--start", "0", "--end", "0.5"]):
            with self.subTest(args=args):
                self.check_cli("", 3, *args)
        for value in ("-1", "nan", "inf", "1e999", "abc"):
            with self.subTest(tolerance=value):
                self.check_cli("", 3, "--start", "0", "--end", "0", "--tolerance", value)

    def test_invalid_csv(self):
        args = ("--start", "0", "--end", "1")
        self.check_cli("", 3, *args, header="frame,x,y\n")
        for row in ("1,0,0,0,visible", "1,0,0,0,0,visible,extra", "-1,0,0,0,0,visible",
                    "1.5,0,0,0,0,visible", "1,0,,0,0,visible", "1,0,0,0,0,unknown",
                    "1,nan,0,0,0,visible", "1,inf,,,,occluded", "1,1e308,0,-1e308,0,visible",
                    '1,"unclosed', "1,0,0,0,0,visible\n1,,,,,occluded"):
            with self.subTest(row=row):
                self.check_cli(row, 3, *args)


if __name__ == "__main__":
    unittest.main()
