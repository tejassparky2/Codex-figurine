# BAMBU LAB

Bambu Studio -- USE THE STANDARD 3MF HERE TOO.

Bambu Studio refuses project settings from a file it did not author:
it says 'The 3mf is not from Bambu Lab, load geometry data and color
data only', DISCARDS the filament palette written into the project,
and skips the colour-mapping dialog. paint_color codes then index
whatever spools happen to be loaded, so the model appears in the
wrong colours entirely.

The standard 3MF in this folder is the one to open: it triggers the
'Standard 3mf Import color' dialog, where you pick the number of
colours and map each to a filament. That dialog is what you want.

paint_color_advanced/ holds the Bambu project encoding for
completeness. It is only useful if the palette is already loaded in
the right slot order.

For reference, the project encoding is: the mesh lives in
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

