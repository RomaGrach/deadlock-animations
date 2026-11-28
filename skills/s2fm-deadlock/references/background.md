# Background lifecycle
The bridge owns a GPU editor on a separate NON-INPUT Win32 desktop. It is neither a headless engine nor isolation from personal files. No desktop input, focus changes or control of a visible user editor. Do not bypass the configured offline SDK checks.

owner must be the exact canonical UUID of the current chat/session. Use the host's session identity; if unavailable, establish one explicit UUID for this run and record it consistently, never borrow a historical owner. The worker obtains and renews its own resource-desk lease; MoMask submits its own queued command. Do not wrap either in a second GPU reservation. Expired leases continue reserving resources until actual cleanup is proven. Never release another chat's lease.

Keep one MCP connection alive for start/wait/open/edit/save/render/wait/finish/stop. An independent short call to background_start can strand a child Job Object; call.py refuses that use. --calls-file holds the whole workflow. background_render_scene is available for a completed scene; inspect its FPS/size contract rather than assuming it supports every export setting.

Save a checkpoint before interruption. Native Save As can retain an old current-document title; returned checkpoint path is not proof it became current. Explicitly reload before subsequent edits/rendering of that copy.

Wait for the expected image count and native render progress completion. Then finish_render verifies dimensions/frame count and full video decode. Errors trigger best-effort owned checkpoint/cleanup, but attempted cleanup is not proof. Confirm exact PID exited and lease released; on failure retain state/recovery evidence. Never kill processes by name.

For a quicker Reels export, set `frame_format` to `exr` and `progressive_samples` to `8`. The EXR sequence uses lossless RLE compression, and the MP4 stage converts its linear RGB to sRGB. The override sets depth of field and motion blur to eight samples each while retaining the scene's enabled effects. Omit the override to use scene sample counts. The default frame format is PNG, and render status reports `frame_count` for either format.

EXR frames take more disk space than PNG. Measure a representative shot when planning a long EXR sequence. Auto encoding uses NVIDIA NVENC when available and libx264 otherwise. Set `framerate` in `background_render_scene` or `background_finish_render` to match the saved scene's actual frame rate.

The package's `render-reel.ps1` launches the saved Reels `Fast` and `Full` profiles. Locate the package through `installation.local.json`. Pass the scene's saved frame rate and expected frame count. A `-PlanOnly` run prints the exact tool arguments.
