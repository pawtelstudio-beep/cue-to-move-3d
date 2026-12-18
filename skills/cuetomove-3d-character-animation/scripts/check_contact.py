#!/usr/bin/env python3
"""Check matched hand and prop landmarks in a 3D scene or a 2D image."""

import argparse
import csv
import json
import math
import sys
from dataclasses import dataclass, field
from decimal import Decimal, DecimalException, InvalidOperation
from fractions import Fraction
from pathlib import Path

HEADER_3D = ["frame", "hand_x", "hand_y", "hand_z", "prop_x", "prop_y", "prop_z", "visibility"]
HEADER_2D = ["frame", "hand_x", "hand_y", "prop_x", "prop_y", "visibility"]
EXIT = {"PASS": 0, "FAIL": 1, "REVIEW": 2, "ERROR": 3}


def json_output(result):
    print(json.dumps(result, indent=2, allow_nan=False))


def json_error(message):
    json_output({"status": "ERROR", "exit_code": 3, "error": message,
                 "next_check": "Correct the flagged argument or CSV value, then rerun the same interval."})


def describe_error(exc):
    # File system exceptions can include a private directory in a shareable report.
    if isinstance(exc, OSError):
        return "Cannot read CSV: " + (exc.strerror or type(exc).__name__)
    return str(exc)


class ContactParser(argparse.ArgumentParser):
    json_errors = False

    def error(self, message):
        # Reserve exit code 2 for a valid interval with incomplete observations.
        if self.json_errors:
            json_error(message)
            self.exit(3)
        self.print_usage(sys.stderr)
        self.exit(3, f"ERROR: {message}\n")


def frame_number(value):
    if not value.isascii() or not value.isdecimal():
        raise ValueError("expected a nonnegative integer frame number")
    return int(value)


def exact_number(value):
    """Keep written decimals exact, bounding the cost of constructing a fraction."""
    if len(value) > 512:
        raise ValueError("number exceeds 512 characters")
    try:
        number = Decimal(value)
    except InvalidOperation:
        raise ValueError("expected a decimal number") from None
    if not number.is_finite():
        raise ValueError("expected a finite number")
    if not number:
        return Fraction(0)
    # Bound exponent expansion before Fraction converts, e.g. for 1e-999999999.
    if not -324 <= number.adjusted() <= 308 or not 0 < abs(float(number)) < math.inf:
        raise ValueError("number outside the reportable numeric range")
    return Fraction(number)


@dataclass(frozen=True, order=True)
class Distance:
    """Only exact squared lengths participate in thresholds, rankings and ties."""
    squared: Fraction
    display: float = field(compare=False)

    @classmethod
    def from_squared(cls, squared):
        # Take the square root before converting to float. A representable
        # distance may have a square outside the floating-point range.
        value = float((Decimal(squared.numerator) / Decimal(squared.denominator)).sqrt())
        if not math.isfinite(value) or (squared and not value):
            raise ValueError("landmark distance outside the reportable numeric range")
        return cls(squared, value)


def parse_sample(row, header, *, positions=None):
    if len(row) != len(header):
        raise ValueError(f"expected {len(header)} fields, got {len(row)}")
    frame = frame_number(row[0])
    visibility = row[-1]
    allowed = ("tracked", "visible", "occluded") if header == HEADER_3D else ("visible", "occluded")
    if visibility not in allowed:
        raise ValueError("expected visibility from " + ", ".join(allowed))

    coordinates = []
    for name, value in zip(header[1:-1], row[1:-1]):
        if not value and visibility == "occluded":
            continue
        try:
            coordinates.append(exact_number(value))
        except ValueError as exc:
            raise ValueError(f"{name}: {exc}") from None

    if visibility == "occluded":
        return frame, None
    dimensions = len(coordinates) // 2
    pairs = zip(coordinates[:dimensions], coordinates[dimensions:])
    gap = Distance.from_squared(sum((hand - prop) ** 2 for hand, prop in pairs))
    if positions is not None:
        positions[frame] = (coordinates[:dimensions], coordinates[dimensions:])
    return frame, gap


def read_samples(path, tolerance, *, positions=None):
    samples = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader, None)
        if header == HEADER_3D:
            if tolerance is None:
                raise ValueError("3D data requires --tolerance in scene units")
            units = "scene units"
        elif header == HEADER_2D:
            units = "px"
        else:
            raise ValueError("expected CSV header " + ",".join(HEADER_3D)
                             + " or " + ",".join(HEADER_2D))
        for row in reader:
            try:
                frame, gap = parse_sample(row, header, positions=positions)
                if frame in samples:
                    raise ValueError(f"duplicate frame {frame}")
            except (ValueError, DecimalException, OverflowError) as exc:
                raise ValueError(f"line {reader.line_num}: {exc}") from exc
            samples[frame] = gap
    return samples, units


def ranges(frames):
    """Encode integer frames as sorted, inclusive runs."""
    runs = []
    for frame in sorted(frames):
        if runs and frame == runs[-1][1] + 1:
            runs[-1][1] = frame
        else:
            runs.append([frame, frame])
    return runs


def missing_ranges(interval, start, end):
    # Work in the number of CSV rows, even for large sparse intervals.
    cursor = start
    missing = []
    for frame in sorted(interval):
        if frame > cursor:
            missing.append([cursor, frame - 1])
        cursor = frame + 1
    if cursor <= end:
        missing.append([cursor, end])
    return missing


def unit_vector(values):
    """Scale before converting to the unit vector used in the report."""
    scale = max(map(abs, values))
    vector = [float(v / scale) for v in values]
    length = math.hypot(*vector)
    return [v / length for v in vector]


def components(measured, positions, normal):
    """Resolve point offsets against one fixed, known world-space plane normal."""
    result = {
        "unit_normal": unit_vector(normal), "normal_peak": None, "tangential_peak": None,
        "limit": ("Unsigned magnitudes on a plane with fixed orientation. They cannot establish "
                  "direction, collision or intentional motion. Total distance determines the verdict."),
    }
    norm_squared = sum(n * n for n in normal)
    peaks = {}
    for frame in sorted(measured):
        hand, prop = positions[frame]
        # Project onto the original direction. Rounding a unit normal first
        # can make a purely perpendicular movement look like a small slide.
        dot = sum((h - p) * n for h, p, n in zip(hand, prop, normal))
        along = dot * dot / norm_squared
        across = measured[frame].squared - along
        for key, square in (("normal_peak", along), ("tangential_peak", across)):
            if key not in peaks or square > peaks[key][0]:
                peaks[key] = (square, frame)
    for key, (square, frame) in peaks.items():
        result[key] = {"frame": frame, "gap": Distance.from_squared(square).display}
    return result


def summarize(samples, start, end, tolerance, units, *, positions=None, normal=None):
    interval = {f: gap for f, gap in samples.items() if start <= f <= end}
    measured = {f: gap for f, gap in interval.items() if gap is not None}
    missing = missing_ranges(interval, start, end)
    occluded = ranges(f for f, gap in interval.items() if gap is None)
    failures = ranges(f for f, gap in measured.items() if gap > tolerance)
    # Use the earliest frame for equal peaks, regardless of CSV row order.
    peak = max(measured, key=lambda f: (measured[f], -f), default=None)
    status = "FAIL" if failures else "REVIEW" if missing or occluded else "PASS"
    count = end - start + 1

    def point(frame):
        return None if frame is None else {"frame": frame, "gap": measured[frame].display}

    if failures:
        next_check = (f"Inspect marker attachment and the surrounding motion at frames "
                      f"{failures[0][0]} (first failure) and {peak} (peak) from a second view.")
    elif missing or occluded:
        first_unknown = min(run[0] for run in missing + occluded)
        next_check = (f"Recover or verify the missing observations starting at frame {first_unknown}. "
                      "Check another view before adjusting the pose.")
    elif units == "px":
        next_check = "Check depth from a second view before treating a screen overlap as contact."
    else:
        next_check = "Check both markers against their surfaces and review neighboring geometry at playback speed."

    result = {
        "status": status, "exit_code": EXIT[status],
        "scope": "One projected 2D landmark pair" if units == "px" else "One 3D landmark pair",
        "start": start, "end": end, "units": units, "tolerance": tolerance.display,
        "coverage": {"requested": count, "measured": len(measured),
                     "occluded": len(interval) - len(measured), "missing": count - len(interval)},
        "first_failure": point(failures[0][0] if failures else None),
        "peak": point(peak), "failed_ranges": failures,
        "missing_ranges": missing, "occluded_ranges": occluded,
        "limit": "Distance alone cannot determine direction, penetration or full mesh contact.",
        "next_check": next_check,
    }
    if normal is not None:
        result["components"] = components(measured, positions, normal)
    return result


def compare(old, new, old_positions, new_positions, start, end, tolerance):
    """Compare only shared measured frames. Lost observations cannot resolve failures."""
    before = {f for f in old_positions if start <= f <= end}
    after = {f for f in new_positions if start <= f <= end}
    shared = before & after
    return {
        "assumption": "Both tracks use the same frame clock, origin, coordinates and scale.",
        "comparable": len(shared),
        "improved_ranges": ranges(f for f in shared if new[f] < old[f]),
        "worsened_ranges": ranges(f for f in shared if new[f] > old[f]),
        "resolved_ranges": ranges(f for f in shared if new[f] <= tolerance < old[f]),
        "regressed_ranges": ranges(f for f in shared if old[f] <= tolerance < new[f]),
        "lost_ranges": ranges(before - after),
        "recovered_ranges": ranges(after - before),
        "hand_changed_ranges": ranges(f for f in shared if old_positions[f][0] != new_positions[f][0]),
        "prop_changed_ranges": ranges(f for f in shared if old_positions[f][1] != new_positions[f][1]),
    }


def compact(runs):
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in runs)


def print_summary(result):
    units = result["units"]
    stats = result["coverage"]
    print(f"{result['status']} | frames {result['start']}-{result['end']} | "
          f"tolerance {result['tolerance']:.12g} {units}")
    print(f"Measured {stats['measured']} | occluded {stats['occluded']} | missing {stats['missing']}")
    if first := result["first_failure"]:
        print(f"First failure at frame {first['frame']} ({first['gap']:.12g} {units})")
    if peak := result["peak"]:
        print(f"Peak gap {peak['gap']:.12g} {units} at frame {peak['frame']}")
    else:
        print("No measured gap")
    for category in ("failed", "missing", "occluded"):
        if runs := result[category + "_ranges"]:
            print(f"{category.title()} frames: {compact(runs)}")
    if parts := result.get("components"):
        for label in ("normal", "tangential"):
            if value := parts[f"{label}_peak"]:
                print(f"Peak {label} offset {value['gap']:.12g} {units} at frame {value['frame']}")
            else:
                print(f"No measured {label} offset")
        print(parts["limit"])


def report(samples, start, end, tolerance, units, *, as_json=False, baseline=None,
           positions=None, normal=None):
    result = summarize(samples, start, end, tolerance, units, positions=positions, normal=normal)
    if baseline is not None:
        old, old_positions = baseline
        result["baseline"] = summarize(old, start, end, tolerance, units,
                                       positions=old_positions, normal=normal)
        result["comparison"] = compare(old, samples, old_positions, positions, start, end, tolerance)
    if as_json:
        json_output(result)
    else:
        print_summary(result)
        if baseline is not None:
            print("Baseline")
            print_summary(result["baseline"])
            diff = result["comparison"]
            print(f"Comparable frames: {diff['comparable']}")
            print(diff["assumption"])
            for key, runs in diff.items():
                if key.endswith("_ranges") and runs:
                    label = key.removesuffix("_ranges").replace("_", " ").capitalize()
                    print(f"{label} frames: {compact(runs)}")
    return result["exit_code"]


def main(argv=None):
    parser = ContactParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "3D CSV header: " + ",".join(HEADER_3D) + "\n"
            "2D CSV header: " + ",".join(HEADER_2D) + "\n"
            "Use visible for known landmarks or occluded for unknown contact.\n"
            "Use tracked for known 3D positions even when hidden from the camera.\n"
            "Exit codes: 0 PASS, 1 FAIL, 2 REVIEW, 3 ERROR."
        ),
        allow_abbrev=False,
    )
    argv = list(sys.argv[1:] if argv is None else argv)
    parser.json_errors = "--json" in argv[:argv.index("--") if "--" in argv else None]
    parser.add_argument("csv", type=Path, help="current UTF-8 CSV with one sample per frame")
    parser.add_argument("--json", action="store_true", help="print one JSON result with inclusive ranges")
    parser.add_argument("--normal", type=exact_number, nargs=3, metavar=("X", "Y", "Z"),
                        help="report unsigned offsets perpendicular and parallel to a flat 3D surface "
                             "with this fixed world normal. Total distance still determines the verdict.")
    parser.add_argument("--baseline", type=Path, metavar="OLD.csv",
                        help="compare against a prior track with the same frame clock, origin, "
                             "coordinates and scale. The exit code rates the current track.")
    parser.add_argument("--start", type=frame_number, required=True, help="first frame, inclusive")
    parser.add_argument("--end", type=frame_number, required=True, help="last frame, inclusive")
    parser.add_argument("--tolerance", type=exact_number, metavar="VALUE",
                        help="inclusive maximum gap in scene units (3D, required) or pixels (2D, default 2)")
    args = parser.parse_args(argv)
    if args.end < args.start:
        parser.error("--end must be greater than or equal to --start")
    if args.tolerance is not None and args.tolerance < 0:
        parser.error("--tolerance must be finite and nonnegative")

    try:
        baseline = None
        normal = args.normal
        if normal is not None and not any(normal):
            raise ValueError("--normal requires a finite, nonzero 3D vector")
        positions = {} if args.baseline is not None or normal is not None else None
        samples, units = read_samples(args.csv, args.tolerance, positions=positions)
        if normal is not None and units == "px":
            raise ValueError("--normal requires a 3D track")
        if args.baseline is not None:
            old_positions = {}
            try:
                old, old_units = read_samples(args.baseline, args.tolerance, positions=old_positions)
            except (OSError, ValueError, csv.Error) as exc:
                raise ValueError(f"baseline: {describe_error(exc)}") from exc
            if old_units != units:
                raise ValueError("both tracks must be 2D or both must be 3D")
            baseline = old, old_positions
        limit = args.tolerance if args.tolerance is not None else Fraction(2)
        tolerance = Distance(limit * limit, float(limit))
        return report(samples, args.start, args.end, tolerance, units,
                      as_json=args.json, baseline=baseline, positions=positions, normal=normal)
    except (OSError, ValueError, csv.Error) as exc:
        if args.json:
            json_error(describe_error(exc))
        else:
            print(f"ERROR: {describe_error(exc)}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
