# New-machine setup
This skill includes scripts/record.py and scripts/reel.py. It does not include Dolly binaries or the game. Pass --config with an actual absolute machine JSON path. Required recorder keys: source, bundle, game, virtual_desktop, python_deps. Detailed package installation: docs/INSTALL_RU.md in the downloaded deadlock-animations repository; if installed standalone, locate that repository first.

Use Windows x64, Python 3.12, Steam/Deadlock, matching Dolly source and portable tag, compatible VirtualDesktop helper, FFmpeg/FFprobe and the release's Python dependencies (including soundfile 0.13.1 for the historical adapter). The supplied adapter uses v0.7.22-beta private APIs. New Dolly releases are not drop-in upgrades. Never add a new game hash to pretend compatibility.

Run repository scripts/doctor.py --config <absolute-json> --mode replay; this only checks local files and versions. Then run the recorder without --record to perform actual Dolly preflight, then capture one short representative shot. Hardware, mod/HUD layout, shader preparation and game build must be rechecked. Source and bundle hashes should be recorded against upstream release provenance.

Use one shared resource queue for heavy capture; exact owner UUID, real argv/cwd, credible RAM/commit/VRAM estimates. Do not start a second GPU job beside S2FM/MoMask. An inactive virtual desktop still consumes resources. Keep the process alive through cleanup and verify gameinfo restoration. Never move the user's game or change monitor resolution.
