# Automatic installation first

The repository now ships `setup.ps1` (Windows x64), `config/downloads.lock.json`, bridge/queue source and a clean scene template. From the repository run `./setup.ps1 -Features all -Agent none` when this plugin is already installed. For a plain clone choose `-Agent codex`, `claude` or `both`. Root defaults to F:/DeadlockAnimations when F: exists, otherwise a drive with space; override `-Root D:/DeadlockAnimations`. It must be outside OneDrive/Desktop/Documents. No preinstalled Python, compiler or FFmpeg is required.

The setup finds Steam libraries, downloads Python/FFmpeg/VRF/Dolly/TCC/optional MoMask and CSDK13, prepares a separate SDK from installed game resources, builds/registers the native bridge, installs Qt and creates the blank DMX template. It records actual paths in `<Root>/machine.local.json`, stage outcomes in `<Root>/setup-report.json`, and an installation locator in copied skill folders. It does not launch an engine or GPU model. Missing game access requires installing Deadlock in Steam; SDK offline rules need the Windows UAC prompt. Retry the same command to reuse verified downloads. Preserve unrelated installed skills and existing shared resource desk; pass `-ResourceDesk <existing-root>` if configured on this machine.

Use `run-mcp.ps1 -Root <Root> -Output <new-catalogue.json>` to list tools after setup; add `-CallsFile <workflow>` for the full single-connection lifecycle. For S2FM use `<Root>/projects/Deadlock_Empty_Template.dmx` as the initial template. A successful install/catalogue does not prove the first native render: qualify it with a short owned scene when actual creative work is requested.

The following legacy details describe the underlying workflow and troubleshooting, not extra manual steps to invent:

# Setup on another computer
Obtain the absolute machine configuration JSON and the accompanying deadlock-animations repository. Read docs/INSTALL_RU.md there. Install the compatible SDK separately; materialize the supplied runtime-src templates with scripts/materialize_runtime.py. This does not install the SDK or register native tools. Never interpret materialization as runtime qualification.

Windows x64; main Python 3.12 plus mcp==2.3.0; embedded Python 3.8 x64 with PySide2/shiboken2==5.15.2.1; compatible CSDK 13/S2FM, installed Deadlock resources, ValveResourceFormat CLI, FFmpeg/FFprobe, the compiled bridge and shared resource desk are required. Optional MoMask has a separate environment and checkpoints. Linux/macOS capture is not implemented by this package.

The source repository contains native bridge C/Python and queue source, no proprietary SDK, binary plugin, template DMX or model weights. Follow docs/INSTALL_RU.md for building/registering the bridge, SDK-scoped offline policy and a compatible template. The original host's guarded SDK is a custom installation; a Steam Deadlock executable alone does not supply S2FM tools. A new machine needs the staged qualification in docs/FIRST_RUN_RU.md.

doctor --mode s2fm is read-only and does not start MCP/GPU. Then use the runtime bridge Python: python -X utf8 <runtime_root>/s2fm-file-mcp/call.py --output <new-catalog.json>. This lists schemas without launching the editor. MCP loading remains explicit; no eager server registration is included.
