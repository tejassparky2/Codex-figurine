"""r1l renders (r1j READY final vs work/<who>_l.npz), flat filament colours, Apricot skin:
  renders/l_owner_view.jpg     owner's side camera (yaw +35, as k3): r1j lit | r1l lit | grey clay, groom row + bride row
  renders/l_faces_vs_art.jpg   art crop | r1j | r1l (face frame front)
  renders/l_zoom_<who>.jpg     120 px/mm front height map per brow / eye: clay | r1j | r1l, with l1_clay's masks:
                               magenta = uncoloured clay (pad / opening with skin, lid edge with no lash), cyan =
                               overpaint (black off the pad, white on the lid), green = the sculpt outline"""
import sys; sys.path.insert(0, '.')
import numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi
import k_common as kc
from k_common import hc, ffcam, rv, r1e
import l1_clay as C1
import l1_view as LV

ARTBOX = {"groom": (228, 55, 335, 105), "bride": (355, 85, 440, 135)}
HALF = {"brow": 4.4, "eye": 2.6}
Z = 120


def zoom_rows(who, z0, z1, m0, m1, Ls1):
    o0, mp0 = C1.run(who, z0, m0, "r1j", keep=True)
    o1, mp1 = C1.run(who, z1, m1, "r1l", keep=True, Ls=Ls1)
    o, eu, ev, en, _ = hc.frame(who)
    rows = []
    for f in ("brow_R", "brow_L", "eye_R", "eye_L"):
        half = HALF[f.split("_")[0]]
        pan = []
        for k, (z, mp) in enumerate(((z0, mp0), (z0, mp0), (z1, mp1))):
            pr60 = mp[f]["pr"]
            m = m0 if k < 2 else m1
            pr = hc.hmap.Proj(z["V"], z["f"].astype(np.int64), pr60.c, pr60.n, ev, half, Z, ~m["frame"])
            fid = np.maximum(pr.ids, 0)
            Lim = np.where(pr.ok, z["l"][fid], -1)
            up = lambda M: cv2.resize(M.astype(np.uint8), (pr.W, pr.W), interpolation=cv2.INTER_NEAREST) > 0
            sculpt = up(mp[f]["sculpt"])
            if k == 0:
                H = hc.relief.fill_nan(np.where(pr.ok, pr.H, np.nan))
                gy, gx = np.gradient(H, 1 / Z); nz = 1 / np.sqrt(1 + gx ** 2 + gy ** 2)
                sh = np.clip(255 * (0.25 + 0.75 * (nz * 0.8 + (-gx * 0.4 + gy * 0.45) * nz)), 0, 255).astype(np.uint8)
                im = cv2.cvtColor(sh, cv2.COLOR_GRAY2BGR)
            else:
                im = LV.lab(Lim)
                im[up(mp[f]["unc"])] = (255, 0, 255); im[up(mp[f]["over"])] = (255, 255, 0)
            cn, _ = cv2.findContours(sculpt.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            cv2.drawContours(im, cn, -1, (0, 170, 0), 1)
            ys, xs = np.nonzero(sculpt)
            mg = int(0.5 * Z)
            y0, y1, x0, x1 = max(ys.min() - mg, 0), min(ys.max() + mg, pr.W), max(xs.min() - mg, 0), min(xs.max() + mg, pr.W)
            im = np.ascontiguousarray(im[y0:y1, x0:x1])
            lab = ["clay (r1j mesh)", "r1j", "r1l"][k]
            v = (o0 if k < 2 else o1)[f]
            txt = f"{who} {f} {lab}"
            if k and f.startswith("brow"):
                txt += f"  uncol {v['uncoloured_mm2']:.2f} over {v['overpaint_mm2']:.2f} mm2"
            elif k:
                txt += f"  white-on-lid {v['white_on_lid_mm2']:.2f} skin-in {v['skin_in_opening_mm2']:.2f} lidgap {v['lid_gap_mm']:.2f}mm iris {v['iris_visible_mm2']:.2f}"
            cv2.putText(im, txt, (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 200), 1)
            pan.append(Image.fromarray(im[:, :, ::-1]))
        rows.append(r1e.row(pan))
    return rows


if __name__ == "__main__":
    ra, ro = [], []
    for who in ("groom", "bride"):
        z0 = kc.load_final(who); z1 = hc.load(who, kc.WORK / f"{who}_l.npz")
        m0 = kc.masks(who, z0); mm = np.load(kc.WORK / f"{who}_l_masks.npz"); m1 = {k: mm[k] for k in mm.files}
        Ls1 = z0["l"][np.load(kc.WORK / f"{who}_l_parent.npy")]
        l0, l1 = hc.look(z0), hc.look(z1)
        o, eu, ev, en, _ = hc.frame(who)
        c = ffcam.cam(o, eu, ev, en, (0.0, 1.2), 6.5, 720, fov_deg=4.0)
        art = Image.open(hc.ART).convert("RGB").crop(ARTBOX[who]); art = art.resize((720, int(art.height * 720 / art.width)), Image.LANCZOS)
        ra.append(r1e.row([rv.label(art, f"art ({who})"), rv.label(ffcam.shot(l0, c), f"{who} r1j"), rv.label(ffcam.shot(l1, c), f"{who} r1l")]))
        co = ffcam.cam(o, eu, ev, en, (0.6, -0.4), 7.5, 900, yaw=35.0, fov_deg=4.0)
        ims = [ffcam.shot(l0, co, mode="lit"), ffcam.shot(l1, co, mode="lit"), ffcam.shot(l0, co, mode="grey")]
        ims = [im if isinstance(im, Image.Image) else Image.fromarray(im) for im in ims]
        ro.append(r1e.row([rv.label(ims[0], f"{who} r1j lit (owner's side, yaw +35)"), rv.label(ims[1], f"{who} r1l lit"),
                           rv.label(ims[2], f"{who} grey clay")]))
        del l0, l1
        r1e.col(zoom_rows(who, z0, z1, m0, m1, Ls1)).save(kc.REN / f"l_zoom_{who}.jpg", quality=90)
    r1e.col(ra).save(kc.REN / "l_faces_vs_art.jpg", quality=92)
    r1e.col(ro).save(kc.REN / "l_owner_view.jpg", quality=92)
    print("ok")
