M=$1; g(){ bash tools/grid3.sh $M $1 $2 $3 $4 $5 $6 $7 >/dev/null; }
g h180 180 -53,-10,13 8,6 50; g h270 "250:20" -53,-10,13 8,6 50; g h135 "135:30" -53,-10,13 8,6 50
g s180 "180:45" 49,10,70 12,8 40; g bl270 "270:-25" 36,-10,37 6,5 60
g n0 0 -32,-22,104 11,8 50 --hide 6; g n50 50 -32,-22,104 11,8 50 --hide 6; g nm50 -50 -32,-22,104 11,8 50 --hide 6
C:/Users/tejas/.venvs/e3d/Scripts/python.exe -c "
from PIL import Image
o=Image.new('RGB',(2000,1500))
for i,s in enumerate(['h180','h270','h135','s180','bl270','n0','n50','nm50']):
    a=Image.open(f'dbg18/g3_{s}.png').convert('RGB'); a.thumbnail((500,500)) if i<5 else a.thumbnail((666,500)); o.paste(a,((i%4*500,i//4*400) if i<5 else ((i-5)*667,900)))
o.save('dbg18/mc.jpg',quality=90)"
