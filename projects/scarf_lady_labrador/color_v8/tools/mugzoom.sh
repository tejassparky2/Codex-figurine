P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; M=$1
$P tools/v18_grid.py $M dbg18/g3_n1.png "-15:10" -38.5,-39,104 5,4.3 130 >/dev/null; $P tools/v18_grid.py $M dbg18/g3_n2.png "0:60" -39.5,-38,106 5,4.3 130 >/dev/null
$P tools/v18_grid.py $M dbg18/g3_n3.png "0:-35" -39.5,-39,101 5,4.3 130 >/dev/null; $P tools/v18_grid.py $M dbg18/g3_n4.png "0:-35" -39.5,-39,101 5,4.3 130 --clay >/dev/null
$P -c "
from PIL import Image
o=Image.new('RGB',(2000,1720))
for i in range(4): o.paste(Image.open(f'dbg18/g3_n{i+1}.png').convert('RGB').resize((1000,860),3),(i%2*1000,i//2*860))
o.save('dbg18/y2.jpg',quality=92)"
