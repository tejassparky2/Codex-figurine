"""shared names: labels, colours, head camera (world axes) and the head's own frame (roll / yaw / pitch)"""
import sys
R="C:/Users/tejas/Documents/figurines"; J=R+"/projects/martial_girl_kick"; W=J+"/color_r1/work/"
sys.path[:0]=[R+"/projects/saint_serpent_throne/color_v3/work/tools",R+"/projects/saint_serpent_throne/color_v3/work",R,R+"/scripts",R+"/scripts/auto"]
N=["skin","hair","white","black","yellow"]
H=["#E6BAA8","#4C2C21","#F4F4F2","#1C1C20","#F2C200"]
PAL=",".join(f"{n}={h}" for n,h in zip(N,["#E6BAA8","#4C2C21","#FFFFFF","#0E0E10","#F2C200"]))
HD=dict(girl=(0,0,0))      # in the head frame (hf.py)
