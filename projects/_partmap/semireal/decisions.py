"""Area of differences that come from JOB decisions the art/texture cannot show (local helper, semireal test)."""
import numpy as np, json
def load(j):
    z = np.load(f'projects/_partmap/semireal/{j}/diff.npz'); V = z['v'].astype(float); F = z['f']; C = V[F].mean(1)
    A = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    ok = z['ok']; p = z['pred']; t = z['truth']; return C, A, ok, ok & (p != t), p, t
out = {}
C, A, ok, bad, p, t = load('krishna_flute_seated')   # skin black white gold yellow green
back = bad & (C[:, 1] > 12) & (C[:, 2] > 15) & (C[:, 2] < 75) & np.isin(t, [4, 5]) & np.isin(p, [4, 5])
h = json.load(open('projects/_partmap/semireal/krishna_flute_seated/heads.json'))[0]; o = np.array(h['origin']); u = np.array(h['up']); r = np.array(h['right']); s = h['iod']
q = C - o; tilak = bad & (t == 3) & (q @ u > 0.3 * s) & (q @ u < 2.6 * s) & (np.abs(q @ r) < 0.6 * s)
out['krishna_flute_seated'] = {'back panel green (job choice; texture yellow)': A[back].sum(), 'tilak gold (painted flat by design)': A[tilak].sum(), 'compared': A[ok].sum(), 'bad': A[bad].sum()}
C, A, ok, bad, p, t = load('football_dad_son')   # skin black white blue orange
boot = bad & (t == 4) & (C[:, 0] < -25) & (C[:, 1] > 35) & (C[:, 2] < 50)
watch = bad & (t == 4) & (np.linalg.norm(C - np.array([-39.8, -43.0, 77.0]), axis=1) < 9)
out['football_dad_son'] = {'back boot sole orange (job choice)': A[boot].sum(), 'dad watch orange (owner; texture black)': A[watch].sum(), 'compared': A[ok].sum(), 'bad': A[bad].sum()}
C, A, ok, bad, p, t = load('couple_green_saree')
nath = bad & (np.linalg.norm(C - np.array([17.5, -8.0, 171.5]), axis=1) < 2.5)
out['couple_green_saree'] = {'Tripo nose ring removed + nath redesigned (geometry)': A[nath].sum(), 'compared': A[ok].sum(), 'bad': A[bad].sum()}
for j, d in out.items():
    dec = sum(v for k, v in d.items() if k not in ('compared', 'bad'))
    d['differs_pct_without_decisions'] = 100 * (d['bad'] - dec) / d['compared']
    print(j, {k: round(float(v), 2) for k, v in d.items()})
json.dump({j: {k: round(float(v), 2) for k, v in d.items()} for j, d in out.items()}, open('projects/_partmap/semireal/decisions.json', 'w'), indent=1)
