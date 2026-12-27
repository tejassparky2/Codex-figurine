"""round caps with the numbers 1-4 in the style of the sign (gold layers, black lines, cream top edge) -> numcaps() = [(bgr float, alpha)]"""
import numpy as np,cv2; from PIL import Image,ImageDraw,ImageFont
def numcaps(N=400):
    f=ImageFont.truetype('projects/packaging/fonts/Lora_wght.ttf',300); f.set_variation_by_axes([700]); yy,xx=np.mgrid[0:N,0:N]; r=N*.48; rd=np.hypot(xx-N/2+.5,yy-N/2+.5); al=np.clip(r-rd+.5,0,1).astype(np.float32); out=[]; hz=np.clip(((N/2-yy)*.75+(N/2-xx)*.5)/r,-.8,.8)
    for d in '1234':
        i=Image.new('L',(N,N)); D=ImageDraw.Draw(i); b=D.textbbox((0,0),d,font=f); D.text(((N-b[2]-b[0])/2,(N-b[3]-b[1])/2),d,font=f,fill=255); g=np.array(i).astype(np.float32)/255
        im=np.ones((N,N,3),np.float32)*np.array([.115,.11,.105]); t=np.clip(1-abs(rd-(r-N*.045))/(N*.045),0,1)**.4; m=(abs(rd-(r-N*.045))<N*.045); im[m]=(np.array([.12,.64,.87])*((.80+.32*hz)*t)[...,None]).clip(0,1)[m]
        sh=cv2.GaussianBlur(cv2.warpAffine(g,np.float32([[1,0,7],[0,1,9]]),(N,N)),(0,0),6); im*=(1-.75*sh)[...,None]
        side=np.zeros_like(g)
        for k in range(1,13): side=np.maximum(side,cv2.warpAffine(g,np.float32([[1,0,k*.75],[0,1,-k*.55]]),(N,N)))
        im=im*(1-side)[...,None]+np.array([.13,.17,.27])*side[...,None]; cr=np.clip(side-cv2.warpAffine(side,np.float32([[1,0,0],[0,1,5]]),(N,N)),0,1); im=im*(1-cr)[...,None]+np.array([.80,.90,.95])*cr[...,None]
        ys=np.where(g.max(1)>.5)[0]; y0,y1=ys.min(),ys.max(); st=(y1-y0+1)/7; ln=((yy-y0)%st)<st*.13; ln[:y0+3]=False; gold=np.array([.17,.70,.90])*(.98+.12*hz)[...,None]; col=np.where(ln[...,None],np.array([.07,.07,.08]),gold); im=im*(1-g)[...,None]+col*g[...,None]; out.append((im.clip(0,1).astype(np.float32),al))
    return out
if __name__=='__main__': cv2.imwrite('C:/Users/tejas/AppData/Local/Temp/claude/s/807956082965/scratchpad/num.jpg',np.hstack([(a*b[...,None]+.9*(1-b[...,None]))*255 for a,b in numcaps()]))
