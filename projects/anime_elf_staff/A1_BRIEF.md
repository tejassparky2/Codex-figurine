# anime_elf_staff A1: intake + pause plan + STRENGTH geometry (one piece, 150 mm) — URGENT

Read first: `PLAN.md` (this folder), `JOB.yaml`, `docs/PROVEN_METHODS.md` (rows F1-F6, P1-P3, S1-S3), `docs/SCRIPT_REGISTRY.md`,
`docs/FRAGILE_PARTS.md`. Owner: "make sure all overhangs are strong enough to survive support removals and shipping";
"staff try to print together and make it strongest so it won't break"; 150 mm; Matte Beige skin.
Input: `models/elf_staff_h35.glb` (Tripo H3.5, 1,999,228 tris, 63.9 MB ORIGINAL download; never overwrite it).
TIME BOX 45 min, checkpoint message to "main" at ~20 min. No colouring this round (A2), no export/slice/READY, no git.

## Steps
1. Intake: weld + open-edge count (memory: GLB often already watertight; skip convert), `fig.py measure`, scale so
   overall height incl. staff = 150 mm (decide with the measure whether 150 means figure or figure+staff: the art's
   staff top is above the head; use OVERALL bounding height = 150 mm and report the figure-only height). Reduce to
   ~1.0-1.5 M faces only if tools need it (F1).
2. Fragile audit on the raw scaled mesh at the -45 deg tilt: thin sections (< 1.9 mm² or < 1.5 mm thick), free spans
   (staff above/below the hands, ribbon, crescent, twin tails, ear tips, fingers, cape edges, boot heels). Table with
   mm numbers + a marked render.
3. Strengthen (one piece; keep the look):
   - Staff: replace Tripo's rod with designed geometry: straight rod 4.5 mm diameter along the fitted axis from the
     bottom tip to the crescent; fuse it through both fists (boolean union, fingers wrap it); crescent re-thickened to a
     >= 3 mm section; orb kept, joined to the crescent with >= 3 mm neck; bottom tip rounded.
   - Ribbon: fused flat against the rod along its length, >= 1.5 mm thick, no free tail (or tails merged onto the rod).
   - Twin tails: if they hang free, join them to the cape/back with a hidden bridge at the back, tips >= 2 mm.
   - Ears: tips >= 1.9 mm² section.
   - Anything else the audit flags. Boolean/union: reuse a proven tool (registry; e.g. manifold3d if installed, or
     the voxel/SDF union used on glasses `fuse70.py`); result must be 1 body, watertight, 0 non-manifold.
   - Keep the Tripo texture on unchanged faces (we colour from it in A2): store per-face parent ids / texture-sampled
     rgb for the original faces, and a `kind` field marking designed faces (staff rod, ribbon, bridges).
4. Pause plan at -45 deg (P1): colours skin (Matte Beige), silver (hair), white, gold, black, red. Count colours per
   height with the minimising planner (`pause_plan.assign_heads_min_pauses`, `count_stops`). If > 2 stops at -45,
   report the plan straight AND options (merge tiny red gems into gold, etc.). Do not choose for the owner.
5. Fragile gate (`scripts/fragile_gate.py` or `fig.py gate --fragile --slice` path you can run on a mesh with supports
   at the tilt) on the strengthened mesh if it can run without colour; else report the section/thickness check numbers.

## Output
`work/strong_a1.npz` (v, f, parent, kind, rgb), before/after renders (front, side, back, 3/4; staff close-ups), the
fragile table before/after, the pause plan. Reply with the report text + PROVEN row table.
