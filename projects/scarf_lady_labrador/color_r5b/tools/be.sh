# be.sh MESH TAG : bare_edge on her head, the dog's head and the whole body (zones as color_r5/tools/be.sh); writes color_r5b/work/be_TAG_*.txt + look/be_TAG_*.jpg
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; J=$R/projects/scarf_lady_labrador; W=$J/color_r5b/work; MESH=$1; TAG=$2
for z in "her --zone=-60,-12,-66,-8,100,150" "dog --zone=18,68,-72,-12,82,128" "body"; do set -- $z; n=$1; zz=$2; [ "$n" = body ] && zz=""
$P $R/scripts/qa/bare_edge.py $MESH $W/be_${TAG}_$n.json $zz --names skin,black,white,blue,yellow,grey,cream,pink --sheet $J/color_r5b/look/be_${TAG}_$n.jpg --palette "#E6BAA8,#1C1C20,#F4F4F2,#01387B,#FFCC33,#8C979D,#D7CAAB,#F1B3C0" --faces $W/be_${TAG}_$n.npz --top 40 > $W/be_${TAG}_$n.txt 2>&1 &
done; wait; for n in her dog body; do echo $n $(head -1 $W/be_${TAG}_$n.txt); done
