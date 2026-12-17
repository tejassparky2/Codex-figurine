"""shared names: labels, colours, head camera (world axes) and the head's own frame (roll / yaw / pitch)"""
import sys
R="C:/Users/tejas/Documents/figurines"; J=R+"/projects/beach_couple_wave"; W=J+"/color_r1/work/"
sys.path[:0]=[R+"/projects/saint_serpent_throne/color_v3/work/tools",R+"/projects/saint_serpent_throne/color_v3/work",R,R+"/scripts",R+"/scripts/auto"]
N=["skin","black","white","shorts"]
H=["#C1A084","#1C1C20","#F4F4F2","#DEA485"]
PAL="skin=#C1A084,black=#0E0E10,white=#FFFFFF,shorts=#E6BAA8"
HD=dict(girl=(0,0,0))      # in the head frame (hf.py)
