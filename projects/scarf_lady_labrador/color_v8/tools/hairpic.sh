P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe
for s in "a:180:-30" "b:-140:-30" "c:140:-30" "d:180:0" "e:180:40" "f:90:-20"; do IFS=: read t y e <<< "$s"; $P tools/v18_grid.py $1 dbg18/h_${t}1.png "$y:$e" -38,5,106 30,18 24 >/dev/null; done
$P -c "
from PIL import Image
o=Image.new('RGB',(2000,1800))
for i,t in enumerate('abcdef'): o.paste(Image.open(f'dbg18/h_{t}1.png').convert('RGB').resize((1000,600),3),(i%2*1000,i//2*600))
o.save('dbg18/y.jpg',quality=90)"
