"""Headless regression test for the supplied Night Shift scene. No files are saved.

From the repository root, run:
blender -b --factory-startup --disable-autoexec examples/night-shift/night-shift.blend --python-exit-code 1 --python tests/blender_mug.py
"""

import csv
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "night-shift"
HOLD = range(50, 147)
EPS = 1e-6  # One micrometre, for Blender floating-point and CSV rounding.
OFFSET = 0.010  # Ten millimetres, larger than the demo's 2 mm tolerance.


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def surface_error(part, point, graph):
    """Distance from a marker to its own evaluated surface, in world space."""
    obj = part.evaluated_get(graph)
    mesh = obj.to_mesh()
    try:
        tree = BVHTree.FromPolygons(
            [obj.matrix_world @ v.co for v in mesh.vertices],
            [p.vertices[:] for p in mesh.polygons],
        )
        return tree.find_nearest(point)[3]
    finally:
        obj.to_mesh_clear()


def sample(scene, pairs, frame):
    scene.frame_set(frame)
    graph = bpy.context.evaluated_depsgraph_get()
    points = []
    for part, marker in pairs:
        point = marker.evaluated_get(graph).matrix_world.translation.copy()
        error = surface_error(part, point, graph)
        require(error <= EPS, f"{marker.name} off {part.name} by {error:g} m at {frame}")
        points.append(point)
    return points


def check_scene(scene, pairs):
    require((scene.frame_start, scene.frame_end) == (0, 179), "Expected frames 0-179")
    require(scene.render.fps / scene.render.fps_base == 30, "Expected 30 fps")
    require(scene.unit_settings.scale_length == 1, "Expected one metre per unit")
    for part, marker in pairs:
        require(marker.parent == part, f"{marker.name} must follow {part.name}")

    with (EXAMPLE / "fixed.csv").open(encoding="utf-8", newline="") as stream:
        samples = list(csv.DictReader(stream))
    require(len(samples) == 180, "Expected 180 samples")
    for frame, row in enumerate(samples):
        pad, handle = sample(scene, pairs, frame)
        require(int(row["frame"]) == frame and row["visibility"] == "tracked",
                f"Invalid sample at {frame}")
        for prefix, point in (("hand", pad), ("prop", handle)):
            error = max(abs(float(row[f"{prefix}_{axis}"]) - value)
                        for axis, value in zip("xyz", point))
            require(error <= EPS, f"{prefix} differs from fixed.csv at {frame}")
        if frame in HOLD:
            require((pad - handle).length <= EPS, f"Unexpected gap at {frame}")
    print("PASS: 180 samples on their surfaces, 97 frames of matched contact")


def check_part_edits(scene, pairs):
    # Move only one rigid part at a time. Moving the whole character or mug
    # would also move the old parent controls and could hide a detached marker.
    for (part, _), sign in zip(pairs, (-1, 1)):
        initial = part.delta_location.copy()
        try:
            part.delta_location.x += sign * OFFSET
            for frame in HOLD:
                pad, handle = sample(scene, pairs, frame)
                gap = (pad - handle).length
                require(abs(gap - OFFSET) <= EPS,
                        f"Missed edit to {part.name} at {frame}: got {gap:g} m")
        finally:
            part.delta_location = initial
        for frame in HOLD:
            pad, handle = sample(scene, pairs, frame)
            require((pad - handle).length <= EPS, f"Contact not restored at {frame}")
        print(f"PASS: {part.name} moved by 10 mm and reset over 97 frames")


def main():
    require(bpy.app.background, "Run this test in a fresh background session")
    scene = bpy.context.scene
    objects = scene.objects
    pairs = ((objects["Center pad"], objects["Pad contact"]),
             (objects["Handle"], objects["Handle contact"]))
    original = scene.frame_current, scene.frame_subframe
    try:
        check_scene(scene, pairs)
        check_part_edits(scene, pairs)
    finally:
        scene.frame_set(original[0], subframe=original[1])


if __name__ == "__main__":
    main()
