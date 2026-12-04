# teal_shirt_bust at 130 mm (owner 2026-12-04): round 4 labels scaled x130/120 -> export -45 -> gate --slice -> verify
# -> READY with the pause height from the new print notes -> previews renders/r7_130
set -e
P=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
S=/c/Users/tejas/Documents/figurines/scripts
cd /c/Users/tejas/Documents/figurines/projects/teal_shirt_bust
mkdir -p models/print models/print_ready renders/r7_130
$P $S/fig.py export JOB.yaml models/print color/final/teal_shirt_bust_130.npz --tilt -45 --no-gate
$P $S/fig.py gate JOB.yaml models/print/*.3mf --npz color/final/teal_shirt_bust_130.npz --slice 2>&1 | tee models/print/gate_r10.log
$P $S/verify_3mf.py models/print/*.3mf
PZ=$(grep -oE "PAUSE at [0-9.]+" models/print/*.print-notes.txt | head -1 | grep -oE "[0-9.]+$")
echo "pause at $PZ"
$P ../family_70th_birthday/color/tools_ac/tilt_project.py models/print/teal_shirt_bust-teal_shirt_bust_130-U1.3mf ../family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf models/print_ready/TealBust-130mm-U1-tilt45-READY.3mf --tilt-x -45 --pause $PZ:4
$P $S/verify_3mf.py models/print_ready/TealBust-130mm-U1-tilt45-READY.3mf
$P $S/preview_sheets.py models/print/teal_shirt_bust-teal_shirt_bust_130-U1.3mf -o renders/r7_130 --measure intake/measure.json
