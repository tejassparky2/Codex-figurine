# hv.sh MESH OUT.jpg [--fast] : her hairline all round, clay | paint (top, from above, both temples, ear side)
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; T=$(dirname $0)
bx(){ echo "$1 $2 $3 $4" | awk '{printf "%.0f,%.0f,%.0f,%.0f,%.0f,%.0f",$1-$4,$1+$4,$2-$4,$2+$4,$3-$4,$3+$4}'; }
$P $T/pics.py $2 $1 $3 ear50:50:$(bx -46 -31 119 6) ear80:80:$(bx -46 -31 119 6) tl20:20:$(bx -43 -38 127 6) top:-16:$(bx -35 -41 134 7) tr:-50:$(bx -25 -35 132 6) tr80:-80:$(bx -25 -32 130 7)
