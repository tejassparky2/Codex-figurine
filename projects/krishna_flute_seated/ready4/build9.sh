cd /c/Users/tejas/Documents/figurines; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; export PYTHONIOENCODING=utf-8; W=projects/krishna_flute_seated/ready4; N=Krishna-130mm-U1-straight-READY-v9-onegold.3mf; set -e
$P $W/f1.py > $W/f1.log 2>&1; grep -E "ropeL|neckg2" $W/f1.log
$P scripts/auto/edge_finish.py $W/s2.npz $W/s3.npz --pal "gold=#EFC304,skin=#E6BAA8,green=#00B51B,black=#3a3a40,white=#FFFFFF" --cover .08 > $W/ef.log 2>&1; tail -1 $W/ef.log
$P -c "
import numpy as np
W='$W/'; z=np.load(W+'s3.npz'); np.savez(W+'s4.npz',v=z['v'],f=z['f'],l=z['l'].astype(np.int8),parent=z['row'])"
rm -rf $W/v9; mkdir -p $W/v9; $P scripts/patch3mf.py projects/krishna_flute_seated/models/print_ready/Krishna-130mm-U1-straight-READY-v8-onegold.3mf $W/new.npz $W/s4.npz $W/v9/$N > $W/v9/patch.log 2>&1; tail -7 $W/v9/patch.log; echo PATCHED
( $P scripts/verify_3mf.py $W/v9/$N | tail -2 ) & ( $P scripts/qa/readback.py $W/v9/$N $W/s4.npz --heads "0;1;2>77.62>4>99.54>2;3" | tail -2 ) & wait
$P scripts/check_ready.py $W/v9/$N --expect 77.62:3 99.54:3 --out $W/v9/slice > $W/v9/check_ready.log 2>&1 || true; tail -12 $W/v9/check_ready.log; echo BUILD_DONE
