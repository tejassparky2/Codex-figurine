import numpy as np, sys, json
from PIL import Image, ImageDraw
D="C:/Users/tejas/Documents/figurines/projects/_partmap/"+sys.argv[1]+"/views/"; name=sys.argv[2]; src=sys.argv[3] if len(sys.argv)>3 else "sam3"
z=np.load(D+f"{name}_{src}.npz"); sh=tuple(z["shape"]); M=np.unpackbits(z["bits"],axis=1)[:, :sh[0]*sh[1]].reshape(-1,*sh).astype(bool)
img=np.asarray(Image.open(D+name+".png").convert("RGB")).astype(float)
H=["#E6BAA8","#141416","#F4F4F2","#8D4931","#854C83","#D67842","#EFC13A","#BB1D11"]; hx=lambda h:np.array([int(h[i:i+2],16) for i in (1,3,5)],float)
for i in range(len(M)): print(i, z["prompt"][i], int(z["label"][i]), round(float(z["score"][i]),2), int(M[i].sum()))
if src=="sam3":
    tiles=[]
    for lab in range(8):
        k=np.flatnonzero(z["label"]==lab)
        o=img*0.35+160*0.65
        for i in k[np.argsort(-M[k].sum((1,2)))] if len(k) else []:
            c=np.array([(37*i)%200+30,(91*i)%200+30,(53*i)%200+30],float); o[M[i]]=0.5*img[M[i]]+0.5*c
        im=Image.fromarray(o.astype(np.uint8)).resize((512,512)); d=ImageDraw.Draw(im); d.text((6,6),["skin","black","white","brown","purple","orange","gold","red"][lab]+": "+", ".join(f"{z['prompt'][i]} {z['score'][i]:.2f}" for i in k)[:120],fill=(200,0,0)); tiles.append(im)
    W=Image.new("RGB",(2048,1024),"white")
    for i,t in enumerate(tiles): W.paste(t,((i%4)*512,(i//4)*512))
else:
    o=img*0.3+255*0.7*0
    order=np.argsort(-M.sum((1,2)))
    o=img.copy()*0.25
    for i in order:
        c=np.array([(37*i)%200+50,(91*i)%200+50,(53*i)%200+50],float); o[M[i]]=0.4*img[M[i]]+0.6*c
    W=Image.fromarray(o.astype(np.uint8))
W.save(D+f"../dbg_{name}_{src}.jpg",quality=88); print("saved")
