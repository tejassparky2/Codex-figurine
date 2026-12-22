P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; M=$1
$P tools/subset.py $M work14/p1.npz 0,6 -56,-37.2,-50,-26,90,112 >/dev/null; $P tools/subset.py $M work14/p2.npz 0,6 -47,-37.2,-50,-35.5,96,109 >/dev/null
A=-42,-37,103; i=0
for v in "p1:-15:0" "p1:0:60" "p1:150:10" "p1:180:0" "p1:-60:-20" "p1:0:-60" "p2:180:0" "p2:200:-20" "p2:180:50"; do IFS=: read m y e <<< "$v"; i=$((i+1)); $P tools/v18_grid.py work14/$m.npz dbg18/g3_z$i.png "$y:$e" $A 8,7 90 >/dev/null; done
$P -c "
from PIL import Image
o=Image.new('RGB',(2160,1890))
for i in range(9): o.paste(Image.open(f'dbg18/g3_z{i+1}.png').convert('RGB').resize((720,630),3),(i%3*720,i//3*630))
o.save('dbg18/y.jpg',quality=92)"
