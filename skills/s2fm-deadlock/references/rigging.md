# Rigging and baking
Inspect real skeleton UUIDs and VMDL bind pose first. Retarget two imported heroes in the same compatible shot/time system; preserve target bone positions/proportions. Automatic mapping covers only unambiguous core humanoid bones. For other cases use an explicit mapping. Real rest rotations and hierarchy are required; zero Euler angles do not replace bind pose.

bake_two_bone_ik supports a directly connected 3-bone chain, target and pole in the schema's world/model-parent space, sampled or constant. It clamps unreachable targets; it does not create live constraints, general joint limits or collision handling. Inspect intermediate bends and contacts.

bake_bone_follow attaches an accessory geometrically. Identify the skinned bone from weights (historical Abrams book: book_0, not book_fx). Use a fixed local offset and XYZW rotation for repeatable placement; a sampled offset between keys can change on rebake. Unsupported procedural channels and non-rigid scaling can be refused; do not disable those checks.

bind_particle_to_bone bakes a real particle control point into its parent's space. Not every VPCF uses the selected control point; verify the visual result near activation boundaries.

Order: import/Sequence → retarget → IK → accessory bone-follow → particle attachment → reload final copy → render. Recompute downstream baking after changing upstream animation, placement or rig. FK/SLERP checks do not evaluate cloth, skin or all engine operators.
