# white_tee_jeans round 1: export -45 deg -> gate --slice -> verify -> READY (owner's Snapmaker Orca settings) -> previews
P=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
S=/c/Users/tejas/Documents/figurines/scripts
cd /c/Users/tejas/Documents/figurines/projects/white_tee_jeans
mkdir -p models/print models/print_ready renders/r1
$P $S/fig.py export JOB.yaml models/print color/final/white_tee_jeans.npz --tilt -45 --no-gate
$P $S/fig.py gate JOB.yaml models/print/*.3mf --npz color/final/white_tee_jeans.npz --slice 2>&1 | tee models/print/gate_r1.log
$P $S/verify_3mf.py models/print/*.3mf
$P ../family_70th_birthday/color/tools_ac/tilt_project.py models/print/white_tee_jeans-white_tee_jeans-U1.3mf ../family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf models/print_ready/WhiteTeeJeans-U1-tilt45-READY.3mf --tilt-x -45
$P $S/verify_3mf.py models/print_ready/WhiteTeeJeans-U1-tilt45-READY.3mf
$P $S/preview_sheets.py models/print/white_tee_jeans-white_tee_jeans-U1.3mf -o renders/r1 --measure intake/measure.json
