"""pinhole view of the family-4 parts with a position buffer: compare a phone photo with the design, pick the same point in both, solve where each part really stands"""
import sys; sys.path.insert(0,'scripts')
import numpy as np, moderngl
try: import npz_store
except: pass
from PIL import Image
R='projects/family_four_heart/'; PAL=np.array([[230,186,168],[40,40,44],[244,244,242],[76,44,33],[249,168,0],[187,29,17],[1,56,123],[183,154,119],[127,178,229],[140,151,157],[241,179,192],[60,60,64]],float)/255
def parts(names):
    A=np.load(R+'base/assembled.npz'); o=A['fig_off']; out={}
    P=dict(mom='ready/w9_mom/mom.npz',girl='ready/parts6/girl_uw.npz',dad='ready/parts6/dad_uw.npz',boy='ready/parts5/boy.npz')
    for n in names:
        if n=='base': v,f=A['bv'],A['bf']; c=np.full(len(f),11)
        elif n=='plaque': v,f=A['pv'],A['pf']; pl=A['pl']; c=np.where(pl==pl.max(),5,1) if len(np.unique(pl))>1 else np.full(len(f),1)
        else: z=np.load(R+P[n]); v,f=z['v']+o,z['f']; c=z['l'].astype(int)
        out[n]=(v.astype('f4'),np.asarray(f).astype('i4'),c)
    return out
class View:
    def __init__(s,D,w,h):
        s.w,s.h=w,h; s.c=moderngl.create_standalone_context(require=430); s.D={}
        s.p=s.c.program(vertex_shader='#version 430\nin vec3 p;in vec3 n;in vec3 k;uniform mat4 M;uniform mat4 X;out vec3 q;out vec3 m;out vec3 c;void main(){vec4 a=X*vec4(p,1);gl_Position=M*a;q=p;m=mat3(X)*n;c=k;}',
          fragment_shader='#version 430\nin vec3 q;in vec3 m;in vec3 c;uniform vec3 L;uniform float id;layout(location=0) out vec4 o;layout(location=1) out vec4 b;void main(){float d=abs(dot(normalize(m),L));o=vec4(c*(.35+.65*d),1);b=vec4(q,id);}')
        for n,(v,f,c) in D.items():
            t=v[f]; nn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-12
            a=np.concatenate([t.reshape(-1,3),np.repeat(nn,3,0),np.repeat(PAL[c],3,0)],1).astype('f4'); s.D[n]=s.c.vertex_array(s.p,[(s.c.buffer(a.tobytes()),'3f 3f 3f','p','n','k')])
        s.t0=s.c.texture((w,h),4,dtype='f4'); s.t1=s.c.texture((w,h),4,dtype='f4'); s.fb=s.c.framebuffer([s.t0,s.t1],s.c.depth_texture((w,h)))
    def draw(s,K,Rm,t,pose={}):      # x_cam = R x + t, z forward, y down
        n,f=5.,3000.; w,h=s.w,s.h; P=np.array([[2*K[0,0]/w,0,2*K[0,2]/w-1,0],[0,-2*K[1,1]/h,1-2*K[1,2]/h,0],[0,0,(f+n)/(f-n),-2*f*n/(f-n)],[0,0,1,0]]); E=np.eye(4); E[:3,:3]=Rm; E[:3,3]=np.ravel(t); M=P@E
        s.fb.use(); s.c.viewport=(0,0,w,h); s.fb.clear(1,1,1,1); s.c.enable(moderngl.DEPTH_TEST); s.p['M'].write(M.T.astype('f4').tobytes()); L=-Rm.T@np.array([0.2,-.3,1.]); L/=np.linalg.norm(L); s.p['L'].value=tuple(L)
        for i,(n_,a) in enumerate(s.D.items(),1): s.p['X'].write(np.asarray(pose.get(n_,np.eye(4))).T.astype('f4').tobytes()); s.p['id'].value=i; a.render()
        im=np.frombuffer(s.t0.read(),'f4').reshape(h,w,4)[::-1]; b=np.frombuffer(s.t1.read(),'f4').reshape(h,w,4)[::-1].copy(); return Image.fromarray((im[...,:3].clip(0,1)*255).astype('uint8')),b
def lookat(eye,to,roll=0,f=1500,w=1500,h=2000):
    e,t=np.array(eye,float),np.array(to,float); z=(t-e)/np.linalg.norm(t-e); x=np.cross(z,[0,0,1]); x/=np.linalg.norm(x); y=np.cross(z,x); a=np.radians(roll); x,y=x*np.cos(a)+y*np.sin(a),-x*np.sin(a)+y*np.cos(a); Rm=np.stack([x,y,z]); return np.array([[f,0,w/2],[0,f,h/2],[0,0,1.]]),Rm,-Rm@e
