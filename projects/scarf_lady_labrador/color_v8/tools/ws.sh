# ws.sh IN OUT feat1,feat2,... : run seed features and tile their pictures -> dbg18/ws.jpg
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe
$P tools/v19_design.py $1 $2 $3 --feat ${4:-tools/v30_feats.py} || exit 1
$P -c "
from PIL import Image
L='$3'.split(',');L=[s for s in L if __import__('os').path.exists(f'dbg18/ws_{s}.png')];r=(len(L)+3)//4
o=Image.new('RGB',(2000,500*r))
for i,s in enumerate(L):
    a=Image.open(f'dbg18/ws_{s}.png');a.thumbnail((500,500));o.paste(a,(i%4*500,i//4*500))
o.save('dbg18/ws.jpg')"
