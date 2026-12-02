# Handoff — couple regen v2 (read this first in a new session)

State on 2026-11-17:
- Delivered (pending the groom's eyes): `output/couple_regen_150mm.3mf`. Verified watertight, 1 body, 6 filaments. Turnaround and views PNGs are in `output/`; the hero render may still be running into `output/couple_regen_hero.png`.
- The full pipeline and the deviations are in `README.md`. The scripts are in `join/` and run in that order.

## Groom's eyes, update 2026-11-17
- The user asked to paint the groom's lashes like the bride's, slightly lighter. That is done with `join/paint_lashes.py 0.46 2.1 5.8`; the shipped file includes it.
- A Tripo retry is only needed if the user still asks for one.

## Earlier note: groom's eyes
The user says the current groom (`models/groom_v7_h30.glb`) reads as OPEN-eyed. They want it **regenerated in Tripo**, not painted ("paint won't fix geometry").
- Tripo **H3.1** opens the eyes almost every time (8/8). **H3.0** sculpts closed lids, but sometimes paints open eyes on the texture (v4, v8).
- The inputs are `tripo_v3/groom/{front,left,back,right}.png`: Tripo Studio, Multi-view, model H3.0, Geometry & Texture, about 35 credits. The balance was about 56 on 2026-11-17.
- The v8 free retry (task 8d66204e-…, started 2026-11-16 ~23:36) was never downloaded; check it in Tripo Studio Assets first, since it is free.
- Record every task id in `tripo_jobs.json` before anything else (never lose a paid id).
- Accept a groom only if BOTH the clay render (`join/eyecheck.py`) and the texture show closed lids, AND the user agrees.

## Swapping in a new groom
1. Run `join/prep_glb.py` on the new GLB, then `join/eyecheck.py`.
2. `join/place.py groom <npz> -90 <suffix>`, then `assemble.py`, `repair.py`, `orient.py`. Re-check `overlap_x.py` (the groom shift was +2.6 mm in X).
3. Run `cut_bride_hands.py 52` → `union.py _c` → open pinches by 20 µm (see README) → `measure.py` → re-check the groom tone table in `color.py` → `tidy_low.py` → `paint_lashes.py 0.46 2.1 5.8` (re-check its seed fit on the new texture).
4. Export, then `verify_3mf.py` + `render_3mf.py`, then `barista/sheet.py` (turnaround) and `barista/hero.py`.

## Rules
- Never `git add -A`. The GitHub repo is PUBLIC; do not push `projects/` (client likeness).
- Never write `.env`. Never enter passwords. Tripo/ChatGPT are used through the already signed-in Chrome.
