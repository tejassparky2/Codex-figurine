# BAMBU LAB

Bambu Studio.

These are Bambu PROJECT files: the mesh lives in
3D/Objects/object_1.model, the build items in 3D/3dmodel.model, and the
colour is a per-triangle paint_color attribute with the filament
palette in Metadata/project_settings.config.

paint_color is Bambu's own encoding. PrusaSlicer and OrcaSlicer use
slic3rpe:mmu_segmentation instead; Orca reads both, but cross-loading a
Bambu project into an Orca fork is where colours are reported lost.
If Snapmaker shows no colour, use the file in snapmaker_u1/ -- that is
the whole reason these are separated.

trimesh cannot follow the p:path reference into the external object
file, so verify_3mf.py reports its independent check as INCONCLUSIVE
here. That is expected and is not a fault in the file (EXP-028).

