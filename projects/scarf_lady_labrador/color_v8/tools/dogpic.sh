for a in "0 e0" "40 e40" "-40 em40" "0:35 e0u" "0:-30 e0d" "70 e70"; do set -- $a $M; bash tools/grid3.sh $M $2 $1 34,-46,87 10,8 60 >/dev/null; done
C:/Users/tejas/.venvs/e3d/Scripts/python.exe -c "
from PIL import Image
o=Image.new('RGB',(2000,2400))
for i,s in enumerate(['e0','e40','e70','em40','e0u','e0d']): o.paste(Image.open(f'dbg18/g3_{s}.png').convert('RGB').resize((1000,800)),(i%2*1000,i//2*800))
o.save('dbg18/ec.jpg',quality=90)"
