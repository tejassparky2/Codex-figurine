"""r1n shared (copy of color_r1m/m_common.py; load_m falls back to color_r1m/work for r1m tags): inputs color_r1k/work/<who>_li.npz (keys v f l cap, part frame) + masks; working frame via r1d (hc.load).
Labels 0 skin 1 black 2 white 3 gold 4 green 5 red."""
import sys
from pathlib import Path
import numpy as np
M = Path(__file__).resolve().parent
JOBD = M.parent
sys.path.insert(0, str(JOBD / "color_r1h"))
import h_common as hc  # noqa
from h_common import r6, hmap, relief, rv, r1e  # noqa
WORK = M / "work"; REN = M / "renders"; CHK = M / "check"
K = JOBD / "color_r1k" / "work"
SKIN, BLACK, WHITE, GOLD, GREEN, RED = range(6)
HEX = ["#E6BAA8"] + list(rv.HEXPV[1:])


import importlib.util as _ilu
def _load_mod(name, path):
    sp = _ilu.spec_from_file_location(name, str(path)); mo = _ilu.module_from_spec(sp); sp.loader.exec_module(mo); return mo
RL = _load_mod("relief_r1", JOBD / "color_r1" / "work" / "relief.py")
csmooth = _load_mod("csmooth_r8", hc.ROOT / "projects/couple_gown_sherwani/color_r8/csmooth.py")
from pipeline import conforming_cut as CC  # noqa


def load_li(who):
    z = hc.load(who, K / f"{who}_li.npz")
    mk = np.load(K / f"{who}_li_masks.npz")
    m = {k: mk[k] for k in mk.files}
    return z, m


R1M = JOBD / "color_r1m" / "work"


def load_m(who, tag):
    d = WORK if (WORK / f"{who}_{tag}.npz").exists() else R1M
    z = hc.load(who, d / f"{who}_{tag}.npz")
    mk = np.load(d / f"{who}_{tag}_masks.npz")
    return z, {k: mk[k] for k in mk.files}


def save_m(who, tag, z, m):
    hc.save(WORK / f"{who}_{tag}.npz", {k: z[k] for k in ("V", "v", "f", "l", "cap")}, who)
    np.savez(WORK / f"{who}_{tag}_masks.npz", **m)
