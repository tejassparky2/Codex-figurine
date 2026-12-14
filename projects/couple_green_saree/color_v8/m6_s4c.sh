#!/usr/bin/env bash
# color_v8 s4b as-printed CHECK (head crops only, never parts / READY): r3 (work/final_s4_r3.npz) vs 4b
# (work/final_s4.npz), both heads -> check/m6_s4c/{check.3mf, slice/plate_1.gcode, gcode_visible.json}
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; K=projects/couple_green_saree/color_v8; M=$K/check/m6_s4c; L=$K/../color_v8x/lib
mkdir -p $M/slice
$PY - <<PYEOF > $M/crop.log 2>&1
import sys; sys.path.insert(0, r"$L"); import common as C
for tag, src in (("r3", r"$K/work/final_s4_r3.npz"), ("c4", r"$K/work/final_s4_4c.npz")):
    for who in ("groom", "bride"):
        d = C.crop(src, who, r"$M/" + f"{tag}_{who}.npz"); print(tag, who, len(d["f"]))
PYEOF
echo STEP crop
$PY $L/m6_export.py $M/check.3mf r3_groom:groom:$M/r3_groom.npz r3_bride:bride:$M/r3_bride.npz c4_groom:groom:$M/c4_groom.npz c4_bride:bride:$M/c4_bride.npz --tilt -45 > $M/export.log 2>&1
echo STEP export $?
PR='C:\Users\tejas\Documents\figurines\projects\couple_green_saree\color_v8x\m6_asprinted\slice\profiles'
MW='C:\Users\tejas\Documents\figurines\projects\couple_green_saree\color_v8\check\m6_s4c'
"/c/Program Files/Snapmaker_Orca/snapmaker-orca.exe" --slice 0 --outputdir "$MW\\slice" --load-settings "$PR\\machine.json;$PR\\process.json" --load-filaments "$PR\\filament.json;$PR\\filament.json;$PR\\filament.json;$PR\\filament.json" "$MW\\check.3mf" > $M/slice.log 2>&1
echo STEP slice $?
$PY $L/m6_gcode.py $M/slice/plate_1.gcode $M/check.json $M/gcode_visible.json --visible > $M/gcode_visible.log 2>&1
echo STEP gcode $?
echo M6_DONE
