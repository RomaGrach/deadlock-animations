---
name: s2fm-deadlock
description: Build Deadlock scenes in S2FM through a local MCP, use heroes, mocap or optional local MoMask motion, bake rigs and effects, and validate background renders. Use for staged animation and dance Reels; use deadlock-reels for gameplay and replay capture.
---

# S2FM and Deadlock

## Automatic first-machine setup

Read `references/installation.local.json` if it exists: it points to this computer's installed config, repository and runtime. Otherwise locate the accompanying plugin repository and run its `setup.ps1` from Windows PowerShell. `setup.ps1 -Features all -Agent none` prepares dependencies for an already installed plugin; a source-clone user can choose `-Agent codex`, `claude` or `both`. Missing dependencies are downloaded from the locked upstream sources; do not invent installation commands or reuse old paths. Steam/Deadlock account access and Windows UAC remain interactive. Read [setup](references/setup.md) for the exact command and verification.

On a new computer read [setup](references/setup.md) first. Obtain the user's machine-config path and locate its runtime_root/s2fm-file-mcp. This skill needs the accompanying runtime source package and a compatible separately installed SDK; do not assume a tool exists because a past report named it. Read the current bridge schemas before choosing arguments.

Use a callable native MCP when available. Otherwise use the configured bridge Python and call.py; no --tool lists schemas, --calls-file keeps a compound lifecycle in one connection. Read actual results and errors.

- Use the background MCP for authoring without mouse/keyboard input, focus stealing or desktop switching. Do not control the user's editor. Original Steam files are read-only for S2FM; edit new scene copies.
- [Staging and cameras](references/staging-camera.md): match all reference events, block the set and route, validate framing before export.
- [Motion sources](references/motion-selection.md): choose game clips, capture or constrained generation, and convert Kimodo SOMA motion for S2FM.
- [Performance, props and review](references/performance.md): select the correct rig, build grips and faces, test handoffs and limit rerenders.
- [Scene files](references/scene.md): saved DMX versus the open document, native operations and raw timing.
- [Background lifecycle](references/background.md): owner UUID, shared resource queue, one connection, render completion and cleanup.
- [Workflow](references/workflow.md): build/import/checkpoint/reload/render in one session.
- [Rigging](references/rigging.md): real bind pose, retargeting, baked IK and effects.
- [Mocap](references/mocap.md): ready motion, optional MoMask, hands, accessories, cloth and reference choreography.
- [Verification](references/verification.md): technical evidence plus review of the actual motion.

Prefer existing captured motion or a validated generator to inventing full-body acting with a few arbitrary bone poses. Match the requested map/location, action, reference music and camera motion. Do not substitute another bar, random music or a vaguely similar dance and call it a reference match.

Status and schema inspection must not start a GPU application. Keep unused Blender, Unity, ComfyUI and generation backends off. A queued task, a response or a file is not a visually verified scene. If an operation is unsupported, report the exact missing dependency or implementation and a concrete next step.
