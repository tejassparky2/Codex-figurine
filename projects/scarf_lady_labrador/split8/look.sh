# look.sh OUT.jpg COLS MESH "shot shot ..." : contact sheet of quick renders (repo root)
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; O=projects/scarf_lady_labrador/split8; out=$1; cols=$2; mesh=$3; shift 3; a=""; n=""; for s in $1; do a="$a --shot $s"; n="$n ${s%%:*}"; done
rm -f $O/lk_*.png; $P scripts/quick_render.py $O/lk $mesh --pal projects/scarf_lady_labrador/JOB.yaml --size 900x900 $a > /dev/null; $P -c "
import sys; from PIL import Image, ImageDraw
n='$n'.split(); c=int('$cols'); S=2000//c; o=Image.new('RGB',(S*c,S*(-(-len(n)//c))),'white')
for i,k in enumerate(n):
    im=Image.open('$O/lk_%s.png'%k).convert('RGB').resize((S,S),1); ImageDraw.Draw(im).text((6,6),k,fill=(255,0,0)); o.paste(im,(S*(i%c),S*(i//c)))
o.save('$out',quality=92)"
