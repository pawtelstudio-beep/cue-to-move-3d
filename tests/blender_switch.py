"""Verify the press, release and indicator in Star Switch. Run inside Blender."""
import csv
from pathlib import Path
import bpy
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parents[1] / "examples" / "star-switch"
EPS = 1e-6  # Blender units in the supplied meter scene
S = bpy.context.scene


def check(ok, reason):
    if not ok:
        raise AssertionError(reason)


def surface(part, marker, graph):
    obj = S.objects[part].evaluated_get(graph)
    source = S.objects[marker]
    check(source.parent == S.objects[part], f"Wrong attachment for {marker}")
    origin = source.evaluated_get(graph).matrix_world.translation.copy()
    mesh = obj.to_mesh()
    try:
        vs = [obj.matrix_world @ v.co for v in mesh.vertices]
        shape = BVHTree.FromPolygons(vs, [p.vertices[:] for p in mesh.polygons])
        check(shape.find_nearest(origin)[3] <= EPS, f"{marker} left {part} at {S.frame_current}")
        return origin
    finally:
        obj.to_mesh_clear()


def run():
    check((S.frame_start, S.frame_end) == (0, 179), "Unexpected frame range")
    check(S.render.fps / S.render.fps_base == 30, "Unexpected frame clock")
    check(S.unit_settings.scale_length == 1, "Expected meters")
    with (HERE / "press.csv").open(encoding="utf-8", newline="") as stream:
        samples = list(csv.DictReader(stream))
    check(len(samples) == 180, "Incomplete motion sample")
    heights = []
    rest = None
    for f, row in enumerate(samples):
        S.frame_set(f)
        graph = bpy.context.evaluated_depsgraph_get()
        tip = surface("Center pad", "Fingertip contact", graph)
        button = surface("Button cap", "Button contact", graph)
        check(int(row["frame"]) == f and row["visibility"] == "tracked", "Bad sample")
        for name, point in (("hand", tip), ("prop", button)):
            for axis, value in zip("xyz", point):
                check(abs(value - float(row[f"{name}_{axis}"])) <= EPS, f"{name} CSV at {f}")
        check(((tip - button).length <= EPS) == (56 <= f <= 84), f"Timing at {f}")
        check(abs(button.x - .574) < EPS and abs(button.y + .032) < EPS, f"Guide at {f}")
        check(.076 - EPS <= button.z <= .094 + EPS, f"Travel at {f}")
        heights.append(button.z)
        if f <= 56 or f >= 84:
            check(abs(button.z - .094) <= EPS, f"Rest at {f}")
        if 64 <= f <= 75:
            check(abs(button.z - .076) <= EPS, f"Bottom at {f}")
        if f in (55, 85):
            check(tip.z > button.z + .0005, f"Separation at {f}")
        light = S.objects["Projection light"].data.energy
        check((light > 0) == (64 <= f < 170), f"Indicator at {f}")
        anchor = S.objects["Resting palm"].matrix_world
        if rest is None:
            rest = anchor.copy()
        check(max(abs(a-b) for r,t in zip(anchor,rest) for a,b in zip(r,t)) < EPS, f"Rest hand at {f}")
    check(all(heights[i] > heights[i+1] for i in range(56,64)), "Downstroke")
    check(all(heights[i] < heights[i+1] for i in range(75,84)), "Return")
    print("PASS | 180 samples | 29 contact frames | 18 mm travel | lamp on at 64 | separates at 85")


if __name__ == "__main__":
    previous = S.frame_current, S.frame_subframe
    try:
        run()
    finally:
        S.frame_set(previous[0], subframe=previous[1])
