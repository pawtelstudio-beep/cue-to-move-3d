"""Report and comparison behavior on synthetic and example contact tracks."""

from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "cuetomove-3d-character-animation" / "scripts" / "check_contact.py"
main = runpy.run_path(str(SCRIPT))["main"]
HEADER = "frame,hand_x,hand_y,prop_x,prop_y,visibility\n"
HEADER_3D = "frame,hand_x,hand_y,hand_z,prop_x,prop_y,prop_z,visibility\n"


class ReportingTests(unittest.TestCase):
    def result(self, arguments, code, tracks=None):
        out, err = io.StringIO(), io.StringIO()

        def run():
            try:
                return main([*arguments, "--json"])
            except SystemExit as exc:
                return exc.code

        with redirect_stdout(out), redirect_stderr(err):
            if tracks is None:
                actual = run()
            else:
                def read(path, **kwargs):
                    return io.StringIO(tracks[path.name])
                with patch.object(Path, "open", autospec=True, side_effect=read):
                    actual = run()

        self.assertEqual(err.getvalue(), "")
        self.assertEqual(actual, code, out.getvalue())
        record = json.loads(out.getvalue())
        self.assertEqual(record["status"], ("PASS", "FAIL", "REVIEW", "ERROR")[code])
        self.assertEqual(record["exit_code"], actual)
        self.assertTrue(record["next_check"])
        return record

    def compare_rows(self, current, previous, code, end="3"):
        return self.result(["new.csv", "--baseline", "old.csv", "--start", "0", "--end", end],
                           code, {"new.csv": HEADER + current, "old.csv": HEADER + previous})

    def test_equal_axis_and_diagonal_are_tied_in_both_directions(self):
        # 720^2 + 960^2 == 1200^2 in micrometres. The decimal threshold is inclusive.
        a = "1,.0012,0,0,0,0,0,tracked\n0,.00072,.00096,0,0,0,0,tracked\n"
        b = "1,.00072,.00096,0,0,0,0,tracked\n0,.0012,0,0,0,0,0,tracked\n"
        args = ["new.csv", "--baseline", "old.csv", "--start", "0", "--end", "1",
                "--tolerance", ".0012", "--normal", "0", "0", "1"]
        for new, old in [(a, b), (b, a)]:
            with self.subTest(first_track=new):
                result = self.result(args, 0, {"new.csv": HEADER_3D + new, "old.csv": HEADER_3D + old})
                for track in (result, result["baseline"]):
                    self.assertEqual(track["status"], "PASS")
                    self.assertEqual(track["peak"], {"frame": 0, "gap": .0012})
                    self.assertEqual(track["components"]["tangential_peak"], track["peak"])
                    self.assertIsNone(track["first_failure"])
                changes = result["comparison"]
                self.assertEqual(changes["hand_changed_ranges"], [[0, 1]])
                for field in ("improved_ranges", "worsened_ranges", "resolved_ranges", "regressed_ranges"):
                    self.assertEqual(changes[field], [])

    def test_parallel_to_oblique_normal_does_not_create_a_slide(self):
        args = ["a.csv", "--start", "0", "--end", "1",
                "--tolerance", ".0012", "--normal", "3", "4", "0"]
        rows = (HEADER_3D + "1,.00072,.00096,0,0,0,0,tracked\n"
                "0,-.00072,-.00096,0,0,0,0,tracked\n")
        parts = self.result(args, 0, {"a.csv": rows})["components"]
        self.assertEqual(parts["normal_peak"], {"frame": 0, "gap": .0012})
        self.assertEqual(parts["tangential_peak"], {"frame": 0, "gap": 0})

    def test_diagonal_below_equal_and_above_threshold(self):
        base = HEADER_3D + "".join(f"{i},.0012,0,0,0,0,0,tracked\n" for i in range(3))
        take = HEADER_3D + "".join(f"{i},1.00072,{y},0,1,1,0,tracked\n"
                                  for i, y in enumerate(("1.0009599", "1.00096", "1.0009601")))
        args = ["new.csv", "--baseline", "old.csv", "--start", "0", "--end", "2",
                "--tolerance", "1.2e-3"]
        result = self.result(args, 1, {"new.csv": take, "old.csv": base})
        self.assertEqual(result["failed_ranges"], [[2, 2]])
        self.assertEqual(result["first_failure"]["frame"], 2)
        self.assertEqual(result["comparison"]["regressed_ranges"], [[2, 2]])
        self.assertEqual(result["comparison"]["improved_ranges"], [[0, 0]])
        self.assertEqual(result["comparison"]["worsened_ranges"], [[2, 2]])
        reverse = self.result(args, 0, {"new.csv": base, "old.csv": take})
        self.assertEqual(reverse["comparison"]["resolved_ranges"], [[2, 2]])
        self.assertEqual(reverse["comparison"]["regressed_ranges"], [])

    def test_scores_do_not_round_before_comparing(self):
        # All three coordinates round to 1.0 at ordinary display precision.
        rows = (HEADER + "0,1.00000000000000000000000000001,0,0,0,visible\n"
                "1,1.00000000000000000000000000002,0,0,0,visible\n"
                "2,1.00000000000000000000000000003,0,0,0,visible\n")
        args = ["a.csv", "--start", "0", "--end", "2",
                "--tolerance", "1.00000000000000000000000000002"]
        result = self.result(args, 1, {"a.csv": rows})
        self.assertEqual(result["failed_ranges"], [[2, 2]])
        self.assertEqual(result["peak"]["frame"], 2)

    def test_unreportable_decimals_are_rejected_before_fraction_expansion(self):
        args = ["a.csv", "--start", "0", "--end", "0"]
        for value in ("1e-999999999", "1e+999999999", "1e-324", "2e308", "0." + "9" * 511):
            with self.subTest(value=value):
                self.result(args, 3, {"a.csv": HEADER + f"0,{value},0,0,0,visible\n"})
                self.result([*args, "--tolerance", value], 3, {"a.csv": HEADER})
        for value in ("1e-300", "1e300"):
            with self.subTest(value=value):
                rows = HEADER + f"0,{value},0,0,0,visible\n"
                result = self.result([*args, "--tolerance", value], 0, {"a.csv": rows})
                self.assertEqual(result["peak"]["gap"], float(value))

    def test_corrected_take_and_threshold_crossings(self):
        tracks = ROOT / "examples" / "night-shift"
        args = [str(tracks / "fixed.csv"), "--baseline", str(tracks / "slip.csv"),
                "--start", "50", "--end", "146", "--tolerance", ".002"]
        current = self.result(args, 0)
        self.assertEqual(current["coverage"], {"measured": 97, "requested": 97, "occluded": 0, "missing": 0})
        self.assertIsNone(current["first_failure"])
        old = current["baseline"]
        self.assertEqual(old["status"], "FAIL")
        self.assertEqual(old["first_failure"]["frame"], 58)
        self.assertEqual(old["peak"], {"frame": 70, "gap": .044})
        changes = current["comparison"]
        self.assertEqual(changes["comparable"], 97)
        self.assertEqual(changes["improved_ranges"], [[57, 83]])
        self.assertEqual(changes["resolved_ranges"], [[58, 82]])
        self.assertEqual(changes["prop_changed_ranges"], [[57, 83]])
        self.assertEqual(changes["hand_changed_ranges"], [])
        self.assertEqual(changes["regressed_ranges"], [])
        plain = subprocess.run([sys.executable, "-B", str(SCRIPT), *args],
                               capture_output=True, text=True, check=True)
        self.assertIn("Improved frames: 57-83", plain.stdout)
        self.assertIn("Resolved frames: 58-82", plain.stdout)

    def test_changes_in_both_directions_and_outside_check(self):
        old = ("0,0,0,3,0,visible\n1,0,0,2,0,visible\n2,0,0,3,0,visible\n"
               "3,0,0,0,0,visible\n4,0,0,0,0,visible\n")
        new = ("0,0,0,2,0,visible\n1,0,0,3,0,visible\n2,0,0,4,0,visible\n"
               "3,0,0,1,0,visible\n4,0,0,10,0,visible\n")
        result = self.compare_rows(new, old, 1)
        self.assertEqual(result["units"], "px")
        self.assertEqual(result["failed_ranges"], [[1, 2]])
        self.assertEqual(result["peak"], {"frame": 2, "gap": 4})
        change = result["comparison"]
        self.assertEqual(change["resolved_ranges"], [[0, 0]])
        self.assertEqual(change["regressed_ranges"], [[1, 1]])
        self.assertEqual(change["worsened_ranges"], [[1, 3]])
        self.assertEqual(change["prop_changed_ranges"], [[0, 3]])

    def test_no_credit_for_lost_or_recovered_frames(self):
        old = "0,0,0,10,0,visible\n1,0,0,0,0,visible\n3,,,,,occluded\n"
        new = "0,,,,,occluded\n2,0,0,0,0,visible\n3,0,0,0,0,visible\n"
        result = self.compare_rows(new, old, 2)
        self.assertEqual(result["missing_ranges"], [[1, 1]])
        self.assertEqual(result["occluded_ranges"], [[0, 0]])
        change = result["comparison"]
        self.assertEqual(change["comparable"], 0)
        self.assertEqual(change["resolved_ranges"], [])
        self.assertEqual(change["improved_ranges"], [])
        self.assertEqual(change["lost_ranges"], [[0, 1]])
        self.assertEqual(change["recovered_ranges"], [[2, 3]])

    def test_both_landmarks_moved_with_constant_gap(self):
        old = "0,0,0,1,0,visible\n1,1,0,2,0,visible\n"
        new = "0,1,0,2,0,visible\n1,1.0,0,2.0,0,visible\n"
        change = self.compare_rows(new, old, 0, end="1")["comparison"]
        self.assertEqual(change["improved_ranges"], [])
        self.assertEqual(change["worsened_ranges"], [])
        self.assertEqual(change["hand_changed_ranges"], [[0, 0]])
        self.assertEqual(change["prop_changed_ranges"], [[0, 0]])

    def test_sparse_unknown_and_unsorted_interval(self):
        result = self.result(["a.csv", "--start", "1", "--end", "1000000000"], 2,
                             {"a.csv": HEADER + "9,,,,,occluded\n3,,,,,occluded\n2,,,,,occluded\n"})
        self.assertEqual(result["missing_ranges"], [[1, 1], [4, 8], [10, 1000000000]])
        self.assertEqual(result["occluded_ranges"], [[2, 3], [9, 9]])
        self.assertIsNone(result["peak"])
        self.assertIsNone(result["first_failure"])

    def test_projection_and_world_tracks_cannot_be_compared(self):
        samples = ROOT / "examples"
        result = self.result([str(samples / "key-press" / "occlusion.csv"),
                              "--baseline", str(samples / "night-shift" / "fixed.csv"),
                              "--start", "12", "--end", "18", "--tolerance", "2"], 3)
        self.assertIn("both tracks", result["error"])

    def test_data_and_cli_errors_return_one_object(self):
        args = ["a.csv", "--start", "3", "--end", "4"]
        for invalid in [[], [*args, "--unknown"], [*args, "--tolerance", "nan"],
                        [*args, "--end", "1"], args]:
            with self.subTest(arguments=invalid):
                self.assertTrue(self.result(invalid, 3, {"a.csv": "invalid"})["error"])
        result = self.result([*args, "--baseline", "bad.csv"], 3,
                             {"a.csv": HEADER, "bad.csv": HEADER + "3,nan,0,0,0,visible"})
        self.assertIn("baseline", result["error"])
        with patch.object(Path, "open", side_effect=FileNotFoundError(2, "missing", "hidden/folder")):
            error = self.result(args, 3)["error"]
            self.assertIn("Cannot read CSV", error)
            self.assertNotIn("hidden", error)

    def test_occlusion_is_explicit_in_projected_measurements(self):
        path = ROOT / "examples" / "key-press" / "occlusion.csv"
        result = self.result([str(path), "--start", "12", "--end", "18"], 2)
        self.assertIn("projected", result["scope"])
        self.assertEqual(result["occluded_ranges"], [[14, 14]])
        self.assertEqual(result["missing_ranges"], [])
        self.assertNotIn("comparison", result)

    def test_normal_components_on_a_translating_plane(self):
        args = ["new.csv", "--baseline", "old.csv", "--start", "0", "--end", "2",
                "--tolerance", ".002", "--normal", "0", "0", "-2"]
        rows = ("2,.12,0,.03,.12,0,.03,tracked\n"
                "0,.01,0,0,0,0,0,tracked\n"
                "1,.06,0,.018,.06,0,.03,tracked\n"
                "3,55,0,5,0,0,0,tracked\n")
        previous = "0,0,0,0,0,0,0,tracked\n1,.06,0,.03,.06,0,.03,tracked\n2,.12,0,.03,.12,0,.03,tracked\n"
        result = self.result(args, 1, {"new.csv": HEADER_3D + rows, "old.csv": HEADER_3D + previous})
        parts = result["components"]
        self.assertEqual(parts["unit_normal"], [0, 0, -1])
        self.assertEqual(parts["normal_peak"], {"frame": 1, "gap": .012})
        self.assertEqual(parts["tangential_peak"], {"frame": 0, "gap": .01})
        self.assertIn("direction", parts["limit"])
        self.assertEqual(result["baseline"]["components"]["normal_peak"], {"frame": 0, "gap": 0})

    def test_normal_cannot_override_total_gap(self):
        args = ["new.csv", "--start", "0", "--end", "0", "--tolerance", "4", "--normal", "3", "4", "0"]
        # A 5-unit vector has 3 normal and 4 tangential units. Only its total exceeds 4.
        report = self.result(args, 1, {"new.csv": HEADER_3D + "0,5,0,0,0,0,0,tracked\n"})
        self.assertEqual(report["peak"]["gap"], 5)
        self.assertAlmostEqual(report["components"]["normal_peak"]["gap"], 3)
        self.assertAlmostEqual(report["components"]["tangential_peak"]["gap"], 4)

    def test_unknown_components_are_null(self):
        args = ["a.csv", "--start", "4", "--end", "5", "--tolerance", "0", "--normal", "1", "0", "0"]
        result = self.result(args, 2, {"a.csv": HEADER_3D + "4,,,,,,,occluded\n"})
        self.assertIsNone(result["components"]["normal_peak"])
        self.assertIsNone(result["components"]["tangential_peak"])
        self.assertIn("frame 4", result["next_check"])

    def test_invalid_or_projected_normal_is_rejected(self):
        args = ["a.csv", "--start", "0", "--end", "1", "--tolerance", ".1", "--normal"]
        for normal in (["0", "0", "0"], ["1", "inf", "0"], ["nan", "1", "0"], ["1", "0"]):
            with self.subTest(normal=normal):
                result = self.result(args + normal, 3, {"a.csv": HEADER_3D})
                self.assertIn("--normal", result["error"])
        result = self.result(args + ["1", "0", "0"], 3, {"a.csv": HEADER})
        self.assertIn("3D", result["error"])

    def test_plain_component_report(self):
        rows = "0,0,0,0,0,0,0,tracked\n1,.012,0,0,.002,0,0,tracked\n"
        out = io.StringIO()
        with patch.object(Path, "open", return_value=io.StringIO(HEADER_3D + rows)), redirect_stdout(out):
            code = main(["a.csv", "--start", "0", "--end", "1", "--tolerance", ".002",
                         "--normal", "0", "0", "1"])
        self.assertEqual(code, 1)
        self.assertIn("Peak tangential offset 0.01 scene units at frame 1", out.getvalue())
        self.assertIn("Peak normal offset 0 scene units at frame 0", out.getvalue())
        self.assertIn("Unsigned", out.getvalue())


if __name__ == "__main__":
    unittest.main()
