"""Quantise the regenerated couple (bride.glb + groom_v7_h30.glb) to six spools.

Tone tables are measured on THESE two textures (measure.py -> tones.json), not
inherited from the first join: every earlier build that reused a tone list
tuned on a different texture went wrong. Each figure is routed with its own
list via the `who` tag that rode through the boolean.

Height rules from where each tone actually lives (z histograms):
  groom skin only at the hands (60-92) and face (>=108) -- #DF9557 also shows
    up on the shoe trim at z<10;
  bride red only on the face (lips, bindi), z>=105;
  the bride's base (#8D3413, z<10, bottom-facing) is not routed -- it falls
    to the hem's gold/blue by smoothing.
usage: python color.py [pass_tag]"""
from pathlib import Path
import sys, json
import numpy as np
import maxflow, trimesh
from collections import deque
J = Path(__file__).resolve().parent; ROOT = J.parents[3]
sys.path.insert(0, str(ROOT/'scripts'))
import mesh3mf, meshutil, colorspace
TAG = sys.argv[1] if len(sys.argv) > 1 else ''
PAL   = ['#F4F2ED', '#3B281D', '#B5212B', '#1E3A9E', '#E8A87C', '#D4A72C']
NAMES = ['white', 'dark brown', 'red', 'blue', 'apricot skin', 'gold']
WHITE, DARK, RED, BLUE, SKIN, GOLD = range(6)
GROOM = [('#C1090E', RED), ('#C5090C', RED), ('#A40F0D', RED),
         ('#EEEDEF', WHITE), ('#E8E4E3', WHITE), ('#EAE9EE', WHITE), ('#E0D8D7', WHITE), ('#E7DDD1', WHITE),
         ('#EBF7F5', WHITE), ('#E1C2A3', WHITE),
         ('#E8AA05', GOLD), ('#E6A005', GOLD), ('#EBB50A', GOLD), ('#E19105', GOLD), ('#E5B349', GOLD), ('#E7B875', GOLD),
         ('#DF9557', SKIN),
         ('#411806', DARK), ('#2A1408', DARK)]
BRIDE = [('#131394', BLUE), ('#121298', BLUE), ('#11138A', BLUE), ('#121279', BLUE), ('#0204A8', BLUE), ('#221D6C', BLUE),
         ('#483B6E', BLUE),
         ('#EAAC06', GOLD), ('#E5A20A', GOLD), ('#F4B706', GOLD), ('#DC8F0B', GOLD), ('#D18F2D', GOLD),
         ('#F1E3C6', WHITE), ('#E9E0E1', WHITE), ('#DCC7A9', WHITE),
         ('#E59A59', SKIN), ('#C57F45', SKIN),
         ('#2B160C', DARK),
         ('#C0303A', RED), ('#D0505A', RED), ('#B02A2A', RED)]
d = np.load(J/'couple_fused.npz'); v, f, vc, who = d['v'], d['f'], d['c'], d['who']
fc = vc[f].mean(1); fw = np.round(who[f].mean(1)).astype(int); n = len(f); cen = v[f].mean(1)
hx = lambda hs: np.array([[int(h[i:i+2],16) for i in (1,3,5)] for h in hs], float)
feat = colorspace.srgb_to_lab(fc)*[.5,1,1]
cost = np.zeros((n, 6))
for k, table in ((0, GROOM), (1, BRIDE)):
    m = fw == k
    seed = colorspace.srgb_to_lab(hx([t[0] for t in table]))*[.5,1,1]; route = np.array([t[1] for t in table])
    for s in range(6):
        cost[m, s] = np.linalg.norm(feat[m][:,None]-seed[route==s][None], axis=2).min(1) if (route==s).any() else 1e3
z = cen[:,2]
cost[fw == 0, BLUE] = 1e3
cost[(fw == 0) & ~(((z > 60) & (z < 92)) | (z >= 108)), SKIN] = 1e3
cost[(fw == 1) & (z < 105), RED] = 1e3
cost[(fw == 1) & (z < 40), SKIN] = 1e3; cost[(fw == 1) & (z < 40), DARK] = 1e3
FACE = np.zeros(n, bool)
fb = J/'faceboxes.json'
if fb.exists():
    for b in json.loads(fb.read_text()):
        lo, hi = np.array(b['lo']), np.array(b['hi'])
        m = (fw == b['who']) & (cen >= lo).all(1) & (cen <= hi).all(1)
        for s in b.get('ban', []): cost[m, s] = 1e3
        FACE |= m
    print('face boxes: %d faces' % FACE.sum(), flush=True)
area = meshutil.face_areas(v, f); U = cost*area[:,None]
mesh = trimesh.Trimesh(v, f, process=False)
ei, ej = mesh.face_adjacency.T
edges = mesh.face_adjacency_edges
length = np.linalg.norm(v[edges[:,0]] - v[edges[:,1]], axis=1)
angle = np.degrees(mesh.face_adjacency_angles)
weight = 2.2*length*np.exp(-(angle/35)**2)
weight[FACE[ei] & FACE[ej]] *= 0.33
lab = cost.argmin(1)
print('faces %d  adjacency %d' % (n, len(ei)), flush=True)
for it in range(3):
    changed = 0
    for alpha in range(6):
        li, lj = lab[ei], lab[ej]
        e00 = weight*(li!=lj); e01 = weight*(li!=alpha); e10 = weight*(lj!=alpha)
        edge = (e01 + e10 - e00)/2
        lin = U[:,alpha] - U[np.arange(n), lab]
        np.add.at(lin, ei, e10 - e00 - edge); np.add.at(lin, ej, e01 - e00 - edge)
        g = maxflow.Graph[float](n, len(ei)); g.add_nodes(n)
        g.add_edges(ei, ej, edge, edge)
        g.add_grid_tedges(np.arange(n), np.maximum(lin,0), np.maximum(-lin,0))
        g.maxflow()
        new = np.where(g.get_grid_segments(np.arange(n)), alpha, lab)
        changed += int((new != lab).sum()); lab = new
    print('  pass %d changed %d' % (it+1, changed), flush=True)
    if changed == 0: break
np.save(J/'labels_raw.npy', lab.astype(np.int32))
nb = [[] for _ in range(n)]
for a, b in zip(ei, ej): nb[a].append(b); nb[b].append(a)
def components(target_ok):
    seen = np.zeros(n, bool)
    for st in np.argsort(area):
        if seen[st] or not target_ok(lab[st]): continue
        cur = lab[st]; comp = [st]; seen[st] = True; q = deque([st]); bnd = []
        while q:
            x = q.popleft()
            for y in nb[x]:
                if lab[y] == cur:
                    if not seen[y]: seen[y] = True; comp.append(y); q.append(y)
                else: bnd.append(lab[y])
        yield cur, comp, bnd
moved = 0
for cur, comp, bnd in components(lambda l: True):
    if not bnd or area[comp].sum() > 3.0: continue
    if FACE[comp].any(): continue
    cnt = np.bincount(bnd, minlength=6); k = int(cnt.argmax())
    if cnt[k] >= 0.70*len(bnd): lab[comp] = k; moved += len(comp)
print('speckle clean: moved %d faces' % moved, flush=True)
healed = 0
for cur, comp, bnd in components(lambda l: l == SKIN):
    if not bnd or area[comp].sum() > 12.0: continue
    cnt = np.bincount(bnd, minlength=6)
    if cnt[DARK] >= 0.95*len(bnd): lab[comp] = DARK; healed += len(comp)
print('skin-inside-hair: healed %d faces' % healed, flush=True)
beads = 0
for cur, comp, bnd in components(lambda l: l == SKIN):
    if not bnd or area[comp].sum() > 6.0 or cen[comp][:,2].min() < 112: continue
    cnt = np.bincount(bnd, minlength=6)
    if cnt[GOLD] >= 0.8*len(bnd): lab[comp] = GOLD; beads += len(comp)
print('skin beads on the head chain -> gold: %d faces' % beads, flush=True)
np.save(J/'labels.npy', lab.astype(np.int32))
pct = {PAL[i]: round(100*area[lab==i].sum()/area.sum(), 2) for i in range(6)}
for i in range(6):
    m = lab == i
    print('  %-13s %-8s %5.2f%%  z %.0f..%.0f' % (NAMES[i], PAL[i], 100*area[m].sum()/area.sum(), z[m].min(), z[m].max()), flush=True)
json.dump({'palette': PAL, 'names': NAMES, 'area_percent': pct}, open(J/'color.json','w'), indent=2)
mesh3mf.write_colorgroup_3mf(J/('check%s.3mf' % TAG), v, f, lab.astype(np.int32), PAL, name='couple check')
print('wrote check%s.3mf' % TAG)
