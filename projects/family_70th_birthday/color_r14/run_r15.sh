#!/bin/bash
# Round 15 chain. Input: final_r14b.npz (= color/whole/final_cut.npz). Output: final_r15.npz
set -e
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
cd "$(dirname "$0")"
# (eye openings were re-traced once with: $PY eye_trace.py out/s7.npz ; $PY pupil_fit.py ; brow outlines: $PY r15_maps.py)
$PY r15_a_eyes.py final_r14b.npz out/r15a.npz
$PY r15_b_brows.py out/r15a.npz out/r15b.npz
$PY r15_c_hairline.py out/r15b.npz out/r15c.npz
$PY mouth_trace.py out/r15c.npz
$PY r15_d_misc.py out/r15c.npz out/r15d.npz
$PY finalize.py out/r15d.npz final_r15.npz protect_r15.npy
