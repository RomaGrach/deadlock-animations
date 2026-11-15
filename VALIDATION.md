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


## Automatic bootstrap 0.2.0

- Eighteen unit tests pass: original package checks plus verified cache reuse, tampered download rejection, safe atomic unpacking, Steam-library discovery, SDK resource-copy isolation, idempotent tool registration and retained backups.
- setup.ps1 parsed and its PlanOnly mode ran without downloads/writes.
- Real tooling bootstrap ran in a fresh separate F: test directory: pinned uv downloaded/verified; managed Python 3.12.8 installed; setup venv and gdown/py7zr imported successfully. Existing Python and agent skills were unchanged.
- Managed Python 3.8.20 and 3.10.16 installed successfully; pinned PySide2/shiboken2 installed for 3.8 and QtCore imported (Qt 5.15.2), without windows/editor/GPU.
- TinyCC rebuilt the bridge into a 7168-byte x64 PE with required exports. DLL was inspected, not loaded. Its first sandboxed invocation was denied by Windows image relocation constraints; the same scratch build outside those constraints passed.
- The included model-free template passed Valve DMX text→binary→text round-trip. No game models are present.
- Official source archive digests and upstream release digests were fixed in downloads.lock.json. CSDK's maintainers publish no independent checksum; its first-download hash policy is explicitly distinguished.

Full all-features installation on a genuinely clean machine, CSDK Google Drive availability/quota, current Steam-build assets, elevated WFP setup, complete MoMask environment/weights installation and the first native render are **not certified by these checks**. The installer records incomplete stages and the skills require a short runtime test before creative production. CI additionally runs the small tooling bootstrap on Windows.
