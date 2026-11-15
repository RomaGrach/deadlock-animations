# One connection, staged validation
1. Read schemas and inspect local scene/template, hero resources, shots and raw-time ranges without launching GPU.
2. Prepare a new template copy in MCP_Copies. Start owned worker and wait for verified readiness/desktop ownership in the same connection.
3. Load the copy and confirm actual map/document. Import model plus native Sequence or validated mocap. Set root placement, camera, point light and selected particle.
4. Save a new checkpoint; perform file edits using stable IDs. Explicitly reload the resulting copy. Changes on disk do not update the open scene.
5. Render 1–2 seconds or the smallest representative movement; inspect shoulders, hands, feet, skin, props, light, FX and camera. Fix specific defects before extending.
6. Render the requested whole interval; wait, finish, decode, inspect all shots and motion. Stop only the owned worker and verify release.

CLI: <bridge-python> -X utf8 <runtime_root>/s2fm-file-mcp/call.py --calls-file <absolute-workflow.json> --timeout 900 --output <new-results.json>.
Workflow is an array of {id, name, arguments}; arguments may contain {"$ref":"prior_id.path.0.name"}. Read the current schema instead of replaying old argument lists. Examples are conceptual until filled with real scene IDs and paths. A new GPU workflow needs the resource budget before launch.

For lights/particles compare actual frames before/after. A returned element ID proves creation, not visibility. Match source camera/timing with an explicit shot plan. Small scene fixes call for a representative test, not repeated full-length renders.
