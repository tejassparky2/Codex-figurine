#!/bin/bash
# Round 14 chain. Input: ../color/whole/final_cut.npz (round 13). Output: final_r14.npz
set -e
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
cd "$(dirname "$0")"
$PY s1_eyes.py "" out/s1.npz
$PY brow_trace.py out/s1.npz
$PY s2_brows.py out/s1.npz out/s2.npz
$PY mouth_trace.py out/s2.npz
$PY s3_teeth.py out/s2.npz out/s3.npz
$PY s4_hair.py out/s3.npz out/s4.npz
$PY s5_skin.py out/s4.npz out/s5.npz
$PY s6_finish.py out/s5.npz out/s6.npz
$PY s7_local.py out/s6.npz out/s7.npz
$PY finalize.py
