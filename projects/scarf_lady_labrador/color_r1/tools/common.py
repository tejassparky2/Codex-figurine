"""shared names: labels, colours, head camera (world axes) and the head's own frame (roll / yaw / pitch)"""
import sys
R="C:/Users/tejas/Documents/figurines"; J=R+"/projects/scarf_lady_labrador"; W=J+"/color_r1/work/"
sys.path[:0]=[R+"/projects/saint_serpent_throne/color_v3/work/tools",R+"/projects/saint_serpent_throne/color_v3/work",R,R+"/scripts",R+"/scripts/auto"]
N=["skin","black","white","blue","yellow","grey","cream","pink"]
H=["#E6BAA8","#1C1C20","#F4F4F2","#01387B","#FFCC33","#8C979D","#D7CAAB","#F1B3C0"]
PAL="skin=#E6BAA8,black=#0E0E10,white=#FFFFFF,blue=#01387B,yellow=#FFCC33,grey=#8C979D,cream=#D7CAAB,pink=#F1B3C0"
HD=dict(girl=(0,0,0))      # in the head frame (hf.py)
