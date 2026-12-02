"""Export the reviewed v3 assembly to numpy: posed vertices, faces, and the
texture colour sampled per vertex -- one npz per figure.

Taken from the .blend rather than re-derived from the GLBs, so the starting
point is exactly the pose that was reviewed, eyelid refinement included.

blender -b <v3.blend> -P export_v3.py -- <outdir>
"""
import bpy, sys
import numpy as np
from pathlib import Path
OUT = Path(sys.argv[sys.argv.index('--')+1])

def sample(img, uv):
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, img.channels)[:, :, :3]
    x = np.clip((uv[:,0] % 1.0)*(w-1), 0, w-1); y = np.clip((uv[:,1] % 1.0)*(h-1), 0, h-1)
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int)
    x1 = np.minimum(x0+1, w-1); y1 = np.minimum(y0+1, h-1); fx = (x-x0)[:,None]; fy = (y-y0)[:,None]
    c = (px[y0,x0]*(1-fx)*(1-fy) + px[y0,x1]*fx*(1-fy) + px[y1,x0]*(1-fx)*fy + px[y1,x1]*fx*fy)
    return c

groups = {}
for o in bpy.context.scene.objects:
    if o.type != 'MESH': continue
    who = 'groom' if 'Groom' in o.name else ('bride' if 'Bride' in o.name else None)
    if who is None: print('skip', o.name); continue
    me = o.data
    mw = np.array(o.matrix_world)
    n = len(me.vertices)
    v = np.empty(n*3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1,3).astype(np.float64)
    v = v @ mw[:3,:3].T + mw[:3,3]
    me.calc_loop_triangles()
    nt = len(me.loop_triangles)
    tri = np.empty(nt*3, np.int64); me.loop_triangles.foreach_get('vertices', tri); tri = tri.reshape(-1,3)
    tloops = np.empty(nt*3, np.int64); me.loop_triangles.foreach_get('loops', tloops)
    uvl = me.uv_layers.active
    uv = np.empty(len(me.loops)*2, np.float32); uvl.data.foreach_get('uv', uv); uv = uv.reshape(-1,2)
    # the base-colour image on this object's material
    img = None
    for slot in o.material_slots:
        if slot.material and slot.material.use_nodes:
            for nd in slot.material.node_tree.nodes:
                if nd.type == 'TEX_IMAGE' and nd.image is not None:
                    lk = [l for l in slot.material.node_tree.links if l.from_node == nd]
                    if any(l.to_socket.name == 'Base Color' for l in lk): img = nd.image
    assert img is not None, 'no base colour texture on %s' % o.name
    img.colorspace_settings.name = 'sRGB'
    lc = sample(img, uv[tloops])            # linear floats from Blender for an sRGB image
    lc = np.where(lc <= 0.0031308, lc*12.92, 1.055*np.power(np.clip(lc,0,None), 1/2.4) - 0.055)
    vc = np.zeros((n,3)); cnt = np.zeros(n)
    np.add.at(vc, tri.ravel(), lc); np.add.at(cnt, tri.ravel(), 1)
    vc = vc/np.maximum(cnt,1)[:,None]*255.0
    groups.setdefault(who, []).append((v, tri, vc))
    print('%s  %-40s %8d verts %8d tris  tex %s %s' % (who, o.name, n, nt, img.name, tuple(img.size)), flush=True)

for who, parts in groups.items():
    V, F, C, off = [], [], [], 0
    for v, f, c in parts:
        V.append(v); F.append(f+off); C.append(c); off += len(v)
    np.savez_compressed(OUT/('%s_v3.npz' % who), v=np.vstack(V), f=np.vstack(F), c=np.vstack(C))
    print('wrote %s_v3.npz' % who, flush=True)
