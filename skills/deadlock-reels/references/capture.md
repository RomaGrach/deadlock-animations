# Capture with Dolly

## Tools and compatibility

Use the configured 64-bit Python 3.12 executable, Dolly source and the portable Windows bundle from the **same release tag**. Check the release asset digest when available. If an older installation refuses a newer game build, use a separate official compatible release and rerun preflight. Keep the existing game files and compatibility manifest under Dolly's own verification.

Primary sources: [Dolly](https://github.com/cravvnn/deadlock-dolly), [releases](https://github.com/cravvnn/deadlock-dolly/releases), [VirtualDesktop](https://github.com/MScholtes/VirtualDesktop). The stored helper was compiled from `VirtualDesktop11-24H2.cs`. Verify compatibility after a Windows update.

The historical source configuration was verified with Dolly v0.7.22-beta and Deadlock build 6860. The portable archive's published SHA-256 was `ba23fe7ab38f3ee5909f1b095256538c97563dae7f3051f17c44707f8801de78`. Dolly's own checks must pass for each new game build.

`record.py` points `dolly.runtime.resource_root` to portable `_internal` and `application_root` to the bundle. It uses private APIs from the configured tag. Inspect the matching source when upgrading. Local numpy/scipy/PIL/protobuf were available. `soundfile==0.13.1` is in the configured task-local `python_deps`.

## Plan and record

Run a hidden, bounded subprocess `[bundle/_internal/native/bin/win64/DollyReplayIndex.exe, demo]`, capture stdout and save parsed JSON. ABI 1 has `total_ticks`, `players: [{id,name}]`, `kills: [{tick,killer,victim}]`. Verified replay rate was 64 ticks/s; check metadata for other sources.

```
python scripts/reel.py rank --index <index.json> --player <roster-id> --tick-rate 64 --out <candidates.json>
```

The shortlist contains overlapping kill clusters. Inspect camera occlusion, enemies and payoff. Player slots belong to a single replay. For a full-match POV review, cross-check the roster and event ticks against the [deadem Deadlock parser](https://github.com/Igor-Losev/deadem). The native index can omit events. Important ability-use packets can reveal casts that never appear as hero damage. Use game-rule pause flags and compare living pawn position, velocity and view angles to find separate inactivity candidates. Verify the candidate clips visually and preserve replay ticks independently of the on-screen game clock.

Job JSON uses absolute paths:

```json
{
  "demo": "F:/path/to/downloaded.dem",
  "output": "D:/DeadlockProjects/New_Reel_Project",
  "desktop": 5,
  "tick_rate": 64,
  "player": 9,
  "hide_replay_controls": true,
  "shots": [{"label": "opening", "start_tick": 1000, "end_tick": 1500}]
}
```

Slot/ticks above are examples. Override `player` per shot if needed. Use a new output folder; capture labels cannot overwrite existing files.
Use `hide_replay_controls: true` for ordinary footage. The recorder keeps `citadel_hud_visible 1`, sets `citadel_hide_replay_hud 1` and verifies both before starting the take. Inspect a representative frame to confirm the spectator panel and timeline are gone and the game HUD remains. Optional `"resolution": [1920, 1080]` is suitable for a full-width review cut. Keep the 2560×1440 default for the validated portrait crop in the editing reference.

Choose a verified living-pawn tick for the start of each follow take. When a selected segment begins around a death or respawn, adjust the lead-in using sampled life state. If there is no valid pawn yet, preserve the follow identity check and move the take to a valid tick.

```
python scripts/record.py --config <machine-config.json> --job <job.json>
python scripts/record.py --config <machine-config.json> --job <job.json> --record
```

Monitor the bounded execution to completion. Bare `python -i` with closed stdin exits and can strand the native heartbeat. An interactive alternative needs a real TTY plus explicit cleanup.

## Desktop and cleanup

Helper indexes are **zero-based**. `/List /GetCurrentDesktop` must show the target exists. `/GetDesktop:4 /MoveWindowHandle:<HWND> /GetDesktopFromWindowHandle:<HWND> /GetCurrentDesktop` must report `Window is on desktop number 4`. A nonzero exit code may encode successful selection; inspect stdout.

Start the new game minimized without activation. Windows may omit a hidden window from its virtual desktop collection. Match the owned PID's Deadlock window, keep it minimized while the shell registers it, and retry only that exact window within the startup bound. After verifying its desktop, show without activation, restore client geometry and check desktop placement again. Never `/Switch`, SendKeys or move the active window blindly. If COM returns E_ACCESSDENIED inside a restricted sandbox, use the normal platform approval flow.

Dolly owns its `-dev -insecure` replay process and temporarily mounts editing settings. Cleanup sends its `quit`, waits and calls `Controller.close()` in finally. Compare `gameinfo.gi` bytes/hash afterward. Preserve original backup/logs and report a restoration failure. Do not delete unfamiliar `citadel_dolly_*` data or kill unrelated processes.

## Native details and recovery

Validated capture: seek, follow player, `FollowSettings(distance=210, shoulder=10, height=15)`, enable HUD, capture a real pose and use two duplicate keys for the POV clock. Landscape source 2560×1440, 60 FPS, h264_nvenc, fixed_step=True, speed=1, camera_track=True; 40,000,000 is a supported bitrate in this tag.

`prepare_pov_recording` hides HUD. In `before_record`, call `_apply_replay_hud()` after preparation, then `audio.start_movie()`. Use `ClipAudioCapture(game_audio=True,reconstructed=False)` to avoid optional voice reconstruction downloads. Finish audio only on completed capture, cancel on failure. Retain project, audit, `shot.json` and camera track.

Track rows are `[frame,video_time,phase,x,y,z,pitch,yaw,roll,horizontal_fov,capture_time]`. Locate event video time by nearest `phase=(kill_tick-start_tick)/tick_rate`. `shot.json` clock_samples may stop at the first 256 samples; do not use them for late events.

For a Victory ending, identify when the game renders the banner and where it automatically unloads the replay. End the take with enough time for Dolly to stop and mux audio before the unload. If an overlong take leaves only video, use its camera track to choose a shorter end tick and verify the new take's audio and audit.

Shader preload can take minutes. If a batch stalls after startup, the recorder uses Dolly's documented manual replay load on the same verified session and retains identity and camera checks. A startup screen requiring acknowledgement is a distinct result. Stop and surface it. For a transient first netcon timeout, let the game settle and re-probe the camera before one retry. Use the personal resource desk for the bounded capture job where configured, and continue replay analysis or edit preparation while it waits.
