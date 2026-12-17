# be.sh NAME ZONE SUFFIX [more]: bare_edge on ready/parts5/NAME
PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; n=$1; z=$2; s=$3; shift 3
$PY ../../scripts/qa/bare_edge.py ${M:-ready/parts5/$n.npz} eyes/be_$n$s.json --zone=$z --names skin,black,white,brown,orange,red,blue,beige,denim,grey,pink --declared eyes/dec_$n.json --sheet eyes/be_$n$s.jpg --palette "#E6BAA8,#1A1A1E,#F4F4F2,#5A3A2C,#F9A800,#BB1D11,#2050B0,#C1A084,#7FB2E5,#8C979D,#F1B3C0" "$@"
