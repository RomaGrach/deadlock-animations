---
name: deadlock-reels
description: Make Deadlock Reels, Shorts, replay cinematics and hero POV review cuts from local demos using Dolly, background capture on Windows and FFmpeg.
---

# Deadlock Reels

Produce a finished MP4 from a local `.dem`, using Dolly's verified controller and native fixed-step capture. Steam and a compatible installed Deadlock are needed during capture; editing existing footage needs neither game nor Dolly running. This skill orchestrates tools; it is not a standalone renderer or a new MCP server.

## Defaults for a finished reel

- 30–40 seconds, 1080×1920, 60 FPS. Gameplay fills the vertical frame. Crop the center and relocate genuine HUD crops: all player portraits above, current items below. Inspect framing before the full edit.
- Hide replay-only fields in the source capture, including the timeline and spectator name and stats. Preserve the ordinary game HUD. Check a fight and a scoped or wide shot at the intended aspect before batch editing.
- No added nickname, match ID, title cards or blurred filler. Preserve existing game mods.
- All added captions and spoken meme lines should be English. For meme edits, first identify the actual action and payoff: fleeing enemy, chase, successive kills, failed escape. Use recognizable memes redrawn with the actual Deadlock character and costume, using game frames/portraits as references. Keep the recognizable meme gesture and meaning; remove unrelated people, branding and backgrounds.
- Keep gameplay continuous. Prefer small transparent character reactions in a free corner, with smooth entry and exit, readable grouped captions and complete short voice phrases. Do not cover targets, the reticle, kill payoffs or HUD. Fullscreen meme cutaways need a later explicit request: the user rejected them as disruptive. Hamster item icons are not a request for hamster reactions or arbitrary mascots. Select restrained transitions for movement and readability; avoid extreme zooms that become blank frames.
- Verify the exact hero and anatomy using the current Deadlock Wiki character/gallery references and actual game frames or a local game model before generation. Never guess a similar character. If reference images are blocked, say so and use an available genuine source. For Wraith specifically, two natural arms remain in pockets and an additional articulated wooden mechanical pair gestures. Check the visible fingers and eliminate extra digits; do not apply Wraith anatomy to other heroes.
- Use an energetic fragmovie or meme track with a steady level under audible game effects. Layer short dialogue and effects over it at intelligible levels. Avoid pronounced ducking or dropping the music on inserts. Use short transitions around musical accents, a strong opening and complete action payoffs. End on the actual recorded Victory when requested, retaining the complete word in portrait framing. Extending the reel slightly is allowed to preserve continuity. Kill counts propose candidates; visual inspection decides the edit.
- Record on a configured separate virtual desktop, without switching desktops, activating windows or sending desktop input. Job desktop numbers are one-based; helper indexes are zero-based. Store large data on a configured drive with sufficient space.
- These are defaults; respect later explicit choices.

## Choose the cut

- A review cut for the user to select clips is a separate stage. Keep the requested player's replay POV throughout and order clips by match time. Keep a stable clip number and match/replay time for each clip in a separate chapter list. Preserve the native frame, ordinary game HUD and game audio for selection unless the user asks for final framing or a mix.
- Scan the full replay before cutting. Use hero identity, damage/abilities, movement and game-state data alongside kills and deaths. Look for missed shots under pressure, close escapes, unusual positioning, attempts that end in death and actions around objectives. A high damage hit or prolonged stillness is a candidate until footage shows its context. Preserve the setup and outcome, and combine overlapping windows.
- When showing inactivity, distinguish a server pause, respawn and an alive player standing still. Check camera direction, movement and context before labeling AFK. Leave enough normal-speed footage to establish what happened, then speed up the idle middle where useful. Duration follows the worthwhile material and the user's requested range.

When the user requests full AFK coverage, count disconnects as AFK and merge overlapping idle and offline intervals so the timer does not double-count. Keep continuous source coverage from the beginning to the end of each interval, including deaths while offline. Speed up uneventful stretches while making the disconnect, combat and return legible. Audit coverage against the replay ticks; a badge or a counter alone is not coverage.

For event-by-event reactions, make a cue list before generation and assign a different original image to every cue when requested. Check the final number of unique images against the cue list and verify each full hold in frames, including cues near edit boundaries. If the user requests kill-sized inserts across categories, use the same large composition for misses, AFK and disconnects, keep the counters readable, and preview a representative clip for each category.

## Automatic first-machine setup

Read `references/installation.local.json` if it exists: it points to this computer's installed config, repository and runtime. Otherwise locate the accompanying plugin repository and run its `setup.ps1` from Windows PowerShell. `setup.ps1 -Features all -Agent none` prepares dependencies for an already installed plugin; a source-clone user can choose `-Agent codex`, `claude` or `both`. Missing dependencies are downloaded from the locked upstream sources; do not invent installation commands or reuse old paths. Steam/Deadlock account access and Windows UAC remain interactive. Read [setup](references/setup.md) for the exact command and verification.

## Portable setup

Read [references/setup.md](references/setup.md) first on a new machine. Use the absolute config path supplied by the user, never old local paths. The recorder is pinned to Dolly v0.7.22-beta private APIs; a different release needs adapter validation. For staged animation use s2fm-deadlock.

## Work

1. Locate the downloaded demo locally. If only a match ID is supplied, check the configured game's `citadel/replays` folder. A match ID alone does not download a demo. If missing, ask for the local demo or let the user download it in game. Sending Steam/account identifiers to an external match API requires specific authorization; this skill does not grant it.
2. Read [references/capture.md](references/capture.md) before capture and the user-supplied machine configuration for the installation. Check paths, current game compatibility and DLL verification. Past success does not establish compatibility after an update.
3. Index with the bundle's `DollyReplayIndex.exe` in a hidden subprocess. Inspect the roster and select a player from context or user input, not a hardcoded slot. `scripts/reel.py rank` proposes kill clusters. Record representative moments, inspect contacts, then expand selection as needed.
4. Run `scripts/record.py --config <machine-json> --job <job-json>`. Without `--record` it performs compatibility preflight only; with it, a bounded capture batch. Job schema is in the capture reference. Keep the process alive through cleanup. No Computer Use is needed.
5. Read [references/editing.md](references/editing.md), inspect raw HUD geometry and create an edit JSON. `scripts/reel.py preview` checks the portrait crop; `scripts/reel.py assemble` makes the montage. Use music with appropriate video/social rights and retain provenance. Do not distribute a standalone raw track in the skill or delivery.
6. Inspect every shot/transition, listen to the mix, decode the full MP4 and verify actual duration, dimensions, FPS and aspect. Read Dolly's capture audit and camera-track timing. Review native chat across message changes when included, and distinguish measured audio levels from actual listening in the delivery notes. Deliver an absolute-path video embed and link, with any verification limits.

## Operational boundaries

- Preserve Dolly's compatibility, ownership, camera and replay identity checks. Do not patch a new game hash into supported builds or bypass a denied action.
- Never attach capture to a live match. Dolly needs its own replay process. If another game is open, explain the separate session requirement rather than killing it.
- Verify the **owned PID's exact window** on the requested desktop before showing it. On placement failure stop that launch; leave the user's desktop unchanged. Rendering still consumes GPU/CPU and cannot promise zero performance impact.
- Cleanup only the process launched by this job, using Dolly's normal quit/restoration. Verify `gameinfo.gi` restoration and retain recovery data on failure. Leave Steam, other processes and other chats' applications alone.
- This uses Dolly + Python + FFmpeg + a virtual desktop helper. It requires no Blender, ComfyUI, Unity, generation backend or permanent helper service.
