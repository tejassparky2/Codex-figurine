set -e
P=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
S=/c/Users/tejas/Documents/figurines/scripts
cd /c/Users/tejas/Documents/figurines/projects/teal_shirt_bust/color
# chain unchanged: skin colour only
cd ..
$P $S/fig.py export JOB.yaml models/print color/final/teal_shirt_bust.npz --tilt -45 --no-gate
$P $S/fig.py gate JOB.yaml models/print/*.3mf --npz color/final/teal_shirt_bust.npz --slice 2>&1 | tee models/print/gate_r8.log
$P $S/verify_3mf.py models/print/*.3mf
$P ../family_70th_birthday/color/tools_ac/tilt_project.py models/print/teal_shirt_bust-teal_shirt_bust-U1.3mf ../family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf models/print_ready/TealBust-U1-tilt45-READY.3mf --tilt-x -45 --pause 67.72:4
$P $S/verify_3mf.py models/print_ready/TealBust-U1-tilt45-READY.3mf
$P $S/preview_sheets.py models/print/teal_shirt_bust-teal_shirt_bust-U1.3mf -o renders/r4 --measure intake/measure.json
