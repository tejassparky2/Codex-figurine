# pics.sh MESH VER : the owner's picture set -> ../renders/VER
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; Q=../../../scripts; M=$1; V=$2; F="-50,-12,-60,0,104,142"; mkdir -p ../renders/$V
$P $Q/quick_render.py ../renders/$V/full $M --pal ../JOB.yaml --size 1200x1200 --shot front:0 --shot right:-90 --shot back:180 --shot left:90 | tail -1
$P $Q/quick_render.py ../renders/$V/face $M --pal ../JOB.yaml --size 1200x1200 --shot f0:0:$F --shot fL:35:$F --shot fR:-35:$F --shot dog:0:18,60,-62,-10,58,112 --shot dogL:45:18,60,-62,-10,58,112 --shot hands:-20:-12,40,-62,-20,66,100 --shot eyes:-15:-44,-18,-45,-20,116,130 --shot mouth:-15:-44,-18,-45,-20,106,120 --shot mug:-35:-60,-22,-62,-20,88,116 --shot hair:180:-72,0,-20,30,88,140 | tail -1
cd ../renders/$V; $P - $V <<'PY'
import sys; from PIL import Image
v=sys.argv[1]; g=lambda n:Image.open(n+'.png').convert('RGB')
def sh(ns,c,s,out):
    r=-(-len(ns)//c);o=Image.new('RGB',(c*s,r*s),'white')
    for i,n in enumerate(ns): o.paste(g(n).resize((s,s),3),(i%c*s,i//c*s))
    o.save(out,quality=92)
sh(['full_front','full_right','full_back','full_left'],2,1000,v+'_4sides.jpg')
sh(['face_f0','face_fL','face_fR','face_dog','face_dogL','face_hands'],3,800,v+'_close.jpg')
sh(['face_mug','face_hair','face_eyes','face_mouth'],2,1000,v+'_mug_hair_eyes.jpg')
PY
