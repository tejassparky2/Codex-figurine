#!/usr/bin/env bash
# r3k: both bride eyes on the SCULPTED iris discs (owner on r3i: "Here iris still not good").  Renders only.
# Base: color_r3j/parts (neckline / hairline round); groom = r3j copy + the kurta spot / skin speck (k11).
cd "$(dirname "$0")/.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; K=color_r3k
"$PY" $K/tools/k0_trace.py color_r3i/parts/bride.npz bride $K/work/tr_b_r3i.pkl      # eye traces (clay only: r3i = r3j at the eyes)
"$PY" $K/tools/k3_probe.py $K/work/tr_b_r3i.pkl $K/work/p                            # clay + paint probes with mm grid and the fitted disc
bash $K/tools/k6_apply.sh color_r3j/parts/bride.npz                                  # k4_spec.py -> k4_eye_{l,r}.json -> beard_outline x 2
"$PY" color_r3j/tools/j8_fold.py $K/work/b_k2.npz $K/parts/bride.npz                    # r3j's label-only fold patch (281 mm2, 33 mm from the eyes)
"$PY" $K/tools/k11_streak.py color_r3j/parts/groom.npz $K/parts/bride.npz $K/parts/groom.npz   # kurta spot in her gold band -> brush_gold, skin speck -> brown
"$PY" -c "
import numpy as np
g=dict(np.load('$K/parts/groom.npz')); l=g['l'].copy(); l[g['brush_gold']]=6; g['l']=l; np.savez('$K/work/groom_render.npz', **g)"   # r2_renders reads no groom gold
"$PY" $K/tools/k10_view.py $K/parts/groom.npz $K/parts/bride.npz $K/renders/r3k_kurta_streak.jpg -0.5 -1.0 39.5 6
"$PY" $K/tools/k8_sheet.py $K/renders/r3k_eyes.jpg
"$PY" color_r3h/tools/h9_faces.py $K/parts/groom.npz $K/parts/bride.npz $K/renders/final
"$PY" color_r2/tools/r2_renders.py color_r1/work/bust_r1.npz parts $K/work/groom_render.npz $K/parts/bride.npz $K/renders/final
bash $K/gates.sh
