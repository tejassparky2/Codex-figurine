from pathlib import Path
import sys,json,numpy as np,trimesh
from scipy.spatial import cKDTree
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,r'C:\Users\tejas\.codex\skills\figurine-colorize\scripts')
import clean_colorize as cc
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
import mesh3mf
PALETTE=['#FFFFFF','#17254F','#7BB7B4','#DEA16D','#202024','#B74E4B']
NAMES=['White','Navy blue','Teal','Skin','Dark hair and glasses','Muted red lips and bindi']
PALETTE4=[PALETTE[i] for i in [0,1,3,4]]
ROOT.joinpath('output').mkdir(exist_ok=True)

def run(name):
    a=np.load(ROOT/'models'/f'{name}_geometry.npz');g=trimesh.Trimesh(a['V'],a['F'],process=False)
    cache=ROOT/'models'/f'{name}_print_colorfield.npz'
    if cache.exists():vcol=np.load(cache)['vcol'].astype(float)
    else:
        s=trimesh.load(ROOT/'input'/f'{name}_original.glb',process=False);src=s.to_geometry()
        p=src.vertices[:,[0,2,1]].copy();p[:,1]*=-1;p*=150/np.ptp(p[:,2]);p-=np.array([(p[:,0].min()+p[:,0].max())/2,(p[:,1].min()+p[:,1].max())/2,p[:,2].min()])
        rgb=src.visual.material.to_color(src.visual.uv)[:,:3].astype(float)
        d,idx=cKDTree(p).query(g.vertices);vcol=rgb[idx]
        print(name,'texture transfer mean/max mm',d.mean(),d.max(),flush=True)
        if name=='tripo':
            v=g.vertices
            mask=(v[:,0]<-6)&(v[:,1]>0)&(v[:,2]<99)&(vcol[:,2]>1.02*vcol[:,0])&(vcol[:,2]>.95*vcol[:,1])
            vcol[mask]=[245,245,245]
            print('Corrected father shirt-back blue contamination on',int(mask.sum()),'vertices',flush=True)
        np.savez_compressed(cache,vcol=vcol.astype(np.float32))
        del s,src,p,rgb,d,idx
    C=g.triangles_center
    allowed=np.ones((len(g.faces),len(PALETTE)),bool)
    allowed[:,5]=(C[:,2]>48)&(C[:,1]<8)
    bias=np.zeros(allowed.shape,dtype=float);bias[:,5]=2
    labels=cc.solve(g,vcol,PALETTE,lam=2.5,sigma=25,luma=.45,allowed=allowed,bias=bias,iters=3,min_island=.12)
    np.savez_compressed(ROOT/'models'/f'{name}_colored.npz',V=g.vertices,F=g.faces,labels=labels,palette=np.array(PALETTE))
    area=np.bincount(labels,weights=g.area_faces,minlength=6);area=100*area/area.sum()
    reports={'height_mm':150,'palette':dict(zip(NAMES,PALETTE)),'area_percent':dict(zip(NAMES,area.tolist())),'geometry_watertight':bool(g.is_watertight),'four_color_merge':'Teal -> navy; muted red -> skin. Tiny gold ring uses skin in both printable palettes; optional hand-paint gold.','color_solver':'global alpha-expansion on original full detail mesh, lambda 2.5, minimum island 0.12 mm2','U1_six_color_warning':'Six filament channels are an appearance master, not six U1 toolheads; evaluate layer overlap before manual swaps.'}
    mesh3mf.write_colorgroup_3mf(ROOT/'output'/f'{name}_family_150mm_6color.3mf',g.vertices,g.faces,labels,PALETTE,name=name+' family 150mm 6 color master')
    codes=[mesh3mf.PAINT_CODES[i] for i in labels]
    mesh3mf.write_bambu_project(ROOT/'output'/f'{name}_family_150mm_6color_painted.3mf',[(g.vertices,g.faces,codes)],PALETTE,offsets=[(135,135)],name=name+' family 6 color appearance master')
    labels4=np.array([0,1,1,2,3,2],dtype=np.uint8)[labels]
    codes4=[mesh3mf.PAINT_CODES[i] for i in labels4]
    mesh3mf.write_bambu_project(ROOT/'output'/f'{name}_family_150mm_U1_4color.3mf',[(g.vertices,g.faces,codes4)],PALETTE4,offsets=[(135,135)],name=name+' family U1 four color alternative')
    (ROOT/f'{name}_color_report.json').write_text(json.dumps(reports,indent=2),encoding='utf-8')
    print('Completed',name,json.dumps(reports),flush=True)

if __name__=='__main__':
    run(sys.argv[1])
