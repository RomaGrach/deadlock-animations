# Motion sources and retargeting

| Need | Start with | Verify |
| --- | --- | --- |
| Recognizable movement on the game map | Native start, run/walk loop, turn and stop. Resolve the displayed hero name to the packaged ID, identify the exact sequence and sample it in S2FM. Inspect embedded sequences or AnimGraph 2 clip resources with [Source 2 Viewer](https://s2v.app/ValveResourceFormat/guides/format-support) when needed. | Facing, armed/unarmed silhouette, timing, root travel and support-foot contact. An entry in a graph is only a lead. |
| A specific dance or performance | The original capture or licensed motion of that performance. Try calibrated video mocap for new footage, or a short markerless probe when the subject is clearly visible. | Align beats, check feet and clean up occluded contacts, fingers and props. [FreeMoCap](https://github.com/freemocap/freemocap) · [Rokoko Vision](https://support.rokoko.com/hc/en-us/articles/28312013117841-How-to-Get-Started-With-Rokoko-Vision) |
| A new move or an authored route | Use the optional MoMask workflow for a short general body sketch. Consider Kimodo SOMA if the root path, endpoint or sparse key poses matter. | Compare one short generated variant with an existing clip. Check path and contacts after retargeting. |
| Interactive transitions between poses | Evaluate MotionBricks SOMA for chained inbetweening and authored Smart Primitives, or ARDY for interactive path control. Maya MotionMaker is an alternative when the work already lives in Maya. | Confirm the exporter, license, hardware and target-rig workflow in a small pilot. [MotionBricks](https://github.com/NVlabs/motionbricks) · [ARDY](https://research.nvidia.com/labs/sil/projects/ardy/) · [MotionMaker](https://help.autodesk.com/cloudhelp/2027/ENU/Maya-MotionMaker/files/GUID-c306e1fe-b180-49d0-b999-e1350e4ffb46.html) |

## Optional Kimodo workflow

The included CPU helper prepares constraints and imports the SOMA interchange format. Install Kimodo separately if the shot needs it. Follow the vendor's access and environment instructions. The official text encoder requires gated model access. NVIDIA documents a CPU encoder option for systems with limited GPU memory. [Installation](https://research.nvidia.com/labs/sil/projects/kimodo/docs/getting_started/installation.html) · [CLI](https://research.nvidia.com/labs/sil/projects/kimodo/docs/user_guide/cli.html)

From the skill directory, prepare a route with coordinates relative to the scene's own origin and scale:

```json
{"frame_count":120,"meters_per_unit":0.0254,"forward_xy":[1,0],"waypoints":[
  {"frame":0,"xy":[100,200]},{"frame":60,"xy":[180,200]},{"frame":119,"xy":[205,250]}
]}
```

Use the factor shown only when the input units are inches. The helper moves the first mark to the canonical origin and converts game XY to facing-relative Kimodo XZ. The example uses 120 frames at the SOMA rate of 30 Hz. The path describes the ground plane. For stairs and obstacles, check heights and foot placement in the scene.

```text
python scripts/kimodo_s2fm.py route route.json constraints.json
kimodo_gen "A person jogs around a corner and slows to a stop." --model Kimodo-SOMA-RP-v1.2 --duration 4 --seed 17 --constraints constraints.json --bvh --bvh_standard_tpose --output jog
python scripts/kimodo_s2fm.py check-route route.json errors.json --motion-npz jog.npz
python scripts/kimodo_s2fm.py soma-bvh jog.bvh motion.json --standard-tpose
```

The NPZ check uses NumPy and reports errors in meters at the authored marks. The BVH helper uses the declared Euler order, retains the first motion frame, converts centimeters to meters and accounts for the SOMA export's absolute Hips translation. Use it with a standard T-pose export. [Constraints](https://research.nvidia.com/labs/sil/projects/kimodo/docs/user_guide/constraints.html) · [Output formats](https://research.nvidia.com/labs/sil/projects/kimodo/docs/user_guide/output_formats.html)

Put the normalized JSON in the runtime's configured motion source directory. Pass an explicit source-to-target mapping to `import_skeletal_motion`. For SOMA, map Hips to the pelvis, LeftLeg to the upper leg and LeftShin to the lower leg, with the equivalent right-side mapping. Match the remaining bones by hierarchy. Use `reset_unmapped=false` to preserve unrelated tracks during a targeted edit. The importer's scaled root mode uses the leg-length ratio. Verify the route again after placement, particularly when the scene already has root motion. Refine contacts, fingers and acting on the destination rig.
