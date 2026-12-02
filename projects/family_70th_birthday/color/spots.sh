#!/bin/sh
# render the owner's circled spots for one model: sh spots.sh <model.npz> <tag>
cd "$(dirname "$0")"
~/.venvs/e3d/Scripts/python.exe quick_view.py "$1" \
  --view gp_curl 0 -70 -48 120 134 --view gp_hinge 0 -90 -68 111 125 --view gp_moust 0 -76 -42 99 111 \
  --view gm_lens 0 -42 -4 101 115 --view gm_neck 0 -44 -2 86 101 --view boy_fringe 0 31 58 78 92 \
  --view mom_face 0 46 70 94 116 --view dad_brow 0 -1 30 114 127 --view dad_teeth 0 3 27 104 114 \
  --view gp_hinge_s -35 -90 -60 108 126 2>&1 | grep load
