"""owner picture of the kurta boy base: plaque straight from the front, read from the built 3MF's npz"""
import sys, numpy as np; R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/projects/saint_serpent_throne/color_v3/work/tools",R+"/projects/saint_serpent_throne/color_v3/work",R]
import rv; from PIL import Image
from pipeline import basekit as B; import yaml, json
D=R+"/projects/kurta_boy_pixar/"; b=B.build(json.load(open(D+"base_36/fit.json")),yaml.safe_load(open(D+"JOB_base_text.yaml",encoding="utf8"))["base"])
V,F,L=b["plaque"]; V=V-(V.min(0)+V.max(0))/2; V=V[:,[0,2,1]]*[1,-1,1]      # text faces -y
k=rv.Look(V.astype(float),F.astype(np.int64),L.astype(int),["#1A1A1E","#F4F4F2","#BB1D11","#FFCC33"])
a=np.asarray(k.shot(np.array([0,0,0.]),62,0,15,2000,mode="lit")[0])[...,:3]; c=np.asarray(k.shot(np.array([-37,0,0.]),16,0,10,1000,mode="lit")[0])[...,:3]
o=Image.new("RGB",(2000,950),"white"); o.paste(Image.fromarray(a[850:1150]),(0,0)); o.paste(Image.fromarray(c[260:740]).resize((1333,640)),(333,305)); o.save(sys.argv[1])
