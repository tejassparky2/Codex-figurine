#!/usr/bin/env bash
# chain.sh : the dog's face traced from the approved picture (owner 2026-12-23 "so many leaks in dog face", "Please match to art trace and color correctly"): dog_x2 -> t8.npz
set -e; cd /c/Users/tejas/Documents/figurines; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; W=projects/scarf_lady_labrador/split8/v23
[ -f $W/t1.npz ] || $P $W/t1_refine.py $W/dog_x2.npz $W/t1.npz        # finer triangles at eyes, nose, mouth
$P $W/t3_eyes_nose.py $W/t1.npz $W/t1b.npz | tail -2                    # eyes, light dots, nose
bash $W/t2_mouth.sh                                                     # tooth, tongue, gum, mouth lining on their folds
$P $W/t5_lip.py $W/t2.npz $W/views.npz $W/t5.npz                        # black lower lip as wide as in the picture
$P -c "
import numpy as np; W='$W/'; z=dict(np.load(W+'t5.npz')); C=z['v'][z['f']].mean(1)
z['protect']=~((C[:,1]<-29)&(C[:,2]>73)&(C[:,2]<83.6)&(C[:,0]<48)); np.savez(W+'t5p.npz',**z)"
$P scripts/auto/edge_finish.py $W/t5p.npz $W/t6.npz --pal projects/scarf_lady_labrador/JOB.yaml --cover 0 2>/dev/null | tail -1
$P -c "
import numpy as np; p='$W/t6.npz'; z=dict(np.load(p)); z['protect'][:]=False; np.savez(p,**z)"
bash $W/t4_body.sh $W/t6.npz $W/t8.npz 2>/dev/null | tail -8            # harness repairs
