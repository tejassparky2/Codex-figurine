# build.sh PART_DIR father|mother|small VERSION : U1 file of one family part (upright).  Places follow the golf man (white, gold, Apricot, Black): small boy first needs ONE spool change
cd /c/Users/tejas/Documents/figurines; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; export PYTHONIOENCODING=utf-8; J=projects/family_four_bust; D=$1; k=$2; V=$3; W=$J/ready/s150/$k; mkdir -p $W; cp $D/$k.npz $W/n.npz
case $k in
 small)  PAL="#FFFFFF,#0B5D3B,#E6BAA8,#0E0E10"; TO=2,3,0,1,1,1,1,1,1; PA=""; N=Family-3-Small-Boy;;
 father) PAL="#01387B,#0B5D3B,#E6BAA8,#0E0E10"; TO=2,3,0,1,0,0,0,1,0; PA="101.6:1"; N=Family-1-Father-Older-Boy;;
 mother) PAL="#854C83,#EFC304,#E6BAA8,#0E0E10"; TO=2,3,0,0,0,0,1,1,1; PA="85.92:1"; N=Family-2-Mother;;
esac
$P scripts/export_paint.py $W/n.npz $W/$N-U1.3mf --palette "$PAL" --to-slot $TO --tilt-x 0 --no-gate --name $N --finish-palette "#E6BAA8,#0E0E10,#FFFFFF,#0B5D3B,#01387B,#854C83,#EFC304,#8C979D,#BB1D11" < /dev/null 2>&1 | tail -1 | cut -c1-160
PART=$W/$N-U1.3mf TW=${TW:-1} SHIP="none: bust, it stands on its whole cut body" FACES="${FACES:-none: test slice for the day plan, faces are checked before the file goes out}" KIND=u1,u1fig,split bash scripts/print_chain.sh $W $J/ready/$N-150mm-U1-upright-READY-$V.3mf 0 "$PA" > $W/ready.log 2>&1; tail -3 $W/ready.log | cut -c1-300; grep -E "estimated|used \[g\]|FAIL " $W/ready.log | cut -c1-200 | head -20
