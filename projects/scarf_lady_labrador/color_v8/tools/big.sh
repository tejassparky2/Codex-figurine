# big.sh MESH OUT "tag yaw:el x,y,z hw,hh ppm" ... : paint | clay, 1000 px wide each (K = image px / 1000)
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; M=$1; O=$2; shift 2; T=""
for s in "$@"; do set -- $s; T="$T $1"; $P tools/v18_grid.py $M dbg18/bg_$1.png "$2" $3 $4 $5 >/dev/null; $P tools/v18_grid.py $M dbg18/bg_$1c.png "$2" $3 $4 $5 --clay >/dev/null; done
$P - $O $T <<'PY'
import sys; from PIL import Image, ImageDraw
t=sys.argv[2:]; o=Image.new('RGB',(2000,len(t)*760))
for i,n in enumerate(t):
    for j,s in enumerate(('','c')):
        m=Image.open(f'dbg18/bg_{n}{s}.png').convert('RGB'); m=m.resize((1000,round(m.height*1000/m.width)),3); ImageDraw.Draw(m).text((40,20),n,fill=(255,0,0)); o.paste(m.crop((0,0,1000,750)),(j*1000,i*760))
o.save(sys.argv[1],quality=93)
PY
