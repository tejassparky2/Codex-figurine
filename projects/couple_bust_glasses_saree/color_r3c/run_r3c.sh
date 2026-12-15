#!/usr/bin/env bash
# couple_bust_glasses_saree r3c: ONLY the four eyes, PROVEN semi-real eye (PROVEN_METHODS C3, RULES 4.10), from r3b.
# Owner refused the r3 eyes ("Bust eye not good see how our previous semi realstic eyes look like").  Renders only.
set -euo pipefail
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
J=projects/couple_bust_glasses_saree; C=$J/color_r3c; T=$C/tools; W=$C/work; FR=$J/color_r1/work/frames.json
EX=$J/color_r3/work/groom_frame_d.npy        # glasses frame: hidden in the design raster, never repainted
TOPC=0.2 LASH=0.45 "$PY" $T/c1_eyes.py $J/color_r3b/parts/groom.npz $FR groom $W/g_c3.npz --exclude $EX   # OPEN=clay
LASH=0.45 OPEN=hull WIN=1.3 "$PY" $T/c1_eyes.py $J/color_r3b/parts/bride.npz $FR bride $W/b_c3.npz          # + LOWFIT
"$PY" $J/color_r3/tools/t2b_holes.py $W/g_c3.npz $FR groom $W/g_c4.npz --exclude $EX   # 1-face white holes in the iris
"$PY" $J/color_r3/tools/t2b_holes.py $W/b_c3.npz $FR bride $W/b_c4.npz
"$PY" -c "
import numpy as np
g=np.load('$W/g_c4.npz'); np.savez('$C/parts/groom.npz', v=g['v'], f=g['f'], l=g['l'], cap=g['cap'].astype(bool), src=g['src'])
b=np.load('$W/b_c4.npz'); np.savez('$C/parts/bride.npz', v=b['v'], f=b['f'], l=b['l'], cap=b['cap'].astype(bool), brush_gold=b['brush_gold'].astype(bool))"
"$PY" scripts/qa/eye_rules.py $C/parts/groom.npz $FR groom --style semi_real --exclude $EX --json $W/eye_rules_groom.json --png $W/eye_rules_groom.png || true
"$PY" scripts/qa/eye_rules.py $C/parts/bride.npz $FR bride --style semi_real --json $W/eye_rules_bride.json --png $W/eye_rules_bride.png || true
bash $C/gates.sh
"$PY" $T/c2_vs_ref.py $J/color_r3b/parts/groom.npz $J/color_r3b/parts/bride.npz $C/parts/groom.npz $C/parts/bride.npz $FR $C/renders/r3c_eyes_vs_ref.jpg
"$PY" $J/color_r3/tools/t9_sheets.py $J/color_r3b/parts/groom.npz $J/color_r3b/parts/bride.npz $C/parts/groom.npz $C/parts/bride.npz $W/sheets faces
cp $W/sheets/r3_faces.jpg $C/renders/r3c_faces.jpg
"$PY" $J/color_r2/tools/r2_renders.py $J/color_r1/work/bust_r1.npz parts $C/parts/groom.npz $C/parts/bride.npz $W/r2style
cp $W/r2style/r2_hero_front.png $C/renders/r3c_hero_front.png
