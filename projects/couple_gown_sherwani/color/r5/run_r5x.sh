# couple round 5 (family sculpt-traced eyes, r3 moustache + teeth): export (-45, 130 mm parts) -> gate --slice -> verify -> READY per part (owner settings, support base,
# 0.20/0.16 from the chin up, pauses from the print notes) -> previews
set -e
P=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
S=/c/Users/tejas/Documents/figurines/scripts
T=/c/Users/tejas/Documents/figurines/projects/family_70th_birthday/color/tools_ac/tilt_project.py
TPL=/c/Users/tejas/Documents/figurines/projects/family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf
cd /c/Users/tejas/Documents/figurines/projects/couple_gown_sherwani
mkdir -p models/parts_${R:-r5} models/print_ready renders/${R:-r5}
$P $S/fig.py export JOB.yaml models/parts_${R:-r5} color/parts130_${R:-r5e}/bride.npz color/parts130_${R:-r5e}/groom.npz --tilt -45 --no-gate
$P $S/fig.py gate JOB.yaml models/parts_${R:-r5}/*.3mf --npz color/parts130_${R:-r5e}/bride.npz color/parts130_${R:-r5e}/groom.npz --slice 2>&1 | tee models/parts_${R:-r5}/gate_${R:-r5}.log
$P $S/verify_3mf.py models/parts_${R:-r5}/*.3mf
$P $S/preview_sheets.py models/parts_${R:-r5}/*.3mf -o renders/${R:-r5}
