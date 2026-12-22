cd C:/Users/tejas/Documents/figurines; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/family_four_heart; A=$J/arms_fix; O=$J/renders/arms
$P scripts/quick_render.py $O/t $J/ready/parts6/dad.npz $A/hand_test.npz --pal $J/JOB.yaml --size 900x900 --shot a:180:-34,8,-25,35,56,90 --shot b:140:-34,8,-25,35,56,90 --shot c:-140:-34,8,-25,35,56,90 | tail -1
$P -c "
from PIL import Image
o=Image.new('RGB',(1950,650))
for i,n in enumerate('abc'): o.paste(Image.open('$O/t_'+n+'.png').convert('RGB').resize((650,650),3),(i*650,0))
o.save('$O/t.jpg',quality=90)"
