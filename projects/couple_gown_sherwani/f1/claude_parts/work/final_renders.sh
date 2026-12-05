#!/usr/bin/env bash
# final renders: t7 (after) vs fast_b0 (before), grey sculpt first; 8 yaws
cd "$(dirname "$0")/.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
B=../fast_b0/parts130; A=out/t7
r() { PYTHONPATH=. $PY work/cmp.py renders/final_$1.jpg $2 $3 $A/$4.npz $B/$4.npz ${5:-}; }
r hand_L 33,-18,45 6 groom
r watch 37,-20.1,50.3 4 groom
r necklace -8.5,-5,75.5 5 bride
r strap -4,1,76 4 bride
r arm_R -15,-14,60 13 bride
r hand_R -11.5,-19,46 6 bride
r bangles_R -12.5,-18,50 4.5 bride
r bangles_L 6.5,-7,63 5 groom
r earring -23,-8.2,87.8 2.6 bride
r shoulder -17,-13,70 8 bride
r armtop -15.6,-10.8,72.4 2.6 bride
