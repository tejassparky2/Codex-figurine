#!/usr/bin/env python3
"""Interactive menu driver for the figurine pipeline.

    python scripts/figurine.py                 # menu
    python scripts/figurine.py --job priya     # menu, job preselected
    python scripts/figurine.py --job priya --step 2      # jump straight to a step

You can enter the pipeline at ANY stage -- the menu shows what each step needs
and what it produces, and every step tells you the next one.  Nothing is
reimplemented here: each step shells out to the same script you would run by
hand, with the flags this project has measured to be correct.

Two rules this driver will not let you break:

  * The APPROVAL GATE.  Step 3 spends Tripo credits and refuses to run unless
    projects/<job>/approved/ holds the render a human chose.
  * VERIFICATION.  Every file this driver produces is rendered AND verified.

The render prompt carries the eye fix (EXP-029) for every client, always.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import ROOT, IMAGE_EXTS, ensure_dir  # noqa: E402

PY = sys.executable
S = Path(__file__).resolve().parent
PROJECTS = ROOT / "projects"

# --------------------------------------------------------------------------
# The eye fix, EXP-029.  Tripo's texture bake plus ~22x vertex under-sampling
# destroys small features: the sclera has to be LARGE and FLAT in the source art
# or it does not exist in the model, and no Stage 4 knob can create it.
# This text goes into every stylised render, for every client.
# --------------------------------------------------------------------------
EYE_PROMPT = (
    "EYES ARE THE TOP PRIORITY AFTER LIKENESS: make the eyes large and "
    "oversized like a collectible toy figurine, clearly bigger than realistic "
    "proportions. Each eye must show a broad area of PURE BRIGHT WHITE sclera "
    "on BOTH sides of the iris -- flat, matte, pure white, with no grey tint, "
    "no shading and no glossy reflection washing across it. The iris and pupil "
    "must be solid very dark brown or black, maximum contrast against the "
    "white. Add a bold dark eyelash line above each eye. The whites of the "
    "eyes must still read as clean white when the figure is viewed small, from "
    "two metres away.\n"
    "HAIR: solid dark, no ombre and no lighter tips -- tips that fade lighter "
    "cannot be reproduced in filament and print as stray skin-coloured strands."
)

EYE_PROMPT_KEEP = (
    "CRITICAL: preserve the large oversized eyes with their broad areas of "
    "PURE BRIGHT WHITE matte sclera on both sides of the dark iris. Do not "
    "shrink the eyes, do not shade or grey the whites, do not add glossy "
    "reflections over them. Keep the hair solid dark with no lighter tips. "
    "Keep every clothing colour exactly as it is."
)

DEFAULT_HEIGHT = 120.0

# How hard to damp region size when choosing palette colours. 1.0 = weight
# purely by surface area, which loses small regions; 0.0 = ignore size, which
# over-serves noise. 0.5 is what recovered a face that a robe had swallowed.
SALIENCY_ALPHA = 0.5


# --------------------------------------------------------------------------
# small console helpers
# --------------------------------------------------------------------------
def say(msg=""):
    print(msg, flush=True)


def rule(title=""):
    say("\n" + "=" * 72)
    if title:
        say(title)
        say("=" * 72)


def ask(prompt, default=None):
    suffix = f" [{default}]" if default not in (None, "") else ""
    try:
        got = input(f"{prompt}{suffix}: ").strip()
    except EOFError:
        got = ""
    return got or (default if default is not None else "")


def ask_yes(prompt, default=True):
    d = "Y/n" if default else "y/N"
    got = ask(f"{prompt} ({d})", "").lower()
    if not got:
        return default
    return got.startswith("y")


def run(args, why=""):
    """Run one pipeline script, echoing the exact command."""
    printable = " ".join(str(a) for a in args)
    rule(f"$ {printable}")
    if why:
        say(why + "\n")
    r = subprocess.run([str(a) for a in args])
    if r.returncode != 0:
        say(f"\n!! step FAILED (exit {r.returncode}).  Nothing after this ran.")
        return False
    return True


def images_in(d: Path):
    if not d.is_dir():
        return []
    return sorted(p for p in d.iterdir() if p.suffix.lower() in IMAGE_EXTS)


# --------------------------------------------------------------------------
# job handling
# --------------------------------------------------------------------------
def job_dirs(job: str):
    b = PROJECTS / job
    return {
        "base": b, "input": b / "input", "extracted": b / "extracted",
        "nobg": b / "nobg", "renders": b / "renders",
        "fixed": b / "renders_fixed", "approved": b / "approved",
        "models": b / "models", "split": b / "models" / "split",
    }


def pick_job(preset: str | None) -> str:
    if preset:
        ensure_dir(PROJECTS / preset / "input")
        return preset
    ensure_dir(PROJECTS)
    existing = sorted(p.name for p in PROJECTS.iterdir() if p.is_dir())
    if existing:
        say("\nexisting jobs:")
        for i, n in enumerate(existing, 1):
            say(f"   {i}) {n}")
        say("   n) new job")
        got = ask("pick a job by number, or n for new", "n")
        if got.isdigit() and 1 <= int(got) <= len(existing):
            return existing[int(got) - 1]
    name = ""
    while not name:
        name = ask("new job name (short slug, e.g. priya-oct12)").strip()
        name = "".join(c for c in name if c.isalnum() or c in "-_")
    ensure_dir(PROJECTS / name / "input")
    say(f"  -> projects/{name}/  created")
    return name


def status(job: str):
    d = job_dirs(job)
    rule(f"job: {job}")
    def n(p):
        return len(images_in(p))
    say(f"  input/          {n(d['input']):3d} photo(s)")
    say(f"  nobg/           {n(d['nobg']):3d}")
    say(f"  renders_fixed/  {n(d['fixed']):3d}   <- what you show the client")
    say(f"  approved/       {n(d['approved']):3d}   <- the approval gate")
    if d["models"].is_dir():
        glb = sorted(d["models"].glob("*_textured.glb"))
        geo = sorted(d["models"].glob("*_geometry.3mf"))
        col = [p for p in d["models"].glob("*.3mf")
               if not p.name.endswith(("_geometry.3mf", "_painted.3mf"))]
        pai = sorted(d["models"].glob("*_painted.3mf"))
        say(f"  models/         {len(glb)} textured GLB, {len(geo)} geometry 3MF, "
            f"{len(col)} coloured 3MF, {len(pai)} Bambu project")
    else:
        say("  models/         -")


def pick_file(paths, what):
    paths = list(paths)
    if not paths:
        return None
    if len(paths) == 1:
        say(f"  using {what}: {paths[0].name}")
        return paths[0]
    say(f"\n  which {what}?")
    for i, p in enumerate(paths, 1):
        say(f"   {i}) {p.name}")
    got = ask("  number", "1")
    try:
        return paths[int(got) - 1]
    except Exception:
        return paths[0]


# --------------------------------------------------------------------------
# palette
# --------------------------------------------------------------------------
def srgb_to_lab(rgb):
    import numpy as np
    a = np.asarray(rgb, float) / 255.0
    a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124, 0.3576, 0.1805],
                  [0.2126, 0.7152, 0.0722],
                  [0.0193, 0.1192, 0.9505]])
    x = a @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(x > 0.008856, np.cbrt(x), 7.787 * x + 16 / 116)
    L = 116 * f[..., 1] - 16
    A = 500 * (f[..., 0] - f[..., 1])
    B = 200 * (f[..., 1] - f[..., 2])
    return L, A, B


def suggest_palette(img: Path, n_mid: int = 3):
    """k-means seed over the art, with black and white forced in.

    Per gist 5.1 the raw cluster means come back shading-averaged and muddy --
    this is a SEED to clean up by eye, not a final answer.  Black and white are
    forced because the features that need them (hair/brows/lashes/irises, and
    the sclera) are small in area and k-means will not spend a cluster on them,
    but they matter more than their pixel count.
    """
    import numpy as np
    from PIL import Image
    from scipy.cluster.vq import kmeans2

    a = np.asarray(Image.open(img).convert("RGB")).reshape(-1, 3)
    a = a[~((a > 242).all(axis=1))]                       # drop the white bg
    L, A, B = srgb_to_lab(a)
    C = np.hypot(A, B)
    mid = a[(L > 22) & (L < 88)]                          # ignore near-black/white
    if len(mid) < 1000:
        mid = a
    np.random.seed(0)
    s = mid[np.random.choice(len(mid), min(60000, len(mid)), replace=False)]
    cent, lbl = kmeans2(s.astype(float), n_mid, minit="++", seed=1)
    order = np.argsort(srgb_to_lab(cent)[0])
    pal = ["#1E1611"] + [
        "#%02X%02X%02X" % tuple(int(v) for v in cent[i]) for i in order
    ] + ["#F2F0EA"]
    return pal


def palette_from_model(glb: Path, n: int = 5):
    """Derive the palette from the MODEL's own texture, weighted by AREA.

    This is the faithful answer to "paint it like the input": the thing being
    quantised is the model's surface, so cluster the colour that is actually on
    that surface, and weight each sample by how much surface it covers. A
    palette seeded from the source PNG instead weights by *pixel* count, which
    over-serves whatever faced the camera and under-serves everything else.

    Returns (palette, mean_dE) where mean_dE is the area-weighted CIE76 error
    of quantising the model to this palette -- i.e. how far from the input the
    print will actually be. Under ~10 reads as faithful; over ~20 means the
    slot count is genuinely too small for this subject.
    """
    import numpy as np
    from scipy.cluster.vq import kmeans2
    from glbread import load_colored

    v, f, col = load_colored(str(glb))[:3]
    col = np.asarray(col, float)
    col = col * 255 if col.max() <= 1.0001 else col

    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    fa = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    w = np.zeros(len(v))
    for k in range(3):
        np.add.at(w, f[:, k], fa / 3.0)
    w = np.maximum(w, 0)
    if w.sum() <= 0:
        w = np.ones(len(v))

    L, A, B = srgb_to_lab(col)
    lab = np.stack([L, A, B], 1)

    rng = np.random.default_rng(0)
    idx = rng.choice(len(v), size=min(120000, len(v)), replace=True,
                     p=w / w.sum())

    def mode_preserving(k):
        """Over-cluster, then merge the two CLOSEST centroids until k remain.

        Plain k-means minimises area-weighted error, so a small population sat
        far from everything else -- gold trim next to skin, eyes, a white beard
        -- gets swallowed by whatever large mass is nearest. Measured on a
        saffron figure: a single cluster held a clearly bimodal gold+skin
        family (C 20-38 and C 64-90, with an empty valley between).

        Merging by centroid distance instead of by population keeps distinct
        modes alive: a small cluster only merges when something is genuinely
        close to it, regardless of how little surface it covers.
        """
        k0 = min(max(4 * k, 16), 32)
        # SALIENCY DAMPING (alpha). Sampling proportional to raw area means the
        # over-clustering step never places a centroid inside a small region,
        # so no careful merging afterwards can recover it -- the mode was never
        # found. Measured on a saffron-robed figure: at alpha=1 the robe held
        # one 60% slot that had swallowed the face, and the print came out
        # entirely red; at alpha=0.5 it splits into robe 41.9% and face/torso
        # 19.0%. Saliency-aware quantisation is the documented fix for
        # k-means degrading exactly the small regions a viewer looks at.
        ws = w ** SALIENCY_ALPHA
        sidx = rng.choice(len(v), size=min(120000, len(v)), replace=True,
                          p=ws / ws.sum())
        cc, _ = kmeans2(lab[sidx], k0, minit="++", seed=1, iter=40)
        cc = cc[~np.isnan(cc).any(1)]
        # weight each seed cluster by the surface it owns
        dd = np.linalg.norm(lab[:, None, :] - cc[None, :, :], axis=2)
        own = dd.argmin(1)
        ww = np.array([w[own == i].sum() for i in range(len(cc))])
        keep = ww > 0
        cc, ww = cc[keep], ww[keep]
        while len(cc) > k:
            d2 = np.linalg.norm(cc[:, None, :] - cc[None, :, :], axis=2)
            np.fill_diagonal(d2, np.inf)
            i, j = np.unravel_index(d2.argmin(), d2.shape)
            tot = ww[i] + ww[j]
            cc[i] = (cc[i] * ww[i] + cc[j] * ww[j]) / tot
            ww[i] = tot
            cc = np.delete(cc, j, 0)
            ww = np.delete(ww, j, 0)
        return cc

    cent = mode_preserving(n)

    # nearest-centroid error over the whole surface, area weighted
    d = np.linalg.norm(lab[:, None, :] - cent[None, :, :], axis=2)
    near = d.argmin(1)
    dE = float((d[np.arange(len(v)), near] * w).sum() / w.sum())

    # Lab -> sRGB for the hex codes
    fy = (cent[:, 0] + 16) / 116
    fx = fy + cent[:, 1] / 500
    fz = fy - cent[:, 2] / 200
    def inv(t):
        return np.where(t ** 3 > 0.008856, t ** 3, (t - 16 / 116) / 7.787)
    xyz = np.stack([inv(fx) * 0.95047, inv(fy), inv(fz) * 1.08883], 1)
    M = np.array([[3.2406, -1.5372, -0.4986],
                  [-0.9689, 1.8758, 0.0415],
                  [0.0557, -0.2040, 1.0570]])
    rgb = xyz @ M.T
    rgb = np.where(rgb <= 0.0031308, rgb * 12.92,
                   1.055 * np.maximum(rgb, 0) ** (1 / 2.4) - 0.055)
    rgb = np.clip(rgb * 255, 0, 255)

    pal = ["#%02X%02X%02X" % tuple(int(x) for x in rgb[i]) for i in range(n)]

    def score(hexes):
        """Area-weighted CIE76 error of quantising the surface to `hexes`."""
        q = np.array([[int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)]
                      for h in hexes], float)
        qL, qA, qB = srgb_to_lab(q)
        qlab = np.stack([qL, qA, qB], 1)
        dd = np.linalg.norm(lab[:, None, :] - qlab[None, :, :], axis=2)
        nn = dd.argmin(1)
        err = float((dd[np.arange(len(v)), nn] * w).sum() / w.sum())
        sh = np.array([w[nn == i].sum() for i in range(len(hexes))]) / w.sum()
        return err, sh

    dE, share = score(pal)
    order = np.argsort(-share)
    say("\n  A) area-optimal -- the closest 5 filaments to the model surface:")
    for i in order:
        say(f"       {pal[i]}   {100*share[i]:5.1f}% of surface")
    say(f"     mean error dE = {dE:.1f}" + _verdict(dE))

    # Area-optimal ignores small features that carry the likeness: eyes, brows
    # and anything white. k-means will never spend a slot on 0.5% of surface,
    # but that 0.5% is the face. Offer the trade with both numbers on the table.
    has_dark = any(srgb_to_lab(np.array([[int(h[1:3], 16), int(h[3:5], 16),
                                          int(h[5:7], 16)]], float))[0][0] < 22
                   for h in pal)
    has_light = any(srgb_to_lab(np.array([[int(h[1:3], 16), int(h[3:5], 16),
                                           int(h[5:7], 16)]], float))[0][0] > 85
                    for h in pal)
    # How much genuinely light-neutral surface is there? Forcing a pure white
    # slot onto a model that has none spends a filament on nothing and starves
    # a real region -- measured on a saffron-robed figure, pure white took 0.05%
    # of surface while skin got pushed into the gold slot. So take the ends from
    # the model's OWN darkest and lightest populations, not from constants.
    # Prefer LOW-CHROMA extremes. The lightest surface by L alone is usually
    # light *skin*, which covers far more area than the thing you actually want
    # the slot for -- a white beard, a forehead mark, the sclera. Restricting to
    # low chroma finds the near-neutral end instead of the brightest warm tone.
    # Measured on a saffron figure: by-L alone gave #E4A675 (skin); low-chroma
    # gave the beard's real cream.
    Cv = np.hypot(A, B)
    def ends(mask):
        oo = np.argsort(L[mask])
        ww = w[mask][oo]
        cc = np.cumsum(ww) / max(ww.sum(), 1e-9)
        ids = np.nonzero(mask)[0][oo]
        return ids[cc <= 0.10], ids[cc >= 0.90]

    neutral = Cv < 25
    if w[neutral].sum() / w.sum() > 0.005:
        dark_sel, light_sel = ends(neutral)
    else:
        dark_sel, light_sel = ends(np.ones(len(L), bool))
    light_frac = float(w[(L >= 85) & (A ** 2 + B ** 2 < 144)].sum() / w.sum())

    def wmean_hex(sel):
        if len(sel) == 0:
            return None
        ww = w[sel][:, None]
        m_lab = (lab[sel] * ww).sum(0) / ww.sum()
        fy_ = (m_lab[0] + 16) / 116
        fx_, fz_ = fy_ + m_lab[1] / 500, fy_ - m_lab[2] / 200
        xyz_ = np.array([inv(fx_) * 0.95047, inv(fy_), inv(fz_) * 1.08883])
        r_ = xyz_ @ M.T
        r_ = np.where(r_ <= 0.0031308, r_ * 12.92,
                      1.055 * np.maximum(r_, 0) ** (1 / 2.4) - 0.055)
        return "#%02X%02X%02X" % tuple(int(x) for x in np.clip(r_ * 255, 0, 255))

    alt = None
    if not (has_dark and has_light) and n >= 4:
        say(f"\n  genuinely light-neutral surface on this model: "
            f"{100*light_frac:.2f}%"
            + ("  <- too little to deserve a slot; the light end will be taken "
               "from the model's own lightest tone instead"
               if light_frac < 0.5 else ""))
        cent2 = mode_preserving(n - 2)
        fy2 = (cent2[:, 0] + 16) / 116
        fx2, fz2 = fy2 + cent2[:, 1] / 500, fy2 - cent2[:, 2] / 200
        xyz2 = np.stack([inv(fx2) * 0.95047, inv(fy2), inv(fz2) * 1.08883], 1)
        rgb2 = xyz2 @ M.T
        rgb2 = np.where(rgb2 <= 0.0031308, rgb2 * 12.92,
                        1.055 * np.maximum(rgb2, 0) ** (1 / 2.4) - 0.055)
        rgb2 = np.clip(rgb2 * 255, 0, 255)
        dark_hex = wmean_hex(dark_sel) or "#1E1611"
        light_hex = wmean_hex(light_sel) or "#F2F0EA"
        alt = ([dark_hex]
               + ["#%02X%02X%02X" % tuple(int(x) for x in r) for r in rgb2]
               + [light_hex])
        dE2, share2 = score(alt)
        o2 = np.argsort(-share2)
        say("\n  B) same, but a black and a white slot forced in:")
        for i in o2:
            say(f"       {alt[i]}   {100*share2[i]:5.1f}% of surface")
        say(f"     mean error dE = {dE2:.1f}" + _verdict(dE2))
        say("\n     A scores better on raw area. B is usually the one you want:")
        say("     it spends its two end slots on the model's OWN darkest and")
        say("     lightest tones, which buys back eyes, brows and any light")
        say("     region. k-means will never spend a slot on those -- they are")
        say("     a fraction of a percent of surface -- but they carry the")
        say("     likeness (EXP-029/EXP-031).")
        return pal, dE, alt, dE2
    return pal, dE, alt, None


def _verdict(dE):
    return ("   (faithful)" if dE < 10 else
            "   (loose -- this subject wants more slots)" if dE > 20 else
            "   (acceptable)")


def art_palettes(art: Path, glb: Path, n: int):
    """Ask palette_from_input.py for (assign, print) palettes and coverage.

    The ART is the authority on what colour a thing IS -- the model's texture
    has lighting baked in, which drags every tone toward the dominant one. Any
    art colour with almost no surface on the model is reported, because that is
    a region of the client's picture that will not appear on the print.
    """
    import subprocess
    r = subprocess.run(
        [str(PY), str(S / "palette_from_input.py"), str(art),
         "--glb", str(glb), "-n", str(n)],
        capture_output=True, text=True)
    out = r.stdout or ""
    assign = printed = None
    lines = out.splitlines()
    for i, l in enumerate(lines):
        if l.startswith("--- ASSIGN") and i + 1 < len(lines):
            assign = [h.strip() for h in lines[i + 1].split(",") if h.strip()]
        if l.startswith("--- PRINT") and i + 1 < len(lines):
            printed = [h.strip() for h in lines[i + 1].split(",") if h.strip()]
    for l in lines:
        if "NOT REPRESENTED" in l or l.startswith("!!") or "every art colour" in l:
            say("  " + l.strip())
    if assign and printed and len(assign) == len(printed):
        return assign, printed
    if r.returncode not in (0, 1):
        say(f"  (palette_from_input failed: {(r.stderr or '').strip()[:200]})")
    return None, None


def show_palette(pal):
    import numpy as np
    rgb = np.array([[int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)]
                    for h in pal], float)
    L, A, B = srgb_to_lab(rgb)
    C = np.hypot(A, B)
    o = np.argsort(L)
    say("\n  palette sorted by Lab L (this is the preflight -- gist 5.1):")
    prev = None
    worst = 0.0
    for i in o:
        gap = "" if prev is None else f"   gap {L[i]-prev:5.1f}"
        if prev is not None:
            worst = max(worst, L[i] - prev)
        say(f"    {pal[i]}   L={L[i]:5.1f}  C={C[i]:5.1f}{gap}")
        prev = L[i]
    say(f"    largest gap {worst:.1f}"
        + ("   <- over 30 predicts shadow bleed; see EXP-022/EXP-030"
           if worst > 30 else "   ok (<=30)"))

    # EXP-030: a warm mid-dark slot collects every warm dark feature --
    # eyebrows, eyelashes and irises included -- because they ARE warm darks.
    # k-means will suggest one whenever the subject has brown hair, so say what
    # it will cost before the credits are spent, not after the slice.
    # The upper chroma bound matters: a SATURATED mid-dark accent (red lips at
    # C~71) is far from a brow in the a/b plane and does not collect it -- the
    # shipped round-3 palette proves it, red took 0.27% of faces. It is the
    # MUTED mid-darks (brown, C~17-25) that sit right on top of brows.
    warm = [pal[i] for i in o if 18 <= L[i] <= 50 and 10 <= C[i] <= 45]
    if warm:
        say("")
        say(f"  !! WARM MID-DARK SLOT: {', '.join(warm)}")
        say("     Eyebrows, eyelashes and irises are warm darks, so they will")
        say("     land HERE rather than on your darkest slot -- they print")
        say("     brown, not black (EXP-030).")
        say("     Keep it only if the hair really is mid-brown. For black hair,")
        say("     black brows and dark eyes, delete it and spend the slot on an")
        say("     accent (red lips/bindi costs ~0.3% of faces).")
    return [pal[i] for i in o]


def edit_palette(pal):
    while True:
        ordered = show_palette(pal)
        say("\n  [enter] accept   |   type a full comma-separated palette to replace")
        got = ask("  palette", "")
        if not got:
            return ordered
        new = [h.strip() for h in got.split(",") if h.strip()]
        new = ["#" + h.lstrip("#").upper() for h in new]
        if all(len(h) == 7 for h in new) and len(new) >= 2:
            pal = new
        else:
            say("  !! need hex codes like #1E1611,#B81E1E,... -- try again")


def colour_flags(pal_sorted, height):
    """The round-3 recipe, EXP-030.

    No --black-chroma: it is only correct when the palette has no mid-brown for
    warm darks to land on, and it fights any brown slot you do have.  Opening
    the lightest slot kills the filter fringe (EXP-023); opening the skin slot
    kills stray light strands in dark hair.
    """
    lightest = pal_sorted[-1]
    skin = pal_sorted[-2] if len(pal_sorted) >= 2 else None
    darkest = pal_sorted[0]
    flags = ["--palette", ",".join(pal_sorted),
             "--height", str(height), "--obj",
             "--color-space", "lab", "--luma-weight", "0.35",
             "--open", f"{lightest}=6"]
    if skin:
        flags += ["--open", f"{skin}=12"]
    # Open BOTH sides of the boundary. Opening only the light slots removes
    # light slivers from dark regions but leaves the DARK flecks inside light
    # ones -- speckle through a white beard is exactly what a client notices.
    # Radius stays small here: eyebrows and eyelashes are genuinely thin and a
    # radius of 6 erodes them (EXP-032c, and EXP-023 from the other direction).
    flags += ["--open", f"{darkest}=3"]
    return flags


# --------------------------------------------------------------------------
# steps
# --------------------------------------------------------------------------
def step_prep_and_render(job):
    """Stage 1-2: photo(s) -> nobg -> stylised -> proportion fix -> review PDF."""
    d = job_dirs(job)
    ensure_dir(d["input"])
    photos = images_in(d["input"])
    if not photos:
        say(f"\n!! projects/{job}/input/ is empty.")
        say(f"   Put one photo per person in:  {d['input']}")
        say("   (a group photo is fine -- answer yes to the extract question)")
        return
    say(f"\n  {len(photos)} photo(s): " + ", ".join(p.name for p in photos))

    src = d["input"]
    if ask_yes("  is any of these a GROUP photo needing per-person crops?", False):
        if not run([PY, S / "extract_people.py", src, "-o", d["extracted"]]):
            return
        src = d["extracted"]

    if not run([PY, S / "remove_bg.py", src, "-o", d["nobg"]],
               "background -> white, cropped, padded square"):
        return

    style = ask("  style: pixar or funko", "pixar")
    q = ask("  quality low/medium/high (medium is the default; high is 3-4x)",
            "medium")
    v = ask("  how many options per person", "2")
    extra = ask("  anything specific about the clothing/jewellery?\n"
                "  (e.g. 'lavender saree with SILVER border, silver necklace')",
                "")
    prompt1 = EYE_PROMPT + (("\n" + extra) if extra else "")

    if not run([PY, S / "generate_render.py", d["nobg"], "-o", d["renders"],
                "-s", style, "-q", q, "-v", v, "-e", prompt1],
               "pass 1 of 2 -- the style render"):
        return

    fix = "proportion_fix_pet" if ask_yes("  is the subject a PET?", False) \
        else "proportion_fix"
    prompt2 = EYE_PROMPT_KEEP + (("\n" + extra) if extra else "")
    if not run([PY, S / "generate_render.py", d["renders"], "-o", d["fixed"],
                "-s", fix, "-q", q, "-e", prompt2],
               "pass 2 of 2 -- REQUIRED, enlarges the head to ~40%"):
        return

    run([PY, S / "make_review_pdf.py", d["nobg"], d["fixed"],
         "-o", d["base"] / "review.pdf", "--source-dir", d["input"],
         "--title", f"Figurine Render - Review - {job}"])

    rule("STAGE 1-2 DONE -- APPROVAL GATE")
    say(f"  review PDF : {d['base'] / 'review.pdf'}")
    say(f"  renders    : {d['fixed']}")
    say("")
    say("  Send the PDF.  When the client picks one, copy that PNG into:")
    say(f"     {d['approved']}")
    say("  Then run step 3.  NOTHING before that spends 3D credits.")


def step_import_render(job):
    """Client already has a stylised render -- skip Stages 1-2."""
    d = job_dirs(job)
    say("\n  Drop the already-stylised render(s) into either folder, then pick:")
    say(f"    {d['fixed']}        (still to be reviewed)")
    say(f"    {d['approved']}     (already signed off)")
    cand = images_in(d["fixed"]) + images_in(d["approved"])
    if not cand:
        say("\n  !! neither folder has an image yet. Put one there and re-run.")
        return
    say("")
    if ask_yes("  has the client APPROVED a specific render already?", False):
        f = pick_file(images_in(d["fixed"]) + images_in(d["approved"]),
                      "approved render")
        if f and f.parent != d["approved"]:
            ensure_dir(d["approved"])
            (d["approved"] / f.name).write_bytes(f.read_bytes())
            say(f"  -> copied to approved/{f.name}")
        say("\n  Gate satisfied. Run step 3.")
    else:
        run([PY, S / "make_review_pdf.py", d["fixed"], d["fixed"],
             "-o", d["base"] / "review.pdf",
             "--title", f"Figurine Render - Review - {job}"])
        say("\n  Send review.pdf, then copy the chosen PNG into approved/.")

    say("\n  NOTE: a render made elsewhere will not carry this pipeline's eye fix.")
    say("  If the eyes are small or the sclera is grey, they will print as skin")
    say("  (EXP-029) -- run step 1 instead to regenerate them properly.")


def step_generate_3d(job):
    """Stage 3 -- THE GATE. Spends Tripo credits."""
    d = job_dirs(job)
    approved = images_in(d["approved"])
    if not approved:
        rule("REFUSED -- approval gate")
        say(f"  projects/{job}/approved/ is empty.")
        say("  Stage 3 spends real Tripo credits (~35/model). Copy the render")
        say("  the client actually chose into that folder first.")
        return
    say(f"\n  approved: " + ", ".join(p.name for p in approved))
    say("\n  This SPENDS TRIPO CREDITS -- about 35 per model.")
    if not ask_yes("  proceed?", False):
        say("  cancelled. Nothing spent.")
        return
    ensure_dir(d["models"])
    for img in approved:
        stem = img.stem
        if (d["models"] / f"{stem}_textured.glb").exists() and \
           (d["models"] / f"{stem}_geometry.3mf").exists():
            say(f"\n  {stem}: both halves already on disk -- skipping (free).")
            continue
        run([PY, S / "gen_textured_for_color.py", img, d["models"]],
            "textured GLB (colour) + watertight 3MF (geometry), one task")
    say("\n  Next: step 4 to colour. That is free and you can redo it forever.")


def step_colour(job):
    """Stage 4 + 5 -- free, iterate here."""
    d = job_dirs(job)
    ensure_dir(d["models"])
    glbs = sorted(d["models"].glob("*_textured.glb"))
    if not glbs:
        say(f"\n  !! no *_textured.glb in {d['models']}")
        say("     Either run step 3, or copy a Tripo textured GLB and its")
        say("     matching *_geometry.3mf in there yourself. Both halves must")
        say("     come from the SAME Tripo task or they will not align.")
        return
    glb = pick_file(glbs, "textured GLB")
    stem = glb.name[:-len("_textured.glb")]
    geo = d["models"] / f"{stem}_geometry.3mf"
    if not geo.exists():
        cands = sorted(d["models"].glob("*_geometry.3mf"))
        geo = pick_file(cands, "geometry 3MF")
        if not geo:
            say("  !! no geometry 3MF -- Stage 4 fuses the two, it needs both.")
            return

    # The art is whatever the model was generated from. Prefer an approved
    # render whose name matches the model, then any approved render, then the
    # raw input -- a model built directly in Tripo Studio never has an
    # approved/ folder, but its source image is still in input/.
    art = None
    cands = images_in(d["approved"]) + images_in(d["input"])
    for q in cands:
        if q.stem == stem:
            art = q
            break
    art = art or (cands[0] if cands else None)

    n_print = int(ask("  how many filament slots can the printer do?", "5"))
    n_hi = int(ask("  slots for the high-fidelity copy (you map these"
                   " to spools by hand; 9 is usually where extra slots"
                   " stop paying)", "9"))
    height = float(ask("  height in mm (couples: man 120, woman 110)",
                       str(DEFAULT_HEIGHT)))

    # ALWAYS both: one that prints as-is on the printer's real slot count, and
    # one at full fidelity whose slots you map to spools yourself. Asking which
    # one you wanted was the wrong question -- you want both, every time.
    made = []
    for tag, n in (("print", n_print), ("hifi", n_hi)):
        rule(f"{tag.upper()} COPY -- {n} slot(s)")
        pal = None
        printed = None
        if art:
            say(f"  comparing against the art: {art.name}")
            pal, printed = art_palettes(art, glb, n)
        try:
            if pal is not None:
                raise StopIteration
            pal_a, dE_a, pal_b, dE_b = palette_from_model(glb, n)
            # Prefer the forced-ends palette, but only if it does not cost much
            # accuracy. Measured on a saffron figure at 5 slots: A scored 6.3
            # and B 14.1, because B's two end slots left too few for the body
            # and the face got merged back into the robe. Blindly preferring B
            # is how a figure prints entirely one colour.
            if pal_b and dE_b is not None and dE_b > dE_a * 1.5 + 1.0:
                pal = pal_a
                say("")
                say(f"-> using A: B costs too much accuracy here "
                    f"(dE {dE_b:.1f} vs {dE_a:.1f}).")
            else:
                pal = pal_b or pal_a
                if pal_b:
                    say("")
                    say(f"-> using B (dE {dE_b:.1f} vs A {dE_a:.1f}).")
        except StopIteration:
            pass
        except Exception as exc:
            say(f"  (could not read the model's colour: {exc})")
            if art:
                try:
                    pal = suggest_palette(art, max(1, n - 2))
                except Exception:
                    pal = None
        if pal is None:
            say("  !! no palette could be derived; skipping this copy.")
            continue
        pal_sorted = show_palette(pal)
        if tag == "print":
            say("")
            say("  [enter] accept   |   type a full comma-separated palette")
            got = ask("  palette", "")
            if got:
                pal_sorted = show_palette(
                    ["#" + h.strip().lstrip("#").upper()
                     for h in got.split(",") if h.strip()])

        out = d["models"] / f"{stem}_{tag}{n}.3mf"
        if not run([PY, S / "colorize_3mf.py", glb, "--geometry", geo,
                    "-o", out] + colour_flags(pal_sorted, height),
                   f"{n}-slot copy, per-vertex, no --black-chroma (EXP-030)"):
            continue

        # Reversed faces, non-manifold edges and open boundary loops are all
        # things the slicer offers to Repair. Fix them here so the client
        # never sees the prompt. Colour is index-based and survives exactly.
        if printed and len(printed) == len(pal_sorted):
            # Gather on the model's tones, print the art's clean colours
            # (EXP-032). Faces never move between slots.
            order = [pal.index(h) for h in pal_sorted] if pal else None
            clean = ([printed[i] for i in order] if order else printed)
            relabelled = out.with_name(out.stem + "_art.3mf")
            if run([PY, S / "recolor_slots.py", out, "-o", relabelled,
                    "--palette", ",".join(clean)],
                   "relabel slots to the ART's colours"):
                out = relabelled

        fixed = out.with_name(out.stem + "_repaired.3mf")
        if run([PY, S / "repair_3mf.py", out, "-o", fixed],
               "winding + non-manifold + hole repair"):
            out = fixed

        views = out.with_name(out.stem + "_views.png")
        run([PY, S / "render_3mf.py", out, "-o", views],
            "MANDATORY -- this is what the slicer shows. Never --preview.")
        run([PY, S / "verify_3mf.py", out], "MANDATORY structural check")
        made.append((tag, n, out, views))

    rule("BOTH COPIES DONE")
    for tag, n, out, views in made:
        label = ("prints as-is" if tag == "print"
                 else "map the slots to spools yourself in the slicer")
        say(f"  {n:2d} slots  {out.name}")
        say(f"            {label}")
        say(f"            views: {views.name}")
    say("")
    say("  OPEN THE VIEWS PNGs and compare against the approved render.")
    say("  Colours wrong? Re-run this step -- it is free and costs no credits.")


def step_verify(job):
    d = job_dirs(job)
    files = sorted(p for p in d["models"].glob("*.3mf")
                   if not p.name.endswith("_geometry.3mf"))
    if not files:
        say("\n  !! no 3MF in models/")
        return
    f = pick_file(files, "3MF to check")
    run([PY, S / "render_3mf.py", f, "-o", f.with_name(f.stem + "_views.png")])
    run([PY, S / "verify_3mf.py", f])


def step_bambu(job):
    d = job_dirs(job)
    files = [p for p in sorted(d["models"].glob("*.3mf"))
             if not p.name.endswith(("_geometry.3mf", "_painted.3mf"))]
    if not files:
        say("\n  !! no coloured 3MF in models/ -- run step 4 first.")
        return
    f = pick_file(files, "coloured 3MF")
    out = f.with_name(f.stem + "_painted.3mf")
    if not run([PY, S / "colorgroup_to_painted.py", f, "-o", out],
               "bare colorgroup 3MF -> real Bambu project with paint_color"):
        return
    run([PY, S / "verify_3mf.py", out])
    say("\n  Load filaments in SLOT ORDER as printed above, or every region")
    say("  will show the wrong colour. Required before any split.")


def step_split(job):
    d = job_dirs(job)
    files = sorted(d["models"].glob("*_painted.3mf"))
    if not files:
        say("\n  !! splitting needs a *_painted.3mf -- run step 5 first.")
        say("     A bare 3MF opens on a BLANK PLATE if you split it (EXP-025).")
        return
    f = pick_file(files, "painted 3MF")
    say("\n  Split ONLY if the model needs more filaments than the printer has.")
    say("  It costs 30-40 credits, and it only pays if a HALF drops below your")
    say("  slot count -- pass 1 tells you; pass 2 is free.")
    ensure_dir(d["split"])
    if ask_yes("  run pass 1 (segment + inspect, SPENDS CREDITS)?", False):
        run([PY, S / "split_painted_3mf.py", f, "-o", d["split"]])
        say("\n  Read the part list above, then re-run this step for pass 2.")
        return
    g = ask("  pass 2 groups, e.g. HEAD=0 BODY=1,2,3", "")
    sw = ask("  sweeps, e.g. HEAD=1C BODY=4 (almost always needed)", "")
    if not g:
        say("  nothing to do.")
        return
    args = [PY, S / "split_painted_3mf.py", f, "-o", d["split"]]
    for part in g.split():
        args += ["--group", part]
    for part in sw.split():
        args += ["--sweep", part]
    if run(args):
        for out in sorted(d["split"].glob("*.3mf")):
            run([PY, S / "verify_3mf.py", out])


MENU = [
    ("1", "New job from a PHOTO        -> renders + review PDF (cents)",
     step_prep_and_render),
    ("2", "I ALREADY have a render     -> skip to the approval gate",
     step_import_render),
    ("3", "Build the 3D model          -> Tripo, SPENDS ~35 CREDITS",
     step_generate_3d),
    ("4", "Colour it / re-tune palette -> 3MF + views (FREE, repeat freely)",
     step_colour),
    ("5", "Convert for the slicer      -> Bambu project with paint_color",
     step_bambu),
    ("6", "Verify + render any 3MF     -> checks an existing file",
     step_verify),
    ("7", "Split (only if colours > printer slots)", step_split),
]


def menu(job):
    while True:
        status(job)
        say("\n  what do you want to do?")
        for k, label, _ in MENU:
            say(f"   {k}) {label}")
        say("   j) switch job     q) quit")
        got = ask("\n  choice", "q").lower()
        if got in ("q", "quit", "exit"):
            return
        if got == "j":
            job = pick_job(None)
            continue
        for k, _, fn in MENU:
            if got == k:
                try:
                    fn(job)
                except KeyboardInterrupt:
                    say("\n  interrupted.")
                break
        else:
            say("  ?")


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Interactive driver for the figurine pipeline.")
    ap.add_argument("--job", help="job slug (skips the job picker)")
    ap.add_argument("--step", help="run one step and exit (1-7)")
    a = ap.parse_args(argv)

    say("figurines -- pipeline driver")
    say(f"root: {ROOT}")
    env = ROOT / ".env"
    say(f".env: {'found' if env.exists() else 'MISSING -- API steps will fail'}")

    job = pick_job(a.job)
    if a.step:
        for k, _, fn in MENU:
            if a.step == k:
                return fn(job)
        say(f"no such step {a.step!r}")
        return
    menu(job)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        say("\nbye.")
