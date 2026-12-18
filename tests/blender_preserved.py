"""Run in a fresh Blender background session with the Night Shift scene loaded."""

import json
from pathlib import Path
import runpy
import tempfile

import bpy


SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "cuetomove-3d-character-animation" / "scripts" / "check_preserved.py"
check = runpy.run_path(str(SCRIPT))["main"]


def expect(error, text, args):
    try:
        check(args)
    except error as exc:
        if text in str(exc):
            print("Detected", text)
            return
        raise
    raise AssertionError(f"Missed change or invalid input: {text}")


def test_border(folder):
    render = bpy.context.scene.render
    bounds = ("border_min_x", "border_max_x", "border_min_y", "border_max_y")
    initial = {key: getattr(render, key) for key in ("use_border", "use_crop_to_border", *bounds)}
    args = ["--objects", "Final view", "--start", "68", "--end", "72"]
    full = folder / "full.json"
    cropped = folder / "cropped.json"
    full_check = args + ["--compare", str(full)]
    cropped_check = args + ["--compare", str(cropped)]
    changed = "Final view (render border or crop), frames 68-72"
    try:
        render.use_border = False
        render.use_crop_to_border = False
        render.border_min_x = render.border_min_y = 0.0
        render.border_max_x = render.border_max_y = 1.0
        check(args + ["--save", str(full)])
        render.use_border = True
        expect(RuntimeError, changed, full_check)
        render.use_crop_to_border = True
        render.border_max_x = 0.5
        expect(RuntimeError, changed, full_check)
        check(args + ["--save", str(cropped)])
        check(cropped_check)
        render.use_crop_to_border = False
        expect(RuntimeError, changed, cropped_check)
        render.use_crop_to_border = True
        for key in bounds:
            old = getattr(render, key)
            setattr(render, key, old + (0.125 if "min" in key else -0.125))
            expect(RuntimeError, changed, cropped_check)
            setattr(render, key, old)
        check(cropped_check)
        render.use_border = False
        expect(RuntimeError, changed, cropped_check)
        # A dormant half-frame region and crop flag must not change the full image.
        check(full_check)
        saved = json.loads(full.read_text(encoding="utf-8"))
        for frame in saved["tracks"]["Final view"]:
            del frame["render_border"]
        for version in ("v1", "v2"):
            saved["schema"] = "cuetomove.preserved." + version
            incomplete = folder / (version + ".json")
            data = json.dumps(saved).encode("utf-8")
            incomplete.write_bytes(data)
            expect(ValueError, "Run --save on the approved scene", args + ["--compare", str(incomplete)])
            if incomplete.read_bytes() != data:
                raise AssertionError("Incomplete baseline was overwritten")
        # A transform-only check never covered the render border.
        motion = ["--objects", "Resting palm", "--start", "68", "--end", "72"]
        plain = folder / "motion.json"
        check(motion + ["--save", str(plain)])
        old = json.loads(plain.read_text(encoding="utf-8"))
        old["schema"] = "cuetomove.preserved.v1"
        legacy = folder / "legacy-motion.json"
        legacy.write_text(json.dumps(old), encoding="utf-8")
        render.use_border = True
        check(motion + ["--compare", str(legacy)])
    finally:
        for key, value in initial.items():
            setattr(render, key, value)
    print("PASS: effective borders, all four edges, crop mode, restoration and legacy snapshots")


def test(path):
    scene = bpy.context.scene
    camera = scene.camera
    control = scene.objects["Resting palm"]
    original = scene.frame_current, scene.frame_subframe
    position = control.delta_location.copy()
    scale = camera.data.ortho_scale
    rate = scene.render.fps
    other = None
    args = ["--objects", "Final view", "Resting palm", "Handle contact",
            "--start", "68", "--end", "72"]
    save, compare = args + ["--save", path], args + ["--compare", path]
    try:
        check(save)
        contents = Path(path).read_bytes()
        expect(FileExistsError, "Choose a new path", save)
        check(compare)
        control.delta_location.z += 0.01
        expect(RuntimeError, "Resting palm (position), frames 68-72", compare)
        check(compare + ["--tolerance", "0.011"])
        control.delta_location = position
        camera.data.ortho_scale += 0.05
        expect(RuntimeError, "Final view (camera), frames 68-72", compare)
        camera.data.ortho_scale = scale
        scene.render.fps += 1
        expect(RuntimeError, "fps changed", compare)
        scene.render.fps = rate
        other = camera.copy()
        scene.collection.objects.link(other)
        scene.camera = other
        expect(ValueError, "Active camera outside selected objects", compare)
        scene.camera = camera
        check(compare)
        if (scene.frame_current, scene.frame_subframe) != original:
            raise AssertionError("Checker did not restore the original time")
        if Path(path).read_bytes() != contents:
            raise AssertionError("Baseline was modified")
    finally:
        control.delta_location = position
        camera.data.ortho_scale = scale
        scene.render.fps = rate
        scene.camera = camera
        if other is not None:
            bpy.data.objects.remove(other, do_unlink=True)
        scene.frame_set(original[0], subframe=original[1])


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        test(str(Path(temp) / "preserved.json"))
        test_border(Path(temp))
    print("PASS: preserved controls, timing, framing and rollback")
