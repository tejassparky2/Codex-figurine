"""under.py OLD.npz NEW.npz : black (1) left on the dog's flat underside -> Light Beige (6). Nobody sees it (glued on the base) and it cost a colour change in many low layers. Paint only. (2026-12-23)"""
import sys, numpy as np
z = dict(np.load(sys.argv[1], allow_pickle=True)); v, f, l = z['v'], z['f'], z['l'].copy(); top = v[f][..., 2].max(1); s = (l == 1) & (top < 1.0)
A = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2
print('faces', s.sum(), 'mm2', A[s].sum().round(1), '| of it not on the flat cut', A[s & (top > .05)].sum().round(2)); l[s] = 6; z['l'] = l; z['parent'] = np.arange(len(f)); np.savez_compressed(sys.argv[2], **z)
