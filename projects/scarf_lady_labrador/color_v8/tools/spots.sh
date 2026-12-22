# spots.sh MESH OUT "tag yaw:el x,y,z" ... : paint over clay for a list of spots, 8 x 6.6 mm each, 4 per row
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; M=$1; O=$2; shift 2; T=""
for s in "$@"; do set -- $s; T="$T $1"; $P tools/v18_grid.py $M dbg18/sp_$1.png "$2" $3 ${4:-4,3.3} ${5:-130} >/dev/null; $P tools/v18_grid.py $M dbg18/sp_$1c.png "$2" $3 ${4:-4,3.3} ${5:-130} --clay >/dev/null; done
$P - $O $T <<'PY'
import sys; from PIL import Image, ImageDraw
t=sys.argv[2:];r=-(-len(t)//4);o=Image.new('RGB',(2000,r*830))
for i,n in enumerate(t):
    for j,s in enumerate(('','c')):
        m=Image.open(f'dbg18/sp_{n}{s}.png').convert('RGB').resize((500,412),3)
        ImageDraw.Draw(m).text((30,20),n,fill=(255,0,0)); o.paste(m,(i%4*500,i//4*830+j*413))
o.save(sys.argv[1],quality=92)
PY
