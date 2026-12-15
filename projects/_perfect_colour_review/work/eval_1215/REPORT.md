# eval_1215: last night's perfect-colour tools scored on kurta (r1, r2) and Krishna (r1d, r1e). Saved by the coordinator ~19:15. Commit e188496.
Copies only (no live job touched, no shared script edited); selftest_spec 35/35 before and after. Score table, circle table and
sheets: CHECKPOINT.txt, gates/, sheets/ (start with sheets/cs_b1_circles.jpg).
Verdicts:
1 clay_snap CHECK mode (--dry --findings, one box per feature): ON by default, report only, for skin|hair walls (temple, sideburn,
  fringe) and skin|cloth (hand in pocket). Found all 3 kurta r1 circles in 2-8 s (6.1+5.0 / 7.7 / 8.8 mm2), each ~0 after the
  approved r2 fixes. Blind to designed features (eyes, beard shape) and bead colours (Krishna 0/5).
2 clay_snap FIX mode: only for temple/sideburn hair walls, hand-in-pocket, jewellery against hair (Krishna crown gold|black on valley
  49 -> 91 %). NEVER on brows (kurta r2: brow tip left skin, step in the lower edge; uncoloured 0 -> 0.52, off-crease 1.05 -> 4.98)
  and not on fringe lock tips (the art decides; the fringe notch grew).
3 edge_cut: keep as used (texture stair-step edges, kurta finish_r1.sh); no visible gain on designed edges; bump_gate rough share is
  not a fair judge of cut edges (.481 -> .501 with no visible change).
4 face_features with refine + clay_snap on: OFF for fix runs. Krishna: 35 mm2 face / 119 mm2 outside, mesh 1.86 -> 4.26 M, 190 s,
  3.3 GB; green chunk on the feather gold rim, 2 neck beads black, serrated hair-lock edges, R brow inner end squared, +1 strand run.
5 face_art_check: OFF as a gate; review picture only for beard/moustache shape (Krishna 55 mm2 black-where-art-is-skin round the mouth,
  mixed with 92 mm2 false skin-vs-gold flags; blind above the face outline).
6 clay_vote: OFF (kurta 0.06 mm2; Krishna 7.3 mm2 with serrated edges; face_features --parts wall covers it).
Open: face_features fix-only path should limit clay_snap to the changed area (shared-script change, not made). Eval folder 898 MB;
disk 5.6 GB free (99 % full); nothing deleted (owner rule: ask before cleanup).
