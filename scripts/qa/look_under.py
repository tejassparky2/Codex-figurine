"""look_under.py MESH.npz OUTDIR : the model turned upside down, so its undersides are lit; 22 mm tiles straight from below + 45 deg round"""
import sys,numpy as np; from pathlib import Path; R=Path(__file__).resolve().parents[2]; sys.path[:0]=[str(R/'scripts')]; import npz_store
z=dict(np.load(sys.argv[1])); v=z['v'].astype(np.float32).copy(); v[:,1]*=-1; v[:,2]*=-1; v[:,2]-=v[:,2].min(); np.savez(sys.argv[2],v=v,f=z['f'],l=z['l']); print(sys.argv[2],v.min(0),v.max(0))
