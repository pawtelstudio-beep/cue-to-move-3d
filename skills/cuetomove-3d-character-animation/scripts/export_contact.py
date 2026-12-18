"""Sample two named surface markers from a Blender scene without saving changes."""
import argparse
import csv
import math
from pathlib import Path
import sys

import bpy


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hand", required=True, help="first marker object")
    parser.add_argument("--prop", required=True, help="second marker object")
    parser.add_argument("--start", required=True, type=int)
    parser.add_argument("--end", required=True, type=int)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    scene = bpy.context.scene
    if not max(0, scene.frame_start) <= args.start <= args.end <= scene.frame_end:
        parser.error("Use a nonnegative interval inside the scene frame range.")
    if args.hand == args.prop:
        parser.error("Use two distinct objects.")
    pair = [bpy.context.view_layer.objects.get(name) for name in (args.hand, args.prop)]
    if None in pair:
        parser.error("Both objects must exist in the active view layer.")
    if args.out.exists():
        parser.error("Choose a new CSV path.")
    if args.out.suffix.lower() != ".csv":
        parser.error("The output must be a .csv file.")
    previous = scene.frame_current, scene.frame_subframe
    rows = []
    try:
        for frame in range(args.start, args.end + 1):
            scene.frame_set(frame)
            graph = bpy.context.evaluated_depsgraph_get()
            coords = [v for obj in pair for v in obj.evaluated_get(graph).matrix_world.translation]
            if not all(math.isfinite(v) for v in coords):
                raise ValueError(f"Invalid track at frame {frame}")
            rows.append([frame, *coords, "tracked"])
    finally:
        scene.frame_set(previous[0], subframe=previous[1])
    with args.out.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow("frame hand_x hand_y hand_z prop_x prop_y prop_z visibility".split())
        writer.writerows(rows)
    print(f"Exported {len(rows)} samples in Blender units. Unit scale {scene.unit_settings.scale_length}")


if __name__ == "__main__":
    main()
