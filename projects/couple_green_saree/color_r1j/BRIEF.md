# couple_green_saree r1j: brows = traced sculpt, finished clean (owner 2026-12-12)

Owner: "For couple trace the geometry and color as we do" (after seeing art | photo r1e/r1g | thin r1i).
= SCRIPT_REGISTRY row 80 decided: WHOLE sculpted brow plateau (PROVEN C1 + C5), finished to a clean edge.

## Inputs (read only)
- groom: color_r1h/work/groom_h1.npz (r1e groom + whole-pad brows, s_brows2), masks color_r1h/work/groom_masks.npz,
  groom_h1_eye.npy, groom_h1_frame.npy. Previous accepted groom: color_r1e/work/final/groom.npz.
- bride: color_r1h/work/bride_h1.npz (r1g bride + whole-pad brows), masks + bride_h1_eye/frame.npy.
  Previous accepted bride: color_r1g/work/final/bride.npz.
- art: approved/couple_green_saree_v2.png. Load/frames: color_r1d/r1d.py (load(path, who)), rv.py. r1h scripts:
  color_r1h/h_common.py, h1_brows.py, h2_renders.py, h3_undeclared.py. REPORT color_r1h/REPORT.md (measurements).
- Labels: 0 skin (Apricot #E6BAA8), 1 black, others as in the npz. Skin is APRICOT for every render.

## What is wrong with r1h (fix all)
1. Bride L brow: hook at the tail (tail curls down). Bride R: outer end blunt/heavy. Both: edge lumps.
2. Groom L brow (image right): lumpy top edge, knob above the frame.
3. Groom R brow (image left): inner end runs toward the nose bridge.
4. Groom: brow sits on the glasses frame (sculpt has no skin gap). Keep the frame's own outline exactly as in r1e
   (frame mask) - the brow must not change the frame shape; where the pad meets the frame top that is OK (sculpt).
5. Both: edges must follow the sculpted pad wall (crease at the pad's foot), then a smooth designed line where there is
   no crease (C1/C5): min-cut on the crease, then csmooth sigma 0.35-0.5, then hair_edge_score, face_trace --polish-only
   if it flags. Left and right brows of each person: same weight (compare areas/mean widths, report them).

## Method (reuse, do not reinvent; docs/PROVEN_METHODS.md rows C1, C5, C9, C10, T0, T10)
- Read first: docs/SCULPT_TRACE_METHOD.md, docs/PROVEN_METHODS.md, docs/SCRIPT_REGISTRY.md rows 33, 36, 56, 64.
- Scripts: projects/couple_gown_sherwani/color_r8/s_brows2.py (+ relief, hmap, r6) as r1h used it;
  projects/couple_gown_sherwani/color_r8/csmooth.py (+ r6.py); scripts/hair_edge_score.py;
  scripts/face_trace.py --polish-only; pipeline/conforming_cut.py; family color_r14/brow_trace.py (tail = ridge trace).
- T0: grey-clay sheet of all 4 brows first. T10: nothing outside the brow boxes may change (report mm2 changed outside;
  eyes, frame, hair, bindi, nath = 0). Protect masks for eyes + frame (C9).
- Model-specific code allowed (owner). Work ONLY in color_r1j/ (work/, renders/). Never touch color_r1*/ other
  folders, models/, renders/ (job-level). No Tripo/paid calls. No git commands at all.

## Deliver (renders only: NO export, NO gate --slice, NO READY - owner rule T5)
- color_r1j/work/groom_j.npz, bride_j.npz (same keys as input), protect masks.
- color_r1j/renders/: per brow close-up rows grey sculpt | r1h | r1j at yaw 0/+-35/+-60 and 35 deg above/below
  (>= 50 px/mm); both faces front next to the art crops; studio hero Apricot (color_r1h has the hero script path via
  color_r1i/studio or hero_r1f/studio.py).
- Checks: autocheck 0 undeclared, hair_edge_score OK, 0 open / 0 non-manifold edges, changed area outside brow boxes.
- color_r1j/REPORT.md: method, numbers before/after (length, mean/max width, area per brow vs art), what failed with
  numbers, PROVEN row table (done / not done + evidence).
- Time box ~45 min; checkpoint note in REPORT.md at 20 min. Heavy steps: `python scripts/f1/waitfor.py --ram 3` first.
Python: C:\Users\tejas\.venvs\e3d\Scripts\python.exe
