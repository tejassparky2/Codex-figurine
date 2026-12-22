"""dbg.py ORIG PATCH.npy M1 OUT: debug colours (patch black, eyeball white, other thin blue, thin<0.7 yellow) on both geometries."""
import sys, numpy as np; sys.path.insert(0, __file__.rsplit("dbg.py", 1)[0]); import e0
z = dict(np.load(sys.argv[1])); V = z["v"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); C = V[F].mean(1); pm = np.load(sys.argv[2])
eyes = [np.array(e0.EYE3D[k]) for k in "lr"]; em = e0.RD.EmbreeIds(V, F); th = e0.thin_all(em, V, F, C, eyes); th7 = e0.thin_all(em, V, F, C, eyes, thk=0.7)
D = np.zeros(len(F), np.int16); D[th7] = 4; D[th] = 3
for k in "lr": D[e0.eyeball(e0.Eye(k), V, F, L, C, th)] = 2
D[pm] = 1
for src, o in ((sys.argv[1], "_a"), (sys.argv[3], "_b")):
    y = dict(np.load(src)); y["l"] = D; np.savez(sys.argv[4] + o + ".npz", **y)
