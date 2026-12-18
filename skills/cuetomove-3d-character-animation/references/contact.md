# Physical contact

## Decide what should touch

A finger can disappear behind its neighbor without changing shape. A hand and a handle can line up on screen while sitting centimeters apart. Separate three questions.

1. **Design.** Compare the same hand in a neutral view. Check thumb side, joint order and proportions against the approved design. A mechanical gripper can have fewer digits than a human hand.
2. **Visibility.** Follow each finger through the poses before, during and after contact. Mark it visible, partly visible, hidden or unresolved. Perspective and flexion can reverse apparent finger lengths. Keep a natural overlap if another view explains it. Do not spread fingers or change bone lengths just to expose every tip.
3. **Support.** Identify the surface receiving force. Check depth from a second view, the contact patch, the response of the object and the moment it regains independent motion.

### A key or button press

Track one pad and the moving cap. Mark first touch, downstroke, actuation, bottom, return and separation. Check that the cap stays on its guide, responds to the pad, stops at its travel limit and returns without pulling the fingertip along. The pad may continue upward after the cap stops.

During a fixed press, compare matching surface points only while they should coincide. Separately inspect the cap's travel relative to its housing and the timing of any light, sound or connected action against the intended trigger. Two stationary points can match perfectly while the button never moves.

### A lift

Check the gap before contact, the closing thumb, the moment the prop leaves its support and the release after landing. Inspect wrist alignment, forearm reach, nearby fingers, prop angle, and whether the rest of the body reacts to the load. When switching parents or constraints, preserve the prop's world transform at the switch and check for a one-frame jump.

### A foot plant

During flat support, compare a sole marker with a matching point attached to the floor or moving platform. Use a fresh marker and interval when weight rolls from heel to toe. Do not lock the entire foot across a pivot. Recheck knee direction, hip height, balance and stride after a correction.

## Validate a fixed contact

1. Choose matching surface landmarks for one interval. Attach each to its own moving part, such as a fingertip and a handle. Markers on parent assemblies can agree even when a child part moves independently. For a deforming surface, verify that the marker follows the evaluated skin.
2. Inspect each marker on the surface at first contact, peak movement and release. Repeat after changing geometry, constraints or rigging.
3. On a disposable copy at a known good frame, move one contact part independently by a known distance beyond tolerance. Confirm that its marker follows, the opposite marker holds and the check detects the displacement. Restore it, repeat on the other side and reproduce the original reading. If this fails, repair the measurement setup before judging the motion.

In a fixed grip, a pad can slide along the handle while the surfaces still touch. Inspect the offset along the surface and along its normal separately. The checker returns the distance between points. It cannot infer direction, pressure, penetration or the cause of the error. A pass covers one pair only. For intentional sliding or rolling, split the motion into fixed intervals or follow a separately defined moving target.

## Export from Blender

Place two named empties on the actual contact surfaces. From the skill folder, run the [exporter](../scripts/export_contact.py) on a trusted working copy with a fresh CSV path.

```sh
blender -b --disable-autoexec shot.blend --python-exit-code 1 --python scripts/export_contact.py -- --hand "Pad contact" --prop "Handle contact" --start 50 --end 146 --out contact.csv
```

The exporter samples evaluated world positions in Blender units and leaves the scene unsaved. Check scene scale before choosing tolerance. The exporter cannot verify marker placement.

## Check the data

Use the [checker](../scripts/check_contact.py) with Python 3.10+ and a UTF-8 CSV. Both endpoints are included. A movie alone supports visual review. Measuring it requires corresponding tracked points.

**3D** uses world positions. Specify a tolerance in the same units. For a scene measured in meters, `0.002` means 2 mm. Choose a value from the scale, action and measurement uncertainty.

The tolerance is inclusive. At a limit of 1.2 mm, offsets of 0.72 mm and 0.96 mm on two perpendicular axes pass because their combined distance is exactly 1.2 mm. The same rule applies to single takes and comparisons. A displayed number may be rounded. Inspect the original coordinates if a distance is close to the limit.

```csv
frame,hand_x,hand_y,hand_z,prop_x,prop_y,prop_z,visibility
50,0.589,0,0.052,0.589,0,0.052,tracked
```

**2D** uses pixels at the analyzed resolution. The default tolerance is 2 pixels. A pass describes projection only.

```csv
frame,hand_x,hand_y,prop_x,prop_y,visibility
12,411,253,411,253,visible
13,,,,,occluded
```

Use `visible` for a measured pair, `tracked` for known 3D coordinates even when hidden from camera, and `occluded` for unknown positions. Use unique nonnegative integer frame numbers. Keep unknown rows distinct from missing ones. Never invent hidden coordinates.

Enter finite decimal coordinates, tolerances and normal components with at most 512 characters per value. The checker compares squared distances exactly and rounds only for reporting. Values outside the supported numeric range produce `ERROR`.

```sh
python scripts/check_contact.py contact.csv --start 50 --end 146 --tolerance 0.002
python scripts/check_contact.py contact.csv --baseline previous.csv --start 50 --end 146 --tolerance 0.002 --json
```

| Exit | Result | Meaning |
| --- | --- | --- |
| 0 | PASS | Every requested frame was measured and within tolerance. |
| 1 | FAIL | At least one measured distance exceeded tolerance, even if other samples are unknown. |
| 2 | REVIEW | No measured violation, but at least one occluded or missing sample. |
| 3 | ERROR | Correct the command or data before interpreting the result. |

## Separate a slide from a gap

For a flat surface that translates without rotating, specify its known world-space normal. For a horizontal button moving along Z, run this from the skill folder.

```sh
python scripts/check_contact.py press.csv --start 56 --end 84 --tolerance 0.002 --normal 0 0 1 --json
```

In the JSON result, read `components.normal_peak` for the largest offset across the plane and `components.tangential_peak` for the largest offset along it. Each peak has its own frame. For example, a 10 mm sideways slide can have zero normal offset. Only total distance sets the verdict. Both components are unsigned. The normal alone cannot distinguish separation from penetration.

Do not pass a single normal for a rotating or curved contact unless it stays valid for the whole interval. Use separate intervals or transform both tracks into a proven common surface frame first.

## Compare and report

Pass the new track first and the earlier track with `--baseline`. Check the same header, frame origin and rate, units, coordinate system, and marker definitions. The CSV header alone cannot establish those conditions. For 2D comparisons match the camera, crop and resolution.

Use `--json` for structured output. Read the new track's status, coverage, first failure and peak. Locate affected frames in the inclusive failed, missing and occluded ranges. With a baseline, report newly failed and resolved intervals separately from lost or recovered measurements. Compare the hand and prop tracks individually to see which moved. A smaller peak can mask a new error elsewhere.

The exit code rates the new track. Review `comparison.comparable` and `lost_ranges` before claiming an improvement. Changed marker ranges describe coordinate changes, including rounding differences. The suggested `next_check` is a diagnostic step.

Show the first and worst measured errors with units, any unknown intervals, the likely cause if supported, the smallest fix and how to verify it. Check the original shot visually before and after the tested interval.
