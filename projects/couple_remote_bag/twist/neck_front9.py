"""neck_front9.py OUT : her neck from the front and 35 deg to both sides: as planned at first (left picture of each pair) against the new screw-on neck, same light and scale -> for the owner ("Her neck should not looks bad it should look same from front", 30 Dec)"""
import sys; OUT=sys.argv[1]; sys.path[:0]=['scripts','projects/couple_remote_bag/twist']; src=open('projects/couple_remote_bag/twist/look8.py',encoding='utf-8').read().split("if __name__")[0].replace("OUT=sys.argv[1]; SP=sys.argv[2] if len(sys.argv)>2 else '#8F9399'","SP='#A9AEB4'"); exec(src)
x,y,zt,_=seat.SEATS['w']; a,s,h,t=parts('w'); fine=lambda m,c:msh(m.refine_to_length(.35),c); base=[L('w_body_u2'),L('m_body'),L('m_neck'),L('m_head_u1')]; import pins9 as q9; stump=man('w_neck')-p8.cyl(40,40,zt+.6).translate((x,y,0)); a=q9.neck9().translate((x,y,zt+.02))
old=base+[fine(man('w_neck'),0),L('w_head_u1')]; new=base+[fine(stump,0),fine(a,0),(s[0],s[1],np.full(len(s[1]),5)),fine(h,0),L('w_head_u1',t)]
def st(G): V=np.vstack([q[0] for q in G]); c=np.cumsum([0]+[len(q[0]) for q in G]); return Q.Studio(V.astype('f4'),np.vstack([q[1]+c[i] for i,q in enumerate(G)]),np.concatenate([q[2] for q in G]),PAL,-1)
A,B_=st(old),st(new); W=700; H=860; I=Image.new('RGB',(3*W,2*H+150),'white'); d=ImageDraw.Draw(I); f=lambda s:ImageFont.truetype('arialbd.ttf',s)
for j,S in enumerate((A,B_)):
    for i,(yw,el) in enumerate(((0,3),(-35,3),(35,3))): I.paste(S.shot(yw,[-44,2,-24,22,58,116],W,H,elev=el,margin=.0),(i*W,75+j*(H+75)))
    d.text((20,10+j*(H+75)),('BEFORE (as shown to the customer)','AFTER, with the new drop-in piece')[j],font=f(48),fill='black')
I.save(OUT,quality=92)
