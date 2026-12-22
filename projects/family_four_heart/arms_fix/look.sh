cd C:/Users/tejas/Documents/figurines; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/family_four_heart; A=$J/arms_fix; mkdir -p $J/renders/arms; O=$J/renders/arms
$P scripts/quick_render.py $O/n $J/ready/parts5/boy.npz $J/ready/parts6/dad.npz $J/ready/parts5/mom.npz $J/ready/parts6/girl.npz $A/boy_arm.npz $A/mom_elbow.npz --pal $J/JOB.yaml --size 900x900 --shot m1:180:-14,30,-25,29,52,100 --shot m2:140:-14,30,-25,29,52,100 --shot m3:-140:-14,30,-25,29,52,100 --shot b1:180:-46,-2,-25,29,45,89 --shot b2:140:-46,-2,-25,29,45,89 --shot b3:-150:-46,-2,-25,29,45,89 | tail -1
cd $O; $P -c "
from PIL import Image
o=Image.new('RGB',(1950,1300))
for i,n in enumerate(['n_m1','n_m2','n_m3','n_b1','n_b2','n_b3']): o.paste(Image.open(n+'.png').convert('RGB').resize((650,650),3),(i%3*650,i//3*650))
o.save('n.jpg',quality=90)"
