# four close zooms of the arms:  bash lookz.sh OUT.jpg MOM.npz [--clay]
cd C:/Users/tejas/Documents/figurines; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/family_four_heart; A=$J/arms_fix; O=$J/renders/arms
$P scripts/quick_render.py $O/z $J/ready/parts6/dad.npz $A/$2 $A/boy_arm.npz $J/ready/parts5/boy.npz $J/ready/parts6/girl.npz --pal $J/JOB.yaml --size 1000x760 $3 --shot a:180:-28,14,-25,29,70,100 --shot b:180:-24,-8,-25,29,74,86 --shot c:215:-28,14,-25,29,68,98 --shot d:180:-34,-6,-25,29,56,77 | tail -1
$P -c "
from PIL import Image
o=Image.new('RGB',(2000,1520))
for i,n in enumerate('abcd'): o.paste(Image.open('$O/z_'+n+'.png').convert('RGB'),((i%2)*1000,(i//2)*760))
o.save('$O/$1',quality=90)"
