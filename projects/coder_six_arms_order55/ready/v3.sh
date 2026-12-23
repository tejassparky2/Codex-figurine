# v3.sh : man with flat soles + the base that fits him, one after the other (2026-12-24: seat flat too = v4)
cd /c/Users/tejas/Documents/figurines; export PYTHONIOENCODING=utf-8; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/coder_six_arms_order55
$P $J/ready/m2_colours.py $J/ready/m1.npz $J/ready/m2.npz | grep SOLE; rm -f $J/ready/m3.npz; $P scripts/weld_apart.py $J/ready/m2.npz $J/ready/m2b.npz | tail -1; $P scripts/weld_safe.py $J/ready/m2b.npz $J/ready/m3.npz 2>&1 | tail -1 | cut -c1-120
(for s in base_print plates one_base; do $P $J/ready/$s.py | grep -E "overlap man|glue|mug pieces|e one solid"; done; bash $J/ready/slice_plates.sh e) & 
$P scripts/fig.py export $J/JOB.yaml $J/ready/w $J/ready/m3.npz --tilt 0 --no-gate --prefix sl > $J/ready/again.log 2>&1; cp $J/ready/m3.npz $J/ready/w/n.npz; cp $J/ready/w/sl-m3-U1.3mf $J/ready/w/Coder-150mm-U1.3mf; for x in finish.npy placement.json; do cp $J/ready/w/sl-m3-U1.3mf.$x $J/ready/w/Coder-150mm-U1.3mf.$x; done
bash $J/ready/ready.sh > $J/ready/ready.log 2>&1; wait; grep -E "soles|estimated|filament used|REAL|RESULT|FAIL|CHAIN" $J/ready/ready.log | cut -c1-200
