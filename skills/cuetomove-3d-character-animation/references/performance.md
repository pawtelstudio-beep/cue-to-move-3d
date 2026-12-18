# From acting to delivery

## Find the acting choice

Write a verb and one change the audience should notice. A careful lift and a hurried grab can share the same endpoints. In the careful version the gaze may settle first, the grip may tighten and the wrist may briefly test the weight. In the hurried version check that the hand still has enough time to close. Let the reference decide.

| What to inspect | How to check it | Common correction |
| --- | --- | --- |
| Intent | Hide shading and watch the character's outline at the decision point. | Separate a hand from the torso in projection without breaking contact. |
| Gaze | Compare eyes, head and target right before the reach. | Move the first glance, keeping the approved face and camera. |
| Weight | Locate the support and follow hips, shoulders and balance through the transfer. | Shift the center of mass before unloading a foot. |
| Timing | Inspect the wrist, elbow and prop trajectories in world and camera views. | Smooth an unintended kink or hold. Keep purposeful pauses. |
| Reaction | Watch the next action at normal speed. | Offset secondary movement only where momentum or intent supports it. |

## Reference and identity

Record which approved view defines silhouette, features, colors, handedness and proportions. Look at front, profile and three-quarter views when an identity change is suspected. Check perspective and lens changes before editing the model. Distinguish an expression from a change in facial structure.

For a filmed gesture, align events in seconds. Use `(frame - first_frame) / fps` and each source's own frame rate. With variable frame rate, use presentation timestamps. Align first contact and release independently if the shot is retimed. Compare motion arcs, the pause under load and how the performer settles. Avoid transferring camera shake or stretching limbs to match pixels.

## Cuts, joins and loops

- For a cut, play both shots in sequence. Compare incoming and outgoing poses, screen direction, eyeline, prop owner, grip, support, momentum and sound cue. Preserve intentional changes of angle or time.
- For a continuous join, step through a few frames on either side. Check spacing and orientation for a one-frame jump, pause or reversal, especially after a constraint switch or retime.
- For a loop, watch at least two cycles at delivery speed. Compare the last two samples, the wrap to the first and the next step. Check position, direction and speed. For a traveling walk, account for the intended distance per cycle before judging the pose.
- Check for unintended duplicate endpoints. If frame 24 repeats frame 0 exactly to key a one-second cycle at 24 fps, export frames 0-23. Preserve an intentional hold.

## Compare revisions

1. Preserve the approved take. Name the variant and define the smallest interval and controls that may change. Include the neighbors of the interval when testing.
2. Compare the same camera, crop, frames and playback speed before and after. Match events when timing changes. Use a split view or aligned stills to reveal the change. Verify the intended improvement at its peak and both ends.
3. Check protected elements separately. Compare the character's silhouette and face, camera transform and lens, opposite limb, prop state, cuts and audio cues. Check frames outside the edit. A corrected grip can introduce an elbow pop or shift a planted foot.
4. For several takes, use the same criteria against one approved baseline. List the change, measurable difference, coverage gaps and visual regressions for each. Favor the smallest successful revision. Preserve the baseline if evidence is inconclusive.

A concise recommendation might read, "At frames 32-35 the heel stays still while the knee snaps forward. Adjust the knee target and keep the planted foot. Compare frames 30-37 and the next step."

## Protect selected Blender controls

Use the [snapshot tool](../scripts/check_preserved.py) from the skill folder on trusted copies. Choose the active cameras and the objects that must stay fixed. Include a tracked empty for an individual rig control if needed. Store snapshots locally with neutral names, as they contain the requested object names and their motion.

```sh
blender -b --factory-startup --disable-autoexec approved.blend --python-exit-code 1 --python scripts/check_preserved.py -- --objects Camera Support --start 0 --end 95 --save controls.json
blender -b --factory-startup --disable-autoexec edited.blend --python-exit-code 1 --python scripts/check_preserved.py -- --objects Camera Support --start 0 --end 95 --compare controls.json
```

Supply a fresh snapshot filename. Match the object names and frame interval across runs. The tool samples evaluated object transforms and frame timing. The default position tolerance is 0.000001 scene units.

Select the active cameras to compare camera changes, framing and the render region. When a render region is enabled, the check includes all four edges and the crop setting. Blender retains inactive bounds when the region is disabled. The checker ignores them.

Camera snapshots from v04 lack render region data. For those snapshots, run `--save` on the approved scene with a new filename before comparing. Keep the original snapshot. Earlier snapshots without cameras still work.

Inspect any flagged frames against the brief. Check deformed meshes, materials, shape keys, compositor crops, audio and the final pixels separately.

## Verify delivery

- For Blender delivery, reopen the saved copy in a fresh session. Check linked assets, active camera, frame range, frame rate, output paths and a representative rendered frame.
- For a movie, decode the export, check duration and frame count, and inspect motion at the actual delivery rate. Verify audio or intentional silence. Distinguish a successful reopen, a sample render and full playback. Mark skipped checks explicitly.
- For a public example, recreate it in a clean folder with original or cleared assets. Remove private media, metadata, local paths, caches and hidden project history. Keep source recordings outside the package.
