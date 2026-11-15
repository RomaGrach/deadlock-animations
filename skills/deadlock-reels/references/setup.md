# Automatic installation first

The repository now ships `setup.ps1` (Windows x64), `config/downloads.lock.json`, bridge/queue source and a clean scene template. From the repository run `./setup.ps1 -Features all -Agent none` when this plugin is already installed. For a plain clone choose `-Agent codex`, `claude` or `both`. Root defaults to F:/DeadlockAnimations when F: exists, otherwise a drive with space; override `-Root D:/DeadlockAnimations`. It must be outside OneDrive/Desktop/Documents. No preinstalled Python, compiler or FFmpeg is required.

The setup finds Steam libraries, downloads Python/FFmpeg/VRF/Dolly/TCC/optional MoMask and CSDK13, prepares a separate SDK from installed game resources, builds/registers the native bridge, installs Qt and creates the blank DMX template. It records actual paths in `<Root>/machine.local.json`, stage outcomes in `<Root>/setup-report.json`, and an installation locator in copied skill folders. It does not launch an engine or GPU model. Missing game access requires installing Deadlock in Steam; SDK offline rules need the Windows UAC prompt. Retry the same command to reuse verified downloads. Preserve unrelated installed skills and existing shared resource desk; pass `-ResourceDesk <existing-root>` if configured on this machine.

Use `run-mcp.ps1 -Root <Root> -Output <new-catalogue.json>` to list tools after setup; add `-CallsFile <workflow>` for the full single-connection lifecycle. For S2FM use `<Root>/projects/Deadlock_Empty_Template.dmx` as the initial template. A successful install/catalogue does not prove the first native render: qualify it with a short owned scene when actual creative work is requested.

The following legacy details describe the underlying workflow and troubleshooting, not extra manual steps to invent:

# New-machine setup
This skill includes scripts/record.py and scripts/reel.py. It does not include Dolly binaries or the game. Pass --config with an actual absolute machine JSON path. Required recorder keys: source, bundle, game, virtual_desktop, python_deps. Detailed package installation: docs/INSTALL_RU.md in the downloaded deadlock-animations repository; if installed standalone, locate that repository first.

Use Windows x64, Python 3.12, Steam/Deadlock, matching Dolly source and portable tag, compatible VirtualDesktop helper, FFmpeg/FFprobe and the release's Python dependencies (including soundfile 0.13.1 for the historical adapter). The supplied adapter uses v0.7.22-beta private APIs. New Dolly releases are not drop-in upgrades. Never add a new game hash to pretend compatibility.

Run repository scripts/doctor.py --config <absolute-json> --mode replay; this only checks local files and versions. Then run the recorder without --record to perform actual Dolly preflight, then capture one short representative shot. Hardware, mod/HUD layout, shader preparation and game build must be rechecked. Source and bundle hashes should be recorded against upstream release provenance.

Use one shared resource queue for heavy capture; exact owner UUID, real argv/cwd, credible RAM/commit/VRAM estimates. Do not start a second GPU job beside S2FM/MoMask. An inactive virtual desktop still consumes resources. Keep the process alive through cleanup and verify gameinfo restoration. Never move the user's game or change monitor resolution.
