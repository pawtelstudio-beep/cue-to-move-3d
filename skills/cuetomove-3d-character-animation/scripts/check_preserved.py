"""Compare selected Blender objects against an approved take at integer frames.

Run on the original with --save, then the edit with --compare. Use the same
objects and interval. A snapshot contains the chosen names and sampled values.
Keep it local. It does not record paths, unrelated object names or asset data.
"""

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import sys

import bpy


SCHEMA = "cuetomove.preserved.v2"
LEGACY_SCHEMA = "cuetomove.preserved.v1"
MISSING_BORDER = ("Camera baseline lacks render border data. Run --save on the approved "
                  "scene with a new filename before comparing framing.")


def render_border(render):
    """Keep only effective settings. Blender retains old bounds when borders are off."""
    state = {"use_border": render.use_border}
    if render.use_border:
        state.update(use_crop_to_border=render.use_crop_to_border,
                     border_min_x=render.border_min_x, border_max_x=render.border_max_x,
                     border_min_y=render.border_min_y, border_max_y=render.border_max_y)
    return state


def capture(objects, start, end):
    scene = bpy.context.scene
    render = scene.render
    old = scene.frame_current, scene.frame_subframe
    snapshot = {
        "schema": SCHEMA,
        "interval": [start, end],
        "scene_range": [scene.frame_start, scene.frame_end],
        "fps": [render.fps, render.fps_base],
        "unit_scale": scene.unit_settings.scale_length,
        "tracks": {o.name: [] for o in objects},
    }
    cameras = [o for o in objects if o.type == "CAMERA"]
    if cameras:
        snapshot["framing"] = [render.resolution_x, render.resolution_y,
                               render.resolution_percentage, render.pixel_aspect_x,
                               render.pixel_aspect_y]
    try:
        for frame in range(start, end + 1):
            scene.frame_set(frame)
            graph = bpy.context.evaluated_depsgraph_get()
            if cameras and scene.camera not in cameras:
                raise ValueError(f"Active camera outside selected objects at frame {frame}")
            for obj in objects:
                evaluated = obj.evaluated_get(graph)
                matrix = evaluated.matrix_world
                row = {
                    "type": obj.type,
                    "position": list(matrix.translation),
                    "basis": [v for axis in matrix.to_3x3() for v in axis],
                }
                if obj.type == "CAMERA":
                    camera = evaluated.data
                    row["active"] = scene.camera == obj
                    row["render_border"] = render_border(render)
                    row["camera"] = [camera.type, camera.lens, camera.ortho_scale,
                                     camera.shift_x, camera.shift_y, camera.sensor_fit,
                                     camera.sensor_width, camera.sensor_height,
                                     camera.clip_start, camera.clip_end]
                snapshot["tracks"][obj.name].append(row)
    finally:
        scene.frame_set(old[0], subframe=old[1])
    return snapshot


def ranges(frames):
    spans = []
    for frame in frames:
        if spans and frame == spans[-1][1] + 1:
            spans[-1][1] = frame
        else:
            spans.append([frame, frame])
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in spans)


def compare(original, current, tolerance):
    if not isinstance(original, dict) or original.get("schema") not in (SCHEMA, LEGACY_SCHEMA):
        raise ValueError("Expected a CueToMove preservation snapshot")
    if original["schema"] == LEGACY_SCHEMA and "framing" in current:
        raise ValueError(MISSING_BORDER)
    old, new = original.get("tracks"), current["tracks"]
    if not isinstance(old, dict) or old.keys() != new.keys() or original.get("interval") != current["interval"]:
        raise ValueError("Select the same objects and interval used for --save")
    issues = []
    for field in ("scene_range", "fps", "unit_scale", "framing"):
        if original.get(field) != current.get(field):
            issues.append(f"{field} changed")
    for name, rows in new.items():
        before = old[name]
        if not isinstance(before, list) or len(before) != len(rows):
            raise ValueError(f"Incomplete baseline for {name}")
        changes = defaultdict(list)
        for f, (a, b) in enumerate(zip(before, rows), current["interval"][0]):
            if not isinstance(a, dict) or not {"basis", "type", "position"} <= a.keys():
                raise ValueError(f"Incomplete baseline for {name} at frame {f}")
            if math.dist(a["position"], b["position"]) > tolerance:
                changes["position"].append(f)
            if any(abs(x - y) > 1e-6 for x, y in zip(a["basis"], b["basis"], strict=True)):
                changes["rotation, scale or shear"].append(f)
            for field in ("type", "camera", "active"):
                if a.get(field) != b.get(field):
                    changes[field].append(f)
            if a["type"] == b["type"] == "CAMERA":
                previous = a.get("render_border")
                if not isinstance(previous, dict) or "use_border" not in previous:
                    raise ValueError(MISSING_BORDER)
                if previous != b["render_border"]:
                    changes["render border or crop"].append(f)
        for field, frames in changes.items():
            issues.append(f"{name} ({field}), frames {ranges(frames)}")
    return issues


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--objects", nargs="+", required=True,
                        help="object names, including all active cameras if checking cameras")
    parser.add_argument("--start", required=True, type=int)
    parser.add_argument("--end", required=True, type=int)
    parser.add_argument("--tolerance", type=float, default=1e-6,
                        help="maximum translation error in Blender units (default 1e-6)")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--save", type=Path, help="write a new JSON snapshot")
    mode.add_argument("--compare", type=Path, help="read a saved JSON snapshot")
    args = parser.parse_args(argv)
    scene = bpy.context.scene
    if not bpy.app.background or not scene.frame_start <= args.start <= args.end <= scene.frame_end:
        raise ValueError("Use background mode and an inclusive interval inside the scene range")
    if len(set(args.objects)) != len(args.objects):
        raise ValueError("Choose distinct object names")
    if not math.isfinite(args.tolerance) or args.tolerance < 0:
        raise ValueError("Use a finite nonnegative position tolerance")
    path = args.save or args.compare
    if path.suffix.lower() != ".json":
        raise ValueError("Expected a .json file")
    if args.save and path.exists():
        raise FileExistsError("Choose a new path for the approved snapshot")
    objects = [bpy.context.view_layer.objects.get(name) for name in args.objects]
    if None in objects:
        raise ValueError("A requested object is missing from the active view layer")
    snapshot = capture(objects, args.start, args.end)
    content = json.dumps(snapshot, allow_nan=False)
    scope = f"{len(objects)} objects, frames {args.start}-{args.end}"
    if args.save:
        with path.open("x", encoding="utf-8") as stream:
            stream.write(content + "\n")
        print(f"SAVED | {scope}")
        return
    original = json.loads(path.read_text(encoding="utf-8"))
    json.dumps(original, allow_nan=False)
    issues = compare(original, snapshot, args.tolerance)
    if issues:
        raise RuntimeError("CHANGED | " + scope + "\n" + "\n".join(issues))
    print(f"PASS | {scope} | translation tolerance {args.tolerance:g} scene units")
    print("Selected object transforms and timing, plus framing and render borders for requested cameras.")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
