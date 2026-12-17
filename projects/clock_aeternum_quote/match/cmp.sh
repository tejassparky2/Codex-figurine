# ./cmp.sh NAME spp : render the picture's view, stack and difference against the reference
"/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b -P clock.py -- match $1.png $2 ${3:-2} 2>&1 | grep -E "Error|Traceback|line [0-9]+, in" | head -20
C:/Users/tejas/.venvs/e3d/Scripts/python.exe -c "
import cv2,numpy as np
a=cv2.resize(cv2.imread('ref.jpg'),(1500,1126),interpolation=3);b=cv2.resize(cv2.imread('$1.png'),(1500,1126),interpolation=3);cv2.imwrite('cmp.png',np.vstack([a,b]));cv2.imwrite('mix.png',cv2.addWeighted(a,.5,b,.5,0))"
