# look5.sh OUT.jpg MOM.npz BOYARM.npz : hands + arms, colour and clay, from behind
cd C:/Users/tejas/Documents/figurines; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/family_four_heart; O=$J/renders/arms; W="$J/ready/parts6/dad.npz $2 $3 $J/ready/parts5/boy.npz $J/ready/parts6/girl.npz"
$P scripts/quick_render.py $O/v $W --pal $J/JOB.yaml --size 900x700 --shot a:180:-26,14,-25,29,70,98 --shot b:180:-22,-2,-25,29,73,88 --shot c:140:-28,14,-25,29,68,96 --shot d:180:-34,-4,-25,29,55,76 --shot e:180:-22,-6,-25,29,60,72 --shot f:180:-58,58,-25,29,40,128 | tail -1
$P -c "
from PIL import Image
o=Image.new('RGB',(2100,1090))
for i,n in enumerate('abcdef'): o.paste(Image.open('$O/v_'+n+'.png').convert('RGB').resize((700,545)),((i%3)*700,(i//3)*545))
o.save('$1',quality=88)"
