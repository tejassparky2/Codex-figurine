"""Fold stray specks that sit below where a filament legitimately starts into
their neighbours: dark brown on the bride below z 100 (gaps between the jasmine
on her braid, ~13 mm2) and skin below z 60 (~2 mm2). They are invisible on the
model and they cost a toolhead for 40-60 mm of extra height."""
import numpy as np, trimesh, json, sys
sys.path.insert(0, '../../../../scripts'); import meshutil
d = np.load('couple_fused.npz'); v, f, who = d['v'], d['f'], d['who']; lab = np.load('labels.npy').astype(np.int32)
cen = v[f].mean(1); fw = np.round(who[f].mean(1)).astype(int); z = cen[:,2]
bad = ((lab == 1) & (fw == 1) & (z < 100)) | ((lab == 4) & (z < 60))
print('stray faces', bad.sum())
ei, ej = trimesh.Trimesh(v, f, process=False).face_adjacency.T
for it in range(60):
    if not bad.any(): break
    votes = np.zeros((len(f), 6))
    ok_j = ~bad[ej]; np.add.at(votes, ei[ok_j], np.eye(6)[lab[ej[ok_j]]])
    ok_i = ~bad[ei]; np.add.at(votes, ej[ok_i], np.eye(6)[lab[ei[ok_i]]])
    can = bad & (votes.sum(1) > 0)
    lab[can] = votes[can].argmax(1); bad[can] = False
print('left after %d sweeps: %d' % (it, bad.sum()))
np.save('labels.npy', lab)
area = meshutil.face_areas(v, f); PAL = json.load(open('color.json'))
PAL['area_percent'] = {PAL['palette'][i]: round(100*area[lab==i].sum()/area.sum(), 2) for i in range(6)}
json.dump(PAL, open('color.json', 'w'), indent=2); print(PAL['area_percent'])
