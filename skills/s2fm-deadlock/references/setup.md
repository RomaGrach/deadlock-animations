# Setup on another computer
Obtain the absolute machine configuration JSON and the accompanying deadlock-animations repository. Read docs/INSTALL_RU.md there. Install the compatible SDK separately; materialize the supplied runtime-src templates with scripts/materialize_runtime.py. This does not install the SDK or register native tools. Never interpret materialization as runtime qualification.

Windows x64; main Python 3.12 plus mcp==2.3.0; embedded Python 3.8 x64 with PySide2/shiboken2==5.15.2.1; compatible CSDK 13/S2FM, installed Deadlock resources, ValveResourceFormat CLI, FFmpeg/FFprobe, the compiled bridge and shared resource desk are required. Optional MoMask has a separate environment and checkpoints. Linux/macOS capture is not implemented by this package.

The source repository contains native bridge C/Python and queue source, no proprietary SDK, binary plugin, template DMX or model weights. Follow docs/INSTALL_RU.md for building/registering the bridge, SDK-scoped offline policy and a compatible template. The original host's guarded SDK is a custom installation; a Steam Deadlock executable alone does not supply S2FM tools. A new machine needs the staged qualification in docs/FIRST_RUN_RU.md.

doctor --mode s2fm is read-only and does not start MCP/GPU. Then use the runtime bridge Python: python -X utf8 <runtime_root>/s2fm-file-mcp/call.py --output <new-catalog.json>. This lists schemas without launching the editor. MCP loading remains explicit; no eager server registration is included.
