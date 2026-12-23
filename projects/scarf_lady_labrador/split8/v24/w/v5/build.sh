# lady v5 : v4 with his slicer settings written in, no support on the face, none deep between the fingers and the biscuit (its front edge keeps its support)
cd /c/Users/tejas/Documents/figurines; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; W=projects/scarf_lady_labrador/split8/v24/w; O=$W/v5/ScarfLady-Lady-150mm-U1-upright-READY-v5.3mf
$P scripts/face_block.py $W/lady_as_his.3mf $W/lady/lady.npz $O --box=-47,-20,-60,-24,108,131 --under=${UNDER:-20.5,27.0,-45.2,-39,76.5,81.5}
$P scripts/verify_3mf.py $O | tail -1; $P scripts/check_ready.py $O --expect 28.42:1 61.97:2 91.13:1 96.19:4 --out $W/v5/slice | grep -E "estimated|REAL|RESULT|FAIL|WARN|filament used"; cp $O $W/v5/slice/sliced.3mf
