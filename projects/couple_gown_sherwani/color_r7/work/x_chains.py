import sys, numpy as np
sys.path.insert(0, '.')
import r6, csmooth
d = r6.load(sys.argv[1]); box = np.array([float(x) for x in sys.argv[2].split(',')])
cen = d['v'][d['f']].mean(1)
may = ((cen >= box[0::2]) & (cen <= box[1::2])).all(1)
ch, topo, eid = csmooth.get_chains(d['v'], d['f'], d['l'], may & ~d['protect'], int(sys.argv[3]), int(sys.argv[4]))
for c in sorted(ch, key=lambda c: -c['length'])[:25]:
    P = c['P']
    print(f"len {c['length']:6.2f} closed {c['closed']!s:5} start {np.round(P[0],1)} end {np.round(P[-1],1)} zr {P[:,2].min():.1f}-{P[:,2].max():.1f} xr {P[:,0].min():.1f}-{P[:,0].max():.1f}")
