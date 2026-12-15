#!/usr/bin/env bash
# round tseg2, whole chain in the order it was run (inputs: ../tseg_{saint,cobra,pot}.npz).  ~25 min on this PC.
set -e; cd "$(dirname "$0")"; PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe
$PY t1_state.py                                   # merged surface + owner part per face -> st.npz (copy it to st_raw.npz once)
cp -n st.npz st_raw.npz; $PY t1c_smooth.py 8      # smooth the visible outline of the split
$PY t2_pot.py " -0.612,-0.354,0.707"              # pot joint, one slide direction
START=0 $PY t3_joint.py                           # saint | serpent joint (min-cut height field + wall >= 1.2 mm)
$PY t4_parts.py zero                              # parts without clearance (pins are searched on them)
$PY t5_pins.py; $PY t5b_choose.py                 # pins -> pins.json
$PY t4_parts.py final 0.12 0.03                   # final parts: 0.12 mm clearance inside, 0.03 mm at the rim, pin holes, weld-clean mesh
$PY ../../../../../scripts/qa/glue_fit.py f_saint.npz f_cobra.npz f_pot.npz --names saint,cobra,pot --clearance 0.15 --json glue_fit.json
$PY ../tseg/tseg_path.py f_saint.npz f_cobra.npz path.json; $PY t9_overhang.py
$PY t6_shift.py f_saint.npz f_cobra.npz 0,-1,0 shift_pin.json pins.json saint,cobra      # free play with the pins; without the last two arguments = without pins
(cd ..; $PY tseg2/t7_diff.py tseg_saint.npz tseg_cobra.npz tseg_pot.npz tseg2/f_saint.npz tseg2/f_cobra.npz tseg2/f_pot.npz tseg2/diff.json; $PY tseg2/t8_renders.py); $PY t11_sheet.py
bash ready.sh                                     # export, hole blockers, READY, verify, print_gate, one slice, fragile gate, support marks  (ready.sh saint = one part)
