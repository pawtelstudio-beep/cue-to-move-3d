# CueToMove 3D

**Direct the gesture. Check the contact. Keep the performance.**

An agent skill for 3D character animation. Stage a gesture, check where a grip slips and compare two takes frame by frame. Use your own characters, rigs and visual style.

[Quick start](#quick-start) · [Watch both shots](#two-shots-with-mica) · [Button close-up](#button-close-up) · [Install the skill](#use-it-with-an-agent) · [Read the instructions](skills/cuetomove-3d-character-animation/SKILL.md)

![A synchronized comparison of Mica lifting a mug. The mug slips away on the left and stays in the gripper on the right.](media/comparison.gif)

**Same gesture, different grip.** At frame 70, the measured gap is **44 mm on the left** and **0 mm on the right**. The left take introduces horizontal drift in the mug. The revision changes only that axis. Mica's wrist turn, finger closure, camera and timing stay the same.

The replay slows down frames 55-85 and pauses at the peak. The numbers describe one pair of markers on the middle pad and the handle. Zero means the two points coincide to the precision of the supplied coordinates.

## Quick start

Run this from the repository root with Python 3.10 or later. To try the comparison you only need the [checker](skills/cuetomove-3d-character-animation/scripts/check_contact.py) and the two CSV files. The check uses the Python standard library and runs locally without Blender or an API key.

```sh
python skills/cuetomove-3d-character-animation/scripts/check_contact.py examples/night-shift/fixed.csv --baseline examples/night-shift/slip.csv --start 50 --end 146 --tolerance 0.002 --json
```

| Take | Result at a 2 mm tolerance | What changed |
| --- | --- | --- |
| [Slipping grip](examples/night-shift/slip.csv) | FAIL on frames 58-82 | The gap peaks at 44 mm on frame 70. |
| [Corrected grip](examples/night-shift/fixed.csv) | PASS on all 97 frames | The mug marker moved on frames 57-83. The hand marker stayed on its original path. |

[Inspect the JSON comparison](examples/night-shift/comparison.json). Look at the difference between movement and failure. The mug marker changed on 27 frames, but only 25 exceeded the tolerance.

<details>
<summary>See the corrected grip from above at frame 70</summary>

![An elevated view reveals how the thumb sits behind the handle.](media/grip-view.png)

The delivery camera hides most of the thumb. A temporary view can resolve the question without changing the pose.

</details>

## Two shots with Mica

| Star Switch | Night Shift |
| --- | --- |
| [![Mica presses a coral switch. A small star rises and Mica looks up.](media/star-switch.gif)](media/star-switch.mp4) | [![Mica rotates a gripper, takes a mug by the handle, lifts it and sets it down.](media/mica.gif)](media/night-shift.mp4) |
| [Watch MP4](media/star-switch.mp4) · [Blender scene](examples/star-switch/star-switch.blend) · [Measurements](examples/star-switch/comparison.json) | [Watch MP4](media/night-shift.mp4) · [Blender scene](examples/night-shift/night-shift.blend) · [Measurements](examples/night-shift/comparison.json) |

Both shots are silent, six seconds long and numbered 0-179 at 30 fps. Mica is an original mechanical character with three finger pads and an opposing thumb. Adapt the contact points to the anatomy of your own character.

## Button close-up

[![Half-speed close-up of Mica pressing the switch, following its rise and lifting the fingertip clear.](media/star-switch-detail.gif)](media/star-switch-detail.mp4)

[Watch the wider close-up at half speed](media/star-switch-detail.mp4) · [Watch the full shot at normal speed](media/star-switch.mp4)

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

## Use it with an agent

**Try it in this checkout.** Ask your agent to read the [skill instructions](skills/cuetomove-3d-character-animation/SKILL.md) and follow the linked guides for your shot. The movies and Blender examples are optional.

**Install for a Codex project.** Copy the entire [skill folder](skills/cuetomove-3d-character-animation) to `.agents/skills/cuetomove-3d-character-animation/` in your project. Keep the scripts, references, license and agent metadata together. To try the skill in this repository, run the following command at its root. It stops if the destination already exists.

```sh
python -c "from shutil import copytree; copytree('skills/cuetomove-3d-character-animation', '.agents/skills/cuetomove-3d-character-animation')"
```

Open a new session in that project. With your own scene available, try a short animation brief.

> Use $cuetomove-3d-character-animation to animate my stylized 3D character in Blender. In four seconds at 24 fps, a hesitant reach becomes a confident button press. Keep the camera, face design and resting hand fixed. Show the press and release in a rough preview before the final render. Report the first contact frame and any visible sliding.

For a review, describe what looks wrong and what must stay fixed.

> Review this lift without editing it. The far finger disappears halfway through the shot. Compare the delivery view with the side view. Identify the first frame that justifies a correction, or explain why you would keep the pose.

The skill guides acting, blocking, revision and verification. Rendering requires an available 3D tool. The [performance guide](skills/cuetomove-3d-character-animation/references/performance.md) covers weight, gaze, retargeting, cuts, loops and delivery.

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

## Changes in v04.1

- A sample exactly at the tolerance passes, including diagonal offsets. Comparisons use the same rule for identifying regressions and fixes.
- Camera checks detect changes to the enabled render region, its four edges and the crop setting. Inactive borders are ignored.
- For camera snapshots saved with v04, run `--save` again on the approved scene using a new filename. Older snapshots without cameras still work.
- The [button close-up](media/star-switch-detail.mp4) shows the original press and release at half speed.

## License

The [MIT license](skills/cuetomove-3d-character-animation/LICENSE) covers the reusable skill. The tests, evaluation prompts, README text and measurement data are also MIT licensed. Mica, branding, media, Blender files and scene builders have [separate terms for local evaluation](LICENSE).

Created by **Pawtel Studio**.
