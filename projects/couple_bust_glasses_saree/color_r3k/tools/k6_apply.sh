#!/usr/bin/env bash
# k6_apply.sh BRIDE_IN.npz : specs -> work/b_k2.npz + views
cd "$(dirname "$0")/../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; K=color_r3k
"$PY" $K/tools/k4_spec.py $K/work/tr_b_r3i.pkl $K/tools || exit 1
"$PY" ../../scripts/beard_outline.py "$1" $K/tools/k4_eye_l.json $K/work/b_k1.npz --sheet $K/work/b_k1_sheet.jpg | grep -v "^{"
"$PY" ../../scripts/beard_outline.py $K/work/b_k1.npz $K/tools/k4_eye_r.json $K/work/b_k2.npz --sheet $K/work/b_k2_sheet.jpg | grep -v "^{"
"$PY" $K/tools/k5_view.py $K/work/b_k2.npz $K/tools/k4_eye_l.json $K/work/v_l.png 1.8
"$PY" $K/tools/k5_view.py $K/work/b_k2.npz $K/tools/k4_eye_r.json $K/work/v_r.png 1.6
"$PY" -c "
from PIL import Image
a=Image.open('$K/work/v_l.png'); b=Image.open('$K/work/v_r.png'); w=max(a.width,b.width); im=Image.new('RGB',(w,a.height+b.height),'white'); im.paste(a,(0,0)); im.paste(b,(0,a.height)); im.save('$K/work/v_lr.png')"
