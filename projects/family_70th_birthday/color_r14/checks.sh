#!/bin/bash
# numbers for REPORT.md: fixtures, autocheck, leak score; round 13 vs round 14
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
cd "$(dirname "$0")/.."
R13=color/whole/final_cut.npz; R14=color_r14/final_r14.npz; O=color_r14/checks; mkdir -p $O
$PY ../../scripts/circles.py check $R13 --palette color/palette.json --circles color_r14/circles.json --report $O/circles_r13.json > $O/circles_r13.txt 2>&1
$PY ../../scripts/circles.py check $R14 --palette color/palette.json --circles color_r14/circles.json --report $O/circles_r14.json > $O/circles_r14.txt 2>&1
$PY color/leak_score.py $R13 --json $O/leak_r13.json > $O/leak_r13.txt 2>&1
$PY color/leak_score.py $R14 --json $O/leak_r14.json > $O/leak_r14.txt 2>&1
$PY ../../scripts/autocheck.py $R14 --palette color/palette.json --protect color_r14/protect_r14.npy --angles 0 -40 40 -90 90 180 --kinds island,strand,jaggy,contact --report $O/autocheck_r14.json --fixtures color_r14/circles.json > $O/autocheck_r14.txt 2>&1
$PY ../../scripts/autocheck.py $R13 --palette color/palette.json --protect color/views/reg_protect_final.npy --angles 0 -40 40 -90 90 180 --kinds island,strand,jaggy,contact --report $O/autocheck_r13.json --fixtures color_r14/circles.json > $O/autocheck_r13.txt 2>&1
echo done > $O/DONE
