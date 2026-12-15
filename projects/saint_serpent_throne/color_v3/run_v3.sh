#!/usr/bin/env bash
# saint v3 colour round (r5 renders) - the chain as run 2026-12-15 (cwd color_v3/work, python = e3d venv).
# Scripts = work/ r1-r4 copies, paths and numbers changed only (see each file's v3 comments); NEW: s2a_serp.py.
set -e; cd "$(dirname "$0")/work"; PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe
$PY s0_load.py                       # GLB 036cc7d2 -> raw.npz at 150 mm (1,991,112 faces, watertight)
$PY s1_seed.py 30                    # texture prototypes -> lab_seed.npy
$PY s2a_serp.py 1.0 0.5              # NEW v3: serpent|saint surface seeds by 2-label min-cut (stripes + rims to the serpent)
$PY s2_split.py 8.0                  # Voronoi split from those seeds: part_{saint,serpent,pot,base}.npz (base = z 0..8 slab)
$PY ../../../../scripts/qa/glue_fit.py part_saint.npz part_serpent.npz part_pot.npz --names saint,serpent,pot --pairs --slide --json glue_v2.json
$PY s3_label.py serpent pot base saint   # per-part graph cut, allowed colours per part (brown only z < 28 on the saint)
$PY s4_cleanup.py saint serpent      # shared colour_cleanup + autocheck (report only)
$PY s7_fix.py                        # shadow skin below z 45, small islands, thumb
# $PY r2_eyes.py fix_saint.npz r5e_saint.npz --outer --groove 1.2   # FAILED on the v3 sculpt (no rim crescents) -> texture eyes kept
# $PY r3_lap.py ...                                                   # FAILED here (skin grew into the orange border) -> dropped
$PY r4_smooth.py fix_saint.npz r5m_saint.npz 0.6 face 0.25          # v3 face mode + lap 0.6
$PY r3_flat.py r5in_base.npz r5m_saint.npz r5in_serpent.npz r5in_pot.npz r5 --names base,saint,serpent,pot   # r5in_* = clean/lab + cap
cp r5_saint.npz r5pre_saint.npz
$PY ../../../../scripts/auto/edge_cut.py r5pre_saint.npz r5ec2_saint.npz --zone=-12,12,-20,2,106,138 --sigma 0.5 --drift 0.5 --band 0.9 \
    --pairs white:skin,black:white,orange:skin --palette "skin=#8D4931,orange=#F9A800,red=#BB1D11,white=#F4F4F2,black=#141416,gold=#D4AF37,brown=#4C2C21" --no-protect
# (cap carried by parent) ; cp r5ec2_saint.npz r5_saint.npz
$PY s5_plan.py r5                    # stops at -45 and 0 per plate + the one-piece option
$PY r5_renders.py r5 saint,serpent,pot,base "[0,-10.3,115.6]" "[2,-14.3,58.1]"
$PY v3_undercut.py part_saint.npz part_serpent.npz
