# seated_sweatshirt_mala colour round r1: REPORT (2026-12-09, worker Opus xhigh, ~68 min)

Renders only. No export, READY file, tilt_project or slicing. 4 colours, 0 stops, 0 mm² hand-paint.

## Files
- Model `color_r1/final_r1.npz` (v, f, l, parent, protect) + `final_r1_protect.npy`, `final_r1.json`; plan `plan.json`.
- Scripts in run order: s0_clean, s1_label, plan_check, s2_mala, s3_split, s4_face, s5_edges, s6_cleanup, s7_final,
  s8_renders, s9_checks (shared `job.py`, helpers `tools/`). Reports in `work/` (s4.json, edges.json, cleanup.json,
  clean.autocheck.json, checks.json, checks/hair_edge.json, checks/fragile/fragile.json).
- Renders `renders/`: r1_hero, r1_turnaround (crops the shoulders), r1_art_vs_model, r1_face_vs_art, r1_face (yaw 0,
  +-35, +-60, +-90, 180, +-35 pitch), r1_eyes, r1_mala; internal_design_{eyes,brows,moustache}.

## Numbers
- Clean: 4,638-face speck dropped; Bambu QEC 2e-4: 1,997,432 -> 1,095,296 faces (Hausdorff p99 0.005, max 0.21 mm;
  median edge 0.225 mm = P3 at 130 mm; default level 650k / 0.297 mm rejected). Base cut 0.4 mm: contact 30.5 -> 86.3 %.
  1,094,004 faces, 0 open edges, 1 body, 112.67 x 89.55 x 130.00 mm.
- Plan (P1, before colouring): turn -90..90 x tilt 0/-15/-30/-45 = 0 stops everywhere. Chosen turn 0, tilt -45 (141.1 mm).
  Heads: 1 Pure White 0-83.7/112-115.3/117.8-120.8; 2 Red 50.2-82.4/125.8-129.3; 3 Matte Beige 60.9-129.6; 4 Black 64.4-141.1.
- Mala (C6): 59 beads sphere-fit (r median 1.82, 1.61-2.01; rms 0.098) + 59 string capsules -> one red piece 1,713 mm².
- Eyes (C3): sculpt eyeball-sphere fit (rms 0.048/0.055), widths 7.22/7.08; one mirrored almond 7.15 mm, opening 1.72;
  iris r 1.00 (0.58 x opening), centred, 2.58 mm white each side; lash 0.42 square ends; no catchlight.
- Brows 35.9 mm² (texture brow + relief); moustache 57.2 mm² (lips by Lab a* 31-38 vs skin b* 45-49), closed across the
  philtrum; bindi flat disc r 2.01 mm, 12.7 mm², from the art dot (760.5, 336.2) r 14.8 px via the two irises.
- csmooth max deviation: skin/black 0.279 (sigma 0.4), skin/white 0.254, skin/red 0.207, white/red 0.200 (sigma 0.3).
- colour_cleanup: 28 patches, 2.1 mm².
- Final: 1,169,918 faces, 0 open / 0 non-manifold, 1 body. Filaments #B79A77 #0E0E10 #F1ECE1 #BB1E10.
  skin 5,724 mm² 13.6 %, black 10,583 25.2 %, white 23,948 57.1 %, red 1,726 4.1 %.

## Checks
- Islands < 0.5 mm² (unprotected): skin 5, others 0. Red = 2 pieces (mala, bindi).
- autocheck (report only): 116 findings, 2 >= 0.5 mm² (skin->white strand at the neck by the mala (-5.7,-15.1,52.3);
  skin->black strand at the side of the head (-18.1,-8.9,92.2)). Mala zone 55 (collar rib between beads and neck),
  eyes 34 (25 skin->black islands, 0.24 mm²), face 8, head 15, body 4.
- hair_edge_score WARN: hairline 0.095, brows 0.112, moustache 0.226, ears 0.157 rad/mm, 0 notches; eye_lash 7 notches
  (+2 slivers, 2 specks); nape 6 notches > 0.15 mm.
- view_sawtooth NOT RUN (negative yaw parsed as an option; fix `--views=...`).
- Fragile gate, mala at -45, no slice: PASS (13 thin features, 100 % joined, min section >= 12 mm²).

## Faults not fixed (worker told to stop and report)
1. Eyes: polygonal iris outline, white spikes under the right iris, white slivers between lash and iris top. Cause: 1 mm
   iris spans 4-5 triangles of 0.225 mm; faces labelled at their centre. Fix: decal_refine.refine() 2 levels in the eye
   windows, label faces by the mean vertex field.
2. Turnaround tiles 560 px wide crop the shoulders: re-render ~1000 px.
3. view_sawtooth argument bug.
4. Nape hair/sweatshirt edge: 6 notches; csmooth found 0 black/white chains.

## Differences from the art
- Iris 28 % of the eye width (art ~44 %; 0.58 rule kept, bigger printed as a flat-topped block on the teal bust); black
  not brown; gaze reads sideways from the bust front (12 deg off the face).
- Brows and moustache black not dark brown, and thicker than the art (they follow the sculpt); moustache droops lower.
- Lips skin (C4). Matte Beige preview darker than the v5 art skin. Pores/wrinkles are in the Tripo sculpt.
- Neckline rib edge from texture + csmooth, not traced to the rib crease.

## PROVEN rows
P1 done; P2 done; P3 done; C1 partly (neck rib not traced); C2 n/a; C3 done with fault 1; C4 done; C5 partly (lash/nape
WARN, --polish-only not run); C6 done; C7 partly; C8 done; C9 done (18,764 faces); C10 not done (no export); S1-S2 n/a;
S3 done (not sliced); F1 planned; F2-F6 not done (no print files before approval); T1 T4 T5 done; B1 partly (no fig.py
gate/fixtures); B2 partly (turnaround crop); B3 done; B4 not done (bug).
