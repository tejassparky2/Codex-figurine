import sys, numpy as np
sys.path.insert(0, "tools"); import rv, pal
rv.GREY = 7
a = np.load("fix_saint.npz"); b = np.load("r5m_saint.npz")
ka = rv.Look(a["v"], a["f"], a["l"].astype(np.int16), pal.PREVIEW_HEX); kb = rv.Look(b["v"], b["f"], b["l"].astype(np.int16), pal.PREVIEW_HEX)
t = []
for c, h, y, el in (([2, -14, 58], 10, 0, 0), ([2, -14, 58], 10, 35, 0), ([2, -14, 58], 10, -35, 0), ([2, -14, 58], 10, 0, 45),
                    ([0, -10, 116], 6, 0, 0), ([0, -10, 116], 6, 35, 0), ([0, -10, 116], 6, -35, 0), ([0, -10, 116], 6, 60, 0)):
    t.append(rv.label(ka.shot(np.array(c, float), h, y, el, 420, mode="lit")[0], f"before {c} y{y} el{el}"))
    t.append(rv.label(kb.shot(np.array(c, float), h, y, el, 420, mode="lit")[0], f"after y{y} el{el}"))
    t.append(rv.label(kb.shot(np.array(c, float), h, y, el, 420, mode="grey")[0], "clay"))
rv.grid(t, 6).save("look/lapface.jpg", quality=88)
