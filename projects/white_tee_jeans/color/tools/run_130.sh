# white_tee_jeans at 130 mm (owner 2026-12-04: "130 mm"): round 2 labels scaled x130/120 (circles.json too)
# -> export -45 -> gate --slice -> verify -> READY (owner's Snapmaker Orca settings, 0 pauses expected) -> previews
set -e
P=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
S=/c/Users/tejas/Documents/figurines/scripts
cd /c/Users/tejas/Documents/figurines/projects/white_tee_jeans
mkdir -p models/print models/print_ready renders/r3_130
$P $S/fig.py export JOB.yaml models/print color/final/white_tee_jeans_130.npz --tilt -45 --no-gate
$P $S/fig.py gate JOB.yaml models/print/*.3mf --npz color/final/white_tee_jeans_130.npz --slice 2>&1 | tee models/print/gate_r3.log
$P $S/verify_3mf.py models/print/*.3mf
PAUSE=""
PZ=$(grep -oE "PAUSE at [0-9.]+" models/print/*.print-notes.txt | head -1 | grep -oE "[0-9.]+$" || true)
if [ -n "$PZ" ]; then echo "pause at $PZ"; PAUSE="--pause $PZ:4"; fi
$P ../family_70th_birthday/color/tools_ac/tilt_project.py models/print/white_tee_jeans-white_tee_jeans_130-U1.3mf ../family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf models/print_ready/WhiteTeeJeans-130mm-U1-tilt45-READY.3mf --tilt-x -45 --fine-from 65 $PAUSE   # owner 2026-12-04: 0.20 body, 0.16 from the face (tilted Z 66.6) up
$P $S/verify_3mf.py models/print_ready/WhiteTeeJeans-130mm-U1-tilt45-READY.3mf
$P $S/preview_sheets.py models/print/white_tee_jeans-white_tee_jeans_130-U1.3mf -o renders/r3_130
