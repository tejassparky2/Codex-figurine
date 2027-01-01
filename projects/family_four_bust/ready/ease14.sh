cd /c/Users/tejas/Documents/figurines; export PYTHONIOENCODING=utf-8; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/family_four_bust; R=$J/ready; D=$J/parts/e14
$P $J/parts/ease.py $J/parts/e13 $D .35 || exit 1; date
( $P scripts/qa/joint_exact.py $D/father.npz $D/mother.npz --dir 0,12 --play .30 2>&1 < /dev/null | tail -1 ) & ( $P scripts/qa/joint_exact.py $D/mother.npz $D/small.npz --dir 0,36 --play .30 2>&1 < /dev/null | tail -1 ) & ( $P scripts/qa/joint_exact.py $D/father.npz $D/small.npz --dir 0,36 --play .30 2>&1 < /dev/null | tail -1 ) & wait
bash $R/build.sh $D small v14 > $R/small/build.out 2>&1 & bash $R/build.sh $D mother v14 > $R/mother/build.out 2>&1 & wait
$P scripts/qa/glue_area.py father=$D/father.npz mother=$D/mother.npz small=$D/small.npz --joint "mother>father" --joint "small>mother" --file $R/Family-2-Mother-130mm-U1-upright-READY-v14.3mf --file $R/Family-3-Small-Boy-130mm-U1-upright-READY-v14.3mf < /dev/null 2>&1 | grep -E "PASS|FAIL"
for k in small mother; do grep -E "estimated|air-start|no-lines" $R/$k/ready.log | cut -c1-110; done; date; echo EASEDONE
