# Tool watch (owner 2026-12-10: "Look for any new official or opensouce python tools ... always stay updated")
Check this list at the start of each month; add what is new, with a one-line verdict. Don't adopt without a 30-min test.

| Date | Tool | What | Verdict |
|---|---|---|---|
| 2026-12-10 | Tripo Mesh Segmentation v2 (`v2.0-20260430`) | v1 retired 2026-12-01 | Use v2 only (`segment_paint_3mf.py --seg-model v2.0-20260430`); paid, owner OK each time |
| 2026-12-10 | PartField (NVIDIA, open source, ~10 s/model) | geometry part segmentation (garments, trims, buckles) | TESTED 2026-12-10 on the anime: SKIP. Only big regions (hair locks, face, torso, skirt, legs); trims, belt, collar, cuffs, brows, boot tops never separate (gold match 0.42 at 150 clusters). Install works: venv C:\Users\tejas\.venvs\partfield (py3.10, torch 2.4 cu124), 11 s features + 17 s clusters. Sheet: projects/anime_elf_staff/work/partfield/ |
| 2026-12-10 | SAMPart3D / SAMesh / P3-SAM / PartSAM | AI part segmentation | Slow (7-15 min) or research code; skip |
| 2026-12-10 | OrcaSlicer 2.4.2 / 2.5 RC; Snapmaker Orca 2.4.2 | no paint changes; Snapmaker 2.4.2 fixed CLI 3MF version-mismatch rejection | Keep Snapmaker Orca current |
| 2026-12-10 | Texture to Filament / Chroma 3MF (Blender add-ons) | texture -> paint_color 3MF | Same as our texture step, which is not the slow part; skip |
| 2026-12-10 | Meshy multi-color print API | hosted, paid | Skip (our export already does this) |
| 2026-12-17 | ADOPTED for the first body pass: SAM 3 (facebook/sam3, bf16, transformers) | text-named masks, multi-view lift | `scripts/auto/partmap.py`; 2.0 GB VRAM, 3 s per view; faces stay ours. SegviGen, GeoSAM2, PartLLM researched, not tried (24 GB GPU / licence) |
| 2026-12-10 | ALREADY USED: SAM 2.1 (C13, family r9 + Gemini sam2_lift.py) | multi-view lift | Reinstall torch and reuse; SAM 3 only as an upgrade test on the same scripts |
| 2026-12-10 | SAM 3 / 3.1 (Meta, facebookresearch/sam3, text-prompt segmentation) | masks from the APPROVED ART by words ("eyelash", "eyebrow", "gold trim", "buckle") -> automatic art-vs-render check (T9) and exact 2D feature shapes | TEST after PartField (same torch venv). Checkpoint needs a Hugging Face access request (owner accepts the SAM licence). 4 GB VRAM may be tight |
| 2026-12-10 | MeshLib (Python bindings) | fast decimate / remesh / boolean | Maybe: only if a mesh step is slow; our time is rounds |
| 2026-12-10 | CuMesh / TorchMesh / DiGeo (GPU mesh, torch) | GPU remesh / geodesics | Skip for now |
| 2026-12-10 | Bambu Studio Texture-to-Color (since 2.7.1; we have 2.9.2) | GUI: GLB/OBJ/FBX texture -> colour painting; 1-32 colours (clustering), Boundary Smoothness 0-10, Gap Area 0-5 % (merges small regions), filament matching / CMYKW mixing | TEXTURE ONLY (no clay/geometry), so faces get the same off-clay lashes as our texture step; GUI only (no CLI documented); Draco GLB unsupported (Tripo GLBs may be Draco). Use at most as a 5-min look at a new model's clothes blocks; not for faces. Owner link wiki.bambulab.com/en/software/bambu-studio/texture-to-color |
Main lesson stands: our time goes on rounds, not on tools (docs/PROVEN_METHODS.md T7-T9).

## Updating (owner 2026-12-10: "always update all tools we using to lastest versions")
1. Apps: `winget list --upgrade-available`, then `winget upgrade --id <id> --silent --accept-package-agreements`
   (BlenderFoundation.Blender, SoftFever.OrcaSlicer, Bambulab.Bambustudio, Git.Git, OpenJS.NodeJS.24).
   Snapmaker Orca is not in winget: compare `C:\Program Files\Snapmaker_Orca\snapmaker-orca.exe` with
   github.com/Snapmaker/OrcaSlicer/releases.
2. e3d venv: `pip freeze > backup.txt`; `pip install -U <outdated>`; run all 7 selftests; roll back only a package
   that breaks a selftest (`pip install pkg==old`) and log it here.
3. Never while a worker or gate uses that venv/app. Re-run `selftest_gate.py` after a slicer update.

| Date | Updated | Result |
|---|---|---|
| 2026-12-10 | Snapmaker Orca 2.4.2 (latest), Bambu Studio 2.9.2.65 (latest): no change. Blender 5.3.0->5.3.1, OrcaSlicer 2.4.2->2.5.3, Node 24.11->24.22 started. e3d pip: 37 packages upgraded (trimesh 5.2.4, scipy 1.18.1, pillow 13.0, matplotlib 3.11, reportlab 5.1, networkx 3.7 ...). Git still to do | 7/7 selftests PASS |
| 2026-12-10 | numpy | pip pulled 2.6.0rc1 (pre-release); cupy 14.2 + numba 0.68 need < 2.6 | PINNED numpy 2.5.5 (latest stable) |
| 2026-12-10 | manifold3d 4.0.0 | API break: ManifoldError raised instead of status(); offset(circular_segments=) -> quality=CircularQuality.for_divisions(n, 360); FillRule removed | ROLLED BACK to 3.5.5. parts.py + basekit.py made 4.x-ready (try/except, _round_q); FillRule still to port before upgrading |
| 2026-12-11 | Node 24.11 -> 26.15.0 LTS (nvm4w), npm 11.6 -> 12.2.3, Claude Code 2.1.341, vercel 69, forma-3d 0.4.6, official @railway/cli 5.80.5 (the npm `railway` 3.x is now an SDK without the `railway` command), ngrok 4.3.3 (5.0 beta and 4.3.3 exe both 'Exec format error' on this PC); pip 26.3.1 in e3d/3.12/3.13/3.15; e3d idna 3.22 (manifold3d stays 3.5.5, numpy 2.5.5); Python 3.12.10, Python 3.15.2 installed (py default; e3d stays 3.13: cupy-cuda13x + pymeshlab have no 3.15 wheels); winget: FFmpeg, yt-dlp, Deno, VC++ 2013/2015+, Teams, Outlook, Telegram, Termius, WinRAR, VS Build Tools, IDM, Burp, ADB. NOT updated: Git, 7-Zip (admin prompt cancelled, owner away), PuTTY, WSL (installer errors), MacroRecorder 3->5 (paid major, skipped). Backup `docs/pip_freeze_e3d_2026-12-11.txt`, log `docs/tool_update_2026-12-11.log` | 5/7 selftests PASS; selftest_gate 15/16 + selftest_fragile 30/32 FAIL on the slicer: OrcaSlicer 2.5.x packs presets into binary `<Vendor>.opc` (slice_cli: 'preset not found: machine/Snapmaker U1'); the Snapmaker fork slices G-code but segfaults on `--export-3mf`. Portable OrcaSlicer 2.4.2 put in `C:\Users\tejas\tools\OrcaSlicer-2.4.2-cli` for the gate; switching slice_cli to it WAITS for the owner's OK |
