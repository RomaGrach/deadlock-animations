# Staging and camera work

1. Inspect the complete reference. Write the visible beats, actors, original time range, location, intended reaction and final outputs. Retain the full set of requested shots during a single-shot revision.
2. Block from above and from one readable shot camera. Mark route landmarks, doorways, floor levels, the actual prop instance and the direction of travel. Check feet and sitting contact from the side. Use a short moving preview before polishing. [Blender Studio animation](https://studio.blender.org/tools/artist-guide/shot-production/animation)
3. Give each camera a purpose. Use a wide shot for geography, a medium shot for the action and an insert or reaction when a detail drives the beat. Preserve screen direction across a chase or establish a new axis visibly. Move the camera when it reveals useful information. A dolly changes perspective, while a zoom changes the angle of view.
4. Assign the camera to the actual shot and verify its UUID. Use the configured aspect and horizontal FOV. Keep the accepted camera in a versioned scene. In POV, use the actual eye position and explicit look targets for the relevant beats. Check head/body clipping and turn lag. For spherical output, synchronize the face renders and inspect seams and crop in motion. Check the last frame before and first frame after each cut.
5. Compare the first rough cut with the reference events before a full export. Check each requested title, duration, render and audio source. Mix near and far dialogue against the intended listener, then review the actual sound.

## CPU framing check

Run from the skill directory. Pass the installed S2FM bridge folder and, for binary DMX, the Valve converter from the configured SDK.

```text
python scripts/camera_frame_audit.py scene.dmx audit.json --bridge PATH_TO_BRIDGE --converter PATH_TO_DMXCONVERT
```

Example audit input:

```json
{"camera":"Camera","rig":"Hero","size":[1080,1920],"horizontal_fov":65,
 "raw_times":[5,5.5,6],"targets":[{"model":"Hero","bone":"head"},
 {"model":"Hero","bone":"hand_L"},{"label":"door mark","point":[120,40,32]}]}
```

For an animated lens, pass one known FOV value per sampled time. The helper reports the first sample and count for each target and condition: behind the camera, outside the frame, or within the selected edge margin. Use one spec per shot and include only targets expected to be visible. This is a projection of saved rig points. Obstruction, skin, near clipping, depth of field and timing still need the short native shot. A proportion check in the preview also catches a technically in-frame character that is too small to read.
