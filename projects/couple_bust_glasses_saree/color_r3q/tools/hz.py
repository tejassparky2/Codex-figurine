"""hz.py OUT_PREFIX bride.npz : 3 fixed zoom views on the hairline with a pixel grid (paint | clay); q5_hairline.py uses the same views."""
import sys; sys.path[:0]=["scripts","."]; import numpy as np, quick_render as Q; from PIL import Image, ImageDraw
P="#E6BAA8,#141416,#F4F4F2,#8D4931,#854C83,#D67842,#EFC13A,#BB1D11".split(",")
VIEWS={"top":(55,[4.5,16,-20,-9,104,112]),"left":(20,[9,20,-25,-15,98,111]),"right":(125,[5,16,-12,2,92,109]),"burn":(165,[9,21,-5,5,83,95]),"temple":(140,[10,19,-5,3,92,99]),"lside":(0,[16,34,-27,-14,90,102]),"lburn":(-10,[24,38,-27,-10,78,94]),"wallA":(62,[9,15,-8,-3,98.5,104.5]),"wallB":(62,[9.5,15.5,-5,0,93,99.5])}; N=1000
def cam(S,v): y,b=VIEWS[v]; return S.shot(y,b,N,N,margin=-.02,elev=12,fast=True),(y,)+S.last
if __name__=="__main__":
    V,F,L=Q.load([sys.argv[2]]); A=Q.Studio(V,F,L,P,6); C=Q.Studio(V,F,L,["#C9C9C6"]*8,-1)
    for v in VIEWS:
        o=Image.new("RGB",(2*N,N)); [o.paste(cam(s,v)[0],(i*N,0)) for i,s in enumerate((A,C))]; d=ImageDraw.Draw(o)
        for k in range(0,N,100):
            for q in (0,N): d.line([(q+k,0),(q+k,N)],fill=(70,160,255)); d.text((q+k+3,2),str(k),fill=(255,0,0)); d.text((q+2,k+2),str(k),fill=(255,0,0))
            d.line([(0,k),(2*N,k)],fill=(70,160,255))
        o.save(f"{sys.argv[1]}_{v}.png")
