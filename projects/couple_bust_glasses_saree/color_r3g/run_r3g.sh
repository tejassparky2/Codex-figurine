#!/usr/bin/env bash
# r3g (owner chose "Black lashes" = r3f option B; then on the hero: "Looks like skin colors on lashesh? And fix both you found"):
# bride: the WHOLE sculpted upper lash shelf black; groom: the brown speck in his beard -> black (the "pocket": see CHECKPOINT).
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
J=projects/couple_bust_glasses_saree; C=$J/color_r3g; W=$C/work; T=$C/tools; FR=$J/color_r1/work/frames.json
mkdir -p $W $C/parts $C/renders/final
# bride: thin faces (inward ray < THK 0.40 mm) near the eyes, connected blades; blades carrying the black lash band -> every
# skin face of the blade black (white / iris / lower lid untouched)
THK=0.4 "$PY" $T/g1_shelf.py $J/color_r3f/parts/bride.npz $FR bride $W/b_s2.npz
# groom: speck = the brown face component at the hero pixel (484,527) -> black; pocket fill off (SMOOTHT=0 RT=99)
SMOOTHT=0 RT=99 "$PY" $T/g3_pocket.py $J/color_r3f/parts/groom.npz $W/g_p4.npz -25.6,-6.0,87.2 -25.91,-5.36,85.73
"$PY" -c "
import numpy as np
g=np.load('$W/g_p4.npz'); np.savez('$C/parts/groom.npz', v=g['v'], f=g['f'], l=g['l'], cap=g['cap'].astype(bool), src=g['src'])
b=np.load('$W/b_s2.npz'); np.savez('$C/parts/bride.npz', v=b['v'], f=b['f'], l=b['l'], cap=b['cap'].astype(bool), brush_gold=b['brush_gold'].astype(bool))"
bash $C/gates.sh
"$PY" $J/color_r2/tools/r2_renders.py $J/color_r1/work/bust_r1.npz parts $C/parts/groom.npz $C/parts/bride.npz $C/renders/final
# faces_crop = hero crop (420,330,1020,640) x2; spot sheet = qh.py r3f-B | r3g | clay (groom speck, pocket; bride lash at the
# hero direction); bride yaws 0 / +-35 / +-60 = qh.py; r3g_bride_faces = r3f/tools/f3_faces.py
"$PY" $J/color_r3f/tools/f3_faces.py $J/color_r3f/parts/bride.npz $C/parts/bride.npz $C/renders/r3g_bride_faces.jpg r3f-B r3g
