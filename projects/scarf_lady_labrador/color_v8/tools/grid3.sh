# grid3.sh MESH TAG yaw c hw,hh ppm : paint | clay | relief side by side -> dbg18/g3_TAG.jpg
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe
$P tools/v18_grid.py $1 dbg18/g3_$2.png $3 $4 $5 $6 ${@:7} >/dev/null 
$P tools/v18_grid.py $1 dbg18/g3_$2c.png $3 $4 $5 $6 ${@:7} --clay >/dev/null 
$P tools/v18_grid.py $1 dbg18/g3_$2r.png $3 $4 $5 $6 ${@:7} --relief >/dev/null 
$P -c "
from PIL import Image
im=[Image.open('dbg18/g3_$2'+s+'.png').convert('RGB') for s in ('','c','r')];w,h=im[0].size
v=w>h*1.3;o=Image.new('RGB',(w,3*h) if v else (3*w,h))
for i,x in enumerate(im): o.paste(x,(0,i*h) if v else (i*w,0))
o.save('dbg18/g3_$2.jpg',quality=88);print('$2',w,h,o.size)"
