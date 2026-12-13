# couple_green_saree r1k: brows + eyes closer to the art (owner 2026-12-13)

Owner, after the r1j READY files: "Couple eyebrows and eyes not looking good".
Start sheets: color_r1k/renders/start_faces_vs_art.jpg (art | groom r1j | bride r1j), start_faces_yaw.jpg.

## What is wrong (coordinator's read, art = approved/couple_green_saree_v2.png)
1. Brows, BOTH people: thick, dark "sausage" blobs (r1j painted the WHOLE sculpted plateau). Art: thin, tapered,
   arched brows. Groom: art brows are thin lines just above the frame top, mostly hidden by it.
2. Groom eyes: whites too big and wide-open, staring; art = calm eyes, little white showing, lids cover more.
3. Bride eyes: heavy black lash with a flick/wing and big whites; art = almond eyes, thin lash line, no wing,
   iris with white both sides (her r1g design: rounder almond, iris ~0.45 W, thin lash curving down, no flick).
4. Also check: small gold specks on the groom's white collar next to the necklace (hero render) - fix if real leaks.

## Target
- Brows ~60-75 % of the current width (memory reduce-a-little-not-literal: never the art's raw thinness; the bust
  precedent projects/seated_sweatshirt_mala/color_r1g = "reduce the eyebrows so it looks like art", owner chose that
  one). Keep the brow ON the sculpt: the thin band follows the plateau's ridge/centre line, tapered toward the tail,
  head slightly fuller; the rest of the pad becomes skin. Same weight left/right (report areas). Smooth edges (C5).
- Eyes: semi-real (PROVEN C3, RULES 4.10): iris clipped by the lids, no catchlight; less white; thin upper lash
  (no wing), groom lids lower. Same gaze both eyes. Offer the eye change as its own variant if unsure.

## HARD CONSTRAINT: labels only
The owner rule: colour-only fixes patch the READY 3MF in place. So change ONLY the per-face labels of
color_r1j/ready/final/{groom,bride}.npz (keys v, f, l, cap). Same v and f arrays, no re-triangulation, no new faces.
Measure the face-triangle size first (report median edge mm in the face region); if it is too coarse for a clean
0.15 mm edge, STOP and report instead of re-meshing.

## Method / reuse
Read docs/PROVEN_METHODS.md (C3, C5, C9, T0, T10), docs/SCRIPT_REGISTRY.md, color_r1j/REPORT.md, color_r1g/REPORT.md,
projects/seated_sweatshirt_mala/color_r1g/ (brow reduce code). Render with color_r1/rv.py (Look, shot, mode lit/grey);
groom into the bride frame with color_r1j/ready/groom_to_bride_frame.json (V @ R.T + t) only for joint views.
Model-specific code allowed. Protect: glasses frame, hair, bindi, nath, jewellery = 0 changed faces (report).

## Rules
Work ONLY in color_r1k/ (work/, renders/). Never modify other folders, models/, renders/ (job level), READY files.
No Tripo/paid calls, no git, no export, no slicing. Heavy steps: python scripts/f1/waitfor.py --ram 3 first.
Python: C:\Users\tejas\.venvs\e3d\Scripts\python.exe. Time box ~45 min; checkpoint line in REPORT.md at 20 min.

## Deliver
- color_r1k/work/groom_k.npz, bride_k.npz (same v, f, cap as input; new l).
- color_r1k/renders/: k_faces_vs_art.jpg (art crop | r1j | r1k, both people, front, >= 50 px/mm),
  k_faces_yaw.jpg (yaw 0/+-30 per face, grey clay | r1k), studio hero: hero_r1f/studio_gold.py
  (blender "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b -P ... -- npz labels.npy palette.json out.png;
  palette color_r1j/studio/pal_apricot_gold.json; the couple npz/labels layout as in color_r1j/studio/).
- color_r1k/REPORT.md: per brow length / mean width / area before -> after, eye white area before -> after, faces
  changed outside brow+eye boxes (must be 0), triangle size, PROVEN row table (done / not done + evidence).
