# clay + paint close-ups of mom's elbow / wrist and the boy's wrist.  bash look4.sh PREFIX [mom.npz] [boy_arm.npz]
cd C:/Users/tejas/Documents/figurines; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/family_four_heart; A=$J/arms_fix; O=$J/renders/arms; M=${2:-$A/mom4.npz}; B=${3:-$A/boy_arm.npz}
W="$J/ready/parts5/boy.npz $J/ready/parts6/dad.npz $J/ready/parts6/girl.npz $M $B"
S="--shot e1:180:-14,26,-25,29,68,98 --shot e2:120:5,45,-25,45,66,98 --shot e3:-140:-14,30,-25,35,66,98 --shot w1:180:-20,4,-25,29,71,89 --shot w2:150:-40,-8,-25,35,55,79 --shot w3:180:-36,-10,-25,29,54,76 --shot a1:105:0,40,-25,45,74,94"
$P scripts/quick_render.py $O/${1}c $W --pal $J/JOB.yaml --size 900x800 --clay $S | tail -1
$P -c "
from PIL import Image; import sys
o=Image.new('RGB',(1950,1160))
for i,n in enumerate(['e1','e2','e3','w1','w2','w3']): o.paste(Image.open('$O/${1}c_'+n+'.png').convert('RGB').resize((650,578),3),(i%3*650,i//3*580))
o.save('$O/${1}c.jpg',quality=90)"
