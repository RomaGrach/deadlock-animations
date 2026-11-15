# Saved DMX versus the live editor
File tools write NEW copies in project_root/MCP_Copies. File edits do not change an already open document. Reload the intended copy explicitly and confirm the actual current document before rendering. Native imports require owner and an open MCP_Copies document. Select ambiguous objects/channels by UUID.

Create a scene from a real compatible one-shot DMX template; the template retains its map. Changing a map path string does not prepare resources or make a different location valid. Check that the actual requested location is in frame.

Native wrappers cover model/hero import with skeleton, built-in Sequence, cameras, point lights and specific particles. Read schemas. A catalogue entry is not proof of import or render support. Animated light/FX values may come from channels rather than final attributes.

Keys use raw local DMX time. Compute nested shot timeframes, offsets and preroll for each scene. One old template started at raw 5 seconds; never assume that offset globally.

Prefer supported wrappers. background_execute_app_code runs short trusted Python in the owned application's Qt thread; it is not a general documented sfm/bpy API or a security sandbox. Inspect native/script_operations.py and the schema; long loops can freeze Qt. A Qt widget snapshot may omit the DirectX viewport and is not evidence of a rendered scene.
