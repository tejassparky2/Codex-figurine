"""Quantise the Tripo barista's texture to six filaments Tejas actually stocks.

Gathering tones are measured on THIS model at K=22 (prep/measure step) and
routed by POSITION as well as colour -- z told apart the three things that look
alike in Lab: grey hair (z 118-148), the steel jug (z 68-82, r21) and deep
fabric shadow (z 55-148, neutral and much darker than any hair in the art).

Printing hexes are the spools on the shelf, not the art's own hexes: there is
no cream on the shelf, so the ivory shirt, towel, sneakers and cup all print in
Pure White, and the apron's coffee brown is the dark chocolate spool.
"""
from pathlib import Path
import sys, json
import numpy as np
import maxflow, trimesh
ROOT = Path(__file__).resolve().parents[2]; JOB = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
import mesh3mf, meshutil, colorspace

#        tone        slot            what it is on the model
TONES = ['#DEC99C',  #  0 white      shirt / towel / sneakers / cup
         '#18233F',  #  1 blue       jeans
         '#E6D5A9',  #  2 white      shirt lit
         '#2C1D14',  #  3 dark       apron
         '#CA813A',  #  4 skin       face and hands
         '#D0B98D',  #  5 white      shirt mid
         '#101D3D',  #  6 blue       jeans shaded
         '#20150E',  #  7 dark       apron shaded
         '#3D3C3C',  #  8 silver     hair, dark band
         '#504F4F',  #  9 silver     hair, mid
         '#ADA498',  # 10 silver     steel milk jug
         '#BF732F',  # 11 skin       skin shaded
         '#6A340D',  # 12 tan        leather strap
         '#794013',  # 13 tan        leather strap lit
         '#57290B',  # 14 tan        leather strap shaded
         '#472911',  # 15 dark       towel stripes and belt darkest
         '#121A30',  # 16 blue       jeans darkest
         '#252425',  # 17 dark       deep neutral shadow
         '#74726E',  # 18 silver     hair highlight
         '#856B4A',  # 19 white      cream fabric in shadow (BODY ONLY -- see HEAD_*)
         '#A2652E',  # 20 skin       skin/leather boundary
         '#D1A75F']  # 21 tan        latte crema
ROUTE = np.array([0,3,0,1,4,0,3,1,5,5,5,4,2,2,2,1,3,1,5,0,4,2])

# Above the neck the same warm mid-brown means the opposite thing. Measured on
# this model: the brow band is Lab 43/6/21 and the moustache band 61/5/18 --
# warm greys, not cream -- and with one global tone list they were routed to
# white, which painted the eyebrows and half the moustache pure white. So the
# head gets its own list. The split is a plain height, because nothing cream
# lives above it except the collar and the teeth.
Z_HEAD = 117.0
HEAD_TONES = ['#CC843F','#BD793A','#D28339','#97683B','#E8B98A',   # 0-4  skin
              '#3D3C3C','#504F4F','#74726E','#856B4A','#A98B6B',   # 5-9  hair, brow, moustache
              '#B8B3A5','#DDD8C9','#F2F0EB','#E6D5A9',             # 10-13 sclera, teeth, collar
              '#272119','#523E29','#1A1510',                       # 14-16 lash+pupil, iris, mouth
              '#6A340D']                                           # 17    strap top
HEAD_ROUTE = np.array([4,4,4,4,4, 5,5,5,5,5, 0,0,0,0, 1,1,1, 2])
PAL   = ['#F4F2ED','#3B281D','#A0683C','#1C1C1C','#E8A87C','#A5AAAE']
NAMES = ['white','dark brown','tan','black','apricot skin','silver']

d = np.load(JOB/'mesh_tripo_fixed.npz'); v, f, vc = d['v'], d['f'], d['c']
fc = vc[f].mean(1)
hx = lambda hs: np.array([[int(h[i:i+2],16) for i in (1,3,5)] for h in hs], float)
feat = colorspace.srgb_to_lab(fc)*[.5,1,1]
seed = colorspace.srgb_to_lab(hx(TONES))*[.5,1,1]
cost = np.stack([np.linalg.norm(feat[:,None]-seed[ROUTE==i][None], axis=2).min(1) for i in range(6)], 1)
hfeat = colorspace.srgb_to_lab(fc)
hseed = colorspace.srgb_to_lab(hx(HEAD_TONES))
hcost = np.stack([(np.linalg.norm(hfeat[:,None]-hseed[HEAD_ROUTE==i][None], axis=2).min(1)
                   if (HEAD_ROUTE==i).any() else np.full(len(hfeat), 1e3)) for i in range(6)], 1)
cen = v[f].mean(1)
head = cen[:,2] > Z_HEAD
cost[head] = hcost[head]

# Dark brown exists on this head in exactly two places -- the eyes and the open
# mouth. Offered anywhere else it goes straight into the hair crevices on the
# crown and into the shadow under an eyebrow, which reads as a second brow.
# So above the neck, slot 1 is only on the table inside those two boxes.
eye   = (cen[:,2] > 127.5) & (cen[:,2] < 132.8) & (np.abs(cen[:,0]) < 11) & (cen[:,1] < 3)
mouth = (cen[:,2] > 116.5) & (cen[:,2] < 124.5) & (cen[:,1] < 1)
cost[head & ~(eye | mouth), 1] = 1e3
# and above the hairline there is nothing but hair and the tops of the ears
crown = cen[:,2] > 137.0
cost[crown, 0] = 1e3; cost[crown, 1] = 1e3; cost[crown, 2] = 1e3; cost[crown, 3] = 1e3
print('head %d  eye %d  mouth %d  crown %d of %d faces'
      % (head.sum(), (head&eye).sum(), (head&mouth).sum(), crown.sum(), len(f)), flush=True)
area = meshutil.face_areas(v, f); U = cost*area[:,None]
mesh = trimesh.Trimesh(v, f, process=False)
ei, ej = mesh.face_adjacency.T
edges = mesh.face_adjacency_edges
length = np.linalg.norm(v[edges[:,0]] - v[edges[:,1]], axis=1)
angle = np.degrees(mesh.face_adjacency_angles)
weight = 2.2*length*np.exp(-(angle/35)**2)
lab = cost.argmin(1); n = len(f)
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
# Clean-up: an island of one filament wholly inside another is a speckle, not a
# feature. The brow streak that survived every tuning of the eye box was exactly
# this -- a 300-face dark blob enclosed by the grey brow -- and so were the grey
# flecks in the whites of the eyes. Rule: a component smaller than 3 mm2 whose
# boundary is at least 70% one other label takes that label. Nothing that
# matters on this model is both that small and that surrounded.
from collections import deque
nb = [[] for _ in range(n)]
for a, b in zip(ei, ej): nb[a].append(b); nb[b].append(a)
seen = np.zeros(n, bool); flipped = 0
order = np.argsort(area)                      # smallest first, so cascades settle
for st in order:
    if seen[st]: continue
    cur = lab[st]; comp = [st]; seen[st] = True; q = deque([st]); bnd = []
    while q:
        x = q.popleft()
        for y in nb[x]:
            if lab[y] == cur:
                if not seen[y]: seen[y] = True; comp.append(y); q.append(y)
            else: bnd.append(lab[y])
    if not bnd or area[comp].sum() > 3.0: continue
    cnt = np.bincount(bnd, minlength=6)
    k = int(cnt.argmax())
    if cnt[k] >= 0.70*len(bnd):
        lab[comp] = k; flipped += len(comp)
print('speckle clean: moved %d faces' % flipped, flush=True)

# Second pass, directional. The moustache came out with a ragged skin-coloured
# streak torn through it -- 8.25 mm2, 1543 faces, boundary 100% hair -- where
# the lip highlight bleeds onto the hair in the texture. It is too big for the
# 3 mm2 rule above, and simply raising that limit erases both eyebrows, which
# are components of the same size with the same purity.
#
# What separates them is direction, not size: skin is never an island inside
# hair, while hair is an island inside skin every time there is a brow or a
# moustache. So only skin-inside-hair is flipped, never the reverse.
SKIN, HAIR = 4, 5
seen = np.zeros(n, bool); healed = 0
for st in np.nonzero(lab == SKIN)[0]:
    if seen[st]: continue
    comp = [st]; seen[st] = True; q = deque([st]); bnd = []
    while q:
        x = q.popleft()
        for y in nb[x]:
            if lab[y] == SKIN:
                if not seen[y]: seen[y] = True; comp.append(y); q.append(y)
            else: bnd.append(lab[y])
    if not bnd or area[comp].sum() > 12.0: continue
    cnt = np.bincount(bnd, minlength=6)
    if cnt[HAIR] >= 0.95*len(bnd):
        lab[comp] = HAIR; healed += len(comp)
print('skin-inside-hair: healed %d faces' % healed, flush=True)
pct0 = {PAL[i]: round(100*area[lab==i].sum()/area.sum(), 2) for i in range(6)}

mesh3mf.write_colorgroup_3mf(JOB/'barista_150mm.3mf', v, f, lab.astype(np.int32), PAL,
                             name='Barista, Tripo, 6 filaments, 150mm')
mesh3mf.write_obj_mtl(JOB/'barista_150mm.obj', v, f, lab.astype(np.int32), PAL)
np.save(JOB/'labels.npy', lab.astype(np.int32))
pct = {PAL[i]: round(100*area[lab==i].sum()/area.sum(), 2) for i in range(6)}
print('\narea %%:', json.dumps(pct), flush=True)
for i in range(6):
    m = lab == i
    print('  %-13s %-8s %5.2f%%  z %.0f..%.0f' % (NAMES[i], PAL[i], 100*area[m].sum()/area.sum(),
          v[f[m]].mean(1)[:,2].min(), v[f[m]].mean(1)[:,2].max()), flush=True)
(JOB/'color.json').write_text(json.dumps({'tones': TONES, 'route': ROUTE.tolist(),
                                          'palette': PAL, 'names': NAMES,
                                          'area_percent': pct}, indent=2))
