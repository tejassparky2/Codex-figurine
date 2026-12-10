# anime_elf_staff A2d report (Opus xhigh, ~35 min): additive strength solids (figure untouched)
Tools work/tools/a2d_build.py, a2d_prune.py, a2d_renders.py -> work/a2d_add.npz (v f l item; 9 closed items) +
a2d_add.json. Test union with figure_a2b: 0 open edges, +174 mm3; manifold decompose leaves a 0-volume 26-face pocket
(drop bodies with |vol| < 0.01).
- Hair tips (gate #1 #2 #4 #14 #17 #18 #20): tapered offset shells (+0.55 mm at the weak point -> -0.2 mm inset at
  2.8 mm, marching cubes 0.1 mm): 0.9-1.8 -> >= 3.5 mm² (e.g. tail tip #2 0.64/1.34 -> 2.91/4.13 at 0.5/1 mm). COST:
  tips ~0.5 mm blunter, faint collar where the shell starts (renders/a2d_items.png). #9 #15 #16 fine.
- Ears: no change needed (7.5 / 7.1 mm² at 2 mm from the tip, measured across the ear axis).
- Cape edge / skirt hem: inside cone offset to 1.5 mm, garment labels only (without the limit it put blobs on hair):
  skirt median 1.18 -> 1.45; cape edge share < 1.2 mm 51 -> 36 %. Gate still FAILs both on FREE SPAN (cape 51.5 -> 43,
  skirt 41 -> 30 mm), which thickness cannot fix (needs ribs/bridges).
- Tail back bridges: not needed (tails are body-thick, 100 % joined; only tips were thin).
