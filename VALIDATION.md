# Validation — 2026-11-16

Passed on the source Windows host:

- Both skills passed the bundled skill-creator frontmatter/name validator.
- Package validator: exactly two skills, manifests/JSON, relative Markdown links, template SHA-256, relocated Python syntax; native Python sources also parsed as Python 3.8.
- Nine unit tests: Codex/Claude installation, no-overwrite, dry-run, missing configuration, full source relocation, existing Unicode shared queue, unsafe paths, doctor failure/no process launch, replay roster and encoder selection.
- 47 runtime source templates materialized into a fresh scratch directory. SDK/Steam and the active source bridge were not modified.
- Materialized MCP server imported using the existing MCP 2.3.0 environment. A real stdio client obtained 74 tools with input schemas; no editor, model or GPU task was started.
- Synthetic CPU montage: two short generated test-pattern clips, transition, synthetic tone mix, preview and full decode; 66 frames, 64×96, 60 FPS, SAR 1:1, H.264/yuv420p and AAC stereo 48 kHz, 1.10 seconds. This tests the montage path, not production resolution performance or Deadlock visuals.

Sandboxed asyncio/stdio and GitHub calls initially stalled/failed; rerunning the read-only catalog and GitHub identity check outside those restrictions succeeded. These were environment restrictions, not a replacement compatibility guarantee.

Not established by this release:

- Fresh-machine native DLL build, SDK installation, tool registration, offline policy or game-resource compatibility.
- A clean installation end-to-end S2FM render, current-build Dolly capture, MoMask installation/generation, or full imports through both agents' plugin UIs.
- Zero lag, minimum hardware requirements, support for every hero/cloth/material/particle, or exact reference dance reproduction.

Use docs/FIRST_RUN_RU.md to qualify those stages on the destination machine. Historical render reports are context, not results of these package checks.
