# both hands only, clay + paint:  bash lookh.sh PREFIX [arm|full]
cd C:/Users/tejas/Documents/figurines; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/family_four_heart; A=$J/arms_fix; O=$J/renders/arms; M=$A/mom_arm.npz; [ "$2" = full ] && M="$A/mom4.npz $J/ready/parts6/girl.npz"
W="$J/ready/parts5/boy.npz $J/ready/parts6/dad.npz $M $A/boy_arm.npz"; S="--shot h1:180:-24,2,-25,29,72,89 --shot h2:180:-34,-10,-25,29,57,75 --shot h3:140:-30,6,-25,29,60,90"
$P scripts/quick_render.py $O/${1}k $W --pal $J/JOB.yaml --size 900x650 --clay $S | tail -1 & $P scripts/quick_render.py $O/${1}l $W --pal $J/JOB.yaml --size 900x650 $S | tail -1 & wait
$P -c "
from PIL import Image
o=Image.new('RGB',(2700,1300))
for j,q in enumerate('kl'):
    for i,n in enumerate(['h1','h2','h3']): o.paste(Image.open('$O/$1'+q+'_'+n+'.png').convert('RGB'),(i*900,j*650))
o.save('$O/${1}h.jpg',quality=90)"
