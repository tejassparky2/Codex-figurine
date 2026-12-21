"""shared names: labels, colours, head camera (world axes) and the head's own frame (roll / yaw / pitch)"""
import sys
R="C:/Users/tejas/Documents/figurines"; J=R+"/projects/camera_man_150"; W=J+"/color_r1/work/"
sys.path[:0]=[R+"/projects/saint_serpent_throne/color_v3/work/tools",R+"/projects/saint_serpent_throne/color_v3/work",R,R+"/scripts",R+"/scripts/auto"]
N=["skin","black","white","grey","shirt","jeans","red"]
H=["#B79A77","#1C1C20","#F4F4F2","#8C979D","#01387B","#3A5F9E","#BB1D11"]
PAL="skin=#B79A77,black=#0E0E10,white=#FFFFFF,grey=#8C979D,shirt=#01387B,jeans=#3A5F9E,red=#BB1D11"
HD=dict(girl=(0,0,0))      # in the head frame (hf.py)
