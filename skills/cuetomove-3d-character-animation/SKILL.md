---
name: cuetomove-3d-character-animation
license: MIT
description: Plan, animate, review or repair 3D character motion in Blender or another available 3D tool. Use for acting, hand gestures, grip drift, button presses, foot sliding, walk cycles, motion references, shot continuity or contact tracks. Skip standalone captioning, cuts, typography, still styling and unrelated modeling.
---

# CueToMove 3D

Make the action readable and the contact believable. Work from the latest approved take. Keep design, performance and camera changes separate.

Use Python 3.10+ for the optional CSV checks. Use Blender for the bundled scene exporter and revision checks. Rendering requires an available 3D tool.

## 1. Set the motion brief

Recover the brief from the request and available files. Ask only about gaps that would change the result.

- **Intent.** Identify the action, emotion and one change the audience should notice.
- **Look and technique.** Honor the requested style, tool and method. Inspect the character, rig, footage, scene scale and available tools. Reuse an existing rig where possible. For a new character, establish distinctive proportions and movement limits.
- **Timing and framing.** Confirm duration, frame rate, frame origin, camera, crop and any loop or sound cues. State consequential assumptions.
- **Delivery.** Distinguish a shot plan, an animation, a review and a revision. Identify the requested output and what must stay fixed. For a review, leave the take untouched. For animation, use an available 3D tool and return the resulting work. If rendering is unavailable, state the limitation and label any plan, code or preview accurately.

## 2. Block the acting

Choose a few consequential moments. Start with a readable resting pose and identify the first cue, commitment, peak effort, release and recovery. Let the performance dictate the spacing. Two or three distinct poses can be enough for a short gesture.

Watch from the delivery camera. Inspect silhouettes for the shape of the action and use a shaded view for expression and small contacts. Check a side or three-quarter view when projected overlap could hide a depth error. Keep diagnostic cameras out of the final cut.

When a reference is available, mark corresponding events in the source and shot. Compare their order, relative durations and direction. Record mirroring and the character's own left and right. Adapt movement to the character's reach, mass and anatomy.

## 3. Test the difficult interval first

- Use [Physical contact](references/contact.md) for fingers, handles, buttons, typing, supports, foot plants or contact measurements. Identify when the surfaces should meet, stay together, slide or separate. Validate marker attachment before trusting a numerical result.
- Use [Performance and continuity](references/performance.md) for weight, facial acting, cuts, loops, before-and-after checks or handoff. For Blender revisions, snapshot protected controls before editing a copy.
- Include the approach, the action and enough follow-through to see its cause and effect. For a new shot, play a rough version at delivery speed before investing in detail. Recheck the critical motion frame by frame and in context.

## 4. Decide whether to change anything

| Observation | Decision |
| --- | --- |
| The motion reads naturally and other views explain the overlap | Keep the pose and describe the evidence. A hidden fingertip alone does not justify changing anatomy. |
| A specific problem can be located in time and space | Identify the smallest responsible control. For a requested revision, change it on a copy and compare the affected interval and its boundaries. |
| Critical evidence is missing or ambiguous | Identify the uncertainty and seek the smallest useful additional view or measurement. Preserve the current take. |

Report measurements separately from visual judgment. Matching two points cannot establish full mesh clearance or a convincing performance.

## 5. Compare and deliver

Compare the revision with the approved take at matching frames, camera and speed. Check unrelated motion, character design, framing, cuts and audio for unintended changes. Recheck the join or loop at delivery speed. Keep source recordings, likenesses and private project history out of public examples.

Give the file or decision, critical frames with their origin and rate, evidence, and the smallest proposed or completed fix. Distinguish what was planned, changed, rendered, played back and measured. Note unresolved limitations. For a review only, stop after the findings and recommendation.
