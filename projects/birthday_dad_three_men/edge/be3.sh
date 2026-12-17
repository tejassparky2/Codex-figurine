# be3.sh MODEL NAME ZONE SUFFIX [more]: bare_edge on the three men
P="#E6BAA8,#1A1A1E,#F4F4F2,#8C979D,#8D4931"; m=$1; n=$2; z=$3; s=$4; shift 4
C:/Users/tejas/.venvs/e3d/Scripts/python.exe ../../scripts/qa/bare_edge.py $m edge/$n$s.json --zone=$z --names skin,black,white,grey,brown --declared edge/dec.json --sheet edge/$n$s.jpg --palette "$P" --bare "$@"
