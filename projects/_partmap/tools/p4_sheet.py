"""comparison sheet: rows = label sets (name:npz[:key]), columns = views.  p4_sheet.py OUT.jpg HEXES views.json row1 row2 ..."""
import sys, json, numpy as np
R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/scripts",R+"/scripts/auto",R]
from PIL import Image, ImageDraw, ImageFont
from pipeline import model as M
from pipeline.render import Renderer
import partmap as PM
out=sys.argv[1]; hexes=sys.argv[2].split(","); views=json.load(open(sys.argv[3])); rows=sys.argv[4:]; S=int(views.get("size",560))
f=ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf",30); fs=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",20)
sheet=Image.new("RGB",(S*len(views["views"]),len(rows)*(S+44)),"white"); d=ImageDraw.Draw(sheet)
for r,spec in enumerate(rows):
    nm,path,*key=spec.split("="); key=key[0] if key else "l"; z=np.load(path); L=z[key].astype(np.int16)
    if "ok" in z.files and key!="l": L=np.where(z["ok"],L,len(hexes)-1)
    Rn=Renderer(M.Model(z["v"].astype(np.float32),z["f"].astype(np.int32),L,hexes),hexes)
    d.text((12,r*(S+44)+4),nm,font=f,fill="#111")
    for k,v in enumerate(views["views"]):
        cam=PM.cam_at(v["p"],v["half"],v.get("yaw",0),v.get("elev",0),S)
        with Rn.ctx:
            Rn.tex.use(0); img=Rn.colour(cam,lit=True,ss=2)
        sheet.paste(Image.fromarray(img),(k*S,r*(S+44)+44))
        if r==0: d.text((k*S+S-200,6),v["name"],font=fs,fill="#555")
    del Rn
sheet.save(out,quality=90); print(out)
