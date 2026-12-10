# Tool watch (owner 2026-12-10: "Look for any new official or opensouce python tools ... always stay updated")
Check this list at the start of each month; add what is new, with a one-line verdict. Don't adopt without a 30-min test.

| Date | Tool | What | Verdict |
|---|---|---|---|
| 2026-12-10 | Tripo Mesh Segmentation v2 (`v2.0-20260430`) | v1 retired 2026-12-01 | Use v2 only (`segment_paint_3mf.py --seg-model v2.0-20260430`); paid, owner OK each time |
| 2026-12-10 | PartField (NVIDIA, open source, ~10 s/model) | geometry part segmentation (garments, trims, buckles) | Worth ONE 30-min test on the anime: could replace per-job boxes for big parts. Not for lashes (too small) |
| 2026-12-10 | SAMPart3D / SAMesh / P3-SAM / PartSAM | AI part segmentation | Slow (7-15 min) or research code; skip |
| 2026-12-10 | OrcaSlicer 2.4.2 / 2.5 RC; Snapmaker Orca 2.4.2 | no paint changes; Snapmaker 2.4.2 fixed CLI 3MF version-mismatch rejection | Keep Snapmaker Orca current |
| 2026-12-10 | Texture to Filament / Chroma 3MF (Blender add-ons) | texture -> paint_color 3MF | Same as our texture step, which is not the slow part; skip |
| 2026-12-10 | Meshy multi-color print API | hosted, paid | Skip (our export already does this) |
Main lesson stands: our time goes on rounds, not on tools (docs/PROVEN_METHODS.md T7-T9).
