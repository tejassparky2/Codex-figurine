"""Her face frame (owner 2026-11-28: "why her eye and pupil sizes are still different"): her head is turned ~34 deg toward
him and rolled ~14 deg, so eyes drawn in the world front view are foreshortened differently. Frame: origin = between the
eyes, u = eye axis (her right eye -> left eye), w = up, d = into the face (camera looks along +d).
Writes ff.json (origin + rotation). Library: to_ff(P), from_ff(Q)."""
import numpy as np, json, os
FN = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ff.json')
if os.path.exists(FN):
    J = json.load(open(FN)); O = np.array(J['o']); R = np.array(J['R'])
def to_ff(P): return (P - O) @ R.T            # columns: u (right on screen = her LEFT eye side), w (up), d (depth)
def from_ff(Q): return Q @ R + O
if __name__ == '__main__':
    eR = np.array([0.56, -7.19, 121.56]); eL = np.array([5.33, -10.09, 122.94])   # eye centres (measured on fixed12)
    nn = np.array([-0.584, -0.811, 0.026])                                       # face normal (cheeks + forehead)
    e1 = (eL - eR) / np.linalg.norm(eL - eR)
    n = nn - (nn @ e1) * e1; n /= np.linalg.norm(n)                              # outward face normal, perpendicular to the eye axis
    up = np.cross(e1, -n); up = up if up[2] > 0 else -up
    d = -n                                                                       # into the face
    R = np.array([e1, up, d]); O = (eR + eL) / 2
    json.dump({'o': O.tolist(), 'R': R.tolist()}, open(FN, 'w'))
    print('frame: u', e1.round(3), 'w', up.round(3), 'd', d.round(3), 'origin', O.round(2))
