"""shared names for the family_four_heart tools: labels, colours, head cameras"""
import sys
R="C:/Users/tejas/Documents/figurines"; J=R+"/projects/family_four_heart"; W=J+"/color_r1/work/"
sys.path[:0]=[R+"/projects/saint_serpent_throne/color_v3/work/tools",R+"/projects/saint_serpent_throne/color_v3/work",R,R+"/scripts",R+"/scripts/auto"]
N=["skin","black","white","brown","orange","red","blue","beige","denim","grey","pink"]
H=["#E6BAA8","#1C1C20","#F4F4F2","#4C2C21","#F9A800","#BB1D11","#01387B","#C1A084","#7FB2E5","#8C979D","#F1B3C0"]
PAL=",".join(f"{n}={h}" for n,h in zip(N,["#E6BAA8","#0E0E10","#FFFFFF","#4C2C21","#F9A800","#BB1D11","#01387B","#B79A77","#7FB2E5","#8C979D","#F1B3C0"]))
HD=dict(boy=(-37.5,-12,92),dad=(-14.9,-14,122.6),mom=(15.3,-14,112),girl=(31.5,-18,72))
