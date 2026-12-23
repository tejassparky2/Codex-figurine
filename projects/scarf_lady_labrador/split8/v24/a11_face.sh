#!/usr/bin/env bash
# a11_face.sh : v7 -> v8, eight circles on her face (owner 2026-12-24): ragged hairline at the parting and both temples, notched lash, bare inner eye corners, white on the lower lip, bare mouth corners (dark as in the approved picture)
cd /c/Users/tejas/Documents/figurines; export PYTHONIOENCODING=utf-8; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/scarf_lady_labrador; W=$J/split8/v24/w/v8; A=$J/split8/v24/w/v7/lady.npz
for i in 1 2 3 4 5 6 7; do $P scripts/auto/poly_paint.py paint $A $W/pp $W/f$i.npz --pal $J/JOB.yaml --do $W/p$i.json; A=$W/f$i.npz; done
