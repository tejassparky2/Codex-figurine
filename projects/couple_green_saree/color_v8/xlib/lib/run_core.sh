#!/bin/bash
# usage: run_core.sh METHOD:path_with_WHO ...   (core scores, no sawtooth/hair; WHO replaced by groom/bride)
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
X=projects/couple_green_saree/color_v8x
for spec in "$@"; do m=${spec%%:*}; p=${spec#*:}
  for w in groom bride; do f=${p//WHO/$w}; [ -f "$f" ] || { echo "missing $f"; continue; }
    $PY $X/lib/score.py $m $w $f --no-saw --no-hair 2>&1 | grep "^{" | cut -c1-600 | sed "s/^/$m $w /"; done; done
