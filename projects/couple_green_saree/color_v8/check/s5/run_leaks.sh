cd /c/Users/tejas/Documents/figurines/projects/couple_green_saree/color_v8
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
$PY - <<'PYEOF'
import numpy as np
for tag, src in (("s4b", "work/final_s4.npz"), ("s5", "work/final_s5.npz")):
    z = np.load(src)
    for who, pid in (("groom", 0), ("bride", 1)):
        m = z["person"] == pid; F = z["f"][m]; u, inv = np.unique(F, return_inverse=True)
        np.savez(f"check/s5/{tag}_{who}.npz", v=z["v"][u], f=inv.reshape(-1, 3), l=z["l"][m], protect=z["protect"][m])
print("split ok")
PYEOF
for who in groom bride; do
  ($PY leaks.py check/s5/s4b_$who.npz 0 check/s5/leaks_s4b_$who > check/s5/leaks_s4b_$who.log 2>&1) &
  $PY leaks.py check/s5/s5_$who.npz 0 check/s5/leaks_s5_$who > check/s5/leaks_s5_$who.log 2>&1
  wait
done
echo LEAKS_DONE
