"""r7b_stubblack.py IN.npz PATCH.npy OUT.npz : coordinator fallback (r7b row 3): the membrane on her right eye's outer stubs moved them only
median 0.02 / max 0.26 mm (their tips are tied to the eyeball, so the saw-tooth outline stays), so the stub faces (the membrane patch)
are painted black: they merge into the lash band as one solid shape, no white between the teeth at L35 / L60."""
import sys, numpy as np
z = dict(np.load(sys.argv[1])); pt = np.load(sys.argv[2]); L = z["l"].copy(); V = z["v"]; F = z["f"]
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); ch = pt & (L != 1)
print(f"stub faces {pt.sum()}, -> black {ch.sum()} faces {A[ch].sum():.2f} mm2 (from white {A[ch & (L == 2)].sum():.2f}, skin {A[ch & (L == 0)].sum():.2f})")
L[ch] = 1; z["l"] = L; np.savez(sys.argv[3], **z)
