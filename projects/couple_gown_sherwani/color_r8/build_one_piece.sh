#!/usr/bin/env bash
# r8 -> one-piece couple READY file (turn 20 + tilt -45), the r6 recipe (SESSION_LOG 2026-12-05 one-piece entry).
# Run from the repo root.  Pause height is read from the export plan (r8's own export plan, never an older round's).
set -euo pipefail
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
J=projects/couple_gown_sherwani
W=$J/color_r8/whole_inplace; O=$J/models/whole_one_piece_r8; mkdir -p $W $O
$PY scripts/f1/waitfor.py --ram 3
$PY $J/tools/one_plate_npz.py $J/color_r8/out $W/couple_turn20.npz --in-place --turn 20
$PY scripts/f1/waitfor.py --ram 3
$PY $J/tools/rejoin_cut.py $W/couple_turn20.npz $W/couple_turn20_joined.npz
$PY scripts/f1/waitfor.py --ram 3
$PY scripts/fig.py export $J/JOB.yaml $O $W/couple_turn20_joined.npz --tilt -45 --no-gate
PLAN=$O/couple_gown_sherwani-couple_turn20_joined.plan.json
PAUSE=$($PY -c "import json;d=json.load(open('$PLAN'));print(' '.join(f\"{p['pause_at_mm']}:{int(p['tool'][1:])}\" for p in d['pauses']))")
echo "plan pauses: $PAUSE"
M=$O/couple_gown_sherwani-couple_turn20_joined-U1.3mf
R=$J/models/print_ready/Couple-OnePiece-r8-130mm-U1-tilt45-READY.3mf
$PY scripts/verify_3mf.py $M | tail -3
$PY scripts/f1/waitfor.py --ram 3
$PY $J/../family_70th_birthday/color/tools_ac/tilt_project.py $M $J/../family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf $R --tilt-x -45 --pause $PAUSE
$PY scripts/f1/waitfor.py --orca --ram 3
$PY scripts/check_ready.py $R --expect $PAUSE --out $O/check_ready
$PY scripts/f1/waitfor.py --ram 3
$PY scripts/preview_sheets.py $M -o $J/renders/one_piece_r8 --measure $J/intake/measure.json
$PY scripts/f1/waitfor.py --orca --ram 3
$PY scripts/print_gate.py $M --tilt-x -45 --slice > $O/print_gate.log 2>&1 || echo "PRINT_GATE exit $? (see $O/print_gate.log)"
tail -6 $O/print_gate.log
echo BUILD-DONE
