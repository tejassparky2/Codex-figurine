#!/bin/sh
# Family 70th: customer front view + two head close-ups (front) from whole/final_cut.npz (owner 2026-12-01: front only
# for the customer; all sides when about to print).
cd "$(dirname "$0")" || exit 1
PY=~/.venvs/e3d/Scripts/python.exe
$PY -c "
import numpy as np; z=np.load('whole/final_cut.npz'); np.save('whole/final_cut_l.npy', np.asarray(z['l']).astype(np.int64))
V=z['v']; F=z['f'].astype(np.int64); L=np.asarray(z['l']); c=V[F].mean(1)
for nm,(x0,x1,z0,z1) in {'heads_left':(-90,0,82,151),'heads_right':(-2,90,52,140)}.items():
    m=(c[:,0]>x0)&(c[:,0]<x1)&(c[:,2]>z0)&(c[:,2]<z1)
    u,inv=np.unique(F[m],return_inverse=True)
    np.savez(f'whole/{nm}.npz', v=V[u], f=inv.reshape(-1,3).astype(np.int32)); np.save(f'whole/{nm}_l.npy', L[m].astype(np.int64))
print('ok')" || exit 1
R="$(cd ../renders && pwd -W)"; W="$(pwd -W)"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
rm -f ../renders/family70_front.png ../renders/close_heads_*_front.png
SHEET_ANGLES="0:front" SHEET_W=2400 SHEET_H=1700 HERO_SAMPLES=64 "$B" -b -P render_views.py -- \
  "$W/whole/final_cut.npz" "$W/whole/final_cut_l.npy" "$W/palette.json" "$R/family70" > ../renders/front.log 2>&1
for h in heads_left heads_right; do
  SHEET_ANGLES="0:front" SHEET_W=2400 SHEET_H=1500 HERO_SAMPLES=64 "$B" -b -P render_views.py -- \
    "$W/whole/$h.npz" "$W/whole/${h}_l.npy" "$W/palette.json" "$R/close_$h" > "../renders/close_$h.log" 2>&1
done
ls ../renders/family70_front.png ../renders/close_heads_*_front.png
