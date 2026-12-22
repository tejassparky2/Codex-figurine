cd C:/Users/tejas/Documents/figurines/projects/family_four_heart/arms_fix; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe
$P arm_pieces.py boy & $P mom2.py --arm & wait
cd ../../..; J=projects/family_four_heart; A=$J/arms_fix; O=$J/renders/arms
$P scripts/quick_render.py $O/q $J/ready/parts5/boy.npz $J/ready/parts6/dad.npz $A/mom_body.npz $A/mom_arm.npz $A/boy_arm.npz --pal $J/JOB.yaml --size 900x900 --shot a:180:-26,18,-25,29,54,98 --shot b:180:-22,2,-25,29,56,80 --shot c:150:-36,4,-25,29,50,90 | tail -1
$P -c "
from PIL import Image
o=Image.new('RGB',(1950,650))
for i,n in enumerate('abc'): o.paste(Image.open('$O/q_'+n+'.png').convert('RGB').resize((650,650),3),(i*650,0))
o.save('$O/q.jpg',quality=90)"
