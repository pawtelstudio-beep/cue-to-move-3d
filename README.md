# CueToMove 3D

**Direct the gesture. Check the contact. Keep the performance.**

An agent skill for 3D character animation. Stage a gesture, check where a grip slips and compare two takes frame by frame. Use your own characters, rigs and visual style.

[Watch the demos](https://pawtelstudio.github.io/cue-to-move-3d/) · [Quick start](#quick-start) · [Install](#install) · [Scene and verification guide](GUIDE.md)

[![Mica lifts a mug. The handle slips away on the left and stays in the gripper on the right.](media/comparison.gif)](https://pawtelstudio.github.io/cue-to-move-3d/)

**Same gesture, different grip.** At frame 70 the gap drops from **44 mm to 0 mm**. The revision changes only the mug’s horizontal path. Mica’s wrist turn, finger closure, camera and timing stay the same.

This measures one pair of markers on the middle pad and handle. Zero means they coincide to the precision of the supplied coordinates. Inspect the other fingers by eye. [See the grip from above](media/grip-view.png).

## Watch Mica

| [Star Switch](https://pawtelstudio.github.io/cue-to-move-3d/#star-switch) | [Night Shift](https://pawtelstudio.github.io/cue-to-move-3d/#night-shift) |
| --- | --- |
| [![Mica presses a switch and looks up at a star.](media/star-switch.gif)](https://pawtelstudio.github.io/cue-to-move-3d/#star-switch) | [![Mica turns the wrist, takes a mug and sets it down.](media/mica.gif)](https://pawtelstudio.github.io/cue-to-move-3d/#night-shift) |
| [Play the shot](https://pawtelstudio.github.io/cue-to-move-3d/#star-switch) · [Slow motion](https://pawtelstudio.github.io/cue-to-move-3d/#detail) | [Play the shot](https://pawtelstudio.github.io/cue-to-move-3d/#night-shift) · [Measurements](examples/night-shift/comparison.json) |

## Quick start

**Try the grip test in a clean folder.** [Download the grip test ZIP](https://github.com/pawtelstudio/cue-to-move-3d/releases/download/v04.1.1/cuetomove-grip-test-v04.1.1.zip) and extract it. Open a terminal in the folder containing `check_contact.py`, `fixed.csv` and `slip.csv`. With Python 3.10 or later, run this command.

```sh
python check_contact.py fixed.csv --baseline slip.csv --start 50 --end 146 --tolerance 0.002
```

Look for **PASS** on the corrected take and **FAIL** on the baseline. Both results are expected. The original grip slips on frames 58-82. The corrected take passes all 97 frames. No Blender installation or extra packages are needed.

[Release v04.1.1](https://github.com/pawtelstudio/cue-to-move-3d/releases/tag/v04.1.1) adds the test archive and updates links. The [skill ZIP](https://github.com/pawtelstudio/cue-to-move-3d/releases/download/v04.1.1/cuetomove-3d-character-animation-v04.1.1.zip) is a separate download for your own projects.

### Run from a source checkout

Run this from the repository root with Python 3.10 or later. To try the comparison you only need the [checker](skills/cuetomove-3d-character-animation/scripts/check_contact.py) and the two CSV files. The check uses the Python standard library and runs locally without Blender or an API key.

```sh
python skills/cuetomove-3d-character-animation/scripts/check_contact.py examples/night-shift/fixed.csv --baseline examples/night-shift/slip.csv --start 50 --end 146 --tolerance 0.002 --json
```

| Take | Result at a 2 mm tolerance | What changed |
| --- | --- | --- |
| [Slipping grip](examples/night-shift/slip.csv) | FAIL on frames 58-82 | The gap peaks at 44 mm on frame 70. |
| [Corrected grip](examples/night-shift/fixed.csv) | PASS on all 97 frames | The mug marker moved on frames 57-83. The hand marker stayed on its original path. |

[Inspect the JSON comparison](examples/night-shift/comparison.json). Look at the difference between movement and failure. The mug marker changed on 27 frames, but only 25 exceeded the tolerance.

The checker reads your coordinates. It cannot infer depth or collisions from a film. A hidden contact may need another angle. [See a worked example and exit codes](GUIDE.md#know-when-to-leave-a-take-alone).

### Practice case: distinguish a release from a slipping grip

In [Star Switch](https://pawtelstudio.github.io/cue-to-move-3d/#star-switch), the fingertip is meant to leave the button after the press. Compare the intended contact interval with a longer one using the same public tracks:

```sh
python skills/cuetomove-3d-character-animation/scripts/check_contact.py examples/star-switch/press.csv --baseline examples/star-switch/slide.csv --start 56 --end 84 --tolerance 0.002 --normal 0 0 1 --json
python skills/cuetomove-3d-character-animation/scripts/check_contact.py examples/star-switch/press.csv --start 56 --end 90 --tolerance 0.002 --json
```

The first command returns PASS for 29 measured frames and FAIL for the sliding baseline (10 mm peak). The second returns FAIL, starting at frame 86, because it includes the intentional release. This is a useful check of the contact interval: do not treat every measured separation as an animation defect. Review the shot and choose the interval that matches the gesture. [Measurement details](examples/star-switch/comparison.json).

## Install

[Download the v04.1.1 skill ZIP](https://github.com/pawtelstudio/cue-to-move-3d/releases/download/v04.1.1/cuetomove-3d-character-animation-v04.1.1.zip) and extract it under `.agents/skills/` in your Codex project. Check that the result is `.agents/skills/cuetomove-3d-character-animation/SKILL.md`. The ZIP contains the skill, guides, scripts, metadata and its MIT license. The Blender scenes and example tracks are in this repository.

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

## Working in Blender

[Export your own contact points](GUIDE.md#check-your-own-blender-scene) · [Rebuild the scenes](GUIDE.md#rebuild-the-scenes) · [Run the tests](GUIDE.md#run-the-checks) · [Changes in v04.1.1](GUIDE.md#changes-in-v0411)

## About this project

**Challenge.** Correct an animation contact error without changing the rest of a gesture or losing the intended performance.

**My role.** I’m Agnieszka Pawtel, the creator of Pawtel Studio. I defined the animation and verification goals and review the measurements alongside the mug and button scenes.

**AI contribution.** I developed the agent skill and measurement workflow with AI assistance. The public checker uses supplied coordinates and deterministic Python checks, not a live AI service.

**Result and validation.** The corrected mug example passes the 97-frame test at a 2 mm tolerance. The original take fails on frames 58-82. This is a reproducible marker-distance comparison, not a guarantee of full physical contact or collision-free motion.

[Reproduce the comparison](#quick-start) or [review the measurement limits](GUIDE.md#know-when-to-leave-a-take-alone).

## License

The [MIT license](skills/cuetomove-3d-character-animation/LICENSE) covers the reusable skill. The tests, evaluation prompts, README text and measurement data are also MIT licensed. Mica, branding, media, Blender files and scene builders have [separate terms for local evaluation](LICENSE).

Agnieszka Pawtel · [Pawtel Studio](https://pawtelstudio.github.io/pawtelstudio/) · [The Fourth Note](https://pawtelstudio.github.io/the-fourth-note/) · [Contact on LinkedIn](https://www.linkedin.com/in/pawtel/)
