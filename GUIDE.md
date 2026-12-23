# CueToMove 3D · Scene and verification guide

[Overview](README.md) · [Watch the demos](https://pawtelstudio.github.io/cue-to-move-3d/) · [Install](README.md#install) · [Scene checks](#check-your-own-blender-scene) · [Tests](#run-the-checks)

## Two shots with Mica

| Star Switch | Night Shift |
| --- | --- |
| [![Mica presses a coral switch. A small star rises and Mica looks up.](media/star-switch.gif)](https://pawtelstudio.github.io/cue-to-move-3d/#star-switch) | [![Mica rotates a gripper, takes a mug by the handle, lifts it and sets it down.](media/mica.gif)](https://pawtelstudio.github.io/cue-to-move-3d/#night-shift) |
| [Watch MP4](https://pawtelstudio.github.io/cue-to-move-3d/#star-switch) · [Blender scene](examples/star-switch/star-switch.blend) · [Measurements](examples/star-switch/comparison.json) | [Watch MP4](https://pawtelstudio.github.io/cue-to-move-3d/#night-shift) · [Blender scene](examples/night-shift/night-shift.blend) · [Measurements](examples/night-shift/comparison.json) |

Both shots are silent, six seconds long and numbered 0-179 at 30 fps. Mica is an original mechanical character with three finger pads and an opposing thumb. Adapt the contact points to the anatomy of your own character.

## Button close-up

[![Half-speed close-up of Mica pressing the switch, following its rise and lifting the fingertip clear.](media/star-switch-detail.gif)](https://pawtelstudio.github.io/cue-to-move-3d/#detail)

[Watch the wider close-up at half speed](https://pawtelstudio.github.io/cue-to-move-3d/#detail) · [Watch the full shot at normal speed](https://pawtelstudio.github.io/cue-to-move-3d/#star-switch)

The close-up shows frames 30-111 of the original shot. Frame numbers below use the original 30 fps timeline.

| Frame | What to watch |
| --- | --- |
| 56 | The fingertip touches the cap. |
| 64 | The cap reaches its full 18 mm travel and the projector switches on. |
| 84 | The cap springs back to rest with the fingertip still touching it. |
| 85 | The finger lifts clear. The button stays put. |

### Can a finger slide while it still touches the button?

The [measured press](examples/star-switch/press.csv) passes all 29 contact frames. To test sideways drift, the [synthetic comparison](examples/star-switch/slide.csv) shifts only the fingertip coordinates. On frame 70, the height difference is zero but the sideways error reaches 10 mm. The synthetic slip appears only in the test data.

```sh
python skills/cuetomove-3d-character-animation/scripts/check_contact.py examples/star-switch/press.csv --baseline examples/star-switch/slide.csv --start 56 --end 84 --tolerance 0.002 --normal 0 0 1 --json
```

[Compare the two offsets](examples/star-switch/comparison.json). The cap moves along world Z without tilting. Use `--normal` only for a surface with a constant orientation. The components report unsigned distances. Total distance determines the verdict. Use a fixed target only when the gesture calls for it.

<details>
<summary>Inspect the button and fingertip at full travel on frame 64</summary>

![An elevated view of Mica pressing the switch while the other hand stays on the desk.](media/press-view.png)

</details>

## Know when to leave a take alone

Try a synthetic 2D key press with one hidden fingertip. This command deliberately exits with code 2.

```sh
python skills/cuetomove-3d-character-animation/scripts/check_contact.py examples/key-press/occlusion.csv --start 12 --end 18
```

Frame 14 is hidden. Check neighboring frames or a second angle before changing the rig. The checker reads coordinates you provide. It cannot recover depth, a skeleton or mesh collisions from an MP4.

| Exit | Result | Interpretation |
| --- | --- | --- |
| 0 | PASS | All requested samples are at or below the tolerance. Review the rest of the pose. |
| 1 | FAIL | A measured gap exceeds tolerance. Inspect the first failure and peak. |
| 2 | REVIEW | No observed violation, but at least one sample is missing or hidden. |
| 3 | ERROR | Correct the input or arguments before interpreting the result. |

With `--baseline`, the top-level result and exit code describe the new take. Check both tracks for matching frame origin, scale and coordinates. Compare only shared measurements and inspect coverage changes separately. The [contact guide](skills/cuetomove-3d-character-animation/references/contact.md) explains the CSV format and tolerance selection.

## Check your own Blender scene

Attach two markers independently to the surfaces that should meet. Confirm that each marker follows its own object or deformation. Work on a copy of a trusted scene. This command uses the included mug scene and writes a new track.

```sh
blender -b --factory-startup --disable-autoexec examples/night-shift/night-shift.blend --python-exit-code 1 --python skills/cuetomove-3d-character-animation/scripts/export_contact.py -- --hand "Pad contact" --prop "Handle contact" --start 50 --end 146 --out hold.csv
python skills/cuetomove-3d-character-animation/scripts/check_contact.py hold.csv --start 50 --end 146 --tolerance 0.002
```

The [exporter](skills/cuetomove-3d-character-animation/scripts/export_contact.py) retains Blender's reported precision. The example tracks round coordinates to seven decimal places. One scene unit equals one metre in these scenes.

For a foot plant, measure the sole against the support and stop before the foot rolls. For revisions, [snapshot protected controls](skills/cuetomove-3d-character-animation/scripts/check_preserved.py) before editing and compare them afterward. Select the active cameras to include framing, the render region and cropping. The check also covers selected object transforms and timing. Review mesh deformation, compositor output, sound and the final pixels separately.

## Rebuild the scenes

Tested with Blender 5.2.5. Run each builder in a fresh background session with an empty output folder. Both [Night Shift](examples/night-shift/scene.py) and [Star Switch](examples/star-switch/scene.py) generate the character, props, animation, lighting, camera and paired markers procedurally.

```sh
blender -b --factory-startup --python-exit-code 1 --python examples/night-shift/scene.py -- --out build/fixed --frames 70
blender -b --factory-startup --python-exit-code 1 --python examples/night-shift/scene.py -- --out build/slip --take slip --frames 70
blender -b --factory-startup --python-exit-code 1 --python examples/star-switch/scene.py -- --out build/press --frames 56 64 84 85
```

For the full Star Switch movie, use FFmpeg with H.264 support. CPU rendering is the default. Append `--optix` to the Blender command for a compatible NVIDIA system. Hardware and denoising can affect individual pixels.

```sh
blender -b --factory-startup --python-exit-code 1 --python examples/star-switch/scene.py -- --out build/switch-film --samples 12 --animate
ffmpeg -n -framerate 30 -start_number 0 -i build/switch-film/frames/%04d.png -map_metadata -1 -c:v libx264 -crf 15 -pix_fmt yuv420p -movflags +faststart -an build/switch-film/star-switch.mp4
```

For Night Shift, use `examples/night-shift/scene.py` with `--samples 10 --animate`, a new destination and the corresponding input and output paths in FFmpeg.

## Run the checks

```sh
python -B -m unittest discover -s tests -v
```

The Python tests cover measurement, comparisons, example reports and use of the skill folder on its own. Run the following scene checks separately with Blender.

```sh
blender -b --factory-startup --disable-autoexec examples/night-shift/night-shift.blend --python-exit-code 1 --python tests/blender_mug.py
blender -b --factory-startup --disable-autoexec examples/night-shift/night-shift.blend --python-exit-code 1 --python tests/blender_preserved.py
blender -b --factory-startup --disable-autoexec examples/star-switch/star-switch.blend --python-exit-code 1 --python tests/blender_switch.py
```

To evaluate skill selection, give an agent only the queries from the [12 activation cases](evals/activation.json), one per fresh session. Record whether it selects the skill before revealing the expected result. Compare decisions using the name alone and then the name with its description. Repeat in your target client with the skill installed to measure actual automatic selection.

## Changes in v04.1.1

- [Try the grip test](README.md#quick-start) with the standalone checker and both CSV tracks in one archive.
- Use the current [demo gallery](https://pawtelstudio.github.io/cue-to-move-3d/) and [release downloads](https://github.com/pawtelstudio/cue-to-move-3d/releases/tag/v04.1.1). The source archives for v04.1 contain older website links.
- The skill, measurement rules, scenes and licensing are unchanged.

## Changes in v04.1

- A sample exactly at the tolerance passes, including diagonal offsets. Comparisons use the same rule for identifying regressions and fixes.
- Camera checks detect changes to the enabled render region, its four edges and the crop setting. Inactive borders are ignored.
- For camera snapshots saved with v04, run `--save` again on the approved scene using a new filename. Older snapshots without cameras still work.
- The [button close-up](https://pawtelstudio.github.io/cue-to-move-3d/#detail) shows the original press and release at half speed.

## Credits and usage

[License and demonstration terms](LICENSE) · [Pawtel Studio](https://pawtelstudio.github.io/pawtelstudio/) · [Contact on LinkedIn](https://www.linkedin.com/company/pawtel-studio)
