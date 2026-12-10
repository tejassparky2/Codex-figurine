"""rough per-face colour class from the Tripo texture rgb (render only; A2 colours properly).
0 skin 1 black 2 white 3 gold 4 silver 5 red"""
import numpy as np
PROTO = np.array([[205, 140, 95], [30, 30, 32], [240, 236, 225], [225, 170, 40], [175, 172, 172], [190, 20, 25]], float)
def face_rgb(f, vrgb):
    return vrgb[f].astype(np.float32).mean(1)
def classes(frgb):
    d = ((frgb[:, None, :] - PROTO[None]) ** 2).sum(-1)
    return d.argmin(1).astype(np.int16)
