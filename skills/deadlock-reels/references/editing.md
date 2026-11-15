# Vertical montage

Create a JSON edit plan with absolute paths:

```json
{
  "ffmpeg": "F:/path/to/ffmpeg.exe",
  "output": "D:/DeadlockProjects/New_Reel_Project/delivery/Reel.mp4",
  "work": "D:/DeadlockProjects/New_Reel_Project/edit",
  "segments": [
    {"file": "F:/path/to/first.mp4", "start": 0.1, "duration": 6.0},
    {"file": "F:/path/to/second.mp4", "start": 1.0, "duration": 6.0}
  ],
  "transition": 0.18,
  "transitions": ["smoothleft"],
  "music": "F:/path/to/licensed-music.mp3",
  "music_start": 9.77,
  "game_volume": 0.60,
  "music_volume": 0.62,
  "gain_db": -2.8
}
```

```
python scripts/reel.py preview --plan <edit.json> --out <new-preview.jpg>
python scripts/reel.py assemble --plan <edit.json>
python scripts/reel.py verify --ffmpeg <ffmpeg.exe> --video <final.mp4>
```

Destinations use `-n`; use new outputs rather than silently accepting old renders. Defaults assume **2560×1440 source only**:

| Region | Source x,y,width,height | Destination |
|---|---|---|
| Gameplay | 948,160,664,1180 | 1080×1920 full canvas |
| Players | 430,0,1700,210 | 1080×134 at y=0 |
| Items | 20,1186,500,174 | 1080×376 at y=1544 |

Inspect a raw frame and preview. The validated HUD retains all 12 portraits and 6×2 item grid, excludes the replay timeline/spectator name and fills the canvas. New HUDs, resolutions, heroes or mods can require adjustment. Override `layout` in the JSON with a full filter graph from `[0:v]` to `[v]`. Finish with `setsar=1,format=yuv420p` to avoid subtle aspect distortion. Trim initial paused flashes; keep targets inside the crop.

Use short transitions and complete action payoffs, strongest opening first. Duration = sum(segment durations) − transition×(count−1). Adjust trims to musical accents; the script computes offsets, **not automatic beat detection**. Use camera-track timings rather than assuming tick and video clocks coincide.

## Native replay chat

When the story includes replay chat, preview one representative segment before applying the layout across the timeline. Use a single full-frame crop of the real replay showing the speaker portrait and messages together. For that segment remove the separate gameplay view, portrait strip, inventory strip and other composited HUD. Optional reactions go in empty space within that frame.

For an English version of Russian chat, keep the original bubbles and put plain translated text beside the matching line. Align translation through every scroll or bubble shift and keep it clear of the native words. Check the source speaker, what the visible action actually shows, and the full run of messages in the crop. Avoid presenting a dead or respawning speaker as the active gameplay POV.

For narrative edits, verify a genuine pause, its lead-in and what happens after resumption. Reject blocked or drifting camera moves after reviewing the full shot. Where the ending uses the game's Victory, keep the entire word large and centered through the final hold.

The bundled LGPL FFmpeg has h264_nvenc, curves, crop, overlay, xfade/acrossfade but lacks `eq` and libx264. Inspect capabilities on other installations. Script bounds CPU threads and runs below normal priority, but rendering still uses the GPU.

Music needs appropriate video/social rights. Keep source, artist, license URL/date and hash with the project. The validated production used Mixkit “Trap Electro Vibes” by Alejandro Magaña (A. M.), asset126; [license](https://mixkit.co/license/modal/musicFree/) and [source](https://mixkit.co/free-stock-music/electronic/). Recheck permissions before new distribution. Do not distribute the standalone track. If a download stalls, use bounded retries; Range downloads require matching 206 Content-Range, resource identity and lengths.

Listen and measure the actual final mix. Earlier production measured −14.1 LUFS/−2.9 dBTP; these are not guaranteed by the same volume settings on new clips. Deliver H.264 yuv420p + AAC stereo and faststart. Check 1080×1920, 60 FPS, SAR1:1, DAR9:16, requested duration, audible effects, no unintended text/borders/frozen frames, and full decode. Metadata/decode alone does not prove visual or listening quality.

## Encoder portability

The historical default is NVIDIA h264_nvenc. Set `"video_encoder": "libx264"` in the edit plan for CPU compositing without NVENC; thread limits remain in effect. This changes montage encoding only. record.py capture still uses h264_nvenc and needs a supported NVIDIA encoder, or a separately adapted capture path. CPU 1080×1920/60 encoding can be slow; preview first.
