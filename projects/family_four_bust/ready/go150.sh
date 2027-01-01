# go150.sh father|mother|small VERSION : 150 mm file with the answers and the glue report, one slice, all checks (owner 2 Jan 2027 "start with correct size it's 150mm and rest proportions")
cd /c/Users/tejas/Documents/figurines; export PYTHONIOENCODING=utf-8; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/family_four_bust; k=$1; V=$2; W=$J/ready/s150/$k; D=$J/parts/s150
case $k in father) N=Family-1-Father-Older-Boy; PA="--expect 101.6:1";; mother) N=Family-2-Mother; PA="--expect 85.92:1";; small) N=Family-3-Small-Boy; PA="";; esac
F=$J/ready/$N-150mm-U1-upright-READY-$V.3mf
[ -f $W/t2.3mf ] || { echo "run150.sh first"; exit 1; }
$P $W/paint.py $W/t2.3mf $W/t3.3mf 2>&1 | grep -E "blocked|dot " | cut -c1-120 && $P scripts/set_tower_back.py $W/t3.3mf $F --x 28 --y 188 --brim 10 --wall 1 | cut -c1-160
( $P scripts/verify_3mf.py $F | tail -1 ) & ( $P scripts/qa/glue_area.py father=$D/father.npz mother=$D/mother.npz small=$D/small.npz --joint "mother>father" --joint "small>mother" --file $F < /dev/null 2>&1 | grep -E "GLUE" ) & wait
rm -rf $W/slice; $P scripts/check_ready.py $F $PA --faces "none: faces judged on the 130 mm files, same paint" --ship "none: bust, it stands on its whole cut body" --kind u1,u1fig,split --rules $W/ans.json --out $W/slice > $W/check.log 2>&1
grep -E "^ *FAIL|LOOK|estimated|REAL TIME|RESULT|size-web" $W/check.log | cut -c1-230; $P scripts/qa/support_touch.py $W/n.npz $W/slice/plate_1.gcode 0 --png $W/touch.png | cut -c1-260; cp $W/slice/plate_1.gcode $W/$V.gcode; date; echo GO150 $k
