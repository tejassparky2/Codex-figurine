"""Quantise the fused couple to six filaments from the shelf.

Each figure is routed with its OWN tone list: the two came from different
Tripo textures, and the face/hand skin, the whites and the golds measure
differently on each. The `who` tag carried through the boolean says which
list a face uses.

Printing hexes are spools on the shelf; the client asked for white in place of
ivory and red in place of maroon.
"""
from pathlib import Path
import sys, json
import numpy as np
import maxflow, trimesh
from collections import deque
ROOT = Path(__file__).resolve().parents[3]; J = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
import mesh3mf, meshutil, colorspace

PAL   = ['#F4F2ED', '#3B281D', '#B5212B', '#1E3A9E', '#E8A87C', '#D4A72C']
NAMES = ['white', 'dark brown', 'red', 'blue', 'apricot skin', 'gold']
WHITE, DARK, RED, BLUE, SKIN, GOLD = range(6)

GROOM = [  # measured on this model (measure.py), routed by what each one is
 ('#F5ECDD', WHITE), ('#E4D2BF', WHITE),                                   # sherwani, trousers, plume
 ('#CA4D51', RED), ('#CA4850', RED), ('#C2474D', RED), ('#C84A53', RED),    # turban, shawl, shoes
 ('#C74A4B', RED), ('#C85354', RED), ('#CA5D51', RED), ('#C5363D', RED),
 ('#CD7058', RED), ('#C42349', RED), ('#C34257', RED), ('#C01517', RED),
 ('#F1D982', GOLD), ('#F0D570', GOLD), ('#E8C675', GOLD), ('#DDA763', GOLD), # borders, collar, brooch
 ('#E5BA92', SKIN), ('#EEC9A0', SKIN), ('#D58C5C', SKIN),                  # face, hands
 ('#94704B', DARK),                                                          # beard, mid
 ('#3A2A20', DARK), ('#5A4030', DARK), ('#241A14', DARK)]                    # brows, lash line, hair (seeded)
BRIDE = [
 ('#515FC2', BLUE), ('#4E5BBF', BLUE), ('#425AC1', BLUE), ('#5062C1', BLUE),  # saree
 ('#3555C3', BLUE), ('#676EB6', BLUE), ('#244CC3', BLUE), ('#817AA1', BLUE), ('#AB989E', BLUE),
 ('#F1CE7E', GOLD), ('#F3D286', GOLD), ('#F3CF78', GOLD), ('#E8C380', GOLD),  # dupatta, border, jewellery
 ('#F4D06B', GOLD), ('#F0D29C', GOLD),
 ('#F7EBD6', WHITE), ('#F8F0E4', WHITE), ('#F2E0C3', WHITE),                  # blouse, jasmine
 ('#EEC6A0', SKIN), ('#C29F85', SKIN), ('#D3AD7D', SKIN),                    # face, arms
 ('#6D4F39', DARK), ('#3A2A20', DARK), ('#241A14', DARK),                    # hair, brows, eyeliner (seeded)
 ('#C8646E', RED), ('#C0303A', RED), ('#D0505A', RED), ('#E37577', RED),   # lips, bindi (bindi measured)
 ('#6C4E34', DARK), ('#6B471F', DARK)                                        # brows (measured)
 ]   # NOT seeding the eyelid sheen #F4E7D5 as skin: it sits on the blouse white, so a body-wide seed
     # would turn blouse to skin. Barring white inside her face box is enough -- the lids fall to skin.

d = np.load(J/'couple_fused.npz'); v, f, vc, who = d['v'], d['f'], d['c'], d['who']
fc = vc[f].mean(1); fw = np.round(who[f].mean(1)).astype(int); n = len(f)
hx = lambda hs: np.array([[int(h[i:i+2],16) for i in (1,3,5)] for h in hs], float)
feat = colorspace.srgb_to_lab(fc)*[.5,1,1]
cost = np.zeros((n, 6))
for k, table in ((0, GROOM), (1, BRIDE)):
    m = fw == k
    seed = colorspace.srgb_to_lab(hx([t[0] for t in table]))*[.5,1,1]; route = np.array([t[1] for t in table])
    for s in range(6):
        cost[m, s] = (np.linalg.norm(feat[m][:,None]-seed[route==s][None], axis=2).min(1)
                      if (route==s).any() else 1e3)
# the groom wears no blue, and the bride's red is lips and bindi only
cost[(fw == 0), BLUE] = 1e3
cen = v[f].mean(1)
cost[(fw == 1) & (cen[:,2] < 105), RED] = 1e3

# FACE BOXES. The first pass lost the bride's eyebrows, her bindi and gave her
# white eyelids. The brows were routed dark correctly -- they measure #6C4E34,
# her hair's family -- and then the graph cut's smoothing swallowed the thin
# strokes and the 3 mm2 speckle pass flipped what was left to skin: a brow is a
# small dark island in skin, which is exactly what that rule removes. The bindi
# went the same way. The lids carry a pale sheen (#F4E7D5) that matches her
# blouse white almost exactly.
# So inside each face: no white on hers (closed eyes, closed lips -- nothing on
# her face is white), smoothing at a third, and no speckle pass.
lmk = json.loads((J/'landmarks.json').read_text()); fgv = np.array(lmk['groom_facing'])
pk = json.loads((J/'picks.json').read_text()); kc = json.loads((J/'kiss_c3.json').read_text())
c0 = np.array(kc['bride_scale_centre']); sb = kc['bride_scale']
bindi = (np.array(pk['bride_bindi']) - c0)*sb + c0
lips = np.array(pk['groom_lips_front']) - fgv*kc['groom_head_back_mm']
lat = np.array([-fgv[1], fgv[0], 0.0])
rb = cen - bindi; rg = cen - lips
bface = (fw == 1) & (np.abs(rb @ lat) < 7.0) & (rb[:,2] > -11.0) & (rb[:,2] < 3.5) & ((rb @ -fgv) > -5.0)
gface = (fw == 0) & (np.abs(rg @ lat) < 8.0) & (rg[:,2] > -5.0) & (rg[:,2] < 11.0) & ((rg @ fgv) > -6.0)
face = bface | gface
cost[bface, WHITE] = 1e3
print('face boxes: bride %d faces, groom %d faces' % (bface.sum(), gface.sum()), flush=True)
area = meshutil.face_areas(v, f); U = cost*area[:,None]
mesh = trimesh.Trimesh(v, f, process=False)
ei, ej = mesh.face_adjacency.T
edges = mesh.face_adjacency_edges
length = np.linalg.norm(v[edges[:,0]] - v[edges[:,1]], axis=1)
angle = np.degrees(mesh.face_adjacency_angles)
weight = 2.2*length*np.exp(-(angle/35)**2)
weight[face[ei] & face[ej]] *= 0.33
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

# speckle passes, same rules as the barista: symmetric under 3 mm2, then the
# directional skin-inside-hair heal (skin is never an island in hair; hair is
# an island in skin at every brow)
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
    if face[comp].any(): continue            # facial features ARE small islands
    cnt = np.bincount(bnd, minlength=6); k = int(cnt.argmax())
    if cnt[k] >= 0.70*len(bnd): lab[comp] = k; moved += len(comp)
print('speckle clean: moved %d faces' % moved, flush=True)
healed = 0
for cur, comp, bnd in components(lambda l: l == SKIN):
    if not bnd or area[comp].sum() > 12.0: continue
    cnt = np.bincount(bnd, minlength=6)
    if cnt[DARK] >= 0.95*len(bnd): lab[comp] = DARK; healed += len(comp)
print('skin-inside-hair: healed %d faces' % healed, flush=True)

np.save(J/'labels.npy', lab.astype(np.int32))
pct = {PAL[i]: round(100*area[lab==i].sum()/area.sum(), 2) for i in range(6)}
for i in range(6):
    m = lab == i
    print('  %-13s %-8s %5.2f%%  z %.0f..%.0f' % (NAMES[i], PAL[i], 100*area[m].sum()/area.sum(),
          cen[m][:,2].min(), cen[m][:,2].max()), flush=True)
json.dump({'palette': PAL, 'names': NAMES, 'area_percent': pct}, open(J/'color.json','w'), indent=2)
