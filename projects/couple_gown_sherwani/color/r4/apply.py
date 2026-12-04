"""Couple round 4: paint the head designs (r4/NAME/cls.npy) onto the whole mesh.
For each head: move the mesh into its head frame, decal_refine twice (whole face window at --levels 0 = repaint every
face the camera sees), move back.  Topology unchanged, so relabel_parts.py can copy it onto the parts; the eye and
teeth windows at --levels 2 (sub-triangle edges) run on each PART afterwards (r4/part_decal.py).
usage: apply.py in.npz out.npz          (whole couple, 150 mm frame, v f l parent)"""
import json, subprocess, sys, numpy as np
PY = sys.executable
DR = r'C:\Users\tejas\Documents\figurines\projects\white_tee_jeans\color\tools\decal_refine.py'
src, dst = sys.argv[1], sys.argv[2]
D = json.load(open('r4/design.json'))
cur = src
for name in ('groom', 'bride'):
    fr = json.load(open('r4/%s/frame.json' % name)); o = np.array(fr['origin']); M = np.array(fr['M'])
    X0, X1, Z0, Z1 = fr['win']; PPM = fr['ppm']
    z = dict(np.load(cur)); z['v'] = (z['v'] - o) @ M.T + np.array([0, 0, 100.])
    np.savez('r4/_%s_in.npz' % name, **z)
    cam = ['--cam', str(X0), str(Z1), str(PPM)]
    a = [PY, DR, 'r4/_%s_in.npz' % name, 'r4/%s/cls.npy' % name, 'r4/%s/ids.npy' % name, 'r4/_%s_a.npz' % name] + cam
    a += ['--win', str(X0 + 0.5), str(X1 - 0.5), str(Z0 + 0.5), str(Z1 - 0.5), '--levels', '0', '--min-mm2', '0.08']
    print(' '.join(a[2:])); subprocess.run(a, check=True)
    z = dict(np.load('r4/_%s_a.npz' % name)); z['v'] = (z['v'] - np.array([0, 0, 100.])) @ M + o
    cur = 'r4/_%s_out.npz' % name; np.savez(cur, **z)
z = dict(np.load(cur)); np.savez(dst, **z)
s = dict(np.load(src)); print('done: %d -> %d faces; bounds %s .. %s (was %s .. %s)' % (
    len(s['f']), len(z['f']), z['v'].min(0).round(3), z['v'].max(0).round(3), s['v'].min(0).round(3), s['v'].max(0).round(3)))
