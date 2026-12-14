"""count qa_az spots on a face (within R mm of the head-frame origin; part coords = whole z - 1.0).
usage: face_spots.py qa.json who [R]"""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); import v8
q = json.load(open(sys.argv[1])); who = sys.argv[2]; R = float(sys.argv[3]) if len(sys.argv) > 3 else 12.0
o = np.asarray(v8.heads()[who]["origin"], float) - np.array([0, 0, 1.0])
f = [s for s in q["spots"] if np.linalg.norm(np.asarray(s["at"], float) - o) < R]
print(who, sys.argv[1], "status", q["status"], "spots", len(q["spots"]), "face spots", len(f),
      "face score sum", round(sum(s["score"] for s in f), 2))
for s in f[:8]:
    print("  ", s["rank"], round(s["score"], 2), s["checks"], np.round(s["at"], 1).tolist())
