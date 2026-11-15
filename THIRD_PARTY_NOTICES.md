# Third-party components

No Valve/Steam game or SDK binaries, VPK, scenes containing game resources, downloaded mocap, generated media or model weights are redistributed here. Obtain dependencies separately and keep their licenses/notices.

- Deadlock/Source 2/S2FM: Valve and relevant owners; this is an independent community workflow, no affiliation implied.
- Dolly: https://github.com/cravvnn/deadlock-dolly — external dependency, use its release license and integrity manifest.
- VirtualDesktop: https://github.com/MScholtes/VirtualDesktop — external helper, retain upstream notices.
- ValveResourceFormat: https://github.com/ValveResourceFormat/ValveResourceFormat — external decoder, retain upstream license.
- MoMask: https://github.com/EricGuo5513/momask-codes — external MIT code; checkpoints/data and dependencies have separate terms. Wrapper source is included, weights are not.
- Python/PySide2/shiboken2/MCP/FFmpeg: separate upstream licenses; no wheels or executables included.
- ToolSystem2_001 ABI reference: TVConstantine/S2FM_Mod_Pack, reshade/tool/rs_tool.cpp (BSD-3-Clause). Included bridge.c is the custom bridge implementation described in its source header, not the upstream tool binary. Preserve this provenance when building.
- CMU motion capture: https://mocap.cs.cmu.edu/ — recordings not included; preserve attribution/terms when using. Other datasets and paid motion packs are not automatically covered.

The repository owner's original code and skill documentation are licensed under MIT (see LICENSE). This grant does not relicense external dependencies, their source code or binaries, model weights, motion data, Valve assets or music. The automatic installer downloads components from the locked upstream URLs and keeps their own notices. Preserve the upstream terms when obtaining them.

The included assets/empty_scene.dmx.in is user-authored scene/shot/camera metadata derived from an empty editor project. It contains resource path strings, no embedded Valve models/textures/audio or private machine paths.
