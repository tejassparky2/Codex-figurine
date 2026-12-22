# cuffpic.sh MESH : both cuffs from 12 sides -> dbg18/cuffs.jpg
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe
rm -f dbg18/b12/k_*.png
$P ../../../scripts/quick_render.py dbg18/b12/k $1 --pal ../JOB.yaml --size 600x600 --fast --shot a:0:-2,18,-45,-20,71,87 --shot b:40:-2,18,-45,-20,71,87 --shot c:90:-2,18,-45,-20,71,87 --shot d:140:-2,18,-45,-20,71,87 --shot e:180:-2,18,-45,-20,71,87 --shot f:-140:-2,18,-45,-20,71,87 --shot g:-60:-2,18,-45,-20,71,87 --shot h:-20:-2,18,-45,-20,71,87 --shot i:60:-60,-40,-40,-20,90,108 --shot j:100:-60,-40,-40,-20,90,108 --shot k:-90:-60,-40,-40,-20,90,108 --shot l:0:-60,-40,-40,-20,90,108 >/dev/null
$P -c "
from PIL import Image
o=Image.new('RGB',(2000,1500))
for i,s in enumerate('abcdefghijkl'): o.paste(Image.open(f'dbg18/b12/k_{s}.png').convert('RGB').resize((500,500)),(i%4*500,i//4*500))
o.save('dbg18/cuffs.jpg')"
