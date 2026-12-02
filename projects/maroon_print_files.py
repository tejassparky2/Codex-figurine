"""Turn labels_true.npy (6 filaments) into the U1 print file (4 toolheads + 2 filament swaps) and the paint list.

Run inside <job>/print_maroon:  python ../../maroon_print_files.py
U1 plan (user, 2026-11-18): T1 white, T2 red -> black at pause 2, T3 Imperial Red, T4 gold -> skin at pause 1.
Pause 1 = lowest skin vertex; pause 2 = lowest black vertex. Gold touching layers at/above pause 1 and red touching
layers at/above pause 2 print WHITE and are hand-painted (gold / red). Lips, bindi, tilak never print maroon.
"""
import json, sys, numpy as np
sys.path.insert(0, '../../../scripts'); import mesh3mf, meshutil
import os
d = np.load(os.environ.get('MESH', 'bust_r.npz')); v, f = d['v'], d['f']; lab = np.load(os.environ.get('LABELS', 'labels_true.npy')).copy()
W, K, R, M, S, G = range(6); area = meshutil.face_areas(v, f)
fz = v[f][:, :, 2]; zlo, zhi = fz.min(1), fz.max(1)
# lone black flecks far below the hair are shadow: give them maroon / red by side (0.1 mm2 at x 18, z 76)
import os
lowk = (lab == K) & (zlo < float(os.environ.get("BLACK_FLOOR", "76.4")))
lab[lowk] = np.where(v[f[lowk]].mean(1)[:, 0] > 0, M, R)
Z1 = np.floor(zlo[lab == S].min() * 10) / 10
Z2 = np.floor(zlo[lab == K].min() * 10) / 10
assert Z1 < Z2
paint_gold = (lab == G) & (zhi >= Z1); paint_red = (lab == R) & (zhi >= Z2)
slot = np.full(len(f), -1)
slot[lab == W] = 0; slot[paint_gold | paint_red] = 0
slot[((lab == R) & ~paint_red) | (lab == K)] = 1
slot[lab == M] = 2
slot[((lab == G) & ~paint_gold) | (lab == S)] = 3
assert (slot >= 0).all()
# hard checks: nothing on T2 needs black below pause 2 or red above it; same for T4 gold / skin around pause 1
assert not ((slot == 1) & (lab == R) & (zhi >= Z2)).any() and not ((slot == 1) & (lab == K) & (zlo < Z2)).any()
assert not ((slot == 3) & (lab == G) & (zhi >= Z1)).any() and not ((slot == 3) & (lab == S) & (zlo < Z1)).any()
np.save('labels_print.npy', slot.astype(np.int32)); np.save('labels_true_final.npy', lab.astype(np.int32))
true_pal = ['#F1ECE1', '#0E0E10', '#BB1E10', '#6E0B05', '#DEA485', '#FFCC33']
true_names = ['Pure White', 'Black', 'Nuclear Red', 'Imperial Red', 'Apricot', 'Bahama Yellow']
print_pal = ['#F1ECE1', '#BB1E10', '#6E0B05', '#FFCC33']
print_names = ['T1 Pure White', 'T2 Nuclear Red -> Black at %.1f mm' % Z2, 'T3 Imperial Red', 'T4 Bahama Yellow -> Apricot at %.1f mm' % Z1]
mesh3mf.write_colorgroup_3mf('output/garland_maroon_150mm_U1.3mf', v, f, slot, print_pal, name='garland_maroon_U1')
mesh3mf.write_obj_mtl('output/garland_maroon_150mm_U1.obj', v, f, slot, print_pal, name='garland_maroon_U1')
mesh3mf.write_colorgroup_3mf('output/garland_maroon_150mm_6colour.3mf', v, f, lab, true_pal, name='garland_maroon_6colour')
mesh3mf.write_obj_mtl('output/garland_maroon_150mm_6colour.obj', v, f, lab, true_pal, name='garland_maroon_6colour')
np.savez_compressed('render_mesh.npz', v=v, f=f); np.save('labels.npy', lab.astype(np.int32))
json.dump({'palette': true_pal, 'names': true_names}, open('color.json', 'w'), indent=2)
pct = lambda m: round(float(100 * area[m].sum() / area.sum()), 2)
info = {'height_mm': 150, 'pause_1_mm': float(Z1), 'pause_1': 'T4: unload Bahama Yellow (gold), load Apricot (skin)',
        'pause_2_mm': float(Z2), 'pause_2': 'T2: unload Nuclear Red, load Black',
        'print_slots': {print_names[i]: pct(slot == i) for i in range(4)},
        'true_colours': {true_names[i]: pct(lab == i) for i in range(6)},
        'paint_gold_mm2': round(float(area[paint_gold].sum()), 1), 'paint_red_mm2': round(float(area[paint_red].sum()), 1),
        'gold_printed_mm2': round(float(area[(lab == G) & ~paint_gold].sum()), 1)}
json.dump(info, open('output/print_plan.json', 'w'), indent=2); print(json.dumps(info, indent=2))
